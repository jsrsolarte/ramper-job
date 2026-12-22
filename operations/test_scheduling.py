from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import AutomaticSearchSchedule, OperationalParameter, PeriodicRefreshState, RefreshBatch
from .parameters import (
    DEFAULT_SEARCH_PAUSE_END,
    DEFAULT_SEARCH_PAUSE_START,
    PROCESSING_PAUSED_KEY,
    REFRESH_INTERVAL_KEY,
    automatic_search_schedule,
    save_automatic_search_schedule,
)
from .scheduling import (automatic_searches_paused, claim_periodic_refresh_start,
                         next_periodic_refresh_schedule, record_periodic_refresh_start)


class PeriodicRefreshScheduleTests(TestCase):
    @override_settings(TIME_ZONE="America/Bogota")
    def test_default_window_includes_start_excludes_end_and_crosses_midnight(self):
        from zoneinfo import ZoneInfo

        bogota = ZoneInfo("America/Bogota")
        self.assertFalse(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 12, 20, 59), bogota)))
        self.assertTrue(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 12, 21, 0), bogota)))
        self.assertTrue(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 13, 6, 59), bogota)))
        self.assertFalse(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 13, 7, 0), bogota)))

    def test_default_values_and_same_day_window_boundaries(self):
        from zoneinfo import ZoneInfo

        self.assertEqual(automatic_search_schedule(), {
            "enabled": True,
            "starts_at": DEFAULT_SEARCH_PAUSE_START,
            "ends_at": DEFAULT_SEARCH_PAUSE_END,
        })
        AutomaticSearchSchedule.objects.create(pk=1, enabled=True, starts_at=time(12), ends_at=time(14))
        bogota = ZoneInfo("America/Bogota")
        self.assertFalse(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 12, 11, 59), bogota)))
        self.assertTrue(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 12, 12, 0), bogota)))
        self.assertTrue(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 12, 13, 59), bogota)))
        self.assertFalse(automatic_searches_paused(now=timezone.make_aware(datetime(2026, 11, 12, 14, 0), bogota)))

    def test_disabled_window_never_pauses_and_equal_times_are_rejected(self):
        from datetime import time

        actor = get_user_model().objects.create_superuser("schedule-actor", password="strong-pass")
        AutomaticSearchSchedule.objects.create(pk=1, enabled=False, starts_at=time(21), ends_at=time(7))
        self.assertFalse(automatic_searches_paused())
        with self.assertRaises(ValueError):
            save_automatic_search_schedule(actor=actor, enabled=True, starts_at=time(9), ends_at=time(9))

    def test_unspecified_historical_batch_origin_defaults_to_automatic(self):
        batch = RefreshBatch.objects.create()

        self.assertEqual(batch.origin, RefreshBatch.Origin.AUTOMATIC)

    @override_settings(TIME_ZONE="America/Bogota")
    @override_settings(JOB_REFRESH_MINUTES=120)
    def test_without_a_periodic_cycle_estimates_from_now(self):
        now = timezone.make_aware(datetime(2026, 11, 12, 14, 0))
        result = next_periodic_refresh_schedule(now=now)
        self.assertEqual(result["status"], "scheduled")
        self.assertEqual(result["next_at"], now + timedelta(minutes=120))

    @override_settings(TIME_ZONE="America/Bogota")
    def test_estimate_uses_current_interval_and_changes_when_interval_changes(self):
        last_started_at = timezone.make_aware(datetime(2026, 11, 12, 14, 0))
        record_periodic_refresh_start(started_at=last_started_at)
        interval = OperationalParameter.objects.create(key=REFRESH_INTERVAL_KEY, value=60)

        first = next_periodic_refresh_schedule(now=last_started_at)
        self.assertEqual(first["status"], "scheduled")
        self.assertEqual(first["next_at"], last_started_at + timedelta(minutes=60))
        self.assertFalse(first["is_overdue"])

        interval.value = 90
        interval.save(update_fields=("value",))
        second = next_periodic_refresh_schedule(now=last_started_at)
        self.assertEqual(second["next_at"], last_started_at + timedelta(minutes=90))

    def test_global_pause_hides_the_estimated_date(self):
        last_started_at = timezone.now()
        record_periodic_refresh_start(started_at=last_started_at)
        OperationalParameter.objects.create(key=PROCESSING_PAUSED_KEY, value=1)

        self.assertEqual(next_periodic_refresh_schedule(), {"status": "paused", "next_at": None})

    @override_settings(JOB_REFRESH_MINUTES=120)
    def test_estimate_that_lands_inside_future_quiet_window_moves_to_window_end(self):
        from zoneinfo import ZoneInfo

        now = timezone.make_aware(datetime(2026, 11, 12, 20, 0), ZoneInfo("America/Bogota"))
        schedule = next_periodic_refresh_schedule(now=now)
        self.assertEqual(schedule["next_at"], timezone.make_aware(
            datetime(2026, 11, 13, 7, 0), ZoneInfo("America/Bogota"),
        ))

    @override_settings(JOB_REFRESH_MINUTES=15)
    def test_overdue_estimate_during_quiet_window_moves_to_future_window_end(self):
        from zoneinfo import ZoneInfo

        bogota = ZoneInfo("America/Bogota")
        last_started = timezone.make_aware(datetime(2026, 11, 12, 20, 45), bogota)
        now = timezone.make_aware(datetime(2026, 11, 12, 22, 30), bogota)
        record_periodic_refresh_start(started_at=last_started)

        schedule = next_periodic_refresh_schedule(now=now)

        self.assertEqual(schedule["next_at"], timezone.make_aware(datetime(2026, 11, 13, 7, 0), bogota))
        self.assertFalse(schedule["is_overdue"])
        self.assertTrue(schedule["quiet_window"])

    def test_periodic_start_timestamp_is_persisted_and_updated(self):
        first = timezone.now() - timedelta(hours=2)
        second = timezone.now()

        record_periodic_refresh_start(started_at=first)
        record_periodic_refresh_start(started_at=second)

        self.assertEqual(PeriodicRefreshState.objects.count(), 1)
        self.assertEqual(PeriodicRefreshState.objects.get(pk=1).last_started_at, second)

    def test_only_one_due_cycle_can_be_claimed_within_the_interval(self):
        first = timezone.now() - timedelta(hours=3)
        due = timezone.now()
        record_periodic_refresh_start(started_at=first)
        self.assertEqual(claim_periodic_refresh_start(started_at=due), due)
        self.assertIsNone(claim_periodic_refresh_start(started_at=due + timedelta(minutes=1)))


