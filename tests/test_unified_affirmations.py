import json
from datetime import date
import pytest
from fastapi import HTTPException
from aneira_unified_affirmations import Selection, normalized_input, validate_cards, synthesize, catalog

CARDS=[{"type":"reality","text":"I am worthy of respect even when my confidence has been shaken."},{"type":"mantra","text":"I am capable of choosing what supports my strength and independence."},{"type":"standard","text":"I am committed to protecting my energy without abandoning my ambitions."}]
def payload(cards=CARDS):return json.dumps({"cards":cards})
def test_three_axes_and_custom():
    p=Selection(feelings=["Angry","Hopeful"],needs=["Courage","Reassurance"],desired=["Strong","Peaceful"],feeling_text="Facing a transition",need_text="Faith in my choice",desired_text="Ready for change",local_date=date.today())
    result=normalized_input(p)
    assert result["feelings"]==["Angry","Hopeful"] and result["needs"]==["Courage","Reassurance"]
    assert result["desired"]==["Strong","Peaceful"] and result["desired_text"]=="Ready for change"
    assert "Mental Clarity" not in sum([list(v) for v in catalog()["needs"].values()],[])
    assert normalized_input(Selection(feeling_text="Mixed feelings",need_text="Connection",desired_text="Hope",local_date=date.today()))["feelings"]==[]
@pytest.mark.parametrize("fields",[{"feelings":["Unknown"],"needs":["Courage"],"desired":["Strong"]},{"feelings":["Angry","Angry"],"needs":["Courage"],"desired":["Strong"]},{"feelings":["Angry"],"needs":["Courage"]}])
def test_invalid_inputs(fields):
    with pytest.raises(HTTPException) as e:normalized_input(Selection(local_date=date.today(),**fields))
    assert e.value.status_code==422

def test_valid_generation():
    assert validate_cards(payload(),[])==CARDS
@pytest.mark.parametrize("bad",["You are capable of doing anything you want to achieve.","I am worthless and incapable of doing anything in life.","I am capable of taking action. Try a breathing exercise.","I am ready to believe in my own power?","I am strong. I am ready to move through every difficulty.","I am <script>capable of living with self respect.</script>"])
def test_reject_bad_language(bad):
    cards=[{**CARDS[0],"text":bad},*CARDS[1:]]
    with pytest.raises(ValueError):validate_cards(payload(cards),[])
def test_repetition():
    with pytest.raises(ValueError):validate_cards(payload(),[CARDS[0]["text"]])
def test_semantic_context_and_retry():
    seen=[]
    def gen(system,data):
        seen.append(dict(data))
        return "{}" if len(seen)==1 else payload()
    inputs={"feelings":["Angry","Hopeful"],"needs":["Courage","Reassurance"],"desired":["Strong","Peaceful"]}
    assert synthesize(inputs,[],None,generate=gen)==CARDS
    assert len(seen)==2 and all(s["desired"]==inputs["desired"] for s in seen)
    assert "revision_instruction" in seen[1]
def test_unavailable_does_not_substitute():
    def fail(*a):raise OSError("unavailable")
    with pytest.raises(HTTPException) as e:synthesize({},[],None,generate=fail)
    assert e.value.status_code==503
def test_invalid_twice():
    with pytest.raises(HTTPException) as e:synthesize({},[],None,generate=lambda *a:"{}")
    assert e.value.status_code==502


def test_affirmations_use_the_shared_gemini_connection_with_scoped_recovery(monkeypatch):
    import sys
    from types import SimpleNamespace
    from aneira_unified_affirmations import provider
    seen = {}
    def transport(data, **kwargs):
        seen.update(kwargs)
        seen["payload"] = data
        return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"live fixture"}]}}]}
    monkeypatch.setitem(sys.modules,"interactive_journal_engine",SimpleNamespace(_generate_journal_payload=transport))
    assert provider("existing engine instructions",{"feelings":["Anxious"]}) == "live fixture"
    assert seen["model_candidates"] == ("gemini-3.5-flash-lite","gemini-3.8-flash")
    assert seen["retry"] is True
    assert seen["payload"]["systemInstruction"]["parts"][0]["text"] == "existing engine instructions"


def test_python_plan_preserves_mixed_feelings_and_combines_needs_with_direction():
    from aneira_unified_affirmations import build_card_plan
    data={"feelings":["Betrayed","Hopeful","Exhausted"],"needs":["Reassurance","Rest","Independence"],
          "desired":["Capable","Peaceful"],"feeling_text":""}
    plan=build_card_plan(data)
    assert plan["reported_feeling_signals"]==["hurt_or_mistrust","low_energy","existing_strength"]
    assert {"intact_worth","rest_without_earning","agency_and_rest","keep_mixed_feelings"} <= plan["bridges"].keys()
    assert plan["desired_capacity_signals"]==["agency","rest_or_steadiness"]
    assert [c["type"] for c in plan["cards"]]==["reality","mantra","standard"]
    assert all("text" not in c for c in plan["cards"]) # No prewritten cards.


def test_positive_only_custom_and_optional_checkin_are_not_confused():
    from aneira_unified_affirmations import build_card_plan
    upbeat={"feelings":["Happy","Proud"],"needs":["Recognition of progress"],"desired":["Inspired"]}
    assert list(build_card_plan(upbeat)["bridges"])==["build_on_existing_strength"]
    assert "checkin_stress_strength" in build_card_plan(upbeat,{"stress":9})["bridges"]
    custom={"feeling_text":"I am not betrayed and I am happy.","need_text":"I need reassurance","desired_text":"ready and capable"}
    assert "hurt_or_mistrust" not in build_card_plan(custom)["reported_feeling_signals"]
    assert build_card_plan(custom)["stated_need_signals"]==["worth_or_validation"]
    assert build_card_plan(custom)["desired_capacity_signals"]==["agency"]


