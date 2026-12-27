import json
import sys
import sqlite3
import tempfile
from pathlib import Path
from cryptography.fernet import Fernet
from datetime import date
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from aneira_aai.structured_drafts import install_structured_drafts, gemini_provider


class MemoryStorage:
    def __init__(self, path):
        self.path = path
        self.FERNET = Fernet(Fernet.generate_key())
        with self.connect() as c:
            c.execute("CREATE TABLE records(user_id TEXT,kind TEXT,item_key TEXT,payload BLOB,updated REAL,UNIQUE(user_id,kind,item_key))")

    def connect(self):
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        return c

    def save(self, uid, kind, key, data):
        from aneira_aai.approval import transaction
        with transaction(self, uid) as tx:
            tx.put(kind, key, data)

    def load(self, uid, kind, key):
        with self.connect() as c:
            row = c.execute("SELECT payload FROM records WHERE user_id=? AND kind=? AND item_key=?", (uid,kind,key)).fetchone()
        return json.loads(self.FERNET.decrypt(row["payload"])) if row else None

    def list_records(self, uid, kind):
        with self.connect() as c:
            rows=c.execute("SELECT item_key,payload FROM records WHERE user_id=? AND kind=?", (uid,kind)).fetchall()
        return [{"key": r["item_key"], "data": json.loads(self.FERNET.decrypt(r["payload"]))} for r in rows]

    @property
    def records(self):
        with self.connect() as c:
            return {(r["user_id"],r["kind"],r["item_key"]):r["payload"] for r in c.execute("SELECT * FROM records")}


