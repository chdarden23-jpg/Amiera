"""ANEIRA two-output Daily Check-In contract tests on ephemeral PostgreSQL.

All identities and entries are synthetic. Preserves the existing encrypted
storage and same-date retrieval behavior. This suite covers the V2 replacement,
including when the member did not type freehand feelings.
"""
from __future__ import annotations

import io
import json
import os
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

import storage
from dashboard import affirmation_intelligence as affirm
from dashboard import daily_affirmation_engine as original
from dashboard.router import UniversalDailyCheckin, _save_checkin_and_affirmation


def base_response(day="2026-12-14"):
    mirror = "Your check-in records today's reported feelings and energy."
    lead = "Ground in this affirmation for the day:"
    grounding = "I can choose one practical next step."
    return {
        "mirror_text": mirror, "lead_in": lead,
        "grounding_text": grounding,
        "full_text": mirror + "\n\n" + lead + "\n" + grounding,
        "mirror_id": "ai-mirror-01", "grounding_id": "ai-ground-01",
        "theme": "forward_focus", "checkin_date": day,
    }


def checkin(text="", *, feelings=None, focus=None, stress=7, energy=5):
    return UniversalDailyCheckin(
        timezone_offset=0, feelings=feelings if feelings is not None else ["Stressed"],
        other_feeling=text, energy=energy, stress=stress, clarity=6, physical=6,
        sleep_hours=6.0, sleep_quality="Fair",
        focus=focus if focus is not None else ["Work"], custom_focus="",
        reflection="Looking forward to finishing my report."
    )


