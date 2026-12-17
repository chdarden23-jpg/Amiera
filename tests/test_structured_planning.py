import json
from datetime import date
from unittest import TestCase
from aneira_aai.structured_planning import (
    InvalidPlan, PlanningUnavailable, generate, validate_response
)

TODAY = date(2026, 12, 17)


def plan():
    return {"status": "proposal", "goal_title": "Save for a car",
            "success_criteria": "Verified account balance", "target_date": "2027-12-31",
            "milestones": [{"id": "m1", "title": "Save deposit", "due_date": None,
                            "depends_on": [], "actions": [{"id": "a1", "title": "Record actual savings",
                                                          "depends_on": []}]}],
            "measurements": [{"name": "Savings", "kind": "increase", "baseline": 0,
                              "target": 3000, "unit": "USD"}],
            "existing_routine_ids": ["r1"], "new_routines": [],
            "constraints": [], "resources": [], "barriers": [], "contingencies": [],
            "strategy": "Set a sustainable savings schedule."}


class TestStructuredPlanning(TestCase):
    def validate(self, data):
        return validate_response(json.dumps(data), {"r1"}, TODAY)

    def test_proposal_never_saved(self):
        p = plan()
        p["saved"] = True
        p["approval_required"] = False
        p["milestones"][0]["actions"][0]["done"] = True
        result = self.validate(p)
        self.assertFalse(result["saved"])
        self.assertTrue(result["approval_required"])
        self.assertNotIn("done", result["milestones"][0]["actions"][0])

    def test_questions(self):
        result = self.validate({"status": "questions", "questions": [{"id": "q1", "text": "What is your budget?"}]})
        self.assertEqual(result["status"], "questions")
        self.assertFalse(result["saved"])

    def test_unowned_routine(self):
        p = plan()
        p["existing_routine_ids"] = ["foreign"]
        with self.assertRaises(InvalidPlan):
            self.validate(p)

    def test_dependency_cycle(self):
        p = plan()
        p["milestones"][0]["depends_on"] = ["m2"]
        p["milestones"].append({"id": "m2", "title": "Other", "due_date": None,
                                 "depends_on": ["m1"], "actions": [{"id": "a2", "title": "Other", "depends_on": []}]})
        with self.assertRaises(InvalidPlan):
            self.validate(p)

    def test_invalid_measurement(self):
        p = plan()
        p["measurements"][0]["target"] = -1
        with self.assertRaises(InvalidPlan):
            self.validate(p)

    def test_past_due_date(self):
        p = plan()
        p["milestones"][0]["due_date"] = "2020-01-01"
        with self.assertRaises(InvalidPlan):
            self.validate(p)

    def test_provider_failure(self):
        def unavailable(*args):
            raise TimeoutError()
        with self.assertRaises(PlanningUnavailable):
            generate(unavailable, goal="Save for a car", answers={}, routines=[], checkin=None,
                     checkin_authorized=False, today=TODAY)

    def test_checkin_privacy(self):
        def provider(system, data):
            self.assertEqual(json.loads(data)["checkin"], {})
            self.assertNotIn("private journal", data)
            return json.dumps({"status": "questions", "questions": [{"id": "q", "text": "How much?"}]})
        generate(provider, goal="Save for a car", answers={}, routines=[],
                 checkin={"energy": 6, "journal": "private journal"},
                 checkin_authorized=False, today=TODAY)

    def test_authorized_numeric_only(self):
        def provider(system, data):
            self.assertEqual(json.loads(data)["checkin"], {"energy": 6})
            return json.dumps({"status": "questions", "questions": [{"id": "q", "text": "How much?"}]})
        generate(provider, goal="Save for a car", answers={}, routines=[],
                 checkin={"energy": 6, "stress": 99, "journal": "private"},
                 checkin_authorized=True, today=TODAY)

    def test_invalid_json(self):
        with self.assertRaises(InvalidPlan):
            validate_response("not json", set(), TODAY)
