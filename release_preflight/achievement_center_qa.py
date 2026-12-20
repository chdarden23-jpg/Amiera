"""Real ANEIRA startup, authenticated PostgreSQL and browser smoke tests.

All accounts and goal data are synthetic. The Gemini transport is explicitly
mocked in this test; real live Gemini behavior requires a production smoke test.
"""
import hashlib
import json
import os
import sys
import tempfile
import threading
import time
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
from cryptography.fernet import Fernet
import httpx
import uvicorn
from playwright.sync_api import sync_playwright, expect
from release_preflight.real_app_qa import prepare_verified_database


def mocked_gemini(payload,**kwargs):
    source=json.loads(payload["contents"][0]["parts"][0]["text"])
    title=source.get("goal","Synthetic goal")
    if not source.get("answers"):
        result={"status":"questions","questions":[{"id":"target","text":"What specific result would demonstrate "+title+"?"}]}
    else:
        result={"status":"proposal","goal_title":title,"success_criteria":next(iter(source["answers"].values())),
            "target_date":(date.today()+timedelta(days=60)).isoformat(),
            "milestones":[{"id":"m1","title":"Verify "+title,"due_date":None,"depends_on":[],"weight":2,
                           "actions":[{"id":"a1","title":"Record actual evidence for "+title,"depends_on":[],"estimated_minutes":15,"variants":[]}]}],
            "measurements":[{"name":"Verified result","kind":"binary","baseline":0,"target":1,"unit":"confirmation"}],
            "existing_routine_ids":[],"new_routines":[{"name":"Daily evidence practice for "+title,"steps":["Review today’s priority","Record a daily result"]}],"constraints":[],"resources":[],"barriers":[],"contingencies":[],
            "strategy":"Measure a real result for "+title}
    return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":json.dumps(result)}]}}]}


