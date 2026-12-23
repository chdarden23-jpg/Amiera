"""Source integration checks; not a substitute for real browser results."""
from aneira_owner_visual import member_visual_document, decorate_member_visual, OWNER
from aneira_luxury_presentation import page_mode, frame_family
from aneira_visual_standard import THEMES, build_css
from aneira_owner_home import _markup

DOC=b'<html><head><meta name="theme-color" content="#ffffff"></head><body><main><button id="save">Save</button><script src="/controller.js"></script></main></body></html>'
def test_member_scope_and_preservation():
    for theme,t in THEMES.items():
        out=decorate_member_visual(DOC,"/my-account",theme,page_mode,frame_family)
        assert OWNER in out
        assert b'data-aneira-theme="'+theme.encode()+b'"' in out
        assert b'content="'+t["edge"].encode()+b'"' in out
        assert b'<button id="save">Save</button><script src="/controller.js"></script>' in out
        assert b'plain.css' not in out and b'owner-visual-standard.css' in out
        assert out == decorate_member_visual(out,"/my-account",theme,page_mode,frame_family)
def test_protected_scope():
    for path in ("/","/login","/create-account","/organizations","/organizations/admin","/eap","/employee-assistance-programs","/admin","/membership"):
        assert not member_visual_document(path,DOC,page_mode,frame_family)
def test_native_home_bindings():
    markup=_markup('<div id="am-affirmation">Live affirmation</div>','<strong id="am-checkin-streak-count">1</strong>')
    assert markup.count('class="oh-slot-main"')==4
    assert markup.count('class="oh-slot-edit"')==4
    assert 'id="am-affirmation"' in markup and 'id="am-checkin-streak-count"' in markup
    assert markup.index('class="oh-checkin"') < markup.index('id="am-checkin-streak-count"') < markup.index('class="oh-affirmation"')
    assert all(x in markup for x in ("Welcome Back","Daily Tools","My Tools","Daily Check-Off","Achievement Center","All Tools"))
    assert 'data-an-role="affirmation"' in markup
def test_exact_contract():
    css=build_css()
    assert len(THEMES)==4 and all(t["edge"] in css for t in THEMES.values())
    assert '--an-affirm-paper:' in css
    assert 'min-height:100dvh' in css


def test_native_dv_hotspots_are_legible_and_emergency_exit_preserved():
    from pathlib import Path
    css=Path("luxury_ui/owner-native.css").read_text()
    roles=Path("luxury_ui/owner-native-roles.js").read_text()
    from pathlib import Path
    assert '#dv-approved-mobile .dv-x-hotspot{position:absolute' in Path('dv_exact_ui/mobile.css').read_text()
    assert 'body>#app{display:none!important}' in Path('dv_exact_ui/mobile.css').read_text()
    assert 'family==="dv-home"&&node.closest("#dv-approved-mobile .dv-x-art")' in roles
    assert 'link.textContent=link.getAttribute("aria-label")' in roles


def test_grief_and_sessions_native_presentation_preserves_action_bindings():
    from pathlib import Path
    css=Path("luxury_ui/owner-native.css").read_text()
    js=Path("luxury_ui/owner-native-roles.js").read_text()
    assert 'data-gh-open' in Path('grief_home_ui/mobile.js').read_text()
    assert 'body>#app{display:none!important}' in Path('grief_home_ui/mobile.css').read_text()
    assert 'button.textContent=button.getAttribute("aria-label")' in js
    assert ".sm-hub-hero img {display:none;" in Path('sessions_master/master.css').read_text()
    assert "heading.textContent=text" in js


