from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings
from redis import RedisError
from requests import HTTPError

from matching import client, gateway


@override_settings(OMNIROUTE_GUARDS=True, OMNIROUTE_CONCURRENCY=2, OMNIROUTE_MODEL="auto",
                   OMNIROUTE_BASE_URL="http://example.invalid",
                   OMNIROUTE_ROUTES={"scoring": ("first", "second")})
class GatewayTests(SimpleTestCase):
    def setUp(self):
        store = patch("matching.gateway._store")
        self.store = store.start().return_value
        self.addCleanup(store.stop)
        self.store.ttl.return_value = -2

    def test_routes_skip_paused_without_expanding_allowlist(self):
        self.store.ttl.side_effect = [10, -2, -2, 40, 20]
        self.assertEqual(gateway.choose_route("scoring"), "second")
        self.assertEqual(gateway.choose_route("organization"), "auto")
        with self.assertRaises(client.OmniRouteError) as caught:
            gateway.choose_route("scoring")
        self.assertEqual(caught.exception.retry_after, 20)

    @patch("matching.client._write_http_call")
    @patch("matching.client.requests.post")
    def test_no_http_or_metrics_when_slots_full_or_redis_down(self, post, write):
        self.store.lock.return_value.acquire.return_value = False
        self.store.ttl.side_effect = [-2, RedisError()]
        for category in ("omniroute.busy", "omniroute.guard_unavailable"):
            with self.assertRaises(client.OmniRouteError) as caught:
                client.request_model_organization(vacancy={}, prompt="", parameters={})
            self.assertEqual(caught.exception.category, category)
        self.assertEqual(self.store.lock.call_count, 2)
        post.assert_not_called()
        write.assert_not_called()

    @patch("matching.client._write_http_call")
    @patch("matching.client.requests.post")
    def test_quota_wait_releases_slot_and_preserves_category(self, post, write):
        response = Mock(status_code=429, headers={"Retry-After": "321"})
        response.raise_for_status.side_effect = HTTPError(response=response)
        post.return_value = response
        with self.assertRaises(client.OmniRouteError) as caught:
            client.request_model_organization(vacancy={}, prompt="", parameters={})
        self.assertEqual(post.call_args.kwargs["json"]["reasoning"], {"effort": "minimal"})
        self.assertEqual(write.call_args.kwargs["error_category"], "omniroute.http_429")
        self.assertEqual(self.store.eval.call_args.args[-1], 321)
        self.assertGreaterEqual(gateway.retry_delay(caught.exception, 0), 321)
        self.store.lock.return_value.release.assert_called_once()

    @patch("matching.gateway.time", return_value=0)
    def test_wait_formats(self, now):
        self.assertEqual(gateway.retry_after("Thu, 01 Jan 1970 00:01:00 GMT"), 60)
        self.assertEqual(gateway.retry_after("invalid"), 0)

    def test_only_transient_transport_failures_pause_route(self):
        for category in ["omniroute.truncated", "omniroute.invalid_json", "omniroute.http_502",
                         "omniroute.http_503", "omniroute.timeout"]:
            with self.assertRaises(client.OmniRouteError):
                with gateway.admission("first"):
                    raise client.OmniRouteError("", category=category)
        self.assertEqual([c.args[-1] for c in self.store.eval.call_args_list], [30, 60, 45])

    def test_extraction_pause_is_revision_specific_and_resets(self):
        self.store.incr.return_value = 2
        self.store.ttl.side_effect = [-2, 599, -2, -2]
        with self.assertRaises(client.OmniRouteError):
            with gateway.extraction_window(1, 3):
                raise client.OmniRouteError("", category="evidence.invalid")
        self.store.set.assert_called_once_with("ramper:gateway:cv:1:3", 1, ex=600)
        with self.assertRaises(client.OmniRouteError) as caught:
            with gateway.extraction_window(1, 3):
                self.fail("Repeated extraction")
        self.assertEqual(caught.exception.retry_after, 599)
        with gateway.extraction_window(2, 3), gateway.extraction_window(1, 3):
            pass
        self.assertEqual(self.store.delete.call_count, 2)

    def test_retry_budget_and_configuration_errors(self):
        self.assertFalse(gateway.should_retry(client.OmniRouteError("", category="omniroute.http_401"), 0, 3))
        exc = client.OmniRouteError("", category="omniroute.timeout")
        self.assertTrue(gateway.should_retry(exc, 1, 3))
        self.assertFalse(gateway.should_retry(exc, 3, 3))
        self.assertGreater(gateway.retry_delay(exc, 2), gateway.retry_delay(exc, 1))
