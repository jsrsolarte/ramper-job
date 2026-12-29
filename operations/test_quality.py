from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from dashboard.models import VacancyFollowUp
from jobs.models import Vacancy
from matching.models import (
    PROMPT_VERSION,
    RUBRIC_VERSION,
    AICallAttempt,
    AIHTTPCall,
    AnalysisSourceQuery,
    MatchingConfig,
    ProfileVacancyDiscovery,
    VacancyAnalysis,
)
from matching.tasks import create_analysis
from profiles.models import Profile, ProfileRevision
from profiles.tests.helpers import mark_tour_completed

from .models import (
    OperationalRun,
    QualityDay,
    QualitySample,
    QualityWindow,
    Reactivation,
    RefreshBatch,
    RefreshWorkItem,
)
from .quality import close_day, quality_watch, stats, summarize
from .reactivation import reconcile_account, recover_reactivations


@override_settings(QUALITY_ENABLED=True)
class Synthetic(TestCase):
    def setUp(self):
        self.time = timezone.localtime().replace(
            hour=7, minute=0, second=0, microsecond=0
        ) - timedelta(days=8)
        self.user = get_user_model().objects.create_user("qa-synthetic")
        mark_tour_completed(self.user)
        self.admin = get_user_model().objects.create_superuser("qa-owner")
        self.client.force_login(self.admin)
        self.profile = self.make_profile(self.user)
        self.config = MatchingConfig.objects.create(
            version=1,
            rubric_version=RUBRIC_VERSION,
            prompt_version=PROMPT_VERSION,
            analysis_prompt="a",
            organization_prompt="b",
        )
        self.seq = 0

    def make_profile(self, user):
        profile = Profile.objects.create(
            owner=user,
            revision_number=1,
            locations=["Medellín"],
            min_score=4,
            cv_file="synthetic.pdf",
        )
        ProfileRevision.objects.create(
            profile=profile,
            version=1,
            cv_file_path="synthetic.pdf",
            locations=["Medellín"],
            search_phrases=["Ingeniero cloud"],
        )
        return profile

    def row(self, score=None, run=None, seconds=12, **kwargs):
        self.seq += 1
        vacancy = Vacancy.objects.create(
            source="example",
            title=f"Ingeniero cloud {self.seq}",
            description="B2 y Scrum",
            location="Medellín",
            original_url=f"https://example.test/{self.seq}",
        )
        a = create_analysis(self.profile, vacancy, self.config)
        if score is not None:
            start = run.started_at if run else timezone.now() - timedelta(minutes=2)
            VacancyAnalysis.objects.filter(pk=a.pk).update(
                status="completed",
                score=score,
                score_breakdown={"decision_threshold": "4.0"},
                created_at=start,
                completed_at=start + timedelta(seconds=seconds),
                **kwargs,
            )
            a.refresh_from_db()
        if run:
            AnalysisSourceQuery.objects.create(
                source_query=run, analysis=a, enqueued_by_query=True
            )
        return a

    def cycle(self, instant=None, origin="automatic"):
        start = instant or self.time
        batch = RefreshBatch.objects.create(
            started_at=start,
            finished_at=start + timedelta(seconds=5),
            origin=origin,
            status="succeeded",
        )
        run = OperationalRun.objects.create(
            kind="ingestion", operation="test", started_at=start
        )
        RefreshWorkItem.objects.create(
            batch=batch, source_run=run, source="example", identity="abc"
        )
        return run


