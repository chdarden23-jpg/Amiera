"""Owner-approved public homepage: exact image, original breathing controller, native checkout."""
from hashlib import sha256
from html import escape
from pathlib import Path
import logging
import re

IMAGE = 'aneira_luxurious_wellness_toolkit_poster.png'
DIGEST = '553e80cb74e4ae9ae11769f9f80da32b072f13b27da35ed49577b5565aa70f1e'
MARKER = 'data-owner-public-home="20261223"'
# Coordinates are percentages of the untouched 939 x 1675 owner-approved master.
LINKS = (
    ('Member Sign In', '/login', (66.2, .5, 98.2, 5.1)),
    ('Sleep & Soundscapes', '/sleep-suite', (4.1, 14.4, 48.5, 19.6)),
    ('Daily Check-Ins & Pattern Tracking', '/dashboard/daily-check-in', (4.1, 20.1, 48.5, 25.2)),
    ('Goal Tracking', '/achievement-center', (4.1, 25.3, 48.5, 29.2)),
    ('Interactive Journaling', '/interactive-journaling', (4.1, 29.3, 48.5, 34.2)),
    ('DV & Coercive-Control Hub', '/dv-hub/', (4.1, 34.5, 48.5, 39.7)),
    ('Interactive Breathing Bubbles', '/breathing', (51.7, 14.2, 97.2, 18.9)),
    ('Interactive Affirmations', '/affirmations', (51.7, 19.0, 97.2, 24.0)),
    ('Rumination Interruption', '/rumination-hub', (51.7, 24.1, 97.2, 28.5)),
    ('Emotional Regulation Exercises', '/emotions/', (51.7, 28.6, 97.2, 35.0)),
    ('Private records and account', '/my-account', (51.7, 35.1, 97.2, 40.1)),
    ('$12.99 per month', '/create-account?plan=monthly', (3.9, 76.5, 49.3, 84.0)),
    ('$64 per year', '/create-account?plan=annual', (50.6, 75.3, 96.6, 84.0)),
    ('For Organizations & EAP', '/organizations', (3.5, 85.5, 96.9, 92.0)),
)

# External-only brand; sample the unchanged approved PNG, never member tokens.
_EXTERNAL_EDGE = "#280120"  # exact pixel of owner's supplied reference at (0, 0)
def approved_edge(raw):
    from collections import Counter
    from io import BytesIO
    from PIL import Image
    with Image.open(BytesIO(raw)) as opened:
        image=opened.convert("RGB")
        w,h=image.size
        # Select the most frequent actual dark purple pixel on the image perimeter.
        border=[image.getpixel((x,y)) for y in (0,h-1) for x in range(w)]
        border += [image.getpixel((x,y)) for x in (0,w-1) for y in range(h)]
        dark=[(r,g,b) for r,g,b in border if r>g and b>g and max(r,g,b)<100]
        rgb=Counter(dark or border).most_common(1)[0][0]
        return "#%02X%02X%02X" % rgb

