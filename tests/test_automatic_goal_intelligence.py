import json
from datetime import date
from pathlib import Path
from unittest.mock import patch,Mock
from aneira_aai.structured_planning import generate,InvalidPlan
from aneira_aai.goal_research import automatic_research,safe_public_topic,analysis_report
from test_goal_planning_recovery import GOAL,ANSWERS,plan

def test_member_ui_has_no_technical_controls():
    js=(Path(__file__).resolve().parents[1]/"achievement_center_ui"/"center.js").read_text()
    for phrase in ("Structured observations","Public research topic","Use real observed values","Advanced measured data","renderEvidence","public_research_topic","analytical_inputs"):
        assert phrase not in js
    assert "What would you like to achieve?" in js
    assert "Continue developing my plan" in js

def test_research_is_automatic_before_review():
    p=plan();p["research_topics"]=["subscription app market demand"]
    reports=[]
    def research(topics):
        reports.extend(topics)
        return {"status":"leads_retrieved","sources":[{"id":"E0","text":"public evidence lead"}]}
    def provider(system,data):
        ctx=json.loads(data)
        if ctx.get("review_required"):
            assert ctx["public_research"]["sources"][0]["id"]=="E0"
            assert "ANTI-CAPPING" in system
        return json.dumps(p)
    result=generate(provider,goal=GOAL,answers=ANSWERS,routines=[],checkin=None,checkin_authorized=False,today=date(2026,12,18),researcher=research)
    assert reports==["subscription app market demand"]
    assert result["evidence_report"]["public_research"]["sources"]
    assert result["measurements"][0]["target"]==12000

def test_explicit_target_cannot_be_capped():
    p=plan();bad=plan();bad["measurements"][0]["target"]=500
    provider=Mock(side_effect=[json.dumps(bad),json.dumps(p),json.dumps(p)])
    result=generate(provider,goal=GOAL,answers=ANSWERS,routines=[],checkin=None,checkin_authorized=False,today=date(2026,12,18))
    assert result["measurements"][0]["target"]==12000
    assert json.loads(provider.call_args_list[1].args[1])["repair_required"]=="explicit member target omitted or reduced"

def test_private_topics_blocked_and_ordinary_words_supported():
    assert safe_public_topic("my private app") is None
    assert safe_public_topic("john@example.com") is None
    assert safe_public_topic("123 main street") is None
    assert safe_public_topic("subscription app market demand")=="subscription app market demand"
    with patch("aneira_aai.goal_research.research_public") as public,patch("aneira_aai.goal_research.grounded_leads") as grounded:
        assert automatic_research(["my private app"])["status"]=="not_requested"
        public.assert_not_called();grounded.assert_not_called()
    report=analysis_report({},{"q":"Member answer: Last week I had 100 views, 30 clicks and 12 paid subscribers."})
    assert report["results"][0]["result"]["pooled"]["purchase_rate"]["rate"]==.12

def test_generated_grounding_is_not_independent_evidence():
    with patch("aneira_aai.goal_research.research_public",return_value={"status":"no_evidence","sources":[]}),patch("aneira_aai.goal_research.grounded_leads",return_value=[{"text":"model summary","url":"https://example.com"}]):
        result=automatic_research(["subscription app market demand"])
    assert result["sources"]==[]
    assert result["grounded_discovery_leads"][0]["text"]=="model summary"


def test_technical_question_rejected_and_repaired():
    bad={"status":"questions","questions":[{"id":"q","text":"Enter your structured observations."}]}
    good={"status":"questions","questions":[{"id":"q","text":"What kind of app are you launching?"}]}
    provider=Mock(side_effect=[json.dumps(bad),json.dumps(good)])
    result=generate(provider,goal="Launch my app",answers={},routines=[],checkin=None,checkin_authorized=False,today=date(2026,12,18))
    assert result["questions"][0]["text"]==good["questions"][0]["text"]
    assert json.loads(provider.call_args_list[1].args[1])["repair_required"]=="member-facing technical instructions"
