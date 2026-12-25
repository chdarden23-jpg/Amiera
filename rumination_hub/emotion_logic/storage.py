"""SQLite persistence scoped to an individual browser's history key."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def _connect() -> sqlite3.Connection:
    path = Path(os.environ.get("ANEIRA_EMOTION_LOGIC_DB", "~/.aneira/emotion_logic.sqlite3")).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)
    os.close(fd)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """CREATE TABLE IF NOT EXISTS emotion_logic_turns (
            id INTEGER PRIMARY KEY,
            owner TEXT NOT NULL,
            message TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    return connection


def _owner(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def save_turn(key: str, message: str, result: dict) -> int:
    with closing(_connect()) as connection, connection:
        cursor = connection.execute(
            "INSERT INTO emotion_logic_turns (owner, message, result) VALUES (?, ?, ?)",
            (_owner(key), message, json.dumps(result)),
        )
        return cursor.lastrowid


def list_turns(key: str) -> list[dict]:
    with closing(_connect()) as connection:
        rows = connection.execute(
            "SELECT id, message, result, created_at FROM emotion_logic_turns WHERE owner = ? ORDER BY id DESC",
            (_owner(key),),
        ).fetchall()
    return [
        {"id": row["id"], "message": row["message"], "result": json.loads(row["result"]), "created_at": row["created_at"]}
        for row in rows
    ]


def delete_turn(key: str, record_id: int) -> bool:
    with closing(_connect()) as connection, connection:
        cursor = connection.execute(
            "DELETE FROM emotion_logic_turns WHERE owner = ? AND id = ?", (_owner(key), record_id)
        )
        return cursor.rowcount > 0
