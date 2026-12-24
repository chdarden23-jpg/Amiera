"""ANEIRA Adaptive Personal Affirmation Intelligence: deterministic, local controls.

This module never calls an external embedding service, reads another member's data,
or changes the member's stated goal. Its outputs are planning and validation signals.
"""
from __future__ import annotations

import re
from collections import defaultdict

VERSION = "adaptive-constellations-v1"
NEGATION = re.compile(r"\b(?:not|never|no longer|without|don't|didn't|isn't|wasn't|aren't|cannot|can't)\b", re.I)
CLAUSES = re.compile(r"\b(?:but|however|although|though|yet|whereas)\b|[;.!?\n]", re.I)

EXTRA_RULES = {
    "feelings": {
        "hurt_or_mistrust": r"ignored|dismissed|rejected|betray(?:ed|al)|unheard|humiliated|deceived|abandoned",
        "self_doubt_or_shame": r"insecure|self.doubt|not enough|inadequate|embarrassed|ashamed|uncertain|scared of failing|failure",
        "pressure_or_fear": r"anxious|anxiety|angry|furious|frustrated|panicked|afraid|scared|worried|nervous|stress(?:ed)?|overwhelm(?:ed)?|tense",
        "low_energy": r"exhausted|tired|fatigued|drained|burnt out|burned out|depleted|weary|foggy",
        "loss_or_distance": r"grief|grieving|mourning|lonely|sad|hurt|heartbroken",
        "existing_strength": r"hopeful|proud|grateful|excited|inspired|motivated|determined|joyful|relieved|confident|optimistic",
    },
    "needs": {
        "worth_or_validation": r"respect|dignity|recognition|feel seen|appreciat(?:ed|ion)|worth|authenticity|reassurance|validation|encouragement",
        "self_direction": r"clarity|direction|decid(?:e|ing)|discipline|focus|boundar(?:y|ies)|agency|control|initiative|leadership",
        "rest_or_stability": r"rest|recover|sleep|steady|calm|peace|stability|safety",
        "connection": r"connect(?:ion)?|support|belong(?:ing)?|love|friendship",
        "growth": r"grow(?:th)?|learn|progress|improv(?:e|ement)|develop|achiev(?:e|ement)|skill|master",
    },
    "desired": {
        "agency": r"capable|strong|powerful|independent|decisive|confident|brave|empowered|commanding|leader",
        "worth_or_connection": r"worthy|deserving|respected|loved|connected|authentic|valued",
        "rest_or_steadiness": r"calm|steady|balanced|relaxed|peaceful|rested|secure|grounded",
        "growth": r"inspired|hopeful|motivated|ambitious|successful|accomplished|excited|fluent|skilled",
    },
}
DOMAINS = {
    "entrepreneurship": r"entrepren(?:eur|eurship)|business|startup|founder|launch|company|customers|sales|revenue|product",
    "finances": r"financ(?:e|es|ial)|money|income|wealth|debt|saving|budget|invest(?:ment|ing)?|millionaire|trillionaire",
    "education": r"exam|school|course|degree|academic|learn|stud(?:y|ying|ies)|language|fluen(?:t|cy)|curriculum",
    "career": r"career|professional|work|job|employment|promotion|leadership|manager|supervisor|interview",
    "relationships": r"relationship|partner|friend|family|dating|love|marriage|trust|connection",
    "identity": r"identity|authentic|self.respect|self.worth|self.trust|values|dignity|who i am",
    "achievement": r"achiev(?:e|ement)|milestone|goal|progress|finish|complete|accomplish|master",
    "confidence": r"confiden(?:ce|t)|self.belief|courage|brave|assertive|self.assured",
    "wellbeing": r"rest|sleep|calm|peace|health|steady|energy|stress",
}
CONCEPTS = {
    "boundaries": r"boundar(?:y|ies)|limits|say no|self.advoca(?:cy|te)|protect my time|my standards",
    "financial_agency": r"financ(?:e|ial)|money|saving|budget|income|wealth|independence",
    "learning": r"learn|study|exam|skills?|practice|fluen(?:t|cy)|knowledge|education",
    "entrepreneurship": r"business|startup|founder|launch|company|customers?|products?|revenue",
    "leadership": r"lead(?:er|ership)?|direct(?:ion|ing)?|command|decis(?:ion|ive)|manage",
    "professional_growth": r"career|professional|job|promotion|interview|workplace",
    "personal_worth": r"worth|deserv(?:e|ing)|dignity|valu(?:e|ed)|respect",
    "relationships": r"relationship|partner|friend|love|connection|trust|belong",
    "restoration": r"rest|recover|peace|calm|steady|breath|renew",
    "confidence": r"confidence|confident|brave|courage|self.belief|doubt",
    "growth": r"progress|growth|improv|develop|achiev|accomplish|milestone",
    "autonomy": r"independen|agency|choose|choice|self.directed|freedom|control",
    "authenticity": r"authentic|truth|identity|values|integrity|my own voice",
}
GENERIC_WORDS = {"i","am","of","the","my","a","an","to","for","that","and","with",
                 "in","on","at","from","worthy","capable","committed","able",
                 "becoming","continuing","choosing","more","every","day"}
