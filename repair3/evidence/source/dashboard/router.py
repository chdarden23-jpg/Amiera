"""ANEIRA private dashboard: encrypted, tenant-isolated records and truthful progress."""
import ast, json, os, re, time, uuid
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Literal
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import storage, membership, intelligence as intel
from aneira_education.content import modules as education_modules, module_chapters, chapter, build_pages
from aneira_education.models import ReaderProgress
from sqlalchemy.orm import Session
from dashboard import daily_affirmation_engine as daily_affirm

router=APIRouter()
_EDUCATION_ENGINE=None
def configure_education_engine(engine):
 global _EDUCATION_ENGINE
 _EDUCATION_ENGINE=engine
HERE=Path(__file__).parent
ROOT=HERE.parent
CATEGORIES=['Emotional healing and regulation','Self-worth and self-esteem','Self-trust and confidence','Identity rebuilding','Personal autonomy and independence','Boundaries and assertiveness','Financial rebuilding and independence','Career and professional development','Education and personal growth','Physical well-being','Daily routines and self-care','Social reconnection','Healthy relationships and trust','Spiritual reconnection and meaning','Creativity, hobbies, and rediscovering interests','Decision-making and personal agency','Rebuilding safety and stability','Personal achievements and future planning','Recovery and restoration milestones','Rest and restorative sleep','My Own Goal — Free Entry']
FEELINGS=['Calm','Hopeful','Grounded','Tender','Grateful','Proud','Uncertain','Overwhelmed','Anxious','Sad','Angry','Lonely','Numb','Exhausted','Conflicted','Something else']
TOPIC_WORDS={
 'safety':['safety','safe','stability','fear','threat','protect'],
 'boundaries':['boundar','autonomy','independen','agency','choice','trust'],
 'identity':['identity','self-worth','esteem','confidence','self-trust','creativ','hobb'],
 'regulation':['emotion','anxious','anger','overwhelm','stress','healing','sleep','calm'],
 'relationship':['relationship','social','reconnect','grief','lonely','trust'],
 'finance':['financial','career','work','occupation','money','employment'],
 'spiritual':['spirit','meaning','purpose','faith'],
 'physical':['physical','sleep','health','exercise','self-care','routine'],
}

def user_id(req:Request)->int:
 user=storage.identify(req.cookies.get('aneira_session'))
 if user is None:raise HTTPException(401,'Please sign in to access your private dashboard')
 return user

def protect(req:Request):
 origin=req.headers.get('origin')
 if origin:
  from urllib.parse import urlsplit
  supplied=urlsplit(origin);host=req.headers.get('host','')
  if supplied.scheme not in ('https','http') or supplied.netloc!=host:
   raise HTTPException(403,'Request origin not allowed')
 if os.environ.get('ANEIRA_DEMO_MODE')=='1':raise HTTPException(403,'Demo mode does not persist personal records')
 if not os.environ.get('ANEIRA_DATABASE') and os.environ.get('ANEIRA_INSECURE_LOCAL')!='1':
  raise HTTPException(503,'Persistent encrypted account storage is not configured. No changes were saved.')

def collection(user:int,kind:str):return storage.list_records(user,kind)
def safe_text(s,n=3000):return str(s or '').strip()[:n]
def pct(a,b):return round(100*a/b) if b else 0

def relevance(*values):
 text=' '.join(str(s or '') for s in values).lower()
 scored=sorted([(sum(1 for needle in words if needle in text),topic) for topic,words in TOPIC_WORDS.items()],reverse=True)
 topics=[topic for score,topic in scored if score][:2]
 return topics or ['identity']

def recommendations(category='',title='',feeling=''):
 topics=relevance(category,title,feeling)
 entries=[{'title':'Education Center — Module I','type':'education','url':'/education/module01','reason':f'Related to {topics[0]}'}]
 if 'regulation' in topics or feeling in ('Overwhelmed','Anxious','Sad','Angry','Conflicted'):
  entries.append({'title':'Emotion-Led Interactives','type':'studio','url':'/emotions/','reason':'Explore an experience chosen by you'})
 if 'identity' in topics or 'boundaries' in topics:
  entries.append({'title':'Interactive Affirmations','type':'studio','url':'/recovery-studio/affirmations/','reason':'Explore words at your own pace'})
 return entries

class Checkin(BaseModel):
 timezone_offset:int=Field(default=0,ge=-840,le=840)
 feeling:str=Field(min_length=1,max_length=80)
 own_words:str=Field(default='',max_length=2500)
 notes:str=Field(default='',max_length=4000)
class GoalUpdate(BaseModel):
 goal_id:str=Field(min_length=32,max_length=36)
 note:str=Field(min_length=1,max_length=3000)
 progress:int=Field(ge=0,le=100)

