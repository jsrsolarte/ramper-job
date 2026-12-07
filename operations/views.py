import hashlib
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib import admin
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F, Max, OuterRef, Q, Subquery, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from jobs.models import JobSourceStatus, ManualVacancySubmission
from jobs.tasks import process_manual_vacancy_submission
from matching.models import AICallAttempt, AIHTTPCall, VacancyAnalysis
from profiles.models import Profile

from .decorators import platform_admin_required
from .forms import (
    ApplicantCreationForm,
    InvitationAcceptanceForm,
    InvitationEmailForm,
    ManualVacancySubmissionForm,
)
from .models import (
    ApplicantActivity,
    AdminAuditEvent,
    AutomaticSearchScheduleChange,
    AdminCommandRun,
    OperationalParameterChange,
    OperationalRun,
    OperationalAlertSubscription,
    OperationalIncident,
    VacancyCleanupOperation,
    VacancyDataGeneration,
    VacancyDataCoverage,
    RefreshWorkItem,
    UserInvitation,
)
from .parameters import (
    AUTO_DISCARD_DAYS_KEY,
    DEFAULT_AUTO_DISCARD_DAYS,
    DEFAULT_FOLLOW_UP_ARCHIVE_DAYS,
    FOLLOW_UP_ARCHIVE_DAYS_KEY,
    MAX_RETENTION_DAYS,
    MAX_REFRESH_MINUTES,
    MIN_RETENTION_DAYS,
    MIN_REFRESH_MINUTES,
    REFRESH_INTERVAL_KEY,
    current_auto_discard_days,
    current_follow_up_archive_days,
    current_refresh_interval_minutes,
    initial_refresh_interval_minutes,
    processing_is_paused,
    reset_refresh_interval,
    save_parameter,
    set_processing_paused,
    save_refresh_interval,
    automatic_search_schedule,
    save_automatic_search_schedule,
)
from .platform_statistics import build_platform_statistics
from .scheduling import next_periodic_refresh_schedule
from .user_statistics import build_applicant_statistics

PERIODS = {"24h": ("24 horas", timedelta(hours=24)), "7d": ("7 días", timedelta(days=7)), "30d": ("30 días", timedelta(days=30))}
ALLOWED_COMMANDS = {"refresh_sources": "Actualizar fuentes ahora"}
logger = logging.getLogger(__name__)


@platform_admin_required
def admin_center(request):
    if request.method == "POST":
        action = request.POST.get("processing_action")
        if action not in {"pause", "resume"}:
            messages.error(request, "La acción solicitada no es válida.")
        else:
            paused = action == "pause"
            previous = set_processing_paused(actor=request.user, paused=paused)
            if previous == paused:
                messages.info(request, "El procesamiento ya estaba en ese estado.")
            else:
                messages.success(
                    request,
                    "Se pausó la búsqueda y el análisis de vacantes." if paused
                    else "Se reanudó la búsqueda y el análisis de vacantes.",
                )
        return redirect("operations:admin_center")
    from .alerts import operational_alert_health
    alert_subscriptions = OperationalAlertSubscription.objects.filter(user=request.user, active=True).count()
    return render(request, "operations/admin_center.html", {
        "applicant_count": get_user_model().objects.filter(is_superuser=False, is_staff=False).count(),
        "processing_paused": processing_is_paused(),
        "automatic_refresh_schedule": next_periodic_refresh_schedule(),
        "operational_alert_health": operational_alert_health(),
        "operational_incidents": OperationalIncident.objects.filter(
            status__in=(OperationalIncident.Status.OPEN, OperationalIncident.Status.ACKNOWLEDGED),
        )[:20],
        "recovered_incidents": OperationalIncident.objects.filter(
            status=OperationalIncident.Status.RECOVERED,
        )[:10],
        "operational_alert_subscription_count": alert_subscriptions,
        "push_vapid_public_key": settings.PUSH_VAPID_PUBLIC_KEY,
    })


@platform_admin_required
@require_POST
def acknowledge_operational_incident(request, incident_id):
    incident = get_object_or_404(OperationalIncident, pk=incident_id)
    if incident.status == OperationalIncident.Status.OPEN:
        incident.status = OperationalIncident.Status.ACKNOWLEDGED
        incident.acknowledged_by = request.user
        incident.acknowledged_at = timezone.now()
        incident.save(update_fields=("status", "acknowledged_by", "acknowledged_at", "updated_at"))
    return redirect("operations:admin_center")


@platform_admin_required
@require_POST
def operational_alert_push_subscription(request):
    from .alerts import parse_push_request, push_endpoint_digest, valid_push_endpoint

    payload = parse_push_request(request.body)
    if payload is None:
        return JsonResponse({"error": "invalid_request"}, status=400)
    subscription = payload.get("subscription")
    subscription = subscription if isinstance(subscription, dict) else {}
    endpoint = valid_push_endpoint(subscription.get("endpoint"))
    if not endpoint:
        return JsonResponse({"error": "invalid_endpoint"}, status=400)
    digest = push_endpoint_digest(endpoint)
    if not payload.get("enabled"):
        OperationalAlertSubscription.objects.filter(
            user=request.user, endpoint_digest=digest,
        ).update(active=False)
        return JsonResponse({"active": False})
    sub = subscription
    keys = sub.get("keys") or {}
    p256dh, auth = str(keys.get("p256dh") or ""), str(keys.get("auth") or "")
    if len(p256dh) > 256 or len(auth) > 256 or not p256dh or not auth:
        return JsonResponse({"error": "invalid_keys"}, status=400)
    latest_incident_id = OperationalIncident.objects.aggregate(value=Max("pk"))["value"] or 0
    with transaction.atomic():
        row, created = OperationalAlertSubscription.objects.select_for_update().get_or_create(
            endpoint_digest=digest,
            defaults={"user": request.user, "active": False},
        )
        if row.user_id != request.user.pk:
            return JsonResponse({"error": "endpoint_in_use"}, status=409)
        row.endpoint = endpoint
        row.p256dh_key = p256dh
        row.auth_key = auth
        row.active = True
        row.consented_at = timezone.now()
        if created:
            row.last_notified_incident_id = latest_incident_id
        row.save()
    return JsonResponse({"active": True})


