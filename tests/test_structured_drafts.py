import json
import sys
from datetime import date
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from aneira_aai.structured_drafts import install_structured_drafts, gemini_provider


class MemoryStorage:
    def __init__(self):
        self.records = {}

    def save(self, uid, kind, key, data):
        self.records[uid, kind, key] = json.loads(json.dumps(data))

    def load(self, uid, kind, key):
        data = self.records.get((uid, kind, key))
        return json.loads(json.dumps(data)) if data else None

    def list_records(self, uid, kind):
        return [{"key": k, "data": v} for (u, t, k), v in self.records.items() if (u, t) == (uid, kind)]


class TestDrafts(TestCase):
    def setUp(self):
        self.storage = MemoryStorage()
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
        with patch("aneira_aai.structured_drafts.gemini_provider", self.provider):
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
