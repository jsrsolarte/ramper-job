from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings

from jobs.models import Vacancy
from matching import gateway
from matching.schemas import validate_analysis
from matching.tasks import _vacancy_facts
from . import test_star_rubric_schema as fixtures


class DutyTests(SimpleTestCase):
    minimum = "Experiencia en logística de cuatro años y formación profesional en administración de empresas."
    work = "Entregar pedidos, registrar guías y realizar entregas a domicilio de lunes a sábado en distribución local."

    def evaluate(self, text, *, goals=("Jefe de logística", "Docente"), title="Mensajero logístico",
                 gap="", version=15, truncated=False):
        data = _vacancy_facts(Vacancy(title=title, raw_data={"details": {"requirements": text}}))
        facts = dict(data["facts"], quality=data["quality"])
        self.assertEqual(facts["requirements"], text)
        self.assertFalse(facts.get("responsibilities"))
        if truncated:
            facts["quality"]["truncated_fields"] = ["requirements"]
        payload = fixtures.StarRubricSchemaTests().payload()
        payload["level_gap"] = {"target": "", "duty": ""}
        payload["gaps"] = [gap] if gap else []
        return validate_analysis(payload, rubric_version=3, prompt_version=version, vacancy_facts=facts, search_phrases=goals)

    def test_role_evidence(self):
        self.assertEqual(self.evaluate(self.work)["score_limit"]["code"], "individual")
        self.assertEqual(self.evaluate(self.work, version=14)["score"], 4)
        self.assertEqual(self.evaluate(self.work, goals=["Mensajero logístico"])["score"], 5)
        self.assertEqual(self.evaluate(self.work, goals=["Mensajero logístico"], truncated=True)["score"], 4)
        self.assertEqual(self.evaluate(self.work + " Dirigir un equipo de diez personas.")["score"], 5)
        self.assertEqual(self.evaluate(self.minimum + " Funciones: " + self.work)["score"], 3)

    def test_requirements_disambiguate_generic_title(self):
        result = self.evaluate("Monitorear rutas de distribución y registrar entregas de mercancías de lunes a sábado.",
                               title="Monitor remoto de oficina")
        self.assertEqual(result["score"], 3)

    def test_minimums_are_not_duties(self):
        for text in [self.minimum, "Experiencia en entregar pedidos. " + self.minimum,
                     "No deberá entregar pedidos. " + self.minimum]:
            with self.subTest(text=text):
                self.assertEqual(self.evaluate(text, goals=["Mensajero logístico"])["score_limit"]["code"], "duties")
                self.assertEqual(self.evaluate(text)["score"], 4)

    def test_consistency(self):
        for gap, expected in [("El nivel de cargos previos es superior al puesto base.", 3),
                              ("Perfil sobrecalificado para el cargo.", 3),
                              ("No hay desajuste de nivel.", 4), ("Posible sobrecalificación.", 4),
                              ("Supera los años exigidos.", 4)]:
            with self.subTest(gap=gap):
                self.assertEqual(self.evaluate(self.minimum, gap=gap)["score"], expected)

    @override_settings(OMNIROUTE_GUARDS=True)
    @patch("matching.gateway._store")
    def test_backoff(self, get_store):
        store = get_store.return_value
        pipe = MagicMock()
        store.pipeline.return_value.__enter__.return_value = pipe
        execute = pipe.incr.return_value.expire.return_value.execute
        for n, delay in enumerate([8, 30, 120, 300, 300], 1):
            execute.return_value = (n, True)
            error = gateway.OmniRouteError("test", category="validation.invalid")
            self.assertTrue(gateway.can_fallback("scoring", "test/model", error))
            store.set.assert_called_with(gateway._quality_key("scoring", "test/model"), 1, ex=delay)
        store.set.reset_mock()
        for category in ["omniroute.http_429", "omniroute.timeout", "omniroute.http_503"]:
            gateway.can_fallback("scoring", "test/model", gateway.OmniRouteError("test", category=category))
        store.set.assert_not_called()