class CheckInV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.environ.get("ANEIRA_DB_BACKEND") == "postgres", (
            "This is a PostgreSQL integration test, never a SQLite test."
        )
        storage.init()
        affirm.init()
        cls.user = storage.register(
            "affirmation-v2-" + uuid.uuid4().hex[:12] + "@example.invalid",
            "SyntheticTestPass12345"
        )
        with storage.connect() as conn:
            row = conn.execute("SELECT current_database() AS database_name").fetchone()
            assert row["database_name"], "Expected a real PostgreSQL session."

    def test_01_gemini_creates_two_distinct_outputs(self):
        member_text = "I'm overwhelmed at work and exhausted after my double shift."
        mirror = ("You are carrying a heavy workload and your energy is stretched. "
                  "Today calls for choosing priorities rather than meeting every demand.")
        grounding = ("I can protect my attention and make meaningful progress "
                     "without trying to solve everything.")
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily",
                          return_value=base_response()):
            with patch.object(affirm, "_aneira_two_part_gemini",
                              return_value=(mirror, grounding)) as call:
                result = affirm.compose_daily(
                    self.user, checkin(member_text), "2026-12-14")
        call.assert_called_once()
        context = call.call_args.args[0]
        self.assertEqual(context["member_words"], member_text)
        self.assertIn("Work", context["focus"])
        self.assertEqual(result["mirror_text"], mirror)
        self.assertEqual(result["grounding_text"], grounding)
        self.assertEqual(result["lead_in"], "Grounding Affirmation")
        self.assertEqual(result["affirmation_version"], 2)
        self.assertIn("\n\nGROUNDING AFFIRMATION\n", result["full_text"])
        self.assertNotIn("Ground in this affirmation", result["full_text"])

    def test_02_freehand_fallback_returns_grammatical_two_parts(self):
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily",
                          return_value=base_response()):
            with patch.object(affirm, "_aneira_two_part_gemini", return_value=None):
                result = affirm.compose_daily(
                    self.user, checkin("ugh work nonstop tired af"), "2026-12-14")
        self.assertIn("Work", result["mirror_text"])
        self.assertTrue(result["grounding_text"].startswith("I "))
        self.assertNotIn("ugh", result["grounding_text"])
        self.assertNotIn("/10", result["mirror_text"])

    def test_03_blank_freehand_still_generates_both_parts(self):
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily",
                          return_value=base_response()):
            with patch.object(affirm, "_aneira_two_part_gemini", return_value=None):
                result = affirm.compose_daily(self.user, checkin(" \n "), "2026-12-14")
        self.assertEqual(result["affirmation_version"], 2)
        self.assertTrue(result["mirror_text"])
        self.assertTrue(result["grounding_text"])
        self.assertNotIn("Ground in this affirmation", result["full_text"])

    def test_04_invalid_llm_output_replaced_not_displayed(self):
        invalid_mirror = "You selected stress 7/10 and physical well-being 6/10."
        invalid_grounding = "Ground in this affirmation for the day:"
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily",
                          return_value=base_response()):
            with patch.object(affirm, "_aneira_two_part_gemini",
                              return_value=(invalid_mirror, invalid_grounding)):
                result = affirm.compose_daily(self.user, checkin(""), "2026-12-14")
        self.assertNotIn("/10", result["mirror_text"])
        self.assertNotIn("Ground in this affirmation", result["full_text"])
        self.assertTrue(result["grounding_text"].startswith("I "))

    def test_05_gemini_response_contract_parses_two_fields(self):
        mirror = ("You have a demanding day ahead, and your check-in shows that "
                  "choosing one priority matters more than clearing the entire list.")
        grounding = ("I can focus on what counts without taking responsibility "
                     "for every unfinished demand.")
        response = {"candidates": [{"content": {"parts": [
            {"text": json.dumps({"mirror_text": mirror,
                                 "grounding_text": grounding})}
        ]}}]}
        with patch.dict(os.environ, {"GEMINI_API_KEY": "synthetic-test-key"}, clear=False):
            with patch.object(affirm.urllib.request, "urlopen",
                              return_value=io.BytesIO(json.dumps(response).encode())):
                generated = affirm._aneira_two_part_gemini(
                    affirm._aneira_v2_context(checkin("A lot to do at work")))
        self.assertEqual(generated, (mirror, grounding))

    def test_06_postgres_atomic_save_and_reopen(self):
        day = "2026-12-14"
        freehand = "I feel nervous about work and need to focus."
        check = checkin(freehand)
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily",
                          return_value=base_response(day)):
            with patch.object(affirm, "_aneira_two_part_gemini", return_value=None):
                generated = affirm.compose_daily(self.user, check, day)
        stamp = time.time()
        record_id = uuid.uuid4().hex
        record = {**check.model_dump(), "universal_version": 1,
                  "local_date": day, "timestamp": stamp,
                  "affirmation": generated["full_text"]}
        saved = _save_checkin_and_affirmation(
            self.user, record_id, record, generated, day, stamp)
        self.assertEqual(saved["full_text"], generated["full_text"])
        self.assertEqual(storage.load(self.user, "dashboard_checkin", record_id)
                         ["other_feeling"], freehand)
        self.assertEqual(storage.load(self.user, original.KIND, day)
                         ["full_text"], generated["full_text"])
        reopened = affirm.load_daily(self.user, day)
        self.assertEqual(reopened["mirror_text"], generated["mirror_text"])
        self.assertEqual(reopened["grounding_text"], generated["grounding_text"])
        self.assertEqual(reopened["full_text"], generated["full_text"])

    def test_07_different_checkins_do_not_get_same_fallback(self):
        with patch.object(affirm, "_aneira_pre_freehand_compose_daily",
                          return_value=base_response()):
            with patch.object(affirm, "_aneira_two_part_gemini", return_value=None):
                stressed = affirm.compose_daily(
                    self.user, checkin("", feelings=["Stressed"],
                                       focus=["Work"], stress=9), "2026-12-14")
                hopeful = affirm.compose_daily(
                    self.user, checkin("", feelings=["Hopeful"],
                                       focus=["Health"], stress=2), "2026-12-14")
        self.assertNotEqual(stressed["mirror_text"], hopeful["mirror_text"])
        self.assertNotEqual(stressed["grounding_text"], hopeful["grounding_text"])

    def test_08_rendered_js_uses_separate_safe_text_nodes(self):
        script = (Path(__file__).resolve().parents[1] /
                  "dashboard" / "daily_checkin.js").read_text()
        self.assertIn("ANEIRA_AFFIRMATION_V2_RENDER", script)
        self.assertIn("Daily Mirror", script)
        self.assertIn("Grounding Affirmation", script)
        self.assertIn("paragraph.textContent=body", script)
        self.assertIn("renderAffirmation(data.affirmation)", script)
        self.assertIn("renderAffirmation(record.affirmation)", script)


if __name__ == "__main__":
    unittest.main()
