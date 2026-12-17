"""Install the approved horizontal ANEIRA member homepage; presentation only."""
from __future__ import annotations

import re
from collections import Counter
from html import escape
from pathlib import Path

WIDTH, HEIGHT = 1060, 1484
ART = (
    ("header", (0, 0, WIDTH, 96)),
    ("plaque", (0, 96, WIDTH, 410)),
    ("daily", (0, 410, WIDTH, 714)),
    ("core", (0, 714, WIDTH, 1081)),
    ("support", (0, 1081, WIDTH, 1250)),
    ("lotus", (0, 1250, WIDTH, HEIGHT)),
)
LINKS = (
    ("brand", (73, 3, 444, 86), "/dashboard/", "ANEIRA member home"),
    ("account", (808, 7, 1041, 83), "/membership/", "My Account"),
    ("daily-checkin", (50, 470, 432, 540), "/dashboard/daily-check-in", "Daily Check-In"),
    ("daily-routines", (628, 470, 1009, 540), "/daily-routines", "Daily Routines and Check Offs"),
    ("goals", (50, 555, 432, 630), "/goals", "My Goals & Progress"),
    ("daily-reflection", (628, 555, 1009, 630), "/daily-reflections", "Daily Reflection Diary"),
    ("patterns", (299, 639, 762, 702), "/dashboard/check-in-patterns", "Pattern Tracking"),
    ("breathing", (34, 766, 289, 930), "/breathing", "Breathing Bubble"),
    ("sleep", (292, 766, 537, 930), "/sleep-suite", "Sleep Suite / Soundscapes"),
    ("affirmations", (539, 766, 782, 930), "/affirmations", "Affirmations"),
    ("sessions", (785, 766, 1028, 932), "/interactive-journaling", "Sessions Hub"),
    ("rumination", (33, 936, 369, 1071), "/rumination", "Rumination Hub"),
    ("emotion-logic", (371, 936, 690, 1071), "/emotion-vs-logic", "Emotion vs. Logic"),
    ("disengagement", (693, 936, 1028, 1071), "/disengagement-chamber", "Disengagement Chamber"),
    ("grief", (31, 1130, 526, 1249), "/grief-hub/", "Grief Hub"),
    ("dv", (535, 1130, 1029, 1249), "/dv-hub/", "Domestic Violence Hub"),
)
DESCRIPTIONS = {
    "sessions": ("Interactive Journaling", "Freestyle · Guided · Gratitude"),
    "rumination": ("Cognitive Shuffle", "Guided Reflection"),
    "emotion-logic": ("True Reality Check",),
}


def _box(rect):
    x, y, r, b = rect
    return f"left:{x/WIDTH:.12%};top:{y/HEIGHT:.12%};width:{(r-x)/WIDTH:.12%};height:{(b-y)/HEIGHT:.12%}"


def _link(entry):
    key, rect, url, name = entry
    description = "".join(f"<span>{escape(line)}</span>" for line in DESCRIPTIONS.get(key, ()))
    display = "am-sessions-description" if key == "sessions" else "am-master-sr"
    if description:
        description = f'<span class="{display}">{description}</span>'
    return (f'<a class="am-master-link" data-master-link="{key}" style="{_box(rect)}" href="{url}">'
            f'<span class="am-master-sr">{escape(name)}</span>{description}</a>')


