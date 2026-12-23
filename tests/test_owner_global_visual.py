"""Current owner-authorized presentation transport; runtime browser verification remains independent."""
from pathlib import Path
import json,re
from aneira_luxury_presentation import decorate_html,plain_presentation
from aneira_owner_home import _markup
ROOT=Path(__file__).resolve().parents[1]
PAGE=b'<html><head><title>X</title></head><body><form id="existing"><button id="save">Save</button></form><script src="/controller.js"></script></body></html>'
def test_internal_single_design_and_public_isolation():
    for theme in ("amethyst","botanical","burgundy","charcoal"):
        for path in ("/dashboard/","/dashboard/daily-check-in","/sleep-suite","/rumination-hub","/achievement-center","/grief-hub","/dv-hub/","/interactive-journaling","/my-account"):
            page=plain_presentation(decorate_html(PAGE,path,theme,True),path)
            assert page.count(b'owner-four-originals.css')==1
            assert page.count(b'internal-layout.css')==1
            assert b'data-owner-four-originals="20261223"' in page
            assert b'data-aneira-theme="'+theme.encode()+b'"' in page
            for old in ("master.css","art.css","integration.css","universal.css","royal_luxury_finish.css","plain.css"):
                assert ("/static/luxury/"+old).encode() not in page
            assert b'<form id="existing"><button id="save">Save</button></form>' in page
            assert b'<script src="/controller.js"></script>' in page
        for path in ("/","/login","/create-account","/organizations","/organizations/admin","/organizations/enroll"):
            page=plain_presentation(decorate_html(PAGE,path,theme,True),path)
            assert b'data-owner-four-originals' not in page
            assert b'internal-layout.css' not in page and b'owner-four-originals.css' not in page
def test_reference_geometry_and_live_markup():
    css=(ROOT/"luxury_ui/owner-four-originals.css").read_text()
    spec=json.loads((ROOT/"luxury_ui/owner-four-originals.json").read_text())
    assert set(spec["themes"])=={"amethyst","botanical","burgundy","charcoal"}
    assert spec["geometry"]["shared"] is True
    assert css.count("--check-y:")==1
    assert '"Playfair Display"' in css and '"Inter"' in css
    assert not re.search(r'data-aneira-theme=amethyst[^{}]*oh-approved-affirmation',css)
    assert "var(--oh-affirm-paper)" in css and "var(--an-ink)" in css
    html=_markup('<div id="am-affirmation">LIVE AFFIRMATION</div>','<strong id="am-checkin-streak-count">17</strong>')
    assert "LIVE AFFIRMATION" in html and 'id="am-checkin-streak-count">17' in html
    assert html.count('class="oh-slot-main"')==4 and html.count('class="oh-slot-edit"')==4
    assert "quick reset" not in html.lower() and "<img" not in html


def test_universal_metal_and_actual_reference_assets(tmp_path):
    from hashlib import sha256
    from aneira_luxury_presentation import install_owner_reference_art
    css=(ROOT/'luxury_ui/owner-four-originals.css').read_text()
    spec=json.loads((ROOT/'luxury_ui/owner-four-originals.json').read_text())
    art=json.loads((ROOT/'luxury_ui/reference-art/manifest.json').read_text())
    assert css.count('--an-metal:') == 1
    assert css.count('--an-gold-action:') == 1
    assert spec['universal_metal']['shared'] is True
    assert len(art['assets']) == 30
    assert len({x['sha256'] for x in art['sources'].values()}) == 4
    for theme,item in spec['themes'].items():
        block=css.split('[data-aneira-theme="'+theme+'"]{',1)[1].split('}',1)[0]
        assert '--an-metal:' not in block
        for part in ('left','right','divider','landscape','cartouche','footer','satin'):
            name=f'{theme}-{part}.webp'
            assert name in block
            assert art['assets'][name]['source']==theme
    install_owner_reference_art(tmp_path)
    for name,asset in art['assets'].items():
        data=(tmp_path/'reference-art'/name).read_bytes()
        assert sha256(data).hexdigest()==asset['sha256']


def test_unknown_authenticated_destination_has_standard_header_family():
    page=decorate_html(PAGE,"/synthetic-member-route","charcoal",True)
    assert b'data-an-family="native"' in page
    assert b'data-an-member="1"' in page
    assert b'data-owner-four-originals="20261223"' in page


def test_native_hub_artwork_replacement_uses_existing_labels_only():
    css=(ROOT/'luxury_ui/owner-four-originals.css').read_text()
    js=(ROOT/'luxury_ui/internal-labels.js').read_text()
    assert ".gh-art img" in css and ".dv-x-art img" in css
    assert "el.matches('.gh-hotspot,.dv-x-hotspot')" in js
    assert "el.textContent=v" in js
    assert ".dv-x-exit" in css and "data-gh-open=wave" in css
