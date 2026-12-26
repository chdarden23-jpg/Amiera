"""Regression: retired duplicate member navigation must not be reintroduced."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ReturnNavigationTests(unittest.TestCase):
    def test_no_achievement_overlay(self):
        source = (ROOT / "achievement_center_ui/index.html").read_text()
        self.assertNotIn('class="ac-home-nav"', source)
        self.assertIn('class="ac-home"', source)
        self.assertIn('id="page-content"', source)
        self.assertNotIn('home-v2.css', source)
        self.assertNotIn('viewport-fit.css', source)
        self.assertIn('id="ac-screen-nav"', source)

    def test_no_injected_return_navigation(self):
        source = (ROOT / "aneira_luxury_presentation.py").read_text()
        self.assertNotIn("decorate_return_navigation", source)
        self.assertFalse((ROOT / "aneira_return_navigation.py").exists())
        self.assertFalse((ROOT / "luxury_ui/return-nav.css").exists())
