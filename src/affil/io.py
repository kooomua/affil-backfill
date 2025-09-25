
from __future__ import annotations
import os
import pandas as pd

COLUMNS = ["work_id","doi","title","pub_year","author_name","author_id",
           "inst_name","inst_ror","provenance","confidence","method_stage","notes"]

def ensure_dir(path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)

def write_csv(df: pd.DataFrame, path: str) -> None:
    ensure_dir(path)
    df.to_csv(path, index=False, encoding="utf-8")

def empty_df() -> pd.DataFrame:
    import pandas as pd
    return pd.DataFrame(columns=COLUMNS)
