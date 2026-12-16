"""ANEIRA IRONCLAD: functional standalone Emotion vs. Logic, independent of Rumination UI.

Uses the existing authenticated, encrypted, Gemini-backed analysis and Vault
endpoints. Does not change Rumination Hub HTML, JS, or styling.
"""
from pathlib import Path
import re

MARKER = "ANEIRA_STANDALONE_EMOTION_LOGIC_IRONCLAD_20261215"

PAGE = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#2b103d"><meta name="robots" content="noindex,nofollow,noarchive">
<title>Emotion vs. Logic | ANEIRA</title>
<link rel="stylesheet" href="/dashboard/emotion_logic_base.css">
<link rel="stylesheet" href="/dashboard/emotion_logic_standalone.css">
<script src="/dashboard/emotion_logic_standalone.js" defer></script>
</head>
<body class="emotion-logic-tool emotion-logic-standalone">
<div class="rb-shell">
<header class="el-top">
 <a class="el-back" href="/dashboard/" aria-label="Return to My ANEIRA">HOME</a>
 <strong class="el-wordmark"><span class="el-lotus" aria-hidden="true"><svg aria-hidden="true" viewBox="0 0 64 48" width="40" height="32" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linejoin="round"><path d="M32 42C16 31 21 15 32 3c11 12 16 28 0 39Z"/><path d="M31 42C12 40 5 27 8 14c12 3 20 13 23 28Z"/><path d="M33 42c19-2 26-15 23-28-12 3-20 13-23 28Z"/><path d="M32 42C17 47 8 44 2 34c13-4 23 0 30 8Z"/><path d="M32 42c15 5 24 2 30-8-13-4-23 0-30 8Z"/></svg></span>ANEIRA</strong>
</header>
<div class="el-rule" aria-hidden="true"></div>
<main id="rb-panel-logic">
<section class="rb-card rb-logic-card" aria-labelledby="el-title">
 <div class="rb-atelier-heading">
  <img class="el-approved-portrait" src="/static/emotion-logic/approved-portrait.webp" width="420" height="241" alt="ANEIRA smiling, with black curly hair and a red pullover hoodie" fetchpriority="high">
  <h1 id="el-title">Emotion vs. Logic</h1>
 </div>
 <form id="el-form">
  <label for="el-thought" class="el-visually-hidden">State the emotion and any background information</label>
  <textarea id="el-thought" required minlength="1" maxlength="20000" rows="6"
   placeholder="What thought do you need a reality Check on right now? Give me the thought and any important background information."></textarea>
  <button class="rb-primary el-submit" id="el-analyze" type="submit">Reality Check</button>
 </form>
</section>
<section id="el-output" class="rb-result" aria-label="Emotion versus logic analysis" hidden>
 <article class="rb-signal"><div class="rb-eyebrow">THE EMOTIONAL INTERPRETATION</div><p id="el-emotional-signal"></p></article>
 <article class="rb-card rb-reality"><div class="rb-eyebrow">OBJECTIVE LOGIC</div>
  <h2>What the information supports</h2><ol id="el-facts"></ol></article>
 <article class="rb-anchor"><div class="rb-eyebrow">LOGIC ANCHOR</div><p id="el-anchor"></p></article>
 <div class="rb-actions">
  <button class="rb-secondary" type="button" id="el-save">Save to Vault</button>
  <button class="rb-secondary" type="button" id="el-new">New Analysis</button>
 </div>
 <p class="el-source" id="el-source"></p>
</section>
<p id="el-status" class="el-status" role="status" aria-live="polite" hidden></p>
</main>
<footer class="el-footer">ANEIRA</footer>
</div>
</body></html>
"""

CSS = r"""
/* ANEIRA_STANDALONE_EMOTION_LOGIC_IRONCLAD_20261215
 * Existing approved Rumination Emotion vs. Logic luxury styles are imported;
 * only standalone shell and spacing are changed. */
