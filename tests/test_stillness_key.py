"""Smoke tests for the Stillness Key, without production accounts or data."""
import copy
from pathlib import Path
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
import stillness_key_engine as sk
from stillness_key_integration import install, PersistentHub

class Store:
    def __init__(self):
        self.rows = {}
    def identify_profile(self, token):
        return {"id": int(token), "role": "member"} if token in ("1", "2") else None
    def save(self, uid, kind, key, data):
        self.rows[uid, kind, key] = copy.deepcopy(data)
    def list_records(self, uid, kind):
        return [{"key": key, "data": copy.deepcopy(data)}
                for (owner, record_type, key), data in self.rows.items()
                if (owner, record_type) == (uid, kind)]

def test_engine_defaults():
    m = sk.StillnessKeyHub().get_hub_manifest()
    assert len(m["modules"]) == 4
    assert m["default_rf_plan"]["cycle_seconds"] == 10
    assert m["default_rf_plan"]["inhale_sec"] == 4.5
    assert m["default_tv_plan"]["total_duration_sec"] == 472.5
    assert m["default_sw_plan"]["taper_steps"][-1]["lowpass_hz"] == 200

def test_all_endpoints_and_account_isolation(tmp_path):
    home = tmp_path / "dashboard" / "index.html"
    home.parent.mkdir()
    original = '<div><section id="hubs" aria-label="Specialized Support Hubs"><a href="/grief-hub/">Grief Hub</a></section></div>'
    home.write_text(original)
    app = FastAPI()
    @app.get("/original")
    def original_route():
        return {"ok": True}
    store = Store()
    install(app, store, SimpleNamespace(access=lambda uid: {"active": True}), tmp_path)
    assert home.read_text().count('href="/stillness-key"') == 1
    assert '<a href="/grief-hub/">Grief Hub</a>' in home.read_text()
    c = TestClient(app)
    assert c.get("/stillness-key", follow_redirects=False).status_code == 303
    assert c.get("/api/stillness-key/config").status_code == 401
    c.cookies.set("aneira_session", "1")
    page = c.get("/stillness-key")
    assert page.status_code == 200 and 'data-member="1"' in page.text
    assert "A quiet room inside the noise" in page.text
    assert c.get("/stillness-key/player.js").status_code == 200
    assert c.get("/original").json() == {"ok": True}
    m = c.get("/api/stillness-key/config")
    assert m.status_code == 200 and len(m.json()["modules"]) == 4
    data = {"user_id": "1", "architecture": "ANEIRA-RF", "duration_seconds": 600,
            "pre_arousal_0_10": 8, "post_arousal_0_10": 3, "recovery_latency_seconds": 140}
    for architecture, extra in [
        ("ANEIRA-RF", {}),
        ("ANEIRA-TV", {"audio_only_mode": True}),
        ("ANEIRA-IL", {"trigger_context":"test", "conscious_stance_score":2, "autonomic_reactivity_0_10":8}),
        ("ANEIRA-SW", {"entry_type":"wind_down"}),
        ("ANEIRA-SW", {"entry_type":"morning", "overnight_awakenings":2, "morning_resting_bpm":65, "restoration_rating_0_10":7}),
    ]:
        res = c.post("/api/stillness-key/session", json={**data,"architecture":architecture,"metadata":extra})
        assert res.status_code == 200, res.text
        if architecture == "ANEIRA-IL":
            assert res.json()["metadata"]["autonomic_vs_conscious_gap"] == 6
    history = c.get("/api/stillness-key/history/1")
    assert history.status_code == 200
    assert history.json()["total_sessions"] == 5
    assert history.json()["mean_arousal_reduction"] == 5
    assert history.json()["mean_recovery_latency_seconds"] == 140
    assert len({r["session_id"] for r in history.json()["sessions"]}) == 5
    assert PersistentHub(store).get_longitudinal_summary("1")["total_sessions"] == 5
    assert c.get("/api/stillness-key/history/2").status_code == 403
    assert c.post("/api/stillness-key/session", json={**data,"user_id":"2"}).status_code == 403
    assert c.post("/api/stillness-key/session", json={**data,"pre_arousal_0_10":11}).status_code == 422
    c.cookies.set("aneira_session", "2")
    assert c.get("/api/stillness-key/history/2").json()["total_sessions"] == 0
    assert c.get("/api/stillness-key/history/1").status_code == 403

def test_real_app_bootstrap(monkeypatch, tmp_path):
    from cryptography.fernet import Fernet
    monkeypatch.setenv("ANEIRA_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("ANEIRA_DATABASE", str(tmp_path / "app.sqlite"))
    monkeypatch.setenv("ANEIRA_DB_BACKEND", "sqlite")
    import main
    import sys
    mod = sys.modules["aneira_app_membership"]
    dashboard = Path(mod.__file__).parent / "dashboard" / "index.html"
    assert dashboard.read_text().count('href="/stillness-key"') == 1
    monkeypatch.setattr(mod.storage, "identify_profile", lambda token: {"id":1,"role":"admin"} if token=="test" else None)
    c = TestClient(main.app)
    c.cookies.set("aneira_session", "test")
    assert c.get("/stillness-key").status_code == 200
    assert c.get("/api/stillness-key/config").status_code == 200
    store = Store()
    monkeypatch.setattr(mod.storage, "save", store.save)
    monkeypatch.setattr(mod.storage, "list_records", store.list_records)
    payload = {"user_id":"1", "architecture":"ANEIRA-RF", "duration_seconds":600,
               "pre_arousal_0_10":8, "post_arousal_0_10":3}
    posted = c.post("/api/stillness-key/session", json=payload)
    assert posted.status_code == 200, posted.text
    history = c.get("/api/stillness-key/history/1")
    assert history.status_code == 200 and history.json()["total_sessions"] == 1
    assert c.get("/api/stillness-key/history/2").status_code == 403
