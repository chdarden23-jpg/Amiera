"""Calendar follows approved dates and canonical member records, never draft proposals."""
import json
from datetime import date,timedelta
from unittest.mock import patch
from fastapi import APIRouter,FastAPI,HTTPException
from fastapi.testclient import TestClient
from test_structured_drafts import MemoryStorage
from test_structured_planning import plan
from aneira_aai.structured_drafts import install_structured_drafts
from aneira_aai.achievement_center import install_center

def test_calendar_approval_owner_isolation_and_date(tmp_path):
    storage=MemoryStorage(str(tmp_path/"isolated.db")); router=APIRouter()
    def member(req):
        uid=req.headers.get("x-member")
        if not uid:raise HTTPException(401)
        return uid
    install_structured_drafts(router,storage,member,lambda r:None)
    install_center(router,storage,member,lambda r:None,None,None,None)
    app=FastAPI();app.include_router(router);c=TestClient(app)
    h={"x-member":"one"};other={"x-member":"two"};base="/api/achievement"
    d=date.today();scheduled=d+timedelta(days=3)
    def get(path,headers=h):
        r=c.get(base+path,headers=headers);assert r.status_code==200,r.text;return r.json()
    def post(path,body):
        r=c.post(base+path,json=body,headers=h);assert r.status_code==200,r.text;return r.json()
    data=plan();data["target_date"]=(d+timedelta(days=60)).isoformat()
    data["existing_routine_ids"]=[];data["milestones"][0]["due_date"]=(d+timedelta(days=10)).isoformat()
    data["milestones"][0]["actions"][0]["scheduled_date"]=scheduled.isoformat()
    data["new_routines"]=[{"name":"Weekday practice","steps":["Review progress"],"recurrence_rule":"WEEKDAYS","start_date":d.isoformat()}]
    with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:json.dumps(data)):
        draft=post("/goals/draft",{"goal":"Save for a car","local_date":d.isoformat()})
    assert len(get("/drafts")["drafts"])==1
    assert not get("/drafts",other)["drafts"]
    assert get("/calendar?local_date="+scheduled.isoformat())["goals"]==[]
    r=post("/goals/draft/"+draft["draft_id"]+"/approve",{"version":1,"existing_routine_ids":[],"new_routine_indices":[0]})
    gid=r["goal_id"]
    assert not get("/drafts")["drafts"]
    assert not get("/calendar?local_date="+d.isoformat())["goals"]
    calendar=get("/calendar?local_date="+scheduled.isoformat())
    assert calendar["goals"][0]["goal_id"]==gid
    a=calendar["goals"][0]["actions"][0]
    assert a["scheduled_date"]==scheduled.isoformat() and not a["eligible"]
    assert get("/calendar?local_date="+scheduled.isoformat(),other)["goals"]==[]
    assert len(calendar["routines"])==int(scheduled.weekday()<5)
    assert post("/goals/draft/"+draft["draft_id"]+"/approve",{"version":1,"existing_routine_ids":[],"new_routine_indices":[0]})["goal_id"]==gid
    assert len(storage.list_records("one","dashboard_goal"))==1
    assert len(storage.list_records("one","dashboard_daily_routine"))==1


def test_partial_intake_is_saved_and_member_scoped(tmp_path):
    store=MemoryStorage(str(tmp_path/"partial.db"));r=APIRouter()
    def member(req):
        u=req.headers.get("x-member")
        if not u:raise HTTPException(401)
        return u
    install_structured_drafts(r,store,member,lambda _:None)
    app=FastAPI();app.include_router(r);c=TestClient(app);h={"x-member":"one"};other={"x-member":"two"}
    with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:json.dumps({"status":"questions","questions":[{"id":"a","text":"What is your starting position?"},{"id":"b","text":"What is success?"}]})):
        d=c.post("/api/achievement/goals/draft",headers=h,json={"goal":"Launch a product","local_date":date.today().isoformat()}).json()
    path="/api/achievement/goals/draft/"+d["draft_id"]
    body={"version":1,"answers":{"a":"Product completed"}}
    assert c.put(path+"/partial-answers",headers=other,json=body).status_code==404
    assert c.put(path+"/partial-answers",headers=h,json=body).status_code==200
    assert c.get(path,headers=h).json()["pending_answers"]==body["answers"]
    assert c.put(path+"/partial-answers",headers=h,json={"version":1,"answers":{"invented":"not allowed"}}).status_code==422
    assert not store.list_records("one","dashboard_goal")
