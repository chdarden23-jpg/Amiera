
"""Visual-only repair of the active Golden Vault Emotion vs. Logic page.

The Golden Vault router precedes the older standalone router in production.
Do not change the active controller, intelligence, auth, routes or shared CSS.
"""
from pathlib import Path

CSS = r"""
/* Only loaded by Golden Vault emotion.html; no shared styles are changed. */
@font-face{font-family:'ANEIRA Reality Cormorant';src:url('/rumination-assets/reality-check-cormorant.woff2') format('woff2');font-weight:600;font-style:normal;font-display:swap}
html:has(#emotionText),body:has(#emotionText){
 min-height:100svh;max-width:100%;overflow-x:clip;
 background:radial-gradient(ellipse at 73% 35%, rgba(110,34,126,.28), transparent 66%),linear-gradient(145deg,#1A0727,#290C38 60%,#1A0727)!important;
 color:#FAF8F5!important;
}
body:has(#emotionText)>.glow{display:none!important}
body:has(#emotionText)>.topbar{
 width:min(100%,620px);margin:0 auto;padding:0 5.2%;height:clamp(42px,9.5vw,59px);
 background:linear-gradient(145deg,#26062E,#2D1E3E 60%,#1A0727)!important;border:0!important;
}
body:has(#emotionText) .brand{display:flex;align-items:center;gap:.4em;color:#FAF8F5;
 font:600 clamp(20px,5.1vw,32px)/1 'ANEIRA Reality Cormorant';letter-spacing:.12em;white-space:nowrap}
body:has(#emotionText) .brand-mark{display:block;width:1.7em;height:1.25em;flex:none;
 background:url('/static/aneira_lotus_cinematic_blended.png') center/contain no-repeat}
body:has(#emotionText) .brand-mark svg{display:none}
body:has(#emotionText) .home-link{color:#E5BF75;font:600 clamp(12px,2.8vw,18px)/1 'ANEIRA Reality Cormorant';letter-spacing:.06em}
body:has(#emotionText)>main{width:min(100%,620px);margin:0 auto;padding:0 0 calc(22px + env(safe-area-inset-bottom,0px));container-type:inline-size}
body:has(#emotionText) main>.hero{padding:0;margin:0 0 4%;text-align:center}
.rc-approved-portrait{display:block;width:100%;height:auto;aspect-ratio:865/527;object-fit:contain;
 -webkit-mask-image:linear-gradient(to bottom,#000 0%,#000 92%,transparent 100%);mask-image:linear-gradient(to bottom,#000 0%,#000 92%,transparent 100%)}
body:has(#emotionText) .hero h1{font:600 clamp(29px,9.15cqw,57px)/1.04 'ANEIRA Reality Cormorant'!important;letter-spacing:-.025em;color:#FAF8F5!important;white-space:nowrap;margin:0;text-shadow:0 1px 10px #26062E}
body:has(#emotionText) .hero h1::after{content:'';display:block;width:78%;height:1px;margin:3% auto 0;background:linear-gradient(90deg,transparent,#E5BF75,#FFF0B3,#E5BF75,transparent);box-shadow:0 0 9px rgba(229,191,117,.45)}
body:has(#emotionText) .emotion-entry{display:flex;flex-direction:column;align-items:center;width:92%;margin:0 auto;gap:clamp(16px,5.3cqw,33px)}
body:has(#emotionText) .emotion-entry>label.sr-only{position:absolute!important;width:1px!important;height:1px!important;margin:-1px!important;padding:0!important;overflow:hidden!important;clip:rect(0,0,0,0)!important;white-space:nowrap!important}
body:has(#emotionText) #emotionText{
 width:100%;min-height:clamp(190px,55.3cqw,343px);height:clamp(190px,55.3cqw,343px);margin:0;padding:6.5%;resize:vertical;
 background:radial-gradient(ellipse at 73% 35%,rgba(110,34,126,.28),transparent 66%),linear-gradient(145deg,#2F0E3D,#370E46 60%,#26062E)!important;
 border:2px solid #E5BF75!important;border-radius:clamp(16px,4.6cqw,29px)!important;color:#FAF8F5!important;
 box-shadow:0 0 13px rgba(229,191,117,.3),inset 0 0 18px rgba(110,34,126,.25)!important;
 font:400 clamp(16px,4.1cqw,25px)/1.35 system-ui,-apple-system,'Segoe UI',sans-serif;caret-color:#FAF8F5;
}
body:has(#emotionText) #emotionText::placeholder{font:italic 600 clamp(18px,4.8cqw,30px)/1.2 'ANEIRA Reality Cormorant';color:#FAF8F5;opacity:1}
body:has(#emotionText) #analyzeEmotion{
 width:78%;min-height:clamp(46px,13.5cqw,83px);margin:0;padding:8px 12px;white-space:nowrap;
 border:1px solid #FFE6A4!important;border-radius:999px!important;background:linear-gradient(180deg,#FFF0B3,#E9B64B 49%,#C28A29)!important;
 color:#241027!important;box-shadow:0 0 17px rgba(229,191,117,.35)!important;
 font:600 clamp(20px,5.6cqw,35px)/1 'ANEIRA Reality Cormorant'!important;letter-spacing:.01em;
}
body:has(#emotionText) #analysis{width:92%;margin:24px auto}
body:has(#emotionText) #analysis .analysis-card{background:radial-gradient(ellipse at 73% 35%,rgba(110,34,126,.28),transparent 66%),linear-gradient(145deg,#2F0E3D,#370E46 60%,#26062E)!important;box-shadow:0 8px 20px #26062E!important}
body:has(#emotionText) #analysis h2{font-family:'ANEIRA Reality Cormorant';font-weight:600}
body:has(#emotionText) #analysis .gold-button{background:linear-gradient(180deg,#FFF0B3,#E9B64B 49%,#C28A29)!important;border:1px solid #FFE6A4!important;color:#241027!important;border-radius:999px!important}
body:has(#emotionText) #analysis .outline-button{background:linear-gradient(145deg,rgba(35,12,47,.8),#370E46)!important;border:1px solid #E9C17B!important;color:#F6DDB0!important;border-radius:999px!important}
body:has(#emotionText) #emotionStatus:empty{display:none}
body:has(#emotionText) #emotionStatus{width:92%;margin:12px auto}
@media(min-width:760px){body:has(#emotionText)>main,body:has(#emotionText)>.topbar{width:min(620px,max(420px,57vh))}body:has(#emotionText) #emotionText{min-height:200px;height:clamp(200px,30vh,300px)}}
@keyframes aneiraBreathe {
  0%, 100% {
    transform: scale(1) translateY(0);
    filter: drop-shadow(0 0 14px rgba(168, 85, 247, 0.35));
  }
  50% {
    transform: scale(1.018) translateY(-2px);
    filter: drop-shadow(0 0 24px rgba(192, 132, 252, 0.65));
  }
}
.rc-approved-portrait {
  animation: aneiraBreathe 5.5s ease-in-out infinite;
  will-change: transform, filter;
}
@media (prefers-reduced-motion: reduce) {
  .rc-approved-portrait {
    animation: none;
  }
}

"""

