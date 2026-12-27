"""Immutable inputs for administrative review. Never used to calculate scores."""
import json
import re
from hashlib import sha256
from unicodedata import normalize


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def normalized(value):
    return " ".join(normalize("NFKC", str(value)).casefold().split())


# Deliberately narrow. These are review hints, not evidence of a wrong decision.
SKILLS = re.compile(
    r"\b(?:angular|scrum|jira|gitlab|azure|gcp|aws|sql|python|java|sap|wms|tms|"
    r"erp|crm|power bi|excel|inglés b2|spring boot|oracle)\b"
)


def contradictions(gaps, evidence):
    facts = set()
    for fact in evidence:
        if isinstance(fact, dict):
            statement = normalized(fact.get("statement") or fact.get("source_excerpt", ""))
            if not re.search(r"\b(sin|no|carece)\b", statement):
                facts.update(SKILLS.findall(statement))
    flagged = set()
    for gap in gaps:
        for clause in re.split(r"[.;]|\b(?:pero|aunque)\b", normalized(gap)):
            if re.search(r"\b(falta[n]?|ausencia|carece|no (?:se )?(?:evidencia|acredita|cuenta|demuestra)|sin evidencia)\b", clause):
                flagged.update(facts.intersection(SKILLS.findall(clause)))
    return sorted(flagged)


def capture(vacancy, evidence, gaps):
    if not vacancy or evidence is None:
        return {}
    payload = {
        "version": 1,
        "vacancy": json.loads(json.dumps(vacancy, default=str)),
        "evidence_sha256": digest(evidence),
        "signals": contradictions(gaps, evidence),
    }
    return {**payload, "sha256": digest(payload)}


def verified(snapshot):
    return bool(isinstance(snapshot, dict) and snapshot.get("version") == 1
                and isinstance(snapshot.get("vacancy"), dict)
                and snapshot.get("sha256") == digest({k: v for k, v in snapshot.items() if k != "sha256"}))


def equivalent_key(row, limit):
    snapshot = row.scoring_snapshot
    if limit is None or not verified(snapshot):
        return None
    vacancy = snapshot["vacancy"]
    if not vacancy.get("title") or not any(
        normalized(vacancy.get(field) or "") for field in ("description", "responsibilities", "requirements")
    ):
        return None
    # Compare substantive fields only. URLs and extraction metadata vary by posting.
    fields = {k: normalized(v) if isinstance(v, str) else v for k, v in vacancy.items()
              if k not in {"quality", "original_url", "external_id", "url"}}
    return (row.profile_revision_id, row.matching_config_id, limit,
            snapshot["evidence_sha256"], digest(fields))
