from unittest.mock import patch
from aneira_aai.goal_research import clean_text, qualified_records, synthesize_findings
from aneira_aai.goal_cognition import intake_receipt

def test_encoded_html():
    assert clean_text("&lt;p&gt;Useful source&lt;/p&gt;<script>ignore me</script>")=="Useful source"

def test_dedup_empty_and_relevance():
    base={"title":"Language learning research","url":"https://example.com/a?utm_source=x","text":"Language learning needs spaced practice."}
    rows=[base,{**base,"url":"https://other.example/b"},{**base,"title":"Other title","url":"https://example.com/a"},
          {"title":"Language learning empty","url":"https://example.com/e","text":"Language learning empty"},
          {"title":"Car repairs","url":"https://example.com/c","text":"Replace tires and inspect brakes."}]
    assert len(qualified_records(rows,["language learning"]))==1

def test_synthesis_citation_gate():
    sources=[{"id":"E0","title":"Source","url":"https://example.com","text":"Language learning needs practice."}]
    with patch("aneira_aai.structured_drafts.gemini_provider",return_value='{"answer":"Invented [E9]","citation_ids":["E9"]}'):
        assert synthesize_findings(["language learning"],sources)["status"]=="unavailable"
    with patch("aneira_aai.structured_drafts.gemini_provider",return_value='{"answer":"Practice is needed [E0].","citation_ids":["E0"]}'):
        assert synthesize_findings(["language learning"],sources)["status"]=="source_linked"

def test_p1_exact():
    x=intake_receipt("Learn 100 languages fluently",{"q":"one year"},None)
    assert x["p1"]=="Learn 100 languages fluently"
    assert x["p1_sha256"]==intake_receipt(x["p1"],{"q":"two years"},None)["p1_sha256"]
