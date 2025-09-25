
import os
from src.affil.clients import APIClient

def test_user_agent_contains_mailto(monkeypatch):
    monkeypatch.setenv("CROSSREF_MAILTO", "you@example.com")
    c = APIClient()
    assert "you@example.com" in c.session.headers.get("User-Agent", "")
