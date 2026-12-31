import asyncio
import json
import unittest

from fastapi import HTTPException

from grief_routes import TrackSelection, grief_asset, grief_profile, grief_state
from main import app


class GriefHubTests(unittest.TestCase):
    def test_state_contains_recovered_curriculum_and_no_persistence(self):
        state = grief_state()
        self.assertEqual(len(state["chapters"]), 24)
        self.assertEqual(len(state["exercises"]), 7)
        self.assertEqual(len(state["assessment_catalog"]), 4)
        self.assertEqual(state["persistence"], "none")
        self.assertEqual(state["completed"], [])

    def test_profile_is_validated_and_not_persisted(self):
        response = grief_profile(TrackSelection(track="B", subtype="health"))
        self.assertEqual((response["track"], response["subtype"]), ("B", "health"))
        self.assertFalse(response["persisted"])
        self.assertEqual(grief_state()["profile"]["track"], "A")
        for profile in (TrackSelection(track="invalid"), TrackSelection(track="B", subtype="invalid")):
            with self.assertRaises(HTTPException):
                grief_profile(profile)

    def test_assets_restrict_paths_and_router_is_connected(self):
        self.assertTrue(grief_asset("approved-home.png").path.is_file())
        with self.assertRaises(HTTPException):
            grief_asset("../main.py")

    def test_state_route_is_connected(self):
        messages = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            messages.append(message)

        scope = {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": "GET", "scheme": "http", "path": "/api/grief/state",
            "raw_path": b"/api/grief/state", "query_string": b"", "headers": [],
            "server": ("localhost", 80), "client": ("localhost", 1234),
        }
        asyncio.run(app(scope, receive, send))
        self.assertEqual(messages[0]["status"], 200)
        self.assertEqual(json.loads(messages[1]["body"])["persistence"], "none")


if __name__ == "__main__":
    unittest.main()
