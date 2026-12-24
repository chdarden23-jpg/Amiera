"""Transactional milestone, action, measurement and lifecycle operations."""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import time
import uuid

from fastapi import HTTPException

from .approval import transaction, owned
from .structured_planning import check_graph, InvalidPlan
from .achievement_progress import GOAL, ROUTINE, MEASUREMENT, BARRIER, VERSION, HISTORY, REVIEW, metric_state
from .core import decimal


def goal_in(tx,gid):
    g=tx.get(GOAL,gid)
    if not owned(g):
        raise HTTPException(404,"Goal not found.")
    return g


def milestone_in(g,mid):
    m=next((m for m in g.get("steps",[]) if m.get("id")==mid),None)
    if m is None:raise HTTPException(404,"Milestone not found.")
    return m


def locate(tx,kind,item):
    for gid,g in tx.list(GOAL).items():
        if not owned(g):continue
        for m in g.get("steps",[]):
            if kind=="milestone" and m.get("id")==item:return gid,g,m,None
            if kind=="action":
                for a in m.get("actions",[]):
                    if a.get("id")==item:return gid,g,m,a
    raise HTTPException(404,"Record not found.")


def validate_goal_graph(g):
    steps=g.get("steps",[])
    old=(g.get("aai") or {}).get("dependencies",{})
    for m in steps:
        m.setdefault("depends_on",old.get(m["id"],[]))
    ms={m["id"]:m.get("depends_on",[]) for m in steps}
    ac={a["id"]:a.get("depends_on",[]) for m in steps for a in m.get("actions",[])}
    if len(ms)!=len(steps) or len(ac)!=sum(len(m.get("actions",[])) for m in steps):
        raise HTTPException(422,"Duplicate dependency identifiers.")
    try:
        check_graph(ms,"milestones")
        check_graph(ac,"actions")
        # Include milestone gates and completion requirements in one executable graph.
        combined={}
        for m in steps:
            gate="gate:"+m["id"]
            end="end:"+m["id"]
            combined[gate]=["end:"+d for d in m.get("depends_on",[])]
            combined[end]=[gate]+["action:"+a["id"] for a in m.get("actions",[])]
            for a in m.get("actions",[]):
                combined["action:"+a["id"]]=[gate]+["action:"+d for d in a.get("depends_on",[])]
        check_graph(combined,"achievement")
    except InvalidPlan as exc:
        raise HTTPException(422,str(exc)) from None


def save_goal(tx,gid,g,change=None):
    validate_goal_graph(g)
    g["updated_at"]=time.time()
    aai=g.setdefault("aai",{})
    aai["dependencies"]={m["id"]:m.get("depends_on",aai.get("dependencies",{}).get(m["id"],[])) for m in g.get("steps",[]) if m.get("id")}
    if change:
        revision=int(aai.get("revision") or 0)+1
        aai["revision"]=revision
        tx.put(VERSION,f"{gid}:{revision}",{"scope":"mainstream","goal_id":gid,"revision":revision,
             "change_type":change,"authority":"member_approved","after":g,"changed_at":time.time()})
    tx.put(GOAL,gid,g)


def validate_text(v,name,maxlen):
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen:
        raise HTTPException(422,f"Invalid {name}.")
    return v.strip()


def valid_day(value,maximum=None):
    if value is None:return None
    try: d=date.fromisoformat(value)
    except (TypeError,ValueError):raise HTTPException(422,"Invalid date.") from None
    if maximum and d>maximum:raise HTTPException(422,"Date cannot be in the future.")
    return d.isoformat()


def patch_goal(store,uid,gid,changes):
    allowed={"title","description","category","target_date","checkpoint_date","priority","status","checkin_opt_in"}
    if not changes or not set(changes)<=allowed:raise HTTPException(422,"Unsupported goal change.")
    with transaction(store,uid) as tx:
        g=goal_in(tx,gid)
        if g.get("status")=="completed":raise HTTPException(409,"Completed achievement history is preserved.")
        for k,v in changes.items():
            if k in ("title","description","category"):
                g[k]=validate_text(v,k,260 if k=="title" else 4000)
            elif k in ("target_date","checkpoint_date"):g[k]=valid_day(v)
            elif k=="priority":
                if type(v) is not int or not 1<=v<=5:raise HTTPException(422,"Priority must be 1–5.")
                g[k]=v
            elif k=="status":
                if v not in ("active","paused","archived","someday"):raise HTTPException(422,"Invalid lifecycle change.")
                g[k]=v
            else:
                if type(v) is not bool:raise HTTPException(422,"Authorization must be true or false.")
                g.setdefault("achievement_plan",{})[k]=v
        save_goal(tx,gid,g,"goal_edit")
        return {"saved":True,"goal":g}


