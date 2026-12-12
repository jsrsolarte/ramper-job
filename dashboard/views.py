from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, F, Max, OuterRef, Subquery
from decimal import Decimal, InvalidOperation
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from dashboard.models import VacancyAnalysisReport, VacancyAnalysisReportStatusEvent, VacancyFollowUp
from dashboard.score_distribution import build_score_summary
from dashboard.score_display import score_star_label, score_star_percent, score_star_threshold_label
from dashboard.services import (
    current_score_analyses,
    dashboard_follow_up_summary,
    discard_follow_up,
    mark_recommendations_reviewed,
)
from dashboard.time_format import publication_age, relative_age
from jobs.models import JobSourceStatus
from matching.models import AICallAttempt, HISTORICAL_RUBRIC_CRITERIA_V2, RUBRIC_CRITERIA, VacancyAnalysis
from operations.scheduling import next_periodic_refresh_schedule
from profiles.models import Profile
from profiles.locations import vacancy_location_eligibility, vacancy_location_is_eligible
from .forms import VacancyAnalysisReportForm


def _current_score_analyses(profile):
    return current_score_analyses(profile)


@login_required
def home(request):
    profile = Profile.objects.filter(owner=request.user).first()
    if profile:
        profile.min_score_star_threshold_label = score_star_threshold_label((profile.min_score_stars or 0) * 2)
    analyses = VacancyAnalysis.objects.none()
    score_summary = build_score_summary([])
    score_filter = None
    follow_up_counts = {status: 0 for status, _label in VacancyFollowUp.Status.choices}
    follow_up_status = request.GET.get("state", VacancyFollowUp.Status.PENDING)
    if follow_up_status not in VacancyFollowUp.Status.values:
        follow_up_status = VacancyFollowUp.Status.PENDING
    state_names = {
        VacancyFollowUp.Status.PENDING: "recomendadas",
        VacancyFollowUp.Status.DISCARDED: "descartadas",
        VacancyFollowUp.Status.APPLIED: "aplicadas",
        VacancyFollowUp.Status.IN_PROGRESS: "en proceso",
        VacancyFollowUp.Status.INTERVIEW: "en entrevista",
        VacancyFollowUp.Status.FINALIZED: "finalizadas",
    }
    if profile:
        requested_score_filter = request.GET.get("score_min", "")
        try:
            requested_value = request.GET.get("score_min", "all")
            requested_score_filter = None if requested_value in {"", "all"} else Decimal(requested_value)
            if requested_score_filter is not None and not Decimal("0") <= requested_score_filter <= Decimal("5"):
                requested_score_filter = None
        except (InvalidOperation, TypeError, ValueError):
            requested_score_filter = None
        score_filter = requested_score_filter
        score_filter_options = []
        analyses, revision, archived_vacancy_ids = _current_score_analyses(profile)
        user_reports = {
            report.analysis_id: report
            for report in VacancyAnalysisReport.objects.filter(profile=profile).order_by("created_at", "pk")
        }
        follow_up_counts, follow_ups = dashboard_follow_up_summary(profile, analyses)
        score_summary = build_score_summary(
            (analysis.score_stars for analysis in analyses),
            minimum_score=profile.min_score_stars or 0,
        )
        now = timezone.now()
        for analysis in analyses:
            analysis.user_report = user_reports.get(analysis.pk)
            follow_up = follow_ups.get(analysis.vacancy_id)
            analysis.follow_up_status = follow_up.status if follow_up else VacancyFollowUp.Status.PENDING
            analysis.follow_up_state_changed_at = (
                follow_up.state_changed_at if follow_up else analysis.completed_at
            )
            analysis.follow_up_label = dict(VacancyFollowUp.Status.choices)[analysis.follow_up_status]
            analysis.published_age, analysis.publication_absolute = publication_age(
                analysis.vacancy.published_at, analysis.vacancy.raw_data, now=now
            )
            analysis.analyzed_age = relative_age(analysis.completed_at, now=now)
            if follow_up and follow_up.state_changed_at:
                state_prefix = {
                    VacancyFollowUp.Status.PENDING: "Recomendación",
                    VacancyFollowUp.Status.DISCARDED: "Descartada",
                    VacancyFollowUp.Status.APPLIED: "Aplicada",
                    VacancyFollowUp.Status.IN_PROGRESS: "En proceso",
                    VacancyFollowUp.Status.INTERVIEW: "Entrevista",
                    VacancyFollowUp.Status.FINALIZED: "Finalizada",
                }[follow_up.status]
                analysis.state_age = relative_age(follow_up.state_changed_at, now=now)
                analysis.state_age_prefix = state_prefix
                analysis.state_changed_at = follow_up.state_changed_at
            next_statuses = {
                VacancyFollowUp.Status.PENDING: [(VacancyFollowUp.Status.APPLIED, "Marcar como aplicada")],
                VacancyFollowUp.Status.APPLIED: [
                    (VacancyFollowUp.Status.IN_PROGRESS, "Mover a en proceso"),
                    (VacancyFollowUp.Status.FINALIZED, "Finalizar proceso"),
                ],
                VacancyFollowUp.Status.IN_PROGRESS: [
                    (VacancyFollowUp.Status.INTERVIEW, "Mover a entrevista"),
                    (VacancyFollowUp.Status.FINALIZED, "Finalizar proceso"),
                ],
                VacancyFollowUp.Status.INTERVIEW: [
                    (VacancyFollowUp.Status.FINALIZED, "Finalizar proceso")
                ],
                VacancyFollowUp.Status.FINALIZED: [],
                VacancyFollowUp.Status.DISCARDED: [],
            }
            analysis.follow_up_actions = next_statuses[analysis.follow_up_status]
            analysis.can_discard = analysis.follow_up_status != VacancyFollowUp.Status.DISCARDED
        state_analyses = [analysis for analysis in analyses if analysis.follow_up_status == follow_up_status]
        available_scores = sorted({analysis.score_stars for analysis in state_analyses if analysis.score_stars is not None})
        if score_filter not in available_scores:
            score_filter = None
        score_filter_options = [{
            "value": "all", "label": "Todas", "percent": 0,
            "selected": score_filter is None,
        }]
        score_filter_options.extend({
            "value": format(score, "f").rstrip("0").rstrip(".") if "." in format(score, "f") else format(score, "f"),
            "label": score_star_label(Decimal(score) * 2),
            "percent": int(Decimal(score) * 20),
            "selected": score == score_filter,
        } for score in available_scores)
        analyses = [analysis for analysis in state_analyses if score_filter is None or analysis.score_stars == score_filter]
        if follow_up_status == VacancyFollowUp.Status.PENDING:
            analyses.sort(key=lambda analysis: (analysis.score, analysis.created_at, analysis.pk), reverse=True)
        else:
            analyses.sort(
                key=lambda analysis: (
                    analysis.follow_up_state_changed_at.timestamp()
                    if analysis.follow_up_state_changed_at else 0,
                    analysis.vacancy_id,
                    analysis.pk,
                ),
                reverse=True,
            )
        for analysis in analyses:
            vacancy = analysis.vacancy
            analysis.location_coverage_unconfirmed = (
                vacancy_location_eligibility(vacancy, analysis.profile_revision) == "unconfirmed"
            )
            analysis.score_star_percent = score_star_percent(analysis.score)
            analysis.score_star_label = score_star_label(analysis.score)
            details = (vacancy.raw_data or {}).get("details") or {}

            def clean(value):
                value = str(value or "").strip()
                if value.casefold().rstrip(".") in {"cop", "n/a", "no informado"}:
                    return ""
                if value.upper() in {
                    "CONTRACTOR", "FULL_TIME", "INTERNSHIP", "OTHER", "PART_TIME",
                    "PER_DIEM", "TEMPORARY", "UNKNOWN", "VOLUNTEER",
                }:
                    return ""
                return {
                    "PERMANENT": "Indefinido",
                    "MONTH": "Mensual",
                    "YEAR": "Anual",
                    "WEEK": "Semanal",
                    "DAY": "Diario",
                }.get(value.upper(), value)

            salary = clean(vacancy.salary) or clean(details.get("salary_text")) or clean(details.get("list_salary"))
            city = clean(details.get("city"))
            address = clean(details.get("address"))
            if city and address and city.casefold().strip(" .") == address.casefold().strip(" ."):
                address = ""
            location = " · ".join(filter(None, (city, address)))
            analysis.vacancy_facts = [
                ("Ubicación", location or clean(vacancy.location) or "No informada"),
                ("Salario", salary or "No informado"),
                ("Tipo de contrato", clean(vacancy.contract_type) or clean(details.get("contract_type")) or "No informado"),
                ("Modalidad", clean(details.get("modality") or (vacancy.raw_data or {}).get("listing_facts", {}).get("modality")) or "No informada"),
            ]
            for label, key in (
                ("Rango publicado", "list_salary"),
                ("Periodicidad", "salary_periodicity"),
                ("Área", "area"),
                ("Nivel educativo", "education"),
                ("Experiencia", "experience"),
                ("Horario", "schedule"),
                ("Vacantes", "vacancy_count"),
            ):
                value = clean(details.get(key))
                if value:
                    analysis.vacancy_facts.append((label, value))
            organized_content = dict(
                analysis.organization.content if analysis.organization_id and analysis.organization else {}
            )
            summary = clean(organized_content.get("summary"))
            analysis.dashboard_organized_content = {
                **organized_content,
                "summary": summary,
                **{
                    key: [value for value in (clean(item) for item in organized_content.get(key, [])) if value]
                    for key in ("keywords", "responsibilities", "requirements", "conditions")
                },
            }
            analysis.organization_status_label = dict(VacancyAnalysis.OrganizationStatus.choices).get(
                analysis.organization_status, "Pendiente"
            )
            status_labels = {
                "cumple": "Cumple",
                "parcial": "Parcial",
                "sin_evidencia": "Sin evidencia",
                "contradicho": "Contradicho",
                "no_aplica": "No aplica",
            }
            breakdown = analysis.score_breakdown or {}
            is_current_rubric = analysis.matching_config.rubric_version == 3
            rubric_criteria = RUBRIC_CRITERIA if is_current_rubric else HISTORICAL_RUBRIC_CRITERIA_V2
            analysis.rubric_details = [
                {
                    "label": definition["label"],
                    "score": breakdown.get(key, {}).get("score", 0),
                    "max_score": breakdown.get(key, {}).get(
                        "max_score",
                        Decimal(str(definition["max_score"])) / (2 if is_current_rubric else 1),
                    ),
                    "status": status_labels.get(breakdown.get(key, {}).get("status"), "Sin información"),
                    "evidence": breakdown.get(key, {}).get("evidence", ""),
                }
                for key, definition in rubric_criteria.items()
            ]
            analysis.critical_requirements = breakdown.get("critical_requirements", [])
            analysis.score_deductions = breakdown.get("deductions", [])
    pending_count = 0
    if profile:
        current_revision = profile.revisions.filter(version=profile.revision_number).first()
        latest_analysis = VacancyAnalysis.objects.filter(
            profile=OuterRef("profile"), profile_revision=OuterRef("profile_revision"),
            vacancy=OuterRef("vacancy"),
        ).order_by("-created_at", "-pk").values("pk")[:1]
        pending = VacancyAnalysis.objects.filter(
            profile=profile, status__in=[VacancyAnalysis.Status.PENDING, VacancyAnalysis.Status.FAILED],
        ).annotate(latest_id=Subquery(latest_analysis)).filter(pk=F("latest_id")).select_related("vacancy", "profile_revision")
        if current_revision:
            pending_count = len({
                analysis.vacancy_id
                for analysis in pending
                if analysis.profile_revision_id == current_revision.pk
                and vacancy_location_is_eligible(analysis.vacancy, current_revision)
            })
    page = Paginator(analyses, 20).get_page(request.GET.get("page"))
    page_query = request.GET.copy()
    page_query.pop("page", None)
    page_navigation = []
    previous_page_query = next_page_query = ""
    if page.has_other_pages():
        if page.has_previous():
            previous_query = page_query.copy()
            previous_query["page"] = page.previous_page_number()
            previous_page_query = previous_query.urlencode()
        if page.has_next():
            next_query = page_query.copy()
            next_query["page"] = page.next_page_number()
            next_page_query = next_query.urlencode()
        for item in page.paginator.get_elided_page_range(
            number=page.number, on_each_side=1, on_ends=1
        ):
            if item == page.paginator.ELLIPSIS:
                page_navigation.append({"ellipsis": True})
                continue
            query = page_query.copy()
            query["page"] = item
            page_navigation.append({
                "number": item,
                "current": item == page.number,
                "querystring": query.urlencode(),
            })
    unavailable_sources = JobSourceStatus.objects.filter(available=False).exclude(status_message="")
    return render(
        request,
        "dashboard/home.html",
        {
            "profile": profile,
            "analyses": page,
            "page_navigation": page_navigation,
            "previous_page_query": previous_page_query,
            "next_page_query": next_page_query,
            "pending_count": pending_count,
            "score_distribution": score_summary["bands"],
            "score_distribution_sample_size": score_summary["sample_size"],
            "score_distribution_maximum_count": score_summary["maximum_count"],
            "score_recommended_min": score_summary["suggested_score"],
            "score_recommended_percent": score_star_percent(Decimal(score_summary["suggested_score"]) * 2) if score_summary["suggested_score"] is not None else 0,
            "score_recommended_count": score_summary["suggested_count"],
            "score_recommendation_below_profile": score_summary["suggestion_below_profile"],
            "unavailable_sources": unavailable_sources,
            "automatic_refresh_schedule": next_periodic_refresh_schedule(),
        "score_filter": score_filter,
        "score_filter_value": score_filter if score_filter is not None else "all",
        "score_filter_options": score_filter_options if profile else [],
            "score_filter_star_percent": int((score_filter if score_filter is not None else 0) * 20),
            "score_filter_star_label": score_star_threshold_label((score_filter or 0) * 2),
            "follow_up_choices": VacancyFollowUp.Status.choices,
            "follow_up_status": follow_up_status,
        "follow_up_state_name": state_names[follow_up_status],
            "active_tab": (
                "recommendations"
                if follow_up_status == VacancyFollowUp.Status.PENDING
                else follow_up_status
            ),
            "follow_up_counts": follow_up_counts,
            "follow_up_empty_title": f"No hay vacantes {state_names[follow_up_status]}",
        },
    )


