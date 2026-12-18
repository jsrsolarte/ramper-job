"""Small, versioned job facts sent to matching and organization models."""

import hashlib
import json
import re

from bs4 import BeautifulSoup


EXTRACTOR_VERSION = 8
FIELD_LIMITS = {
    "title": 400, "company": 300, "location": 500, "description": 6000,
    "salary": 200, "contract_type": 200, "requirements": 2500,
    "responsibilities": 2500, "education": 500, "experience": 500, "modality": 100,
}


def _clean(value, limit=6000):
    if isinstance(value, (list, tuple)):
        value = "\n".join(str(item) for item in value if item not in (None, ""))
    if not isinstance(value, str):
        return ""
    cleaned = " ".join(value.split()).strip()
    return cleaned[:limit]


_TASK = re.compile(
    r"\b(?:administrar|analizar|apoyar|atender|auditar|asesorar|coordinar|controlar|desarrollar|"
    r"despachar|diseñar|dirigir|ejecutar|elaborar|entregar|gestionar|implementar|liderar|mantener|"
    r"empacar|recibir|alistar|cargar|descargar|almacenar|organizar|preparar|distribuir|repartir|"
    r"aprobar|definir|asignar|operar|planificar|programar|realizar|registrar|supervisar|transportar|validar|vender|verificar)"
    r"(?=\s+(?:\w+\s+){0,2}\w{4,}\b)", re.I,
)
_REQUIREMENT = re.compile(
    r"\b(?:\d+|un|dos|tres|cuatro|cinco)\s+(?:años?|mes(?:es)?)\s+de experiencia\b(?! en el mercado)|"
    r"\b(?:se requiere|se exige|indispensable|obligatorio|experiencia en|profesional en|t[eé]cnico en)\s+(?!el mercado\b)\w+", re.I,
)
_SECTION = re.compile(r"\b(?:funciones|responsabilidades|requisitos|experiencia requerida)\s*:", re.I)


_NOT_DUTY = re.compile(
    r"\b(?:experiencia|conocimientos?|capacidad|habilidad|formaci[oó]n|haber|historial|"
    r"no|nunca|sin (?:necesidad de|tener que)|deseable|preferiblemente|se valora|aprende a)\b", re.I,
)
_ASSIGNMENT = re.compile(r"\b(?:funciones|responsabilidades|tareas|deberá|se encargará de)\s*:?\s*", re.I)
_OTHER_TASK = re.compile(
    r"\b(?:vender|entregar|registrar|monitorear|vigilar|impartir|dictar|enseñar|asesorar|empacar|manejar|recoger|"
    r"clasificar|inspeccionar|contabilizar|tramitar|procesar|revisar)\s+\w+", re.I,
)


_COMPANY = re.compile(
    r"\b(?:somos (?:una? )?(?:empresa|compañía|organización)|"
    r"(?:es una empresa que |nos dedicamos a )?(?:presta(?:mos)?|ofrece(?:mos)?) servicios de "
    r"(?:selección|contratación|reclutamiento|gestión humana|personal temporal)|"
    r"estamos comprometidos con (?:la calidad|el bienestar)|nuestra (?:misión|visión) es)\b", re.I,
)
_JOB_START = re.compile(
    r"\b(?:deberá|se encargará de|se requieren?|buscamos|experiencia mínima)\b|"
    r"\b(?:funciones|responsabilidades|tareas|requisitos|perfil del cargo|misión del cargo)\s*:", re.I,
)


_PORTAL = re.compile(
    r"\b(?:gracias por ayudarnos a mejorar computrabajo|aptitudes asociadas a esta oferta|"
    r"hay \d+ aptitudes que faltan en tu perfil|media salarial\s*/mes|"
    r"evaluaciones de empleados|opiniones de empleados|otras ofertas de empleo|"
    r"términos que coinciden entre tu perfil y la oferta de trabajo)\b", re.I,
)


def _without_portal(text):
    # Resume at a real section, including headings on the same line.
    kept = []
    while marker := _PORTAL.search(text):
        kept.append(text[:marker.start()])
        section = _JOB_START.search(text, marker.end())
        if not section:
            return " ".join(kept).strip()
        text = text[section.start():]
    return " ".join([*kept, text]).strip()


