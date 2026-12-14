"""Drop-in FastAPI router. Uses ANEIRA's EXISTING encrypted session and storage."""
import time
import uuid
from pathlib import Path
from typing import Any
from fastapi import APIRouter,HTTPException,Request
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from . import engine

router=APIRouter()
ROOT=Path(__file__).parent
API='/api/recovery-studio/affirmations'

class Start(BaseModel):
 topic:str;focus:int;feeling:str
class React(Start):
 affirmation_id:str;response:str
class Finish(Start):
 entries:list[dict[str,Any]]=Field(min_length=1,max_length=30)
 practice:str='';personal:str=''
class Save(BaseModel):
 result:dict[str,Any];consent:bool=False
class Bookmark(BaseModel):
 affirmation_id:str;consent:bool=False

def _auth(request:Request):
 import storage
 user=storage.identify(request.cookies.get('aneira_session'))
 if user is None:raise HTTPException(401,'Sign in to save to your private ANEIRA dashboard')
 return storage,user

def _origin(request:Request):
 origin=request.headers.get('origin');host=request.headers.get('host')
 if origin and host and not origin.endswith('://'+host):raise HTTPException(403,'Invalid request origin')

def _call(fn,*args,**kwargs):
 try:return fn(*args,**kwargs)
 except (ValueError,TypeError,KeyError) as ex:raise HTTPException(422,str(ex))

@router.get('/recovery-studio/affirmations')
def page():return FileResponse(ROOT/'index.html')
@router.get('/recovery-studio/affirmations/')
def page_slash():return FileResponse(ROOT/'index.html')
@router.get('/recovery-studio/affirmations/app.js')
def js():return FileResponse(ROOT/'app.js',media_type='application/javascript')
@router.get('/recovery-studio/affirmations/styles.css')
def css():return FileResponse(ROOT/'styles.css',media_type='text/css')
@router.get(API+'/catalog')
def catalog():return engine.CATALOG
@router.post(API+'/start')
def start(p:Start):return _call(engine.pathway,p.topic,p.focus,p.feeling)
@router.post(API+'/respond')
def respond(p:React):return _call(engine.respond,p.topic,p.affirmation_id,p.response,p.focus,p.feeling)
@router.post(API+'/outcome')
def outcome(p:Finish):return _call(engine.outcome,p.topic,p.focus,p.feeling,p.entries,p.practice,p.personal)
@router.get(API+'/private')
def private(request:Request):
 storage,user=_auth(request)
 return {'saved':[r for r in storage.list_records(user,'interactive_affirmation')],
         'bookmarks':[r for r in storage.list_records(user,'affirmation_bookmark')]}
@router.post(API+'/save')
def save(p:Save,request:Request):
 _origin(request)
 storage,user=_auth(request)
 if not p.consent:raise HTTPException(422,'Explicit permission is required to save')
 r=p.result
 if not isinstance(r,dict):raise HTTPException(422,'Invalid reflection')
 verified=_call(engine.outcome,r.get('topic'),_focus_index(r),r.get('feeling'),r.get('selected',[]),r.get('practice',''),r.get('personal_affirmation',''))
 key=str(uuid.uuid4())
 storage.save(user,'interactive_affirmation',key,{'result':verified,'saved_at':time.time()})
 return {'saved':True,'id':key}

def _focus_index(result):
 topic=result.get('topic');focus=result.get('focus')
 if topic not in engine.TOPICS:raise HTTPException(422,'Invalid topic')
 try:return engine.TOPICS[topic]['focus'].index(focus)
 except ValueError:raise HTTPException(422,'Invalid focus')

@router.post(API+'/bookmark')
def bookmark(p:Bookmark,request:Request):
 _origin(request)
 storage,user=_auth(request)
 if not p.consent:raise HTTPException(422,'Explicit permission is required to save')
 if p.affirmation_id not in engine.ITEM_BY_ID:raise HTTPException(422,'Unknown affirmation')
 storage.save(user,'affirmation_bookmark',p.affirmation_id,{'affirmation_id':p.affirmation_id,'saved_at':time.time()})
 return {'saved':True,'id':p.affirmation_id}
@router.delete(API+'/bookmark/{item_id}')
def unbookmark(item_id:str,request:Request):
 _origin(request)
 storage,user=_auth(request)
 if item_id not in engine.ITEM_BY_ID:raise HTTPException(422,'Unknown affirmation')
 storage.erase(user,'affirmation_bookmark',item_id)
 return {'deleted':True}
@router.delete(API+'/reflection/{record_id}')
def remove_reflection(record_id:str,request:Request):
 _origin(request)
 storage,user=_auth(request)
 # SQLite records are scoped by user, so deleting another owner's ID cannot reach their record.
 try:uuid.UUID(record_id)
 except ValueError:raise HTTPException(422,'Invalid record ID')
 storage.erase(user,'interactive_affirmation',record_id)
 return {'deleted':True}