class QualityTests(Synthetic):
    def test_week_recovery_duplicate_and_percentile(self):
        QualityWindow.objects.create(
            observed_at=self.time, status="paused", interval=120
        )
        for i in range(7):
            run = self.cycle(self.time + timedelta(days=i))
            for n in range(1, 10):
                self.row(n / 2, run, seconds=n)
        with patch(
            "operations.quality.timezone.now",
            return_value=self.time + timedelta(days=7, hours=2),
        ):
            for _ in range(5):
                quality_watch()
        self.assertEqual(QualityDay.objects.count(), 7)
        self.assertEqual(QualitySample.objects.count(), 42)
        self.assertEqual(QualityDay.objects.filter(revision=1).count(), 7)
        self.assertEqual(summarize(QualityDay.objects.all())["timings"][2][1]["n"], 63)
        self.assertEqual(stats(list(range(1000, 21000, 1000)))["p95"], 19)
        self.assertFalse(AIHTTPCall.objects.exists())

    def test_midnight_duplicate_manual_reused_and_provisional(self):
        run = self.cycle(self.time.replace(hour=23, minute=59))
        a = self.row(4, run, seconds=120)
        self.row(3, run, is_provisional=True)
        self.row(1, self.cycle(origin="manual"))
        AnalysisSourceQuery.objects.create(
            analysis=a, source_query=self.cycle(), enqueued_by_query=True
        )
        AnalysisSourceQuery.objects.create(
            analysis=self.row(5), source_query=run, enqueued_by_query=False
        )
        d = close_day(self.time.date()).metrics
        self.assertEqual(d["totals"]["reused"], 1)
        self.assertEqual(d["totals"]["recommended"], 1)
        self.assertEqual(d["states"], {"definitiva": 1, "provisional": 1})
        self.assertEqual(max(d["times"]["cycle"]), 120000)
        self.assertEqual(d["stars"], {"4.0": 1})

    def test_late_result_replaces_partial(self):
        a = self.row(run=self.cycle())
        day = self.time.date()
        self.assertTrue(close_day(day).partial)
        VacancyAnalysis.objects.filter(pk=a.pk).update(
            status="completed", score=2, completed_at=timezone.now()
        )
        self.assertFalse(close_day(day).partial)
        self.assertEqual(close_day(day).revision, 2)
        self.assertEqual(QualitySample.objects.count(), 1)

    def test_failed_refresh_preserves_report(self):
        QualityWindow.objects.create(
            observed_at=self.time, status="paused", interval=120
        )
        self.row(run=self.cycle())
        report = close_day(self.time.date())
        with patch("operations.quality.measure", side_effect=RuntimeError):
            quality_watch()
        report.refresh_from_db()
        self.assertIsNotNone(report.failed_at)
        self.assertEqual(report.revision, 1)
        self.assertTrue(report.metrics)

    def test_rescue_requires_a_link_and_failure(self):
        run = self.cycle()
        for i in range(3):
            a = self.row(4, run)
            key = uuid4()
            AICallAttempt.objects.create(
                analysis=a,
                stage="scoring",
                outcome="succeeded",
                duration_ms=25,
                timing={"operation_id": str(key), "queue_ms": 25, "processing_ms": 30}
                if i < 2
                else {},
            )
            AIHTTPCall.objects.create(
                operation_id=key,
                kind="initial",
                stage="scoring" if i != 1 else "titles",
                requested_model="groq/test",
                duration_ms=2,
                error_category="omniroute.timeout",
            )
            AIHTTPCall.objects.create(
                operation_id=key,
                kind="backup",
                stage="scoring",
                provider="cx",
                duration_ms=4,
                validation_outcome="valid",
                input_tokens=120,
            )
        data = close_day(self.time.date()).metrics
        self.assertEqual(data["rescues"], {"cx": 1})
        self.assertEqual(data["final"], {"cx": 2, "Sin confirmar": 1})
        self.assertEqual(data["totals"]["input_tokens"], 240)
        self.assertEqual(data["errors"], {"omniroute.timeout": 1})
        self.assertEqual(data["times"]["queue_ms"], [25, 25])

    def test_review_permissions_evidence_and_deletion(self):
        a = self.row(1, self.cycle())
        sample = close_day(self.time.date()).samples.get()
        url = reverse("operations:quality")
        self.assertContains(self.client.get(url), "Salud y calidad")
        form = {
            "sample": sample.pk,
            "signal": "Contradicción",
            "verdict": "Falso positivo",
        }
        self.assertEqual(self.client.post(url, form).status_code, 400)
        form["verdict"] = "Error explicativo"
        self.assertEqual(self.client.post(url, form).status_code, 302)
        self.assertContains(self.client.get(url), "Error explicativo")
        a.refresh_from_db()
        self.assertEqual(a.score, 1)
        Vacancy.objects.filter(pk=a.vacancy_id).update(description="nueva ficha")
        self.assertEqual(self.client.post(url, form).status_code, 400)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, form).status_code, 403)
        a.delete()
        self.assertFalse(QualitySample.objects.exists())

    @override_settings(QUALITY_ENABLED=False)
    def test_disabled(self):
        quality_watch()
        self.assertFalse(QualityWindow.objects.exists())
        self.assertEqual(
            self.client.get(reverse("operations:quality")).status_code, 404
        )