@login_required
def report_analysis(request, analysis_id):
    profile = get_object_or_404(Profile, owner=request.user)
    analysis = get_object_or_404(
        VacancyAnalysis.objects.select_related("vacancy", "matching_config"),
        pk=analysis_id, profile=profile, status=VacancyAnalysis.Status.COMPLETED,
    )
    report = VacancyAnalysisReport.objects.filter(profile=profile, analysis=analysis).order_by("-created_at").first()
    editing_pending = report is not None and report.status == VacancyAnalysisReport.Status.PENDING
    editable = report is None or report.status != VacancyAnalysisReport.Status.IN_REVIEW
    if request.method == "POST":
        if not editable:
            messages.info(request, "El reporte ya está en revisión y no se puede editar.")
            return redirect("dashboard:home")
        form = VacancyAnalysisReportForm(request.POST, instance=report if editing_pending else None)
        if form.is_valid():
            saved_report = form.save(commit=False)
            saved_report.profile = profile
            saved_report.analysis = analysis
            saved_report.capture_analysis_context(analysis)
            try:
                saved_report.clean()
                saved_report.save()
            except IntegrityError:
                messages.info(request, "Ya existe un reporte activo para este análisis.")
                return redirect("dashboard:home")
            if not editing_pending:
                VacancyAnalysisReportStatusEvent.objects.create(
                    report=saved_report, from_status="",
                    to_status=saved_report.status, changed_by=request.user,
                )
            messages.success(request, "Recibimos tu reporte de calificación.")
            return redirect("dashboard:home")
    else:
        form = VacancyAnalysisReportForm(instance=report if editing_pending else None)
    return render(request, "dashboard/report_analysis.html", {
        "analysis": analysis, "report": report, "form": form, "editable": editable,
    })