class Step(BaseModel):
 id:str=Field(default_factory=lambda:uuid.uuid4().hex)
 title:str=Field(min_length=1,max_length=260)
 done:bool=False
 completed_at:float|None=None
class Goal(BaseModel):
 id:str|None=None
 title:str=Field(min_length=1,max_length=260)
 description:str=Field(default='',max_length=4000)
 category:str=Field(default='',max_length=160)
 custom_category:str=Field(default='',max_length=160)
 target_date:str=Field(default='',max_length=10)
 status:Literal['active','paused','completed']='active'
 steps:list[Step]=Field(default_factory=list,max_length=100)
 notes:str=Field(default='',max_length=4000)
 remind:bool=False
class Journal(BaseModel):
 id:str|None=None
 title:str=Field(default='',max_length=200)
 text:str=Field(min_length=1,max_length=12000)
 prompt:str=Field(default='',max_length=700)
 kind:Literal['free','guided']='free'
 journal_id:str=Field(default='',max_length=30)
 status:Literal['draft','complete']='complete'
class AssessmentSnapshot(BaseModel):
 instrument:Literal['rcdi','ipsd']
 answered:int=Field(ge=0,le=30)
 completed:bool=False
 answers:dict[str,str]=Field(default_factory=dict)
 # Only explicitly saved response drafts are stored, encrypted and account scoped.
class Reflection(BaseModel):
 title:str=Field(default='',max_length=200)
 text:str=Field(min_length=1,max_length=5000)

def checkin_metrics(checkins):
 """Per-day engagement only, not a score of recovery or emotional wellness.
 Stored timezone offsets apply to the original check-in dates. Legacy dates use UTC.
 """
 day_summary={}
 for record in checkins:
  d=record['data'];offset=d.get('timezone_offset',0)
  try:offset=int(offset)
  except (ValueError,TypeError):offset=0
  if not -840<=offset<=840:offset=0
  stamp=float(d.get('timestamp') or record['updated'])
  day=d.get('local_date') or (datetime.fromtimestamp(stamp,timezone.utc)-timedelta(minutes=offset)).date().isoformat()
  if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day):continue
  has_reflection=bool((d.get('own_words') or '').strip() or (d.get('notes') or '').strip())
  day_summary[day]=max(day_summary.get(day,0),10+2*int(has_reflection))
 if checkins:
  recent=checkins[0]['data'];offset=int(recent.get('timezone_offset',0) or 0)
 else:offset=0
 offset=max(-840,min(840,offset))
 today=(datetime.now(timezone.utc)-timedelta(minutes=offset)).date()
 current=today
 if current.isoformat() not in day_summary:current-=timedelta(days=1)
 streak=0
 while current.isoformat() in day_summary:
  streak+=1;current-=timedelta(days=1)
 week=[(today-timedelta(days=i)).isoformat() for i in range(6,-1,-1)]
 return {'streak':streak,'total_points':sum(day_summary.values()),'week_points':sum(day_summary.get(d,0) for d in week),
  'total_days':len(day_summary),'today_completed':today.isoformat() in day_summary,
  'days':[{'date':d,'completed':d in day_summary,'points':day_summary.get(d,0)} for d in week],
  'explanation':'10 engagement points for one daily check-in, plus 2 for writing a reflection (at most 12 per day). This is not a clinical score.'}

@router.get('/dashboard/')
def dashboard(req:Request):
 user_id(req)
 return FileResponse(HERE/'index.html',headers={'Cache-Control':'no-store'})
@router.get('/dashboard/dashboard.css')
def css(req:Request):
 user_id(req);return FileResponse(HERE/'dashboard.css',media_type='text/css')
@router.get('/dashboard/dashboard.js')
def js(req:Request):
 user_id(req);return FileResponse(HERE/'dashboard.js',media_type='text/javascript')

@router.get('/dashboard/member_home.css')
def member_home_css(req:Request):
 user_id(req);return FileResponse(HERE/'member_home.css',media_type='text/css')

@router.get('/dashboard/member_home.js')
def member_home_js(req:Request):
 user_id(req);return FileResponse(HERE/'member_home.js',media_type='text/javascript')

@router.get('/dashboard/aneira_home_lotus.png')
def member_home_lotus(req:Request):
 user_id(req);return FileResponse(HERE/'aneira_home_lotus.png',media_type='image/png')

@router.get('/dashboard/aneira_header_lotus.png')
def member_header_lotus(req:Request):
 user_id(req);return FileResponse(HERE/'aneira_header_lotus.png',media_type='image/png')

