"""Ejecutar en staging mediante manage.py shell. Sin escrituras ni solicitudes externas."""
import json
from collections import Counter
from itertools import product
from unittest.mock import patch

from matching import client
from matching.gateway import GROQ_SCORE_INPUT_BYTES
from matching.models import PROMPT_VERSION, MatchingConfig
from matching.schemas import validate_analysis
from matching.services import rubric_prompt

assert PROMPT_VERSION == 18
cfg = MatchingConfig.objects.get(is_active=True)
assert cfg.prompt_version == 18 and cfg.parameters == MatchingConfig.objects.get(pk=10).parameters
scores = Counter()
unknown = ["No se menciona la licencia", "Sin evidencia en el sector", "No figura en los anexos",
           "No hay registro de la licencia", "La experiencia no consta", "No se acredita la tarjeta"]
conflict = ["No dispone de licencia", "Licencia vencida", "No puede viajar", "Solo disponibilidad diurna"]
gaps = ["Hay sobrecalificación técnica", "Nivel directivo alto frente al alcance operativo del cargo",
        "Desajuste de nivel", "No hay desajuste de nivel", "Posible sobrecalificación", ""]
for source, proof, gap, accepted, low in product(
        ["computrabajo_co", "magneto_co", "elempleo_co"], unknown + conflict + [""], gaps, [True,False], [True,False]):
    vacancy = dict(source=source, title="Especialista de logística",
                   description="Dirigir un equipo de logística, asignar turnos y aprobar presupuestos.")
    goals = [vacancy["title"] if accepted else "Director de logística"]
    items = [dict(requirement="Obligación", status="contradicho", evidence=proof)] if proof else []
    payload = dict(rubric_version=3, score_breakdown={k:dict(score=v, status="cumple", evidence="Hecho literal")
                   for k,v in zip(["skills","experience","alignment","education","profile_criteria"],[2,1,1,.5,.5])},
                   gaps=[gap] if gap else [], level_gap={"target":"","duty":""}, reasons=[], critical_requirements=items)
    if low:
        for k in ["skills","experience","alignment"]:
            payload["score_breakdown"][k].update(score=0, status="sin_evidencia")
    outcomes = [validate_analysis(payload, prompt_version=v, search_phrases=goals, vacancy_facts=vacancy)
                for v in (15,18)]
    before, after = outcomes
    expected = 2.5 if proof in conflict else 3.5 if proof in unknown else 4 if gap in gaps[:3] and not accepted else 5
    if low:
        expected = 0 if proof in conflict else 1
    assert float(after["score"]) == expected, (proof,gap,accepted,low,after)
    assert bool(after["deductions"]) == (proof in conflict)
    scores[float(before["score"]),float(after["score"])] += 1
print("scores",sum(scores.values()),scores)

def measure(**kw):
    data = kw["input_data"]
    messages = client._messages(kw["prompt"],data)
    wire = json.loads(messages[1]["content"])
    size = sum(len(m["content"].encode()) for m in messages)
    original = len(messages[0]["content"].encode()) + len(json.dumps(data,ensure_ascii=False,separators=(",",":")).encode())
    assert len(wire["profile_evidence"]) == len(facts)
    for old,row in zip(facts, wire["profile_evidence"]):
        assert all(old[k] == row[k] for k in ("id","category","source_excerpt"))
        assert old["criteria"] == row.get("criteria",wire["criteria_by_category"][old["category"]])
    assert wire["vacancy"] == data["vacancy"] and wire["matching_parameters"] == cfg.parameters
    sizes[original<=GROQ_SCORE_INPUT_BYTES,size<=GROQ_SCORE_INPUT_BYTES] += 1

# Contrast explicit restrictions with unrelated facts and fabricated quotes.
checked = 0
for source, restriction, req in product(["computrabajo_co", "magneto_co", "elempleo_co"],
        ["No puedo trabajar en jornada nocturna", "No tengo licencia de conducción", "No puedo viajar"],
        ["Turno nocturno obligatorio", "Licencia de conducción", "Viajar con frecuencia"]):
    for actual in [restriction, "Asignar turnos y rutas en logística", "No se menciona la licencia"]:
        payload["critical_requirements"] = [dict(requirement=req, status="contradicho", evidence=restriction)]
        vacancy["source"] = source
        vacancy["requirements"] = req
        result = validate_analysis(payload, prompt_version=18, search_phrases=goals, vacancy_facts=vacancy,
                                   profile_evidence=[dict(id="f1",source_excerpt=actual)])
        same = any(t in restriction.lower() and t in req.lower() for t in ["nocturn","licencia","viajar"])
        assert bool(result["deductions"]) == (same and actual == restriction)
        checked += 1
print("quotes",checked)

sizes = Counter()
with patch.object(client,"_request_model_json",new=measure):
    for n,length,lang in product(range(1,81), [80,160,240,400], ["Bogotá", "Cali"]):
        facts = []
        for i in range(n):
            excerpt = (f"Revisé el turno {i} de {lang} y coordiné entregas y distribución de mercancías. "*8)[:length]
            facts.append(dict(id=f"f{i}",category="experience",source_excerpt=excerpt,statement=excerpt,
                              normalized_terms=excerpt.split()[:20],criteria=["skills","experience","alignment"]))
        client.request_model_analysis(profile_evidence=facts, search_phrases=["Jefe de logística"],locations=[],
            remote_ok=False, vacancy={"title":"Jefe de logística","description":"Dirigir un equipo de logística."},
            prompt=cfg.analysis_prompt+"\n\n"+rubric_prompt(3),parameters=cfg.parameters,check_level=True)
print("transport",sum(sizes.values()),sizes)
assert sizes[False,True] and sizes[False,False] and not sizes[True,False]
