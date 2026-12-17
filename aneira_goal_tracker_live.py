"""Mainstream ANEIRA Goal Tracker, using the existing encrypted ANEIRA store."""
from dataclasses import asdict
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
import time
import uuid
from typing import Literal
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field
from aneira_goal_engine import (
    AneiraGoalEngine, CheckInSignal, DailyGoalLog, Goal, GoalStatus, GoalType,
    LogStatus, MilestoneStep, RoutineLinkEvent, generate_pattern_report,
)

GOAL = 'dashboard_goal'
UPDATE = 'dashboard_goal_update'
ROUTINE = 'dashboard_daily_routine'
CHECKOFF = 'dashboard_routine_checkoff'
CHECKIN = 'dashboard_checkin'
SCOPE = 'mainstream'
HERE = Path(__file__).with_name('goal_program')


class GoalForm(BaseModel):
    title: str = Field(min_length=1, max_length=260)
    category: str = Field(default='', max_length=160)
    goal_type: GoalType = GoalType.MILESTONE
    status: GoalStatus | Literal["paused"] = GoalStatus.ACTIVE
    description: str = Field(default='', max_length=4000)
    full_step_label: str = Field(default='', max_length=260)
    low_capacity_step_label: str = Field(default='', max_length=260)
    if_then_rule: str = Field(default='', max_length=3000)
    target_date: date | None = None
    checkpoint_date: date | None = None
    weekly_target_days: int = Field(default=4, ge=1, le=7)
    linked_routine_ids: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)


class DailyAction(BaseModel):
    date: date
    status: LogStatus | None = None
    step_id: str | None = None
    done: bool = True
    note: str = Field(default='', max_length=3000)


def _scoped(rows):
    return [r for r in rows if r['data'].get('scope', SCOPE) == SCOPE]


def _day(obj, fallback=''):
    for key in ('entry_date', 'local_date', 'day'):
        if obj.get(key):
            try:
                return date.fromisoformat(str(obj[key])[:10]).isoformat()
            except ValueError:
                pass
    stamp = obj.get('timestamp') or obj.get('completed_at') or obj.get('created_at')
    if stamp:
        return (datetime.fromtimestamp(float(stamp), timezone.utc)-timedelta(minutes=int(obj.get('timezone_offset') or 0))).date().isoformat()
    return fallback


def _routine_ids(obj):
    return list(dict.fromkeys(obj.get('linked_routine_ids') or ([obj['routine_id']] if obj.get('routine_id') else [])))


def _goal(r):
    v = r['data']
    status = v.get('status', 'active')
    try:
        mode = GoalStatus(status)
    except ValueError:
        mode = GoalStatus.SOMEDAY
    kind = v.get('goal_type')
    if kind not in {k.value for k in GoalType}:
        kind = 'milestone'
    return Goal(
        goal_id=r['key'], title=v.get('title',''), category=v.get('category',''),
        goal_type=GoalType(kind), status=mode, linked_routine_ids=_routine_ids(v),
        full_step_label=v.get('full_step_label') or '',
        low_capacity_step_label=v.get('low_capacity_step_label') or v.get('fallback') or '',
        weekly_target_days=int(v.get('weekly_target_days') or 4),
        milestones=[MilestoneStep(str(s['id']),s.get('title',''),bool(s.get('done')),
                     _day(s) or None) for s in v.get('steps',[]) if s.get('id')],
        created_date=_day(v),
    )


def _checkin(row):
    v=row['data']
    aliases={
      'energy_level':('energy','energy_level'), 'stress_level':('stress','stress_level'),
      'clarity_level':('clarity','clarity_level'), 'physical_well_being':('physical','physical_well_being'),
      'sleep_hours':('sleep_hours',),
    }
    values={k:next((v[n] for n in names if v.get(n) is not None),None) for k,names in aliases.items()}
    return CheckInSignal(_day(v, _day({'entry_date':row.get('key')})), **values,
        moods=v.get('feelings') or v.get('moods') or ([v['feeling']] if v.get('feeling') else []))


