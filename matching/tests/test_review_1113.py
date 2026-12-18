from django.test import SimpleTestCase

from matching.schemas import validate_analysis
from matching.tests.test_calibration import perfect


class ScopeReviewTests(SimpleTestCase):
    duty = "Analizar inventarios con SAP y preparar reportes de rotación. "
    goals = ["Director de logística"]
    title = "Analista de inventarios"

    def score(self, body, *, goals=None, extra=None, version=23, data=None):
        vacancy = dict(title=self.title, description=body, **(extra or {}))
        return validate_analysis(data or perfect(), vacancy_facts=vacancy, search_phrases=goals or self.goals,
                                 prompt_version=version)

    def test_individual_execution_is_verifiable(self):
        for suffix in ["Sin personal a cargo.", "Rol individual.", "No tendrá personas a cargo."]:
            result = self.score(self.duty + suffix)
            self.assertEqual(result["score"], 2.5)
            self.assertEqual(result["score_limit"]["code"], "individual_scope")
            self.assertEqual(result["deductions"], [])
            self.assertEqual(self.score(self.duty + suffix, version=22)["score"], 4)

    def test_alternatives_authority_and_incomplete_data(self):
        body = self.duty + "Sin personal a cargo."
        for text, goals, extra in [
            (self.duty, self.goals, {}),
            (body, self.goals + [self.title], {}),
            (body, self.goals + ["Especialista de logística"], {}),
            (body + " Aprobar presupuestos del área.", self.goals, {}),
            (body, self.goals, {"responsibilities": "Dirigir un equipo de transporte."}),
            (body, self.goals, {"quality": {"truncated_fields": ["description"]}}),
            ("Sin personal a cargo.", self.goals, {}),
            (self.duty + "Experiencia en trabajo individual.", self.goals, {}),
        ]:
            with self.subTest(text=text, goals=goals):
                self.assertGreater(self.score(text, goals=goals, extra=extra)["score"], 2.5)

    def test_more_restrictive_cap_wins(self):
        data = perfect()
        data["score_breakdown"]["functions"].update(score=0, status="contradicho")
        self.assertEqual(self.score(self.duty+"Rol individual.", data=data)["score"], 2)

    def test_literal_signal_does_not_grant_credit(self):
        data = perfect()
        for key, value in data["score_breakdown"].items():
            if key not in {"education", "profile_criteria"}:
                value.update(score=0, status="sin_evidencia")
        for excerpt, expected in [("Dominio de SAP.", ["sap"]), ("Sin experiencia en SAP", []),
                                  ("Manejo de Excel", [])]:
            result = validate_analysis(data, profile_evidence=[dict(category="skill", source_excerpt=excerpt)],
                                       vacancy_facts=dict(description=self.duty, quality={"duty_sources": ["description"]}))
            self.assertEqual(result["score"], .5)
            self.assertEqual(result["low_score_review"].get("shared_terms", []), expected)
