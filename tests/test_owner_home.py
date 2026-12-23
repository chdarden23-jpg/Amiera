import hashlib
import json,base64,io
from pathlib import Path
from PIL import Image
from aneira_owner_home import ROOT, MASTER_HASH, clean_slots, _markup
from aneira_luxury_presentation import decorate_html

def test_master_exact_and_variants_dimensions():
    assert hashlib.sha256((ROOT/'amethyst.png').read_bytes()).hexdigest()==MASTER_HASH
    packed=json.loads((ROOT.parents[2]/'aneira_owner_home_assets.json').read_text())
    for name,asset in packed.items():
        raw=base64.b64decode(asset['base64'],validate=True)
        assert hashlib.sha256(raw).hexdigest()==asset['sha256']
        if name in ('botanical.png','charcoal.png'):
            with Image.open(io.BytesIO(raw)) as image:assert image.size==(709,1031)

def test_shared_frame_removed_only_for_selected_home():
    content=b'<html><head></head><body data-owner-home="20261223"></body></html>'
    for url in ('/dashboard/','/app'):
        output=decorate_html(content,url,'amethyst',True)
        assert b'owner-home/home.css' in output and b'data-an-family=' not in output
    other=decorate_html(b'<html data-aneira-layout="dashboard-daily-checkin"><head></head><body id="dc-locked"></body></html>','/dashboard/daily-check-in','amethyst',True)
    assert b'data-an-family="checkin"' in other and b'owner-home/home.css' not in other

def test_live_fields_and_favorite_slots():
    home=_markup('<div id="am-affirmation">Live</div>','<strong id="am-checkin-streak-count">9</strong>')
    assert home.count('id="am-affirmation"')==1
    assert home.count('id="am-checkin-streak-count"')==1
    assert home.count('class="oh-slot"')==4
    assert clean_slots(['sleep','sleep','bad',None])==['sleep',None,None,None]
    assert clean_slots(['sleep','sessions','logic','grief'])==['sleep','sessions','logic','grief']
