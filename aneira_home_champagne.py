"""Approved champagne member home artwork and live controls, scoped to /dashboard/."""
from html import escape
from pathlib import Path
import re

ASSETS = "/static/member-home/garamond-master/"
W, H = 1024, 1536

# Coordinates measured against the original supplied image. These regions are
# only cosmetic; the targets below are the existing authenticated routes.
CARDS = {
    "checkin": ((41, 420, 429, 532), "/dashboard/daily-check-in", "Daily Check-In", ('Track your mood, sleep, focus', 'and daily intentions.')),
    "checkoff": ((595, 420, 983, 532), "/daily-routines", "Daily Check-Off", ('Build, manage and complete', 'your personalized routines', 'and daily action items.')),
    "achievement": ((41, 545, 429, 658), "/achievement-center", "Achievement Center", ('Goal Setting • Routine Setting', 'with Strategy', 'Track progress and achieve results.')),
    "reflection": ((595, 545, 983, 658), "/daily-reflections", "Daily Reflection Diary", ('Process your day, gain clarity', 'and capture key insights.')),
    "breathing": ((40, 746, 505, 858), "/breathing", "Breathing Bubble", ('Interactive breathing with affirmations', 'and acoustic-engineered soothing sounds', 'to calm, reset and regulate.')),
    "sleep": ((518, 746, 985, 858), "/sleep-suite", "Sleep Suite / Soundscapes", ('66 immersive soundscapes with a custom', 'mixer to create your ideal sleep,', 'rest or focus environment.')),
    "affirmations": ((40, 869, 505, 983), "/affirmations", "Intelligent Affirmations", ('AI-generated, personalized affirmations', 'designed for your current mood,', 'goals and life situation.')),
    "sessions": ((518, 869, 985, 983), "/interactive-journaling", "Sessions Hub", ('Interactive Journaling', 'Freestyle • Guided • Gratitude')),
    "rumination": ((40, 995, 505, 1124), "/rumination-hub", "Rumination Hub", ('Cognitive Shuffle & Emotion vs. Logic', 'Interrupt overthinking, separate emotion from fact,', 'gain perspective and make empowered decisions.')),
    "chamber": ((518, 995, 985, 1124), "/disengagement-chamber", "Disengagement Chamber", ('Release, redirect and detach from what', 'no longer serves your peace, boundaries', 'or growth.')),
    "grief": ((40, 1220, 503, 1343), "/grief-hub/", "Grief Hub", ('Compassionate, intelligent support', 'for processing loss, managing emotions', 'and navigating your healing journey.')),
    "dv": ((518, 1220, 985, 1343), "/dv-hub/", "Domestic Violence Hub", ('A safe, private space for education, validation,', 'safety planning and emotionally intelligent', 'support for those recovering from abuse.')),
}

def _bounds(rect, start, end):
    x,y,r,b=rect
    return f"left:{x/W:.8%};top:{(y-start)/(end-start):.8%};width:{(r-x)/W:.8%};height:{(b-y)/(end-start):.8%}"

def _place(tag, cls, rect, start, end, body, attrs=""):
    return f'<{tag} class="{cls}" style="{_bounds(rect,start,end)}" {attrs}>{body}</{tag}>'

def _band(name, start, end, body="", title=None):
    art=(f'<svg class="mh-ch-art" viewBox="0 {start} {W} {end-start}" preserveAspectRatio="none" aria-hidden="true">'
         f'<image href="{ASSETS}champagne-reference.jpg" width="{W}" height="{H}"/>'
         f'<image href="{ASSETS}champagne-type-surfaces.svg" width="{W}" height="{H}"/></svg>')
    return (f'<div class="mh-ch-band mh-ch-{name}" style="--mh-natural:{(end-start)/W*100:.8f}cqw">'
            + art + (f'<h2 class="am-master-sr">{title}</h2>' if title else "") + body + "</div>")

