"""Attach the desktop stylesheet to the existing ANEIRA templates."""
import re
from pathlib import Path

_STYLESHEET = Path(__file__).with_name("aneira_desktop.css")
_DESKTOP_LINK = '<link rel="stylesheet" href="/static/aneira_desktop.css" media="(min-width: 1200px) and (hover: hover) and (pointer: fine)">'
_HTML = re.compile(r"<html\b", re.IGNORECASE)
_HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
_TITLE_END = re.compile(r"</title\s*>", re.IGNORECASE)


def add_desktop_layout(html: str, name: str) -> str:
    html = _HTML.sub(f'<html data-aneira-layout="{name}"', html, count=1)
    position = _HEAD_END.search(html)
    if position:
        return html[:position.start()] + _DESKTOP_LINK + html[position.start():]
    position = _TITLE_END.search(html)
    if position:
        return html[:position.end()] + _DESKTOP_LINK + html[position.end():]
    return html


def install_desktop_layouts(root: Path) -> None:
    (root / "static" / "aneira_desktop.css").write_bytes(_STYLESHEET.read_bytes())
    for template in root.rglob("*.html"):
        name = "-".join(template.relative_to(root).with_suffix("").parts).replace("_", "-")
        original = template.read_text(encoding="utf-8")
        updated = add_desktop_layout(original, name)
        if updated != original:
            template.write_text(updated, encoding="utf-8")