@router.get('/api/private-dashboard/state')
def state(req:Request):
 user=user_id(req)
 records=storage.list_records(user)
 bykind={}
 for r in records:bykind.setdefault(r['kind'],[]).append(r)
 ass=[]
 completed_integrated=[r for r in bykind.get('assessment',[]) if r['data'].get('type')=='integrated-66']
 draft=storage.load(user,'assessment_draft','integrated:draft') or {}
 ass.append({'id':'integrated','title':'Integrated Abuse Assessment','answered':66 if completed_integrated else min(len([v for v in draft.get('answers',{}).values() if v is not None]),66),'total':66,'completed':bool(completed_integrated),'saved_at':completed_integrated[0]['updated'] if completed_integrated else draft.get('saved_at'),'url':'/integrated-assessment/','results_url':'/integrated-assessment/?saved='+completed_integrated[0]['key'] if completed_integrated else None})
 for k,title,path in [('rcdi','Cognitive Dissonance — RCDI-30','/rcdi/'),('ipsd','Safety & Danger — IPSD-30','/ipsd/')]:
  data=storage.load(user,'dashboard_assessment',k) or {}
  ass.append({'id':k,'title':title,'answered':data.get('answered',0),'total':30,'completed':data.get('completed',False),'saved_at':data.get('saved_at'),'url':path,'results_url':None})
 # Module progress is derived from the new reader's authoritative progress table.
 education_chapters=[];modules=[];recent=[]
 with Session(_EDUCATION_ENGINE) as db:
  saved={(r.module_id,r.chapter_number):r for r in db.query(ReaderProgress).filter(ReaderProgress.user_id==str(user)).all()}
 for mod in education_modules():
  module_id=mod['module_id']; chapter_defs=module_chapters(module_id)
  completed=0;opened=0
  for item in chapter_defs:
   number=item['chapter_number']; progress=saved.get((module_id,number))
   last_page=len(build_pages(chapter(module_id,number)))
   was_opened=bool(progress); is_complete=bool(progress and progress.page_number>=last_page)
   opened+=int(was_opened);completed+=int(is_complete)
   if progress:recent.append((progress.updated_at or datetime.min.replace(tzinfo=timezone.utc),module_id,number))
   education_chapters.append({'id':f'{module_id}:{number}','chapter_number':number,'title':item['chapter_title'],
    'module_id':module_id,'completed':is_complete,'opened':was_opened,'bookmarked':False,'url':'/education/module01'})
  modules.append({'id':module_id,'title':mod['title'],'completed':completed,'total':len(chapter_defs),
   'percent':pct(completed,len(chapter_defs)),'chapter_ids':[c['chapter_number'] for c in chapter_defs]})
 total_lessons=len(education_chapters);done=sum(c['completed'] for c in education_chapters)
 opened_count=sum(c['opened'] for c in education_chapters)
 recent=[{'id':f'{mid}:{num}','title':next(c['title'] for c in education_chapters if c['module_id']==mid and c['chapter_number']==num),
  'url':'/education/module01'} for _,mid,num in sorted(recent,reverse=True)[:6]]
 emotions=bykind.get('emotion_session',[])
 emotion_progress=[{'id':r['key'],'session_id':r['data'].get('session_id'),'pathway_id':r['data'].get('pathway_id'),'step':r['data'].get('state',{}).get('step',0),'completed':bool(r['data'].get('completed')),'saved_at':r['updated']} for r in emotions]
 affirmations=bykind.get('interactive_affirmation',[])
 # Coverage reflects visited pathways out of five, not a score for emotional healing.
 affirmed_topics=set()
 for r in affirmations:
  value=r['data'].get('result',{}).get('topic')
  if value:affirmed_topics.add(str(value))
 activity=bykind.get('activity',[])
 guided=[r for r in activity if r['data'].get('kind')=='journal' and r['data'].get('completed')]
 journaling=bykind.get('journal_entry',[])+bykind.get('dashboard_journal',[])
 guided_ids={r['data'].get('journal_id') for r in bykind.get('dashboard_journal',[]) if r['data'].get('kind')=='guided'}
 guided_ids|={r['data'].get('item_id') for r in guided}
 guided_ids.discard(None)
 goals=[g for g in bykind.get('dashboard_goal',[]) if g['data'].get('scope','mainstream')=='mainstream']
 goal_updates=[g for g in bykind.get('dashboard_goal_update',[]) if g['data'].get('scope','mainstream')=='mainstream']
 checkins=bykind.get('dashboard_checkin',[])
 last=checkins[0]['data'] if checkins else {}
 emotions_count=Counter(r['data'].get('feeling') for r in checkins if r['data'].get('feeling'))
 mood_insights=[]
 if len(checkins)>=3:
  common,n=emotions_count.most_common(1)[0]
  mood_insights.append(f'“{common}” appears in {n} of your {len(checkins)} saved check-ins. You may wish to explore experiences that speak to that feeling.')
   # No diagnosis, no inference about improvement.
 membership_data=membership.summary_for_user(user)
 with storage.connect() as conn:
  sub=conn.execute('SELECT plan_code,status,period_end FROM aneira_subscriptions WHERE user_id=? ORDER BY updated DESC LIMIT 1',(user,)).fetchone()
 if sub:membership_data['subscription']={'plan_code':sub['plan_code'],'status':sub['status'],'period_end':sub['period_end']}
 items=[]
 for kind,label in [('assessment','Assessment result'),('dashboard_assessment','Assessment progress'),('emotion_session','Emotional roadmap'),('interactive_affirmation','Affirmation reflection'),('affirmation_bookmark','Favorite affirmation'),('journal_entry','Guided journal'),('dashboard_journal','Journal entry'),('dashboard_checkin','Emotional check-in'),('dashboard_goal','Goal'),('dashboard_goal_update','Goal progress update'),('dashboard_reflection','Personal reflection'),('grief_activity','Grief Hub activity')]:
  for r in bykind.get(kind,[]):
   if kind in ('dashboard_goal','dashboard_goal_update') and r['data'].get('scope','mainstream')!='mainstream':continue
   data=r['data'];items.append({'id':r['key'],'kind':kind,'type':label,'title':safe_text(data.get('title') or data.get('feeling') or data.get('journal_id') or data.get('instrument') or data.get('result',{}).get('topic') or label,120),'updated':r['updated'],'deletable':kind.startswith('dashboard_'),'url':({'assessment':'/assessments/','dashboard_assessment':'/assessments/','emotion_session':'/emotions/','interactive_affirmation':'/recovery-studio/affirmations/','affirmation_bookmark':'/recovery-studio/affirmations/','journal_entry':'/#studio','grief_activity':'/grief-hub/'}.get(kind)),'preview':safe_text(data.get('text') or data.get('own_words') or data.get('notes') or '',180)})
 items.sort(key=lambda x:x['updated'],reverse=True)
 return {'membership':membership_data,'assessments':ass,
  'education':{'completed':done,'opened':opened_count,'total':total_lessons,'percentage':pct(done,total_lessons),'modules':modules,'chapters':education_chapters,'recent':recent},
  'studio':{'emotions':emotion_progress,'emotions_completed':sum(x['completed'] for x in emotion_progress),'affirmations_count':len(affirmations),'affirmation_pathways_visited':len(affirmed_topics),'affirmation_total_pathways':5,'affirmation_bookmarks':len(bykind.get('affirmation_bookmark',[])),'guided_completed':len(guided_ids),'guided_total':len(intel.JOURNALS),'guided_percent':pct(len(guided_ids),len(intel.JOURNALS)),'journal_count':len(journaling)},
  'checkins':[{'id':r['key'],**r['data']} for r in checkins], 'checkin_metrics':checkin_metrics(checkins), 'goals':[{'id':r['key'],**r['data']} for r in goals], 'goal_updates':[{'id':r['key'],**r['data']} for r in goal_updates],
  'journals':[{'id':r['key'],**r['data']} for r in journaling if r['kind']=='dashboard_journal'],
  'items':items,'recommendations':([] if last.get('universal_version')==1 else recommendations(*( [last.get('feeling','')] )) if last else recommendations()),
  'mood_insights':mood_insights,'categories':CATEGORIES,'feelings':FEELINGS,'storage_ready':bool(os.getenv('ANEIRA_DATABASE')) or os.getenv('ANEIRA_INSECURE_LOCAL')=='1'}

