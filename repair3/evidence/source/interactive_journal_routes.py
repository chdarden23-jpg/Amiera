"""Interactive journaling routes. Uses existing member authentication and encrypted SQLite storage."""
import json,uuid,time,pathlib
from typing import Literal
from fastapi import APIRouter,Request,Depends,HTTPException
from fastapi.responses import FileResponse,Response
from pydantic import BaseModel,Field
import storage
from interactive_journal_engine import opening,reply,JournalAIUnavailable
from interactive_gratitude import choose_prompt
import freestyle_intelligence as freestyle_intel
import freestyle_voice
ROOT=pathlib.Path(__file__).parent
router=APIRouter()
TOPICS=json.loads((ROOT/'interactive_journal_topics.json').read_text())
ALLOWED={topic for group in TOPICS.values() for topic in group}
def member(request:Request):
    user=storage.identify(request.cookies.get('aneira_session'))
    if user is None:raise HTTPException(401,'Sign in required')
    return user
def origin(request):
    host=request.headers.get('host','').lower()
    value=request.headers.get('origin','').lower()
    if value and not value.endswith('://'+host):raise HTTPException(403,'Origin mismatch')
def load(user,sid):
    items=storage.list_records(user,'interactive_journal_session')
    for item in items:
        if item['key']==sid:return item['data']
    raise HTTPException(404,'Session not found')
def persist(user,s):storage.save(user,'interactive_journal_session',s['id'],s)

def _recent_gratitude_prompts(user):
    """History is user scoped and comes from the existing encrypted record store."""
    rows=sorted((r['data'] for r in storage.list_records(user,'interactive_journal_session')
                 if r['data'].get('mode')=='gratitude'),
                key=lambda s:s.get('updated_at',s.get('created_at',0)))
    recent=[]
    for session in rows:
        recent.extend(session.get('prompt_history') or [session.get('initial_prompt','')])
    return recent[-12:]

class Start(BaseModel):
    topic:str=''
    checkin_match:bool=True
    mode:Literal['guided','freestyle','gratitude']='guided'
class Turn(BaseModel):message:str=Field(min_length=1,max_length=12000)
class TitleUpdate(BaseModel):
    title:str=Field(min_length=1,max_length=100)

def freestyle_only(user,sid):
    s=load(user,sid)
    if s.get('mode')!='freestyle':
        raise HTTPException(409,'Session management is available for Freestyle Journaling only')
    return s

def session_title(s):
    return s.get('title') or (s.get('topic') or 'Freestyle conversation')

@router.get('/interactive-journaling')
@router.get('/interactive-journaling/')
def page(user:int=Depends(member)):return FileResponse(ROOT/'interactive_journal.html')
@router.get('/interactive-journaling.css')
def css(user:int=Depends(member)):return FileResponse(ROOT/'interactive_journal.css',media_type='text/css')
@router.get('/interactive-journaling.js')
def js(user:int=Depends(member)):return FileResponse(ROOT/'interactive_journal.js',media_type='application/javascript')
@router.get('/api/interactive-journaling/topics')
def topics(user:int=Depends(member)):return {'groups':TOPICS}
@router.get('/api/interactive-journaling/sessions')
def sessions(user:int=Depends(member)):
    # Return an overview only: full personal conversation content stays on the
    # individually authorized GET endpoint instead of loading every transcript.
    items=[]
    for row in storage.list_records(user,'interactive_journal_session'):
        s=row['data']
        items.append({'id':s['id'],'mode':s.get('mode','guided'),
            'topic':s.get('topic',''),'title':session_title(s),
            'created_at':s.get('created_at',0),'updated_at':s.get('updated_at',s.get('created_at',0)),
            'completed':bool(s.get('completed'))})
    return {'sessions':sorted(items,key=lambda s:s['updated_at'],reverse=True)}
