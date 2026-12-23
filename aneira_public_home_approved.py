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

CSS = r"""
html[data-owner-public-home],html[data-owner-public-home] body {
  margin:0!important;padding:0!important;min-height:100svh!important;
  background:radial-gradient(ellipse at 50% 25%,#4b1047,#19051b 76%)!important;
  color:#fff0d7!important;display:block!important;overflow-x:hidden!important;
}
html[data-owner-public-home] body #oph-wrap {
  display:flex!important;flex-direction:column!important;align-items:center!important;
  justify-content:center!important;min-height:100svh!important;min-height:100dvh!important;
  width:100%!important;max-width:none!important;padding:0!important;margin:0!important;
}
html[data-owner-public-home] #oph-stage {
  width:min(100vw,calc((100svh - 28px) * .560597))!important;
  width:min(100vw,calc((100dvh - 28px) * .560597))!important;
  aspect-ratio:939/1675!important;position:relative!important;margin:0!important;
  padding:0!important;border:0!important;background:none!important;overflow:hidden!important;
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
  position:absolute!important;left:33.6%!important;top:43.0%!important;width:32.8%!important;height:18.5%!important;
  min-height:0!important;max-height:none!important;max-width:none!important;aspect-ratio:auto!important;
  margin:0!important;padding:0!important;border:0!important;background:none!important;overflow:hidden!important;
  border-radius:50%!important;box-shadow:none!important;
}
html[data-owner-public-home] #oph-stage :is(.lotus-art,.lotus-halo,.lotus-cinematic,.lotus-breath-sphere,.lotus-progress) {display:none!important}
html[data-owner-public-home] #oph-stage #lotusParticles {
  position:absolute!important;inset:0!important;width:100%!important;height:100%!important;opacity:0!important;
}
html[data-owner-public-home] #oph-stage .aneira-breath-active #lotusParticles {opacity:1!important}
html[data-owner-public-home] #oph-stage .aneira-breath-active #lotusStage {
  box-shadow:0 0 calc(5px + 18px * var(--breath,0)) #ffd77a!important;
}
html[data-owner-public-home] #oph-stage #lotusCue {
  position:absolute!important;inset:0!important;display:grid!important;place-items:center!important;
  transform:none!important;font:700 clamp(13px,3.9vw,30px)/1 Georgia,serif!important;
  color:#fff9e8!important;text-shadow:0 1px 7px #19051b!important;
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
html[data-owner-public-home] #oph-stage #lotusMute[aria-pressed="true"],
html[data-owner-public-home] #oph-stage #lotusStart[data-oph-changed="1"] {
  color:#fff4d9!important;background:linear-gradient(#621d52,#26051e)!important;
  box-shadow:inset 0 0 0 1px #e6bd72!important;
}
html[data-owner-public-home] #oph-legal {
  display:flex!important;justify-content:center!important;align-items:center!important;gap:12px!important;
  min-height:26px!important;max-width:100%!important;margin:0!important;padding:0 4px!important;
  font:10px/1.15 system-ui,sans-serif!important;color:#f0d8c0!important;background:none!important;
}
html[data-owner-public-home] #oph-legal a {color:inherit!important;text-decoration:underline!important}
"""
JS = r"""
(()=>{const start=document.getElementById('lotusStart');if(!start)return;
const sync=()=>{start.dataset.ophChanged=start.textContent.trim()==='Breathe'?'0':'1'};
new MutationObserver(sync).observe(start,{childList:true,subtree:true,characterData:true});sync();})();
"""

def install_public_home(root):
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
    (static/'owner-public-home.css').write_text(CSS,encoding='utf8')
    (static/'owner-public-home.js').write_text(JS,encoding='utf8')
    links=[]
    for label,url,(x,y,r,bottom) in LINKS:
        style=f'left:{x}%;top:{y}%;width:{r-x:.6f}%;height:{bottom-y:.6f}%'
        links.append(f'<a class="oph-hit" href="{escape(url,quote=True)}" aria-label="{escape(label,quote=True)}" style="{style}"></a>')
    head_text=head.group(1)
    # The original metadata and analytics are retained; only the old public layout is replaced.
    head_text=re.sub(r'<link\b[^>]*href="/static/public\.css[^"]*"[^>]*>','',head_text,flags=re.I)
    head_text+='<link rel="stylesheet" href="/static/owner-public-home.css?v=20261223">'
    body='<div id="oph-wrap"><main id="oph-stage" aria-label="ANEIRA — Your Entire Toolkit. One App."><img id="oph-art" src="/static/owner-public-home.png" width="939" height="1675" alt="ANEIRA: Your Entire Toolkit. One App." draggable="false">'+''.join(links)+lotus+'</main><nav id="oph-legal" aria-label="Legal and contact"><a href="/static/privacy-policy.html">Privacy Policy</a><a href="/static/terms-of-service.html">Terms of Service</a><a href="/contact">Contact</a></nav></div>'+script+'<script src="/static/owner-public-home.js?v=20261223" defer></script>'
    page.write_text('<!doctype html><html lang="en" '+MARKER+'><head>'+head_text+'</head><body>'+body+'</body></html>',encoding='utf8')
    return True