class ReactivationTests(Synthetic):
    def toggle(self, active):
        return self.client.post(
            reverse("operations:toggle_user", args=[self.user.pk]),
            {"active": str(active).lower()},
        )

    @patch("operations.reactivation.reconcile_account.apply_async")
    def test_after_commit_failure_recovery_and_duplicate(self, send):
        send.side_effect = RuntimeError
        self.toggle(False)
        with self.captureOnCommitCallbacks(execute=True):
            self.toggle(True)
            self.toggle(True)
            send.assert_not_called()
        self.assertEqual(send.call_count, 1)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)
        job = Reactivation.objects.get()
        send.side_effect = None
        recover_reactivations()
        self.assertEqual(send.call_count, 2)
        reconcile_account(job.pk)
        self.assertIsNone(reconcile_account(job.pk))

    def test_rollback_and_obsolete_generation(self):
        self.toggle(False)
        with transaction.atomic():
            self.toggle(True)
            transaction.set_rollback(True)
        self.assertFalse(Reactivation.objects.exists())
        self.toggle(True)
        job = Reactivation.objects.get()
        self.toggle(False)
        self.toggle(True)
        self.assertIsNone(reconcile_account(job.pk))
        self.assertEqual(Reactivation.objects.filter(finished_at=None).count(), 1)

    @patch("matching.recovery.extraction_paused", return_value=False)
    @patch("matching.recovery._dispatch_analysis")
    def test_expiry_and_lease_isolated(self, dispatch, paused):
        expired, due, locked, fresh = [self.row() for _ in range(4)]
        old = timezone.now() - timedelta(days=30)
        other = self.make_profile(get_user_model().objects.create_user("qa-other"))
        shared = create_analysis(other, expired.vacancy, self.config)
        ProfileVacancyDiscovery.objects.filter(vacancy=expired.vacancy).update(
            first_found_at=old
        )
        VacancyAnalysis.objects.filter(pk__in=[due.pk, locked.pk]).update(
            last_enqueued_at=old
        )
        VacancyAnalysis.objects.filter(pk=locked.pk).update(
            processing_started_at=timezone.now()
        )
        job = Reactivation.objects.create(user=self.user)
        with self.captureOnCommitCallbacks(execute=True):
            reconcile_account(job.pk)
            reconcile_account(job.pk)
        dispatch.assert_called_once_with(due.pk)
        expired.refresh_from_db()
        for item in (locked, fresh):
            item.refresh_from_db()
            self.assertEqual(item.recovery_count, 0)
        shared.refresh_from_db()
        self.assertEqual(expired.status, "superseded")
        self.assertEqual(shared.status, "pending")
        self.assertFalse(VacancyFollowUp.objects.filter(profile=other).exists())

    @patch("operations.reactivation.PAGE", 2)
    def test_threshold_restore_provisional_advanced_and_pages(self):
        low, equal, restored, applied, old, zero, evaluated = [
            self.row(i) for i in (1, 4, 1, 1, 5, 1, 1)
        ]
        provisional = self.row(3, is_provisional=True)
        ProfileVacancyDiscovery.objects.filter(vacancy=zero.vacancy).update(
            auto_discard_threshold=0
        )
        ProfileVacancyDiscovery.objects.filter(vacancy=evaluated.vacancy).update(
            auto_discard_evaluated_at=timezone.now()
        )
        ProfileVacancyDiscovery.objects.filter(
            vacancy__in=[restored.vacancy, old.vacancy]
        ).update(first_found_at=timezone.now() - timedelta(days=40))
        VacancyFollowUp.objects.create(
            profile=self.profile, vacancy=restored.vacancy, status="pending"
        )
        VacancyFollowUp.objects.create(
            profile=self.profile, vacancy=applied.vacancy, status="applied"
        )
        Profile.objects.filter(pk=self.profile.pk).update(min_score=5)
        job = Reactivation.objects.create(user=self.user)
        for _ in range(5):
            reconcile_account(job.pk)
        discarded = VacancyFollowUp.objects.filter(status="discarded").values_list(
            "vacancy_id", flat=True
        )
        self.assertNotIn(equal.vacancy_id, discarded)
        self.assertNotIn(provisional.vacancy_id, discarded)
        self.assertEqual(set(discarded), {old.vacancy_id, low.vacancy_id})
        self.assertEqual(VacancyAnalysis.objects.filter(status="completed").count(), 8)
        self.assertFalse(AIHTTPCall.objects.exists())