def external_viewport(body):
    """Only the two approved external surfaces call this function."""
    end=re.search(rb"</head\s*>",body,re.I)
    if not end:
        return body
    head=body[:end.start()]
    head=re.sub(rb"<meta\b(?=[^>]*\bname\s*=\s*['\"](?:viewport|theme-color)['\"])[^>]*>",b"",head,flags=re.I)
    meta=(f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="{_EXTERNAL_EDGE}">').encode("ascii")
    # Keep the initial canvas painted before CSS loads. Native Safari toolbar
    # tinting remains under browser control.
    if b'data-owner-public-home=' in head:
        tag=re.search(rb'<html\b[^>]*>',head,re.I)
        if tag and b' style=' not in tag.group():
            painted=(f' style="background-color:{_EXTERNAL_EDGE};color-scheme:dark"').encode("ascii")
            head=head[:tag.end()-1]+painted+head[tag.end()-1:]
        meta+=b'<meta name="color-scheme" content="dark">'
    return head+meta+body[end.start():]

LOGIN_CSS = r"""
html[data-owner-external-login] {background:__EDGE__!important;color-scheme:dark;min-height:100%;overscroll-behavior:none}
html[data-owner-external-login] *,html[data-owner-external-login] *::before,html[data-owner-external-login] *::after{box-sizing:border-box}
html[data-owner-external-login] body.login-page{
 margin:0!important;width:100%;min-height:100vh;min-height:100dvh;
 background:__EDGE__!important;color:#fff0d7;font:16px/1.3 Inter,system-ui,sans-serif;
 display:flex;flex-direction:column;align-items:center;justify-content:safe center;
 padding:calc(10px + env(safe-area-inset-top,0px)) max(14px,env(safe-area-inset-right,0px)) calc(10px + env(safe-area-inset-bottom,0px)) max(14px,env(safe-area-inset-left,0px));gap:9px;overflow-x:hidden;
}
html[data-owner-external-login] a{color:inherit}
html[data-owner-external-login] .login-brand{display:flex;align-items:center;justify-content:center;gap:8px;font:600 clamp(27px,7vw,35px)/1 Georgia,serif;letter-spacing:1.5px;text-decoration:none;color:#fff0d7;margin:0;padding:2px 0}
html[data-owner-external-login] .login-brand .lotus-mark{display:inline-flex;color:#e6bd72}
html[data-owner-external-login] .login-brand svg{width:34px;height:29px}
html[data-owner-external-login] .login-card{width:min(100%,440px);padding:14px 20px 11px;border:1px solid #e6bd72;border-radius:19px;background:#26051e;box-shadow:inset 0 1px 0 #e6bd7255,0 6px 18px #19051b80}
html[data-owner-external-login] #formTitle{font:600 clamp(23px,5.9vw,29px)/1.13 Georgia,serif;color:#fff0d7;margin:0 0 12px;text-align:center}
html[data-owner-external-login] #memberForm{margin:0}
html[data-owner-external-login] .field{display:block;margin:0 0 8px}
html[data-owner-external-login] .field span{display:block;font-size:14px;margin:0 0 4px;color:#fff0d7}
html[data-owner-external-login] .field input{width:100%;min-height:44px;padding:8px 11px;border:1px solid #e6bd72;border-radius:10px;background:__EDGE__;color:#fff0d7;font:16px/1.2 Inter,system-ui,sans-serif}
html[data-owner-external-login] .btn{display:flex;align-items:center;justify-content:center;width:100%;min-height:44px;padding:7px 10px;margin:3px 0;border-radius:999px;border:1px solid #e6bd72;text-decoration:none;text-align:center;font:600 15px/1.15 Inter,system-ui,sans-serif;cursor:pointer}
html[data-owner-external-login] .btn.gold{background:linear-gradient(165deg,#fff0d7,#e6bd72);color:#26051e;box-shadow:inset 0 1px 0 #fff4d9}
html[data-owner-external-login] .btn.outline{background:linear-gradient(#621d52,#26051e);color:#fff0d7;box-shadow:inset 0 1px 0 #e6bd7255}
html[data-owner-external-login] .center{text-align:center}
html[data-owner-external-login] .textlink{display:inline-flex;align-items:center;justify-content:center;min-height:34px;background:none!important;border:0!important;box-shadow:none!important;padding:3px 0;margin:0!important;color:#fff0d7!important;font:500 14px/1.2 Inter,system-ui,sans-serif;text-decoration:underline;cursor:pointer}
html[data-owner-external-login] .divider{display:flex;align-items:center;gap:10px;margin:3px 0;font-size:13px;color:#fff0d7}
html[data-owner-external-login] .divider::before,html[data-owner-external-login] .divider::after{content:"";height:1px;flex:1;background:#e6bd72}
html[data-owner-external-login] #switchText{margin:6px 0 0;font-size:14px}
html[data-owner-external-login] #feedback{margin:5px 0 0;font-size:14px;overflow-wrap:anywhere;color:#fff0d7}
html[data-owner-external-login] #feedback:empty{display:none}
html[data-owner-external-login] .login-lotus{display:none!important}
html[data-owner-external-login] body.login-page>p{margin:0;text-align:center}
html[data-owner-external-login] [hidden],html[data-owner-external-login] .hidden{display:none!important}
html[data-owner-external-login] :is(a,button,input):focus-visible{outline:2px solid #fff4d9;outline-offset:2px}
@media(max-height:650px) and (max-width:600px){
 html[data-owner-external-login] body.login-page{gap:5px;padding-top:calc(5px + env(safe-area-inset-top,0px));padding-bottom:calc(5px + env(safe-area-inset-bottom,0px))}
 html[data-owner-external-login] .login-card{padding:10px 15px 7px}
 html[data-owner-external-login] #formTitle{margin-bottom:8px}
 html[data-owner-external-login] .field{margin-bottom:5px}
}
"""

def decorate_external_login(body):
    # Keep the original form, links and script intact; only replace styles.
    root=re.search(rb"<html\b[^>]*>",body,re.I)
    end=re.search(rb"</head\s*>",body,re.I)
    if not root or not end or b'id="memberForm"' not in body:
        return body
    if b'data-owner-external-login=' in root.group():
        return body
    body=body[:root.end()-1]+b' data-owner-external-login="1"'+body[root.end()-1:]
    end=re.search(rb"</head\s*>",body,re.I)
    head=re.sub(rb"<link\b(?=[^>]*\brel\s*=\s*['\"]stylesheet['\"])[^>]*>",b"",body[:end.start()],flags=re.I)
    css=LOGIN_CSS.replace("__EDGE__",_EXTERNAL_EDGE).encode("utf-8")
    return external_viewport(head+b"<style>"+css+b"</style>"+body[end.start():])

def public_breathing_controller(source):
    # The original public Web Audio controller is cloned, never overwritten.
    # Keep its 60-second duration, 6-second phases, original tones and noise.
    replacements=(

        ("function stopAudio(){if(!audio)return;", "function syncSound(){const on=state==='running' ? !!(audio&&audio.ctx.state==='running'&&!muted) : !muted;mute.textContent=on?'Sound On':'Sound Off';mute.setAttribute('aria-pressed',String(!on));}\nfunction stopAudio(){if(!audio){syncSound();return;}"),
        ("audio=null;setTimeout", "audio=null;syncSound();setTimeout"),
        ("if(!AC)return;try", "if(!AC){muted=true;syncSound();return;}try"),
        ("ac.resume().catch(()=>{});audio={ctx:ac,gain};", "audio={ctx:ac,gain};const current=audio;ac.onstatechange=()=>{if(audio===current)syncSound();};ac.resume().then(()=>{if(audio===current){syncSound();if(state==='running')phaseSound(elapsed%CYCLE<6000?0:1);}}).catch(()=>{if(audio===current){muted=true;stopAudio();syncSound();}});"),
        ("voices.push(noise)}catch(e){audio=null}}", "voices.push(noise);syncSound()}catch(e){stopAudio();muted=true;syncSound()}}"),
        ("function phaseSound(phase){if(!audio||muted)return;", "function phaseSound(phase){if(!audio||muted||audio.ctx.state!=='running'||audio.phase===phase)return;audio.phase=phase;"),
        ("start.textContent='Breathe';mute.hidden=false;mute.textContent=muted?'Sound Off':'Sound On';mute.setAttribute('aria-pressed',String(muted));initAudio();", "start.textContent='Stop';mute.hidden=false;initAudio();syncSound();"),
        ("start.addEventListener('click',begin);", "start.addEventListener('click',()=>{if(state==='running'){finish();return;}begin();});"),
        ("mute.addEventListener('click',()=>{muted=!muted;","mute.addEventListener('click',()=>{muted=state==='running' ? !!(audio&&audio.ctx.state==='running'&&!muted) : !muted;"),
        ("if(muted)stopAudio();else if(state==='running'){initAudio();phaseSound(elapsed%CYCLE<6000?0:1)}", "if(muted)stopAudio();else if(state==='running'){stopAudio();initAudio();}syncSound()"),
        ("start.textContent='Resume';cue.textContent='';mute.hidden=false", "start.textContent='Resume';cue.textContent='';mute.hidden=false;syncSound()"),
    )
    for old,new in replacements:
        if source.count(old)!=1:
            raise ValueError("Public breathing controller anchor changed: "+old[:60])
        source=source.replace(old,new,1)
    return source

CSS = r"""
html[data-owner-public-home],html[data-owner-public-home] body {
  margin:0!important;padding:0!important;min-height:100vh!important;min-height:var(--oph-visible-height,100dvh)!important;
  background:__EDGE__!important;overscroll-behavior:none;color-scheme:dark;
  color:#fff0d7!important;display:block!important;overflow-x:hidden!important;
}
html[data-owner-public-home] body #oph-wrap {
  display:flex!important;flex-direction:column!important;align-items:center!important;
  justify-content:center!important;min-height:100vh!important;min-height:100dvh!important;min-height:var(--oph-visible-height,100dvh)!important;
  width:100%!important;max-width:none!important;padding:max(env(safe-area-inset-top,0px),env(safe-area-inset-bottom,0px)) env(safe-area-inset-right,0px) max(env(safe-area-inset-top,0px),env(safe-area-inset-bottom,0px)) env(safe-area-inset-left,0px)!important;margin:0!important;box-sizing:border-box!important;
}
html[data-owner-public-home] #oph-stage {
  width:min(100%,calc((100vh - 26px - env(safe-area-inset-top,0px) - env(safe-area-inset-bottom,0px)) * .560597))!important;
  width:min(100%,var(--oph-stage-width,calc((var(--oph-visible-height,100dvh) - 26px - 2 * max(env(safe-area-inset-top,0px),env(safe-area-inset-bottom,0px))) * .560597)))!important;
  aspect-ratio:939/1675!important;position:relative!important;margin:0!important;
  padding:0!important;border:0!important;background:none!important;overflow:visible!important;
  flex:none!important;isolation:isolate!important;
}
html[data-owner-public-home] #oph-art {
  display:block!important;position:absolute!important;inset:0!important;width:100%!important;
  height:100%!important;object-fit:contain!important;max-width:none!important;max-height:none!important;
  padding:0!important;margin:0!important;border:0!important;pointer-events:none!important;
}
html[data-owner-public-home] #oph-stage .oph-hit {
  position:absolute!important;display:block!important;padding:0!important;margin:0!important;
  background:transparent!important;border:0!important;box-shadow:none!important;z-index:4!important;
  border-radius:10px!important;text-decoration:none!important;cursor:pointer!important;
}
html[data-owner-public-home] #oph-stage :is(.oph-hit,#lotusStart,#lotusMute):focus-visible {
  outline:2px solid #fff0b9!important;outline-offset:-3px!important;
}
html[data-owner-public-home] #oph-stage #aneiraGoldenLotus {
  position:absolute!important;inset:0!important;width:100%!important;height:100%!important;
  min-height:0!important;max-width:none!important;margin:0!important;padding:0!important;
  border:0!important;box-shadow:none!important;background:none!important;pointer-events:none!important;
  overflow:visible!important;z-index:3!important;display:block!important;
}
html[data-owner-public-home] #oph-stage #lotusStage {
  position:absolute!important;left:0!important;top:43.0%!important;width:100%!important;height:18.5%!important;
  min-height:0!important;max-height:none!important;max-width:none!important;aspect-ratio:auto!important;
  margin:0!important;padding:0!important;border:0!important;background:none!important;overflow:visible!important;
  border-radius:0!important;box-shadow:none!important;
}
html[data-owner-public-home] #oph-stage :is(.lotus-art,.lotus-cinematic,.lotus-progress) {display:none!important}
/* Historical public.css translucent sphere and approved editorial illumination.
   Recovered from aneira_embedded_bundle.py. Geometry adapted only to current fixed artwork. */
html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-breath-sphere{position:absolute;left:50%;top:48%;right:auto;bottom:auto;z-index:4;width:min(43%,220px);height:auto;aspect-ratio:1;max-height:none;border-radius:50%;pointer-events:none;box-sizing:border-box;transform-origin:50% 50%;transform:translate(-50%,-50%) scale(calc(.76 + var(--breath,0)*.24));transition:transform .12s linear,filter .12s linear;opacity:1;filter:brightness(calc(.96 + var(--breath,0)*.65));border:2px solid rgba(255,248,215,.92);background:radial-gradient(circle at 27% 20%,rgba(255,255,245,.17),transparent 29%),radial-gradient(circle at 73% 70%,rgba(255,235,190,.08),transparent 45%),radial-gradient(circle at 50% 50%,transparent 47%,rgba(255,238,178,.08) 72%,rgba(255,252,226,.19) 100%);box-shadow:inset 0 0 14px 2px rgba(255,249,220,.58),inset 0 0 38px rgba(255,220,170,.26),0 0 10px 3px rgba(255,252,226,.78),0 0 27px 5px rgba(255,224,166,.45),0 0 49px rgba(255,242,208,.35)}
html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-breath-sphere::before{content:"";position:absolute;inset:0;border-radius:50%;pointer-events:none;opacity:calc(.64 + var(--breath,0)*.36);background:radial-gradient(circle at 23% 30%,#fffefa 0 1.7px,transparent 3.5px),radial-gradient(circle at 52% 12%,#fff6ce 0 1.2px,transparent 3px),radial-gradient(circle at 78% 35%,#fffefa 0 1.7px,transparent 3.7px),radial-gradient(circle at 17% 63%,#ffefc2 0 1.4px,transparent 3px),radial-gradient(circle at 72% 80%,#fffdf5 0 1.7px,transparent 3.5px),radial-gradient(circle at 40% 86%,#ffe1ad 0 1.1px,transparent 3px),radial-gradient(circle at 89% 56%,#fff8de 0 1.3px,transparent 3px),radial-gradient(circle at 45% 44%,rgba(255,246,224,.75) 0 1px,transparent 2.5px);filter:drop-shadow(0 0 5px #fff4d1)}
html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-breath-sphere::after{content:"";position:absolute;inset:5%;border-radius:50%;border:1px solid rgba(255,255,235,.56);box-shadow:0 0 14px 1px rgba(255,248,218,.56),inset 0 0 16px rgba(255,249,219,.3);opacity:calc(.52 + var(--breath,0)*.48)}
html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-halo{position:absolute;width:min(48%,245px);aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,rgba(255,217,123,.33),rgba(212,144,61,.14) 32%,rgba(177,81,187,.09) 59%,transparent 72%);filter:blur(12px);transform:scale(calc(.82 + var(--breath,0)*.38));transition:transform .12s linear,opacity .12s linear;opacity:calc(.48 + var(--breath,0)*.5)}
html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-breath-sphere{top:48%!important;width:min(43%,220px)!important;max-width:220px!important;opacity:1!important;visibility:visible!important;border:2px solid rgba(255,250,235,.9)!important;background:radial-gradient(circle at 35% 25%,rgba(255,255,255,.29),rgba(244,229,255,.13) 35%,rgba(240,195,255,.08) 68%,rgba(255,255,255,.19))!important;box-shadow:0 0 20px rgba(255,250,235,.6),inset 0 0 28px rgba(255,255,255,.26)!important;filter:brightness(calc(1 + var(--breath,0)*.95)) drop-shadow(0 0 calc(15px + var(--breath,0)*36px) rgba(255,255,255,.96))!important;transition:transform .12s linear,filter .12s linear,box-shadow .12s linear!important}
html[data-owner-public-home] #oph-stage .aneira-breathing.aneira-breath-active .lotus-breath-sphere{background:radial-gradient(circle at 38% 29%,rgba(255,255,255,calc(.45 + var(--breath,0)*.48)),rgba(255,255,255,calc(.15 + var(--breath,0)*.53)) 54%,rgba(255,255,255,.2) 80%)!important;box-shadow:0 0 calc(22px + var(--breath,0)*64px) rgba(255,255,255,calc(.65 + var(--breath,0)*.35)),inset 0 0 calc(24px + var(--breath,0)*45px) rgba(255,255,255,.88)!important}

/* Geometry adapter: preserve the existing baked lotus and show the original membrane over it. */
html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-breath-sphere,html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-halo{display:none;top:50%!important;left:50%;pointer-events:none}
html[data-owner-public-home] #oph-stage .aneira-breathing.aneira-breath-active .lotus-breath-sphere,html[data-owner-public-home] #oph-stage .aneira-breathing.aneira-breath-active .lotus-halo{display:block!important}
html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-halo{transform:translate(-50%,-50%) scale(calc(.82 + var(--breath,0)*.38));z-index:1}
@media(prefers-reduced-motion:reduce){html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-breath-sphere,html[data-owner-public-home] #oph-stage .aneira-breathing .lotus-halo{transition:none!important;transform:translate(-50%,-50%)!important}}

html[data-owner-public-home] #oph-stage #lotusParticles {
  position:absolute!important;inset:0!important;width:100%!important;height:100%!important;opacity:0!important;
}
html[data-owner-public-home] #oph-stage .aneira-breath-active #lotusParticles {opacity:1!important}
html[data-owner-public-home] #oph-stage #lotusCue {
  position:absolute!important;top:104%;left:50%;width:86%;min-height:1.2em;display:grid!important;place-items:center!important;
  transform:translateX(-50%)!important;font:700 clamp(13px,3.9vw,30px)/1 Georgia,serif!important;
  color:#fff9e8!important;text-shadow:0 1px 7px __EDGE__!important;pointer-events:none!important;z-index:5!important;
}
html[data-owner-public-home] #oph-stage .lotus-controls {
  position:absolute!important;inset:0!important;margin:0!important;padding:0!important;
  background:none!important;display:block!important;pointer-events:none!important;
}
html[data-owner-public-home] #oph-stage :is(#lotusStart,#lotusMute) {
  display:block!important;position:absolute!important;top:66.7%!important;width:36.8%!important;height:6.0%!important;
  min-height:0!important;max-height:none!important;padding:0!important;margin:0!important;
  border:0!important;border-radius:999px!important;box-shadow:none!important;background:transparent!important;
  color:transparent!important;text-shadow:none!important;pointer-events:auto!important;
  cursor:pointer!important;font:700 clamp(13px,3.7vw,28px)/1 Georgia,serif!important;
}
html[data-owner-public-home] #oph-stage #lotusStart {left:12.0%!important}
html[data-owner-public-home] #oph-stage #lotusMute {left:52.0%!important}
html[data-owner-public-home] #oph-stage #lotusMute[data-oph-changed="1"],
html[data-owner-public-home] #oph-stage #lotusStart[data-oph-changed="1"] {
  color:#fff4d9!important;background:linear-gradient(#621d52,#26051e)!important;
  box-shadow:inset 0 0 0 1px #e6bd72!important;
}
html[data-owner-public-home] #oph-legal {
  display:flex!important;justify-content:center!important;align-items:center!important;gap:12px!important;
  flex:none!important;min-height:26px!important;max-width:100%!important;margin:0!important;padding:0 4px!important;
  font:10px/1.15 system-ui,sans-serif!important;color:#f0d8c0!important;background:none!important;
}
html[data-owner-public-home] #oph-legal a {color:inherit!important;text-decoration:underline!important}
/* Mobile geometry only: bias the spare viewport space above the entire
   artwork/footer group, while reserving safe space under the legal links. */
@media(max-width:767px) and (orientation:portrait){
 html[data-owner-public-home] body #oph-wrap{
  height:var(--oph-visible-height,100dvh)!important;
  padding-top:calc(max(env(safe-area-inset-top,0px),env(safe-area-inset-bottom,0px)) + 18px)!important;
  padding-bottom:calc(max(env(safe-area-inset-top,0px),env(safe-area-inset-bottom,0px)) + 4px)!important;
 }
 html[data-owner-public-home] #oph-wrap::before,
 html[data-owner-public-home] #oph-wrap::after{content:"";display:block;min-height:0;min-width:0;pointer-events:none}
 html[data-owner-public-home] #oph-wrap::before{flex:3 1 0px}
 html[data-owner-public-home] #oph-wrap::after{flex:1 1 0px}
}
"""
JS = r"""
(()=>{const start=document.getElementById('lotusStart');if(!start)return;
const doc=document.documentElement;
function fitVisibleViewport(){
 const vv=window.visualViewport;
 // Do not resize the page while the user is pinch-zooming.
 if(vv&&Math.abs(vv.scale-1)>.01)return;
 const height=vv?vv.height:window.innerHeight;
 const wrap=document.getElementById('oph-wrap'),legal=document.getElementById('oph-legal');
 if(height<=0||!wrap||!legal)return;
 const style=getComputedStyle(wrap);
 const horizontal=parseFloat(style.paddingLeft)+parseFloat(style.paddingRight);
 const vertical=parseFloat(style.paddingTop)+parseFloat(style.paddingBottom);
 const availableWidth=(vv?vv.width:document.documentElement.clientWidth)-horizontal;
 const availableHeight=height-vertical-legal.getBoundingClientRect().height;
 const width=Math.min(availableWidth,availableHeight*939/1675);
 doc.style.setProperty('--oph-visible-height',height+'px');
 if(width>0)doc.style.setProperty('--oph-stage-width',width+'px');
}
fitVisibleViewport();
window.addEventListener('resize',fitVisibleViewport,{passive:true});
if(window.visualViewport)window.visualViewport.addEventListener('resize',fitVisibleViewport,{passive:true});

const mute=document.getElementById('lotusMute');
const sync=()=>{start.dataset.ophChanged=start.textContent.trim()==='Breathe'?'0':'1';if(mute)mute.dataset.ophChanged=mute.textContent.trim()==='Sound On'?'0':'1'};
const observer=new MutationObserver(sync);for(const button of [start,mute])if(button)observer.observe(button,{childList:true,subtree:true,characterData:true});sync();})();
"""

def install_public_home(root):
    global _EXTERNAL_EDGE
    root=Path(root)
    page=root/'static/public_landing.html'
    html=page.read_text(encoding='utf8')
    # Correct existing public pricing even while the exact artwork is being transferred.
    html=html.replace('Your Entire Toolkit For $7','Your Entire Toolkit. One App.')
    html=html.replace('Membership from $7/month','Membership from $12.99/month')
    html=html.replace('$7 <small>/ month</small>','$12.99 <small>/ month</small>')
    html=html.replace('Save 24% (just $5.33/month)','Save 59% (just $5.33/month)')
    html=html.replace('<h2>Membership Access</h2>','')
    html=html.replace('<a class="aneira-trial-link" href="/membership/#startTrial">Free 24-Hour Trial</a>','')
    page.write_text(html,encoding='utf8')
    # Never replace the current landing page with missing or altered artwork.
    art=Path(__file__).with_name(IMAGE)
    from base64 import b64decode
    try:
        raw=art.read_bytes() if art.is_file() else b64decode(Path(__file__).with_name('aneira_public_home_approved_asset.b64').read_text(encoding='ascii').strip(),validate=True)
    except (OSError, ValueError):
        logging.warning('ANEIRA public artwork transfer unavailable; existing page retained')
        return False
    if sha256(raw).hexdigest()!=DIGEST:
        logging.warning('ANEIRA public artwork digest mismatch; existing page retained')
        return False
    _EXTERNAL_EDGE=approved_edge(raw)
    if MARKER in html:
        return True
    a=html.find('<div class="future-slot aneira-breathing" id="aneiraGoldenLotus"')
    script='<script src="/static/golden_lotus.js" defer></script>'
    b=html.find(script,a)
    head=re.search(r'<head\b[^>]*>(.*?)</head>',html,re.I|re.S)
    if a<0 or b<a or not head:
        logging.warning('ANEIRA original public breathing controls not found; existing page retained')
        return False
    lotus=html[a:b].strip()
    if not all('id="'+v+'"' in lotus for v in ('lotusStart','lotusMute','lotusCue','lotusProgress','lotusParticles','lotusStage')):
        logging.warning('ANEIRA public breathing controls incomplete; existing page retained')
        return False
    static=root/'static'
    (static/'owner-public-home.png').write_bytes(raw)
    (static/'owner-public-home.css').write_text(CSS.replace('__EDGE__',_EXTERNAL_EDGE),encoding='utf8')
    controller=(static/'golden_lotus.js').read_text(encoding='utf8')
    try:
        repaired=public_breathing_controller(controller)
    except ValueError as exc:
        logging.warning('ANEIRA public breathing patch not applied: %s',exc)
        repaired=controller
    (static/'owner-public-breathing.js').write_text(repaired,encoding='utf8')
    (static/'owner-public-home.js').write_text(JS,encoding='utf8')
    links=[]
    for label,url,(x,y,r,bottom) in LINKS:
        style=f'left:{x}%;top:{y}%;width:{r-x:.6f}%;height:{bottom-y:.6f}%'
        links.append(f'<a class="oph-hit" href="{escape(url,quote=True)}" aria-label="{escape(label,quote=True)}" style="{style}"></a>')
    head_text=head.group(1)
    # The original metadata and analytics are retained; only the old public layout is replaced.
    head_text=re.sub(r'<link\b[^>]*href="/static/public\.css[^"]*"[^>]*>','',head_text,flags=re.I)
    head_text+='<link rel="stylesheet" href="/static/owner-public-home.css?v=20261223-final-geometry">'
    body='<div id="oph-wrap"><main id="oph-stage" aria-label="ANEIRA — Your Entire Toolkit. One App."><img id="oph-art" src="/static/owner-public-home.png" width="939" height="1675" alt="ANEIRA: Your Entire Toolkit. One App." draggable="false">'+''.join(links)+lotus+'</main><nav id="oph-legal" aria-label="Legal and contact"><a href="/static/privacy-policy.html">Privacy Policy</a><a href="/static/terms-of-service.html">Terms of Service</a><a href="/contact">Contact</a></nav></div>'+script.replace('/static/golden_lotus.js','/static/owner-public-breathing.js?v=20261223-final-geometry')+'<script src="/static/owner-public-home.js?v=20261223-final-geometry" defer></script>'
    page.write_text('<!doctype html><html lang="en" '+MARKER+'><head>'+head_text+'</head><body>'+body+'</body></html>',encoding='utf8')
    return True
