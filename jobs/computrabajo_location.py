"""Geographic evidence for Colombian Computrabajo postings, never search parameters."""
import re
from dataclasses import replace
from urllib.parse import urlsplit

from django.utils.text import slugify

from profiles.locations import BOGOTA_AREA, MEDELLIN_AREA

CITIES = {slugify(place): place for place in (
    *MEDELLIN_AREA, *BOGOTA_AREA, "Rionegro", "Cali", "Barranquilla", "Bucaramanga",
    "Manizales", "Pereira", "Cartagena de Indias", "Yumbo", "Villavicencio", "Ibagué",
    "Cúcuta", "Siberia", "Santa Marta", "Pasto", "Montería", "Valledupar", "Neiva",
    "Armenia", "Marinilla", "Guarne", "La Ceja", "Popayán", "Tunja", "Palmira",
)}
CITIES.update({"bogota-dc": "Bogotá", "bogota-d-c": "Bogotá"})
AMBIGUOUS = {"barbosa", "caldas", "rionegro"}
COMPANY = re.compile(
    r"\d|\b(?:empresa|sector|s\.?\s*a\.?\s*s?|ltda|agencia|temporal(?:es)?|grupo|group|"
    r"compañía|empleo|servicios|selección|talento|corporación|importante)\b", re.I
)


def url_place(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc.lower() not in
            {"co.computrabajo.com", "www.computrabajo.com.co"}):
        return None
    match = re.fullmatch(r"/ofertas-de-trabajo/oferta-de-trabajo-[^/]+-en-([a-z0-9-]+)-[0-9a-f]{32}/?", parsed.path, re.I)
    return CITIES.get(match[1].lower()) if match else None


def clean_place(value, company=None, *, explicit=False):
    if not isinstance(value, str):
        return None
    value = " ".join(value.split()).strip(" ,")
    if not value or len(value) > 120 or COMPANY.search(value) or slugify(value) == slugify(company or ""):
        return None
    if not re.fullmatch(r"[^\W\d_][\w .,'’·-]*", value):
        return None
    if slugify(value) in {"confidencial", "reservado", "colombia", "no-informada", "sin-especificar",
                          "presencial", "hibrido", "remoto", "a-convenir", "nacional"}:
        return None
    key = city_key(value)
    # A department after a comma must not make an employer look like a city.
    if key not in CITIES and not explicit:
        return None
    return value


def city_key(value):
    key = slugify(re.split(r"[,·]| - ", value)[0])
    return slugify(CITIES.get(key, key))


CITY = r"(?<![a-z0-9])(" + "|".join(sorted(CITIES, key=len, reverse=True)) + r")(?![a-z0-9])"
TITLE_PLACE = re.compile(CITY)
WORK_PLACE = re.compile(
    r"(?:lugar-de-(?:trabajo|labor|prestacion-del-servicio)|ubicacion|sede|"
    r"trabajar-en|laborar-en|puesto-en|vacante-en|residir-en|ciudad)"
    r"-(?:en-)?(?:la-ciudad-de-)?" + CITY
)


def text_places(title, description):
    for name, pattern, text in (("title", TITLE_PLACE, title), ("description", WORK_PLACE, description)):
        if not isinstance(text, str):
            continue
        for match in pattern.finditer(slugify(re.sub(r"[^\w]+|_", " ", text or ""))):
            yield name, CITIES[match[1]]


def resolve(url, company, *, card=None, details=None, rejected=False, title=None, description=None):
    details = details or {}
    entries = {}
    for source, candidate in (("structured", details.get("structured_city")),
                              ("detail", details.get("location")), ("card", card), ("url", url_place(url))):
        place = clean_place(candidate, company, explicit=source == "structured")
        if place:
            entries[source] = place
        elif candidate:
            rejected = True
    keys = {city_key(v) for v in entries.values()}
    state = "resolved"
    regions = {slugify(parts[1]) for value in entries.values()
               if len(parts := re.split(r"[,·]| - ", value, maxsplit=1)) > 1 and parts[1].strip()}
    if len(keys) > 1 or details.get("multiple_cities") or (keys & AMBIGUOUS and len(regions) > 1):
        state = "conflict"
    elif not entries:
        state = "missing"
    elif keys & AMBIGUOUS and not any("antioquia" in slugify(v) for v in entries.values()):
        state = "ambiguous"
    # Text can veto a location but cannot establish it on its own.
    signals = (text_places(title, description), text_places(details.get("title"), details.get("description")))
    for name, place in (signal for group in signals for signal in group):
        entries[f"{name}_{slugify(place)}"] = place
        if keys and city_key(place) not in keys:
            state = "conflict"
    selected = next(iter(entries), None) if state == "resolved" else None
    return entries.get(selected), dict(state=state, source=selected, evidence=entries, rejected=bool(rejected))


def reconcile(listing, *, card=None, rejected=False):
    data = dict(listing.raw_data or {})
    previous = data.get("geography") or {}
    if card is None:
        card = previous.get("evidence", {}).get("card") if previous else listing.location
    location, geo = resolve(listing.original_url, listing.company, card=card, details=data.get("details"),
                            title=listing.title, description=listing.description,
                            rejected=rejected or previous.get("rejected"))
    if data.get("card_conflict"):
        location = None
        geo.update(state="conflict", source=None)
    data["geography"] = geo
    return replace(listing, location=location, raw_data=data)
