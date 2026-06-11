"""
Custom Named Entity Recognition helpers for Indonesian invoice documents.
Extends spaCy's built-in NER with domain-specific rules for PT/CV company names,
NPWP tax IDs, and Indonesian address patterns.
"""

import re
from typing import List, Optional


# Indonesian company type prefixes (formal + informal/retail)
_COMPANY_PREFIXES = re.compile(
    r"\b(PT\.?|CV\.?|UD\.?|PD\.?|Tbk\.?|Persero|Koperasi"
    r"|Warkop|Warung|Toko|Restoran?|Cafe|Kafe|Depot|Apotek|Klinik|Bengkel)\s+([A-Z][^\n,]{2,50})",
    re.IGNORECASE,
)

# NPWP pattern: 15-digit format XX.XXX.XXX.X-XXX.XXX
_NPWP_PATTERN = re.compile(
    r"\b(\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3})\b"
)

# Indonesian address keywords
_ADDRESS_KEYWORDS = re.compile(
    r"(Jl\.?|Jalan|Gang|Gg\.?|Komplek|Kp\.?|Blok)\s+[^\n]{5,80}",
    re.IGNORECASE,
)


def extract_company_names(text: str) -> List[str]:
    """Extract all Indonesian company names (PT, CV, UD, etc.) from text."""
    matches = _COMPANY_PREFIXES.findall(text)
    return [f"{prefix} {name}".strip() for prefix, name in matches]


def extract_npwp(text: str) -> Optional[str]:
    """Extract the first NPWP tax ID found in text."""
    match = _NPWP_PATTERN.search(text)
    return match.group(1) if match else None


def extract_addresses(text: str) -> List[str]:
    """Extract potential street addresses from text."""
    return [m.group(0).strip() for m in _ADDRESS_KEYWORDS.finditer(text)]


def extract_entities_from_spacy(doc) -> dict:
    """
    Given a spaCy Doc, return a structured dict of recognized entities.
    Useful as a fallback when regex patterns don't match.
    """
    orgs = [ent.text for ent in doc.ents if ent.label_ == "ORG"]
    dates = [ent.text for ent in doc.ents if ent.label_ == "DATE"]
    money = [ent.text for ent in doc.ents if ent.label_ == "MONEY"]
    locs  = [ent.text for ent in doc.ents if ent.label_ in ("GPE", "LOC")]

    return {
        "organizations": orgs,
        "dates": dates,
        "money_amounts": money,
        "locations": locs,
    }
