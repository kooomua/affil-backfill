
from __future__ import annotations

def resolve_affiliation(work_level: str | None, crossref_raw: str | None,
                        author_profile: str | None, neighbor_year: str | None,
                        orcid_emp: str | None) -> tuple[str | None, str]:
    """
    Return first non-empty affiliation with provenance tag.
    Order: work -> crossref -> author_profile -> neighbor_year -> orcid_emp
    """
    for val, prov in [
        (work_level, "work"),
        (crossref_raw, "crossref"),
        (author_profile, "author_profile"),
        (neighbor_year, "neighbor_year"),
        (orcid_emp, "orcid"),
    ]:
        if val and str(val).strip():
            return val, prov
    return None, "none"