def add_milestone(store,uid,gid,title,due_date=None,dependencies=None):
    with transaction(store,uid) as tx:
        g=goal_in(tx,gid)
        if g.get("status")=="completed":raise HTTPException(409,"Completed goal.")
        mid=uuid.uuid4().hex
        m={"id":mid,"title":validate_text(title,"milestone title",260),"due_date":valid_day(due_date),
           "depends_on":dependencies or [],"actions":[],"done":False,"completed_at":None}
        g.setdefault("steps",[]).append(m)
        save_goal(tx,gid,g,"milestone_created")
        return {"saved":True,"milestone":m}


def update_milestone(store,uid,mid,changes,delete=False):
    with transaction(store,uid) as tx:
        gid,g,m,_=locate(tx,"milestone",mid)
        if g.get("status")=="completed":raise HTTPException(409,"Completed goal.")
        if delete:
            if m.get("done") or any(a.get("done") or a.get("progress") for a in m.get("actions",[])):
                raise HTTPException(409,"Recorded achievement evidence must be preserved.")
            g["steps"]=[x for x in g["steps"] if x["id"]!=mid]
        else:
            if not changes or not set(changes)<={"title","due_date","depends_on","position","done","verification"}:
                raise HTTPException(422,"Unsupported milestone change.")
            if "title" in changes:m["title"]=validate_text(changes["title"],"milestone title",260)
            if "due_date" in changes:m["due_date"]=valid_day(changes["due_date"])
            if "depends_on" in changes:
                if not isinstance(changes["depends_on"],list) or any(not isinstance(x,str) for x in changes["depends_on"]):raise HTTPException(422,"Invalid dependencies.")
                m["depends_on"]=changes["depends_on"]
            if "position" in changes:
                p=changes["position"]
                if type(p) is not int or not 0<=p<len(g["steps"]):raise HTTPException(422,"Invalid milestone position.")
                g["steps"].remove(m);g["steps"].insert(p,m)
            if "done" in changes:
                if changes["done"] is not True:raise HTTPException(422,"Completed evidence cannot be silently reset.")
                done={x["id"] for x in g["steps"] if x.get("done")}
                if not set(m.get("depends_on",[]))<=done or any(not a.get("done") for a in m.get("actions",[])):
                    raise HTTPException(409,"Finish required prerequisites and actions first.")
                m["verification"]=validate_text(changes.get("verification"),"completion evidence",4000)
                m["done"]=True;m["completed_at"]=m.get("completed_at") or time.time()
        save_goal(tx,gid,g,"milestone_deleted" if delete else "milestone_updated")
        return {"saved":True,"milestone":None if delete else m}


def add_action(store,uid,mid,title,depends_on,estimated_minutes):
    with transaction(store,uid) as tx:
        gid,g,m,_=locate(tx,"milestone",mid)
        if g.get("status")=="completed" or m.get("done"):raise HTTPException(409,"Completed milestone.")
        a={"id":uuid.uuid4().hex,"title":validate_text(title,"action",260),"depends_on":depends_on,
           "estimated_minutes":estimated_minutes,"progress":0,"done":False,"completed_at":None}
        m.setdefault("actions",[]).append(a)
        save_goal(tx,gid,g,"action_created")
        return {"saved":True,"action":a}


