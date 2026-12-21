import base64
import io
import json
import re
import sqlite3
import tarfile
import tempfile
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
import urllib.request

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jinja2 import Environment, FileSystemLoader

import aneira_reality_check_engine as engine
import aneira_reality_check_router as router
from aneira_reality_check_live import install_live_reality_check, CSS

def test_exact_approved_page_and_artwork():
    with tempfile.TemporaryDirectory() as d:
        stage = Path(d)
        with tarfile.open(fileobj=io.BytesIO(base64.b64decode(Path("aneira_golden_vault_payload.txt").read_text().strip())), mode="r:xz") as t:
            t.extractall(stage, filter="data")
        install_live_reality_check(stage)
        old = stage / "aneira_golden_vault"
        for name in ["base.html", "emotion.html"]:
            expected = (old/"templates"/name).read_text().replace("/rumination-assets/", "/reality-check-assets/")
            actual = (Path("reality_check_ui/templates")/name).read_text()
            if name == "emotion.html":
                # The authorized native conversion retires the decorative title image,
                # not the approved animated portrait or response/control contract.
                expected = re.sub(r'<img class="rc-decoration " src="/reality-check-assets/reality-master-title\.webp"[^>]*>', "", expected)
                assert 'reality-master-title.webp' not in actual
                assert 'reality-master-button.webp' not in actual
                assert 'id="analyzeEmotion"' in actual
                assert expected.split('<section class="emotion-entry"')[0].split('{% block body %}', 1)[1] == ("\n<div class=\"rc-master\"" + actual.split('<div class="rc-master"', 1)[1].split('<section class="emotion-entry"')[0])
                assert actual.index('class="rc-writing-panel"') < actual.index('id="emotionText"') < actual.index('id="analysis"') < actual.index('class="rc-submit-strip"')
                assert 'id="realityResponse"' in actual
                assert "analysis-card" not in actual
                assert "The Emotional &amp; Attachment Pull" not in actual
            else:
                assert actual == expected
        assert (old/"static/vault.css").read_text().replace("/rumination-assets/", "/reality-check-assets/") == Path("reality_check_ui/static/vault.css").read_text()
        assert "aneiraBreathe" in CSS
        assert "rcPortraitBreathe" in (old/"static/reality-master.css").read_text()

def _reply(text):
    return {"candidates":[{"content":{"parts":[{"text":text}]}}]}

