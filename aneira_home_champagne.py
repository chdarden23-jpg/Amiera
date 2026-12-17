"""Approved champagne member home artwork and live controls, scoped to /dashboard/."""
from html import escape
from pathlib import Path
import re

ASSETS = "/static/member-home/garamond-master/"

# Authenticated routes and approved live labels; no geometry or hit maps.
CARDS = {
    "checkin": ("/dashboard/daily-check-in", "Daily Check-In", ('Track your mood, sleep, focus', 'and daily intentions.')),
    "checkoff": ("/daily-routines", "Daily Check-Off", ('Build, manage and complete', 'your personalized routines', 'and daily action items.')),
    "achievement": ("/achievement-center", "Achievement Center", ('Goal Setting • Routine Setting', 'with Strategy', 'Track progress and achieve results.')),
    "reflection": ("/daily-reflections", "Daily Reflection Diary", ('Process your day, gain clarity', 'and capture key insights.')),
    "breathing": ("/breathing", "Breathing Bubble", ('Interactive breathing with affirmations', 'and acoustic-engineered soothing sounds', 'to calm, reset and regulate.')),
    "sleep": ("/sleep-suite", "Sleep Suite / Soundscapes", ('66 immersive soundscapes with a custom', 'mixer to create your ideal sleep,', 'rest or focus environment.')),
    "affirmations": ("/affirmations", "Intelligent Affirmations", ('AI-generated, personalized affirmations', 'designed for your current mood,', 'goals and life situation.')),
    "sessions": ("/interactive-journaling", "Sessions Hub", ('Interactive Journaling', 'Freestyle • Guided • Gratitude')),
    "rumination": ("/rumination-hub", "Rumination Hub", ('Cognitive Shuffle & Emotion vs. Logic', 'Interrupt overthinking, separate emotion from fact,', 'gain perspective and make empowered decisions.')),
    "chamber": ("/disengagement-chamber", "Disengagement Chamber", ('Release, redirect and detach from what', 'no longer serves your peace, boundaries', 'or growth.')),
    "grief": ("/grief-hub/", "Grief Hub", ('Compassionate, intelligent support', 'for processing loss, managing emotions', 'and navigating your healing journey.')),
    "dv": ("/dv-hub/", "Domestic Violence Hub", ('A safe, private space for education, validation,', 'safety planning and emotionally intelligent', 'support for those recovering from abuse.')),
}

def _art(name, cls=""):
    return f'<img class="mh-piece {cls}" src="{ASSETS}pieces/{name}.webp" alt="" aria-hidden="true">'


def _cards(keys):
    content = []
    for key in keys:
        path, label, lines = CARDS[key]
        if key == "achievement":
            # Preserve the deliberate break before the closing description.
            lines = (" ".join(lines[:2]), lines[2])
        elif key != "sessions" and key != "rumination":
            lines = (" ".join(lines),)
        elif key == "rumination":
            lines = (lines[0], " ".join(lines[1:]))
        description = "".join(f'<span class="mh-ch-desc">{escape(line)}</span>' for line in lines)
        content.append(f'<a href="{path}" class="mh-ch-card" data-home-tool="{key}">'
                       f'<strong>{escape(label)}</strong>{description}</a>')
    return "".join(content)


def _heading(name, title):
    return f'<h2 class="mh-ch-heading"><span class="am-master-sr">{title}</span>{_art(name)}</h2>'


def _render(affirmation, streak):
    return (
        '<div class="mh-champagne" data-member-home-champagne="20261217">'
        '<header class="mh-ch-header">'
        + _art("nav") +
        '<a href="/dashboard/"><span class="am-master-sr">ANEIRA Home</span></a>'
        '<a href="/dashboard/"><span class="am-master-sr">My ANEIRA</span></a>'
        '<a href="/my-account" data-master-link="account"><span class="am-master-sr">My Account</span></a>'
        '</header>'
        '<section class="mh-ch-plaque" aria-label="Your Daily Affirmation">'
        + affirmation + '</section>'
        '<nav class="mh-ch-section mh-ch-daily-section" aria-label="Daily Tools">'
        + _heading("daily", "Daily Tools") +
        '<div class="mh-ch-grid mh-ch-daily">'
        + _cards(("checkin", "checkoff", "achievement", "reflection")) +
        '<a class="mh-ch-streak" href="/dashboard/daily-check-in" aria-label="Check-In Streak">'
        + _art("medallion") + streak +
        '</a></div></nav>'
        '<nav class="mh-ch-section" id="tools" aria-label="Core Tools">'
        + _heading("core", "Core Tools") +
        '<div class="mh-ch-grid">'
        + _cards(("breathing", "sleep", "affirmations", "sessions", "rumination", "chamber")) +
        '</div></nav>'
        '<nav class="mh-ch-section" id="hubs" aria-label="Specialized Support Hubs">'
        + _heading("support", "Specialized Support Hubs") +
        '<div class="mh-ch-grid">' + _cards(("grief", "dv")) +
        '</div></nav>'
        '<footer class="mh-ch-footer">' + _art("lotus") + '</footer></div>'
    )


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
    html,n=re.subn(r'(/dashboard/member_home\.css)(?:\?[^"<>]*)?',r'\1?v=20261217-champagne-responsive',html,count=1)
    if n!=1:
        raise RuntimeError("Missing member-home stylesheet")
    # Let the browser keep device chrome outside the artwork; do not pad or stretch the header.
    html=html.replace("initial-scale=1,viewport-fit=cover", "initial-scale=1",1)
    target=root/"static"/"member-home"/"garamond-master"
    for asset in ((source/"eb-garamond-variable.woff2"), *(source/"pieces").glob("*.webp")):
        dest=target/asset.relative_to(source)
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(asset.read_bytes())
    css_path.write_text(css_path.read_text(encoding="utf-8")+"\n"+(source/"champagne.css").read_text(encoding="utf-8"),encoding="utf-8")
    html_path.write_text(html,encoding="utf-8")