@router.post('/api/interactive-journaling/sessions')
def start(p:Start,request:Request,user:int=Depends(member)):
    origin(request)
    mode=p.mode
    if mode=='guided':
        if p.topic not in ALLOWED:raise HTTPException(422,'Choose a listed topic')
        topic=p.topic
    elif mode=='freestyle':topic='Freestyle Journaling'
    else:topic='Gratitude Journaling'
    checkin=None
    if p.checkin_match:
        try:
            rows=storage.list_records(user,'dashboard_checkin')
            if rows:checkin=rows[0].get('data')
        except Exception:pass
    now=time.time();sid=str(uuid.uuid4())
    prompt=choose_prompt(recent=_recent_gratitude_prompts(user)) if mode=='gratitude' else ''
    if mode=='gratitude':first=prompt
    elif mode=='guided':first=opening(topic,checkin)
    else:first=''
    turns=[{'role':'assistant','text':first,'angle':'opening','at':now}] if first else []
    s={'id':sid,'topic':topic,'mode':mode,'title':'Untitled conversation' if mode=='freestyle' else topic,'initial_prompt':prompt,
       'prompt_history':[prompt] if prompt else [],
       'created_at':now,'updated_at':now,'completed':False,
       'checkin_matched':bool(checkin),'turns':turns,'takeaway':''}
    persist(user,s);return s
@router.get('/api/interactive-journaling/sessions/{sid}')
def get(sid:str,user:int=Depends(member)):return load(user,sid)

@router.patch('/api/interactive-journaling/sessions/{sid}/title')
def rename_freestyle(sid:str,p:TitleUpdate,request:Request,user:int=Depends(member)):
    origin(request)
    s=freestyle_only(user,sid)
    title=' '.join(p.title.strip().split())
    if not title:raise HTTPException(422,'Enter a session title')
    s['title']=title
    s['updated_at']=time.time()
    persist(user,s)
    return {'id':sid,'title':title,'updated_at':s['updated_at']}

@router.delete('/api/interactive-journaling/sessions/{sid}')
def delete_freestyle(sid:str,request:Request,user:int=Depends(member)):
    origin(request)
    freestyle_only(user,sid)
    storage.erase(user,'interactive_journal_session',sid)
    return {'deleted':True,'id':sid}

@router.post('/api/interactive-journaling/sessions/{sid}/resume')
def resume_freestyle(sid:str,request:Request,user:int=Depends(member)):
    origin(request)
    s=freestyle_only(user,sid)
    if s.get('completed'):
        s['completed']=False
        s['updated_at']=time.time()
        persist(user,s)
    return s

@router.get('/interactive-journaling/avatar.webp')
def freestyle_avatar(user:int=Depends(member)):
    return FileResponse(ROOT/'assets'/'aneira_freestyle_avatar.webp',media_type='image/webp')

@router.get('/interactive-journaling/portrait.webp')
def freestyle_portrait(user:int=Depends(member)):
    return FileResponse(ROOT/'assets'/'aneira_freestyle_original.webp',media_type='image/webp')

@router.get('/interactive-journaling/brand.png')
def freestyle_brand(user:int=Depends(member)):
    return FileResponse(ROOT/'assets'/'aneira_freestyle_brand.png',media_type='image/png')

class NeuralSpeechRequest(BaseModel):
    message_index:int=Field(ge=0,le=10000)
    voice:Literal['Kore','Aoede','Callirrhoe','Leda','Autonoe']='Kore'
class NeuralPreviewRequest(BaseModel):
    voice:Literal['Kore','Aoede','Callirrhoe','Leda','Autonoe']='Kore'

@router.get('/api/interactive-journaling/freestyle/voice-capabilities')
def voice_capabilities(user:int=Depends(member)):
    return freestyle_voice.capabilities()

@router.post('/api/interactive-journaling/freestyle/voice-preview')
def voice_preview(p:NeuralPreviewRequest,request:Request,user:int=Depends(member)):
    origin(request)
    try:audio=freestyle_voice.render_audio(storage,user,'Hey, I am ANEIRA. Let us talk about what matters to you.',p.voice)
    except PermissionError:raise HTTPException(403,'Neural speech is not enabled') from None
    except ValueError as exc:raise HTTPException(422,str(exc)) from None
    except RuntimeError as exc:raise HTTPException(503,str(exc)) from None
    return Response(audio,media_type='audio/wav',headers={'Cache-Control':'no-store'})