@router.post('/api/private-dashboard/checkins')
def new_checkin(p:Checkin,req:Request):
 user=user_id(req);protect(req)
 if p.feeling not in FEELINGS:raise HTTPException(422,'Choose a listed emotion; you can add your own words as well')
 rid=uuid.uuid4().hex
 stamp=time.time()
 local_date=(datetime.fromtimestamp(stamp,timezone.utc)-timedelta(minutes=p.timezone_offset)).date().isoformat()
 storage.save(user,'dashboard_checkin',rid,{'feeling':p.feeling,'own_words':p.own_words,'notes':p.notes,'timestamp':stamp,'local_date':local_date,'timezone_offset':p.timezone_offset})
 return {'id':rid,'saved':True}

@router.post('/api/private-dashboard/goals')
def save_goal(p:Goal,req:Request):
 user=user_id(req);protect(req)
 if p.target_date:
  try:datetime.strptime(p.target_date,'%Y-%m-%d')
  except ValueError:raise HTTPException(422,'Invalid target date')
 if p.id:
  try:uuid.UUID(hex=p.id)
  except ValueError:raise HTTPException(422,'Invalid goal identifier')
  existing=storage.load(user,'dashboard_goal',p.id)
  if not existing:raise HTTPException(404,'Goal does not belong to this account')
  if existing.get('scope','mainstream')!='mainstream':raise HTTPException(404,'Goal not found')
  created=existing.get('created_at',time.time())
 else:created=time.time()
 rid=p.id or uuid.uuid4().hex
 details={**(existing if p.id else {}),**p.model_dump(exclude={'id'})};details['scope']='mainstream';details['created_at']=created;details['updated_at']=time.time()
 if p.status=='completed':details['completed_at']=time.time()
 for step in details['steps']:
  if step['done'] and not step.get('completed_at'):step['completed_at']=time.time()
 storage.save(user,'dashboard_goal',rid,details)
 return {'saved':True,'id':rid,'recommended_resources':recommendations(p.category,p.title)}

