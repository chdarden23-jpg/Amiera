"""PostgreSQL compatibility boundary for ANEIRA's legacy SQLite transaction API.

Opt-in only: ANEIRA_DB_BACKEND=postgres. No source-file or member-data changes.
PostgreSQL storage preserves epoch REAL, encrypted BYTEA, and legacy integer flags.
"""
from __future__ import annotations

import os
import re
import threading

# Import only inside the PostgreSQL path so SQLite remains the default.

_SERIAL_TABLES = frozenset({
    "users", "records", "aneira_organizations", "aneira_corporate_inquiries",
    "org_v2_accounts", "org_v2_assignments", "org_v2_inquiries",
    "breathing_session_logs", "sleep_custom_mixes", "sleep_sessions",
    "disengagement_sessions",
})

class LegacyRow:
    """Supports sqlite3.Row's indexed and named lookup and dict(row)."""
    __slots__ = ("_columns", "_values", "_named")
    def __init__(self, columns, values):
        self._columns = tuple(columns)
        self._values = tuple(values)
        self._named = dict(zip(self._columns, self._values))
    def __getitem__(self, key):
        return self._values[key] if isinstance(key, (int, slice)) else self._named[key]
    def keys(self):
        return list(self._columns)
    def __iter__(self):
        return iter(self._values)
    def __len__(self):
        return len(self._values)


def _replace_placeholders(sql):
    """Translate qmark placeholders, never touching quoted strings/comments."""
    result = []
    quote = None
    i = 0
    while i < len(sql):
        ch = sql[i]
        if quote:
            result.append('%%' if ch == '%' else ch)
            if ch == quote:
                if i + 1 < len(sql) and sql[i + 1] == quote:
                    result.append(sql[i + 1]); i += 1
                else:
                    quote = None
        elif ch in ("'", '"'):
            quote = ch
            result.append(ch)
        elif ch == '-' and i + 1 < len(sql) and sql[i + 1] == '-':
            j = sql.find('\n', i)
            if j == -1: return ''.join(result) + sql[i:]
            result.append(sql[i:j]); i = j - 1
        elif ch == '%':
            result.append('%%')  # psycopg param-style parser requires escaped literal percent
        elif ch == '?':
            result.append('%s')
        else:
            result.append(ch)
        i += 1
    return ''.join(result)


