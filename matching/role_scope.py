"""Use occupational signals to disambiguate alternative goals, not to score skills."""
import re
import unicodedata

from jobs.quality import duty_clauses

LEADERSHIP = re.compile(
    r"\b(?:director(?:a)?|direcci[oó]n|geren(?:te|cia)|jef(?:e|a|atura)|coordin(?:ador(?:a)?|aci[oó]n)|"
    r"l[ií]der(?:azgo)?|supervis(?:or(?:a)?|i[oó]n)|manager|head|lead)\b", re.I,
)

# A shared sector alone does not turn a teaching position into an operational one.
_DOMAINS = {
    "teaching": r"docen\w*|profesor\w*|ensenanza|dictar clases|impartir clases",
    "logistics": r"logistic\w*|distribucion|transport\w*|mensajer\w*|almacen\w*|bodega|"
                 r"repart\w*|despach\w*|abastecimiento|inventarios?|montacarg\w*|operaciones",
    "sales": r"ventas?|comercial\w*|tienda|vendedor\w*|retail",
    "software": r"software|desarrollador\w*|programador\w*|fullstack|backend|frontend",
}
_DOMAINS = {name: re.compile(r"\b(?:" + rule + r")\b") for name, rule in _DOMAINS.items()}
_INDIVIDUAL_TITLE = re.compile(
    r"\b(?:auxiliar|mensajer[oa]|repartidor[ae]?|asesor[ae]?|vendedor[ae]?|aprendiz|"
    r"operari[oa]|montacarguista|almacenista|ayudante|impulsador[ae]?)\b", re.I,
)
_EXECUTION = re.compile(
    r"\b(?:(?:entregar?|repartir|distribuir|transportar|cargar|descargar|despachar) "
    r"(?:(?:los|las) )?(?:pedidos|paquetes|mercancías?|mercancias?|encomiendas|productos|cajas)|"
    r"registrar (?:guías|guias|pedidos|inventarios|compras|entregas)|empacar|operar montacargas|"
    r"vender|preparar pedidos|realizar entregas)\b", re.I,
)


def _domains(text):
    text = unicodedata.normalize("NFKD", text.casefold()).encode("ascii", "ignore").decode()
    if _DOMAINS["teaching"].search(text):
        return {"teaching"}
    return {key for key, pattern in _DOMAINS.items() if pattern.search(text)}


def relevant_goals(phrases, vacancy):
    """Narrow only when we have a positive match. Keep unfamiliar alternatives."""
    title = (vacancy.get("title") or "").strip()
    exact = [p for p in phrases if title and p.strip().casefold() == title.casefold()]
    if exact:
        return exact
    domains = _domains(title) or _domains(vacancy.get("responsibilities") or vacancy.get("description") or "")
    if not domains and (vacancy.get("quality") or {}).get("duty_sources"):
        domains = _domains(" ".join(duty_clauses(vacancy, "requirements")))
    tagged = [(p, _domains(p)) for p in phrases]
    if not any(tags & domains for _, tags in tagged):
        return phrases
    return sorted((p for p, tags in tagged if not tags or tags & domains), key=str.casefold)


def individual_work(vacancy, *, include_requirements=False, uncertain_scope=False):
    title = vacancy.get("title") or ""
    monitor = include_requirements and re.search(r"\bmonitor(?:a)?\b", title, re.I)
    if (not monitor and not _INDIVIDUAL_TITLE.search(title)) or LEADERSHIP.search(title):
        return False
    if uncertain_scope:
        return True
    if include_requirements:
        return any(_EXECUTION.search(clause) or re.search(
            r"\b(?:monitorear (?:rutas|cámaras)|recoger paquetes|atender clientes)\b", clause, re.I
        ) for field in ("responsibilities", "description", "requirements")
            for clause in duty_clauses(vacancy, field))
    return any(_EXECUTION.search(vacancy.get(key) or "") for key in ("responsibilities", "description"))
