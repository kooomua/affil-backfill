from __future__ import annotations

from typing import Iterable

import pandas as pd
import requests
from tenacity import RetryError

from .clients import APIClient
from .fallback import resolve_affiliation
from .io import COLUMNS, empty_df

MAX_OPENALEX_RECORDS = 500


def run(source_id: str, year: int, client: APIClient | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the affiliation backfill for a single source/year."""

    api_client = client or APIClient()
    works = list(_iter_openalex_works(api_client, source_id, int(year)))

    resolved_rows: list[dict] = []
    gap_rows: list[dict] = []
    crossref_cache: dict[str, dict] = {}

    for work in works:
        work_meta = _parse_work_metadata(work)
        doi = work_meta.get("doi")
        crossref_message = None
        if doi:
            if doi not in crossref_cache:
                crossref_cache[doi] = _fetch_crossref_message(api_client, doi)
            crossref_message = crossref_cache[doi]

        for authorship in work.get("authorships", []) or []:
            author_meta = _parse_authorship(authorship)
            if not author_meta.get("author_name"):
                continue

            work_level_affil = author_meta.get("work_level_affiliation")
            crossref_affil = _find_crossref_affiliation(crossref_message, author_meta)

            resolved_affil, provenance = resolve_affiliation(
                work_level_affil,
                crossref_affil,
                None,
                None,
                author_meta.get("orcid_affiliation"),
            )

            if resolved_affil:
                resolved_rows.append(
                    _build_resolved_row(
                        work_meta,
                        author_meta,
                        resolved_affil,
                        provenance,
                    )
                )
            else:
                gap_rows.append(
                    {
                        "work_id": work_meta.get("work_id"),
                        "doi": work_meta.get("doi"),
                        "title": work_meta.get("title"),
                        "pub_year": work_meta.get("pub_year"),
                        "author_name": author_meta.get("author_name"),
                        "author_id": author_meta.get("author_id"),
                        "reason": "no_affiliation_found",
                    }
                )

    out_df = pd.DataFrame(resolved_rows, columns=COLUMNS) if resolved_rows else empty_df()
    gaps_df = pd.DataFrame(gap_rows) if gap_rows else pd.DataFrame(
        columns=["work_id", "doi", "title", "pub_year", "author_name", "author_id", "reason"]
    )

    return out_df, gaps_df


def _iter_openalex_works(
    client: APIClient,
    source_id: str,
    year: int,
    per_page: int = 50,
    max_records: int = MAX_OPENALEX_RECORDS,
) -> Iterable[dict]:
    """Yield OpenAlex works for the given source id and year using cursor pagination."""

    cursor = "*"
    url = f"{client.openalex_base}/works"
    filters = f"from_publication_year:{year},to_publication_year:{year}"

    yielded = 0
    while True:
        params = {
            "search": source_id,
            "filter": filters,
            "per-page": per_page,
            "cursor": cursor,
        }
        try:
            payload = client.get(url, params=params)
        except (requests.RequestException, RetryError):
            return
        results = payload.get("results", [])
        for work in results:
            yield work
            yielded += 1
            if yielded >= max_records:
                return

        cursor = payload.get("meta", {}).get("next_cursor")
        if not cursor or not results:
            break


def _parse_work_metadata(work: dict) -> dict:
    work_id = _strip_openalex_id(work.get("id"))
    doi = work.get("doi")
    title = work.get("display_name")
    pub_year = work.get("publication_year")
    return {
        "work_id": work_id,
        "doi": doi,
        "title": title,
        "pub_year": pub_year,
    }


def _parse_authorship(authorship: dict) -> dict:
    author = authorship.get("author") or {}
    institutions = authorship.get("institutions") or []
    raw_affils = authorship.get("raw_affiliation_strings") or []

    inst_name = institutions[0].get("display_name") if institutions else None
    inst_ror = institutions[0].get("ror") if institutions else ""
    raw_affiliation = raw_affils[0] if raw_affils else inst_name

    return {
        "author_name": author.get("display_name"),
        "author_id": _strip_openalex_id(author.get("id")),
        "inst_name": inst_name,
        "inst_ror": inst_ror or "",
        "work_level_affiliation": raw_affiliation,
        "orcid": author.get("orcid"),
        "orcid_affiliation": None,
    }


def _strip_openalex_id(identifier: str | None) -> str | None:
    if not identifier:
        return None
    return identifier.rsplit("/", 1)[-1]


def _fetch_crossref_message(client: APIClient, doi: str) -> dict:
    """Fetch the Crossref record for a DOI, returning the message payload."""

    from urllib.parse import quote

    try:
        data = client.get(f"{client.crossref_base}/works/{quote(doi, safe='/')}")
    except (requests.HTTPError, requests.RequestException, RetryError):
        return {}
    return data.get("message", {}) if isinstance(data, dict) else {}


def _find_crossref_affiliation(crossref_message: dict | None, author_meta: dict) -> str | None:
    if not crossref_message:
        return None

    target_orcid = author_meta.get("orcid")
    target_name = author_meta.get("author_name")

    for author in crossref_message.get("author", []) or []:
        if target_orcid and author.get("ORCID") == target_orcid:
            aff = _pick_author_affiliation(author)
            if aff:
                return aff

    if target_name:
        target_norm = target_name.casefold()
        for author in crossref_message.get("author", []) or []:
            full_name = " ".join(filter(None, [author.get("given"), author.get("family")])).strip()
            if full_name and full_name.casefold() == target_norm:
                aff = _pick_author_affiliation(author)
                if aff:
                    return aff
    return None


def _pick_author_affiliation(author: dict) -> str | None:
    affiliations = author.get("affiliation") or []
    for aff in affiliations:
        name = aff.get("name") if isinstance(aff, dict) else None
        if name:
            return name
    return None


def _build_resolved_row(
    work_meta: dict,
    author_meta: dict,
    resolved_affil: str,
    provenance: str,
) -> dict:
    confidence = _confidence_for_provenance(provenance)
    inst_ror = author_meta.get("inst_ror") if provenance == "work" else ""

    return {
        "work_id": work_meta.get("work_id"),
        "doi": work_meta.get("doi"),
        "title": work_meta.get("title"),
        "pub_year": work_meta.get("pub_year"),
        "author_name": author_meta.get("author_name"),
        "author_id": author_meta.get("author_id"),
        "inst_name": resolved_affil,
        "inst_ror": inst_ror or "",
        "provenance": provenance,
        "confidence": confidence,
        "method_stage": "openalex_crossref",
        "notes": "",
    }


def _confidence_for_provenance(provenance: str) -> float:
    mapping = {
        "work": 0.95,
        "crossref": 0.7,
        "author_profile": 0.6,
        "neighbor_year": 0.5,
        "orcid": 0.6,
    }
    return mapping.get(provenance, 0.4)
