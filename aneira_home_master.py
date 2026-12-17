"""Install the approved horizontal ANEIRA member homepage; presentation only."""
from __future__ import annotations

import re
from collections import Counter
from html import escape
from pathlib import Path

WIDTH, HEIGHT = 1064, 1478
ART = (
    ("header", (0, 0, WIDTH, 71)),
    ("plaque", (0, 71, WIDTH, 340)),
    ("daily-tools", (0, 340, WIDTH, 605)),
    ("daily-pattern", (0, 605, WIDTH, 708)),
    ("core-first", (0, 708, WIDTH, 927)),
    ("core-second", (0, 927, WIDTH, 1099)),
    ("support", (0, 1099, WIDTH, 1293)),
    ("lotus", (0, 1293, WIDTH, HEIGHT)),
)
LINKS = (
    ("brand", (100, 3, 715, 66), "/dashboard/", "ANEIRA member home"),
    ("account", (808, 5, 1040, 64), "/membership/", "My Account"),
    ("daily-checkin", (50, 389, 438, 488), "/dashboard/daily-check-in", "Daily Check-In"),
    ("daily-routines", (625, 389, 1016, 488), "/daily-routines", "Daily Routines and Check Offs"),
    ("goals", (48, 501, 440, 601), "/goals", "My Goals & Progress"),
    ("daily-reflection", (623, 501, 1016, 601), "/daily-reflections", "Daily Reflection Diary"),
    ("patterns", (275, 609, 790, 695), "/dashboard/check-in-patterns", "Pattern Tracking"),
    ("breathing", (42, 758, 292, 924), "/breathing", "Breathing Bubble"),
    ("sleep", (295, 758, 541, 924), "/sleep-suite", "Sleep Suite / Soundscapes"),
    ("affirmations", (542, 758, 788, 924), "/affirmations", "Intelligent Affirmations"),
    ("sessions", (789, 758, 1025, 924), "/interactive-journaling", "Sessions Hub"),
    ("rumination", (43, 930, 374, 1085), "/rumination", "Rumination Hub"),
    ("emotion-logic", (377, 930, 689, 1085), "/emotion-vs-logic", "Emotion vs. Logic"),
    ("disengagement", (692, 930, 1024, 1085), "/disengagement-chamber", "Disengagement Chamber"),
    ("grief", (29, 1154, 524, 1291), "/grief-hub/", "Grief Hub"),
    ("dv", (529, 1154, 1037, 1291), "/dv-hub/", "Domestic Violence Hub"),
)
DESCRIPTIONS = {
    "daily-checkin": ("Track your mood, sleep, focus and daily intentions.",),
    "daily-routines": ("Build, manage and complete your personalized routines.",),
    "goals": ("Set goals, take action, and track your progress.",),
    "daily-reflection": ("Process your day, gain clarity and capture key insights.",),
    "patterns": ("Identify emotional, behavioral and situational patterns over time.",),
    "breathing": ("Guided breathing cycles with acoustic-engineered soothing sounds to calm, reset and regulate.",),
    "sleep": ("66 immersive soundscapes with a custom mixer to create your ideal sleep, rest or focus environment.",),
    "affirmations": ("AI-generated, personalized affirmations designed for your current mood, goals and life situation.",),
    "sessions": ("Interactive Journaling: Freestyle • Guided • Gratitude",),
    "rumination": ("Cognitive Shuffle & Emotion vs. Logic to interrupt overthinking and gain perspective.",),
    "emotion-logic": ("A True Reality Check to separate emotion from fact, gain clarity and make empowered decisions.",),
    "disengagement": ("Release, redirect and detach from what no longer serves your peace, boundaries or growth.",),
    "grief": ("Compassionate, intelligent support for processing loss, managing emotions and navigating your healing journey.",),
    "dv": ("A safe, private space for education, validation, safety planning and emotionally intelligent support for those experiencing or recovering from abuse.",),
}


