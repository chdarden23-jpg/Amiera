"""Execute the production goal-deletion handler against an isolated member-owned fake store.
No live accounts, database, or member records are accessed.
"""
import ast
from copy import deepcopy
from pathlib import Path
import pytest
from fastapi import HTTPException, Request


ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/'aneira_goal_tracker_live.py').read_text(encoding='utf8')


def make_handler(storage):
    tree=ast.parse(SOURCE)
    installer=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='install')
    node=next(n for n in installer.body if isinstance(n,ast.FunctionDef) and n.name=='delete_goal')
    node.decorator_list=[]
    code=compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(ROOT/'aneira_goal_tracker_live.py'),'exec')
    def member(request):
        if request=='unauthenticated':
            raise HTTPException(401,'Sign in')
        return request
    def protect(request):
        if request=='bad-origin':
            raise HTTPException(403,'Invalid origin')
    def record(uid,gid):
        x=storage.load(uid,'dashboard_goal',gid)
        if not x or x.get('scope','mainstream')!='mainstream':
            raise HTTPException(404,'Goal not found')
        return x
    def scoped(rows):
        return [r for r in rows if r['data'].get('scope','mainstream')=='mainstream']
    def routine_ids(obj):
        return list(dict.fromkeys(obj.get('linked_routine_ids') or
                 ([obj['routine_id']] if obj.get('routine_id') else [])))
    namespace={'storage':storage,'member':member,'protect':protect,
        'record':record,'_scoped':scoped,'_routine_ids':routine_ids,
        'HTTPException':HTTPException,'Request':Request,
        'GOAL':'dashboard_goal','ROUTINE':'dashboard_daily_routine',
        'UPDATE':'dashboard_goal_update'}
    exec(code,namespace)
    return namespace['delete_goal']


class FakeStorage:
    def __init__(self):
        self.rows={}
    def save(self,uid,kind,key,data):
        self.rows[(uid,kind,key)]=deepcopy(data)
    def load(self,uid,kind,key):
        return deepcopy(self.rows.get((uid,kind,key)))
    def list_records(self,uid,kind):
        return [{'key':key,'data':deepcopy(data)}
                for (owner,category,key),data in self.rows.items()
                if owner==uid and category==kind]
    def erase(self,uid,kind,key):
        self.rows.pop((uid,kind,key),None)


def seed():
    db=FakeStorage()
    db.save('member1','dashboard_goal','goal1',{'title':'Goal 1','scope':'mainstream',
        'linked_routine_ids':['routine1']})
    db.save('member1','dashboard_daily_routine','routine1',{'scope':'mainstream',
        'links':{'goal_ids':['goal1','goal2']},'name':'Routine'})
    db.save('member1','dashboard_checkin','today',{'scope':'mainstream','energy':3})
    for kind in ('dashboard_goal_update','dashboard_goal_aai_measurement',
        'dashboard_goal_aai_barrier','dashboard_goal_aai_decision',
        'dashboard_goal_aai_version'):
        db.save('member1',kind,'linked-'+kind,{'scope':'mainstream','goal_id':'goal1'})
        db.save('member1',kind,'other-'+kind,{'scope':'mainstream','goal_id':'goal2'})
    db.save('member2','dashboard_goal','goal1',{'scope':'mainstream','title':'Private goal'})
    return db


def test_delete_scoped_goal_and_evidence_without_erasing_routines_or_checkins():
    db=seed()
    result=make_handler(db)('goal1','member1')
    assert result['deleted'] is True
    assert db.load('member1','dashboard_goal','goal1') is None
    assert db.load('member2','dashboard_goal','goal1')['title']=='Private goal'
    assert db.load('member1','dashboard_checkin','today')['energy']==3
    routine=db.load('member1','dashboard_daily_routine','routine1')
    assert routine['name']=='Routine'
    assert routine['links']['goal_ids']==['goal2']
    for kind in ('dashboard_goal_update','dashboard_goal_aai_measurement',
        'dashboard_goal_aai_barrier','dashboard_goal_aai_decision','dashboard_goal_aai_version'):
        assert db.load('member1',kind,'linked-'+kind) is None
        assert db.load('member1',kind,'other-'+kind)['goal_id']=='goal2'


def test_cannot_delete_another_members_goal_or_non_mainstream_goal():
    db=seed()
    with pytest.raises(HTTPException) as err:
        make_handler(db)('goal1','intruder')
    assert err.value.status_code==404
    assert db.load('member1','dashboard_goal','goal1') is not None
    db.save('member1','dashboard_goal','dvgoal',{'scope':'dv','title':'Different workflow'})
    with pytest.raises(HTTPException) as err2:
        make_handler(db)('dvgoal','member1')
    assert err2.value.status_code==404
    assert db.load('member1','dashboard_goal','dvgoal') is not None


def test_authentication_is_required_before_delete():
    db=seed()
    with pytest.raises(HTTPException) as err:
        make_handler(db)('goal1','unauthenticated')
    assert err.value.status_code==401
    assert db.load('member1','dashboard_goal','goal1') is not None
