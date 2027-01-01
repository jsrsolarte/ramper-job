"""Offline attribution and scoring estimates. Never run a search or invoke a model."""
import re
from collections import Counter, defaultdict
from datetime import timedelta
from math import ceil
from uuid import UUID

from django.utils import timezone
from django.utils.text import slugify

from jobs.computrabajo_location import CITIES
from matching.models import AICallAttempt, AIHTTPCall
from operations.models import RefreshWorkItem

STOP = set("de la del las los en el un una y con para por a al senior junior sr jr remoto presencial hibrido".split())
STOP.update(part for city in CITIES for part in city.split("-"))
GENERIC = set("analista auxiliar asesor jefe coordinador director gerente especialista profesional asistente engineer ingeniero ingeniera manager".split())


def tokens(value):
    return set(slugify(re.sub(r"[^\w]+|_", " ", value or "")).split("-")) - STOP - {""}


def relevant(title, keywords):
    words = tokens(title)
    for keyword in keywords:
        terms = tokens(keyword)
        shared = words & terms
        if terms and (terms <= words or (shared - GENERIC and len(shared) * 2 >= len(terms))):
            return True
    return False


class SearchOrigins:
    def __init__(self, cutoff):
        self.direct = defaultdict(lambda: defaultdict(list))
        self.windows = []
        items = RefreshWorkItem.objects.filter(
            source="computrabajo_co", created_at__gte=cutoff - timedelta(days=1),
        ).select_related("source_run").defer("listings").prefetch_related("profile_links")
        for item in items:
            keywords = item.search_request.get("keywords", [])
            members = {link.revision_id for link in item.profile_links.all()}
            evidence = item.source_diagnostics.get("vacancies_by_revision")
            if evidence is not None:
                for revision in members:
                    for pk in evidence.get(str(revision), []):
                        self.direct[pk][revision].extend(keywords)
            elif item.finished_at and item.source_run.new_count:
                self.windows.append((item.created_at, item.finished_at, members, keywords))

    def check(self, vacancy, revision):
        if vacancy.pk in self.direct:
            links = self.direct[vacancy.pk]
            if revision.pk not in links:
                return "other_search"
            return "direct" if relevant(vacancy.title, links[revision.pk]) else "title_mismatch"
        # Legacy results were cleared on completion. Never label overlapping
        # time windows as proof of membership.
        windows = [(members, terms) for start, end, members, terms in self.windows
                   if start <= vacancy.first_seen_at <= end]
        if not windows or not all(revision.pk in members for members, _ in windows):
            return "unverified_origin"
        if not any(relevant(vacancy.title, terms) for _, terms in windows):
            return "title_mismatch"
        return "inferred"


def budget(revision, config, jobs, workers):
    owners, durations = {}, {}
    attempts = AICallAttempt.objects.filter(
        analysis__profile_revision=revision, analysis__matching_config=config,
        analysis__vacancy__source="computrabajo_co", analysis__status="completed",
        analysis__is_provisional=False, stage="scoring",
        created_at__gte=timezone.now() - timedelta(days=7),
    ).order_by("pk")
    for attempt in attempts:
        timing = attempt.timing or {}
        try:
            key = UUID(str(timing.get("operation_id")))
        except ValueError:
            continue
        pk = attempt.analysis_id
        owners[key] = pk if owners.get(key, pk) == pk else None
        ms = timing.get("processing_ms")
        if attempt.outcome == "succeeded" and isinstance(ms, (float, int)) and ms > 0:
            durations[pk] = ms
    calls = Counter()
    samples = set()
    for call in AIHTTPCall.objects.filter(operation_id__in=owners, stage="scoring"):
        pk = owners[call.operation_id]
        if pk is None:
            continue
        samples.add(pk)
        provider = call.provider or call.requested_model.partition("/")[0] or "unknown"
        calls[{"cx": "codex", "agy": "gemini"}.get(provider, provider)] += 1
    times = [durations[pk] for pk in samples if pk in durations]
    return dict(
        scoring_jobs=jobs, sample_size=len(samples), timing_samples=len(times), workers=workers,
        provider_requests=({key: round(n * jobs / len(samples), 2) for key, n in calls.items()}
                           if samples else (None if jobs else {})),
        ideal_seconds=(round(ceil(jobs / workers) * sum(times) / len(times) / 1000, 2)
                       if times else (None if jobs else 0)),
    )
