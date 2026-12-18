"""Owner-supplied My Current Goals override. CSS is immutable."""
from typing import Any, Dict, List
from html import escape
from urllib.parse import quote, urlencode
from datetime import date
from math import isfinite
from fastapi.responses import HTMLResponse

MY_GOALS_LOCKED_CSS = """
:root {
  --aneira-plum-deep: #2D091B;
  --aneira-plum-mid: #5E0F2D;
  --aneira-plum-bright: #8A1940;
  --aneira-gold-dark: #9B6E23;
  --aneira-gold-mid: #D4AF6A;
  --aneira-gold-light: #FFF0C2;
  --aneira-cream-top: #FFF9EE;
  --aneira-cream-mid: #FDEBD2;
  --aneira-cream-bot: #F7D7B5;
  --aneira-text-plum: #4A0E23;
}

* {
  box-sizing: border-box;
  -webkit-tap-highlight-color: transparent;
}

html, body {
  margin: 0;
  padding: 0;
  width: 100%;
  min-height: 100dvh;
  overflow-x: hidden;
  font-family: "Georgia", "Times New Roman", serif;
  color: var(--aneira-text-plum);
  /* LAYERED FULL ROSE-BLUSH TO CREAM BACKGROUND GRADIENTS — DO NOT FLATTEN */
  background:
    radial-gradient(ellipse at 50% 18%, rgba(255, 255, 255, 0.72) 0%, rgba(255, 236, 232, 0.35) 38%, rgba(242, 198, 200, 0) 70%),
    radial-gradient(ellipse at 0% 34%, rgba(255, 255, 255, 0.45) 0%, rgba(255, 255, 255, 0) 45%),
    radial-gradient(ellipse at 100% 34%, rgba(255, 255, 255, 0.45) 0%, rgba(255, 255, 255, 0) 45%),
    linear-gradient(180deg, #F5C8CC 0%, #FCE6E2 24%, #F8D3D4 58%, #F1BFC3 100%);
  background-attachment: fixed;
}

.aneira-goals-shell {
  display: flex;
  flex-direction: column;
  min-height: 100dvh;
  width: 100%;
  max-width: 480px;
  margin: 0 auto;
  padding-bottom: calc(20px + env(safe-area-inset-bottom));
}

/* RESTORED TOP ACHIEVEMENT CENTER HEADER — PREVENTS IOS STATUS BAR COLLISION */
.aneira-top-header {
  width: 100%;
  padding: calc(10px + env(safe-area-inset-top)) 14px 12px 14px;
  background: linear-gradient(180deg, #3D071B 0%, #580D27 55%, #320515 100%);
  border-bottom: 2.5px solid var(--aneira-gold-mid);
  box-shadow:
    0 2px 12px rgba(212, 175, 106, 0.55),
    inset 0 -1px 4px rgba(255, 240, 194, 0.75);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.aneira-brand-block {
  display: flex;
  flex-direction: column;
  line-height: 1.05;
}

.aneira-brand-title {
  font-size: clamp(15px, 4.2vw, 19px);
  letter-spacing: 0.14em;
  font-weight: 600;
  background: linear-gradient(180deg, #FFF3CC 0%, #D9B061 55%, #A67B2E 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.aneira-brand-sub {
  font-size: clamp(7.5px, 2vw, 9px);
  letter-spacing: 0.22em;
  color: #F4D99B;
  text-transform: uppercase;
  margin-top: 2px;
}

.aneira-header-nav {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: clamp(11px, 3vw, 13px);
  white-space: nowrap;
}

.aneira-header-nav a {
  color: #FFF7E6;
  text-decoration: none;
  font-weight: 500;
}

.aneira-nav-sep {
  color: var(--aneira-gold-mid);
  opacity: 0.85;
}

/* MAIN CONTENT CONTAINER */
.aneira-goals-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 14px 14px 10px 14px;
  gap: 12px;
}

.goals-page-title {
  margin: 2px 0 0 0;
  text-align: center;
  font-style: italic;
  font-weight: 600;
  font-size: clamp(26px, 7.5vw, 34px);
  color: #630D29;
  text-shadow: 0 1px 0 rgba(255, 255, 255, 0.7);
}

/* CLEAN GOLD DIAMOND DIVIDER — NO FLAT PEACH RECTANGLE */
.gold-diamond-divider {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin: -4px auto 2px auto;
  width: 68%;
}

.gold-diamond-divider::before,
.gold-diamond-divider::after {
  content: "";
  flex: 1;
  height: 1.5px;
  background: linear-gradient(90deg, rgba(212, 175, 106, 0) 0%, #D4AF6A 50%, #9B6E23 100%);
}

.gold-diamond-divider::after {
  background: linear-gradient(90deg, #9B6E23 0%, #D4AF6A 50%, rgba(212, 175, 106, 0) 100%);
}

.gold-diamond-core {
  width: 8px;
  height: 8px;
  transform: rotate(45deg);
  background: linear-gradient(135deg, #FFF3CC 0%, #D4AF6A 50%, #9B6E23 100%);
  box-shadow: 0 0 6px rgba(212, 175, 106, 0.85);
}

/* PRIMARY CTA: CREATE NEW GOAL — FULL LAYERED PLUM & GOLD SPECULAR */
.btn-create-goal {
  width: 64%;
  max-width: 260px;
  margin: 0 auto;
  padding: 10px 18px;
  border-radius: 999px;
  border: 2px solid var(--aneira-gold-mid);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.24) 0%, rgba(255, 255, 255, 0) 48%),
    linear-gradient(180deg, #7C1536 0%, #520922 55%, #380416 100%);
  color: #FFF8EC;
  font-family: inherit;
  font-size: clamp(14px, 4vw, 17px);
  font-weight: 600;
  cursor: pointer;
  box-shadow:
    0 4px 12px rgba(74, 14, 35, 0.32),
    0 0 0 1px rgba(255, 240, 194, 0.55) inset,
    0 2px 6px rgba(212, 175, 106, 0.4);
}

/* TAB BAR */
.goals-tab-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px;
  border-radius: 999px;
  border: 1.5px solid var(--aneira-gold-mid);
  background: linear-gradient(180deg, #FFF8EB 0%, #FBE6C9 52%, #F4D2AC 100%);
  box-shadow:
    0 3px 10px rgba(155, 110, 35, 0.18),
    inset 0 1px 3px rgba(255, 255, 255, 0.85);
}

.goals-tab-btn {
  flex: 1;
  border: none;
  background: transparent;
  color: #5C0F28;
  font-family: inherit;
  font-size: clamp(12px, 3.4vw, 14px);
  font-weight: 600;
  padding: 7px 6px;
  border-radius: 999px;
  white-space: nowrap;
  cursor: pointer;
}

.goals-tab-btn.active {
  color: #FFF8EC;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.22) 0%, rgba(255, 255, 255, 0) 50%),
    linear-gradient(180deg, #7A1435 0%, #4E0820 100%);
  box-shadow: 0 2px 6px rgba(74, 14, 35, 0.35);
}

.tab-divider {
  width: 1px;
  height: 18px;
  background: linear-gradient(180deg, rgba(212, 175, 106, 0.2), #C59B48, rgba(212, 175, 106, 0.2));
}

/* PRIMARY GOAL CARD — DOUBLE METALLIC GOLD BORDER & LAYERED CREAM GRADIENT */
.goal-card {
  position: relative;
  border-radius: 22px;
  padding: 16px 14px 14px 14px;
  border: 2px solid var(--aneira-gold-mid);
  background:
    radial-gradient(circle at 50% 0%, rgba(255, 255, 255, 0.85) 0%, rgba(255, 249, 238, 0) 55%),
    linear-gradient(180deg, var(--aneira-cream-top) 0%, var(--aneira-cream-mid) 52%, var(--aneira-cream-bot) 100%);
  box-shadow:
    0 8px 22px rgba(122, 20, 53, 0.16),
    0 0 0 2px rgba(255, 245, 222, 0.9) inset,
    0 0 0 3.5px rgba(212, 175, 106, 0.55) inset;
}

.goal-card-title {
  margin: 0 0 4px 0;
  font-style: italic;
  font-weight: 700;
  font-size: clamp(18px, 5.2vw, 22px);
  line-height: 1.2;
  color: #5C0B26;
}

.goal-card-meta {
  font-size: clamp(12px, 3.4vw, 14px);
  color: #5C1F30;
  margin-bottom: 10px;
}

/* GLOSSY PROGRESS BAR WITH OVERLAPPING GOLD PERCENTAGE PILL */
.goal-progress-wrap {
  position: relative;
  display: flex;
  align-items: center;
  margin-bottom: 10px;
}

.goal-progress-track {
  flex: 1;
  height: 18px;
  border-radius: 999px;
  border: 1.5px solid var(--aneira-gold-mid);
  background: linear-gradient(180deg, #F5DEC0 0%, #FFF6E8 100%);
  box-shadow: inset 0 2px 4px rgba(155, 110, 35, 0.25);
  overflow: hidden;
  padding-right: 48px;
}

.goal-progress-fill {
  height: 100%;
  border-radius: 999px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.35) 0%, rgba(255, 255, 255, 0) 50%),
    linear-gradient(90deg, #4B071F 0%, #8A163D 55%, #B52452 100%);
  box-shadow: 0 0 10px rgba(212, 175, 106, 0.65);
}

.goal-progress-badge {
  position: absolute;
  right: 0;
  padding: 4px 12px;
  border-radius: 999px;
  border: 1.8px solid var(--aneira-gold-mid);
  background: linear-gradient(180deg, #FFFDF7 0%, #FBE4C2 100%);
  color: #5C0B26;
  font-style: italic;
  font-weight: 700;
  font-size: clamp(13px, 3.6vw, 15px);
  box-shadow: 0 2px 8px rgba(155, 110, 35, 0.3), inset 0 1px 2px #FFFFFF;
}

.goal-stats-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 10px;
  margin-bottom: 10px;
  border-bottom: 1px solid rgba(212, 175, 106, 0.45);
  font-size: clamp(11.5px, 3.2vw, 13.5px);
}

.goal-stats-divider {
  width: 1.5px;
  height: 18px;
  background: linear-gradient(180deg, #FFF0C2, #C59B48, #9B6E23);
  flex-shrink: 0;
}

.goal-next-action {
  font-size: clamp(12px, 3.4vw, 14px);
  line-height: 1.35;
  margin-bottom: 12px;
}

/* 2x3 ACTION GRID — SINGLE LINE, LAYERED GOLD PILLS */
.goal-actions-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 12px;
}

.goal-action-pill {
  width: 100%;
  padding: 8px 6px;
  border-radius: 999px;
  border: 1.5px solid var(--aneira-gold-mid);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.85) 0%, rgba(255, 255, 255, 0) 48%),
    linear-gradient(180deg, #FFF6E6 0%, #FBDDB8 55%, #F5C99A 100%);
  color: #5C0B26;
  font-family: inherit;
  font-size: clamp(10.5px, 2.85vw, 12.5px);
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: pointer;
  box-shadow:
    0 2px 6px rgba(155, 110, 35, 0.2),
    inset 0 1px 2px rgba(255, 255, 255, 0.9);
}

/* FOOTER ROW — LOCKED HORIZONTAL BASELINE WITH GOLD VERTICAL DIVIDERS */
.goal-footer-links {
  display: flex;
  align-items: center;
  justify-content: space-evenly;
  padding-top: 2px;
}

.goal-footer-links button,
.goal-footer-links a {
  background: none;
  border: none;
  padding: 2px 4px;
  margin: 0;
  font-family: inherit;
  font-size: clamp(12px, 3.4vw, 14px);
  font-weight: 600;
  color: #5C0B26;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
  white-space: nowrap;
}

.footer-gold-sep {
  width: 1.5px;
  height: 16px;
  background: linear-gradient(180deg, #FFF0C2, #C59B48, #9B6E23);
}

/* COLLAPSED SECONDARY GOAL CARD */
.goal-card-compact {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border-radius: 18px;
  padding: 12px 14px;
  border: 2px solid var(--aneira-gold-mid);
  background: linear-gradient(180deg, var(--aneira-cream-top) 0%, var(--aneira-cream-mid) 55%, var(--aneira-cream-bot) 100%);
  box-shadow:
    0 6px 16px rgba(122, 20, 53, 0.14),
    inset 0 0 0 2px rgba(255, 245, 222, 0.85);
}

.goal-compact-title {
  font-weight: 700;
  font-size: clamp(14px, 4vw, 16px);
  color: #5C0B26;
}

.goal-compact-sub {
  font-size: clamp(11.5px, 3.1vw, 13px);
  color: #5C1F30;
  margin-top: 2px;
}

.goal-compact-link {
  font-weight: 600;
  font-size: clamp(12px, 3.4vw, 14px);
  color: #5C0B26;
  text-decoration: underline;
  white-space: nowrap;
}
"""

