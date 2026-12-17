"""Isolated candidate adapter. No original algorithm, waveform or existing tool changes."""
from pathlib import Path
from datetime import datetime, timezone, date
from uuid import uuid4
from urllib.parse import urlsplit
import json, re, html
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from . import recovery_engine as e
from .schemas import ProfileInput, SessionInput, DailyInput, AdaptiveInput, RenderInput
from . import adaptive_session as adaptive
from . import mechanism_workflows as workflows
from pydantic import BaseModel, ConfigDict

HERE=Path(__file__).resolve().parent
MANIFEST=json.loads((HERE/'audio/manifest.json').read_text())
VERSION='0.2.0'
PREFIX='/betrayal-recovery'
API='/api/betrayal-recovery'
KINDS=('betrayal_recovery_session','betrayal_recovery_daily','betrayal_recovery_consent','betrayal_recovery_latency')
HANDLERS={'equity':e.equity_map,'dignity':e.dignity_reindex,'context':workflows.temporal_context,'anchor':workflows.context_anchor,'loop':e.checking_decision,'cognition':e.neutral_trial,'identity':e.identity_graph,'trust':e.trust_update}

class Consent(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    granted:bool

def call(fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except (ValueError,TypeError,KeyError,OverflowError,IndexError) as exc:raise HTTPException(422,'Invalid exercise or measurement input') from exc

def add_home_link(root, approved_name):
    """Exact insertion after existing link, preserving all original bytes."""
    if not approved_name or not approved_name.strip():raise ValueError('Branding approval required before homepage link')
    home=Path(root)/'dashboard/index.html'; before=home.read_text(encoding='utf-8')
    existing=list(re.finditer(r'<a\b[^>]*\bid="stillness-key-nav"[^>]*>.*?</a>',before,re.S))
    if len(existing)!=1:raise RuntimeError('Expected exactly one Stillness Key anchor')
    if 'id="betrayal-recovery-nav"' in before:return
    link=existing[0].group()
    if 'left:3%;' not in link:raise RuntimeError('Stillness Key placement changed; inspect rendered homepage')
    new=link.replace('id="stillness-key-nav"','id="betrayal-recovery-nav"').replace('href="/stillness-key"','href="'+PREFIX+'"').replace('left:3%;','right:3%;').replace('The Stillness Key',html.escape(approved_name))
    point=existing[0].end(); home.write_text(before[:point]+new+before[point:],encoding='utf-8')

def install(app,storage,membership,root,*,approved_name=None,admin_only=False):
    router=APIRouter(prefix=API)
    def member(request:Request):
        profile=storage.identify_profile(request.cookies.get('aneira_session'))
        if not profile or profile.get('disabled'):raise HTTPException(401,'Sign in required')
        if admin_only and profile.get('role')!='admin':raise HTTPException(403,'Administrator preview only')
        uid=int(profile['id'])
        if profile['role']!='admin' and not membership.access(uid)['active']:raise HTTPException(403,'Active membership required')
        if request.method not in ('GET','HEAD','OPTIONS'):
            origin=request.headers.get('origin'); host=request.headers.get('host','')
            if not origin or urlsplit(origin).netloc.lower()!=host.lower() or urlsplit(origin).scheme not in ('https','http'):
                raise HTTPException(403,'Same-origin request required')
        return uid
    def rows(uid,kind):return storage.list_records(uid,kind)
    def data(uid,kind):return [r['data'] for r in rows(uid,kind)]
    def active(uid):return any(r['key']==VERSION and r['data'].get('granted') is True for r in rows(uid,KINDS[2]))
    def opted(request:Request,uid:int=Depends(member)):
        if request.headers.get('x-betrayal-opt-in')!='true' or not active(uid):raise HTTPException(403,'Active consent required')
        return uid
    def store(uid,kind,key,value):storage.save(uid,kind,key,value)
    @router.get('/consent')
    def get_consent(uid:int=Depends(member)):return {'granted':active(uid),'version':VERSION}
    @router.post('/consent')
    def set_consent(p:Consent,uid:int=Depends(member)):
        store(uid,KINDS[2],VERSION,{'granted':p.granted,'version':VERSION,'updated':datetime.now(timezone.utc).isoformat()});return {'granted':active(uid),'version':VERSION}
    @router.get('/catalog')
    def catalog(uid:int=Depends(member)):return {'engines':e.CATALOG,'dimensions':e.DIMENSIONS,'conditions':MANIFEST}
    @router.post('/recommend')
    def recommend(p:ProfileInput,uid:int=Depends(opted)):
        d=p.model_dump(); excluded=d.pop('excluded_engines'); history=data(uid,KINDS[0])+[{'engine':k,'adverse':True} for k in excluded];return call(e.recommend,call(e.Profile,**d),history)
    @router.post('/adaptive/next')
    def adaptive_next(p:AdaptiveInput,uid:int=Depends(opted)):
        d=p.model_dump();excluded=d.pop('excluded_engines');completed=d.pop('completed');willing=d.pop('willing')
        history=data(uid,KINDS[0])
        # User-supplied exclusions affect options but are not counted as observed outcomes.
        result=call(adaptive.next_decision,call(e.Profile,**d),history,list(dict.fromkeys(completed+excluded)),willing)
        return result
    @router.post('/audio/render')
    def render_audio(p:RenderInput,uid:int=Depends(opted)):
        if p.condition not in {c['name'] for c in MANIFEST if c['channels']==2}:raise HTTPException(422,'Unknown stereo condition')
        try:
            wav,meta=adaptive.guarded_render(uid,p.condition,p.segment,MANIFEST)
        except adaptive.RenderBusy:raise HTTPException(429,'Signal renderer busy; retry shortly')
        return Response(wav,media_type='audio/wav',headers={'Cache-Control':'no-store','X-ANEIRA-Seed':str(meta['seed']),'X-ANEIRA-Peak':str(meta['peak'])})
    @router.post('/exercise/progression/level')
    def progression(p:dict,uid:int=Depends(opted)):return {'level':call(e.next_level,**p)}
    @router.post('/exercise/{engine}')
    def exercise(engine:str,p:dict,uid:int=Depends(opted)):
        if engine not in HANDLERS:raise HTTPException(404,'Unknown engine')
        if len(json.dumps(p))>12000:raise HTTPException(413,'Input too large')
        return call(HANDLERS[engine],**p)
    @router.post('/sessions')
    def session(p:SessionInput,uid:int=Depends(opted)):
        if not p.consent:raise HTTPException(403,'Consent required')
        if p.engine not in e.CATALOG or p.audio_rendering not in (None,'reference','generated','generic_hrtf'):raise HTTPException(422,'Unknown engine or rendering')
        if p.condition=='spatial_foa':
            if p.audio_rendering!='generic_hrtf':raise HTTPException(422,'Spatial rendering must be identified')
        elif p.audio_rendering=='generic_hrtf' or (p.condition is not None and p.condition not in {c['name'] for c in MANIFEST if c['channels']==2}):
            raise HTTPException(422,'Unknown playback condition')
        if p.cognitive_result is not None:
            cr=p.cognitive_result
            if p.engine!='cognition' or cr.task not in ('sequence','switch','language'):
                raise HTTPException(422,'Invalid cognitive result')
            if cr.task=='language' and (cr.unique_count is None or cr.elapsed_seconds is None or cr.accuracy is not None):
                raise HTTPException(422,'Language result requires self-entered count and duration')
            if cr.task!='language' and (cr.accuracy is None or cr.unique_count is not None or cr.elapsed_seconds is not None):
                raise HTTPException(422,'Accuracy required for sequence or switch task')
        key=str(uuid4()); ts=datetime.now(timezone.utc).isoformat(); value=p.model_dump(exclude={'consent'});value.update(created=ts,consent_version=VERSION)
        store(uid,KINDS[0],key,value);return {'id':key,'created':ts,'immediate_change':None if p.after is None else p.after-p.before}
    @router.post('/daily')
    def daily(p:DailyInput,uid:int=Depends(opted)):
        if not p.consent:raise HTTPException(403,'Consent required')
        try:day=date.fromisoformat(p.date).isoformat();assert day==p.date
        except (ValueError,AssertionError):raise HTTPException(422,'Use YYYY-MM-DD')
        store(uid,KINDS[1],day,{**p.model_dump(exclude={'consent'}),'consent_version':VERSION});return {'saved':day}
    @router.get('/progress')
    def progress(uid:int=Depends(member)):
        daily=sorted(data(uid,KINDS[1]),key=lambda r:r['date']);sessions=data(uid,KINDS[0]);return {**e.longitudinal(daily),'observations':daily,'domains':adaptive.daily_domains(daily),'recovery_latency':e.kaplan_meier(data(uid,KINDS[3])),'session_count':len(sessions),'adverse_count':sum(s['adverse'] for s in sessions),'excluded_engines':sorted({s['engine'] for s in sessions if s['adverse']}),'cognitive_results':[{'created':s['created'],**s['cognitive_result']} for s in sessions if s.get('cognitive_result') is not None]}
    @router.delete('/data')
    def erase(uid:int=Depends(member)):
        for kind in KINDS:
            for row in rows(uid,kind):storage.erase(uid,kind,row['key'])
        return {'deleted':True}
    @router.post('/measure/hrv')
    def hrv(p:dict,uid:int=Depends(opted)):return call(e.rmssd,**p)
    @router.post('/measure/latency')
    def latency(p:dict,uid:int=Depends(opted)):
        save=p.pop('save',False)
        if type(save) is not bool:raise HTTPException(422,'Invalid save preference')
        result=call(e.recovery_latency,**p)
        if save:store(uid,KINDS[3],str(uuid4()),{**result,'created':datetime.now(timezone.utc).isoformat()})
        return result
    @router.post('/measure/feedback')
    def feedback(p:dict,uid:int=Depends(opted)):return call(e.feedback_controller,**p)
    app.include_router(router)
    def page(request):
        try:member(request)
        except HTTPException as exc:
            if admin_only and exc.status_code==403:raise
            return RedirectResponse('/login' if exc.status_code==401 else '/create-account',303)
        name=html.escape(approved_name or 'Betrayal Recovery')
        return HTMLResponse((HERE/'web/index.html').read_text().replace('__HUB_NAME__',name),headers={'Cache-Control':'no-store'})
    @app.get(PREFIX,include_in_schema=False)
    def hub(request:Request):return page(request)
    @app.get(PREFIX+'/tool/{engine}',include_in_schema=False)
    def tool(engine:str,request:Request):
        if engine not in e.CATALOG:raise HTTPException(404)
        return page(request)
    @app.get(PREFIX+'/assets/{name}',include_in_schema=False)
    def assets(name:str,uid:int=Depends(member)):
        if name not in ('lab.js','lab.css','spatial.js'):raise HTTPException(404)
        return FileResponse(HERE/'web'/name,media_type='application/javascript' if name.endswith('.js') else 'text/css')
    @app.get(PREFIX+'/audio/spatial-reference',include_in_schema=False)
    def spatial_reference(uid:int=Depends(opted)):
        return FileResponse(HERE.parent/'release_preflight/research_audio/spatial_foa.wav',media_type='audio/wav',headers={'Cache-Control':'no-store'})
    @app.get(PREFIX+'/audio/{name}',include_in_schema=False)
    def audio(name:str,uid:int=Depends(opted)):
        if name not in {c['filename'] for c in MANIFEST if c['channels']==2}:raise HTTPException(404)
        return FileResponse(HERE/'audio'/name,media_type='audio/wav')
    if admin_only:
        home=Path(root)/'dashboard/index.html'
        before=home.read_text(encoding='utf-8')
        after=re.sub(r'<a\b[^>]*\bid="betrayal-recovery-nav"[^>]*>.*?</a>', '', before, flags=re.S)
        if after!=before:home.write_text(after,encoding='utf-8')
    elif approved_name:add_home_link(root,approved_name)
