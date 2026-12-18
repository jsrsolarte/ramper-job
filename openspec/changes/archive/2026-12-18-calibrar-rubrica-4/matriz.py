"""Pruebas sintéticas sin red. Ejecutar con manage.py shell en staging."""
from collections import Counter
from itertools import product
from decimal import Decimal
from jobs.models import Vacancy
from jobs.quality import build_vacancy_facts
from matching.schemas import validate_analysis, InvalidAnalysisError
from matching.models import RUBRIC_CRITERIA
from matching.score_scale import rounded_star_score

counts = Counter()
assert [c['max_score'] for c in RUBRIC_CRITERIA.values()] == [1.25, 1, 1, .75, .5, .25, .25]


def full():
    return dict(rubric_version=4, level_gap=dict(target="", duty=""), gaps=[], reasons=[], critical_requirements=[],
                score_breakdown={k: dict(score=c["max_score"], status="cumple", evidence="Evidencia sintética")
                                 for k, c in RUBRIC_CRITERIA.items()})


facts = [dict(id="f1", source_excerpt="Director de logística. Excel, WMS, SAP, SQL y Angular. Inglés B1.")]
duties = "Funciones: registrar inventarios y entregar pedidos de mercancías en toda la red de distribución de la ciudad."
lead = "Dirigir un equipo de logística, asignar turnos y aprobar presupuestos de transporte y distribución."
noise = "Gracias por ayudarnos a mejorar Computrabajo. Media salarial /mes. " * 4
minimum = "Se requiere experiencia en distribución de mercancías, transporte e inventarios de bodega."
for source, field, prefix, suffix, title, requested in product(
    ["computrabajo_co", "magneto_co", "elempleo_co"],
    ["description", "responsibilities", "requirements"],
    ["", "Somos una empresa que presta servicios de selección y contratación de personal. "],
    ["", noise],
    ["Auxiliar logístico", "Mensajero", "Practicante de logística", "Director de logística"],
    [False, True],
):
    text = lead if title.startswith("Director") else duties
    raw = prefix + text + " " + suffix
    v = Vacancy(source=source, title=title, raw_data={"details": {field: raw}, "details_fetch": {"status": "confirmed"}})
    data = build_vacancy_facts(v)
    assert v.raw_data["details"][field] == raw
    assert data["facts"][field] == text, (field, data["facts"][field])
    assert data["quality"]["duty_sources"]
    goals = ["Director de logística", "Docente de logística"] + ([title] if requested else [])
    out = validate_analysis(full(), vacancy_facts=dict(data["facts"], quality=data["quality"]),
                            search_phrases=goals, profile_evidence=facts)
    want = 5 if requested or title.startswith("Director") else (1.5 if title.startswith("Practicante") else 2)
    assert out["score"] == want, (title, requested, out["score"], field)
    counts["scope"] += 1

for k, row in RUBRIC_CRITERIA.items():
    maximum = Decimal(str(row["max_score"]))
    for i in range(int(maximum * 20)+1):
        x = Decimal(i) / 20
        d = full()
        d["score_breakdown"][k].update(score=float(x), status="cumple" if x==maximum else "parcial" if x else "sin_evidencia")
        expected = Decimal(5) - maximum + x
        if k == "functions" and not x:
            expected = Decimal(3)
        out = validate_analysis(d)
        assert out["raw_score"] == expected
        for half in range(11):
            assert (out["score"] >= half/2) == (rounded_star_score(expected) >= half/2)
            counts["weights_thresholds"] += 1

levels = "A1 A2 B1 B2 C1 C2".split()
for source, level, required, mode, status in product(["computrabajo_co","magneto_co","elempleo_co"], levels, levels,
                                             ["obligatorio","opcional","deseable"], [None,"cumple","sin_evidencia","contradicho"]):
    claim = dict(requirement="Inglés "+required, status="contradicho", evidence="Nivel inferior")
    d = full()
    if status:
        claim["status"] = status
        d["critical_requirements"] = [claim, claim.copy()]
    out = validate_analysis(d, vacancy_facts=dict(source=source, requirements=f"Se pide inglés {required} {mode}"),
                            profile_evidence=[dict(id="f1",source_excerpt=f"Mi nivel de inglés es {level}")])
    assert len(out["deductions"]) == int(mode == "obligatorio" and level < required)
    counts["english"] += 1

for tech, denial in product(["Angular","Excel","WMS","SAP","SQL"], ["No se menciona ", "Sin mención de ", "No figura "]):
    d = full()
    d["gaps"] = [denial + tech]
    try:
        validate_analysis(d, profile_evidence=facts)
    except InvalidAnalysisError as exc:
        assert exc.code == "analysis.rubric.false_absence"
    else:
        raise AssertionError(tech)
    d["gaps"] = [denial + tech + " avanzado"]
    validate_analysis(d, profile_evidence=facts)
    counts["absence"] += 2
print("MATRIX", counts, sum(counts.values()))
