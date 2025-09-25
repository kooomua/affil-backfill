
from __future__ import annotations
import pandas as pd
from .io import empty_df
from .fallback import resolve_affiliation

def run(source_id: str, year: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Minimal demo pipeline that returns one filled row and one gap row.
    Replace with real fetching and resolution logic.
    """
    # Demo "resolved" row
    resolved_affil, prov = resolve_affiliation("Zhengzhou University", None, None, None, None)
    out = pd.DataFrame([{
        "work_id": "W1",
        "doi": "10.0000/demo.1",
        "title": "Demo Work",
        "pub_year": int(year),
        "author_name": "Alice Zhang",
        "author_id": "A-1",
        "inst_name": resolved_affil,
        "inst_ror": "",
        "provenance": prov,
        "confidence": 0.9,
        "method_stage": "demo",
        "notes": "",
    }])

    # Demo "gap" row
    gaps = pd.DataFrame([{
        "work_id": "W2",
        "doi": "10.0000/demo.2",
        "title": "Another Demo",
        "pub_year": int(year),
        "author_name": "Bob Li",
        "author_id": "A-2",
        "reason": "no_affiliation_found"
    }])
    return out, gaps
