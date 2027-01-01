from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import connection
from django.test import SimpleTestCase
from django.test.utils import CaptureQueriesContext

from dashboard.models import VacancyFollowUp
from jobs.computrabajo_location import resolve
from jobs.geographic_recovery import relevant
from jobs.tests.test_geography import RecoveryFixture, url, DESCRIPTION
from matching.models import AICallAttempt, AIHTTPCall, VacancyAnalysis
from operations.models import RefreshBatchProfile, RefreshWorkProfile
from profiles.models import Profile, ProfileRevision


class TextTests(SimpleTestCase):
    def test_signals(self):
        for title, description in [
            ("Asesor/Bogotá", ""), ("Diseño Guarne", ""), ("Auxiliar", "Lugar de trabajo: Cali"),
            ("Analista", "Se requiere laborar en Rionegro"), ("Medellín - Bogotá", ""),
        ]:
            with self.subTest(title=title, description=description):
                self.assertEqual(resolve(url(), "", title=title, description=description)[1]["state"], "conflict")
        self.assertEqual(resolve(url(), "", title="Calidad", description="Clientes en Cali")[0], "Medellín")
        self.assertIsNone(resolve("https://example.org", "", title="Medellín")[0])

    def test_specific_title(self):
        self.assertTrue(relevant("Analista de DISEÑO", ["diseño"]))
        self.assertFalse(relevant("Analista comercial", ["Analista de datos"]))
        self.assertFalse(relevant("Civil engineer", ["Software engineer"]))
        self.assertFalse(relevant("Ingeniero en Medellín", ["Medellín"]))


class ProfileTests(RecoveryFixture):
    def setUp(self):
        super().setUp()
        other = Profile.objects.create(owner=get_user_model().objects.create_user("synthetic2"),
            cv_file="example.pdf", search_enabled=True, revision_number=1)
        self.other = ProfileRevision.objects.create(profile=other, locations=["Medellín"], version=1)
        self.bp = RefreshBatchProfile.objects.create(batch=self.item.batch, profile=other,
                                                     profile_run=self.item.source_run)
        RefreshWorkProfile.objects.create(batch_profile=self.bp, revision_id=self.other.pk, work_item=self.item)

    def direct(self, rows, terms):
        self.item.source_diagnostics = {"vacancies_by_revision": {str(self.rev.pk): [v.pk for v in rows]}}
        self.item.search_request = {"keywords": terms}
        self.item.save()
        self.item.pk = None
        self.item.identity = "other"
        self.item.source_diagnostics = {"vacancies_by_revision": {str(self.other.pk): [v.pk for v in rows]}}
        self.item.search_request = {"keywords": ["diseño"]}
        self.item.save()
        RefreshWorkProfile.objects.create(batch_profile=self.bp, revision_id=self.other.pk, work_item=self.item)

    def test_shared_sequential_and_repeat(self):
        v = self.make(1)
        with patch("matching.recovery._dispatch_analysis") as send, self.captureOnCommitCallbacks(execute=True):
            for rev in (self.rev, self.other):
                for expected in (1, 0):
                    result = self.run_plan(apply=True, vacancy=[v.pk], revision=rev.pk)
                    self.assertEqual(result["queue_jobs"], expected)
        self.assertEqual(send.call_count, 2)
        self.assertEqual(VacancyAnalysis.objects.count(), 2)

    def test_ambiguous_and_missing(self):
        self.make(1)
        self.item.profile_links.filter(revision_id=self.other.pk).delete()
        result = self.run_plan(list_pairs=True)
        self.assertEqual(result["pairs"], result["inferred_pairs"])
        self.assertEqual(result["counts"]["inferred"], 1)
        self.assertEqual(result["counts"]["unverified_origin"], 1)
        self.item.delete()
        self.assertEqual(self.run_plan()["queue_jobs"], 0)
        with self.assertRaises(CommandError):
            self.run_plan(workers=0)

    def test_matrix(self):
        rows = []
        for i in range(84):
            title = ("Software" if i < 30 else "Diseño" if i < 50 else
                     "Diseño de software" if i < 60 else "Software Bogotá" if i < 65 else "Cocina")
            rows.append(self.make(i, title=title, description="" if i in (0, 30, 55) else DESCRIPTION))
        self.direct(rows, ["software"])
        follow = VacancyFollowUp.objects.create(profile=self.profile, vacancy=rows[50], status="applied")
        for i in range(10):
            analysis = VacancyAnalysis.objects.create(profile=self.profile, profile_revision=self.rev,
                matching_config=self.config, vacancy=rows[65+i], status="completed", score=4)
            key = uuid4()
            AICallAttempt.objects.create(analysis=analysis, stage="scoring", outcome="succeeded", duration_ms=3000,
                                        timing={"operation_id": str(key), "processing_ms": 3000})
            AIHTTPCall.objects.create(stage="scoring", operation_id=key, requested_model="groq/example",
                                      kind="initial", error_category="timeout" if i < 2 else "")
            if i < 2:
                AIHTTPCall.objects.create(stage="scoring", operation_id=key, provider="cx", kind="backup")
        with CaptureQueriesContext(connection) as queries, patch("jobs.management.commands.recover_geography.enqueue_analysis") as send:
            data = self.run_plan(list_pairs=True)
            send.assert_not_called()
        self.assertFalse(any(q["sql"].split()[0] in {"UPDATE", "DELETE", "INSERT"} for q in queries))
        self.assertEqual(self.run_plan(list_pairs=True), data)
        self.assertEqual((data["unique_vacancies"], data["queue_jobs"]), (60, 69))
        self.assertEqual(len(data["pairs"]), 69)
        one, two = data["plans"]
        self.assertEqual(one["counts"]["candidate"], 39)
        self.assertEqual(two["counts"]["candidate"], 30)
        self.assertEqual(one["counts"]["pending_verification"], 5)
        self.assertEqual(two["counts"]["pending_verification"], 5)
        self.assertEqual(one["budget"]["provider_requests"], {"groq": 37, "codex": 7.4})
        self.assertEqual(one["budget"]["ideal_seconds"], 57)
        self.assertIsNone(two["budget"]["provider_requests"])
        self.assertIsNone(two["budget"]["ideal_seconds"])
        follow.refresh_from_db()
        self.assertEqual(follow.status, "applied")
        self.assertEqual(VacancyAnalysis.objects.filter(score=4).count(), 10)
