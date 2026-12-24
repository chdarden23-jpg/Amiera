"""Authenticated Achievement Center routes, reusing the canonical ANEIRA store."""
from __future__ import annotations

import json
import time
import uuid
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Query
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field, ConfigDict

from .approval import transaction, owned
from .achievement_progress import portfolio, scoped, feasibility_scenario, GOAL, ROUTINE, BARRIER, HISTORY, REVIEW, MEASUREMENT
from .achievement_mutations import (patch_goal, add_milestone, update_milestone, add_action, update_action,
    link_routine, record_measurement, complete_goal, goal_in, validate_text, valid_day, delete_goal_atomic)
from .achievement_strategy import consult, reassess, decide, make_review, ask_json, PROPOSAL
from .ai_usage import usage_scope

HERE=Path(__file__).resolve().parent.parent/"achievement_center_ui"
ROUTINE_PROPOSAL="dashboard_goal_achievement_routine_proposal"


class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid")


class MilestoneInput(Strict):
    title:str=Field(min_length=1,max_length=260)
    due_date:str|None=None
    depends_on:list[str]=Field(default_factory=list,max_length=100)


class ActionInput(Strict):
    title:str=Field(min_length=1,max_length=260)
    depends_on:list[str]=Field(default_factory=list,max_length=100)
    estimated_minutes:int|None=Field(None,ge=1,le=1440)


class LinkInput(Strict):
    routine_id:str=Field(min_length=1,max_length=100)


class CompleteInput(Strict):
    verification:str=Field(min_length=1,max_length=4000)


class MeasurementInput(Strict):
    goal_id:str
    metric_id:str
    value:str|float|int
    local_date:str
    request_id:str=Field(min_length=8,max_length=100)
    note:str=Field(default="",max_length=500)


class Question(Strict):
    goal_id:str|None=None
    question:str=Field(min_length=1,max_length=8000)


class BarrierInput(Strict):
    goal_id:str
    code:str=Field(min_length=1,max_length=80)
    note:str=Field(min_length=1,max_length=3000)
    local_date:str


class Scenario(Strict):
    metric_id:str
    deadline:str
    weekly_capacity:str|float|int


class ReviewInput(Strict):
    start:date
    end:date


class RoutineSuggest(Strict):
    goal_id:str|None=None
    intention:str=Field(min_length=1,max_length=4000)


class RoutineApprove(Strict):
    proposal_id:str


