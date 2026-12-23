"""Neutral presentation is presentation-only; no backend records modified."""
from aneira_luxury_presentation import plain_presentation
from aneira_owner_home import _markup

def test_plain_transform_preserves_functional_markup():
    raw=b'<html><head><title>ANEIRA</title></head><body><form id="daily-form"><button id="submit">Save</button></form><script src="/controller.js"></script></body></html>'
    out=plain_presentation(raw)
    assert b'data-an-plain="1"' in out
    assert b'owner-four-originals.css' in out and b'internal-labels.js' in out
    assert b'/static/luxury/plain.css' not in out
    assert b'<form id="daily-form"><button id="submit">Save</button></form>' in out
    assert b'<script src="/controller.js"></script>' in out
    assert out==plain_presentation(out)

def test_home_controls_not_image_backed():
    out=_markup('<div id="am-affirmation">Affirmation</div>','<strong id="am-checkin-streak-count">1</strong>')
    assert '<img class="oh-art"' not in out
    for text in ('My Account','Daily Check-In','Daily Check-Off','Achievement Center','All Tools'):
        assert ('>'+text+'<' in out or (text=='Daily Check-In' and 'Daily<br>Check-In' in out) or (text=='All Tools' and 'All Tools ›' in out))
    assert 'id="am-checkin-streak-count"' in out
    assert 'id="am-affirmation"' in out
    assert out.count('class="oh-slot-main"')==4