@platform_admin_required
def vacancy_cleanup(request):
    from .vacancy_cleanup import (
        CleanupError,
        cleanup_preview_counts,
        issue_cleanup_confirmation,
        start_vacancy_cleanup,
    )

    if request.method == "POST":
        if request.POST.get("confirmation_phrase", "").strip() != "ELIMINAR VACANTES":
            messages.error(request, "Escribe exactamente ELIMINAR VACANTES para confirmar.")
            return redirect("operations:vacancy_cleanup")
        try:
            operation = start_vacancy_cleanup(
                actor=request.user, token=request.POST.get("confirmation_token", ""),
            )
        except CleanupError as exc:
            descriptions = {
                "confirmation_expired": "La confirmación venció. Revisa de nuevo la vista previa.",
                "preview_changed": "Los datos cambiaron desde la vista previa. Revisa y confirma de nuevo.",
                "confirmation_used": "Esta confirmación ya fue usada.",
                "cleanup_active": "Ya hay una limpieza en curso o pendiente de recuperación.",
                "dispatch_failed": "No se pudo iniciar la tarea. El sistema permanece pausado para recuperación.",
            }
            messages.error(request, descriptions.get(exc.code, "No se pudo iniciar la operación."))
            return redirect("operations:vacancy_cleanup")
        messages.warning(request, f"Limpieza {operation.pk} en cola. El procesamiento queda pausado hasta validar que no haya trabajo activo.")
        return redirect("operations:vacancy_cleanup")

    counts = cleanup_preview_counts()
    active_operation = VacancyDataGeneration.objects.filter(pk=1, cleanup_active=True).select_related(
        "active_operation",
    ).first()
    return render(request, "operations/vacancy_cleanup.html", {
        "counts": counts,
        "has_cleanup_data": any(counts.values()),
        "confirmation_token": issue_cleanup_confirmation(counts),
        "active_operation": active_operation.active_operation if active_operation else None,
        "operations": VacancyCleanupOperation.objects.select_related("requested_by")[:10],
        "backup_configured": False,
    })


@platform_admin_required
@require_POST
def retry_vacancy_cleanup(request, operation_id):
    operation = get_object_or_404(VacancyCleanupOperation, pk=operation_id)
    control = VacancyDataGeneration.objects.filter(pk=1, cleanup_active=True, active_operation=operation).first()
    if control is None or operation.status == VacancyCleanupOperation.Status.COMPLETED:
        messages.error(request, "La operación no está disponible para recuperación.")
        return redirect("operations:vacancy_cleanup")
    operation.status = VacancyCleanupOperation.Status.QUEUED
    operation.attempt_count = 0
    operation.error_category = ""
    operation.save(update_fields=("status", "attempt_count", "error_category"))
    from .tasks import execute_vacancy_cleanup_task

    execute_vacancy_cleanup_task.delay(operation.pk)
    messages.warning(request, "Se reintentará la limpieza. El procesamiento permanece pausado.")
    return redirect("operations:vacancy_cleanup")


@login_required
@require_GET
@never_cache
def schedule_status(request):
    """Read-only schedule status for authenticated applicant dashboards."""
    schedule = next_periodic_refresh_schedule()
    schedule.pop("last_started_at", None)
    return JsonResponse(_schedule_json(schedule))


@platform_admin_required
@require_GET
@never_cache
def admin_schedule_status(request):
    """Read-only schedule status, including the last cycle start, for admins."""
    return JsonResponse(_schedule_json(next_periodic_refresh_schedule()))


def _schedule_json(schedule):
    return {
        key: value.isoformat() if hasattr(value, "isoformat") else value
        for key, value in schedule.items()
    }


@platform_admin_required
def manual_vacancies(request):
    if request.method == "POST":
        if processing_is_paused():
            messages.error(request, "El procesamiento está pausado. Reanúdalo desde el centro de administración antes de registrar una vacante.")
            return redirect("operations:manual_vacancies")
        form = ManualVacancySubmissionForm(request.POST)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.submitted_by = request.user
            submission.save()
            try:
                process_manual_vacancy_submission.delay(submission.pk)
            except Exception as exc:
                submission.status = ManualVacancySubmission.Status.FAILED
                submission.result_message = "No fue posible poner el registro en cola. Puedes volver a intentarlo."
                submission.save(update_fields=("status", "result_message", "updated_at"))
                logger.error(
                    "manual_vacancy_dispatch_failed submission_id=%s exception_type=%s",
                    submission.pk,
                    type(exc).__name__,
                )
                messages.error(request, submission.result_message)
            else:
                messages.success(request, "Vacante recibida. El procesamiento continuará en segundo plano.")
            return redirect("operations:manual_vacancies")
    else:
        form = ManualVacancySubmissionForm()
    return render(request, "operations/manual_vacancies.html", {
        "form": form,
        "processing_paused": processing_is_paused(),
        "submissions": ManualVacancySubmission.objects.select_related(
            "submitted_by", "vacancy",
        )[:25],
    })