class ScheduleViewIntegrationTests(TestCase):
    def test_schedule_is_auditable_admin_only_and_rejects_equal_times(self):
        from .models import AutomaticSearchScheduleChange

        admin = get_user_model().objects.create_superuser("schedule-admin-edit", password="strong-pass")
        applicant = get_user_model().objects.create_user("schedule-applicant-edit", password="strong-pass")
        url = reverse("operations:parameters")
        self.client.force_login(applicant)
        self.assertEqual(self.client.post(url, {
            "parameter": "automatic_search_schedule", "action": "save",
            "pause_start": "22:00", "pause_end": "06:00", "pause_enabled": "on",
        }).status_code, 403)
        self.client.force_login(admin)
        AutomaticSearchSchedule.objects.create(pk=1, enabled=True, starts_at=time(21), ends_at=time(7))
        invalid = self.client.post(url, {
            "parameter": "automatic_search_schedule", "action": "save",
            "pause_start": "22:00", "pause_end": "22:00", "pause_enabled": "on",
        })
        self.assertEqual(invalid.status_code, 400)
        self.assertFalse(AutomaticSearchScheduleChange.objects.exists())
        schedule = AutomaticSearchSchedule.objects.get(pk=1)
        self.assertEqual((schedule.enabled, schedule.starts_at, schedule.ends_at), (True, time(21), time(7)))
        response = self.client.post(url, {
            "parameter": "automatic_search_schedule", "action": "save",
            "pause_start": "22:00", "pause_end": "06:00", "pause_enabled": "on",
        })
        self.assertEqual(response.status_code, 302)
        change = AutomaticSearchScheduleChange.objects.get()
        self.assertEqual(change.actor, admin)
        self.assertEqual((change.new_starts_at.hour, change.new_ends_at.hour), (22, 6))

    def test_applicant_and_admin_views_share_the_estimate_after_interval_change(self):
        AutomaticSearchSchedule.objects.create(pk=1, enabled=False)
        applicant = get_user_model().objects.create_user("schedule-applicant", password="strong-pass")
        admin = get_user_model().objects.create_superuser("schedule-admin", password="strong-pass")
        last_started_at = timezone.make_aware(datetime(2026, 11, 12, 14, 0))
        record_periodic_refresh_start(started_at=last_started_at)
        interval = OperationalParameter.objects.create(key=REFRESH_INTERVAL_KEY, value=60)
        applicant_client = self.client
        admin_client = type(self.client)()
        applicant_client.force_login(applicant)
        admin_client.force_login(admin)

        first_dashboard = applicant_client.get(reverse("dashboard:home"))
        first_admin = admin_client.get(reverse("operations:admin_center"))
        self.assertEqual(first_dashboard.context["automatic_refresh_schedule"], first_admin.context["automatic_refresh_schedule"])
        self.assertEqual(first_dashboard.context["automatic_refresh_schedule"]["next_at"], last_started_at + timedelta(minutes=60))

        interval.value = 90
        interval.save(update_fields=("value",))
        changed_dashboard = applicant_client.get(reverse("dashboard:home"))
        changed_admin = admin_client.get(reverse("operations:admin_center"))
        schedule = changed_dashboard.context["automatic_refresh_schedule"]
        self.assertEqual(schedule, changed_admin.context["automatic_refresh_schedule"])
        self.assertEqual(schedule["next_at"], last_started_at + timedelta(minutes=90))
        self.assertContains(changed_dashboard, schedule["next_at"].strftime("%H:%M"))
        self.assertContains(changed_admin, schedule["next_at"].strftime("%H:%M"))


