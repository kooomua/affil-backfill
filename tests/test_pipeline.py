
from src.affil.pipeline import run

def test_pipeline_shapes():
    out, gaps = run("DEMO", 2022)
    assert list(out.columns) == ["work_id","doi","title","pub_year","author_name","author_id","inst_name","inst_ror","provenance","confidence","method_stage","notes"]
    assert "reason" in gaps.columns
    assert len(out) == 1 and len(gaps) == 1
