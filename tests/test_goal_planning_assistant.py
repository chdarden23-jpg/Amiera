"""ANEIRA assisted planning: deterministic, consent-aware and strictly non-mutating."""
from datetime import date, timedelta
from pathlib import Path
import re
from aneira_aai.goal_planner import PlanRequest, make_preview

ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'goal_program/index.html').read_text(encoding='utf8')
JS=(ROOT/'goal_program/planner.js').read_text(encoding='utf8')
CSS=(ROOT/'goal_program/studio.css').read_text(encoding='utf8')
ROUTES=(ROOT/'aneira_goal_tracker_live.py').read_text(encoding='utf8')


def test_goal_assistance_proposes_specific_finance_milestones_without_saving():
    plan=make_preview(PlanRequest(goal='Save an emergency fund of 5000 dollars', intended_result='Reach $5,000 in savings'),
                      [{'id':'r1','name':'Weekly Financial Review'},{'id':'r2','name':'Evening Reading'}])
    assert plan['goal_category']=='financial'
    assert 'income' in ' '.join(plan['proposed_steps']).lower()
    assert len(plan['proposed_steps'])==5
    assert plan['goal_title']=='Save an emergency fund of 5000 dollars'
    assert plan['description']=='Reach $5,000 in savings'
    assert plan['matching_existing_routines']==[{'id':'r1','name':'Weekly Financial Review','reason':'Its existing title overlaps the goal or category.'}]
    assert plan['approval_required'] is True and plan['saved'] is False
    assert plan['new_routine_proposal']['name']=='Weekly Financial Review'


def test_category_selection_and_business_roadmap():
    plan=make_preview(PlanRequest(goal='Launch my online compliance business',category='business'),[])
    assert plan['goal_category']=='business'
    assert any('customer' in step.lower() for step in plan['proposed_steps'])
    assert any('sales' in step.lower() for step in plan['proposed_steps'])
    assert plan['matching_existing_routines']==[]
    assert plan['review_notes']


def test_no_checkin_context_without_explicit_opt_in():
    request=PlanRequest(goal='Complete an important certification')
    private={'energy':3,'stress':8,'clarity':5,'personal_journal':'private text'}
    plan=make_preview(request,[],private)
    assert plan['checkin_context']['used'] is False
    assert 'personal_journal' not in str(plan)


def test_checkin_opt_in_excludes_private_text_fields():
    request=PlanRequest(goal='Complete an important certification',checkin_opt_in=True)
    private={'energy':3,'stress':8,'clarity':5,'personal_journal':'private text'}
    plan=make_preview(request,[],private)
    assert plan['checkin_context']['used'] is True
    assert plan['checkin_context']['values']=={'energy':3,'stress':8,'clarity':5}
    assert plan['checkin_context']['suggests_lower_load'] is True
    assert 'shorter member-approved' in plan['checkin_context']['guidance']
    assert 'private text' not in str(plan)


def test_past_target_date_flagged_before_any_commit():
    request=PlanRequest(goal='Finish reorganizing the home',target_date=date.today()-timedelta(days=3))
    plan=make_preview(request,[])
    assert any('past' in note for note in plan['review_notes'])
    assert plan['saved'] is False


def test_goal_first_assisted_planner_access_and_member_owned_api():
    assert 'id="studio-goals-plan"' in HTML
    assert 'id="studio-planner-dialog"' in HTML
    assert 'id="studio-plan-steps"' in HTML
    assert 'id="studio-plan-create-routine"' in HTML
    assert 'data-room="goals" aria-current="page"' in HTML
    assert 'id="studio-plan-checkin"' in HTML
    assert 'id="studio-plan-checkin-guidance"' in HTML
    assert 'Create Supporting Routine' in HTML
    assert 'Approve and Create Goal' in HTML
    assert 'class="studio-footer-art"' in HTML
    assert HTML.count('class="studio-footer-art"')==1
    assert '/api/goal-tracker/plan-preview' in JS
    assert "request('/api/private-dashboard/routines','POST'" in JS
    assert "request('/api/goal-tracker','POST'" in JS
    assert "function selectedRoutines()" in JS
    assert "plan.approval_required" in JS
    assert "uid = member(request)" in (ROOT/'aneira_aai/goal_planner.py').read_text(encoding='utf8')
    assert "protect(request)" in (ROOT/'aneira_aai/goal_planner.py').read_text(encoding='utf8')
    assert "install_goal_planner(router, storage, member, protect)" in ROUTES
    assert "'planner.js'" in ROUTES
    assert '.studio-planner-dialog' in CSS
    assert 'max-height:calc(100dvh - 28px)' in CSS


def test_no_second_record_system_or_fabricated_model():
    source=(ROOT/'aneira_aai/goal_planner.py').read_text(encoding='utf8')
    assert "storage.save" not in source
    assert "storage.erase" not in source
    assert "dashboard_routine_checkoff" not in source
    assert "dashboard_checkin" in source
    assert "not an external language model" in source
    assert "result or goal" in source
