"""Daily Check-In synthesis and scoped runtime installation.

The supplied cognitive engine replaces both legacy freehand composition paths.
Existing check-in endpoint, encrypted persistence and database are unchanged.
"""
from __future__ import annotations

import ast
import hashlib
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

MARKER = "ANEIRA_CHECKIN_COGNITIVE_ENGINE_V3"


@dataclass
class FullCheckInPayload:
    user_id: str = ""
    entry_date: str = ""
    moods: List[str] = field(default_factory=list)
    needs: List[str] = field(default_factory=list)
    feeling_freestyle: str = ""
    looking_forward_to: str = ""
    energy_level: int = 5
    stress_level: int = 5
    clarity_level: int = 5
    physical_well_being: int = 5
    sleep_hours: float = 7.0
    sleep_quality: str = "Good"
    focus_areas: List[str] = field(default_factory=list)
    specific_focus: str = ""


class AneiraCognitiveIntelligenceEngine:
    MAX_AFFIRMATION_CHARS = 145

    HIGH_LOAD_WORDS = {
        "overwhelmed", "stressed", "stress", "anxious", "heavy", "drained",
        "exhausted", "tired", "frustrated", "tense", "pressure", "burnout",
        "scattered", "foggy", "restless", "guarded", "hurt", "sad", "grief",
    }

    DRIVE_WORDS = {
        "driven", "focused", "clarity", "clear", "ready", "determined",
        "motivated", "productive", "steady", "strong", "building", "fixing",
        "organizing", "reshaping", "rearranging", "reset", "calm", "hopeful", "peace",
    }

    MOOD_NEED_INFERENCE: Dict[str, str] = {
        "anxious": "Nervous System Reset", "stressed": "Nervous System Reset",
        "overwhelmed": "Nervous System Reset", "tense": "Nervous System Reset",
        "tired": "Relief", "drained": "Relief", "exhausted": "Relief",
        "focused": "Momentum", "motivated": "Momentum", "driven": "Momentum",
        "confident": "Decisiveness", "calm": "Grounding", "peaceful": "Grounding",
        "grateful": "Grounding", "happy": "Grounding", "hopeful": "Focus",
        "excited": "Focus",
    }

    NEED_TEMPLATES: Dict[str, str] = {
        "Mental Clarity": "My mind is clear and steady as I focus on {anchor}.",
        "Hard Boundary": "I protect my peace with calm boundaries while honoring {anchor}.",
        "Nervous System Reset": "I slow my breath, release tension, and ground myself for {anchor}.",
        "Momentum": "One deliberate step at a time carries me steadily toward {anchor}.",
        "Decisiveness": "I trust my clarity, choose my next step, and move toward {anchor}.",
        "Relief": "I give myself permission to exhale and step lightly into {anchor}.",
        "Grounding": "My calm focus today supports {anchor} and what matters most.",
        "Focus": "I anchor my energy on one clear priority as I move toward {anchor}.",
    }

    @staticmethod
    def _clean(text: str) -> str:
        if not text:
            return ""
        ascii_only = re.sub(r"[^\x20-\x7E]", " ", str(text))
        return re.sub(r"\s+", " ", ascii_only).strip().rstrip(".!? ")

    @classmethod
    def _second_person_clause(cls, raw_text: str) -> str:
        text = cls._clean(raw_text)
        if not text:
            return ""
        text = re.sub(
            r"^(the\s+feeling\s+after|feeling\s+after|i\s+am|i'm|im|"
            r"i\s+feel\s+like\s+i'm|i\s+feel\s+like\s+i\s+am|i\s+feel|feeling|"
            r"today\s+i'm|today\s+i\s+am|just|really)\s+",
            "",
            text,
            flags=re.IGNORECASE,
        )
        for pattern, repl in [
            (r"\bI'm\b", "you are"), (r"\bI am\b", "you are"),
            (r"\bI've\b", "you have"), (r"\bI have\b", "you have"),
            (r"\bI'll\b", "you will"), (r"\bI will\b", "you will"),
            (r"\bI\b", "you"), (r"\bmy\b", "your"),
            (r"\bmine\b", "yours"), (r"\bmyself\b", "yourself"),
            (r"\bme\b", "you"),
        ]:
            text = re.sub(pattern, repl, text, flags=re.IGNORECASE)
        return (text[0].lower() + text[1:]) if text else ""

    @classmethod
    def _first_person_anchor(cls, raw_text: str) -> str:
        text = cls._clean(raw_text)
        if not text:
            return "what matters most today"
        text = re.sub(
            r"^(the\s+feeling\s+after|i\s+am\s+looking\s+forward\s+to|"
            r"i'm\s+looking\s+forward\s+to|looking\s+forward\s+to|"
            r"i\s+want\s+to|getting\s+to|to)\s+",
            "",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(r"\byour\b", "my", text, flags=re.IGNORECASE)
        text = re.sub(r"\byou\b", "I", text, flags=re.IGNORECASE)
        if len(text) > 56:
            text = text[:56].rsplit(" ", 1)[0].rstrip(",;:")
        return (text[0].lower() + text[1:]) if text else "what matters most today"

    @classmethod
    def _compact_affirmation(cls, text: str) -> str:
        cleaned = re.sub(
            r"\b(GROUNDING\s+AFFIRMATION|DAILY\s+AFFIRMATION)\s*:?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]
        compact = " ".join(sentences[:2]) if sentences else cleaned
        if len(compact) <= cls.MAX_AFFIRMATION_CHARS:
            return compact
        if sentences and len(sentences[0]) <= cls.MAX_AFFIRMATION_CHARS:
            return sentences[0]
        trimmed = compact[: cls.MAX_AFFIRMATION_CHARS - 1].rsplit(" ", 1)[0].rstrip(",;:")
        return f"{trimmed}."

    @staticmethod
    def _join_list(items: List[str]) -> str:
        clean = [i.strip().lower() for i in items if i and str(i).strip()]
        if not clean:
            return ""
        if len(clean) == 1:
            return clean[0]
        if len(clean) == 2:
            return f"{clean[0]} and {clean[1]}"
        return f"{', '.join(clean[:-1])}, and {clean[-1]}"

    @classmethod
    def _infer_need(cls, data: FullCheckInPayload) -> str:
        explicit_needs = [n.strip() for n in data.needs if n and n.strip()]
        if explicit_needs:
            return explicit_needs[0]
        if data.stress_level >= 7:
            return "Nervous System Reset"
        if data.clarity_level <= 4:
            return "Mental Clarity"
        for mood in data.moods:
            inferred = cls.MOOD_NEED_INFERENCE.get(mood.strip().lower())
            if inferred:
                return inferred
        if data.energy_level >= 7:
            return "Momentum"
        return "Grounding"

    @classmethod
    def synthesize(cls, data: FullCheckInPayload) -> Dict[str, Any]:
        moods = [m.strip() for m in data.moods if m and m.strip()]
        primary_need = cls._infer_need(data)

        feeling_clause = cls._second_person_clause(data.feeling_freestyle)
        forward_clause = cls._second_person_clause(data.looking_forward_to)
        anchor = cls._first_person_anchor(data.looking_forward_to)

        focus_parts = [f.strip().lower() for f in data.focus_areas if f and f.strip()]
        specific = cls._clean(data.specific_focus).lower()
        if specific and focus_parts:
            focus_label = f"{specific} ({cls._join_list(focus_parts[:2])})"
        elif specific:
            focus_label = specific
        else:
            focus_label = cls._join_list(focus_parts[:3])

        tokens = set(
            re.findall(
                r"[a-z]+",
                f"{' '.join(moods)} {data.feeling_freestyle} {data.looking_forward_to}".lower(),
            )
        )
        high_load = data.stress_level >= 6 or bool(tokens & cls.HIGH_LOAD_WORDS)
        high_drive = data.clarity_level >= 6 or data.energy_level >= 6 or bool(tokens & cls.DRIVE_WORDS)

        mood_text = cls._join_list(moods[:4])
        sleep_quality_clean = cls._clean(data.sleep_quality).lower() or "steady"

        if mood_text and feeling_clause:
            s1 = f"You are moving through a {mood_text} state today while {feeling_clause}."
        elif feeling_clause:
            s1 = f"Right now, you are {feeling_clause}."
        elif mood_text:
            s1 = f"You are showing up with {mood_text} energy and clear self-awareness today."
        else:
            s1 = "You are checking in with steady self-awareness and clear intention today."

        focus_phrase = f" across {focus_label}" if focus_label else ""
        biometric_context = (
            f"with {data.clarity_level}/10 mental clarity, {data.energy_level}/10 energy, "
            f"and {data.physical_well_being}/10 physical steadiness after {data.sleep_hours:g} hours of {sleep_quality_clean} sleep"
        )

        if high_load and high_drive:
            s2 = (
                f"Even while holding {data.stress_level}/10 stress, you are pairing {biometric_context} "
                f"to channel your focus{focus_phrase} toward {primary_need.lower()}."
            )
        elif high_load:
            s2 = (
                f"Carrying {data.stress_level}/10 stress takes real bandwidth, and honoring {primary_need.lower()}{focus_phrase} "
                f"{biometric_context} gives your nervous system space to reset."
            )
        else:
            s2 = (
                f"Operating {biometric_context}, centering on {primary_need.lower()}{focus_phrase} "
                f"keeps your momentum intentional and grounded."
            )

        if forward_clause:
            s3 = f"Looking ahead to {forward_clause} anchors your day in something restorative and meaningful."
        else:
            s3 = "Taking today one deliberate priority at a time keeps your energy aligned and protected."

        daily_mirror = f"{s1} {s2} {s3}"

        template = cls.NEED_TEMPLATES.get(
            primary_need,
            "My calm focus today supports {anchor} and what matters most.",
        )
        raw_affirmation = template.format(anchor=anchor)
        if len(raw_affirmation) > cls.MAX_AFFIRMATION_CHARS:
            raw_affirmation = cls.NEED_TEMPLATES.get(
                primary_need,
                "My calm focus today supports what matters most, one steady step at a time.",
            ).format(anchor="what matters most today")

        grounding_affirmation = cls._compact_affirmation(raw_affirmation)

        return {
            "ok": True,
            "daily_mirror": daily_mirror,
            "grounding_affirmation": grounding_affirmation,
            "affirmation": grounding_affirmation,
            "primary_need": primary_need,
        }


def _mapping(value):
    if isinstance(value, dict):
        return dict(value)
    if callable(getattr(value, "model_dump", None)):
        return value.model_dump()
    return dict(vars(value)) if hasattr(value, "__dict__") else {}


def _value(raw, *keys, default=None):
    for key in keys:
        if key in raw and raw[key] is not None and raw[key] != "":
            return raw[key]
    return default


def _items(value):
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value if v is not None]


def compose_daily(*args: Any, **kwargs: Any) -> Dict[str, Any]:
    """Accept both the existing (member, checkin, day) and mapping contracts."""
    raw: Dict[str, Any] = {}
    if len(args) >= 2:
        raw.update(_mapping(args[1]))
        member = _mapping(args[0])
        raw.setdefault("user_id", member.get("user_id", member.get("id", args[0] if isinstance(args[0], (int, str)) else "")))
        if len(args) >= 3:
            raw.setdefault("entry_date", str(args[2]))
    elif args:
        raw.update(_mapping(args[0]))
    if "checkin" in kwargs:
        raw.update(_mapping(kwargs["checkin"]))
    raw.update(kwargs)

    payload = FullCheckInPayload(
        user_id=str(_value(raw, "user_id", default="")),
        entry_date=str(_value(raw, "entry_date", "day", default=date.today().isoformat())),
        moods=_items(_value(raw, "moods", "feelings", default=[])),
        needs=_items(_value(raw, "needs", default=[])),
        feeling_freestyle=str(_value(raw, "feeling_freestyle", "in_your_own_words", "other_feeling", "notes", default="")),
        looking_forward_to=str(_value(raw, "looking_forward_to", "forward_to", "reflection", default="")),
        energy_level=int(_value(raw, "energy_level", "energy", default=5)),
        stress_level=int(_value(raw, "stress_level", "stress", default=5)),
        clarity_level=int(_value(raw, "clarity_level", "mental_clarity", "clarity", default=5)),
        physical_well_being=int(_value(raw, "physical_well_being", "physical", default=5)),
        sleep_hours=float(_value(raw, "sleep_hours", "sleep", default=7.0)),
        sleep_quality=str(_value(raw, "sleep_quality", default="Good")),
        focus_areas=_items(_value(raw, "focus_areas", "focus", default=[])),
        specific_focus=str(_value(raw, "specific_focus", "custom_focus", "focus_domain", default="")),
    )
    result = AneiraCognitiveIntelligenceEngine.synthesize(payload)
    mirror = result["daily_mirror"]
    grounding = result["grounding_affirmation"]
    # Preserve the existing persistence contract and readable historical record.
    # Stable identifiers for the existing save transaction; no legacy synthesis.
    identity = hashlib.sha256((payload.user_id + "|" + payload.entry_date).encode("utf-8")).hexdigest()[:20]
    return dict(result, mirror_id="ai-mirror-" + identity, grounding_id="ai-ground-" + identity,
                checkin_date=payload.entry_date, theme=result["primary_need"].lower().replace(" ", "_"),
                mirror_text=mirror, lead_in="Grounding Affirmation",
                grounding_text=grounding,
                full_text=mirror + "\n\nGrounding Affirmation\n" + grounding,
                affirmation_version=3)


_JS_RENDER_V3 = r"""/* ANEIRA_AFFIRMATION_V2_RENDER: compatible renderer contract. ANEIRA_AFFIRMATION_V3_RENDER */
function renderAffirmation(raw){
  const el=$('affirmation');
  let mirror='',grounding='',value='';
  if(raw && typeof raw==='object'){
    mirror=String(raw.daily_mirror||raw.mirror_text||'').trim();
    grounding=String(raw.grounding_affirmation||raw.grounding_text||'').trim();
    value=String(raw.full_text||raw.affirmation||'').trim();
  }else{value=String(raw||'').trim();}
  if(!mirror||!grounding){
    const match=value.match(/^([\s\S]*?)\n\n(?:Grounding Affirmation|Ground in this affirmation for the day:|Carry this with you today:|Anchor your day with this:)\n([\s\S]*)$/i);
    if(match){mirror=match[1].trim();grounding=match[2].trim();}
  }
  el.replaceChildren();
  if(!mirror||!grounding){el.textContent=value;return;}
  for(const [label,body] of [['Daily Mirror',mirror],['Grounding Affirmation',grounding]]){
    const header=document.createElement('strong');
    header.className='aneira-v2-label';header.textContent=label;
    const paragraph=document.createElement('span');
    paragraph.className='aneira-v2-text';paragraph.textContent=body;
    el.append(header,paragraph);
  }
}
"""


def _prepare_renderer(root: Path):
    from aneira_repair3 import JS_SHA256
    path = Path(root) / "dashboard" / "daily_checkin.js"
    script = path.read_text(encoding="utf-8")
    if "ANEIRA_AFFIRMATION_V3_RENDER" in script:
        return path, script
    if hashlib.sha256(script.encode("utf-8")).hexdigest() != JS_SHA256:
        raise RuntimeError("Daily Check-In JavaScript baseline changed.")
    anchor = "function fill(record){"
    if script.count(anchor) != 1:
        raise RuntimeError("Daily Check-In fill renderer changed.")
    script = script.replace(anchor, _JS_RENDER_V3 + anchor, 1)
    for old, new in (
        ("$('affirmation').textContent=record.affirmation;", "renderAffirmation(record.daily_mirror && record.grounding_affirmation ? record : record.affirmation);"),
        ("$('affirmation').textContent=data.affirmation;", "renderAffirmation(data.daily_mirror && data.grounding_affirmation ? data : data.affirmation);"),
    ):
        if script.count(old) != 1:
            raise RuntimeError("Daily Check-In affirmation rendering contract changed.")
        script = script.replace(old, new, 1)
    # The browser must handle HTTP failures before attempting JSON parsing.
    old_parser = "const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check-in could not be saved');"
    new_parser = """let data;try{data=await r.json();}catch(parseError){throw Error(r.ok?'Invalid check-in response.':'Check-in could not be saved (HTTP '+r.status+').');}if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check-in could not be saved');if(!data||typeof data!=='object')throw Error('Invalid check-in response.');"""
    if script.count(old_parser) != 1:
        raise RuntimeError("Daily Check-In submit parser contract changed.")
    script = script.replace(old_parser, new_parser, 1)
    return path, script


def install_checkin_freehand_affirmation(root: Path) -> None:
    """Install one compose function into the generated runtime, without reading the bundle."""
    target = Path(root) / "dashboard" / "affirmation_intelligence.py"
    original = target.read_text(encoding="utf-8")
    if MARKER in original:
        return
    tree = ast.parse(original)
    definitions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "compose_daily"]
    if len(definitions) != 1:
        raise RuntimeError("Daily Check-In compose_daily baseline changed.")
    definition = definitions[0]
    if [a.arg for a in definition.args.args] != ["member", "checkin", "day"]:
        raise RuntimeError("Daily Check-In compose_daily signature changed.")
    lines = original.splitlines(keepends=True)
    start = min([definition.lineno] + [d.lineno for d in definition.decorator_list]) - 1
    replacement = "# " + MARKER + "\nfrom aneira_checkin_freehand import compose_daily\n"
    modified = "".join(lines[:start]) + replacement + "".join(lines[definition.end_lineno:])
    ast.parse(modified)
    js_path, script = _prepare_renderer(root)
    target.write_text(modified, encoding="utf-8")
    js_path.write_text(script, encoding="utf-8")