html:has(.emotion-logic-standalone){background:#250e33!important}
body.emotion-logic-tool.emotion-logic-standalone{
  min-height:100svh;color:#f9e5c2;
  background:radial-gradient(ellipse 80% 52% at 55% 25%,#56296b 0%,#331641 60%,#200b2f 100%)!important;
}
.emotion-logic-standalone .rb-shell{
  box-sizing:border-box;width:min(100%,720px);max-width:720px;
  margin:0 auto;padding:10px clamp(13px,3vw,22px) calc(30px + env(safe-area-inset-bottom,0px));
}
.emotion-logic-standalone .el-top{
  display:flex;justify-content:space-between;align-items:center;min-height:52px;gap:14px;
}
.emotion-logic-standalone .el-back{
  display:flex;align-items:center;gap:7px;color:#ffe8b6;text-decoration:none;
  font:500 16px/1.1 Georgia,serif;
}
.emotion-logic-standalone .el-back:first-letter{font-size:25px}
.emotion-logic-standalone .el-wordmark{
  font:500 19px/1 Georgia,serif;letter-spacing:.16em;color:#f3d28e;
  text-shadow:0 0 17px rgba(247,209,128,.33);
}
.emotion-logic-standalone .el-rule{
  height:1px;margin:2px 0 17px;
  background:linear-gradient(90deg,transparent,#eec77e 40%,#f9dfaa 60%,transparent);
}
.emotion-logic-standalone #rb-panel-logic .rb-logic-card{padding:19px 18px 22px}
.emotion-logic-standalone #rb-panel-logic .rb-atelier-heading{
  text-align:center;margin:-19px -18px 19px;padding:22px 18px 23px;
}
.emotion-logic-standalone #rb-panel-logic #el-thought{
  position:relative;z-index:1;background:rgba(255,249,241,.98)!important;
  color:#351d48!important;border:1px solid #e9c782!important;border-radius:16px!important;
  box-shadow:inset 0 2px 10px rgba(75,36,91,.07),0 5px 20px rgba(29,8,43,.12)!important;
}
.emotion-logic-standalone #rb-panel-logic #el-analyze{
  position:relative;z-index:1;
  background:linear-gradient(180deg,#fff0bb 0%,#e9c779 55%,#c99c49 100%)!important;
  color:#321947!important;border:1px solid #fff1bd!important;border-radius:999px!important;
  box-shadow:0 5px 22px rgba(238,196,111,.38),inset 0 2px rgba(255,255,238,.76)!important;
  font:600 15px/1.2 Georgia,serif!important;
}
.emotion-logic-standalone #el-title{
  color:#fff8ed;margin:9px 0 0;
  font:italic 500 clamp(29px,6.7vw,42px)/1.18 Georgia,serif;
  text-shadow:0 1px 18px rgba(251,221,160,.35);
}
.emotion-logic-standalone .el-visually-hidden{
 position:absolute!important;height:1px!important;width:1px!important;
 overflow:hidden!important;clip:rect(0,0,0,0)!important;white-space:nowrap!important;
}
.emotion-logic-standalone #el-thought{
 min-height:190px;max-width:100%;resize:vertical;
 font:400 16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
}
.emotion-logic-standalone #el-thought::placeholder{color:#806b82;opacity:1}
.emotion-logic-standalone #rb-panel-logic .el-submit{
 margin-top:15px;min-height:51px;display:flex;align-items:center;justify-content:center;
}
.emotion-logic-standalone #rb-panel-logic .rb-result{gap:13px;margin-top:16px}
.emotion-logic-standalone #rb-panel-logic .rb-signal,
.emotion-logic-standalone #rb-panel-logic .rb-reality,
.emotion-logic-standalone #rb-panel-logic .rb-anchor{padding:17px 18px}
.emotion-logic-standalone #rb-panel-logic .rb-reality h2{
 font:500 clamp(21px,5vw,27px)/1.2 Georgia,serif;color:#482856;margin:6px 0 13px;
}
.emotion-logic-standalone .el-source{
 font-size:11px;color:#f4d4a0;text-align:center;margin:4px 0;
}
.emotion-logic-standalone .el-status{
 margin:15px 0;padding:12px 14px;border:1px solid #d9ae68;
 border-radius:13px;background:#4e245e;color:#fff5e1;font-size:13px;line-height:1.45;
}
.emotion-logic-standalone .el-footer{
 padding:24px 4px 0;display:flex;justify-content:space-between;gap:12px;
 color:#e7bf75;font:500 11px/1.4 Georgia,serif;letter-spacing:.13em;
}
.emotion-logic-standalone .el-footer span{font:400 9px/1.4 sans-serif;letter-spacing:.1em}
.emotion-logic-standalone button:focus-visible,
.emotion-logic-standalone textarea:focus-visible,
.emotion-logic-standalone a:focus-visible{
 outline:2px solid #ffe29c;outline-offset:3px;
}
@media(max-width:400px){
 .emotion-logic-standalone .rb-shell{padding-left:13px;padding-right:13px}
 .emotion-logic-standalone #rb-panel-logic .rb-logic-card{padding:16px 14px}
 .emotion-logic-standalone #rb-panel-logic .rb-atelier-heading{margin:-16px -14px 17px}
 .emotion-logic-standalone #el-thought{min-height:165px}
}
@media(prefers-reduced-motion:reduce){
 .emotion-logic-standalone *{animation-duration:.01ms!important}
}

