import asyncio
import json
import httpx
import pytest

# Load the actual committed Golden Vault archive when tested outside app startup.
import base64
import io
from pathlib import Path
import sys
import tarfile
import tempfile

if "aneira_golden_vault" not in sys.modules:
    _vault_test_stage = tempfile.TemporaryDirectory(prefix="aneira_rc_test_")
    _payload = Path(__file__).resolve().parents[1] / "aneira_golden_vault_payload.txt"
    with tarfile.open(
        fileobj=io.BytesIO(base64.b64decode(_payload.read_text(encoding="ascii").strip(), validate=True)),
        mode="r:xz",
    ) as _archive:
        _archive.extractall(_vault_test_stage.name, filter="data")
    sys.path.insert(0, _vault_test_stage.name)

from aneira_golden_vault.reality_check_engine import (
    REQUIRED_KEYS,
    RealityCheckEngine,
    is_query_genuinely_anonymized,
    synthesize_anonymized_research_queries,
)


class CustomUnavailable(RuntimeError):
    pass


def _make_gemini_response(text: str, grounding_metadata: dict | None = None) -> dict:
    candidate: dict = {"content": {"parts": [{"text": text}]}}
    if grounding_metadata is not None:
        candidate["groundingMetadata"] = grounding_metadata
    return {"candidates": [candidate]}


def test_context_sensitive_research_evict_and_psychology_domains():
    evict_queries = synthesize_anonymized_research_queries(
        "My landlord texted that he will evict me tomorrow if I don't pay cash."
    )
    assert len(evict_queries) >= 1
    assert any("eviction" in q for q in evict_queries)

    coercion_queries = synthesize_anonymized_research_queries(
        "He keeps gaslighting me, isolating me from friends, and using silent treatment."
    )
    assert len(coercion_queries) >= 1
    assert any("gaslighting" in q or "coercive" in q for q in coercion_queries)


def test_queries_are_genuinely_anonymized_not_redacted_narratives():
    raw = (
        "My husband John emailed me at john.doe@example.com from 555-867-5309 "
        "saying he will evict me from 123 Maple Street tomorrow."
    )
    queries = synthesize_anonymized_research_queries(raw)
    assert len(queries) >= 1
    for q in queries:
        assert is_query_genuinely_anonymized(q)
        assert "john" not in q.lower()
        assert "maple" not in q.lower()
        assert "555-867-5309" not in q
        assert "tomorrow" not in q.lower()


def test_fallacy_signals_are_candidates_not_conclusions():
    captured_prompts = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        captured_prompts.append(json.dumps(body))
        return httpx.Response(
            200,
            json=_make_gemini_response(
                json.dumps(
                    {
                        "attachment_pull": "Urgency to get certainty is driving an impulsive text.",
                        "cognitive_trap": "Assuming silence means rejection without confirming facts.",
                        "objective_reality": "Established fact: no reply has arrived in three hours. Unknown: the reason.",
                        "logic_anchor": "Wait until tomorrow before acting on assumptions.",
                    }
                )
            ),
        )

    engine = RealityCheckEngine(
        api_key="test-key",
        transport=httpx.MockTransport(handler),
        unavailable_exc=CustomUnavailable,
    )
    asyncio.run(
        engine.analyze(
            trigger="They never reply on time so I know they hate me.",
            time_of_day="Wednesday 6:00 PM EST",
        )
    )
    assert any("CANDIDATE_COGNITIVE_SIGNALS" in p for p in captured_prompts)
    assert any("unverified heuristics" in p for p in captured_prompts)


