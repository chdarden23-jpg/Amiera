import json
from copy import deepcopy
from datetime import date, timedelta
from unittest.mock import patch
from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.testclient import TestClient
from test_structured_drafts import MemoryStorage
from test_structured_planning import plan
from aneira_aai.structured_drafts import install_structured_drafts
from aneira_aai.achievement_center import install_center

def test_refinement_daily_preview_research_and_export(tmp_path):
    storage=MemoryStorage(str(tmp_path/"data.db"))
    router=APIRouter()
    def member(req):
        uid=req.headers.get("x-member")
        if not uid:raise HTTPException(401)
        return uid
    install_structured_drafts(router,storage,member,lambda r:None)
    install_center(router,storage,member,lambda r:None,lambda uid,gid:storage.load(uid,"dashboard_goal",gid),None,None)
    app=FastAPI();app.include_router(router)
    client=TestClient(app)
    one={"x-member":"one"};two={"x-member":"two"}
    api="/api/achievement"
    def post(path,body,headers=one):
        return client.post(api+path,json=body,headers=headers)
    def get(path,headers=one):
        return client.get(api+path,headers=headers)
    def ok(response):
        assert response.status_code==200,response.text
        return response.json()
    original=plan();original["target_date"]=(date.today()+timedelta(days=90)).isoformat()
    original["existing_routine_ids"]=[]
    original["new_routines"]=[{"name":"Practice","steps":["Review progress"]}]
    original["tips"]=["Practice consistently."]
    with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:json.dumps(original)):
        draft=ok(post("/goals/draft",{"goal":"Save for a car","local_date":date.today().isoformat()}))
    path="/goals/draft/"+draft["draft_id"]
    candidate=deepcopy(original);candidate["strategy"]="Revised strategy."
    candidate["milestones"][0]["actions"].append({"id":"a2","title":"Compare options","depends_on":[]})
    candidate["resources"]=["New resource"]
    with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:json.dumps(candidate)):
        proposal=ok(post(path+"/refinement",{"version":1,"revision":"Add an action"}))
    assert ok(get(path))["response"]==draft["response"]
    assert post(path+"/apply-refinement",{"id":proposal["id"],"version":1,"selected":["schedule"]},two).status_code==404
    revised=ok(post(path+"/apply-refinement",{"id":proposal["id"],"version":1,"selected":["schedule"]}))
    assert revised["version"]==2
    assert revised["response"]["strategy"]==draft["response"]["strategy"]
    assert revised["response"]["resources"]==draft["response"]["resources"]
    assert len(revised["response"]["milestones"][0]["actions"])==2
    assert post(path+"/apply-refinement",{"id":proposal["id"],"version":1,"selected":["schedule"]}).status_code==409
    edits=[{"id":"m1","actions":[{"id":"a1","title":"Record actual savings","estimated_minutes":10},{"id":"a2","title":"Compare options","estimated_minutes":15},{"title":"Review progress","estimated_minutes":5}]}]
    revised=ok(post(path+"/daily-preview",{"version":2,"milestones":edits,"new_routines":[{"name":"Practice","steps":["Review progress","Record results"]}]}))
    assert revised["version"]==3
    assert len(revised["response"]["milestones"][0]["actions"])==3
    assert revised["response"]["new_routines"][0]["steps"]==["Review progress","Record results"]
    assert not storage.list_records("one","dashboard_goal")
    report={"sources":[{"title":"Example public source","url":"https://example.org/","text":"Test source","kind":"Discovery lead"}],"limitations":["Test fixture"],"grounded_discovery_leads":[]}
    def research_fixture(topics, *, question):
        assert topics==["public savings guidance"]
        assert question=="Find savings information"
        return report
    with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:'{"topics":["public savings guidance"]}'),patch("aneira_aai.structured_drafts.automatic_research",research_fixture):
        revised=ok(post(path+"/research-library",{"version":3,"revision":"Find savings information"}))
    assert revised["version"]==4
    assert revised["research_library"][0]["report"]==report
    goal=ok(post(path+"/approve",{"version":4,"existing_routine_ids":[],"new_routine_indices":[0]}))
    gid=goal["goal_id"]
    stored=storage.load("one","dashboard_goal",gid)
    assert len(stored["steps"][0]["actions"])==3
    assert stored["achievement_plan"]["tips"]==original["tips"]
    assert len(storage.list_records("one","dashboard_daily_routine")[0]["data"]["steps"])==2
    assert get("/goals/"+gid+"/research-library",two).status_code==404
    records=ok(get("/goals/"+gid+"/research-library"))["records"]
    assert records[0]["report"]==report
    for kind in ("overview","research"):
        pdf=get("/goals/"+gid+"/document?kind="+kind)
        assert pdf.status_code==200,pdf.text
        assert pdf.content.startswith(b"%PDF-")
        assert pdf.headers["cache-control"]=="no-store"
        assert get("/goals/"+gid+"/document?kind="+kind,two).status_code==404
