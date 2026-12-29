"""Cortes administrativos. Ninguna tarea genera análisis o invoca proveedores."""

import json
import logging
import re
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from math import ceil
from statistics import mean, median
from uuid import UUID

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.db.models import OuterRef, Q, Subquery
from django.utils import timezone

from matching.audit import digest, equivalent_key, verified
from matching.models import (
    AICallAttempt,
    AIHTTPCall,
    AnalysisSourceQuery,
    VacancyAnalysis,
)

from .models import (
    QualityDay,
    QualityRevision,
    QualitySample,
    QualityWindow,
    RefreshBatch,
    RefreshWorkItem,
)
from .parameters import current_refresh_interval_minutes
from .scheduling import SCHEDULE_TIME_ZONE as ZONE
from .scheduling import next_periodic_refresh_schedule

LOG = logging.getLogger(__name__)
FORMULA = 1
DAY = timedelta(days=1)
UNKNOWN = "Sin confirmar"


def snapshot_key(row):
    if verified(row.scoring_snapshot):
        return digest([row.scoring_snapshot["sha256"], row.profile_revision_id,
                       row.matching_config_id, row.score, row.score_breakdown, row.reasons, row.gaps])
    fields = (
        row.vacancy.title,
        row.vacancy.description,
        row.vacancy.location,
        row.vacancy.details_confirmed_at,
        row.profile_revision_id,
        row.matching_config_id,
        row.score,
        row.score_breakdown,
        row.reasons,
        row.gaps,
    )
    return sha256(json.dumps(fields, sort_keys=True, default=str).encode()).hexdigest()


def changed(sample):
    row = sample.analysis
    if row.scoring_snapshot:
        return not verified(row.scoring_snapshot) or sample.fingerprint != snapshot_key(row)
    confirmed = row.vacancy.details_confirmed_at
    return bool(
        (confirmed and row.completed_at and confirmed > row.completed_at)
        or sample.fingerprint != snapshot_key(row)
    )


def threshold(row):
    try:
        value = Decimal(str(row.score_breakdown.get("decision_threshold")))
        if value.is_finite() and 0 <= value <= 5:
            return value
    except InvalidOperation:
        pass


def stratum(row):
    limit = threshold(row)
    if limit is None:
        return "desconocido"
    if row.score_stars >= limit:
        return "recomendada"
    return "baja" if row.score_stars <= Decimal("1.5") else "cercana"


def sample_cases(report, valid):
    existing = set(report.samples.values_list("analysis_id", flat=True))
    if len(existing) >= 6:
        return
    pools = defaultdict(list)
    for row in valid:
        if row.pk not in existing:
            pools[stratum(row)].append(row)

    def order(row):
        title_text = row.scoring_snapshot.get("vacancy", {}).get("title") or row.vacancy.title
        title = set(re.findall(r"\w+", title_text.lower()))
        phrases = " ".join(row.profile_revision.search_phrases or []).lower()
        affinity = len(title & set(re.findall(r"\w{4,}", phrases)))
        return (not (row.inconsistent or row.scoring_snapshot.get("signals")), -affinity, sha256(f"{report.day}/{row.pk}".encode()).digest())

    for pool in pools.values():
        pool.sort(key=order)
    for rank in range(6):
        for group in ("baja", "cercana", "recomendada", "desconocido"):
            if len(existing) >= 6:
                return
            if pools[group]:
                row = pools[group].pop(0 if rank % 2 == 0 else -1)
                _, created = QualitySample.objects.get_or_create(
                    analysis=row,
                    defaults=dict(
                        report=report, group=group, fingerprint=snapshot_key(row)
                    ),
                )
                if created:
                    existing.add(row.pk)


def stats(values):
    values = sorted(values)
    if not values:
        return None
    return dict(
        n=len(values),
        average=round(mean(values) / 1000, 2),
        median=round(median(values) / 1000, 2),
        p95=round(values[ceil(0.95 * len(values)) - 1] / 1000, 2),
        maximum=round(values[-1] / 1000, 2),
    )