def _engine(store,uid,today,rows,routines):
    goals=[_goal(r) for r in rows]
    engine=AneiraGoalEngine(goals)
    for g in goals:
        for m in g.milestones:
            if m.completed and m.completed_date:
                engine.log_goal_day(g.goal_id,m.completed_date,LogStatus.COMPLETED,source='milestone')
    for r in reversed(_scoped(store.list_records(uid,UPDATE))):
        v=r['data']; gid=v.get('goal_id')
        day=_day(v)
        if gid not in engine.goals or not day:continue
        status=v.get('goal_log_status') or ('completed' if v.get('moved') or v.get('progress')==100 else None)
        if status in {s.value for s in LogStatus}:
            engine.log_goal_day(gid,day,LogStatus(status),source=v.get('source','manual'),note=v.get('note',''))
    required={r['key']:{str(s['id']) for s in r['data'].get('steps',[]) if s.get('id')} for r in routines}
    done={}
    for r in _scoped(store.list_records(uid,CHECKOFF)):
        c=r['data']; day=_day(c); rid=c.get('routine_id')
        if rid in required and day and c.get('completed'):
            key=(rid,day); entry=done.setdefault(key,{'steps':set(),'low':False})
            entry['steps'].add(str(c.get('step_id')));entry['low']|=bool(c.get('used_low_capacity',False))
    for (rid,day),entry in sorted(done.items(),key=lambda item:item[0][1]):
        if required[rid] and required[rid]<=entry['steps']:
            engine.sync_routine_completion(RoutineLinkEvent(rid,day,True,entry['low']))
    return engine


def _route_lists(router, seen=None):
    seen=set() if seen is None else seen
    if id(router) in seen:return
    seen.add(id(router))
    yield router.routes
    for route in tuple(router.routes):
        outer=getattr(route,'original_router',None)
        if outer is not None:yield from _route_lists(outer,seen)


