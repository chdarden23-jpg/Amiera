"""Bridge the restored Reality Check engine into the existing Rumination Hub.

The recovered eight-directive policy, deterministic pre-analysis, canonical
research registry and source qualification live in the original engine files.
This adapter preserves the current API shape without imposing four visual panels.
"""
from __future__ import annotations

class LogicAIUnavailable(RuntimeError):
    pass


def reason(message: str, context: str, transport, previous_reply: str = "", local_time: str = "") -> dict:
    from aneira_reality_check_engine import analyze
    try:
        record = analyze(message, local_time, context=context,
                         previous_reply=previous_reply, generate=transport)
        answer = record["response"].strip()
        if not answer:
            raise ValueError("Empty Reality Check reply")
        # Keep the original four-key record contract; the conversational reply
        # is rendered once rather than repeated as a forensic panel.
        return {**record, "context_sufficient": True,
                "follow_up_question": "", "conversational_reply": answer,
                "engine": "recovered_reality_check"}
    except Exception as exc:
        raise LogicAIUnavailable("Emotion vs. Logic could not complete the analysis. Please try again.") from exc
