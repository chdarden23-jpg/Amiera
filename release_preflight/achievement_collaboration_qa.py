"""Exercise real frontend collaboration controls with isolated API fixtures."""
import json
from copy import deepcopy
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from release_preflight.achievement_viewport_qa import route_request, BASE, API, ORIGIN, PLAN, GOAL

def run():
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for width,height in [(390,844),(820,1180),(1440,900)]:
            ctx=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1)
            plan=deepcopy(PLAN);plan["new_routines"]=[{"name":"Daily practice","steps":["Warm up","Practice"]}]
            plan["tips"]=["Use consistent timing"]
            draft={"draft_id":"draft","version":1,"response":plan,"research_library":[]}
            applied=[]
            def fulfill(route,data):
                route.fulfill(status=200,body=json.dumps(data),content_type="application/json")
            def route_api(route):
                path=urlsplit(route.request.url).path
                if path==API+"/goals/draft":return fulfill(route,draft)
                if path==API+"/goals/draft/draft/refinement":
                    changed=deepcopy(draft["response"]["milestones"]);changed[0]["actions"].append({"id":"extra","title":"Review additional step","estimated_minutes":10,"variants":[]})
                    return fulfill(route,{"id":"revision","version":draft["version"],"changes":{"schedule":{"target_date":None,"milestones":changed},"strategy":{"strategy":"Unrequested revision","success_criteria":plan["success_criteria"]}}})
                if path==API+"/goals/draft/draft/apply-refinement":
                    body=route.request.post_data_json;applied.append(body);assert body["selected"]==["schedule"]
                    draft["version"]+=1;return fulfill(route,draft)
                if path==API+"/goals/draft/draft/daily-preview":
                    body=route.request.post_data_json;assert "Record results" in body["new_routines"][0]["steps"]
                    assert len(body["milestones"][0]["actions"])==2
                    draft["version"]+=1;draft["response"]["new_routines"]=body["new_routines"];return fulfill(route,draft)
                if path==API+"/goals/g1":
                    goal=deepcopy(GOAL);goal["milestones"]=plan["milestones"];return fulfill(route,goal)
                if path==API+"/goals/g1/overview":
                    return fulfill(route,{"original_goal":"Original objective","answers":["Question\nMember answer: Response"],"routines":[{"name":"Daily practice","steps":["Warm up","Practice"]}],"updates":[{"date":"2026-12-18","text":"Saved update"}]})
                return route_request(route)
            ctx.route("**/*",route_api)
            page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(ORIGIN+BASE+"/create-goal")
            page.get_by_role("textbox",name="What would you like to achieve?",exact=True).fill("Launch my app")
            page.get_by_role("button",name="Develop my strategy",exact=True).click()
            expect(page.locator("#page-title")).to_have_text("Your Achievement Plan")
            page.locator("#ac-screen-select").select_option(label="Let's Finalize Your Plan")
            for label in ["Add more milestones","Break my steps down further","Adjust my timeline","Adjust my daily commitment","Explore another strategy","Add or change supporting routines","Discuss my plan with ANEIRA","Research something for me","Review and customize my Daily Check-Off"]:
                expect(page.get_by_role("button",name=label,exact=True)).to_be_visible()
            expect(page.get_by_text("Warm up",exact=True)).to_be_visible()
            page.get_by_role("button",name="Add more milestones",exact=True).click()
            page.get_by_label("What would you like to change?").fill("Add another milestone")
            page.get_by_role("button",name="Review My Requested Changes").click()
            expect(page.get_by_text("Review proposed changes",exact=True)).to_be_visible()
            page.get_by_label("Goal and strategy",exact=True).uncheck()
            page.get_by_role("button",name="Apply selected changes").click()
            expect(page.get_by_role("button",name="Review and customize my Daily Check-Off")).to_be_visible()
            assert applied
            page.get_by_role("button",name="Review and customize my Daily Check-Off").click()
            page.get_by_role("button",name="Add action",exact=True).click()
            page.get_by_label("Action",exact=True).last.fill("Record results")
            page.get_by_label("Routine steps — one per line").fill("Warm up\nPractice\nRecord results")
            page.get_by_role("button",name="Save Daily Check-Off changes").click()
            expect(page.get_by_role("button",name="Review and customize my Daily Check-Off")).to_be_visible()
            expect(page.get_by_text("Record results",exact=True)).to_be_visible()
            page.goto(ORIGIN+BASE+"/goals/g1?view=overview")
            expect(page.get_by_role("heading",name="Updates and notes")).to_be_visible()
            expect(page.get_by_role("heading",name="Original goal and intake")).to_be_visible()
            expect(page.get_by_role("heading",name="Linked routines and daily check-off steps")).to_be_visible()
            expect(page.locator("#ac-screen-nav")).to_be_hidden()
            assert page.locator("#page-content [data-ac-off]").count()==0
            assert page.locator("#page-content").evaluate("e => e.scrollHeight > e.clientHeight")
            assert not errors,errors
            print("COLLABORATION PASS",width,height,flush=True)
            ctx.close()
        browser.close()
if __name__=="__main__":run()
