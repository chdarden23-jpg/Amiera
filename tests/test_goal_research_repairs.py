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


def test_tinyfish_hobby_adapter_and_missing_key():
    from aneira_aai.goal_research import tinyfish
    with patch.dict("os.environ",{"ANEIRA_TINYFISH_API_KEY":"","TINYFISH_API_KEY":""}), patch("aneira_aai.goal_research.get_json") as request:
        assert tinyfish("language learning")==[]
        request.assert_not_called()
    payload={"results":[{"title":"<p>Language research</p>","url":"example.com/study",
              "snippet":"&lt;p&gt;Language practice improves retention.&lt;/p&gt;","date":"2026-10-01"},
              {"title":"No extract","url":"https://example.com/empty","snippet":""},
              {"title":"Invalid","url":"http://example.com","snippet":"Language practice study"}]}
    with patch.dict("os.environ",{"ANEIRA_TINYFISH_API_KEY":"test-only"}), patch("aneira_aai.goal_research.get_json",return_value=payload) as request:
        rows=tinyfish("language learning")
        assert request.call_args.args[0]=="https://api.search.tinyfish.ai"
        assert request.call_args.args[1]=={"query":"language learning"}
        assert request.call_args.args[2]["X-API-Key"]=="test-only"
        assert len(rows)==1 and rows[0]["url"]=="https://example.com/study"
        assert rows[0]["text"]=="Language practice improves retention."
        assert rows[0]["published"]=="2026-10-01"
        assert rows[0]["provider"]=="TinyFish TinySearch"

def test_tinyfish_unavailable_does_not_break_public_research():
    from aneira_aai.goal_research import research_public
    row={"title":"Language study","url":"https://example.com/study",
         "text":"Language practice improves recall.","provider":"Crossref","published":None,"kind":"abstract"}
    with patch.dict("os.environ",{"ANEIRA_TINYFISH_API_KEY":"test-only","ANEIRA_BRAVE_SEARCH_KEY":"","BRAVE_SEARCH_API_KEY":""}),patch("aneira_aai.goal_research.tinyfish",side_effect=RuntimeError("quota")),patch("aneira_aai.goal_research.crossref",return_value=[row]),patch("aneira_aai.goal_research.wikipedia",return_value=[]):
        report=research_public("language practice")
        assert report["sources"]
        assert "TinyFish TinySearch" in report["providers_attempted"]
        assert any("Unavailable providers" in x and "TinyFish" in x for x in report["limitations"])
