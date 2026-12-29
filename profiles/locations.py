import unicodedata


MEDELLIN_AREA = (
    "Medellín",
    "Bello",
    "Envigado",
    "Itagüí",
    "Sabaneta",
    "La Estrella",
    "Caldas",
    "Copacabana",
    "Girardota",
    "Barbosa",
)

BOGOTA_AREA = (
    "Bogotá",
    "Soacha",
    "Chía",
    "Cajicá",
    "Cota",
    "Funza",
    "Madrid",
    "Mosquera",
    "La Calera",
    "Tenjo",
    "Facatativá",
    "Zipaquirá",
)


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    unaccented = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join("".join(char if char.isalnum() else " " for char in unaccented).split())


def _modality_kind(value: str) -> str:
    normalized = _normalize(value)
    if any(phrase in normalized for phrase in (
        "no remoto", "no es remoto", "sin trabajo remoto", "no teletrabajo", "no es teletrabajo",
    )):
        return "nonremote"
    words = set(normalized.split())
    if words.intersection({"remoto", "remota", "teletrabajo", "remote", "remotely"}):
        return "remote"
    if words.intersection({"hibrido", "hibrida", "hybrid"}):
        return "hybrid"
    if words.intersection({"presencial", "onsite"}) or {"on", "site"}.issubset(words):
        return "onsite"
    return "unknown"


_AREA_ALIASES = {
    _normalize(alias): MEDELLIN_AREA
    for alias in ("Medellín", "Medellín, Antioquia", "Valle de Aburrá")
}
_AREA_ALIASES.update({
    _normalize(alias): BOGOTA_AREA
    for alias in ("Bogotá", "Bogotá D.C.", "Bogotá alrededores", "Bogota y alrededores")
})


def expand_locations(locations: list[str] | None) -> list[str]:
    """Expand selected Colombian city groups while preserving user order."""
    expanded = []
    seen = set()
    for location in locations or []:
        if not isinstance(location, str) or not location.strip():
            continue
        options = _AREA_ALIASES.get(_normalize(location), (" ".join(location.split()),))
        for option in options:
            key = _normalize(option)
            if key not in seen:
                expanded.append(option)
                seen.add(key)
    return expanded


def vacancy_location_is_eligible(vacancy, profile_revision) -> bool:
    """Return whether a vacancy may be considered for one profile revision."""
    return vacancy_location_eligibility(vacancy, profile_revision) in {"compatible", "unconfirmed"}


def vacancy_location_eligibility(vacancy, profile_revision) -> str:
    """Classify location fit without treating a remote listing city as a restriction."""
    details = (vacancy.raw_data or {}).get("details") or {}
    listing_facts = (vacancy.raw_data or {}).get("listing_facts") or {}
    if listing_facts.get("modality_conflict"):
        return "unconfirmed" if profile_revision.remote_ok else "incompatible"
    modality = details.get("modality") or listing_facts.get("modality") or ""
    remote = _modality_kind(str(modality)) == "remote"
    if remote:
        if not profile_revision.remote_ok:
            return "incompatible"
        coverage = details.get("remote_coverage") or details.get("work_locations")
        if not coverage:
            return "unconfirmed"
        if isinstance(coverage, str):
            coverage = [coverage]
        if isinstance(coverage, dict):
            coverage = [coverage.get("name") or coverage.get("addressCountry") or ""]
        if isinstance(coverage, list):
            coverage = [
                value.get("name") or value.get("addressCountry") or "" if isinstance(value, dict) else value
                for value in coverage
            ]
        if not isinstance(coverage, (list, tuple)):
            return "unconfirmed"
        normalized_coverage = [_normalize(str(value)) for value in coverage if value]
        preferences = [_normalize(value) for value in expand_locations(profile_revision.locations)]
        if not normalized_coverage or not preferences:
            return "unconfirmed"
        if any(
            marker in value
            for value in normalized_coverage
            for marker in ("nacional", "colombia", "cualquier lugar", "latin america", "latam", "south america")
        ):
            return "compatible"
        expanded_coverage = list(normalized_coverage)
        for value in normalized_coverage:
            if "antioquia" in value:
                expanded_coverage.extend(_normalize(city) for city in MEDELLIN_AREA)
            if "cundinamarca" in value:
                expanded_coverage.extend(_normalize(city) for city in BOGOTA_AREA)
        normalized_coverage = expanded_coverage
        if any(
            coverage_value == preference or preference in coverage_value or coverage_value in preference
            for coverage_value in normalized_coverage for preference in preferences
        ):
            return "compatible"
        return "incompatible"

    preferences = expand_locations(profile_revision.locations)
    if not preferences:
        # Existing profiles remain operational until their next explicit save.
        return "compatible"
    geography = (vacancy.raw_data or {}).get("geography") or {}
    if geography and geography.get("state") != "resolved":
        return "pending_verification"
    actual_locations = [vacancy.location] if geography else details.get("locations") or []
    if isinstance(actual_locations, str):
        actual_locations = [actual_locations]
    if not actual_locations:
        actual_locations = [details.get("city") or vacancy.location]
    normalized_locations = [
        _normalize(str(location))
        for location in actual_locations
        if location
    ]
    if not normalized_locations:
        return "incompatible"

    matches = any(
        actual_location == normalized_preference
        or (actual_location.startswith(normalized_preference + " ") if geography
            else normalized_preference in actual_location)
        for actual_location in normalized_locations
        for normalized_preference in (_normalize(preferred) for preferred in preferences)
    )
    return "compatible" if matches else "incompatible"
