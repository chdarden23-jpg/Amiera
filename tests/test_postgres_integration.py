"""Real PostgreSQL integration test using only synthetic SQLite fixture data."""
from __future__ import annotations
import os
import sqlite3
import uuid
from pathlib import Path

import pytest

from migration import migrate, snapshot


@pytest.mark.skipif(not os.getenv("ANEIRA_CI_POSTGRES_DSN"), reason="Requires disposable test PostgreSQL")
def test_snapshot_and_pg_reconciliation_roundtrip(tmp_path):
    main = tmp_path / "main.sqlite3"
    education = tmp_path / "education.sqlite3"
    with sqlite3.connect(main) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL, created REAL NOT NULL);
            CREATE TABLE records (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                kind TEXT NOT NULL, item_key TEXT NOT NULL,
                payload BLOB NOT NULL, updated REAL NOT NULL,
                UNIQUE(user_id,kind,item_key));
            CREATE INDEX records_owner ON records(user_id, kind);
        """)
        conn.execute("INSERT INTO users VALUES (1,?,?,?)", ("sample@example.invalid","hash-not-real",1712345678.25))
        conn.execute("INSERT INTO records VALUES (1,?,?,?,?,?)",
                     (1,"journal","fixture",sqlite3.Binary(bytes([0,255,1,2,3])),1712345680.5))
    with sqlite3.connect(education) as conn:
        conn.execute("""CREATE TABLE chapters (
            id INTEGER PRIMARY KEY, chapter TEXT NOT NULL,
            completion DATETIME NOT NULL)""")
        conn.execute("INSERT INTO chapters VALUES (1,?,?)",
                     ("synthetic","2026-12-14 01:02:03"))
    bmain = tmp_path / "main_backup.sqlite3"
    bedu = tmp_path / "education_backup.sqlite3"
    snapshot.snapshot(main, bmain)
    snapshot.snapshot(education, bedu)
    report = migrate.inspect_both(bmain, bedu)
    assert report["main"]["tables"]["users"]["count"] == 1
    assert report["main"]["tables"]["records"]["count"] == 1
    assert report["education"]["tables"]["chapters"]["count"] == 1
    assert report["main"]["tables"]["records"]["digest"]
    import psycopg
    schema = "aneira_ci_" + uuid.uuid4().hex[:12]
    dsn = os.environ["ANEIRA_CI_POSTGRES_DSN"]
    verification = migrate.copy_to_pg(report, bmain, bedu, dsn, schema, create_schema=True)
    assert len(verification) == 3
    assert all(v["digest_match"] for v in verification.values())
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT payload FROM "'+schema+'".records WHERE id=1')
            assert bytes(cur.fetchone()[0]) == bytes([0,255,1,2,3])
            cur.execute('SELECT count(*) FROM "'+schema+'".chapters')
            assert cur.fetchone()[0] == 1
    with pytest.raises(ValueError, match="already exists|already has"):
        migrate.copy_to_pg(report,bmain,bedu,dsn,schema,create_schema=True)
