"""Explicit routine deletion must never remove another goal's work."""
import pytest
from fastapi import HTTPException
from test_structured_drafts import MemoryStorage
from aneira_aai.achievement_mutations import delete_goal_atomic

GOAL="dashboard_goal"
ROUTINE="dashboard_daily_routine"
CHECKOFF="dashboard_routine_checkoff"

def seed(tmp_path, shared=False):
    s=MemoryStorage(str(tmp_path/"delete.db"))
    s.save("one",GOAL,"g",{"scope":"mainstream","linked_routine_ids":["r"],"routine_id":"r"})
    s.save("one",ROUTINE,"r",{"scope":"mainstream","name":"Linked","links":{"goal_ids":["g"]}})
    s.save("one",ROUTINE,"independent",{"scope":"mainstream","links":{"goal_ids":[]}})
    s.save("two",ROUTINE,"r",{"scope":"mainstream","links":{"goal_ids":[]}})
    s.save("one",CHECKOFF,"history",{"scope":"mainstream","routine_id":"r","completed":True})
    if shared:
        s.save("one",GOAL,"other",{"scope":"mainstream","linked_routine_ids":["r"]})
    return s

def test_keep_routine(tmp_path):
    s=seed(tmp_path)
    delete_goal_atomic(s,"one","g")
    assert s.load("one",GOAL,"g") is None
    assert s.load("one",ROUTINE,"r")["links"]["goal_ids"]==[]

def test_delete_selected_routine(tmp_path):
    s=seed(tmp_path)
    result=delete_goal_atomic(s,"one","g",["r"])
    assert result["deleted_routine_ids"]==["r"]
    assert s.load("one",GOAL,"g") is None
    assert s.load("one",ROUTINE,"r") is None
    assert s.load("one",ROUTINE,"independent") is not None
    assert s.load("two",ROUTINE,"r") is not None
    assert s.load("one",CHECKOFF,"history") is not None

@pytest.mark.parametrize("shared,requested",[(True,["r"]),(False,["independent"])])
def test_reject_unsafe_selection(tmp_path,shared,requested):
    s=seed(tmp_path,shared)
    with pytest.raises(HTTPException) as err:
        delete_goal_atomic(s,"one","g",requested)
    assert err.value.status_code==409
    assert s.load("one",GOAL,"g") is not None
    assert s.load("one",ROUTINE,"r") is not None
