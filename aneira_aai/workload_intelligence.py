"""Evidence-bounded workload and critical-path calculations for structured plans."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_FLOOR
from calendar import monthrange
import re

_QTY=r"(\d[\d,]*(?:\.\d+)?|one)"
_SCALE=r"(thousand|million|billion|trillion|k|m|b|t)?"
_TIME=r"(hours?|days?|weeks?|months?|years?)"
_MULT={"":1,"k":1000,"thousand":1000,"m":1000000,"million":1000000,
       "b":1000000000,"billion":1000000000,"t":1000000000000,"trillion":1000000000000}
_COUNT=r"(subscribers|customers|users|sales|signups|sign-ups|orders|applications|languages|words|credits|rooms|books|chapters|courses|projects|tasks|certifications|units)"
_DEADLINE=r".{0,60}?\b(?:within|in|over|during)\s+(?:the\s+)?(?:next\s+)?"
def amount(value, scale=""):
    return Decimal("1" if value.lower()=="one" else value.replace(",","")) * _MULT[(scale or "").lower()]

def horizon(value, unit, today):
    n=amount(value)
    u=unit.lower().rstrip("s")
    if n<=0:
        return None,None
    if u in ("hour","day","week"):
        days=n*{"hour":Decimal(1)/24,"day":Decimal(1),"week":Decimal(7)}[u]
        return days,None
    # Months and years are calendar quantities, not fixed 30/365-day claims.
    if today is None or n!=int(n):
        return None,None
    offset=int(n)*(12 if u=="year" else 1)
    if offset>120000:
        return None,None
    y,m=divmod(today.year*12+today.month-1+offset,12)
    if not 1<=y<=9999:
        return None,None
    end=date(y,m+1,min(today.day,monthrange(y,m+1)[1]))
    return Decimal((end-today).days),end.isoformat()

def explicit_objectives(goal, today):
    """Extract high-confidence quantitative objectives from original member wording.
    Other facts stay in the original receipt and are handled by semantic review.
    """
    found=[]
    count=re.compile(r"(?i)\b"+_QTY+r"\s*"+_SCALE+r"\s+"+_COUNT+r"\b"+_DEADLINE+_QTY+r"\s*"+_TIME+r"\b")
    money=re.compile(r"(?i)\b(?:earn|generate|make|save|raise|reach)\s+\$\s*"+_QTY+r"\s*"+_SCALE+_DEADLINE+_QTY+r"\s*"+_TIME+r"\b")
    matches=[(m,False) for m in count.finditer(goal)]+[(m,True) for m in money.finditer(goal)]
    for m,is_money in matches:
        g=m.groups()
        q=amount(g[0],g[1])
        unit="USD" if is_money else g[2].lower()
        n,u=g[-2:]
        days,end=horizon(n,u,today)
        if q<=0:
            continue
        found.append({"stated_target":str(q),"unit":unit,"days":int(days) if days is not None and days==int(days) else str(days) if days is not None else None,
                      "daily_rate_if_incremental_or_zero_baseline":str((q/days).quantize(Decimal("0.01"))) if days else None,
                      "calendar_deadline":end,"source_text":m.group(0),
                      "condition":"If target is incremental or starting count is zero; otherwise use remaining target minus verified baseline."})
    return found

def explicit_daily_minutes(goal, answers):
    text="\n".join([goal]+[v.split("\nMember answer: ",1)[-1] for v in answers.values()])
    pattern=r"(?i)\b(?:with|have|allow|allocate|devote|available(?:\s+for)?|can\s+spend|can\s+commit|can\s+study|can\s+work)\s+(?:only\s+|up\s+to\s+)?(\d+(?:\.\d+)?)\s*(hours?|hrs?|minutes?|mins?)\s*(?:/\s*day\b|per\s+day\b|a\s+day\b|each\s+day\b|daily\b)"
    values=set()
    for n,u in re.findall(pattern,text):
        v=Decimal(n)*(60 if u.lower().startswith(("h","hr")) else 1)
        if 0<=v<=1440 and v==int(v):
            values.add(int(v))
    # Conflicting explicit values need clarification; never select one arbitrarily.
    return next(iter(values)) if len(values)==1 else None

def assess_workload(plan, today, available_minutes=None):
    """Known-work lower bounds, DAG critical path, and milestone deadline gaps.
    Missing estimates/recurrence and unknown capacity remain explicit unknowns.
    A lower-bound gap proves infeasibility under the stated estimates, not a new goal.
    """
    target=plan.get("target_date")
    deadline=date.fromisoformat(target) if target else None
    actions={}
    prereq={}
    unknown=[]
    for m in plan.get("milestones",[]):
        mid=m["id"]; gate="gate:"+mid; end="end:"+mid
        prereq[gate]=["end:"+x for x in m.get("depends_on",[])]
        prereq[end]=[gate]
        actions[gate]=actions[end]=0
        for a in m.get("actions",[]):
            aid="action:"+a["id"]
            n=a.get("estimated_minutes")
            recurring=bool(re.search(r"(?i)\b(?:every day|daily|each day|per day|every week|weekly|each week|per week|every month|monthly)\b",a.get("title","")))
            if type(n) is not int or n<=0 or recurring:
                unknown.append(a["id"])
                actions[aid]=0
            else:
                actions[aid]=n
            prereq[aid]=[gate]+["action:"+x for x in a.get("depends_on",[])]
            prereq[end].append(aid)
    cache={}
    visiting=set()
    def longest(node):
        if node in cache:return cache[node]
        if node in visiting:raise ValueError("Dependency cycle")
        visiting.add(node)
        val=actions[node]+max((longest(x) for x in prereq[node]),default=0)
        visiting.remove(node);cache[node]=val
        return val
    total=sum(actions.values())
    critical=max((longest(x) for x in actions),default=0)
    # Deadline dates are inclusive; the user may work on the current and final day.
    days=max(0,(deadline-today).days+1) if deadline else None
    capacity=days*available_minutes if days is not None and available_minutes is not None else None
    gap=max(0,total-capacity) if capacity is not None else None
    milestone_gaps=[]
    def ancestors(node):
        seen=set(); pending=[node]
        while pending:
            x=pending.pop()
            if x not in seen:
                seen.add(x);pending.extend(prereq[x])
        return seen
    if available_minutes is not None:
        for m in plan.get("milestones",[]):
            if not m.get("due_date"):continue
            due=date.fromisoformat(m["due_date"])
            need=sum(actions[x] for x in ancestors("end:"+m["id"]))
            cap=max(0,(due-today).days+1)*available_minutes
            if need>cap:
                milestone_gaps.append({"milestone_id":m["id"],"minimum_gap_minutes":need-cap})
    status="gap" if (gap and gap>0) or milestone_gaps else "incomplete_estimates" if unknown else "capacity_unknown" if capacity is None else "within_known_effort"
    return {"status":status,"known_effort_minutes":total,"critical_path_effort_minutes":critical,
            "daily_available_minutes":available_minutes,"calendar_days_inclusive":days,
            "maximum_available_minutes":capacity,"minimum_gap_minutes":gap,
            "unknown_or_recurring_action_ids":unknown,"milestone_gaps":milestone_gaps,
            "basis":"Known active effort only. Recurrence, external waiting and resource constraints not established by this calculation."}
