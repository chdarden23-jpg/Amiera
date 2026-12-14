"""Member-only mainstream Affirmation Intelligence routes; recovery system untouched."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse,RedirectResponse
from pydantic import BaseModel, Field
from dashboard.router import user_id, protect
from dashboard import affirmation_intelligence as engine

router=APIRouter()
HERE=Path(__file__).parent

class Calibrate(BaseModel):
    feeling_now:str=Field(default='',max_length=45)
    need_now:str=Field(default='',max_length=55)
    feeling_text:str=Field(default='',max_length=350)
    need_text:str=Field(default='',max_length=350)
    use_checkin:bool=False
    timezone_offset:int=Field(default=0,ge=-840,le=840)
    previous_id:str=Field(default='',max_length=32)
    local_date:str=Field(default='',max_length=10)

class VaultSave(BaseModel):
    calibration_id:str=Field(min_length=32,max_length=32)
    card_type:str


def checked_date(text):
    if not text:return date.today().isoformat()
    try:return date.fromisoformat(text).isoformat()
    except ValueError:raise HTTPException(422,'Invalid calendar date')

@router.get('/affirmations')
@router.get('/affirmations/')
def main_page(req:Request):
    user_id(req)
    return FileResponse(HERE/'affirmation_calibrator.html',headers={'Cache-Control':'no-store'})

@router.get('/dashboard/affirmation-intelligence.css')
def css(req:Request):
    user_id(req)
    return FileResponse(HERE/'affirmation_intelligence.css',media_type='text/css')

@router.get('/dashboard/affirmation-intelligence.js')
def js(req:Request):
    user_id(req)
    return FileResponse(HERE/'affirmation_intelligence.js',media_type='text/javascript')

@router.get('/breathing')
@router.get('/breathing/')
def breathing(req:Request):
    return RedirectResponse('/breathing-bubble',status_code=307)

@router.get('/dashboard/affirmation-breathing.css')
def breathing_css(req:Request):
    return FileResponse(HERE/'affirmation_breathing.css',media_type='text/css')

@router.get('/dashboard/affirmation-breathing.js')
def breathing_js(req:Request):
    return FileResponse(HERE/'affirmation_breathing.js',media_type='text/javascript')

@router.get('/api/private-dashboard/affirmation-checkin')
def checkin(req:Request,local_date:str=''):
    member=user_id(req)
    day=checked_date(local_date)
    return {'date':day,'checkin':engine._today_checkin(member,day),
            'daily_affirmation':engine.load_daily(member,day)}

@router.get('/api/private-dashboard/affirmation-daily')
def canonical(req:Request,local_date:str=''):
    member=user_id(req)
    day=checked_date(local_date)
    return {'affirmation':engine.load_daily(member,day)}

@router.post('/api/private-dashboard/affirmation-calibrate')
def calibrate(p:Calibrate,req:Request):
    member=user_id(req);protect(req)
    if p.feeling_now and p.feeling_now not in engine.FEELINGS:
        raise HTTPException(422,'Choose a listed feeling or write your own description')
    if p.need_now and p.need_now not in engine.NEEDS:
        raise HTTPException(422,'Choose a listed need or write your own description')
    if not (p.feeling_now or p.feeling_text.strip()) or not (p.need_now or p.need_text.strip()):
        raise HTTPException(422,'Name both your current state and your need')
    if p.previous_id and not re.fullmatch(r'[0-9a-f]{32}',p.previous_id):
        raise HTTPException(422,'Invalid recalibration ID')
    try:
        return engine.calibrate(member,p.feeling_now,p.need_now,p.feeling_text,p.need_text,
                                p.use_checkin,checked_date(p.local_date),p.previous_id,p.timezone_offset)
    except ValueError as error:
        raise HTTPException(404,str(error))

@router.get('/api/private-dashboard/affirmation-vault')
def list_vault(req:Request):
    return {'cards':engine.vault_list(user_id(req))}

@router.post('/api/private-dashboard/affirmation-vault')
def save_vault(p:VaultSave,req:Request):
    member=user_id(req);protect(req)
    if p.card_type not in engine.CARD_TYPES:
        raise HTTPException(422,'Unknown card type')
    if not re.fullmatch(r'[0-9a-f]{32}',p.calibration_id):
        raise HTTPException(422,'Unknown session')
    result=engine.vault_add(member,p.calibration_id,p.card_type)
    if result is None:raise HTTPException(404,'Card not found')
    return {'saved':True,'card':result}

@router.delete('/api/private-dashboard/affirmation-vault/{item_id}')
def delete_vault(item_id:str,req:Request):
    member=user_id(req);protect(req)
    if not re.fullmatch(r'[0-9a-f]{32}',item_id):raise HTTPException(404,'Card not found')
    if not engine.vault_delete(member,item_id):raise HTTPException(404,'Card not found')
    return {'deleted':True}

@router.get('/api/private-dashboard/affirmation-patterns')
def patterns(req:Request):
    return engine.calibration_patterns(user_id(req))
