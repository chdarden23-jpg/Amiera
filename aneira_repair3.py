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
