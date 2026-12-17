"""Read-only account projections, and owner-scoped favorites, over existing ANEIRA stores."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request

PREFIX = "/api/member-account"
KIND = "member_account_favorite"
JOURNAL = "interactive_journal_session"
GOALS_URL = "/goals"
JOURNALS_URL = "/interactive-journaling"
AFFIRMATIONS_URL = "/affirmations"
SLEEP_URL = "/sleep-suite"
PATTERNS_URL = "/dashboard/check-in-patterns"

# Favoritable destinations use existing verified page routes. These values are not
# taken from requests and are never rendered as caller-controlled redirect URLs.
RESOURCES = {
    key: {"id": key, "title": title, "category": category, "url": url}
    for key, title, category, url in (
        ("breathing-bubble", "Breathing Bubble", "Exercise", "/breathing"),
        ("rumination-hub", "Rumination Hub", "Exercise", "/rumination"),
        ("reality-check", "Emotion vs. Logic", "Exercise", "/emotion-vs-logic"),
        ("affirmations", "Affirmations", "Exercise", AFFIRMATIONS_URL),
        ("daily-reflection", "Daily Reflection Diary", "Exercise", "/daily-reflections"),
        ("guided-and-gratitude", "Interactive Journaling", "Exercise", JOURNALS_URL),
        ("grief-hub", "Grief Hub", "Resource", "/grief-hub"),
        ("domestic-violence", "Domestic Violence Hub", "Resource", "/dv-hub/"),
        ("education", "Education Center", "Resource", "/education"),
    )
}


def _day(row):
    obj = row["data"]
    try:
        if obj.get("local_date"):
            return date.fromisoformat(obj["local_date"])
        try:
            offset = int(obj.get("timezone_offset") or 0)
        except (TypeError, ValueError):
            offset = 0
        offset = offset if -840 <= offset <= 840 else 0
        time = datetime.fromtimestamp(float(obj.get("timestamp") or row["updated"]), timezone.utc)
        return (time - timedelta(minutes=offset)).date()
    except (ValueError, TypeError, KeyError, OverflowError, OSError):
        return None


def _scoped(storage, uid, kind):
    return [row for row in storage.list_records(uid, kind)
            if row["data"].get("scope", "mainstream") == "mainstream"]


def _longest(dates):
    longest = run = 0
    prior = None
    for day in sorted(set(dates)):
        run = run + 1 if prior is not None and (day - prior).days == 1 else 1
        longest = max(longest, run)
        prior = day
    return longest


def _journal_summary(storage, uid):
    return [
        {"id": row["key"], "mode": row["data"].get("mode", "guided"),
         "title": row["data"].get("title") or row["data"].get("topic") or "Journal",
         "created_at": row["data"].get("created_at", row["updated"]),
         "updated_at": row["data"].get("updated_at", row["updated"]),
         "completed": bool(row["data"].get("completed")), "url": JOURNALS_URL}
        for row in storage.list_records(uid, JOURNAL)
    ]


def _progress(storage, uid, local_date, dashboard_metrics):
    from aneira_aai.core import _routine_state, _routine_completion_history

    checkins = _scoped(storage, uid, "dashboard_checkin")
    checkin_days = sorted({d for row in checkins if (d := _day(row))})
    routines = _scoped(storage, uid, "dashboard_daily_routine")
    checkoffs = _scoped(storage, uid, "dashboard_routine_checkoff")
    goals = [row["data"] for row in _scoped(storage, uid, "dashboard_goal")]
    states, _ = _routine_state(routines, checkoffs, local_date)
    history = _routine_completion_history(routines, checkoffs, local_date)
    journal_count = sum(bool(r["data"].get("completed")) for r in storage.list_records(uid, JOURNAL))

    # The current Achievement / Goals engine does not mint badges. Do not
    # manufacture achievements: show actual recorded goal completions.
    achievements = [
        {"title": g["title"], "date": g.get("completed_at"), "url": GOALS_URL}
        for g in goals if g.get("status") == "completed" and g.get("title")
    ]
    milestones = [
        {"title": s.get("title") or s.get("text"), "date": s.get("completed_at"),
         "url": GOALS_URL}
        for g in goals for s in g.get("steps", [])
        if s.get("done") and (s.get("title") or s.get("text"))
    ]
    reports = [{"title": "Check-In Patterns", "url": PATTERNS_URL},
               {"title": "My Goals & Progress", "url": GOALS_URL}]
    return {
        "check_in_streak": dashboard_metrics(checkins)["streak"],
        "longest_check_in_streak": _longest(checkin_days),
        "completed_journals": journal_count,
        "routines": {"active": len(states), "completed_steps_today": sum(s["done"] for s in states.values()),
                     "total_steps_today": sum(s["total"] for s in states.values()),
                     "completed_days": len(set().union(*history.values())), "history_window_days": 28},
        "goals": {"active": sum(g.get("status", "active") == "active" for g in goals),
                  "completed": sum(g.get("status") == "completed" for g in goals)},
        "achievements": achievements, "milestones": milestones, "reports": reports,
    }


def _soundscapes():
    from sleep_suite.catalog import ENVIRONMENTS
    return {
        "soundscape-" + e["id"]: {"id": "soundscape-" + e["id"], "title": e["name"],
                                 "category": "Soundscape", "url": SLEEP_URL}
        for e in ENVIRONMENTS
    }


def install_records(router: APIRouter, member, origin):
    import storage
    from dashboard.router import checkin_metrics
    from dashboard.affirmation_intelligence import vault_list
    from sleep_suite.router import get_repo
    from sleep_suite.repository import iso

    soundscapes = _soundscapes()
    catalog = {**RESOURCES, **soundscapes}

    @router.get(PREFIX + "/progress")
    def get_progress(request: Request, local_date: date | None = None):
        uid = member(request)
        return _progress(storage, uid, local_date or datetime.now(timezone.utc).date(), checkin_metrics)

    @router.get(PREFIX + "/library")
    def get_library(request: Request):
        uid = member(request)
        favorites = [RESOURCES[row["key"]] for row in storage.list_records(uid, KIND)
                     if row["key"] in RESOURCES]
        favorites.extend(soundscapes[key] for item in get_repo().favorites(uid)
                         if (key := "soundscape-" + item) in soundscapes)
        return {"journals": _journal_summary(storage, uid),
                "affirmations": [{"id": item["id"], "title": "Saved Affirmation",
                                  "text": item["text"], "url": AFFIRMATIONS_URL}
                                 for item in vault_list(uid)],
                "favorites": favorites, "favorite_options": list(catalog.values())}

    def change_favorite(request, favorite_id, saved):
        uid = member(request)
        origin(request)
        if favorite_id not in catalog:
            raise HTTPException(404, "Favorite not found")
        if favorite_id in soundscapes:
            eid = favorite_id.removeprefix("soundscape-")
            # Native store is shared with Sleep Suite. Reuse its connection and
            # the same key; use idempotent writes, not a read-and-toggle race.
            with get_repo().connect() as conn:
                if saved:
                    conn.execute("INSERT INTO sleep_favorites(user_id,environment_id,created_at) "
                                 "VALUES(?,?,?) ON CONFLICT(user_id,environment_id) DO NOTHING",
                                 (str(uid), eid, iso()))
                else:
                    conn.execute("DELETE FROM sleep_favorites WHERE user_id=? AND environment_id=?",
                                 (str(uid), eid))
        elif saved:
            storage.save(uid, KIND, favorite_id, {"saved": True})
        else:
            storage.erase(uid, KIND, favorite_id)
        return {"saved": saved}

    @router.post(PREFIX + "/favorites/{favorite_id}")
    def save_favorite(favorite_id: str, request: Request):
        return change_favorite(request, favorite_id, True)

    @router.delete(PREFIX + "/favorites/{favorite_id}")
    def delete_favorite(favorite_id: str, request: Request):
        return change_favorite(request, favorite_id, False)
