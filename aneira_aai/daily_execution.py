"""Daily Check-Off reads and writes the original approved goal actions, not copied routines."""
from datetime import date, timedelta, datetime, timezone
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field
from .achievement_progress import scoped, milestone_state, portfolio, GOAL, VERSION
from .approval import transaction
from .execution_optimizer import allocate
from .achievement_mutations import update_action

EXECUTION="dashboard_goal_achievement_execution"
CAPACITY="dashboard_goal_daily_capacity"

def historical_actions(storage,uid,day,latest):
    """Reconstruct recorded actions, never current eligibility or progress."""
    versions={}
    for row in scoped(storage,uid,VERSION):
        v=row["data"]
        if isinstance(v.get("after"),dict):
            versions.setdefault(v.get("goal_id"),[]).append(v)
    groups={}
    for (gid,aid),event in sorted(latest.items()):
        snap=event.get("display_snapshot") or {}
        if not snap:
            possible=[v for v in versions.get(gid,[]) if v.get("changed_at",0)<=event.get("recorded_at",0)]
            if possible:
                g=max(possible,key=lambda v:v.get("changed_at",0))["after"]
                match=next(((m,a) for m in g.get("steps",[]) for a in m.get("actions",[]) if a.get("id")==aid),None)
                if match:
                    m,a=match
                    snap={"goal_title":g.get("title"),"title":a.get("title"),"milestone":m.get("title"),
                          "due_date":m.get("due_date") or g.get("target_date"),"estimated_minutes":a.get("estimated_minutes")}
        group=groups.setdefault(gid,{"goal_id":gid,"title":snap.get("goal_title") or "Recorded goal","actions":[]})
        progress=event.get("progress",0)
        group["actions"].append({"id":aid,"title":snap.get("title") or "Recorded action (original title unavailable)",
            "milestone":snap.get("milestone") or "","progress":progress,"completed":progress==100,
            "eligible":False,"due_date":snap.get("due_date"),"estimated_minutes":snap.get("estimated_minutes"),
            "allocation_status":"recorded"})
    return {"local_date":day.isoformat(),"goals":list(groups.values()),"view":"history",
            "capacity":{"available_minutes":None,"allocated_minutes":0}}

def daily_actions(storage,uid,day,*,history=False,reference_day=None):
    events=scoped(storage,uid,EXECUTION)
    latest={}
    for row in events:
        e=row["data"]
        if e.get("local_date")==day.isoformat():
            key=(e.get("goal_id"),e.get("action_id"))
            if key not in latest or e.get("recorded_at",0)>latest[key].get("recorded_at",0):
                latest[key]=e
    reference_day=reference_day or date.today()
    if history or day < reference_day-timedelta(days=1):
        return historical_actions(storage,uid,day,latest)
    if day > reference_day+timedelta(days=1):
        return {"local_date":day.isoformat(),"goals":[],"view":"future",
                "capacity":{"available_minutes":None,"allocated_minutes":0}}
    # Member-provided daily goal budget excludes routine time, which legacy routine
    # records do not measure. Unknown availability is explicit, never invented.
    setting=next((r["data"] for r in scoped(storage,uid,CAPACITY) if r["key"]==day.isoformat()),{})
    budget=setting.get("minutes")
    if type(budget) is not int or not 0<=budget<=1440:
        budget=None
    groups=[]
    for row in scoped(storage,uid,GOAL):
        gid,g=row["key"],row["data"]
        if g.get("status","active") not in ("active","completed"):continue
        items=[]
        for m in milestone_state(g,day):
            for a in m.get("actions",[]):
                recorded=latest.get((gid,a["id"]))
                if not (recorded or (g.get("status","active")=="active" and not m.get("done") and a["eligible"])):
                    continue
                items.append({"id":a["id"],"title":a["title"],"milestone":m.get("title"),"progress":a.get("progress",0),
                    "completed":bool(a.get("done")),"eligible":bool(a["eligible"] and not m.get("done") and g.get("status","active")=="active"),
                    "due_date":m.get("due_date") or g.get("target_date"),"estimated_minutes":a.get("estimated_minutes")})
        if items:groups.append({"goal_id":gid,"title":g.get("title","Goal"),"actions":items})
    # Completed actions recorded today consume their known estimated time.
    spent=sum(a["estimated_minutes"] for g in groups for a in g["actions"]
              if a["completed"] and type(a.get("estimated_minutes")) is int and a["estimated_minutes"]>0)
    selected=[]
    used=0
    if budget is not None:
        candidates=portfolio(storage,uid,day)["prioritized_actions"]
        selected,used=allocate(candidates,max(0,budget-spent),day,allow_variants=False)
    chosen={(a["goal_id"],a["action_id"]) for a in selected}
    for group in groups:
        for a in group["actions"]:
            a["allocation_status"]=("recorded" if a["completed"] else
                "allocated" if (group["goal_id"],a["id"]) in chosen else
                "unallocated" if budget is None else "optional")
    return {"local_date":day.isoformat(),"goals":groups,
            "capacity":{"available_minutes":budget,"estimated_completed_minutes":spent,
                        "allocated_minutes":used,"basis":"goal time after routines"}}