@platform_admin_required
def platform_statistics(request):
    period = request.GET.get("period", "30d")
    return render(request, "operations/platform_statistics.html", build_platform_statistics(period=period))


@platform_admin_required
def users(request):
    User = get_user_model()
    latest_status_action = AdminAuditEvent.objects.filter(
        target_id=OuterRef("pk"),
        action__in=(
            AdminAuditEvent.Action.ACCOUNT_DEACTIVATED,
            AdminAuditEvent.Action.ACCOUNT_AUTO_DEACTIVATED,
            AdminAuditEvent.Action.ACCOUNT_REACTIVATED,
        ),
    ).order_by("-created_at").values("action")[:1]
    accounts = User.objects.filter(is_superuser=False, is_staff=False).annotate(
        latest_status_action=Subquery(latest_status_action),
    ).order_by("username")
    return render(request, "operations/users.html", {
        "accounts": accounts,
        "invitations": UserInvitation.objects.select_related("created_by")[:30],
        "now": timezone.now(),
        "audit_events": AdminAuditEvent.objects.select_related("actor", "target")[:30],
    })


@platform_admin_required
def applicant_statistics(request, user_id):
    User = get_user_model()
    account = User.objects.filter(
        pk=user_id,
        is_active=True,
        is_staff=False,
        is_superuser=False,
    ).first()
    if account is None:
        response = render(request, "operations/user_statistics.html", {
            "unavailable": True,
        }, status=404)
    else:
        profile = Profile.objects.filter(owner=account).first()
        response = render(request, "operations/user_statistics.html", {
            "unavailable": False,
            "account": account,
            "profile": profile,
            "statistics": build_applicant_statistics(profile),
        })
    response["Cache-Control"] = "private, no-store"
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@platform_admin_required
def create_invitation(request):
    if request.method != "POST":
        return redirect("operations:users")
    form = InvitationEmailForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Escribe un correo válido para generar la invitación.")
        return redirect("operations:users")

    email = form.cleaned_data["email"].strip()
    raw_token = secrets.token_urlsafe(32)
    now = timezone.now()
    with transaction.atomic():
        # Serialize invitation replacement even when no previous invitation exists yet.
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        previous_invitations = list(UserInvitation.objects.select_for_update().filter(
            email__iexact=email, used_at__isnull=True, revoked_at__isnull=True,
        ))
        UserInvitation.objects.filter(pk__in=[item.pk for item in previous_invitations]).update(revoked_at=now)
        for previous in previous_invitations:
            AdminAuditEvent.objects.create(
                actor=request.user,
                action=AdminAuditEvent.Action.INVITATION_REVOKED,
                invitation=previous,
                invitation_email=previous.email,
            )
        invitation = UserInvitation.objects.create(
            email=email,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            created_by=request.user,
            expires_at=now + timedelta(days=7),
        )
        AdminAuditEvent.objects.create(
            actor=request.user,
            action=AdminAuditEvent.Action.INVITATION_CREATED,
            invitation=invitation,
            invitation_email=email,
        )

    invitation_url = request.build_absolute_uri(reverse("invitation_accept")) + f"#{raw_token}"
    response = render(request, "operations/invitation_link.html", {
        "invitation": invitation,
        "invitation_url": invitation_url,
    })
    response["Cache-Control"] = "private, no-store"
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@platform_admin_required
def revoke_invitation(request, invitation_id):
    if request.method != "POST":
        return redirect("operations:users")
    with transaction.atomic():
        invitation = get_object_or_404(UserInvitation.objects.select_for_update(), pk=invitation_id)
        if invitation.is_pending():
            invitation.revoked_at = timezone.now()
            invitation.save(update_fields=("revoked_at",))
            AdminAuditEvent.objects.create(
                actor=request.user,
                action=AdminAuditEvent.Action.INVITATION_REVOKED,
                invitation=invitation,
                invitation_email=invitation.email,
            )
            revoked = True
        else:
            revoked = False
    if revoked:
        messages.success(request, "Se revocó la invitación.")
    else:
        messages.info(request, "La invitación ya no está pendiente.")
    return redirect("operations:users")


def _invitation_for_token(raw_token):
    if not raw_token or len(raw_token) > 128:
        return None
    digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    invitation = UserInvitation.objects.filter(token_hash=digest).first()
    return invitation if invitation and invitation.is_pending() else None


