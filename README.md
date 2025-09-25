
# affil-backfill (skeleton)

Minimum runnable skeleton for affiliation backfill using Crossref/OpenAlex.
This repo is intentionally lightweight so you can upload it to GitHub and let Codex take over.

## Quickstart

```bash
pip install -r requirements.txt
pytest -q
python tools/backfill_affil.py --source-id DEMO --year 2022 --out outputs/out.csv --gaps outputs/gaps.csv
```

The pipeline now performs real HTTP fetches:

- Queries OpenAlex works for the provided source id and year using cursor-based pagination.
- Looks up matching Crossref metadata for each DOI to fill in missing affiliations.
- Resolves affiliations with a simple provenance-based fallback strategy and writes two CSV files: resolved rows and remaining gaps.

Environment variables (set these in Codex **Secrets** in the cloud environment):

- `CROSSREF_MAILTO` (required for polite requests)
- `HTTP_TIMEOUT` (default 20)
- `MAX_RETRIES` (default 5)
- `RETRY_BACKOFF_BASE` (default 1.5)
- `OPENALEX_BASE` (default https://api.openalex.org)
- `CROSSREF_BASE` (default https://api.crossref.org)
```

