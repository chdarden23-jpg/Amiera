"""Public ANEIRA presentation is isolated from all member-only resets."""
from pathlib import Path
from aneira_luxury_presentation import decorate_html, plain_presentation
from aneira_public_home_approved import LINKS, DIGEST
ROOT = Path(__file__).resolve().parents[1]
def test_approved_public_home_is_not_neutralized():
    body=b'<!doctype html><html data-owner-public-home="20261223"><head></head><body><img id="oph-art" src="/static/owner-public-home.png"><button id="lotusStart">Breathe</button></body></html>'
    assert plain_presentation(body, "/")==body
    decorated=decorate_html(body,"/","charcoal",True)
    assert b'oph-art' in decorated and b'plain.css' not in decorated
    assert plain_presentation(decorated,"/")==decorated
def test_public_routes_keep_fixed_brand():
    body=b'<html><head></head><body><form><button>Continue</button></form></body></html>'
    for path in ("/login","/create-account","/organizations","/organizations/admin","/organizations/enroll","/static/org_admin_v2.html","/static/org_enroll_v2.html"):
        for theme in ("botanical","charcoal","burgundy","amethyst"):
            decorated=decorate_html(body,path,theme,True)
            assert b'data-aneira-theme="amethyst"' in decorated
            assert b'public-brand-master.css' in decorated
            assert plain_presentation(decorated,path)==decorated
            assert b'<button>Continue</button>' in decorated
def test_member_reset_remains():
    body=b'<html><head></head><body><button>Continue</button></body></html>'
    member=plain_presentation(body,"/dashboard/")
    assert b'owner-four-originals.css' in member and b'/static/luxury/plain.css' not in member
    assert b'<button>Continue</button>' in member
def test_original_home_links_and_asset_guard():
    paths={url for _,url,_ in LINKS}
    assert {"/login","/create-account?plan=monthly","/create-account?plan=annual","/organizations"} <= paths
    assert len(LINKS)==14
    from base64 import b64decode
    from hashlib import sha256
    asset=ROOT/"aneira_public_home_approved_asset.b64"
    assert sha256(b64decode(asset.read_text().strip(),validate=True)).hexdigest()==DIGEST
