from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from jobs.connectors.elempleo import validate_elempleo_vacancy_url


def vacancy_application_url(vacancy):
    """Return the external URL to show for a vacancy without changing its identity."""
    original_url = str(getattr(vacancy, "original_url", "") or "")
    if getattr(vacancy, "source", "") != "elempleo_co" or not original_url:
        return original_url

    try:
        validate_elempleo_vacancy_url(original_url)
        parts = urlsplit(original_url)
    except (TypeError, ValueError):
        return original_url

    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key.casefold() != "origen"
    ]
    query.append(("origen", "ramper"))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))