def install(app,storage,membership):
    from dashboard.router import user_id, protect
    routes=list(_route_lists(app.router))
    target=[(ls,r) for ls in routes for r in ls if getattr(r,'path',None)=='/goals' and 'GET' in (getattr(r,'methods',None) or ())]
    dv=[r for ls in routes for r in ls if getattr(r,'path',None)=='/dv-hub/goals']
    if len(target)!=1 or len(dv)!=1 or not all(callable(getattr(storage,k,None)) for k in ('list_records','load','save')):
        raise RuntimeError('ANEIRA Goal Tracker: existing router/storage contract changed')
    router=APIRouter()

    def member(req):
        uid=user_id(req)
        if not membership.access(uid)['active']:
            raise HTTPException(403,'Active ANEIRA membership or valid invitation code required')
        return uid

    def record(uid,gid):
        value=storage.load(uid,GOAL,gid)
        if value is None or value.get('scope',SCOPE)!=SCOPE:raise HTTPException(404,'Goal not found')
        return value

    @router.get('/goals',include_in_schema=False)
    def page(req:Request):
        member(req)
        return RedirectResponse('/achievement-center',status_code=307)

    @router.get('/goals/approved-art/{asset}',include_in_schema=False)
    def original_routines_art(asset:str,req:Request):
        member(req)
        if asset not in ('banner','footer','lotus','manage','template','history'):
            raise HTTPException(404)
        from fastapi.responses import Response
        from aneira_aai.art import approved_routines_art
        return Response(approved_routines_art(asset),media_type='image/webp')

    @router.get('/goals/{asset}',include_in_schema=False)
    def static(asset:str,req:Request):
        member(req)
        if asset not in ('tracker.css','tracker.js','aai.css','aai.js','studio.css','studio.js','planner.js'):raise HTTPException(404)
        return FileResponse(HERE/asset,headers={'Cache-Control':'no-store'})

    @router.get('/api/goal-tracker')
    def snapshot(req:Request,local_date:date):
        uid=member(req); today=local_date.isoformat()
        rows=_scoped(storage.list_records(uid,GOAL)); routines=_scoped(storage.list_records(uid,ROUTINE))
        checks=[_checkin(r) for r in _scoped(storage.list_records(uid,CHECKIN))]
        current=next((c for c in checks if c.entry_date==today),None)
        machine=_engine(storage,uid,today,rows,routines)
        capacity,cards=machine.build_active_cards(today,current)
        presentations=[]
        for r in rows:
            g=machine.goals[r['key']]; raw=r['data']
            section='someday' if raw.get('status')=='paused' else g.status.value
            p,week=machine._calculate_progress(g,today)
            presentations.append({'id':g.goal_id,'section':section,'record':raw, 'goal_type':g.goal_type.value,
              'progress_percent':p,'week_hits':week,
              'strip':machine.build_visual_strip(g.goal_id,today),
              'status_label':'paused' if raw.get('status')=='paused' else section})
        return {'date':today,'capacity':asdict(capacity),'cards':[asdict(c) for c in cards],
            'goals':presentations,'routines':[{'id':r['key'],'name':r['data'].get('name','Routine')} for r in routines],
            'patterns':asdict(generate_pattern_report(list(machine.goals.values()),machine.logs,checks))}

    @router.post('/api/goal-tracker')
    def create(p:GoalForm,req:Request):
        return save(None,p,req)

    @router.put('/api/goal-tracker/{gid}')
    def edit(gid:str,p:GoalForm,req:Request):
        return save(gid,p,req)

    def save(gid,p,req):
        uid=member(req);protect(req)
        previous=record(uid,gid) if gid else {}
        if gid and (previous.get('achievement_plan') or {}).get('draft_id'):
            raise HTTPException(409,'Use Achievement Center to edit this structured plan.')
        gid=gid or uuid.uuid4().hex
        title=p.title.strip()
        if not title or any(not s.strip() for s in p.steps):raise HTTPException(422,'Enter a goal title and nonempty steps.')
        if any(len(s.strip())>260 for s in p.steps):raise HTTPException(422,'Steps are limited to 260 characters.')
        routines={r['key']:r['data'] for r in _scoped(storage.list_records(uid,ROUTINE))}
        new_ids=list(dict.fromkeys(p.linked_routine_ids))
        if any(x not in routines for x in new_ids):raise HTTPException(404,'Routine not found')
        existing=[_goal(r) for r in _scoped(storage.list_records(uid,GOAL)) if r['key']!=gid]
        machine=AneiraGoalEngine(existing)
        state,_=machine.add_goal(Goal(gid,title,p.category,p.goal_type,status=GoalStatus.SOMEDAY if p.status=="paused" else p.status))
        oldsteps=previous.get('steps',[])
        titles=[s.strip() for s in p.steps]
        unmatched=oldsteps.copy()
        retained=[]
        for step_title in titles:
            old=next((s for s in unmatched if s.get('title')==step_title),None)
            if old is not None:unmatched.remove(old)
            retained.append(old)
        steps=[]
        for step_title,old in zip(titles,retained):
            source=old or (unmatched.pop(0) if unmatched else {'id':uuid.uuid4().hex,'done':False,'completed_at':None})
            steps.append({**source,'title':step_title})
        now=time.time()
        obj={**previous,**p.model_dump(mode='json'),'title':title,'status':(p.status.value if isinstance(p.status,GoalStatus) else p.status),'steps':steps,
             'scope':SCOPE,'linked_routine_ids':new_ids,'routine_id':new_ids[0] if new_ids else None,
             'fallback':p.low_capacity_step_label,'created_at':previous.get('created_at') or now,'updated_at':now}
        if state.status==GoalStatus.COMPLETED:obj['completed_at']=previous.get('completed_at') or now
        storage.save(uid,GOAL,gid,obj)
        for rid in set(_routine_ids(previous))|set(new_ids):
            if rid not in routines:continue
            routine=routines[rid];links=routine.setdefault('links',{});ids=links.get('goal_ids',[])
            links['goal_ids']=list(dict.fromkeys(ids+[gid])) if rid in new_ids else [x for x in ids if x!=gid]
            storage.save(uid,ROUTINE,rid,routine)
        return {'id':gid,'goal':obj}

    @router.post('/api/goal-tracker/{gid}/log')
    def log(gid:str,p:DailyAction,req:Request):
        uid=member(req);protect(req);obj=record(uid,gid); today=p.date.isoformat(); now=time.time()
        machine=AneiraGoalEngine([_goal({'key':gid,'data':obj})])
        status=p.status
        source='manual'
        if p.step_id:
            if (obj.get('achievement_plan') or {}).get('draft_id'):
                raise HTTPException(409,'Use the Achievement Center milestone workspace to record verified completion.')
            step=next((s for s in obj.get('steps',[]) if s.get('id')==p.step_id),None)
            if step is None:raise HTTPException(404,'Goal step not found')
            if p.done:
                machine.complete_milestone(gid,p.step_id,today);status=LogStatus.COMPLETED;source='milestone'
            step.update(done=p.done,completed_at=now if p.done else None)
            obj['updated_at']=now
            if p.done: obj['last_progress_at']=now
            storage.save(uid,GOAL,gid,obj)
        if status is not None:
            lg=machine.log_goal_day(gid,today,status,source=source,note=p.note)
            key=uuid.uuid5(uuid.NAMESPACE_URL,'aneira-goal-log:'+gid+':'+today).hex
            storage.save(uid,UPDATE,key,{'scope':SCOPE,'goal_id':gid,'local_date':today,
              'goal_log_status':status.value,'source':lg.source,'moved':status in (LogStatus.COMPLETED,LogStatus.LOW_CAPACITY),
              'note':lg.note,'timestamp':now})
        return {'saved':True}

    @router.delete('/api/goal-tracker/{gid}')
    def delete_goal(gid: str, req: Request):
        """Delete only this member's verified mainstream goal and goal-owned evidence.

        The independent Daily Routine and Daily Check-In records are never erased.
        Auxiliary goal evidence is removed before the goal record, so retries can
        safely finish cleanup if an underlying store operation fails.
        """
        uid=member(req)
        protect(req)
        saved=record(uid,gid)
        if (saved.get("achievement_plan") or {}).get("draft_id"):
            from aneira_aai.achievement_mutations import delete_goal_atomic
            return delete_goal_atomic(storage,uid,gid)
        if not callable(getattr(storage,'erase',None)):
            raise HTTPException(503,'Goal deletion is unavailable on this storage adapter')
        dependent_kinds=(
            UPDATE,
            'dashboard_goal_aai_measurement',
            'dashboard_goal_aai_barrier',
            'dashboard_goal_aai_decision',
            'dashboard_goal_aai_version',
            'dashboard_goal_achievement_execution',
            'dashboard_goal_achievement_history',
            'dashboard_goal_achievement_recommendation',
            'dashboard_goal_achievement_routine_proposal',
        )
        related={}
        for kind in dependent_kinds:
            related[kind]=[
                row['key'] for row in _scoped(storage.list_records(uid,kind))
                if row['data'].get('goal_id')==gid and row.get('key')
            ]
        routines={
            r['key']:r['data'] for r in _scoped(storage.list_records(uid,ROUTINE))
        }
        for rid in _routine_ids(saved):
            routine=routines.get(rid)
            if not routine:
                continue
            links=routine.get('links')
            if not isinstance(links,dict):
                continue
            ids=links.get('goal_ids')
            if not isinstance(ids,list) or gid not in ids:
                continue
            new_links={**links,'goal_ids':[x for x in ids if x!=gid]}
            storage.save(uid,ROUTINE,rid,{**routine,'links':new_links})
        for kind,keys in related.items():
            for key in keys:
                storage.erase(uid,kind,key)
        storage.erase(uid,GOAL,gid)
        return {'deleted':True,'goal_id':gid}

    from aneira_aai.goal_planner import install_goal_planner
    install_goal_planner(router, storage, member, protect)

    from aneira_aai.structured_drafts import install_structured_drafts
    install_structured_drafts(router, storage, member, protect)

    from aneira_aai.bridge import install_achievement_intelligence
    install_achievement_intelligence(router, storage, member, protect, record)

    from aneira_aai.achievement_center import install_center
    install_center(router, storage, member, protect, record, create, delete_goal)

    owners,old=target[0]
    owners.remove(old)
    prior = len(app.router.routes)
    app.include_router(router)
    app.router.routes[:] = app.router.routes[prior:] + app.router.routes[:prior]
    print('ANEIRA Goal Tracker: replaced mainstream /goals, preserved DV route and encrypted storage',flush=True)
