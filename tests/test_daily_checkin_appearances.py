"""Release guards for approved Check-In assets and the existing form bindings."""
from hashlib import sha256
from pathlib import Path

from PIL import Image

from aneira_checkin_appearances import ASSETS, DIR, H, LAYOUT, W, install_checkin_appearances, verify_assets
from aneira_checkin_master import install_checkin_master

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "static" / DIR


def test_owner_assets_are_the_exact_authorized_jpegs():
    verify_assets(SOURCE)
    for name, digest, top, bottom in ASSETS.values():
        assert sha256((SOURCE / name).read_bytes()).hexdigest() == digest
        assert Image.open(SOURCE / name).size == (709, 1536)
        assert 140 <= top < bottom <= 1327


def test_production_installer_preserves_one_form_and_all_live_hooks(tmp_path):
    dash = tmp_path / "dashboard"
    dash.mkdir()
    html = dash / "daily_checkin.html"
    baseline = (ROOT / "repair3" / "preview" / html.name).read_text()
    html.write_text(baseline)
    (dash / "router.py").write_text(
        "from __future__ import annotations\n"
        "@router.get('/dashboard/daily-check-in')\n"
        "def universal_checkin_page(req: Request):\n"
        " user_id(req)\n"
        " return FileResponse(HERE/'daily_checkin.html',headers={'Cache-Control':'no-store'})\n"
        "def downstream_contract():\n return 'untouched'\n"
    )
    install_checkin_master(tmp_path)
    install_checkin_appearances(tmp_path)
    authored = html.read_text()
    for id in ("daily-form", "energy", "stress", "clarity", "physical", "sleep-quality", "sleep-hours",
               "feelings-dialog", "focus-dialog", "other-feeling", "custom-focus", "reflection", "streak",
               "patterns", "submit", "result", "affirmation"):
        assert authored.count(f'id="{id}"') == baseline.count(f'id="{id}"') == 1
    assert authored.count('src="/dashboard/daily-check-in.js"') == 1
    assert authored.count('href="/my-account"') == 1
    assert authored.count('data-color="rose"') == authored.count('data-color="sapphire"') == 1
    code = (dash / "router.py").read_text()
    compile(code, "router.py", "exec")
    assert "return 'untouched'" in code
    assert "storage.save(user, 'dashboard_checkin_appearance'" in code
    assert "if theme not in ('rose', 'sapphire')" in code
    for theme, (name, digest, top, bottom) in ASSETS.items():
        built = tmp_path / "static" / DIR
        assert sha256((built / name).read_bytes()).hexdigest() == digest
        styles=(built / "appearance.css").read_text()
        assert styles.count(f"url(/static/{DIR}/{name})") == 3
        with Image.open(built / f"{theme}-controls.png") as core:
            # Beyond the measured sample-value/range regions, the live overlay
            # is fully transparent and leaves the supplied JPEG visible.
            assert core.mode == "RGBA" and core.size == (W, bottom-top)
            for x,y,r,b in (*LAYOUT[theme]["values"],*LAYOUT[theme]["outputs"],*LAYOUT[theme]["sliders"]):
                assert core.getpixel(((x+r)//2,(y+b)//2-top))[3] == 255
                core.paste((0,0,0,0),(x,y-top,r,b-top))
            assert core.getbbox() is None


def test_universal_form_crop_preserves_all_non_navigation_hotspot_rectangles():
    from aneira_luxury_art import CHECKIN_FRAME_FORM_BOUNDS
    from aneira_checkin_appearances import placement_rectangles, _rect_css
    for appearance,(first,last) in CHECKIN_FRAME_FORM_BOUNDS.items():
        _,_,source_first,source_last=ASSETS[appearance]
        assert source_first < first < last < source_last
        mapped=dict(placement_rectangles(appearance))
        assert {".app-back","#dc-change","#dc-account"} <= mapped.keys()
        assert mapped["#dc-change"][3] < first
        for selector,rect in mapped.items():
            if selector in (".app-back","#dc-change","#dc-account"):
                continue
            assert first <= rect[1] < rect[3] <= last
            # The new map is derived from the same unmodified source pixels.
            assert _rect_css(rect,first,last)
        assert (last-first)+44 <= 899
