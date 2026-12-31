import json
import uuid
from copy import deepcopy
from datetime import date
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from psycopg.types.json import Jsonb

from database import database_connection, identify_member, member_entitlement, require_csrf
from grief_curriculum import MODULES, TRACK_B_APPLICATION, chapters

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets" / "grief"
CATALOG = json.loads((ASSETS / "catalog.json").read_text())
router = APIRouter()
NO_STORE = {"Cache-Control": "no-store"}


class TrackSelection(BaseModel):
    track: str
    subtype: str = Field(default="", max_length=100)


def _validate_profile(profile):
    if profile.track not in CATALOG["TRACKS"]:
        raise HTTPException(422, "Unknown grief track")
    if profile.track == "B" and profile.subtype not in ("health", "pregnancy", "infant_death", "uprooting", ""):
        raise HTTPException(422, "Unknown major-loss subtype")
    return {
        "track": profile.track,
        "subtype": profile.subtype,
        "label": CATALOG["TRACKS"][profile.track],
        "persisted": False,
    }


def _default_state():
    return {
        "profile": {"track": "A", "subtype": ""},
        "tracks": CATALOG["TRACKS"],
        "chapters": [
            {**chapter, "track_application": "", "track_b_application": TRACK_B_APPLICATION[chapter["module"]]}
            for chapter in chapters()
        ],
        "modules": [{"number": i, "title": module[0], "count": len(module[1])} for i, module in enumerate(MODULES, 1)],
        "exercises": CATALOG["EXERCISES"],
        "assessment_catalog": CATALOG["ASSESSMENTS"],
        "completed": [],
        "assessments": {},
        "logs": [],
        "vault": [],
        "vault_count": 0,
        "anniversaries": [],
        "context": {"track": "A", "track_name": CATALOG["TRACKS"]["A"], "metrics": {}, "overload": False, "mode": "unknown"},
        "persistence": "none",
        "persisted": False,
    }


def grief_state():
    return _default_state()


def grief_profile(profile: TrackSelection):
    return _validate_profile(profile)


class PostgresGriefStore:
    """Owner-scoped JSONB state; mutations serialize on the member's row."""

    def __init__(self, connection, member_id):
        self.connection = connection
        self.member_id = member_id

    async def read(self):
        async with self.connection.transaction():
            cursor = await self.connection.execute(
                """INSERT INTO grief_records (user_id, payload) VALUES (%s, '{}'::jsonb)
                   ON CONFLICT (user_id) DO NOTHING""",
                (self.member_id,),
            )
            cursor = await self.connection.execute(
                "SELECT payload FROM grief_records WHERE user_id=%s",
                (self.member_id,),
            )
            row = await cursor.fetchone()
        if row is None:
            raise HTTPException(503, "Grief Hub data is temporarily unavailable.")
        stored = row[0] or {}
        state = _default_state()
        state.update(stored)
        profile = state.get("profile") or {"track": "A", "subtype": ""}
        state["profile"] = profile
        state["context"] = {**_default_state()["context"], **(state.get("context") or {})}
        state["context"]["track"] = profile.get("track", "A")
        state["context"]["track_name"] = CATALOG["TRACKS"].get(profile.get("track"), CATALOG["TRACKS"]["A"])
        state["chapters"] = [
            {**chapter, "track_application": TRACK_B_APPLICATION[chapter["module"]] if profile.get("track") == "B" else "",
             "track_b_application": TRACK_B_APPLICATION[chapter["module"]]}
            for chapter in chapters()
        ]
        state["vault"] = state.get("vault") or []
        state["vault_count"] = len(state["vault"])
        state["persistence"] = "postgresql"
        state["persisted"] = True
        return state

    async def update(self, mutate):
        async with self.connection.transaction():
            await self.connection.execute(
                """INSERT INTO grief_records (user_id, payload) VALUES (%s, '{}'::jsonb)
                   ON CONFLICT (user_id) DO NOTHING""",
                (self.member_id,),
            )
            cursor = await self.connection.execute(
                "SELECT payload FROM grief_records WHERE user_id=%s FOR UPDATE",
                (self.member_id,),
            )
            row = await cursor.fetchone()
            if row is None:
                raise HTTPException(503, "Grief Hub data is temporarily unavailable.")
            state = row[0] or {}
            state.setdefault("profile", {"track": "A", "subtype": ""})
            state.setdefault("completed", [])
            state.setdefault("assessments", {})
            state.setdefault("logs", [])
            state.setdefault("vault", [])
            state.setdefault("anniversaries", [])
            state.setdefault("context", deepcopy(_default_state()["context"]))
            mutate(state)
            await self.connection.execute(
                "UPDATE grief_records SET payload=%s, updated_at=now() WHERE user_id=%s",
                (Jsonb(state), self.member_id),
            )
        return True


