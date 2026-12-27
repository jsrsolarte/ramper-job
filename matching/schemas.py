import re
from jobs.quality import duty_clauses, duty_sources
from .conflicts import recover_english_minimum, resolve_conflict
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.utils import timezone

from .score_scale import rounded_star_score

from .role_scope import LEADERSHIP as _LEADERSHIP_GOAL, individual_work, relevant_goals
from .models import (
    PROMPT_VERSION,
    HISTORICAL_RUBRIC_CRITERIA_V3,
    RUBRIC_CRITERIA,
    RUBRIC_STATUSES,
    RUBRIC_VERSION,
)


class InvalidAnalysisError(ValueError):
    """The model returned a response outside the agreed analysis schema."""

    def __init__(self, code: str, message: str):
        # Codes are constants from this module; never derive them from model data.
        self.code = code
        super().__init__(message)


class InvalidSearchKeywordsError(ValueError):
    """The model returned an invalid set of search keywords."""


def validate_search_keywords(payload: dict) -> list[str]:
    if not isinstance(payload, dict):
        raise InvalidSearchKeywordsError("La respuesta de búsqueda debe ser un objeto JSON.")
    keywords = payload.get("keywords")
    if not isinstance(keywords, list):
        raise InvalidSearchKeywordsError("Las palabras clave deben venir en una lista.")
    normalized, seen = [], set()
    for item in keywords:
        if not isinstance(item, str):
            raise InvalidSearchKeywordsError("Cada palabra clave debe ser texto.")
        term = " ".join(item.split())
        if not term or len(term) > 100:
            raise InvalidSearchKeywordsError("Cada palabra clave debe contener entre 1 y 100 caracteres.")
        if term.casefold() not in seen:
            normalized.append(term)
            seen.add(term.casefold())
        if len(normalized) > 5:
            raise InvalidSearchKeywordsError("El modelo no puede devolver más de cinco palabras clave.")
    return normalized


LEVEL_LIMIT = Decimal("2.5")
# Conservative gate for the ceiling. Task lists and job titles alone do not
# prove that a role excludes leadership or independent decision making.
_SUBORDINATION = re.compile(
    r"\b(?:sin (?:personal|equipo a cargo|autonom[ií]a|mando|capacidad de decisi[oó]n)|"
    r"bajo (?:la )?(?:supervisi[oó]n directa|instrucciones)|siguiendo (?:las )?instrucciones|"
    r"no (?:decide|coordina personas|tendr[aá] personal a cargo)|revisi[oó]n de un tutor)\b", re.I,
)


_SUPERVISED = re.compile(
    r"\b(?:siguiendo (?:las )?instrucciones|bajo (?:la )?supervisi[oó]n directa|"
    r"reporta al (?:supervisor|coordinador|jefe)|revisi[oó]n de un tutor)\b", re.I,
)
_NO_AUTHORITY = re.compile(
    r"\b(?:sin (?:personal a cargo|personal ni decisiones|autonom[ií]a|mando)|"
    r"no decide [^.]{1,60} ni coordina personas)\b", re.I,
)
_LEADS_TEAM = re.compile(
    r"\b(?:liderar?|dirigir|dirige|supervisar?|coordinar?)\s+(?:a\s+)?(?:\w+\s+){0,3}"
    r"(?:equipo|personal|vendedores|asesores|ingenieros|centros)\b", re.I,
)


_SENIORITY_PENALTY = re.compile(
    r"\b(?:sobrecu?alific(?:ad[oa]s?|aci[oó]n)|"
    r"trayectoria superior|nivel jer[aá]rquico|perfil superior|overqualified|overqualification)\b", re.I,
)
_LEVEL_CONFLICT = re.compile(
    r"\b(?:subordinad[oa]s?|bajo supervisi[oó]n|sin personal a cargo|busca liderar|"
    r"exige liderazgo|nivel de autonom[ií]a|menor autonom[ií]a|"
    r"(?:conflicto|diferencia|desajuste|desfase|incompatibilidad) de (?:nivel|jerarqu[ií]a)|"
    r"liderazgo (?:previo|anterior)|trayectoria de liderazgo|bajo tutor[ií]a)\b", re.I,
)


def validate_explicit_target(result, phrases, vacancy):
    """Reject a seniority objection, never award points for a title alone."""
    title = str(vacancy.get("title") or "").strip().casefold()
    if not title or _LEADERSHIP_GOAL.search(title) or not any(
        phrase.strip().casefold() == title for phrase in phrases
    ):
        return
    alignment = result["score_breakdown"]["alignment"]
    gaps = " ".join(result["gaps"])
    explanation = alignment["evidence"] + " " + gaps
    if _SENIORITY_PENALTY.search(gaps) or (
        alignment["score"] < alignment["max_score"] and (_SENIORITY_PENALTY.search(explanation) or _LEVEL_CONFLICT.search(explanation))
    ):
        raise InvalidAnalysisError("analysis.level.explicit_target", "La objeción de nivel contradice la meta elegida.")


