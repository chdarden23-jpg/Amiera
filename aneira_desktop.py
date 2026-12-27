"""Attach ANEIRA's responsive and desktop style foundations to HTML templates.
Frontend presentation only: no route, data, JavaScript, or feature changes.
"""
import re
from html import escape
from pathlib import Path

_STYLESHEET = Path(__file__).with_name("aneira_desktop.css")
_RESPONSIVE_STYLESHEET = Path(__file__).with_name("aneira_responsive.css")
_RESPONSIVE_LINK = '<link rel="stylesheet" href="/static/aneira_responsive.css">'
_DESKTOP_LINK = '<link rel="stylesheet" href="/static/aneira_desktop.css" media="(min-width: 1200px)">'
_VIEWPORT_TAG = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
_THEME_TAG = '<meta name="theme-color" content="#2D1E3E">'
_LANDING_TITLE = "ANEIRA | Sleep, Self-Care, Habits & Personal Growth"
_LANDING_DESCRIPTION = "Sleep sounds, personalized affirmations, habit tracking, smart goals, interactive journaling and tools for overthinking. One app. Membership from $7/month."
_LANDING_TITLE_TAG = re.compile(r"<title\b[^>]*>[^<]*</title\s*>", re.IGNORECASE)
_LANDING_DESCRIPTION_TAG = re.compile(r'<meta\s+name="description"\s+content="[^"]*"\s*/?>', re.IGNORECASE)
_LANDING_HEADLINE = "Your Entire Toolkit For $7"
_LANDING_FEATURE_LINES = (
    ("Sleep & Soundscapes",),
    ("Intelligent Goals,", "Habits & Routines",),
    ("Personalized Daily", "Affirmations",),
    ("Interactive Journaling",),
    ("Mood Tracking &", "Pattern Intelligence",),
    ("Interactive Breathing Bubble", "with Affirmations",),
    ("Overthinking &", "Rumination Interruption",),
    ("Nervous System &", "Emotional Regulation",),
    ("Grief & Loss Recovery",),
    ("Betrayal &", "Heartbreak Recovery",),
    ("Trauma Bond &", "Emotional Disengagement",),
    ("Domestic Violence &", "Coercive Control",),
)
_LANDING_FEATURES = tuple(" ".join(parts) for parts in _LANDING_FEATURE_LINES)
_LANDING_HEADING_TAG = re.compile(
    r'(<h2 class="aneira-toolkit-title">)[^<]*(</h2>)'
)
_LANDING_FEATURE_ITEM = (
    r'<div class="aneira-editorial-feature">'
    r'<span class="aneira-feature-star" aria-hidden="true">✦</span>'
    r'<span>(?:[^<]|<br class="aneira-mobile-copy-break">)*</span></div>'
)
_LANDING_FEATURE_LIST = re.compile(
    r'(<div class="aneira-editorial-grid" aria-label="ANEIRA membership features">)'
    r'(?:' + _LANDING_FEATURE_ITEM + r')+'
)
_CHECKIN_THEME_TAG = '<meta name="theme-color" content="#F4CFDD">'
_HTML = re.compile(r"<html\b[^>]*>", re.IGNORECASE)
_HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
_TITLE_END = re.compile(r"</title\s*>", re.IGNORECASE)
_VIEWPORT_META = re.compile(r"<meta\b(?=[^>]*\bname\s*=\s*['\"]?viewport\b)[^>]*>", re.IGNORECASE)
_THEME_META = re.compile(r"<meta\b(?=[^>]*\bname\s*=\s*['\"]?theme-color\b)[^>]*>", re.IGNORECASE)
_RESPONSIVE_META = re.compile(r"<link\b(?=[^>]*\bhref\s*=\s*['\"]?/static/aneira_responsive\.css\b)[^>]*>", re.IGNORECASE)
_DESKTOP_META = re.compile(r"<link\b(?=[^>]*\bhref\s*=\s*['\"]?/static/aneira_desktop\.css\b)[^>]*>", re.IGNORECASE)