@router.post('/api/private-dashboard/goals/updates')
def update_goal_progress(p:GoalUpdate,req:Request):
 user=user_id(req);protect(req)
 try:uuid.UUID(hex=p.goal_id)
 except ValueError:raise HTTPException(422,'Invalid goal')
 goal=storage.load(user,'dashboard_goal',p.goal_id)
 if goal is None or goal.get('scope','mainstream')!='mainstream':raise HTTPException(404,'Goal not found')
 key=uuid.uuid4().hex
 timestamp=time.time()
 storage.save(user,'dashboard_goal_update',key,{'scope':'mainstream','goal_id':p.goal_id,'note':p.note.strip(),'progress':p.progress,'timestamp':timestamp})
 return {'saved':True,'id':key,'progress':p.progress}

@router.post('/api/private-dashboard/journals')
def new_journal(p:Journal,req:Request):
 user=user_id(req);protect(req)
 if p.kind=='guided' and p.journal_id not in {j['journal_id'] for j in intel.JOURNALS}:raise HTTPException(422,'Unknown guided journaling experience')
 if p.id:
  try:uuid.UUID(hex=p.id)
  except ValueError:raise HTTPException(422,'Invalid journal ID')
  old=storage.load(user,'dashboard_journal',p.id)
  if old is None:raise HTTPException(404,'Journal entry does not belong to this account')
  created=old.get('saved_at',time.time())
 else:created=time.time()
 rid=p.id or uuid.uuid4().hex
 storage.save(user,'dashboard_journal',rid,{**p.model_dump(exclude={'id'}),'saved_at':created,'updated_at':time.time()})
 return {'saved':True,'id':rid,'status':p.status}

@router.post('/api/private-dashboard/reflections')
def new_reflection(p:Reflection,req:Request):
 user=user_id(req);protect(req)
 rid=uuid.uuid4().hex
 storage.save(user,'dashboard_reflection',rid,{**p.model_dump(),'saved_at':time.time()})
 return {'saved':True,'id':rid}

@router.post('/api/private-dashboard/lesson')
def retired_legacy_lesson():
 raise HTTPException(410,'Old lesson endpoint retired; use the Module I reader progress API')


@router.post('/api/private-dashboard/assessment')
def save_assessment(p:AssessmentSnapshot,req:Request):
 user=user_id(req);protect(req)
 # Explicit opt-in. Progress only: no question answers, no fabricated score.
 prefix='R' if p.instrument=='rcdi' else 'Q'
 codes={'A','B','C','D'} if p.instrument=='rcdi' else {'A','B','C','D','E'}
 if len(p.answers)>30 or any(k not in {f'{prefix}{i:02d}' for i in range(1,31)} or v not in codes for k,v in p.answers.items()):raise HTTPException(422,'Invalid assessment responses')
 if p.answered != len(p.answers) or p.completed != (p.answered==30):raise HTTPException(422,'Assessment progress did not match the saved answers')
 storage.save(user,'dashboard_assessment',p.instrument,{**p.model_dump(),'saved_at':time.time()})
 return {'saved':True,'instrument':p.instrument}

@router.get('/api/private-dashboard/recommendations')
def get_recs(req:Request,category:str='',title:str='',feeling:str=''):
 user_id(req);return {'items':recommendations(category[:160],title[:260],feeling[:80])}

@router.delete('/api/private-dashboard/record/{kind}/{id}')
def delete_record(kind:str,id:str,req:Request):
 user=user_id(req);protect(req)
 if kind not in {'dashboard_checkin','dashboard_goal','dashboard_journal','dashboard_reflection','dashboard_assessment','dashboard_goal_update'}:
  raise HTTPException(403,'This record is managed by its original ANEIRA module')
 if not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',id):raise HTTPException(422,'Invalid record reference')
 record=storage.load(user,kind,id)
 if record is None:raise HTTPException(404,'No matching private record')
 if kind in ('dashboard_goal','dashboard_goal_update') and record.get('scope','mainstream')!='mainstream':raise HTTPException(404,'No matching private record')
 if kind=='dashboard_goal':
  for record in storage.list_records(user,'dashboard_goal_update'):
   if record['data'].get('goal_id')==id and record['data'].get('scope','mainstream')=='mainstream':storage.erase(user,'dashboard_goal_update',record['key'])
 storage.erase(user,kind,id)
 return {'deleted':True}

