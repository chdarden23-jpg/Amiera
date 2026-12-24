"""Contract for the member-only return links and untouched existing controls."""
import unittest

from aneira_return_navigation import decorate_return_navigation, nav_destination


ORIGINAL = b"""<!doctype html><html><head><title>Example</title>
<script>const demo = '<header><a href="/dashboard/">Home</a></header>';</script>
</head><body><main><header><a class="brand" href="/dashboard/">ANEIRA</a>
<a class="old" href="/dashboard/">Home</a><button id="quick-exit">Quick exit</button></header>
<section><button id="eduNarration">Play narration</button></section>
<template><header>Other</header></template></main></body></html>"""


class ReturnNavigationTests(unittest.TestCase):
    def test_known_gaps_keep_dom_and_safety_controls(self):
        out = decorate_return_navigation(ORIGINAL, "/education/module01", "chapter=2", signed_in=True)
        self.assertEqual(out.count(b'data-aneira-return-nav="dv"'), 1)
        for href in (b'/dashboard/', b'/my-account', b'/dv-hub/'):
            self.assertIn(b'href="' + href + b'"', out)
        self.assertIn(b'<a data-aneira-return-redundant="" class="old"', out)
        self.assertIn(b'<a class="brand" href="/dashboard/">ANEIRA</a>', out)
        self.assertIn(b'<button id="quick-exit">Quick exit</button></header><nav', out)
        self.assertIn(b'<button id="eduNarration">Play narration</button>', out)
        self.assertIn(b"""<script>const demo = '<header><a href="/dashboard/">Home</a></header>';</script>""", out)
        self.assertEqual(decorate_return_navigation(out, "/education/module01", "", signed_in=True), out)

    def test_preserves_working_art_nav_public_pages_and_assets(self):
        for path in ("/", "/login", "/dashboard/", "/grief-hub", "/dv-hub/", "/affirmations",
                     "/education/module01/full-pdf", "/education/assets/reader.css",
                     "/assessments-other", "/rcdi/phone-assessment.js", "/api/private-dashboard/me"):
            self.assertEqual(decorate_return_navigation(ORIGINAL, path, "", signed_in=True), ORIGINAL, path)
        self.assertEqual(decorate_return_navigation(ORIGINAL, "/education/module01", "", signed_in=False), ORIGINAL)

    def test_real_destinations_for_both_journal_entry_points(self):
        out = decorate_return_navigation(ORIGINAL, "/interactive-journaling", "via=dv-hub", signed_in=True)
        self.assertIn(b'<body><nav', out)
        self.assertIn(b'href="/dv-hub/">DV Hub', out)
        regular = decorate_return_navigation(ORIGINAL, "/interactive-journaling", "", signed_in=True)
        self.assertIn(b'href="/interactive-journaling">Sessions Hub', regular)
        self.assertNotIn(b'href="/dv-hub/">', regular)
        self.assertIsNone(nav_destination("/interactive-journaling/design/paper.webp", "via=dv-hub"))

    def test_headerless_document_and_non_documents(self):
        doc = b'<html><head></head><body><main id="app"></main></body></html>'
        self.assertIn(b'<body><nav', decorate_return_navigation(doc, "/integrated-assessment/", "", signed_in=True))
        self.assertEqual(decorate_return_navigation(b'not html', "/ipsd/", "", signed_in=True), b'not html')
        self.assertEqual(nav_destination("/education/module03/tool/", ""), ("/dv-hub/", "DV Hub", "dv"))
