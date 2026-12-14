"""Isolated IRONCLAD tests for Daily Check-In other_feeling -> daily affirmation.

Run only against an ephemeral PostgreSQL database with
ANEIRA_DB_BACKEND=postgres and test-only encryption credentials.
The extracted canonical runtime must be on PYTHONPATH, patched by
aneira_checkin_freehand.install_checkin_freehand_affirmation first.
"""
from __future__ import annotations

import io
import json
import os
import time
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import patch

import storage
from dashboard import affirmation_intelligence as affirm
from dashboard import daily_affirmation_engine as original
from dashboard.router import UniversalDailyCheckin, _save_checkin_and_affirmation


def base_response(day="2026-12-14"):
    mirror = "Your check-in records today's reported feelings and energy."
    lead = "YOUR AFFIRMATION TO GROUND"
    grounding = "I can choose one practical next step."
    return {
        "mirror_text": mirror, "lead_in": lead,
        "grounding_text": grounding,
        "full_text": mirror + "\n\n" + lead + "\n" + grounding,
        "mirror_id": "ai-mirror-01", "grounding_id": "ai-ground-01",
        "theme": "forward_focus", "checkin_date": day,
    }


def checkin(text):
    return UniversalDailyCheckin(
        timezone_offset=0, feelings=["Stressed"], other_feeling=text,
        energy=5, stress=7, clarity=6, physical=6,
        sleep_hours=6.0, sleep_quality="Fair",
        focus=["Work"], custom_focus="", reflection=""
    )


class CheckInFreehandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.environ.get("ANEIRA_DB_BACKEND") == "postgres", (
            "This is a PostgreSQL integration test, never a SQLite test."
        )
        storage.init()
        affirm.init()
        cls.user = storage.register(
            "affirmation-freehand-" + uuid.uuid4().hex[:12] + "@example.invalid",
            "SyntheticTestPass12345"
        )
        with storage.connect() as conn:
            row = conn.execute("SELECT current_database() AS database_name").fetchone()
            assert row["database_name"], "Expected a real PostgreSQL session."

    def test_01_typical_freehand_uses_gemini_synthesis(self):
        text = "I'm overwhelmed at work and exhausted after my double shift."
        result_text = "I feel overwhelmed by my workload, and I can focus on one manageable task."
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily", return_value=base_response()):
            with patch.object(affirm, "_aneira_freehand_gemini", return_value=result_text) as call:
                result = affirm.compose_daily(self.user, checkin(text), "2026-12-14")
        call.assert_called_once_with(text)
        self.assertEqual(result["grounding_text"], result_text)
        self.assertEqual(result["full_text"].splitlines()[-1], result_text)
        self.assertEqual(result["mirror_text"], base_response()["mirror_text"])

    def test_02_fragmented_freehand_falls_back_to_clean_first_person(self):
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily", return_value=base_response()):
            with patch.object(affirm, "_aneira_freehand_gemini", return_value=None):
                result = affirm.compose_daily(self.user, checkin("ugh work nonstop tired af"), "2026-12-14")
        self.assertIn("work", result["grounding_text"])
        self.assertTrue(result["grounding_text"].startswith("I "))
        self.assertTrue(result["grounding_text"].endswith("."))
        self.assertNotIn("ugh", result["grounding_text"])

    def test_03_blank_freehand_preserves_original_output(self):
        expected = base_response()
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily", return_value=expected):
            with patch.object(affirm, "_aneira_freehand_gemini") as request:
                actual = affirm.compose_daily(self.user, checkin(" \n "), "2026-12-14")
        self.assertEqual(actual, expected)
        request.assert_not_called()

    def test_04_gemini_timeout_uses_clean_python_fallback(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "synthetic-test-key"}, clear=False):
            with patch.object(affirm.urllib.request, "urlopen", side_effect=TimeoutError("offline")):
                with patch.object(affirm, "_aneira_pre_freehand_compose_daily", return_value=base_response()):
                    actual = affirm.compose_daily(self.user, checkin("I feel anxious about tomorrow"), "2026-12-14")
        self.assertTrue(actual["grounding_text"].startswith("I "))
        self.assertIn("unsettled", actual["grounding_text"])
        self.assertTrue(actual["grounding_text"].endswith("."))

    def test_05_real_gemini_response_contract_parses_json(self):
        candidate = "I feel tired today, and I can choose a realistic next step."
        response = {
            "candidates": [{"content": {"parts": [
                {"text": json.dumps({"grounding_text": candidate})}
            ]}}]
        }
        with patch.dict(os.environ, {"GEMINI_API_KEY": "synthetic-test-key"}, clear=False):
            with patch.object(affirm.urllib.request, "urlopen", return_value=io.BytesIO(json.dumps(response).encode())):
                generated = affirm._aneira_freehand_gemini("I feel tired today")
        self.assertEqual(generated, candidate)

    def test_06_real_postgres_checkin_and_both_affirmation_records_match(self):
        day = "2026-12-14"
        freehand = "I feel nervous about work and need to focus."
        check = checkin(freehand)
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily", return_value=base_response(day)):
            with patch.object(affirm, "_aneira_freehand_gemini", return_value=None):
                generated = affirm.compose_daily(self.user, check, day)
        stamp = time.time()
        rid = uuid.uuid4().hex
        record = {
            **check.model_dump(), "universal_version": 1,
            "local_date": day, "timestamp": stamp,
            "affirmation": generated["full_text"]
        }
        saved = _save_checkin_and_affirmation(self.user, rid, record, generated, day, stamp)
        self.assertEqual(saved["full_text"], generated["full_text"])
        self.assertEqual(storage.load(self.user, "dashboard_checkin", rid)["other_feeling"], freehand)
        self.assertEqual(storage.load(self.user, original.KIND, day)["full_text"], generated["full_text"])
        self.assertEqual(affirm.load_daily(self.user, day)["full_text"], generated["full_text"])
        self.assertEqual(affirm.load_daily(self.user, day)["grounding_text"], generated["grounding_text"])


if __name__ == "__main__":
    unittest.main()
