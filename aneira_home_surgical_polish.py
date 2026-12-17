"""ANEIRA dashboard-only surgical layout and script typography repair."""
from __future__ import annotations
from pathlib import Path
import re

MARKER = "ANEIRA_HOME_SURGICAL_POLISH_20261215"

CSS = r"""
/* ANEIRA_HOME_SURGICAL_POLISH_20261215 — dashboard Core Tools only.
   Keep the existing gradients, fonts, colors, borders, shadows and links. */
.aneira-member-home #tools .am-tile-grid > a,
.aneira-member-home #tools .am-small-tile {
  min-width: 0;
  box-sizing: border-box;
  overflow-wrap: normal !important;
  word-break: normal !important;
  hyphens: none !important;
  text-align: center;
  align-content: center;
  justify-items: center;
  justify-content: center;
}
.aneira-member-home #tools .am-tile-grid > a :is(.am-rumination-title, .am-tile-title, .am-tile-script),
.aneira-member-home #tools .am-small-tile .am-rumination-title,
.aneira-member-home #tools .am-small-tile.am-emotion-logic-tile {
  overflow-wrap: normal !important;
  word-break: normal !important;
  hyphens: none !important;
  text-wrap: balance;
  line-height: 1.14 !important;
}
.aneira-member-home #tools .am-small-tile.am-emotion-logic-tile {
  font-size: clamp(15px, 4.2vw, 23px) !important;
  padding-inline: 6px;
}
.aneira-member-home #tools .am-rumination-title {
  font-size: clamp(18px, 5vw, 29px) !important;
  max-width: 100%;
}
.aneira-member-home #tools .am-tile-grid { align-content: start; }
.aneira-member-home #hubs .am-hub-grid {
  align-content: start;
}
.aneira-member-home :is(#tools, #hubs) .am-small-tile {
  padding-inline: clamp(5px, 1vw, 12px);
}
@media (max-width: 600px) {
  .aneira-member-home #tools .am-small-tile {
    font-size: clamp(15px, 4.1vw, 20px);
    line-height: 1.13 !important;
    padding-inline: 5px;
  }
  .aneira-member-home #tools .am-tile-grid > a {
    font-size: clamp(17px, 4.8vw, 26px);
    line-height: 1.13 !important;
    padding-inline: 5px;
  }
  .aneira-member-home #tools .am-tile-grid {
    gap: clamp(6px, 1.25vw, 12px);
  }
}

/* Mobile repair: cap the actual tile height and contain ornamental script. */
@media (max-width: 700px) {
  .aneira-member-home #tools .am-tile-grid {
    grid-auto-rows: 96px !important;
    align-items: stretch !important;
    gap: 8px !important;
  }
  .aneira-member-home #tools .am-tile-grid > a,
  .aneira-member-home #tools .am-small-tile {
    height: 96px !important;
    min-height: 0 !important;
    max-height: 96px !important;
    padding: 7px 5px !important;
    overflow: hidden !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 3px !important;
    line-height: 1.08 !important;
  }
  .aneira-member-home #tools .am-tile-grid > a,
  .aneira-member-home #tools .am-tile-grid > a :is(.am-rumination-title,.am-tile-title,.am-tile-script),
  .aneira-member-home #tools .am-small-tile.am-emotion-logic-tile {
    font-size: 17px !important;
    line-height: 1.1 !important;
    letter-spacing: 0 !important;
    max-width: 100% !important;
    overflow-wrap: anywhere !important;
    word-break: normal !important;
    text-align: center !important;
  }
  .aneira-member-home #tools .am-tile-grid > a :is(small,span:not(.am-rumination-title):not(.am-tile-title):not(.am-tile-script)) {
    font-size: 11px !important;
    line-height: 1.1 !important;
  }
  .aneira-member-home #tools .am-tile-grid > a .am-rumination-title {
    font-size: 17px !important;
  }
  .aneira-member-home #tools .am-tile-grid > a :is(.am-rumination-subtitle,.am-tile-subtitle) {
    font-size: 10px !important;
    line-height: 1.12 !important;
  }
  .aneira-member-home #hubs .am-hub-grid {
    align-content: start !important;
    grid-auto-rows: 96px !important;
  }
  .aneira-member-home #hubs .am-hub-grid > a {
    min-height: 0 !important;
    height: 96px !important;
  }
}

/* Final typography override: uniform restrained script matching the
   small Rumination Hub title, not the oversized decorative variants. */
@media (max-width: 700px) {
  .aneira-member-home #tools .am-tile-grid {
    grid-auto-rows: 82px !important;
    gap: 7px !important;
  }
  .aneira-member-home #tools .am-tile-grid > a,
  .aneira-member-home #tools .am-small-tile {
    height: 82px !important;
    max-height: 82px !important;
    min-height: 0 !important;
    padding: 6px 7px !important;
    overflow: hidden !important;
    font-size: 14px !important;
    line-height: 1.15 !important;
  }
  .aneira-member-home #tools .am-tile-grid > a :is(.am-rumination-title,.am-tile-title,.am-tile-script),
  .aneira-member-home #tools .am-small-tile.am-emotion-logic-tile,
  .aneira-member-home #tools .am-small-tile:not(.am-emotion-logic-tile) {
    font-size: 14px !important;
    line-height: 1.15 !important;
    letter-spacing: 0 !important;
    text-align: center !important;
    overflow-wrap: anywhere !important;
  }
  .aneira-member-home #tools .am-tile-grid > a .am-rumination-title {
    font-size: 14px !important;
  }
  .aneira-member-home #tools .am-tile-grid > a :is(.am-rumination-subtitle,.am-tile-subtitle,small) {
    font-size: 10px !important;
    line-height: 1.12 !important;
  }
}
"""