def transport(data, ids, valid):
    owners, successful = {}, {}
    timings = {}
    for attempt in (
        AICallAttempt.objects.filter(analysis_id__in=ids, stage="scoring")
        .order_by("pk")
        .iterator()
    ):
        timing = attempt.timing or {}
        try:
            key = UUID(str(timing.get("operation_id")))
        except ValueError:
            key = None
            data["totals"]["unlinked"] += 1
        if key:
            owners[key] = (
                attempt.analysis_id
                if owners.get(key, attempt.analysis_id) == attempt.analysis_id
                else None
            )
        if attempt.analysis_id in valid and attempt.outcome == "succeeded":
            successful[attempt.analysis_id] = key
            timings[attempt.analysis_id] = timing
    for timing in timings.values():
        for name in ("queue_ms", "processing_ms"):
            value = timing.get(name)
            if isinstance(value, (int, float)) and value >= 0:
                data["times"][name].append(value)
    failures, final = set(), {}
    calls = AIHTTPCall.objects.filter(
        operation_id__in=owners.keys(), stage="scoring"
    ).order_by("created_at", "pk")
    for call in calls.iterator():
        key = call.operation_id
        if owners[key] is None:
            data["totals"]["unlinked"] += 1
            continue
        provider = call.provider or UNKNOWN
        route = f"{call.requested_model or UNKNOWN} → {provider} / {call.effective_model or UNKNOWN}"
        ok = call.validation_outcome == "valid"
        data["attempts"][route] += 1
        data["success"][route] += int(ok)
        for name in ("input_tokens", "output_tokens"):
            value = getattr(call, name)
            data["totals"][name if value is not None else name + "_missing"] += (
                value if value is not None else 1
            )
        if not ok:
            error = call.error_category or (
                "length" if call.finish_reason == "length" else call.validation_outcome
            )
            data["errors"][error or UNKNOWN] += 1
            if call.kind == "initial" and (
                call.error_category
                or call.validation_outcome in ("invalid", "format_error")
            ):
                failures.add(key)
        elif successful.get(owners[key]) == key:
            final[owners[key]] = (provider, call.kind == "backup" and key in failures)
    for pk in valid:
        provider, rescue = final.get(pk, (UNKNOWN, False))
        data["final"][provider] += 1
        if rescue:
            data["rescues"][provider] += 1


def observe_windows(data, start, end, batches):
    observations = list(
        QualityWindow.objects.filter(
            observed_at__gte=start, observed_at__lt=end
        ).order_by("observed_at")
    )
    times = [start, *(w.observed_at for w in observations), end]
    totals = data["totals"]
    if (
        not observations
        or any(w.status == "unavailable" for w in observations)
        or max(b - a for a, b in zip(times, times[1:])) > timedelta(minutes=16)
    ):
        totals["unknown_schedule"] += 1
    # Solo atribuir vencimientos observados, descartando estimaciones reemplazadas.
    expected = set()
    for w, following in zip(observations, times[2:]):
        if w.due and start <= w.due < end and w.due <= following:
            expected.add(w.due)
    totals["observed_due"] += len(expected)
    for due in expected:
        if not any(
            due - timedelta(minutes=1) <= b.started_at <= due + timedelta(minutes=15)
            for b in batches
        ):
            totals["missing"] += 1


def review_signals(valid, totals, start):
    groups = defaultdict(set)
    keys = {}
    for row in valid:
        row.inconsistent = False
        if not verified(row.scoring_snapshot):
            continue
        totals["verified"] += 1
        if row.scoring_snapshot["signals"]:
            totals["contradictions"] += 1
        limit = threshold(row)
        key = equivalent_key(row, limit)
        if key:
            keys[row.pk] = key
            groups[key].add(row.score_stars >= limit)
    if not keys:
        return
    # Compare against the preceding six days without recounting older analyses.
    previous = VacancyAnalysis.objects.filter(
        completed_at__gte=start - 6 * DAY, completed_at__lt=start,
        profile_revision_id__in={k[0] for k in groups},
        status="completed", is_provisional=False, score_stars__isnull=False,
    ).only("profile_revision_id", "matching_config_id", "score_breakdown", "score_stars", "scoring_snapshot")
    for row in previous.iterator(chunk_size=100):
        limit = threshold(row)
        key = equivalent_key(row, limit)
        if key in groups:
            groups[key].add(row.score_stars >= limit)
    for row in valid:
        if row.pk in keys and len(groups[keys[row.pk]]) > 1:
            row.inconsistent = True
            totals["inconsistent"] += 1