def install_center(router:APIRouter,storage,member,protect,record,legacy_create,legacy_delete):
    def uid_write(req):
        uid=member(req);protect(req);return uid

    def data(uid,day=None,minutes=None):
        return portfolio(storage,uid,day or date.today(),minutes)

    def find(uid,gid,day=None):
        report=next((r for r in data(uid,day)["goals"] if r["goal_id"]==gid),None)
        if report is None:raise HTTPException(404,"Goal not found.")
        return report

    def page(req:Request):
        member(req)
        locked=req.url.path=="/achievement-center/goals" and req.query_params.get("status")=="active"
        home=req.url.path.rstrip("/") == "/achievement-center"
        html=(HERE/"index.html").read_text(encoding="utf-8")
        version="achievement-collaboration-20261218-v1"
        for asset in ("center.css","home-v2.css","locked-goals.css","viewport-fit.css","center.js","locked-goals.js"):
            html=html.replace("/achievement-center/assets/"+asset, "/achievement-center/assets/"+asset+"?v="+version,1)
        if locked:
            html=html.replace('<html lang="en">','<html lang="en" class="ac-locked-goals-page">',1).replace('<body>','<body class="ac-locked-goals">',1)
        elif home:
            html=html.replace('<body>','<body class="ac-home-v2">',1)
        else:
            html=html.replace('<body>','<body class="ac-engine">',1)
        if not home:
            html=html.replace('name="theme-color" content="#560a25"','name="theme-color" content="#3D071B"',1)
        headers={"Cache-Control":"no-store, no-cache, must-revalidate, max-age=0","X-ANEIRA-Achievement-Layout":version}
        if locked:headers["X-ANEIRA-Goals-Renderer"]="approved-source-v4"
        return HTMLResponse(html,headers=headers)

    # All destination pages are authenticated and share one responsive renderer;
    # URL path determines the independent workspace.
    for path in ("/achievement-center","/achievement-center/create-goal","/achievement-center/goals",
                 "/achievement-center/goals/{goal_id}","/achievement-center/goals/{goal_id}/milestones/{milestone_id}",
                 "/achievement-center/strategy","/achievement-center/strategy/{goal_id}",
                 "/achievement-center/routines/create","/achievement-center/routines",
                 "/achievement-center/progress","/achievement-center/progress/{goal_id}",
                 "/achievement-center/achievements","/achievement-center/reviews"):
        router.add_api_route(path,page,methods=["GET"],include_in_schema=False)

    @router.get("/achievement-center/assets/{asset}",include_in_schema=False)
    def assets(asset:str,req:Request):
        member(req)
        if asset not in ("viewport-fit.css","center.css","center.js","approved-reference.webp","home-v2.css","achievement-home-approved.webp","achievement-home-intro.webp","achievement-home-input.webp","achievement-home-submit.webp","achievement-home-workspace.webp","achievement-home-row1.webp","achievement-home-row2.webp","achievement-home-row3.webp","locked-goals.css","locked-goals.js","my-current-goals-collapsed.png","my-current-goals-edge.png","my-current-goals-empty-surface.png","my-current-goals-fields.png","my-current-goals-fill.png","my-current-goals-master.webp","my-current-goals-no-link.png","my-current-goals-pill.png","my-current-goals-tabs.png","my-current-goals-track.png"):
            raise HTTPException(404)
        file=HERE/asset
        if not file.is_file():raise HTTPException(404)
        return FileResponse(file,headers={"Cache-Control":"no-store"})

    @router.get("/api/achievement/workspace")
    def workspace(req:Request,local_date:date|None=None):
        return data(member(req),local_date)["workspace"]

    @router.get("/api/achievement/goals")
    def goals(req:Request,local_date:date|None=None):
        return {"goals":data(member(req),local_date)["goals"]}

    @router.get("/api/achievement/goals/{gid}")
    def goal(gid:str,req:Request,local_date:date|None=None):
        return find(member(req),gid,local_date)

    @router.get("/api/achievement/goals/{gid}/overview")
    def overview(gid:str,req:Request):
        uid=member(req)
        report=find(uid,gid)
        goal=report["goal"]
        draft_id=(goal.get("achievement_plan") or {}).get("draft_id")
        draft=storage.load(uid,"dashboard_goal_achievement_draft",draft_id) if draft_id else None
        if not draft or draft.get("scope")!="mainstream" or draft.get("approved_goal_id")!=gid:
            draft={}
        linked={r["id"] for r in report["linked_routines"]}
        routines=[{"name":r["data"].get("name"),"steps":[s.get("text") for s in r["data"].get("steps",[]) if s.get("text")]}
                  for r in scoped(storage,uid,ROUTINE) if r["key"] in linked]
        updates=[]
        for kind in ("dashboard_goal_update","dashboard_goal_achievement_execution"):
            for row in scoped(storage,uid,kind):
                item=row["data"]
                if item.get("goal_id")!=gid:continue
                if item.get("note"):updates.append({"date":item.get("local_date") or "","text":item["note"]})
        return {"original_goal":draft.get("goal"),"answers":list((draft.get("answers") or {}).values()),
                "routines":routines,"updates":updates}

    RESEARCH_KIND="dashboard_goal_research_library"

    def research_records(uid,gid):
        report=find(uid,gid)
        draft_id=(report["goal"].get("achievement_plan") or {}).get("draft_id")
        draft=storage.load(uid,"dashboard_goal_achievement_draft",draft_id) if draft_id else None
        original=list(draft.get("research_library",[])) if draft and draft.get("approved_goal_id")==gid else []
        initial=draft.get("public_research") if draft and draft.get("approved_goal_id")==gid else None
        if initial and (initial.get("sources") or initial.get("grounded_discovery_leads")):
            original.insert(0,{"id":"initial","request":"Initial planning research","report":initial,"date":draft.get("local_date","")})
        return original+[r["data"] for r in scoped(storage,uid,RESEARCH_KIND) if r["data"].get("goal_id")==gid]

    @router.get("/api/achievement/goals/{gid}/research-library")
    def goal_research_library(gid:str,req:Request):
        return {"records":research_records(member(req),gid)}

    @router.post("/api/achievement/goals/{gid}/research-library")
    def research_goal(gid:str,p:Question,req:Request):
        uid=uid_write(req)
        report=find(uid,gid)
        from .goal_research import automatic_research
        topics=ask_json('Return JSON {"topics":["lowercase generic public topic"]}. Extract up to two generic public research queries. Exclude private facts, names, private business names, addresses and identifiers.',{"request":p.question,"goal":report["title"]}).get("topics")
        if not isinstance(topics,list):raise HTTPException(502,"No valid research subjects returned.")
        result=automatic_research(topics,question=p.question)
        record={"scope":"mainstream","id":uuid.uuid4().hex,"goal_id":gid,"request":p.question,"date":date.today().isoformat(),"report":result}
        with transaction(storage,uid) as tx:
            goal_in(tx,gid)
            tx.put(RESEARCH_KIND,record["id"],record)
        return {"records":research_records(uid,gid)}

    @router.get("/api/achievement/goals/{gid}/document")
    def goal_document(gid:str,req:Request,kind:str="overview"):
        uid=member(req)
        report=find(uid,gid)
        if kind not in ("overview","research"):raise HTTPException(422,"Choose overview or research.")
        from .achievement_documents import document_pdf
        from fastapi.responses import Response
        data=document_pdf(report,overview(gid,req),research_records(uid,gid),kind)
        return Response(data,media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="aneira-{kind}.pdf"',"Cache-Control":"no-store"})

    @router.post("/api/achievement/goals/{gid}/notes")
    def add_note(gid:str,changes:dict,req:Request):
        uid=uid_write(req)
        if set(changes)!={"text"}:raise HTTPException(422,"Enter a note.")
        value=validate_text(changes["text"],"note",4000)
        with transaction(storage,uid) as tx:
            goal=goal_in(tx,gid)
            notes=list(goal.get("member_notes") or [])
            notes.append({"id":uuid.uuid4().hex,"text":value,"created_at":time.time()})
            goal["member_notes"]=notes
            tx.put(GOAL,gid,goal)
        return {"saved":True}

    @router.patch("/api/achievement/goals/{gid}")
    def edit(gid:str,changes:dict,req:Request):
        return patch_goal(storage,uid_write(req),gid,changes)

    @router.delete("/api/achievement/goals/{gid}")
    def delete(gid:str,req:Request,delete_routine_ids:list[str]=Query(default=[])):
        # No explicit routine selection means the existing goal-only behavior.
        if not delete_routine_ids:
            return legacy_delete(gid,req)
        return delete_goal_atomic(storage,uid_write(req),gid,delete_routine_ids)

    @router.post("/api/achievement/goals/{gid}/complete")
    def complete(gid:str,p:CompleteInput,req:Request):
        return complete_goal(storage,uid_write(req),gid,p.verification)

    @router.post("/api/achievement/goals/{gid}/pause")
    def pause(gid:str,req:Request):
        return patch_goal(storage,uid_write(req),gid,{"status":"paused"})

    @router.post("/api/achievement/goals/{gid}/resume")
    def resume(gid:str,req:Request):
        return patch_goal(storage,uid_write(req),gid,{"status":"active"})

    @router.get("/api/achievement/goals/{gid}/milestones")
    def milestones(gid:str,req:Request):
        return {"milestones":find(member(req),gid)["milestones"]}

    @router.post("/api/achievement/goals/{gid}/milestones")
    def new_milestone(gid:str,p:MilestoneInput,req:Request):
        return add_milestone(storage,uid_write(req),gid,p.title,p.due_date,p.depends_on)

    @router.patch("/api/achievement/milestones/{mid}")
    def edit_milestone(mid:str,changes:dict,req:Request):
        return update_milestone(storage,uid_write(req),mid,changes)

    @router.delete("/api/achievement/milestones/{mid}")
    def delete_milestone(mid:str,req:Request):
        return update_milestone(storage,uid_write(req),mid,{},delete=True)

    @router.post("/api/achievement/milestones/{mid}/actions")
    def new_action(mid:str,p:ActionInput,req:Request):
        return add_action(storage,uid_write(req),mid,p.title,p.depends_on,p.estimated_minutes)

    @router.patch("/api/achievement/actions/{aid}")
    def edit_action(aid:str,changes:dict,req:Request):
        return update_action(storage,uid_write(req),aid,changes)

    @router.delete("/api/achievement/actions/{aid}")
    def delete_action(aid:str,req:Request):
        return update_action(storage,uid_write(req),aid,{},delete=True)

    @router.post("/api/achievement/actions/{aid}/complete")
    def action_complete(aid:str,changes:dict,req:Request):
        return update_action(storage,uid_write(req),aid,{"progress":100,"request_id":changes.get("request_id"),"note":changes.get("note","")})

    from .daily_execution import install_daily_execution
    install_daily_execution(router,storage,member,protect)

    @router.get("/api/achievement/routines")
    def routines(req:Request):
        return {"routines":scoped(storage,member(req),ROUTINE)}

    @router.get("/api/achievement/routines/presets")
    def presets(req:Request):
        member(req)
        from aneira_routine_presets import PRESET_JSON
        return {"presets":[{"name":n,"steps":s} for n,s in json.loads(PRESET_JSON)]}

    @router.post("/api/achievement/routines/suggest")
    def suggest(p:RoutineSuggest,req:Request):
        uid=uid_write(req)
        context=find(uid,p.goal_id) if p.goal_id else None
        available=[{"id":r["key"],"name":r["data"].get("name"),"steps":[s.get("text") for s in r["data"].get("steps",[])]} for r in scoped(storage,uid,ROUTINE)]
        output=ask_json('Design a practical personalized recurring routine using only supplied facts. Return JSON {"name":"...","steps":["..."],"reason":"..."}. Avoid duplicating an existing routine. Never write records.',
                        {"intention":p.intention,"goal":context["goal"] if context else None,"existing_routines":available})
        name=validate_text(output.get("name"),"routine name",120)
        steps=output.get("steps")
        if not isinstance(steps,list) or not 1<=len(steps)<=100:raise HTTPException(502,"Invalid routine proposal.")
        steps=[validate_text(s,"routine action",240) for s in steps]
        if any(r["name"].casefold()==name.casefold() for r in available if r["name"]):
            raise HTTPException(409,"A routine with this name already exists. Customize or link it instead.")
        reason=validate_text(output.get("reason"),"routine explanation",4000)
        pid=uuid.uuid4().hex
        row={"scope":"mainstream","goal_id":p.goal_id,"name":name,"steps":steps,"reason":reason,"status":"proposed"}
        with transaction(storage,uid) as tx:tx.put(ROUTINE_PROPOSAL,pid,row)
        return {"id":pid,**row}

    @router.post("/api/achievement/routines/approve")
    def approve_routine(p:RoutineApprove,req:Request):
        uid=uid_write(req)
        with transaction(storage,uid) as tx:
            r=tx.get(ROUTINE_PROPOSAL,p.proposal_id)
            if not owned(r):raise HTTPException(404,"Routine proposal not found.")
            if r["status"]=="approved":return {"saved":True,"id":r["routine_id"],"already_saved":True}
            if any(x.get("name","").casefold()==r["name"].casefold() for x in tx.list(ROUTINE).values() if owned(x)):
                raise HTTPException(409,"An existing routine has this name.")
            rid=uuid.uuid4().hex;gid=r.get("goal_id")
            obj={"schema_version":1,"scope":"mainstream","name":r["name"],"created_at":time.time(),
                 "steps":[{"id":uuid.uuid4().hex,"text":s} for s in r["steps"]],
                 "links":{"goal_ids":[gid] if gid else [],"checkin_ids":[],"affirmation_ids":[],"tool_ids":[]}}
            if gid:
                from .achievement_mutations import save_goal
                goal=goal_in(tx,gid)
                ids=list(dict.fromkeys([*goal.get("linked_routine_ids",[]),rid]))
                goal["linked_routine_ids"]=ids;goal["routine_id"]=ids[0]
                save_goal(tx,gid,goal,"routine_linked")
            tx.put(ROUTINE,rid,obj)
            tx.put(ROUTINE_PROPOSAL,p.proposal_id,{**r,"status":"approved","routine_id":rid})
            return {"saved":True,"id":rid}

    @router.post("/api/achievement/goals/{gid}/routines/link")
    def link(gid:str,p:LinkInput,req:Request):
        return link_routine(storage,uid_write(req),gid,p.routine_id,True)

    @router.post("/api/achievement/goals/{gid}/routines/unlink")
    def unlink(gid:str,p:LinkInput,req:Request):
        return link_routine(storage,uid_write(req),gid,p.routine_id,False)

    @router.get("/api/achievement/strategy")
    def strategy(req:Request,local_date:date|None=None,available_minutes:int|None=None):
        if available_minutes is not None and not 0<=available_minutes<=1440:raise HTTPException(422,"Invalid capacity.")
        return data(member(req),local_date,available_minutes)

    @router.get("/api/achievement/strategy/{gid}")
    def goal_strategy(gid:str,req:Request,local_date:date|None=None):
        uid=member(req)
        report=find(uid,gid,local_date)
        report["strategic_proposals"]=[{"id":r["key"],**r["data"]} for r in scoped(storage,uid,PROPOSAL) if r["data"].get("goal_id")==gid]
        return report

    @router.post("/api/achievement/strategy/consult")
    def consultation(p:Question,req:Request):
        uid=uid_write(req)
        with usage_scope(storage,uid,"consultation"):
            return consult([{**find(uid,p.goal_id),"saved_research":research_records(uid,p.goal_id)}] if p.goal_id else data(uid)["goals"],p.question)

    @router.post("/api/achievement/strategy/reassess")
    def reassessment(p:Question,req:Request):
        uid=uid_write(req)
        if not p.goal_id:raise HTTPException(422,"Select a goal for the proposed change.")
        with usage_scope(storage,uid,"strategic_reassessment"):
            return reassess(storage,uid,{**find(uid,p.goal_id),"saved_research":research_records(uid,p.goal_id)},p.question)

    @router.post("/api/achievement/recommendations/{pid}/approve")
    def accept(pid:str,req:Request):
        return decide(storage,uid_write(req),pid,True)

    @router.post("/api/achievement/recommendations/{pid}/reject")
    def reject(pid:str,req:Request):
        return decide(storage,uid_write(req),pid,False)

    @router.post("/api/achievement/barriers")
    def barrier(p:BarrierInput,req:Request):
        uid=uid_write(req);key=uuid.uuid4().hex
        day=valid_day(p.local_date,date.today())
        with transaction(storage,uid) as tx:
            goal_in(tx,p.goal_id)
            tx.put(BARRIER,key,{"scope":"mainstream","goal_id":p.goal_id,"code":p.code,"note":p.note,"local_date":day,"recorded_at":time.time()})
        return {"saved":True,"id":key}

    @router.get("/api/achievement/barriers/{gid}")
    def barriers(gid:str,req:Request):
        return {"barriers":find(member(req),gid)["barriers"]}

    @router.post("/api/achievement/barriers/{bid}/resolve")
    def resolve(bid:str,changes:dict,req:Request):
        uid=uid_write(req)
        with transaction(storage,uid) as tx:
            r=tx.get(BARRIER,bid)
            if not owned(r):raise HTTPException(404,"Barrier not found.")
            goal_in(tx,r["goal_id"])
            if r.get("resolved_at"):return {"saved":True,"already_saved":True}
            tx.put(BARRIER,bid,{**r,"resolution":validate_text(changes.get("resolution"),"resolution",3000),"resolved_at":time.time()})
        return {"saved":True}

    @router.get("/api/achievement/progress")
    def progress(req:Request,local_date:date|None=None):
        return data(member(req),local_date)

    @router.get("/api/achievement/progress/{gid}")
    def goal_progress(gid:str,req:Request,local_date:date|None=None):
        return find(member(req),gid,local_date)

    @router.post("/api/achievement/measurements")
    def measurement(p:MeasurementInput,req:Request):
        return record_measurement(storage,uid_write(req),p.goal_id,p.metric_id,p.value,p.local_date,p.request_id,p.note)

    @router.get("/api/achievement/forecast/{gid}")
    def forecast(gid:str,req:Request):
        return {"metrics":find(member(req),gid)["metrics"]}

    @router.post("/api/achievement/forecast/{gid}/scenario")
    def scenario(gid:str,p:Scenario,req:Request):
        uid=uid_write(req)
        m=next((m for m in find(uid,gid)["metrics"] if m["id"]==p.metric_id),None)
        if m is None:raise HTTPException(404,"Measurement not found.")
        try:return feasibility_scenario(m,date.today(),p.deadline,p.weekly_capacity)
        except ValueError as exc:raise HTTPException(422,str(exc)) from None

    @router.get("/api/achievement/reviews")
    def reviews(req:Request):
        return {"reviews":[{"id":r["key"],**r["data"]} for r in scoped(storage,member(req),REVIEW)]}

    @router.post("/api/achievement/reviews/generate")
    def review(p:ReviewInput,req:Request):
        uid=uid_write(req)
        if p.start>p.end or p.end>date.today() or (p.end-p.start).days>366:
            raise HTTPException(422,"Choose a valid review interval.")
        return make_review(storage,uid,data(uid,p.end)["goals"],p.start,p.end)

    @router.get("/api/achievement/history")
    def history(req:Request):
        return {"achievements":[r["data"] for r in scoped(storage,member(req),HISTORY)]}
