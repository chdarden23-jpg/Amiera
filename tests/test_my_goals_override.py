from aneira_aai.my_goals_override import verify_ui_integrity, MY_GOALS_LOCKED_CSS, render_my_goals_override, select_goals
import pytest

def test_locked_css_and_header():
    assert verify_ui_integrity()
    with pytest.raises(RuntimeError):
        verify_ui_integrity(MY_GOALS_LOCKED_CSS.replace("radial-gradient","linear-gradient"))
    html=render_my_goals_override({"id":"g1","title":"<script>alert(1)</script>","progress_pct":40},[]).body.decode()
    assert '<header class="aneira-top-header">' in html
    assert MY_GOALS_LOCKED_CSS in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "40%" in html
    assert 'href="/dashboard/"' in html

def test_empty_tab_and_selection():
    primary, secondary, tab=select_goals([],"completed")
    assert primary is None and secondary==[] and tab=="completed"
    assert "No goals in this view." in render_my_goals_override(primary,secondary,tab).body.decode()
