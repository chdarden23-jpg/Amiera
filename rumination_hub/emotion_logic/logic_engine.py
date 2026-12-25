"""Simple formal-logic and language-pattern checks."""
from __future__ import annotations

import re


def analyze_logic(text: str, evidence_items: list[dict]) -> dict:
    fallacies = []
    if re.search(r"\b(always|never|everyone|nobody)\b", text, re.IGNORECASE):
        fallacies.append("Absolute language may overlook exceptions.")
    if re.search(r"\b(they|he|she) (?:must|definitely) (?:think|feel|want|know)\b", text, re.IGNORECASE):
        fallacies.append("Another person's thoughts or feelings may be uncertain.")
    kinds = {item.get("type") for item in evidence_items}
    contradictions = []
    if "word_claim" in kinds and "action_against" in kinds:
        contradictions.append("The reported words and actions may not align; consider their context.")
    return {
        "fallacies": fallacies,
        "contradictions": contradictions,
        "formal_logic": "A feeling or a statement alone does not establish another person's intentions.",
    }
