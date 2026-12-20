"""FastAPI routes integrated with ANEIRA's EXISTING encrypted-cookie member auth."""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
from fastapi import APIRouter,Depends,HTTPException,Request
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
import storage
from .catalog import ENVIRONMENTS,ENVIRONMENTS_BY_ID,REALMS,MASTER_STEM_IDS
from .repository import SleepSuiteRepository
router=APIRouter(tags=['Sleep & Soundscapes'])
ROOT=Path(__file__).resolve().parent.parent
@lru_cache(maxsize=1)
def get_repo():return SleepSuiteRepository(storage.DB_PATH)

def member(request:Request):
    uid=storage.identify(request.cookies.get('aneira_session'))
    if uid is None:raise HTTPException(401,'Sign in required')
    return str(uid)

def bootstrap(uid):
    base=ROOT/'static'/'audio'/'sleep_stems'
    stems={}
    for sid in MASTER_STEM_IDS:
        for ext in ('m4a','ogg','wav'):
            if (base/f'{sid}.{ext}').is_file():
                stems[sid]=f'/static/audio/sleep_stems/{sid}.{ext}';break
    repo=get_repo()
    return dict(realms=REALMS,environments=ENVIRONMENTS,available_stems=stems,
                keepalive_url='/static/audio/sleep_stems/silent_keepalive.wav',
                settings=repo.get_settings(uid),favorites=repo.favorites(uid),custom_mixes=repo.mixes(uid),last_mix=repo.get_last_mix(uid))

@router.get('/sleep-suite')
@router.get('/sleep-suite/')
def page(uid:str=Depends(member)):
    return FileResponse(ROOT/'sleep_suite'/'index.html',media_type='text/html')
@router.get('/api/sleep/bootstrap')
def config(uid:str=Depends(member)):return bootstrap(uid)
@router.get('/api/sleep/environments')
def environments(realm:str|None=None,q:str|None=None,uid:str=Depends(member)):
    rows=[e for e in ENVIRONMENTS if (not realm or e['realm']==realm) and (not q or q.casefold() in (e['name']+' '+e['subtitle']).casefold())]
    return {'count':len(rows),'environments':rows}
class SettingsPatch(BaseModel):
    last_environment_id:str|None=None
    timer_minutes:int|None=Field(None,ge=0,le=480)
    fade_out_seconds:int|None=Field(None,ge=15,le=300)
    warmth_lpf_hz:int|None=Field(None,ge=260,le=3200)
    circadian_amber:bool|None=None
    wind_down_arc:bool|None=None
    dimmer_level:float|None=Field(None,ge=0,le=1)
    rescue_environment_id:str|None=None
@router.post('/api/sleep/settings')
def settings(data:SettingsPatch,uid:str=Depends(member)):
    try:return {'settings':get_repo().save_settings(uid,data.model_dump(exclude_none=True))}
    except ValueError as exc:raise HTTPException(422,str(exc))
@router.post('/api/sleep/favorites/{environment_id}')
def favorite(environment_id:str,uid:str=Depends(member)):
    try: saved=get_repo().toggle_favorite(uid,environment_id)
    except ValueError:raise HTTPException(404,'Unknown environment')
    return {'is_favorite':saved,'favorites':get_repo().favorites(uid)}
@router.get('/api/sleep/mixes')
def mixes(uid:str=Depends(member)):return {'custom_mixes':get_repo().mixes(uid)}
class MixCreate(BaseModel):
    name:str=Field(min_length=1,max_length=60)
    base_environment_id:str
    mix:dict
    warmth_lpf_hz:int=Field(default=1200,ge=260,le=3200)
@router.post('/api/sleep/mixes',status_code=201)
def new_mix(data:MixCreate,uid:str=Depends(member)):
    try:return {'mix':get_repo().create_mix(uid,data.name,data.base_environment_id,data.mix,data.warmth_lpf_hz)}
    except ValueError as exc:raise HTTPException(422,str(exc))
class MixPatch(BaseModel):
    name:str|None=Field(None,min_length=1,max_length=60)
    base_environment_id:str|None=None
    mix:dict|None=None
    warmth_lpf_hz:int|None=Field(None,ge=260,le=3200)
class LastMix(BaseModel):
    base_environment_id:str
    mix:dict
    warmth_lpf_hz:int=Field(1200,ge=260,le=3200)
    last_played_environment_id:str|None=None
@router.put('/api/sleep/last-mix')
def last_mix(data:LastMix,uid:str=Depends(member)):
    try:return {'last_mix':get_repo().save_last_mix(uid,data.base_environment_id,data.mix,data.warmth_lpf_hz,data.last_played_environment_id)}
    except (TypeError,ValueError) as exc:raise HTTPException(422,str(exc))
@router.patch('/api/sleep/mixes/{mix_id}')
def update_mix(mix_id:int,data:MixPatch,uid:str=Depends(member)):
    try: result=get_repo().update_mix(uid,mix_id,data.model_dump(exclude_none=True))
    except (TypeError,ValueError) as exc:raise HTTPException(422,str(exc))
    if result is None:raise HTTPException(404,'Mix not found')
    return {'mix':result}
@router.delete('/api/sleep/mixes/{mix_id}')
def delete_mix(mix_id:int,uid:str=Depends(member)):
    if not get_repo().delete_mix(uid,mix_id):raise HTTPException(404,'Mix not found')
    return {'status':'ok'}
class SleepSessionCreate(BaseModel):
    environment_id:str
    custom_mix_id:int|None=None
    timer_minutes:int=Field(45,ge=0,le=480)
    duration_listened_sec:int=Field(0,ge=0,le=43200)
    used_oled_blackout:bool=False
    used_rescue_mode:bool=False
    rest_rating:int|None=Field(None,ge=1,le=5)
@router.post('/api/sleep/sessions',status_code=201)
def log_session(data:SleepSessionCreate,uid:str=Depends(member)):
    try:return {'session_id':get_repo().log(uid,data.model_dump())}
    except ValueError as exc:raise HTTPException(422,str(exc))
