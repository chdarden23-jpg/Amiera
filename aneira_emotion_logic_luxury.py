"""Surgical Emotion vs Logic luxury restoration and Gemini model repair."""
from pathlib import Path

MARKER = "ANEIRA_EMOTION_LOGIC_LUXURY_20261215"

LUXURY_CSS = r"""
/* ANEIRA_EMOTION_LOGIC_LUXURY_20261215 — scoped to Emotion vs Logic only */
.rumination-hub #rb-panel-logic .rb-logic-card{
  position:relative;isolation:isolate;overflow:hidden;
  border:1.5px solid #e3bd72;border-radius:23px;
  background:radial-gradient(ellipse at 50% 3%,rgba(255,225,156,.19),transparent 56%),
    radial-gradient(ellipse at 75% 43%,rgba(177,75,184,.30),transparent 70%),
    linear-gradient(155deg,#603880 0%,#482461 54%,#311742 100%);
  box-shadow:inset 0 1px rgba(255,241,204,.31),0 13px 36px rgba(57,21,76,.28);
  color:#fff7ed;
}
.rumination-hub #rb-panel-logic .rb-logic-card::before,
.rumination-hub #rb-panel-logic .rb-logic-card::after{
  content:"";position:absolute;inset:-80% 0 0;pointer-events:none;z-index:-1;
  background-image:radial-gradient(circle,rgba(255,243,193,.95) 0 1px,transparent 2.5px),
    radial-gradient(circle,rgba(248,201,108,.76) 0 1.3px,transparent 3px);
  background-size:73px 91px,117px 127px;
  background-position:14px 23px,54px 62px;
  opacity:.7;animation:aneira-logic-rise 18s linear infinite;
}
.rumination-hub #rb-panel-logic .rb-logic-card::after{
  opacity:.38;animation-duration:25s;animation-delay:-8s;
  background-position:42px 18px,9px 74px;
}
@keyframes aneira-logic-rise{from{transform:translateY(28%)}to{transform:translateY(-8%)}}
.rumination-hub #rb-panel-logic .rb-atelier-heading{
  position:relative;z-index:1;
  background:radial-gradient(ellipse at 50% 0,rgba(255,220,139,.18),transparent 80%),
    linear-gradient(160deg,rgba(110,56,146,.67),rgba(55,22,79,.54));
  border-bottom:1px solid rgba(247,213,140,.7);
  margin:-19px -18px 18px;padding:22px 19px 20px;
}
.rumination-hub #rb-panel-logic .rb-atelier-heading h2{
  color:#fff8ee;text-shadow:0 2px 15px rgba(255,222,156,.23);
  font:500 clamp(25px,6vw,31px)/1.15 Georgia,serif;
}
.rumination-hub #rb-panel-logic .rb-eyebrow,
.rumination-hub #rb-panel-logic .rb-logic-card label{color:#f8d991}
.rumination-hub #rb-panel-logic .rb-purpose{color:#f9ecf5;font-size:13px;line-height:1.55}
.rumination-hub #rb-panel-logic .rb-preview-strip{color:#f8e7fa}
.rumination-hub #rb-panel-logic .rb-preview-strip span{
  color:#fff6e9;border:1px solid rgba(248,213,142,.7);
  background:linear-gradient(160deg,rgba(125,71,153,.86),rgba(68,29,93,.92));
  border-radius:999px;padding:8px 12px;box-shadow:inset 0 1px rgba(255,239,197,.18);
}
.rumination-hub #rb-panel-logic .rb-preview-strip b{color:#f8d991}
.rumination-hub #rb-panel-logic #rb-thought{
  position:relative;z-index:1;
  background:rgba(255,249,241,.96);color:#351d48;
  border:1px solid #e9c782;border-radius:16px;
  box-shadow:inset 0 2px 10px rgba(75,36,91,.07),0 5px 20px rgba(29,8,43,.12);
}
.rumination-hub #rb-panel-logic #rb-analyze{
  position:relative;z-index:1;
  background:linear-gradient(180deg,#fff0bb 0%,#e9c779 55%,#c99c49 100%);
  color:#321947;border:1px solid #fff1bd;border-radius:999px;
  box-shadow:0 5px 22px rgba(238,196,111,.38),inset 0 2px rgba(255,255,238,.76);
  font-family:Georgia,serif;font-size:15px;
}
.rumination-hub #rb-panel-logic .rb-signal{
  background:linear-gradient(155deg,#f9ecf5,#efe0f4);border:1px solid #d9b5dc;
  border-left:4px solid #9c62ae;border-radius:17px;
  box-shadow:0 7px 20px rgba(56,25,77,.09);
}
.rumination-hub #rb-panel-logic .rb-reality{
  border:1px solid #dcb873;border-radius:19px;
  background:linear-gradient(155deg,#fffdf6,#fbf2e4);
  box-shadow:0 9px 25px rgba(58,29,78,.12);
}
.rumination-hub #rb-panel-logic .rb-anchor{
  border:1px solid #e6c17a;border-radius:18px;
  background:radial-gradient(ellipse at 40% 0,rgba(249,216,141,.19),transparent 74%),
    linear-gradient(155deg,#623783,#3b1c55);
  box-shadow:inset 0 1px rgba(255,238,196,.22),0 10px 28px rgba(56,24,79,.22);
}
.rumination-hub #rb-panel-logic .rb-actions button{
  border:1px solid #d9b36e;border-radius:999px;background:#fffaf0;
  color:#4d2b66;box-shadow:0 4px 14px rgba(63,26,85,.08);
}
@media(prefers-reduced-motion:reduce){
 .rumination-hub #rb-panel-logic .rb-logic-card::before,
 .rumination-hub #rb-panel-logic .rb-logic-card::after{animation:none}
}
"""