class BeatScheduleTests(TestCase):
    def setUp(self):
        from .schedules import DatabaseRefreshInterval
        self.now = timezone.make_aware(datetime(2026, 12, 21, 16, 15))
        self.beat = DatabaseRefreshInterval(nowfun=lambda: self.now)
        AutomaticSearchSchedule.objects.create(pk=1, enabled=False)
        OperationalParameter.objects.create(key=REFRESH_INTERVAL_KEY, value=120)

    def test_restart_does_not_shift_deadline(self):
        restart = self.now - timedelta(minutes=10)
        for seconds in [1, 30, 60, 90, 600, 3600, 7200]:
            record_periodic_refresh_start(started_at=self.now-timedelta(seconds=7200-seconds))
            state = self.beat.is_due(restart)
            self.assertFalse(state.is_due)
            self.assertEqual(state.next, min(60, seconds))
            self.assertEqual(next_periodic_refresh_schedule(now=self.now)["next_at"],
                             self.now+timedelta(seconds=seconds))
        record_periodic_refresh_start(started_at=self.now-timedelta(hours=2))
        self.assertTrue(self.beat.is_due(restart).is_due)
        self.assertFalse(self.beat.is_due(self.now).is_due)
        self.assertIsNotNone(claim_periodic_refresh_start(started_at=self.now))
        self.assertIsNone(claim_periodic_refresh_start(started_at=self.now))
        self.assertFalse(self.beat.is_due(restart).is_due)

    def test_no_record_pause_quiet_and_recovery(self):
        anchor = self.now-timedelta(hours=3)
        self.assertTrue(self.beat.is_due(anchor).is_due)
        record_periodic_refresh_start(started_at=anchor)
        flag = OperationalParameter.objects.create(key=PROCESSING_PAUSED_KEY, value=1)
        self.assertFalse(self.beat.is_due(anchor).is_due)
        flag.delete()
        AutomaticSearchSchedule.objects.update(enabled=True, starts_at=time(0), ends_at=time(23, 59))
        self.assertFalse(self.beat.is_due(anchor).is_due)
        AutomaticSearchSchedule.objects.update(enabled=False)
        self.assertTrue(self.beat.is_due(anchor).is_due)

    def test_real_celery_heap_does_not_block_recovery_between_searches(self):
        from celery import Celery
        from celery.beat import ScheduleEntry
        from celery.schedules import schedule
        from unittest.mock import Mock
        from .beat import RefreshScheduler

        app = Celery("synthetic", broker="memory://", set_as_current=False)
        scheduler = RefreshScheduler(app=app, lazy=True)
        scheduler._store = {"entries": {}}
        scheduler.apply_entry = Mock()
        record_periodic_refresh_start(started_at=self.now)
        for name, timer in [("search", self.beat), ("recovery", schedule(
                run_every=timedelta(seconds=70), nowfun=lambda: self.now, app=app))]:
            scheduler.schedule[name] = ScheduleEntry(
                name=name, task=name, schedule=timer, last_run_at=self.now, app=app,
            )
        scheduler.tick()
        for _ in range(5):
            self.now += timedelta(seconds=70)
            scheduler.tick()
        self.assertEqual([call.args[0].name for call in scheduler.apply_entry.call_args_list],
                         ["recovery"] * 5)