def _without_company(text):
    """Keep literal job sections, including headings embedded in the introduction."""
    if not _COMPANY.search(text):
        return text
    kept = []
    for sentence in re.split(r"(?<=[.;!?])\s+|\n+", text):
        intro = _COMPANY.search(sentence)
        if not intro:
            kept.append(sentence)
            continue
        prefix = sentence[:intro.start()].strip()
        if _TASK.search(prefix) or _REQUIREMENT.search(prefix):
            kept.append(prefix)
        job = _JOB_START.search(sentence, intro.end())
        if job:
            kept.append(sentence[job.start():])
    return " ".join(kept).strip()


_NOMINAL = re.compile(
    r"\b(?:coordinación|gestión|supervisión|control|seguimiento|planificación|asignación|"
    r"aprobación|análisis|manejo|desarrollo|preparación|recepción|despacho|distribución)"
    r"\s+(?:de|del|a)\s+\w+", re.I,
)


def _nominal_duties(text, field):
    # Nominal phrases only count in an explicitly assigned section.
    for clause in re.split(r"[.;!?\n]", text):
        assignment = _ASSIGNMENT.search(clause)
        if not assignment and field != "responsibilities":
            continue
        if _NOT_DUTY.search(clause):
            continue
        body = clause[assignment.end():] if assignment else clause
        if len(set(x.group().casefold() for x in _NOMINAL.finditer(body))) >= 2:
            yield body.strip()


def duty_clauses(facts, field):
    """Retain literal task clauses. Never infer an assignment from a credential."""
    yield from _nominal_duties(facts.get(field) or "", field)
    for clause in re.split(r"[.;!?\n•]", facts.get(field) or ""):
        if re.search(r"\b(?:no|nunca)\s+(?:deberá|se encargará)", clause, re.I):
            continue
        clause = _ASSIGNMENT.split(clause)[-1].strip()
        if not clause or _NOT_DUTY.search(clause):
            continue
        if _TASK.search(clause) or _OTHER_TASK.search(clause):
            yield clause


def duty_sources(facts):
    return [key for key in ("responsibilities", "description", "requirements")
            if any(duty_clauses(facts, key))]


def labor_description(text):
    return _labor_description(_clean(_without_company(_without_portal(text))))


def _labor_description(text):
    if len(text) < 80 or len(set(text.lower().split())) < 10:
        return False
    tasks = {match.group().casefold() for match in _TASK.finditer(text)}
    return bool(any(_nominal_duties(text, "description")) or _REQUIREMENT.search(text) or len(tasks) >= 2 or (tasks and _SECTION.search(text)))


