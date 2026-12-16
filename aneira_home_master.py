"""Presentation-only installation of the owner-approved ANEIRA Member Home master."""
from __future__ import annotations
from collections import Counter
from html import escape
from pathlib import Path
import re

ART = (
    ("header", (0, 0, 1024, 103)),
    ("plaque", (0, 103, 1024, 416)),
    ("daily-left", (0, 416, 414, 659)),
    ("jewel", (414, 416, 617, 659)),
    ("daily-right", (617, 416, 1024, 659)),
    ("patterns", (0, 659, 1024, 740)),
    ("core", (0, 740, 542, 1408)),
    ("hubs-lotus", (542, 740, 1024, 1408)),
    ("activity-progress", (0, 1408, 1024, 1536)),
)
LINKS = (
    ("brand", (77,7,441,87), "/dashboard/", "ANEIRA member home"),
    ("account", (792,15,997,75), "/membership/", "My Account"),
    ("daily-checkin", (43,466,406,554), "/dashboard/daily-check-in", "Daily Check-In"),
    ("daily-routines", (620,462,987,555), "/daily-routines", "Daily Routines and Check Offs"),
    ("goals", (39,557,413,656), "/goals", "My Goals & Progress"),
    ("daily-reflection", (619,558,988,655), "/daily-reflections", "Daily Reflection Diary"),
    ("patterns", (288,659,735,736), "/dashboard/check-in-patterns", "Pattern Tracking"),
    ("breathing", (40,805,286,930), "/breathing", "Breathing Bubble"),
    ("sleep", (291,805,531,932), "/sleep-suite", "Sleep Suite / Soundscapes"),
    ("affirmations", (39,934,286,1048), "/affirmations", "Affirmations"),
    ("sessions", (288,933,534,1156), "/interactive-journaling", "Sessions Hub: Interactive Journaling, Freestyle, Guided, Gratitude"),
    ("rumination", (38,1049,289,1242), "/rumination", "Rumination Hub: Cognitive Shuffle and Guided Reflection"),
    ("emotion-logic", (292,1158,536,1293), "/emotion-vs-logic", "Emotion vs. Logic: True Reality Check"),
    ("disengagement", (41,1244,291,1373), "/disengagement-chamber", "Disengagement Chamber"),
    ("grief", (548,804,774,940), "/grief-hub/", "Grief Hub"),
    ("dv", (777,804,986,940), "/dv-hub/", "Domestic Violence Hub"),
)

def _box(rect):
    x,y,r,b=rect
    return f"left:{x/1024:.12%};top:{y/1536:.12%};width:{(r-x)/1024:.12%};height:{(b-y)/1536:.12%}"

def _link(entry):
    key,rect,url,name=entry
    return f'<a class="am-master-link" data-master-link="{key}" style="{_box(rect)}" href="{url}"><span class="am-master-sr">{escape(name)}</span></a>'

def _replace_presentation(html):
    top=re.search(r'<header class="am-topbar">.*?</header>',html,re.S)
    start=html.index('<section class="am-panel am-affirmation-top am-crown-affirmation"')
    end=html.index('<div class="am-bottom-grid">',start)
    section=html[start:end]
    if top is None: raise RuntimeError("Expected ANEIRA member header")
    old_links=Counter(re.findall(r'<a\b[^>]*\bhref="([^"]+)"',top.group()+section))
    expected=Counter(link[2] for link in LINKS)
    expected["/dashboard/daily-check-in"]+=1
    if old_links != expected:raise RuntimeError("Member-home routes changed; do not substitute")
    affirmation=re.search(r'<div id="am-affirmation" class="am-affirmation" aria-live="polite">.*?</div>',section,re.S)
    streak=re.search(r'<strong id="am-checkin-streak-count" aria-live="polite">.*?</strong>',section,re.S)
    if not (affirmation and streak):raise RuntimeError("Missing existing live member-home fields")
    art=''.join(f'<img class="am-master-art" alt="" decoding="async" draggable="false" style="{_box(rect)}" src="/static/member-home/master/{key}.webp">' for key,rect in ART)
    stage=(
        '<div class="am-master-stage" data-approved-home-master="20261216">'
        +art
        +'<header class="am-master-header" aria-label="Member header">'+''.join(map(_link,LINKS[:2]))+'</header>'
        +'<section class="am-master-affirmation" aria-labelledby="am-affirmation-title"><div class="am-daily-content">'
        +'<h2 id="am-affirmation-title" class="am-master-sr">Your Daily Affirmation</h2>'
        +affirmation.group()+'</div></section>'
        +'<nav class="am-master-daily" aria-labelledby="am-daily-tools-title">'
        +'<h3 id="am-daily-tools-title" class="am-master-sr">Daily Tools</h3>'
        +''.join(map(_link, LINKS[2:4]))
        +f'<a class="am-master-link am-master-streak" style="{_box((420,397,612,662))}" href="/dashboard/daily-check-in" aria-label="Check-In Streak">'
        +streak.group()+'</a>'+''.join(map(_link,LINKS[4:7]))+'</nav>'
        +'<section id="tools" aria-label="Core Tools">'+''.join(map(_link,LINKS[7:14]))+'</section>'
        +'<section id="hubs" aria-label="Specialized Support Hubs">'+''.join(map(_link,LINKS[14:]))+'</section>'
        +'</div>'
    )
    result=html[:start]+stage+html[end:]
    result=result[:top.start()]+result[top.end():]
    result,n=re.subn(r'(/dashboard/member_home\.css)(?:\?[^"]*)?',r'\1?v=approved-master-20261216',result,count=1)
    if n!=1 or Counter(re.findall(r'\bid="([^"]+)"',html))!=Counter(re.findall(r'\bid="([^"]+)"',result)):
        raise RuntimeError("Approved visual overlay would alter live identifiers")
    return result

def install_home_master(root: Path):
    source=Path(__file__).with_name("static")/"member-home"/"master"
    target=Path(root)/"static"/"member-home"/"master"
    target.mkdir(parents=True,exist_ok=True)
    for key,_ in ART:
        name=key+".webp"
        (target/name).write_bytes((source/name).read_bytes())
    html_path=Path(root)/"dashboard"/"index.html"
    css_path=Path(root)/"dashboard"/"member_home.css"
    html=html_path.read_text(encoding="utf-8")
    css=css_path.read_text(encoding="utf-8")
    new=html if 'data-approved-home-master="20261216"' in html else _replace_presentation(html)
    if new!=html:html_path.write_text(new,encoding="utf-8")
    if "ANEIRA_APPROVED_ART_MASTER_20261216" not in css:
        css_path.write_text(css.rstrip()+"\n"+(source/"approved.css").read_text(encoding="utf-8"),encoding="utf-8")
    # Install the approved lower artwork after the unchanged upper presentation.
    from aneira_home_lower_master import install_home_lower_master
    install_home_lower_master(Path(root))
