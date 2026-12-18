"""Bounded, opt-in recovery of public job details. Never send profile data to job sites."""
import time
from collections import Counter
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Exists, OuterRef, Subquery, Q, F
from django.utils import timezone
from requests import RequestException

from dashboard.models import VacancyFollowUp
from jobs.connectors.base import JobListing, SourceUnavailable
from jobs.identity import normalize_vacancy_url, normalized_url_hash
from jobs.models import Vacancy
from jobs.quality import build_vacancy_facts
from jobs.registry import configured_connectors
from jobs.services import claim_detail_fetch, release_detail_fetch_leases
from matching.models import ProfileVacancyDiscovery, VacancyAnalysis
from matching.recovery import enqueue_analysis
from matching.services import get_active_matching_config
from operations.parameters import current_auto_discard_days, processing_is_paused
from profiles.locations import vacancy_location_is_eligible


def candidates():
    pair = dict(profile_id=OuterRef("profile_id"), vacancy_id=OuterRef("vacancy_id"))
    latest = VacancyAnalysis.objects.filter(**pair, status="completed").order_by("-completed_at", "-pk")
    cutoff = timezone.now() - timedelta(days=current_auto_discard_days())
    return VacancyAnalysis.objects.filter(
        Exists(ProfileVacancyDiscovery.objects.filter(**pair, first_found_at__gt=cutoff)),
        ~Exists(VacancyFollowUp.objects.filter(**pair, archived_at__isnull=False)),
        ~Exists(VacancyAnalysis.objects.filter(**pair, status="pending")),
        Q(is_provisional=True) | Q(score_breakdown__low_score_review__code="missing_duties"),
        pk=Subquery(latest.values("pk")[:1]), vacancy__is_active=True,
        profile__owner__is_active=True, profile__cv_file__gt="",
        profile_revision__version=F("profile__revision_number"),
    ).select_related("vacancy", "profile_revision")


def fetch(connector, v):
    if v.source == "elempleo_co":
        return connector.fetch_vacancy_url(v.original_url)
    card = JobListing(v.source, v.external_id or "", v.title, v.company, v.location, None, v.original_url)
    result = connector.fetch_details([card])[0]
    if (result.raw_data.get("details_fetch") or {}).get("status") != "confirmed":
        raise SourceUnavailable("Detalle sin confirmar")
    return result


@transaction.atomic
def persist(original, result):
    v = Vacancy.objects.select_for_update().get(pk=original.pk)
    if (not v.is_active or v.raw_data != original.raw_data or v.original_url != original.original_url
            or result.source != v.source
            or normalize_vacancy_url(result.original_url) != normalize_vacancy_url(v.original_url)
            or (v.external_id and result.external_id and str(v.external_id) != str(result.external_id))):
        return "identity_or_stale"
    before = build_vacancy_facts(v)
    fields = ("description", "requirements", "responsibilities", "functions", "duties",
              "experience", "education", "education_requirements")
    details = dict((v.raw_data or {}).get("details") or {})
    incoming = result.raw_data.get("details") or {}
    details.update({k: incoming[k] for k in fields if incoming.get(k)})
    for field in ("description", "responsibilities", "requirements"):
        if incoming.get(field) or (field == "description" and result.description):
            source = field + "_source"
            details.pop(source, None)
            if incoming.get(source):
                details[source] = incoming[source]
    if result.description:
        details["description"] = v.description = result.description
    now = timezone.now()
    v.raw_data = {**(v.raw_data or {}), "details": details,
                  "details_fetch": {"status": "confirmed", "confirmed_at": now.isoformat()}}
    after = build_vacancy_facts(v)
    if not after["quality"]["essential_content_sufficient"]:
        return "insufficient"
    if before["quality"]["essential_content_sufficient"] and not after["quality"]["duty_sources"]:
        return "no_gain"
    targets = [a for a in candidates().filter(vacancy=v)
               if vacancy_location_is_eligible(v, a.profile_revision)
               and (a.is_provisional or (not (a.quality_context or {}).get("duty_sources")
                                         and after["quality"]["duty_sources"]))]
    if not targets:
        return "stale"
    # Preserve historical organizations and discovery dates. Only the new
    # analyses should request organization of the recovered content.
    Vacancy.objects.filter(pk=v.pk).update(
        raw_data=v.raw_data, description=v.description, quality_facts=after,
        details_status=Vacancy.DetailStatus.CONFIRMED, details_confirmed_at=now,
    )
    config = get_active_matching_config()
    for a in targets:
        new = VacancyAnalysis.objects.create(profile_id=a.profile_id, profile_revision_id=a.profile_revision_id,
                                             vacancy=v, matching_config=config)
        enqueue_analysis(new.pk)
    return "recovered"


def recover(connector, vacancy):
    state, token = claim_detail_fetch(vacancy.source, vacancy.original_url)
    if state != "claimed":
        return "busy"
    try:
        return persist(vacancy, fetch(connector, vacancy))
    finally:
        release_detail_fetch_leases(token=token, url_hashes=[normalized_url_hash(vacancy.original_url)])


class Command(BaseCommand):
    help = "Inspecciona fichas vigentes sin evidencia. --apply consulta las fuentes y encola solo mejoras."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--limit", type=int, default=20)
        parser.add_argument("--after-id", type=int, default=0)
        parser.add_argument("--source")

    def handle(self, *args, **opts):
        if not 1 <= opts["limit"] <= 200:
            raise CommandError("El límite debe estar entre 1 y 200.")
        connectors = {c.source: c for c in configured_connectors()}
        if opts["source"] and opts["source"] not in connectors:
            raise CommandError("Fuente desconocida.")
        counts, seen, blocked = Counter(), set(), set()
        rows = candidates().filter(vacancy_id__gt=opts["after_id"]).order_by("vacancy_id")
        if opts["source"]:
            rows = rows.filter(vacancy__source=opts["source"])
        for a in rows.iterator(chunk_size=50):
            v = a.vacancy
            if v.pk in seen or v.source not in connectors or v.source in blocked:
                continue
            if not vacancy_location_is_eligible(v, a.profile_revision):
                continue
            if not a.is_provisional and (a.quality_context or {}).get("duty_sources"):
                continue
            seen.add(v.pk)
            outcome = "candidate"
            if opts["apply"]:
                if processing_is_paused():
                    raise CommandError("El procesamiento está en pausa.")
                connector = connectors[v.source]
                time.sleep(max(1, getattr(connector, "request_delay_seconds", 1)))
                try:
                    outcome = recover(connector, v)
                except (RequestException, SourceUnavailable):
                    blocked.add(v.source)
                    outcome = "source_unavailable"
                except ValueError:
                    outcome = "invalid_detail"
            counts[f"{v.source}.{outcome}"] += 1
            if len(seen) >= opts["limit"]:
                break
        self.stdout.write(f"Fichas {len(seen)}. Último ID {max(seen, default=0)}. {dict(counts)}")
