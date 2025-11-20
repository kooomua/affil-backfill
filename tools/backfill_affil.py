
#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.affil import pipeline
from src.affil.io import write_csv

def parse_args():
    ap = argparse.ArgumentParser(description="Affiliation backfill (skeleton)")
    ap.add_argument("--source-id", required=True, help="Journal/source ID")
    ap.add_argument("--year", required=True, type=int, help="Publication year")
    ap.add_argument("--out", required=True, help="Output CSV path for resolved rows")
    ap.add_argument("--gaps", required=True, help="Output CSV path for remaining gaps")
    return ap.parse_args()

def main():
    args = parse_args()
    out, gaps = pipeline.run(args.source_id, args.year)
    write_csv(out, args.out)
    write_csv(gaps, args.gaps)
    print(f"Wrote {len(out)} rows to {args.out} and {len(gaps)} gaps to {args.gaps}")

if __name__ == "__main__":
    main()