class AuditBoundaryTests(Synthetic):
    def test_failing_rollback_of_report_does_not_replace_history(self):
        row = self.row(5, self.cycle())
        day = self.time.date()
        close_day(day)
        VacancyAnalysis.objects.filter(pk=row.pk).update(score=1)
        with patch("operations.quality.sample_cases", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                close_day(day)
        self.assertEqual(QualityDay.objects.get().revision, 1)
        self.assertEqual(QualityDay.objects.get().metrics["stars"], {"5.0": 1})

    def test_versions_and_missing_threshold(self):
        for version in ("1.11.5", "1.12.0"):
            with patch.dict("os.environ", {"APP_VERSION": version}):
                a = self.row(4, self.cycle())
        VacancyAnalysis.objects.filter(pk=a.pk).update(score_breakdown={})
        report = close_day(self.time.date())
        self.assertEqual(len(summarize([report])["versions"]), 2)
        self.assertEqual(report.metrics["totals"]["threshold"], 1)
        self.assertEqual(report.metrics["totals"]["unknown_schedule"], 1)

    def test_recorded_schedule_without_batches(self):
        for n in range(144):
            start = self.time.replace(hour=0) + timedelta(minutes=n * 10)
            QualityWindow.objects.create(
                observed_at=start, status="scheduled", interval=120, due=self.time
            )
        data = close_day(self.time.date()).metrics
        self.assertEqual(data["totals"]["missing"], 1)
        self.assertEqual(data["totals"]["unknown_schedule"], 0)
        self.assertFalse(data["stars"])

    def test_error_categories_do_not_imply_rescue(self):
        run = self.cycle()
        errors = [
            "http_413",
            "http_429",
            "http_502",
            "http_503",
            "timeout",
            "truncated",
            "invalid_json",
            "invalid_shape",
        ]
        for error in errors:
            row = self.row(run=run)
            key = uuid4()
            AICallAttempt.objects.create(
                analysis=row,
                stage="scoring",
                outcome="failed",
                duration_ms=1,
                timing={"operation_id": str(key)},
            )
            AIHTTPCall.objects.create(
                operation_id=key,
                stage="scoring",
                kind="initial",
                duration_ms=1,
                error_category=error,
            )
        totals = close_day(self.time.date()).metrics
        self.assertEqual(totals["errors"], dict.fromkeys(errors, 1))
        self.assertFalse(totals["rescues"])

    def test_manual_restore_and_deadline(self):
        from dashboard.tasks import discard_due

        a = self.row(4)
        now = timezone.now()
        follow = VacancyFollowUp.objects.create(
            profile=self.profile,
            vacancy=a.vacancy,
            state_changed_at=now - timedelta(days=7),
            status="pending",
        )
        with patch(
            "dashboard.tasks.timezone.now", return_value=now - timedelta(seconds=1)
        ):
            self.assertEqual(discard_due(7)["discarded"], 0)
        with patch("dashboard.tasks.timezone.now", return_value=now):
            self.assertEqual(discard_due(7)["discarded"], 1)
            self.assertEqual(discard_due(7)["discarded"], 0)
        follow.refresh_from_db()
        self.assertEqual(follow.status, "discarded")

    def test_missing_discovery_no_retroactive_decision(self):
        row = self.row(1)
        ProfileVacancyDiscovery.objects.filter(vacancy=row.vacancy).delete()
        job = Reactivation.objects.create(user=self.user)
        self.assertEqual(reconcile_account(job.pk)["unknown"], 1)
        self.assertFalse(VacancyFollowUp.objects.exists())


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import connections
from django.test import TransactionTestCase


class ConcurrencyTests(TransactionTestCase):
    def race(self, action):
        barrier = Barrier(2)

        def submit(_):
            try:
                barrier.wait(timeout=5)
                return action()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(submit, range(2)))

    def test_concurrent_close_has_one_revision(self):
        self.race(lambda: close_day(timezone.localdate()))
        self.assertEqual(QualityDay.objects.get().revision, 1)

    def test_two_consumers_only_one_completion(self):
        user = get_user_model().objects.create_user("race-test")
        job = Reactivation.objects.create(user=user)
        results = self.race(lambda: reconcile_account(job.pk))
        self.assertEqual(results.count(None), 1)
        job.refresh_from_db()
        self.assertIsNotNone(job.finished_at)


