from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.db import OperationalError
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from requests import Timeout

from matching import client, evidence, gateway, timing
from .test_pool import reply


@override_settings(OMNIROUTE_BASE_URL="http://example.invalid", OMNIROUTE_GUARDS=False,
                   OMNIROUTE_PRIMARY_POOL=("first/model",), OMNIROUTE_BACKUP_MODEL="cx/test",
                   OMNIROUTE_TIMEOUT_SECONDS=180, OMNIROUTE_PRIMARY_SCORE_TIMEOUT=25)
class DeadlineTests(TestCase):
    @patch("matching.client.requests.post")
    def test_scoring_timeout_and_single_backup(self, post):
        post.side_effect = [Timeout(), Timeout()]
        with self.assertRaises(gateway.OmniRouteError):
            client.request_model_analysis(profile_evidence=[], search_phrases=[], locations=[],
                                          remote_ok=False, vacancy={}, prompt="Test", parameters={})
        self.assertEqual([c.kwargs["timeout"] for c in post.call_args_list], [25, 180])

    @patch("matching.client.requests.post")
    def test_organization_unchanged(self, post):
        post.return_value = reply({"summary": "válido"})
        client.request_model_organization(vacancy={}, prompt="Test", parameters={})
        self.assertEqual(post.call_args.kwargs["timeout"], 180)

    @override_settings(OMNIROUTE_GUARDS=True)
    @patch("matching.gateway._store")
    def test_breaker_only_for_transient_scoring(self, store):
        for stage in ["organization", "profile_evidence", "scoring"]:
            for category in ["timeout", "http_429", "http_502", "http_503", "http_504", "connection"]:
                gateway.can_fallback(stage, "first/model", gateway.OmniRouteError("x", category="omniroute."+category))
        self.assertEqual(store.return_value.eval.call_count, 5)


class DeliveryTests(SimpleTestCase):
    def test_stage_isolation_and_cleanup(self):
        now = timezone.now()

        @timing.measured_delivery
        def run():
            timing.claim(SimpleNamespace(last_enqueued_at=now-timedelta(seconds=2),
                                         processing_started_at=now), "scoring")
            for stage, kind, ms in [("scoring", "initial", 25), ("keywords", "initial", 18),
                                    ("scoring", "backup", 7)]:
                timing.observe(stage, kind, "op", ms)
            data = timing.snapshot("scoring")
            self.assertEqual((data["queue_ms"], data["primary_ms"], data["backup_ms"]), (2000, 25, 7))
            self.assertIsNone(timing.snapshot("organization"))
            raise ValueError

        with self.assertRaises(ValueError):
            run()
        self.assertIsNone(timing.snapshot("scoring"))

    @patch("matching.evidence.ProfileEvidence.objects.filter")
    @patch("matching.evidence._ensure_profile_artifacts")
    @patch("matching.evidence.sleep")
    @patch("matching.evidence.connection")
    def test_postgres_retries(self, db, sleep, extract, query):
        query.return_value.first.return_value = None
        err = OperationalError()
        err.__cause__ = Exception()
        for code, atomic, calls in [("40P01", False, 3), ("40P01", True, 1), ("08000", False, 1)]:
            db.in_atomic_block = atomic
            err.__cause__.sqlstate = code
            extract.reset_mock()
            extract.side_effect = err
            with self.assertRaises(OperationalError):
                evidence.ensure_profile_artifacts(None, None)
            self.assertEqual(extract.call_count, calls)
        self.assertEqual(sleep.call_count, 2)