def _once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError('Reality Check template anchor changed: ' + old[:100])
    return source.replace(old, new, 1)

MASTER_PLACEHOLDER = (
    "What thought do you need a reality check on right now? "
    "Give me the thought and any important background information."
)


def _master_image(name, height, classes="", extra=""):
    return (
        f'<img class="rc-decoration {classes}" src="/rumination-assets/reality-master-{name}.webp" '
        f'alt="" width="1039" height="{height}" draggable="false" {extra}>'
    )


def install_live_reality_check(stage):
    root = Path(stage) / 'aneira_golden_vault'
    template = root / 'templates' / 'emotion.html'
    static = root / 'static'
    repo = Path(__file__).resolve().parent
    artwork = repo / 'static' / 'reality-master'
    source = template.read_text(encoding='utf-8')
    source = _once(source, '{% block body %}',
        '{% block head %}<link rel="stylesheet" href="/rumination-assets/reality-check.css">'
        '<link rel="stylesheet" href="/rumination-assets/reality-master.css?v=20261216">{% endblock %}\n{% block body %}')
    start = source.index('<section class="hero">')
    end = source.index('</section>', start) + len('</section>')
    if '<h1>Emotion vs. Logic</h1>' not in source[start:end]:
        raise RuntimeError('Reality Check hero heading changed')
    hero = ('<div class="rc-master" data-approved-reality-master="20261216"><section class="hero">'
        '<div class="rc-portrait-window" role="img" aria-label="ANEIRA with black curls and a red pullover hoodie">'
        + _master_image('portrait', 504, 'rc-portrait-still', 'fetchpriority="high"')
        + _master_image('portrait', 504, 'rc-portrait-motion', 'aria-hidden="true"') + '</div>'
        + _master_image('title', 169)
        + '<h1 class="rc-title-sr">Emotion vs. Logic</h1></section>')
    source = source[:start] + hero + source[end:]
    source = _once(source, '<section class="emotion-entry">',
        '<section class="emotion-entry">' + _master_image('input', 391) + _master_image('button', 342))
    source = _once(source, '<label for="emotionText">What is pulling your thoughts right now?</label>',
        f'<label for="emotionText" class="sr-only rc-input-label">{MASTER_PLACEHOLDER}</label>')
    source = _once(source, 'Describe the trigger, what you know happened, and the conclusion you keep returning to.',
        MASTER_PLACEHOLDER)
    source = _once(source, 'EXAMINE THE PATTERN</button></section>', 'REALITY CHECK</button></section></div>')
    template.write_text(source, encoding='utf-8')
    (static / 'reality-check.css').write_text(CSS, encoding='utf-8')
    for name in ('header', 'portrait', 'title', 'input', 'button'):
        (static / f'reality-master-{name}.webp').write_bytes((artwork / f'{name}.webp').read_bytes())
    (static / 'reality-master.css').write_bytes((artwork / 'master.css').read_bytes())
    (static / 'reality-check-cormorant.woff2').write_bytes((repo / 'static' / 'fonts' / 'checkin' / 'cormorant-garamond-600.woff2').read_bytes())
    (static / 'reality-check-font-OFL.txt').write_bytes((repo / 'static' / 'fonts' / 'checkin' / 'OFL.txt').read_bytes())