def _explicit_subordination(phrases, duties):
    """Recover an omitted citation only from two nearby, independent signals."""
    if not phrases or not all(_LEADERSHIP_GOAL.search(phrase) for phrase in phrases):
        return None
    for text in duties:
        supervision = _SUPERVISED.search(text)
        authority = _NO_AUTHORITY.search(text)
        if not supervision or not authority:
            continue
        start = min(supervision.start(), authority.start())
        end = max(supervision.end(), authority.end())
        if end - start <= 240:
            stop = text.find(".", end, start + 240)
            if stop >= 0:
                end = stop + 1
            return {"target": phrases[0], "duty": text[max(0, end - 240):end]}
    return None


def citation_targets(phrases, vacancy):
    """Restrict generation to citations the local validator could accept."""
    quality = vacancy.get("quality") or {}
    if (quality.get("essential_content_sufficient") is False
            or {"description", "responsibilities"}.intersection(quality.get("truncated_fields", []))
            or _authority_confirmed(vacancy)
            or not any(_SUBORDINATION.search(vacancy.get(k) or "") for k in ("responsibilities", "description"))):
        return []
    return [p for p in phrases if len(p) <= 240 and _LEADERSHIP_GOAL.search(p)]


def _verified_level_gap(gap, alignment, phrases, vacancy):
    """Only a cited leadership preference and a cited duty can justify a ceiling."""
    if not isinstance(gap, dict) or set(gap) != {"target", "duty"}:
        raise InvalidAnalysisError("analysis.level.schema", "Formato de nivel inválido.")
    target, duty = gap["target"], gap["duty"]
    duties = [vacancy[key] for key in ("responsibilities", "description")
              if isinstance(vacancy.get(key), str)]
    # A title alone never establishes subordination. An explicit interest
    # in this exact role takes precedence over another search alternative.
    title = str(vacancy.get("title") or "").strip().casefold()
    if title and any(title == phrase.strip().casefold() for phrase in phrases):
        return None
    quality = vacancy.get("quality") or {}
    if (quality.get("essential_content_sufficient") is False
            or {"responsibilities", "description"}.intersection(quality.get("truncated_fields", []))):
        return None
    if any(_LEADS_TEAM.search(text) for text in duties):
        return None
    if gap == {"target": "", "duty": ""}:
        return _explicit_subordination(phrases, duties)
    if (alignment["status"] != "contradicho" or not isinstance(target, str)
            or not target.strip() or len(target) > 240 or target not in phrases
            or not isinstance(duty, str) or not 12 <= len(duty.strip()) <= 240
            or not any(isinstance(text, str) and duty in text for text in duties)):
        raise InvalidAnalysisError("analysis.level.evidence", "El desajuste de nivel no tiene citas verificables.")
    if not _LEADERSHIP_GOAL.search(target) or not _SUBORDINATION.search(duty):
        raise InvalidAnalysisError("analysis.level.uncertain", "La cita no acredita una diferencia de responsabilidad.")
    return gap


_OPTIONAL = re.compile(
    r"\b(?:deseable[s]?|preferible[s]?|opcional(?:es)?|no (?:es )?(?:obligatori[oa]|indispensable)|"
    r"se (?:valora|prefiere)|será un plus)\b", re.I,
)
_AUTHORITY = re.compile(
    r"\b(?:(?:decid[ei]r?|aprueba|aprobar|defin[ei]r?|asigna[r]?|administrar?|gestionar?)\s+"
    r"(?:\w+\s+){0,2}(?:presupuestos?|metas|cuotas|recursos|turnos)|"
    r"(?:equipo|personal|colaboradores|empleados) a cargo|toma de decisiones estratégicas)\b", re.I,
)


def _authority_confirmed(vacancy):
    for key in ("responsibilities", "description"):
        text = vacancy.get(key)
        if not isinstance(text, str):
            continue
        for clause in re.split(r"[.;!?\n]", text):
            for pattern in (_LEADS_TEAM, _AUTHORITY):
                for match in pattern.finditer(clause):
                    prefix = clause[:match.start()]
                    if not re.search(r"\b(?:no|sin|nunca|experiencia|requisito|debe haber)\b", prefix, re.I):
                        return True
    return False


_LEVEL_MISMATCH = re.compile(
    r"\b(?:sobrec(?:u)?alific(?:ad[oa]|aci[oó]n)|(?:puesto|cargo|rol) (?:de )?(?:nivel )?inferior|"
    r"(?:nivel|jerarquía) (?:de (?:los )?cargos previos )?(?:es )?superior al (?:cargo|puesto|rol)|"
    r"(?:desajuste|desfase|incompatibilidad) de (?:nivel|jerarquía)|menor autonomía)\b", re.I,
)
_UNCERTAIN_GAP = re.compile(
    r"\b(?:sin|no|ni|nunca|descarta|posible|riesgo|podría|quizás|aparente|evitar)\b", re.I,
)


