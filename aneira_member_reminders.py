"""Opt-in, account-scoped reminders using the existing ANEIRA SMTP configuration."""
from __future__ import annotations

import logging
import os
import re
import smtplib
import sqlite3
import ssl
import threading
from collections.abc import Mapping
from contextlib import contextmanager
from datetime import datetime, time, timedelta, timezone
from email.message import EmailMessage
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

KINDS = ("daily_check_in", "daily_routine", "goal_follow_up")
DEFAULT = {"enabled": False, "time": "09:00", "frequency": "daily"}
log = logging.getLogger(__name__)

DDL = (
    "CREATE TABLE IF NOT EXISTS aneira_member_reminder_zones("
    "user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, zone TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS aneira_member_reminder_schedule("
    "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, "
    "kind TEXT NOT NULL, enabled INTEGER NOT NULL, local_time TEXT NOT NULL, frequency TEXT NOT NULL, "
    "next_due INTEGER, last_local_day TEXT, PRIMARY KEY(user_id,kind))",
    "CREATE INDEX IF NOT EXISTS member_reminders_due ON aneira_member_reminder_schedule(enabled, next_due)",
)


def smtp_settings():
    names = ("HOST", "USER", "PASSWORD", "FROM")
    settings = [os.environ.get("ANEIRA_SMTP_" + key, "").strip() for key in names]
    if not all(settings) or not email_address(settings[3]):
        return None
    try:
        port = int(os.environ.get("ANEIRA_SMTP_PORT", "465"))
    except ValueError:
        return None
    return (*settings, port) if 1 <= port <= 65535 else None


def email_address(value):
    return isinstance(value, str) and len(value) <= 254 and bool(
        re.fullmatch(r"[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+", value)
    )


class Reminder(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool
    time: str = Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")
    frequency: Literal["daily", "weekdays", "weekly"]


class Update(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timezone: str | None = Field(default=None, min_length=1, max_length=100)
    daily_check_in: Reminder | None = None
    daily_routine: Reminder | None = None
    goal_follow_up: Reminder | None = None

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value):
        if value is not None:
            try:
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, ValueError):
                raise ValueError("Use a valid IANA timezone, such as America/New_York.") from None
        return value


def next_due(after, zone, clock, frequency, *, skip_day=None):
    current = datetime.fromtimestamp(after, timezone.utc).astimezone(zone).date()
    local_time = time.fromisoformat(clock)
    for offset in range(8):
        day = current + timedelta(days=offset)
        if day.isoformat() == skip_day:
            continue
        if frequency == "weekdays" and day.weekday() >= 5:
            continue
        if frequency == "weekly" and day.weekday() != 0:
            continue
        # Fall-back uses the first occurrence. Spring-forward advances by the clock gap.
        due = int(datetime.combine(day, local_time, zone).timestamp())
        if due > after:
            return due
    raise RuntimeError("Could not calculate a reminder due time.")


def send_email(settings, address):
    host, user, password, sender, port = settings
    message = EmailMessage()
    message["To"] = address
    message["From"] = sender
    message["Subject"] = "Your ANEIRA reminder"
    message.set_content(
        "You asked for a reminder from ANEIRA. Sign in to open your account: "
        "https://aneiraapp.com/my-account\n\n"
        "To turn reminders off, open Notifications & Reminders in My Account."
    )
    with smtplib.SMTP_SSL(host, port, timeout=8, context=ssl.create_default_context()) as smtp:
        smtp.login(user, password)
        if smtp.send_message(message):
            raise smtplib.SMTPException("Recipient refused")


