"""ANEIRA two-output Daily Check-In contract tests on ephemeral PostgreSQL.

All identities and entries are synthetic. Preserves the existing encrypted
storage and same-date retrieval behavior. This suite covers the V4 concise replacement,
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

    def test_01_revised_engine_returns_two_distinct_outputs(self):
        result = affirm.compose_daily(self.user, checkin("I'm overwhelmed at work."), "2026-12-14")
        self.assertEqual(result["affirmation_version"], 4)
        self.assertEqual(result["daily_mirror"], result["mirror_text"])
        self.assertEqual(result["grounding_affirmation"], result["grounding_text"])
        self.assertEqual(result["affirmation"], result["grounding_text"])
        self.assertNotEqual(result["mirror_text"], result["grounding_text"])
        self.assertLessEqual(len(result["mirror_text"]), 190)
        self.assertLessEqual(len(result["grounding_text"]), 105)
        self.assertEqual(len(result["mirror_text"].split(". ")), 2)
        self.assertNotIn("/10", result["mirror_text"])
        self.assertNotIn("Grounding Affirmation", result["affirmation"])
        self.assertIn("\n\nGrounding Affirmation\n", result["full_text"])
        self.assertTrue(result["mirror_id"])
        self.assertTrue(result["grounding_id"])
        self.assertEqual(result["checkin_date"], "2026-12-14")

    def test_02_mood_need_inference(self):
        result = affirm.compose_daily(self.user, checkin("", feelings=["Hopeful"], stress=2), "2026-12-14")
        self.assertEqual(result["primary_need"], "Focus")
        self.assertIn("hopeful", result["mirror_text"])
        self.assertIn("finishing my report", result["grounding_text"])

    def test_03_blank_freehand_still_generates_both_parts(self):
        result = affirm.compose_daily(self.user, checkin(" \n "), "2026-12-14")
        self.assertTrue(result["mirror_text"])
        self.assertTrue(result["grounding_text"])
        self.assertLessEqual(len(result["mirror_text"]), 190)
        self.assertLessEqual(len(result["grounding_text"]), 105)

    def test_04_long_input_cannot_break_hard_caps(self):
        from aneira_checkin_freehand import compose_daily
        result = compose_daily({
            "user_id": "synthetic", "moods": ["Motivated", "Happy"],
            "specific_focus": "a very long focus " * 15,
            "looking_forward_to": "finishing my report and " * 50,
            "energy_level": 9, "clarity_level": 10, "stress_level": 6,
        })
        self.assertLessEqual(len(result["daily_mirror"]), 190)
        self.assertLessEqual(len(result["grounding_affirmation"]), 105)
        self.assertEqual(len(result["daily_mirror"].split(". ")), 2)
        self.assertNotIn("/10", result["daily_mirror"])
        self.assertEqual(result["grounding_affirmation"].count("."), 1)
        self.assertTrue(result["grounding_affirmation"].endswith("."))

    def test_05_legacy_homepage_extraction(self):
        from aneira_checkin_freehand import AneiraCognitiveIntelligenceEngine
        text = "You are facing a demanding day. You can choose a priority.\n\nGROUNDING AFFIRMATION\nI choose one clear step."
        self.assertEqual(AneiraCognitiveIntelligenceEngine.extract_homepage_affirmation(text), "I choose one clear step.")

    def test_06_postgres_atomic_save_and_reopen(self):
        day = "2026-12-14"
        freehand = "I feel nervous about work and need to focus."
        check = checkin(freehand)
        generated = affirm.compose_daily(self.user, check, day)
        stamp = time.time()
        record_id = uuid.uuid4().hex
        record = {**check.model_dump(), "universal_version": 1,
                  "local_date": day, "timestamp": stamp,
                  "affirmation": generated["full_text"]}
        saved = _save_checkin_and_affirmation(
            self.user, record_id, record, generated, day, stamp)
        self.assertEqual(saved["full_text"], generated["full_text"])
        persisted = storage.load(self.user, "dashboard_checkin", record_id)
        self.assertEqual(persisted["other_feeling"], freehand)
        self.assertEqual(persisted["affirmation"], generated["grounding_affirmation"])
        self.assertEqual(persisted["daily_mirror"], generated["daily_mirror"])
        self.assertEqual(storage.load(self.user, original.KIND, day)
                         ["full_text"], generated["full_text"])
        reopened = affirm.load_daily(self.user, day)
        self.assertEqual(reopened["mirror_text"], generated["mirror_text"])
        self.assertEqual(reopened["grounding_text"], generated["grounding_text"])
        self.assertEqual(reopened["full_text"], generated["full_text"])

    def test_07_different_checkins_generate_distinct_outputs(self):
        stressed = affirm.compose_daily(
            self.user, checkin("", feelings=["Stressed"],
                               focus=["Work"], stress=9), "2026-12-14")
        hopeful = affirm.compose_daily(
            self.user, checkin("", feelings=["Hopeful"],
                               focus=["Health"], stress=2), "2026-12-14")
        self.assertNotEqual(stressed["mirror_text"], hopeful["mirror_text"])
        self.assertNotEqual(stressed["grounding_text"], hopeful["grounding_text"])

    def test_08_rendered_js_uses_separate_safe_text_nodes(self):
        dashboard = Path(affirm.__file__).resolve().parent
        script = (dashboard / "daily_checkin.js").read_text()
        self.assertIn("ANEIRA_AFFIRMATION_V2_RENDER", script)
        self.assertIn("Daily Mirror", script)
        self.assertIn("Grounding Affirmation", script)
        self.assertIn("paragraph.textContent=body", script)
        self.assertIn("renderAffirmation(data.daily_mirror", script)
        self.assertIn("renderAffirmation(record.daily_mirror", script)
        self.assertIn("ANEIRA_HOME_AFFIRMATION_TEXT_ONLY_V4", (dashboard / "member_home.js").read_text())


if __name__ == "__main__":
    unittest.main()