def _cards(keys, start, end):
    content=[]
    for key in keys:
        rect,path,label,lines=CARDS[key]
        description="".join(f'<span class="mh-ch-desc">{escape(line)}</span>' for line in lines)
        content.append(_place("a",f"mh-ch-card mh-ch-card-{key}",rect,start,end,
                              f'<strong>{escape(label)}</strong>'+description,f'href="{path}" data-home-tool="{key}"'))
    return "".join(content)

def _render(affirmation,streak):
    top=_place("a","mh-ch-toplink",(83,0,488,77),0,94,'<span class="am-master-sr">ANEIRA Home</span>','href="/dashboard/"')
    top+=_place("a","mh-ch-toplink",(518,0,783,77),0,94,'<span class="am-master-sr">My ANEIRA</span>','href="/dashboard/"')
    top+=_place("a","mh-ch-toplink",(787,0,1010,77),0,94,'<span class="am-master-sr">My Account</span>','href="/my-account" data-master-link="account"')
    plaque=_place("div","mh-ch-affirmation",(138,199,887,318),94,343,affirmation)
    medal=_place("a","mh-ch-streak",(431,451,594,616),416,667,streak,'href="/dashboard/daily-check-in" aria-label="Check-In Streak"')
    daily=_band("daily-head",343,416,title="Daily Tools")+_band("daily",416,667,_cards(("checkin","checkoff","achievement","reflection"),416,667)+medal)
    core=_band("core-head",667,742,title="Core Tools")+_band("row1",742,863,_cards(("breathing","sleep"),742,863))+_band("row2",863,989,_cards(("affirmations","sessions"),863,989))+_band("row3",989,1135,_cards(("rumination","chamber"),989,1135))
    support=_band("support-head",1135,1217,title="Specialized Support Hubs")+_band("support",1217,1352,_cards(("grief","dv"),1217,1352))
    return ('<div class="mh-champagne" data-member-home-champagne="20261217">'
            +_band("header",0,94,top)+_band("plaque",94,343,plaque,title="Your Daily Affirmation")
            +'<nav aria-label="Daily Tools">'+daily+'</nav>'
            +'<nav id="tools" aria-label="Core Tools">'+core+'</nav>'
            +'<nav id="hubs" aria-label="Specialized Support Hubs">'+support+'</nav>'
            +_band("lotus",1352,1536)+'</div>')

def install_champagne(root: Path, source: Path):
    html_path=root/"dashboard"/"index.html"
    css_path=root/"dashboard"/"member_home.css"
    html=html_path.read_text(encoding="utf-8")
    marker='data-member-home-champagne="20261217"'
    if marker in html:
        return
    start=html.index('<div class="am-master-stage am-horizontal-master am-garamond-master"')
    # The legacy account document and hidden records are retained, including
    # their independent view switch and legacy navigation.
    end=html.index('<div class="am-lower-master"',start)
    stage=html[start:end]
    aff=re.findall(r'<div id="am-affirmation"[^>]*>.*?</div>',stage,re.S)
    count=re.findall(r'<strong id="am-checkin-streak-count"[^>]*>.*?</strong>',stage,re.S)
    if len(aff)!=1 or len(count)!=1 or not stage.rstrip().endswith('</div>'):
        raise RuntimeError("Missing approved member-home dynamic fields")
    html=html[:start]+_render(aff[0],count[0])+html[end:]
    html,n=re.subn(r'(/dashboard/member_home\.css)(?:\?[^"<>]*)?',r'\1?v=20261217-champagne-proportional',html,count=1)
    if n!=1:
        raise RuntimeError("Missing member-home stylesheet")
    # Let the browser keep device chrome outside the artwork; do not pad or stretch the header.
    html=html.replace("initial-scale=1,viewport-fit=cover", "initial-scale=1",1)
    target=root/"static"/"member-home"/"garamond-master"
    for name in ("champagne-reference.jpg","champagne-type-surfaces.svg","eb-garamond-variable.woff2"):
        (target/name).write_bytes((source/name).read_bytes())
    css_path.write_text(css_path.read_text(encoding="utf-8")+"\n"+(source/"champagne.css").read_text(encoding="utf-8"),encoding="utf-8")
    html_path.write_text(html,encoding="utf-8")
