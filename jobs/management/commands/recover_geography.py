"""Dry-run first. Never infer that a profile requested a job from a matching city."""
import json
from collections import Counter
from copy import copy
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from dashboard.models import VacancyFollowUp
from jobs.computrabajo_location import resolve
from jobs.models import Vacancy
from jobs.quality import build_vacancy_facts
from matching.models import MatchingConfig, ProfileVacancyDiscovery, VacancyAnalysis
from matching.recovery import enqueue_analysis
from matching.tasks import create_analysis
from operations.parameters import current_auto_discard_days, processing_is_paused
from profiles.locations import vacancy_location_eligibility
from profiles.models import ProfileRevision


def candidate(v, revision):
    if vacancy_location_eligibility(v, revision) in {"compatible", "unconfirmed"}:
        return "already_eligible", None
    raw = v.raw_data or {}
    if raw.get("card_conflict"):
        return "pending_verification", None
    card = raw.get("geography", {}).get("evidence", {}).get("card") or v.location
    place, geo = resolve(v.original_url, v.company, card=card, details=raw.get("details"))
    if not place:
        return "pending_verification", None
    corrected = copy(v)
    corrected.location = place
    corrected.raw_data = {**raw, "geography": {**geo, "recovered": True}}
    if vacancy_location_eligibility(corrected, revision) != "compatible":
        return "outside", None
    corrected.quality_facts = build_vacancy_facts(corrected)
    return "candidate", corrected


class Command(BaseCommand):
    help = "Simula la recuperación geográfica de Computrabajo. Aplicar exige revisión y vacantes explícitas."

    def add_arguments(self, parser):
        parser.add_argument("--revision", type=int)
        parser.add_argument("--vacancy", action="append", type=int, default=[])
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--list-pairs", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        apply = options["apply"]
        selected = set(options["vacancy"])
        if apply and (not options["revision"] or not 1 <= len(selected) <= 50):
            raise CommandError("Especifica una revisión y entre 1 y 50 vacantes revisadas.")
        revisions = ProfileRevision.objects.filter(
            version=F("profile__revision_number"), profile__owner__is_active=True,
            profile__search_enabled=True, profile__cv_file__gt="",
        ).select_related("profile").order_by("pk")
        if options["revision"] is not None:
            revisions = revisions.filter(pk=options["revision"])
        if apply:
            revisions = revisions.select_for_update()
            if processing_is_paused():
                raise CommandError("El procesamiento está pausado.")
            config = MatchingConfig.objects.select_for_update().filter(is_active=True).order_by("-version").first()
            if not config:
                raise CommandError("Sin configuración activa.")
        revisions = list(revisions)
        if not revisions:
            raise CommandError("Sin revisiones vigentes habilitadas.")
        cutoff = timezone.now() - timedelta(days=current_auto_discard_days())
        source = Vacancy.objects.filter(source="computrabajo_co")
        vacancies = source.filter(
            is_active=True, availability_status="active", details_status="confirmed",
            first_seen_at__gt=cutoff, last_seen_at__gt=cutoff,
        ).exclude(published_at__lte=cutoff).order_by("pk")
        if selected:
            vacancies = vacancies.filter(pk__in=selected)
        if apply:
            vacancies = vacancies.select_for_update()
        # External identifiers may have distinct URLs. Skip collisions rather than double-dispatch.
        ids = Counter(source.exclude(external_id="").exclude(external_id=None).values_list("external_id", flat=True))
        rows = list(vacancies)
        row_ids = [v.pk for v in rows]
        protected = set()
        for model in (VacancyFollowUp, ProfileVacancyDiscovery, VacancyAnalysis):
            protected.update(model.objects.filter(vacancy_id__in=row_ids).values_list("vacancy_id", flat=True))
        counts = Counter()
        unique = set()
        pairs = []
        for v in rows:
            if v.pk in protected:
                counts["protected_rows"] += 1
                continue
            if v.external_id and ids[v.external_id] > 1:
                counts["duplicate_rows"] += 1
                continue
            for revision in revisions:
                state, corrected = candidate(v, revision)
                counts[state] += 1
                if not corrected:
                    continue
                unique.add(v.pk)
                if options["list_pairs"]:
                    pairs.append([v.pk, revision.pk])
                if corrected.quality_facts["quality"]["essential_content_sufficient"]:
                    counts["estimated_scoring_requests"] += 1
                else:
                    counts["provisional"] += 1
                if apply:
                    corrected.save(update_fields=["location", "raw_data", "quality_facts"])
                    analysis = create_analysis(revision.profile, corrected, config)
                    if not analysis or not enqueue_analysis(analysis.pk):
                        raise CommandError("Cambió la elegibilidad. Se revierte el lote.")
                    counts["enqueued"] += 1
        self.stdout.write(json.dumps({
            "simulation": not apply, "profiles": len(revisions), "eligible_inventory": len(rows),
            "unique_vacancies": len(unique), "queue_jobs": counts["candidate"],
            "estimated_scoring_requests": counts["estimated_scoring_requests"],
            "counts": dict(counts), "pairs": pairs,
        }, sort_keys=True))