@router.get('/api/private-dashboard/assessment/{instrument}/draft')
def assessment_draft(instrument:str,req:Request):
 user=user_id(req)
 if instrument not in ('rcdi','ipsd'):raise HTTPException(404,'Assessment not found')
 data=storage.load(user,'dashboard_assessment',instrument)
 return {'saved':bool(data),'answers':data.get('answers',{}) if data else {},'completed':data.get('completed',False) if data else False}

@router.get('/api/private-dashboard/journaling/prompts')
def guided_journal_catalog(req:Request):
 user_id(req)
 result=[]
 for j in intel.JOURNALS:
  try: prompts=ast.literal_eval(j['prompts']) if isinstance(j['prompts'],str) else j['prompts']
  except (ValueError,SyntaxError):prompts=[]
  result.append({'journal_id':j['journal_id'],'title':j['title'],'domain':j['domain'],'prompts':prompts})
 return {'items':result}

class Guidance(BaseModel):
 title:str=Field(min_length=1,max_length=260)
 category:str=Field(default='',max_length=160)
 description:str=Field(default='',max_length=4000)
@router.post('/api/private-dashboard/goal-guidance')
def guide_goal(p:Guidance,req:Request):
 user_id(req)
 # Deterministic, category-aware and title-aware suggestions; NOT AI-simulated guidance.
 topics=relevance(p.category,p.title,p.description)
 basis={'regulation':['Choose one moment or setting where you would like more ease','Try one brief grounding or reflection practice','Notice what felt useful and change the approach if needed'],
  'identity':['Write down one thing you want to explore on your terms','Choose one small experiment that fits your interests','Reflect on what you enjoyed, without grading yourself'],
  'safety':['Name one practical area where you want more control','Identify a small, personally safe first action','Revisit the plan and adjust it as circumstances change'],
  'boundaries':['Choose one low-pressure situation for a small decision','Write out your preferred words or boundaries','Reflect on how the choice aligned with your values'],
  'finance':['Define a specific financial or career outcome in your own words','Identify information or resources you want to gather','Choose one achievable next task and review your options'],
  'relationship':['Choose what kind of connection you want to nurture','Identify a small optional way to reconnect on your terms','Notice what feels supportive and respect your limits'],
  'physical':['Choose one body-care or routine change that fits your capacity','Set up the smallest practical starting step','Notice what works for you and adapt without pressure'],
  'spiritual':['Identify a practice or source of meaning you want to explore','Choose a quiet moment for exploration or reflection','Write down what felt meaningful to you']}
 steps=basis.get(topics[0],basis['identity'])
 return {'steps':steps,'resources':recommendations(p.category,p.title),'method':'Category and keyword rules tied to existing ANEIRA curriculum; suggestions are entirely optional and editable'}


# Universal member daily check-in: isolated from the original DV content.
class UniversalDailyCheckin(BaseModel):
 timezone_offset:int=Field(default=0,ge=-840,le=840)
 feelings:list[str]=Field(default_factory=list,max_length=12)
 other_feeling:str=Field(default='',max_length=250)
 energy:int=Field(ge=1,le=10)
 stress:int=Field(ge=1,le=10)
 clarity:int=Field(ge=1,le=10)
 physical:int=Field(ge=1,le=10)
 sleep_hours:float=Field(ge=0,le=24)
 sleep_quality:Literal['Poor','Fair','Good','Excellent']
 focus:list[str]=Field(default_factory=list,max_length=8)
 custom_focus:str=Field(default='',max_length=240)
 reflection:str=Field(default='',max_length=3000)

UNIVERSAL_FEELINGS=('Happy','Calm','Peaceful','Hopeful','Motivated','Grateful','Confident','Focused','Excited','Content','Proud','Inspired','Curious','Relaxed','Loved','Optimistic','Anxious','Overwhelmed','Sad','Irritable','Tired','Stressed','Frustrated','Lonely','Uncertain','Restless','Disconnected','Disappointed','Nervous','Exhausted','Conflicted','Angry','Numb')
UNIVERSAL_FOCUS=('Work','Relationships','Health','Finances','Rest','Self-Care','Family','Learning','Creativity','Fitness','Organization','Personal Growth','Home','Spirituality','Other')

def _save_checkin_and_affirmation(user, record_id, checkin, affirmation, day, timestamp):
 """Transactionally upsert the existing check-in and the canonical encrypted affirmation.
 Uses the existing user-scoped records table; no schema changes or legacy rewrites.
 """
 from dashboard import affirmation_intelligence as affirmation_intel
 original=storage.load(user,daily_affirm.KIND,day) or {}
 saved={**affirmation,'created_at':original.get('created_at',timestamp),'updated_at':timestamp}
 payloads=[('dashboard_checkin',record_id,checkin),(daily_affirm.KIND,day,saved)]
 with storage.connect() as conn:
  affirmation_intel.save_daily_in_transaction(conn,user,day,saved,timestamp)
  for kind,key,data in payloads:
   encrypted=storage.FERNET.encrypt(json.dumps(data,ensure_ascii=False).encode())
   conn.execute("INSERT INTO records(user_id,kind,item_key,payload,updated) VALUES(?,?,?,?,?) ON CONFLICT(user_id,kind,item_key) DO UPDATE SET payload=excluded.payload, updated=excluded.updated",
     (user,kind,key,encrypted,timestamp))
 return saved

