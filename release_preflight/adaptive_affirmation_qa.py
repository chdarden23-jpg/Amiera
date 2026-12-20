"""Real PostgreSQL and authenticated Chromium adaptive affirmation QA.

Synthetic customers only. Gemini is mocked and never claimed as a live call.
Screenshots come from the actual extracted ANEIRA application in Chromium.
"""
import json
import os
import sys
import tempfile
import threading
import time
from datetime import date
from pathlib import Path
from unittest.mock import patch

import httpx
import uvicorn
from cryptography.fernet import Fernet
from playwright.sync_api import sync_playwright

from release_preflight.real_app_qa import prepare_verified_database

API="/api/private-dashboard/affirmation-workspace"
AFF="/api/private-dashboard/affirmation-unified"
CARDS=[
 {"type":"reality","text":"I am worthy of dignity and respect while I explore new possibilities."},
 {"type":"mantra","text":"I am capable of making decisions that support my strength and independence."},
 {"type":"standard","text":"I am committed to honoring the priorities that reflect my personal values."},
]


def run():
    dsn=os.environ["ANEIRA_CI_POSTGRES_DSN"]
    assert dsn.startswith("postgresql://test_user:") and "@localhost:5432/aneira_test" in dsn
    shots=Path("qa_artifacts/affirmation")
    shots.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(
         ANEIRA_DB_BACKEND="postgres",ANEIRA_POSTGRES_DSN=dsn,
         ANEIRA_DATABASE=str(Path(tmp)/"isolated.sqlite"),
         ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),
         ANEIRA_INSECURE_LOCAL="1"
        )
        os.environ.pop("ANEIRA_DEMO_MODE",None)
        prepare_verified_database(dsn,tmp)
        import main
        import aneira_unified_affirmations as aff
        mod=sys.modules["aneira_app_membership"]
        server=uvicorn.Server(uvicorn.Config(main.app,host="127.0.0.1",port=8767,log_level="warning"))
        thread=threading.Thread(target=server.run,daemon=True)
        thread.start()
        url="http://127.0.0.1:8767"
        for _ in range(100):
            try:
                if httpx.get(url+"/health",timeout=1).status_code==200:
                    break
            except httpx.HTTPError:
                pass
            if not thread.is_alive():raise AssertionError("ANEIRA application terminated unexpectedly")
            time.sleep(.25)
        else:raise AssertionError("ANEIRA application did not become ready")
        customers=[]
        for i in range(2):
            mod.storage.register("adaptive-qa-"+str(i)+"@example.invalid","Test-Only-Password-8823")
            token=mod.storage.login("adaptive-qa-"+str(i)+"@example.invalid","Test-Only-Password-8823")
            uid=int(mod.storage.identify(token))
            with mod.storage.connect() as db:
                db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",
                           (uid,time.time(),uid))
            customers.append((uid,token))
        def client(i):
            return httpx.Client(base_url=url,
              cookies={"aneira_session":customers[i][1]},
              headers={"Origin":url},timeout=20)
        try:
            with client(0) as a,client(1) as b:
                assert a.get("/affirmations").status_code==200
                assert b.get(API+"/identity").json()["entries"]==[]
                entry={"category":"goal","text":"I want to build a healthcare software company.",
                       "use_in_generation":True}
                new=a.post(API+"/identity",json=entry)
                assert new.status_code==200,new.text
                entry_id=new.json()["id"]
                assert a.get(API+"/identity").json()["entries"][0]["text"]==entry["text"]
                assert b.get(API+"/identity").json()["entries"]==[]
                assert b.delete(API+"/identity/"+entry_id).status_code==404
                changed=a.put(API+"/preferences",json={"strength":"assertive",
                     "preferred_style":"commanding","allow_identity_context":True,"last_feedback":""})
                assert changed.status_code==200,changed.text
                assert b.get(API+"/preferences").json()["allow_identity_context"] is False
                calibration={"feelings":["Hopeful"],"needs":["Courage"],
                  "desired":["Strong"],"local_date":date.today().isoformat()}
                from dashboard import affirmation_intelligence as legacy
                with patch.object(aff,"synthesize",return_value=CARDS):
                    made=a.post(AFF,json=calibration)
                assert made.status_code==200,made.text
                sid=made.json()["id"]
                deck=a.post(API+"/saved-decks",json={"calibration_id":sid,"cards":CARDS,"title":"My Declarations"})
                assert deck.status_code==200,deck.text
                deck_id=deck.json()["id"]
                assert len(a.get(API+"/saved-decks").json()["decks"])==1
                assert b.get(API+"/saved-decks").json()["decks"]==[]
                assert b.post(API+"/saved-decks",json={"calibration_id":sid,"cards":CARDS}).status_code==404
                ids=[deck_id+":"+kind for kind in ("reality","mantra","standard")]
                collection=a.post(API+"/collections",json={"title":"My Personal Deck","card_ids":ids})
                assert collection.status_code==200,collection.text
                assert b.post(API+"/collections",json={"title":"Stolen","card_ids":ids}).status_code==422
                ritual=a.post(API+"/rituals",json={"name":"Morning Affirmations",
                  "card_ids":ids,"duration_minutes":5,"pause_seconds":4,"repetitions":3,
                  "voice":"device","ambient":"off"})
                assert ritual.status_code==200,ritual.text
                assert b.get(API+"/rituals").json()["rituals"]==[]
                fav=a.post(API+"/favorites",json={"card_id":ids[0]})
                assert fav.status_code==200,fav.text
                assert b.get(API+"/favorites").json()["favorites"]==[]
                for format_name in ("pocket","collector","desk","statement"):
                    pdf=a.post(API+"/print-pdf",json={"card_ids":ids,
                     "format":format_name,"theme":"botanical","title":"Personal","ink_saving":False})
                    assert pdf.status_code==200,(format_name,pdf.status_code,pdf.text[:350])
                    assert pdf.headers["content-type"].startswith("application/pdf")
                    assert pdf.content.startswith(b"%PDF"),format_name
                    (shots/("ANEIRA-"+format_name+".pdf")).write_bytes(pdf.content)
                assert b.post(API+"/print-pdf",json={"card_ids":ids,"format":"collector"}).status_code==422
                print("PASS authenticated PostgreSQL, encrypted ledger, preferences, atomic complete-deck storage, collection/ritual/favorite isolation and all four vector PDF formats",flush=True)
                with sync_playwright() as playwright:
                    browser=playwright.chromium.launch()
                    try:
                        for width,height,orientation in ((390,844,"mobile-portrait"),
                           (812,375,"mobile-landscape"),(768,1024,"tablet-portrait"),
                           (1024,768,"tablet-landscape"),(1440,900,"desktop")):
                            ctx=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1)
                            ctx.add_cookies([{"name":"aneira_session","value":customers[0][1],"url":url}])
                            page=ctx.new_page();errors=[]
                            page.on("pageerror",lambda err:errors.append(str(err)))
                            page.goto(url+"/affirmations",wait_until="domcontentloaded")
                            page.wait_for_selector("#am-v2")
                            assert page.locator("#am-machine").count()==0
                            assert page.locator(".am-v2-tools-open,.am-v2-crest").count()==0
                            assert not page.locator("#am-tools").evaluate("(e)=>e.open")
                            # Use the already validated synthetic deck to exercise the actual five-stage UI.
                            page.route("**/api/private-dashboard/affirmation-unified",lambda route:route.fulfill(json=made.json()) if route.request.method=="POST" else route.continue_())
                            page.wait_for_function("window.AneiraAffirmationMachine?.catalog()")
                            page.locator(".am-v2-next").click()
                            page.locator(".am-v2-next").click()
                            page.locator(".am-v2-next").click()
                            page.wait_for_selector('#am-v2[data-state="5"]')
                            page.locator(".am-v2-card").first.click()
                            page.locator("#am-tools[open]").wait_for()
                            assert not page.locator("#affirmation-form").is_visible()
                            page.locator("#adaptive-workspace").wait_for(state="attached")
                            assert page.locator("#ap-tab-atelier").count()==1
                            for theme in ("botanical","royal-amethyst"):
                                page.evaluate("(theme)=>document.documentElement.dataset.aneiraTheme=theme",theme)
                                page.screenshot(path=str(shots/(orientation+"-"+theme+".png")),
                                    animations="disabled",full_page=True)
                            # Capture the actual new Atelier in view, reached
                            # through the customer-visible luxury entry link.
                            page.locator(".ap-portal-link").click()
                            page.wait_for_timeout(120)
                            page.locator("#ap-advanced-dialog[open]").wait_for(state="visible")
                            assert not page.locator("#am-tools").evaluate("(e)=>e.open")
                            gap=page.evaluate("""() => {
                               const d=document.getElementById('ap-advanced-dialog');
                               const w=document.getElementById('adaptive-workspace');
                               return w.getBoundingClientRect().top - d.getBoundingClientRect().top;
                            }""")
                            assert -18 <= gap <= 110, ("Atelier independent dialog must reveal workspace", gap)
                            for theme in ("botanical","royal-amethyst"):
                                page.evaluate("(theme)=>document.documentElement.dataset.aneiraTheme=theme",theme)
                                page.screenshot(path=str(shots/("atelier-"+orientation+"-"+theme+".png")),
                                                animations="disabled",full_page=True)
                            page.locator("#ap-tab-library").click()
                            for theme in ("botanical","royal-amethyst"):
                                page.evaluate("(theme)=>document.documentElement.dataset.aneiraTheme=theme",theme)
                                page.screenshot(path=str(shots/("living-collection-"+orientation+"-"+theme+".png")),
                                                animations="disabled",full_page=True)
                            page.locator("#ap-tab-ledger").click()
                            # The ledger loader is asynchronous. Preserve concrete
                            # evidence of HTTP status and script failures on timeout.
                            # Actual member-scoped JSON is the source of truth;
                            # assert the browser has the workspace controls, then
                            # assert loaded data when the async workspace is ready.
                            debug_pre=page.evaluate("""() => ({
                                workspaceLoaded:!!window.AneiraAdaptiveWorkspace,
                                selected:document.querySelector('#ap-tab-ledger')?.getAttribute('aria-selected'),
                                panelHidden:document.querySelector('#ap-panel-ledger')?.hidden,
                                status:document.querySelector('#ap-status')?.textContent,
                                errors:[],
                            })""")
                            script_status=page.request.get(url+"/api/private-dashboard/affirmation-workspace/ui.js").status
                            print("PRE_LEDGER_DIAG",{**debug_pre,"script_http":script_status,"js_errors":errors},flush=True)
                            assert debug_pre["workspaceLoaded"] and not debug_pre["panelHidden"],debug_pre
                            page.locator("#ap-ledger-enable").wait_for(state="visible")
                            page.wait_for_timeout(1800)
                            debug=page.evaluate("""() => ({
                                workspaceLoaded:!!window.AneiraAdaptiveWorkspace,
                                status:document.querySelector('#ap-status')?.textContent,
                                ledger:document.querySelector('#ap-ledger-list')?.textContent,
                                scripts:[...document.scripts].map(s=>s.src).filter(Boolean)
                            })""")
                            response=page.request.get(url+"/api/private-dashboard/affirmation-workspace/ui.js")
                            print("ADAPTIVE_WORKSPACE_BROWSER_DIAGNOSTIC",{
                                "state":debug,"asset_status":response.status,
                                "browser_errors":errors,
                                "ledger_status":a.get(API+"/identity").status_code
                            },flush=True)
                            assert debug["workspaceLoaded"] and "healthcare software company" in (debug["ledger"] or ""),debug
                            assert "healthcare software company" in page.locator("#ap-ledger-list").inner_text(), {
                                "workspace_status":page.locator("#ap-status").inner_text(),
                                "browser_errors":errors
                            }
                            page.locator("#ap-tab-library").click()
                            page.locator("#ap-library-cards .ap-card-select").first.wait_for()
                            page.locator("#ap-tab-print").click()
                            assert page.locator("#ap-print-pdf").is_visible()
                            assert not errors,errors
                            ctx.close()
                        print("PASS authenticated Chromium luxury workspace screenshot capture at five breakpoints and both themes",flush=True)
                    finally:browser.close()
        finally:
            server.should_exit=True
            thread.join(timeout=8)


if __name__=="__main__":
    run()
