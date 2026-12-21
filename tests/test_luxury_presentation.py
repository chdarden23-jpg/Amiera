"""No-network tests of the theme transport, not full application verification."""
from pathlib import Path
from fastapi import FastAPI, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.testclient import TestClient
from aneira_luxury_presentation import LuxuryHTMLMiddleware, decorate_html, load_global_theme

PAGE=b'<!doctype html><html lang="en"><head><title>Tool</title><script>const a=1;</script></head><body><a href="/original" id="original">Original</a></body></html>'

class Storage:
    def identify(self, token): return {"one":1,"two":2}.get(token)
    def load(self, user, kind, key):
        assert kind=="member_account_profile" and key=="global_theme"
        return {"theme":"charcoal"} if user==1 else {"theme":"burgundy"}

def test_injection_is_idempotent_and_protects_palette():
    a=decorate_html(PAGE,"/my-account","charcoal")
    assert a==decorate_html(a,"/my-account","charcoal")
    assert b'data-aneira-theme="charcoal"' in a
    assert b'<script>const a=1;</script>' in a
    assert b'<a href="/original" id="original">Original</a>' in a
    for path in ("/grief-hub","/dv-hub/","/recovery-studio/triggered"):
        assert b'data-aneira-theme="charcoal"' in decorate_html(PAGE,path,"charcoal")
    assert decorate_html(b"fragment","/my-account","charcoal")==b"fragment"

def test_http_response_preserves_scripts_status_and_non_html(tmp_path):
    file=tmp_path/"page.html";file.write_bytes(PAGE)
    app=FastAPI()
    @app.get("/my-account")
    def html():return HTMLResponse(PAGE,headers={"Content-Security-Policy":"script-src 'self'","X-Test":"untouched"})
    @app.get("/file")
    def disk():return FileResponse(file)
    @app.get("/api/data")
    def data():return JSONResponse({"original":1})
    @app.get("/redirect")
    def redirect():return RedirectResponse("/my-account")
    @app.get("/denied")
    def denied():return HTMLResponse(PAGE,status_code=403)
    @app.get("/audio")
    def audio():return Response(b"sound",media_type="audio/wav")
    app.add_middleware(LuxuryHTMLMiddleware,storage=Storage())
    with TestClient(app) as c:
        c.cookies.set("aneira_session","one")
        for path in ("/my-account","/file"):
            r=c.get(path);assert r.status_code==200
            assert 'data-aneira-theme="charcoal"' in r.text
            assert int(r.headers["content-length"])==len(r.content)
            assert r.headers["cache-control"]=="private, no-store"
        assert c.get("/my-account").headers["content-security-policy"]=="script-src 'self'"
        assert c.get("/my-account").headers["x-test"]=="untouched"
        assert c.get("/api/data").json()=={"original":1}
        assert c.get("/audio").content==b"sound"
        assert c.get("/redirect",follow_redirects=False).status_code==307
        assert c.get("/denied").content==PAGE
        c.cookies.set("aneira_session","two")
        assert 'data-aneira-theme="burgundy"' in c.get("/my-account").text

def test_public_lotus_does_not_turn_marketing_into_immersive_mode():
    landing=PAGE.replace(b"</body>",b'<div id="lotusStage"></div></body>')
    assert b'data-aneira-mode="public"' in decorate_html(landing,"/","charcoal")

def test_organization_documents_with_omitted_optional_tags():
    fragment=b'<!doctype html><meta charset="utf-8"><meta name="theme-color" content="#2D1E3E"><title>Enrollment</title><style>body{color:#fff}</style><main><form id="org"><input name="code"></form></main><script src="/static/org.js"></script>'
    for path in ("/organizations/admin","/organizations/enroll"):
        result=decorate_html(fragment,path,"charcoal")
        assert b'data-aneira-theme="charcoal"' in result
        assert b'/static/luxury/master.css' in result
        assert b'<form id="org"><input name="code"></form>' in result
        assert result.count(b'name="theme-color"') == 1
        assert b'<meta name="theme-color" content="#242427">' in result
        assert b'<script src="/static/org.js"></script>' in result
        assert result==decorate_html(result,path,"charcoal")