@router.get('/dashboard/daily-check-in')
def universal_checkin_page(req:Request):
 user_id(req)
 return FileResponse(HERE/'daily_checkin.html',headers={'Cache-Control':'no-store'})

@router.get('/dashboard/daily-check-in.css')
def universal_checkin_css(req:Request):
 user_id(req)
 return FileResponse(HERE/'daily_checkin.css',media_type='text/css',headers={'Cache-Control':'no-store'})

@router.get('/dashboard/daily-check-in.js')
def universal_checkin_js(req:Request):
 user_id(req)
 return FileResponse(HERE/'daily_checkin.js',media_type='text/javascript',headers={'Cache-Control':'no-store'})

@router.get('/api/private-dashboard/universal-checkin')
def universal_checkin_state(req:Request,timezone_offset:int=0):
 user=user_id(req)
 offset=max(-840,min(840,timezone_offset))
 today=(datetime.now(timezone.utc)-timedelta(minutes=offset)).date().isoformat()
 records=storage.list_records(user,'dashboard_checkin')
 current=next((r['data'] for r in records if r['data'].get('local_date')==today and r['data'].get('universal_version')==1),None)
 if current:
  from dashboard import affirmation_intelligence as affirmation_intel
  canonical=affirmation_intel.load_daily(user,today) or storage.load(user,daily_affirm.KIND,today)
  if canonical:current={**current,'affirmation':canonical['full_text']}
 metrics=checkin_metrics(records)
 return {'today':today,'current':current,'streak':metrics['streak'],'days':metrics['days']}

@router.post('/api/private-dashboard/universal-checkin')
def universal_checkin_save(p:UniversalDailyCheckin,req:Request):
 user=user_id(req);protect(req)
 if len(set(p.feelings))!=len(p.feelings) or any(x not in UNIVERSAL_FEELINGS for x in p.feelings):
  raise HTTPException(422,'Choose valid feelings')
 if not p.feelings and not p.other_feeling.strip():
  raise HTTPException(422,'Choose a feeling or describe it in your own words')
 if len(set(p.focus))!=len(p.focus) or any(x not in UNIVERSAL_FOCUS for x in p.focus):
  raise HTTPException(422,'Choose valid focus areas')
 if not p.focus and not p.custom_focus.strip():
  raise HTTPException(422,'Choose or write your focus for today')
 stamp=time.time()
 today=(datetime.fromtimestamp(stamp,timezone.utc)-timedelta(minutes=p.timezone_offset)).date().isoformat()
 old=next((r for r in storage.list_records(user,'dashboard_checkin') if r['data'].get('local_date')==today and r['data'].get('universal_version')==1),None)
 rid=old['key'] if old else uuid.uuid4().hex
 from dashboard import affirmation_intelligence as affirmation_intel
 affirmation=affirmation_intel.compose_daily(user,p,today)
 record={**p.model_dump(),'universal_version':1,'feeling':p.feelings[0] if p.feelings else 'Something else','own_words':p.other_feeling,'notes':p.reflection,'timestamp':stamp,'local_date':today,'affirmation':affirmation['full_text']}
 saved=_save_checkin_and_affirmation(user,rid,record,affirmation,today,stamp)
 return {'saved':True,'id':rid,'local_date':today,'affirmation':saved['full_text']}


# Universal daily check-in patterns: private, account-scoped and separate from DV journals.
@router.get('/dashboard/check-in-patterns')
def universal_checkin_patterns_page(req:Request):
 user_id(req)
 return FileResponse(HERE/'checkin_patterns.html',headers={'Cache-Control':'no-store'})

@router.get('/dashboard/check-in-patterns.js')
def universal_checkin_patterns_js(req:Request):
 user_id(req)
 return FileResponse(HERE/'checkin_patterns.js',media_type='text/javascript',headers={'Cache-Control':'no-store'})

