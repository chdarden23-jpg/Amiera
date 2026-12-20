"""Authenticated visual preflight with disposable SQLite and the real app."""
from hashlib import sha256
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from aneira_dv_exact_artwork import DIGEST, ZONES


def run():
    with tempfile.TemporaryDirectory(prefix="dv-artwork-qa-") as d:
        os.environ.update(ANEIRA_DB_BACKEND="sqlite", ANEIRA_DATABASE=str(Path(d) / "test.sqlite3"),
                          ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),
                          ANEIRA_INSECURE_LOCAL="1", ANEIRA_MIGRATION_MODE="off")
        for key in ("ANEIRA_POSTGRES_DSN", "DATABASE_URL", "ANEIRA_DEMO_MODE", "STRIPE_SECRET_KEY", "STRIPE_API_KEY"):
            os.environ.pop(key, None)
        import main
        m = sys.modules["aneira_app_membership"]
        base = "http://testserver"
        with TestClient(main.app, follow_redirects=False) as client, sync_playwright() as p:
            assert client.get("/dv-hub/").status_code in (302, 303, 307, 401, 403)
            assert client.get("/dv-hub/approved-mobile.png").status_code in (302, 303, 307, 401, 403)
            email, password = "dv-exact-test@example.invalid", "Synthetic-Artwork-4217"
            m.storage.register(email, password)
            token = m.storage.login(email, password)
            uid = int(m.storage.identify(token))
            cookies = {"aneira_session": token}
            with m.storage.connect() as db:
                db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",
                           (uid, 1, uid))
            image = client.get("/dv-hub/approved-mobile.png", cookies=cookies)
            assert image.status_code == 200 and sha256(image.content).hexdigest() == DIGEST
            for name, path, _ in ZONES:
                res = client.get(path, cookies=cookies, follow_redirects=True)
                assert res.status_code == 200 and not str(res.url).endswith("/login"), (name, res.status_code, res.url)
                if name == "Guided Journaling":
                    assert 'data-mode="guided"' in res.text
            browser = p.chromium.launch(executable_path=os.getenv("ANEIRA_QA_CHROMIUM"), args=["--no-sandbox"])
            for theme in ("botanical", "amethyst"):
                m.storage.save(uid, "member_account_profile", "global_theme", {"theme": theme})
                for w,h in ((320,568),(375,667),(390,844),(430,932),(390,550),(768,1024)):
                    context = browser.new_context(viewport={"width":w,"height":h},has_touch=w<700)
                    context.add_cookies([{"name":"aneira_session","value":token,"url":base}])
                    page=context.new_page()
                    def dispatch(route):
                        u=urlsplit(route.request.url)
                        if u.netloc!="testserver":
                            return route.abort()
                        target=u.path+("?" + u.query if u.query else "")
                        res=client.request(route.request.method,target,cookies=cookies,headers={"Origin":base},
                                           content=route.request.post_data_buffer)
                        filtered={k:v for k,v in res.headers.items() if k not in ("content-length","content-encoding","transfer-encoding")}
                        route.fulfill(status=res.status_code,headers=filtered,body=res.content)
                    page.route("**/*",dispatch)
                    assert page.goto(base+"/dv-hub/").status==200
                    assert page.locator("html").get_attribute("data-aneira-theme")=="protected"
                    if w > 650:
                        assert not page.locator("#dv-approved-mobile").is_visible()
                        assert page.locator(".site-header .quick-exit").is_visible()
                        context.close()
                        continue
                    picture=page.locator("#dv-approved-mobile img")
                    picture.evaluate("e=>e.decode()")
                    fit=page.evaluate("""() => {
                      const box=e=>e.getBoundingClientRect();
                      const nav=box(document.querySelector('.dv-x-nav')), art=box(document.querySelector('.dv-x-art')),
                        im=document.querySelector('#dv-approved-mobile img'), r=box(im);
                      const hit=[...document.querySelectorAll('.dv-x-hotspot')].every(e=>{
                        const b=box(e);return document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===e &&
                          b.left>=art.left-.5&&b.right<=art.right+.5&&b.top>=art.top-.5&&b.bottom<=art.bottom+.5;
                      });
                      return {width:art.width, height:art.height, top:art.top, bottom:art.bottom,
                        artSourceWidth:im.naturalWidth,artSourceHeight:im.naturalHeight,
                        alignTop:r.top+r.height*214/1536,imageRatio:r.width/r.height,navBottom:nav.bottom,
                        scrollW:document.documentElement.scrollWidth,scrollH:document.documentElement.scrollHeight,
                        purple:getComputedStyle(document.querySelector('#dv-approved-mobile')).backgroundColor,hit};
                    }""")
                    assert fit["artSourceWidth"]==709 and fit["artSourceHeight"]==1536 and fit["hit"], (theme,w,h,fit)
                    assert fit["top"]>=fit["navBottom"]-.1 and fit["bottom"]<=h+.1, fit
                    assert abs(fit["alignTop"]-fit["top"])<.05 and abs(fit["imageRatio"]-709/1536)<.0002, fit
                    assert abs(fit["width"]-min(w,(h-48)*709/1031))<.08, fit
                    assert fit["scrollW"]<=w and fit["scrollH"]<=h and fit["purple"]=="rgb(25, 7, 36)", fit
                    x=page.locator("#dv-approved-mobile .dv-x-exit")
                    assert x.get_attribute("href")=="https://www.google.com/" and x.get_attribute("rel")=="noreferrer"
                    assert "does not clear browser history" in x.get_attribute("title")
                    assert page.locator("#dv-approved-mobile nav a").evaluate_all("els=>els.map(e=>e.getAttribute('href'))") == [
                        "/dashboard/","/my-account","https://www.google.com/",
                    ]
                    if w==390 and h==844 and (out:=os.getenv("ANEIRA_DV_QA_SCREENSHOTS")):
                        dest=Path(out);dest.mkdir(parents=True,exist_ok=True)
                        page.screenshot(path=str(dest/f"ANEIRA-DV-exact-{theme}-390.png"))
                    print(f"PASS {theme} {w}x{h}: exact aspect ratio, no scrolling, all seven hotspots",flush=True)
                    context.close()
            browser.close()


if __name__=="__main__":
    run()