class Store:
    def __init__(self, connect, configured=smtp_settings, sender=send_email):
        self.connect, self.configured, self.sender = connect, configured, sender

    @contextmanager
    def _db(self):
        db = self.connect()
        try:
            with db:
                yield db
        finally:
            if isinstance(db, sqlite3.Connection):
                db.close()

    def initialize(self):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            for statement in DDL:
                db.execute(statement)

    @staticmethod
    def _state(db, uid):
        zone = db.execute("SELECT zone FROM aneira_member_reminder_zones WHERE user_id=?", (uid,)).fetchone()
        rows = db.execute(
            "SELECT kind,enabled,local_time,frequency,last_local_day FROM "
            "aneira_member_reminder_schedule WHERE user_id=?", (uid,)
        )
        return zone["zone"] if zone else "UTC", {row["kind"]: row for row in rows}

    def read(self, uid):
        with self._db() as db:
            zone, rows = self._state(db, uid)
        result = {"timezone": zone, "delivery_available": self.configured() is not None}
        for kind in KINDS:
            row = rows.get(kind)
            result[kind] = (
                {"enabled": bool(row["enabled"]), "time": row["local_time"], "frequency": row["frequency"]}
                if row else DEFAULT.copy()
            )
        return result

    def update(self, uid, values, *, now):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            old_zone, prior = self._state(db, uid)
            zone = values.get("timezone", old_zone)
            if zone != old_zone:
                db.execute(
                    "INSERT INTO aneira_member_reminder_zones(user_id,zone) VALUES(?,?) "
                    "ON CONFLICT(user_id) DO UPDATE SET zone=excluded.zone", (uid, zone)
                )
            for kind in KINDS:
                new = values.get(kind)
                old = prior.get(kind)
                if not new and old and old_zone != zone:
                    new = {"enabled": bool(old["enabled"]), "time": old["local_time"], "frequency": old["frequency"]}
                if not new:
                    continue
                if (
                    new["enabled"] and not (old and old["enabled"])
                    and self.configured() is None
                ):
                    raise HTTPException(503, "Reminder delivery is not configured.")
                last = old["last_local_day"] if old is not None else None
                due = next_due(now, ZoneInfo(zone), new["time"], new["frequency"], skip_day=last) if new["enabled"] else None
                db.execute(
                    "INSERT INTO aneira_member_reminder_schedule"
                    "(user_id,kind,enabled,local_time,frequency,next_due) VALUES(?,?,?,?,?,?) "
                    "ON CONFLICT(user_id,kind) DO UPDATE SET enabled=excluded.enabled, local_time=excluded.local_time, "
                    "frequency=excluded.frequency, next_due=excluded.next_due",
                    (uid, kind, int(new["enabled"]), new["time"], new["frequency"], due)
                )
        return self.read(uid)

    def deliver_due(self, now):
        settings = self.configured()
        if settings is None:
            return 0
        with self._db() as db:
            due_rows = db.execute(
                "SELECT s.user_id,s.kind,s.next_due FROM aneira_member_reminder_schedule s "
                "JOIN users u ON u.id=s.user_id WHERE s.enabled=1 AND s.next_due<=? AND u.disabled=0 "
                "ORDER BY s.next_due,s.user_id,s.kind LIMIT 20", (int(now),)
            ).fetchall()
        sent = 0
        for due in due_rows:
            claimed = self._claim(due, now)
            if claimed:
                try:
                    self.sender(settings, claimed)
                    sent += 1
                except (OSError, ValueError, smtplib.SMTPException) as exc:
                    # Do not log the message, address, credentials, or server response.
                    # SMTP accept-then-disconnect is ambiguous; never duplicate on retry.
                    log.warning("Member reminder could not be delivered (%s)", type(exc).__name__)
        return sent

    def _claim(self, due, now):
        uid, kind, original_due = due["user_id"], due["kind"], due["next_due"]
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT s.*,u.email,COALESCE(z.zone,'UTC') AS zone FROM aneira_member_reminder_schedule s "
                "JOIN users u ON u.id=s.user_id LEFT JOIN aneira_member_reminder_zones z ON z.user_id=s.user_id "
                "WHERE s.user_id=? AND s.kind=? AND s.enabled=1 AND s.next_due=? AND u.disabled=0",
                (uid, kind, original_due),
            ).fetchone()
            if not row:
                return None
            zone = ZoneInfo(row["zone"])
            day = datetime.fromtimestamp(original_due, timezone.utc).astimezone(zone).date().isoformat()
            allowed = (now - original_due <= 7200 and row["last_local_day"] != day and email_address(row["email"]))
            nxt = next_due(now, zone, row["local_time"], row["frequency"], skip_day=day)
            claimed = db.execute(
                "UPDATE aneira_member_reminder_schedule SET next_due=?,last_local_day=? "
                "WHERE user_id=? AND kind=? AND enabled=1 AND next_due=?",
                (nxt, day if allowed else row["last_local_day"], uid, kind, original_due)
            ).rowcount
            return row["email"] if allowed and claimed == 1 else None


def _user_id(viewer):
    uid = viewer.get("id") if isinstance(viewer, Mapping) else viewer
    if type(uid) is not int:
        raise HTTPException(401, "Sign in required.")
    return uid


def install_reminders(router, member, origin, *, app=None, store=None):
    """Install routes; pass the FastAPI app for managed background lifecycle."""
    if store is None:
        import storage
        store = Store(storage.connect)
    app = router if app is None else app
    stop = threading.Event()
    worker_thread = None

    def run_worker():
        while not stop.is_set():
            try:
                store.deliver_due(datetime.now(timezone.utc).timestamp())
            except Exception as exc:
                log.warning("Member reminder worker paused until next poll (%s)", type(exc).__name__)
            stop.wait(30)

    def start():
        nonlocal worker_thread
        store.initialize()
        if store.configured() is None:
            return
        stop.clear()
        worker_thread = threading.Thread(target=run_worker, name="aneira-member-reminders", daemon=True)
        worker_thread.start()

    def end():
        stop.set()
        if worker_thread is not None:
            worker_thread.join(timeout=9)

    lifecycle_router = getattr(app, "router", app)
    lifecycle_router.add_event_handler("startup", start)
    lifecycle_router.add_event_handler("shutdown", end)

    @router.get("/api/member-account/reminders")
    def read(response: Response, viewer=Depends(member)):
        response.headers["Cache-Control"] = "private, no-store"
        return store.read(_user_id(viewer))

    @router.patch("/api/member-account/reminders")
    def update(payload: Update, request: Request, response: Response, viewer=Depends(member)):
        origin(request)
        response.headers["Cache-Control"] = "private, no-store"
        changes = payload.model_dump(exclude_unset=True)
        if any(value is None for value in changes.values()):
            raise HTTPException(422, "Reminder settings cannot be null.")
        return store.update(_user_id(viewer), changes, now=datetime.now(timezone.utc).timestamp())
