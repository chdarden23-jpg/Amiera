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

MARKER = "ANEIRA_CHECKIN_COGNITIVE_ENGINE_V4"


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
    MAX_AFFIRMATION_CHARS = 105
    MAX_MIRROR_CHARS = 190

    MOOD_NEED_INFERENCE: Dict[str, str] = {
        "anxious": "Nervous System Reset", "stressed": "Nervous System Reset",
        "overwhelmed": "Nervous System Reset", "tense": "Nervous System Reset",
        "tired": "Relief", "drained": "Relief", "exhausted": "Relief",
        "focused": "Momentum", "motivated": "Momentum", "driven": "Momentum",
        "confident": "Decisiveness", "calm": "Grounding", "peaceful": "Grounding",
        "grateful": "Grounding", "happy": "Grounding", "hopeful": "Focus",
        "excited": "Focus",
    }

    NEED_AFFIRMATIONS: Dict[str, str] = {
        "Mental Clarity": "My mind is clear and steady as I focus on {anchor}.",
        "Hard Boundary": "I protect my peace with calm boundaries while honoring {anchor}.",
        "Nervous System Reset": "I slow my breath, release tension, and ground myself for {anchor}.",
        "Momentum": "One deliberate step at a time carries me steadily toward {anchor}.",
        "Decisiveness": "I trust my clarity and move deliberately toward {anchor}.",
        "Relief": "I give myself permission to exhale and step lightly into {anchor}.",
        "Grounding": "My calm focus today supports {anchor}.",
        "Focus": "I anchor my energy on one clear priority as I move toward {anchor}.",
    }

    @staticmethod
    def _clean(text: str) -> str:
        if not text:
            return ""
        ascii_only = re.sub(r"[^\x20-\x7E]", " ", str(text))
        return re.sub(r"\s+", " ", ascii_only).strip().rstrip(".!? ")

    @classmethod
    def _first_person_anchor(cls, raw_text: str) -> str:
        text = cls._clean(raw_text)
        if not text:
            return "what matters most today"
        text = re.sub(
            r"^(the\s+feeling\s+after|i\s+am\s+looking\s+forward\s+to|"
            r"i'm\s+looking\s+forward\s+to|looking\s+forward\s+to|"
            r"i\s+want\s+to|getting\s+to|to)\s+", "", text, flags=re.IGNORECASE,
        )
        text = re.sub(r"\byour\b", "my", text, flags=re.IGNORECASE)
        text = re.sub(r"\byou\b", "I", text, flags=re.IGNORECASE)
        # Keep user-entered punctuation from creating extra sentences.
        text = re.split(r"[.!?](?:\s|$)", text, maxsplit=1)[0]
        if len(text) > 54:
            return "what matters most today"  # Recompose rather than cut a phrase.
        return (text[0].lower() + text[1:]) if text else "what matters most today"

    @classmethod
    def _second_person_phrase(cls, raw_text: str) -> str:
        text = cls._clean(raw_text)
        if not text:
            return ""
        text = re.sub(
            r"^(the\s+feeling\s+after|feeling\s+after|i\s+am|i'm|im|"
            r"i\s+feel|feeling|just|really|looking\s+forward\s+to)\s+",
            "", text, flags=re.IGNORECASE,
        )
        for pattern, repl in [
            (r"\bI'm\b", "you are"), (r"\bI am\b", "you are"),
            (r"\bI\b", "you"), (r"\bmy\b", "your"), (r"\bme\b", "you"),
        ]:
            text = re.sub(pattern, repl, text, flags=re.IGNORECASE)
        text = re.split(r"[.!?](?:\s|$)", text, maxsplit=1)[0]
        if len(text) > 58:
            return ""  # Use the existing complete alternative sentence.
        return (text[0].lower() + text[1:]) if text else ""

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
    def extract_homepage_affirmation(cls, stored_text: str) -> str:
        if not stored_text:
            return ""
        text = str(stored_text).strip()
        match = re.search(r"(?:Grounding\s+Affirmation\s*:?|Ground in this affirmation for the day:|Carry this with you today:|Anchor your day with this:)\s*(.+)$", text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            text = match.group(1).strip()
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        single = sentences[-1] if len(sentences) > 1 and len(sentences[-1]) <= cls.MAX_AFFIRMATION_CHARS else (sentences[0] if sentences else text)
        if len(single) > cls.MAX_AFFIRMATION_CHARS:
            return text  # Do not manufacture a sentence from a truncated stored record.
        return single

    @classmethod
    def synthesize(cls, data: FullCheckInPayload) -> Dict[str, Any]:
        moods = [cls._clean(m).lower() for m in data.moods if m and m.strip()]
        primary_need = cls._infer_need(data)
        anchor = cls._first_person_anchor(data.looking_forward_to)
        forward_phrase = cls._second_person_phrase(data.looking_forward_to)
        specific = cls._clean(data.specific_focus).lower()
        focus_list = [cls._clean(f).lower() for f in data.focus_areas if f and f.strip()]
        focus_label = specific or (", ".join(focus_list[:2]) if focus_list else "")
        focus_label = re.split(r"[.!?](?:\s|$)", focus_label, maxsplit=1)[0]
        if len(moods) >= 2:
            mood_summary = f"{moods[0]} and {moods[1]}"
        elif len(moods) == 1:
            mood_summary = moods[0]
        else:
            mood_summary = "grounded"
        if data.clarity_level >= 7 and data.stress_level >= 6:
            state_phrase = "sharp mental clarity alongside active tension"
        elif data.clarity_level >= 7:
            state_phrase = "steady clarity and balanced energy"
        elif data.stress_level >= 6:
            state_phrase = "heightened stress that calls for a measured pace"
        else:
            state_phrase = "a calm, measured rhythm"
        focus_tail = f" across {focus_label}" if focus_label else ""
        need = primary_need.lower()
        if len(need) > 35 or re.search(r"[.!?]", need):
            need = "what you need today"
        s1 = f"You are meeting today with {mood_summary} energy and {state_phrase}{focus_tail}."
        if forward_phrase:
            s2 = f"Centering on {need} while looking ahead to {forward_phrase} keeps your day anchored."
        else:
            s2 = f"Centering on {need}, one clear priority at a time, keeps your momentum steady."
        daily_mirror = f"{s1} {s2}"
        if len(daily_mirror) > cls.MAX_MIRROR_CHARS:
            daily_mirror = f"{s1} Honoring {need} today keeps your energy steady and protected."
        # Enforce the actual hard cap without cutting a sentence or a word.
        if len(daily_mirror) > cls.MAX_MIRROR_CHARS:
            s1 = f"You are meeting today with {mood_summary} energy and {state_phrase}."
            s2 = f"Honoring {need} today keeps your energy steady."
            daily_mirror = f"{s1} {s2}"
        if len(daily_mirror) > cls.MAX_MIRROR_CHARS or re.search(r"[.!?]", mood_summary):
            daily_mirror = f"You are moving through today with {state_phrase}. Honoring {need} keeps your priorities clear."
        template = cls.NEED_AFFIRMATIONS.get(primary_need, "My calm focus today supports {anchor}.")
        affirmation = template.format(anchor=anchor)
        if len(affirmation) > cls.MAX_AFFIRMATION_CHARS or len(re.findall(r"[.!?]", affirmation)) != 1:
            affirmation = template.format(anchor="what matters most today")
        if len(affirmation) > cls.MAX_AFFIRMATION_CHARS:
            affirmation = "My calm focus today supports what matters most today."
        return {
            "ok": True, "daily_mirror": daily_mirror,
            "grounding_affirmation": affirmation, "affirmation": affirmation,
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
    return dict(result, affirmation=grounding, grounding_affirmation=grounding, mirror_id="ai-mirror-" + identity, grounding_id="ai-ground-" + identity,
                checkin_date=payload.entry_date, theme=result["primary_need"].lower().replace(" ", "_"),
                mirror_text=mirror, lead_in="Grounding Affirmation",
                grounding_text=grounding,
                full_text=mirror + "\n\nGrounding Affirmation\n" + grounding,
                affirmation_version=4)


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
/* Fit only the live text inside its existing artwork rectangles. The approved
   tablet font, color, weight and composition are unchanged wherever they fit. */
(()=>{
  const result=document.getElementById('result');
  if(!result)return;
  function fitMirrorCopy(){
    if(result.hidden||!result.getBoundingClientRect().width)return;
    const root=result.querySelector('#affirmation');
    if(!root)return;
    const paragraphs=[...root.querySelectorAll('.aneira-v2-text')];
    for(const node of paragraphs.length?paragraphs:[root]){
      node.style.removeProperty('font-size');
      const natural=parseFloat(getComputedStyle(node).fontSize);
      if(!Number.isFinite(natural)||!node.clientHeight)continue;
      const fits=()=>node.scrollHeight<=node.clientHeight+1&&node.scrollWidth<=node.clientWidth+1;
      if(fits())continue;
      let lo=Math.min(natural,10.5), hi=natural;
      node.style.setProperty('font-size',lo+'px','important');
      if(!fits())continue; // historical oversized entries retain native scroll access
      for(let i=0;i<10;i++){
        const mid=(lo+hi)/2;
        node.style.setProperty('font-size',mid+'px','important');
        if(fits())lo=mid;else hi=mid;
      }
      node.style.setProperty('font-size',Math.floor(lo*100)/100+'px','important');
    }
  }
  new MutationObserver(fitMirrorCopy).observe(result,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden']});
  new ResizeObserver(fitMirrorCopy).observe(result);
  document.fonts.ready.then(fitMirrorCopy);
  window.addEventListener('resize',fitMirrorCopy);
  fitMirrorCopy();
})();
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
    # Match the real 1..10 slider range; update after reopening saved values.
    script = script.replace("(Number(slider.value)*10)+'%'", "((Number(slider.value)-Number(slider.min))/(Number(slider.max)-Number(slider.min))*100)+'%'")
    script = script.replace("$(id+'-out').textContent=record[id]+'/10';", "$(id+'-out').textContent=record[id]+'/10';$(id).dispatchEvent(new Event('input'));")
    return path, script


def _prepare_persistence(root: Path):
    """Adapt only the two Daily Check-In functions; preserve the existing transaction."""
    router = Path(root) / "dashboard" / "router.py"
    source = router.read_text(encoding="utf-8")
    tree = ast.parse(source)
    targets = {"_save_checkin_and_affirmation", "universal_checkin_save"}
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in targets]
    if {n.name for n in functions} != targets:
        raise RuntimeError("Daily Check-In persistence contract changed.")
    class SeparateFields(ast.NodeTransformer):
        def __init__(self, affirmation_name):
            self.affirmation_name = affirmation_name

        def visit_Dict(self, node):
            self.generic_visit(node)
            for i, key in enumerate(node.keys):
                if isinstance(key, ast.Constant) and key.value == "affirmation":
                    value = node.values[i]
                    if "full_text" in ast.unparse(value):
                        node.values[i] = ast.parse(self.affirmation_name + "['grounding_affirmation']", mode="eval").body
                        existing = {k.value for k in node.keys if isinstance(k, ast.Constant)}
                        for name in ("daily_mirror", "grounding_affirmation"):
                            if name not in existing:
                                node.keys.append(ast.Constant(name))
                                node.values.append(ast.parse(self.affirmation_name + "[" + repr(name) + "]", mode="eval").body)
            return node
    lines = source.splitlines(keepends=True)
    for node in sorted(functions, key=lambda n: n.lineno, reverse=True):
        affirmation_name = "affirmation"
        if node.name == "_save_checkin_and_affirmation":
            args = [arg.arg for arg in node.args.posonlyargs + node.args.args]
            if len(args) < 6:
                raise RuntimeError("Daily Check-In transaction parameter count changed.")
            # Existing caller passes user, record ID, check-in record, generated
            # affirmation, date and timestamp. Bind to actual declared parameter names.
            record_name, affirmation_name = args[2:4]
            insertion = ast.parse(
                f"{record_name} = dict({record_name}, affirmation={affirmation_name}['grounding_affirmation'], "
                f"daily_mirror={affirmation_name}['daily_mirror'], grounding_affirmation={affirmation_name}['grounding_affirmation'])"
            ).body[0]
            at = 1 if ast.get_docstring(node) is not None else 0
            node.body.insert(at, insertion)
        node = SeparateFields(affirmation_name).visit(node)
        node.decorator_list = []
        ast.fix_missing_locations(node)
        lines[node.lineno-1:node.end_lineno] = [ast.unparse(node) + "\n"]
    modified = "".join(lines)
    ast.parse(modified)
    return router, modified


_HOME_AFFIRMATION_RENDER = r"""
/* ANEIRA_HOME_AFFIRMATION_TEXT_ONLY_V4 — no layout or navigation changes. */
(()=>{
 const marker=/(?:Grounding\s+Affirmation\s*:?|Ground in this affirmation for the day:|Carry this with you today:|Anchor your day with this:)\s*([\s\S]+)$/i;
 function extractHomepageAffirmation(raw){
   let text=String(raw||'').trim();
   const match=text.match(marker);
   if(match)text=match[1].trim();
   const sentences=text.split(/(?<=[.!?])\s+/).filter(Boolean);
   let single=sentences.length>1&&sentences[sentences.length-1].length<=105?sentences[sentences.length-1]:(sentences[0]||text);
   if(single.length>105){const segment=single.slice(0,104);single=(segment.lastIndexOf(' ')>0?segment.slice(0,segment.lastIndexOf(' ')):segment).replace(/[,;: ]+$/,'')+'.';}
   return single;
 }
 function normalizeCrown(){
   const title=[...document.querySelectorAll('h1,h2,h3,h4,h5,span,strong,p,div')].find(el=>!el.children.length&&el.textContent.trim().toLowerCase()==='your daily affirmation');
   if(!title)return;
   let scope=title.parentElement;
   for(let depth=0;scope&&depth<4;depth++,scope=scope.parentElement){
     if(scope===document.body||scope.matches('main,#tools,#hubs'))break;
     const nodes=[...scope.querySelectorAll('p,span,div,blockquote')].filter(el=>el!==title&&!el.children.length&&el.textContent.trim());
     const marked=nodes.filter(el=>marker.test(el.textContent));
     if(marked.length===1){const el=marked[0],next=extractHomepageAffirmation(el.textContent);if(next!==el.textContent.trim())el.textContent=next;return;}
     const named=nodes.filter(el=>/(?:affirmation[-_ ]?(?:text|copy|value|body)|(?:daily|today)[-_ ]?affirmation|affirmation$)/i.test(el.id+' '+el.className)&&el.textContent.trim().length>105&&/^(?:I\b|My\b|One deliberate\b)/i.test(el.textContent.trim()));
     if(named.length===1){const el=named[0],next=extractHomepageAffirmation(el.textContent);if(next!==el.textContent.trim())el.textContent=next;return;}
   }
 }
 function start(){normalizeCrown();new MutationObserver(normalizeCrown).observe(document.body,{childList:true,subtree:true,characterData:true});}
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
"""


def _prepare_home_affirmation(root: Path):
    path = Path(root) / "dashboard" / "member_home.js"
    script = path.read_text(encoding="utf-8")
    if "ANEIRA_HOME_AFFIRMATION_TEXT_ONLY_V4" not in script:
        script += "\n" + _HOME_AFFIRMATION_RENDER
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
    router, router_source = _prepare_persistence(root)
    home_path, home_script = _prepare_home_affirmation(root)
    target.write_text(modified, encoding="utf-8")
    js_path.write_text(script, encoding="utf-8")
    router.write_text(router_source, encoding="utf-8")
    home_path.write_text(home_script, encoding="utf-8")
