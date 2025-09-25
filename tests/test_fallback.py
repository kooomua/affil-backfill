
from src.affil.fallback import resolve_affiliation

def test_fallback_order():
    # should pick the first non-empty by order
    affil, prov = resolve_affiliation(None, "CR Inst", None, None, None)
    assert affil == "CR Inst" and prov == "crossref"

    affil, prov = resolve_affiliation("Work Inst", "CR Inst", "AP Inst", None, None)
    assert affil == "Work Inst" and prov == "work"

    affil, prov = resolve_affiliation(None, None, None, None, None)
    assert affil is None and prov == "none"