def test_source_retirement_layer_and_accessibility():
    from pathlib import Path
    css=Path('luxury_ui/owner-native.css').read_text()
    assert css.startswith('@layer aneira-reset, aneira-legacy, aneira-tokens, aneira-owner-native, aneira-utilities;')
    assert '@layer aneira-owner-native {' in css
    assert css.count('!important') <= 11
    for path in ('dv_exact_ui/mobile.css','grief_home_ui/mobile.css','achievement_center_ui/home-v2.css','sessions_master/master.css','aneira_routines_luxe.css'):
        assert Path(path).read_text().lstrip().startswith('@layer aneira-legacy {')
    assert 'body>:not(#dv-approved-mobile){display:none!important}' not in Path('dv_exact_ui/mobile.css').read_text()

def test_responsive_owner_art_is_selected_without_replacing_native_controls():
    from pathlib import Path
    css=Path("luxury_ui/owner-native.css").read_text()
    assert "background-image:var(--an-owner-foot)" in css
    assert "container-type:inline-size" in css
    assert "min-height:clamp(94px,12cqw,168px)" in css
    generated=build_css()
    for theme in THEMES:
        assert f'/static/member-home/owner-home/{theme}.jpg' in generated


def test_four_change_controls_visible_before_and_after_shortcut_load():
    markup=_markup('<div id="am-affirmation">Live</div>','<strong id="am-checkin-streak-count">0</strong>')
    assert markup.count('class="oh-slot-edit"')==4
    assert 'data-an-role="secondary" hidden>Change' not in markup
    js=__import__('pathlib').Path('static/member-home/owner-home/home.js').read_text()
    assert "edit.hidden=false" in js
    assert ".addEventListener('click',()=>open(i))" in js


def test_achievement_global_canvas_uses_active_theme_not_obsolete_burgundy():
    from pathlib import Path
    wide=Path("achievement_center_ui/viewport-fit.css").read_text()
    goals=Path("achievement_center_ui/locked-goals.css").read_text()
    assert "overflow:hidden;background:#3D071B!important" not in wide
    assert "overflow:hidden;background:var(--an-edge)" in wide
    assert "html.ac-locked-goals-page{background:var(--an-edge);" in goals
    assert "body.ac-locked-goals{background:var(--an-edge);" in goals
    assert "my-current-goals-edge.png" in goals


def test_rumination_menu_retirement_keeps_active_exercise_scope():
    from pathlib import Path
    source=Path("aneira_owner_visual.py").read_text()
    assert 'body:has(#panel-shuffle:not([hidden])) {' in source
    assert 'html:has(body #panel-shuffle:not([hidden]))' in source
    assert 'exercise_source.count(old_body) == 2' in source


def test_my_current_goals_mobile_canvas_has_no_fixed_burgundy():
    from pathlib import Path
    css=Path("achievement_center_ui/locked-goals.css").read_text()
    assert "#3D071B" not in css
    assert "linear-gradient(var(--an-edge) 0%,var(--an-edge) 10%" in css
    assert "my-current-goals-edge.png" in css


def test_retired_legacy_activity_visual_remains_hidden_but_dom_is_kept():
    source=__import__('pathlib').Path('aneira_owner_home.py').read_text()
    assert 'data-an-retired="owner-native-home" hidden' in source
    css=__import__('pathlib').Path('luxury_ui/owner-native.css').read_text()
    assert "word-break:normal;overflow-wrap:normal;hyphens:none" in css


def test_approved_graphic_components_not_flattened_or_duplicated():
    from pathlib import Path
    css=Path('luxury_ui/owner-native.css').read_text()
    roles=Path('luxury_ui/owner-native-roles.js').read_text()
    assert '[data-an-family="achievement-home"] #home.ac-v2' not in css
    assert '[data-an-family="dv-home"] #dv-approved-mobile .dv-x-art' not in css
    assert '[data-an-family="grief"] #gh-approved-home .gh-art' not in css
    assert 'main.achievement-shell>header.approved-art' in roles


def test_native_home_footer_art_uses_original_theme_asset_and_responsive_height():
    from pathlib import Path
    css=Path("luxury_ui/owner-native.css").read_text()
    assert 'footer.oh-native-footer[data-an-role="footer"]' in css
    assert "background-image:var(--an-owner-foot)" in css
    assert "min-height:clamp(48px,8cqw,108px)" in css