def verify_ui_integrity(css_payload: str = MY_GOALS_LOCKED_CSS) -> bool:
    """Hard programmatic gate: blocks deployment if gradients or mobile rules are flattened."""
    required_tokens = [
        "radial-gradient",
        "linear-gradient",
        "env(safe-area-inset-top)",
        "100dvh",
        "white-space: nowrap",
        "aneira-top-header",
        "footer-gold-sep",
    ]
    missing = [token for token in required_tokens if token not in css_payload]
    if missing:
        raise RuntimeError(f"UI OVERRIDE VIOLATION — Flattened or missing required tokens: {missing}")
    if css_payload != MY_GOALS_LOCKED_CSS:
        raise RuntimeError("UI OVERRIDE VIOLATION — Locked CSS changed")
    return True

def _text(value):
    return escape(str(value if value is not None else ""), quote=True)

def _fmt_value(value, unit):
    if value is None:
        return ""
    if str(unit).lower() in ("usd", "$", "dollar", "dollars"):
        try:
            return f"${float(value):,.2f}".rstrip("0").rstrip(".")
        except (TypeError, ValueError):
            return str(value)
    return (str(value) + (" " + str(unit) if unit else ""))

def _card(report):
    g = report.get("goal") or {}
    status = str(report.get("status") or "active")
    raw_date = g.get("target_date")
    try:
        target = date.fromisoformat(str(raw_date)).strftime("%B %Y") if raw_date else ""
    except ValueError:
        target = str(raw_date or "")
    meta = status.capitalize() + (" · Target: " + target if target else "")
    metrics = [m for m in report.get("metrics", []) if (m.get("progress") or {}).get("display_percent") is not None]
    primary_id = (g.get("aai") or {}).get("primary_metric_id")
    metric = next((m for m in metrics if m.get("id") == primary_id), metrics[0] if metrics else None)
    raw_pct = (metric["progress"]["display_percent"] if metric else report.get("execution_percent"))
    try:
        pct = max(0, min(100, round(float(raw_pct)))) if raw_pct is not None and isfinite(float(raw_pct)) else None
    except (TypeError, ValueError):
        pct = None
    left = "Milestone execution" if pct is not None else "Progress not measured"
    if metric and metric.get("current") is not None and metric.get("target") is not None:
        left = _fmt_value(metric["current"], metric.get("unit")) + " of " + _fmt_value(metric["target"], metric.get("unit"))
    done, total = report.get("milestones_completed", 0), report.get("milestones_total", 0)
    actions = report.get("eligible_actions") or []
    next_action = (actions[0].get("title") if actions else None) or (report.get("next_milestone") or {}).get("title")
    if not next_action:
        next_action = ("Goal completed." if status == "completed" else
                       "Review your achievement and confirm completion." if total and done == total else
                       "No next action recorded.")
    return dict(id=report["goal_id"], title=report.get("title") or g.get("title"), meta_line=meta,
                status_line=meta, status=status, progress_pct=pct, left_stat=left,
                right_stat=f"{done} of {total} milestones complete", next_action=next_action)

