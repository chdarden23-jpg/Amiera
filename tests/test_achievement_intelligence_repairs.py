"""Focused regressions for achievement intelligence defects."""
from datetime import date
import pytest

from aneira_aai.core import metric_progress
from aneira_aai.achievement_progress import feasibility_scenario


@pytest.mark.parametrize("target,current,expected", [
    (0, 0, 100), (0, 1, 0), (1, 0, 0), (1, 1, 100),
])
def test_binary_outcome_matches_target(target, current, expected):
    result = metric_progress("binary", 1-target, target, current)
    assert result["raw_percent"] == expected
    assert result["achieved"] is (expected == 100)


def test_invalid_binary_target():
    assert metric_progress("binary", 0, 2, 1)["status"] == "invalid_binary"


@pytest.mark.parametrize("remaining,capacity,days,completion", [
    (0, 0, 0, "2026-12-20"),
    (1, 70, 1, "2026-12-21"),
    (71, 70, 8, "2026-12-28"),
    (1, 0, None, None),
])
def test_forecast_daily_resolution(remaining, capacity, days, completion):
    result = feasibility_scenario({"remaining": remaining}, date(2026,12,20), "2027-01-20", capacity)
    assert result["days_needed"] == days
    assert result["projected_completion"] == completion


from aneira_aai.execution_optimizer import allocate

def candidate(id, duration, priority=3, due="2027-02-01", variants=None):
    return {"goal_id":"g","action_id":id,"duration_minutes":duration,
            "goal_priority":priority,"due_date":due,"unlocks_actions":0,
            "variants":variants or []}

def test_due_today_before_later_high_priority():
    selected, used=allocate([candidate("later",60,5),candidate("due",30,3,"2026-12-20")],60,date(2026,12,20))
    assert [x["action_id"] for x in selected]==["due"]
    assert used==30

def test_capacity_knapsack_selects_better_combination():
    selected, used=allocate([candidate("a",35),candidate("b",30),candidate("c",30)],60,date(2026,12,20))
    assert {x["action_id"] for x in selected}=={"b","c"}
    assert used==60

def test_zero_capacity_and_unknown_duration():
    assert allocate([candidate("unknown",None)],60,date(2026,12,20))==([],0)
    assert allocate([candidate("a",15)],0,date(2026,12,20))==([],0)

def test_variant_not_treated_as_full_daily_action():
    c=candidate("a",20,variants=[{"title":"Short step","estimated_minutes":5}])
    selected,used=allocate([c],10,date(2026,12,20))
    assert selected[0]["variant"] and used==5
    assert allocate([c],10,date(2026,12,20),allow_variants=False)==([],0)


from aneira_aai.workload_intelligence import explicit_objectives, explicit_daily_minutes, assess_workload

@pytest.mark.parametrize("goal,quantity,unit",[
    ("Learn 100 languages fluently in one year",100,"languages"),
    ("Write 80,000 words in 90 days",80000,"words"),
    ("Reach 1 million users in 5 months",1000000,"users"),
    ("Earn $1 million in 12 months",1000000,"USD"),
    ("Clean 10 rooms in 2 hours",10,"rooms"),
])
def test_expanded_objective_capture(goal,quantity,unit):
    row=explicit_objectives(goal,date(2026,12,20))[0]
    assert float(row["stated_target"])==quantity
    assert row["unit"]==unit

def test_workload_gap_and_critical_path():
    plan={"target_date":"2026-12-21","milestones":[{"id":"m","due_date":"2026-12-21","actions":[
        {"id":"a","title":"First","estimated_minutes":180},
        {"id":"b","title":"Second","estimated_minutes":180,"depends_on":["a"]},
        {"id":"c","title":"Independent","estimated_minutes":30}]}]}
    report=assess_workload(plan,date(2026,12,20),60)
    assert report["known_effort_minutes"]==390
    assert report["critical_path_effort_minutes"]==360
    assert report["minimum_gap_minutes"]==270
    assert report["status"]=="gap"