def test_claim_level_grounding_and_authority_filtering():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        calls.append(body)
        if "tools" in body:
            serialized = json.dumps(body)
            assert "john.doe@example.com" not in serialized
            assert "123 Maple Street" not in serialized
            return httpx.Response(
                200,
                json=_make_gemini_response(
                    "Landlords must provide formal written notice before eviction.",
                    grounding_metadata={
                        "webSearchQueries": ["residential eviction notice legal requirements"],
                        "groundingChunks": [
                            {
                                "web": {
                                    "title": "Cornell Law - Eviction",
                                    "uri": "https://www.law.cornell.edu/wex/eviction",
                                }
                            },
                            {
                                "web": {
                                    "title": "Random Unrelated Blog",
                                    "uri": "https://random-cooking-blog.example/pasta",
                                }
                            },
                        ],
                        "groundingSupports": [
                            {
                                "segment": {
                                    "text": "Formal written notice is required prior to residential eviction."
                                },
                                "groundingChunkIndices": [0],
                            }
                        ],
                        "searchEntryPoint": {"renderedContent": "<div>Google Search</div>"},
                    },
                ),
            )
        return httpx.Response(
            200,
            json=_make_gemini_response(
                json.dumps(
                    {
                        "attachment_pull": "Fear of sudden displacement is driving panic compliance.",
                        "cognitive_trap": "Treating an informal text threat as a court eviction order.",
                        "objective_reality": "Established fact: no court order exists. Reported observation: a threat was texted.",
                        "logic_anchor": "Do not vacate based on a text. Save the message and verify statutory notice rules.",
                    }
                )
            ),
        )

    engine = RealityCheckEngine(
        api_key="test-key",
        transport=httpx.MockTransport(handler),
        unavailable_exc=CustomUnavailable,
    )
    result = asyncio.run(
        engine.analyze(
            trigger="My landlord emailed john.doe@example.com saying he will evict me from 123 Maple Street tomorrow.",
            time_of_day="Wednesday 6:00 PM EST",
        )
    )
    assert set(result.keys()) == REQUIRED_KEYS
    assert len(calls) == 2
    assert "https://www.law.cornell.edu/wex/eviction" in result["objective_reality"]
    assert "random-cooking-blog.example" not in result["objective_reality"]


def test_governance_repairs_banned_sycophancy():
    attempt = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempt["count"] += 1
        if attempt["count"] == 1:
            return httpx.Response(
                200,
                json=_make_gemini_response(
                    json.dumps(
                        {
                            "attachment_pull": "Your feelings are completely valid and you want reassurance.",
                            "cognitive_trap": "Assuming silence equals rejection without evidence.",
                            "objective_reality": "Established fact: no reply has arrived in three hours. Unknown: the reason.",
                            "logic_anchor": "Wait until tomorrow before sending another message.",
                        }
                    )
                ),
            )
        return httpx.Response(
            200,
            json=_make_gemini_response(
                json.dumps(
                    {
                        "attachment_pull": "Urgency to eliminate ambiguity is pushing you to double-text.",
                        "cognitive_trap": "Mind reading: treating a 3-hour gap as confirmed rejection.",
                        "objective_reality": "Established fact: no reply in 3 hours. Unknown: their schedule.",
                        "logic_anchor": "Put the phone down until tomorrow. Act on patterns, not a 3-hour gap.",
                    }
                )
            ),
        )

    engine = RealityCheckEngine(
        api_key="test-key",
        transport=httpx.MockTransport(handler),
        unavailable_exc=CustomUnavailable,
    )
    result = asyncio.run(
        engine.analyze(
            trigger="They haven't texted back in three hours so I know they hate me.",
            time_of_day="Wednesday 7:15 PM EST",
        )
    )
    assert attempt["count"] == 2
    assert "your feelings are completely valid" not in result["attachment_pull"].lower()


def test_missing_api_key_or_outage_raises_unavailable_cleanly():
    engine = RealityCheckEngine(api_key="", unavailable_exc=CustomUnavailable)
    with pytest.raises(CustomUnavailable):
        asyncio.run(
            engine.analyze(
                trigger="I keep thinking I should quit my job today without a backup plan.",
                time_of_day="Wednesday 2:00 PM EST",
            )
        )
