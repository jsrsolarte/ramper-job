from django.test import SimpleTestCase

from matching.schemas import validate_analysis
from matching.tests.test_calibration import perfect


class ReviewTests(SimpleTestCase):
    def test_roles_and_alternatives(self):
        for duties, goals, expected in [
            ("Analizar inventarios", ["Director de logística"], True),
            ("Dirigir un equipo de transporte", ["Director de logística"], False),
            ("Analizar inventarios", ["Director de logística", "Analista de inventarios"], False),
        ]:
            v = dict(title="Analista de inventarios", responsibilities=duties)
            result = validate_analysis(perfect(), vacancy_facts=v, search_phrases=goals)
            self.assertEqual(result["scope_review"], expected)
            prior = validate_analysis(perfect(), vacancy_facts=v, search_phrases=goals, prompt_version=21)
            self.assertEqual(result["score"], prior["score"])

    def test_low_notes_distinguish_duties(self):
        data = perfect()
        for key, item in data["score_breakdown"].items():
            if key not in {"education", "profile_criteria"}:
                item.update(score=0, status="sin_evidencia")
        for sources, truncated, expected in [([], [], "missing_duties"), (["description"], [], "unverified_match"),
                                             (["description"], ["description"], "truncated_duties")]:
            v = dict(description="Analizar inventarios" if sources else "",
                     quality=dict(duty_sources=sources, truncated_fields=truncated))
            result = validate_analysis(data, vacancy_facts=v)
            self.assertEqual(result["low_score_review"]["code"], expected)
            self.assertEqual(result["score"], .5)
