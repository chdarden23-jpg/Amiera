from datetime import date
from copy import deepcopy
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from aneira_aai.bridge import install_achievement_intelligence


class Store:
    def __init__(self):
        self.rows = {}
    def save(self, uid, category, key, data):
        self.rows[(uid,category,key)] = deepcopy(data)
    def load(self, uid, category, key):
        return deepcopy(self.rows.get((uid,category,key)))
    def list_records(self, uid, category):
        return [{'key':k,'data':deepcopy(v)} for (u,c,k),v in self.rows.items()
                if u==uid and c==category]


def setup():
    store=Store()
    for uid,gid in [('user1','g1'),('user2','g2')]:
        store.save(uid,'dashboard_goal',gid,{'scope':'mainstream','title':'Business goal',
            'status':'active','goal_type':'milestone',
            'steps':[{'id':'s1','title':'Step one','done':False}]})
    app=FastAPI();router=APIRouter()
    def member(req:Request):
        uid=req.headers.get('x-member')
        if uid not in ('user1','user2'):
            raise HTTPException(401,'Sign in')
        return uid
    def protect(req:Request):
        if req.headers.get('x-csrf')!='passed':
            raise HTTPException(403,'Missing CSRF')
    def record(uid,gid):
        obj=store.load(uid,'dashboard_goal',gid)
        if obj is None or obj.get('scope')!='mainstream':
            raise HTTPException(404,'Not found')
        return obj
    install_achievement_intelligence(router,store,member,protect,record)
    app.include_router(router)
    return store,TestClient(app)


def test_read_authorization_and_member_isolation():
    st,client=setup()
    assert client.get('/api/goal-tracker/achievement?local_date=2026-12-17').status_code==401
    res=client.get('/api/goal-tracker/achievement?local_date=2026-12-17',headers={'x-member':'user1'})
    assert res.status_code==200
    assert [g['goal_id'] for g in res.json()['goals']]==['g1']
    payload={"metric_type":"increase","baseline":"0","target":"100","expected_revision":0}
    assert client.put('/api/goal-tracker/achievement/g2/settings',json=payload,
                      headers={'x-member':'user1','x-csrf':'passed'}).status_code==404


def test_csrf_and_revision_lock():
    st,client=setup()
    path='/api/goal-tracker/achievement/g1/settings'
    payload={"metric_type":"increase","baseline":"0","target":"100","estimated_minutes":20,
             "importance":5,"expected_revision":0}
    assert client.put(path,json=payload,headers={'x-member':'user1'}).status_code==403
    res=client.put(path,json=payload,headers={'x-member':'user1','x-csrf':'passed'})
    assert res.status_code==200,res.text
    assert res.json()['revision']==1
    assert st.load('user1','dashboard_goal','g1')['aai']['importance']==5
    assert client.put(path,json=payload,headers={'x-member':'user1','x-csrf':'passed'}).status_code==409
    versions=client.get('/api/goal-tracker/achievement/g1/versions',headers={'x-member':'user1'}).json()
    assert len(versions['versions'])==1


def test_numeric_observation_and_deduplication():
    st,client=setup()
    headers={'x-member':'user1','x-csrf':'passed'}
    client.put('/api/goal-tracker/achievement/g1/settings',headers=headers,
               json={'metric_type':'increase','baseline':'0','target':'100','expected_revision':0})
    path='/api/goal-tracker/achievement/g1/measurement'
    payload={'request_id':'test_unique_1234','local_date':'2026-12-17','value':'15.25','note':'Saved money'}
    a=client.post(path,headers=headers,json=payload)
    assert a.status_code==200,a.text
    assert a.json()['already_saved']==False
    b=client.post(path,headers=headers,json=payload)
    assert b.status_code==200 and b.json()['already_saved']==True
    c=client.post(path,headers=headers,json={**payload,'value':'55'})
    assert c.status_code==409
    snap=client.get('/api/goal-tracker/achievement?local_date=2026-12-17',headers=headers).json()
    assert snap['goals'][0]['outcome']['display_percent']==15.25
    assert len(st.list_records('user1','dashboard_goal_aai_measurement'))==1


def test_barrier_decision_no_auto_change():
    st,client=setup();headers={'x-member':'user1','x-csrf':'passed'}
    barrier=client.post('/api/goal-tracker/achievement/g1/barrier',headers=headers,json={
        'request_id':'barrier_1234567890','local_date':'2026-12-17','code':'time','note':'Was unavailable'
    })
    assert barrier.status_code==200,barrier.text
    snap=client.get('/api/goal-tracker/achievement?local_date=2026-12-17',headers=headers).json()
    recommendation=next(p for p in snap['goals'][0]['recommendations'] if p['kind']=='smaller_step')
    before=st.load('user1','dashboard_goal','g1')
    resp=client.post(f'/api/goal-tracker/achievement/g1/proposal/{recommendation["id"]}/decision',
                     headers=headers,json={'request_id':'decision_12345678','local_date':'2026-12-17','decision':'accepted'})
    assert resp.status_code==200,resp.text
    assert resp.json()['plan_altered'] is False
    assert st.load('user1','dashboard_goal','g1') == before


def test_bad_graph_rejected_without_data_change():
    st,client=setup();headers={'x-member':'user1','x-csrf':'passed'}
    old=st.load('user1','dashboard_goal','g1')
    res=client.put('/api/goal-tracker/achievement/g1/settings',headers=headers,json={
        'metric_type':'milestones','dependencies':{'s1':['s1']},'expected_revision':0})
    assert res.status_code==422
    assert st.load('user1','dashboard_goal','g1')==old


def test_unconfigured_measurement_rejected():
    st,client=setup();headers={'x-member':'user1','x-csrf':'passed'}
    res=client.post('/api/goal-tracker/achievement/g1/measurement',headers=headers,json={
        'request_id':'measure_1234567','local_date':'2026-12-17','value':'30'})
    assert res.status_code==422
