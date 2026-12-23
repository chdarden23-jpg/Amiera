"""Source regression: no second painted Sleep banner and no hub menu in Shuffle."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent.parent
def test_sleep_header_not_repainted():
    for file in ("master.css","integration.css"):
        css=(ROOT/"luxury_ui"/file).read_text()
        assert not re.search(r'\.ss-chrome\s+:is\(header,\.topbar\)\s*\{[^}]*background:',css)
    source=(ROOT/"luxury_ui"/"universal.js").read_text()
    assert 'sleepFullscreenBtn' in source and 'anControlOnly' in source
def test_shuffle_hub_controls_are_inactive_in_exercise():
    src=(ROOT/"aneira_rumination_reality.py").read_text()
    assert 'if(hubNav.hidden!==active)hubNav.hidden=active;hubNav.inert=active' in src
    assert 'if(hubHero.hidden!==active)hubHero.hidden=active;hubHero.inert=active' in src
    assert 'prefetchObjects();' in src
    assert 'shuffle.addEventListener' in src