@router.get('/api/private-dashboard/universal-checkin-patterns')
def universal_checkin_patterns_data(req:Request):
 user=user_id(req)
 all_records=storage.list_records(user,'dashboard_checkin')
 # Keep the Check-In's original streak calculation; do not change its brain.
 metrics=checkin_metrics(all_records)
 rows=sorted(all_records,key=lambda x:(x['data'].get('local_date') or '', x['data'].get('universal_version')==1),reverse=True)
 seen=set();daily=[]
 for record in rows:
  data=record['data'];offset=data.get('timezone_offset',0)
  try:offset=int(offset)
  except (TypeError,ValueError):offset=0
  offset=max(-840,min(840,offset))
  stamp=float(data.get('timestamp') or record['updated'])
  day=data.get('local_date') or (datetime.fromtimestamp(stamp,timezone.utc)-timedelta(minutes=offset)).date().isoformat()
  if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(day)) or day in seen:continue
  seen.add(day)
  if data.get('universal_version')==1:
   row={'date':day,'feelings':data.get('feelings',[]),'focus':data.get('focus',[]),
    'energy':data.get('energy'),'stress':data.get('stress'),'clarity':data.get('clarity'),
    'physical':data.get('physical'),'sleep_hours':data.get('sleep_hours'),'sleep_quality':data.get('sleep_quality')}
  else:
   # Historical check-ins predate the newer numerical assessment. Preserve the date
   # and actual saved feeling, but never treat absent numerical values as zero.
   row={'date':day,'feelings':[data['feeling']] if data.get('feeling') else [],'focus':[],
    'energy':None,'stress':None,'clarity':None,'physical':None,'sleep_hours':None,'sleep_quality':None}
  daily.append(row)
  if len(daily)>=90:break
 return {'days':daily,'count':metrics['total_days'],'streak':metrics['streak']}

# Daily routine contracts: stable routine/step IDs and account-scoped daily completion.
class DailyRoutineInput(BaseModel):
 name:str=Field(min_length=1,max_length=120)
 steps:list[str]=Field(min_length=1,max_length=60)

class RoutineCheckOff(BaseModel):
 routine_id:str=Field(min_length=1,max_length=64)
 step_id:str=Field(min_length=1,max_length=64)
 local_date:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
 completed:bool

@router.get('/api/private-dashboard/routines')
def daily_routines(req:Request):
 user=user_id(req)
 today=datetime.now(timezone.utc).date().isoformat()
 # The browser supplies its local date for check-offs; the query may supply that date.
 date=req.query_params.get('local_date',today)
 try:datetime.strptime(date,'%Y-%m-%d')
 except ValueError:raise HTTPException(422,'Invalid date')
 routines=[r for r in storage.list_records(user,'dashboard_daily_routine') if r['data'].get('scope','mainstream')=='mainstream']
 checks={r['key']:r['data'] for r in storage.list_records(user,'dashboard_routine_checkoff') if r['data'].get('local_date')==date}
 result=[]
 for r in routines:
  data=r['data'];rid=r['key'];steps=[]
  for step in data.get('steps',[]):
   key=f"{rid}:{date}:{step['id']}"
   steps.append({**step,'completed':bool(checks.get(key,{}).get('completed',False)),'recorded':key in checks})
  result.append({'id':rid,'name':data.get('name','Routine'),'steps':steps,'created_at':data.get('created_at')})
 return {'routines':result,'local_date':date}

@router.post('/api/private-dashboard/routines')
def save_daily_routine(p:DailyRoutineInput,req:Request):
 user=user_id(req);protect(req)
 name=p.name.strip();steps=[s.strip() for s in p.steps]
 if not name or any(not s or len(s)>240 for s in steps):raise HTTPException(422,'Routine name and steps are required (240 characters maximum per step).')
 rid=uuid.uuid4().hex
 record={'schema_version':1,'scope':'mainstream','name':name,'created_at':time.time(),'steps':[{'id':uuid.uuid4().hex,'text':s} for s in steps], 'links':{'goal_ids':[],'checkin_ids':[],'affirmation_ids':[],'tool_ids':[]}}
 storage.save(user,'dashboard_daily_routine',rid,record)
 return {'saved':True,'id':rid}

@router.post('/api/private-dashboard/routines/check-off')
def save_routine_checkoff(p:RoutineCheckOff,req:Request):
 user=user_id(req);protect(req)
 try:datetime.strptime(p.local_date,'%Y-%m-%d')
 except ValueError:raise HTTPException(422,'Invalid date')
 routine=next((r for r in storage.list_records(user,'dashboard_daily_routine') if r['key']==p.routine_id),None)
 if not routine or routine['data'].get('scope','mainstream')!='mainstream' or p.step_id not in {s['id'] for s in routine['data'].get('steps',[])}:raise HTTPException(404,'Routine step not found')
 key=f'{p.routine_id}:{p.local_date}:{p.step_id}'
 storage.save(user,'dashboard_routine_checkoff',key,{'schema_version':1,'routine_id':p.routine_id,'step_id':p.step_id,'local_date':p.local_date,'completed':p.completed,'updated_at':time.time()})
 return {'saved':True,'routine_id':p.routine_id,'step_id':p.step_id,'completed':p.completed}

# Authenticated Daily Toolbox routes share existing encrypted ANEIRA member records.
from dashboard.toolbox import router as daily_toolbox_router
router.include_router(daily_toolbox_router)