def select_goals(reports, active_tab="active", selected_id=None):
    if active_tab not in ("active", "follow_up", "completed"):
        active_tab = "active"
    def matches(r):
        if active_tab != "follow_up":
            return r.get("status") == active_tab
        return r.get("status") == "active" and (
            any(x.get("kind") == "follow_up" for x in r.get("recommendations", [])) or
            any(x.get("overdue") and not x.get("done") for x in r.get("milestones", [])))
    rows = [_card(r) for r in reports if matches(r)]
    primary = next((r for r in rows if r["id"] == selected_id), rows[0] if rows else None)
    return primary, [r for r in rows if primary and r["id"] != primary["id"]], active_tab

def render_my_goals_override(
    primary_goal: Dict[str, Any],
    secondary_goals: List[Dict[str, Any]],
    active_tab: str = "active",
) -> HTMLResponse:
    """Renders the locked My Current Goals page while preserving all backend data bindings."""
    verify_ui_integrity(MY_GOALS_LOCKED_CSS)
    if active_tab not in ("active", "follow_up", "completed"):
        active_tab = "active"
    secondary_html = "".join(
        f"""
        <div class="goal-card-compact" data-goal-id="{_text(g.get('id', ''))}">
          <div>
            <div class="goal-compact-title">{_text(g.get('title', ''))}</div>
            <div class="goal-compact-sub">{_text(g.get('status_line', ''))}</div>
          </div>
          <a href="/achievement-center/goals?{_text(urlencode(dict(status='active', tab=active_tab, goal=g.get('id', ''))))}" class="goal-compact-link">View Goal</a>
        </div>
        """
        for g in secondary_goals
    )
    card_html = '<section class="goal-card" role="status">No goals in this view.</section>'
    if primary_goal:
        raw = primary_goal.get("progress_pct")
        pct = max(0, min(100, int(raw))) if raw is not None else 0
        pct_label = f"{pct}%" if raw is not None else "—"
        disabled = " disabled" if primary_goal.get("status") == "completed" else ""
        card_html = f"""
      <section class="goal-card" data-goal-id="{_text(primary_goal.get('id', ''))}">
        <h2 class="goal-card-title">{_text(primary_goal.get('title', ''))}</h2>
        <div class="goal-card-meta">{_text(primary_goal.get('meta_line', ''))}</div>

        <div class="goal-progress-wrap">
          <div class="goal-progress-track" role="progressbar" aria-label="Goal progress" aria-valuemin="0" aria-valuemax="100" {'aria-valuenow='+str(pct) if raw is not None else ''}>
            <div class="goal-progress-fill" style="width: {pct}%;"></div>
          </div>
          <span class="goal-progress-badge">{pct_label}</span>
        </div>

        <div class="goal-stats-row">
          <span>{_text(primary_goal.get('left_stat', ''))}</span>
          <span class="goal-stats-divider"></span>
          <span>{_text(primary_goal.get('right_stat', ''))}</span>
        </div>

        <div class="goal-next-action">
          <strong><em>Next action:</em></strong> {_text(primary_goal.get('next_action', ''))}
        </div>

        <div class="goal-actions-grid">
          <button type="button" class="goal-action-pill" title="View / Update Milestones" onclick="openMilestones(goalId(this))">View / Update Milestones</button>
          <button type="button" class="goal-action-pill" title="View / Reassess Strategy" onclick="openStrategy(goalId(this))">View / Reassess Strategy</button>
          <button type="button" class="goal-action-pill" title="View Overview" onclick="openOverview(goalId(this))">View Overview</button>
          <button type="button" class="goal-action-pill" title="View / Manage Routines" onclick="openRoutines(goalId(this))">View / Manage Routines</button>
          <button type="button" class="goal-action-pill" title="Add / View Notes" onclick="openNotes(goalId(this))">Add / View Notes</button>
          <button type="button" class="goal-action-pill" title="Daily Check-Off Steps" onclick="openCheckOffSteps(goalId(this))">Daily Check-Off Steps</button>
        </div>

        <div class="goal-footer-links">
          <button type="button"{disabled} onclick="editGoal(goalId(this))">Edit Goal</button>
          <span class="footer-gold-sep"></span>
          <button type="button"{disabled} onclick="completeGoal(goalId(this))">Complete Goal</button>
          <span class="footer-gold-sep"></span>
          <button type="button" onclick="deleteGoal(goalId(this))">Delete Goal</button>
        </div>
      </section>"""
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>ANEIRA — My Current Goals</title>
  <style>{MY_GOALS_LOCKED_CSS}</style>
  <script src="/achievement-center/assets/goals-override.js" defer></script>