# The desktop composition is unchanged. Mobile adds space between these
# exact artwork slices using rows from the same master, not scaled cards.
BANDS = (71, 340, 605, 708, 927, 1099, 1293)
SEAMS = (
    ("after-plaque", 340, 1, "0.13"), ("after-daily", 605, 2, "0.15"),
    ("after-pattern", 708, 3, "0.19"), ("after-core-first", 927, 4, "0.12"),
    ("after-core", 1099, 5, "0.20"), ("before-lotus", 1293, 6, "0.21"),
)

def _box(rect):
    x, y, r, b = rect
    band = sum(y >= boundary for boundary in BANDS)
    return (f"left:{x/WIDTH:.12%};top:{y/HEIGHT:.12%};width:{(r-x)/WIDTH:.12%};height:{(b-y)/HEIGHT:.12%};"
            f"--mh-start:{y/WIDTH*100:.10f}cqw;--mh-size:{(b-y)/WIDTH*100:.10f}cqw;"
            f"--mh-shift:var(--mh-band-{band})")


def _link(entry):
    key, rect, url, name = entry
    description = "".join(f"<span>{escape(line)}</span>" for line in DESCRIPTIONS.get(key, ()))
    display = "am-master-sr"
    if description:
        description = f'<span class="{display}">{description}</span>'
    return (f'<a class="am-master-link" data-master-link="{key}" style="{_box(rect)}" href="{url}">'
            f'<span class="am-master-sr">{escape(name)}</span>{description}</a>')



def _core_second_row():
    # This artwork band originally included a third, redundant Reality Check tile.
    # Keep the original perimeter, but render the two remaining controls as live text.
    rumination = "Cognitive Shuffle & Emotion vs. Logic to interrupt overthinking and gain perspective."
    disengagement = DESCRIPTIONS["disengagement"][0]
    options = (
        ("rumination", "/rumination", "Rumination Hub", rumination),
        ("disengagement", "/disengagement-chamber", "Disengagement Chamber", disengagement),
    )
    return ('<div class="am-home-core-pair" style="'+_box((36,927,1029,1089))+'">'
            + "".join(f'<a class="am-home-core-card" data-master-link="{key}" href="{url}">'
                      f'<strong>{escape(label)}</strong><span>{escape(description)}</span></a>'
                      for key, url, label, description in options)
            + "</div>")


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
    def art(key, rect):
        return (f'<img class="am-master-art" alt="" decoding="async" draggable="false" '
                f'width="{WIDTH}" height="{rect[3]-rect[1]}" style="{_box(rect)}" '
                f'src="/static/member-home/garamond-master/{key}.webp">')

    separators = "".join(
        f'<img class="am-fit-seam" alt="" draggable="false" '
        f'style="--mh-seam-start:{y/WIDTH*100:.10f}cqw;--mh-shift:var(--mh-band-{previous});'
        f'--mh-fraction:{fraction}" src="/static/member-home/garamond-master/{key}.webp">'
        for key, y, previous, fraction in SEAMS
    )
    stage = (
        '<div class="am-master-stage am-horizontal-master am-garamond-master" data-approved-home-master="20261216">'
        + "".join(art(key, rect) for key, rect in ART[1:])
        + separators
        + '<header class="am-master-header am-fit-header" aria-label="Member header">'
        + art(*ART[0]) + "".join(map(_link, LINKS[:2])) + "</header>"
        + '<section class="am-master-affirmation" aria-labelledby="am-affirmation-title"><div class="am-daily-content">'
        + '<h2 id="am-affirmation-title" class="am-master-sr">Your Daily Affirmation</h2>'
        + affirmation.group() + "</div></section>"
        + '<nav class="am-master-daily" aria-labelledby="am-daily-tools-title">'
        + '<h3 id="am-daily-tools-title" class="am-master-sr">Daily Tools</h3>'
        + "".join(map(_link, LINKS[2:4]))
        + f'<a class="am-master-link am-master-streak" style="{_box((446,380,617,573))}" '
        + 'href="/dashboard/daily-check-in" aria-label="Check-In Streak">' + streak.group() + "</a>"
        + "".join(map(_link, LINKS[4:7])) + "</nav>"
        + '<section id="tools" aria-label="Core Tools">' + "".join(map(_link, LINKS[7:11])) + _core_second_row() + "</section>"
        + '<section id="hubs" aria-label="Specialized Support Hubs">' + "".join(map(_link, LINKS[14:])) + "</section>"
        + "</div>"
    )
    result = html[:top.start()] + html[top.end():start] + stage + html[end:]
    if Counter(re.findall(r'\bid="([^"]+)"', html)) != Counter(re.findall(r'\bid="([^"]+)"', result)):
        raise RuntimeError("Visual installation would change existing live element IDs")
    return result


