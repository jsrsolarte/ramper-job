import json
from unittest.mock import Mock, patch

from django.test import TestCase, TransactionTestCase, override_settings
from django.db import connection, transaction
from requests import HTTPError, Timeout

from matching.client import defer_http_metrics, mark_model_validation, request_model_keywords, OmniRouteError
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
                                      'usage': {'prompt_tokens': 3, 'completion_tokens': 4, 'completion_tokens_details': {'reasoning_tokens': 2}}}
        post.side_effect = [rejected, response]
        self.request_keywords()
        calls = list(AIHTTPCall.objects.order_by('pk'))
        self.assertEqual([call.kind for call in calls], ['initial', 'compatibility'])
        self.assertEqual(calls[0].operation_id, calls[1].operation_id)
        self.assertEqual((calls[0].http_outcome, calls[1].http_outcome), ('failed', 'succeeded'))
        self.assertEqual(calls[1].validation_outcome, 'parsed')
        self.assertEqual(calls[1].effective_model, '')
        self.assertEqual((calls[1].input_tokens, calls[1].output_tokens), (3, 4))
        self.assertEqual((calls[1].requested_output_tokens, calls[1].reasoning_tokens), (512, 2))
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
        malformed.headers = {'x-omniroute-model': '@cf/first/model', 'x-omniroute-provider': 'cf'}
        malformed.json.return_value = {'model': '@cf/first/model', 'choices': [{'message': {'content': '{"keywords":["SQL"],}'}}]}
        rejected = Mock(status_code=400)
        rejected.json.return_value = {'error': {'code': 'unsupported_response_format'}}
        rejected.raise_for_status.side_effect = HTTPError(response=rejected)
        repaired = Mock()
        repaired.headers = {'x-omniroute-model': 'other/second-model', 'x-omniroute-provider': 'other'}
        repaired.json.return_value = {'model': 'other/second-model', 'choices': [{'message': {'content': '{"keywords":["SQL"]}'}}]}
        post.side_effect = [malformed, rejected, repaired]
        self.assertEqual(self.request_keywords().content, {'keywords': ['SQL']})
        self.assertIn('response_format', post.call_args_list[1].kwargs['json'])
        self.assertNotIn('response_format', post.call_args_list[2].kwargs['json'])
        self.assertEqual([call.kwargs['json']['max_tokens'] for call in post.call_args_list], [512, 512, 512])
        calls = list(AIHTTPCall.objects.order_by('pk'))
        self.assertEqual([c.kind for c in calls], ['initial', 'repair', 'repair_fallback'])
        self.assertEqual(len({c.operation_id for c in calls}), 1)
        self.assertEqual(calls[0].validation_outcome, 'format_error')
        self.assertEqual([c.effective_model for c in calls], ['@cf/first/model', '', 'other/second-model'])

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

    @patch('matching.client.requests.post')
    def test_length_with_missing_or_null_content_is_truncated(self, post):
        for choice in (
            {'finish_reason': 'length', 'message': {'content': None}},
            {'finish_reason': 'length', 'message': {}},
            {'finish_reason': 'length'},
        ):
            with self.subTest(choice=choice):
                AIHTTPCall.objects.all().delete()
                post.reset_mock()
                response = Mock()
                response.json.return_value = {'choices': [choice],
                                              'usage': {'prompt_tokens': 12, 'completion_tokens': 34}}
                post.return_value = response
                with self.assertRaises(OmniRouteError) as caught:
                    self.request_keywords()
                self.assertEqual(caught.exception.category, 'omniroute.truncated')
                self.assertEqual((caught.exception.input_tokens, caught.exception.output_tokens), (12, 34))
                post.assert_called_once()
                call = AIHTTPCall.objects.get()
                self.assertEqual((call.finish_reason, call.error_category, call.input_tokens, call.output_tokens),
                                 ('length', 'omniroute.truncated', 12, 34))

    @patch('matching.client.requests.post')
    def test_missing_content_without_length_and_malformed_choices_remain_invalid(self, post):
        for choices in ([{'finish_reason': 'stop', 'message': {'content': None}}],
                        [{'message': {}}], [], [None]):
            with self.subTest(choices=choices):
                AIHTTPCall.objects.all().delete()
                response = Mock()
                response.json.return_value = {'choices': choices}
                post.return_value = response
                with self.assertRaises(OmniRouteError) as caught:
                    self.request_keywords()
                self.assertEqual(caught.exception.category, 'omniroute.invalid_shape')
                self.assertEqual(AIHTTPCall.objects.get().error_category, 'omniroute.invalid_shape')

    @patch('matching.client.requests.post', side_effect=Timeout())
    def test_deferred_events_survive_inner_business_rollback(self, post):
        with self.assertRaises(OmniRouteError):
            with defer_http_metrics():
                with transaction.atomic():
                    self.request_keywords()
        self.assertEqual(AIHTTPCall.objects.get().error_category, 'omniroute.timeout')

    @patch('matching.client._metrics_database_alias', side_effect=RuntimeError('test'))
    @patch('matching.client.requests.post')
    def test_metrics_failure_does_not_block_result(self, post, write):
        response = Mock()
        response.json.return_value = {'choices': [{'message': {'content': json.dumps({'keywords': ['SQL']})}}]}
        post.return_value = response
        self.assertEqual(self.request_keywords().content, {'keywords': ['SQL']})

    @patch('matching.client.requests.post')
    def test_effective_model_requires_consistent_correlated_headers_and_body(self, post):
        response = Mock()
        response.headers = {'x-omniroute-model': '@cf/mistral/model-v1', 'x-omniroute-provider': 'cf'}
        response.json.return_value = {'model': '@cf/mistral/model-v1',
                                      'choices': [{'message': {'content': '{"keywords": []}'}}]}
        post.return_value = response
        self.request_keywords()
        call = AIHTTPCall.objects.get()
        self.assertEqual((call.requested_model, call.effective_model, call.provider),
                         ('auto', '@cf/mistral/model-v1', 'cf'))

    @patch('matching.client.requests.post')
    def test_mismatched_model_metadata_stays_unknown(self, post):
        response = Mock()
        response.headers = {'x-omniroute-model': 'provider/model-one', 'x-omniroute-provider': 'provider'}
        response.json.return_value = {'model': 'provider/model-two',
                                      'choices': [{'message': {'content': '{"keywords": []}'}}]}
        post.return_value = response
        self.request_keywords()
        self.assertEqual(AIHTTPCall.objects.get().effective_model, '')

    @patch('matching.client.requests.post')
    def test_model_metadata_never_persists_credentials(self, post):
        response = Mock()
        response.headers = {'x-omniroute-model': 'sk-sensitive-token', 'x-omniroute-provider': 'cf'}
        response.json.return_value = {'model': 'sk-sensitive-token',
                                      'choices': [{'message': {'content': '{"keywords": []}'}}]}
        post.return_value = response
        self.request_keywords()
        self.assertEqual(AIHTTPCall.objects.get().effective_model, '')
        self.assertNotIn('sk-sensitive-token', str(list(AIHTTPCall.objects.values())))