def _declared_mismatch(gaps):
    return any(_LEVEL_MISMATCH.search(clause) and not _UNCERTAIN_GAP.search(clause)
               for gap in gaps for clause in re.split(r"[.;!?\n]", gap))


# Only downgrade an explicit description of missing proof. An actual refusal,
# negative declaration or incompatible constraint still supports a deduction.
_MISSING_PROOF = re.compile(
    r"\b(?:sin (?:evidencia|constancia|registro|pruebas?|soporte)|"
    r"(?:ausencia|falta) de (?:evidencia|constancia|registro|pruebas?|soporte)|"
    r"no (?:hay|existe|tiene|cuenta con|se encuentra) (?:\w+ ){0,2}(?:evidencia|constancia|registro|mención|información)|"
    r"no (?:se )?(?:consta|figura|aparece|menciona|evidencia|registra|acredita|indica|especifica|"
    r"documenta|reporta|demuestra|observa|detalla|incluye|describe|verifica|señala|encuentra)n?|"
    r"no (?:acreditad|documentad|mencionad|demostrad|verificad|registrad)[oa]s?|"
    r"not (?:mentioned|documented|listed)|no evidence)\b", re.I,
)
_EXPLICIT_CONFLICT = re.compile(
    r"\b(?:no (?:pued[eo]|acept[ao]|dispone de|tiene|posee|cuenta con|está disponible)(?! (?:evidencia|constancia|registro|pruebas?|soporte|información)\b)|"
    r"(?:disponibilidad|jornada|turno) (?:solo|exclusiv\w*|únicamente)|"
    r"(?:solo|únicamente) (?:disponibilidad|jornada|turno)|rechaza|incompatible con|"
    r"(?:licencia|certificado|permiso) (?:vencid[oa]|caducad[oa]|revocad[oa]))\b", re.I,
)
_SCOPE_DIFFERENCE = re.compile(
    r"\b(?:nivel (?:directivo|gerencial|jerárquico) (?:alto|superior) (?:frente|respecto) al? "
    r"(?:alcance|cargo|puesto|rol|nivel)|(?:seniority|jerarquía|nivel) superior al "
    r"(?:alcance|rango|nivel|puesto|cargo))\b", re.I,
)
_FUNCTIONAL_GAP = re.compile(
    r"\b(?:desajuste (?:funcional|de funciones)|"
    r"(?:funciones|responsabilidades) (?:incompatibles|ajenas) (?:con|a))\b", re.I,
)


_RESTRICTION = re.compile(
    r"\b(?:no (?:tengo|dispongo|cuento con|poseo|pued[eo]|acept[oa]|conozco|estoy disponible)|"
    r"sin (?:licencia|permiso|disponibilidad|certificación)|"
    r"(?:solo|únicamente|exclusivamente) (?:puedo|trabajo|acepto|diurn[oa]|nocturn[oa])|"
    r"(?:inglés|ingl[eé]s nivel|nivel de ingl[eé]s) [abc][12]|"
    r"(?:licencia|permiso|certificación) (?:está )?(?:vencid[oa]|caducad[oa]|revocad[oa]))\b", re.I,
)


_TOPICS = tuple(re.compile(pattern, re.I) for pattern in (
    r"\b(?:turno|horario|diurn|nocturn|noche|jornada|rotativ|madrugada)\w*",
    r"\b(?:licencia|conduci|pase|permiso)\w*",
    r"\b(?:viaj|desplaz|traslad)\w*",
    r"\b(?:ingl[eé]s|english)\b",
    r"\b(?:certific|diploma|tarjeta profesional)\w*",
))


def _supports_conflict(requirement, evidence, facts):
    quote = " ".join(evidence.strip(" «»“”\"'").split()).casefold().rstrip(".")
    if len(quote) < 8 or not (_EXPLICIT_CONFLICT.search(quote) or _RESTRICTION.search(quote)):
        return False
    # A schedule restriction cannot prove that a credential is incompatible.
    topics = [pattern for pattern in _TOPICS if pattern.search(quote)]
    if _NIGHTS.search(quote) and not _NIGHTS.search(requirement):
        return False
    if topics and not any(pattern.search(requirement) for pattern in topics):
        return False
    for fact in facts:
        text = " ".join(str(fact.get("source_excerpt") or "").split()).casefold()
        if re.search(r"(?<!\w)" + re.escape(quote) + r"(?!\w)", text):
            return True
    return False


_NIGHTS = re.compile(r"\b(?:nocturn\w*|noches?|trasnoch\w*|madrugadas?)\b", re.I)


def _vacancy_text(vacancy):
    return "\n".join(" ".join(str(vacancy.get(key) or "").split())
                     for key in ("description", "requirements", "responsibilities", "education",
                                 "experience", "contract_type", "modality"))


