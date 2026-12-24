"""Achievement portfolio intelligence computed directly from canonical records.

All outcomes, execution and forecasts remain distinct. Read-through calculations
avoid an independent checkoff database or stale materialized counters.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING
import math

from .core import metric_progress, forecast_outcome, decimal, build_snapshot

GOAL="dashboard_goal"
ROUTINE="dashboard_daily_routine"
CHECKOFF="dashboard_routine_checkoff"
CHECKIN="dashboard_checkin"
LOG="dashboard_goal_update"
MEASUREMENT="dashboard_goal_aai_measurement"
BARRIER="dashboard_goal_aai_barrier"
DECISION="dashboard_goal_aai_decision"
VERSION="dashboard_goal_aai_version"
HISTORY="dashboard_goal_achievement_history"
REVIEW="dashboard_goal_achievement_review"


def scoped(storage, uid, kind):
    return [r for r in storage.list_records(uid,kind)
            if r.get("key") and r.get("data",{}).get("scope","mainstream")=="mainstream"]


def parse_day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def milestone_state(goal, today):
    steps = [m for m in goal.get("steps",[]) if isinstance(m,dict) and m.get("id")]
    done = {m["id"] for m in steps if m.get("done")}
    actions = {a["id"]:a for m in steps for a in m.get("actions",[]) if a.get("id")}
    completed_actions = {k for k,a in actions.items() if a.get("done")}
    old_deps=(goal.get("aai") or {}).get("dependencies",{})
    result=[]
    for m in steps:
        deps=m.get("depends_on",old_deps.get(m["id"],[]))
        blocked=not set(deps)<=done
        deadline=parse_day(m.get("due_date"))
        detail=[]
        for a in m.get("actions",[]):
            available=not blocked and set(a.get("depends_on",[]))<=completed_actions and not a.get("done")
            detail.append({**a,"eligible":available,
                           "unmet_dependencies":[d for d in a.get("depends_on",[]) if d not in completed_actions]})
        fractions=[max(0,min(100,float(a.get("progress",100 if a.get("done") else 0)))) for a in detail]
        execution=100 if m.get("done") else sum(fractions)/len(fractions) if fractions else 0
        result.append({**m,"actions":detail,"eligible":not blocked and not m.get("done"),
                       "blocked":blocked,"overdue":bool(deadline and deadline<today and not m.get("done")),
                       "execution_percent":execution,"remaining_actions":sum(not a.get("done") for a in detail)})
    return result


def metric_state(goal, observations, today):
    plan=goal.get("achievement_plan") or {}
    config=goal.get("aai") or {}
    metrics=plan.get("measurements") or ([{"id":"primary","name":"Measured outcome",
                "kind":config["metric_type"],"baseline":config.get("baseline"),
                "target":config.get("target"),"unit":config.get("unit","")}]
                if config.get("metric_type") not in (None,"milestones","exploratory") else [])
    primary=config.get("primary_metric_id") or "primary"
    reports=[]
    for m in metrics:
        obs=[o for o in observations if (o.get("metric_id") or primary)==m["id"]
             and (d:=parse_day(o.get("local_date"))) is not None and d<=today]
        obs.sort(key=lambda o:(o["local_date"],str(o.get("recorded_at",""))))
        kind=m["kind"]
        last=obs[-1].get("value") if obs else None
        b,t,c=map(decimal,(m.get("baseline"),m.get("target"),last))
        numeric_kind=kind if kind in ("increase","decrease","frequency","duration","quality","binary") else None
        result=metric_progress(numeric_kind,b,t,c) if numeric_kind else {"status":"qualitative","raw_percent":None,"display_percent":None}
        boundary=kind=="boundary" and m.get("boundary_direction") in ("minimum","maximum")
        if boundary:
            met=None if c is None or t is None else (c<=t if m["boundary_direction"]=="maximum" else c>=t)
            result={"status":"not_measured" if met is None else "within_boundary" if met else "outside_boundary","raw_percent":None,"display_percent":None,"boundary_met":met}
        elif numeric_kind is None and kind in ("consistency","maintenance","boundary") and t is not None and c is not None:
            result=metric_progress("increase",b,t,c) if b is not None and t>b else result
        remaining=None
        if not boundary and t is not None and c is not None:
            remaining=max(Decimal(0),c-t if kind=="decrease" else t-c)
        forecast=forecast_outcome(numeric_kind,t,[{"date":o["local_date"],"value":o["value"]} for o in obs],today) if numeric_kind else {"status":"not_numeric"}
        deadline=parse_day(goal.get("target_date"))
        weeks=Decimal((deadline-today).days)/Decimal(7) if deadline and deadline>today else None
        required=remaining/weeks if remaining is not None and weeks else None
        reports.append({**m,"current":last,"observation_count":len(obs),"observations":obs,
                        "progress":result,"remaining":str(remaining) if remaining is not None else None,
                        "required_weekly_rate":str(required) if required is not None else None,
                        "forecast":forecast})
    return reports


def feasibility_scenario(metric, today, deadline, weekly_capacity):
    cap=decimal(weekly_capacity)
    if cap is None or cap<0:
        raise ValueError("Weekly capacity must be a nonnegative amount.")
    end=parse_day(deadline)
    if end is None or end<=today:
        raise ValueError("Scenario date must be in the future.")
    remaining=decimal(metric.get("remaining"))
    if remaining is None:
        return {"status":"insufficient_observations"}
    weeks=Decimal((end-today).days)/Decimal(7)
    gap=max(Decimal(0),remaining-weeks*cap)
    duration=(remaining/cap).to_integral_value(rounding=ROUND_CEILING) if cap else None
    return {"status":"calculated","remaining":str(remaining),"weekly_capacity":str(cap),
            "required_weekly_rate":str(remaining/weeks),"feasibility_gap":str(gap),
            "weeks_needed":int(duration) if duration is not None and duration<=5200 else None,
            "projected_completion":(today+timedelta(weeks=int(duration))).isoformat() if duration is not None and duration<=5200 else None}


def portfolio(storage, uid, today, available_minutes=None):
    goals=scoped(storage,uid,GOAL)
    routines=scoped(storage,uid,ROUTINE)
    checkoffs=scoped(storage,uid,CHECKOFF)
    checks=scoped(storage,uid,CHECKIN)
    logs=scoped(storage,uid,LOG)
    measurements=scoped(storage,uid,MEASUREMENT)
    barriers=scoped(storage,uid,BARRIER)
    decisions=scoped(storage,uid,DECISION)
    hist=scoped(storage,uid,HISTORY)
    routine_ids={r["key"]:r["data"] for r in routines}
    linked=defaultdict(list)
    for row in goals:
        if row["data"].get("status")=="active":
            for rid in row["data"].get("linked_routine_ids") or ([row["data"]["routine_id"]] if row["data"].get("routine_id") else []):
                if rid in routine_ids:linked[rid].append(row["key"])
    # Preserve legacy metric projections, never mix observations from separate metrics.
    primary_by_goal={g["key"]:(g["data"].get("aai") or {}).get("primary_metric_id") for g in goals}
    primary_rows=[r for r in measurements if not r["data"].get("metric_id") or
                  r["data"].get("metric_id")==primary_by_goal.get(r["data"].get("goal_id"))]
    base=build_snapshot(goals=goals,routines=routines,checkoffs=checkoffs,checkins=[],logs=logs,
                        measurements=primary_rows,barriers=barriers,decisions=decisions,
                        today=today,available_minutes=available_minutes)
    legacy={g["goal_id"]:g for g in base.get("goals",[])}
    reports=[]; candidates=[]; graph=[]
    for row in goals:
        gid,g=row["key"],row["data"]
        steps=milestone_state(g,today)
        obs=[r["data"] for r in measurements if r["data"].get("goal_id")==gid]
        metrics=metric_state(g,obs,today)
        b=[{**r["data"],"id":r["key"]} for r in barriers if r["data"].get("goal_id")==gid]
        active_barriers=[r for r in b if not r.get("resolved_at")]
        routine_links=[rid for rid in (g.get("linked_routine_ids") or ([g["routine_id"]] if g.get("routine_id") else [])) if rid in routine_ids]
        allowed_checkins=checks if (g.get("achievement_plan") or {}).get("checkin_opt_in") else []
        allowed_fields=("local_date","entry_date","energy","energy_level","stress","stress_level","clarity","clarity_level","sleep_hours","physical_well_being")
        relevant=[{k:v for k,v in r["data"].items() if k in allowed_fields} for r in allowed_checkins]
        current=next((r for r in relevant if parse_day(r.get("local_date") or r.get("entry_date"))==today),None)
        low=bool(current and any(decimal(current.get(k)) is not None and
                (decimal(current[k])>=8 if k in ("stress","stress_level") else decimal(current[k])<=3)
                for k in ("stress","stress_level","energy","energy_level","clarity","clarity_level")))
        # Checkoff identity is canonical (routine, step, local date), never copied into goal logs.
        check_keys={(r["data"].get("routine_id"),r["data"].get("step_id"),r["data"].get("local_date"))
                    for r in checkoffs if r["data"].get("completed") and r["data"].get("routine_id") in routine_links
                    and parse_day(r["data"].get("local_date")) and parse_day(r["data"].get("local_date"))<=today}
        execution_days=sorted({k[2] for k in check_keys})
        routine_execution=[]
        for rid in routine_links:
            ids={s.get("id") for s in routine_ids[rid].get("steps",[]) if s.get("id")}
            done_today={k[1] for k in check_keys if k[0]==rid and k[2]==today.isoformat()} & ids
            routine_execution.append({"id":rid,"name":routine_ids[rid].get("name"),"completed_today":len(done_today),"total_steps":len(ids),
                                      "partial_today":bool(done_today and done_today!=ids)})

        actionable=[]
        for m in steps:
            graph.append({"from":gid,"to":m["id"],"relationship":"contains_milestone"})
            graph.extend({"from":d,"to":m["id"],"relationship":"prerequisite"} for d in m.get("depends_on",[]))
            for a in m.get("actions",[]):
                graph.append({"from":m["id"],"to":a["id"],"relationship":"contains_action"})
                graph.extend({"from":d,"to":a["id"],"relationship":"prerequisite"} for d in a.get("depends_on",[]))
                if a["eligible"]:
                    duration=a.get("estimated_minutes")
                    impact=sum(a["id"] in other.get("depends_on",[]) for ms in steps for other in ms.get("actions",[]))
                    candidate={"goal_id":gid,"action_id":a["id"],"title":a["title"],"milestone_id":m["id"],
                               "duration_minutes":duration,"variants":a.get("variants",[]),"unlocks_actions":impact,"goal_priority":g.get("priority",3),
                               "due_date":m.get("due_date") or g.get("target_date"),
                               "reason":"Prerequisites are complete; this action advances an unfinished milestone."}
                    actionable.append(candidate)
        for rid in routine_links:graph.append({"from":rid,"to":gid,"relationship":"supports_goal"})
        for metric in metrics:graph.append({"from":metric["id"],"to":gid,"relationship":"measures_outcome"})
        if g.get("status")=="active":candidates.extend(actionable)
        legacy_goal=legacy.get(gid,{})
        notes=list(legacy_goal.get("recommendations",[]))
        if low:
            notes.append({"kind":"readiness","title":"Choose an action that fits your available capacity.",
                          "reason":"Your authorized Check-In indicates low energy, low clarity or high stress; no goal was changed."})
        if active_barriers:
            repeated=Counter(x.get("code","other") for x in active_barriers)
            notes.append({"kind":"barriers","title":"Resolve recorded barriers before adding workload.",
                          "reason":", ".join(f"{k}: {v}" for k,v in repeated.items())})
        complete=sum(bool(m.get("done")) for m in steps)
        weights=[decimal(m.get("weight") or (g.get("aai") or {}).get("weights",{}).get(m["id"]) or 1) or Decimal(1) for m in steps]
        weights=[w if w>0 else Decimal(1) for w in weights]
        weighted_execution=float(sum((w*Decimal(str(m["execution_percent"])) for w,m in zip(weights,steps)),Decimal(0))/sum(weights)) if weights else None
        reports.append({"goal_id":gid,"title":g.get("title"),"status":g.get("status","active"),
                        "goal":g,"milestones":steps,"metrics":metrics,"milestones_completed":complete,
                        "milestones_total":len(steps),"execution_percent":weighted_execution,
                        "next_milestone":next((m for m in steps if m["eligible"]),None),
                        "eligible_actions":actionable,"recommendations":notes,"barriers":b,
                        "routine_steps_completed":len(check_keys),"routine_execution_days":execution_days,"routine_execution_today":routine_execution,
                        "linked_routines":[{"id":rid,"name":routine_ids[rid].get("name"),"shared_goal_count":len(linked[rid])} for rid in routine_links],
                        "checkin_context_available":bool(current),"forecast":legacy_goal.get("forecast"),
                        "divergence":legacy_goal.get("divergence"),"weekly_review":legacy_goal.get("weekly_review")})
    # Priority uses actual member priority, due dates and downstream dependencies.
    candidates.sort(key=lambda a:(-int(a["goal_priority"] or 3),a["due_date"] or "9999-12-31",-a["unlocks_actions"],a["action_id"]))
    selected=[]; used=0
    if available_minutes is not None:
        for a in candidates:
            mins=a["duration_minutes"]
            remaining=available_minutes-used
            if isinstance(mins,int) and 0<mins<=remaining:
                selected.append(a);used+=mins
            elif remaining>0:
                variants=[v for v in a.get("variants",[]) if isinstance(v.get("estimated_minutes"),int) and 0<v["estimated_minutes"]<=remaining]
                if variants:
                    v=max(variants,key=lambda x:x["estimated_minutes"])
                    selected.append({**a,"title":v["title"],"duration_minutes":v["estimated_minutes"],"variant":True,"reason":"Member-approved alternative fits available time; full action remains incomplete until verified."});used+=v["estimated_minutes"]
    current=next((r for r in sorted(reports,key=lambda r:(-int(r["goal"].get("priority") or 3),r["goal"].get("target_date") or "9999-12-31")) if r["status"]=="active"),None)
    return {"date":today.isoformat(),"goals":reports,"graph":graph,"prioritized_actions":candidates,
            "capacity_allocation":{"available_minutes":available_minutes,"allocated_minutes":used,"actions":selected},
            "shared_routines":[{"id":rid,"name":routine_ids[rid].get("name"),"goals":ids} for rid,ids in linked.items() if len(ids)>1],
            "workspace":{"current_goal":{"id":current["goal_id"],"title":current["title"]} if current else None,
                         "next_milestone":current["next_milestone"] if current else None,
                         "recommendation":current["recommendations"][0] if current and current["recommendations"] else None},
            "history":[r["data"] for r in hist]}
