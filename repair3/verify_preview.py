#!/usr/bin/env python3
"""ANEIRA Repair #3: test the actual FastAPI Daily Check-In member route on isolated data.

Never touches the production database, Stripe, Render, or live member records.
"""
from __future__ import annotations
import hashlib
import json
import os
import pathlib
import threading
import time
import tempfile

from cryptography.fernet import Fernet

ROOT = pathlib.Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))
ART = ROOT / "repair3"
PREVIEWS = ART / "previews"
PREVIEWS.mkdir(parents=True, exist_ok=True)
TEST_DIR = tempfile.TemporaryDirectory(prefix="aneira_repair3_test_")
DB_FILE = pathlib.Path(TEST_DIR.name) / "isolated.sqlite3"
os.environ.update({
    "ANEIRA_DATABASE": str(DB_FILE),
    "ANEIRA_DB_BACKEND": "sqlite",
    "ANEIRA_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
    "ANEIRA_INSECURE_LOCAL": "1",
    "ANEIRA_STRIPE_TEST_ONLY": "1",
    "ANEIRA_EDU_DATABASE_URL": "sqlite:///" + str(pathlib.Path(TEST_DIR.name) / "edu.sqlite3"),
})
os.environ.pop("ANEIRA_DEMO_MODE", None)

from playwright.sync_api import sync_playwright
import uvicorn
import main
import storage
from dashboard import daily_affirmation_engine as affirmations

REPORT = {"source":"actual FastAPI member route, isolated SQLite","screenshots":{},"functional":{},"desktop":{}}
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"

def mark(name, ok, evidence=""):
    REPORT["functional"][name]={"result":"PASS" if ok else "FAIL","evidence":str(evidence)[:250]}
    if not ok:
        raise AssertionError(f"{name}: {evidence}")

def check_layout(page, name):
    readings=page.evaluate("""() => {
      const elems=['.app-head','.summary-row','.feelings-panel','.wellbeing-panel','.focus-panel','.reflection-panel','#submit'];
      const pos={};for(const selector of elems){let x=document.querySelector(selector);let r=x.getBoundingClientRect();pos[selector]={top:Math.round(r.top),bottom:Math.round(r.bottom),height:Math.round(r.height)}}
      const nested=[...document.querySelectorAll('.panel')].map(x=>({name:x.className,scrollHeight:x.scrollHeight,clientHeight:x.clientHeight}));
      const targeted=['.featured-feelings .chip','.focus-chips .chip','.meters input','.sleep input','.sleep select'];
      const clipped={};
      for(const selector of targeted){clipped[selector]=[...document.querySelectorAll(selector)].filter(el=>{const r=el.getBoundingClientRect(),p=el.closest('.panel').getBoundingClientRect();return r.top<p.top-1||r.bottom>p.bottom+1||r.left<p.left-1||r.right>p.right+1}).length}
      return {viewport:{width:innerWidth,height:innerHeight},scroll:{x:document.documentElement.scrollWidth,y:document.documentElement.scrollHeight},pos,nested,clipped};
    }""")
    REPORT["screenshots"][name]=readings
    page.screenshot(path=str(PREVIEWS / f"{name}.png"),full_page=False)
    width=readings["viewport"]["width"];height=readings["viewport"]["height"]
    if width<=430:
        mark(f"{name}: no vertical page scrolling",readings["scroll"]["y"]<=height+1,readings["scroll"])
        mark(f"{name}: no horizontal page scrolling",readings["scroll"]["x"]<=width+1,readings["scroll"])
        for panel in [".feelings-panel",".wellbeing-panel",".focus-panel",".reflection-panel","#submit"]:
            r=readings["pos"][panel]
            mark(f"{name}: {panel} within viewport",r["top"]>=-1 and r["bottom"]<=height+1,r)
        for selector,n in readings["clipped"].items():
            mark(f"{name}: {selector} not clipped",n==0,n)
    return readings

