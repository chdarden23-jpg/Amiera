import json
from rumination_hub.emotion_logic.llm_bridge import analyze
from rumination_hub.emotion_logic.semantic_analysis import LogicAIUnavailable


def test_recovered_engine_keeps_research_abstract_and_reply_conversational():
    calls = []
    def transport(payload, **kwargs):
        calls.append(payload)
        text = payload["contents"][0]["parts"][0]["text"]
        if "tools" in payload:
            assert "test-person@example.test" not in text
            assert "my ex" not in text.lower()
            assert "coercive control" in text
            return {"candidates": [{"content": {"parts": [{"text": "Research summary"}]},
                "groundingMetadata": {
                    "groundingChunks": [{"web": {"title": "Coercive control research",
                                                 "uri": "https://www.nih.gov/coercive-control"}}],
                    "groundingSupports": [{"segment": {"text": "Synthetic test claim"},
                                            "groundingChunkIndices": [0]}]}}]}
        data = json.loads(text)
        assert "I went no contact" in data["earlier_member_statements"]
        assert "What led you to go no contact?" in data["previous_assistant_reply"]
        assert "candidate_signals_not_conclusions" in data
        assert data["VERIFIED_RESEARCH_DOSSIER"]
        system = payload["systemInstruction"]["parts"][0]["text"]
        assert "ZERO SYCOPHANCY" in system
        assert "first understand why no contact" in system
        return {"candidates": [{"content": {"parts": [
            {"text": "Synthetic test response. https://fake.example/not-a-source"}]}}]}
    result = analyze(
        "My ex promised change but still engages in coercive control. test-person@example.test.",
        "I went no contact because of repeated controlling behavior.",
        transport=transport, previous_reply="What led you to go no contact?",
    )
    assert len(calls) == 2
    assert result["engine"] == "recovered_reality_check"
    assert result["conversational_reply"] == result["response"] == result["objective_reality"]
    assert "[unverified link omitted]" in result["response"]
    assert "https://www.nih.gov/coercive-control" in result["response"]


def test_provider_failure_is_not_a_canned_response():
    try:
        analyze("I have a thought", transport=lambda *args, **kwargs: {})
    except LogicAIUnavailable:
        pass
    else:
        raise AssertionError("Expected explicit retry rather than canned output")
