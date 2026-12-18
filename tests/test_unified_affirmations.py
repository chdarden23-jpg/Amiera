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
