"""Independent authenticated Daily Check-In endpoints and exact script routes."""
from pathlib import Path
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from database import database_connection, require_member, require_csrf, csrf_token
from daily_checkin_contract import local_context, validate_submission, CheckInValidationError
from daily_checkin_crypto import CheckInCrypto, EncryptionUnavailable
from daily_checkin_intelligence import compose_daily, IntelligenceUnavailable
from daily_checkin_gemini import GeminiDailyProvider
from daily_checkin_store import (fetch_record, fetch_home_record, checkin_streak,
                                 read_response, home_response, save_record, RevisionConflict)

router = APIRouter()
ROOT = Path(__file__).parent
CHECKIN = "/api/private-dashboard/universal-checkin"
HOME = "/api/private-dashboard/daily-affirmation-context"


@router.get("/assets/js/daily-check-in.js", include_in_schema=False)
def checkin_script():
    return FileResponse(ROOT / "assets" / "js" / "daily-check-in.js", media_type="application/javascript")


@router.get("/assets/js/member-home-checkin.js", include_in_schema=False)
def member_home_script():
    return FileResponse(ROOT / "assets" / "js" / "member-home-checkin.js", media_type="application/javascript")


def _session_required(request):
    if not request.cookies.get("aneira_session"):
        raise HTTPException(401, "Sign in to continue.")


def _ready(request):
    if not getattr(request.app.state, "daily_checkin_ready", False):
        raise HTTPException(503, "Daily Check-In is temporarily unavailable.")


def _json(data):
    return JSONResponse(data, headers={"Cache-Control": "no-store"})


def _http_error(status, detail):
    return HTTPException(status, detail, headers={"Cache-Control": "no-store"})


def _validation_error(exc):
    return _http_error(422, str(exc))


def _csrf_for_get(request, response):
    if not request.cookies.get("aneira_csrf"):
        scheme = request.headers.get("x-forwarded-proto", request.url.scheme).split(",", 1)[0].strip()
        response.set_cookie("aneira_csrf", csrf_token(), httponly=False, secure=scheme == "https",
                            samesite="lax", max_age=3600, path="/")
    return response


def _local_context(request):
    try:
        return local_context(request.query_params.get("local_date"), request.query_params.get("timezone"))
    except CheckInValidationError as exc:
        raise _validation_error(exc) from None


@router.get(CHECKIN)
async def load_checkin(request: Request):
    _session_required(request)
    try:
        async with database_connection(request) as connection:
            member_id = (await require_member(request, connection, entitlement=True))[0]
            _ready(request)
            day, timezone = _local_context(request)
            row = await fetch_record(connection, member_id, day)
            streak = await checkin_streak(connection, member_id, day)
            response = _json(read_response(row, day, timezone, streak))
        return _csrf_for_get(request, response)
    except EncryptionUnavailable:
        raise _http_error(503, "Daily Check-In data is temporarily unavailable.") from None


@router.get(HOME)
async def load_affirmation_context(request: Request):
    _session_required(request)
    try:
        async with database_connection(request) as connection:
            member_id = (await require_member(request, connection, entitlement=True))[0]
            _ready(request)
            day, _ = _local_context(request)
            row = await fetch_home_record(connection, member_id, day)
            streak = await checkin_streak(connection, member_id, day)
            return _json(home_response(row, day, streak))
    except EncryptionUnavailable:
        raise _http_error(503, "Daily I AM Affirmation is temporarily unavailable.") from None


@router.post(CHECKIN)
async def submit_checkin(request: Request):
    _session_required(request)
    try:
        # Authenticate before processing the request body or contacting Gemini.
        async with database_connection(request) as connection:
            member_id = (await require_member(request, connection, entitlement=True))[0]
            _ready(request)
            await require_csrf(request)
            try:
                payload = await request.json()
                day, timezone, submission_id, requested_revision, data = validate_submission(payload)
            except CheckInValidationError as exc:
                raise _validation_error(exc) from None
            except (ValueError, UnicodeError):
                raise _http_error(422, "Invalid check-in submission.") from None
            row = await fetch_record(connection, member_id, day)
            if row is not None and str(row["submission_id"]) == submission_id:
                streak = await checkin_streak(connection, member_id, day)
                return _json(read_response(row, day, timezone, streak))
            revision = row["revision"] if row else 0
            if requested_revision is not None and requested_revision != revision:
                raise RevisionConflict
        # The first database connection and all its transaction scopes are closed
        # before any external intelligence call.
        crypto = CheckInCrypto.configured()
        outputs = await compose_daily(data, GeminiDailyProvider())
        async with database_connection(request) as connection:
            async with connection.transaction():
                verified_member = (await require_member(request, connection, entitlement=True))[0]
                if verified_member != member_id:
                    raise _http_error(401, "Sign in to continue.")
                saved = await save_record(connection, verified_member, day, timezone, submission_id,
                                          revision, data, outputs, crypto)
                streak = await checkin_streak(connection, verified_member, day)
                result = read_response(saved, day, timezone, streak, crypto)
            return _json(result)
    except RevisionConflict:
        raise _http_error(409, "Today's check-in changed. Refresh or retry to update it.") from None
    except (EncryptionUnavailable, IntelligenceUnavailable):
        raise _http_error(503, "Personalized check-in intelligence is temporarily unavailable. Please retry.") from None
