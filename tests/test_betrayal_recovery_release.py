"""Isolated release checks with synthetic users; no production data."""
from pathlib import Path
import re
import sys
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from betrayal_recovery.integration import install, MANIFEST, API, PREFIX
from betrayal_recovery import recovery_engine as e
from stillness_key_integration import install as stillness_install

class Store:
    def __init__(self): self.records={}
    def identify_profile(self,t):
        return {'id':int(t),'role':'member'} if t in ('1','2','3') else None
    def save(self,u,k,key,v): self.records[u,k,key]=v
    def list_records(self,u,k):
        return [{'key':key,'data':v} for (uid,kind,key),v in self.records.items() if (uid,kind)==(u,k)]
    def erase(self,u,k,key): self.records.pop((u,k,key),None)

class Membership:
    def access(self,u): return {'active':u!=3}

@pytest.fixture
def clients(tmp_path):
    p=tmp_path/'dashboard'; p.mkdir(); page=p/'index.html'
    page.write_text('<div><section id="hubs" aria-label="Specialized Support Hubs"><a href="/grief-hub/">Grief Hub</a></section></div>')
    app=FastAPI(); store=Store(); membership=Membership()
    stillness_install(app,store,membership,tmp_path)
    before=page.read_text()
    install(app,store,membership,tmp_path,approved_name='Betrayal Recovery')
    after=page.read_text()
    assert after.count('id="stillness-key-nav"')==1 and after.count('id="betrayal-recovery-nav"')==1
    assert re.sub(r'<a id="betrayal-recovery-nav".*?</a>','',after)==before
    assert 'right:3%;' in after and 'href="/betrayal-recovery"' in after
    def cl(u):
        return TestClient(app,cookies={'aneira_session':str(u)},headers={'Origin':'http://testserver','X-Betrayal-Opt-In':'true'})
    return cl(1),cl(2),cl(3),TestClient(app)

def grant(c):
    assert c.post(API+'/consent',json={'granted':True}).status_code==200

def test_routes_auth_and_original_stillness(clients):
    a,b,inactive,guest=clients
    assert guest.get(PREFIX,follow_redirects=False).status_code==303
    assert guest.get(API+'/catalog').status_code==401
    assert inactive.get(API+'/catalog').status_code==403
    assert a.get('/stillness-key').status_code==200
    assert a.get('/api/stillness-key/config').status_code==200
    assert a.get(PREFIX).status_code==200
    for key in e.CATALOG:
        assert a.get(PREFIX+'/tool/'+key).status_code==200
    assert a.get(PREFIX+'/tool/unknown').status_code==404
    assert a.get(PREFIX+'/assets/lab.js').status_code==200
    assert len(a.get(API+'/catalog').json()['conditions'])==18

def test_all_audio(clients):
    a,*_=clients
    name=next(x['filename'] for x in MANIFEST if x['channels']==2)
    assert a.get(PREFIX+'/audio/'+name).status_code==403
    grant(a)
    for condition in MANIFEST:
        r=a.get(PREFIX+'/audio/'+condition['filename'])
        assert r.status_code==(200 if condition['channels']==2 else 404)
        if condition['channels']==2: assert r.content[:4]==b'RIFF'

def test_consent_scope_cognitive_and_delete(clients):
    a,b,*_=clients
    assert a.post(API+'/exercise/cognition',json={'seed':1,'level':2}).status_code==403
    grant(a); grant(b)
    p={'engine':'cognition','consent':True,'before':5.,'elapsed_seconds':20.,'cognitive_result':{'task':'language','level':1,'unique_count':4,'elapsed_seconds':15.}}
    assert a.post(API+'/sessions',json=p).status_code==200
    assert a.get(API+'/progress').json()['cognitive_results'][0]['unique_count']==4
    assert b.get(API+'/progress').json()['cognitive_results']==[]
    assert a.post(API+'/sessions',json={**p,'engine':'equity'}).status_code==422
    assert b.post(API+'/daily',json={'date':'2026-12-17','distress':6.,'consent':True}).status_code==200
    assert a.get(API+'/progress').json()['observations']==[]
    assert a.post(API+'/consent',json={'granted':True},headers={'Origin':'https://evil.invalid'}).status_code==403
    assert a.post(API+'/daily',json={'date':'2026-12-17','distress':6.,'consent':True,'member_id':2}).status_code==422
    assert a.post(API+'/consent',json={'granted':False}).status_code==200
    assert a.post(API+'/exercise/cognition',json={'seed':1,'level':2}).status_code==403
    assert a.delete(API+'/data').json()['deleted']
    assert b.get(API+'/progress').json()['observations'][0]['distress']==6