@login_required
def analysis(request):
    profile = Profile.objects.filter(owner=request.user).first()
    if profile:
        profile.min_score_star_threshold_label = score_star_threshold_label((profile.min_score_stars or 0) * 2)
    score_analyses, _revision, _archived_vacancy_ids = _current_score_analyses(profile)
    score_summary = build_score_summary(
        (analysis.score_stars for analysis in score_analyses),
        minimum_score=(profile.min_score_stars or 0) if profile else 0,
    )
    return render(
        request,
        "dashboard/analysis.html",
        {
            "profile": profile,
            "active_tab": "analysis",
            "score_distribution": score_summary["bands"],
            "score_distribution_sample_size": score_summary["sample_size"],
            "score_recommended_min": score_summary["suggested_score"],
            "score_recommended_count": score_summary["suggested_count"],
            "score_recommendation_below_profile": score_summary["suggestion_below_profile"],
        },
    )


@login_required
def pending(request):
    profile = Profile.objects.filter(owner=request.user).first()
    analyses = []
    follow_up_counts = {status: 0 for status, _label in VacancyFollowUp.Status.choices}
    if profile:
        revision = profile.revisions.filter(version=profile.revision_number).first()
        if revision:
            latest_result = VacancyAnalysis.objects.filter(
                profile=OuterRef("profile"),
                vacancy=OuterRef("vacancy"),
                status=VacancyAnalysis.Status.COMPLETED,
            ).order_by("-completed_at", "-created_at", "-pk").values("pk")[:1]
            completed = VacancyAnalysis.objects.filter(
                profile=profile,
                status=VacancyAnalysis.Status.COMPLETED,
                score_stars__isnull=False,
            ).exclude(score_breakdown={}).annotate(latest_result_id=Subquery(latest_result))
            completed = completed.filter(pk=F("latest_result_id")).select_related("vacancy")
            follow_up_statuses = {
                follow_up.vacancy_id: follow_up.status
                for follow_up in VacancyFollowUp.objects.filter(
                    profile=profile,
                    vacancy_id__in=completed.values("vacancy_id"),
                    archived_at__isnull=True,
                )
            }
            archived_vacancy_ids = set(VacancyFollowUp.objects.filter(
                profile=profile,
                vacancy_id__in=completed.values("vacancy_id"),
                archived_at__isnull=False,
            ).values_list("vacancy_id", flat=True))
            for analysis in completed:
                if analysis.vacancy_id not in archived_vacancy_ids:
                    status = follow_up_statuses.get(analysis.vacancy_id, VacancyFollowUp.Status.PENDING)
                    follow_up_counts[status] += 1
            latest_pending = VacancyAnalysis.objects.filter(
                profile=OuterRef("profile"),
                profile_revision=OuterRef("profile_revision"),
                vacancy=OuterRef("vacancy"),
            ).order_by("-created_at", "-pk").values("pk")[:1]
            candidates = VacancyAnalysis.objects.filter(
                profile=profile,
                profile_revision=revision,
                status__in=[VacancyAnalysis.Status.PENDING, VacancyAnalysis.Status.FAILED],
            ).annotate(
                latest_pending_id=Subquery(latest_pending),
                has_completed=Exists(VacancyAnalysis.objects.filter(
                    profile=OuterRef("profile"), vacancy=OuterRef("vacancy"),
                    status=VacancyAnalysis.Status.COMPLETED,
                )),
            ).filter(has_completed=False)
            candidates = candidates.filter(pk=F("latest_pending_id")).select_related("vacancy")
            analyses = [
                analysis
                for analysis in candidates.order_by("-created_at", "-pk")
                if vacancy_location_is_eligible(analysis.vacancy, revision)
            ]
            failed_attempts = {
                row["analysis__vacancy_id"]: row["count"]
                for row in AICallAttempt.objects.filter(
                    analysis__profile=profile,
                    analysis__vacancy_id__in=[item.vacancy_id for item in analyses],
                    stage=AICallAttempt.Stage.SCORING,
                    outcome__in=[AICallAttempt.Outcome.FAILED, AICallAttempt.Outcome.RETRYING],
                ).values("analysis__vacancy_id").annotate(count=Count("pk"))
            }
            latest_attempts = {
                row["analysis_id"]: row["last_attempt_at"]
                for row in AICallAttempt.objects.filter(
                    analysis_id__in=[item.pk for item in analyses],
                    stage=AICallAttempt.Stage.SCORING,
                ).values("analysis_id").annotate(last_attempt_at=Max("created_at"))
            }
            for analysis in analyses:
                analysis.failed_attempt_count = failed_attempts.get(analysis.vacancy_id, 0)
                analysis.last_attempt_at = latest_attempts.get(analysis.pk)
                vacancy = analysis.vacancy
                analysis.location_coverage_unconfirmed = (
                    vacancy_location_eligibility(vacancy, analysis.profile_revision) == "unconfirmed"
                )
                details = (vacancy.raw_data or {}).get("details") or {}
                analysis.pending_fields = [
                    (label, value)
                    for label, value in (
                        ("Ubicación", vacancy.location or details.get("city")),
                        ("Salario", vacancy.salary or details.get("salary_text") or details.get("list_salary")),
                        ("Tipo de contrato", vacancy.contract_type or details.get("contract_type")),
                    )
                    if value and str(value).strip()
                ]
    return render(
        request,
        "dashboard/pending.html",
        {
            "profile": profile,
            "pending_analyses": analyses,
            "pending_count": len(analyses),
            "follow_up_counts": follow_up_counts,
            "active_tab": "pending",
        },
    )