def _replace_presentation(html):
    top = re.search(r'<header class="am-topbar">.*?</header>', html, re.S)
    start = html.index('<section class="am-panel am-affirmation-top am-crown-affirmation"')
    end = html.index('<div class="am-bottom-grid">', start)
    if top is None or top.end() > start:
        raise RuntimeError("Expected existing ANEIRA member header")
    section = html[start:end]
    original = Counter(re.findall(r'<a\b[^>]*\bhref="([^"]+)"', top.group() + section))
    expected = Counter(link[2] for link in LINKS)
    expected["/dashboard/daily-check-in"] += 1
    if original != expected:
        raise RuntimeError("Member-home routes changed; no links will be substituted")
    affirmation = re.search(r'<div id="am-affirmation" class="am-affirmation" aria-live="polite">.*?</div>', section, re.S)
    streak = re.search(r'<strong id="am-checkin-streak-count" aria-live="polite">.*?</strong>', section, re.S)
    if not affirmation or not streak:
        raise RuntimeError("Missing existing affirmation or streak")
    art = "".join(
        f'<img class="am-master-art" alt="" decoding="async" draggable="false" '
        f'width="{WIDTH}" height="{rect[3]-rect[1]}" style="{_box(rect)}" '
        f'src="/static/member-home/horizontal/{key}.webp">' for key, rect in ART
    )
    stage = (
        '<div class="am-master-stage am-horizontal-master" data-approved-home-master="20261216">'
        + art
        + '<header class="am-master-header" aria-label="Member header">' + "".join(map(_link, LINKS[:2])) + "</header>"
        + '<section class="am-master-affirmation" aria-labelledby="am-affirmation-title"><div class="am-daily-content">'
        + '<h2 id="am-affirmation-title" class="am-master-sr">Your Daily Affirmation</h2>'
        + affirmation.group() + "</div></section>"
        + '<nav class="am-master-daily" aria-labelledby="am-daily-tools-title">'
        + '<h3 id="am-daily-tools-title" class="am-master-sr">Daily Tools</h3>'
        + "".join(map(_link, LINKS[2:4]))
        + f'<a class="am-master-link am-master-streak" style="{_box((452,459,610,644))}" '
        + 'href="/dashboard/daily-check-in" aria-label="Check-In Streak">' + streak.group() + "</a>"
        + "".join(map(_link, LINKS[4:7])) + "</nav>"
        + '<section id="tools" aria-label="Core Tools">' + "".join(map(_link, LINKS[7:14])) + "</section>"
        + '<section id="hubs" aria-label="Specialized Support Hubs">' + "".join(map(_link, LINKS[14:])) + "</section>"
        + "</div>"
    )
    result = html[:top.start()] + html[top.end():start] + stage + html[end:]
    if Counter(re.findall(r'\bid="([^"]+)"', html)) != Counter(re.findall(r'\bid="([^"]+)"', result)):
        raise RuntimeError("Visual installation would change existing live element IDs")
    return result


def install_home_master(root: Path):
    source = Path(__file__).with_name("static") / "member-home" / "horizontal"
    target = root / "static" / "member-home" / "horizontal"
    target.mkdir(parents=True, exist_ok=True)
    for key, _ in ART:
        name = key + ".webp"
        (target/name).write_bytes((source/name).read_bytes())
    html_path = root / "dashboard" / "index.html"
    css_path = root / "dashboard" / "member_home.css"
    html = html_path.read_text(encoding="utf-8")
    new = html if "am-horizontal-master" in html else _replace_presentation(html)
    if new != html:
        html_path.write_text(new, encoding="utf-8")

    # Keep the relocated account view, its records, and billing JS unchanged.
    from aneira_home_lower_master import install_home_lower_master
    install_home_lower_master(root)

    css = css_path.read_text(encoding="utf-8")
    if "ANEIRA_HORIZONTAL_MASTER_20261216" not in css:
        base = source.parent / "master" / "approved.css"
        css_path.write_text(css.rstrip()+"\n"+base.read_text(encoding="utf-8")+"\n"
                            +(source/"layout.css").read_text(encoding="utf-8"), encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")
    new, changed = re.subn(r'(/dashboard/member_home\.css)(?:\?[^"<>]*)?',
                          r'\1?v=20261216-horizontal-master', html, count=1)
    if changed != 1:
        raise RuntimeError("Expected member homepage stylesheet")
    if new != html:
        html_path.write_text(new, encoding="utf-8")