def _normalize_contradictions(requirements, facts, listing=None, *, verify=False):
    verified = set()
    for item in requirements:
        evidence = item["evidence"]
        if item["status"] != "contradicho":
            continue
        absence = _MISSING_PROOF.search(evidence) and not _EXPLICIT_CONFLICT.search(evidence)
        if verify and listing and facts is not None and not absence:
            proof = resolve_conflict(item, facts, listing)
            if proof:
                if proof["correction"] in verified:
                    item.update(status="sin_evidencia", correction="duplicate_conflict")
                else:
                    verified.add(proof["correction"])
                    item.update(proof)
                continue
            if proof is False:
                item.update(status="sin_evidencia", original_status="contradicho", correction="unverified_conflict")
                continue
        requirement = item["requirement"].strip(" «»“”\"'").casefold().rstrip(".")
        unverified = listing is not None and (not requirement or requirement not in listing.casefold())
        if unverified or absence or (facts is not None and not _supports_conflict(requirement, evidence, facts)):
            item.update(status="sin_evidencia", original_status="contradicho",
                        correction="missing_proof" if absence else "unverified_conflict")


def _material_gap(gaps, accepted):
    for gap in gaps:
        for clause in re.split(r"[.;!?\n]|\b(?:pero|aunque|sin embargo)\b", gap, flags=re.I):
            if _UNCERTAIN_GAP.search(clause):
                continue
            if _FUNCTIONAL_GAP.search(clause):
                return True
            if not accepted and (_LEVEL_MISMATCH.search(clause) or _SCOPE_DIFFERENCE.search(clause)):
                return True
    return False


def _score_limit(requirements, uncertain, individual, mismatch, incomplete, material_gap):
    missing = [item for item in requirements if item["status"] == "sin_evidencia"]
    if any(item["status"] == "contradicho" for item in requirements):
        return Decimal("2.5"), "contradiction", "La evidencia contradice un requisito obligatorio."
    if individual:
        return (Decimal("3"), "individual",
                "Buscas liderazgo en esta actividad. La ficha describe ejecución individual sin confirmar autoridad.")
    if mismatch:
        return (Decimal("3"), "level_mismatch",
                "El análisis señala un desajuste de nivel con tu meta de liderazgo y la oferta no acredita mando.")
    if len(missing) >= 2:
        return Decimal("3"), "multiple", "Falta acreditar dos o más requisitos obligatorios."
    if missing:
        return Decimal("3.5"), "missing", "Falta acreditar un requisito obligatorio."
    if material_gap:
        return (Decimal("4"), "declared_gap",
                "El análisis señala una brecha de nivel o funciones que impide confirmar un ajuste pleno.")
    if incomplete:
        return Decimal("4"), "duties", "La ficha no permite verificar las funciones completas del cargo."
    if uncertain:
        return Decimal("4"), "scope", "Buscas liderazgo y la oferta no confirma autoridad sobre personas o decisiones."
    return None


def _low_score_review(scores, deductions, incomplete, quality=None):
    missing = [k for k, v in scores.items() if v["status"] == "sin_evidencia"]
    conflicts = [k for k, v in scores.items() if v["status"] == "contradicho"]
    if deductions or conflicts:
        code = "conflict"
        reason = "Hay incompatibilidades señaladas. Verifica las citas del desglose."
    elif quality and set(quality.get("duty_sources", ())) & set(quality.get("truncated_fields", ())):
        code = "truncated_duties"
        reason = "La sección de tareas se recortó. Comprueba las funciones en la publicación completa."
    elif quality and quality.get("duty_sources") and "functions" in missing:
        code = "unverified_match"
        reason = "La oferta describe tareas, pero falta demostrar experiencia comparable. Revisa las competencias transferibles."
    elif incomplete or "functions" in missing:
        code = "missing_duties"
        reason = "Faltan tareas verificables para comparar. Revisa la ficha completa antes de descartar."
    elif missing:
        code = "missing_evidence"
        reason = "Falta evidencia en algunos criterios. Comprueba si el CV acredita experiencia transferible."
    else:
        code = "partial"
        reason = "Revisa el ajuste parcial de cada criterio."
    return dict(code=code, reason=reason, missing=missing, conflicts=conflicts, incomplete=incomplete)


