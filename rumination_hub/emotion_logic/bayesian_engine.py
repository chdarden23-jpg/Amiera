"""Deterministic, illustrative evidence weighting."""
from __future__ import annotations


def update_belief(prior: float, evidence_items: list[dict]) -> dict:
    prior = min(0.99, max(0.01, prior))
    odds = prior / (1 - prior)
    factors = {"action_for": 1.8, "action_against": 0.55, "word_claim": 1.1}
    for item in evidence_items:
        odds *= factors.get(item.get("type"), 1.0)
    return {
        "prior": prior,
        "posterior": round(odds / (1 + odds), 4),
        "actions_for": sum(item.get("type") == "action_for" for item in evidence_items),
        "actions_against": sum(item.get("type") == "action_against" for item in evidence_items),
        "word_claims": sum(item.get("type") == "word_claim" for item in evidence_items),
        "note": "Illustrative weighting of reported phrases, not a measured probability or a finding of fact.",
    }