def update_action(store,uid,aid,changes,delete=False,execution_day=None):
    with transaction(store,uid) as tx:
        gid,g,m,a=locate(tx,"action",aid)
        if g.get("status")=="completed" or m.get("done"):raise HTTPException(409,"Completed milestone.")
        if delete:
            if a.get("done") or a.get("progress"):raise HTTPException(409,"Recorded action evidence must be preserved.")
            m["actions"]=[x for x in m["actions"] if x["id"]!=aid]
        else:
            if not changes or not set(changes)<={"title","depends_on","estimated_minutes","progress","note","request_id"}:
                raise HTTPException(422,"Unsupported action change.")
            if "title" in changes:a["title"]=validate_text(changes["title"],"action title",260)
            if "depends_on" in changes:
                if not isinstance(changes["depends_on"],list) or any(not isinstance(x,str) for x in changes["depends_on"]):raise HTTPException(422,"Invalid dependencies.")
                a["depends_on"]=changes["depends_on"]
            if "estimated_minutes" in changes:
                v=changes["estimated_minutes"]
                if v is not None and (type(v) is not int or not 1<=v<=1440):raise HTTPException(422,"Invalid duration.")
                a["estimated_minutes"]=v
            if "progress" in changes:
                v=changes["progress"]
                if type(v) is not int or not 0<=v<=100:raise HTTPException(422,"Progress must be 0–100.")
                if v<a.get("progress",0):raise HTTPException(409,"Do not overwrite recorded execution history.")
                done={x["id"] for x in g["steps"] if x.get("done")}
                done_a={x["id"] for ms in g["steps"] for x in ms.get("actions",[]) if x.get("done")}
                if v and (not set(m.get("depends_on",[]))<=done or not set(a.get("depends_on",[]))<=done_a):
                    raise HTTPException(409,"Required prerequisites are incomplete.")
                request_id=validate_text(changes.get("request_id"),"execution request ID",100)
                event_key=uuid.uuid5(uuid.NAMESPACE_URL,f"achievement:{uid}:{aid}:{request_id}").hex
                event={"scope":"mainstream","goal_id":gid,"milestone_id":m["id"],"action_id":aid,
                       "progress":v,"note":str(changes.get("note") or "")[:3000],"request_id":request_id,
                       "local_date":execution_day or date.today().isoformat(),
                       "display_snapshot":{"goal_title":g.get("title"),"title":a.get("title"),
                           "milestone":m.get("title"),"due_date":m.get("due_date") or g.get("target_date"),
                           "estimated_minutes":a.get("estimated_minutes")}}
                existing=tx.get("dashboard_goal_achievement_execution",event_key)
                if existing:
                    if any(existing.get(k)!=event[k] for k in ("action_id","progress","note","request_id","local_date")):raise HTTPException(409,"Execution request ID conflict.")
                    return {"saved":True,"already_saved":True,"action":a}
                a["progress"]=v;a["done"]=v==100
                if v==100:a["completed_at"]=a.get("completed_at") or time.time()
                tx.put("dashboard_goal_achievement_execution",event_key,{**event,"recorded_at":time.time()})
        save_goal(tx,gid,g,"action_deleted" if delete else "action_updated")
        return {"saved":True,"action":None if delete else a}


def link_routine(store,uid,gid,rid,link=True):
    with transaction(store,uid) as tx:
        g=goal_in(tx,gid)
        r=tx.get(ROUTINE,rid)
        if not owned(r):raise HTTPException(404,"Routine not found.")
        ids=list(dict.fromkeys(g.get("linked_routine_ids") or ([g["routine_id"]] if g.get("routine_id") else [])))
        ids=list(dict.fromkeys([*ids,rid])) if link else [x for x in ids if x!=rid]
        reverse=dict(r.get("links") or {});gids=list(reverse.get("goal_ids") or [])
        reverse["goal_ids"]=list(dict.fromkeys([*gids,gid])) if link else [x for x in gids if x!=gid]
        g["linked_routine_ids"]=ids;g["routine_id"]=ids[0] if ids else None
        tx.put(ROUTINE,rid,{**r,"links":reverse})
        save_goal(tx,gid,g,"routine_linked" if link else "routine_unlinked")
        return {"saved":True,"linked_routine_ids":ids}


def record_measurement(store,uid,gid,metric_id,value,local_date,request_id,note):
    with transaction(store,uid) as tx:
        g=goal_in(tx,gid)
        metrics=(g.get("achievement_plan") or {}).get("measurements",[])
        m=next((x for x in metrics if x["id"]==metric_id),None)
        if m is None:raise HTTPException(404,"Outcome measurement not found.")
        v=decimal(value)
        if v is None:raise HTTPException(422,"Enter a finite numeric measurement.")
        if m["kind"]=="binary" and v not in (0,1):raise HTTPException(422,"Binary measurements are 0 or 1.")
        day=valid_day(local_date,date.today())
        key=uuid.uuid5(uuid.NAMESPACE_URL,f"achievement:measurement:{uid}:{gid}:{metric_id}:{request_id}").hex
        row={"scope":"mainstream","goal_id":gid,"metric_id":metric_id,"local_date":day,
             "value":str(v),"note":note,"request_id":request_id,"source":"member_entered"}
        previous=tx.get(MEASUREMENT,key)
        if previous:
            if any(previous.get(k)!=v for k,v in row.items()):raise HTTPException(409,"Measurement request ID conflict.")
            return {"saved":True,"already_saved":True}
        tx.put(MEASUREMENT,key,{**row,"recorded_at":datetime.now(timezone.utc).isoformat()})
        return {"saved":True,"event_id":key}


