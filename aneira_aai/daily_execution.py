"""Daily Check-Off reads and writes the original approved goal actions, not copied routines."""
from datetime import date, timedelta, datetime, timezone
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field
from .achievement_progress import scoped, milestone_state, GOAL
from .achievement_mutations import update_action

EXECUTION="dashboard_goal_achievement_execution"

def daily_actions(storage,uid,day):
    events=scoped(storage,uid,EXECUTION)
    latest={}
    for row in events:
        e=row["data"]
        if e.get("local_date")==day.isoformat():
            key=(e.get("goal_id"),e.get("action_id"))
            if key not in latest or e.get("recorded_at",0)>latest[key].get("recorded_at",0):
                latest[key]=e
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
    return {"local_date":day.isoformat(),"goals":groups}

class Execution(BaseModel):
    progress:int=Field(ge=0,le=100)
    local_date:date
    request_id:str=Field(min_length=8,max_length=100)
    note:str=Field(default="",max_length=3000)

def install_daily_execution(router,storage,member,protect):
    @router.get("/api/achievement/daily-checkoff")
    def get_daily(req:Request,local_date:date):
        return daily_actions(storage,member(req),local_date)

    @router.post("/api/achievement/daily-checkoff/{aid}")
    def check_action(aid:str,p:Execution,req:Request):
        uid=member(req);protect(req)
        if abs((p.local_date-date.today()).days)>1:
            raise HTTPException(422,"Choose today's local date.")
        # Only current eligible actions (or today's previously completed actions for a retry).
        available=next((a for g in daily_actions(storage,uid,p.local_date)["goals"] for a in g["actions"] if a["id"]==aid),None)
        if not available:raise HTTPException(404,"Action is not available for today's Check-Off.")
        if not available["eligible"]:
            if available["completed"] and p.progress==100:return {"saved":True,"already_saved":True}
            raise HTTPException(409,"Action is no longer eligible.")
        return update_action(storage,uid,aid,{"progress":p.progress,"request_id":p.request_id,"note":p.note},
                             execution_day=p.local_date.isoformat())