def test_authenticated_global_theme_persistence_and_botanical_fallback():
    from aneira_luxury_presentation import load_global_theme
    class Store:
        def __init__(self, value): self.value=value;self.calls=[]
        def load(self, user, kind, key):
            self.calls.append((user,kind,key))
            return self.value
    for profile, expected in (
        ({"theme":"amethyst"},"amethyst"),
        ({"theme":"botanical"},"botanical"),
        ({"theme":"burgundy"},"burgundy"),
        ({"theme":"charcoal"},"charcoal"),
        ({"theme":"unknown"},"botanical"),
        ({}, "botanical"),
    ):
        store=Store(profile)
        assert load_global_theme(store,"member") == expected
        assert store.calls == [("member","member_account_profile","global_theme")]
    assert load_global_theme(Store(None),None) == "botanical"


def test_sessions_decorative_gradient_contains_no_unapproved_lavender_stop():
    from pathlib import Path
    src=Path("sessions_master/master.css").read_text()
    assert "#ecd6e7" not in src.lower()
    assert "#F5E2CF" in src

def test_owner_native_home_retired_dashboard_stylesheet_sources():
    doc=(b'<html><head>'
         b'<link rel="stylesheet" href="/dashboard/dashboard.css?v=old">'
         b'<link rel="stylesheet" href="/dashboard/member_home.css?v=old">'
         b'</head><body>'
         + _markup('<div id="am-affirmation">Live</div>','<strong id="am-checkin-streak-count">3</strong>').encode()
         + b'<link rel="stylesheet" href="/rumination-assets/dashboard-card.css">'
         + b'</body></html>')
    out=decorate_member_visual(doc,'/dashboard/','botanical',page_mode,frame_family)
    assert b'/dashboard/dashboard.css' not in out
    assert b'/dashboard/member_home.css' not in out
    assert b'/rumination-assets/dashboard-card.css' not in out
    assert b'id="am-affirmation"' in out
    assert b'id="am-checkin-streak-count"' in out


def test_owner_native_css_balanced_blocks_and_independent_home_container():
    from pathlib import Path
    css=Path("luxury_ui/owner-native.css").read_text()
    assert css.count("{")==css.count("}")
    assert "container-type:inline-size}" in css


def test_authorized_home_copy_and_source_graphical_hierarchy():
    from pathlib import Path
    markup=_markup('<div id="am-affirmation">Live</div>','<strong id="am-checkin-streak-count">0</strong>')
    for expected in ("Your Daily Toolkit for Clarity, Focus &amp; Progress", "Stay on track and build momentum.", "Set goals, take action and measure progress."):
        assert expected in markup
    css=Path("luxury_ui/owner-native.css").read_text()
    assert 'lotus-gilt.svg' in css
    assert 'background:var(--an-owner-foot) center bottom' in css
    assert css.count("{")==css.count("}")


def test_approved_daily_checkin_artwork_not_flattened_or_restyled():
    from pathlib import Path
    css=Path('luxury_ui/owner-native.css').read_text()
    roles=Path('luxury_ui/owner-native-roles.js').read_text()
    decorator=Path('aneira_owner_visual.py').read_text()
    assert 'html[data-owner-four-originals="20261223"][data-an-family=checkin] #dc-locked#dc-locked{' not in css
    assert 'family==="checkin"&&node.closest("#dc-locked")' in roles
    assert '/static/owner-checkin/owner.css' in decorator
    assert '--owner-main:' in Path('static/owner-checkin/owner.css').read_text()


def test_immersive_daily_checkin_footer_is_anchored_at_viewport_bottom():
    from pathlib import Path
    css=Path('static/owner-checkin/owner.css').read_text()
    assert 'body>#an-universal-footer{' in css
    assert 'position:fixed;bottom:0;left:0;right:0' in css
