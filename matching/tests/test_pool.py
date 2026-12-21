from unittest.mock import Mock, patch

from django.test import TestCase, override_settings
from requests import HTTPError, Timeout

from matching import client, gateway
from matching.models import AIHTTPCall


def reply(content, finish="stop"):
    response = Mock(headers={})
    response.json.return_value = {"choices": [{"finish_reason": finish, "message": {"content": content}}]}
    return response


def rejected(status):
    response = Mock(status_code=status, headers={})
    response.json.return_value = {"error": {}}
    response.raise_for_status.side_effect = HTTPError(response=response)
    return response


@override_settings(OMNIROUTE_BASE_URL="http://example.invalid", OMNIROUTE_GUARDS=False,
                   OMNIROUTE_PRIMARY_POOL=("first/model",), OMNIROUTE_BACKUP_MODEL="cx/test")
class PoolTests(TestCase):
    def organize(self):
        return client.request_model_organization(vacancy={}, prompt="Synthetic", parameters={})

    @patch("matching.client.requests.post")
    def test_primary_success(self, post):
        post.return_value = reply({"summary": "válido"})
        self.organize()
        post.assert_called_once()
        self.assertEqual(AIHTTPCall.objects.get().validation_outcome, "valid")

    @patch("matching.client.requests.post")
    def test_only_one_backup_including_bad_http_200(self, post):
        for failure in (Timeout(), rejected(429), rejected(502), rejected(503), reply({}, "length"),
                        reply('{"summary":'), reply({"summary": []})):
            with self.subTest(failure=failure):
                post.reset_mock()
                post.side_effect = [failure, reply({"summary": "respaldo"})]
                result = self.organize()
                calls = AIHTTPCall.objects.filter(
                    operation_id=AIHTTPCall.objects.get(pk=result.http_call_id).operation_id).order_by("pk")
                self.assertEqual(list(calls.values_list("kind", "requested_model")),
                                 [("initial", "first/model"), ("backup", "cx/test")])
                self.assertEqual(post.call_count, 2)
                self.assertTrue(calls[0].error_category)
                self.assertEqual(calls[1].validation_outcome, "valid")

    @patch("matching.client.requests.post")
    def test_reference_outside_cv(self, post):
        def fact(i):
            return reply({"facts": [{"source_id": i, "category": "experience"}], "keywords": []})
        post.side_effect = [fact(2), fact(1)]
        result = client.request_model_profile_artifacts(fragments=["Ventas"], search_phrases=[],
            locations=[], remote_ok=False, prompt="Test", parameters={})
        self.assertEqual(result.content["facts"][0]["source_id"], 1)
        self.assertEqual(post.call_count, 2)

    @patch("matching.client.requests.post")
    def test_no_repair_or_third_attempt(self, post):
        post.side_effect = [reply('{"summary":'), reply({}, "length")]
        with self.assertRaises(client.OmniRouteError) as error:
            self.organize()
        self.assertEqual(post.call_count, 2)
        self.assertFalse(gateway.should_retry(error.exception, 0, 3))

    @patch("matching.client.requests.post")
    def test_no_backup_on_denied_access(self, post):
        post.return_value = rejected(401)
        with self.assertRaises(client.OmniRouteError):
            self.organize()
        post.assert_called_once()

    @override_settings(OMNIROUTE_GUARDS=True, OMNIROUTE_PRIMARY_POOL=("first/a", "second/b"))
    @patch("matching.gateway._store")
    def test_rotate_skip_cooldown_and_exhaust_pool(self, store):
        store.return_value.incr.side_effect = [1, 2, 3, 4]
        store.return_value.ttl.side_effect = [-2, -2, -2, -2, 30, -2, -2, 10, 40]
        self.assertEqual([gateway.primary_route("organization") for _ in range(4)],
                         ["first/a", "second/b", "second/b", None])

    def test_reject_alias_or_reserved_provider(self):
        for name in ["auto", "cx/other", "openrouter/openrouter/free"]:
            with self.settings(OMNIROUTE_PRIMARY_POOL=(name,)), self.assertRaises(client.OmniRouteError):
                self.organize()

    @patch("matching.client.requests.post")
    def test_no_facts_in_last_piece_uses_backup(self, post):
        post.side_effect = [reply({"facts": [], "keywords": []}),
                            reply({"facts": [{"source_id": 1, "category": "skill"}], "keywords": []})]
        result = client.request_model_profile_artifacts(fragments=["SQL"], search_phrases=[],
            locations=[], remote_ok=False, prompt="Test", parameters={}, require_facts=True)
        self.assertEqual(len(result.content["facts"]), 1)
        self.assertEqual(post.call_count, 2)

    @patch("matching.client.requests.post")
    def test_invalid_score_goes_directly_to_backup(self, post):
        post.side_effect = [reply({"rubric_version": 2}), reply({"rubric_version": 0})]
        with self.assertRaises(client.OmniRouteError):
            client.request_model_analysis(profile_evidence=[], search_phrases=[], locations=[],
                remote_ok=False, vacancy={}, prompt="Test", parameters={})
        self.assertEqual([c.kwargs["json"]["model"] for c in post.call_args_list], ["first/model", "cx/test"])
        self.assertEqual(AIHTTPCall.objects.filter(validation_outcome="invalid").count(), 2)

    @override_settings(OMNIROUTE_PRIMARY_POOL=("cf/@cf/mistral/test", "groq/test"))
    def test_cloudflare_excluded_before_rotation_only_for_evidence_and_scores(self):
        with patch("matching.gateway.random.choice", side_effect=lambda routes: routes[0]):
            for stage in ("scoring", "profile_evidence"):
                self.assertEqual(gateway.primary_route(stage), "groq/test")
            self.assertEqual(gateway.primary_route("organization"), "cf/@cf/mistral/test")

    @override_settings(OMNIROUTE_PRIMARY_POOL=("cf/@cf/test",))
    def test_only_cloudflare_goes_straight_to_allowed_backup(self):
        self.assertIsNone(gateway.primary_route("scoring"))
        with self.settings(OMNIROUTE_BACKUP_MODEL="cloudflare/test"), self.assertRaises(client.OmniRouteError):
            gateway.primary_route("profile_evidence")

    @patch("matching.client._request_model_json")
    def test_exact_alternative_takes_precedence_regardless_of_order(self, request):
        for goals in (["Coordinador", "Asesor"], ["Asesor", "Coordinador"], ["Coordinador"]):
            client.request_model_analysis(profile_evidence=[], search_phrases=goals, locations=[],
                remote_ok=False, vacancy={"title": " ASESOR "}, prompt="Test", parameters={}, check_level=True)
            self.assertEqual(request.call_args.kwargs["input_data"]["search_phrases"], ["Asesor"] if "Asesor" in goals else goals)
            self.assertEqual("coincide exactamente" in request.call_args.kwargs["prompt"], "Asesor" in goals)

    @patch("matching.client.requests.post")
    def test_false_seniority_penalty_retries_but_real_skill_gap_remains(self, post):
        from .test_calibration import perfect
        invalid = perfect()
        invalid["level_gap"] = {"target": "", "duty": ""}
        invalid["score_breakdown"]["alignment"].update(
            score=0, status="contradicho", evidence="El perfil busca liderar y la oferta es subordinada.")
        valid = perfect()
        valid["level_gap"] = {"target": "", "duty": ""}
        valid["score_breakdown"]["skills"].update(score=0.5, status="parcial", evidence="Falta Excel")
        valid["gaps"] = ["Falta Excel"]
        post.side_effect = [reply(invalid), reply(valid)]
        result = client.request_model_analysis(profile_evidence=[], search_phrases=["Gerente", "Asesor"],
            locations=[], remote_ok=False, vacancy={"title": "Asesor"}, prompt="Test", parameters={}, check_level=True)
        self.assertEqual(result.content, valid)
        self.assertEqual(post.call_count, 2)

    @override_settings(OMNIROUTE_PRIMARY_POOL=("groq/openai/gpt-oss-120b", "agy/test"))
    @patch("matching.gateway.random.choice", side_effect=lambda routes: routes[0])
    def test_large_score_skips_only_the_measured_route(self, choose):
        limit = gateway.GROQ_SCORE_INPUT_BYTES
        self.assertEqual(gateway.primary_route("scoring", input_bytes=limit), "groq/openai/gpt-oss-120b")
        self.assertEqual(gateway.primary_route("scoring", input_bytes=limit + 1), "agy/test")
        self.assertEqual(gateway.primary_route("profile_evidence", input_bytes=limit + 1), "groq/openai/gpt-oss-120b")
        with self.settings(OMNIROUTE_PRIMARY_POOL=("groq/openai/gpt-oss-120b",)):
            self.assertIsNone(gateway.primary_route("scoring", input_bytes=limit + 1))

    @override_settings(OMNIROUTE_PRIMARY_POOL=("groq/openai/gpt-oss-120b", "agy/test"))
    @patch("matching.client._validated_attempt")
    def test_size_uses_utf8_bytes_without_removing_evidence(self, attempt):
        facts = [{"source_excerpt": "á" * (gateway.GROQ_SCORE_INPUT_BYTES // 2 + 1)}]
        client.request_model_analysis(profile_evidence=facts, search_phrases=[], locations=[],
            remote_ok=False, vacancy={}, prompt="Prueba", parameters={})
        attempt.assert_called_once()
        self.assertEqual(attempt.call_args.kwargs["model"], "agy/test")
        self.assertEqual(attempt.call_args.kwargs["input_data"]["profile_evidence"], facts)


class RouteSafetyTests(TestCase):
    model = "openrouter/nvidia/nemotron-3-ultra-550b-a55b:free"

    def test_only_public_organization(self):
        for stage in ["profile_evidence", "keywords", "title_preselection", "scoring", "unknown"]:
            self.assertFalse(gateway.route_allowed(stage, self.model))
        self.assertTrue(gateway.route_allowed("organization", self.model))
        self.assertTrue(gateway.route_allowed("scoring", "openrouter/other"))

    @override_settings(OMNIROUTE_GUARDS=True)
    @patch("matching.gateway._store")
    def test_missing_endpoint_vs_quota(self, store):
        store.return_value.ttl.return_value = -2
        for code, hint, wait in [(404, 0, 1800), (429, 0, 120), (429, 3600, 3600)]:
            response = rejected(code)
            category = client._classify_http_error(response, code)
            self.assertEqual(category, f"omniroute.http_{code}")
            with self.assertRaises(gateway.OmniRouteError):
                with gateway.admission(self.model):
                    raise gateway.OmniRouteError("test", category=category, retry_after=hint)
            self.assertEqual(store.return_value.eval.call_args.args[-1], wait)

    def test_keep_all_nonempty_warnings_and_duplicate_references(self):
        quality = {"company_text_removed": [], "portal_text_removed": ["X"], "conflicts": []}
        data = {"vacancy": {"quality": quality}, "profile_evidence": [
            dict(id=i, source_excerpt="Inventarios") for i in ("a", "b")]}
        result = client._compact_score_input(data)
        self.assertEqual(result["vacancy"]["quality"], {"portal_text_removed": ["X"], "conflicts": []})
        self.assertEqual(result["profile_evidence"], data["profile_evidence"])
        self.assertIn("company_text_removed", quality)