/* Final ANEIRA sculpted antique-gold control and luminous smoked-plum glass. */
.emotion-logic-standalone #rb-panel-logic .rb-logic-card{
 background:radial-gradient(ellipse at 55% 0%,rgba(197,160,89,.17),transparent 68%),rgba(45,30,62,.72)!important;
 backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
 border:1px solid rgba(197,160,89,.55)!important;
 box-shadow:inset 0 1px 0 rgba(250,248,245,.14),0 12px 36px rgba(14,8,22,.55)!important;
}
body.emotion-logic-tool.emotion-logic-standalone{
 min-height:100dvh!important;
 background:radial-gradient(ellipse at 50% 12%,rgba(197,160,89,.15),transparent 65%),linear-gradient(140deg,#1D1229,#2D1E3E 55%,#3B2752)!important;
 color:#FAF8F5!important;
}
.emotion-logic-standalone #rb-panel-logic #el-analyze{
 border-radius:14px!important;
 background:linear-gradient(135deg,#DFC286 0%,#C5A059 55%,#A6823E 100%)!important;
 color:#2D1E3E!important;
 border:1px solid rgba(250,248,245,.38)!important;
 box-shadow:inset 0 1px 0 rgba(250,248,245,.56),0 8px 20px rgba(14,8,22,.36)!important;
 min-height:51px;
}
.emotion-logic-standalone #rb-panel-logic #el-thought{
 border-color:rgba(197,160,89,.76)!important;
}
.emotion-logic-standalone .el-footer{justify-content:center}
/* Approved Reality Check entry artwork and scoped visual presentation. */
@font-face{font-family:'ANEIRA Reality Cormorant';src:url('/static/emotion-logic/cormorant-garamond-600.woff2') format('woff2');font-weight:600;font-style:normal;font-display:swap;}
html:has(body.emotion-logic-standalone),body.emotion-logic-tool.emotion-logic-standalone{
 background:radial-gradient(ellipse at 73% 35%, rgba(110,34,126,.28), transparent 66%),linear-gradient(145deg,#1A0727,#290C38 60%,#1A0727)!important;
 color:#FAF8F5!important;
}
.emotion-logic-standalone .rb-shell{box-sizing:border-box;width:min(100%,620px)!important;max-width:620px!important;padding:0 0 calc(24px + env(safe-area-inset-bottom,0px))!important;margin:0 auto!important;}
.emotion-logic-standalone .el-top{padding:0 5.2%;min-height:clamp(48px,12.7vw,80px);background:linear-gradient(145deg,#26062E,#2D1E3E 60%,#1A0727);}
.emotion-logic-standalone .el-wordmark{order:-1;display:flex;align-items:center;gap:.42em;color:#FAF8F5;font:600 clamp(22px,5.2vw,35px)/1 'ANEIRA Reality Cormorant';letter-spacing:.12em;text-shadow:none;}
.emotion-logic-standalone .el-lotus{display:inline-flex;align-items:center;color:#E6BA65;}
.emotion-logic-standalone .el-lotus svg{width:1.6em;height:1.2em;display:block;}
.emotion-logic-standalone .el-back{color:#E5BF75;font:600 clamp(13px,3vw,20px)/1 'ANEIRA Reality Cormorant';}
.emotion-logic-standalone .el-back:first-letter{font-size:inherit;}
.emotion-logic-standalone .el-rule{margin:0;height:1px;background:linear-gradient(90deg,#C5A059,#E5BF75,#C5A059);}
.emotion-logic-standalone #rb-panel-logic{padding:0!important;margin:0!important;}
.emotion-logic-standalone #rb-panel-logic .rb-logic-card{padding:0 4% 0!important;margin:0!important;border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important;backdrop-filter:none!important;-webkit-backdrop-filter:none!important;overflow:visible!important;}
.emotion-logic-standalone #rb-panel-logic .rb-logic-card::before,.emotion-logic-standalone #rb-panel-logic .rb-logic-card::after{display:none!important;}
.emotion-logic-standalone #rb-panel-logic .rb-atelier-heading{margin:0 -4.35% 3.8%!important;padding:0!important;background:transparent!important;border:0!important;box-shadow:none!important;text-align:center;}
.emotion-logic-standalone #rb-panel-logic .el-approved-portrait{display:block;width:100%;height:auto;aspect-ratio:420/241;object-fit:contain;margin:0;border:0;mask-image:linear-gradient(to bottom,#000 0%,#000 93%,transparent 100%);}
.emotion-logic-standalone #el-title{position:relative;font:600 clamp(30px,9.2vw,55px)/1.04 'ANEIRA Reality Cormorant'!important;color:#FAF8F5!important;margin:0!important;white-space:nowrap;letter-spacing:-.025em;text-shadow:0 1px 12px #26062E;}
.emotion-logic-standalone #el-title::after{content:'';display:block;margin:3% auto 0;width:78%;height:2px;background:linear-gradient(90deg,transparent,#E5BF75,#FFF0B3,#E5BF75,transparent);box-shadow:0 0 9px rgba(229,191,117,.45);}
.emotion-logic-standalone #el-form{display:flex;flex-direction:column;align-items:center;gap:clamp(18px,5.4vw,34px);margin:0!important;}
.emotion-logic-standalone #rb-panel-logic #el-thought{box-sizing:border-box;width:100%;min-height:clamp(205px,55vw,340px);height:clamp(205px,55vw,340px);margin:0!important;padding:6.5%;resize:vertical;border:2px solid #E5BF75!important;border-radius:clamp(16px,4.6vw,32px)!important;background:radial-gradient(ellipse at 53% 42%,rgba(110,34,126,.28),transparent 66%),linear-gradient(145deg,#2F0E3D,#370E46 60%,#26062E)!important;color:#FAF8F5!important;box-shadow:0 0 15px rgba(229,191,117,.28),inset 0 0 15px rgba(110,34,126,.24)!important;font:400 clamp(16px,4.1vw,25px)/1.35 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif!important;caret-color:#FAF8F5;}
.emotion-logic-standalone #el-thought::placeholder{color:#FAF8F5!important;opacity:1;font:italic 600 clamp(19px,4.8vw,30px)/1.2 'ANEIRA Reality Cormorant';}
.emotion-logic-standalone #rb-panel-logic #el-analyze{width:78%!important;min-height:clamp(48px,13.5vw,80px);margin:0!important;border:1px solid #FFE6A4!important;border-radius:999px!important;background:linear-gradient(180deg,#FFF0B3,#E9B64B 49%,#C28A29)!important;color:#241027!important;box-shadow:0 0 17px rgba(229,191,117,.35)!important;font:600 clamp(21px,5.4vw,36px)/1 'ANEIRA Reality Cormorant'!important;text-transform:uppercase;}
.emotion-logic-standalone .el-footer{display:none;}
.emotion-logic-standalone #el-output,.emotion-logic-standalone #el-status{margin-left:4%;margin-right:4%;}
@media(min-width:760px){.emotion-logic-standalone .rb-shell{width:min(620px,max(420px,57vh))!important;}.emotion-logic-standalone #el-title{font-size:clamp(38px,5.2vh,54px)!important;}.emotion-logic-standalone #rb-panel-logic #el-thought{height:clamp(220px,30vh,300px);min-height:220px;}.emotion-logic-standalone #el-thought::placeholder{font-size:clamp(22px,3.2vh,30px);}.emotion-logic-standalone .el-top{min-height:clamp(53px,7.4vh,80px);}.emotion-logic-standalone #rb-panel-logic #el-analyze{min-height:60px;}}

"""

JS = r"""/* ANEIRA_STANDALONE_EMOTION_LOGIC_IRONCLAD_20261215
 * Dedicated independent controller. Uses authenticated, member-scoped existing API. */
(()=>{'use strict';
const $=id=>document.getElementById(id);
const form=$('el-form'),submit=$('el-analyze'),input=$('el-thought');
const output=$('el-output'),status=$('el-status'),save=$('el-save');
let entryId=null;
function message(text){status.textContent=text;status.hidden=!text;}
async function post(url,body){
 const response=await fetch(url,{method:'POST',credentials:'same-origin',
  headers:{'Content-Type':'application/json','Accept':'application/json'},
  body:JSON.stringify(body)});
 let json={};try{json=await response.json();}catch(_err){}
 if(!response.ok)throw Error(typeof json.detail==='string'?json.detail:
   response.status===401?'Sign in required.':'Unable to complete analysis.');
 return json;
}
form.addEventListener('submit',async e=>{
 e.preventDefault();
 const text=input.value.trim();if(!text){input.focus();return;}
 if(text.length>20000){message('Please shorten the entry.');return;}
 submit.disabled=true;submit.textContent='Analyzing…';
 output.hidden=true;entryId=null;message('');
 try{
  const result=await post('/api/emotion-logic/analyze',{text});
  if(!result.id||!Array.isArray(result.logical_reality)||
     typeof result.emotional_signal!=='string'||typeof result.logic_anchor!=='string')
     throw Error('The analysis service returned an incomplete result.');
  entryId=result.id;
  $('el-emotional-signal').textContent=result.emotional_signal;
  $('el-anchor').textContent=result.logic_anchor;
  const list=$('el-facts');list.replaceChildren();
  result.logical_reality.forEach(value=>{
    const li=document.createElement('li');li.textContent=String(value);list.appendChild(li);
  });
  $('el-source').textContent=result.generation_source==='gemini'?
   'Live analysis':
   'Structured logic analysis';
  save.disabled=false;save.textContent='Save to Vault';
  output.hidden=false;
 }catch(error){message(error.message||'Analysis unavailable.');}
 finally{submit.disabled=false;submit.textContent='Reality Check';}
});
save.addEventListener('click',async()=>{
 if(!entryId)return;
 save.disabled=true;message('');
 try{
  const response=await post('/api/emotion-logic/vault/'+encodeURIComponent(entryId),{});
  if(!response.saved)throw Error('Save was not confirmed.');
  save.textContent='Saved to Vault';
 }catch(error){save.disabled=false;message(error.message||'Could not save.');}
});
$('el-new').addEventListener('click',()=>{
 input.value='';entryId=null;output.hidden=true;message('');input.focus();
});
})();
"""

ROUTES = '''
# ANEIRA_STANDALONE_EMOTION_LOGIC_IRONCLAD_20261215
@router.get('/emotion-vs-logic')
@router.get('/emotion-vs-logic/')
@router.get('/emotion-versus-logic')
def standalone_emotion_logic(request: Request):
    _user(request)
    return FileResponse(HERE/'emotion_logic_standalone.html', media_type='text/html',
                        headers={'Cache-Control':'no-store'})

@router.get('/dashboard/emotion_logic_standalone.css')
def standalone_emotion_logic_css(request: Request):
    _user(request)
    return FileResponse(HERE/'emotion_logic_standalone.css',media_type='text/css',
                        headers={'Cache-Control':'no-store'})

@router.get('/dashboard/emotion_logic_base.css')
def standalone_emotion_logic_base_css(request: Request):
    _user(request)
    return FileResponse(HERE/'emotion_logic_base.css',media_type='text/css',
                        headers={'Cache-Control':'no-store'})

@router.get('/dashboard/emotion_logic_standalone.js')
def standalone_emotion_logic_js(request: Request):
    _user(request)
    return FileResponse(HERE/'emotion_logic_standalone.js',media_type='application/javascript',
                        headers={'Cache-Control':'no-store'})
'''

TILE = '<a href="/emotion-vs-logic" class="am-small-tile am-emotion-logic-tile">Emotion vs. Logic</a>'
TILE_STYLE = r"""
/* ANEIRA_STANDALONE_EMOTION_LOGIC_IRONCLAD_20261215: existing luxury core-tile palette */
.aneira-member-home .am-emotion-logic-tile{
 background:linear-gradient(145deg,#602a4b,#2d153f)!important;
 border:1px solid #d0a65e!important;color:#f5d596!important;
 font:500 clamp(17px,2vw,23px)/1.3 Georgia,serif!important;
 text-align:center;box-shadow:inset 0 1px rgba(255,228,162,.13);
}
"""

def install_standalone_emotion_logic(root: Path) -> None:
    root=Path(root)
    dashboard=root/'dashboard'
    # Publish only the approved standalone-page artwork and existing licensed typeface.
    assets = Path(__file__).resolve().parent / 'static'
    target = root / 'static' / 'emotion-logic'
    target.mkdir(parents=True, exist_ok=True)
    for asset in ('approved-portrait.webp',):
        (target / asset).write_bytes((assets / 'emotion-logic' / asset).read_bytes())
    for asset in ('cormorant-garamond-600.woff2', 'OFL.txt'):
        (target / asset).write_bytes((assets / 'fonts' / 'checkin' / asset).read_bytes())
    router=dashboard/'rumination_hub.py'
    index=dashboard/'index.html'
    home_style=dashboard/'member_home.css'
    for p in (router,index,home_style):
        assert p.is_file(),f"Original ANEIRA file missing: {p.name}"
    backend=router.read_text(encoding='utf-8')
    # Canonical packed source includes a trailing escaped line-feed literal.
    # Normalize that one packaging artifact before appending new Python routes.
    if backend.rstrip().endswith(r'\n'):
        backend=backend.rstrip()[:-2]+'\n'
    # Some packed builds carry an escaped newline on the rumination JS endpoint
    # before subsequent source text. Replace ONLY this exact invalid terminator.
    bad_js_return = ("return FileResponse(HERE/'rumination_hub.js',"
                     "media_type='text/javascript',headers={'Cache-Control':'no-store'})")
    if bad_js_return + r'\n' in backend:
        backend=backend.replace(bad_js_return + r'\n',
                                bad_js_return + '\n',1)
    assert ("@router.post('/api/rumination/logic')" in backend or
            "@router.post('/api/emotion-logic/analyze')" in backend)
    assert ("@router.post('/api/rumination/vault/{entry_id}')" in backend or
            "@router.post('/api/emotion-logic/vault/{entry_id}')" in backend)
    assert "def _user(request: Request)" in backend
    assert "FERNET" in backend
    assert "class LogicInput" in backend
    # Expose Logic analysis and Vault solely under the independent tool API.
    # Preserve the encrypted storage, member auth, Gemini functions, and data.
    for legacy, independent in (
        ("@router.post('/api/rumination/logic')",
         "@router.post('/api/emotion-logic/analyze')"),
        ("@router.post('/api/rumination/vault/{entry_id}')",
         "@router.post('/api/emotion-logic/vault/{entry_id}')"),
    ):
        if backend.count(legacy) == 1 and independent not in backend:
            backend = backend.replace(legacy, independent, 1)
        elif backend.count(independent) != 1 or legacy in backend:
            raise RuntimeError("Emotion vs. Logic API namespace drift: " + legacy)

    # A standalone page must never render or route through the Rumination tab.
    for name,content in (
        ('emotion_logic_standalone.html',PAGE),
        ('emotion_logic_standalone.css',CSS),
        ('emotion_logic_standalone.js',JS)):
        p=dashboard/name
        if p.exists():
            assert p.read_text(encoding='utf-8')==content,(
                "Existing standalone page has independent changes; refusing overwrite: "+name)
        else:
            p.write_text(content,encoding='utf-8')

    if MARKER not in backend:
        router.write_text(backend.rstrip()+'\n'+ROUTES,encoding='utf-8')
    else:
        assert "def standalone_emotion_logic" in backend

    html=index.read_text(encoding='utf-8')
    # The existing Core Tools tile already links to the Rumination logic tab
    # in older builds. Retarget that existing tile instead of adding a duplicate.
    legacy_links = re.findall(r'<a\b[^>]*>[^<]*(?:Emotion|Motion)\s*(?:vs\.?|versus)\s*Logic[^<]*</a>',html,re.I)
    if legacy_links:
        for legacy in legacy_links:
            if 'href="/emotion-vs-logic"' not in legacy:
                html=html.replace(legacy,re.sub(r'href="[^"]+"','href="/emotion-vs-logic"',legacy,count=1),1)
    if 'am-emotion-logic-tile' not in html:
        # Match the known canonical nav and add one standalone Core Tools card.
        anchor='<a href="/disengagement-chamber" class="am-small-tile">'
        assert html.count(anchor)==1,'Core Tools anchor changed; refusing blind insertion'
        assert html.count('class="am-rumination-title"')==1
        html=html.replace(anchor,TILE+anchor,1)
        index.write_text(html,encoding='utf-8')
    else:
        assert html.count('am-emotion-logic-tile')==1
        # Repair a preexisting standalone tile with the canonical independent URL.
        html=re.sub(r'<a\b[^>]*class="[^"]*am-emotion-logic-tile[^"]*"[^>]*>',
                    lambda m:re.sub(r'href="[^"]*"', 'href="/emotion-vs-logic"', m.group()),
                    html,count=1)
        index.write_text(html,encoding='utf-8')
    assert index.read_text(encoding='utf-8').count('am-emotion-logic-tile')==1
    styles=home_style.read_text(encoding='utf-8')
    if MARKER not in styles:
        home_style.write_text(styles+'\\n'+TILE_STYLE,encoding='utf-8')
    # Move Logic completely out of the visible Rumination Hub. Retain both
    # original Rumination tools: Cognitive Shuffle and Guided Reflection.
    hub_html_path = dashboard / 'rumination_hub.html'
    hub_js_path = dashboard / 'rumination_hub.js'
    hub_css_path = dashboard / 'rumination_hub.css'
    for asset in (hub_html_path, hub_js_path, hub_css_path):
        if not asset.is_file():
            raise RuntimeError("Rumination asset missing: " + asset.name)

    # A separate authenticated stylesheet preserves the approved luxury logic
    # appearance without importing the live Rumination Hub stylesheet.
    standalone_base = dashboard / 'emotion_logic_base.css'
    base_css = hub_css_path.read_text(encoding='utf-8').replace(
        '.rumination-hub', '.emotion-logic-tool')
    if standalone_base.exists():
        assert standalone_base.read_text(encoding='utf-8') == base_css
    else:
        standalone_base.write_text(base_css, encoding='utf-8')

    hub_html = hub_html_path.read_text(encoding='utf-8')
    removals = (
        ('logic tab', r'<button\b(?=[^>]*\bid="rb-tab-logic")[^>]*>.*?</button>'),
        ('logic panel', r'<section\b(?=[^>]*\bid="rb-panel-logic")[^>]*>.*?</section>'),
        ('finish-screen logic shortcut', r'<button\b(?=[^>]*\bid="rb-to-logic")[^>]*>.*?</button>'),
        ('guided-choice logic option', r'<div class="rb-guide-choice">\s*<strong>Emotion vs\. Logic</strong>.*?</div>'),
    )
    if 'id="rb-tab-logic"' in hub_html:
        for label, pattern in removals:
            hub_html, count = re.subn(pattern, '', hub_html, count=1,
                                      flags=re.IGNORECASE | re.DOTALL)
            if count != 1:
                raise RuntimeError("Rumination separation anchor changed: " + label)
    # When already detached, verify the remaining two-tool structure below.

    hub_html = hub_html.replace(
        'compare all three tools', 'compare the two Rumination tools')
    hub_html = hub_html.replace(
        'Interrupt the loop. Separate the facts. Choose what comes next.',
        'Interrupt the loop. Choose what comes next.')
    if re.search(r'Emotion\s+vs\.?\s*Logic|rb-(?:tab|panel|to)-logic|data-guide-tool="logic"',
                 hub_html, re.IGNORECASE):
        raise RuntimeError("Rumination still exposes an Emotion vs Logic entry")
    assert 'id="rb-tab-shuffle"' in hub_html
    assert 'id="rb-tab-reflection"' in hub_html
    assert 'id="rb-panel-shuffle"' in hub_html
    assert 'id="rb-panel-reflection"' in hub_html

    hub_js = hub_js_path.read_text(encoding='utf-8')
    old_panes = "const pane={shuffle:$('rb-panel-shuffle'),logic:$('rb-panel-logic'),reflection:$('rb-panel-reflection')};"
    new_panes = "const pane={shuffle:$('rb-panel-shuffle'),reflection:$('rb-panel-reflection')};"
    if hub_js.count(old_panes) == 1:
        hub_js = hub_js.replace(old_panes, new_panes, 1)
        hub_js, shortcut_count = re.subn(
            r"(?m)^\$\('rb-to-logic'\)\.addEventListener\([^\n]*\);\s*\n?",
            '', hub_js, count=1)
        if shortcut_count != 1:
            raise RuntimeError("Rumination completion-screen Logic handler changed")
        start = hub_js.find('let currentLogic=null;\n')
        end = hub_js.find('function resize(el)', start)
        if start < 0 or end < 0 or "'rb-logic-form'" not in hub_js[start:end]:
            raise RuntimeError("Rumination Logic controller block changed")
        hub_js = hub_js[:start] + hub_js[end:]
    elif hub_js.count(new_panes) != 1:
        raise RuntimeError("Rumination two-tool tab controller changed")
    if re.search(r'rb-(?:logic|thought|analyze|vault|unpack|signal|anchor|generation|to-logic)|currentLogic|switchTo\(["\\]logic',
                 hub_js, re.IGNORECASE):
        raise RuntimeError("Rumination JS retained a Logic controller or pathway")
    assert '/api/rumination/shuffle' in hub_js
    assert '/api/rumination/reflection' in hub_js
    hub_html_path.write_text(hub_html, encoding='utf-8')
    hub_js_path.write_text(hub_js, encoding='utf-8')

    # All encrypted Logic records, Vault entries, Gemini intelligence, and
    # member-scoped database operations remain unchanged.
