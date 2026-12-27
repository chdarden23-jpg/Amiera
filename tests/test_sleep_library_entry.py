"""Sleep Suite must show the library before any sanctuary playback."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]/'sleep_optimization'
OVERLAY=ROOT/'overlay'

class EntryMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements={}
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if attrs.get('id'):self.elements[attrs['id']]=attrs

def test_library_is_initial_visible_screen():
    p=EntryMarkup()
    p.feed((OVERLAY/'sleep_suite/index.html').read_text())
    assert 'ss-library-view' in p.elements['sleepSuiteRoot']['class']
    assert 'inert' in p.elements['sleepChrome']
    assert p.elements['sleepSheet']['data-panel']=='library'
    assert 'hidden' not in p.elements['sleepSheet']
    assert p.elements['sleepSheet']['aria-busy']=='true'
    assert 'disabled' in p.elements['sleepSheetClose']
    controller=(OVERLAY/'static/js/sleep_suite_controller.js').read_text()
    assert controller.rstrip().endswith("openSheet('library');\n})();")
    assert "root.classList.remove(\"ss-library-view\")" in controller
    assert "root.classList.toggle('ss-library-view',name==='library')" in controller

def test_protected_media_engine_and_overlay_hashes():
    manifest=json.loads((ROOT/'manifest.json').read_text())
    for relative,entry in manifest.items():
        assert sha256((OVERLAY/relative).read_bytes()).hexdigest()==entry['replacement_sha256']
    assert manifest['static/js/sleep_audio_engine.js']['replacement_sha256']=='dc3580a8cadc406f884a7d26e25f2c706b593d21bbb20346fd2e163ebbaaeb6c'
    assert manifest['static/js/sleep_visual_engine.js']['replacement_sha256']=='8662359f6149b7a29be20fd4d65fbc3d5022a4a5c0dd3c75795da731ecf5caa7'
