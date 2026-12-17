from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from redis.exceptions import RedisError

from jobs.models import Vacancy
from jobs.quality import build_vacancy_facts
from matching import client, gateway
from matching.schemas import validate_analysis
from . import test_star_rubric_schema as fixtures


class VerifiedMatchingTests(SimpleTestCase):
    intro = ("Somos una empresa que presta servicios de selección y contratación "
             "para gestionar turnos y dirigir un equipo de empresas clientes. ")
    duties = ("Funciones: entregar pedidos y registrar guías de transporte en toda la red "
              "de distribución de mercancías de la ciudad.")
    minimum = ("Se requiere experiencia de dos años en logística de transporte y "
               "distribución nacional de mercancías.")

    def vacancy(self, text, field="requirements"):
        v = Vacancy(source="elempleo_co", title="Mensajero logístico", raw_data={"details": {field: text}})
        data = build_vacancy_facts(v)
        self.assertEqual(v.raw_data["details"][field], text)
        return dict(data["facts"], quality=data["quality"])

    def evaluate(self, vacancy, goals):
        data = fixtures.StarRubricSchemaTests().payload()
        data["level_gap"] = {"target": "", "duty": ""}
        return validate_analysis(data, rubric_version=3, vacancy_facts=vacancy, search_phrases=goals)

    def test_introduction_never_proves_authority(self):
        for field in ["description", "requirements", "responsibilities"]:
            with self.subTest(field=field):
                alone = self.vacancy(self.intro, field)
                self.assertFalse(alone["quality"]["essential_content_sufficient"])
                self.assertEqual(alone["quality"]["duty_sources"], [])
                for prefix in (self.intro, self.intro.rstrip(". ") + " ", self.intro * 50):
                    data = self.vacancy(prefix + self.duties, field)
                    self.assertEqual(data[field], self.duties)
                    self.assertEqual(data["quality"]["company_text_removed"], [field])
                    self.assertEqual(self.evaluate(data, ["Director de logística"])["score"], 3)
        self.assertEqual(self.evaluate(self.vacancy(self.intro + self.duties),
                                       ["Mensajero logístico"])["score"], 5)

    def test_minimum_is_not_a_duty_and_explicit_leadership_wins(self):
        facts = self.vacancy(self.intro + self.minimum)
        result = self.evaluate(facts, ["Director de logística"])
        self.assertEqual(result["score_limit"]["code"], "unconfirmed_role")
        self.assertEqual(self.evaluate(facts, ["Mensajero logístico"])["score"], 4)
        facts = self.vacancy(self.intro + self.duties + " Dirigir un equipo y asignar turnos.")
        self.assertEqual(self.evaluate(facts, ["Director de logística"])["score"], 5)
        text = "Gestionar la contratación y selección de personal para la oficina regional de distribución."
        self.assertEqual(self.vacancy(text)["requirements"], text)

    def conflict(self, req, listing, quote, version=19, reason="Incompatibilidad explícita"):
        data = fixtures.StarRubricSchemaTests().payload()
        data.update(level_gap={"target": "", "duty": ""}, critical_requirements=[
            dict(requirement=req, status="contradicho", evidence=reason)])
        return validate_analysis(data, rubric_version=3, prompt_version=version, vacancy_facts={"requirements": listing},
                                 profile_evidence=[dict(id="f1", source_excerpt=quote)])

    def test_verified_pairs_restore_actual_quotes(self):
        for req, listing, quote in [
            ("Horario de noche", "Turno nocturno obligatorio", "Solo puedo trabajar de día. No puedo trabajar de noche"),
            ("Viaje al exterior", "Se exige viajar al extranjero", "No puedo viajar fuera del país"),
            ("Inglés C1", "Se requiere inglés nivel C1", "Mi nivel de inglés es B1"),
        ]:
            with self.subTest(req=req):
                old = self.conflict(req, listing, quote, version=18)
                self.assertEqual(old["deductions"], [])
                out = self.conflict(req, listing, quote)
                self.assertEqual(out["score"], 2.5)
                item = out["critical_requirements"][0]
                self.assertEqual(item["source_fact_id"], "f1")
                self.assertIn(item["evidence"], quote)
                self.assertIn(item["requirement"], listing)

    def test_uncertainty_never_justifies_a_deduction(self):
        for req, listing, fact in [
            ("Viajar", "Obligatorio viajar a nivel nacional", "No puedo viajar fuera del país"),
            ("Inglés B1", "Inglés B1 obligatorio", "Inglés C1"),
            ("Inglés C1", "Inglés C1 deseable", "Inglés B1"),
            ("Inglés C1", "Inglés C1 obligatorio", "Inglés B1. Inglés C2"),
            ("Trabajo de noche", "Turno diurno", "No puedo trabajar de noche"),
            ("Turno nocturno", "No se exige turno nocturno", "Disponibilidad solo diurna"),
            ("Turno nocturno", "Turno nocturno obligatorio", "Turnos rotativos"),
            ("Licencia", "Licencia", "No puedo viajar"),
        ]:
            with self.subTest(req=req, listing=listing):
                self.assertFalse(self.conflict(req, listing, fact)["deductions"])
        self.assertFalse(self.conflict("Inglés C1", "Inglés C1 obligatorio", "Inglés B1",
                                       reason="Sin evidencia de inglés")["deductions"])


@override_settings(OMNIROUTE_GUARDS=True, OMNIROUTE_PRIMARY_POOL=("agy/test",),
                   OMNIROUTE_BACKUP_MODEL="cx/test", OMNIROUTE_BASE_URL="https://example.invalid")
class RouteTests(SimpleTestCase):
    @patch("matching.gateway._store")
    def test_only_a_valid_primary_resets_scoring_streak(self, store):
        key = gateway._quality_key("scoring", "agy/test")
        gateway.record_primary_success("profile_evidence", "agy/test")
        store.assert_not_called()
        with patch("matching.client.primary_route", return_value="agy/test"), patch(
                "matching.client._validated_attempt") as attempt:
            result = client._request_model_json(prompt="", input_data={}, temperature=0, stage="scoring")
            self.assertIs(result, attempt.return_value)
            self.assertEqual(store.return_value.eval.call_args.args[1:], (2, key, key + ":failures"))
            store.return_value.eval.side_effect = RedisError("test")
            self.assertIs(client._request_model_json(prompt="", input_data={}, temperature=0, stage="scoring"),
                          attempt.return_value)
            self.assertEqual(attempt.call_count, 2)
        store.reset_mock()
        with patch("matching.client.primary_route", return_value=None), patch("matching.client._validated_attempt"):
            client._request_model_json(prompt="", input_data={}, temperature=0, stage="scoring")
            store.assert_not_called()
