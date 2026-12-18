import json
from datetime import date
from unittest.mock import patch
from aneira_aai.goal_research import research_public, analysis_report
from aneira_aai.valkyrie_goal_strands import s07, s17
from aneira_aai.structured_planning import generate
from test_structured_planning import plan

def test_native_funnel_and_bayesian():
    r=s07({"cohorts":[{"exposed":100,"intent":30,"buyers":12}]})
    assert r["pooled"]["purchase_rate"]["rate"]==.12
    lo,hi=r["pooled"]["purchase_rate"]["interval"]
    assert lo<.12<hi
    b=s17({"prior":[1,1],"batches":[{"successes":3,"trials":4}]})
    assert abs(b["posterior_mean"]-2/3)<1e-12
    assert abs(b["probability_above_threshold"]-.8125)<1e-12

def test_provider_leads_and_duplicate_evidence():
    row={"title":"Public paper","url":"https://doi.org/10.1/test","text":"Evidence about app adoption","published":None,"provider":"Crossref","kind":"metadata"}
    with patch.dict("os.environ",{"ANEIRA_BRAVE_SEARCH_KEY":"","BRAVE_SEARCH_API_KEY":""}),patch("aneira_aai.goal_research.crossref",return_value=[row]),patch("aneira_aai.goal_research.wikipedia",return_value=[{**row,"url":"https://en.wikipedia.org/?curid=1","provider":"Wikipedia"}]):
        r=research_public("app adoption")
    assert r["status"]=="leads_retrieved"
    assert len(r["sources"])==1
    assert r["duplicate_content_groups"]
    assert "not independently verified" in r["sources"][0]["integrity"]

def test_no_fabrication_and_no_unauthorized_search():
    assert research_public("")["status"]=="not_requested"
    assert analysis_report({}, {})["results"]==[]
    assert analysis_report({"S07":{"cohorts":[{"exposed":10,"intent":2,"buyers":12}]}},{})["held"]
    assert analysis_report({"S10":{"reservation_values":[7,8]}},{})["held"]
    assert analysis_report({},{"a":"Member answer: actual funnel: exposed=100; intent=30; buyers=12"})["results"][0]["method"]=="S07"

def test_planner_receives_real_native_analysis_and_citations():
    calls=[]
    p=plan()
    research={"status":"leads_retrieved","sources":[{"id":"E0","url":"https://example.com","text":"Source lead"}],"limitations":["Not verified facts"]}
    def provider(system,data):
        x=json.loads(data);calls.append(x)
        assert x["public_research"]["sources"][0]["id"]=="E0"
        assert x["native_analysis"]["results"][0]["result"]["pooled"]["purchase_rate"]["rate"]==.12
        return json.dumps(p)
    r=generate(provider,goal="Save for a car",answers={},routines=[{"id":"r1","name":"Budget"}],checkin=None,checkin_authorized=False,today=date(2026,12,18),research=research,analytical_inputs={"S07":{"cohorts":[{"exposed":100,"intent":30,"buyers":12}]}})
    assert len(calls)==2
    assert r["evidence_report"]["public_research"]["sources"][0]["id"]=="E0"
    assert not r["saved"]

def test_forecast_automatic_recruitment_and_decision_methods():
    from aneira_aai.goal_research import observed_goal_forecasts
    rows=[{"local_date":f"2026-12-{i:02d}","value":10*i} for i in range(1,7)]
    r=observed_goal_forecasts([{"kind":"increase","name":"Subscribers","unit":"count","observations":rows}])
    assert r[0]["result"]["forecast"]==[70.0,80.0,90.0]
    assert observed_goal_forecasts([{"kind":"increase","observations":rows[:-2]}])==[]
    report=analysis_report({"S23":{"states":{"low":0.5,"high":0.5},"opportunities":[{"id":"A","outcomes":{"low":2,"high":6}},{"id":"B","outcomes":{"low":1,"high":4}}]}},{})
    assert report["results"][0]["result"]["ranked"][0]["id"]=="A"
    assert analysis_report({"S22":{"series":[1,2,3],"horizon":1000000,"period":"day"}},{})["held"]

def test_proposed_research_topics_are_suggestions_not_search_calls():
    from aneira_aai.structured_planning import validate_response
    x=validate_response(json.dumps({"status":"questions","questions":[{"id":"q","text":"What is your target?"}],"research_topics":["public app subscription market"]}),set(),date(2026,12,18))
    assert x["research_topics"]==["public app subscription market"]
    assert research_public("")["sources"]==[]