@override_settings(OMNIROUTE_BASE_URL='http://gateway/v1', OMNIROUTE_MODEL='auto',
                   OMNIROUTE_API_KEY='', OMNIROUTE_TIMEOUT_SECONDS=5)
class HTTPCallDurabilityTests(TransactionTestCase):
    databases = {'default', 'ai_metrics'}

    @patch('matching.client.requests.post')
    def test_outer_business_rollback_preserves_http_call_and_validation(self, post):
        if connection.vendor != 'postgresql':
            self.skipTest('Requires PostgreSQL independent connections')
        response = Mock()
        response.headers = {'x-omniroute-model': '@cf/example/model', 'x-omniroute-provider': 'cf'}
        response.json.return_value = {'model': '@cf/example/model',
                                      'choices': [{'message': {'content': '{"keywords": []}'}}]}
        post.return_value = response
        with self.assertRaisesMessage(ValueError, 'rollback'):
            with transaction.atomic():
                with defer_http_metrics():
                    result = request_model_keywords(profile_evidence=[], search_phrases=[], locations=[],
                                                    remote_ok=False, prompt='synthetic', parameters={})
                    mark_model_validation(result, valid=True)
                raise ValueError('rollback')
        call = AIHTTPCall.objects.get()
        self.assertEqual((call.http_outcome, call.validation_outcome), ('succeeded', 'valid'))
        self.assertEqual(call.effective_model, '@cf/example/model')
