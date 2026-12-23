from pathlib import Path
from hashlib import sha256
import json
ROOT=Path(__file__).resolve().parent.parent
def test_sleep_only_native_player_actions():
    package=ROOT/"sleep_optimization"
    manifest=json.loads((package/"manifest.json").read_text())
    for rel in ("sleep_suite/index.html","static/css/sleep_suite.css"):
        raw=(package/"overlay"/rel).read_bytes()
        assert sha256(raw).hexdigest()==manifest[rel]["replacement_sha256"]
    html=(package/"overlay/sleep_suite/index.html").read_text()
    assert 'class="ss-topbar"' not in html and 'class="ss-wordmark"' not in html
    for name in ("sleepFullscreenBtn","sleepPlayBtn","sleepVisualCanvas","sleepBlackoutBtn","sleepBlackoutWake"):
        assert html.count('id="'+name+'"')==1
def test_shuffle_hub_is_detached_from_active_player():
    src=(ROOT/"aneira_rumination_reality.py").read_text()
    assert 'if(active){if(el.isConnected)el.remove();}' in src
    assert 'else if(!el.isConnected){el.hidden=false;el.inert=false;marker.after(el);}' in src
    assert 'prefetchObjects();' in src and 'shuffle.addEventListener' in src
    assert 'padding:0;margin:4px 0;border:0;background:none' in src
