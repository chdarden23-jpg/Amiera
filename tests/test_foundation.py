import unittest
from html.parser import HTMLParser
from pathlib import Path

from main import health


ROOT = Path(__file__).resolve().parents[1]


class FormControls(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = []

    def handle_starttag(self, tag, attrs):
        if tag in {"input", "button"}:
            self.controls.append((tag, dict(attrs)))


class FoundationTests(unittest.TestCase):
    def test_health_identifies_foundation(self):
        self.assertEqual(health(), {"status": "ok", "mode": "foundation"})

    def test_unavailable_sign_in_cannot_collect_or_submit_credentials(self):
        page = FormControls()
        page.feed((ROOT / "pages/member-sign-in.html").read_text())
        self.assertEqual(
            {attrs.get("name") for tag, attrs in page.controls if tag == "input"},
            {"email", "password"},
        )
        self.assertTrue(all("disabled" in attrs for _, attrs in page.controls))
        self.assertTrue(
            all(attrs.get("type") == "button" for tag, attrs in page.controls if tag == "button")
        )


if __name__ == "__main__":
    unittest.main()
