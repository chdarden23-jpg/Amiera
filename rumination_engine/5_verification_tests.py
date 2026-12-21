"""ANEIRA supplied DSP, backend and integrity tests; additional auth and HTTP regression."""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
from scipy import signal

def _load_router_module():
    path = Path(__file__).parent / "3_backend_router.py"
    spec = importlib.util.spec_from_file_location("rumination_router", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod

class TestDSPMath(unittest.TestCase):
    def test_triangle_wave_energy_and_thd(self):
        harmonics = np.arange(1, 2000, 2)
        amps = 1.0 / (harmonics ** 2)
        total_energy = np.sum(amps ** 2)
        fund_pct = (amps[0] ** 2 / total_energy) * 100.0
        thd_pct = np.sqrt(np.sum(amps[1:] ** 2)) / amps[0] * 100.0
        self.assertAlmostEqual(fund_pct, 98.55, places=2)
        self.assertAlmostEqual(thd_pct, 12.12, places=2)
    def test_butterworth_lp280_attenuation(self):
        fs = 48000.0
        b, a = signal.butter(2, 280.0 / (fs / 2.0), btype="low")
        expected = {110.0:-0.10,330.0:-4.67,164.81:-0.49,494.43:-10.30,220.0:-1.40,660.0:-15.03}
        freqs = list(expected.keys())
        _, h = signal.freqz(b,a,worN=freqs,fs=fs)
        mags_db = 20.0*np.log10(np.abs(h))
        for f, db in zip(freqs,mags_db):
            self.assertAlmostEqual(db,expected[f],delta=0.05)
    def test_asymmetric_triangle_fourier_symmetry(self):
        d=0.5
        for n in [2,4,6,8]:
            coeff=(2*np.sin(n*np.pi*d))/(n**2*np.pi**2*d*(1-d))
            self.assertAlmostEqual(coeff,0.0,places=10)
        d=0.25
        coeff_h2=(2*np.sin(2*np.pi*d))/(4*np.pi**2*d*(1-d))
        self.assertGreater(abs(coeff_h2),0.1)
class TestBackendService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod=_load_router_module()
    def test_legacy_rumination_table_is_preserved(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,"legacy.db")
            conn=sqlite3.connect(path)
            conn.execute("CREATE TABLE rumination_sessions (id TEXT PRIMARY KEY, user_id INTEGER NOT NULL, tool_type TEXT NOT NULL)")
            conn.execute("INSERT INTO rumination_sessions VALUES ('legacy-record', 1, 'cognitive-shuffle')")
            conn.commit()
            repo=self.mod.SessionRepository("sqlite:///"+path)
            created=repo.create(self.mod.SessionLogCreate(user_id="1",preset_key="acute",hardware_profile="speaker",duration_sec=180))
            self.assertEqual(repo.list_by_user("1")[0].session_id,created.session_id)
            self.assertEqual(conn.execute("SELECT * FROM rumination_sessions").fetchall(),[("legacy-record",1,"cognitive-shuffle")])
            self.assertEqual([x[1] for x in conn.execute("PRAGMA table_info(rumination_sessions)")],["id","user_id","tool_type"])
            conn.close()
    def test_sdit_word_pool_uniqueness_and_size(self):
        pool=self.mod.SDIT_WORD_POOL
        self.assertEqual(len(pool),len(set(w.lower() for w in pool)))
        self.assertGreaterEqual(len(pool),200)
    def test_sdit_sampling_excludes_and_no_duplicates(self):
        req=self.mod.SDITBatchRequest(count=50,exclude=["acorn","lighthouse","teacup"],seed=42)
        res=self.mod.sample_sdit_words(req)
        self.assertEqual(res.count,50)
        self.assertEqual(len(set(res.words)),50)
        for ex in ["acorn","lighthouse","teacup"]:
            self.assertNotIn(ex,res.words)
    def test_scripts_contain_no_suppression_phrasing(self):
        forbidden=["stop thinking","don't think","do not think","try not to think","push away"]
        for key in ["acute","standard","deep"]:
            cues=self.mod.build_script_cues(key)
            self.assertGreaterEqual(len(cues),4)
            for cue in cues:
                for phrase in forbidden:
                    self.assertNotIn(phrase,cue["text"].lower())
    def test_sqlite_session_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=self.mod.SessionRepository(database_url=f"sqlite:///{os.path.join(tmp,'test.db')}")
            created=repo.create(self.mod.SessionLogCreate(user_id="user_test_1",preset_key="acute",hardware_profile="headphones",
                cadence_mode="adaptive",duration_sec=180,words_shown=14,pre_intensity=8,post_intensity=3))
            self.assertTrue(created.session_id)
            rows=repo.list_by_user("user_test_1")
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0].post_intensity,3)
class TestDeliverableIntegrity(unittest.TestCase):
    def test_no_todo_placeholders(self):
        for name in ["1_web_audio_engine.js","2_session_state_machine.js","3_backend_router.py","4_rumination_hub.html"]:
            content=(Path(__file__).parent/name).read_text(encoding="utf-8")
            self.assertNotIn("# TODO",content)
            self.assertNotIn("// TODO",content)

