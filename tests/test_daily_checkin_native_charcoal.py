from pathlib import Path
from aneira_repair3 import install_native_charcoal
from aneira_desktop import add_desktop_layout
from aneira_luxury_presentation import decorate_html

def test_native_checkin_owns_presentation_and_retains_live_fields(tmp_path):
    (tmp_path/"dashboard").mkdir()
    install_native_charcoal(tmp_path)
    html=(tmp_path/"dashboard/daily_checkin.html").read_text()
    css=(tmp_path/"dashboard/daily_checkin.css").read_text()
    assert 'data-aneira-daily-checkin-native="true"' in html
    assert 'content="#080808"' in html
    for marker in ['id="daily-form"','id="other-feeling"','id="energy"','id="stress"','id="clarity"','id="physical"','id="sleep-hours"','id="sleep-quality"','id="custom-focus"','id="reflection"','id="patterns"','id="affirmation"','id="result"','id="submit"']:
        assert html.count(marker)==1
    assert html.count('data-feeling=')==33
    assert html.count('data-focus=')==15
    assert '/dashboard/daily-check-in.js' in html
    assert 'appearance.css' not in html and 'dc-master' not in html and 'id="dc-change"' not in html
    assert '100dvh' in css and '#080808' in css
    assert add_desktop_layout(html,'dashboard-daily-checkin')==html
    for theme in ('charcoal','amethyst','burgundy','botanical'):
        assert decorate_html(html.encode(),'/dashboard/daily-check-in',theme)==html.encode()
    unrelated=b'<!doctype html><html><head></head><body>Other</body></html>'
    assert decorate_html(unrelated,'/my-account','amethyst')!=unrelated
