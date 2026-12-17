from datetime import date, timedelta
import pytest

from aneira_aai.core import (
    Candidate, MetricKind, build_snapshot, forecast_outcome, generate_recommendations,
    metric_progress, score_priority, validate_dependencies, weighted_milestones,
)

TODAY = date(2026, 12, 17)


def record(key, data):
    return {"key": key, "data": {"scope": "mainstream", **data}}


def goal(key="g1", **data):
    return record(key, {"title": "Open a business", "status": "active",
                         "goal_type": "milestone", "steps": [
        {"id": "s1", "title": "Complete research", "done": True},
        {"id": "s2", "title": "Build offering", "done": False}], **data})


def snap(goals=None, **kwargs):
    defaults = dict(goals=[goal()], routines=[], checkoffs=[], checkins=[],
                    logs=[], measurements=[], barriers=[], decisions=[], today=TODAY)
    defaults.update(kwargs)
    if goals is not None:
        defaults["goals"] = goals
    return build_snapshot(**defaults)


@pytest.mark.parametrize("kind,baseline,target,current,expected", [
    ("increase", 0, 100, 50, 50),
    ("increase", 0, 100, 150, 100),
    ("decrease", 1000, 0, 250, 75),
    ("decrease", 100, 0, 150, 0),
    ("frequency", 0, 3, 1, 33.33),
    ("duration", 0, 60, 30, 50),
    ("quality", 50, 90, 70, 50),
    ("binary", 0, 1, 1, 100),
])
def test_numeric_outcome(kind, baseline, target, current, expected):
    assert metric_progress(kind, baseline, target, current)["display_percent"] == expected


def test_missing_outcome_is_never_fabricated():
    assert metric_progress("increase", 0, 100, None)["display_percent"] is None
    assert metric_progress("increase", 100, 100, 100)["status"] == "invalid_baseline_target"
    assert metric_progress("decrease", 0, 100, 50)["status"] == "invalid_decrease_target"
    assert metric_progress("binary", 0, 1, 3)["status"] == "invalid_binary"
    assert metric_progress("increase", 0, 100, 0)["display_percent"] == 0
    assert metric_progress("increase", 0, 100, -5)["raw_percent"] == -5
    assert metric_progress("increase", 0, 100, 150)["raw_percent"] == 150


def test_milestones_weighted():
    res = weighted_milestones([{"id":"a","done":True},{"id":"b","done":False}], {"a":3,"b":1})
    assert res["display_percent"] == 75
    with pytest.raises(ValueError):
        weighted_milestones([{"id":"a","done":True}], {"a":0})


def test_no_fake_milestone_denominator():
    assert weighted_milestones([])["display_percent"] is None


def test_graph_validation_and_cycles():
    validate_dependencies(["a","b","c"], {"c":["b"],"b":["a"]})
    with pytest.raises(ValueError, match="cycle"):
        validate_dependencies(["a","b"], {"a":["b"], "b":["a"]})
    with pytest.raises(ValueError, match="Unknown"):
        validate_dependencies(["a"], {"a":["missing"]})
    with pytest.raises(ValueError, match="Duplicate"):
        validate_dependencies(["a","a"], {})
    with pytest.raises(ValueError, match="itself"):
        validate_dependencies(["a"], {"a":["a"]})


def test_priority_blocked_not_ranked():
    c = Candidate('a','g','Work',15,5,5,5,5,5,5)
    assert score_priority(c) == 100
    assert score_priority(Candidate('a','g','Work',15,5,5,5,5,5,5,blocked=True)) is None


def test_forecast_three_dates_and_week():
    rows = [{"date":"2026-12-01","value":0}, {"date":"2026-12-08","value":14},
            {"date":"2026-12-15","value":28}]
    p = forecast_outcome('increase',56,rows,TODAY)
    assert p['status']=='projected' and p['projected_date']=='2026-12-29'
    assert forecast_outcome('increase',56,rows[:2],TODAY)['status']=='insufficient_data'
    assert forecast_outcome('increase',56,[{"date":"2026-12-01","value":10},
                    {"date":"2026-12-08","value":10},{"date":"2026-12-15","value":10}],TODAY)['status']=='not_converging'