def complete_goal(store,uid,gid,verification):
    with transaction(store,uid) as tx:
        g=goal_in(tx,gid)
        if g.get("status")=="completed":
            return {"saved":True,"already_saved":True}
        if any(not m.get("done") for m in g.get("steps",[])):
            raise HTTPException(409,"Finish or revise outstanding milestones first.")
        observations=[v for v in tx.list(MEASUREMENT).values() if v.get("goal_id")==gid]
        reports=metric_state(g,observations,date.today())
        for metric in reports:
            if metric.get("boundary_direction") in ("minimum","maximum") and metric["progress"].get("boundary_met") is not True:
                raise HTTPException(409,"Record an outcome within the defined limit before confirming achievement.")
            if metric["kind"] in ("increase","decrease","frequency","duration","quality","binary"):
                if metric["progress"].get("raw_percent") is None or metric["progress"]["raw_percent"]<100:
                    raise HTTPException(409,"Record measured results that meet the defined success criteria.")
        evidence=validate_text(verification,"verified achievement evidence",4000)
        g["status"]="completed";g["completed_at"]=time.time()
        tx.put(HISTORY,gid,{"scope":"mainstream","goal_id":gid,"title":g["title"],"completed_at":g["completed_at"],
                            "verification":evidence,"metrics":reports,"strategy":(g.get("achievement_plan") or {}).get("strategy")})
        save_goal(tx,gid,g,"goal_completed")
        return {"saved":True,"goal_id":gid}

def delete_goal_atomic(store,uid,gid,delete_routine_ids=()):
    with transaction(store,uid) as tx:
        g=goal_in(tx,gid)
        def routine_ids(goal):
            return set(goal.get("linked_routine_ids") or []) | ({goal["routine_id"]} if goal.get("routine_id") else set())
        linked=routine_ids(g)
        requested=set(delete_routine_ids)
        if not requested <= linked:
            raise HTTPException(409,"Linked routines changed. Reopen the goal and try again.")
        other_links=set()
        if requested:
            for other_id,other in tx.list(GOAL).items():
                if other_id!=gid and owned(other):
                    other_links.update(routine_ids(other))
        deleted_routines=[]
        for rid in sorted(linked):
            r=tx.get(ROUTINE,rid)
            if not owned(r):
                if rid in requested:
                    raise HTTPException(409,"A selected routine is no longer available.")
                continue
            links=dict(r.get("links") or {})
            remaining=[x for x in (links.get("goal_ids") or []) if x!=gid]
            if rid in requested:
                if rid in other_links or remaining:
                    raise HTTPException(409,"A selected routine supports another goal. Reopen the goal and try again.")
                # Remove the active routine, not historical completion or check-in records.
                tx.erase(ROUTINE,rid)
                deleted_routines.append(rid)
            else:
                links["goal_ids"]=remaining
                tx.put(ROUTINE,rid,{**r,"links":links})
        draft_id=(g.get("achievement_plan") or {}).get("draft_id")
        if draft_id:
            for key,row in tx.list("dashboard_goal_draft_refinement").items():
                if owned(row) and row.get("draft_id")==draft_id:tx.erase("dashboard_goal_draft_refinement",key)
        for kind in ("dashboard_goal_research_library","dashboard_goal_update",MEASUREMENT,BARRIER,"dashboard_goal_aai_decision",VERSION,HISTORY,
                     "dashboard_goal_achievement_execution","dashboard_goal_achievement_recommendation",
                     "dashboard_goal_achievement_routine_proposal","dashboard_goal_achievement_draft"):
            for key,row in tx.list(kind).items():
                if owned(row) and (row.get("goal_id")==gid or row.get("approved_goal_id")==gid):
                    tx.erase(kind,key)
        tx.erase(GOAL,gid)
        return {"deleted":True,"goal_id":gid,"deleted_routine_ids":deleted_routines}