def measure(day):
    start = datetime.combine(day, time.min, ZONE)
    end = start + DAY
    data = {
        key: Counter()
        for key in (
            "totals",
            "cycles",
            "states",
            "stars",
            "groups",
            "attempts",
            "success",
            "final",
            "rescues",
            "errors",
        )
    }
    data["times"] = defaultdict(list)
    totals = data["totals"]
    auto = RefreshBatch.objects.filter(origin="automatic")
    batches = {
        b.pk: b
        for b in auto.filter(started_at__gte=start, started_at__lt=end).select_related(
            "quality_origin"
        )
    }
    totals["waiting"] = auto.filter(
        started_at=None, created_at__gte=start, created_at__lt=end
    ).count()
    observe_windows(data, start, end, batches.values())
    links = AnalysisSourceQuery.objects
    path = "source_query__refresh_work_items__batch"
    first = links.filter(
        analysis_id=OuterRef("pk"), enqueued_by_query=True, **{path + "__isnull": False}
    ).order_by("created_at", "pk", path + "_id")
    linked = links.filter(**{path + "__in": list(batches)}).values("analysis_id")
    rows = (
        VacancyAnalysis.objects.filter(pk__in=linked)
        .annotate(first_batch=Subquery(first.values(path + "_id")[:1]))
        .select_related("matching_config", "vacancy", "profile_revision")
    )
    ids, valid, incomplete, last = set(), [], set(), {}
    versions = defaultdict(Counter)
    for row in rows.defer(
        "vacancy__raw_data", "organized_description", "organized_content"
    ).iterator(chunk_size=100):
        if row.first_batch not in batches:
            totals["reused"] += 1
            continue
        ids.add(row.pk)
        key = row.first_batch
        cfg = row.matching_config
        origin = getattr(batches[key], "quality_origin", None)
        version = getattr(origin, "version", "") or UNKNOWN
        image = getattr(origin, "image", "") or UNKNOWN
        group = f"{version} · {image} · config {cfg.pk} · R{cfg.rubric_version} · P{cfg.prompt_version}"
        version_counts = versions[group]
        version_counts["total"] += 1
        if row.status in ("pending", "failed"):
            incomplete.add(key)
        if row.completed_at:
            last[key] = max(last.get(key, row.completed_at), row.completed_at)
        if row.status != "completed":
            data["states"][row.status] += 1
        elif row.is_provisional:
            data["states"]["provisional"] += 1
        elif row.score_stars is None or not row.completed_at:
            data["states"]["incompleto"] += 1
            incomplete.add(key)
        else:
            valid.append(row)
            version_counts["valid"] += 1
            if row.completed_at >= row.created_at:
                data["times"]["version:" + group].append(
                    round((row.completed_at - row.created_at).total_seconds() * 1000)
                )
            if threshold(row) is not None:
                version_counts["known"] += 1
                version_counts["high"] += int(row.score_stars >= threshold(row))
            data["states"]["definitiva"] += 1
            data["stars"][str(row.score_stars)] += 1
            limit = threshold(row)
            if limit is not None:
                totals["threshold"] += 1
                totals["recommended"] += int(row.score_stars >= limit)
            if row.completed_at >= row.created_at:
                data["times"]["latency"].append(
                    round((row.completed_at - row.created_at).total_seconds() * 1000)
                )
    for key, b in batches.items():
        data["cycles"][b.status] += 1
        if not b.finished_at or b.finished_at < b.started_at:
            incomplete.add(key)
            continue
        data["times"]["search"].append(
            round((b.finished_at - b.started_at).total_seconds() * 1000)
        )
        if key not in incomplete:
            finish = max(last.get(key, b.finished_at), b.finished_at)
            data["times"]["cycle"].append(
                round((finish - b.started_at).total_seconds() * 1000)
            )
    totals["new"] = len(ids)
    totals["open"] = len(incomplete) + totals["waiting"]
    for group, counts in versions.items():
        data["groups"][group] = counts["total"]
        for name in ("valid", "known", "high"):
            data.setdefault("group_" + name, Counter())[group] = counts[name]
    review_signals(valid, totals, start)
    data["magneto"], data["elempleo"], data["geography"] = Counter(), Counter(), Counter()
    for source, diagnostics in RefreshWorkItem.objects.filter(
        batch_id__in=batches
    ).values_list("source", "source_diagnostics"):
        for outcome, count in diagnostics.get("geography", {}).items():
            data["geography"][f"{source} · {outcome}"] += count
        key = {"magneto_co": "magneto", "elempleo_co": "elempleo"}.get(source)
        if key:
            for event in diagnostics.get("events", []):
                data[key][" · ".join(event[k] for k in ("phase", "location", "category"))] += 1
    transport(data, ids, {a.pk for a in valid})
    for values in data["times"].values():
        values.sort()
    return data, valid


@transaction.atomic
def close_day(day):
    report, _ = QualityDay.objects.select_for_update().get_or_create(
        day=day, formula=FORMULA
    )
    metrics, valid = measure(day)
    if report.metrics != metrics:
        report.revision += 1
        report.updated = timezone.now()
        report.partial = bool(metrics["totals"]["open"])
        report.metrics = metrics
        QualityRevision.objects.create(
            report=report,
            number=report.revision,
            published=report.updated,
            metrics=metrics,
        )
    report.checked_at = timezone.now()
    report.failed_at = None
    report.save()
    sample_cases(report, valid)
    flagged = [r.pk for r in valid if r.inconsistent]
    report.samples.filter(analysis_id__in=flagged, inconsistent=False).update(inconsistent=True)
    report.samples.filter(inconsistent=True).exclude(analysis_id__in=flagged).update(inconsistent=False)
    return report