def _split_script(script):
    """Split semicolons outside SQL string literals and comments."""
    buf = []
    quote = None
    i = 0
    while i < len(script):
        ch = script[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                if i + 1 < len(script) and script[i + 1] == quote:
                    buf.append(script[i + 1]); i += 1
                else:
                    quote = None
        elif ch in ("'", '"'):
            quote = ch;buf.append(ch)
        elif ch == '-' and i + 1 < len(script) and script[i + 1] == '-':
            j = script.find('\n', i)
            if j == -1: buf.append(script[i:]); break
            buf.append(script[i:j]);i = j - 1
        elif ch == ';':
            part = ''.join(buf).strip()
            if part: yield part
            buf = []
        else: buf.append(ch)
        i += 1
    part = ''.join(buf).strip()
    if part: yield part


def convert_ddl(sql):
    """Legacy DDL translation. No schema is modified until explicitly executed."""
    sql = re.sub(r'\bAUTOINCREMENT\b', '', sql, flags=re.I)
    sql = re.sub(r'(?i)\bid\s+INTEGER\s+PRIMARY\s+KEY\b', 'id BIGSERIAL PRIMARY KEY', sql)
    sql = re.sub(r'(?i)\bBLOB\b', 'BYTEA', sql)
    sql = re.sub(r'(?i)\bREAL\b', 'DOUBLE PRECISION', sql)
    sql = re.sub(r'(?i)\bDATETIME\b', 'TIMESTAMPTZ', sql)
    sql = re.sub(r'(?i)\bINTEGER\b', 'BIGINT', sql)
    return sql


def _table_info_query(table):
    return ("SELECT ordinal_position-1 AS cid, column_name AS name, data_type AS type, "
            "CASE WHEN is_nullable='NO' THEN 1 ELSE 0 END AS notnull, "
            "column_default AS dflt_value, 0 AS pk "
            "FROM information_schema.columns WHERE table_schema=current_schema() "
            "AND table_name=%s ORDER BY ordinal_position", (table,))


def _foreign_key_query(table):
    return ("SELECT c.oid::int AS id, 0 AS seq, parent.relname AS \"table\", "
            "childatt.attname AS \"from\", parentatt.attname AS \"to\", "
            "'NO ACTION' AS on_update, "
            "CASE c.confdeltype WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL' "
            "WHEN 'r' THEN 'RESTRICT' WHEN 'd' THEN 'SET DEFAULT' ELSE 'NO ACTION' END AS on_delete, "
            "'NONE' AS match "
            "FROM pg_constraint c JOIN pg_class child ON child.oid=c.conrelid "
            "JOIN pg_class parent ON parent.oid=c.confrelid "
            "JOIN pg_namespace ns ON ns.oid=child.relnamespace "
            "JOIN LATERAL unnest(c.conkey,c.confkey) AS attnums(ca,pa) ON TRUE "
            "JOIN pg_attribute childatt ON childatt.attrelid=child.oid AND childatt.attnum=attnums.ca "
            "JOIN pg_attribute parentatt ON parentatt.attrelid=parent.oid AND parentatt.attnum=attnums.pa "
            "WHERE c.contype='f' AND ns.nspname=current_schema() AND child.relname=%s", (table,))


class CursorCompat:
    def __init__(self, cursor, lastrowid=None):
        self._cursor = cursor
        self.lastrowid = lastrowid
        self.rowcount = cursor.rowcount
    def _wrap(self, row):
        if row is None: return None
        names = [c.name for c in self._cursor.description]
        return LegacyRow(names, row)
    def fetchone(self): return self._wrap(self._cursor.fetchone())
    def fetchall(self): return [self._wrap(r) for r in self._cursor.fetchall()]
    def __iter__(self):
        for r in self._cursor: yield self._wrap(r)


class ConnectionCompat:
    def __init__(self, raw, release=None):
        self._raw = raw
        self._release = release
    def __enter__(self): return self
    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type: self._raw.rollback()
            else: self._raw.commit()
        finally:
            if self._release: self._release(self._raw)
            else: self._raw.close()
    def execute(self, sql, params=()):
        if not isinstance(sql, str): raise TypeError('SQL must be a string')
        stripped = sql.strip()
        p = tuple(params or ())
        pragma = re.match(r'(?is)^PRAGMA\s+(table_info|foreign_key_list)\s*\(\s*["\']?([a-zA-Z0-9_]+)["\']?\s*\)\s*;?$', stripped)
        if pragma:
            sql, p = (_table_info_query(pragma.group(2)) if pragma.group(1).lower()=='table_info'
                      else _foreign_key_query(pragma.group(2)))
        elif re.match(r'(?is)^PRAGMA\s+(foreign_keys|journal_mode|busy_timeout)\s*=', stripped):
            # PostgreSQL enforces FKs; WAL and busy timeout are SQLite-only.
            sql, p = 'SELECT 1', ()
        elif stripped.upper() == 'BEGIN IMMEDIATE':
            # Serialize existing SQLite-style critical write sections transactionally.
            sql, p = "SELECT pg_advisory_xact_lock(hashtext('aneira_legacy_writer'))", ()
        elif re.search(r'(?is)\bFROM\s+sqlite_master\b', stripped):
            if 'affirmation_vault' in stripped:
                sql,p = "SELECT tablename AS name FROM pg_tables WHERE schemaname=current_schema() AND tablename='affirmation_vault'",()
            elif "name NOT LIKE 'sqlite_%'" in stripped:
                sql,p = "SELECT tablename AS name FROM pg_tables WHERE schemaname=current_schema() AND tablename NOT LIKE 'pg_%'",()
            else: raise NotImplementedError('Unrecognized sqlite_master inspection')
        else:
            sql = _replace_placeholders(sql)
            if re.match(r'(?is)^\s*INSERT\s+OR\s+IGNORE\s+INTO\s+', sql):
                sql = re.sub(r'(?is)^\s*INSERT\s+OR\s+IGNORE\s+INTO\s+', 'INSERT INTO ', sql)
                sql = sql.rstrip().rstrip(';') + ' ON CONFLICT DO NOTHING'
            if re.match(r'(?is)^\s*CREATE\s+', sql): sql = convert_ddl(sql)
            # Legacy SQLite accepted string literals in double quotes in two queries.
            sql = sql.replace('status="pending"', "status='pending'")
            sql = sql.replace('status="verification_required"', "status='verification_required'")
        cur = self._raw.cursor()
        is_insert = re.match(r'(?is)^\s*INSERT\s+INTO\s+["\']?([a-zA-Z_][a-zA-Z0-9_]*)', sql)
        want_id = bool(is_insert and is_insert.group(1).lower() in _SERIAL_TABLES
                       and not re.search(r'(?i)\bRETURNING\b',sql))
        if want_id: sql = sql.rstrip().rstrip(';') + ' RETURNING id'
        cur.execute(sql, p)
        lastrowid = None
        if want_id:
            row = cur.fetchone()
            lastrowid = row[0] if row else None
        return CursorCompat(cur,lastrowid)
    def executescript(self, sql):
        for statement in _split_script(sql): self.execute(statement)
    def commit(self):self._raw.commit()
    def rollback(self):self._raw.rollback()
    def close(self):self._raw.close()


_pool = None
_pool_lock = threading.Lock()
_preflight_done = False

def connect(dsn=None):
    # One small pool per web-process. Reused connections are committed/rolled back
    # and returned, preventing unbounded connection growth on the tiny PG plan.
    global _pool, _pool_lock, _preflight_done
    dsn = dsn or os.environ.get('ANEIRA_POSTGRES_DSN') or os.environ.get('DATABASE_URL')
    if not dsn: raise RuntimeError('PostgreSQL enabled but ANEIRA_POSTGRES_DSN/DATABASE_URL absent')
    with _pool_lock:
        if _pool is None:
            from psycopg_pool import ConnectionPool
            _pool = ConnectionPool(conninfo=dsn, min_size=0, max_size=4,
                                   timeout=20, kwargs={'connect_timeout':10,
                                   'application_name':'aneira'}, open=True)
        elif _pool.conninfo != dsn:
            raise RuntimeError('Database DSN changed while an active pool exists')
    raw = _pool.getconn(timeout=20)
    if not _preflight_done:
        try:
            with _pool_lock:
                if not _preflight_done:
                    with raw.cursor() as cur:
                        # An empty PG database must NEVER be accepted as migrated.
                        cur.execute("SELECT status FROM aneira_migration_control WHERE id=1")
                        row=cur.fetchone()
                        if not row or row[0] != 'verified':
                            raise RuntimeError('PostgreSQL cutover refused: verified migration marker absent')
                    raw.commit()
                    _preflight_done = True
        except Exception as exc:
            raw.rollback()
            _pool.putconn(raw)
            raise RuntimeError('PostgreSQL cutover refused: database not verified') from exc
    return ConnectionCompat(raw, release=_pool.putconn)
