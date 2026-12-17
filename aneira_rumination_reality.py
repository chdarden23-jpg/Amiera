"""Move the existing Reality Check into Rumination without cloning its engine."""
from pathlib import Path
import re

HUB = "/rumination-hub"
REALITY = HUB + "/emotion-vs-logic"

NAV_CSS = """
.rumination-tool-nav {
  box-sizing:border-box; display:grid; grid-template-columns:repeat(2,minmax(0,1fr));
  align-items:stretch; gap:6px; width:min(100%,570px); max-width:100%;
  margin:0 auto 12px; padding:4px; border:1px solid #b68d6a;
  border-radius:19px; background:linear-gradient(130deg,#301335,#241029);
}
.rumination-tool-nav a {
  box-sizing:border-box; display:flex; align-items:center; justify-content:center;
  text-align:center; overflow-wrap:anywhere; padding:8px 5px; min-width:0; min-height:44px;
  border:1px solid transparent; border-radius:14px; text-decoration:none;
  color:#efd9c0; font:600 clamp(12px,3.65vw,16px)/1.18 Georgia,serif;
}
.rumination-tool-nav a[aria-current=page] {
  color:#fff5e7; border-color:#d5ab72;
  background:linear-gradient(145deg,#58315f,#3d1b48);
}
.rumination-tool-nav a:focus-visible,.rumination-reality-next:focus-visible {
  outline:2px solid #ffe7b3; outline-offset:1px;
}
.rumination-reality-next {
  box-sizing:border-box; display:inline-flex; align-items:center; justify-content:center;
  min-height:44px; text-decoration:none; text-align:center;
}
.rumination-reality-context {
  padding:6px max(12px,4%); margin:0 auto; width:100%; box-sizing:border-box;
  background:linear-gradient(145deg,#2c0c32,#210326);
}
.rumination-reality-context .rumination-tool-nav {margin-bottom:0}
.rumination-reality-label {
  color:#e6ca9e; font:600 11px/1.4 Georgia,serif;
  letter-spacing:.13em; text-align:center; margin:1px 0 5px;
}
@media(max-width:540px) {
  body:has(#panel-shuffle)>main {padding:8px 0 calc(16px + env(safe-area-inset-bottom,0px));}
  body:has(#panel-shuffle) .hero.hero-tight {padding:9px 0 8px;margin:0 auto 8px;}
  body:has(#panel-shuffle) .hero.hero-tight h1 {margin:3px 0 0;}
  body:has(#panel-shuffle) .hero.hero-tight .eyebrow {margin:0;}
  #panel-shuffle {min-width:0}
  #panel-shuffle .vault-stage {width:min(100%,68vw,320px); max-width:100%; }
  #panel-shuffle .vault-controls {width:100%; min-width:0;box-sizing:border-box}
  #panel-shuffle .control-actions button,
  #panel-shuffle .control-actions a,
  #panel-shuffle .duration button {min-height:44px; min-width:0; white-space:normal}
  #panel-shuffle .control-actions {flex-wrap:wrap}
  #panel-shuffle .shuffle-command {overflow-wrap:anywhere;margin-bottom:12px;}
  .rumination-reality-context {padding:6px max(10px,3%)}
}
@media(max-width:360px),(max-width:540px) and (max-height:720px) {
  #panel-shuffle .vault-stage {width:min(100%,60vw)}
}
"""

def _once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError("Unexpected Rumination anchor: " + old[:90])
    return source.replace(old,new,1)

def _pattern(source, pattern, new):
    output, count = re.subn(pattern,new,source,flags=re.S)
    if count != 1:
        raise RuntimeError("Unexpected Rumination markup: " + pattern[:90])
    return output

def install(extraction):
    vault = Path(extraction) / "aneira_golden_vault"
    template = vault / "templates" / "hub.html"
    controller = vault / "static" / "hub.js"
    css = vault / "static" / "vault.css"
    old_dashboard_shortcut = vault / "static" / "dashboard-card.js"
    html = template.read_text(encoding="utf-8")
    nav = ('<nav class="rumination-tool-nav" aria-label="Rumination Hub tools">'
           f'<a href="{HUB}" aria-current="page">Cognitive Shuffle</a>'
           f'<a href="{REALITY}">Emotion vs. Logic</a></nav>')
    html = _pattern(html,r'<nav class="tabs" aria-label="Rumination tools">.*?</nav>',nav)
    html = _pattern(html,r'<section class="tool-panel reflection-panel" id="panel-reflection" hidden>.*?</section>\s*(?=<div class="status" id="status")',"")
    html = _pattern(html,r'<button id="unpack" class="outline-button">.*?</button>',
                    f'<a class="outline-button rumination-reality-next" href="{REALITY}">EMOTION VS. LOGIC</a>')
    html = _pattern(html,r'<div class="brief-stage"><strong>02 · Guided Reflection</strong>.*?</div>',
                    '<div class="brief-stage"><strong>02 · Emotion vs. Logic</strong><span>Use Reality Check to separate what you feel from what the facts show.</span></div>')
    js = controller.read_text(encoding="utf-8")
    start = js.index("function showTab(name)")
    end = js.index("$('protocolOpen').addEventListener",start)
    js = js[:start]+js[end:]
    start = js.index("$('unpack').addEventListener")
    end = js.index("document.addEventListener('visibilitychange'",start)
    js = js[:start]+js[end:]
    assert "reflection/" not in js and "Guided Reflection" not in html

    template.write_text(html,encoding="utf-8")
    controller.write_text(js,encoding="utf-8")
    css.write_text(css.read_text(encoding="utf-8")+"\n"+NAV_CSS,encoding="utf-8")
    if old_dashboard_shortcut.exists():
        source = old_dashboard_shortcut.read_text(encoding="utf-8")
        if "installCard" in source and "/emotion-vs-logic" in source:
            old_dashboard_shortcut.write_text(
                "/* Reality Check is under Rumination Hub; no dashboard shortcut. */\n",
                encoding="utf-8",
            )



def update_home_description(runtime_root):
    dashboard = Path(runtime_root) / "dashboard"
    home = dashboard / "index.html"
    markup = home.read_text(encoding="utf-8")
    old = "Cognitive Shuffle &amp; Guided Reflection to interrupt overthinking and gain perspective."
    if old in markup:
        home.write_text(_once(markup,old,"Cognitive Shuffle &amp; Emotion vs. Logic to interrupt overthinking and gain perspective."),encoding="utf-8")
