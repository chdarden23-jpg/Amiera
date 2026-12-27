"""Existing Python intake and reasoning with optional contextual Gemini generation."""
from __future__ import annotations

from .bayesian_engine import update_belief
from .intake_engine import parse_intake
from .logic_engine import analyze_logic


def analyze(message: str, context: str = "", *, transport=None, previous_reply: str = "", local_time: str = "") -> dict:
    packet = parse_intake(message, context)
    if transport is not None:
        from .semantic_analysis import reason
        output = reason(message, context, transport, previous_reply, local_time)
        result = {**output, "intake": packet.to_dict(), "generation_source": "gemini"}
        if output["context_sufficient"]:
            result["bayesian"] = update_belief(packet.implied_prior, packet.evidence_items)
            result["logic"] = analyze_logic(packet.combined_context, packet.evidence_items)
        return result
    if not packet.context_sufficient:
        return {
            "context_sufficient": False,
            "follow_up_question": packet.follow_up_question,
            "conversational_reply": packet.follow_up_question,
            "intake": packet.to_dict(),
        }
    bayesian = update_belief(packet.implied_prior, packet.evidence_items)
    logic = analyze_logic(packet.combined_context, packet.evidence_items)
    output = {
        "attachment_pull": "Your feelings matter. Notice what you are hoping for without judging yourself.",
        "cognitive_trap": logic["fallacies"][0] if logic["fallacies"] else "Separate what you know from what you are guessing.",
        "objective_reality": (
            "The phrases you shared suggest looking at both words and actions over time."
            if packet.evidence_items else "There is not enough verified evidence here to know another person's intentions."
        ),
        "logic_anchor": "What observable behavior would help you decide what you need next?",
    }
    return {
        "context_sufficient": True,
        "follow_up_question": "",
        **output,
        "conversational_reply": "Let's consider what you know and what you need.",
        "intake": packet.to_dict(),
        "bayesian": bayesian,
        "logic": logic,
    }
