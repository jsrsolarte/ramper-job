from copy import deepcopy
import json
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from matching import client, gateway
from matching.schemas import validate_analysis
from . import test_star_rubric_schema as fixtures


class ConsistencyTests(SimpleTestCase):
    def score(self, evidence="", gap="", goal="Director de logística", version=16):
        payload = fixtures.StarRubricSchemaTests().payload()
        payload.update(level_gap={"target": "", "duty": ""}, gaps=[gap] if gap else [])
        if evidence:
            payload["critical_requirements"] = [
                dict(requirement="Licencia", status="contradicho", evidence=evidence),
            ]
        vacancy = dict(title="Líder de logística", responsibilities="Dirigir un equipo de logística.")
        saved = deepcopy(payload)
        result = validate_analysis(payload, rubric_version=3, prompt_version=version, vacancy_facts=vacancy, search_phrases=[goal])
        self.assertEqual(payload, saved)
        return result

    def test_absence_preserves_evidence_without_deduction(self):
        for text in ["El CV no registra proyectos de aviación", "Sin evidencia en el sector textil",
                     "No aparece Python", "No hay evidencia de licencia", "No consta formación",
                     "No se acreditan certificados", "Certificación no documentada",
                     "No tiene evidencia de licencia", "No cuenta con evidencia de licencia"]:
            with self.subTest(text=text):
                out = self.score(text)
                self.assertEqual(out["score"], 3.5)
                self.assertEqual(out["deductions"], [])
                item = out["critical_requirements"][0]
                self.assertEqual((item["original_status"], item["status"], item["evidence"]),
                                 ("contradicho", "sin_evidencia", text))
                self.assertEqual(self.score(text, version=15)["score"], 2.5)

    def test_explicit_constraints_and_lower_caps(self):
        for text in ["No cuenta con licencia", "Solo disponibilidad diurna",
                     "No se indica la fecha. Licencia vencida", "No puede viajar"]:
            out = self.score(text, "Desajuste funcional")
            self.assertEqual(out["score"], 2.5)
            self.assertEqual(len(out["deductions"]), 1)
        self.assertEqual(self.score("No se indica la licencia", "Desajuste funcional")["score"], 3.5)

    def test_authority_and_non_leadership_do_not_erase_a_material_gap(self):
        for gap in ["Nivel directivo alto frente al alcance operativo del cargo.",
                    "Sobrecalificación técnica", "Desajuste funcional",
                    "No hay carencias técnicas pero hay desajuste de nivel."]:
            for goal in ["Director de logística", "Especialista en logística"]:
                with self.subTest(gap=gap, goal=goal):
                    out = self.score(gap=gap, goal=goal)
                    self.assertEqual(out["score"], 4)
                    self.assertEqual(out["score_limit"]["code"], "declared_gap")
                    self.assertEqual(self.score(gap=gap, goal=goal, version=15)["score"], 5)

    def test_accepted_and_hypothetical_level(self):
        for gap in ["No hay desajuste de nivel", "Sin sobrecalificación", "Posible sobrecalificación",
                    "Más años de los requeridos", "No hay brechas críticas"]:
            self.assertEqual(self.score(gap=gap)["score"], 5)
        self.assertEqual(self.score(gap="Sobrecalificación", goal="Líder de logística")["score"], 5)
        self.assertEqual(self.score(gap="Desajuste funcional", goal="Líder de logística")["score"], 4)

    @override_settings(OMNIROUTE_PRIMARY_POOL=("groq/openai/gpt-oss-120b", "agy/test"),
                       OMNIROUTE_BACKUP_MODEL="cx/test", OMNIROUTE_BASE_URL="https://example.invalid",
                       OMNIROUTE_GUARDS=False)
    @patch("matching.gateway.random.choice", side_effect=lambda routes: routes[0])
    @patch("matching.client._validated_attempt")
    def test_route_measures_compact_utf8_and_never_crops(self, attempt, choose):
        excerpt = "Coordiné entregas en Bogotá. " * 7
        facts = [dict(id=str(i), statement=excerpt, source_excerpt=excerpt,
                      normalized_terms=["coordine", "entregas"], category="experience",
                      criteria=["skills", "alignment"], period="", metrics="") for i in range(44)]
        for large in [False, True]:
            if large:
                facts[0]["source_excerpt"] = "é" * 11000
            before = deepcopy(facts)
            client.request_model_analysis(profile_evidence=facts, search_phrases=[], locations=[],
                remote_ok=False, vacancy={}, prompt="Prueba", parameters={})
            req = attempt.call_args.kwargs
            self.assertEqual(req["model"], "agy/test" if large else "groq/openai/gpt-oss-120b")
            data = req["input_data"]
            self.assertGreater(len(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()),
                               gateway.GROQ_SCORE_INPUT_BYTES)
            raw = client._messages(req["prompt"], data)[1]["content"]
            wire = json.loads(raw)
            self.assertEqual(wire["criteria_by_category"]["experience"], facts[0]["criteria"])
            self.assertEqual([(row["id"], row["source_excerpt"]) for row in wire["profile_evidence"]],
                             [(row["id"], row["source_excerpt"]) for row in facts])
            self.assertEqual(facts, before)
            if large:
                self.assertEqual(wire["profile_evidence"][0]["statement"], excerpt)

    def test_contradiction_must_be_grounded_in_a_relevant_restriction(self):
        facts = [{"id": "f1", "source_excerpt": "Coordiné rutas. No puedo trabajar en jornada nocturna."}]
        for requirement, evidence, expected in [
            ("Trabajo nocturno", "No puedo trabajar en jornada nocturna", 2.5),
            ("Licencia", "No puedo trabajar en jornada nocturna", 3.5),
            ("Trabajo nocturno", "No puedo trabajar en turnos nocturnos", 3.5),
            ("Licencia", "No tengo licencia", 3.5),
            ("Licencia", "Coordiné rutas", 3.5),
        ]:
            data = fixtures.StarRubricSchemaTests().payload()
            data["critical_requirements"] = [
                dict(requirement=requirement, status="contradicho", evidence=evidence)]
            result = validate_analysis(data, rubric_version=3, prompt_version=17, profile_evidence=facts)
            self.assertEqual(result["score"], expected)
            self.assertEqual(bool(result["deductions"]), expected == 2.5)

    def test_material_conflict_requires_both_sources(self):
        facts = [{"source_excerpt": "No puedo trabajar en jornada nocturna."}]
        for requirement, text, expected in [
            ("Jornada nocturna", "Solo de lunes a sábado.", 5),
            ("Turnos rotativos", "Solo de lunes a sábado.", 3.5),
            ("Jornada nocturna", "Se exige jornada nocturna obligatoria.", 2.5),
        ]:
            data = fixtures.StarRubricSchemaTests().payload()
            data["level_gap"] = {"target": "", "duty": ""}
            data["critical_requirements"] = [
                dict(requirement=requirement, status="contradicho", evidence=facts[0]["source_excerpt"])]
            result = validate_analysis(data, rubric_version=3, profile_evidence=facts, prompt_version=18,
                                       vacancy_facts={"description": text})
            self.assertEqual(result["score"], expected)
            self.assertEqual(bool(result["deductions"]), expected == 2.5)

    def test_unique_metadata_survives(self):
        row = dict(id="f1", statement="Resumen", source_excerpt="Original", period="2020",
                   normalized_terms=["extra"], metrics="40%", category="skill")
        self.assertEqual(client._compact_score_input({"profile_evidence": [row]})["profile_evidence"], [row])