def _match_reality_check_screen(html: str) -> str:
    """Use the same edge-to-edge browser chrome as the Reality Check document."""
    head = re.search(r"<head\b[^>]*>.*?</head\s*>", html, re.I | re.S)
    if head is None:
        raise RuntimeError("Member homepage head missing")
    clean = re.sub(
        r"""<meta\b(?=[^>]*\bname\s*=\s*["'](?:viewport|theme-color)["'])[^>]*>\s*""",
        "", head.group(), flags=re.I,
    )
    edge = (
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        '<meta name="theme-color" content="#140D1D">\n'
    )
    clean = re.sub(r"</head\s*>", edge + "</head>", clean, count=1, flags=re.I)
    return html[:head.start()] + clean + html[head.end():]


def install_home_master(root: Path):
    source = Path(__file__).with_name("static") / "member-home" / "garamond-master"
    target = root / "static" / "member-home" / "garamond-master"
    target.mkdir(parents=True, exist_ok=True)
    for key in [part[0] for part in ART] + [seam[0] for seam in SEAMS]:
        name = key + ".webp"
        (target/name).write_bytes((source/name).read_bytes())
    for font_file in ("eb-garamond-700.woff2", "EB-Garamond-OFL.txt"):
        (target/font_file).write_bytes((source/font_file).read_bytes())
    html_path = root / "dashboard" / "index.html"
    css_path = root / "dashboard" / "member_home.css"
    html = html_path.read_text(encoding="utf-8")
    if 'data-member-home-champagne="20261217"' in html:
        return
    new = html if "am-horizontal-master" in html else _replace_presentation(html)
    if 'data-master-link="emotion-logic"' in new:
        old_links = r'<a\b(?=[^>]*\bdata-master-link="(?:rumination|emotion-logic|disengagement)")[^>]*>.*?</a>'
        matches = list(re.finditer(old_links, new, re.S))
        if len(matches) != 3:
            raise RuntimeError("Expected the original three Core Tools shortcuts")
        start, end = matches[0].start(), matches[-1].end()
        if "".join(m.group() for m in matches) != new[start:end]:
            raise RuntimeError("Core Tools shortcuts must be adjacent")
        new = new[:start] + _core_second_row() + new[end:]
    if 'data-master-link="emotion-logic"' in new:
        raise RuntimeError("Reality Check must be reached through the home Rumination Hub")
    new = _match_reality_check_screen(new)
    if new != html:
        html_path.write_text(new, encoding="utf-8")

    # Keep the relocated account view, its records, and billing JS unchanged.
    from aneira_home_lower_master import install_home_lower_master
    install_home_lower_master(root)

    css = css_path.read_text(encoding="utf-8")
    if "ANEIRA_GARAMOND_VIEWPORT_20261216" not in css:
        base = source.parent / "master" / "approved.css"
        css_path.write_text(css.rstrip()+"\n"+base.read_text(encoding="utf-8")+"\n"
                            +(source/"layout.css").read_text(encoding="utf-8"), encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")
    new, changed = re.subn(r'(/dashboard/member_home\.css)(?:\?[^"<>]*)?',
                          r'\1?v=20261216-garamond-core-pair', html, count=1)
    if changed != 1:
        raise RuntimeError("Expected member homepage stylesheet")
    if new != html:
        html_path.write_text(new, encoding="utf-8")

    from aneira_home_champagne import install_champagne
    install_champagne(root, source)