class TestHTTPIntegration(unittest.TestCase):
    def setUp(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from types import SimpleNamespace
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.mod=_load_router_module()
        app=FastAPI()
        storage=SimpleNamespace(identify_profile=lambda cookie: {"id":int(cookie),"role":"member"} if cookie in {"1","2","3"} else None)
        membership=SimpleNamespace(access=lambda uid: {"active":uid!=3})
        self.mod.install(app,storage,membership,f"sqlite:///{self.tmp.name}/test.db")
        self.client=TestClient(app)
        self.client.cookies.set("aneira_session","1")
    def test_routes_and_mime(self):
        for path in ["/api/rumination-engine/presets","/api/rumination-engine/scripts/standard","/rumination-hub/acoustic/"]:
            self.assertEqual(self.client.get(path).status_code,200,path)
        res=self.client.post("/api/rumination-engine/sdit-words",json={"count":10})
        self.assertEqual(res.status_code,200)
        self.assertEqual(len(res.json()["words"]),10)
        for f in ["1_web_audio_engine.js","2_session_state_machine.js","hub_controller.js"]:
            r=self.client.get("/rumination-hub/acoustic/"+f)
            self.assertEqual(r.status_code,200)
            self.assertIn("application/javascript",r.headers["content-type"])
        self.assertEqual(self.client.get("/rumination-hub/acoustic/3_backend_router.py").status_code,404)
    def test_auth_and_ownership(self):
        body=dict(user_id="2",preset_key="acute",hardware_profile="headphones",duration_sec=180,words_shown=14)
        response=self.client.post("/api/rumination-engine/sessions",json=body)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["user_id"],"1")
        self.assertEqual(self.client.get("/api/rumination-engine/sessions/2").status_code,403)
        self.assertEqual(len(self.client.get("/api/rumination-engine/sessions/1").json()),1)
        self.client.cookies.set("aneira_session","2")
        self.assertEqual(self.client.get("/api/rumination-engine/sessions/2").json(),[])
        self.client.cookies.set("aneira_session","3")
        self.assertEqual(self.client.get("/api/rumination-engine/presets").status_code,403)
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/api/rumination-engine/presets").status_code,401)
    def test_exclusion_exhaustion(self):
        req=self.mod.SDITBatchRequest(count=20,exclude=self.mod.SDIT_WORD_POOL)
        self.assertEqual(self.mod.sample_sdit_words(req).words,[])
    def test_cross_origin(self):
        r=self.client.post("/api/rumination-engine/sdit-words",json={"count":10},headers={"origin":"https://other.example"})
        self.assertEqual(r.status_code,403)
if __name__=="__main__":
    unittest.main(verbosity=2)
