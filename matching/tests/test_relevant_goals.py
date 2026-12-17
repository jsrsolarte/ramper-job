from unittest.mock import patch

from django.test import SimpleTestCase

from jobs.models import Vacancy
from matching.client import request_model_analysis
from matching.role_scope import relevant_goals
from matching.schemas import validate_analysis, InvalidAnalysisError
from matching.tasks import _vacancy_facts
from . import test_star_rubric_schema as fixtures


class RelevantGoalsTests(SimpleTestCase):
    goals = ["Coordinador de logística", "Director de distribución", "Docente universitario"]
    duties = "Entregar paquetes, registrar guías y verificar rutas de distribución durante la jornada."

    def evaluate(self, title, duty, goals=None, version=14, gap=None):
        payload = fixtures.StarRubricSchemaTests().payload()
        payload["level_gap"] = gap or {"target": "", "duty": ""}
        return validate_analysis(payload, rubric_version=3, prompt_version=version, search_phrases=goals or self.goals,
                                 vacancy_facts={"title": title, "description": duty})

    def test_mixed_goals_and_reversed_order(self):
        for goals in (self.goals, self.goals[::-1]):
            result = self.evaluate("Mensajero logístico", self.duties, goals)
            self.assertEqual(result["score"], 3)
            self.assertEqual(result["score_limit"]["code"], "individual")
            self.assertFalse(result["level_limit"])
            self.assertFalse(result["deductions"])
            self.assertEqual(self.evaluate("Mensajero logístico", self.duties, goals, 13)["score"], 5)

    def test_input_order_is_stable(self):
        vacancy = {"title": "Mensajero logístico"}
        self.assertEqual(relevant_goals(self.goals, vacancy), relevant_goals(self.goals[::-1], vacancy))

    def test_title_is_insufficient_and_positive_authority_takes_precedence(self):
        for duty, expected in [("", 4), ("Registrar guías sin personal a cargo.", 3),
                               ("Dirigir un equipo y entregar paquetes.", 5)]:
            with self.subTest(duty=duty):
                self.assertEqual(self.evaluate("Auxiliar de transporte", duty)["score"], expected)

    def test_generic_administrative_actions_do_not_imply_individual_work(self):
        for text in ("Registrar datos en CRM.", "Entregar informes al comité.", "Distribuir recursos."):
            self.assertEqual(self.evaluate("Asesor comercial", text, ["Jefe comercial", "Docente"])["score"], 4)

    def test_subordination_and_voluntary_move(self):
        title = "Auxiliar de transporte"
        text = self.duties + " Reporta al jefe de turno sin autonomía."
        self.assertEqual(self.evaluate(title, text)["score"], 2.5)
        self.assertEqual(self.evaluate(title, text, [title, *self.goals])["score"], 5)
        self.assertEqual(self.evaluate("Docente universitario", text)["score"], 5)

    def test_unrelated_or_unrecognized_domains(self):
        self.assertEqual(relevant_goals(self.goals, {"title": "Contable"}), self.goals)
        self.assertIn("Ventas en tienda", relevant_goals(
            ["Jefatura comercial", "Ventas en tienda"], {"title": "Asesor comercial"}))
        self.assertIn("Consultoría", relevant_goals(
            ["Gerencia comercial", "Consultoría"], {"title": "Asesor comercial"}))

    @patch("matching.client._request_model_json")
    def test_citation_contract_and_provenance(self, request):
        for text, admissible in [(self.duties, False), ("Entregar paquetes bajo supervisión directa.", True)]:
            vacancy = {"title": "Mensajero logístico", "description": text,
                       "quality": {"fields": {"x": 1}, "content_hash": "x", "truncated_fields": []}}
            request_model_analysis(profile_evidence=[], search_phrases=self.goals, locations=[],
                                   remote_ok=False, vacancy=vacancy, prompt="Test", parameters={}, check_level=True)
            args = request.call_args.kwargs
            props = args["json_schema"]["schema"]["properties"]["level_gap"]["properties"]
            self.assertEqual(props["target"]["enum"], ["", *sorted(self.goals[:2])] if admissible else [""])
            self.assertEqual(props["duty"].get("enum"), None if admissible else [""])
            self.assertEqual(args["input_data"]["search_phrases"], sorted(self.goals[:2]))
            self.assertNotIn("fields", args["input_data"]["vacancy"]["quality"])
            self.assertIn("fields", vacancy["quality"])

    def test_invented_citation_still_rejected(self):
        with self.assertRaises(InvalidAnalysisError):
            self.evaluate("Auxiliar de transporte", self.duties,
                          gap={"target": self.goals[0], "duty": "Bajo supervisión directa."})


class DescriptionTests(SimpleTestCase):
    def test_rebuild_legacy_cache_and_use_description_without_inventing_sections(self):
        for board in ("elempleo_co", "magneto_co"):
            for detail in (True, False):
                text = "Entregar pedidos y operar vehículos de transporte. Se requiere un año de experiencia laboral en entregas."
                vacancy = Vacancy(source=board, title="Mensajero", description="" if detail else text,
                                  raw_data={"details": {"description": text}} if detail else {},
                                  quality_facts={"quality": {"extractor_version": 1}})
                data = _vacancy_facts(vacancy)
                self.assertTrue(data["quality"]["essential_content_sufficient"])
                self.assertEqual(data["quality"]["essential_content_source"],
                                 board + ".details.description" if detail else "vacancy.description")
                self.assertNotIn("responsibilities", data["facts"])
                self.assertEqual(data["facts"]["description"], text)

    def test_duties_without_a_heading(self):
        for text in ("Recibir mercancía, registrar inventarios y empacar los productos de cada pedido del centro logístico.",
                     "Dirigir un equipo de doce auxiliares, definir turnos y aprobar presupuestos de distribución."):
            for source in ("elempleo_co", "magneto_co"):
                data = _vacancy_facts(Vacancy(source=source, description=text))
                self.assertTrue(data["quality"]["essential_content_sufficient"])

    def test_reject_short_and_advertising(self):
        for text in ("Somos una empresa con 30 años de experiencia en el mercado y con un equipo de trabajo excepcional.",
                     "Entregar pedidos.", "Funciones: " + "vender productos " * 15,
                     "Somos una empresa de gran prestigio, con beneficios, oportunidades y muy buen ambiente laboral."):
            self.assertFalse(_vacancy_facts(Vacancy(description=text))["quality"]["essential_content_sufficient"])

    def test_sections_still_take_priority(self):
        data = _vacancy_facts(Vacancy(description="Publicidad", raw_data={
            "details": {"requirements": "Estudios y experiencia en análisis de inventario, gestión de almacén y manejo de herramientas."}}))
        self.assertEqual(data["quality"]["essential_content_source"], "sections")