UNSUPPORTED_FUTURE = re.compile(
    r"\b(?:will|shall|must|guaranteed to|certain to)\s+(?:arrive|return|happen|come true|"
    r"be offered|be hired|be promoted|fall in love|choose me|love me|make me|win|succeed)\b"
    r"|\b(?:definitely|inevitably|guaranteed|without fail)\b.{0,35}\b(?:happen|succeed|receive|arrive|win)\b",
    re.I)
DISTRESS_AS_IDENTITY = re.compile(
    r"\b(?:i am|being|remaining|staying)\s+(?:still\s+)?(?:worthless|broken|"
    r"unlovable|a failure|helpless|hopeless|powerless|pathetic|miserable)\b"
    r"|\bbecause i (?:remain|stay|am)\s+(?:still\s+)?(?:miserable|worthless|broken|helpless)\b",
    re.I)
PRIVATE_CONTACT = re.compile(
    r"https?://|\b[\w.+-]+@[\w.-]+\.\w+\b|(?:\+?\d[\s().-]*){7,}",re.I)


def _matches_with_context(note: str, pattern: str) -> bool:
    """Evaluate negation locally for each match; other clauses remain active."""
    for clause in CLAUSES.split(note or ""):
        for match in re.finditer(r"\b(?:" + pattern + r")\b", clause, re.I):
            left = clause[max(0, match.start()-42):match.start()]
            # A nearby not/no-longer negates this expression, not the whole answer.
            negations = list(NEGATION.finditer(left))
            if negations:
                last = negations[-1]
                after = left[last.end():]
                if len(after.split()) <= 3 and not re.search(r"[,;]", after):
                    continue
            return True
    return False


def classify(axis: str, selected: list[str], note: str, original_groups: dict | None = None):
    """Preserve explicit selections; interpret free text by independent clauses."""
    if axis not in EXTRA_RULES:
        raise ValueError("unknown axis")
    original_groups = original_groups or {}
    selection = {str(x).casefold().strip() for x in selected}
    signals = [name for name, values in original_groups.items()
               if selection.intersection(str(x).casefold().strip() for x in values)]
    for key, pattern in EXTRA_RULES[axis].items():
        if key not in signals and _matches_with_context(note, pattern):
            signals.append(key)
    return signals


def domains(text: str) -> list[str]:
    return [k for k,p in DOMAINS.items() if re.search(r"\b(?:" + p + r")\b",text or "",re.I)]


# Only the bare idiom is ambiguous: "change my course", "change course
# requirements", and separately stated education terms still identify schooling.
_CHANGE_COURSE_IDIOM = re.compile(
    r"\bchang(?:e|es|ed|ing)\s+course\b"
    r"(?=\s*(?:$|[,.!?;:])|\s+(?:without|when|if|before|after|again|now|suddenly|because|instead|as needed)\b)",
    re.I,
)


def affirmation_input_domains(*notes: str) -> list[str]:
    """Avoid treating the direction-change idiom as an education goal."""
    return domains(" ".join(_CHANGE_COURSE_IDIOM.sub(" ", note or "") for note in notes))


def concepts(text: str) -> set[str]:
    return {key for key,pattern in CONCEPTS.items()
            if re.search(r"\b(?:"+pattern+r")\b",text or "",re.I)}


