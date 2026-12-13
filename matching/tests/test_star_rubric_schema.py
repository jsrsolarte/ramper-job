from decimal import Decimal

from django.test import SimpleTestCase
from matching.schemas import InvalidAnalysisError, validate_analysis


class StarRubricSchemaTests(SimpleTestCase):
    def payload(self):
        return {
            'rubric_version': 3,
            'score_breakdown': {
                'skills': {'score': 2, 'status': 'cumple', 'evidence': 'Habilidades'},
                'experience': {'score': 1, 'status': 'cumple', 'evidence': 'Experiencia'},
                'alignment': {'score': 1, 'status': 'cumple', 'evidence': 'Cargo'},
                'education': {'score': 0.5, 'status': 'cumple', 'evidence': 'Estudios'},
                'profile_criteria': {'score': 0.5, 'status': 'no_aplica', 'evidence': 'No aplica'},
            },
            'critical_requirements': [], 'reasons': [], 'gaps': [],
        }

    def test_version_three_maximum_and_critical_deduction(self):
        data = self.payload()
        self.assertEqual(validate_analysis(data, rubric_version=3, critical_deduction='1')['score'], Decimal('5'))
        data['critical_requirements'] = [{'requirement': 'Licencia', 'status': 'contradicho', 'evidence': 'No cuenta con ella'}]
        self.assertEqual(validate_analysis(data, rubric_version=3, critical_deduction='1')['score'], Decimal('4'))

    def test_sum_and_deductions_round_only_after_all_criteria(self):
        data = self.payload()
        data['score_breakdown']['skills'] = {'score': 1.25, 'status': 'parcial', 'evidence': 'Parcial'}
        data['critical_requirements'] = [{'requirement': 'Licencia', 'status': 'contradicho', 'evidence': 'No cuenta con ella'}]
        self.assertEqual(validate_analysis(data, rubric_version=3, critical_deduction='1')['score'], Decimal('3.5'))

    def test_precision_is_retained_but_eligibility_uses_visible_stars(self):
        data = self.payload()
        data['score_breakdown'] = {
            'skills': {'score': 1.45, 'status': 'parcial', 'evidence': 'Parcial'},
            'experience': {'score': 0.5, 'status': 'parcial', 'evidence': 'Parcial'},
            'alignment': {'score': 0.5, 'status': 'parcial', 'evidence': 'Parcial'},
            'education': {'score': 0.25, 'status': 'parcial', 'evidence': 'Parcial'},
            'profile_criteria': {'score': 0.25, 'status': 'parcial', 'evidence': 'Parcial'},
        }
        result = validate_analysis(data, rubric_version=3, critical_deduction='1')
        self.assertEqual(result['score'], Decimal('3'))
        self.assertEqual(result['raw_score'], Decimal('2.95'))

    def test_rejects_values_exceeding_new_maximum_or_precision(self):
        for value in (2.1, 1.234):
            with self.subTest(value=value):
                data = self.payload()
                data['score_breakdown']['skills'] = {'score': value, 'status': 'parcial', 'evidence': 'Parcial'}
                with self.assertRaises(InvalidAnalysisError):
                    validate_analysis(data, rubric_version=3, critical_deduction='1')

    def test_level_ceiling_requires_both_sources_and_does_not_stack(self):
        data = self.payload()
        target = "Coordinación comercial"
        duty = "Ventas individuales bajo instrucciones del supervisor."
        data["level_gap"] = {"target": target, "duty": duty}
        data["score_breakdown"]["alignment"].update(score=0, status="contradicho", evidence="Solo ejecución")
        context = dict(search_phrases=[target], vacancy_facts={"responsibilities": duty})
        self.assertEqual(validate_analysis(data)["score"], 4)
        result = validate_analysis(data, **context)
        self.assertEqual(result["score"], Decimal("2.5"))
        self.assertEqual(result["level_limit"]["before"], 4)
        voluntary = validate_analysis(data, search_phrases=[target, "Asesor de tienda"],
                                      vacancy_facts={"title": "Asesor de tienda", "description": duty})
        self.assertIsNone(voluntary["level_limit"])
        self.assertEqual(result["deductions"], [])
        data["score_breakdown"]["skills"].update(score=0, status="sin_evidencia")
        result = validate_analysis(data, **context)
        self.assertEqual(result["score"], 2)
        self.assertIsNone(result["level_limit"])
        for gap in ({"target": "Inventado", "duty": duty}, {"target": target, "duty": "Asesor de tienda"}):
            data["level_gap"] = gap
            with self.assertRaises(InvalidAnalysisError):
                validate_analysis(data, **context)

    def test_voluntary_change_and_unknown_scope_preserve_fit(self):
        for title in ("Asesor en tienda", "Asesor estratégico"):
            data = self.payload()
            data["level_gap"] = {"target": "", "duty": ""}
            result = validate_analysis(data, search_phrases=[title], vacancy_facts={"title": title})
            self.assertEqual(result["score"], 5)
            self.assertIsNone(result["level_limit"])

    def test_literal_but_inconclusive_duties_cannot_support_ceiling(self):
        for duty in ["Gestión de ventas y atención de cuentas.",
                     "Gestionar clientes y documentar resultados de ventas en CRM para la regional."]:
            data = self.payload()
            data["score_breakdown"]["alignment"].update(score=0, status="contradicho")
            data["level_gap"] = {"target": "Coordinación comercial", "duty": duty}
            with self.assertRaises(InvalidAnalysisError) as caught:
                validate_analysis(data, search_phrases=["Coordinación comercial"],
                                  vacancy_facts={"responsibilities": duty})
            self.assertEqual(caught.exception.code, "analysis.level.uncertain")
