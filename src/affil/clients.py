
from __future__ import annotations
import os
import requests
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

DEFAULT_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "20"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "5"))
BACKOFF_BASE = float(os.getenv("RETRY_BACKOFF_BASE", "1.5"))

class APIClient:
    def __init__(self):
        mailto = os.getenv("CROSSREF_MAILTO", "")
        ua = f"affil-backfill/0.1 (+mailto:{mailto})" if mailto else "affil-backfill/0.1"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": ua, "Accept": "application/json"})
        self.openalex_base = os.getenv("OPENALEX_BASE", "https://api.openalex.org")
        self.crossref_base = os.getenv("CROSSREF_BASE", "https://api.crossref.org")

    @retry(wait=wait_exponential(multiplier=BACKOFF_BASE, min=1, max=10),
           stop=stop_after_attempt(MAX_RETRIES),
           retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError, requests.HTTPError)))
    def get(self, url: str, params: dict | None = None) -> dict:
        r = self.session.get(url, params=params or {}, timeout=DEFAULT_TIMEOUT)
        if r.status_code >= 400:
            # Raise HTTPError for retry logic; callers may catch and handle
            r.raise_for_status()
        return r.json()

    # Placeholder methods for future real fetches
    def fetch_openalex_demo(self) -> dict:
        # Would use f"{self.openalex_base}/works" in real implementation
        return {"results": []}
