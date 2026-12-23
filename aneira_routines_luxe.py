"""Approved ANEIRA Daily Routines / Daily Check-Off view.

Only enhances the existing authenticated Daily Routines HTML after the original
optional 20-preset installer. It leaves toolbox.js, routine API, history,
members' encrypted records, templates and all other app pages untouched.
"""
from __future__ import annotations

import base64
import io
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED_IDS = (
    "new-routine", "edit-routine", "delete-routine",
    "routine-select", "routine-list", "routine-dialog", "routine-editor",
    "routine-step-fields", "history-previous", "history-next",
    "history-date", "routine-history-content", "aneira-preset-select",
    "aneira-preset-dialog", "aneira-preset-picker", "message",
)
DESIGN_IMAGES = ("banner", "footer", "lotus", "manage", "template", "history")


def install_routines_luxe(root: Path) -> None:
    path = Path(root) / "dashboard" / "toolbox_routines.html"
    if not path.is_file():
        raise RuntimeError("Daily Routines design aborted: current page missing")
    html = path.read_text(encoding="utf-8")
    if 'id="aneira-routines-luxe-css"' in html:
        return
    if ('data-toolbox="routines"' not in html
        or html.count('src="/dashboard/toolbox.js"') != 1
        or any(html.count(f'id="{name}"') != 1 for name in EXPECTED_IDS)):
        raise RuntimeError("Daily Routines design aborted: existing routine or preset controls changed")
    if html.count("</head>") != 1 or html.count("</body>") != 1:
        raise RuntimeError("Daily Routines design aborted: HTML anchors changed")

    css = (HERE / "aneira_routines_luxe.css").read_text(encoding="utf-8")
    js = (HERE / "aneira_routines_luxe.js").read_text(encoding="utf-8")
    if '<script' in js.lower() or '</script' in js.lower():
        raise RuntimeError("Daily Routines design aborted: unexpected inline script sequence")
    title_old = "<title>Daily Routines | ANEIRA</title>"
    if html.count(title_old) != 1:
        raise RuntimeError("Daily Routines design aborted: title changed")
    updated = html.replace(
        title_old, "<title>Daily Check-Off | ANEIRA</title>", 1
    )
    # Keep the three real destinations, but replace obsolete toolbox labels.
    updated = updated.replace('<a href="/daily-routines">Daily Routines</a>', '<a href="/daily-routines" aria-current="page">Daily Check-Off</a>', 1)
    updated = updated.replace('<a href="/goals">My Goals &amp; Progress</a>', '<a href="/goals">Achievement Center</a>', 1)
    updated = updated.replace(
        "</head>",
        '<style id="aneira-routines-luxe-css">' + css + "</style></head>",
        1,
    )
    # ANEIRA sets CSP script-src 'self' without unsafe-inline. The former inline
    # adapter was blocked in production, leaving the original routines page visible.
    # Serve the exact same tested adapter as a same-origin external script.
    script_path = Path(root) / "dashboard" / "aneira_routines_luxe_runtime.js"
    script_path.write_text(js, encoding="utf-8")
    updated = updated.replace(
        "</body>",
        '<script id="aneira-routines-luxe-js" src="/dashboard/aneira_routines_luxe_runtime.js?v=20261223-root-contract"></script></body>',
        1,
    )
    for name in EXPECTED_IDS:
        if updated.count(f'id="{name}"') != 1:
            raise RuntimeError(f"Daily Routines design aborted: hook was duplicated or removed: {name}")
    if "Daily Check-Off" not in updated or "aneira-routines-luxe-js" not in updated:
        raise RuntimeError("Daily Routines design aborted: required experience missing")
    path.write_text(updated, encoding="utf-8")