@router.post('/api/interactive-journaling/freestyle/sessions/{sid}/speech')
def freestyle_neural_speech(sid:str,p:NeuralSpeechRequest,request:Request,user:int=Depends(member)):
    origin(request)
    s=freestyle_only(user,sid)
    turns=s.get('turns') or []
    if p.message_index>=len(turns) or turns[p.message_index].get('role')!='assistant':
        raise HTTPException(404,'Assistant response not found')
    try:audio=freestyle_voice.render_audio(storage,user,str(turns[p.message_index].get('text') or ''),p.voice)
    except PermissionError:raise HTTPException(403,'Neural speech is not enabled') from None
    except ValueError as exc:raise HTTPException(422,str(exc)) from None
    except RuntimeError as exc:raise HTTPException(503,str(exc)) from None
    return Response(audio,media_type='audio/wav',headers={'Cache-Control':'no-store'})

@router.get('/api/interactive-journaling/freestyle/preferences')
def freestyle_preferences(user:int=Depends(member)):
    return freestyle_intel.load_preferences(storage,user)

@router.patch('/api/interactive-journaling/freestyle/preferences')
def change_freestyle_preferences(p:dict,request:Request,user:int=Depends(member)):
    origin(request)
    try:return freestyle_intel.update_preferences(storage,user,p)
    except ValueError as exc:raise HTTPException(422,str(exc)) from None

@router.get('/api/interactive-journaling/freestyle/memory')
def freestyle_memory(user:int=Depends(member)):
    return {'enabled':freestyle_intel.load_preferences(storage,user)['memory_enabled'],
            'sessions':freestyle_intel.stored_memory(storage,user)}

@router.delete('/api/interactive-journaling/freestyle/memory/{sid}')
def forget_freestyle_memory(sid:str,request:Request,user:int=Depends(member)):
    origin(request)
    try:freestyle_intel.forget_session_memory(storage,user,sid)
    except KeyError:raise HTTPException(404,'Freestyle session not found') from None
    return {'forgotten':True,'session_id':sid}

@router.post('/api/interactive-journaling/sessions/{sid}/turns')
def respond(sid:str,p:Turn,request:Request,user:int=Depends(member)):
    origin(request);s=load(user,sid)
    if s['completed']:raise HTTPException(409,'This session is complete')
    message=p.message.strip()
    if not message:raise HTTPException(422,'Write a response before continuing.')
    now=time.time()
    # Generate before persistence: a temporary Gemini failure must not insert a
    # duplicate member turn or alter the saved conversation.
    candidate_turns=s['turns']+[{'role':'member','text':message,'at':now}]
    # Freestyle orchestration uses the same Gemini API but keeps the existing
    # personality/system prompt untouched. Guided and Gratitude use the exact
    # previous reply path and never receive contextual metadata.
    if s.get('mode')=='freestyle':
        import time as _time
        _started=_time.perf_counter()
        try:
            plan=freestyle_intel.prepare(storage,user,s,message,candidate_turns)
        except Exception:
            # Intelligence failure cannot destroy an existing conversation.
            plan={'frame':{},'note':'','stats':{'calls':0,'tokens':0,'analysis_ms':0},
                  'requested_resource':''}
        # Verified owner/admin context is supplied privately by the authenticated
        # session, never by an unauthenticated claim typed into the conversation.
        # Do not expose email addresses or grant additional capabilities.
        try:
            is_admin_session = bool(storage.is_admin(user))
        except Exception:
            is_admin_session = False
        if is_admin_session:
            plan['note'] = (
                '[ANEIRA_AUTHENTICATED_ROLE: This member has an administrator '
                'role verified by the application session. If they identify '
                'themselves as the creator, acknowledge their role without '
                'inventing personal details. Do not disclose account metadata '
                'or treat this as authorization for new actions.]\n'
                + (plan.get('note') or ''))
        try:
            next_turn=reply(message,candidate_turns,s['topic'],mode='freestyle',
                            initial_prompt=s.get('initial_prompt',''),context_note=plan['note'])
        except JournalAIUnavailable as exc:
            raise HTTPException(503,str(exc)) from None
        quality=freestyle_intel.response_quality(message,next_turn['text'],plan)
        extra=0
        if quality['retry_recommended']:
            # At most one retry on a concrete high-confidence quality failure.
            extra=1
            revision_note=freestyle_intel.quality_revision_note(plan,quality,next_turn['text'])
            try:
                revised=reply(message,candidate_turns,s['topic'],mode='freestyle',
                              initial_prompt=s.get('initial_prompt',''),
                              context_note='Quality-review details: '+revision_note+'\nContext: '+plan['note'][:800])
                revised_quality=freestyle_intel.response_quality(message,revised['text'],plan)
                if not revised_quality['retry_recommended']:
                    next_turn=revised
                    quality=revised_quality
            except JournalAIUnavailable:
                pass  # Keep the original valid answer on a repair-call failure.
        stats={'analysis_ms':plan.get('stats',{}).get('analysis_ms',0),
               'analysis_calls':plan.get('stats',{}).get('calls',0),
               'gemini_calls':1+extra+plan.get('stats',{}).get('calls',0),
               'quality_retry':extra,
               'tokens':plan.get('stats',{}).get('tokens',0),
               'total_ms':round((_time.perf_counter()-_started)*1000,1)}
        try:freestyle_intel.record_success(s,plan,next_turn['text'],quality,stats)
        except Exception:pass  # Preserve the valid member conversation if derived metadata fails.
    else:
        try:next_turn=reply(message,candidate_turns,s['topic'],mode=s.get('mode','guided'),initial_prompt=s.get('initial_prompt',''))
        except JournalAIUnavailable as exc:raise HTTPException(503,str(exc))
    s['turns'].extend([{'role':'member','text':message,'at':now},{'role':'assistant',**next_turn,'at':time.time()}])
    s['updated_at']=time.time();persist(user,s);return s