def run():
    dsn=os.environ["ANEIRA_CI_POSTGRES_DSN"]
    if not dsn.startswith("postgresql://test_user:") or "@localhost:5432/aneira_test" not in dsn:
        raise RuntimeError("Only disposable CI database authorized")
    with tempfile.TemporaryDirectory() as d:
        os.environ.update(ANEIRA_POSTGRES_DSN=dsn,ANEIRA_DB_BACKEND="postgres",ANEIRA_DATABASE=str(Path(d)/"isolated.sqlite"),
                          ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1")
        os.environ.pop("ANEIRA_DEMO_MODE",None)
        prepare_verified_database(dsn,d)
        import main
        import interactive_journal_engine
        mod=sys.modules["aneira_app_membership"]
        server=uvicorn.Server(uvicorn.Config(main.app,host="127.0.0.1",port=8765,log_level="warning"))
        thread=threading.Thread(target=server.run,daemon=True);thread.start()
        url="http://127.0.0.1:8765"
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
                email=f"achievement-ci-{i}@example.invalid";password="Synthetic-achievement-4217"
                mod.storage.register(email,password)
                token=mod.storage.login(email,password);uid=int(mod.storage.identify(token))
                with mod.storage.connect() as db:
                    db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
                assert mod.membership.access(uid)["active"] is True
                users.append((uid,token))
            with patch.object(interactive_journal_engine,"_generate_journal_payload",mocked_gemini):
                with httpx.Client(base_url=url,cookies={"aneira_session":users[0][1]},headers={"Origin":url},timeout=20) as c:
                    art=c.get("/achievement-center/assets/approved-reference.webp")
                    assert art.status_code==200
                    assert hashlib.sha256(art.content).hexdigest()=="1bafa2c238807b4aac9f546750966e4063e80f530ff210e72449eb8370ff0653"
                    new_art=c.get("/achievement-center/assets/achievement-home-approved.webp")
                    assert new_art.status_code==200 and hashlib.sha256(new_art.content).hexdigest()=="99c3fef182b96e908b0f67581f3212e6a0157cbcc6029802c342d8f09e624f78"
                    for asset in ("intro","input","submit","workspace","row1","row2","row3"):
                        assert c.get("/achievement-center/assets/achievement-home-"+asset+".webp").status_code==200
                    assert c.get("/goals").status_code==307 and c.get("/goals").headers["location"]=="/achievement-center"
                    assert c.get("/dashboard/daily-check-in").status_code==200
                    assert c.get("/daily-routines").status_code in (200,307)
                    assert len(c.get("/api/achievement/routines/presets").json()["presets"])==20
                    for goal in ("Launch a subscription business","Save for a car","Learn Spanish","Renew a nursing license","Organize a kitchen","Improve sleep habits","Finish a novel"):
                        x=c.post("/api/achievement/goals/draft",json={"goal":goal,"local_date":date.today().isoformat()})
                        assert x.status_code==200,x.text
                        draft=x.json();assert goal in draft["response"]["questions"][0]["text"]
                        y=c.post("/api/achievement/goals/draft/"+draft["draft_id"]+"/respond",json={"version":1,"answers":{"target":"Verified synthetic outcome"}})
                        assert y.status_code==200,y.text
                        assert y.json()["response"]["goal_title"]==goal
                    print("PASS actual app routing, exact artwork hash, original tool routes, 20 presets and seven mocked contextual planning scenarios",flush=True)
                with sync_playwright() as p:
                    engine=os.environ.get("ANEIRA_CI_BROWSER","chromium")
                    browser=getattr(p,engine).launch(headless=True)
                    screenshots=Path("achievement-center-screenshots");screenshots.mkdir(exist_ok=True)
                    try:
                        for w,h in ((375,812),(390,844),(430,932),(820,1180),(1440,900)):
                            ctx=browser.new_context(viewport={"width":w,"height":h},is_mobile=w<500,has_touch=w<500,device_scale_factor=1)
                            ctx.add_cookies([{"name":"aneira_session","value":users[0][1],"url":url}])
                            page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                            page.goto(url+"/achievement-center",wait_until="networkidle")
                            expect(page.locator("#home")).to_be_visible()
                            expect(page.locator("#home.ac-v2")).to_be_visible()
                            assert page.locator(".ac-source-plane").evaluate("(e)=>e.complete && e.naturalWidth===1024 && e.naturalHeight===1536")
                            expect(page.locator(".ac-card")).to_have_count(6)
                            home_link=page.locator(".ac-home-nav a" if w<650 else ".ac-engine-brand .ac-home-hit")
                            expect(home_link).to_be_visible()
                            expect(home_link).to_have_attribute("href","/dashboard/")
                            assert page.locator("#home-input").is_editable()
                            assert page.locator(".ac-card").evaluate_all("""els=>els.every(e=>{
                                const r=e.getBoundingClientRect();return r.width>=44&&r.height>=44&&r.width/r.height>=1.4&&r.top>=0&&r.bottom<=innerHeight;
                            })"""),(w,h)
                            if w<500:
                                assert page.locator(".ac-card").evaluate_all("""els=>els.every(e=>{
                                    const r=e.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(e);
                                    return [...range.getClientRects()].every(b=>b.left>=r.left-1&&b.right<=r.right+1&&b.top>=r.top-1&&b.bottom<=r.bottom+1);
                                })""")
                            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),(w,h)
                            assert page.locator(".achievement-shell").evaluate("e=>e.scrollHeight<=e.clientHeight+1"),(w,h)
                            assert page.locator(".bottom-navigation").count()==0
                            expect(page.locator("#home h1")).to_have_text("What would you like to achieve?")
                            page.evaluate("document.fonts.ready")
                            page.screenshot(path=str(screenshots/f"{engine}-home-{w}.png"),full_page=True)
                            page.screenshot(path=str(screenshots/f"{engine}-viewport-{w}.png"))
                            if w==390:
                                routes={"current":"/achievement-center/goals?status=active","milestones":"/achievement-center/goals","strategy":"/achievement-center/strategy","create-routine":"/achievement-center/routines/create","routines":"/achievement-center/routines","progress":"/achievement-center/progress"}
                                for key,path in routes.items():
                                    page.goto(url+"/achievement-center",wait_until="networkidle")
                                    link=page.locator("[data-ac-card="+key+"]")
                                    assert link.get_attribute("href")==path
                                    link.click()
                                    page.wait_for_url(url+path)
                                    expect(page.locator("#destination")).to_be_visible()
                                    if key=="current":
                                        expect(page.locator("#page-title")).to_have_text("My Current Goals")
                                        status=page.get_by_role("group",name="Goal status")
                                        active=status.get_by_role("button",name="Active",exact=True)
                                        follow_up=status.get_by_role("button",name="Needs Follow-Up",exact=True)
                                        completed=status.get_by_role("button",name="Completed",exact=True)
                                        expect(active).to_have_attribute("aria-pressed","true")
                                        expect(follow_up).to_have_attribute("aria-pressed","false")
                                        expect(completed).to_have_attribute("aria-pressed","false")
                                        follow_up.click()
                                        expect(follow_up).to_have_attribute("aria-pressed","true")
                                        expect(active).to_have_attribute("aria-pressed","false")
                                        completed.click()
                                        expect(completed).to_have_attribute("aria-pressed","true")
                                        expect(follow_up).to_have_attribute("aria-pressed","false")
                                        active.click()
                                        expect(active).to_have_attribute("aria-pressed","true")
                                        expect(completed).to_have_attribute("aria-pressed","false")
                                page.goto(url+"/achievement-center",wait_until="networkidle")
                                page.locator(".ac-home-nav a").click()
                                page.wait_for_url("**/dashboard/")
                                page.goto(url+"/achievement-center",wait_until="networkidle")
                            if w==390:
                                page.locator("#home-input").fill("Build a synthetic achievement")
                                page.get_by_role("button",name="Create my goal",exact=True).click()
                                page.wait_for_url("**/achievement-center/create-goal")
                                expect(page.locator("#destination").get_by_role("textbox",name="What would you like to achieve?",exact=True)).to_have_value("Build a synthetic achievement")
                                page.get_by_role("button",name="Develop my strategy").click()
                                page.get_by_label("What specific result would demonstrate Build a synthetic achievement?").fill("Verified result")
                                page.get_by_role("button",name="Continue developing my plan").click()
                                expect(page.locator("#page-title")).to_have_text("Your Achievement Plan")
                                page.get_by_label("Choose a screen").select_option(label="Let's Finalize Your Plan")
                                expect(page.get_by_label("Create Daily evidence practice for Build a synthetic achievement in Daily Check-Off")).to_be_checked()
                                page.get_by_role("button",name="Approve my achievement plan").click()
                                page.wait_for_url("**/achievement-center/goals/*")
                                expect(page.locator("#page-title")).to_have_text("Build a synthetic achievement")
                                gid=page.url.rsplit("/",1)[1]
                                page.goto(url+"/daily-routines",wait_until="networkidle")
                                goal_action="Record actual evidence for Build a synthetic achievement"
                                expect(page.get_by_role("spinbutton",name="Available goal minutes")).to_have_value("")
                                expect(page.get_by_role("checkbox",name="Complete "+goal_action)).to_be_visible()
                                expect(page.locator("#routine-list")).to_contain_text("Daily evidence practice for Build a synthetic achievement")
                                page.get_by_label("Progress for "+goal_action).select_option("50")
                                with httpx.Client(base_url=url,cookies={"aneira_session":users[0][1]},headers={"Origin":url}) as member:
                                    for _ in range(40):
                                        report=member.get("/api/achievement/goals/"+gid).json()
                                        if report["milestones"][0]["actions"][0]["progress"]==50:break
                                        time.sleep(.1)
                                    else:raise AssertionError("Partial goal action did not flow back")
                                    routine=next(x for x in member.get("/api/private-dashboard/routines").json()["routines"] if x["name"]=="Daily evidence practice for Build a synthetic achievement")
                                page.locator("#routine-list .routine-item").filter(has_text=routine["name"]).locator("summary").click()
                                page.locator("#routine-list .routine-item").filter(has_text=routine["name"]).locator("input[type=checkbox]").first.check()
                                with httpx.Client(base_url=url,cookies={"aneira_session":users[0][1]},headers={"Origin":url}) as member:
                                    for _ in range(40):
                                        report=member.get("/api/achievement/goals/"+gid).json()
                                        if report["routine_execution_today"][0]["completed_today"]==1:break
                                        time.sleep(.1)
                                    else:raise AssertionError("Routine checkoff did not flow back")
                                    assert report["routine_execution_today"][0]["partial_today"] is True
                                    assert report["routine_steps_completed"]==1
                                    aid=report["milestones"][0]["actions"][0]["id"]
                                page.get_by_role("checkbox",name="Complete "+goal_action).check()
                                with httpx.Client(base_url=url,cookies={"aneira_session":users[0][1]},headers={"Origin":url}) as member:
                                    for _ in range(40):
                                        report=member.get("/api/achievement/goals/"+gid).json()
                                        if report["milestones"][0]["actions"][0]["done"] is True:break
                                        time.sleep(.1)
                                    else:raise AssertionError("Completed action did not flow back")
                                    mid=report["milestones"][0]["id"]
                                    assert report["execution_percent"]==100
                                expect(page.get_by_role("checkbox",name="Complete "+goal_action)).to_be_checked()
                                expect(page.get_by_role("checkbox",name="Complete "+goal_action)).to_be_disabled()
                                with httpx.Client(base_url=url,cookies={"aneira_session":users[1][1]},headers={"Origin":url}) as other:
                                    assert other.get("/api/achievement/daily-checkoff",params={"local_date":date.today().isoformat()}).json()["goals"]==[]
                                    assert other.post("/api/achievement/daily-checkoff/"+aid,json={"local_date":date.today().isoformat(),"progress":100,"request_id":"unowned-test"}).status_code==404
                                page.goto(url+"/achievement-center/goals/"+gid+"/milestones/"+mid,wait_until="networkidle")
                                print("PASS actual Daily Check-Off: approved goal and routine appear, partial action, routine checkoff and action completion flow back, account isolation",flush=True)
                                page.get_by_label("Choose a screen").select_option(label="Verify milestone completion — Complete milestone")
                                page.get_by_label("Completion evidence").fill("Verified synthetic milestone")
                                page.get_by_role("button",name="Complete milestone",exact=True).click()
                                expect(page.locator("#page-content")).to_contain_text("Completed")
                                page.goto(url+"/achievement-center/progress/"+gid,wait_until="networkidle")
                                page.get_by_label("Choose a screen").select_option(label="Verified result — Record measured result")
                                page.get_by_label("Actual observed value").fill("1")
                                page.get_by_role("button",name="Record measured result").click()
                                expect(page.locator("#page-content")).to_contain_text("Current: 1")
                                page.goto(url+"/achievement-center",wait_until="networkidle")
                                expect(page.locator("#current-goal")).to_have_text("Build a synthetic achievement")
                                page.screenshot(path=str(screenshots/f"{engine}-home-dynamic-390.png"),full_page=True)
                                for path in ("/goals","/strategy","/strategy/"+gid,"/routines","/routines/create","/progress","/progress/"+gid,"/achievements","/reviews"):
                                    page.goto(url+"/achievement-center"+path,wait_until="networkidle")
                                    expect(page.locator("#destination")).to_be_visible()
                                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),path
                                    assert page.locator(".bottom-navigation").count()==0
                                with httpx.Client(base_url=url,cookies={"aneira_session":users[1][1]}) as other:
                                    assert other.get("/api/achievement/goals/"+gid).status_code==404
                            assert not errors,errors
                            print(f"PASS actual {engine} {w}x{h} navigation, artwork load and responsive layout",flush=True)
                            ctx.close()
                    finally:browser.close()
        finally:
            server.should_exit=True;thread.join(timeout=10)


if __name__=="__main__":run()
