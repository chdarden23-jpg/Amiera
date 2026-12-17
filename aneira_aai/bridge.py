"""Authenticated FastAPI bridge for ANEIRA's existing encrypted member record store.

Installs additive endpoints on the existing Goal Tracker router. No migrations,
no duplicate routine/check-in engines, no background jobs and no external LLM.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Literal
import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator, model_validator

from .core import MetricKind, NUMERIC_KINDS, build_snapshot, decimal, validate_dependencies

GOAL = "dashboard_goal"
ROUTINE = "dashboard_daily_routine"
CHECKOFF = "dashboard_routine_checkoff"
CHECKIN = "dashboard_checkin"
UPDATE = "dashboard_goal_update"
MEASUREMENT = "dashboard_goal_aai_measurement"
BARRIER = "dashboard_goal_aai_barrier"
DECISION = "dashboard_goal_aai_decision"
VERSION = "dashboard_goal_aai_version"
SCOPE = "mainstream"


class Settings(BaseModel):
    metric_type: MetricKind = MetricKind.MILESTONES
    baseline: Decimal | None = None
    target: Decimal | None = None
    unit: str = Field(default="", max_length=35)
    importance: int = Field(default=3, ge=1, le=5)
    estimated_minutes: int = Field(default=15, ge=1, le=1440)
    weights: dict[str, Decimal] = Field(default_factory=dict, max_length=100)
    dependencies: dict[str, list[str]] = Field(default_factory=dict, max_length=100)
    expected_revision: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def valid_model(self):
        if (self.metric_type.value in NUMERIC_KINDS or self.metric_type == MetricKind.BINARY):
            if self.target is None:
                raise ValueError("A numeric outcome requires a target")
            if self.metric_type != MetricKind.BINARY:
                if self.baseline is None or self.baseline == self.target:
                    raise ValueError("Baseline and target must differ")
                if self.metric_type == MetricKind.DECREASE and self.target >= self.baseline:
                    raise ValueError("Reduction targets must be lower than baseline")
                if self.metric_type != MetricKind.DECREASE and self.target <= self.baseline:
                    raise ValueError("Increase targets must exceed baseline")
        if self.metric_type == MetricKind.BINARY and self.target != Decimal(1):
            raise ValueError("Binary outcomes must use target 1")
        for weight in self.weights.values():
            if not weight.is_finite() or weight <= 0:
                raise ValueError("Weights must be finite and positive")
        for value in [self.baseline, self.target]:
            if value is not None and not value.is_finite():
                raise ValueError("Outcome values must be finite")
        return self


class MeasurementEvent(BaseModel):
    request_id: str = Field(min_length=8, max_length=90, pattern=r"^[a-zA-Z0-9_-]+$")
    local_date: date
    value: Decimal
    note: str = Field(default="", max_length=500)

    @field_validator("value")
    @classmethod
    def finite(cls, value: Decimal):
        if not value.is_finite():
            raise ValueError("Recorded value must be finite")
        return value


class BarrierCode(str, Enum):
    TIME = "time"
    SCHEDULE = "schedule"
    CLARITY = "clarity"
    ENERGY = "energy"
    RESOURCES = "resources"
    ACCESS = "access"
    DEPENDENCY = "dependency"
    CHANGED_PLAN = "changed_plan"
    OTHER = "other"


class BarrierEvent(BaseModel):
    request_id: str = Field(min_length=8, max_length=90, pattern=r"^[a-zA-Z0-9_-]+$")
    local_date: date
    code: BarrierCode
    note: str = Field(default="", max_length=500)


class DecisionForm(BaseModel):
    local_date: date
    decision: Literal["accepted", "rejected"]
    request_id: str = Field(min_length=8, max_length=90, pattern=r"^[a-zA-Z0-9_-]+$")


def _scope(rows: list[dict]) -> list[dict]:
    return [row for row in rows if (row.get("data") or {}).get("scope", SCOPE) == SCOPE]


def _event_key(gid: str, request_id: str, kind: str) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"aneira-aai:{kind}:{gid}:{request_id}").hex


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _checkin_context(rows: list[dict]) -> list[dict]:
    """Only fields needed for capacity; exclude journal text and other private inputs."""
    allowed = ("scope", "local_date", "entry_date", "energy", "energy_level", "stress",
               "stress_level", "clarity", "clarity_level", "sleep_hours")
    return [{"key": r.get("key"), "data": {k: v for k, v in (r.get("data") or {}).items() if k in allowed}}
            for r in rows]


def install_achievement_intelligence(router: APIRouter, storage: Any,
                                     member: Any, protect: Any, record: Any) -> None:
    """Called *inside* aneira_goal_tracker_live.install before include_router."""
    if not all(callable(getattr(storage, name, None)) for name in ("save", "load", "list_records")):
        raise RuntimeError("ANEIRA encrypted record store contract missing")

    def scoped(uid: Any, category: str) -> list[dict]:
        return _scope(storage.list_records(uid, category))

    def snapshot(uid: Any, local_date: date, available_minutes: int | None) -> dict:
        return build_snapshot(
            goals=scoped(uid, GOAL), routines=scoped(uid, ROUTINE),
            checkoffs=scoped(uid, CHECKOFF), checkins=_checkin_context(scoped(uid, CHECKIN)),
            logs=scoped(uid, UPDATE), measurements=scoped(uid, MEASUREMENT),
            barriers=scoped(uid, BARRIER), decisions=scoped(uid, DECISION),
            today=local_date, available_minutes=available_minutes,
        )

    def owned_goal(uid: Any, gid: str) -> dict:
        # Reuse the existing contract: only this member's mainstream goal is visible.
        return record(uid, gid)

    def check_day(when: date) -> None:
        if when > date.today():
            raise HTTPException(422, "Cannot record an event on a future date")

    @router.get("/api/goal-tracker/achievement")
    def achievement(req: Request, local_date: date, available_minutes: int | None = None):
        uid = member(req)
        if available_minutes is not None and not 0 <= available_minutes <= 1440:
            raise HTTPException(422, "Time budget must be 0–1440 minutes")
        return snapshot(uid, local_date, available_minutes)

    @router.put("/api/goal-tracker/achievement/{gid}/settings")
    def settings(gid: str, payload: Settings, req: Request):
        uid = member(req)
        protect(req)
        previous = owned_goal(uid, gid)
        original = previous.get("aai") or {}
        revision = int(original.get("revision") or 0)
        if payload.expected_revision != revision:
            raise HTTPException(409, "Goal settings changed. Refresh before saving.")
        steps = [str(s["id"]) for s in previous.get("steps", []) if s.get("id")]
        try:
            validate_dependencies(steps, payload.dependencies)
            if not set(payload.weights).issubset(steps):
                raise ValueError("Unknown weighted milestone")
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        modified = payload.model_dump(mode="json", exclude={"expected_revision"})
        modified["revision"] = revision + 1
        modified["modified_at"] = _utc()
        storage.save(uid, GOAL, gid, {**previous, "aai": modified})
        storage.save(uid, VERSION, f"{gid}:{revision + 1}", {
            "scope": SCOPE, "goal_id": gid, "revision": revision + 1,
            "before": original, "after": modified, "changed_at": modified["modified_at"],
            "authority": "member_requested", "change_type": "measurement_settings",
        })
        return {"saved": True, "revision": revision + 1, "settings": modified}

    @router.post("/api/goal-tracker/achievement/{gid}/measurement")
    def measurement(gid: str, payload: MeasurementEvent, req: Request):
        uid = member(req)
        protect(req)
        check_day(payload.local_date)
        goal = owned_goal(uid, gid)
        kind = (goal.get("aai") or {}).get("metric_type", "milestones")
        if kind not in NUMERIC_KINDS | {MetricKind.BINARY.value}:
            raise HTTPException(422, "Configure a measurable outcome before recording its value")
        if kind == MetricKind.BINARY.value and payload.value not in (Decimal(0), Decimal(1)):
            raise HTTPException(422, "Binary measurements must be 0 or 1")
        key = _event_key(gid, payload.request_id, "measurement")
        existing = storage.load(uid, MEASUREMENT, key)
        obj = {"scope": SCOPE, "goal_id": gid, "local_date": payload.local_date.isoformat(),
               "value": str(payload.value), "note": payload.note, "recorded_at": _utc(),
               "request_id": payload.request_id, "source": "member_entered"}
        if existing:
            if any(existing.get(k) != obj[k] for k in ("goal_id", "local_date", "value", "note", "request_id")):
                raise HTTPException(409, "An event with this request ID already has different content")
            return {"saved": True, "already_saved": True, "event_id": key}
        storage.save(uid, MEASUREMENT, key, obj)
        return {"saved": True, "already_saved": False, "event_id": key}

    @router.post("/api/goal-tracker/achievement/{gid}/barrier")
    def barrier(gid: str, payload: BarrierEvent, req: Request):
        uid = member(req)
        protect(req)
        check_day(payload.local_date)
        owned_goal(uid, gid)
        key = _event_key(gid, payload.request_id, "barrier")
        existing = storage.load(uid, BARRIER, key)
        obj = {"scope": SCOPE, "goal_id": gid, "local_date": payload.local_date.isoformat(),
               "code": payload.code.value, "note": payload.note,
               "recorded_at": _utc(), "request_id": payload.request_id}
        if existing:
            if any(existing.get(k) != obj[k] for k in ("goal_id", "local_date", "code", "note", "request_id")):
                raise HTTPException(409, "An event with this request ID already has different content")
            return {"saved": True, "already_saved": True, "event_id": key}
        storage.save(uid, BARRIER, key, obj)
        return {"saved": True, "already_saved": False, "event_id": key}

    @router.post("/api/goal-tracker/achievement/{gid}/proposal/{pid}/decision")
    def proposal_decision(gid: str, pid: str, payload: DecisionForm, req: Request):
        uid = member(req)
        protect(req)
        check_day(payload.local_date)
        owned_goal(uid, gid)
        current = snapshot(uid, payload.local_date, None)
        goal = next((g for g in current["goals"] if g["goal_id"] == gid), None)
        if goal is None or not any(p["id"] == pid for p in goal["recommendations"]):
            raise HTTPException(404, "Recommendation no longer available")
        # Acceptance records the member's decision; it does NOT silently rewrite goals.
        key = _event_key(gid, pid, "proposal_decision")
        existing = storage.load(uid, DECISION, key)
        if existing and existing.get("decision") != payload.decision:
            raise HTTPException(409, "This recommendation already has a different decision")
        if not existing:
            storage.save(uid, DECISION, key, {"scope": SCOPE, "goal_id": gid,
                "proposal_id": pid, "decision": payload.decision, "local_date": payload.local_date.isoformat(),
                "recorded_at": _utc(), "request_id": payload.request_id,
                "note": "Requires separate explicit edit to change the saved plan"})
        return {"saved": True, "decision": payload.decision, "plan_altered": False}

    @router.get("/api/goal-tracker/achievement/{gid}/versions")
    def versions(gid: str, req: Request):
        uid = member(req)
        owned_goal(uid, gid)
        records = [r["data"] for r in scoped(uid, VERSION) if r["data"].get("goal_id") == gid]
        return {"versions": sorted(records, key=lambda d: d.get("revision", 0))}
