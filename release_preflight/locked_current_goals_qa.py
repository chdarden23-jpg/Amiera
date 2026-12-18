"""Real authenticated browser/DB acceptance of the source-locked My Current Goals page.
Only disposable PostgreSQL accounts. Model transport is mocked; real application
planning, strategy, approval, goal mutation and daily execution code is exercised.
"""
import hashlib
import io
import json
import os
import sys
import tempfile
import threading
import time
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import httpx
import uvicorn
from PIL import Image, ImageChops, ImageStat
from cryptography.fernet import Fernet
from playwright.sync_api import sync_playwright, expect
from release_preflight.real_app_qa import prepare_verified_database
from release_preflight.achievement_center_qa import mocked_gemini

ASSET_SHA="bcd9fbfb4a9a751357aea7d3ad8d31bb5ad186de0b0fab2310ce3f1edadb7a49"
GOALS="/achievement-center/goals?status=active"
API="/api/achievement"
OUT=Path("locked-goals-screenshots")

def ok(response):
    assert response.status_code==200,response.text
    return response.json()

def run():
    dsn=os.environ["ANEIRA_CI_POSTGRES_DSN"]
    assert dsn.startswith("postgresql://test_user:") and "@localhost:5432/aneira_test" in dsn
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(ANEIRA_POSTGRES_DSN=dsn,ANEIRA_DB_BACKEND="postgres",ANEIRA_DATABASE=str(Path(temp)/"isolated.sqlite"),
                          ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1")
        os.environ.pop("ANEIRA_DEMO_MODE",None)
        prepare_verified_database(dsn,temp)
        import main
        import interactive_journal_engine
        mod=sys.modules["aneira_app_membership"]
        server=uvicorn.Server(uvicorn.Config(main.app,host="127.0.0.1",port=8765,log_level="warning"))
        thread=threading.Thread(target=server.run,daemon=True);thread.start()
        url="http://127.0.0.1:8765"
        day=date.today().isoformat()
        try:
            for _ in range(120):
                try:
                    if httpx.get(url+"/health",timeout=1).status_code==200:break
                except httpx.HTTPError:pass
                if not thread.is_alive():raise RuntimeError("ANEIRA startup failed")
                time.sleep(.25)
            else:raise RuntimeError("ANEIRA health unavailable")
            users=[]
            for i in range(2):
                email=f"locked-goals-ci-{i}@example.invalid";password="Synthetic-achievement-4217"
                mod.storage.register(email,password)
                token=mod.storage.login(email,password);uid=int(mod.storage.identify(token))
                with mod.storage.connect() as db:
                    db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
                assert mod.membership.access(uid)["active"] is True
                users.append((uid,token))
            engine=os.environ.get("ANEIRA_CI_BROWSER","chromium")
            OUT.mkdir(exist_ok=True)
            with patch.object(interactive_journal_engine,"_generate_journal_payload",mocked_gemini), \
                 httpx.Client(base_url=url,cookies={"aneira_session":users[0][1]},headers={"Origin":url},timeout=25) as c, \
                 sync_playwright() as p:
                source=c.get("/achievement-center/assets/my-current-goals-master.webp")
                assert source.status_code==200
                assert hashlib.sha256(source.content).hexdigest()==ASSET_SHA
                master=Image.open(io.BytesIO(source.content)).convert("RGB")
                assert master.size==(1024,1536)
                for suffix in ("fields","track","fill","tabs","pill","collapsed","no-link","empty-surface","edge"):
                    asset=c.get("/achievement-center/assets/my-current-goals-"+suffix+".png")
                    assert asset.status_code==200 and asset.headers["content-type"].startswith("image/")
                    Image.open(io.BytesIO(asset.content)).verify()
                response=c.get(GOALS)
                assert response.status_code==200 and 'class="ac-locked-goals-page"' in response.text
                assert 'name="theme-color" content="#3D071B"' in response.text
                assert 'goals-override.js' not in response.text and 'locked-goals.js' in response.text
                assert httpx.get(url+GOALS,follow_redirects=False).status_code in (302,303,307,401,403)
                browser=getattr(p,engine).launch(headless=True)
                context=browser.new_context(viewport={"width":390,"height":720},is_mobile=True,has_touch=True,device_scale_factor=1)
                context.add_cookies([{"name":"aneira_session","value":users[0][1],"url":url}])
                page=context.new_page();errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                def visit(path):
                    page.goto(url+path,wait_until="networkidle")
                def home(goal=None,tab=None):
                    path=GOALS+("&goal="+goal if goal else "")+("&tab="+tab if tab else "")
                    visit(path)
                    expect(page.locator(".lg-stage")).to_be_visible()
                    expect(page.locator(".lg-art")).to_be_visible()
                def click_link(label,tail):
                    page.get_by_role("link",name=label,exact=True).click()
                    page.wait_for_url("**"+tail)
                    expect(page.locator("#destination")).to_be_visible()
                def report(gid):
                    return ok(c.get(API+"/goals/"+gid,params={"local_date":day}))
                visit("/achievement-center")
                page.locator('[data-ac-card="current"]').click()
                page.wait_for_url("**"+GOALS)
                expect(page.locator(".lg-empty")).to_contain_text("No goals")
                click_link("Create New Goal","/achievement-center/create-goal")
                page.locator("#destination").get_by_role("textbox",name="What would you like to achieve?",exact=True).fill("Build emergency savings")
                page.get_by_role("button",name="Develop my strategy").click()
                page.get_by_label("What specific result would demonstrate Build emergency savings?").fill("Verified result")
                page.get_by_role("button",name="Continue developing my plan").click()
                expect(page.get_by_label("Create Daily evidence practice for Build emergency savings in Daily Check-Off")).to_be_checked()
                page.get_by_role("button",name="Approve my achievement plan").click()
                page.wait_for_url("**/achievement-center/goals/*")
                gid=page.url.rsplit("/",1)[-1]
                r=report(gid);mid=r["milestones"][0]["id"];aid=r["milestones"][0]["actions"][0]["id"];metric=r["metrics"][0]["id"];rid=r["linked_routines"][0]["id"]
                assert r["title"]=="Build emergency savings"
                d=ok(c.post(API+"/goals/draft",json={"goal":"Morning routine","local_date":day}))
                ok(c.post(API+"/goals/draft/"+d["draft_id"]+"/respond",json={"version":1,"answers":{"target":"Verified result"}}))
                other=ok(c.post(API+"/goals/draft/"+d["draft_id"]+"/approve",json={"version":2,"existing_routine_ids":[],"new_routine_indices":[]}))["goal_id"]
                om=report(other)["milestones"][0]["id"]
                ok(c.patch(API+"/milestones/"+om,json={"due_date":(date.today()-timedelta(days=1)).isoformat()}))
                home(gid)
                page.screenshot(path=str(OUT/f"{engine}-initial-390.png"))
                expect(page.locator(".lg-title")).to_have_text("Build emergency savings")
                expect(page.locator(".lg-stage")).to_contain_text("0 of 1 milestones complete")
                page.get_by_role("button",name="View Goal: Morning routine").click()
                expect(page.locator(".lg-title")).to_have_text("Morning routine")
                page.get_by_role("button",name="Needs Follow-Up",exact=True).click()
                expect(page.locator(".lg-title")).to_have_text("Morning routine")
                page.get_by_role("button",name="Completed",exact=True).click()
                expect(page.locator(".lg-empty")).to_be_visible()
                page.get_by_role("button",name="Active",exact=True).click()
                expect(page.locator(".lg-title")).to_be_visible()
                home(gid)
                click_link("View / Update Milestones","/achievement-center/goals/"+gid+"?view=milestones")
                expect(page.locator("#goal-milestones")).to_be_visible()
                expect(page.get_by_role("link",name="Open milestone",exact=True)).to_have_attribute("href","/achievement-center/goals/"+gid+"/milestones/"+mid)
                home(gid)
                click_link("View / Reassess Strategy","/achievement-center/strategy/"+gid)
                with patch("aneira_aai.achievement_strategy.gemini_provider",lambda *_:json.dumps({"answer":"Use the existing budget routine."})):
                    page.get_by_label("What would you like to work through?").fill("What should I do?")
                    page.get_by_role("button",name="Ask ANEIRA").click()
                    expect(page.locator("#page-content")).to_contain_text("Use the existing budget routine.")
                with patch("aneira_aai.achievement_strategy.gemini_provider",lambda *_:json.dumps({"explanation":"Change priority.","changes":{"priority":4}})):
                    page.get_by_label("What has changed or become difficult?").fill("Reassess priorities")
                    page.get_by_role("button",name="Develop a revised strategy").click()
                    page.get_by_role("button",name="Approve changes",exact=True).click()
                    expect(page.locator("#page-status")).to_be_empty()
                    for _ in range(40):
                        if report(gid)["goal"].get("priority")==4:break
                        time.sleep(.1)
                    else:raise AssertionError("Approved strategy did not persist")
                home(gid)
                click_link("View Overview","/achievement-center/goals/"+gid+"?view=overview")
                expect(page.locator("#page-content")).to_contain_text("Original goal and intake")
                expect(page.locator("#page-content")).to_contain_text("Build emergency savings")
                expect(page.locator("#page-content")).to_contain_text("Verified result")
                home(gid)
                click_link("View / Manage Routines","/achievement-center/goals/"+gid+"?view=routines")
                expect(page.locator("#goal-routines")).to_contain_text("Daily evidence practice")
                page.locator("#goal-routines").get_by_role("button",name="Unlink",exact=True).click()
                expect(page.locator("#goal-routines").get_by_label("Routine",exact=True)).to_be_visible()
                page.locator("#goal-routines").get_by_label("Routine",exact=True).select_option(rid)
                page.get_by_role("button",name="Link existing routine").click()
                expect(page.locator("#goal-routines").get_by_role("button",name="Unlink",exact=True)).to_be_visible()
                assert report(gid)["linked_routines"][0]["id"]==rid
                home(gid)
                click_link("Add / View Notes","/achievement-center/goals/"+gid+"?view=notes")
                page.get_by_label("New note").fill("Synthetic saved note")
                page.get_by_role("button",name="Save note").click()
                expect(page.locator("#page-content")).to_contain_text("Synthetic saved note")
                assert report(gid)["goal"]["member_notes"][0]["text"]=="Synthetic saved note"
                home(gid)
                click_link("Edit Goal","/achievement-center/goals/"+gid+"?view=edit")
                expect(page.locator("#goal-edit")).to_have_attribute("open","")
                page.get_by_label("Goal title",exact=True).fill("Build emergency fund")
                page.get_by_role("button",name="Save changes",exact=True).click()
                expect(page.locator("#page-title")).to_have_text("Build emergency fund")
                assert report(gid)["title"]=="Build emergency fund"
                home(gid)
                click_link("Daily Check-Off Steps","/achievement-center/goals/"+gid+"?view=daily")
                page.get_by_role("button",name="Complete action",exact=True).click()
                expect(page.locator("#page-content")).to_contain_text("Completed")
                assert report(gid)["milestones"][0]["actions"][0]["done"]
                visit("/achievement-center/goals/"+gid+"/milestones/"+mid)
                page.get_by_label("Completion evidence").fill("Verified synthetic milestone")
                page.get_by_role("button",name="Complete milestone",exact=True).click()
                expect(page.locator("#page-content")).to_contain_text("Completed")
                ok(c.post(API+"/measurements",json={"goal_id":gid,"metric_id":metric,"value":"1","local_date":day,"request_id":"locked-ci-measurement","note":"Verified result"}))
                home(gid)
                expect(page.locator(".lg-percent")).to_have_text("100%")
                expect(page.locator(".lg-stage")).to_contain_text("1 of 1 milestones complete")
                for w,h in ((375,667),(390,720),(430,932),(820,1180),(1440,900)):
                    screen=browser.new_context(viewport={"width":w,"height":h},is_mobile=w<500,has_touch=w<500,device_scale_factor=1)
                    screen.add_cookies([{"name":"aneira_session","value":users[0][1],"url":url}])
                    pg=screen.new_page();pg.on("pageerror",lambda e:errors.append(str(e)))
                    pg.goto(url+GOALS+"&goal="+gid,wait_until="networkidle")
                    expect(pg.locator(".lg-title")).to_have_text("Build emergency fund")
                    pg.evaluate("document.documentElement.style.setProperty('--lg-safe-top','24px')")
                    pg.evaluate("document.fonts.ready")
                    assert pg.evaluate("getComputedStyle(document.documentElement).backgroundColor")=="rgb(61, 7, 27)"
                    assert pg.evaluate("getComputedStyle(document.body).paddingTop")=="24px"
                    assert pg.evaluate("document.querySelector('meta[name=theme-color]').content")=="#3D071B"
                    box=pg.locator(".lg-stage").bounding_box()
                    assert box["y"]>=24 and box["y"]+box["height"]<=h+1,(w,h,box)
                    assert abs(box["height"]/box["width"]-1.5)<.01
                    assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    assert pg.locator(".lg-art").evaluate("(e)=>e.complete && e.naturalWidth===1024 && e.naturalHeight===1536")
                    for label in ("Create New Goal","View / Update Milestones","View / Reassess Strategy","View Overview","View / Manage Routines","Add / View Notes","Daily Check-Off Steps","Edit Goal","Complete Goal","Achievement Center","Home"):
                        control=pg.get_by_role("link",name=label,exact=True)
                        expect(control).to_be_visible()
                        rect=control.bounding_box()
                        assert rect["x"]>=-1 and rect["x"]+rect["width"]<=w+1 and rect["y"]+rect["height"]<=h+1,(label,rect,w,h)
                    assert pg.get_by_role("link",name="View / Update Milestones",exact=True).evaluate("(e)=>getComputedStyle(e).textOverflow")=="clip"
                    shot=Image.open(io.BytesIO(pg.locator(".lg-stage").screenshot())).convert("RGB")
                    expected=master.resize(shot.size,Image.Resampling.LANCZOS)
                    for name,coords in (("branded header",(20,5,1004,123)),("background",(20,137,200,265)),("milestone button label",(100,901,475,947)),("gold card rim",(28,570,48,800))):
                        x0,y0,x1,y1=coords
                        region=(round(x0*shot.width/1024),round(y0*shot.height/1536),round(x1*shot.width/1024),round(y1*shot.height/1536))
                        mean=sum(ImageStat.Stat(ImageChops.difference(shot.crop(region),expected.crop(region))).mean)/3
                        assert mean<18,(engine,w,name,mean)
                    pg.screenshot(path=str(OUT/f"{engine}-{w}x{h}-goals.png"))
                    screen.close()
                    print(f"PASS {engine} {w}x{h}: original header/background/gold/button pixels, safe area, one-screen geometry",flush=True)
                home(gid)
                click_link("Complete Goal","/achievement-center/goals/"+gid+"?view=complete")
                page.get_by_label("Evidence of the achieved outcome").fill("Verified synthetic achievement")
                page.get_by_role("button",name="Confirm achievement").click()
                page.wait_for_url("**/achievement-center/achievements")
                assert report(gid)["status"]=="completed"
                home(tab="completed")
                expect(page.locator(".lg-title")).to_have_text("Build emergency fund")
                expect(page.get_by_role("button",name="Edit Goal — goal already completed")).to_be_disabled()
                home(other)
                page.once("dialog",lambda dialog:dialog.accept())
                page.get_by_role("button",name="Delete Goal",exact=True).click()
                expect(page.locator(".lg-empty")).to_be_visible()
                assert c.get(API+"/goals/"+other).status_code==404
                assert any(r["key"]==rid for r in ok(c.get(API+"/routines"))["routines"])
                with httpx.Client(base_url=url,cookies={"aneira_session":users[1][1]},headers={"Origin":url}) as isolated:
                    assert isolated.get(API+"/goals/"+gid).status_code==404
                    assert ok(isolated.get(API+"/goals"))["goals"]==[]
                assert not errors,errors
                context.close();browser.close()
                print("PASS all goal controls: real authenticated routes, planning, strategy, notes, routines, editing, daily execution, completion, deletion, member isolation",flush=True)
        finally:
            server.should_exit=True;thread.join(timeout=10)

if __name__=="__main__":run()
