"""ANEIRA Repair #3: install preview-only Daily Check-In assets into extracted runtime.

No backend edits, no database modifications, no substitution of member data.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = {
    "daily_checkin.html": "1d15a7d4d6e7a76910f066f95a89b5ed956ea5b5dee4df60ea5d889d4f3e75a3",
    "daily_checkin.css": "cd390119794f24defe5c1ad4e8f3ebabe07bafc492e02ae05c60b2afb7c0f2ca",
}
JS_SHA256 = "332f513915d36ef03075aaa35410614936a4244f7823719a241a3c355ca56525"

def install_daily_checkin(root: Path) -> None:
    dashboard = Path(root) / "dashboard"
    original_js = dashboard / "daily_checkin.js"
    if not original_js.is_file() or hashlib.sha256(original_js.read_bytes()).hexdigest() != JS_SHA256:
        raise RuntimeError("Repair #3 aborted: Daily Check-In JavaScript contract changed.")
    for filename, original_hash in FILES.items():
        target = dashboard / filename
        src = HERE / "repair3" / "preview" / filename
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != original_hash:
            raise RuntimeError(f"Repair #3 aborted: baseline changed: {filename}")
        if not src.is_file() or not src.read_bytes():
            raise RuntimeError(f"Repair #3 aborted: preview missing: {filename}")
    for filename in FILES:
        (dashboard / filename).write_bytes((HERE / "repair3" / "preview" / filename).read_bytes())

    # The deployed app serves /static from the extracted runtime, not the repo.
    # Publish only this page's locally hosted font and adjacent license.
    font_path = Path(root) / "static" / "fonts" / "checkin"
    font_path.mkdir(parents=True, exist_ok=True)
    for asset in ("cormorant-garamond-600.woff2", "OFL.txt"):
        (font_path / asset).write_bytes((HERE / "static" / "fonts" / "checkin" / asset).read_bytes())

    # Keep the original validation and runtime engine; swap only these screens' artwork.
    from aneira_checkin_master import install_checkin_master
    install_checkin_master(Path(root))
    from aneira_checkin_appearances import install_checkin_appearances
    install_checkin_appearances(Path(root))
    # Owner-approved replacement: preserve the existing appearance API and
    # original files, but the Daily Check-In document now has a single native
    # presentation. None of the retired raster or theme CSS is linked.
    install_native_charcoal(Path(root))


def install_native_charcoal(root: Path) -> None:
    dashboard=root / "dashboard"
    # Start from the original functional form, not the appearance overlay.
    html=(HERE / "repair3" / "preview" / "daily_checkin.html").read_text(encoding="utf-8")
    html=html.replace('<html lang="en">','<html lang="en" data-aneira-daily-checkin-native="true" data-aneira-theme="charcoal">',1)
    html=html.replace('content="#21102f"','content="#080808"',1)
    old='<header class="app-head"><a href="/dashboard/" class="app-back" aria-label="Back to Member Home">‹</a><div class="app-title"><span class="brand-label">ANEIRA · DAILY TOOLS</span><h1>Daily Check-In</h1></div><span class="app-monogram" aria-hidden="true">✦</span></header>'
    new='<header class="app-head"><span class="brand-label">ANEIRA</span><nav class="checkin-nav" aria-label="Member navigation"><a href="/dashboard/" class="app-back">Home</a><a href="/all-tools">All Tools</a><a href="/my-account">My Account</a></nav></header><h1 class="app-title">Daily Check-In</h1>'
    if html.count(old)!=1:
        raise RuntimeError("Daily Check-In native header contract changed")
    html=html.replace(old,new,1)
    # Keep the original reflection input in the approved Focus panel rather
    # than introducing a separate redundant card.
    old_transition='</label></section>\n<section class="panel reflection-panel">'
    if html.count(old_transition)!=1:
        raise RuntimeError("Daily Check-In reflection layout contract changed")
    html=html.replace(old_transition,'</label><div class="reflection-panel">',1)
    old_end='</textarea></label></section>\n<div class="submit-area">'
    if html.count(old_end)!=1:
        raise RuntimeError("Daily Check-In submit layout contract changed")
    html=html.replace(old_end,'</textarea></label></div></section>\n<div class="submit-area">',1)
    for marker in ('id="daily-form"','id="result"','id="submit"','id="feelings-dialog"','id="focus-dialog"','id="patterns"','id="streak"','id="other-feeling"','id="sleep-quality"','id="reflection"'):
        if html.count(marker)!=1:
            raise RuntimeError("Daily Check-In functional control contract changed: "+marker)
    (dashboard/"daily_checkin.html").write_text(html,encoding="utf-8")
    (dashboard/"daily_checkin.css").write_bytes((HERE/"static"/"checkin-master"/"native-charcoal.css").read_bytes())
