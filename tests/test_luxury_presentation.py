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

def test_injection_is_idempotent_and_protects_palette():
    a=decorate_html(PAGE,"/my-account","amethyst")
    assert a==decorate_html(a,"/my-account","amethyst")
    assert b'data-aneira-theme="amethyst"' in a
    assert b'<script>const a=1;</script>' in a
    assert b'<a href="/original" id="original">Original</a>' in a
    for path in ("/grief-hub","/dv-hub/","/recovery-studio/triggered"):
        assert b'data-aneira-theme="protected"' in decorate_html(PAGE,path,"amethyst")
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
    fragment=b'<!doctype html><meta charset="utf-8"><title>Enrollment</title><style>body{color:#fff}</style><main><form id="org"><input name="code"></form></main><script src="/static/org.js"></script>'
    for path in ("/organizations/admin","/organizations/enroll"):
        result=decorate_html(fragment,path,"amethyst")
        assert b'data-aneira-theme="amethyst"' in result
        assert b'/static/luxury/master.css' in result
        assert b'<form id="org"><input name="code"></form>' in result
        assert b'<script src="/static/org.js"></script>' in result
        assert result==decorate_html(result,path,"amethyst")


def test_dv_mobile_styles_are_scoped_to_the_two_hub_views():
    for path in ("/dv-hub", "/dv-hub/", "/dv-hub/index.html", "/dv-hub/goals"):
        out = decorate_html(PAGE, path, "amethyst")
        assert b'data-aneira-theme="protected"' in out
        assert out.count(b"/static/luxury/dv-mobile.css") == 1
        assert out == decorate_html(out, path, "amethyst")
    assert b'data-aneira-surface="dv-goals"' in decorate_html(PAGE, "/dv-hub/goals", "botanical")
    for path in ("/dashboard/", "/goals", "/education", "/dv-hub/unrelated", "/grief-hub"):
        assert b"dv-mobile.css" not in decorate_html(PAGE, path, "botanical")