class TestDrafts(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.storage = MemoryStorage(str(Path(self.tmp.name) / 'test.sqlite'))
        router = APIRouter()

        def member(request):
            uid = request.headers.get("x-test-user")
            if not uid:
                raise HTTPException(401)
            return uid

        install_structured_drafts(router, self.storage, member, lambda request: None)
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
        self.headers = {"x-test-user": "one"}
        self.start = "/api/achievement/goals/draft"
        self.payload = {"goal": "Save for a car", "local_date": date.today().isoformat()}
        self.provider = lambda *_: json.dumps({"status": "questions", "questions": [
            {"id": "q1", "text": "What is the target budget?"}]})

    def test_create_and_respond(self):
        with patch("aneira_aai.structured_drafts.gemini_provider", side_effect=[self.provider(), json.dumps({"status":"questions","questions":[{"id":"q2","text":"What is your current savings balance?"}]})]):
            r = self.client.post(self.start, json=self.payload, headers=self.headers)
            self.assertEqual(r.status_code, 200, r.text)
            draft = r.json()
            self.assertEqual(draft["generation_source"], "gemini")
            self.assertFalse(draft["response"]["saved"])
            path = f"{self.start}/{draft['draft_id']}"
            r = self.client.post(path + "/respond", json={"answers": {"q1": "3000 USD"}, "version": 1}, headers=self.headers)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["version"], 2)
            r = self.client.post(path + "/revise", json={"revision": "Use a longer time frame.", "version": 1}, headers=self.headers)
            self.assertEqual(r.status_code, 409)
            r = self.client.get(path, headers={"x-test-user": "two"})
            self.assertEqual(r.status_code, 404)

    def test_delete_unfinished_draft_is_owned_and_preserves_other_records(self):
        kind = "dashboard_goal_achievement_draft"
        source = {"scope":"mainstream","goal":"Test goal","response":{"status":"questions"},"version":1}
        self.storage.save("one",kind,"draft1",source)
        self.storage.save("one",kind,"draft2",source)
        self.storage.save("two",kind,"draft1",source)
        self.storage.save("one",kind,"approved",{**source,"approved_goal_id":"goal1"})
        self.storage.save("one",kind,"other-scope",{**source,"scope":"dv"})
        self.storage.save("one","dashboard_daily_routine","r1",{"name":"Keep me"})
        path = self.start + "/draft1"
        self.assertEqual(self.client.delete(path).status_code,401)
        self.assertEqual(self.client.delete(path,headers={"x-test-user":"intruder"}).status_code,404)
        self.assertEqual(self.client.delete(self.start+"/approved",headers=self.headers).status_code,409)
        self.assertEqual(self.client.delete(self.start+"/other-scope",headers=self.headers).status_code,404)
        self.assertTrue(self.client.delete(path,headers=self.headers).json()["deleted"])
        self.assertEqual(self.client.get(path,headers=self.headers).status_code,404)
        self.assertEqual([x["draft_id"] for x in self.client.get("/api/achievement/drafts",headers=self.headers).json()["drafts"]],["draft2"])
        self.assertEqual(self.storage.load("two",kind,"draft1"),source)
        self.assertEqual(self.storage.load("one","dashboard_daily_routine","r1"),{"name":"Keep me"})

    def test_failure_preserves_existing_records(self):
        def failure(*args):
            raise TimeoutError()
        with patch("aneira_aai.structured_drafts.gemini_provider", failure):
            r = self.client.post(self.start, json=self.payload, headers=self.headers)
            self.assertEqual(r.status_code, 503)
            self.assertEqual(self.storage.records, {})

    def test_auth(self):
        r = self.client.post(self.start, json=self.payload)
        self.assertEqual(r.status_code, 401)

    def test_real_transport_contract_mocked(self):
        def transport(payload, **options):
            self.assertEqual(payload["systemInstruction"]["parts"][0]["text"], "system")
            self.assertEqual(payload["contents"][0]["parts"][0]["text"], "member")
            self.assertEqual(payload["generationConfig"]["responseMimeType"], "application/json")
            self.assertFalse(options["retry"])
            return {"candidates": [{"finishReason": "STOP", "content": {"parts": [
                {"text": "hidden", "thought": True}, {"text": "{}"}]}}]}
        with patch.dict(sys.modules, {"interactive_journal_engine": SimpleNamespace(_generate_journal_payload=transport)}):
            self.assertEqual(gemini_provider("system", "member"), "{}")

    def test_approve_persists_canonical_goal_and_routine_once(self):
        from test_structured_planning import plan
        proposed=plan()
        proposed["target_date"]=None
        proposed["new_routines"]=[{"name":"Budget Review","steps":["Record balance","Review expenses"]}]
        self.storage.save("one","dashboard_daily_routine","r1",{"scope":"mainstream","name":"Existing","steps":[{"id":"s","text":"Review"}],"links":{"goal_ids":["old"]}})
        with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:json.dumps(proposed)):
            draft=self.client.post(self.start,json=self.payload,headers=self.headers).json()
        path=f"{self.start}/{draft['draft_id']}/approve"
        approval={"version":1,"existing_routine_ids":["r1"],"new_routine_indices":[0]}
        result=self.client.post(path,json=approval,headers=self.headers)
        self.assertEqual(result.status_code,200,result.text)
        gid=result.json()["goal_id"]
        goal=self.storage.load("one","dashboard_goal",gid)
        self.assertEqual(goal["title"],proposed["goal_title"])
        self.assertEqual(goal["steps"][0]["actions"][0]["progress"],0)
        self.assertEqual(goal["aai"]["metric_type"],"increase")
        self.assertEqual(len(self.storage.list_records("one","dashboard_daily_routine")),2)
        self.assertIn(gid,self.storage.load("one","dashboard_daily_routine","r1")["links"]["goal_ids"])
        self.assertEqual(self.storage.load("one","dashboard_daily_routine","r1")["links"]["goal_ids"],["old",gid])
        retry=self.client.post(path,json=approval,headers=self.headers)
        self.assertTrue(retry.json()["already_saved"])
        self.assertEqual(len(self.storage.list_records("one","dashboard_goal")),1)
        self.assertEqual(self.client.post(path,json=approval,headers={"x-test-user":"two"}).status_code,404)
        self.assertEqual(self.client.post(f"{self.start}/{draft['draft_id']}/revise",json={"version":2,"revision":"Change it"},headers=self.headers).status_code,409)
