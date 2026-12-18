"""Browser-rendered geometry regression using exact repo frontend and synthetic
API fixtures, not production accounts or live Gemini. Chromium and WebKit."""
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
UI=ROOT/"achievement_center_ui"
BASE="/achievement-center"
API="/api/achievement"
ORIGIN="http://localhost"
GOAL={"goal_id":"g1","title":"Launch my app","status":"active","goal":{"description":"Publish a working web app","achievement_plan":{"strategy":"Finish launch and test subscriptions"},"target_date":None},"milestones_completed":0,"milestones_total":2,"execution_percent":0,"eligible_actions":[{"title":"Test signup"}],"metrics":[],"milestones":[],"linked_routines":[],"recommendations":[]}
QUESTIONS={"status":"questions","questions":[{"id":"q1","text":"What kind of app are you launching?"},{"id":"q2","text":"What remains to be completed?"}]}
PLAN={"status":"proposal","goal_title":"Launch my app","success_criteria":"Publish a working web app and verify subscriptions","target_date":None,"strategy":"Finish the application, validate the sign-up flow and publish the launch.","milestones":[{"id":"m1","title":"Complete launch checks","due_date":None,"completion_criteria":"Verify all launch pathways","actions":[{"id":"a1","title":"Test signup and payment","estimated_minutes":30,"variants":[]}]}],"measurements":[{"name":"Launch verified","kind":"binary","baseline":0,"target":1,"unit":"status"}],"constraints":[],"resources":[],"barriers":[],"contingencies":[],"existing_routine_ids":[],"new_routines":[]}

def route_request(route):
    p=urlsplit(route.request.url).path
    if p.startswith(BASE+"/assets/"):
        f=UI/p.rsplit("/",1)[-1]
        if f.is_file():return route.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
    if p.startswith("/static/"):
        f=ROOT/p.lstrip("/")
        if f.is_file():return route.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
    if p==BASE or p.startswith(BASE+"/"):
        return route.fulfill(status=200,body=(UI/"index.html").read_text(),content_type="text/html")
    if p==API+"/workspace":data={"current_goal":{"title":GOAL["title"]}}
    elif p==API+"/goals":data={"goals":[GOAL]}
    elif p==API+"/goals/draft":data={"draft_id":"draft","version":1,"response":QUESTIONS}
    elif p==API+"/goals/draft/draft/respond":data={"draft_id":"draft","version":2,"response":PLAN}
    elif p==API+"/goals/draft/draft":data={"draft_id":"draft","version":1,"response":QUESTIONS}
    elif p==API+"/routines":data={"routines":[]}
    elif p==API+"/routines/presets":data={"presets":[]}
    elif p==API+"/strategy":data={"goals":[],"capacity_allocation":{"actions":[],"allocated_minutes":0}}
    elif p==API+"/progress":data={"goals":[]}
    elif p==API+"/history":data={"achievements":[]}
    elif p==API+"/reviews":data={"reviews":[]}
    else:return route.fulfill(status=404,body='{"detail":"Unmocked request"}',content_type="application/json")
    return route.fulfill(status=200,body=json.dumps(data),content_type="application/json")

def fit(page, label, width,height):
    page.evaluate("document.fonts.ready")
    result=page.evaluate("""()=>{
        const r=document.querySelector('.achievement-shell').getBoundingClientRect();
        const h=document.querySelector('.ac-engine-header').getBoundingClientRect();
        return {w:r.width,h:r.height,x:r.x,y:r.y,iw:innerWidth,ih:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,header:h.height}
    }""")
    assert abs(result["w"]-width)<=2 and abs(result["x"])<=2,(label,result)
    assert abs(result["h"]-height)<=2 and abs(result["y"])<=2,(label,result)
    assert result["sw"]<=width+2 and result["sh"]<=height+2,(label,result)
    assert result["header"]<=max(90,height*.1),(label,result)
    assert page.locator(".bottom-navigation").count()==0
    print("PASS",label,result,flush=True)

def visible(page, selector):
    loc=page.locator(selector)
    expect(loc).to_be_visible()
    r=loc.bounding_box()
    assert r and r["x"]>=-1 and r["y"]>=-1 and r["x"]+r["width"]<=page.viewport_size["width"]+1 and r["y"]+r["height"]<=page.viewport_size["height"]+1,(selector,r)
    return loc

def run():
    engine=os.getenv("ANEIRA_VIEWPORT_BROWSER","chromium")
    shots=Path("achievement-viewport-screenshots");shots.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=getattr(pw,engine).launch()
        for w,h in [(768,1024),(820,1180),(1024,768),(1180,820),(1024,600),(1366,1024),(1440,900)]:
            ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,has_touch=w<1400)
            ctx.route("**/*",route_request)
            page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            def goto(path):
                page.goto(ORIGIN+BASE+path)
                page.evaluate("document.fonts.ready")
            def shot(name):
                if w in (820,1024,1440):page.screenshot(path=str(shots/f"{engine}-{w}x{h}-{name}.png"))
            goto("")
            expect(page.locator("#home")).to_be_visible()
            fit(page,"home",w,h)
            visible(page,"#home-input");visible(page,".ac-submit")
            for i in range(6):visible(page,f".ac-card[data-ac-card='{['current','milestones','strategy','create-routine','routines','progress'][i]}']")
            shot("home")
            goto("/goals?status=active")
            expect(page.locator(".lg-live-actions")).to_be_visible()
            fit(page,"current goals",w,h)
            visible(page,".lg-wide-create");visible(page,".lg-live-tabs")
            for i in range(4):visible(page,f".lg-live-actions a:nth-child({i+1})")
            shot("goals")
            goto("/create-goal")
            expect(page.get_by_role("textbox",name="What would you like to achieve?",exact=True)).to_be_visible()
            fit(page,"intake",w,h)
            visible(page,"textarea.ac-question-input").fill("Launch my app")
            visible(page,"#page-content .primary").click()
            expect(page.get_by_label(QUESTIONS["questions"][0]["text"])).to_be_visible()
            fit(page,"question 1",w,h)
            visible(page,"textarea.ac-question-input").fill("A subscription web application")
            visible(page,"#page-content .primary").click()
            expect(page.get_by_label(QUESTIONS["questions"][1]["text"])).to_be_visible()
            fit(page,"question 2",w,h)
            visible(page,"textarea.ac-question-input").fill("Final checks")
            visible(page,"#page-content .secondary")
            shot("question")
            visible(page,"#page-content .primary").click()
            expect(page.locator("#page-title")).to_have_text("Your Achievement Plan")
            fit(page,"proposal",w,h)
            visible(page,"#ac-screen-next");shot("proposal")
            page.locator("#ac-screen-next").click()
            fit(page,"milestone proposal",w,h)
            for path,title in [("/goals","Goals & Milestones"),("/strategy","Strategy Center"),("/routines","My Routines"),("/routines/create","Create Routine"),("/progress","Progress & Achievements"),("/achievements","Achievement History"),("/reviews","Strategic Reviews")]:
                goto(path)
                expect(page.locator("#page-title")).not_to_be_empty()
                page.wait_for_function("!document.body.dataset.acBusy")
                fit(page,path,w,h)
            assert not errors,errors
            ctx.close()
        browser.close()
if __name__=="__main__":run()