def validate_analysis(payload: dict, *, rubric_version: int = RUBRIC_VERSION, prompt_version=PROMPT_VERSION,
                      critical_deduction=None, search_phrases=(), vacancy_facts=None, profile_evidence=None) -> dict:
    if rubric_version not in (3, RUBRIC_VERSION):
        raise InvalidAnalysisError("analysis.rubric.version_unsupported", "La versión de rúbrica solicitada ya no está activa.")
    if not isinstance(payload, dict):
        raise InvalidAnalysisError("analysis.schema.not_object", "La respuesta debe ser un objeto JSON.")
    response_version = payload.get("rubric_version")
    if (isinstance(response_version, bool) or not isinstance(response_version, int)
            or response_version != rubric_version):
        raise InvalidAnalysisError("analysis.rubric.version", "La respuesta no corresponde a la versión de rúbrica solicitada.")
    score_breakdown = _validate_score_breakdown(payload.get("score_breakdown"), rubric_version=rubric_version)
    critical_requirements = _validate_critical_requirements(payload.get("critical_requirements"))
    if prompt_version >= 13:
        critical_requirements = [item for item in critical_requirements
                                 if not _OPTIONAL.search(item["requirement"])]
    if prompt_version >= 16:
        listing = None
        if prompt_version >= 18 and profile_evidence is not None and vacancy_facts is not None:
            listing = _vacancy_text(vacancy_facts)
            # Days of the week alone never imply night work.
            if not _NIGHTS.search(listing):
                critical_requirements = [
                    item for item in critical_requirements if not _NIGHTS.search(item["requirement"])
                ]
        _normalize_contradictions(
            critical_requirements, profile_evidence if prompt_version >= 17 else None, listing, verify=prompt_version >= 19,
        )
    if prompt_version >= 19:
        critical_requirements = [item for item in critical_requirements if item.get("correction") != "duplicate_conflict"]
    if rubric_version == 4 and prompt_version >= 20:
        recover_english_minimum(critical_requirements, profile_evidence, listing)
    if critical_deduction is None:
        critical_deduction = "1.0"
    deduction_per_requirement = Decimal(str(critical_deduction))
    deductions = [
        {"requirement": item["requirement"], "evidence": item["evidence"], "points": deduction_per_requirement}
        for item in critical_requirements if item["status"] == "contradicho"
    ]
    gaps = _string_list(payload.get("gaps"), "brechas")
    title = str((vacancy_facts or {}).get("title") or "").strip().casefold()
    accepted = title and any(title == phrase.strip().casefold() for phrase in search_phrases)
    material_gap = prompt_version >= 16 and _material_gap(gaps, accepted)
    gap = None
    uncertain = individual = mismatch = incomplete = filtered_scope = False
    if prompt_version >= 15 and vacancy_facts and ("quality" in vacancy_facts or vacancy_facts.get("requirements")):
        quality = vacancy_facts.get("quality") or {}
        sources = duty_sources(vacancy_facts)
        incomplete = (not sources or quality.get("essential_content_sufficient") is False
                      or bool(set(sources).intersection(quality.get("truncated_fields", []))))
    if vacancy_facts is not None:
        if prompt_version >= 14:
            search_phrases = relevant_goals(search_phrases, vacancy_facts)
        alignment = score_breakdown["alignment"]
        gap = _verified_level_gap(payload.get("level_gap"), alignment, search_phrases, vacancy_facts)
        if gap and not payload["level_gap"]["target"]:
            explanation = f'Buscas {gap["target"]}. La oferta indica «{gap["duty"]}».'
            alignment.update(score=Decimal("0"), status="contradicho", evidence=explanation[:240])
            gaps = [explanation[:220], *gaps[:2]]
        elif not gap and search_phrases and all(_LEADERSHIP_GOAL.search(p) for p in search_phrases):
            # A generic commercial title cannot establish authority on its own.
            title = str(vacancy_facts.get("title") or "")
            duties = str(vacancy_facts.get("responsibilities") or vacancy_facts.get("description") or "")
            if prompt_version >= 13:
                authority = _authority_confirmed(vacancy_facts)
                if prompt_version >= 15:
                    authority = authority or any(
                        _authority_confirmed({"description": clause})
                        for clause in duty_clauses(vacancy_facts, "requirements")
                    )
                    mismatch = not authority and _declared_mismatch(gaps)
                uncertain = alignment["score"] > 0 and not authority
                filtered_scope = (prompt_version >= 19 and not duty_sources(vacancy_facts)
                                  and bool((vacancy_facts.get("quality") or {}).get("company_text_removed")))
                individual = prompt_version >= 14 and not authority and individual_work(
                    vacancy_facts, include_requirements=prompt_version >= 15, uncertain_scope=filtered_scope,
                )
            else:
                uncertain = not _LEADERSHIP_GOAL.search(title) and not _LEADS_TEAM.search(duties)
            if (uncertain or individual) and not mismatch:
                gaps = ["Confirma el alcance de las decisiones y la responsabilidad sobre el equipo.", *gaps[:2]]
    reasons = _string_list(payload.get("reasons"), "razones")
    confidence = None
    extra_limit = None
    if rubric_version == 4:
        from .calibration import calibrate

        extra_limit, confidence = calibrate(
            score_breakdown, critical_requirements, gaps, vacancy_facts or {}, profile_evidence or [],
            search_phrases, accepted, incomplete, individual, bool(gap),
            reasons,
        )
    raw_total = sum((item["score"] for item in score_breakdown.values()), Decimal("0.0"))
    # Retain precision for audit, but make every eligibility decision on visible stars.
    raw_score = max(Decimal("0"), min(Decimal("5"), raw_total - sum(
        (item["points"] for item in deductions), Decimal("0.0")
    )))
    level_limit = None
    if gap and raw_score > LEVEL_LIMIT:
        level_limit = {**gap, "before": float(raw_score), "maximum": float(LEVEL_LIMIT)}
        raw_score = LEVEL_LIMIT
    score_limit = None
    limit = _score_limit(
        critical_requirements, uncertain, individual, mismatch, incomplete, material_gap,
    ) if prompt_version >= 13 else None
    if individual and filtered_scope and limit and limit[1] == "individual":
        limit = (Decimal("3"), "unconfirmed_role",
                 "Buscas liderazgo. El título operativo y la información disponible no permiten confirmar mando.")
    if (rubric_version == 4 and prompt_version >= 23 and vacancy_facts and not accepted
            and search_phrases and all(_LEADERSHIP_GOAL.search(p) for p in search_phrases)
            and not _authority_confirmed(vacancy_facts)
            and not any(_authority_confirmed({"description": c}) for c in duty_clauses(vacancy_facts, "requirements"))):
        from .calibration import individual_scope

        marker = individual_scope(vacancy_facts)
        if marker and (not limit or limit[0] > LEVEL_LIMIT):
            limit = (LEVEL_LIMIT, "individual_scope",
                     f"Tus metas requieren liderazgo. La ficha indica «{marker}» y describe tareas individuales.")
    if extra_limit and (not limit or extra_limit[0] < limit[0]):
        limit = extra_limit
    if limit and raw_score > limit[0]:
        maximum, code, explanation = limit
        score_limit = {"before": float(raw_score), "maximum": float(maximum),
                       "code": code, "explanation": explanation}
        raw_score = maximum
    total = rounded_star_score(raw_score)
    review = None
    if rubric_version == 4 and prompt_version >= 21 and total <= Decimal("0.5"):
        review = _low_score_review(score_breakdown, deductions, incomplete,
                                   (vacancy_facts or {}).get("quality") if prompt_version >= 22 else None)
        if prompt_version >= 23 and review["code"] == "unverified_match":
            from .calibration import transfer_signals

            terms = transfer_signals(vacancy_facts or {}, profile_evidence or [])
            if terms:
                review["shared_terms"] = terms
                review["reason"] += " La ficha y el CV mencionan " + ", ".join(terms) + "."
    review_scope = (
        rubric_version == 4 and prompt_version >= 22 and total >= 3 and vacancy_facts
        and not accepted and search_phrases and all(_LEADERSHIP_GOAL.search(p) for p in search_phrases)
        and not _LEADERSHIP_GOAL.search(vacancy_facts.get("title") or "")
        and not _authority_confirmed(vacancy_facts)
        and not any(_authority_confirmed({"description": c}) for c in duty_clauses(vacancy_facts, "requirements"))
    )
    return {
        "low_score_review": review,
        "scope_review": bool(review_scope),
        "score": total,
        "raw_score": raw_score,
        "confidence": confidence,
        "level_limit": level_limit,
        "score_limit": score_limit,
        "score_breakdown": score_breakdown,
        "critical_requirements": critical_requirements,
        "deductions": deductions,
        "reasons": reasons,
        "gaps": gaps,
    }


