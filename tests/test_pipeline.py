from src.affil.io import COLUMNS
from src.affil.pipeline import run


class DummyClient:
    def __init__(self):
        self.openalex_base = "https://api.openalex.org"
        self.crossref_base = "https://api.crossref.org"
        self._openalex_calls = []

    def get(self, url, params=None):
        if url.startswith(f"{self.openalex_base}/works"):
            cursor = params.get("cursor")
            self._openalex_calls.append(cursor)
            if cursor == "*":
                return {
                    "results": [
                        {
                            "id": "https://openalex.org/W1",
                            "doi": "10.1234/demo.1",
                            "display_name": "Demo Work",
                            "publication_year": 2022,
                            "authorships": [
                                {
                                    "author": {
                                        "display_name": "Alice Zhang",
                                        "id": "https://openalex.org/A1",
                                    },
                                    "institutions": [
                                        {
                                            "display_name": "OpenAlex University",
                                            "ror": "https://ror.org/05hjyn938",
                                        }
                                    ],
                                    "raw_affiliation_strings": ["OpenAlex University"],
                                }
                            ],
                        }
                    ],
                    "meta": {"next_cursor": "abc"},
                }
            if cursor == "abc":
                return {
                    "results": [
                        {
                            "id": "https://openalex.org/W2",
                            "doi": "10.1234/demo.2",
                            "display_name": "Second Demo",
                            "publication_year": 2022,
                            "authorships": [
                                {
                                    "author": {
                                        "display_name": "Bob Li",
                                        "id": "https://openalex.org/A2",
                                        "orcid": "https://orcid.org/0000-0002-1825-0097",
                                    },
                                    "institutions": [],
                                    "raw_affiliation_strings": [],
                                },
                                {
                                    "author": {
                                        "display_name": "Charlie Wu",
                                        "id": "https://openalex.org/A3",
                                    },
                                    "institutions": [],
                                    "raw_affiliation_strings": [],
                                },
                            ],
                        }
                    ],
                    "meta": {"next_cursor": None},
                }
            raise AssertionError("Unexpected cursor")

        if url.startswith(f"{self.crossref_base}/works"):
            return {
                "message": {
                    "author": [
                        {
                            "ORCID": "https://orcid.org/0000-0002-1825-0097",
                            "affiliation": [{"name": "Crossref Institute"}],
                        }
                    ]
                }
            }
        raise AssertionError(f"Unexpected URL {url}")


def test_pipeline_integration_with_pagination():
    client = DummyClient()
    out, gaps = run("DEMO", 2022, client=client)

    assert list(out.columns) == COLUMNS
    assert len(out) == 2
    assert len(gaps) == 1

    # First row resolved from OpenAlex institutions
    openalex_row = out.iloc[0]
    assert openalex_row["inst_name"] == "OpenAlex University"
    assert openalex_row["provenance"] == "work"
    assert openalex_row["inst_ror"] == "https://ror.org/05hjyn938"

    # Second row resolved from Crossref fallback
    crossref_row = out.iloc[1]
    assert crossref_row["provenance"] == "crossref"
    assert crossref_row["inst_name"] == "Crossref Institute"
    assert crossref_row["inst_ror"] == ""

    # Gap row for unmatched author
    gap_row = gaps.iloc[0]
    assert gap_row["author_name"] == "Charlie Wu"
    assert gap_row["reason"] == "no_affiliation_found"

    # Pagination should have been exercised
    assert client._openalex_calls == ["*", "abc"]
