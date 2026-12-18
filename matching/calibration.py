"""Server-side gates for rubric 4. Never derive job seniority from age or degrees."""
import re
from decimal import Decimal

from .role_scope import LEADERSHIP

_TRAINING = re.compile(r"\b(?:aprendiz|contrato de aprendizaje|practicante|pasant[eí]\w*|prácticas? (?:profesionales|universitarias)|internship|trainee)\b", re.I)
_SUPPORT = re.compile(r"\b(?:auxiliar|ayudante|mensajer[oa]|operari[oa]|repartidor|asesor(?:a)?|asistente)\b", re.I)
_SENIOR = re.compile(r"\b(?:s[eé]nior|sr|director(?:a)?|gerente|lider[oé]|arquitect[oa])\b", re.I)
_TECH = re.compile(
    r"(?<!\w)(?:angular|react|vue|python|java|javascript|typescript|node\.js|django|flask|"
    r"docker|kubernetes|aws|azure|terraform|sap|wms|tms|power bi|sql|excel|salesforce|"
    r"golang|c\+\+|c#|\.net|kotlin|flutter|android|swift|laravel|php|fastapi|spring boot|"
    r"git|linux|tableau|postgresql|mysql|oracle|mongodb|grafana|prometheus|langchain|"
    r"power apps|power automate|jira|siem|erp|crm|inventarios|última milla)(?!\w)", re.I,
)
_DENIAL = re.compile(
    r"\b(?:no (?:se )?(?:menciona|figura|aparece|hay mención|señala)|"
    r"sin mención|falta evidencia de conocimientos|no hay evidencia de conocimientos)\b", re.I,
)
_SPECIALIZATION = re.compile(r"\b(?:pos[t]?grado|maestría|mag[ií]ster|especializaci[oó]n|doctorado)\b", re.I)
_ADVANCED = re.compile(
    r"\b(?:educación mínima|formación mínima|se requiere|indispensable)\s*[:\-]?\s*"
    r"(?:título de )?(?:pos[t]?grado|maestría|especialización|doctorado)\b", re.I,
)


def check_absence(texts, facts):
    """Reject a literal denial, not a gap about duration, version or depth."""
    from .schemas import InvalidAnalysisError

    evidence = " ".join(f.get("source_excerpt") or "" for f in facts)
    present = {t.casefold() for t in _TECH.findall(evidence)}
    for text in texts:
        for clause in re.split(r"[;\n]|[.](?:\s|$)|\bpero\b", text, flags=re.I):
            denial = _DENIAL.search(clause)
            if not denial:
                continue
            tail = clause[denial.end():]
            if re.search(r"\b(?:años?|versión|avanzad\w*|duración|certific\w*|profundidad|profesional|nivel)\b|\d", tail, re.I):
                continue
            if any(t.casefold() in present for t in _TECH.findall(tail)):
                raise InvalidAnalysisError("analysis.rubric.false_absence",
                                           "La respuesta niega una competencia citada en la evidencia.")