def _validate_score_breakdown(value, *, rubric_version=RUBRIC_VERSION):
    if rubric_version not in (3, RUBRIC_VERSION):
        raise InvalidAnalysisError("analysis.rubric.version_unsupported", "La versión de rúbrica solicitada ya no está activa.")
    criteria = RUBRIC_CRITERIA if rubric_version == 4 else HISTORICAL_RUBRIC_CRITERIA_V3
    if not isinstance(value, dict) or set(value) != set(criteria):
        raise InvalidAnalysisError("analysis.rubric.criteria_set", "El desglose debe incluir exactamente los criterios de la rúbrica.")
    validated = {}
    for key, definition in criteria.items():
        item = value.get(key)
        if not isinstance(item, dict):
            raise InvalidAnalysisError(f"analysis.rubric.{key}.not_object", f"El criterio {key} debe ser un objeto.")
        raw_points, status, evidence = item.get("score"), item.get("status"), item.get("evidence")
        try:
            points = Decimal(str(raw_points))
        except (InvalidOperation, ValueError):
            raise InvalidAnalysisError(f"analysis.rubric.{key}.score_not_numeric", f"El puntaje de {key} debe ser numérico.") from None
        maximum = Decimal(str(definition["max_score"]))
        if isinstance(raw_points, bool) or not points.is_finite() or points < 0 or points > maximum:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.score_out_of_range", f"El puntaje de {key} debe estar entre 0 y {maximum}.")
        precision = Decimal("0.05")
        if points % precision != 0:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.score_precision", f"El puntaje de {key} no cumple la precisión de la rúbrica.")
        if status not in RUBRIC_STATUSES:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.status_invalid", f"El estado de evidencia de {key} no es válido.")
        if not isinstance(evidence, str) or len(evidence.strip()) > 240:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.evidence_invalid", f"La evidencia de {key} debe ser texto de hasta 240 caracteres.")
        evidence = evidence.strip()
        if status == "no_aplica":
            if key not in {"education", "profile_criteria"} or points != maximum:
                raise InvalidAnalysisError(f"analysis.rubric.{key}.status_score_mismatch", f"El criterio {key} no puede marcarse como no aplicable con ese puntaje.")
        elif status in {"sin_evidencia", "contradicho"} and points != 0:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.status_score_mismatch", f"El criterio {key} debe recibir cero puntos si no hay evidencia o está contradicho.")
        elif status == "cumple" and points != maximum:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.status_score_mismatch", f"El criterio {key} debe recibir su máximo de puntos si se cumple completamente.")
        elif status == "parcial" and not 0 < points < maximum:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.status_score_mismatch", f"El criterio {key} debe tener un puntaje parcial menor que su máximo.")
        if (points > 0 or status == "contradicho") and not evidence:
            raise InvalidAnalysisError(f"analysis.rubric.{key}.evidence_required", f"El criterio {key} requiere evidencia para justificar su estado o puntaje.")
        validated[key] = {"score": points, "max_score": maximum, "status": status, "evidence": evidence}
    return validated


