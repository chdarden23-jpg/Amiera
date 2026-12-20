"""ANEIRA Adaptive Achievement Intelligence.

Pure, deterministic analysis of ANEIRA's existing member-owned encrypted records.
This module does not create accounts, change user data, or infer medical conditions.
No subjective numerical coefficients are represented as validated clinical science.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta, datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Iterable, Mapping
import hashlib
import json


class MetricKind(str, Enum):
    MILESTONES = "milestones"
    INCREASE = "increase"
    DECREASE = "decrease"
    FREQUENCY = "frequency"
    DURATION = "duration"
    BINARY = "binary"
    QUALITY = "quality"
    MAINTENANCE = "maintenance"
    BOUNDARY = "boundary"
    EXPLORATORY = "exploratory"
    COMPOSITE = "composite"


NUMERIC_KINDS = frozenset({
    MetricKind.INCREASE.value, MetricKind.DECREASE.value,
    MetricKind.FREQUENCY.value, MetricKind.DURATION.value,
    MetricKind.QUALITY.value,
})


@dataclass(frozen=True)
class Candidate:
    key: str
    goal_id: str
    title: str
    duration_minutes: int
    importance: float
    urgency: float
    dependency_impact: float
    outcome_contribution: float
    shared_benefit: float
    resource_fit: float
    conflict_cost: float = 0.0
    blocked: bool = False
    blocker: str = ""
    low_capacity: bool = False
    routine_id: str | None = None
    reason: str = ""


def decimal(value: Any) -> Decimal | None:
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        val = Decimal(str(value))
        return val if val.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def _float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def metric_progress(kind: str, baseline: Any, target: Any, current: Any) -> dict:
    """Measure the outcome, not the number of routine check-offs.

    Returns raw percentage (may be <0 or >100) and display percentage separately.
    Missing denominators or observations stay unknown rather than 0% or 100%.
    """
    if kind not in NUMERIC_KINDS | {MetricKind.BINARY.value}:
        return {"status": "not_numeric", "raw_percent": None, "display_percent": None}
    b, t, c = decimal(baseline), decimal(target), decimal(current)
    if t is None or c is None:
        return {"status": "unmeasured", "raw_percent": None, "display_percent": None}
    if kind == MetricKind.BINARY.value:
        if c not in (Decimal(0), Decimal(1)) or t not in (Decimal(0), Decimal(1)):
            return {"status": "invalid_binary", "raw_percent": None, "display_percent": None}
        raw = Decimal(100) if c == t else Decimal(0)
    else:
        if b is None or t == b:
            return {"status": "invalid_baseline_target", "raw_percent": None, "display_percent": None}
        if kind == MetricKind.DECREASE.value and t >= b:
            return {"status": "invalid_decrease_target", "raw_percent": None, "display_percent": None}
        if kind != MetricKind.DECREASE.value and t <= b:
            return {"status": "invalid_increase_target", "raw_percent": None, "display_percent": None}
        raw = (c - b) * Decimal(100) / (t - b)
    raw = raw.quantize(Decimal("0.01"))
    return {"status": "measured", "raw_percent": _float(raw),
            "display_percent": _float(max(Decimal(0), min(Decimal(100), raw))),
            "achieved": bool(raw >= 100)}


def weighted_milestones(steps: Iterable[Mapping], weights: Mapping[str, Any] | None = None) -> dict:
    clean = [s for s in steps if isinstance(s, Mapping) and s.get("id")]
    if not clean:
        return {"status": "unmeasured", "raw_percent": None, "display_percent": None,
                "completed": 0, "total": 0}
    weights = weights or {}
    total = Decimal(0)
    completed = Decimal(0)
    count = 0
    for step in clean:
        weight = decimal(weights.get(str(step["id"]), 1))
        if weight is None or weight <= 0:
            raise ValueError("Milestone weights must be positive finite numbers")
        total += weight
        if step.get("done"):
            count += 1
            completed += weight
    pct = (completed / total * 100).quantize(Decimal("0.01"))
    return {"status": "measured", "raw_percent": _float(pct),
            "display_percent": _float(pct), "completed": count, "total": len(clean),
            "achieved": count == len(clean)}


def validate_dependencies(step_ids: Iterable[str], mapping: Mapping[str, Iterable[str]]) -> None:
    """Reject unknown nodes, self-dependencies, and cycles without changing records."""
    ordered = list(step_ids)
    nodes = set(ordered)
    if len(nodes) != len(ordered):
        raise ValueError("Duplicate step ids")
    edges: dict[str, set[str]] = {}
    for node, prerequisites in mapping.items():
        if node not in nodes:
            raise ValueError(f"Unknown action: {node}")
        req = set(prerequisites)
        if not req.issubset(nodes):
            raise ValueError(f"Unknown prerequisite for: {node}")
        if node in req:
            raise ValueError("An action cannot depend on itself")
        edges[node] = req
    temporary: set[str] = set()
    permanent: set[str] = set()

    def visit(node: str) -> None:
        if node in permanent:
            return
        if node in temporary:
            raise ValueError("Dependency cycle")
        temporary.add(node)
        for prereq in edges.get(node, ()):
            visit(prereq)
        temporary.remove(node)
        permanent.add(node)

    for node in nodes:
        visit(node)


def score_priority(candidate: Candidate) -> float | None:
    """Transparent engineering heuristic; coefficients are product defaults, not research effects."""
    if candidate.blocked:
        return None
    values = (candidate.importance, candidate.urgency, candidate.dependency_impact,
              candidate.outcome_contribution, candidate.shared_benefit,
              candidate.resource_fit, candidate.conflict_cost)
    if not all(0 <= v <= 5 for v in values):
        raise ValueError("Priority dimensions must be 0–5")
    result = (0.28 * candidate.importance + 0.20 * candidate.urgency
              + 0.17 * candidate.dependency_impact + 0.19 * candidate.outcome_contribution
              + 0.12 * candidate.shared_benefit + 0.04 * candidate.resource_fit
              - 0.12 * candidate.conflict_cost)
    return round(_clamp(result * 20), 2)


def _date(raw: Any) -> date | None:
    try:
        return date.fromisoformat(str(raw)[:10]) if raw else None
    except (ValueError, TypeError):
        return None


def _record_date(obj: Mapping) -> date | None:
    defined = _date(obj.get("local_date") or obj.get("entry_date") or obj.get("day"))
    if defined is not None:
        return defined
    stamp = decimal(obj.get("timestamp") or obj.get("completed_at") or obj.get("created_at"))
    if stamp is None:
        return None
    offset = decimal(obj.get("timezone_offset")) or Decimal(0)
    try:
        return datetime.fromtimestamp(float(stamp - offset * 60), timezone.utc).date()
    except (ValueError, OverflowError, OSError):
        return None


def _rows_by_goal(rows: Iterable[Mapping]) -> dict[str, list[dict]]:
    indexed: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        data = row.get("data") or {}
        if data.get("scope", "mainstream") == "mainstream" and data.get("goal_id"):
            indexed[str(data["goal_id"])].append(data)
    return indexed


def _observations(goal_id: str, rows_by_goal: Mapping[str, list[dict]], today: date) -> list[dict]:
    observations: dict[date, dict] = {}
    rows = rows_by_goal.get(goal_id, [])
    for obj in rows:
        when = _date(obj.get("local_date"))
        val = decimal(obj.get("value"))
        if when and when <= today and val is not None:
            existing = observations.get(when)
            if existing is None or str(obj.get("recorded_at", "")) >= str(existing.get("recorded_at", "")):
                observations[when] = obj
    return [dict({"date": when.isoformat()}, **obj) for when, obj in sorted(observations.items())]


def forecast_outcome(kind: str, target: Any, observations: Iterable[Mapping], today: date) -> dict:
    """Date projection only with three observed dates across at least one week."""
    rows = sorted(((_date(r.get("date") or r.get("local_date")), decimal(r.get("value")))
                   for r in observations), key=lambda x: (x[0] or date.min))
    rows = [(d, v) for d, v in rows if d is not None and v is not None and d <= today]
    rows = list({d: v for d, v in rows}.items())
    rows.sort()
    t = decimal(target)
    if kind not in NUMERIC_KINDS or t is None or len(rows) < 3:
        return {"status": "insufficient_data", "projected_date": None,
                "observed_dates": len(rows)}
    span = (rows[-1][0] - rows[0][0]).days
    if span < 7:
        return {"status": "insufficient_span", "projected_date": None, "observed_dates": len(rows)}
    velocity = (rows[-1][1] - rows[0][1]) / Decimal(span)
    remaining = t - rows[-1][1]
    if (kind == MetricKind.DECREASE.value and remaining >= 0) or (kind != MetricKind.DECREASE.value and remaining <= 0):
        return {"status": "target_reached", "projected_date": rows[-1][0].isoformat(),
                "observed_dates": len(rows)}
    if velocity == 0 or remaining / velocity <= 0:
        return {"status": "not_converging", "projected_date": None, "observed_dates": len(rows)}
    days = int((remaining / velocity).to_integral_value(rounding="ROUND_CEILING"))
    if days > 3650:
        return {"status": "long_horizon", "projected_date": None, "observed_dates": len(rows)}
    return {"status": "projected", "projected_date": (rows[-1][0] + timedelta(days=days)).isoformat(),
            "observed_dates": len(rows), "rate_per_day": str(velocity.quantize(Decimal("0.0001")))}


def _goal_logs(logs: Iterable[Mapping], goal_id: str, today: date) -> list[dict]:
    earliest = today - timedelta(days=27)
    records: dict[date, dict] = {}
    for row in logs:
        d = row.get("data") or {}
        when = _record_date(d)
        if d.get("scope", "mainstream") != "mainstream" or d.get("goal_id") != goal_id or not when or not earliest <= when <= today:
            continue
        if when not in records or float(d.get("timestamp", 0) or 0) >= float(records[when].get("timestamp", 0) or 0):
            records[when] = d
    return [records[k] for k in sorted(records)]


def _routine_state(routines: list[Mapping], checkoffs: list[Mapping], today: date) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    """Count each underlying routine action once, regardless of how many goals it serves."""
    indexed = {str(r["key"]): dict(r.get("data") or {}) for r in routines if r.get("key")}
    required = {rid: {str(s.get("id")) for s in d.get("steps", []) if s.get("id")} for rid, d in indexed.items()}
    completed: dict[str, set[str]] = defaultdict(set)
    # Check-offs are editable: latest saved state wins, including an explicit
    # uncheck. A historical 'completed=True' must never override a later undo.
    latest: dict[tuple[str, str], tuple[tuple[str, int], bool]] = {}
    for sequence, row in enumerate(checkoffs):
        d = row.get("data") or {}
        rid = str(d.get("routine_id", ""))
        sid = str(d.get("step_id", ""))
        if (d.get("scope", "mainstream") == "mainstream" and rid in required
            and sid in required[rid] and _record_date(d) == today):
            when = str(d.get("updated_at") or d.get("timestamp") or d.get("created_at") or "")
            order = (when, sequence)
            key = (rid, sid)
            if key not in latest or order >= latest[key][0]:
                latest[key] = (order, bool(d.get("completed")))
    for (rid, sid), (_, done) in latest.items():
        if done:
            completed[rid].add(sid)
    states = {rid: {"name": d.get("name", "Routine"), "done": len(completed[rid]),
                    "total": len(required[rid]), "complete": bool(required[rid]) and completed[rid] >= required[rid],
                    "next_pending_step": next(({"id": str(step["id"]), "title": str(step.get("title") or step.get("name") or "Routine action")}
                        for step in d.get("steps", []) if step.get("id") and str(step["id"]) not in completed[rid]), None)}
              for rid, d in indexed.items()}
    links: dict[str, list[dict]] = defaultdict(list)
    for rid, state in states.items():
        for gid in indexed[rid].get("links", {}).get("goal_ids", []):
            links[str(gid)].append({"routine_id": rid, **state})
    return states, links


def _routine_completion_history(routines: list[Mapping], checkoffs: list[Mapping],
                                today: date, window_days: int = 28) -> dict[str, set[date]]:
    """Derive routine completion days from the existing checkoff event stream.

    One canonical routine is counted once, with the last check/uncheck winning
    for each (routine, calendar day, step). Never create a second completion.
    """
    required = {str(row["key"]): {str(step["id"]) for step in (row.get("data") or {}).get("steps", [])
                 if step.get("id")}
                for row in routines if row.get("key")}
    earliest = today - timedelta(days=window_days - 1)
    latest: dict[tuple[str, date, str], tuple[tuple[str, int], bool]] = {}
    for seq, row in enumerate(checkoffs):
        obj = row.get("data") or {}
        rid = str(obj.get("routine_id", ""))
        sid = str(obj.get("step_id", ""))
        when = _record_date(obj)
        if (obj.get("scope", "mainstream") != "mainstream" or rid not in required
            or sid not in required[rid] or when is None or not earliest <= when <= today):
            continue
        key = (rid, when, sid)
        order = (str(obj.get("updated_at") or obj.get("timestamp") or obj.get("created_at") or ""), seq)
        if key not in latest or order >= latest[key][0]:
            latest[key] = order, bool(obj.get("completed"))
    by_day: dict[tuple[str, date], set[str]] = defaultdict(set)
    for (rid, when, sid), (_, checked) in latest.items():
        if checked:
            by_day[(rid, when)].add(sid)
    completed: dict[str, set[date]] = defaultdict(set)
    for (rid, when), done in by_day.items():
        if required[rid] and done >= required[rid]:
            completed[rid].add(when)
    return completed


def _importance(config: Mapping) -> int:
    try:
        return min(5, max(1, int(config.get("importance") or 3)))
    except (TypeError, ValueError):
        return 3


def _recommendation_id(goal_id: str, date_str: str, kind: str, evidence: Any) -> str:
    raw = json.dumps([goal_id, date_str, kind, evidence], sort_keys=True, default=str).encode()
    return hashlib.sha256(raw).hexdigest()[:24]


def generate_recommendations(goal_id: str, day: date, *, blocked: str = "",
                              last_action_days: int | None = None,
                              divergence: bool = False,
                              barrier_codes: Iterable[str] = (),
                              projection: Mapping | None = None,
                              target_date: str | None = None) -> list[dict]:
    proposals: list[dict] = []

    def add(kind: str, text: str, evidence: str) -> None:
        proposals.append({"id": _recommendation_id(goal_id, day.isoformat(), kind, evidence),
                          "kind": kind, "text": text, "evidence": evidence,
                          "requires_member_approval": True})

    if blocked:
        add("unblock", "Address the unfinished prerequisite before this action.", blocked)
    if last_action_days is not None and last_action_days >= 3:
        add("follow_up", "Review the next step and choose a realistic time or smaller alternative.",
            f"No recorded goal action for {last_action_days} days")
    if divergence:
        add("review_strategy", "Activity is being recorded without corresponding measured outcome movement. Review the strategy and measurement.",
            "Multiple outcome observations and high logged activity")
    codes = set(barrier_codes)
    if "time" in codes or "schedule" in codes:
        add("smaller_step", "Consider shortening the next step or choosing another time window.", "Member-reported time/schedule barrier")
    if "resources" in codes or "access" in codes:
        add("resource", "Identify the missing resource or access requirement before scheduling this work.", "Member-reported resource/access barrier")
    if "clarity" in codes:
        add("clarify", "Specify one observable next action or prerequisite.", "Member-reported clarity barrier")
    if projection and target_date and projection.get("status") == "projected":
        if projection.get("projected_date", "") > target_date:
            add("feasibility", "At the observed rate the target date is not supported. Review time, resources, or the timeline.",
                f"Projection {projection['projected_date']} versus target {target_date}")
    return proposals


def build_snapshot(*, goals: list[Mapping], routines: list[Mapping], checkoffs: list[Mapping],
                   checkins: list[Mapping], logs: list[Mapping], measurements: list[Mapping],
                   barriers: list[Mapping], decisions: list[Mapping], today: date,
                   available_minutes: int | None = None) -> dict:
    """Unmodified canonical records in; intelligence-only JSON-compatible snapshot out."""
    if available_minutes is not None and not 0 <= available_minutes <= 1440:
        raise ValueError("available_minutes must be between 0 and 1440")
    valid = [r for r in goals if r.get("key") and (r.get("data") or {}).get("scope", "mainstream") == "mainstream"]
    routine_states, routine_goal_links = _routine_state(routines, checkoffs, today)
    routine_day_history = _routine_completion_history(routines, checkoffs, today)
    measurements_by_goal = _rows_by_goal(measurements)
    barriers_by_goal = _rows_by_goal(barriers)
    decision_keys = {(x.get("data") or {}).get("proposal_id"): (x.get("data") or {}).get("decision")
                     for x in decisions if (x.get("data") or {}).get("scope", "mainstream") == "mainstream"}
    current_checkin = None
    for r in checkins:
        data = r.get("data") or {}
        if data.get("scope", "mainstream") != "mainstream":
            continue
        if _date(data.get("local_date") or data.get("entry_date")) == today:
            current_checkin = data
            break
    checkin_present = current_checkin is not None
    low_capacity = False
    if current_checkin:
        # Existing check-in is advisory only, never a health inference or obligatory input.
        energy = decimal(current_checkin.get("energy", current_checkin.get("energy_level")))
        clarity = decimal(current_checkin.get("clarity", current_checkin.get("clarity_level")))
        stress = decimal(current_checkin.get("stress", current_checkin.get("stress_level")))
        low_capacity = bool((energy is not None and energy <= 3) or
                            (clarity is not None and clarity <= 3) or
                            (stress is not None and stress >= 8))
    goal_reports: list[dict] = []
    candidates: list[Candidate] = []
    shared_routines: dict[str, int] = Counter()
    for g in valid:
        d = g["data"]
        if d.get("status") == "active":
            for rid in dict.fromkeys(d.get("linked_routine_ids") or ([d["routine_id"]] if d.get("routine_id") else [])):
                if rid in routine_states:
                    shared_routines[rid] += 1
    for row in valid:
        gid = str(row["key"])
        d = row["data"]
        config = d.get("aai") if isinstance(d.get("aai"), dict) else {}
        kind = str(config.get("metric_type", "milestones"))
        if kind not in {k.value for k in MetricKind}:
            kind = MetricKind.MILESTONES.value
        raw_steps = [s for s in d.get("steps", []) if isinstance(s, dict) and s.get("id")]
        step_ids = {str(s["id"]) for s in raw_steps}
        deps = config.get("dependencies", {}) if isinstance(config.get("dependencies", {}), dict) else {}
        # Legacy data may contain obsolete step references after a user edit.
        usable_deps = {str(k): [str(v) for v in vals if str(v) in step_ids]
                       for k, vals in deps.items() if str(k) in step_ids and isinstance(vals, list)}
        try:
            validate_dependencies(step_ids, usable_deps)
            dependency_issue = None
        except ValueError as exc:
            usable_deps = {}
            dependency_issue = str(exc)
        events = _goal_logs(logs, gid, today)
        related_ids = list(dict.fromkeys(d.get("linked_routine_ids") or
                         ([d["routine_id"]] if d.get("routine_id") else [])))
        manual_action_dates = {_date(e.get("local_date") or e.get("entry_date")) for e in events
                               if e.get("goal_log_status") in ("completed", "low_capacity")
                               and _date(e.get("local_date") or e.get("entry_date"))}
        associated_routine_dates = set().union(*(routine_day_history.get(rid, set()) for rid in related_ids))
        used_dates = sorted(manual_action_dates | associated_routine_dates)
        last_action_days = (today - used_dates[-1]).days if used_dates else None
        primary_metric_id = config.get("primary_metric_id")
        primary_observations = {gid: [o for o in measurements_by_goal.get(gid, []) if not o.get("metric_id") or o.get("metric_id") == primary_metric_id]}
        observations = _observations(gid, primary_observations, today)
        latest = observations[-1] if observations else None
        if kind == MetricKind.MILESTONES.value:
            outcome = weighted_milestones(raw_steps, config.get("weights", {}))
        elif kind in NUMERIC_KINDS | {MetricKind.BINARY.value}:
            outcome = metric_progress(kind, config.get("baseline"), config.get("target"),
                                      latest.get("value") if latest else None)
        elif kind == MetricKind.MAINTENANCE.value:
            outcome = {"status": "tracked_without_percentage", "raw_percent": None, "display_percent": None}
        else:
            outcome = {"status": "qualitative", "raw_percent": None, "display_percent": None}
        projection = forecast_outcome(kind, config.get("target"), observations, today)
        completed_ids = {str(s["id"]) for s in raw_steps if s.get("done")}
        todo_steps = [s for s in raw_steps if not s.get("done")]
        eligible = [s for s in todo_steps if set(usable_deps.get(str(s["id"]), [])) <= completed_ids]
        next_step = eligible[0] if eligible else None
        blocked = ""
        if todo_steps and not eligible:
            blocked = "All remaining milestones have unfinished prerequisites"
        importance = _importance(config)
        target_date = _date(d.get("target_date"))
        days_left = (target_date - today).days if target_date else None
        urgency = (5.0 if days_left is not None and days_left <= 1 else
                   4.0 if days_left is not None and days_left <= 3 else
                   3.0 if days_left is not None and days_left <= 7 else
                   2.0 if days_left is not None and days_left <= 30 else 1.0)
        impacted = sum(1 for depset in usable_deps.values() if next_step and str(next_step["id"]) in depset)
        rid_list = list(dict.fromkeys(d.get("linked_routine_ids") or ([d["routine_id"]] if d.get("routine_id") else [])))
        linked_routines = [{"routine_id": rid, **routine_states[rid]} for rid in rid_list if rid in routine_states]
        # Only attach a *shared* action when the actual same underlying routine
        # check-off serves several goals. Two unrelated goal milestones do not
        # become a shared action merely because both link to that routine.
        shared_action = None
        if not next_step and not str(d.get("full_step_label") or "").strip():
            shared_action = next(({"routine_id": rid, **state["next_pending_step"]}
                for rid, state in ((r, routine_states.get(r, {})) for r in rid_list)
                if shared_routines.get(rid, 0) > 1 and state.get("next_pending_step")), None)
        step_title = (str(next_step.get("title")) if next_step else
                      str(d.get("full_step_label") or "").strip())
        if shared_action:
            step_title = shared_action["title"]
        if not step_title:
            step_title = "Define one observable next action"
        # A member's individually defined fallback is NOT the same canonical
        # routine check-off, so it must not be deduplicated as shared evidence.
        if low_capacity and d.get("low_capacity_step_label"):
            step_title = str(d["low_capacity_step_label"])
            shared_action = None
        try:
            mins = int(config.get("estimated_minutes") or 15)
        except (ValueError, TypeError):
            mins = 15
        mins = max(1, min(1440, mins))
        active = d.get("status") == "active"
        if active:
            candidates.append(Candidate(
                key=(f"routine:{shared_action['routine_id']}:{shared_action['id']}" if shared_action else
                     f"goal:{gid}:{str(next_step['id']) if next_step else 'standard'}"), goal_id=gid,
                title=step_title, duration_minutes=mins, importance=float(importance), urgency=urgency,
                dependency_impact=min(5.,float(2+impacted)), outcome_contribution=4.0 if outcome.get("status") == "measured" else 3.0,
                shared_benefit=float(min(5, max([shared_routines[rid] for rid in rid_list if rid in shared_routines] or [1]))),
                resource_fit=3., blocked=bool(blocked), blocker=blocked,
                low_capacity=bool(low_capacity and d.get("low_capacity_step_label")),
                routine_id=shared_action["routine_id"] if shared_action else None,
                reason=("One existing routine check-off supports multiple goals." if shared_action else
                        "From existing goal steps and linked routines; check-in is optional.")))
        recent_barriers = [b for b in barriers_by_goal.get(gid, []) if
                           (t := _date(b.get("local_date"))) is not None and today-t <= timedelta(days=14) and today >= t]
        barrier_codes = [str(b.get("code")) for b in recent_barriers]
        divergence = False
        if kind in NUMERIC_KINDS and len(observations) >= 3 and len(used_dates) >= 4:
            start = decimal(observations[0].get("value"))
            end = decimal(observations[-1].get("value"))
            divergence = bool(start is not None and end is not None and
                              abs(end-start) == 0 and (today - _date(observations[0]["date"])).days >= 7)
        proposals = generate_recommendations(gid, today, blocked=blocked,
                                             last_action_days=last_action_days,
                                             divergence=divergence, barrier_codes=barrier_codes,
                                             projection=projection, target_date=target_date.isoformat() if target_date else None)
        for proposal in proposals:
            proposal["decision"] = decision_keys.get(proposal["id"], "proposed")
        week_ago = today - timedelta(days=6)
        week_events = [event for event in events if
                       (event_date := _record_date(event)) is not None and event_date >= week_ago]
        week_completed_days = len({day for day in used_dates if day >= week_ago})
        weekly_review = {
            "window_start": week_ago.isoformat(), "window_end": today.isoformat(),
            "logged_completion_days": week_completed_days,
            "completed_routine_days": len({day for day in associated_routine_dates if day >= week_ago}),
            "low_capacity_days": len({(_record_date(event)).isoformat() for event in week_events
                if event.get("goal_log_status") == "low_capacity"}),
            "unlogged_days_are_not_assumed_missed": True,
            "outcome_observations_in_window": sum(1 for ob in observations
                if _date(ob.get("date")) is not None and _date(ob["date"]) >= week_ago),
            "barriers_in_window": sum(1 for b in recent_barriers
                if _date(b.get("local_date")) is not None and _date(b["local_date"]) >= week_ago),
            "has_measured_outcome": outcome.get("status") == "measured",
            "suggest_review": bool(divergence or blocked or (last_action_days is not None and last_action_days >= 3)),
        }
        goal_reports.append({"goal_id": gid, "title": str(d.get("title") or ""),
                             "weekly_review": weekly_review,
                             "status": str(d.get("status", "active")), "importance": importance,
                             "metric_type": kind, "outcome": outcome,
                             "observation_count": len(observations),
                             "last_observation": latest.get("value") if latest else None,
                             "measurement_unit": config.get("unit", ""),
                             "forecast": projection, "divergence": divergence,
                             "next_step": step_title, "next_step_blocked": blocked,
                             "dependency_issue": dependency_issue,
                             "linked_routines": linked_routines,
                             "activity_log_days_28d": len(used_dates),
                             "last_action_days": last_action_days,
                             "barriers_14d": dict(Counter(barrier_codes)),
                             "recommendations": proposals,
                             "settings": {"metric_type": kind, "baseline": config.get("baseline"),
                                          "target": config.get("target"), "unit": config.get("unit", ""),
                                          "importance": importance,
                                          "estimated_minutes": mins,
                                          "dependencies": usable_deps,
                                          "weights": config.get("weights", {}),
                                          "revision": int(config.get("revision") or 0)},
                             "target_date": d.get("target_date")})
    scored = [(score_priority(c), c) for c in candidates]
    sorted_candidates = sorted(((p, c) for p, c in scored if p is not None),
                               key=lambda item: (-item[0], item[1].goal_id, item[1].key))
    focus = []
    used_min = 0
    # Canonical action keys prevent charging the same routine step twice against
    # the daily budget while recording every supported goal in one visible item.
    all_goals_for_action: dict[str, set[str]] = defaultdict(set)
    for _, candidate in sorted_candidates:
        all_goals_for_action[candidate.key].add(candidate.goal_id)
    selected_action_keys = set()
    for priority, candidate in sorted_candidates:
        if len(focus) >= 3:
            break
        if candidate.key in selected_action_keys:
            continue
        if available_minutes is not None and used_min + candidate.duration_minutes > available_minutes:
            continue
        used_min += candidate.duration_minutes
        selected_action_keys.add(candidate.key)
        focus.append({"goal_id": candidate.goal_id,
                      "supports_goal_ids": sorted(all_goals_for_action[candidate.key]),
                      "routine_id": candidate.routine_id,
                      "action_key": candidate.key,
                      "title": candidate.title, "minutes": candidate.duration_minutes,
                      "priority": priority, "low_capacity_option": candidate.low_capacity,
                      "reason": candidate.reason})
    # Show only milestone completion, not a fabricated blended "achievement score".
    # Distinguish completed steps from routine check-offs and measured outcomes.
    active_milestones = [step for row in valid if row["data"].get("status") == "active"
        for step in row["data"].get("steps", [])
        if isinstance(step, dict) and step.get("id")]
    completed_milestones = sum(bool(step.get("done")) for step in active_milestones)
    return {"date": today.isoformat(), "engine": "AAI-1.0",
            "milestone_progress": {"completed": completed_milestones,
                                   "total": len(active_milestones)},
            "member_checkin_available": checkin_present,
            "checkin_suggests_lower_load": low_capacity if checkin_present else None,
            "time_budget_minutes": available_minutes, "planned_minutes": used_min,
            "focus_actions": focus, "goal_count": len(valid),
            "active_goal_count": sum(g["data"].get("status") == "active" for g in valid),
            "shared_routine_count": sum(1 for count in shared_routines.values() if count > 1),
            "goals": goal_reports,
            "blocked_goals": [{"goal_id": c.goal_id, "reason": c.blocker} for c in candidates if c.blocked],
            "method": "Rules and user records; priorities and forecasts are estimates, not certified predictions."}
