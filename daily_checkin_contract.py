"""The independent Daily Check-In form contract."""
from datetime import date
from math import isfinite
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

FEELINGS = (
    "Happy", "Calm", "Peaceful", "Hopeful", "Motivated", "Grateful", "Proud",
    "Inspired", "Curious", "Relaxed", "Loved", "Optimistic", "Anxious",
    "Overwhelmed", "Sad", "Irritable", "Tired", "Stressed", "Frustrated",
    "Lonely", "Uncertain", "Restless", "Disconnected", "Disappointed",
    "Nervous", "Exhausted", "Conflicted", "Angry", "Numb",
)
FOCUS = (
    "Work", "Relationships", "Health", "Finances", "Rest", "Self-Care",
    "Family", "Personal Growth", "Education", "Career", "Goals", "Home",
    "Organization", "Creativity", "Spirituality", "Healing", "Social Life",
    "Boundaries", "Productivity", "Business",
)
SLEEP_QUALITY = ("Poor", "Fair", "Good", "Excellent")
SLIDERS = ("energy", "stress", "mental_clarity", "physical_well_being")
TEXT_FIELDS = ("specific_focus", "looking_forward")
INPUT_FIELDS = ("feelings", "focus", *SLIDERS, "sleep_hours", "sleep_quality", *TEXT_FIELDS)


class CheckInValidationError(ValueError):
    pass


def local_context(local_date, timezone):
    try:
        if not isinstance(local_date, str) or len(local_date) != 10:
            raise ValueError
        day = date.fromisoformat(local_date)
        if day.isoformat() != local_date or not isinstance(timezone, str):
            raise ValueError
        ZoneInfo(timezone)
        return day, timezone
    except (ValueError, TypeError, ZoneInfoNotFoundError, OSError):
        raise CheckInValidationError("A valid local date and timezone are required.") from None


def _chips(value, allowed, field):
    if not isinstance(value, list) or any(not isinstance(item, str) or item not in allowed for item in value):
        raise CheckInValidationError(f"Invalid {field} selection.")
    return list(dict.fromkeys(value))


def validate_submission(payload):
    if not isinstance(payload, dict):
        raise CheckInValidationError("A check-in object is required.")
    if set(payload) - set(INPUT_FIELDS) - {"local_date", "timezone", "submission_id", "expected_revision"}:
        raise CheckInValidationError("Unexpected check-in field.")
    day, timezone = local_context(payload.get("local_date"), payload.get("timezone"))
    try:
        supplied_id = payload.get("submission_id")
        submission_id = str(UUID(supplied_id)) if supplied_id is not None else str(uuid4())
    except (ValueError, TypeError, AttributeError):
        raise CheckInValidationError("Invalid submission identifier.") from None
    revision = payload.get("expected_revision")
    if revision is not None and (type(revision) is not int or revision < 0):
        raise CheckInValidationError("Invalid check-in revision.")
    data = {
        "feelings": _chips(payload.get("feelings", []), FEELINGS, "feelings"),
        "focus": _chips(payload.get("focus", []), FOCUS, "focus"),
    }
    for field in SLIDERS:
        v = payload.get(field)
        if v is not None and (type(v) is not int or not 1 <= v <= 10):
            raise CheckInValidationError(f"Invalid {field} score.")
        data[field] = v
    sleep = payload.get("sleep_hours")
    if sleep is not None:
        if type(sleep) not in (int, float) or not 0 <= sleep <= 24 or not isfinite(sleep):
            raise CheckInValidationError("Invalid hours of sleep.")
        sleep = float(sleep)
    data["sleep_hours"] = sleep
    quality = payload.get("sleep_quality")
    if quality is not None and quality not in SLEEP_QUALITY:
        raise CheckInValidationError("Invalid sleep quality.")
    data["sleep_quality"] = quality
    for field in TEXT_FIELDS:
        value = payload.get(field)
        if value is not None and not isinstance(value, str):
            raise CheckInValidationError(f"Invalid {field} value.")
        data[field] = value  # No trimming, filtering, normalization, or vocabulary restrictions.
    if all(v is None or v == "" or v == [] for v in data.values()):
        raise CheckInValidationError("Complete at least one check-in input.")
    return day, timezone, submission_id, revision, data
