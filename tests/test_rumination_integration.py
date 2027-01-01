"""Local integration regressions. No production credentials, accounts, or provider calls."""
import hashlib
import unittest
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from main import app, ROUTES
import rumination_routes

@asynccontextmanager
async def _fixture_connection(_request):
    yield object()

class RuminationIntegrationTests(unittest.TestCase):
    def test_exact_assets_and_hashes(self):
        client = TestClient(app)
        for line in (rumination_routes.ROOT / "artwork-sha256.txt").read_text().splitlines():
            digest, asset = line.split()
            res = client.get("/rumination-hub/" + asset)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.headers["content-type"], "image/webp")
            self.assertEqual(hashlib.sha256(res.content).hexdigest(), digest)
        for name, mime in (("style.css", "text/css"), ("app.js", "application/javascript"),
                           ("engine.js", "application/javascript"), ("connections.js", "application/javascript"), ("presentation.js", "application/javascript")):
            res = client.get("/rumination-hub/" + name)
            self.assertEqual(res.status_code, 200)
            self.assertIn(mime, res.headers["content-type"])
        self.assertEqual(client.get("/rumination-hub/assets/not-authorized.webp").status_code, 404)
    def test_no_session_never_calls_provider(self):
        with patch.object(rumination_routes, "GeminiDailyProvider") as provider:
            res = TestClient(app).post("/api/rumination/reality-check", json={"thought": "A thought"})
            self.assertEqual(res.status_code, 401)
            self.assertEqual(res.headers["Cache-Control"], "no-store")
            provider.assert_not_called()
    def test_member_entitlement_csrf_and_exact_input_contract(self):
        # Test-only provider/DB fixture; no assertion of genuine Gemini output.
        thought = "  first line\nsecond line, intact.  "
        with patch.object(rumination_routes, "database_connection", _fixture_connection), \
             patch.object(rumination_routes, "require_member", new_callable=AsyncMock) as auth, \
             patch.object(rumination_routes, "GeminiDailyProvider") as provider:
            client = TestClient(app, cookies={"aneira_session":"test-session","aneira_csrf":"test-csrf"})
            generate = provider.return_value.generate = AsyncMock(return_value="Test-only contract response")
            denied = client.post("/api/rumination/reality-check", json={"thought": thought})
            self.assertEqual(denied.status_code, 403)
            provider.assert_not_called()
            accepted = client.post("/api/rumination/reality-check", json={"thought": thought},
                                   headers={"X-ANEIRA-CSRF":"test-csrf"})
            self.assertEqual(accepted.status_code, 200)
            self.assertEqual(accepted.json(), {"response":"Test-only contract response"})
            self.assertEqual(generate.await_args.args[1], {"thought": thought, "history": []})
            prior = [{"role":"member","text":thought},{"role":"assistant","text":"First response, test only."}]
            second = " follow-up\n" + "context " * 600
            response = "Comprehensive response. " * 800
            generate.return_value = response
            follow_up = client.post("/api/rumination/reality-check",
                json={"thought":second,"history":prior},headers={"X-ANEIRA-CSRF":"test-csrf"})
            self.assertEqual(follow_up.status_code,200)
            self.assertEqual(follow_up.json()["response"],response)
            self.assertEqual(generate.await_args.args[1], {"thought":second,"history":prior})
            self.assertTrue(auth.await_args.kwargs["entitlement"])
    def test_all_pages_existing_member_route_and_no_theme_injection(self):
        client = TestClient(app)
        app.state.database_pool = object()
        app.state.database_ready = True
        try:
            with patch("main.database_connection", _fixture_connection), \
                 patch("main.identify_member", new_callable=AsyncMock, return_value=None):
                for path in ("/rumination-hub", "/rumination-hub/index.html", "/rumination-hub/emotion.html",
                             "/rumination-hub/hypnosis.html", "/rumination-hub/shuffle.html"):
                    self.assertEqual(ROUTES[path]["access"], "member")
                    result = client.get(path, follow_redirects=False)
                    self.assertEqual(result.status_code, 303)
                    self.assertEqual(result.headers["location"], "/member-sign-in")
            with patch("main.database_connection", _fixture_connection), \
                 patch("main.identify_member", new_callable=AsyncMock, return_value=(1,)), \
                 patch("main.member_entitlement", new_callable=AsyncMock, return_value={"active": False}):
                self.assertEqual(client.get("/rumination-hub/emotion.html").status_code, 403)
            with patch("main.database_connection", _fixture_connection), \
                 patch("main.identify_member", new_callable=AsyncMock, return_value=(1,)), \
                 patch("main.member_entitlement", new_callable=AsyncMock, return_value={"active": True}):
                for path in ("/rumination-hub", "/rumination-hub/emotion.html",
                             "/rumination-hub/hypnosis.html", "/rumination-hub/shuffle.html"):
                    result = client.get(path)
                    self.assertEqual(result.status_code, 200)
                    self.assertIn('id="stage"', result.text)
                    self.assertNotIn("/assets/js/design-system.js", result.text)
                    self.assertNotIn("data-aneira-master", result.text)
        finally:
            app.state.database_pool = None
            app.state.database_ready = False
