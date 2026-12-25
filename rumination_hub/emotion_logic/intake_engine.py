"""Emotion-to-logic intake parser and context-sufficiency classifier."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

_EMOTION_MARKERS = {
    r"\bmiss\b": 0.78,
    r"\blove\b": 0.82,
    r"\bobsess\b|\bcrazy\b|\bspiraling\b": 0.90,
    r"\bhurt\b|\bbroken\b|\bbetrayed\b": 0.84,
    r"\bafraid\b|\bscared\b|\bpanic\b": 0.80,
    r"\bneed\b|\bcan't live without\b|\bstarving\b": 0.88,
    r"\bhope\b|\bwish\b|\bmaybe\b": 0.65,
}
_ACTION_AGAINST_PATTERNS = [
    r"\bignored?\b", r"\bghosted?\b", r"\bblocked?\b", r"\blied?\b", r"\bcheated?\b",
    r"\bbroke (?:a |their |his |her )?promise\b", r"\bstood me up\b", r"\bno show\b",
    r"\bdisrespect\b", r"\byelled\b", r"\bstonewall\b", r"\bbreadcrumbs?\b",
    r"\bhot and cold\b", r"\bwalked away\b", r"\bnever (?:calls|texts|shows)\b",
]
_ACTION_FOR_PATTERNS = [
    r"\bshowed up\b", r"\bconsistent\b", r"\bkept (?:their |his |her )?word\b",
    r"\bapologized and changed\b", r"\baccountable\b", r"\btransparent\b",
]
_WORD_CLAIM_PATTERNS = [
    r"\bsaid (?:they|he|she) (?:would|loved|misses)\b", r"\bpromised\b",
    r"\btexted (?:i miss you|sorry)\b", r"\bsweet talks?\b", r"\bfuture faking\b",
    r"\bsaid (?:maybe|soon|later)\b",
]
_CONTEXT_ANCHOR_PATTERNS = [
    r"\b(days?|weeks?|months?|years?|hours?|nights?|texts?|calls?|dates?|times?)\b",
    r"\b(because|when|after|before|since|last|every|never|always|again)\b",
    r"\b(action|behavior|showed|ignored|ghosted|promised|lied|cheated|left|blocked)\b",
]


@dataclass
class IntakePacket:
    raw_message: str
    emotional_claim: str
    stated_hypothesis: str
    implied_prior: float
    implied_certainty: float
    evidence_items: list[dict[str, Any]]
    context_sufficient: bool
    missing_context_reason: str
    follow_up_question: str
    combined_context: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _extract_evidence(text: str) -> list[dict[str, Any]]:
    items = []
    for kind, patterns in (
        ("action_against", _ACTION_AGAINST_PATTERNS),
        ("action_for", _ACTION_FOR_PATTERNS),
        ("word_claim", _WORD_CLAIM_PATTERNS),
    ):
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                items.append({"type": kind, "text": match.group()})
    return items


def parse_intake(message: str, context: str = "") -> IntakePacket:
    message = message.strip()
    combined = " ".join(part for part in (context.strip(), message) if part)
    evidence = _extract_evidence(combined)
    anchors = sum(bool(re.search(pattern, combined, re.IGNORECASE)) for pattern in _CONTEXT_ANCHOR_PATTERNS)
    sufficient = len(combined.split()) >= 12 and bool(evidence or anchors >= 2)
    certainty = max((value for pattern, value in _EMOTION_MARKERS.items()
                     if re.search(pattern, combined, re.IGNORECASE)), default=0.5)
    return IntakePacket(
        raw_message=message,
        emotional_claim=message,
        stated_hypothesis=message,
        implied_prior=0.5,
        implied_certainty=certainty,
        evidence_items=evidence,
        context_sufficient=sufficient,
        missing_context_reason="" if sufficient else "More context about what happened is needed.",
        follow_up_question="" if sufficient else "What happened, and what specific actions have you noticed over time?",
        combined_context=combined,
    )
