from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from rumination_hub import create_rumination_hub_router, mount_hub_static
from rumination_hub.cognitive_shuffle.word_engine import WORD_BANK, AntiClusteringScheduler, WordEntry
from rumination_hub.emotion_logic.intake_engine import parse_intake
from rumination_hub.emotion_logic.llm_bridge import analyze


ROOT = Path(__file__).resolve().parents[1]


def test_shuffle_constraints_and_impossible_bank():
    for seed in range(100):
        words = AntiClusteringScheduler(seed=seed).generate_session(len(WORD_BANK))
        assert len(words) == len(WORD_BANK)
        assert len({word["word"] for word in words}) == len(WORD_BANK)
        for first, second in zip(words, words[1:]):
            assert first["category"] != second["category"]
            assert first["word"][0] != second["word"][0]
            assert first["word"][-2:] != second["word"][-2:]
    bank = [WordEntry("fern", "plants", 1), WordEntry("fir", "plants", 1)]
    assert len(AntiClusteringScheduler(bank, seed=0).generate_session(2)) == 1


def test_intake_clarifies_and_recognizes_evidence():
    assert not analyze("I miss them")["context_sufficient"]
    packet = parse_intake("They were transparent and showed up consistently after several weeks of difficult conversations.")
    assert packet.context_sufficient
    assert any(item["text"] == "transparent" for item in packet.evidence_items)
    assert any(item["text"] == "breadcrumbs" for item in parse_intake(
        "I noticed breadcrumbs after several weeks of silence and am trying to understand what happened."
    ).evidence_items)
    result = analyze("They were transparent and showed up consistently after several weeks of difficult conversations.")
    assert all(result[key] for key in ("attachment_pull", "cognitive_trap", "objective_reality", "logic_anchor", "conversational_reply"))
    assert result == analyze("They were transparent and showed up consistently after several weeks of difficult conversations.")


def test_tool_routes_and_history_isolation(tmp_path, monkeypatch):
    monkeypatch.setenv("ANEIRA_EMOTION_LOGIC_DB", str(tmp_path / "history.sqlite3"))
    app = FastAPI()
    app.include_router(create_rumination_hub_router())
    mount_hub_static(app)
    client = TestClient(app)
    prefix = "/rumination-hub"
    for tool, asset in (("cognitive-shuffle", "shuffle.js"), ("emotion-logic", "emotion_logic.js")):
        page = client.get(f"{prefix}/{tool}/")
        assert page.status_code == 200
        assert 'localStorage.getItem("aneira_hub_theme")' in page.text
        assert client.get(f"{prefix}/{tool}/static/{asset}").status_code == 200
    assert client.get(f"{prefix}/cognitive-shuffle/api/session?duration_sec=99").status_code == 400
    session = client.get(f"{prefix}/cognitive-shuffle/api/session?duration_sec=90&count=12").json()
    assert session["word_count"] == 12

    url = f"{prefix}/emotion-logic/api"
    first = {"X-History-Key": "a" * 64}
    second = {"X-History-Key": "b" * 64}
    assert client.get(f"{url}/history").status_code == 422
    result = client.post(f"{url}/analyze", headers=first, json={"message": "I miss them"}).json()
    assert not result["context_sufficient"]
    record_id = result["id"]
    assert len(client.get(f"{url}/history", headers=first).json()["turns"]) == 1
    assert client.get(f"{url}/history", headers=second).json()["turns"] == []
    assert client.delete(f"{url}/history/{record_id}", headers=second).status_code == 404
    assert client.delete(f"{url}/history/{record_id}", headers=first).status_code == 200
    assert client.get(f"{url}/history", headers=first).json()["turns"] == []


def test_history_rendering_uses_text_nodes():
    js = (ROOT / "rumination_hub/emotion_logic/static/emotion_logic.js").read_text()
    assert "textContent" in js
    assert "innerHTML" not in js
