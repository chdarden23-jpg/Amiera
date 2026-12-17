"""Exercise the new API and persisted relationships against encrypted synthetic records."""
import json
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
import hashlib

from fastapi import APIRouter, FastAPI, Request, HTTPException
from fastapi.testclient import TestClient
from test_structured_drafts import MemoryStorage
from test_structured_planning import plan
from aneira_aai.structured_drafts import install_structured_drafts
from aneira_aai.achievement_center import install_center
from aneira_aai.achievement_mutations import delete_goal_atomic


def test_full_center_lifecycle(tmp_path):
    store=MemoryStorage(str(tmp_path/"test.db"))
    router=APIRouter()
    def member(req):
        uid=req.headers.get("x-member")
        if not uid:raise HTTPException(401)
        return uid
    def record(uid,gid):
        return store.load(uid,"dashboard_goal",gid)
    def delete(gid,req):
        return delete_goal_atomic(store,member(req),gid)
    install_structured_drafts(router,store,member,lambda r:None)
    install_center(router,store,member,lambda r:None,record,None,delete)
    app=FastAPI();app.include_router(router)
    c=TestClient(app); headers={"x-member":"one"}; other={"x-member":"two"}
    def get(path,h=headers):
        return c.get("/api/achievement"+path,headers=h)
    def post(path,body={},h=headers):
        return c.post("/api/achievement"+path,json=body,headers=h)
    def patchit(path,body):
        return c.patch("/api/achievement"+path,json=body,headers=headers)
    def ok(r):
        assert r.status_code==200,r.text
        return r.json()
    for path in ("","/create-goal","/goals","/goals/abc","/goals/abc/milestones/def","/strategy","/strategy/abc","/routines","/routines/create","/progress","/progress/abc","/achievements","/reviews"):
        assert c.get("/achievement-center"+path,headers=headers).status_code==200
        assert c.get("/achievement-center"+path).status_code==401
    img=c.get("/achievement-center/assets/approved-reference.webp",headers=headers)
    assert img.status_code==200
    assert hashlib.sha1(f"blob {len(img.content)}\\0".encode()+img.content).hexdigest()=="9c065ff742d2d2870183dedd88de4a3fc7a29452"
    assert len(ok(get("/routines/presets"))["presets"])==20
    store.save("one","dashboard_daily_routine","r1",{"scope":"mainstream","name":"Budget","steps":[{"id":"s1","text":"Review balance"}],"links":{"goal_ids":[]}})
    store.save("one","dashboard_checkin","today",{"scope":"mainstream","local_date":date.today().isoformat(),"energy":2})
    p=plan();p["target_date"]=(date.today()+timedelta(days=60)).isoformat()
    p["milestones"][0]["actions"][0]["estimated_minutes"]=30
    p["milestones"][0]["actions"][0]["variants"]=[{"title":"Review one expense","estimated_minutes":5}]
    p["milestones"][0]["weight"]=3
    with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:json.dumps(p)):
        d=ok(post("/goals/draft",{"goal":"Save for a car","local_date":date.today().isoformat(),"checkin_opt_in":True}))
    g=ok(post("/goals/draft/"+d["draft_id"]+"/approve",{"version":1,"existing_routine_ids":["r1"],"new_routine_indices":[]}))
    gid=g["goal_id"]
    assert get("/goals/"+gid,other).status_code==404
    r=ok(get("/goals/"+gid));assert r["checkin_context_available"] is True
    assert r["title"]=="Save for a car"
    assert ok(get("/workspace"))["current_goal"]["id"]==gid
    mid=r["milestones"][0]["id"];aid=r["milestones"][0]["actions"][0]["id"];metric=r["metrics"][0]["id"]
    assert ok(get("/strategy?available_minutes=10"))["capacity_allocation"]["actions"][0]["duration_minutes"]==5
    assert post("/goals/"+gid+"/complete",{"verification":"Not yet"}).status_code==409
    assert patchit("/milestones/"+mid,{"done":True,"verification":"Not yet"}).status_code==409
    ok(patchit("/actions/"+aid,{"progress":40,"request_id":"partial-0001"}))
    assert ok(get("/goals/"+gid))["milestones"][0]["actions"][0]["progress"]==40
    assert ok(get("/goals/"+gid))["metrics"][0]["current"] is None
    ok(post("/actions/"+aid+"/complete",{"request_id":"complete-0001"}))
    ok(patchit("/milestones/"+mid,{"done":True,"verification":"Deposit saved"}))
    assert post("/goals/"+gid+"/complete",{"verification":"Not yet"}).status_code==409
    today=date.today().isoformat()
    store.save("one","dashboard_routine_checkoff","r1:"+today+":s1",{"scope":"mainstream","routine_id":"r1","step_id":"s1","local_date":today,"completed":True})
    assert ok(get("/goals/"+gid))["routine_steps_completed"]==1
    assert ok(get("/goals/"+gid))["metrics"][0]["current"] is None
    observation={"goal_id":gid,"metric_id":metric,"value":"3000","local_date":today,"request_id":"observed-0001","note":"Bank balance"}
    ok(post("/measurements",observation))
    assert ok(post("/measurements",observation))["already_saved"] is True
    assert ok(get("/goals/"+gid))["metrics"][0]["progress"]["raw_percent"]==100
    b=ok(post("/barriers",{"goal_id":gid,"code":"time","note":"Work schedule","local_date":today}))
    ok(post("/barriers/"+b["id"]+"/resolve",{"resolution":"Changed schedule"}))
    assert ok(get("/barriers/"+gid))["barriers"][0]["resolved_at"]
    with patch("aneira_aai.achievement_strategy.gemini_provider",lambda *_:json.dumps({"answer":"Use the existing budget routine."})):
        assert ok(post("/strategy/consult",{"goal_id":gid,"question":"What should I do?"}))["generation_source"]=="gemini"
    with patch("aneira_aai.achievement_strategy.gemini_provider",lambda *_:json.dumps({"explanation":"Change priority.","changes":{"priority":4}})):
        rec=ok(post("/strategy/reassess",{"goal_id":gid,"question":"Reassess my priorities"}))
    assert ok(get("/goals/"+gid))["goal"].get("priority",3)==3
    ok(post("/recommendations/"+rec["id"]+"/approve"))
    assert ok(get("/goals/"+gid))["goal"]["priority"]==4
    ok(post("/reviews/generate",{"start":today,"end":today}))
    assert len(ok(get("/reviews"))["reviews"])==1
    ok(post("/goals/"+gid+"/complete",{"verification":"Verified balance"}))
    assert ok(get("/history"))["achievements"][0]["goal_id"]==gid
    ok(c.delete("/api/achievement/goals/"+gid,headers=headers))
    assert get("/goals/"+gid).status_code==404
    assert store.load("one","dashboard_daily_routine","r1") is not None
    assert store.load("one","dashboard_checkin","today") is not None
    assert not ok(get("/history"))["achievements"]
