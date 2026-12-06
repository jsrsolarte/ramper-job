import json
from unittest.mock import Mock, patch

from django.test import TestCase, override_settings
from django.db import transaction
from requests import HTTPError, Timeout

from matching.client import defer_http_metrics, request_model_keywords, OmniRouteError
from matching.models import AIHTTPCall


@override_settings(OMNIROUTE_BASE_URL='http://gateway/v1', OMNIROUTE_MODEL='auto',
                   OMNIROUTE_API_KEY='', OMNIROUTE_TIMEOUT_SECONDS=5)
class HTTPCallTelemetryTests(TestCase):
    def request_keywords(self):
        return request_model_keywords(profile_evidence=[], search_phrases=[], locations=[],
                                      remote_ok=False, prompt='synthetic', parameters={})

    @patch('matching.client.requests.post')
    def test_unsupported_schema_and_compatible_call_are_distinct(self, post):
        rejected = Mock(status_code=400)
        rejected.json.return_value = {'error': {'code': 'unsupported_response_format'}}
        rejected.raise_for_status.side_effect = HTTPError(response=rejected)
        response = Mock()
        response.json.return_value = {'choices': [{'message': {'content': '{"keywords": ["SQL"]}'}}],
                                      'model': 'unverified-model',
                                      'usage': {'prompt_tokens': 3, 'completion_tokens': 4}}
        post.side_effect = [rejected, response]
        self.request_keywords()
        calls = list(AIHTTPCall.objects.order_by('pk'))
        self.assertEqual([call.kind for call in calls], ['initial', 'compatibility'])
        self.assertEqual(calls[0].operation_id, calls[1].operation_id)
        self.assertEqual((calls[0].http_outcome, calls[1].http_outcome), ('failed', 'succeeded'))
        self.assertEqual(calls[1].validation_outcome, 'parsed')
        self.assertEqual(calls[1].effective_model, '')
        self.assertEqual((calls[1].input_tokens, calls[1].output_tokens), (3, 4))
        self.assertNotIn('synthetic', str(list(AIHTTPCall.objects.values())))

    @patch('matching.client.requests.post', side_effect=Timeout())
    def test_timeout_does_not_fallback(self, post):
        with self.assertRaises(OmniRouteError):
            self.request_keywords()
        self.assertEqual(post.call_count, 1)
        self.assertEqual(AIHTTPCall.objects.get().error_category, 'omniroute.timeout')

    @patch('matching.client.recover_unambiguous_json_syntax', return_value=None)
    @patch('matching.client.requests.post')
    def test_repair_has_schema_and_one_bounded_compatibility_fallback(self, post, recovery):
        malformed = Mock()
        malformed.json.return_value = {'choices': [{'message': {'content': '{"keywords":["SQL"],}'}}]}
        rejected = Mock(status_code=400)
        rejected.json.return_value = {'error': {'code': 'unsupported_response_format'}}
        rejected.raise_for_status.side_effect = HTTPError(response=rejected)
        repaired = Mock()
        repaired.json.return_value = {'choices': [{'message': {'content': '{"keywords":["SQL"]}'}}]}
        post.side_effect = [malformed, rejected, repaired]
        self.assertEqual(self.request_keywords().content, {'keywords': ['SQL']})
        self.assertIn('response_format', post.call_args_list[1].kwargs['json'])
        self.assertNotIn('response_format', post.call_args_list[2].kwargs['json'])
        calls = list(AIHTTPCall.objects.order_by('pk'))
        self.assertEqual([c.kind for c in calls], ['initial', 'repair', 'repair_fallback'])
        self.assertEqual(len({c.operation_id for c in calls}), 1)
        self.assertEqual(calls[0].validation_outcome, 'format_error')

    @patch('matching.client.requests.post')
    def test_authentication_error_never_triggers_compatibility(self, post):
        rejected = Mock(status_code=401)
        rejected.json.return_value = {'error': {'code': 'unsupported_response_format'}}
        rejected.raise_for_status.side_effect = HTTPError(response=rejected)
        post.return_value = rejected
        with self.assertRaises(OmniRouteError):
            self.request_keywords()
        self.assertEqual(post.call_count, 1)

    @patch('matching.client.requests.post')
    def test_unambiguous_syntax_is_recovered_without_a_second_request(self, post):
        response = Mock()
        response.json.return_value = {'choices': [{'message': {'content': '{"keywords":["SQL",],}'}}]}
        post.return_value = response
        result = self.request_keywords()
        self.assertEqual(result.content, {'keywords': ['SQL']})
        self.assertEqual(result.format_action, 'local_repair')
        post.assert_called_once()
        self.assertEqual(AIHTTPCall.objects.get().validation_outcome, 'parsed')

    @patch('matching.client.requests.post')
    def test_truncated_initial_response_does_not_request_a_repair(self, post):
        response = Mock()
        response.json.return_value = {'choices': [{'finish_reason': 'length', 'message': {'content': '{"keywords":['}}]}
        post.return_value = response
        with self.assertRaises(OmniRouteError) as caught:
            self.request_keywords()
        self.assertEqual(caught.exception.category, 'omniroute.truncated')
        post.assert_called_once()
        call = AIHTTPCall.objects.get()
        self.assertEqual((call.finish_reason, call.error_category), ('length', 'omniroute.truncated'))

    @patch('matching.client.requests.post', side_effect=Timeout())
    def test_deferred_events_survive_inner_business_rollback(self, post):
        with self.assertRaises(OmniRouteError):
            with defer_http_metrics():
                with transaction.atomic():
                    self.request_keywords()
        self.assertEqual(AIHTTPCall.objects.get().error_category, 'omniroute.timeout')

    @patch('matching.models.AIHTTPCall.objects.create', side_effect=RuntimeError('test'))
    @patch('matching.client.requests.post')
    def test_metrics_failure_does_not_block_result(self, post, write):
        response = Mock()
        response.json.return_value = {'choices': [{'message': {'content': json.dumps({'keywords': ['SQL']})}}]}
        post.return_value = response
        self.assertEqual(self.request_keywords().content, {'keywords': ['SQL']})