</head>
<body>
  <div class="aneira-goals-shell">
    <header class="aneira-top-header">
      <div class="aneira-brand-block">
        <span class="aneira-brand-title">ANEIRA&reg;</span>
        <span class="aneira-brand-sub">ACHIEVEMENT CENTER</span>
      </div>
      <nav class="aneira-header-nav">
        <a href="/achievement-center">Achievement Center</a>
        <span class="aneira-nav-sep">|</span>
        <a href="/dashboard/">Home</a>
      </nav>
    </header>

    <main class="aneira-goals-main">
      <h1 class="goals-page-title">My Current Goals</h1>
      <div class="gold-diamond-divider"><span class="gold-diamond-core"></span></div>

      <button type="button" id="btn-create-new-goal" class="btn-create-goal" onclick="openCreateGoalModal()">
        Create New Goal
      </button>

      <div class="goals-tab-bar" role="tablist">
        <button type="button" role="tab" aria-selected="{str(active_tab == 'active').lower()}" class="goals-tab-btn {'active' if active_tab == 'active' else ''}" onclick="switchGoalTab('active')">Active</button>
        <span class="tab-divider"></span>
        <button type="button" role="tab" aria-selected="{str(active_tab == 'follow_up').lower()}" class="goals-tab-btn {'active' if active_tab == 'follow_up' else ''}" onclick="switchGoalTab('follow_up')">Needs Follow-Up</button>
        <span class="tab-divider"></span>
        <button type="button" role="tab" aria-selected="{str(active_tab == 'completed').lower()}" class="goals-tab-btn {'active' if active_tab == 'completed' else ''}" onclick="switchGoalTab('completed')">Completed</button>
      </div>

      {card_html}
      {secondary_html}
      <div id="goals-status" role="status" aria-live="polite" hidden></div>
    </main>
  </div>
</body>
</html>"""
    if '<header class="aneira-top-header">' not in html:
        raise RuntimeError("UI OVERRIDE VIOLATION — missing header")
    return HTMLResponse(content=html, headers={"Cache-Control":"no-store"})

# Run on application import, before the new route can serve a request.
verify_ui_integrity()
