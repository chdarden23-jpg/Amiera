"""Authenticated ANEIRA Daily Toolbox records; existing encrypted member storage."""
import re
import json
import time
import uuid
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import storage, membership
from dashboard.router import user_id, protect

router = APIRouter()
HERE = Path(__file__).parent
SCOPES = {'mainstream', 'dv_hub'}
QUESTIONS = (
    'What took the most out of you today—and how did you handle it?',
    'Where did you hold your ground or make a choice you respect today?',
    'What is still sitting on your mind that you need to set down before sleep?',
    'What is one adjustment you want to make tomorrow?',
)

def page_member(req):
    member=user_id(req)
    if not membership.access(member)['active']:
        raise HTTPException(403,'Active ANEIRA membership or valid invitation code required')
    return member

def valid_date(text):
    try:
        value = date.fromisoformat(text)
        if value.isoformat() != text: raise ValueError()
    except (TypeError, ValueError):
        raise HTTPException(422, 'Date must be YYYY-MM-DD')
    return text

def scoped(scope):
    if scope not in SCOPES: raise HTTPException(404, 'Goal scope not found')
    return scope

def rec(user, goal_id, scope):
    scoped(scope)
    if not re.fullmatch(r'[a-f0-9]{32}', goal_id): raise HTTPException(404, 'Goal not found')
    found = storage.load(user, 'dashboard_goal', goal_id)
    if not found or found.get('scope', 'mainstream') != scope:
        raise HTTPException(404, 'Goal not found')
    return found

def goals(user, scope):
    scoped(scope)
    results=[]
    for item in storage.list_records(user,'dashboard_goal'):
        value=item['data']
        if value.get('scope','mainstream') != scope: continue
        # Existing legacy goals are mainstream. Persist scope upon first read.
        if not value.get('scope'):
            value['scope']='mainstream'
            storage.save(user,'dashboard_goal',item['key'],value)
        results.append({'id':item['key'],**value})
    return results

def routine_record(user, routine_id, scope='mainstream'):
    if not re.fullmatch(r'[a-f0-9]{32}',str(routine_id)):
        raise HTTPException(404, 'Routine not found')
    value=storage.load(user,'dashboard_daily_routine',routine_id)
    if value is None or value.get('scope','mainstream')!=scope: raise HTTPException(404, 'Routine not found')
    return value

def routine_week(user, rid, scope='mainstream'):
    if not rid: return None
    routine=storage.load(user,'dashboard_daily_routine',rid)
    if not routine or routine.get('scope','mainstream')!=scope: return None
    end=date.today(); days={(end-timedelta(days=n)).isoformat() for n in range(7)}
    checks=storage.list_records(user,'dashboard_routine_checkoff')
    completed={(r['data'].get('local_date'),r['data'].get('step_id')) for r in checks if r['data'].get('routine_id')==rid and r['data'].get('completed') and r['data'].get('local_date') in days}
    daily={d for d in days if all((d,step['id']) in completed for step in routine.get('steps',[]))}
    return {'name':routine['name'],'days_completed':len(daily),'days_total':7,'id':rid}