def test_all_engines_and_measurement(clients):
    a,*_=clients; grant(a)
    examples={'equity':{'violations':['truth'],'costs':{'time':5},'controllable':[]},'dignity':{'observed_treatment':'degradation','supported_skills':['coding'],'independent_action':'write'},'anchor':{'features':['present_fact']},'context':{'features':['past_fact']},'loop':{'actionable':False,'new_info':False,'necessary_contact':False,'urge':5},'cognition':{'seed':1,'level':2},'identity':{'nodes':['skill','task'],'edges':[['skill','task']]},'trust':{'prior_success':1,'prior_failure':1,'observations':[1,0,1]}}
    for key,p in examples.items():
        assert a.post(API+'/exercise/'+key,json=p).status_code==200,key
    assert a.post(API+'/measure/hrv',json={'rr_ms':[800,810]*30,'valid':[True]*60}).json()['rmssd_ms']==10
    assert a.post(API+'/measure/latency',json={'times':[0,30,60,90],'values':[9,4,3,2],'threshold':4}).json()['seconds']==90
    assert a.post(API+'/measure/feedback',json={'current_gain':.2,'heart_rate':80,'baseline':80,'quality':.9,'discomfort':8,'motion_enabled':True}).json()['gain']==0
    assert a.post(API+'/exercise/progression/level',json={'level':3,'accuracies':[1,1,1],'fatigue':0}).json()['level']==4

def test_real_app_bootstrap(monkeypatch,tmp_path):
    from cryptography.fernet import Fernet
    monkeypatch.setenv('ANEIRA_ENCRYPTION_KEY',Fernet.generate_key().decode())
    monkeypatch.setenv('ANEIRA_DATABASE',str(tmp_path/'app.sqlite'))
    monkeypatch.setenv('ANEIRA_DB_BACKEND','sqlite')
    import main
    mod=sys.modules['aneira_app_membership']
    dashboard=Path(mod.__file__).parent/'dashboard/index.html'
    contents=dashboard.read_text()
    assert contents.count('href="/stillness-key"')==0
    assert contents.count('href="/betrayal-recovery"')==0
    assert 'id="stillness-key-nav"' not in contents
    assert 'id="betrayal-recovery-nav"' not in contents
    store=Store()
    monkeypatch.setattr(mod.storage,'identify_profile',lambda t:{'id':int(t),'role':'admin'} if t in ('1','2') else None)
    monkeypatch.setattr(mod.storage,'save',store.save)
    monkeypatch.setattr(mod.storage,'list_records',store.list_records)
    monkeypatch.setattr(mod.storage,'erase',store.erase)
    a=TestClient(main.app,cookies={'aneira_session':'1'},headers={'Origin':'http://testserver','X-Betrayal-Opt-In':'true'})
    assert a.get('/stillness-key').status_code==200
    assert a.get(PREFIX).status_code==200
    for key in e.CATALOG: assert a.get(PREFIX+'/tool/'+key).status_code==200
    grant(a)
    assert a.get(PREFIX+'/audio/convergence_regular.wav').content[:4]==b'RIFF'
    assert a.post(API+'/sessions',json={'engine':'equity','consent':True,'before':7.,'after':5.,'elapsed_seconds':20.}).status_code==200
    b=TestClient(main.app,cookies={'aneira_session':'2'})
    assert b.get(API+'/progress').json()['session_count']==0


def test_adaptive_state_and_no_imputed_outcomes(clients):
    a,b,*_=clients; grant(a); grant(b)
    ratings={k:0. for k in e.DIMENSIONS}
    ratings.update(reactivity=8.,injustice=7.,cognition=6.)
    p={'ratings':ratings,'audio':True,'motion':True,'consent':True,'willing':True}
    r=a.post(API+'/adaptive/next',json=p)
    assert r.status_code==200,r.text
    assert r.json()['sequence'][0]['id']=='anchor'
    assert r.json()['sequence'][0]['motion'] is False
    assert a.post(API+'/sessions',json={'engine':'anchor','consent':True,'before':8.,'after':None,'elapsed_seconds':20.}).status_code==200
    assert a.post(API+'/sessions',json={'engine':'equity','consent':True,'before':7.,'after':5.,'elapsed_seconds':20.,'adverse':True}).status_code==200
    d=a.post(API+'/adaptive/next',json={**p,'completed':['anchor']}).json()
    assert d['sequence'][0]['id']=='cognition'
    assert d['observations']['anchor']['paired_observations']==0
    assert d['observations']['anchor']['median_immediate_change'] is None
    assert d['observations']['equity']['adverse']==1
    assert b.post(API+'/adaptive/next',json=p).json()['observations']['anchor']['sessions']==0
    assert a.post(API+'/adaptive/next',json={**p,'willing':False}).json()['sequence']==[]
    assert a.post(API+'/adaptive/next',json={**p,'current_danger':True}).json()['sequence']==[]
    assert a.post(API+'/adaptive/next',json={**p,'completed':['not-an-engine']}).status_code==422