def invitation_accept(request):
    if request.method == "GET":
        response = render(request, "operations/invitation_accept.html", {
            "acceptance_form": InvitationAcceptanceForm(),
            "acceptance_url": reverse("invitation_accept"),
            "validation_url": reverse("invitation_validate"),
        })
        response["Cache-Control"] = "private, no-store"
        # HTTPS POST forms need a same-origin Referer when browsers omit Origin.
        # The invitation secret is in the URL fragment, which is never sent in Referer.
        response["Referrer-Policy"] = "same-origin"
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response

    raw_token = request.POST.get("token", "")
    invitation = _invitation_for_token(raw_token)
    if invitation is None:
        response = render(request, "operations/invitation_accept.html", {
            "acceptance_form": InvitationAcceptanceForm(),
            "invalid_invitation": True,
            "acceptance_url": reverse("invitation_accept"),
            "validation_url": reverse("invitation_validate"),
        }, status=400)
        response["Cache-Control"] = "private, no-store"
        response["Referrer-Policy"] = "same-origin"
        return response

    form = InvitationAcceptanceForm(request.POST)
    if not form.is_valid():
        response = render(request, "operations/invitation_accept.html", {
            "acceptance_form": form,
            "invitation_email": invitation.email,
            "token_for_form": raw_token,
            "acceptance_url": reverse("invitation_accept"),
            "validation_url": reverse("invitation_validate"),
        })
        response["Cache-Control"] = "private, no-store"
        response["Referrer-Policy"] = "same-origin"
        return response

    User = get_user_model()
    try:
        with transaction.atomic():
            locked_invitation = UserInvitation.objects.select_for_update().filter(
                pk=invitation.pk,
            ).first()
            if locked_invitation is None or not locked_invitation.is_pending():
                response = render(request, "operations/invitation_accept.html", {
                    "acceptance_form": form,
                    "invalid_invitation": True,
                    "acceptance_url": reverse("invitation_accept"),
                    "validation_url": reverse("invitation_validate"),
                }, status=400)
                response["Cache-Control"] = "private, no-store"
                response["Referrer-Policy"] = "same-origin"
                return response
            applicant = form.save(commit=False)
            applicant.email = locked_invitation.email
            applicant.is_active = True
            applicant.is_staff = False
            applicant.is_superuser = False
            applicant.save()
            locked_invitation.used_at = timezone.now()
            locked_invitation.save(update_fields=("used_at",))
            AdminAuditEvent.objects.create(
                actor=locked_invitation.created_by,
                target=applicant,
                invitation=locked_invitation,
                invitation_email=locked_invitation.email,
                action=AdminAuditEvent.Action.INVITATION_ACCEPTED,
            )
    except IntegrityError:
        form.add_error("username", "Ese nombre de usuario ya está en uso. Elige otro.")
        response = render(request, "operations/invitation_accept.html", {
            "acceptance_form": form,
            "invitation_email": invitation.email,
            "token_for_form": raw_token,
            "acceptance_url": reverse("invitation_accept"),
            "validation_url": reverse("invitation_validate"),
        })
        response["Cache-Control"] = "private, no-store"
        response["Referrer-Policy"] = "same-origin"
        return response

    messages.success(request, "Tu cuenta quedó creada. Ya puedes iniciar sesión.")
    return redirect("login")


@require_POST
def validate_invitation(request):
    raw_token = request.POST.get("token", "")
    invitation = _invitation_for_token(raw_token)
    if invitation is None:
        response = JsonResponse({"valid": False}, status=400)
    else:
        response = JsonResponse({"valid": True, "email": invitation.email})
    response["Cache-Control"] = "private, no-store"
    response["Referrer-Policy"] = "no-referrer"
    return response


@platform_admin_required
def create_user(request):
    if request.method == "POST":
        form = ApplicantCreationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                applicant = form.save(commit=False)
                applicant.is_staff = False
                applicant.is_superuser = False
                applicant.save()
                AdminAuditEvent.objects.create(
                    actor=request.user, target=applicant,
                    action=AdminAuditEvent.Action.ACCOUNT_CREATED,
                )
            messages.success(request, "La cuenta del aspirante quedó creada.")
            return redirect("operations:users")
    else:
        form = ApplicantCreationForm()
    return render(request, "operations/user_form.html", {"form": form})


@platform_admin_required
def toggle_user(request, user_id):
    if request.method != "POST":
        return redirect("operations:users")
    User = get_user_model()
    applicant = get_object_or_404(
        User.objects.filter(is_superuser=False, is_staff=False), pk=user_id,
    )
    active = request.POST.get("active")
    if active not in {"true", "false"}:
        messages.error(request, "La acción solicitada no es válida.")
        return redirect("operations:users")
    new_state = active == "true"
    if applicant.is_active != new_state:
        applicant.is_active = new_state
        applicant.save(update_fields=("is_active",))
        if new_state:
            ApplicantActivity.objects.update_or_create(
                user=applicant,
                defaults={"last_authenticated_activity": timezone.now()},
            )
        AdminAuditEvent.objects.create(
            actor=request.user,
            target=applicant,
            action=(AdminAuditEvent.Action.ACCOUNT_REACTIVATED if new_state
                    else AdminAuditEvent.Action.ACCOUNT_DEACTIVATED),
        )
        messages.success(request, "Se reactivó la cuenta." if new_state else "Se desactivó la cuenta.")
    return redirect("operations:users")


