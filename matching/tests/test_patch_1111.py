from copy import deepcopy

from django.test import SimpleTestCase

from jobs.connectors.computrabajo import ComputrabajoConnector
from jobs.models import Vacancy
from jobs.quality import build_vacancy_facts
from matching.client import _analysis_json_schema, _compact_score_input
from matching.models import default_matching_parameters
from matching.schemas import InvalidAnalysisError, validate_analysis
from matching.tests.test_calibration import perfect


class RecoveryTests(SimpleTestCase):
    nominal = ("Funciones: Coordinación del equipo de transporte, asignación de turnos "
               "y aprobación de presupuestos de distribución nacional.")

    def facts(self, text, listing=""):
        raw = {"details_fetch": {"status": "confirmed"}, "details": {"description": text},
               "listing_description": listing}
        original = deepcopy(raw)
        data = build_vacancy_facts(Vacancy(source="computrabajo_co", raw_data=raw))
        self.assertEqual(raw, original)
        return data["quality"]

    def test_nominal_duties_require_assignment(self):
        self.assertEqual(self.facts(self.nominal)["duty_sources"], ["description"])
        for prefix in ["Conocimientos en", "Experiencia en", "Sin experiencia en", "No deberá"]:
            self.assertFalse(self.facts(self.nominal.replace("Funciones:", prefix))["duty_sources"])

    def test_summary_fallback_is_not_confirmed(self):
        noise = "Gracias por ayudarnos a mejorar Computrabajo"
        result = self.facts(noise, self.nominal)
        self.assertTrue(result["essential_content_sufficient"])
        self.assertEqual(result["essential_content_source"], "listing_description")
        self.assertEqual(result["detail_status"], "summary_only")
        self.assertFalse(self.facts(noise, noise * 8)["essential_content_sufficient"])
        self.assertEqual(self.facts(self.nominal, noise)["detail_status"], "confirmed")

    def test_scoped_lists(self):
        result = ComputrabajoConnector().parse_detail(
            '<main><div itemprop="description">Ficha</div><p><strong>Funciones:</strong></p>'
            '<ul><li>Gestionar entregas</li></ul><h3>Requisitos</h3><p>SAP</p></main><p>Otra oferta</p>')
        self.assertEqual(result["description"], "Ficha")
        self.assertEqual(result["responsibilities"], ["Gestionar entregas"])
        self.assertEqual(result["requirements"], ["SAP"])

    def test_nested_list_stops_at_plain_heading(self):
        result = ComputrabajoConnector().parse_detail(
            '<main><p>Funciones</p><div><ul><li>Gestionar entregas</li></ul></div>'
            '<p>Requisitos</p><p>SAP</p><aside><p>Publicidad</p></aside></main>')
        self.assertEqual(result["responsibilities"], ["Gestionar entregas"])
        self.assertEqual(result["requirements"], ["SAP"])

    def test_review_preserves_points_and_distinguishes_unknown(self):
        for status, code in [("sin_evidencia", "missing_duties"), ("contradicho", "conflict")]:
            data = perfect()
            for key, item in data["score_breakdown"].items():
                if key not in {"education", "profile_criteria"}:
                    item.update(status=status, score=0)
            result = validate_analysis(data)
            self.assertEqual(result["score"], .5)
            self.assertEqual(result["low_score_review"]["code"], code)
            self.assertEqual(result["score"], validate_analysis(data, prompt_version=20)["score"])
        self.assertIsNone(validate_analysis(perfect())["low_score_review"])

    def test_transport_retains_custom_parameters(self):
        params = default_matching_parameters()
        params["rubric"]["criteria"]["education"]["description"] = "Personalizado"
        data = {"matching_parameters": params}
        original = deepcopy(data)
        compact = _compact_score_input(data)["matching_parameters"]["rubric"]["criteria"]
        self.assertNotIn("description", compact["skills"])
        self.assertEqual(compact["education"]["description"], "Personalizado")
        self.assertEqual(original, data)

    def test_contract_still_rejects_invalid_scores(self):
        props = _analysis_json_schema(4)["schema"]["properties"]["score_breakdown"]["properties"]
        for item in props.values():
            score = item["properties"]["score"]
            self.assertNotIn("enum", score)
            self.assertEqual(score["multipleOf"], .05)
            allowed = score["description"].split("parcial: ")[1].split(", ")
            self.assertEqual(allowed, [f"{n / 20:.2f}" for n in range(1, int(score["maximum"] * 20))])
        data = perfect()
        data["score_breakdown"]["education"].update(score=.125, status="parcial")
        with self.assertRaises(InvalidAnalysisError):
            validate_analysis(data)
