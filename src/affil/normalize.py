
from __future__ import annotations
import re

SMALL_WORDS = {"of", "and", "the", "in", "on", "for", "to", "by", "or", "a", "an"}

def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip())

def title_case_address(s: str) -> str:
    words = []
    for w in re.split(r"(\s+)", s.strip()):
        if w.strip().lower() in SMALL_WORDS:
            words.append(w.lower())
        else:
            words.append(w.capitalize())
    return "".join(words)

def map_inst_to_ror(inst_name: str) -> tuple[str, str]:
    # Placeholder mapping; extend with real alias->ROR dictionary
    return inst_name, ""