@login_required
@require_POST
@transaction.atomic
def update_follow_up(request, vacancy_id):
    profile = Profile.objects.select_for_update().filter(owner=request.user).first()
    if not profile:
        return HttpResponseBadRequest("No hay un perfil asociado a esta cuenta.")

    status = request.POST.get("status", "")
    if status not in VacancyFollowUp.Status.values and status != "restore":
        return HttpResponseBadRequest("El estado de seguimiento no es válido.")

    analysis = get_object_or_404(
        VacancyAnalysis.objects.filter(
            profile=profile,
            status=VacancyAnalysis.Status.COMPLETED,
            score_stars__isnull=False,
        )
        .exclude(score_breakdown={})
        .filter(
            pk=Subquery(
                VacancyAnalysis.objects.filter(
                    profile=OuterRef("profile"),
                    vacancy=OuterRef("vacancy"),
                    status=VacancyAnalysis.Status.COMPLETED,
                ).order_by("-completed_at", "-created_at", "-pk").values("pk")[:1]
            )
        )
        .select_related("vacancy"),
        vacancy_id=vacancy_id,
    )
    follow_up = VacancyFollowUp.objects.filter(profile=profile, vacancy=analysis.vacancy).first()
    current_status = follow_up.status if follow_up else VacancyFollowUp.Status.PENDING
    if status == VacancyFollowUp.Status.DISCARDED:
        follow_up, _changed = discard_follow_up(profile, analysis.vacancy)
        target_status = VacancyFollowUp.Status.DISCARDED
    elif status == "restore":
        if follow_up is None or current_status != VacancyFollowUp.Status.DISCARDED:
            return HttpResponseBadRequest("Solo se pueden restaurar vacantes descartadas.")
        target_status = follow_up.previous_status
        if target_status not in VacancyFollowUp.Status.values or target_status == VacancyFollowUp.Status.DISCARDED:
            target_status = VacancyFollowUp.Status.PENDING
        follow_up.status = target_status
        follow_up.state_changed_at = timezone.now()
        follow_up.save(update_fields=["status", "state_changed_at", "updated_at"])
        if target_status == VacancyFollowUp.Status.PENDING:
            from dashboard.services import register_recommendation_event

            register_recommendation_event(profile, analysis.vacancy)
    else:
        allowed_next_statuses = {
            VacancyFollowUp.Status.PENDING: {VacancyFollowUp.Status.APPLIED},
            VacancyFollowUp.Status.APPLIED: {
                VacancyFollowUp.Status.IN_PROGRESS,
                VacancyFollowUp.Status.FINALIZED,
            },
            VacancyFollowUp.Status.IN_PROGRESS: {
                VacancyFollowUp.Status.INTERVIEW,
                VacancyFollowUp.Status.FINALIZED,
            },
            VacancyFollowUp.Status.INTERVIEW: {VacancyFollowUp.Status.FINALIZED},
            VacancyFollowUp.Status.FINALIZED: set(),
            VacancyFollowUp.Status.DISCARDED: set(),
        }
        if status != current_status and status not in allowed_next_statuses[current_status]:
            return HttpResponseBadRequest("La vacante solo puede avanzar a la siguiente etapa permitida.")
        target_status = current_status if status == current_status else status
        if follow_up is None:
            follow_up = VacancyFollowUp.objects.create(
                profile=profile,
                vacancy=analysis.vacancy,
                status=target_status,
            )
        elif target_status != current_status:
            follow_up.status = target_status
            follow_up.state_changed_at = timezone.now()
            follow_up.save(update_fields=["status", "state_changed_at", "updated_at"])
    messages.success(request, "Se actualizó el seguimiento de la vacante.")
    return redirect(f"/?state={target_status}")


@login_required
@require_POST
@transaction.atomic
def mark_recommendations_reviewed_view(request):
    profile = Profile.objects.filter(owner=request.user).first()
    if not profile:
        return HttpResponseBadRequest("No hay un perfil asociado a esta cuenta.")
    try:
        cutoff = int(request.POST.get("cutoff", ""))
    except (TypeError, ValueError):
        return HttpResponseBadRequest("El corte de novedades no es válido.")
    mark_recommendations_reviewed(profile, cutoff)
    return redirect("dashboard:home")