async def _store_for_request(request):
    token = request.cookies.get("aneira_session")
    if not token:
        return None
    async with database_connection(request) as connection:
        member = await identify_member(connection, token)
        if not member:
            return None
        entitlement = await member_entitlement(connection, member[0])
        if not entitlement["active"]:
            return None
        return member[0]


async def _payload(request):
    try:
        value = await request.json()
    except ValueError:
        raise HTTPException(400, "Invalid request.") from None
    if not isinstance(value, dict):
        raise HTTPException(400, "Invalid request.")
    return value


async def _request_id(payload):
    value = payload.get("request_id")
    if value:
        try:
            return str(uuid.UUID(str(value)))
        except (ValueError, TypeError, AttributeError):
            raise HTTPException(422, "Invalid request.") from None
    return str(uuid.uuid4())


def _append_once(items, value):
    item_id = value.get("id") if isinstance(value, dict) else None
    if item_id and any(isinstance(item, dict) and item.get("id") == item_id for item in items):
        return
    items.append(value)


def _json_response(value):
    return JSONResponse(value, headers=NO_STORE)


@router.get("/grief-hub/assets/{name}")
def grief_asset(name: str):
    assets = {
        "approved-home.png": ROOT / "grief_home_ui" / "approved.png",
        "grief_hub.js": ASSETS / "grief_hub.js",
        "grief_session.js": ASSETS / "grief_session.js",
        "grief_hub.css": ASSETS / "grief_hub.css",
    }
    if name not in assets:
        raise HTTPException(404, "Asset not found")
    return FileResponse(assets[name])


@router.get("/api/grief/state")
async def grief_state_route(request: Request):
    member_id = await _store_for_request(request)
    if member_id is None:
        return _json_response(grief_state())
    async with database_connection(request) as connection:
        return _json_response(await PostgresGriefStore(connection, member_id).read())


@router.post("/api/grief/profile")
async def grief_profile_route(request: Request):
    payload = await _payload(request)
    await require_csrf(request, payload.get("csrf_token"))
    profile = TrackSelection.model_validate(payload)
    result = _validate_profile(profile)
    member_id = await _store_for_request(request)
    if member_id is None:
        return _json_response(result)
    async with database_connection(request) as connection:
        store = PostgresGriefStore(connection, member_id)

        def mutate(state):
            state["profile"] = {"track": result["track"], "subtype": result["subtype"]}
            state.setdefault("context", {}).update(
                {"track": result["track"], "track_name": result["label"]}
            )

        await store.update(mutate)
    result["persisted"] = True
    return _json_response(result)


@router.post("/api/grief/chapters")
async def grief_chapter_route(request: Request):
    payload = await _payload(request)
    await require_csrf(request, payload.get("csrf_token"))
    chapter_id = payload.get("chapter_id")
    if not isinstance(chapter_id, str) or not any(c["id"] == chapter_id for c in chapters()):
        raise HTTPException(422, "Unknown chapter")
    member_id = await _store_for_request(request)
    if member_id is None:
        return _json_response({"persisted": False})
    async with database_connection(request) as connection:
        def mutate(state):
            completed = state.setdefault("completed", [])
            if payload.get("completed") and chapter_id not in completed:
                completed.append(chapter_id)
            elif not payload.get("completed"):
                state["completed"] = [item for item in completed if item != chapter_id]
        await PostgresGriefStore(connection, member_id).update(mutate)
    return _json_response({"persisted": True})