@router.post('/api/interactive-journaling/sessions/{sid}/choose-prompt')
def choose_gratitude_prompt(sid:str,request:Request,user:int=Depends(member)):
    """Replace the one unaddressed opening question, not the conversation."""
    origin(request);s=load(user,sid)
    if s.get('mode')!='gratitude':raise HTTPException(409,'Choose for Me is available in Gratitude Journaling only')
    if s['completed'] or any(t.get('role')=='member' for t in s['turns']):
        raise HTTPException(409,'This conversation has already begun')
    current=s.get('initial_prompt','')
    recent=_recent_gratitude_prompts(user)+(s.get('prompt_history') or [])
    next_prompt=choose_prompt(current=current,recent=recent)
    now=time.time()
    s['initial_prompt']=next_prompt
    s.setdefault('prompt_history',[]).append(next_prompt)
    s['turns']=[{'role':'assistant','text':next_prompt,'angle':'opening','at':now}]
    s['updated_at']=now;persist(user,s)
    return s
@router.post('/api/interactive-journaling/sessions/{sid}/new-prompt')
def new_prompt(sid:str,request:Request,user:int=Depends(member)):
    origin(request);s=load(user,sid)
    if s['completed']:raise HTTPException(409,'This session is complete')
    if s.get('mode','guided')!='guided':raise HTTPException(409,'Different question is available in Guided Journaling only')
    now=time.time()
    # Preserve the original Guided behavior and valid alternating Gemini history.
    request_turn={'role':'member','text':'Please ask me a different opening question about this topic.','at':now}
    candidate_turns=s['turns']+[request_turn]
    try:r=reply(request_turn['text'],candidate_turns,s['topic'])
    except JournalAIUnavailable as exc:raise HTTPException(503,str(exc))
    s['turns'].extend([request_turn,{'role':'assistant',**r,'at':time.time()}])
    s['updated_at']=time.time();persist(user,s);return s
class Finish(BaseModel):takeaway:str=Field(default='',max_length=5000)
@router.post('/api/interactive-journaling/sessions/{sid}/complete')
def finish(sid:str,p:Finish,request:Request,user:int=Depends(member)):
    origin(request);s=load(user,sid)
    if not s['completed']:
        s['completed']=True;s['takeaway']=p.takeaway;s['updated_at']=time.time();persist(user,s)
    return s
@router.get('/api/interactive-journaling/completed')
def completed(user:int=Depends(member)):
    return {'sessions':[r['data'] for r in storage.list_records(user,'interactive_journal_session') if r['data'].get('completed')]}
