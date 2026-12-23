import base64
from hashlib import sha256
from pathlib import Path
from io import BytesIO
import json,re
from PIL import Image
from aneira_owner_checkin import install_owner_checkin, ORIGINALS, HERE
from aneira_luxury_presentation import decorate_html

def test_exact_taken_assets_and_theme_dimensions():
    packed=json.loads((HERE/'aneira_owner_checkin_assets.json').read_text())
    assert len(packed)==6
    for name,asset in packed.items():
        raw=base64.b64decode(asset['base64'],validate=True)
        assert sha256(raw).hexdigest()==asset['sha256']
        if name in ORIGINALS:assert sha256(raw).hexdigest()==ORIGINALS[name]
        with Image.open(BytesIO(raw)) as source:assert source.size==((963,1536) if "feelings" in name else (961,1536))

def test_install_preserves_all_native_controls_and_engine(tmp_path):
    (tmp_path/'dashboard').mkdir()
    src=(HERE/'repair3/preview/daily_checkin.html').read_text().replace('<main class="checkin-shell">','<main id="dc-locked">')
    page=tmp_path/'dashboard/daily_checkin.html';page.write_text(src)
    script=tmp_path/'dashboard/daily_checkin.js';script.write_bytes(b'original engine controller')
    install_owner_checkin(tmp_path)
    output=page.read_text()
    assert output.replace(' data-owner-checkin="20261223"','')==src
    assert script.read_bytes()==b'original engine controller'
    d=decorate_html(output.encode(),'/dashboard/daily-check-in','amethyst',True)
    assert b'data-an-family="checkin"' in d and b'owner-checkin/owner.css' in d
    assert b'owner-checkin/owner.css' not in decorate_html(b'<html data-aneira-layout="dashboard-checkin-patterns"><head></head><body></body></html>','/dashboard/check-in-patterns','amethyst',True)
    for name,digest in ORIGINALS.items():
        assert sha256((tmp_path/'static/owner-checkin'/name).read_bytes()).hexdigest()==digest

def test_all_native_feeling_and_focus_selectors_mapped():
    page=(HERE/'repair3/preview/daily_checkin.html').read_text()
    css=(HERE/'static/owner-checkin/owner.css').read_text()
    for attr in ('data-feeling','data-focus'):
        values=re.findall(attr+r'="([^"]+)"',page)
        if attr=='data-focus':values=values[:7]
        for val in values:assert f'[{attr}="{val}"]' in css
    for key in ('energy','stress','clarity','physical','sleep-hours','sleep-quality','other-feeling','custom-focus','reflection','submit','streak','patterns'):
        assert '#'+key in css
