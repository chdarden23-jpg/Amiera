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
.rumination-tool-nav :is(a,button) {
  box-sizing:border-box; display:flex; align-items:center; justify-content:center;
  text-align:center; overflow-wrap:anywhere; padding:8px 5px; min-width:0; min-height:44px;
  border:1px solid transparent; border-radius:14px; text-decoration:none;
  background:transparent; cursor:pointer;
  color:#efd9c0; font:600 clamp(12px,3.65vw,16px)/1.18 Georgia,serif;
}
.rumination-tool-nav a[aria-current=page],.rumination-tool-nav button[aria-expanded=true] {
  color:#fff5e7; border-color:#d5ab72;
  background:linear-gradient(145deg,#58315f,#3d1b48);
}
.rumination-tool-nav :is(a,button):focus-visible,.rumination-reality-next:focus-visible {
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
#briefing:not([open]) {display:none}
#briefing {width:100%;height:100%;max-width:none;max-height:none;margin:0;border:0}
#briefing .briefing {max-height:min(100%,950px)}
#briefing .briefing-actions {position:static;background:none;margin:0}
#briefingCancel {display:block;margin:8px auto 0;min-height:44px}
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

/* ANEIRA Rumination luxury finish — scoped to the Hub, warning and Shuffle only.
   Static metallic sheen, not competing motion during the cognitive exercise. */
@font-face {
  font-family:"ANEIRA Rumination Garamond";
  src:url("/rumination-assets/rumination-garamond.woff2") format("woff2");
  font-weight:600; font-style:normal; font-display:swap;
}
body:has(#panel-shuffle) {
  --rumination-serif:"ANEIRA Rumination Garamond","Cormorant Garamond",Garamond,Georgia,serif;
  --rumination-gold:#e5bf75;
  --rumination-cream:#faf8f5;
  background:radial-gradient(ellipse at 50% 6%,rgba(110,34,126,.28),transparent 65%),
    radial-gradient(ellipse at 75% 67%,rgba(197,160,89,.07),transparent 55%),
    linear-gradient(155deg,#1a0727,#290c38 60%,#1a0727)!important;
  color:var(--rumination-cream);
}
body:has(#panel-shuffle) :is(h1,h2,h3,.eyebrow,.brief-stage strong,.notice-row strong) {
  font-family:var(--rumination-serif); font-weight:600; color:var(--rumination-gold);
}
body:has(#panel-shuffle) .hero h1 {
  font-size:clamp(34px,7.5vw,56px); line-height:1.04; letter-spacing:.015em;
  text-shadow:0 2px 18px #e5bf7526;
}
body:has(#panel-shuffle) .hero .eyebrow {letter-spacing:.13em}
body:has(#panel-shuffle) .hero p:not(.eyebrow) {color:#f5e9ef;line-height:1.45}
body:has(#panel-shuffle) .rumination-tool-nav {
  gap:10px; padding:0; border:0; background:none; box-shadow:none;
  margin:12px auto 16px; width:min(100%,620px);
}
body:has(#panel-shuffle) .rumination-tool-nav :is(a,button) {
  min-height:66px; padding:10px 8px; border:1px solid #c5a059aa; border-radius:19px;
  font:600 clamp(19px,4.5vw,26px)/1.06 var(--rumination-serif);
  color:#fff1e8; background:radial-gradient(ellipse at 24% 0,#e5bf7518,transparent 65%),
    linear-gradient(145deg,#4b214b,#2b1039 83%);
  box-shadow:inset 0 1px #ffe6a444,inset 0 0 0 3px #e5bf7510,0 7px 18px #12051d88;
}
body:has(#panel-shuffle) .rumination-tool-nav button[aria-expanded=true] {
  border-color:#e5bf75; background:linear-gradient(145deg,#623651,#3c1947);
  box-shadow:inset 0 0 0 3px #e5bf751a,0 5px 18px #e5bf7526;
}
body:has(#panel-shuffle) #briefing .briefing,
body:has(#panel-shuffle) #panel-shuffle :is(.vault-controls,.audio-controls,.closure) {
  border:1px solid #c5a059a0!important; border-radius:24px;
  background:radial-gradient(ellipse at 18% 0,#e5bf7519,transparent 63%),
    linear-gradient(150deg,#3b1947,#24102f 88%)!important;
  box-shadow:inset 0 1px #ffe6a433,inset 0 0 0 4px #e5bf7510,0 12px 28px #10031b88!important;
}
body:has(#panel-shuffle) #briefing .briefing {
  max-width:760px; scrollbar-color:#c5a059 #24102f;
  padding:clamp(16px,3.3vw,30px); box-sizing:border-box;
}
body:has(#panel-shuffle) #briefing h2 {font-size:clamp(32px,7vw,48px);line-height:1.08}
body:has(#panel-shuffle) #briefing h3 {font-size:clamp(21px,4.5vw,28px)!important;line-height:1.13}
body:has(#panel-shuffle) #briefing :is(.notice-row,.brief-stage,.briefing-instruction) {
  border:1px solid #c5a05970!important; border-radius:17px;
  background:linear-gradient(125deg,#58304f77,#2c133bce)!important;
  box-shadow:inset 0 1px #ffe6a41f,0 5px 13px #13051e55!important;
  color:#faf8f5; overflow-wrap:anywhere;
}
body:has(#panel-shuffle) #briefing .notice-row strong {font-size:clamp(19px,4.2vw,24px)}
body:has(#panel-shuffle) #briefing .briefing-instruction {line-height:1.45}
body:has(#panel-shuffle) #panel-shuffle .shuffle-command {
  color:#ffe6b4; font-family:var(--rumination-serif); font-size:clamp(20px,4.7vw,26px);
  line-height:1.22; padding:9px 13px; border-block:1px solid #c5a05955;
  background:radial-gradient(ellipse at 50% 0,#c5a05916,transparent 80%);
  text-shadow:none;
}
body:has(#panel-shuffle) #panel-shuffle .vault-controls {
  padding:clamp(10px,2.7vw,19px); box-sizing:border-box; max-width:100%;
}
body:has(#panel-shuffle) #panel-shuffle :is(.vault-word,.vault-word>span) {
  font-family:var(--rumination-serif); color:#fff1e8;
}
body:has(#panel-shuffle) :is(#briefing,#panel-shuffle) :is(.gold-button,.outline-button,.duration button) {
  font-family:var(--rumination-serif); font-weight:600; font-size:clamp(17px,3.8vw,21px);
  line-height:1.08; min-height:44px;
}
body:has(#panel-shuffle) :is(#briefing,#panel-shuffle) .gold-button {
  background:linear-gradient(155deg,#fff0b3,#e9b64b 56%,#c28a29)!important;
  color:#241027!important; border-color:#ffe6a4!important;
  box-shadow:inset 0 1px #fff6d9,0 5px 15px #10031b66!important;
}
body:has(#panel-shuffle) #panel-shuffle .vault-ring.inner {
  border-color:#e5bf75; box-shadow:0 0 20px #e5bf7540,inset 0 0 17px #e5bf7520;
}
body:has(#panel-shuffle) #briefingCancel {font-family:var(--rumination-serif);font-size:19px;color:#f6dfb8}
@media(max-width:540px) {
  body:has(#panel-shuffle) .rumination-tool-nav {gap:8px;margin:8px auto 12px}
  body:has(#panel-shuffle) .rumination-tool-nav :is(a,button) {min-height:58px;padding:8px 5px}
  body:has(#panel-shuffle) #briefing .briefing {padding:15px; border-radius:20px;max-width:100%}
  body:has(#panel-shuffle) #briefing :is(.notice-row,.brief-stage,.briefing-instruction) {padding:10px 12px}
  body:has(#panel-shuffle) #panel-shuffle .vault-controls {border-radius:20px;padding:10px}
  body:has(#panel-shuffle) #panel-shuffle .shuffle-command {margin:4px auto 10px;padding:7px 6px}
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
           '<button type="button" id="protocolOpen" aria-haspopup="dialog" aria-controls="briefing" aria-expanded="false">Cognitive Shuffle</button>'
           f'<a href="{REALITY}">Emotion vs. Logic</a></nav>')
    html = _pattern(html,r'<nav class="tabs" aria-label="Rumination tools">.*?</nav>',nav)
    html = _pattern(html,r'<section class="tool-panel reflection-panel" id="panel-reflection" hidden>.*?</section>\s*(?=<div class="status" id="status")',"")
    html = _pattern(html,r'<button id="unpack" class="outline-button">.*?</button>',
                    f'<a class="outline-button rumination-reality-next" href="{REALITY}">EMOTION VS. LOGIC</a>')
    html = _pattern(html,r'{% block topbar %}.*?{% endblock %}',"")
    html = _once(html,'id="panel-shuffle">','id="panel-shuffle" hidden>')
    html = _pattern(html,r'<div class="brief-stage"><strong>02 · Guided Reflection</strong>.*?</div>',"")
    html = _pattern(html,r'<div class="briefing-backdrop" id="briefing">.*?</div>\s*{% endblock %}',
                    lambda m: m.group(0).replace(
                        '<div class="briefing-backdrop" id="briefing">',
                        '<dialog class="briefing-backdrop" id="briefing" aria-labelledby="briefingTitle">',1
                    ).replace(
                        'class="briefing" role="dialog" aria-modal="true" aria-labelledby="briefingTitle"',
                        'class="briefing"',1
                    ).replace(
                        'RUMINATION HUB · CLINICAL LOOP INTERRUPTION','COGNITIVE SHUFFLE',1
                    ).replace(
                        'id="briefingTitle">Protocol Briefing','id="briefingTitle" tabindex="-1" autofocus>Before You Begin',1
                    ).replace(
                        'ENTER RUMINATION HUB <span aria-hidden="true">→</span></button>',
                        'Enter Cognitive Shuffle</button><button type="button" class="text-button" id="briefingCancel">Back to Rumination Hub</button>',1
                    ).replace('</div>\n{% endblock %}','</dialog>\n{% endblock %}',1))
    js = controller.read_text(encoding="utf-8")
    start = js.index("function showTab(name)")
    end = js.index("function displayTime",start)
    js = js[:start]+"""
const briefing=$('briefing'), shuffle=$('protocolOpen'), panel=$('panel-shuffle');
function openShuffleBriefing(){
 if(briefing.open)return;
 briefing.showModal();
 $('briefingTitle').focus({preventScroll:true});
 briefing.querySelector('.briefing').scrollTop=0;
}
shuffle.addEventListener('click',openShuffleBriefing);
$('briefingCancel').addEventListener('click',()=>briefing.close());
briefing.addEventListener('close',()=>{
 if(panel.hidden)shuffle.focus();
 else if(!$('vaultStart').disabled)$('vaultStart').focus();
});
$('briefingEnter').addEventListener('click',()=>{
 panel.hidden=false;
 shuffle.setAttribute('aria-expanded','true');
 briefing.close();
 if(!$('vaultStart').disabled)$('vaultStart').focus();
 prefetchObjects();
});
if(location.hash==='#cognitive-shuffle'){
 history.replaceState(history.state,'',location.pathname+location.search);
 openShuffleBriefing();
}
"""+js[end:]
    js = _once(js,"\nprefetchObjects();\n","\n")
    start = js.index("$('unpack').addEventListener")
    end = js.index("document.addEventListener('visibilitychange'",start)
    js = js[:start]+js[end:]
    assert "reflection/" not in js and "Guided Reflection" not in html

    template.write_text(html,encoding="utf-8")
    controller.write_text(js,encoding="utf-8")
    # Reuse the locally bundled Garamond face; no remote font requests.
    garamond = Path(__file__).resolve().parent / "static" / "fonts" / "checkin" / "cormorant-garamond-600.woff2"
    if garamond.is_file():
        (vault / "static" / "rumination-garamond.woff2").write_bytes(garamond.read_bytes())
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