def calendar_view(storage,uid,day,reference_day=None):
    """Read approved goal and routine records; never copy items or fabricate dates."""
    reference_day=reference_day or date.today()
    iso=day.isoformat()
    events={}
    for row in scoped(storage,uid,EXECUTION):
        e=row["data"]
        if e.get("local_date")==iso:
            k=(e.get("goal_id"),e.get("action_id"))
            if k not in events or e.get("recorded_at",0)>events[k].get("recorded_at",0):
                events[k]=e
    historical=historical_actions(storage,uid,day,events)["goals"]
    recorded={(g["goal_id"],a["id"]):a for g in historical for a in g["actions"]}
    groups=[];milestones=[];seen=set()
    for row in scoped(storage,uid,GOAL):
        gid,g=row["key"],row["data"]
        if g.get("status","active") not in ("active","completed"):continue
        items=[]
        for m in milestone_state(g,day):
            if m.get("due_date") and iso<=m["due_date"]<=(day+timedelta(days=7)).isoformat():
                milestones.append({"goal_id":gid,"goal_title":g.get("title"),"id":m["id"],"title":m["title"],"date":m["due_date"],"completed":bool(m.get("done"))})
            for action in m.get("actions",[]):
                aid=action["id"];key=(gid,aid);scheduled=action.get("scheduled_date")
                event=recorded.get(key)
                current=day==reference_day
                applicable=scheduled==iso or (current and not action.get("done") and (not scheduled or scheduled<iso))
                if not event and not applicable:continue
                if not event and not scheduled and not action["eligible"]:continue
                seen.add(key)
                items.append({"id":aid,"title":action["title"],"milestone":m["title"],
                    "scheduled_date":scheduled,"due_date":m.get("due_date"),"completed":bool(event["completed"] if event else (action.get("done") and current)),
                    "progress":event["progress"] if event else (action.get("progress",0) if current else 0),
                    "eligible":bool(current and action["eligible"] and not m.get("done") and g.get("status","active")=="active"),
                    "overdue":bool(current and scheduled and scheduled<iso and not action.get("done"))})
        if items:groups.append({"goal_id":gid,"title":g.get("title","Goal"),"actions":items})
    for old in historical:
        remaining=[a for a in old["actions"] if (old["goal_id"],a["id"]) not in seen]
        if remaining:groups.append({**old,"actions":remaining})
    checks={r["key"]:r["data"] for r in scoped(storage,uid,"dashboard_routine_checkoff") if r["data"].get("local_date")==iso}
    routines=[]
    codes=("MON","TUE","WED","THU","FRI","SAT","SUN")
    for row in scoped(storage,uid,"dashboard_daily_routine"):
        rid,routine=row["key"],row["data"]
        rule=routine.get("recurrence_rule") or "DAILY";start=routine.get("start_date")
        applicable=(not start or start<=iso) and (rule=="DAILY" or rule=="WEEKDAYS" and day.weekday()<5 or rule=="WEEKENDS" and day.weekday()>=5 or codes[day.weekday()] in rule.split(","))
        steps=[]
        for step in routine.get("steps",[]):
            event=checks.get(f"{rid}:{iso}:{step['id']}")
            if applicable or event:steps.append({"id":step["id"],"text":step["text"],"completed":bool(event and event.get("completed")),"recorded":event is not None})
        if steps:routines.append({"id":rid,"name":routine.get("name","Routine"),"recurrence_rule":rule,"steps":steps})
    return {"local_date":iso,"routines":routines,"goals":groups,"milestones":sorted(milestones,key=lambda m:m["date"])}

class CapacityInput(BaseModel):
    local_date:date
    minutes:int=Field(ge=0,le=1440)

class Execution(BaseModel):
    progress:int=Field(ge=0,le=100)
    local_date:date
    request_id:str=Field(min_length=8,max_length=100)
    note:str=Field(default="",max_length=3000)

def install_daily_execution(router,storage,member,protect):
    @router.get("/api/achievement/daily-checkoff")
    def get_daily(req:Request,local_date:date,history:bool=False):
        return daily_actions(storage,member(req),local_date,history=history)

    @router.get("/api/achievement/calendar")
    def calendar(req:Request,local_date:date,reference_date:date|None=None):
        now=date.today()
        reference=reference_date if reference_date and abs((reference_date-now).days)<=1 else now
        return calendar_view(storage,member(req),local_date,reference)

    @router.put("/api/achievement/daily-checkoff/capacity")
    def set_capacity(p:CapacityInput,req:Request):
        uid=member(req);protect(req)
        if abs((p.local_date-date.today()).days)>1:
            raise HTTPException(422,"Choose today's local date.")
        with transaction(storage,uid) as tx:
            tx.put(CAPACITY,p.local_date.isoformat(),{"scope":"mainstream","minutes":p.minutes})
        return daily_actions(storage,uid,p.local_date)

    @router.post("/api/achievement/daily-checkoff/{aid}")
    def check_action(aid:str,p:Execution,req:Request):
        uid=member(req);protect(req)
        if abs((p.local_date-date.today()).days)>1:
            raise HTTPException(422,"Choose today's local date.")
        # Only current eligible actions (or today's previously completed actions for a retry).
        available=next((a for g in calendar_view(storage,uid,p.local_date,p.local_date)["goals"] for a in g["actions"] if a["id"]==aid),None)
        if not available:raise HTTPException(404,"Action is not available for today's Check-Off.")
        if not available["eligible"]:
            if available["completed"] and p.progress==100:return {"saved":True,"already_saved":True}
            raise HTTPException(409,"Action is no longer eligible.")
        return update_action(storage,uid,aid,{"progress":p.progress,"request_id":p.request_id,"note":p.note},
                             execution_day=p.local_date.isoformat())