def test_generated_original_dsp_and_rate_gate(clients):
    from io import BytesIO
    import numpy as np
    from scipy.io import wavfile
    a,b,*_=clients
    payload={'condition':'convergence_regular','segment':1}
    assert a.post(API+'/audio/render',json=payload).status_code==403
    grant(a)
    assert a.post(API+'/audio/render',json={**payload,'segment':0}).status_code==422
    assert a.post(API+'/audio/render',json={**payload,'condition':'spatial_foa'}).status_code==422
    r=a.post(API+'/audio/render',json=payload)
    assert r.status_code==200,r.text[:100]
    assert r.headers['X-ANEIRA-Seed']=='82'
    fs,x=wavfile.read(BytesIO(r.content))
    assert fs==48000 and x.shape==(960000,2) and x.dtype==np.int16
    assert np.max(np.abs(x.astype(float))/32767)<=.32+1/32767
    assert np.all(x[0]==0) and np.all(x[-1]==0)
    assert r.content!=a.get(PREFIX+'/audio/convergence_regular.wav').content
    assert a.post(API+'/audio/render',json={**payload,'segment':2}).status_code==429
    assert a.post(API+'/consent',json={'granted':False}).status_code==200
    assert a.post(API+'/audio/render',json=payload).status_code==403

def test_multidomain_followup_no_zero_imputation(clients):
    from datetime import date,timedelta
    a,b,*_=clients;grant(a);grant(b)
    for i in (0,1,2,3,10,11,12,13):
        payload={'date':(date(2026,1,1)+timedelta(days=i)).isoformat(),'distress':7. if i<4 else 4.,'function':3. if i<4 else 6.,'off_intervention':i>=10,'consent':True}
        assert a.post(API+'/daily',json=payload).status_code==200
    d=a.get(API+'/progress').json()['domains']
    assert d['all']['metrics']['distress']['change']==-3
    assert d['all']['metrics']['function']['change']==3
    assert d['all']['metrics']['sleep_hours']['observations']==0
    assert d['off_intervention']['metrics']['function']['change'] is None
    assert b.get(API+'/progress').json()['domains']['all']['days']==0


def test_distinct_context_workflows_and_graph(clients):
    a,*_=clients;grant(a)
    anchor=a.post(API+'/exercise/anchor',json={'features':['present_fact'],'focus':'date'}).json()
    assert anchor['workflow']=='present_context_anchor' and anchor['orientation_focus']=='date'
    context=a.post(API+'/exercise/context',json={'features':['present_fact','unknown'],'comparisons':{'location':'changed','time':'unchanged'}}).json()
    assert context['workflow']=='temporal_context_update'
    assert context['reported_differences']==['location'] and context['reported_continuities']==['time']
    assert 'communication' in context['unresolved_context']
    assert a.post(API+'/exercise/context',json={'features':['current_danger'],'comparisons':{}}).json()['route']=='current_safety_priority'
    assert a.post(API+'/exercise/context',json={'features':['present_fact'],'comparisons':{'made_up':'changed'}}).status_code==422
    graph=a.post(API+'/exercise/identity',json={'nodes':['coding','write','planning','schedule'],'edges':[['coding','write'],['planning','schedule']]}).json()
    assert graph['linked_nodes']==2 and graph['graph']['coding']==['write']

def test_exact_foa_source_and_rendering_provenance(clients):
    import hashlib
    from io import BytesIO
    from scipy.io import wavfile
    a,*_=clients
    assert a.get(PREFIX+'/audio/spatial-reference').status_code==403
    grant(a)
    r=a.get(PREFIX+'/audio/spatial-reference')
    assert r.status_code==200 and hashlib.sha256(r.content).hexdigest()=='2ad758ccd132fade6adc830b058b0feec64e48b87d6a518026fe402e637d7066'
    fs,x=wavfile.read(BytesIO(r.content))
    assert fs==48000 and x.shape==(960000,4)
    p={'engine':'anchor','consent':True,'before':5.,'elapsed_seconds':20.,'condition':'spatial_foa'}
    assert a.post(API+'/sessions',json=p).status_code==422
    assert a.post(API+'/sessions',json={**p,'audio_rendering':'generic_hrtf'}).status_code==200
    assert a.post(API+'/sessions',json={**p,'condition':'convergence_regular','audio_rendering':'generic_hrtf'}).status_code==422
