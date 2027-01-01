"""Member-scoped persistence and shared local-calendar streak helper."""
from datetime import timedelta
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from daily_checkin_contract import SLIDERS
from daily_checkin_crypto import CheckInCrypto


class RevisionConflict(RuntimeError):
    pass


def consecutive_streak(days, today):
    dates = set(days)
    if today in dates:
        current = today
    elif today - timedelta(days=1) in dates:
        current = today - timedelta(days=1)
    else:
        return 0
    count = 0
    while current in dates:
        count += 1
        current -= timedelta(days=1)
    return count


async def checkin_streak(connection, member_id, today):
    cursor = await connection.execute(
        """SELECT checkin_date FROM aneira_daily_checkins
           WHERE member_id=%s AND checkin_date<=%s""", (member_id, today))
    return consecutive_streak([row[0] for row in await cursor.fetchall()], today)


async def fetch_record(connection, member_id, day):
    async with connection.cursor(row_factory=dict_row) as cursor:
        await cursor.execute(
            """SELECT checkin_date, timezone, feelings, focus, energy, stress, mental_clarity,
                      physical_well_being, sleep_hours, sleep_quality, specific_focus_ciphertext,
                      looking_forward_ciphertext, mirror_ciphertext, affirmation_ciphertext,
                      revision, submission_id
               FROM aneira_daily_checkins WHERE member_id=%s AND checkin_date=%s""",
            (member_id, day))
        return await cursor.fetchone()


async def fetch_home_record(connection, member_id, day):
    async with connection.cursor(row_factory=dict_row) as cursor:
        await cursor.execute(
            """SELECT checkin_date, timezone, affirmation_ciphertext
               FROM aneira_daily_checkins WHERE member_id=%s AND checkin_date=%s""",
            (member_id, day))
        return await cursor.fetchone()


def read_response(row, day, timezone, streak, crypto=None):
    result = {"checkin_date": day.isoformat(), "timezone": timezone,
              "today_exists": row is not None, "revision": 0,
              "checkin": None, "mirror_text": None, "affirmation_text": None,
              "checkin_streak": streak}
    if row is not None:
        crypto = crypto or CheckInCrypto.configured()
        result.update(timezone=row["timezone"], revision=row["revision"], checkin={
            "feelings": row["feelings"], "focus": row["focus"],
            **{name: row[name] for name in SLIDERS},
            "sleep_hours": float(row["sleep_hours"]) if row["sleep_hours"] is not None else None,
            "sleep_quality": row["sleep_quality"],
            "specific_focus": crypto.decrypt(row["specific_focus_ciphertext"]),
            "looking_forward": crypto.decrypt(row["looking_forward_ciphertext"]),
        }, mirror_text=crypto.decrypt(row["mirror_ciphertext"]),
            affirmation_text=crypto.decrypt(row["affirmation_ciphertext"]))
    return result


def home_response(row, day, streak, crypto=None):
    return {"checkin_date": day.isoformat(), "today_exists": row is not None,
            "affirmation_text": (crypto or CheckInCrypto.configured()).decrypt(row["affirmation_ciphertext"])
                if row is not None else None,
            "checkin_streak": streak}


async def save_record(connection, member_id, day, timezone, submission_id, expected_revision, data, outputs, crypto):
    """Single atomic member/date write; caller holds a short transaction only."""
    row = await fetch_record(connection, member_id, day)
    if row is not None and str(row["submission_id"]) == submission_id:
        return row
    current_revision = row["revision"] if row else 0
    if current_revision != expected_revision:
        raise RevisionConflict
    values = (
        timezone, Jsonb(data["feelings"]), Jsonb(data["focus"]),
        *(data[name] for name in SLIDERS),
        data["sleep_hours"], data["sleep_quality"],
        crypto.encrypt(data["specific_focus"]), crypto.encrypt(data["looking_forward"]),
        crypto.encrypt(outputs["mirror_text"]), crypto.encrypt(outputs["affirmation_text"]),
        submission_id,
    )
    if row is None:
        cursor = await connection.execute(
            """INSERT INTO aneira_daily_checkins
               (member_id,checkin_date,timezone,feelings,focus,energy,stress,mental_clarity,physical_well_being,
                sleep_hours,sleep_quality,specific_focus_ciphertext,looking_forward_ciphertext,mirror_ciphertext,
                affirmation_ciphertext,submission_id,revision)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)
               ON CONFLICT (member_id,checkin_date) DO NOTHING RETURNING revision""",
            (member_id, day, *values))
    else:
        cursor = await connection.execute(
            """UPDATE aneira_daily_checkins SET timezone=%s,feelings=%s,focus=%s,energy=%s,stress=%s,
               mental_clarity=%s,physical_well_being=%s,sleep_hours=%s,sleep_quality=%s,
               specific_focus_ciphertext=%s,looking_forward_ciphertext=%s,mirror_ciphertext=%s,
               affirmation_ciphertext=%s,submission_id=%s,revision=revision+1,updated_at=now()
               WHERE member_id=%s AND checkin_date=%s AND revision=%s RETURNING revision""",
            (*values, member_id, day, expected_revision))
    if not await cursor.fetchone():
        latest = await fetch_record(connection, member_id, day)
        if latest is not None and str(latest["submission_id"]) == submission_id:
            return latest
        raise RevisionConflict
    return await fetch_record(connection, member_id, day)
