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
        return {"theme":"amethyst"} if user==1 else {"theme":"botanical"}

def test_injection_is_idempotent_and_propagates_selected_palette():
    a=decorate_html(PAGE,"/my-account","amethyst")
    assert a==decorate_html(a,"/my-account","amethyst")
    assert b'data-aneira-theme="amethyst"' in a
    assert b'<script>const a=1;</script>' in a
    assert b'<a href="/original" id="original">Original</a>' in a
    for path in ("/grief-hub","/dv-hub/","/recovery-studio/triggered"):
        for theme in ("botanical","amethyst","charcoal","burgundy"):
            rendered=decorate_html(PAGE,path,theme)
            assert b'data-aneira-theme="'+theme.encode()+b'"' in rendered
            assert b'data-aneira-theme="protected"' not in rendered
            assert b'<a href="/original" id="original">Original</a>' in rendered
            assert rendered==decorate_html(rendered,path,theme)
    assert decorate_html(b"fragment","/my-account","amethyst")==b"fragment"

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
            assert 'data-aneira-theme="amethyst"' in r.text
            assert int(r.headers["content-length"])==len(r.content)
            assert r.headers["cache-control"]=="private, no-store"
        assert c.get("/my-account").headers["content-security-policy"]=="script-src 'self'"
        assert c.get("/my-account").headers["x-test"]=="untouched"
        assert c.get("/api/data").json()=={"original":1}
        assert c.get("/audio").content==b"sound"
        assert c.get("/redirect",follow_redirects=False).status_code==307
        assert c.get("/denied").content==PAGE
        c.cookies.set("aneira_session","two")
        assert 'data-aneira-theme="botanical"' in c.get("/my-account").text

def test_public_lotus_does_not_turn_marketing_into_immersive_mode():
    landing=PAGE.replace(b"</body>",b'<div id="lotusStage"></div></body>')
    assert b'data-aneira-mode="public"' in decorate_html(landing,"/","amethyst")

def test_organization_documents_with_omitted_optional_tags():
    fragment=b'<!doctype html><meta charset="utf-8"><meta name="theme-color" content="#2D1E3E"><title>Enrollment</title><style>body{color:#fff}</style><main><form id="org"><input name="code"></form></main><script src="/static/org.js"></script>'
    for path in ("/organizations/admin","/organizations/enroll"):
        result=decorate_html(fragment,path,"amethyst")
        assert b'data-aneira-theme="amethyst"' in result
        assert b'/static/luxury/master.css' in result
        assert b'<form id="org"><input name="code"></form>' in result
        assert result.count(b'name="theme-color"') == 1
        assert b'<meta name="theme-color" content="#76368A">' in result
        assert b'<script src="/static/org.js"></script>' in result
        assert result==decorate_html(result,path,"amethyst")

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
        for theme, color in (("botanical", b"#328568"),("amethyst", b"#76368A"),("charcoal", b"#696970"),("burgundy", b"#B82548")):
            decorated = decorate_html(base, route, theme)
            assert decorated == decorate_html(decorated, route, theme)
            assert script in decorated and viewport in decorated
            assert b'<meta name="theme-color" content="' + color + b'">' in decorated
            assert b'<meta name=theme-color ' not in decorated and b'NAME="theme-color"' not in decorated
            assert b'<main>Approved artwork and controls</main>' in decorated
    for route in ("/dv-hub/", "/grief-hub", "/education/module01", "/integrated-assessment/"):
        for theme,color in (("botanical",b"#328568"),("amethyst",b"#76368A"),("charcoal",b"#696970"),("burgundy",b"#B82548")):
            rendered=decorate_html(base,route,theme)
            assert b'data-aneira-theme="'+theme.encode()+b'"' in rendered
            assert b'<meta name="theme-color" content="'+color+b'">' in rendered
            assert b'<meta name=theme-color ' not in rendered and b'NAME="theme-color"' not in rendered
            assert script in rendered and viewport in rendered
            assert b'<main>Approved artwork and controls</main>' in rendered
            assert rendered==decorate_html(rendered,route,theme)


def test_checkin_result_preloads_exact_same_theme_asset_and_keeps_live_controls():
    original=b"/static/checkin-master/mirror-complete.png"
    page=(b'<html><head><link rel="preload" as="image" href="'+original+
          b'"></head><body><main id="dc-locked"><form id="daily-form"></form></main><section id="result" hidden><img src="'+original+
          b'"><button id="close-result">Close</button></section></body></html>')
    for theme in ("botanical","amethyst","charcoal","burgundy"):
        r=decorate_html(page,"/dashboard/daily-check-in",theme)
        expected=f"/static/luxury/art/{theme}/checkin-mirror-complete.webp".encode()
        assert r.count(expected)==2 and original not in r
        assert b'<form id="daily-form"></form>' in r and b'<button id="close-result">Close</button>' in r
        assert decorate_html(r,"/dashboard/daily-check-in",theme)==r


def test_reference_frame_art_installs_without_altering_theme_dimensions(tmp_path, monkeypatch):
    from PIL import Image
    import json,hashlib
    from aneira_luxury_presentation import install_luxury_presentation, UI
    import aneira_luxury_art
    # Exercise the actual frame installer without rebuilding unrelated art.
    monkeypatch.setattr(aneira_luxury_art, "build_art", lambda root, target: [])
    install_luxury_presentation(FastAPI(), Storage(), tmp_path)
    target=tmp_path/"static"/"luxury"/"frame"
    assets=json.loads((UI/"frame-assets.json").read_text())
    for name,asset in assets.items():
        assert hashlib.sha256((target/name).read_bytes()).hexdigest()==asset["sha256"]
    for theme in ("botanical","amethyst","charcoal","burgundy"):
        for part,size in (("header",(494,88)),("footer",(490,65))):
            name=f"{part}-{theme}.webp"
            with Image.open(target/name) as image:
                assert image.size==size
    for name,size in (("brand.png",(208,46)),("lotus.png",(83,42))):
        with Image.open(target/name) as image:
            assert image.size==size and image.mode=="RGBA"
            assert image.getchannel("A").getextrema()==(0,255)
    css=(target.parent/"universal.css").read_text()
    assert "88/709" in css and "44/709" in css
    assert "--an-frame-header-art" in css and "--an-frame-footer-art" in css