def test_sitewide_browser_chrome_follows_member_theme_without_edits_to_hubs():
    base = (
        b'<!doctype html><html><head>'
        b'<meta name=theme-color media="(prefers-color-scheme: dark)" content="#111">'
        b'<meta content="#aaa" NAME="theme-color">'
        b'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        b'<script>const fixture=\'<meta name="theme-color" content="#123">\';</script>'
        b'</head><body><main>Approved artwork and controls</main></body></html>'
    )
    script = b'<script>const fixture=\'<meta name="theme-color" content="#123">\';</script>'
    viewport = b'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
    for route in ("/my-account", "/achievement-center", "/breathing-bubble", "/sleep-suite",
                  "/daily-routines", "/dashboard/daily-check-in", "/interactive-journaling",
                  "/rumination-hub", "/", "/contact"):
        for theme, color in (("burgundy", b"#490615"),("charcoal", b"#242427")):
            decorated = decorate_html(base, route, theme)
            assert decorated == decorate_html(decorated, route, theme)
            assert script in decorated and viewport in decorated
            assert b'<meta name="theme-color" content="' + color + b'">' in decorated
            assert b'<meta name=theme-color ' not in decorated and b'NAME="theme-color"' not in decorated
            assert b'<main>Approved artwork and controls</main>' in decorated
    for route in ("/dv-hub/", "/grief-hub", "/education/module01", "/integrated-assessment/"):
        rendered = decorate_html(base, route, "charcoal")
        assert b'name=theme-color media=' not in rendered and b'NAME="theme-color"' not in rendered
        assert b'<meta name="theme-color" content="#242427">' in rendered

def test_daily_checkin_uses_global_theme_and_keeps_live_bindings():
    original = (b'<!doctype html><html lang="en" data-dc-appearance="rose"><head>'
        b'<link rel="stylesheet" href="/static/checkin-themes/appearance.css?v=approved">'
        b'<script defer src="/static/checkin-themes/appearance.js?v=approved"></script>'
        b'</head><body><main id="dc-locked"><form id="daily-form"><input id="energy">'
        b'<button id="submit">Complete</button></form><button id="dc-change" type="button">Change Color</button>'
        b'<a id="dc-account" href="/my-account">My Account</a></main>'
        b'<dialog id="dc-colors"><button data-color="rose">Rose &amp; Gold</button>'
        b'<button data-color="sapphire">Sapphire &amp; Gold</button></dialog></body></html>')
    for theme in ("charcoal","burgundy"):
        page = decorate_html(original,"/dashboard/daily-check-in",theme)
        assert b'data-aneira-checkin-native="true"' in page
        assert b'data-dc-appearance=' not in page
        assert b'/static/checkin-themes/appearance.' not in page
        assert b'/static/luxury/checkin-native.css' in page
        assert b'/static/luxury/native-checkin.js' not in page
        assert b'id="dc-change"' not in page and b'id="dc-colors"' not in page
        assert b'data-color=' not in page
        assert page.count(b'id="dc-account"') == 1
        assert b'href="/my-account"' in page
        assert b'<form id="daily-form"><input id="energy"><button id="submit">Complete</button>' in page
        assert decorate_html(page,"/dashboard/daily-check-in",theme) == page
    protected = decorate_html(original,"/dv-hub/","charcoal")
    assert b'data-dc-appearance="rose"' not in protected and b'data-aneira-checkin-native' in protected


def test_native_home_removes_legacy_styles_and_keeps_controller():
    fixture=PAGE.replace(b"</head>",b'<link rel="stylesheet" href="/dashboard/member_home.css"><style>body{color:red}</style></head>').replace(b"</body>",b'<div data-native-home="20261221" class="mh-exact-home"><strong id="am-checkin-streak-count">0</strong></div></body>')
    page=decorate_html(fixture,"/dashboard/","charcoal")
    assert b"/static/luxury/dashboard-native.css" in page
    assert b"/dashboard/member_home.css" not in page and b"/static/luxury/art.css" not in page
    assert b'<script>const a=1;</script>' in page and b'id="am-checkin-streak-count"' in page
    assert decorate_html(page,"/dashboard/","charcoal")==page
    account=decorate_html(fixture,"/dashboard/","charcoal","view=account")
    assert b"/dashboard/member_home.css" in account