def build_vacancy_facts(vacancy):
    """Return an allowlisted payload with per-field provenance and quality."""
    raw = vacancy.raw_data if isinstance(vacancy.raw_data, dict) else {}
    details = raw.get("details") if isinstance(raw.get("details"), dict) else {}
    detail_confirmed = (raw.get("details_fetch") or {}).get("status") == "confirmed"
    candidates = {
        "title": (vacancy.title, "vacancy.title"),
        "company": (vacancy.company, "vacancy.company"),
        "location": (vacancy.location, "vacancy.location"),
        "description": (vacancy.description, "vacancy.description"),
        "salary": (vacancy.salary, "vacancy.salary"),
        "contract_type": (vacancy.contract_type, "vacancy.contract_type"),
    }
    # Prefer source detail fields where the corresponding section was parsed.
    aliases = {
        "description": ("description",),
        "requirements": ("requirements", "education_requirements"),
        "responsibilities": ("responsibilities", "functions", "duties"),
        "education": ("education", "education_level"),
        "experience": ("experience", "experience_required"),
        "salary": ("salary",),
        "contract_type": ("contract_type",),
        "modality": ("modality",),
        "location": ("location", "city", "address"),
    }
    fields = {}
    # Remove a long introduction before applying the model-facing field limits.
    labor_fields = ("description", "responsibilities", "requirements")

    def field_text(key, value):
        if key not in labor_fields:
            return _clean(value, FIELD_LIMITS[key])
        if isinstance(value, (list, tuple)):
            value = "\n".join(str(part) for part in value if part)
        if not isinstance(value, str):
            return ""
        return "\n".join(" ".join(line.split()) for line in value[:50000].splitlines()).strip()

    for field, (value, source) in candidates.items():
        fields[field] = {
            "value": field_text(field, value), "source": source,
            "quality": "summary" if value else "missing",
        }
    for field, keys in aliases.items():
        detail_value = next((details.get(key) for key in keys if details.get(key) not in (None, "", [])), None)
        if detail_value is not None:
            fields[field] = {
                "value": field_text(field, detail_value),
                "source": f"{vacancy.source}.details.{next(key for key in keys if details.get(key) not in (None, '', []))}",
                "quality": "confirmed_detail" if detail_confirmed else "unconfirmed_detail",
            }
        elif field not in fields:
            fields[field] = {"value": "", "source": "unknown", "quality": "missing"}
    description = fields["description"]
    for field, key in (("description", "description"), ("responsibilities", "responsibilities"),
                       ("requirements", "qualifications")):
        if details.get(field) and details.get(field + "_source") == "JobPosting." + key:
            fields[field]["source"] = f"{vacancy.source}.JobPosting.{key}"
    if "<" in description["value"]:
        description["value"] = field_text("description", BeautifulSoup(description["value"], "html.parser").get_text("\n", strip=True))
    filtered = []
    portal = []
    for key in labor_fields:
        original = fields[key]["value"]
        labor = _without_portal(original)
        if vacancy.source == "computrabajo_co" and key == "requirements":
            labor = re.split(r"\bPalabras clave\s*:", labor, maxsplit=1, flags=re.I)[0].strip()
        if labor != original:
            portal.append(key)
        cleaned = _without_company(labor)
        if labor != cleaned:
            filtered.append(key)
        fields[key]["value"] = _clean(cleaned, FIELD_LIMITS[key])
    facts = {key: item["value"] for key, item in fields.items() if item["value"]}
    # Preserve eligibility semantics when location and work mode conflict.
    listing_facts = raw.get("listing_facts") if isinstance(raw.get("listing_facts"), dict) else {}
    if listing_facts.get("modality_conflict"):
        fields["modality"]["quality"] = "conflict"
    duties = facts.get("responsibilities", "")
    requirements = facts.get("requirements", "")
    structured = len(duties) + len(requirements) >= 80
    use_description = not structured and _labor_description(facts.get("description", ""))
    recovered = False
    if not structured and not use_description:
        # Only use a summary belonging to this listing. Never supplement a
        # usable detail or import requirements from a neighbouring card.
        for source, value in (("listing_description", raw.get("listing_description")),
                              ("vacancy.description", vacancy.description)):
            summary = field_text("description", value)
            if "<" in summary:
                summary = BeautifulSoup(summary, "html.parser").get_text(" ", strip=True)
            summary = _clean(_without_company(_without_portal(summary)), FIELD_LIMITS["description"])
            if (summary != description["value"] and _labor_description(summary)
                    and any(duty_clauses({"description": summary}, "description"))):
                description.update(value=summary, source=source, quality="summary")
                facts["description"] = summary
                use_description = recovered = True
                break
    enough_job_content = structured or use_description
    conflicts = [key for key in ("listing_salary", "listing_location", "listing_company") if details.get(key)]
    truncated_fields = [
        key for key in fields
        if any(len(str(details.get(detail_key, "") or "")) > FIELD_LIMITS[key] for detail_key in aliases.get(key, ()))
        or (key in candidates and len(str(candidates[key][0] or "")) > FIELD_LIMITS[key])
    ]
    quality = {
        "extractor_version": EXTRACTOR_VERSION,
        "detail_status": "confirmed" if detail_confirmed and not recovered else "summary_only",
        "essential_content_sufficient": enough_job_content,
        "duty_sources": duty_sources(facts),
        "company_text_removed": filtered,
        "portal_text_removed": portal,
        "essential_content_source": ("sections" if structured else description["source"] if use_description else None),
        "truncated_fields": truncated_fields,
        "conflicts": conflicts,
        "fields": {
            key: {"source": item["source"], "quality": item["quality"], "truncated": key in truncated_fields}
            for key, item in fields.items()
        },
    }
    quality["content_hash"] = hashlib.sha256(
        json.dumps({"facts": facts, "extractor_version": EXTRACTOR_VERSION}, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {"source": vacancy.source, "facts": facts, "quality": quality}