class StagingLoadTests(Synthetic):
    def test_seven_days_with_210_scores_no_transport(self):
        from unittest.mock import patch

        from django.conf import settings
        from django.db import connection
        from django.test import Client
        from django.test.utils import CaptureQueriesContext

        from config.celery import app

        app.loader.import_default_modules()
        for task in (
            "operations.quality_watch",
            "operations.reconcile_account",
            "operations.recover_reactivations",
        ):
            self.assertIn(task, app.tasks)
            self.assertEqual(settings.CELERY_TASK_ROUTES[task]["queue"], "matching_v2")
        with patch(
            "requests.sessions.Session.request",
            side_effect=AssertionError("external HTTP"),
        ):
            reports = []
            for n in range(7):
                run = self.cycle(self.time + timedelta(days=n))
                for i in range(30):
                    self.row((i % 10 + 1) / 2, run, seconds=i + 1)
                with CaptureQueriesContext(connection) as queries:
                    report = close_day(run.started_at.date())
                self.assertLess(len(queries), 70)
                reports.append(report)
            summary = summarize(reports)
            self.assertEqual(
                summary["timings"][2][1],
                dict(n=210, average=15.5, median=15.5, p95=29, maximum=30),
            )
            self.assertEqual(
                sum(r.metrics["totals"]["recommended"] for r in reports), 63
            )
            self.assertEqual(QualitySample.objects.count(), 42)
            url = reverse("operations:quality")
            page = self.client.get(url, {"span": 7}, HTTP_USER_AGENT="Mobile")
            self.assertContains(page, "210")
            self.assertContains(page, "Guardar revisión", count=42)
            self.assertFalse(AIHTTPCall.objects.exists())
            self.assertFalse(VacancyFollowUp.objects.exists())
            secure = Client(enforce_csrf_checks=True)
            secure.force_login(self.admin)
            self.assertEqual(secure.post(url, {}).status_code, 403)


