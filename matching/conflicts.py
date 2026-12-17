"""Verify narrow incompatibilities against both sources before scoring."""
import re
import unicodedata


def _fold(text):
    return " ".join(unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().split())


_LANGUAGE = re.compile(r"\b(?:ingles|english)\b")
_LEVEL = re.compile(r"\b[abc][12]\b")
_NIGHT = re.compile(r"\b(?:nocturn\w*|noche[s]?|trasnoch\w*)\b")
_DAY_ONLY = re.compile(
    r"\b(?:(?:solo|unicamente|exclusivamente) (?:en |de )?(?:turno |jornada )?(?:dia|diurn[oa])|"
    r"no (?:puedo|acepto|trabajo)(?: trabajar)? (?:de |en |por la )?(?:turno |jornada )?(?:noche|nocturn[oa]))\b"
)
_TRAVEL = re.compile(r"\b(?:viajar|viajes?)\b")
_ABROAD = re.compile(r"\b(?:exterior|internacional\w*|extranjero|fuera del pais)\b")
_NO_TRAVEL = re.compile(r"\b(?:no (?:puedo|acepto) viajar|sin disponibilidad para viajar)\b")
_REQUIRED = re.compile(r"\b(?:obligatori\w*|indispensable|excluyente|minimo|se (?:exige|requiere)|debera)\b")
_UNCERTAIN = re.compile(
    r"\b(?:no (?:es |se |son )?(?:requiere|exige|obligatori\w*|necesari\w*|indispensable)|"
    r"deseable\w*|preferible\w*|opcional\w*|se valora|alternativa|o|plus)\b"
)


def _topic(text):
    if _LANGUAGE.search(text):
        return "english"
    if _NIGHT.search(text):
        return "night"
    if _TRAVEL.search(text):
        return "travel"
    return None


def _opposes(topic, condition, excerpt):
    if topic == "night":
        return _DAY_ONLY.search(excerpt) and not re.search(r"\b(?:antes|anteriormente|excepto|salvo)\b", excerpt)
    if topic == "travel":
        return _NO_TRAVEL.search(excerpt) and (
            _ABROAD.search(condition) if _ABROAD.search(excerpt) else
            not re.search(r"\b(?:a|por|los|durante|en|mas|fuera)\b", excerpt.split("viajar")[-1])
        )
    levels = _LEVEL.findall(excerpt)
    minimum = _LEVEL.findall(condition)
    return (_LANGUAGE.search(excerpt) and len(levels) == len(minimum) == 1
            and levels[0] < minimum[0] and not re.search(r"\b(?:curso|estudio|preparacion|meta)\b", excerpt))


def resolve_conflict(item, facts, listing):
    """Return None for unrelated topics, False for insufficient proof, or a literal pair."""
    claim = _fold(item["requirement"])
    topic = _topic(claim)
    if not topic:
        return None
    conditions = []
    for clause in re.split(r"[.;!?\n]", listing):
        text = _fold(clause)
        if (_topic(text) == topic and (_REQUIRED.search(text) or text == claim.rstrip("."))
                and not _UNCERTAIN.search(text)
                and not re.search(r"\b(?:sin|no)\b", text) and len(clause.strip()) <= 180):
            conditions.append(clause.strip())
    if len(conditions) != 1:
        return False
    condition = _fold(conditions[0])
    if topic == "english" and _LEVEL.findall(claim) and _LEVEL.findall(claim) != _LEVEL.findall(condition):
        return False
    matches = []
    for fact in facts:
        for part in re.split(r"[.;!?\n]", fact.get("source_excerpt") or ""):
            excerpt = _fold(part)
            if not excerpt or len(part.strip()) > 240:
                continue
            if _opposes(topic, condition, excerpt):
                matches.append((part.strip(), fact.get("id")))
            elif topic == "english" and _LANGUAGE.search(excerpt) and _LEVEL.search(excerpt):
                return False
            elif topic == "travel" and not _NO_TRAVEL.search(excerpt) and re.search(r"\b(?:puedo viajar|disponibilidad para viajar)\b", excerpt):
                return False
            elif topic == "night" and _NIGHT.search(excerpt) and "disponibilidad" in excerpt:
                return False
    if not matches:
        return False
    quote, fact_id = matches[0]
    return {"requirement": conditions[0], "evidence": quote, "source_fact_id": fact_id,
            "correction": "verified_" + topic}


# Only recover omitted requirements when the minimum and the language are
# adjacent. A licence C1 in the same sentence is not an English level.
_ENGLISH_LEVEL = re.compile(
    r"\b(?:ingles|english)\s*[:\-]?\s*(?:nivel\s+)?(?:minimo\s+)?(?:de\s+)?[abc][12]\b"
)


def recover_english_minimum(requirements, facts, listing):
    """Verify an unambiguous mandatory CEFR mismatch even if the model omitted it."""
    if not listing or not facts or any(i.get("correction") == "verified_english" for i in requirements):
        return
    proof = resolve_conflict({"requirement": "Inglés"}, facts, listing)
    if not proof:
        return
    condition = _fold(proof["requirement"])
    quote = _fold(proof["evidence"])
    if (not _ENGLISH_LEVEL.search(condition) or not _REQUIRED.search(condition)
            or not re.search(r"\b(?:ingles|english)\s*[:\-]?\s*(?:nivel\s+|es\s+|intermedio\s+|basico\s+)?[abc][12]\b", quote)
            or re.search(r"\b(?:no|sin|antes|anteriormente|objetivo|requisito|exigia|deseado)\b", quote)):
        return
    item = next((r for r in requirements if _LANGUAGE.search(_fold(r["requirement"]))
                 and _LEVEL.findall(_fold(r["requirement"])) in ([], _LEVEL.findall(condition))), None)
    if item is None:
        item = {}
        requirements.append(item)
    else:
        item["original_status"] = item["status"]
    item.update(proof, status="contradicho")