def test_shared_routine_evidence_not_double_workload():
    goals = [goal('g1',linked_routine_ids=['r1']), goal('g2',linked_routine_ids=['r1'])]
    routine = record('r1',{'name':'Daily Reset', 'steps':[{'id':'rstep'}], 'links':{'goal_ids':['g1','g2']}})
    check = record('check1',{'routine_id':'r1','step_id':'rstep','completed':True,'local_date':str(TODAY)})
    s=snap(goals=goals,routines=[routine],checkoffs=[check,check],available_minutes=50)
    assert s['shared_routine_count']==1 and s['active_goal_count']==2
    assert len(s['focus_actions'])==2
    assert all(x['linked_routines'][0]['done']==1 for x in s['goals'])


def test_time_budget_and_unlimited_active_goal_visibility():
    gs=[goal('g'+str(i)) for i in range(7)]
    s=snap(goals=gs,available_minutes=30)
    assert s['active_goal_count']==7 and len(s['focus_actions'])==2
    assert len(s['goals'])==7
    assert len(snap(goals=gs)['focus_actions'])==3


def test_member_checkin_optional_and_smaller_action():
    g=goal(low_capacity_step_label='Review one item')
    assert snap(goals=[g])['member_checkin_available'] is False
    c=record('ci',{'entry_date':str(TODAY),'energy':2,'stress':9})
    s=snap(goals=[g],checkins=[c])
    assert s['checkin_suggests_lower_load'] is True
    assert s['focus_actions'][0]['title']=='Review one item'


def test_dependent_actions_blocked_and_recover_when_precondition_done():
    g=goal(aai={'dependencies':{'s2':['s1']}})
    s=snap(goals=[g]); assert s['goals'][0]['next_step']=='Build offering'
    g['data']['steps'][0]['done']=False
    s=snap(goals=[g]); assert s['goals'][0]['next_step']=='Complete research'
    g['data']['aai']={'dependencies':{'s1':['s2'],'s2':['s1']}}
    s=snap(goals=[g]); assert s['goals'][0]['dependency_issue']=='Dependency cycle'


def test_evidence_divergence_proposal_not_mutation():
    g=goal(aai={'metric_type':'increase','baseline':'0','target':'100'})
    events=[record('l'+str(i),{'goal_id':'g1','local_date':f'2026-12-{i+10:02d}',
              'goal_log_status':'completed'}) for i in range(4)]
    measurements=[record('m'+str(i),{'goal_id':'g1','local_date':d,'value':'10'})
        for i,d in enumerate(('2026-12-01','2026-12-08','2026-12-15'))]
    original=dict(g['data'])
    s=snap(goals=[g],logs=events,measurements=measurements)
    report=s['goals'][0]
    assert report['divergence'] is True
    assert any(p['kind']=='review_strategy' and p['requires_member_approval'] for p in report['recommendations'])
    assert original==g['data']


def test_barrier_recovery_is_member_reported():
    g=goal()
    row=record('barrier1',{'goal_id':'g1','local_date':str(TODAY),'code':'time'})
    proposals=snap(goals=[g],barriers=[row])['goals'][0]['recommendations']
    assert any(p['kind']=='smaller_step' for p in proposals)
    assert all(p['requires_member_approval'] for p in proposals)


def test_statuses_preserved_and_cannot_consume_paused_capacity():
    active=goal('g1')
    paused=record('g2',{"title":"Paused","status":"paused","steps":[]})
    completed=record('g3',{"title":"Done","status":"completed","steps":[]})
    s=snap(goals=[active,paused,completed])
    assert s['goal_count']==3 and s['active_goal_count']==1
    assert len(s['focus_actions'])==1


def test_recommendation_deterministic_id():
    a=generate_recommendations('g',TODAY,blocked='Required document missing')
    b=generate_recommendations('g',TODAY,blocked='Required document missing')
    assert a==b


