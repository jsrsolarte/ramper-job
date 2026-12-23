"""Durable delivery for account reactivation. No inference runs in this task."""

import logging
from collections import Counter
from functools import partial

from celery import shared_task
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F, OuterRef, Subquery
from django.utils import timezone

from dashboard.models import VacancyFollowUp
from dashboard.services import apply_discovery_score_threshold
from dashboard.tasks import discard_due
from matching.models import ProfileVacancyDiscovery, VacancyAnalysis
from matching.recovery import reconcile_pending_analyses
from profiles.locations import vacancy_location_is_eligible
from profiles.models import Profile

from .models import Reactivation

log = logging.getLogger(__name__)
PAGE = 40


def publish(pk):
    try:
        reconcile_account.apply_async(args=[pk], retry=False)
    except Exception:  # Broker failures never invalidate a committed activation.
        log.warning("reactivation_dispatch_failed")


def record_transition(user, active):
    Reactivation.objects.filter(user=user, finished_at=None).update(
        finished_at=timezone.now()
    )
    if active:
        job = Reactivation.objects.create(user=user)
        transaction.on_commit(partial(publish, job.pk))


@shared_task(name="operations.recover_reactivations")
def recover_reactivations():
    for pk in (
        Reactivation.objects.filter(finished_at=None)
        .order_by("pk")
        .values_list("pk", flat=True)[:20]
    ):
        publish(pk)


def classify(scope, counts):
    latest = VacancyAnalysis.objects.filter(
        profile_id=OuterRef("profile_id"),
        vacancy_id=OuterRef("vacancy_id"),
        status="completed",
    ).order_by("-completed_at", "-created_at", "-pk")
    rows = (
        VacancyAnalysis.objects.filter(
            **scope,
            pk=Subquery(latest.values("pk")[:1]),
            is_provisional=False,
            profile_revision__version=F("profile__revision_number"),
            score_stars__isnull=False,
            vacancy__is_active=True,
        )
        .exclude(score_breakdown={})
        .select_related("vacancy", "profile_revision")
    )
    for row in rows:
        profile = Profile.objects.select_for_update().get(pk=row.profile_id)
        if (
            profile.revision_number != row.profile_revision.version
            or not vacancy_location_is_eligible(row.vacancy, row.profile_revision)
        ):
            continue
        pair = {"profile": profile, "vacancy": row.vacancy}
        discovery = (
            ProfileVacancyDiscovery.objects.select_for_update().filter(**pair).first()
        )
        if not discovery:
            counts["unknown"] += 1
            continue
        follow = VacancyFollowUp.objects.select_for_update().filter(**pair).first()
        if discovery.auto_discard_evaluated_at or (
            follow
            and (
                follow.archived_at
                or not follow.score_managed
                or follow.status != "pending"
            )
        ):
            continue
        if apply_discovery_score_threshold(profile, row.vacancy, row.score_stars):
            counts["below"] += 1


@shared_task(name="operations.reconcile_account")
@transaction.atomic
def reconcile_account(pk):
    owner = (
        Reactivation.objects.filter(pk=pk, finished_at=None)
        .values_list("user_id", flat=True)
        .first()
    )
    if not owner:
        return
    user = get_user_model().objects.select_for_update().filter(pk=owner).first()
    if not user:
        return
    job = (
        Reactivation.objects.select_for_update().filter(pk=pk, finished_at=None).first()
    )
    if not job:
        return
    if not user.is_active:
        job.finished_at = timezone.now()
        job.save(update_fields=["finished_at"])
        return
    ids = list(
        VacancyAnalysis.objects.filter(
            profile__owner=user,
            pk__gt=job.cursor,
            created_at__lte=job.created_at,
            profile_revision__version=F("profile__revision_number"),
        )
        .order_by("pk")
        .values_list("pk", flat=True)[: PAGE + 1]
    )
    counts = Counter(job.counts)
    if ids:
        scope = {"pk__in": ids[:PAGE], "profile__owner_id": owner}
        counts.update(reconcile_pending_analyses(PAGE, scope=scope))
        classify(scope, counts)
        counts["discarded"] += discard_due(scope=scope)["discarded"]
        job.cursor = ids[:PAGE][-1]
    if len(ids) <= PAGE:
        job.finished_at = timezone.now()
    else:
        transaction.on_commit(partial(publish, pk))
    job.counts = dict(counts)
    job.save()
    log.info("account_reconciliation counts=%s", job.counts)
    return job.counts
