"""Only owner-authorized public surfaces are affected."""
from pathlib import Path
from base64 import b64decode
from hashlib import sha256
from aneira_public_home_approved import DIGEST, approved_edge, decorate_external_login, external_viewport, LINKS, public_breathing_controller
from aneira_luxury_presentation import decorate_html, plain_presentation
ROOT=Path(__file__).resolve().parents[1]
def test_home_asset_unchanged():
    raw=b64decode((ROOT/"aneira_public_home_approved_asset.b64").read_text().strip(),validate=True)
    assert sha256(raw).hexdigest()==DIGEST
    assert len(approved_edge(raw))==7
    assert len(LINKS)==14
def test_login_isolation():
    raw=b'<html><head><link rel="stylesheet" href="/static/public.css"><script src="/static/public_login.js" defer></script></head><body><form id="memberForm"><button id="submitButton">Sign In</button></form></body></html>'
    out=decorate_html(raw,"/login","charcoal",False)
    assert b'data-owner-external-login="1"' in out
    assert b'/static/public.css' not in out and b'/static/luxury/' not in out
    assert b'<script src="/static/public_login.js" defer></script>' in out
    assert b'<form id="memberForm"><button id="submitButton">Sign In</button></form>' in out
    assert plain_presentation(out,"/login")==out
def test_other_external_pages_not_switched_to_login_skin():
    raw=b'<html><head></head><body><form id="memberForm"></form></body></html>'
    for route in ("/create-account","/organizations","/organizations/admin","/organizations/enroll","/dashboard/"):
        assert b'data-owner-external-login' not in decorate_html(raw,route,"amethyst",False)

def test_public_animation_and_viewport_rules():
    from aneira_public_home_approved import CSS, JS
    assert "translate(-50%,-50%) scale(calc(.76 + var(--breath,0)*.24))" in CSS
    assert "lotus-breath-sphere::before" in CSS and "lotus-breath-sphere::after" in CSS
    assert "rgba(255,255,255,calc(.45 + var(--breath,0)*.48))" in CSS
    assert "availableHeight*939/1675" in JS
    assert "var(--oph-visible-height,100dvh)" in CSS
    assert "justify-content:flex-start!important" not in CSS
    assert "visualViewport.addEventListener('resize'" in JS
    assert "if(vv&&Math.abs(vv.scale-1)>.01)return" in JS
