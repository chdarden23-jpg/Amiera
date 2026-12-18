"""Production regression: repair malformed output, preserve objective, and verify review."""
import json
from datetime import date
from unittest.mock import Mock
import pytest
from aneira_aai.structured_planning import generate, evidence_ledger, InvalidPlan, PlanningUnavailable

TODAY=date(2026,12,18)
GOAL="Launch my app and break out"
ANSWERS={"1:q1":"Current status?\nMember answer: Almost done, final cleanup.",
         "1:q2":"Platform?\nMember answer: Web app, mainly TikTok.",
         "1:q3":"Breakout?\nMember answer: Get at least 12k subscribers over the next 30 days."}

def plan():
    return {"status":"proposal","goal_title":"Launch my web app and acquire subscribers",
            "success_criteria":"Published working web app and 12000 verified subscribers",
            "target_date":"2027-01-17","strategy":"Finish launch blockers, test checkout and build a TikTok conversion funnel. If starting from zero, target 400 new subscribers per day. Measure observed conversions and adapt.",
            "milestones":[{"id":"m1","title":"Resolve launch blockers","due_date":None,"depends_on":[],
            "completion_criteria":"Verify sign-up and checkout","actions":[{"id":"a1","title":"Test signup and checkout","depends_on":[],"estimated_minutes":60,"variants":[]}]}],
            "measurements":[{"name":"New subscribers","kind":"increase","baseline":None,"target":12000,"unit":"subscribers"}],
            "existing_routine_ids":[],"new_routines":[],"constraints":[],"resources":[],"barriers":[],"contingencies":[]}

def run(provider,goal=GOAL,answers=ANSWERS):
    return generate(provider,goal=goal,answers=answers,routines=[],checkin=None,checkin_authorized=False,today=TODAY)

def test_explicit_rate_and_unknown_baseline():
    rate=evidence_ledger(GOAL,ANSWERS)["explicit_target_rates"][0]
    assert rate["daily_rate_if_incremental_or_zero_baseline"]=="400.00"
    assert "zero" in rate["condition"]

def test_invalid_response_repaired_then_reviewed():
    p=plan()
    bad=plan();bad["target_date"]="2026-12-10"
    provider=Mock(side_effect=[json.dumps(bad),json.dumps(p),json.dumps(p)])
    result=run(provider)
    assert result["target_date"]=="2027-01-17" and result["saved"] is False
    assert "date in past" in json.loads(provider.call_args_list[1].args[1])["repair_required"]
    assert json.loads(provider.call_args_list[2].args[1])["review_required"] is True
    assert provider.call_count==3

def test_unsupported_stress_redirection_is_rejected():
    bad=plan();bad["goal_title"]="Manage your stress";bad["success_criteria"]="Reduce your stress"
    p=plan();provider=Mock(side_effect=[json.dumps(bad),json.dumps(p),json.dumps(p)])
    assert run(provider)["goal_title"]==p["goal_title"]

def test_review_can_request_missing_information():
    p=plan();q={"status":"questions","questions":[{"id":"q4","text":"What is your current audience size and marketing budget?"}]}
    provider=Mock(side_effect=[json.dumps(p),json.dumps(q)])
    assert run(provider)["status"]=="questions"

def test_retry_when_questions_repeat():
    repeated={"status":"questions","questions":[{"id":"q1","text":"Current status?"}]}
    fresh={"status":"questions","questions":[{"id":"q4","text":"What launch blockers remain?"}]}
    provider=Mock(side_effect=[json.dumps(repeated),json.dumps(fresh)])
    assert run(provider)["questions"][0]["id"]=="q4"

def test_binary_unit_and_empty_optional_arrays():
    p=plan();p["measurements"]=[{"name":"Launch verified","kind":"binary","baseline":0,"target":1,"unit":""}]
    del p["resources"]
    provider=Mock(side_effect=[json.dumps(p),json.dumps(p)])
    assert run(provider,goal="Launch my app",answers={})["measurements"][0]["unit"]=="status"

def test_provider_outage_is_bounded():
    provider=Mock(side_effect=TimeoutError)
    with pytest.raises(PlanningUnavailable):run(provider)
    assert provider.call_count==3

def test_overdue_launch_does_not_turn_into_stress_plan():
    answers={"1:q1":"When was launch planned?\nMember answer: Last week."}
    bad=plan()
    bad["milestones"][0]["title"]="Manage your stress"
    good=plan()
    provider=Mock(side_effect=[json.dumps(bad),json.dumps(good),json.dumps(good)])
    result=run(provider,goal="Launch my app",answers=answers)
    assert result["milestones"][0]["title"]=="Resolve launch blockers"
    assert "unsupported emotional milestone" in json.loads(provider.call_args_list[1].args[1])["repair_required"]

def test_never_publish_unreviewed_plan():
    provider=Mock(side_effect=[json.dumps(plan()),"not json","not json"])
    with pytest.raises(InvalidPlan):run(provider)
