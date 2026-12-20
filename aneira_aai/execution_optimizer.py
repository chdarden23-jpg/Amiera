"""Deterministic, bounded daily allocation. No generated assumptions or writes."""
from datetime import date

def rank(candidate, today):
    try:
        days = (date.fromisoformat(candidate.get("due_date") or "9999-12-31") - today).days
    except (ValueError, TypeError):
        days = 365000
    priority = max(1, min(5, int(candidate.get("goal_priority") or 3)))
    unlocks = max(0, int(candidate.get("unlocks_actions") or 0))
    urgency = 20 if days <= 0 else max(0, 14-days)
    return days, priority, unlocks, urgency

def ordered(candidates, today):
    return sorted(candidates, key=lambda c: (rank(c,today)[0], -rank(c,today)[1],
                                               -rank(c,today)[2], c["action_id"]))

def allocate(candidates, minutes, today, *, allow_variants=True):
    """Multiple-choice knapsack, prioritizing deadline-critical work before weighted value.
    Exactly one option per canonical action; unknown duration is never treated as zero.
    """
    if type(minutes) is not int or not 0 <= minutes <= 1440:
        raise ValueError("Available minutes must be 0–1440.")
    if not minutes:
        return [], 0
    # Score tuple: urgent full-action count, total weighted contribution, full action count.
    # Persistent path nodes avoid copying every selected-action list for every state.
    states = {0: ((0,0,0), None)}
    seen = set()
    for c in ordered(candidates, today):
        key=(c["goal_id"],c["action_id"])
        if key in seen:
            continue
        seen.add(key)
        days, priority, unlocks, urgency = rank(c,today)
        weight=priority*10+urgency*3+unlocks*4
        options=[]
        n=c.get("duration_minutes")
        if type(n) is int and 0<n<=minutes:
            options.append((n,(int(days<=0),weight,1),c))
        if allow_variants:
            for v in c.get("variants",[]):
                n=v.get("estimated_minutes")
                if type(n) is int and 0<n<=minutes:
                    options.append((n,(0,max(1,weight//3),0),
                        {**c,"title":v["title"],"duration_minutes":n,"variant":True,
                         "reason":"Member-approved alternative; full action remains incomplete."}))
        if not options:
            continue
        updated=states.copy()
        for spent,(score,path) in states.items():
            for n,value,option in options:
                cost=spent+n
                if cost>minutes:
                    continue
                total=tuple(a+b for a,b in zip(score,value))
                if cost not in updated or total>updated[cost][0]:
                    updated[cost]=(total,(option,path))
        states=updated
    used=max(states,key=lambda n:(states[n][0],n))
    path=states[used][1]
    selected=[]
    while path is not None:
        option,path=path
        selected.append(option)
    return list(reversed(selected)),used