def test_journal_model_and_plain_response(monkeypatch,tmp_path):
    from cryptography.fernet import Fernet
    monkeypatch.setenv("ANEIRA_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("ANEIRA_DATABASE", str(tmp_path / "transport.sqlite"))
    monkeypatch.setenv("ANEIRA_DB_BACKEND", "sqlite")
    monkeypatch.setenv("GEMINI_API_KEY","synthetic-test")
    monkeypatch.delenv("ANEIRA_JOURNAL_GEMINI_MODEL",raising=False)
    import main  # Stage and install the exact application journal engine.
    from interactive_journal_engine import reply
    calls=[]
    def request(req,timeout):
        body=json.loads(req.data)
        calls.append((req.full_url, body))
        if len(calls)==1:
            raise HTTPError(req.full_url,404,"model missing",None,None)
        return io.BytesIO(json.dumps(_reply("You want certainty, but silence is not proof of rejection. Act on what you know, not what you fear.")).encode())
    monkeypatch.setattr(urllib.request,"urlopen",request)
    result=engine.analyze("They haven't replied and I feel worried.","Wednesday")
    assert "gemini-3.5-flash-lite" in calls[0][0]
    assert "gemini-3.1-flash-lite" in calls[1][0]
    assert "responseSchema" not in calls[1][1]["generationConfig"]
    assert result["response"] == "You want certainty, but silence is not proof of rejection. Act on what you know, not what you fear."
    assert result["objective_reality"] == result["response"]
    assert "ATTACHMENT PULL:" not in engine.SYSTEM
    assert "No numbered sections, no headers" in engine.SYSTEM
    assert "Do not automatically agree with the user" in calls[-1][1]["systemInstruction"]["parts"][0]["text"]
    reality_system=calls[-1][1]["systemInstruction"]
    journal_result=reply("Help me think through my options.", [], "Freestyle", mode="freestyle")
    assert journal_result["angle"] == "gemini"
    assert calls[-1][1]["systemInstruction"] != reality_system
    assert calls[-1][1]["generationConfig"] == {"temperature": 0.65, "maxOutputTokens": 1024}


def test_unstructured_response_is_not_discarded(monkeypatch):
    monkeypatch.setattr(engine,"_generate",lambda *a,**k:_reply("Missing a reply is not evidence of rejection."))
    r=engine.analyze("I am worried after a missed message.","Wednesday")
    assert r["objective_reality"]=="Missing a reply is not evidence of rejection."
    assert set(r)==set(engine.KEYS)|{"response","needs_context","cognitive_mode"}

def test_optional_search_failure_still_answers(monkeypatch):
    calls=[]
    def generate(payload,**kw):
        calls.append(payload)
        if "tools" in payload:
            raise engine.RealityCheckUnavailable("Search unavailable")
        if payload.get("generationConfig",{}).get("responseMimeType")=="application/json":
            return _reply(json.dumps({"has_context":True,"research_questions":["What are the general requirements for a residential eviction notice?"]}))
        return _reply("A landlord's threat is not itself a court order.")
    monkeypatch.setattr(engine,"_generate",generate)
    r=engine.analyze("My landlord says he will evict me tomorrow.","Wednesday")
    research=[call for call in calls if "tools" in call]
    assert len(research)==1
    assert "tomorrow" not in str(research[0])
    assert "court order" in r["objective_reality"]

def test_routes_render_persist_and_keep_other_tools(monkeypatch,tmp_path):
    app=FastAPI()
    @app.post("/api/emotion-vs-logic")
    def obsolete():
        raise AssertionError("Old route received request")
    @app.get("/rumination-hub")
    def hub():
        return {"original":True}
    path=tmp_path/"records.db"
    def connect():
        return sqlite3.connect(path)
    with connect() as db:
        db.execute("CREATE TABLE aneira_emotion_logic_sessions (id TEXT PRIMARY KEY,user_id INTEGER,trigger TEXT,time_of_day TEXT,analysis_json TEXT,saved INTEGER,created_at REAL)")
        db.execute("CREATE TABLE aneira_rumination_vault (id TEXT PRIMARY KEY,user_id INTEGER,source TEXT,content_json TEXT,created_at REAL)")
    storage=SimpleNamespace(connect=connect,identify_profile=lambda cookie:{"id":1,"role":"member"} if cookie=="test" else None)
    membership=SimpleNamespace(access=lambda uid:{"active":True})
    result={**dict.fromkeys(engine.KEYS,""),"objective_reality":"Here is a direct answer.","response":"Here is a direct answer."}
    monkeypatch.setattr(router,"analyze",lambda *a:result)
    router.install(app,storage,membership)
    client=TestClient(app)
    payload={"trigger":"I feel concerned about a decision.","time_of_day":"Wednesday"}
    assert client.post("/api/emotion-vs-logic",json=payload).status_code==401
    client.cookies.set("aneira_session","test")
    old=client.get("/emotion-vs-logic",follow_redirects=False)
    assert old.status_code==307 and old.headers["location"]=="/rumination-hub/emotion-vs-logic"
    page=client.get(old.headers["location"])
    assert page.status_code==200 and 'aria-label="Rumination Hub tools"' in page.text
    assert "rc-portrait-motion" in page.text and "/reality-check-assets/" in page.text
    assert 'id="realityResponse"' in page.text and 'class="analysis-card"' not in page.text
    assert 'id="saveEmotion"' not in page.text
    script=client.get("/reality-check-assets/emotion.js").text
    assert "result.response" in script and "anchorBreathing" not in script
    assert client.get("/reality-check-assets/reality-master-portrait.webp").content==Path("static/reality-master/portrait.webp").read_bytes()
    assert client.get("/reality-check-assets/reality-check.css").status_code==200
    response=client.post("/api/emotion-vs-logic",json=payload)
    assert response.status_code==200,response.text
    data=response.json()
    assert all(data[k]==v for k,v in result.items())
    rid=data["analysis_id"]
    assert client.get("/api/emotion-vs-logic/"+rid).json()["response"]=="Here is a direct answer."
    assert client.post("/api/emotion-vs-logic/"+rid+"/save").status_code==404
    with connect() as db:
        assert db.execute("SELECT count(*) FROM aneira_emotion_logic_sessions").fetchone()[0]==1
        assert db.execute("SELECT count(*) FROM aneira_rumination_vault").fetchone()[0]==0
    assert client.get("/rumination-hub").json()=={"original":True}

def test_unavailable_is_503_not_canned(monkeypatch,tmp_path):
    app=FastAPI()
    storage=SimpleNamespace(connect=lambda:sqlite3.connect(tmp_path/"records.db"),identify_profile=lambda c:{"id":1,"role":"admin"})
    router.install(app,storage,SimpleNamespace())
    def unavailable(*args): raise engine.RealityCheckUnavailable("Provider unavailable")
    monkeypatch.setattr(router,"analyze",unavailable)
    c=TestClient(app)
    r=c.post("/api/emotion-vs-logic",json={"trigger":"I feel concerned about a decision.","time_of_day":"Wednesday"})
    assert r.status_code==503
    assert r.json()=={"detail":"Provider unavailable"}