def normalize_goal(user, value):
    now=time.time()
    last=float(value.get('last_progress_at') or value.get('created_at') or now)
    inactive=max(0,int((now-last)//86400))
    checkpoint=value.get('checkpoint_date')
    checkpoint_due=bool(checkpoint and checkpoint<=date.today().isoformat())
    followup=value.get('status','active')=='active' and (inactive>=3 or checkpoint_due)
    steps=value.get('steps') or []
    return {**value,'progress_percent':round(100*sum(bool(s.get('done')) for s in steps)/len(steps)) if steps else 0,
            'inactive_days':inactive,'needs_followup':followup,'checkpoint_due':checkpoint_due,
            'linked_routine':routine_week(user,value.get('routine_id'),value.get('scope','mainstream'))}

class ReflectionBox(BaseModel):
    topic_id: str
    topic_name: str
    question_id: str
    question_text: str = Field(max_length=500)
    is_predefined: bool
    response_text: str = Field(max_length=8000)

class ReflectionSave(BaseModel):
    local_date:str
    answers:list[str]=Field(min_length=4,max_length=4)
    boxes:list[ReflectionBox]|None=Field(default=None,min_length=4,max_length=4)


@router.get('/daily-reflections')
def reflections_page(req:Request):
    page_member(req)
    return FileResponse(HERE/'toolbox_reflections.html',headers={'Cache-Control':'no-store'})

@router.get('/daily-routines')
def routines_page(req:Request):
    page_member(req)
    return FileResponse(HERE/'toolbox_routines.html',headers={'Cache-Control':'no-store'})

@router.get('/goals')
def goals_page(req:Request):
    page_member(req)
    return FileResponse(HERE/'toolbox_goals.html',headers={'Cache-Control':'no-store'})

@router.get('/dv-hub/goals')
def dv_goals_page(req:Request):
    page_member(req)
    return FileResponse(HERE/'toolbox_goals.html',headers={'Cache-Control':'no-store'})

@router.get('/dashboard/toolbox.css')
def toolbox_css(req:Request):
    user_id(req);return FileResponse(HERE/'toolbox.css',media_type='text/css')

@router.get('/dashboard/toolbox.js')
def toolbox_js(req:Request):
    user_id(req);return FileResponse(HERE/'toolbox.js',media_type='text/javascript')

@router.get('/api/private-dashboard/daily-reflections')
def reflections_list(req:Request):
    user=user_id(req)
    return {'questions':QUESTIONS,'entries':[{'local_date':r['key'],**r['data']} for r in storage.list_records(user,'dashboard_daily_reflection')]}

@router.post('/api/private-dashboard/daily-reflections')
def reflections_save(p:ReflectionSave,req:Request):
    user=user_id(req);protect(req);valid_date(p.local_date)
    if any(len(x)>8000 for x in p.answers):raise HTTPException(422,'Answer exceeds 8000 characters')
    prior=storage.load(user,'dashboard_daily_reflection',p.local_date) or {}
    data={'schema_version':1,'local_date':p.local_date,'answers':p.answers,'created_at':prior.get('created_at',time.time()),'updated_at':time.time()}
    if p.boxes is not None:
        library=json.loads((HERE/'reflection_questions.json').read_text(encoding='utf-8'))
        topics={t['topic_id']:t for t in library['topics']}
        boxes=[]
        for i,box in enumerate(p.boxes):
            topic=topics.get(box.topic_id)
            if topic is None or box.topic_name!=topic['topic_name'] or box.response_text!=p.answers[i]:
                raise HTTPException(422,'Invalid reflection topic or response')
            if box.question_id=='custom' and box.topic_id=='my_own_reflection' and not box.is_predefined:
                pass
            elif not any(q['question_id']==box.question_id and q['question_text']==box.question_text and box.is_predefined for q in topic['questions']):
                raise HTTPException(422,'Invalid reflection question')
            boxes.append(box.model_dump())
        data['boxes']=boxes
    elif 'boxes' in prior:
        # Legacy callers update answers without silently deleting the chosen questions.
        data['boxes']=[{**b,'response_text':p.answers[i]} for i,b in enumerate(prior['boxes'])]
    storage.save(user,'dashboard_daily_reflection',p.local_date,data)
    return {'saved':True,'local_date':p.local_date}

@router.get('/api/private-dashboard/daily-reflections/signals')
def reflection_signals(req:Request):
    user=user_id(req)
    dates=[r['key'] for r in storage.list_records(user,'dashboard_daily_reflection')]
    return {'scope':'mainstream','dates':dates,'recorded_days':len(dates)}

@router.get('/api/private-dashboard/routines/expanded')
def expanded_routines(req:Request):
    user=user_id(req)
    return {'routines':[{'id':r['key'],**r['data']} for r in storage.list_records(user,'dashboard_daily_routine') if r['data'].get('scope','mainstream')=='mainstream']}

class RoutineEdit(BaseModel):
    name:str=Field(min_length=1,max_length=120)
    steps:list[str]=Field(min_length=1,max_length=60)

@router.put('/api/private-dashboard/routines/{rid}')
def routine_update(rid:str,p:RoutineEdit,req:Request):
    user=user_id(req);protect(req)
    data=routine_record(user,rid)
    name=p.name.strip();texts=[s.strip() for s in p.steps]
    if not name or any(not s or len(s)>240 for s in texts):raise HTTPException(422,'Invalid routine steps')
    previous={s['text']:s['id'] for s in data.get('steps',[])}
    data['name']=name;data['steps']=[{'id':previous.get(text,uuid.uuid4().hex),'text':text} for text in texts]
    data['updated_at']=time.time()
    storage.save(user,'dashboard_daily_routine',rid,data)
    return {'saved':True,'id':rid}

@router.delete('/api/private-dashboard/routines/{rid}')
def routine_remove(rid:str,req:Request):
    user=user_id(req);protect(req);routine_record(user,rid)
    for g in goals(user,'mainstream'):
        if g.get('routine_id')==rid:
            g['routine_id']=None;storage.save(user,'dashboard_goal',g['id'],{k:v for k,v in g.items() if k!='id'})
    for r in storage.list_records(user,'dashboard_routine_checkoff'):
        if r['data'].get('routine_id')==rid:storage.erase(user,'dashboard_routine_checkoff',r['key'])
    storage.erase(user,'dashboard_daily_routine',rid)
    return {'deleted':True}

@router.get('/api/toolbox/{scope}/routines')
def scoped_routines(scope:str,req:Request):
    user=user_id(req);scoped(scope)
    return {'routines':[{'id':r['key'],'name':r['data'].get('name','Routine'),'steps':r['data'].get('steps',[])}
      for r in storage.list_records(user,'dashboard_daily_routine') if r['data'].get('scope','mainstream')==scope]}

@router.get('/api/toolbox/{scope}/goals')
def goal_list(scope:str,req:Request):
    user=user_id(req);scoped(scope)
    return {'scope':scope,'goals':[normalize_goal(user,g) for g in goals(user,scope)]}

class GoalCreate(BaseModel):
    original_input:str=Field(min_length=1,max_length=4000)
    title:str=Field(min_length=1,max_length=260)
    target_date:str
    target_window:str=Field(min_length=1,max_length=30)
    steps:list[str]=Field(min_length=1,max_length=3)
    if_then_rule:str=Field(max_length=3000)
    fallback:str=Field(max_length=3000)
    routine_choice:str
    routine_id:str|None=None
    routine_items:list[str]=Field(default_factory=list,max_length=3)
    tool_id:str|None=None
    checkpoint_date:str|None=None

@router.post('/api/toolbox/{scope}/goals')
def goal_create(scope:str,p:GoalCreate,req:Request):
    user=user_id(req);protect(req);scoped(scope)
    valid_date(p.target_date)
    if p.checkpoint_date:valid_date(p.checkpoint_date)
    if p.target_window not in {'7 Days','14 Days','30 Days','90 Days','Custom Date'}:raise HTTPException(422,'Invalid target window')
    if p.routine_choice not in {'new','existing','none'}:raise HTTPException(422,'Invalid routine choice')
    steps=[x.strip() for x in p.steps]
    if any(not x or len(x)>260 for x in steps):raise HTTPException(422,'Invalid steps')
    if p.tool_id not in (None,'breathing','triggered','journal','rumination'):raise HTTPException(422,'Invalid tool')
    if p.routine_choice=='existing':routine_record(user,p.routine_id,scope)
    if p.routine_choice=='new':
        if not 2<=len(p.routine_items)<=3 or any(not x.strip() or len(x)>240 for x in p.routine_items):
            raise HTTPException(422,'New routine requires 2–3 confirmed items')
    gid=uuid.uuid4().hex;rid=p.routine_id if p.routine_choice=='existing' else None
    now=time.time()
    if p.routine_choice=='new':
        rid=uuid.uuid4().hex
        storage.save(user,'dashboard_daily_routine',rid,{
          'schema_version':1,'scope':scope,'name':p.title[:120],'created_at':now,
          'steps':[{'id':uuid.uuid4().hex,'text':x.strip()} for x in p.routine_items],
          'links':{'goal_ids':[gid],'checkin_ids':[],'affirmation_ids':[],'tool_ids':[]}})
    elif rid:
        routine=routine_record(user,rid,scope)
        links=routine.setdefault('links',{}).setdefault('goal_ids',[])
        if gid not in links:links.append(gid)
        storage.save(user,'dashboard_daily_routine',rid,routine)
    tool=p.tool_id
    if tool is None:
        words=(p.original_input+' '+p.title).lower()
        if any(x in words for x in ('trigger','panic','overwhelm')):tool='triggered'
        elif any(x in words for x in ('breath','focus reset','stress reset')):tool='breathing'
        elif any(x in words for x in ('journal','journaling')):tool='journal'
    record={'schema_version':2,'scope':scope,'title':p.title.strip(),'description':p.original_input.strip(),
      'target_date':p.target_date,'target_window':p.target_window,'status':'active','steps':[{'id':uuid.uuid4().hex,'title':s,'done':False,'completed_at':None} for s in steps],
      'if_then_rule':p.if_then_rule,'fallback':p.fallback,'routine_id':rid,'tool_id':tool,
      'checkpoint_date':p.checkpoint_date,'created_at':now,'updated_at':now,'last_progress_at':now}
    storage.save(user,'dashboard_goal',gid,record)
    return {'saved':True,'id':gid,'scope':scope}

class GoalAction(BaseModel):
    action:str
    data:dict=Field(default_factory=dict)

def get_step(g, sid):
    target=next((s for s in g.get('steps',[]) if s.get('id')==sid),None)
    if not target:raise HTTPException(404,'Goal step not found')
    return target

@router.post('/api/toolbox/{scope}/goals/{goal_id}/actions')
def goal_action(scope:str,goal_id:str,p:GoalAction,req:Request):
    user=user_id(req);protect(req);g=rec(user,goal_id,scope)
    d=p.data;a=p.action;now=time.time()
    if a in ('edit','update_goal'):
        for k,limit in {'title':260,'description':4000,'if_then_rule':3000,'fallback':3000}.items():
            if k in d:
                v=str(d[k]).strip()[:limit]
                if k=='title' and not v:raise HTTPException(422,'Goal title required')
                g[k]=v
        for k in ('target_date','checkpoint_date'):
            if k in d:
                if d[k]:valid_date(str(d[k]))
                g[k]=d[k] or None
        if 'status' in d:
            if d['status'] not in ('active','paused','completed'):raise HTTPException(422,'Invalid goal status')
            g['status']=d['status']
    elif a=='add_step':
        text=str(d.get('title','')).strip()
        if not text or len(text)>260 or len(g.get('steps',[]))>=100:raise HTTPException(422,'Invalid step')
        g.setdefault('steps',[]).append({'id':uuid.uuid4().hex,'title':text,'done':False,'completed_at':None})
    elif a=='adjust_step':
        step=get_step(g,str(d.get('step_id','')))
        text=str(d.get('title','')).strip()
        if not text or len(text)>260:raise HTTPException(422,'Invalid step')
        step['title']=text
    elif a=='remove_step':
        get_step(g,str(d.get('step_id','')))
        g['steps']=[s for s in g['steps'] if s['id']!=d['step_id']]
    elif a=='toggle_step':
        step=get_step(g,str(d.get('step_id','')))
        if not isinstance(d.get('done'),bool):raise HTTPException(422,'Invalid completion')
        step['done']=d['done'];step['completed_at']=now if d['done'] else None
        g['last_progress_at']=now
    elif a=='link_routine':
        new=d.get('routine_id')
        if new:routine_record(user,new,scope)
        old=g.get('routine_id');g['routine_id']=new
        for rid,adding in ((old,False),(new,True)):
            if not rid:continue
            routine=routine_record(user,rid,scope)
            ids=routine.setdefault('links',{}).setdefault('goal_ids',[])
            routine['links']['goal_ids']=list(dict.fromkeys((ids+[goal_id]) if adding else [x for x in ids if x!=goal_id]))
            storage.save(user,'dashboard_daily_routine',rid,routine)
    elif a in ('archive','pause','resume','complete'):
        g['status']={'archive':'archived','pause':'paused','resume':'active','complete':'completed'}[a]
        if a=='complete':g['completed_at']=now;g['last_progress_at']=now
    elif a in ('log_progress','quick_checkin'):
        moved=d.get('moved')
        if moved is not None and not isinstance(moved,bool):raise HTTPException(422,'Invalid progress response')
        note=str(d.get('note','')).strip()[:3000]
        if a=='quick_checkin' and moved is None:raise HTTPException(422,'Progress response required')
        storage.save(user,'dashboard_goal_update',uuid.uuid4().hex,{'schema_version':2,'scope':scope,'goal_id':goal_id,
          'moved':moved,'note':note,'timestamp':now})
        if moved:g['last_progress_at']=now
    else:raise HTTPException(422,'Unknown goal action')
    g['updated_at']=now
    storage.save(user,'dashboard_goal',goal_id,g)
    return {'saved':True,'goal':normalize_goal(user,{'id':goal_id,**g})}

@router.get('/api/toolbox/{scope}/goals/{goal_id}/updates')
def goal_updates(scope:str,goal_id:str,req:Request):
    user=user_id(req);rec(user,goal_id,scope)
    return {'updates':[r['data'] for r in storage.list_records(user,'dashboard_goal_update')
      if r['data'].get('goal_id')==goal_id and r['data'].get('scope','mainstream')==scope]}

@router.post('/api/toolbox/{scope}/goal-structure')
def structure_goal(scope:str,req:Request):
    user_id(req);protect(req);scoped(scope)
    # No configured AI model client exists in this ANEIRA build. Never fabricate AI output.
    raise HTTPException(503,'AI goal structuring is not configured in this ANEIRA build')

@router.get('/api/private-dashboard/toolbox-patterns')
def toolbox_patterns(req:Request):
    """Observed activity signals only. Mainstream member records never include DV Hub."""
    user=user_id(req)
    main_goals=goals(user,'mainstream')
    checkins=[r for r in storage.list_records(user,'dashboard_checkin') if r['data'].get('universal_version')==1]
    reflections=storage.list_records(user,'dashboard_daily_reflection')
    routines=[r for r in storage.list_records(user,'dashboard_daily_routine') if r['data'].get('scope','mainstream')=='mainstream']
    ids={r['key'] for r in routines}
    checkoffs=[r for r in storage.list_records(user,'dashboard_routine_checkoff') if r['data'].get('routine_id') in ids and r['data'].get('completed')]
    goal_ids={g['id'] for g in main_goals}
    updates=[r for r in storage.list_records(user,'dashboard_goal_update') if r['data'].get('scope','mainstream')=='mainstream' and r['data'].get('goal_id') in goal_ids]
    days={}
    def inc(day,key):
        if not day or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(day)): return
        row=days.setdefault(day,{'date':day,'daily_checkins':0,'daily_reflections':0,'routine_steps_completed':0,'goal_updates':0,'goal_steps_completed':0})
        row[key]+=1
    for r in checkins:inc(r['data'].get('local_date'),'daily_checkins')
    for r in reflections:inc(r['key'],'daily_reflections')
    for r in checkoffs:inc(r['data'].get('local_date'),'routine_steps_completed')
    for r in updates:
        stamp=r['data'].get('timestamp')
        if stamp:inc(datetime.fromtimestamp(stamp,timezone.utc).date().isoformat(),'goal_updates')
    for g in main_goals:
        for step in g.get('steps',[]):
            stamp=step.get('completed_at') if step.get('done') else None
            if stamp:inc(datetime.fromtimestamp(stamp,timezone.utc).date().isoformat(),'goal_steps_completed')
    return {'scope':'mainstream',
      'daily_reflections_recorded':len(reflections),
      'goals_active':sum(g.get('status')=='active' for g in main_goals),
      'goals_completed':sum(g.get('status')=='completed' for g in main_goals),
      'routines_saved':len(routines),'routine_steps_completed':len(checkoffs),
      'days':[days[d] for d in sorted(days,reverse=True)]}


@router.get('/api/private-dashboard/daily-affirmation-context')
def daily_affirmation_context(req:Request):
    """Read-only mainstream cross-tool signals; never replaces Check-In intelligence."""
    from dashboard.router import checkin_metrics
    user=user_id(req)
    day=req.query_params.get('local_date') or datetime.now(timezone.utc).date().isoformat()
    valid_date(day)
    saved_checkins=storage.list_records(user,'dashboard_checkin')
    latest=next((r['data'] for r in saved_checkins if r['data'].get('universal_version')==1 and r['data'].get('affirmation') and r['data'].get('local_date')<=day),None)
    # Single SQLite source: same encrypted record is read by the popup and dashboard.
    from dashboard.daily_affirmation_engine import KIND as DAILY_AFFIRMATION_KIND
    from dashboard import affirmation_intelligence as affirmation_intel
    canonical=affirmation_intel.load_daily(user,day) or storage.load(user,DAILY_AFFIRMATION_KIND,day)
    checkin={'affirmation':canonical['full_text'] if canonical else latest.get('affirmation'),
      'local_date':day if canonical else latest.get('local_date'),
      'focus':latest.get('focus',[]) if latest else [],
      'custom_focus':latest.get('custom_focus','') if latest else ''} if canonical or latest else None
    entries=storage.list_records(user,'dashboard_daily_reflection')
    today_reflection=next((r['data'] for r in entries if r['key']==day),None)
    answers=today_reflection.get('answers',[]) if today_reflection else []
    main_routines=[r for r in storage.list_records(user,'dashboard_daily_routine') if r['data'].get('scope','mainstream')=='mainstream']
    routine_ids={r['key'] for r in main_routines}
    checks=[r['data'] for r in storage.list_records(user,'dashboard_routine_checkoff')
      if r['data'].get('routine_id') in routine_ids and r['data'].get('local_date')==day and r['data'].get('completed')]
    main_goals=goals(user,'mainstream')
    active_goals=[g for g in main_goals if g.get('status')=='active']
    focus=' '.join(([checkin['custom_focus']]+checkin['focus']) if checkin else []).lower()
    def rank(g):
        title=g.get('title','').lower()
        words=[w for w in re.findall(r'[a-z0-9]+',title) if len(w)>=4]
        match=sum(w in focus for w in words)
        return (match,float(g.get('last_progress_at') or g.get('updated_at') or 0))
    active_goals.sort(key=rank,reverse=True)
    selected=active_goals[0] if active_goals else None
    next_step=next((s.get('title','') for s in selected.get('steps',[]) if not s.get('done')),None) if selected else None
    completed_today=[]
    for goal in main_goals:
        for step in goal.get('steps',[]):
            stamp=step.get('completed_at') if step.get('done') else None
            if stamp and datetime.fromtimestamp(stamp,timezone.utc).date().isoformat()==day:
                completed_today.append(goal.get('title',''))
    progress_title=completed_today[0] if completed_today else None
    linked_title=None;linked_n=0
    for goal in active_goals:
        rid=goal.get('routine_id')
        n=sum(c.get('routine_id')==rid for c in checks) if rid else 0
        if n>linked_n:linked_title=goal.get('title');linked_n=n
    pattern=toolbox_patterns(req)
    return {'scope':'mainstream','checkin':checkin,
     'reflections':{'recorded_today':bool(today_reflection),'adjustment_recorded_today':bool(len(answers)>3 and str(answers[3]).strip()),'total_recorded':len(entries)},
     'routines':{'steps_completed_today':len(checks),'routines_saved':len(main_routines),'linked_steps_completed_today':linked_n},
     'goals':{'active_count':len(active_goals),'active_goal_title':selected.get('title') if selected else None,
      'next_step':next_step,'steps_completed_today':len(completed_today),'progress_goal_title':progress_title,
      'linked_routine_title':linked_title},
     'patterns':{'checkin_streak':checkin_metrics(saved_checkins)['streak'],
      'daily_reflections_recorded':pattern['daily_reflections_recorded'],
      'routine_steps_completed':pattern['routine_steps_completed'],
      'goal_updates':sum(x['goal_updates'] for x in pattern['days'])}}
