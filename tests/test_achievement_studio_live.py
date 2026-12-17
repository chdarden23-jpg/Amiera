"""Release assertions for the authenticated three-workspace Achievement Studio.

Read-only: no database, network or member record writes.
"""
from __future__ import annotations
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "goal_program" / "index.html").read_text(encoding="utf8")
CSS = (ROOT / "goal_program" / "studio.css").read_text(encoding="utf8")
JS = (ROOT / "goal_program" / "studio.js").read_text(encoding="utf8")
ROUTE = (ROOT / "aneira_goal_tracker_live.py").read_text(encoding="utf8")


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids: list[str] = []
        self.scripts: list[str] = []
        self.icons = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "script":
            self.scripts.append(a.get("src", ""))
        if tag in {"svg", "i"} or (
            "icon" in a.get("class", "").lower() and tag not in {"link", "script"}
        ):
            self.icons.append(tag)


def test_unique_required_old_and_new_dom_ids():
    doc = Elements()
    doc.feed(HTML)
    required = (
        "studio", "studio-goals", "studio-strategy", "studio-results",
        "studio-goal-picker", "studio-legacy-portal",
        "studio-legacy-tools", "studio-intelligence-portal",
        "studio-patterns-portal", "studio-description-expand",
        "studio-milestone-list", "studio-complete-milestone",
        "studio-goals-create", "studio-goals-list", "studio-goals-summary",
        "studio-delete-dialog", "studio-delete-confirm", "studio-edit-goal", "studio-delete-goal", "studio-results-outcome",
        "tabs", "status", "goals", "patterns", "report",
        "aai-today", "aai-intelligence", "aai-content", "aai-message",
        "editor", "form", "new", "close", "routines", "save", "form-status"
    )
    for ident in required:
        assert doc.ids.count(ident) == 1, ident
    assert len(doc.ids) == len(set(doc.ids))


def test_no_new_interface_icons_or_sample_data():
    doc = Elements()
    doc.feed(HTML)
    assert not doc.icons
    for forbidden in ("Launch my consulting business", "PREVIEW MEMBER SITUATION",
                      "Someday", "Pause for today", "Show-up rate"):
        assert forbidden not in HTML
    assert "const scenarios" not in JS
    assert "sample records" not in JS.lower()


def test_original_luxury_branding_and_scope():
    assert "/goals/approved-art/banner" in CSS
    assert "/goals/approved-art/footer" in CSS
    assert 'Georgia,"Times New Roman",serif' in CSS
    assert "#f5c8bf" in CSS and "#c68e43" in CSS
    assert "body.aai-match.studio-live" in CSS
    assert "aneira_routines_luxe" not in CSS
    assert "daily_checkin.css" not in CSS


def test_live_apis_and_member_owned_writes():
    for route in ("/api/goal-tracker?local_date=",
                  "/api/goal-tracker/achievement?local_date=",
                  "/api/goal-tracker/"):
        assert route in JS
    assert "/log','POST'" in JS
    assert "credentials:'same-origin'" in JS
    assert "cache:'no-store'" in JS
    assert "no-checkin" not in JS
    assert "request('/api/goal-tracker" in JS


def test_preserved_authoritative_edit_and_advanced_controls():
    doc = Elements()
    doc.feed(HTML)
    for src in ("/goals/tracker.js", "/goals/aai.js", "/goals/studio.js"):
        assert src in doc.scripts
    for css in ("/goals/tracker.css", "/goals/aai.css", "/goals/studio.css"):
        assert css in HTML
    assert "'studio.css','studio.js'" in ROUTE
    assert "install_achievement_intelligence(router" in ROUTE
    assert "Someday" not in HTML
    assert "Pause for today" not in (
        ROOT / "goal_program" / "tracker.js").read_text(encoding="utf8")


def test_live_script_syntax():
    for path in ("goal_program/studio.js", "goal_program/tracker.js", "goal_program/aai.js"):
        result = subprocess.run(["node", "--check", str(ROOT/path)],
                                capture_output=True, text=True, check=False)
        assert result.returncode == 0, path + ": " + result.stderr


def test_real_member_navigation_and_progress():
    for state in ("goals", "strategy", "results"):
        assert 'id="studio-' + state + '"' in HTML
    assert "data-studio-room=\"strategy\"" in HTML
    assert "data-studio-tool=\"routines\"" in HTML
    assert "data-studio-tool=\"checkin\"" in HTML
    assert "statusOf(g,step,eligible,finished)" in JS
    assert "outcomeDescription(g)" in JS
    assert "milestones(g).filter" in JS
    assert "new MutationObserver" in JS
    assert "studio-description-clamped" in CSS
    assert "window.scrollTo" in JS

def test_goal_first_information_hierarchy_and_mobile_layout():
    assert 'data-room="goals" aria-current="page"' in HTML
    assert 'data-room="today"' not in HTML
    assert 'id="studio-goals-create"' in HTML
    assert 'id="studio-goals-list"' in HTML
    assert 'data-studio-filter="all" aria-pressed="true"' in HTML
    assert 'Create New Goal' in HTML
    assert 'Edit Goal &amp; Milestones' in HTML
    assert 'Delete Goal Permanently' in HTML
    assert 'Define your goals. Organize the milestones.' in HTML
    assert HTML.count('class="studio-footer-art"') == 1
    assert 'aai-approved-footer' not in HTML
    assert 'grid-template-columns:repeat(3,minmax(0,1fr))' in CSS
    assert 'overflow-x:hidden' in CSS
    assert 'min-width:0' in CSS
    assert 'font-family:Georgia' in CSS
    assert 'function displayGoals()' in JS
    assert "room:'goals',filter:'all'" in JS
    assert "room:'today'" not in JS


def test_permanent_goal_deletion_is_explicit_and_member_scoped():
    assert "@router.delete('/api/goal-tracker/{gid}')" in ROUTE
    assert "uid=member(req)" in ROUTE
    assert "protect(req)" in ROUTE
    assert "saved=record(uid,gid)" in ROUTE
    assert "storage.erase(uid,GOAL,gid)" in ROUTE
    assert "dashboard_goal_aai_measurement" in ROUTE
    assert "dashboard_goal_aai_version" in ROUTE
    assert "storage.erase(uid,kind,key)" in ROUTE
    assert "storage.erase(uid,ROUTINE" not in ROUTE
    assert "storage.erase(uid,CHECKIN" not in ROUTE
    assert "askDelete(g.id)" in JS
    assert "confirmDelete()" in JS
    assert "'DELETE'" in JS
    assert "studio-delete-dialog" in JS
    assert "aneira:goal-edit" in JS
    tracker=(ROOT/"goal_program"/"tracker.js").read_text(encoding="utf8")
    assert "window.addEventListener('aneira:goal-edit'" in tracker
