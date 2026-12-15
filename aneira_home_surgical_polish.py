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
"""

def install_home_surgical_polish(root: Path) -> None:
    dashboard = Path(root) / "dashboard"
    html_path = dashboard / "index.html"
    css_path = dashboard / "member_home.css"
    if not html_path.is_file() or not css_path.is_file():
        raise RuntimeError("ANEIRA home polish: canonical dashboard HTML/CSS not found")
    html = html_path.read_text(encoding="utf-8")
    css = css_path.read_text(encoding="utf-8")
    if "am-rumination-title" not in html or "am-tile-grid" not in html:
        raise RuntimeError("ANEIRA home polish: unexpected dashboard structure")

    # Remove only the obsolete subtitle entry; preserve the Rumination Hub label
    # and existing Cognitive Shuffle / Guided Reflection descriptions.
    subtitle = re.compile(
        r"(?P<prefix>Cognitive\\s+Shuffle\\s*·\\s*)Emotion\\s+vs\\.?\\s+Logic\\s*·\\s*(?P<suffix>Guided\\s+Reflection)",
        re.IGNORECASE,
    )
    html, count = subtitle.subn(
        lambda m: m.group("prefix") + m.group("suffix"), html, count=1
    )
    if not count and re.search(
        r"Cognitive\\s+Shuffle[^<]{0,160}Emotion\\s+vs\\.?\\s+Logic[^<]{0,160}Guided\\s+Reflection",
        html, re.IGNORECASE
    ):
        raise RuntimeError("ANEIRA home polish: obsolete Rumination subtitle format changed")
    # Do not touch standalone Emotion vs. Logic card.
    if html.count("am-emotion-logic-tile") != 1:
        raise RuntimeError("ANEIRA home polish: expected one standalone Logic tile")
    if MARKER not in css:
        css_path.write_text(css.rstrip() + "\\n" + CSS + "\\n", encoding="utf-8")
    if html != html_path.read_text(encoding="utf-8"):
        html_path.write_text(html, encoding="utf-8")