def add_desktop_layout(html: str, name: str) -> str:
    """Normalize viewport and edge chrome without overriding page-specific artwork."""
    if name == "breathing-hub-breathing-bubble" and 'data-aneira-breathing-library="true"' in html:
        return html
    # The owner-authorized fixed Daily Check-In owns its responsive layout
    # and browser chrome. Other documents keep the existing desktop adapter.
    if name in {"dashboard-daily-checkin", "dashboard-daily-check-in"} and 'data-aneira-daily-checkin-native="true"' in html:
        return html
    # Remove invented compound brand labels from text nodes only.
    # Preserve ANEIRA, functional tool headings, all attributes and scripts.
    # Repair the exact compound label in visible HTML text, never attributes or URLs.
    if name in {"dashboard-index", "dashboard-daily-checkin", "dashboard-daily-check-in"}:
        html = re.sub(r'(?<=>)([^<>]*?)\bDailyCheck-In\b(?=[^<>]*<)',
                      lambda m: m.group(1) + "Daily Check-In", html)
    if name in {"dashboard-daily-checkin", "dashboard-daily-check-in"}:
        # Preserve the approved Daily Check-In eyebrow, including its word spacing.
        html = re.sub(
            r'(<span\b[^>]*class=["\']brand-label["\'][^>]*>)([^<]*?)DAILY\s*TOOLS(\s*</span>)',
            lambda m: m.group(1) + m.group(2) + 'DAILY TOOLS' + m.group(3),
            html,
            flags=re.IGNORECASE,
        )
    else:
        html = re.sub(
            r'(?i)(?P<left>>[\s]*)ANEIRA[\s]*[•·/][\s]*[A-Z][A-Z0-9 &;.,:–—/-]{2,74}(?=[\s]*<)',
            lambda m: m.group('left') + 'ANEIRA', html,
        )
    if not _HTML.search(html):
        return html
    if name == "static-public-landing":
        html = html.replace(
            '<a class="aneira-trial-link" href="/membership/#startTrial">Free 24-Hour Trial</a>',
            "",
            1,
        )
        head_end = _HEAD_END.search(html)
        if head_end:
            head, rest = html[:head_end.start()], html[head_end.start():]
            head = _LANDING_TITLE_TAG.sub(lambda _: f"<title>{escape(_LANDING_TITLE)}</title>", head, count=1)
            description = f'<meta name="description" content="{escape(_LANDING_DESCRIPTION)}">'
            head = _LANDING_DESCRIPTION_TAG.sub(lambda _: description, head, count=1)
            html = head + rest
        html = _LANDING_HEADING_TAG.sub(
            lambda m: m[1] + escape(_LANDING_HEADLINE) + m[2], html, count=1
        )
        items = "".join(
            '<div class="aneira-editorial-feature">'
            '<span class="aneira-feature-star" aria-hidden="true">✦</span>'
            '<span>' + ' <br class="aneira-mobile-copy-break">'.join(map(escape, parts)) + '</span></div>'
            for parts in _LANDING_FEATURE_LINES
        )
        html = _LANDING_FEATURE_LIST.sub(lambda m: m[1] + items, html, count=1)
    theme_tag = _CHECKIN_THEME_TAG if name in {"dashboard-daily-checkin", "dashboard-daily-check-in"} else _THEME_TAG
    # A second installer pass must leave approved HTML byte-for-byte unchanged.
    if (all(tag in html for tag in (_VIEWPORT_TAG, theme_tag, _RESPONSIVE_LINK, _DESKTOP_LINK))
            and "data-aneira-layout=" in _HTML.search(html).group(0)):
        return html

    def mark(match: re.Match) -> str:
        tag = match.group(0)
        if re.search(r"\bdata-aneira-layout\s*=", tag, re.IGNORECASE):
            return tag
        return tag[:-1] + f' data-aneira-layout="{name}">'

    html = _HTML.sub(mark, html, count=1)
    for meta in (_VIEWPORT_META, _THEME_META, _RESPONSIVE_META, _DESKTOP_META):
        html = meta.sub("", html)
    insertion = "\n".join((
        _VIEWPORT_TAG, theme_tag, _RESPONSIVE_LINK, _DESKTOP_LINK
    )) + "\n"
    position = _HEAD_END.search(html)
    if position:
        return html[:position.start()] + insertion + html[position.start():]
    position = _TITLE_END.search(html)
    if position:
        return html[:position.end()] + insertion + html[position.end():]
    return html

def install_desktop_layouts(root: Path) -> None:
    static_dir = root / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    (static_dir / "aneira_desktop.css").write_bytes(_STYLESHEET.read_bytes())
    (static_dir / "aneira_responsive.css").write_bytes(_RESPONSIVE_STYLESHEET.read_bytes())
    for template in root.rglob("*.html"):
        name = "-".join(template.relative_to(root).with_suffix("").parts).replace("_", "-")
        original = template.read_text(encoding="utf-8")
        updated = add_desktop_layout(original, name)
        if updated != original:
            template.write_text(updated, encoding="utf-8")