def _validate_critical_requirements(value):
    if not isinstance(value, list):
        raise InvalidAnalysisError("analysis.rubric.critical_requirements.not_list", "Los requisitos críticos deben venir en una lista.")
    validated, seen = [], set()
    for item in value:
        if not isinstance(item, dict):
            raise InvalidAnalysisError("analysis.rubric.critical_requirement.not_object", "Cada requisito crítico debe ser un objeto.")
        requirement = item.get("requirement")
        status = item.get("status")
        evidence = item.get("evidence", "")
        if not isinstance(requirement, str) or not requirement.strip() or len(requirement.strip()) > 180:
            raise InvalidAnalysisError("analysis.rubric.critical_requirement.text_invalid", "Cada requisito crítico debe tener texto de hasta 180 caracteres.")
        requirement = " ".join(requirement.split())
        if status not in {"cumple", "sin_evidencia", "contradicho"}:
            raise InvalidAnalysisError("analysis.rubric.critical_requirement.status_invalid", "El estado del requisito crítico no es válido.")
        if not isinstance(evidence, str) or len(evidence.strip()) > 240:
            raise InvalidAnalysisError("analysis.rubric.critical_requirement.evidence_invalid", "La evidencia crítica debe ser texto de hasta 240 caracteres.")
        evidence = evidence.strip()
        if status == "contradicho" and not evidence:
            raise InvalidAnalysisError("analysis.rubric.critical_requirement.evidence_required", "Un requisito crítico contradicho requiere evidencia explícita.")
        key = requirement.casefold()
        if key not in seen:
            validated.append({"requirement": requirement, "status": status, "evidence": evidence})
            seen.add(key)
    return validated