# Exact, validated source anchors; everything outside this model block remains unchanged.
LEGACY_GEMINI_BLOCK = """    model = os.environ.get('ANEIRA_JOURNAL_GEMINI_MODEL','gemini-3.5-flash-lite').strip()
    if model == 'gemini-2.5-flash-lite':
        model = 'gemini-3.5-flash-lite'
    if model not in ('gemini-3.5-flash-lite','gemini-3.1-flash-lite'):
        return None
    models = [model] + (['gemini-3.1-flash-lite'] if model == 'gemini-3.5-flash-lite' else [])
"""
CURRENT_GEMINI_BLOCK = """    configured = os.environ.get('ANEIRA_RUMINATION_GEMINI_MODEL', os.environ.get('ANEIRA_JOURNAL_GEMINI_MODEL', 'gemini-3.5-flash-lite')).strip()
    allowed = ('gemini-3.5-flash-lite','gemini-3.8-flash')
    model = configured if configured in allowed else 'gemini-3.5-flash-lite'
    models = [model] + [candidate for candidate in allowed if candidate != model]
"""

def install_emotion_logic_luxury(root: Path) -> None:
    root=Path(root)
    css_path=root/"dashboard/rumination_hub.css"
    py_path=root/"dashboard/rumination_hub.py"
    css=css_path.read_text(encoding="utf-8")
    py=py_path.read_text(encoding="utf-8")
    if MARKER not in css:
        assert ".rb-logic-card" in css and ".rb-atelier-heading" in css
        css_path.write_text(css+"\n"+LUXURY_CSS,encoding="utf-8")
    # The existing backend and encrypted persistence are retained. Repair only
    # the invalid model allowlist: use actual supported Gemini REST model IDs.
    # Strict, byte-for-byte patching of the one known model block only.
    if py.count(LEGACY_GEMINI_BLOCK) == 1 and py.count(CURRENT_GEMINI_BLOCK) == 0:
        py_path.write_text(py.replace(LEGACY_GEMINI_BLOCK, CURRENT_GEMINI_BLOCK, 1), encoding="utf-8")
    elif py.count(CURRENT_GEMINI_BLOCK) != 1 or py.count(LEGACY_GEMINI_BLOCK) != 0:
        raise RuntimeError("Rumination Gemini model source changed; refusing blind patch")