def install_home_surgical_polish(root: Path) -> None:
    dashboard = Path(root) / "dashboard"
    html_path = dashboard / "index.html"
    css_path = dashboard / "member_home.css"
    if not html_path.is_file() or not css_path.is_file():
        raise RuntimeError("ANEIRA home polish: canonical dashboard HTML/CSS not found")
    html = html_path.read_text(encoding="utf-8")
    if 'data-member-home-champagne="20261217"' in html:
        return
    if 'data-approved-home-master="20261216"' in html:
        from aneira_home_master import install_home_master
        install_home_master(root)
        return
    for rejected_copy in ("Make room for clarity.", "Personal insights and tracking"):
        html = html.replace(rejected_copy, "")
    css = css_path.read_text(encoding="utf-8")
    if "am-rumination-title" not in html or "am-tile-grid" not in html:
        raise RuntimeError("ANEIRA home polish: unexpected dashboard structure")

    # Remove only the obsolete subtitle entry; preserve the Rumination Hub label
    # and existing Cognitive Shuffle / Guided Reflection descriptions.
    subtitle = re.compile(
        r"(?P<prefix>Cognitive\s+Shuffle\s*·\s*)Emotion\s+vs\.?\s+Logic\s*·\s*(?P<suffix>Guided\s+Reflection)",
        re.IGNORECASE,
    )
    html, count = subtitle.subn(
        lambda m: m.group("prefix") + m.group("suffix"), html, count=1
    )
    if not count and re.search(
        r"Cognitive\s+Shuffle[^<]{0,160}Emotion\s+vs\.?\s+Logic[^<]{0,160}Guided\s+Reflection",
        html, re.IGNORECASE
    ):
        raise RuntimeError("ANEIRA home polish: obsolete Rumination subtitle format changed")
    # Do not touch standalone Emotion vs. Logic card.
    if html.count("am-emotion-logic-tile") != 1:
        raise RuntimeError("ANEIRA home polish: expected one standalone Logic tile")
    if MARKER not in css:
        css_path.write_text(css.rstrip() + "\n" + CSS + "\n", encoding="utf-8")
    if html != html_path.read_text(encoding="utf-8"):
        html_path.write_text(html, encoding="utf-8")

    # Move the existing streak anchor, not a copy. Its href, ID, live region,
    # and member_home.js data source stay exactly as they were.
    if 'am-jewel-streak' not in html:
        streaks = list(re.finditer(
            r'<a\b(?=[^>]*\bclass="am-streak-tile")[^>]*>.*?</a>', html, re.S
        ))
        nav_open = '<nav class="am-toolbox-nav" aria-label="Daily Toolbox">'
        if len(streaks) != 1 or html.count(nav_open) != 1 or html.count('id="am-affirmation"') != 1:
            raise RuntimeError("ANEIRA home polish: expected the existing streak, tools, and affirmation")
        start, end = streaks[0].span()
        jewel = streaks[0].group().replace('class="am-streak-tile"', 'class="am-streak-tile am-jewel-streak"', 1)
        # Use the shorter visible label; retain the accessible name and live count ID.
        jewel = jewel.replace(">Check-In Streak</span>", ">Streak</span>", 1)
        html = html[:start] + html[end:]
        # Place after the two first-row tools and before the two second-row
        # tools so keyboard order follows the visual clusters.
        nav = re.search(re.escape(nav_open) + r'(.*?)</nav>', html, re.S)
        links = list(re.finditer(r'<a\b[^>]*>.*?</a>', nav.group(1), re.S))
        if len(links) != 5: raise RuntimeError("ANEIRA home polish: Daily Tools count changed")
        point = nav.start(1) + links[1].end()
        html = html[:point] + jewel + html[point:]
        html = html.replace('class="am-panel am-affirmation-top"', 'class="am-panel am-affirmation-top am-crown-affirmation"', 1)
        html = html.replace('class="am-panel am-daily"', 'class="am-panel am-daily am-crown-daily"', 1)
        html = re.sub(r'(/dashboard/member_home\.css)(?:\?[^"]*)?',r'\1?v=aneira-crown-jewel-20261216b',html,count=1)
        html_path.write_text(html,encoding="utf-8")

    assets = Path(__file__).with_name("static") / "member-home"
    target = Path(root) / "static" / "member-home"
    target.mkdir(parents=True, exist_ok=True)
    (target / "check-in-jewel.webp").write_bytes((assets / "check-in-jewel.webp").read_bytes())
    live_css = css_path.read_text(encoding="utf-8")
    if "ANEIRA_MEMBER_HOME_CROWN_JEWEL_20261216" not in live_css:
        css_path.write_text(live_css.rstrip() + "\n" + (assets / "crown-home.css").read_text(encoding="utf-8"),encoding="utf-8")

    # Layer in the approved raster artwork only after the existing home UI is installed.
    from aneira_home_master import install_home_master
    install_home_master(root)