def test_one_underlying_shared_routine_action_uses_one_time_slot():
    # Two goals without separate next actions share one incomplete routine step.
    goals = [record('g1',{'title':'Financial reset','status':'active','steps':[],
                           'linked_routine_ids':['r1']}),
             record('g2',{'title':'Business reset','status':'active','steps':[],
                           'linked_routine_ids':['r1']})]
    routine=record('r1',{'name':'Weekly Planning','steps':[{'id':'s1','title':'Plan expenses'}],
                         'links':{'goal_ids':['g1','g2']}})
    result=snap(goals=goals,routines=[routine],available_minutes=15)
    assert result['shared_routine_count']==1
    assert result['planned_minutes']==15
    assert len(result['focus_actions'])==1
    assert result['focus_actions'][0]['supports_goal_ids']==['g1','g2']
    assert result['focus_actions'][0]['action_key']=='routine:r1:s1'


def test_two_distinct_goal_steps_are_not_falsely_deduplicated():
    goals=[goal('g1',linked_routine_ids=['r1']),goal('g2',linked_routine_ids=['r1'])]
    routine=record('r1',{'name':'Weekly Planning','steps':[{'id':'s1'}],
                         'links':{'goal_ids':['g1','g2']}})
    result=snap(goals=goals,routines=[routine],available_minutes=30)
    assert len(result['focus_actions'])==2
    assert len(set(item['action_key'] for item in result['focus_actions']))==2


def test_routine_undo_replaces_previous_checkoff():
    g=record('g1',{'title':'Routine-linked goal','status':'active',
                   'steps':[], 'linked_routine_ids':['r1']})
    routine=record('r1',{'name':'Check off','steps':[{'id':'one','title':'Do the item'}],
                         'links':{'goal_ids':['g1']}})
    check1=record('c1',{'routine_id':'r1','step_id':'one','completed':True,
                        'local_date':str(TODAY),'timestamp':1})
    undo=record('c2',{'routine_id':'r1','step_id':'one','completed':False,
                      'local_date':str(TODAY),'timestamp':2})
    result=snap(goals=[g],routines=[routine],checkoffs=[check1,undo])
    assert result['goals'][0]['linked_routines'][0]['done']==0
    assert result['goals'][0]['linked_routines'][0]['complete'] is False


def test_weekly_review_never_treats_missing_log_as_a_failure():
    g=goal()
    events=[record('log1',{'goal_id':'g1','local_date':str(TODAY),
                           'goal_log_status':'low_capacity'})]
    result=snap(goals=[g],logs=events)['goals'][0]['weekly_review']
    assert result['logged_completion_days']==1
    assert result['low_capacity_days']==1
    assert result['unlogged_days_are_not_assumed_missed'] is True


def test_routine_history_contributes_to_cross_tool_weekly_review_once():
    g=record('g1',{'title':'Routine-linked goal','status':'active','steps':[],
                   'linked_routine_ids':['r1']})
    routine=record('r1',{'name':'Routine','steps':[{'id':'one','title':'Do the item'}],
                         'links':{'goal_ids':['g1']}})
    check=record('c1',{'routine_id':'r1','step_id':'one','completed':True,
                       'local_date':'2026-12-16','timestamp':1})
    check_again=record('c1-copy',{'routine_id':'r1','step_id':'one','completed':True,
                       'local_date':'2026-12-16','timestamp':2})
    result=snap(goals=[g],routines=[routine],checkoffs=[check,check_again])
    weekly=result['goals'][0]['weekly_review']
    assert weekly['logged_completion_days']==1
    assert weekly['completed_routine_days']==1
    assert result['goals'][0]['last_action_days']==1


def test_luxury_progress_uses_real_active_milestones_only():
    active = goal('gactive')
    someday = goal('gfuture')
    someday['data']['status'] = 'someday'
    report = snap(goals=[active, someday])
    assert report['milestone_progress'] == {'completed': 1, 'total': 2}
    active['data']['steps'][1]['done'] = True
    assert snap(goals=[active, someday])['milestone_progress'] == {'completed': 2, 'total': 2}
    assert snap(goals=[])['milestone_progress'] == {'completed': 0, 'total': 0}