@platform_admin_required
def request_password_reset(request, user_id):
    if request.method != "POST":
        return redirect("operations:users")
    User = get_user_model()
    applicant = get_object_or_404(
        User.objects.filter(is_superuser=False, is_staff=False), pk=user_id,
    )
    if not applicant.is_active or not applicant.has_usable_password():
        AdminAuditEvent.objects.create(
            actor=request.user,
            target=applicant,
            action=AdminAuditEvent.Action.PASSWORD_RESET_UNAVAILABLE,
        )
        messages.error(request, "Solo se puede generar un enlace para una cuenta activa con contraseña.")
        return redirect("operations:users")

    uidb64 = urlsafe_base64_encode(force_bytes(applicant.pk))
    token = default_token_generator.make_token(applicant)
    reset_url = request.build_absolute_uri(reverse(
        "password_reset_confirm", kwargs={"uidb64": uidb64, "token": token},
    ))
    AdminAuditEvent.objects.create(
        actor=request.user,
        target=applicant,
        action=AdminAuditEvent.Action.PASSWORD_RESET_LINK_GENERATED,
    )
    response = render(request, "operations/password_reset_link.html", {
        "applicant": applicant,
        "reset_url": reset_url,
        "timeout_minutes": max(1, settings.PASSWORD_RESET_TIMEOUT // 60),
    })
    response["Cache-Control"] = "private, no-store"
    response["Referrer-Policy"] = "no-referrer"
    return response


def _enqueue_refresh(command_id):
    from jobs.tasks import refresh_sources

    try:
        task = refresh_sources.delay(command_id)
        AdminCommandRun.objects.filter(pk=command_id).update(task_id=task.id or "")
    except Exception:
        command = AdminCommandRun.objects.filter(pk=command_id).first()
        if command:
            now = timezone.now()
            command.status = AdminCommandRun.Status.FAILED
            command.error_summary = "No fue posible poner la actualización en cola."
            command.started_at = now
            command.finished_at = now
            command.duration_ms = 0
            command.save(update_fields=("status", "error_summary", "started_at", "finished_at", "duration_ms"))


@platform_admin_required
def run_command(request):
    if request.method != "POST":
        return redirect("operations:dashboard")
    if set(request.POST.keys()) - {"command", "csrfmiddlewaretoken"}:
        return render(request, "operations/invalid_command.html", status=400)
    command_name = request.POST.get("command", "")
    if command_name not in ALLOWED_COMMANDS:
        return render(request, "operations/invalid_command.html", status=400)
    if processing_is_paused():
        messages.error(request, "La búsqueda y el análisis están pausados. Reanúdalos desde el centro de administración.")
        return redirect("operations:dashboard")

    try:
        with transaction.atomic():
            command = AdminCommandRun.objects.create(command=command_name, requested_by=request.user)
            transaction.on_commit(lambda command_id=command.pk: _enqueue_refresh(command_id))
        messages.success(request, "La actualización quedó en cola.")
    except IntegrityError:
        messages.info(request, "Ya hay una actualización manual en cola o en curso.")
    return redirect("operations:dashboard")


@platform_admin_required
def parameters(request):
    error = ""
    if request.method == "POST":
        allowed = {"parameter", "value", "action", "csrfmiddlewaretoken", "pause_enabled", "pause_start", "pause_end"}
        if set(request.POST.keys()) - allowed:
            error = "La solicitud contiene campos que no están habilitados."
        elif request.POST.get("parameter") == "automatic_search_schedule":
            from django.utils.dateparse import parse_time

            starts_at = parse_time(request.POST.get("pause_start", ""))
            ends_at = parse_time(request.POST.get("pause_end", ""))
            if starts_at is None or ends_at is None:
                error = "Ingresa horas válidas para el inicio y el fin de la pausa."
            elif starts_at == ends_at:
                error = "La hora de inicio y fin no pueden ser iguales."
            elif request.POST.get("action") != "save":
                error = "Selecciona una acción disponible."
            else:
                save_automatic_search_schedule(
                    actor=request.user,
                    enabled=request.POST.get("pause_enabled") == "on",
                    starts_at=starts_at.replace(second=0, microsecond=0),
                    ends_at=ends_at.replace(second=0, microsecond=0),
                )
                messages.success(request, "Se guardó el horario. El trabajo automático pendiente se reanudará al terminar la ventana.")
                return redirect("operations:parameters")
        elif request.POST.get("parameter") not in {
            REFRESH_INTERVAL_KEY, AUTO_DISCARD_DAYS_KEY, FOLLOW_UP_ARCHIVE_DAYS_KEY,
        }:
            error = "El parámetro solicitado no está disponible."
        elif request.POST.get("parameter") == REFRESH_INTERVAL_KEY and request.POST.get("action") == "reset":
            reset_refresh_interval(actor=request.user)
            messages.success(request, "Se restauró el intervalo inicial. El cambio aplicará en los siguientes ciclos.")
            return redirect("operations:parameters")
        elif request.POST.get("action") == "save":
            parameter_key = request.POST.get("parameter")
            raw_value = request.POST.get("value", "")
            if not raw_value.isdecimal():
                unit = "minutos" if parameter_key == REFRESH_INTERVAL_KEY else "días"
                error = f"Ingresa un número entero de {unit}."
            else:
                value = int(raw_value)
                if parameter_key == REFRESH_INTERVAL_KEY and not MIN_REFRESH_MINUTES <= value <= MAX_REFRESH_MINUTES:
                    error = f"El intervalo debe estar entre {MIN_REFRESH_MINUTES} y {MAX_REFRESH_MINUTES} minutos."
                elif parameter_key != REFRESH_INTERVAL_KEY and not MIN_RETENTION_DAYS <= value <= MAX_RETENTION_DAYS:
                    error = f"El plazo debe estar entre {MIN_RETENTION_DAYS} y {MAX_RETENTION_DAYS} días."
                else:
                    if parameter_key == REFRESH_INTERVAL_KEY:
                        save_refresh_interval(actor=request.user, value_minutes=value)
                        messages.success(request, "Se guardó el intervalo. No se inició una búsqueda; aplicará en los siguientes ciclos.")
                    else:
                        save_parameter(actor=request.user, key=parameter_key, value=value)
                        messages.success(request, "Se guardó el plazo. No se inició una tarea; aplicará en la siguiente ejecución diaria.")
                    return redirect("operations:parameters")
        else:
            error = "Selecciona una acción disponible."

    context = admin.site.each_context(request)
    context.update({
        "current_interval": current_refresh_interval_minutes(),
        "initial_interval": initial_refresh_interval_minutes(),
        "min_interval": MIN_REFRESH_MINUTES,
        "max_interval": MAX_REFRESH_MINUTES,
        "auto_discard_days": current_auto_discard_days(),
        "initial_auto_discard_days": DEFAULT_AUTO_DISCARD_DAYS,
        "follow_up_archive_days": current_follow_up_archive_days(),
        "initial_follow_up_archive_days": DEFAULT_FOLLOW_UP_ARCHIVE_DAYS,
        "min_retention_days": MIN_RETENTION_DAYS,
        "max_retention_days": MAX_RETENTION_DAYS,
        "history": OperationalParameterChange.objects.select_related("changed_by")[:20],
        "error": error,
        "automatic_search_schedule": automatic_search_schedule(),
        "schedule_history": AutomaticSearchScheduleChange.objects.select_related("actor")[:20],
    })
    return render(request, "operations/parameters.html", context, status=400 if error else 200)


@platform_admin_required
def dashboard(request):
    period = request.GET.get("period", "24h")
    if period not in PERIODS:
        period = "24h"
    period_label, duration = PERIODS[period]
    now = timezone.now()
    since = now - duration
    runs = OperationalRun.objects.filter(started_at__gte=since, started_at__lte=now)
    source_query_runs = runs.filter(
        kind=OperationalRun.Kind.INGESTION,
        operation="source_query",
    ).only(
        "started_at", "source", "status", "item_count", "new_count", "known_count",
        "known_updated_count", "known_unchanged_count", "duration_ms",
        "listing_count", "title_kept_count", "title_discarded_count",
        "details_requested_count", "details_received_count", "details_reused_count", "title_input_tokens",
        "listing_fetch_duration_ms", "title_preselection_duration_ms", "detail_fetch_duration_ms",
        "error_category", "error_summary",
    ).order_by("-started_at", "-pk")
    source_query_page = Paginator(source_query_runs, 50).get_page(request.GET.get("run_page"))
    query_run_ids = [run.pk for run in source_query_page]
    work_items_by_run = {
        source_run_id: {"status": status, "batch_id": batch_id}
        for source_run_id, status, batch_id in RefreshWorkItem.objects.filter(
            source_run_id__in=query_run_ids,
        ).values_list("source_run_id", "status", "batch_id")
    } if query_run_ids else {}
    work_status_labels = dict(RefreshWorkItem.Status.choices)

    def minutes(milliseconds):
        return round(milliseconds / 60000, 1) if milliseconds is not None else None

    analysis_metrics_by_query = {}
    analysis_token_metrics_by_query = {}
    if query_run_ids:
        analysis_metrics_by_query = {
            row["source_queries__source_query_id"]: row
            for row in VacancyAnalysis.objects.filter(
                source_queries__source_query_id__in=query_run_ids,
            ).values("source_queries__source_query_id").annotate(
                linked=Count("pk", distinct=True),
                queued=Count(
                    "pk", filter=Q(source_queries__enqueued_by_query=True), distinct=True,
                ),
                reused=Count(
                    "pk", filter=Q(source_queries__enqueued_by_query=False), distinct=True,
                ),
                pending=Count("pk", filter=Q(status=VacancyAnalysis.Status.PENDING), distinct=True),
                completed=Count("pk", filter=Q(status=VacancyAnalysis.Status.COMPLETED), distinct=True),
                failed=Count("pk", filter=Q(status=VacancyAnalysis.Status.FAILED), distinct=True),
                auto_discarded=Count(
                    "pk",
                    filter=(
                        Q(status=VacancyAnalysis.Status.COMPLETED)
                        & Q(profile__vacancy_discoveries__vacancy_id=F("vacancy_id"))
                        & Q(profile__vacancy_discoveries__auto_discard_threshold__gt=0)
                        & Q(score__lt=F("profile__vacancy_discoveries__auto_discard_threshold"))
                    ),
                    distinct=True,
                ),
            )
        }
        analysis_token_metrics_by_query = {
            row["analysis__source_queries__source_query_id"]: row
            for row in AICallAttempt.objects.filter(
                analysis__source_queries__source_query_id__in=query_run_ids,
                stage=AICallAttempt.Stage.SCORING,
            ).values("analysis__source_queries__source_query_id").annotate(
                input_tokens=Sum("input_tokens"),
                output_tokens=Sum("output_tokens"),
            )
        }
    stale_run_threshold = timedelta(minutes=20)
    stale_run_cutoff = now - stale_run_threshold
    for run in source_query_page:
        work_item = work_items_by_run.get(run.pk, {})
        work_status = work_item.get("status")
        duration_ms = run.duration_ms
        if work_status is not None:
            run.display_status = work_status_labels.get(work_status, run.get_status_display())
        elif run.status == OperationalRun.Status.RUNNING and run.started_at < stale_run_cutoff:
            # A legacy run without a durable unit cannot still be active after the
            # same 20-minute threshold used by operational reconciliation.
            run.display_status = "Interrumpida"
            duration_ms = duration_ms or int(stale_run_threshold.total_seconds() * 1000)
        else:
            run.display_status = run.get_status_display()
        if work_status == RefreshWorkItem.Status.QUEUED:
            duration_ms = None
        elif duration_ms is None and (
            work_status == RefreshWorkItem.Status.RUNNING
            or (work_status is None and run.status == OperationalRun.Status.RUNNING)
        ):
            duration_ms = max(0, int((now - run.started_at).total_seconds() * 1000))
        run.duration_minutes = minutes(duration_ms)
        run.listing_fetch_minutes = minutes(run.listing_fetch_duration_ms)
        run.title_preselection_minutes = minutes(run.title_preselection_duration_ms)
        run.detail_fetch_minutes = minutes(run.detail_fetch_duration_ms)
        run.stage_duration_summary = " / ".join(
            f"{value:.1f}" if value is not None else "—"
            for value in (
                run.listing_fetch_minutes,
                run.title_preselection_minutes,
                run.detail_fetch_minutes,
            )
        )
        analysis_metrics = analysis_metrics_by_query.get(run.pk, {})
        completed = analysis_metrics.get("completed", 0)
        auto_discarded = analysis_metrics.get("auto_discarded", 0)
        run.analysis_metrics = {
            "linked": analysis_metrics.get("linked", 0),
            "queued": analysis_metrics.get("queued", 0),
            "reused": analysis_metrics.get("reused", 0),
            "pending": analysis_metrics.get("pending", 0),
            "completed": completed,
            "passed": max(0, completed - auto_discarded),
            "auto_discarded": auto_discarded,
            "failed": analysis_metrics.get("failed", 0),
            "input_tokens": analysis_token_metrics_by_query.get(run.pk, {}).get("input_tokens"),
            "output_tokens": analysis_token_metrics_by_query.get(run.pk, {}).get("output_tokens"),
        }

    source_query_groups_by_key = {}
    for run in source_query_page:
        work_item = work_items_by_run.get(run.pk, {})
        batch_id = work_item.get("batch_id")
        group_key = ("batch", batch_id) if batch_id else ("run", run.pk)
        group = source_query_groups_by_key.setdefault(group_key, {
            "started_at": run.started_at,
            "runs": [],
            "sources": set(),
        })
        group["started_at"] = min(group["started_at"], run.started_at)
        group["runs"].append(run)
        if run.source:
            group["sources"].add(run.source)

    source_query_groups = []
    for group in source_query_groups_by_key.values():
        statuses = {run.display_status for run in group["runs"]}
        if "En curso" in statuses:
            group["display_status"] = "En curso"
        elif "En cola" in statuses:
            group["display_status"] = "En cola"
        elif len(statuses) > 1:
            group["display_status"] = "Parcial"
        else:
            group["display_status"] = next(iter(statuses), "—")
        group["query_count"] = len(group["runs"])
        group["sources"] = sorted(group["sources"])
        source_query_groups.append(group)

    def summarize(queryset):
        result = queryset.aggregate(
            total=Count("pk"),
            succeeded=Count("pk", filter=Q(status=OperationalRun.Status.SUCCEEDED)),
            partial=Count("pk", filter=Q(status=OperationalRun.Status.PARTIAL)),
            retrying=Count("pk", filter=Q(status=OperationalRun.Status.RETRYING)),
            failed=Count("pk", filter=Q(status=OperationalRun.Status.FAILED)),
            items=Sum("item_count"),
            average_duration=Avg("duration_ms", filter=Q(finished_at__isnull=False)),
        )
        result["items"] = result["items"] or 0
        result["average_duration"] = minutes(result["average_duration"] or 0)
        result["failure_rate"] = round(100 * result["failed"] / result["total"]) if result["total"] else 0
        return result

    source_summaries = {}
    source_names = runs.filter(kind=OperationalRun.Kind.INGESTION, source__gt="").values_list(
        "source", flat=True
    ).distinct()
    for source in source_names:
        source_runs = runs.filter(kind=OperationalRun.Kind.INGESTION, source=source)
        summary = summarize(source_runs)
        breakdown = source_runs.aggregate(
            new_items=Sum("new_count"),
            known_items=Sum("known_count"),
            known_updated_items=Sum("known_updated_count"),
            known_unchanged_items=Sum("known_unchanged_count"),
            titles_received=Sum("listing_count"),
            titles_kept=Sum("title_kept_count"),
            titles_discarded=Sum("title_discarded_count"),
            details_requested=Sum("details_requested_count"),
            details_received=Sum("details_received_count"),
            details_reused=Sum("details_reused_count"),
            title_input_tokens=Sum("title_input_tokens"),
        )
        summary.update({
            "source": source,
            "classified_queries": source_runs.filter(new_count__isnull=False).count(),
            **breakdown,
            "last_success": source_runs.filter(status=OperationalRun.Status.SUCCEEDED).order_by(
                "-started_at"
            ).values_list("started_at", flat=True).first(),
            "last_error": source_runs.filter(
                status__in=(OperationalRun.Status.FAILED, OperationalRun.Status.RETRYING)
            ).order_by("-started_at").values_list("error_summary", flat=True).first(),
        })
        source_summaries[source] = summary

    refresh_progress = {
        row["source"]: row
        for row in RefreshWorkItem.objects.filter(
            status__in=(RefreshWorkItem.Status.QUEUED, RefreshWorkItem.Status.RUNNING),
        ).values("source").annotate(
            queued=Count("pk", filter=Q(status=RefreshWorkItem.Status.QUEUED)),
            running=Count("pk", filter=Q(status=RefreshWorkItem.Status.RUNNING)),
            confirmed_listings=Sum("source_run__item_count"),
        )
    }
    statuses_by_source = {status.source: status for status in JobSourceStatus.objects.order_by("source")}
    source_rows = []
    for source in sorted(set(statuses_by_source) | set(refresh_progress)):
        source_rows.append({
            "source": source,
            "has_status": source in statuses_by_source,
            "status": statuses_by_source.get(source),
            "metrics": source_summaries.get(source, {
                "total": 0, "failed": 0, "average_duration": 0, "last_error": "",
                "classified_queries": 0,
            }),
            "progress": refresh_progress.get(source, {"queued": 0, "running": 0, "confirmed_listings": 0}),
        })

    pending = VacancyAnalysis.objects.filter(status=VacancyAnalysis.Status.PENDING)
    oldest_pending = pending.order_by("created_at").values_list("created_at", flat=True).first()
    latest_errors = runs.filter(
        status__in=(OperationalRun.Status.FAILED, OperationalRun.Status.RETRYING),
    ).exclude(error_summary="").order_by("-started_at")[:10]
    coverage_start = OperationalRun.objects.order_by("started_at").values_list("started_at", flat=True).first()
    cleanup_coverage = VacancyDataCoverage.objects.filter(pk=1).first()
    if cleanup_coverage and (coverage_start is None or cleanup_coverage.covered_from > coverage_start):
        coverage_start = cleanup_coverage.covered_from
    admin_commands = list(AdminCommandRun.objects.select_related("requested_by").all()[:20])
    for command in admin_commands:
        command.duration_minutes = minutes(command.duration_ms)
    ai_call_stages = []
    for stage, label in AICallAttempt.Stage.choices:
        metric = AICallAttempt.objects.filter(stage=stage, created_at__gte=since, created_at__lte=now).aggregate(
            total=Count("pk"),
            succeeded=Count("pk", filter=Q(outcome=AICallAttempt.Outcome.SUCCEEDED)),
            retrying=Count("pk", filter=Q(outcome=AICallAttempt.Outcome.RETRYING)),
            failed=Count("pk", filter=Q(outcome=AICallAttempt.Outcome.FAILED)),
            average_duration=Avg("duration_ms"),
            input_tokens=Sum("input_tokens"),
            output_tokens=Sum("output_tokens"),
            normalized=Count("pk", filter=Q(format_action=AICallAttempt.FormatAction.NORMALIZED)),
            locally_repaired=Count("pk", filter=Q(format_action=AICallAttempt.FormatAction.LOCAL_REPAIR)),
            repair_requested=Count("pk", filter=Q(
                stage__in=(AICallAttempt.Stage.SCORING, AICallAttempt.Stage.ORGANIZATION),
                format_action__in=(
                    AICallAttempt.FormatAction.REPAIR_REQUESTED,
                    AICallAttempt.FormatAction.REPAIR_SUCCEEDED,
                ),
            )),
        )
        metric["average_duration"] = minutes(metric["average_duration"] or 0)
        ai_call_stages.append({"label": label, **metric})

    model_calls = list(AIHTTPCall.objects.filter(created_at__gte=since, created_at__lte=now)
        .values("effective_model", "provider", "stage", "kind", "http_outcome", "validation_outcome", "error_category")
        .annotate(total=Count("pk"))
        .order_by("effective_model", "provider", "stage", "kind", "http_outcome", "validation_outcome", "error_category"))
    model_call_total = sum(row["total"] for row in model_calls)
    model_summary = {}
    for row in model_calls:
        key = (row["effective_model"], row["provider"], row["stage"], row["kind"])
        metric = model_summary.setdefault(key, {
            "model": key[0], "provider": key[1], "stage": key[2], "kind": key[3],
            "total": 0, "valid": 0, "invalid": 0, "unknown": 0,
        })
        count = row["total"]
        metric["total"] += count
        outcome = row["validation_outcome"]
        metric[outcome if outcome in {"valid", "invalid"} else "unknown"] += count
    for metric in model_summary.values():
        metric["valid_rate"] = round(100 * metric["valid"] / metric["total"], 1)

    context = admin.site.each_context(request)
    context.update({
        "period": period,
        "period_label": period_label,
        "periods": PERIODS,
        "since": since,
        "now": now,
        "coverage_start": coverage_start,
        "history_reset": cleanup_coverage is not None,
        "source_query_page": source_query_page,
        "source_query_groups": source_query_groups,
        "ingestion": summarize(runs.filter(kind=OperationalRun.Kind.INGESTION)),
        "analysis": summarize(runs.filter(kind=OperationalRun.Kind.ANALYSIS)),
        "ai_call_stages": ai_call_stages,
        "model_calls": model_calls,
        "model_call_total": model_call_total,
        "model_summary": model_summary.values(),
        "recovery": summarize(runs.filter(kind=OperationalRun.Kind.RECOVERY)),
        "superseded_analyses": VacancyAnalysis.objects.filter(
            status=VacancyAnalysis.Status.SUPERSEDED,
            updated_at__gte=since,
            updated_at__lte=now,
        ).count(),
        "source_rows": source_rows,
        "pending_count": pending.count(),
        "oldest_pending": oldest_pending,
        "oldest_pending_age": now - oldest_pending if oldest_pending else None,
        "latest_errors": latest_errors,
        "admin_commands": admin_commands,
        "allowed_commands": ALLOWED_COMMANDS,
    })
    return render(request, "operations/dashboard.html", context)