def test_unknown_recurring_work_not_misrepresented():
    plan={"target_date":"2026-12-21","milestones":[{"id":"m","actions":[
        {"id":"a","title":"Study daily","estimated_minutes":30}]}]}
    assert assess_workload(plan,date(2026,12,20),60)["status"]=="incomplete_estimates"
    assert explicit_daily_minutes("Study with 4 hours/day",{})==240
    assert explicit_daily_minutes("Study with 4 hours/day",{"a":"I have 2 hours/day"}) is None


from aneira_aai.daily_execution import daily_actions, EXECUTION
from aneira_aai.achievement_progress import GOAL

class SyntheticStore:
    def __init__(self, rows): self.rows=rows
    def list_records(self,uid,kind): return self.rows.get(kind,[])

def test_history_uses_recorded_progress_not_present_state():
    past=date(2026,12,1)
    store=SyntheticStore({EXECUTION:[{"key":"e","data":{"goal_id":"g","action_id":"a","local_date":past.isoformat(),
        "progress":25,"recorded_at":1,"display_snapshot":{"title":"Original action","goal_title":"Original goal"}}}],
        GOAL:[{"key":"g","data":{"title":"Renamed goal","status":"active","steps":[]}}]})
    result=daily_actions(store,"member",past,reference_day=date(2026,12,20))
    action=result["goals"][0]["actions"][0]
    assert action["progress"]==25 and not action["eligible"]
    assert action["title"]=="Original action"
    assert not daily_actions(store,"member",date(2026,12,2),reference_day=date(2026,12,20))["goals"]

def test_future_is_not_current_eligibility():
    assert daily_actions(SyntheticStore({}),"member",date(2027,1,1),reference_day=date(2026,12,20))["view"]=="future"


from aneira_aai.ai_usage import policy, record_success, provider_call, usage_scope, OPERATIONS, PROVIDER

def test_allowance_monitor_only_and_success_idempotent():
    class Tx:
        def __init__(self):self.rows={}
        def get(self,k,i):return self.rows.get((k,i))
        def put(self,k,i,d):self.rows[k,i]=d
    tx=Tx()
    assert policy()["enforcement"] is False
    assert record_success(tx,"new_goals","draft")
    assert not record_success(tx,"new_goals","draft")
    assert record_success(tx,"strategic_revisions","draft")
    assert len(tx.rows)==2

def test_provider_metadata_and_failed_requests_are_distinct():
    class Store:
        def __init__(self):self.rows=[]
        def save(self,uid,kind,key,data):self.rows.append((uid,kind,data))
    store=Store()
    with usage_scope(store,"member","goal_planning"):
        assert provider_call(lambda payload:{"usageMetadata":{"totalTokenCount":31}}, {},stage="plan")["usageMetadata"]
        def fail(payload):raise RuntimeError("test")
        with pytest.raises(RuntimeError):
            provider_call(fail,{},stage="retry")
    assert len(store.rows)==2
    assert store.rows[0][2]["tokens"]["totalTokenCount"]==31
    assert store.rows[1][2]["status"]=="failed"
    assert all(r[1]==PROVIDER for r in store.rows)


from aneira_aai.achievement_strategy import validate_changes, apply_changes
from fastapi import HTTPException
from copy import deepcopy

def test_reassessment_updates_structure_and_preserves_completed_records():
    g={"title":"Original","steps":[{"id":"complete","title":"Done","done":True,"depends_on":[],"actions":[]},
        {"id":"m","title":"Pending","done":False,"depends_on":[],"actions":[{"id":"a","title":"Action","done":False,"depends_on":[]}]}]}
    original=deepcopy(g["steps"][0])
    change=validate_changes(g,{"resources":["Updated resource"],
        "milestone_updates":[{"id":"m","title":"Revised","depends_on":["complete"]}]})
    apply_changes(g,change)
    assert g["steps"][0]==original and g["title"]=="Original"
    assert g["steps"][1]["title"]=="Revised"
    assert g["achievement_plan"]["resources"]==["Updated resource"]
    with pytest.raises(HTTPException):
        validate_changes(g,{"milestone_updates":[{"id":"complete","title":"Overwrite"}]})

def test_reassessment_rejects_dependency_cycles_before_approval():
    g={"steps":[{"id":"m","title":"Pending","done":False,"depends_on":[],"actions":[]}]}
    with pytest.raises(HTTPException):
        validate_changes(g,{"milestone_updates":[{"id":"m","depends_on":["m"]}]})
