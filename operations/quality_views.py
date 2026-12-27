from collections import Counter
from datetime import date, timedelta

from django.conf import settings
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from matching.audit import verified

from .decorators import platform_admin_required
from .models import QualityDay, QualitySample
from .quality import FORMULA, changed, summarize

SIGNALS = (
    "Sin señal",
    "Contradicción",
    "Sobrecalificación",
    "Inconsistencia",
    "Brecha repetida",
)
VERDICTS = (
    "Correcta",
    "Error explicativo",
    "Falso positivo",
    "Falso negativo",
    "Incierta",
)


@platform_admin_required
@never_cache
@require_http_methods(["GET", "POST"])
def health(request):
    if not settings.QUALITY_ENABLED:
        raise Http404
    days = QualityDay.objects.filter(formula=FORMULA).order_by("-day")
    recent = days.first()
    try:
        end = (
            date.fromisoformat(request.GET["day"])
            if request.GET.get("day")
            else (recent.day if recent else timezone.localdate())
        )
        span = 7 if request.GET.get("span") == "7" else 1
        selected = list(days.filter(day__range=(end - timedelta(days=span - 1), end)))
    except (ValueError, OverflowError):
        return HttpResponseBadRequest()
    rows = (
        QualitySample.objects.filter(report__in=selected)
        .select_related("analysis__vacancy", "analysis__profile_revision")
        .order_by("-report__day", "pk")
    )
    if request.method == "POST":
        verdict, signal = request.POST.get("verdict"), request.POST.get("signal")
        if (
            verdict not in VERDICTS
            or signal not in SIGNALS
            or not request.POST.get("sample", "").isdecimal()
            or len(request.POST["sample"]) > 18
        ):
            return HttpResponseBadRequest()
        with transaction.atomic():
            sample = get_object_or_404(
                rows.select_for_update(), pk=request.POST["sample"]
            )
            if (
                changed(sample)
                and verdict != "Incierta"
                or verdict == "Falso positivo"
                and sample.group != "recomendada"
                or verdict == "Falso negativo"
                and sample.group not in ("baja", "cercana")
            ):
                return HttpResponseBadRequest("Decisión incompatible con la evidencia.")
            sample.signal, sample.verdict, sample.reviewed_at = (
                signal,
                verdict,
                timezone.now(),
            )
            sample.save()
        return redirect(reverse("operations:quality") + f"?day={end}&span={span}")
    counts = Counter()
    for sample in rows:
        sample.outdated = changed(sample)
        snapshot = sample.analysis.scoring_snapshot
        sample.historical = snapshot["vacancy"] if verified(snapshot) else None
        if sample.outdated or sample.verdict == "Incierta":
            counts["uncertain"] += 1
        elif sample.verdict:
            counts["reviewed"] += 1
            if sample.group != "desconocido":
                counts["high" if sample.group == "recomendada" else "low"] += 1
            counts[sample.verdict] += 1
    summary = summarize(selected)
    return render(
        request,
        "operations/quality.html",
        {
            "coverage": sum(bool(r.updated) for r in selected),
            "maximum": max([1] + [v for _, v in summary["stars"]]),
            "reports": selected,
            "last": days.filter(updated__isnull=False).first(),
            "end": end,
            "span": span,
            "samples": rows,
            "signals": SIGNALS,
            "verdicts": VERDICTS,
            "reviews": [
                ("Concluyentes", counts["reviewed"]),
                ("Inciertas", counts["uncertain"]),
                ("Errores explicativos", counts["Error explicativo"]),
                (
                    "Falsos positivos",
                    f"{counts['Falso positivo']} / {counts['high']}"
                    if counts["high"]
                    else "Sin datos",
                ),
                (
                    "Falsos negativos",
                    f"{counts['Falso negativo']} / {counts['low']}"
                    if counts["low"]
                    else "Sin datos",
                ),
            ],
            **summary,
        },
    )
