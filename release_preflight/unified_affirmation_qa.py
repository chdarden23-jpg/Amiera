"""Authenticated browser + disposable PostgreSQL tests; mocked provider only."""
import json, os, sys, tempfile, threading, time
from datetime import date
from pathlib import Path
from unittest.mock import patch
from cryptography.fernet import Fernet
import httpx
import uvicorn
from playwright.sync_api import sync_playwright,expect
from release_preflight.real_app_qa import prepare_verified_database
API="/api/private-dashboard/affirmation-unified"
VAULT="/api/private-dashboard/affirmation-vault"
SETS=[
["I am worthy of respect even when my confidence has been shaken.","I am capable of choosing what supports my strength and independence.","I am committed to protecting my energy without abandoning my ambitions."],
["I am entitled to shape a future that reflects the values I cherish.","I am becoming a steadier presence in the midst of uncertainty.","I am the author of boundaries that honor my time and attention."],
["I am deserving of belonging without having to earn anyone's approval.","I am equipped to recognize possibility even during demanding moments.","I am devoted to decisions that reflect my dignity and purpose."],
["I am free to grow beyond expectations that no longer define me.","I am learning to meet difficult transitions with curiosity and resolve.","I am faithful to the priorities that give meaning to my life."]
]
def run():
    dsn=os.environ["ANEIRA_CI_POSTGRES_DSN"]
    assert dsn.startswith("postgresql://test_user:") and "@localhost:5432/aneira_test" in dsn
    with tempfile.TemporaryDirectory() as directory:
        os.environ.update(ANEIRA_POSTGRES_DSN=dsn,ANEIRA_DB_BACKEND="postgres",ANEIRA_DATABASE=str(Path(directory)/"isolated.sqlite"),ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1")
        os.environ.pop("ANEIRA_DEMO_MODE",None)
        prepare_verified_database(dsn,directory)
        import main
        import interactive_journal_engine
        from dashboard import affirmation_intelligence as old
        mod=sys.modules["aneira_app_membership"]
        server=uvicorn.Server(uvicorn.Config(main.app,host="127.0.0.1",port=8765,log_level="warning"))
        thread=threading.Thread(target=server.run,daemon=True);thread.start()
        url="http://127.0.0.1:8765"
        try:
            for _ in range(120):
                try:
                    if httpx.get(url+"/health",timeout=1).status_code==200:break
                except httpx.HTTPError:pass
                assert thread.is_alive()
                time.sleep(.25)
            else:raise RuntimeError("Application not ready")
            users=[]
            for i in range(2):
                email=f"unified-affirmation-{i}@example.invalid";password="Synthetic-test-83271"
                mod.storage.register(email,password);token=mod.storage.login(email,password);uid=int(mod.storage.identify(token))
                with mod.storage.connect() as db:
                    db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
                users.append((uid,token))
            old_id="a"*32
            with mod.storage.connect() as db:
                db.execute("INSERT INTO affirmation_vault(id,member_id,created_at,card_type,feeling_now,need_now,card_text,source_calibration) VALUES(?,?,?,?,?,?,?,?)",
                           (old_id,users[0][0],time.time(),"reality",old.enc("Steady"),old.enc("Courage"),old.enc("I am allowed to begin again."),"legacy"))
            calls=[]
            def fake(payload,**kw):
                data=json.loads(payload["contents"][0]["parts"][0]["text"])
                assert data["feelings"] and data["needs"] and data["desired"]
                calls.append(data)
                cards=[{"type":k,"text":t} for k,t in zip(("reality","mantra","standard"),SETS[min(len(calls)-1,len(SETS)-1)])]
                return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":json.dumps({"cards":cards})}]}}]}
            def client(i):return httpx.Client(base_url=url,cookies={"aneira_session":users[i][1]},headers={"Origin":url},timeout=20)
            with patch.object(interactive_journal_engine,"_generate_journal_payload",fake):
                with client(0) as a,client(1) as b:
                    assert a.get("/affirmations").status_code==200
                    assert a.get("/dashboard/daily-check-in").status_code==200
                    assert a.get("/achievement-center").status_code==200
                    assert a.get(VAULT).json()["cards"][0]["id"]==old_id
                    assert b.get(VAULT).json()["cards"]==[]
                    p={"feelings":["Angry","Hopeful"],"needs":["Courage","Reassurance"],"desired":["Strong","Peaceful"],"local_date":date.today().isoformat()}
                    r=a.post(API,json=p);assert r.status_code==200,r.text
                    first=r.json();assert all(c["text"].startswith("I am ") for c in first["cards"])
                    assert b.post(VAULT,json={"calibration_id":first["id"],"card_type":"reality"}).status_code==404
                    assert b.post(API,json={**p,"previous_id":first["id"]}).status_code==404
                    saved=a.post(VAULT,json={"calibration_id":first["id"],"card_type":"reality"});assert saved.status_code==200,saved.text
                    assert len(a.get(VAULT).json()["cards"])==2
                    assert b.get(VAULT).json()["cards"]==[]
                    r=a.post(API,json={**p,"previous_id":first["id"]});assert r.status_code==200,r.text
                    assert r.json()["cards"]!=first["cards"]
                    assert a.post(API,json={**p,"desired":[]}).status_code==422
                    assert a.post(API,json=p,headers={"Origin":"https://invalid.example"}).status_code==403
                    assert calls[0]["desired"]==p["desired"] and calls[0]["feelings"]==p["feelings"]
                    print("PASS original vault preservation, PostgreSQL, three-axis provider payload, regenerate, member isolation and origin enforcement",flush=True)
                with sync_playwright() as playwright:
                    browser=playwright.chromium.launch()
                    try:
                        for width,height in ((320,568),(375,667),(390,844),(430,932),(1440,900)):
                            ctx=browser.new_context(viewport={"width":width,"height":height},accept_downloads=True,permissions=["clipboard-read","clipboard-write"])
                            ctx.add_cookies([{"name":"aneira_session","value":users[0][1],"url":url}])
                            page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                            page.goto(url+"/affirmations",wait_until="networkidle")
                            expect(page.locator("#generate")).to_be_enabled()
                            assert page.locator("fieldset").count()==3
                            assert page.locator("a").count()==1
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                            assert page.get_by_text("Mental Clarity",exact=True).count()==0
                            assert page.locator(".lux-panel[open]").count()==0
                            if width<=800:
                                assert page.locator("#panel-vault").bounding_box()["y"]+page.locator("#panel-vault").bounding_box()["height"]<=height
                                assert page.locator("#affirmation-app").evaluate("(e)=>e.scrollHeight<=e.clientHeight+1")
                            page.locator("#summary-feelings").click()
                            assert page.locator(".lux-panel[open]").count()==1
                            page.locator("#summary-feelings").click()
                            assert page.locator(".lux-panel[open]").count()==0
                            if width==390:
                                page.locator("#summary-feelings").click()
                                page.locator("#feelings button").filter(has_text="Overwhelmed").click()
                                page.locator("#feelings button").filter(has_text="Exhausted").click()
                                page.locator("#feeling-text").fill("A demanding transition")
                                page.locator("#summary-needs").click()
                                expect(page.locator("#selection-feelings")).to_contain_text("Overwhelmed")
                                page.locator("#needs button").filter(has_text="Self-belief").click()
                                page.locator("#needs button").filter(has_text="Self-respect").click()
                                page.locator("#summary-desired").click()
                                page.locator("#desired button").filter(has_text="I want to feel strong").click()
                                page.locator("#desired button").filter(has_text="I want to feel confident").click()
                                assert page.locator(".lux-panel[open]").count()==1
                                page.locator("#generate").click()
                                expect(page.locator("#results")).to_be_visible(timeout=15000)
                                assert page.locator("#cards .ai-card").count()==3
                                assert page.locator("#results").get_attribute("open") is not None
                                assert page.locator("#feelings [aria-pressed=true]").count()==2
                                assert calls[-1]["feeling_text"]=="A demanding transition"
                                first=page.locator("#cards .ai-card-copy").first.inner_text()
                                page.get_by_role("button",name="Generate new affirmations").click()
                                expect(page.locator("#cards .ai-card-copy").first).not_to_have_text(first)
                                page.locator("#cards").get_by_role("button",name="Save to Vault").first.click()
                                expect(page.locator("#cards").get_by_role("button",name="Saved",exact=True)).to_be_visible()
                                expect(page.locator("#vault .ai-card")).to_have_count(3)
                                expect(page.locator("#vault-count")).to_have_text("3 saved affirmations")
                                page.locator("#cards").get_by_role("button",name="Copy",exact=True).first.click()
                                expect(page.locator("#status")).to_have_text("Affirmation copied.")
                                with page.expect_download() as d:
                                    page.locator("#cards").get_by_role("button",name="Download artwork",exact=True).first.click()
                                assert d.value.suggested_filename.endswith(".png")
                                from PIL import Image
                                with Image.open(d.value.path()) as img:assert img.size==(2550,3300)
                                page.locator("#cards input[type=checkbox]").nth(0).check()
                                page.locator("#cards input[type=checkbox]").nth(1).check()
                                with page.expect_download() as d:
                                    page.locator("#download-selected").click()
                                assert d.value.suggested_filename.endswith(".html")
                                page.evaluate("window.print=()=>{}")
                                page.locator("#print-selected").click()
                                assert page.locator("#print-root .print-card").count()==2
                                page.emulate_media(media="print")
                                expect(page.locator("#print-root")).to_be_visible()
                                expect(page.locator("#affirmation-app")).to_be_hidden()
                                pdf=page.pdf(print_background=True,prefer_css_page_size=True)
                                assert pdf.startswith(b"%PDF")
                                page.emulate_media(media="screen")
                                print("PASS browser selections, same-page generation/regeneration, save, copy, high-resolution PNG, collection download and print isolation",flush=True)
                            assert not errors,errors
                            ctx.close()
                    finally:browser.close()
            print("PASS five responsive viewport checks and collapsed mobile fit",flush=True)
        finally:server.should_exit=True;thread.join(timeout=10)
if __name__=="__main__":run()