@shared_task(name="operations.quality_watch", soft_time_limit=90, time_limit=120)
def quality_watch():
    if not settings.QUALITY_ENABLED:
        return
    now = timezone.now()
    local = now.astimezone(ZONE)
    plan = next_periodic_refresh_schedule(now=now)
    QualityWindow.objects.create(
        observed_at=now,
        status=plan["status"],
        due=plan.get("next_at"),
        interval=current_refresh_interval_minutes(),
    )
    first = (
        QualityWindow.objects.earliest("observed_at")
        .observed_at.astimezone(ZONE)
        .date()
    )
    end = local.date() - (DAY if local.hour >= 8 else 2 * DAY)
    days = QualityDay.objects.filter(formula=FORMULA, day__lte=end)
    known = set(days.values_list("day", flat=True))
    missing = [
        first + DAY * i
        for i in range((end - first).days + 1)
        if first + DAY * i not in known
    ]
    retry = days.filter(Q(partial=True) | Q(failed_at__isnull=False)).order_by(
        "checked_at", "day"
    )
    targets = missing[:2] + list(retry.values_list("day", flat=True)[:2])
    for day in dict.fromkeys(targets):
        try:
            close_day(day)
        except Exception:
            QualityDay.objects.update_or_create(
                day=day, formula=FORMULA, defaults={"failed_at": now, "checked_at": now}
            )
            LOG.warning("quality_close_failed day=%s", day)


def summarize(reports):
    combined = defaultdict(Counter)
    times = defaultdict(list)
    for report in reports:
        for name, values in report.metrics.items():
            if name == "times":
                for k, v in values.items():
                    times[k].extend(v)
            else:
                combined[name].update(values)
    t = combined["totals"]
    valid = combined["states"]["definitiva"]
    return {
        "magneto": combined["magneto"].most_common(),
        "elempleo": combined["elempleo"].most_common(),
        "geography": [(label.replace("computrabajo_co", "Computrabajo")
                       .replace("magneto_co", "Magneto").replace("elempleo_co", "El Empleo")
                       .replace("incompatible", "Excluidas").replace("compatible", "Compatibles")
                       .replace("pending_verification", "Pendientes de verificación")
                       .replace("unconfirmed", "Cobertura sin confirmar")
                       .replace("potential", "Potencialmente recuperadas"), count)
                      for label, count in sorted(combined["geography"].items())],
        "versions": [
            (
                label,
                total,
                combined["group_valid"][label],
                combined["group_high"][label],
                combined["group_known"][label],
                stats(times["version:" + label]),
            )
            for label, total in combined["groups"].items()
        ],
        "timings": [
            (label, stats(times[key]), denom - len(times[key]))
            for key, label, denom in (
                ("search", "Búsqueda", sum(combined["cycles"].values())),
                ("cycle", "Ciclo completo", sum(combined["cycles"].values())),
                ("latency", "Alta a resultado", valid),
                ("queue_ms", "Cola", valid),
                ("processing_ms", "Proceso", valid),
            )
        ],
        "cards": [
            ("Ciclos", sum(combined["cycles"].values())),
            ("Nuevos", t["new"]),
            ("Reutilizados", t["reused"]),
            ("Definitivos", valid),
            ("Ficha verificada", f"{t['verified']} / {valid}" if valid else "Sin datos"),
            ("Brechas por revisar", t["contradictions"] if t["verified"] else "Sin datos"),
            ("Decisiones dispares", t["inconsistent"] if t["verified"] else "Sin datos"),
            ("Provisionales", combined["states"]["provisional"]),
            (
                "Alcanzan el umbral",
                f"{t['recommended']} / {t['threshold']}"
                if t["threshold"]
                else "Sin datos",
            ),
            ("Sin inicio", t["waiting"]),
            ("Ventanas observadas", t["observed_due"]),
            ("Sin inicio cercano", t["missing"]),
            ("Días con horario incompleto", t["unknown_schedule"]),
            ("Intentos sin vínculo", t["unlinked"]),
            ("Tokens de entrada", t["input_tokens"]),
            ("Tokens de salida", t["output_tokens"]),
            (
                "Sin dato de entrada / salida",
                f"{t['input_tokens_missing']} / {t['output_tokens_missing']}",
            ),
        ],
        "stars": [(i / 2, combined["stars"][str(i / 2)]) for i in range(11)],
        "sections": [
            (label, list(combined[key].items()))
            for key, label in (
                ("cycles", "Búsquedas"),
                ("states", "Análisis"),
                ("final", "Proveedor final"),
                ("rescues", "Rescates confirmados"),
                ("errors", "Errores de puntuación"),
            )
        ],
        "routes": [
            (key, combined["success"][key], n)
            for key, n in combined["attempts"].items()
        ],
    }
