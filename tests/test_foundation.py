import asyncio
import unittest

from starlette.requests import Request

from main import ROOT, health, page_handler


class FoundationTests(unittest.TestCase):
    def test_health_identifies_foundation(self):
        self.assertEqual(health(), {"status": "ok", "mode": "foundation"})

    def test_native_design_components_are_injected_only_on_inner_pages(self):
        def render(spec):
            scope = {
                "type": "http", "method": "GET", "scheme": "http",
                "server": ("localhost", 80), "client": ("localhost", 1234),
                "path": "/", "raw_path": b"/", "query_string": b"", "headers": [],
            }
            return asyncio.run(page_handler(spec)(Request(scope)))

        inner_page = render({"file": "pages/member-sign-in.html", "access": "public"})
        home_page = render({"file": "pages/home.html", "access": "public"})
        self.assertIn(b"/assets/js/design-system.js", inner_page.body)
        self.assertNotIn(b"/assets/js/design-system.js", home_page.body)

        styles = (ROOT / "assets/css/design-system.css").read_text()
        script = (ROOT / "assets/js/design-system.js").read_text()
        self.assertNotIn("repeating-linear-gradient(45deg", styles)
        for component in ("aneira-atmosphere", "aneira-header", "aneira-card", "aneira-form", "aneira-footer"):
            self.assertIn(component, script)

    def test_public_home_hotspots_and_dedicated_pages_are_preserved(self):
        home = (ROOT / "pages/home.html").read_text()
        domestic_violence = (ROOT / "pages/domestic-violence-hub.html").read_text()
        bubble = (ROOT / "pages/breathing-bubble.html").read_text()
        sleep = (ROOT / "pages/sleep-soundscapes.html").read_text()
        grief = (ROOT / "pages/grief-hub.html").read_text()

        self.assertEqual(home.count('class="hotspot"'), 15)
        self.assertEqual(domestic_violence.count('class="hotspot"'), 7)
        self.assertIn("4CA0918A-C3DF-4C4D-98D6-CD2EC7917C38.png", bubble)
        self.assertIn("approved-home.png", grief)
        for page in (domestic_violence, bubble, sleep, grief):
            self.assertNotIn("/assets/js/design-system.js", page)


if __name__ == "__main__":
    unittest.main()