def test_model_receives_coded_plan_and_echo_retries_without_repeating_leak():
    captured=[]
    inputs={"feelings":["Insecure"],"needs":["Self-trust"],"desired":["Confident"],
            "feeling_text":"My supervisor compared my work to my neighbor at yesterday's team meeting."}
    leaked=[{"type":"reality","text":"I am grounded even though my supervisor compared my work to my neighbor at yesterday's team meeting."},*CARDS[1:]]
    def gen(system,data):
        captured.append((system,dict(data)))
        return payload(leaked if len(captured)==1 else CARDS)
    revised=synthesize(inputs,[],None,generate=gen)
    assert revised==CARDS
    assert "intact_worth" in captured[0][1]["aneira_card_plan"]["bridges"]
    assert "echoed private wording" in captured[1][1]["revision_instruction"]
    assert "supervisor" not in captured[1][1]["revision_instruction"]
    assert "Follow the application-owned ANEIRA card plan" in captured[0][0]


def test_rejects_conditioned_rest_and_false_safety_before_saving():
    from aneira_unified_affirmations import build_card_plan, enforce_shaping_rules
    data={"feelings":["Exhausted"],"needs":["Rest"],"desired":["Secure"]}
    plan=build_card_plan(data)
    with pytest.raises(ValueError,match="conditional"):
        enforce_shaping_rules([{"text":"I am entitled to rest only after I finish every responsibility."}],data,plan)
    with pytest.raises(ValueError,match="certainty"):
        enforce_shaping_rules([{"text":"I am completely safe and nothing can hurt me, no matter what happens."}],data,plan)


@pytest.mark.parametrize("wrong", [
    "I am holding the weight of an anxious urgency as I try to find clarity.",
    "I am carrying the burden of my anxiety and looking for more control.",
    "I am anxious about the urgency of everything that needs to be done.",
    "I am capable of making a choice but still feel overwhelmed.",
])
def test_machine_rewrites_distress_as_context_not_identity(wrong):
    from aneira_unified_affirmations import synthesize
    seen=[]
    def gen(system, payload):
        seen.append(payload)
        deck=[{"type":"reality","text":wrong},*CARDS[1:]] if len(seen)==1 else CARDS
        assert "not their current distress" in system
        return json.dumps({"cards":deck})
    deck=synthesize({"feelings":["Anxious"],"needs":["Clarity"],"desired":["In Control"]},[],None,generate=gen)
    assert deck==CARDS and len(seen)==2
    assert "declare a constructive" in json.dumps(seen[-1])


def test_python_converts_anxious_urgency_into_three_positive_declaration_anchors():
    from aneira_unified_affirmations import build_card_plan
    p=build_card_plan({"feelings":["Anxious"],"needs":["Clarity"],"desired":["In Control"]})
    assert [c["anchor"] for c in p["cards"]]==["I am worthy of","I am capable of","I am committed to"]
    assert "choose priorities" in p["cards"][1]["focus"]
    assert "Declare the capacity, not the pressure." in p["bridges"]["credible_capacity"]
    assert "distinct" in p["cards"][2]["focus"]


@pytest.mark.parametrize("wanted", [
    "I want freedom to change course without explaining myself.",
    "I need to feel free to change course.",
    "I want to be comfortable changing course when priorities shift.",
])
def test_direction_change_is_not_an_education_goal(wanted):
    seen = []

    def gen(system, prompt):
        seen.append(prompt)
        return payload()

    inputs = {
        "feelings": [],
        "needs": [],
        "desired": [],
        "feeling_text": "I am adjusting to several changes at once.",
        "need_text": "I need room to decide what matters first.",
        "desired_text": wanted,
    }
    assert synthesize(inputs, [], None, generate=gen) == CARDS
    assert len(seen) == 1
    assert seen[0]["desired_text"] == wanted
    assert "education" not in seen[0]["aneira_card_plan"]["bridges"].get("stated_domains", [])


@pytest.mark.parametrize("wanted", [
    "I want to change my course.",
    "I want to change course requirements for my program.",
    "I want to change course. I also need to prepare for an exam.",
])
def test_real_education_signals_remain_checked(wanted):
    from aneira_unified_affirmations import build_card_plan, enforce_shaping_rules

    inputs = {"desired_text": wanted}
    plan = build_card_plan(inputs)
    assert "education" in plan["bridges"]["stated_domains"]
    with pytest.raises(ValueError, match="misaligned"):
        enforce_shaping_rules(CARDS, inputs, plan)
    educational = [
        CARDS[0],
        {"type": "mantra", "text": "I am capable of organizing study topics into a clear learning plan."},
        CARDS[2],
    ]
    assert enforce_shaping_rules(educational, inputs, plan) == educational


def test_idiom_keeps_its_field_boundary_for_planning_and_validation():
    from aneira_unified_affirmations import build_card_plan, enforce_shaping_rules

    inputs = {"need_text": "I need to be able to change course",
              "desired_text": "I want to feel independent"}
    plan = build_card_plan(inputs)
    assert "education" not in plan["bridges"].get("stated_domains", [])
    assert enforce_shaping_rules(CARDS, inputs, plan) == CARDS
