from django.test import SimpleTestCase
from jobs.models import Vacancy
from jobs.quality import build_vacancy_facts
from matching.models import RUBRIC_CRITERIA
from matching.schemas import validate_analysis, InvalidAnalysisError


def perfect():
    return dict(rubric_version=4, level_gap={"target": "", "duty": ""}, critical_requirements=[], reasons=[], gaps=[],
                score_breakdown={k: dict(score=v["max_score"], status="cumple", evidence="Cita")
                                 for k, v in RUBRIC_CRITERIA.items()})


class CalibrationTests(SimpleTestCase):
    def check(self, title="Director de logística", goals=None, req="", payload=None, duties=True):
        data = payload or perfect()
        data["level_gap"] = {"target": "", "duty": ""}
        v = Vacancy(title=title, source="computrabajo_co", raw_data={"details_fetch": {"status": "confirmed"},
                    "details": {"requirements": req, "responsibilities":
                                "Dirigir un equipo de logística, asignar turnos y aprobar presupuestos de transporte."
                                if duties else ""}})
        facts = build_vacancy_facts(v)
        return validate_analysis(data, vacancy_facts=dict(facts["facts"], quality=facts["quality"]),
                                 search_phrases=goals or ["Director de logística"],
                                 profile_evidence=[dict(id="f1", source_excerpt="Director de logística. Angular y SQL.")])

    def test_weights_and_limits(self):
        self.assertEqual([c["max_score"] for c in RUBRIC_CRITERIA.values()], [1.25, 1, 1, .75, .5, .25, .25])
        self.assertEqual(self.check()["score"], 5)
        self.assertEqual(self.check()["confidence"]["level"], "alta")
        self.assertEqual(self.check("Practicante universitario")["score"], 1.5)
        self.assertEqual(self.check("Auxiliar logístico", duties=False)["score"], 2)
        self.assertEqual(self.check("Auxiliar logístico", ["Auxiliar logístico"])["score"], 5)
        self.assertEqual(self.check(req="Educación mínima: Posgrado / Especialización")["score"], 3.5)
        self.assertEqual(self.check(req="Educación mínima: Posgrado opcional")["score"], 5)
        for keys, limit in [(("functions",), 2), (("skills", "experience"), 2), (("alignment",), 2.5)]:
            data = perfect()
            for k in keys:
                data["score_breakdown"][k].update(score=0, status="contradicho")
            self.assertLessEqual(self.check(payload=data)["score"], limit)

    def test_literal_absence_and_depth(self):
        data = perfect()
        data["gaps"] = ["No se menciona Angular"]
        with self.assertRaises(InvalidAnalysisError):
            self.check(payload=data)
        data["gaps"] = ["No se menciona Angular avanzado"]
        self.assertEqual(self.check(payload=data)["score"], 5)

    def test_noise_and_confidence(self):
        noise = "Gracias por ayudarnos a mejorar Computrabajo. Media salarial /mes. " * 6
        raw = {"details": {"requirements": noise}}
        self.assertFalse(build_vacancy_facts(Vacancy(raw_data=raw))["quality"]["essential_content_sufficient"])
        self.assertEqual(raw["details"]["requirements"], noise)
        raw["details"]["requirements"] = "Palabras clave: " + "líder, gerente, manager, jefe, " * 6
        self.assertFalse(build_vacancy_facts(Vacancy(source="computrabajo_co", raw_data=raw))["quality"]["essential_content_sufficient"])
        result = self.check(duties=False, req="Se requiere experiencia en distribución y planificación de transportes nacionales." + noise)
        self.assertEqual(result["confidence"]["level"], "baja")
        self.assertEqual(result["score"], 3)

    def test_english_minimum_without_model_conflict(self):
        for status in [None, "sin_evidencia", "cumple", "contradicho"]:
            data = perfect()
            if status:
                data["critical_requirements"] = [dict(requirement="Inglés C1", status=status, evidence="Inglés B1")]
            for condition, quote, expected in [
                ("Inglés C1 obligatorio", "Inglés B1", 1),
                ("Se requiere inglés nivel C1", "Inglés intermedio B2", 1),
                ("Inglés C1 deseable", "Inglés B1", 0),
                ("Inglés C1 obligatorio", "Inglés C2", 0),
                ("Inglés C1 obligatorio", "Curso de inglés B1", 0),
                ("Inglés C1 obligatorio", "Inglés B1. Inglés C2", 0),
            ]:
                with self.subTest(status=status, quote=quote, condition=condition):
                    out = validate_analysis(data, vacancy_facts={"requirements": condition},
                                            profile_evidence=[dict(id="f1", source_excerpt=quote)])
                    self.assertEqual(len(out["deductions"]), expected)
                    if expected:
                        self.assertEqual(out["critical_requirements"][0]["source_fact_id"], "f1")
                        self.assertLessEqual(out["score"], 2.5)