def calibrate(scores, requirements, gaps, vacancy, facts, goals, accepted, incomplete, individual, level_gap, reasons):
    title = vacancy.get("title") or ""
    excerpts = [f.get("source_excerpt") or "" for f in facts]
    check_absence([*reasons, *gaps, *(v["evidence"] for v in scores.values()),
                   *(v["evidence"] for v in requirements)], facts)
    limits = []

    def cap(maximum, code, reason):
        limits.append((Decimal(maximum), code, reason))

    lead = bool(goals) and all(LEADERSHIP.search(g) for g in goals)
    senior = lead or any(_SENIOR.search(t) for t in excerpts)
    if not accepted and senior and _TRAINING.search(title) and not any(_TRAINING.search(g) for g in goals):
        cap("1.5", "training", "La oferta es formativa y no figura entre tus objetivos de nivel profesional.")
    if not accepted and lead and (individual or level_gap or (_SUPPORT.search(title) and not LEADERSHIP.search(title))):
        cap("2", "support", "El puesto es de ejecución o apoyo y tus metas relevantes requieren mando.")
    if scores["functions"]["status"] == "contradicho":
        cap("2", "functions", "Las funciones son incompatibles con la experiencia y objetivos indicados.")
    if not scores["skills"]["score"] and not scores["experience"]["score"]:
        cap("2", "no_match", "No se acreditan habilidades ni experiencia comparable.")
    if not scores["alignment"]["score"] and scores["alignment"]["status"] == "contradicho":
        cap("2.5", "objectives", "El objetivo profesional es incompatible con el cargo.")
    if incomplete or scores["functions"]["status"] == "sin_evidencia":
        cap("3", "duties", "Faltan funciones verificables o la sección de tareas está incompleta.")

    # An undergraduate degree alone cannot certify a mandatory postgraduate qualification.
    for key in ("education", "requirements", "description"):
        match = _ADVANCED.search(vacancy.get(key) or "")
        if not match or re.search(r"\b(?:no|sin)\s*$", match.string[:match.start()], re.I):
            continue
        if re.search(r"\b(?:deseable|opcional|preferible|o equivalente)\b",
                     match.string[match.end():match.end()+45], re.I):
            continue
        if not any(_SPECIALIZATION.search(t) for t in excerpts):
            scores["education"].update(score=Decimal(0), status="sin_evidencia",
                                       evidence="No se acredita el posgrado mínimo indicado.")
            if not any(_SPECIALIZATION.search(r["requirement"]) for r in requirements):
                requirements.append(dict(requirement=match.group(), status="sin_evidencia",
                                         evidence=scores["education"]["evidence"]))
            for item in requirements:
                if _SPECIALIZATION.search(item["requirement"]) and item["status"] == "cumple":
                    item.update(status="sin_evidencia", evidence=scores["education"]["evidence"])
            cap("3.5", "missing", "Falta acreditar el posgrado mínimo.")
        break

    if not any(excerpts) or incomplete or scores["functions"]["status"] == "sin_evidencia":
        confidence = ("baja", "Falta evidencia para contrastar el perfil con las tareas del puesto.")
    elif (any(r["status"] == "sin_evidencia" for r in requirements)
          or any(c["status"] == "sin_evidencia" for c in scores.values())
          or (vacancy.get("quality") or {}).get("detail_status") != "confirmed"):
        confidence = ("media", "Hay requisitos, criterios o detalles por verificar.")
    else:
        confidence = ("alta", "Hay detalle de la oferta y evidencia para contrastar sus criterios.")
    return min(limits, key=lambda item: item[0], default=None), dict(zip(("level", "reason"), confidence))


_INDIVIDUAL_SCOPE = re.compile(
    r"\b(?:sin (?:personal|equipo|personas) a cargo|sin (?:mando|autonomía|capacidad de decisión)|"
    r"(?:rol|cargo|trabajo|ejecución) (?:estrictamente |exclusivamente )?individual|"
    r"no (?:tendrá|tiene) (?:equipo|personal|personas) a cargo)\b", re.I,
)
_QUALIFIER = re.compile(
    r"\b(?:experiencia|haber|deseable|preferible|requisito|posibilidad|anterior|opcional|"
    r"no es|no será|no se trata de|no requiere|no es necesario)\b", re.I,
)


def individual_scope(vacancy):
    """Require affirmative scope and concrete work in the same untruncated field."""
    from jobs.quality import duty_clauses

    quality = vacancy.get("quality") or {}
    if quality.get("essential_content_sufficient") is False:
        return None
    for key in ("responsibilities", "description"):
        if key in quality.get("truncated_fields", []):
            continue
        text = vacancy.get(key) or ""
        for m in _INDIVIDUAL_SCOPE.finditer(text):
            prefix = re.split(r"[.;!?\n]", text[:m.start()])[-1]
            if _QUALIFIER.search(prefix):
                continue
            # Remove only the role marker so 'no tendrá personal' does not
            # invalidate an affirmative assignment in the same sentence.
            nearby = text[max(0, m.start()-175):m.start()] + " " + text[m.end():m.end()+175]
            if any(duty_clauses({key: nearby}, key)):
                return m.group()
    return None


def transfer_signals(vacancy, evidence):
    """A review hint, never a score or a claim of skill proficiency."""
    from jobs.quality import duty_clauses

    terms = set()
    for fact in evidence:
        if fact.get("category") in {"skill", "experience", "achievement"}:
            quote = fact.get("source_excerpt") or ""
            for clause in re.split(r"[;!\n]|\.\s", quote):
                if not re.search(r"\b(?:no|sin|nunca|desconozco)\b", clause, re.I):
                    terms.update(t.casefold() for t in _TECH.findall(clause))
    duties = (clause for key in ("responsibilities", "description", "requirements")
              for clause in duty_clauses(vacancy, key))
    return sorted(terms.intersection(t.casefold() for clause in duties for t in _TECH.findall(clause)))[:5]