@router.get("/api/grief/vault")
async def grief_vault_route(request: Request):
    member_id = await _store_for_request(request)
    if member_id is None:
        return _json_response({"entries": [], "persisted": False})
    async with database_connection(request) as connection:
        state = await PostgresGriefStore(connection, member_id).read()
    return _json_response({"entries": state["vault"], "persisted": True})


@router.delete("/api/grief/vault/{entry_id}")
async def grief_vault_delete_route(entry_id: str, request: Request):
    await require_csrf(request)
    member_id = await _store_for_request(request)
    if member_id is None:
        raise HTTPException(404, "Entry not found")
    async with database_connection(request) as connection:
        def mutate(state):
            before = len(state.get("vault", []))
            state["vault"] = [item for item in state.get("vault", []) if item.get("id") != entry_id]
            if len(state["vault"]) == before:
                raise HTTPException(404, "Entry not found")
        await PostgresGriefStore(connection, member_id).update(mutate)
    return _json_response({"deleted": True, "persisted": True})


@router.post("/api/grief/wave")
async def grief_wave_route(request: Request):
    payload = await _payload(request)
    await require_csrf(request, payload.get("csrf_token"))
    member_id = await _store_for_request(request)
    if member_id is None:
        raise HTTPException(401, "Sign in to save Grief Hub activity.")
    event_id = await _request_id(payload)
    event = {"id": event_id, "exercise_id": "wave", "action": "completed", "created": __import__("time").time()}
    async with database_connection(request) as connection:
        await PostgresGriefStore(connection, member_id).update(
            lambda state: _append_once(state.setdefault("logs", []), event)
        )
    return _json_response({
        "id": event_id, "source": "guided reset", "persisted": True,
        "anchor": "Name the surface supporting your feet, loosen your shoulders, and take one slower exhale. Choose the next immediate task when you are ready.",
    })


@router.post("/api/grief/exercises")
async def grief_exercise_route(request: Request):
    payload = await _payload(request)
    await require_csrf(request, payload.get("csrf_token"))
    member_id = await _store_for_request(request)
    if member_id is None:
        raise HTTPException(401, "Sign in to save Grief Hub activity.")
    exercise_id, action = payload.get("exercise_id"), payload.get("action", "save")
    exercise = next((item for item in CATALOG["EXERCISES"] if item["id"] == exercise_id), None)
    values = payload.get("values")
    if not exercise or not isinstance(values, dict):
        raise HTTPException(422, "Invalid exercise.")
    if exercise_id == "oscillation" and not str(values.get("restoration_action", "")).strip():
        raise HTTPException(422, "Add a restoration action")
    if exercise_id == "letter" and action != "delete" and not str(values.get("draft", "")).strip():
        raise HTTPException(422, "Write your letter first")
    if exercise_id == "affirmation" and (not values.get("source_log_id") or not str(values.get("core_truth", "")).strip()):
        raise HTTPException(422, "Choose an exercise and enter a core truth")
    event_id = await _request_id(payload)
    import time
    created = time.time()
    action_name = {"delete": "ritual_delete", "extract": "extracted", "lock": "locked"}.get(action, "completed")
    event = {"id": event_id, "exercise_id": exercise_id, "action": action_name, "created": created}
    anniversary = None
    if exercise_id == "anniversary":
        try:
            event_date = date.fromisoformat(values.get("date", ""))
        except (TypeError, ValueError):
            raise HTTPException(422, "Enter a valid date") from None
        anniversary = {
            "event": values.get("event", ""), "date": values["date"],
            "replacement": values.get("replacement", ""),
            "days_until": (event_date - date.today()).days,
        }
    locked = (
        {"id": event_id, "created": created, "recipient_or_subject": values.get("recipient_or_subject", ""), "draft": values.get("draft", "")}
        if exercise_id == "letter" and action == "lock" else None
    )
    async with database_connection(request) as connection:
        def mutate(state):
            _append_once(state.setdefault("logs", []), event)
            if locked:
                _append_once(state.setdefault("vault", []), locked)
            if anniversary:
                _append_once(state.setdefault("anniversaries", []), anniversary)
            if exercise_id == "oscillation":
                state.setdefault("context", {})["mode"] = values.get("mode", "unknown")
        await PostgresGriefStore(connection, member_id).update(mutate)
    truth = str(values.get("core_truth", "")).strip()
    extracted = str(values.get("draft", "")).strip().split("\n")[0][:300] if exercise_id == "letter" and action == "extract" else None
    affirmation = None
    if exercise_id == "affirmation":
        affirmation = truth if truth.lower().startswith("i ") else "I can recognize " + truth[0].lower() + truth[1:]
    return _json_response({
        "id": event_id, "deleted": action == "delete", "locked": bool(locked),
        "affirmation": affirmation or extracted, "persisted": True,
    })