def validate_organization(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise InvalidAnalysisError("analysis.organization.not_object", "La organización debe ser un objeto JSON.")
    summary = payload.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        raise InvalidAnalysisError("analysis.organization.summary_invalid", "El resumen organizado debe incluir texto.")
    return {
        "summary": summary.strip()[:300],
        "keywords": _string_list(payload.get("keywords", []), "palabras clave"),
        "responsibilities": _string_list(payload.get("responsibilities", []), "responsabilidades"),
        "requirements": _string_list(payload.get("requirements", []), "requisitos"),
        "conditions": _string_list(payload.get("conditions", []), "condiciones"),
    }


def _string_list(value, label):
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        # Labels are internal constants at call sites and are not model values.
        safe_label = {"razones": "reasons", "brechas": "gaps", "palabras clave": "keywords",
                      "responsabilidades": "responsibilities", "requisitos": "requirements",
                      "condiciones": "conditions"}.get(label, "list")
        namespace = "analysis.organization" if safe_label in {"keywords", "responsibilities", "requirements", "conditions"} else "analysis.rubric"
        raise InvalidAnalysisError(f"{namespace}.{safe_label}.not_string_list", f"{label.capitalize()} debe ser una lista de textos.")
    return [item.strip()[:220].rstrip() for item in value if item.strip()][:5]


@transaction.atomic
def save_validated_analysis(analysis, payload: dict, *, quality_context=None, vacancy_facts=None, profile_evidence=None):
    if analysis.matching_config.rubric_version != RUBRIC_VERSION:
        raise InvalidAnalysisError("analysis.rubric.version_unsupported", "No se pueden guardar análisis con una rúbrica antigua.")
    parameters = analysis.matching_config.parameters or {}
    rubric_params = parameters.get("rubric") or {}
    default_deduction = "1.0"
    configured_version = rubric_params.get("version")
    deduction = rubric_params.get("critical_requirement_deduction", default_deduction)
    if configured_version not in (None, RUBRIC_VERSION):
        deduction = default_deduction
    result = validate_analysis(
        payload,
        rubric_version=analysis.matching_config.rubric_version,
        prompt_version=analysis.matching_config.prompt_version,
        critical_deduction=deduction, profile_evidence=profile_evidence,
        search_phrases=analysis.profile_revision.search_phrases,
        vacancy_facts=vacancy_facts if analysis.matching_config.prompt_version >= 9 else None,
    )
    analysis.score = result["raw_score"]
    score_breakdown = {
        key: {
            **item,
            "score": float(item["score"]),
            "max_score": float(item["max_score"]),
        }
        for key, item in result["score_breakdown"].items()
    }
    analysis.score_breakdown = {
        **score_breakdown,
        **({"scope_review": True} if result["scope_review"] else {}),
        **({"low_score_review": result["low_score_review"]} if result["low_score_review"] else {}),
        "confidence": result["confidence"],
        **({"level_limit": result["level_limit"]} if result["level_limit"] else {}),
        **({"score_limit": result["score_limit"]} if result["score_limit"] else {}),
        "critical_requirements": result["critical_requirements"],
        "deductions": [
            {**item, "points": float(item["points"])} for item in result["deductions"]
        ],
        "deduction_per_critical_requirement": str(deduction),
    }
    analysis.reasons = result["reasons"]
    analysis.gaps = result["gaps"]
    from .audit import capture

    analysis.scoring_snapshot = capture(vacancy_facts, profile_evidence, analysis.gaps)
    if quality_context is not None:
        analysis.quality_context = quality_context
    analysis.is_provisional = False
    analysis.error_message = ""
    analysis.status = analysis.Status.COMPLETED
    analysis.completed_at = timezone.now()
    analysis.organization_status = analysis.OrganizationStatus.DEFERRED
    analysis.processing_started_at = None
    analysis.save(update_fields=[
        "score", "score_breakdown", "reasons", "gaps", "scoring_snapshot", "error_message", "status",
        "organization_status", "processing_started_at", "completed_at", "updated_at", "is_provisional",
        *( ["quality_context"] if quality_context is not None else [] ),
    ])
    from dashboard.services import apply_discovery_score_threshold

    apply_discovery_score_threshold(analysis.profile, analysis.vacancy, result["score"], analysis=analysis)
    return analysis


@transaction.atomic
def save_provisional_analysis(analysis, quality_context):
    """Persist a neutral three-star result when the listing lacks job evidence."""
    analysis.score = Decimal("3.0")
    analysis.score_breakdown = {}
    analysis.reasons = ["La publicación no contiene suficiente información laboral para evaluar el ajuste."]
    analysis.gaps = ["Revisa funciones y requisitos con la empresa antes de decidir."]
    analysis.quality_context = quality_context
    analysis.is_provisional = True
    analysis.error_message = ""
    analysis.status = analysis.Status.COMPLETED
    analysis.completed_at = timezone.now()
    analysis.organization_status = analysis.OrganizationStatus.DEFERRED
    analysis.processing_started_at = None
    analysis.save(update_fields=[
        "score", "score_breakdown", "reasons", "gaps", "quality_context", "is_provisional",
        "error_message", "status", "organization_status", "processing_started_at", "completed_at", "updated_at",
    ])
    from dashboard.services import register_recommendation_event

    register_recommendation_event(analysis.profile, analysis.vacancy, source_analysis=analysis)
    return analysis


def save_validated_organization(organization, payload: dict):
    content = validate_organization(payload)
    organization.content = content
    organization.status = organization.Status.COMPLETED
    organization.error_message = ""
    organization.processing_started_at = None
    organization.save(update_fields=["content", "status", "error_message", "processing_started_at", "updated_at"])
    organization.analyses.update(organization_status="completed")
    return organization



def validate_title_decisions(decisions, submitted):
    if not isinstance(decisions, list):
        return False
    expected_ids = {item["id"] for item in submitted}
    valid_decisions = all(
        isinstance(item, dict) and set(item) == {"id", "classification"}
        and isinstance(item["id"], str) and item["id"] in expected_ids
        and isinstance(item["classification"], str)
        and item["classification"] in {"compatible", "uncertain", "clearly_unrelated"}
        for item in decisions
    )
    ids = [item["id"] for item in decisions] if valid_decisions else []
    return valid_decisions and len(ids) == len(expected_ids) and set(ids) == expected_ids
