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
        self.assertEqual(validate_analysis(data, rubric_version=3, critical_deduction='1')['score'], Decimal('2.5'))

    def test_sum_and_deductions_round_only_after_all_criteria(self):
        data = self.payload()
        data['score_breakdown']['skills'] = {'score': 1.25, 'status': 'parcial', 'evidence': 'Parcial'}
        data['critical_requirements'] = [{'requirement': 'Licencia', 'status': 'contradicho', 'evidence': 'No cuenta con ella'}]
        result = validate_analysis(data, rubric_version=3, critical_deduction='1')
        self.assertEqual(result["score_limit"]["before"], 3.25)
        self.assertEqual(result["score"], Decimal("2.5"))
        self.assertEqual(validate_analysis(data, rubric_version=3, prompt_version=12)["score"], Decimal("3.5"))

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
        self.assertEqual(validate_analysis(data, rubric_version=3)["score"], 4)
        result = validate_analysis(data, rubric_version=3, **context)
        self.assertEqual(result["score"], Decimal("2.5"))
        self.assertEqual(result["level_limit"]["before"], 4)
        voluntary = validate_analysis(data, rubric_version=3, search_phrases=[target, "Asesor de tienda"],
                                      vacancy_facts={"title": "Asesor de tienda", "description": duty})
        self.assertIsNone(voluntary["level_limit"])
        self.assertEqual(result["deductions"], [])
        data["score_breakdown"]["skills"].update(score=0, status="sin_evidencia")
        result = validate_analysis(data, rubric_version=3, **context)
        self.assertEqual(result["score"], 2)
        self.assertIsNone(result["level_limit"])
        for gap in ({"target": "Inventado", "duty": duty}, {"target": target, "duty": "Asesor de tienda"}):
            data["level_gap"] = gap
            with self.assertRaises(InvalidAnalysisError):
                validate_analysis(data, rubric_version=3, **context)

    def test_voluntary_change_and_unknown_scope_preserve_fit(self):
        for title in ("Asesor en tienda", "Asesor estratégico"):
            data = self.payload()
            data["level_gap"] = {"target": "", "duty": ""}
            result = validate_analysis(data, rubric_version=3, search_phrases=[title], vacancy_facts={"title": title})
            self.assertEqual(result["score"], 5)
            self.assertIsNone(result["level_limit"])

    def test_literal_but_inconclusive_duties_cannot_support_ceiling(self):
        for duty in ["Gestión de ventas y atención de cuentas.",
                     "Gestionar clientes y documentar resultados de ventas en CRM para la regional."]:
            data = self.payload()
            data["score_breakdown"]["alignment"].update(score=0, status="contradicho")
            data["level_gap"] = {"target": "Coordinación comercial", "duty": duty}
            with self.assertRaises(InvalidAnalysisError) as caught:
                validate_analysis(data, rubric_version=3, search_phrases=["Coordinación comercial"],
                                  vacancy_facts={"responsibilities": duty})
            self.assertEqual(caught.exception.code, "analysis.level.uncertain")

    def test_missing_model_citation_needs_two_signals_and_only_leadership_goals(self):
        data = self.payload()
        data["level_gap"] = {"target": "", "duty": ""}
        duty = "Atender compradores. Reporta al coordinador, sin personal a cargo."
        vacancy = {"title": "Asesor comercial", "description": duty}
        goals = ["Coordinación comercial", "Jefatura de ventas"]
        result = validate_analysis(data, rubric_version=3, search_phrases=goals, vacancy_facts=vacancy)
        self.assertEqual(result["score"], Decimal("2.5"))
        self.assertIn(result["level_limit"]["duty"], duty)
        self.assertEqual(result["score_breakdown"]["alignment"]["score"], 0)
        for alternatives, text in [
            (goals + ["Ventas en tienda"], duty), (goals, "Reporta al coordinador."),
            (goals, "Gestionar ventas y registrar datos en CRM."),
            (goals, "Dirigir un equipo de ventas. " + duty),
        ]:
            result = validate_analysis(data, rubric_version=3, search_phrases=alternatives,
                                       vacancy_facts={**vacancy, "description": text})
            self.assertIsNone(result["level_limit"])
            self.assertEqual(result["score"], 5 if len(alternatives) > 2 or text.startswith("Dirigir") else 4)

    def test_title_does_not_override_duties_or_create_a_gap_on_its_own(self):
        for title, goal, duty, expected in [
            ("Auxiliar", "Gerencia de distribución",
             "Registrar guías siguiendo instrucciones del supervisor. Sin personal ni decisiones a cargo.", 2.5),
            ("Coordinador de transporte", "Jefatura regional",
             "Registrar guías según guion fijo, sin autonomía, presupuesto ni personal. Reporta al jefe de turno.", 2.5),
            ("Desarrollador junior", "Líder de ingeniería",
             "Resolver incidencias siguiendo instrucciones y revisión de un tutor. No decide arquitectura ni coordina personas.", 2.5),
            ("Asesor", "Jefatura comercial", "Liderar a doce vendedores y definir cuotas regionales.", 5),
            ("Asesor", "Jefatura comercial", "Gestionar cuentas en CRM.", 4),
        ]:
            with self.subTest(title=title, duty=duty):
                data = self.payload()
                data["level_gap"] = {"target": "", "duty": ""}
                result = validate_analysis(data, rubric_version=3, search_phrases=[goal],
                                           vacancy_facts={"title": title, "responsibilities": duty})
                self.assertEqual(result["score"], expected)
                if duty.startswith("Liderar"):
                    self.assertEqual(result["gaps"], [])
                if duty == "Gestionar cuentas en CRM.":
                    self.assertIn("Confirma", result["gaps"][0])

    def test_chosen_junior_role_distinguishes_prior_rank_from_unrelated_duties(self):
        from matching.schemas import validate_explicit_target
        target = "Desarrollador junior"
        data = self.payload()
        item = data["score_breakdown"]["alignment"]
        item.update(score=0, status="contradicho", evidence="Trayectoria de liderazgo frente a tareas bajo tutoría.")
        data["gaps"] = ["Diferencia de nivel entre el liderazgo previo y las tareas individuales."]
        with self.assertRaises(InvalidAnalysisError):
            validate_explicit_target(validate_analysis(data, rubric_version=3), [target], {"title": target})
        item.update(evidence="Las funciones se limitan a vender licencias, sin desarrollo.")
        data["gaps"] = ["La oferta es de ventas."]
        validate_explicit_target(validate_analysis(data, rubric_version=3), [target], {"title": target})

    def test_caps_do_not_stack_or_promote_lower_scores(self):
        data = self.payload()
        data["level_gap"] = {"target": "", "duty": ""}
        context = dict(search_phrases=["Gerencia comercial"], vacancy_facts={"title": "Ejecutivo"})
        missing = dict(requirement="Licencia", status="sin_evidencia")
        other = dict(requirement="Cinco años en el sector", status="sin_evidencia")
        conflict = dict(requirement="Turnos", status="contradicho", evidence="Solo disponibilidad diurna")
        for items, expected, code in [
            ([], 4, "scope"), ([missing], 3.5, "missing"),
            ([missing, dict(missing, requirement=" LICENCIA ")], 3.5, "missing"),
            ([missing, other], 3, "multiple"), ([missing, other, conflict], 2.5, "contradiction"),
        ]:
            data["critical_requirements"] = items
            result = validate_analysis(data, rubric_version=3, **context)
            self.assertEqual(result["score"], expected)
            self.assertEqual(result["score_limit"]["code"], code)
            self.assertEqual(len(result["deductions"]), int(conflict in items))
        data["score_breakdown"]["skills"].update(score=0, status="sin_evidencia")
        result = validate_analysis(data, rubric_version=3, **context)
        self.assertEqual(result["score"], 2)
        self.assertIsNone(result["score_limit"])

    def test_optional_requirements_never_limit_or_deduct(self):
        data = self.payload()
        data["critical_requirements"] = [
            dict(requirement="SAP deseable", status="sin_evidencia"),
            dict(requirement="Licencia opcional", status="contradicho", evidence="Sin licencia"),
        ]
        result = validate_analysis(data, rubric_version=3)
        self.assertEqual(result["score"], 5)
        self.assertFalse(result["deductions"])
        self.assertIsNone(result["score_limit"])

    def test_leadership_requires_duties_beyond_title_and_experience(self):
        data = self.payload()
        data["level_gap"] = {"target": "", "duty": ""}
        for text, expected in [
            ("Gestionar clientes.", 4), ("No dirige equipo.", 4),
            ("Experiencia en dirigir equipos.", 4),
            ("Decide el presupuesto regional y aprueba las metas.", 5),
            ("Liderar a doce vendedores.", 5),
        ]:
            facts = {"title": "Coordinador comercial", "responsibilities": text}
            result = validate_analysis(data, rubric_version=3, vacancy_facts=facts, search_phrases=["Coordinador comercial"])
            self.assertEqual(result["score"], expected)
            self.assertEqual(bool(result["gaps"]), expected == 4)
