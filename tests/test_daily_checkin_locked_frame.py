from pathlib import Path

import pytest

from aneira_checkin_master import install_checkin_master, verify_daily_checkin_integrity

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "static" / "checkin-master"


def test_verified_source_frame_and_live_bindings(tmp_path):
    dashboard = tmp_path / "dashboard"
    dashboard.mkdir()
    html = dashboard / "daily_checkin.html"
    original = (ROOT / "repair3" / "preview" / html.name).read_text()
    html.write_text(original)
    install_checkin_master(tmp_path)
    actual = html.read_text()
    for marker in ('id="daily-form"', 'id="patterns"', 'id="submit"', 'id="streak"',
                   'id="feelings-dialog"', 'id="focus-dialog"', 'id="result"',
                   'href="/dashboard/check-in-patterns"', 'src="/dashboard/daily-check-in.js"'):
        assert actual.count(marker) == original.count(marker) == 1
    assert actual.count('src="/static/checkin-master/daily-check-in-original.jpg"') == 1
    assert "dc-fitted-art" not in actual
    assert (tmp_path / "static" / "checkin-master" / "daily-check-in-original.jpg").read_bytes() == (
        ASSETS / "daily-check-in-original.jpg"
    ).read_bytes()
    assert (dashboard / "daily_checkin.css").read_text().endswith(
        (ASSETS / "daily-check-in-locked.css").read_text()
    )


def test_release_gate_rejects_reintroduced_gaps_and_asset_changes():
    css = (ASSETS / "daily-check-in-locked.css").read_text()
    artwork = (ASSETS / "daily-check-in-original.jpg").read_bytes()
    assert verify_daily_checkin_integrity(css, artwork)
    with pytest.raises(RuntimeError, match="must not stretch"):
        verify_daily_checkin_integrity(css + ".checkin-inner-stack {justify-content: space-between}", artwork)
    with pytest.raises(RuntimeError, match="fingerprint"):
        verify_daily_checkin_integrity(css, artwork + b"x")
