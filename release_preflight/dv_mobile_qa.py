"""Exercise the real DV routes with a disposable app, user, and Chromium."""
import os
from pathlib import Path
import sys
import tempfile

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright


def run():
    with tempfile.TemporaryDirectory(prefix="aneira-dv-mobile-") as d:
        os.environ.update(
            ANEIRA_DB_BACKEND="sqlite", ANEIRA_DATABASE=str(Path(d) / "test.sqlite3"),
            ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(), ANEIRA_INSECURE_LOCAL="1",
            ANEIRA_MIGRATION_MODE="off",
        )
        for key in ("ANEIRA_POSTGRES_DSN", "DATABASE_URL", "ANEIRA_DEMO_MODE", "STRIPE_SECRET_KEY", "STRIPE_API_KEY"):
            os.environ.pop(key, None)
        import main
        mod = sys.modules["aneira_app_membership"]
        base = "http://testserver"
        paths = ("/dv-hub/", "/dv-hub/goals")
        with TestClient(main.app, follow_redirects=False) as client, sync_playwright() as p:
            email = "dv-layout-smoke@example.invalid"
            password = "Synthetic-layout-4217"
            mod.storage.register(email, password)
            token = mod.storage.login(email, password)
            uid = int(mod.storage.identify(token))
            with mod.storage.connect() as db:
                db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",
                           (uid, 1, uid))
            for path in paths:
                assert client.get(path).status_code in (302, 303, 307, 401, 403)
                res = client.get(path, cookies={"aneira_session": token})
                assert res.status_code == 200 and 'data-aneira-theme="protected"' in res.text, (path, res.status_code)
                assert 'dv-mobile.css' in res.text
            assert 'dv-mobile.css' not in client.get("/dashboard/", cookies={"aneira_session": token}).text

            browser = p.chromium.launch(executable_path=os.getenv("ANEIRA_QA_CHROMIUM"), args=["--no-sandbox"])
            try:
                for w, h in [(320, 568), (375, 667), (390, 844), (430, 932), (600, 800),
                             (650, 780), (667, 375), (768, 1024), (1440, 900)]:
                    context = browser.new_context(viewport={"width": w, "height": h},
                                                  device_scale_factor=1, has_touch=w < 768)
                    context.add_cookies([{"name": "aneira_session", "value": token, "url": base}])
                    page = context.new_page()
                    page.set_default_timeout(8000)
                    problems = []
                    page.on("pageerror", lambda event: problems.append(str(event)))
                    page.on("console", lambda msg: problems.append(msg.text)
                            if msg.type == "error" and "Content Security Policy" in msg.text else None)

                    def dispatch(route):
                        from urllib.parse import urlsplit
                        u = urlsplit(route.request.url)
                        if u.netloc != "testserver":
                            route.abort()
                            return
                        target = u.path + ("?" + u.query if u.query else "")
                        response = client.request(route.request.method, target,
                                                  cookies={"aneira_session": token},
                                                  headers={"Origin": base}, content=route.request.post_data_buffer)
                        headers = {k: v for k, v in response.headers.items()
                                   if k.lower() not in {"content-encoding", "content-length", "transfer-encoding"}}
                        route.fulfill(status=response.status_code, headers=headers, body=response.content)
                    page.route("**/*", dispatch)

                    for path in paths:
                        response = page.goto(base + path)
                        assert response.status == 200, (path, response.status)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (w, path)
                        off = page.locator("main a[href], header a[href], main button").evaluate_all("""els=>els.filter(e=>{
                          const r=e.getBoundingClientRect();return r.width && r.height && (r.left < -1 || r.right > innerWidth+1)
                        }).map(e=>e.textContent.trim())""")
                        assert not off, (w, path, off)
                        palette_unchanged = page.evaluate("""() => {
                          const link=document.querySelector('link[href*="dv-mobile.css"]');
                          const selectors=['body','header','h1','main','header a','main button','.tool-card','.info-modal'];
                          const colors=()=>selectors.map(sel=>{const e=document.querySelector(sel);if(!e)return null;
                            const s=getComputedStyle(e);return [s.color,s.backgroundColor,s.backgroundImage,s.borderTopColor,s.fontFamily]});
                          const current=JSON.stringify(colors()); link.disabled=true;
                          const same=current===JSON.stringify(colors());link.disabled=false;return same;
                        }""")
                        assert palette_unchanged, (w, path, "palette/typeface changed")
                        if w == 390 and (output := os.getenv("ANEIRA_DV_QA_SCREENSHOTS")):
                            dest = Path(output)
                            dest.mkdir(parents=True, exist_ok=True)
                            filename = "ANEIRA-DV-Hub-390.png" if path == paths[0] else "ANEIRA-DV-Goals-390.png"
                            page.screenshot(path=str(dest / filename), full_page=True)

                        if path == paths[0]:
                            exit = page.locator(".quick-exit")
                            assert exit.get_attribute("href") == "https://www.google.com/"
                            assert exit.get_attribute("rel") == "noreferrer"
                            assert "does not clear browser history" in exit.get_attribute("title")
                            assert page.locator(".hub-nav a").count() == 6
                            assert page.locator(".tool-card").count() == 6
                            if w <= 650:
                                for control in page.locator(".hub-nav a, .quick-exit, .card-link").all():
                                    assert control.bounding_box()["height"] >= 44, (w, control.text_content())
                            if w <= 500:
                                assert len(page.locator(".tool-grid").evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ')")) == 1
                            info = page.locator(".info-button")
                            for i in range(info.count()):
                                info.nth(i).click()
                                dialog = page.locator(".info-modal[open]")
                                assert dialog.count() == 1, (w, i, problems)
                                rect = dialog.bounding_box()
                                assert rect["x"] >= 0 and rect["y"] >= 0 and rect["x"] + rect["width"] <= w + 1
                                dialog.locator(".modal-x").click()
                                assert dialog.count() == 0
                        else:
                            page.locator(".tabs button[data-filter=completed]").click()
                            assert page.locator(".tabs button[data-filter=completed]").get_attribute("aria-selected") == "true"
                            page.locator("#create-goal").click()
                            drawer = page.locator("#goal-drawer[open]")
                            assert drawer.count() == 1
                            rect = drawer.bounding_box()
                            assert rect["x"] >= 0 and rect["x"] + rect["width"] <= w + 1
                            assert drawer.evaluate("d=>d.scrollWidth <= d.clientWidth + 1")
                            drawer.locator("#close-goal").click()
                            assert drawer.count() == 0

                    assert not problems, (w, problems)
                    print(f"PASS {w}x{h}: controls, modal and goals flow", flush=True)
                    context.close()
            finally:
                browser.close()


if __name__ == "__main__":
    run()