class SnapshotTests(Synthetic):
    def test_review_after_reconfirmation_and_tampering(self):
        from matching.audit import capture
        from operations.quality import changed
        snap = capture({"title": "Desarrollo", "description": "Aplicaciones Angular"},
                       [{"statement": "Angular y Scrum", "source_excerpt": "synthetic secret"}],
                       ["Falta Angular y Jira"])
        self.assertNotIn("synthetic secret", str(snap))
        self.assertEqual(snap["signals"], ["angular"])
        row = self.row(2, self.cycle(), scoring_snapshot=snap)
        Vacancy.objects.filter(pk=row.vacancy_id).update(
            description="Nueva ficha", details_confirmed_at=timezone.now()
        )
        sample = close_day(self.time.date()).samples.get()
        self.assertFalse(changed(sample))
        page = self.client.get(reverse("operations:quality"))
        self.assertContains(page, "Aplicaciones Angular")
        self.assertNotContains(page, "Nueva ficha")
        sample.analysis.scoring_snapshot["vacancy"]["title"] = "Cambio"
        self.assertTrue(changed(sample))

    def test_cross_day_threshold_and_scope(self):
        from matching.audit import capture
        facts = {"title": "Operaciones", "description": "Gestión de inventarios"}
        snap = capture(facts, [], [])
        self.row(3, self.cycle(), scoring_snapshot=snap)
        run = self.cycle(self.time + timedelta(days=1))
        a = self.row(4, run, scoring_snapshot=snap)
        self.row(4, run, scoring_snapshot=capture(facts, [{"statement": "SAP"}], []))
        self.row(4, run, scoring_snapshot=capture(dict(facts, location="Bogotá"), [], []))
        self.row(4, run, scoring_snapshot=snap, is_provisional=True)
        for _ in range(2):
            report = close_day(self.time.date() + timedelta(days=1))
            self.assertEqual(report.metrics["totals"]["verified"], 3)
            self.assertEqual(report.metrics["totals"]["inconsistent"], 1)
            self.assertEqual(report.samples.get(inconsistent=True).analysis_id, a.pk)
            self.assertEqual(report.revision, 1)
        self.assertFalse(AIHTTPCall.objects.exists())

    def test_negative_and_substring(self):
        from matching.audit import contradictions
        self.assertEqual(contradictions(["Falta Java y SAP"], [{"statement": "JavaScript"}, {"statement":"Sin SAP"}]), [])
        self.assertEqual(contradictions(["Experiencia en SQL"], [{"statement": "SQL"}]), [])

    def test_228_synthetic_decisions_and_telemetry(self):
        from matching.audit import capture
        run = self.cycle()
        RefreshWorkItem.objects.filter(source_run=run).update(
            source="magneto_co", source_diagnostics={"events": [
                dict(phase="titles", location="rionegro", category="timeout"),
                dict(phase="details", location="bello", category="http_503"),
            ]}
        )
        for n in range(228):
            snapshot = capture(
                {"title": f"Analista {n // 2}", "description": "Programar y probar aplicaciones"},
                [{"statement": "Angular"}], ["Falta Angular"] if n % 3 == 0 else [],
            )
            self.row(4 if n % 2 else 2, run, scoring_snapshot=snapshot)
        report = close_day(self.time.date())
        self.assertEqual(report.metrics["totals"]["inconsistent"], 228)
        self.assertEqual(report.metrics["totals"]["contradictions"], 76)
        self.assertEqual(report.metrics["totals"]["recommended"], 114)
        self.assertEqual(report.samples.count(), 6)
        self.assertEqual(close_day(self.time.date()).revision, 1)
        self.assertContains(self.client.get(reverse("operations:quality")), "details · bello · http_503")
        self.assertFalse(AIHTTPCall.objects.exists())


class GeographicMonitorTests(Synthetic):
    def test_geo_breakdown_and_empty_vs_failure(self):
        run = self.cycle()
        RefreshWorkItem.objects.filter(source_run=run).update(
            source="elempleo_co", source_diagnostics={"events": [
                dict(phase="titles", location="medellin", category="empty"),
                dict(phase="titles", location="bello", category="http_404"),
            ], "geography": {"incompatible": 3, "pending_verification": 2, "compatible": 10, "potential": 4}}
        )
        report = close_day(self.time.date())
        self.assertEqual(report.metrics["geography"]["elempleo_co · incompatible"], 3)
        self.assertEqual(close_day(self.time.date()).revision, 1)
        page = self.client.get(reverse("operations:quality"))
        for text in ("El Empleo · Excluidas · 3", "Pendientes de verificación · 2",
                     "Potencialmente recuperadas · 4", "medellin · empty", "bello · http_404"):
            self.assertContains(page, text)