def main_test():
    server=uvicorn.Server(uvicorn.Config(main.app,host="127.0.0.1",port=PORT,log_level="warning",access_log=False))
    thread=threading.Thread(target=server.run,daemon=True);thread.start()
    for _ in range(200):
        if server.started:break
        time.sleep(.15)
    mark("isolated FastAPI startup",bool(server.started),"ANERA local uvicorn test server")
    mark("isolated database path",str(storage.DB_PATH)==str(DB_FILE),storage.DB_PATH)
    user=storage.register("repair3-test@example.test","test-only-password-2026")
    with storage.connect() as conn:conn.execute("UPDATE users SET role='admin' WHERE id=?",(user,))
    token=storage.login("repair3-test@example.test","test-only-password-2026")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,args=["--no-sandbox"])
        contexts=[]
        def ctx(width,height):
            context=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,reduced_motion="reduce")
            context.add_cookies([{"name":"aneira_session","value":token,"domain":"127.0.0.1","path":"/","httpOnly":True}])
            contexts.append(context)
            return context
        small=ctx(390,844);p=small.new_page()
        page_result=p.goto(BASE+"/dashboard/daily-check-in",wait_until="networkidle",timeout=45000)
        mark("member HTML route returns 200",page_result.status==200,page_result.status)
        mark("Daily Check-In title",p.title()=="Daily Check-In | ANEIRA",p.title())
        state=p.request.get(BASE+"/api/private-dashboard/universal-checkin?timezone_offset=0")
        mark("member GET check-in API",state.status==200,state.status)
        mark("33 feeling choices",p.locator("button[data-feeling]").count()==33,p.locator("button[data-feeling]").count())
        mark("15 focus choices",p.locator("button[data-focus]").count()==15,p.locator("button[data-focus]").count())
        mark("four tracked ratings",all(p.locator("#"+x).count()==1 for x in ("energy","stress","clarity","physical")))
        mark("original JS is not modified",hashlib.sha256((pathlib.Path(main.app.routes[0].__class__.__module__.split(".")[0]) if False else pathlib.Path(__import__("dashboard").__file__).parent/"daily_checkin.js").read_bytes()).hexdigest()=="332f513915d36ef03075aaa35410614936a4244f7823719a241a3c355ca56525")
        check_layout(p,"mobile_390x844")
        p.locator(".feelings-open").click()
        mark("extra feeling dialog opens",p.locator("#feelings-dialog").evaluate("(e)=>e.open"))
        p.locator("#feelings-dialog .choice-done").click()
        mark("feeling dialog closes",not p.locator("#feelings-dialog").evaluate("(e)=>e.open"))
        p.locator(".focus-open").click()
        mark("extra focus dialog opens",p.locator("#focus-dialog").evaluate("(e)=>e.open"))
        p.locator("#focus-dialog .choice-done").click()
        p.locator("#submit").click()
        mark("client feeling validation",p.locator("#status").inner_text()=="Select a feeling or write your own.",p.locator("#status").inner_text())
        p.locator('[data-feeling="Calm"]').click()
        p.locator("#submit").click()
        mark("client focus validation",p.locator("#status").inner_text()=="Choose or write your focus for today.",p.locator("#status").inner_text())
        p.locator('[data-focus="Work"]').click()
        p.locator("#reflection").fill("Looking forward to finishing an important task.")
        p.locator("#other-feeling").fill("Steady and determined.")
        p.locator("#custom-focus").fill("Complete one milestone.")
        for rating,value in (("energy","8"),("stress","3"),("clarity","9"),("physical","7")):
            p.locator("#"+rating).evaluate("(el,value)=>{el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}))}",value)
            mark(f"{rating} output updates",p.locator("#"+rating+"-out").inner_text()==value+"/10")
        p.locator("#sleep-hours").fill("8.5")
        p.locator("#sleep-quality").select_option("Excellent")
        p.locator("#submit").click()
        p.locator("#result").wait_for(state="visible",timeout=35000)
        mark("saved success feedback",p.locator("#status").inner_text()=="Your check-in is saved.")
        mark("affirmation modal populated",bool(p.locator("#affirmation").inner_text().strip()))
        p.screenshot(path=str(PREVIEWS/"saved_affirmation_mobile.png"),full_page=False)
        p.locator("#close-result").click()
        day=p.request.get(BASE+"/api/private-dashboard/universal-checkin?timezone_offset=0").json()
        mark("saved check-in reload",day["current"]["energy"]==8,day["current"]["energy"])
        mark("same member streak updated",day["streak"]>=1,day["streak"])
        mark("feelings persisted",day["current"]["feelings"]==["Calm"],day["current"]["feelings"])
        mark("focus persisted",day["current"]["focus"]==["Work"],day["current"]["focus"])
        mark("sleep persisted",day["current"]["sleep_hours"]==8.5 and day["current"]["sleep_quality"]=="Excellent")
        rows=storage.list_records(user,"dashboard_checkin")
        mark("one encrypted check-in",len(rows)==1,len(rows))
        saved_day=rows[0]["data"]["local_date"]
        mark("canonical daily affirmation persisted",bool(storage.load(user,affirmations.KIND,saved_day)),saved_day)
        patterns=p.request.get(BASE+"/api/private-dashboard/universal-checkin-patterns")
        mark("patterns API responds",patterns.status==200,patterns.status)
        pdata=patterns.json()
        mark("patterns receive check-in",len(pdata["days"])>=1 and pdata["days"][0]["energy"]==8,pdata["days"][:1])
        p.reload(wait_until="networkidle")
        mark("same-day answers prefill",p.locator("#sleep-hours").input_value()=="8.5")
        p.locator('[data-feeling="Hopeful"]').click()
        p.locator("#submit").click()
        p.locator("#result").wait_for(state="visible",timeout=35000)
        updated=storage.list_records(user,"dashboard_checkin")
        mark("same-day edit updates existing record",len(updated)==1,len(updated))
        mark("same-day edit adds selection",set(updated[0]["data"]["feelings"])=={"Calm","Hopeful"})
        for width,height in ((375,667),(430,932),(1440,900)):
            context=ctx(width,height);page=context.new_page()
            response=page.goto(BASE+"/dashboard/daily-check-in",wait_until="networkidle",timeout=45000)
            mark(f"member route {width}x{height}",response.status==200,response.status)
            check_layout(page,f"mobile_{width}x{height}" if width<700 else f"desktop_{width}x{height}")
        browser.close()
    server.should_exit=True;thread.join(timeout=20)

if __name__=="__main__":
    try:
        main_test()
    except Exception as err:
        REPORT["error"]=repr(err)
        raise
    finally:
        (ART/"verification.json").write_text(json.dumps(REPORT,indent=2),encoding="utf-8")
        TEST_DIR.cleanup()