@router.post("/api/grief/assessments")
async def grief_assessment_route(request: Request):
    payload = await _payload(request)
    await require_csrf(request, payload.get("csrf_token"))
    member_id = await _store_for_request(request)
    if member_id is None:
        raise HTTPException(401, "Sign in to save Grief Hub activity.")
    instrument = payload.get("instrument")
    assessment = CATALOG["ASSESSMENTS"].get(instrument)
    answers = payload.get("answers")
    if not assessment or not isinstance(answers, list) or len(answers) != len(assessment["items"]) or any(type(value) is not int or value < 0 or value > 4 for value in answers):
        raise HTTPException(422, "Each answer must be 0–4")
    months = payload.get("months_since_death")
    if instrument == "redflag" and (type(months) not in (int, float) or months < 0 or months > 1200):
        raise HTTPException(422, "Enter months since the death")
    score = sum(answers)
    async with database_connection(request) as connection:
        store = PostgresGriefStore(connection, member_id)
        current = await store.read()
        previous = current.get("assessments", {}).get(instrument)
        baseline = previous.get("baseline", previous.get("latest", score)) if previous else score
        alert = bool(payload.get("safety_concern") or (
            instrument == "redflag" and months >= 12 and score >= 22 and answers[7] >= 3
        ))
        notice = (
            "You indicated a current safety concern. If you may act on thoughts of self-harm or are in immediate danger, call 911 in the U.S. or your local emergency number. You can call or text 988 in the U.S. for immediate crisis support."
            if payload.get("safety_concern") else
            "Your responses show substantial persistent grief-related disruption. Contact a licensed mental health professional for an evaluation. If you are in immediate danger, call 911; in the U.S. you can call or text 988."
            if alert else ""
        )
        dimensions = {}
        if instrument == "oscillation":
            loss, avoidance = sum(answers[:3]), sum(answers[3:])
            dimensions["pattern"] = "rumination_lock" if loss >= 9 and loss > avoidance + 2 else "avoidance_lock" if avoidance >= 9 and avoidance > loss + 2 else "mixed_or_balanced"
        latest = {
            "latest": score, "previous": previous.get("latest") if previous else None,
            "delta": score - previous["latest"] if previous else None,
            "baseline": baseline, "redflag": alert,
        }
        await store.update(lambda state: state.setdefault("assessments", {}).update({instrument: latest}))
    return _json_response({
        "score": score, "maximum": len(answers) * 4, "baseline": baseline,
        "delta_from_baseline": score - baseline, "dimensions": dimensions,
        "alert": alert, "notice": notice, "persisted": True,
    })