def _content(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+",text.casefold())) - GENERIC_WORDS


def semantic_repetition(a: str, b: str, lexical=None, legacy=None) -> bool:
    """Interpret meaning before lexical thresholds; keep Jaccard as evidence.

    A shared card anchor alone is never evidence of repetition. Exact matches
    and genuine paraphrases remain repetitions.
    """
    if re.sub(r"\W+","",a.casefold()) == re.sub(r"\W+","",b.casefold()):
        return True
    sa,sb = concepts(a),concepts(b)
    ca,cb = _content(a),_content(b)
    overlap = len(ca & cb)/len(ca | cb) if ca | cb else 1.0
    lexical_score = max(float(lexical(a,b)) if lexical else overlap,
                        float(legacy(a,b)) if legacy else overlap)
    if sa and sb:
        shared=len(sa&sb)/len(sa|sb)
        if (shared >= .67 and (len(sa&sb)>=2 or overlap>=.25 or len(ca&cb)>=2)) or (shared>=.3 and overlap>=.2 and len(ca&cb)>=2):
            return True
        if not sa&sb:
            return lexical_score>=.92 and overlap>=.85
        return lexical_score>=.72 and overlap>=.56
    return lexical_score>=.62 and overlap>=.5


def validate_personal_declaration(text: str, kind: str, inputs: dict | None = None):
    """Supplement existing grammar and anchor checks; never alter generated text."""
    anchors={"reality":"I am worthy of ","mantra":"I am capable of ",
             "standard":"I am committed to "}
    if not isinstance(text,str) or kind not in anchors or not text.startswith(anchors[kind]):
        raise ValueError("incorrect declaration role")
    if not 35 <= len(text) <= 240:
        raise ValueError("invalid wording")
    if PRIVATE_CONTACT.search(text):
        raise ValueError("exposed contact details")
    # Acknowledged feelings in a subordinate clause are not the declaration's identity.
    independent = re.sub(r"\b(?:even\s+though|although|though|while)\s+I\s+am\b[^,;.!?]*", "", text, flags=re.I)
    if DISTRESS_AS_IDENTITY.search(independent):
        raise ValueError("negative identity reinforcement")
    if UNSUPPORTED_FUTURE.search(text):
        raise ValueError("unsupported future guarantee")
    if re.search(r"\b(?:next week|tomorrow|next month)\b",text,re.I) and re.search(
        r"\b(?:promotion|partner|money|wealth|job|offer|win|arrival)\b",text,re.I):
        raise ValueError("unsupported future guarantee")
    # Never reproduce a named individual identified in the user's freeform data.
    inputs=inputs or {}
    private=" ".join(str(inputs.get(k,"")) for k in ("feeling_text","need_text","desired_text"))
    for name in set(re.findall(r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b",private)):
        if name.casefold() in text.casefold():
            raise ValueError("exposed identifying name")
    return text


def relevant_domains(cards: list[dict], inputs: dict) -> bool:
    """Allow universal dignity cards; require a specific capability/standard
    to connect to an explicitly supplied goal when one is present."""
    context = set(affirmation_input_domains(*(str(inputs.get(k,""))
        for k in ("need_text","desired_text"))))
    specialty=context & {"entrepreneurship","finances","education","career","achievement"}
    if not specialty:
        return True
    actual=set(domains(" ".join(c.get("text","") for c in cards[1:])))
    return bool(actual & specialty) or bool(
        concepts(" ".join(c.get("text","") for c in cards[1:])) &
        concepts(" ".join(str(inputs.get(k,"")) for k in ("need_text","desired_text"))))


def preference_instruction(feedback: str, current: dict | None = None) -> dict:
    """Member-controlled language signal; zero AI calls."""
    choices={
        "authentic":("developmental","Preserve the member-endorsed authentic voice."),
        "too_weak":("assertive","Increase conviction while keeping factual claims credible."),
        "too_strong":("foundational","Use personally credible, attainable present-tense language."),
        "not_specific":("developmental","Name the precise member-supplied objective and action."),
        "not_ambitious":("assertive","Honor the full stated ambition without reducing the goal."),
        "misaligned":("developmental","Realign the expression to the member's stated intent."),
    }
    if feedback not in choices:
        raise ValueError("unknown feedback")
    level,direction=choices[feedback]
    return {**(current or {}),"strength":level,"last_feedback":feedback,
            "style_instruction":direction}
