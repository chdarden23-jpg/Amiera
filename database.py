"""PostgreSQL connection management for database-dependent routes."""
from contextlib import asynccontextmanager
import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from psycopg import Error, InterfaceError, OperationalError, errors
from psycopg.conninfo import conninfo_to_dict
from psycopg_pool import AsyncConnectionPool, PoolClosed, PoolTimeout

log = logging.getLogger(__name__)
SESSION_AGE = 60 * 60 * 24 * 7
MIGRATION_LOCK = 0x414E454952410001


class _PoolLogFilter(logging.Filter):
    def filter(self, record):
        # libpq diagnostics may include configuration details.
        record.msg = "PostgreSQL connection pool reported an error."
        record.args = ()
        record.exc_info = None
        record.stack_info = None
        return True


logging.getLogger("psycopg.pool").addFilter(_PoolLogFilter())


def database_url():
    backend = os.environ.get("ANEIRA_DB_BACKEND", "").strip().lower()
    if backend and backend not in ("postgres", "postgresql"):
        return None
    url = os.environ.get("DATABASE_URL") or os.environ.get("ANEIRA_POSTGRES_DSN")
    if not url:
        return None
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ("postgres", "postgresql") or not parsed.hostname:
            raise ValueError
    except ValueError:
        raise ValueError("Invalid PostgreSQL connection configuration.") from None
    if parsed.scheme == "postgres":
        return "postgresql://" + url[len("postgres://"):]
    return url


async def open_pool():
    try:
        url = database_url()
    except ValueError:
        log.error("PostgreSQL connection configuration is invalid.")
        return None
    if not url:
        log.warning("PostgreSQL connection is not configured.")
        return None
    try:
        conninfo_to_dict(url)
        pool = AsyncConnectionPool(
            conninfo=url,
            min_size=0,
            max_size=4,
            timeout=3,
            reconnect_timeout=3,
            kwargs={"connect_timeout": 3},
            open=False,
        )
        await pool.open()
        return pool
    except (ValueError, Error):
        log.error("PostgreSQL connection pool could not be initialized.")
        return None


async def initialize_database(pool):
    async with pool.connection() as connection:
        async with connection.transaction():
            await connection.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_LOCK,))
            await connection.execute(
                """CREATE TABLE IF NOT EXISTS aneira_app_schema_migrations (
                       version INTEGER PRIMARY KEY,
                       applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
                   )"""
            )
            users = await _table_columns(connection, "users")
            sessions = await _table_columns(connection, "sessions")
            if not users or not sessions:
                raise RuntimeError("The existing ANEIRA users and sessions tables are required.")
            if not {"id", "email", "password_hash", "created"} <= users:
                raise RuntimeError("The existing ANEIRA users table does not match the recovered schema.")
            if not {"token_hash", "user_id", "expires"} <= sessions:
                raise RuntimeError("The existing ANEIRA sessions table does not match the recovered schema.")
            if "role" not in users:
                await connection.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
            if "disabled" not in users:
                await connection.execute("ALTER TABLE users ADD COLUMN disabled INTEGER NOT NULL DEFAULT 0")

            version = await connection.execute(
                "SELECT 1 FROM aneira_app_schema_migrations WHERE version=1"
            )
            if await version.fetchone() is None:
                duplicate = await connection.execute(
                    """SELECT 1 FROM users
                       GROUP BY lower(btrim(email)) HAVING count(*) > 1 LIMIT 1"""
                )
                if await duplicate.fetchone():
                    raise RuntimeError("Existing member email identifiers are not unique when normalized.")
                await connection.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS aneira_users_normalized_email "
                    "ON users (lower(btrim(email)))"
                )
                await connection.execute(
                    "CREATE INDEX IF NOT EXISTS aneira_sessions_owner_expiry "
                    "ON sessions (user_id, expires)"
                )
                await connection.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS aneira_sessions_token_hash "
                    "ON sessions (token_hash)"
                )
                await connection.execute(
                    """CREATE TABLE IF NOT EXISTS aneira_auth_attempts (
                           attempt_key CHAR(64) NOT NULL,
                           attempted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                           succeeded BOOLEAN NOT NULL DEFAULT FALSE
                       )"""
                )
                await connection.execute(
                    "CREATE INDEX IF NOT EXISTS aneira_auth_attempts_lookup "
                    "ON aneira_auth_attempts (attempt_key, attempted_at)"
                )
                id_type = await _user_id_type(connection)
                await connection.execute(
                    f"""CREATE TABLE IF NOT EXISTS grief_records (
                            id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                            user_id {id_type} NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                            payload JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                        )"""
                )
                record_columns = await _table_columns(connection, "grief_records")
                if not {"id", "user_id", "payload", "created_at", "updated_at"} <= record_columns:
                    raise RuntimeError("The existing grief_records table does not match the required schema.")
                await connection.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS aneira_grief_records_owner_unique "
                    "ON grief_records (user_id)"
                )
                ownership = await connection.execute(
                    """SELECT 1
                       FROM information_schema.key_column_usage k
                       JOIN information_schema.constraint_column_usage u
                         USING (constraint_catalog, constraint_schema, constraint_name)
                       WHERE k.table_schema=current_schema()
                         AND k.table_name='grief_records' AND k.column_name='user_id'
                         AND u.table_name='users' AND u.column_name='id' LIMIT 1"""
                )
                if await ownership.fetchone() is None:
                    await connection.execute(
                        """ALTER TABLE grief_records
                           ADD CONSTRAINT aneira_grief_records_user_fk
                           FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE"""
                    )
                await connection.execute(
                    "INSERT INTO aneira_app_schema_migrations (version) VALUES (1)"
                )


async def _table_columns(connection, table):
    cursor = await connection.execute(
        """SELECT column_name FROM information_schema.columns
           WHERE table_schema=current_schema() AND table_name=%s""",
        (table,),
    )
    return {row[0] for row in await cursor.fetchall()}


async def _table_exists(connection, table):
    cursor = await connection.execute("SELECT to_regclass(%s)", (table,))
    return bool((await cursor.fetchone())[0])


async def _column_data_type(connection, table, column):
    cursor = await connection.execute(
        """SELECT data_type FROM information_schema.columns
           WHERE table_schema=current_schema() AND table_name=%s AND column_name=%s""",
        (table, column),
    )
    row = await cursor.fetchone()
    return row[0] if row else None


async def _timestamp_column(connection, table, column):
    return (await _column_data_type(connection, table, column)) in (
        "timestamp with time zone", "timestamp without time zone",
    )


async def _disabled_expression(connection, alias="u"):
    if "disabled" not in await _table_columns(connection, "users"):
        return "FALSE"
    if await _column_data_type(connection, "users", "disabled") == "boolean":
        return f"{alias}.disabled IS TRUE"
    return f"coalesce({alias}.disabled, 0) <> 0"


async def _user_id_type(connection):
    cursor = await connection.execute(
        """SELECT data_type, udt_name FROM information_schema.columns
           WHERE table_schema=current_schema() AND table_name='users' AND column_name='id'"""
    )
    row = await cursor.fetchone()
    if not row:
        raise RuntimeError("The existing ANEIRA users identifier is unavailable.")
    data_type, udt_name = row
    allowed = {
        ("smallint", "int2"): "SMALLINT",
        ("integer", "int4"): "INTEGER",
        ("bigint", "int8"): "BIGINT",
        ("uuid", "uuid"): "UUID",
        ("text", "text"): "TEXT",
        ("character varying", "varchar"): "VARCHAR",
    }
    if (data_type, udt_name) not in allowed:
        raise RuntimeError("The existing ANEIRA users identifier type is unsupported.")
    return allowed[(data_type, udt_name)]


@asynccontextmanager
async def database_connection(request: Request):
    pool = request.app.state.database_pool
    if pool is None:
        raise HTTPException(status_code=503, detail="Database temporarily unavailable.")
    try:
        async with pool.connection() as connection:
            yield connection
    except (PoolClosed, PoolTimeout, Error):
        log.warning("PostgreSQL connection or transaction failed.")
        raise HTTPException(status_code=503, detail="Database temporarily unavailable.") from None


def _email_key(email):
    return hashlib.sha256(email.encode("utf-8")).hexdigest()


def hash_password(password):
    if not isinstance(password, str) or not 8 <= len(password) <= 1024:
        raise ValueError("Password must have at least 8 characters.")
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return "scrypt$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(derived).decode()


def verify_password(password, encoded):
    try:
        scheme, salt, expected = encoded.split("$")
        if scheme != "scrypt":
            return False
        derived = hashlib.scrypt(
            password.encode(),
            salt=base64.urlsafe_b64decode(salt),
            n=2**14,
            r=8,
            p=1,
            dklen=32,
        )
        return hmac.compare_digest(derived, base64.urlsafe_b64decode(expected))
    except (AttributeError, TypeError, ValueError, UnicodeError):
        return False


def session_digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_session_token():
    return secrets.token_urlsafe(40)


async def record_auth_attempt(connection, key, succeeded):
    await connection.execute(
        "DELETE FROM aneira_auth_attempts WHERE attempted_at < now() - interval '1 day'"
    )
    if succeeded:
        await connection.execute("DELETE FROM aneira_auth_attempts WHERE attempt_key=%s", (key,))
        return False
    cursor = await connection.execute(
        """SELECT count(*) FROM aneira_auth_attempts
           WHERE attempt_key=%s AND succeeded=FALSE
             AND attempted_at > now() - interval '15 minutes'""",
        (key,),
    )
    failures = (await cursor.fetchone())[0]
    await connection.execute(
        "INSERT INTO aneira_auth_attempts (attempt_key, succeeded) VALUES (%s, FALSE)",
        (key,),
    )
    return failures >= 7


async def create_member(connection, email, password, prior_token=None):
    normalized = email.strip().lower()
    if not 3 <= len(normalized) <= 254 or "@" not in normalized:
        raise ValueError("Invalid registration data.")
    password_hash = hash_password(password)
    created = datetime.now(timezone.utc) if await _timestamp_column(connection, "users", "created") else time.time()
    expires = datetime.now(timezone.utc) + timedelta(seconds=SESSION_AGE) if await _timestamp_column(connection, "sessions", "expires") else time.time() + SESSION_AGE
    async with connection.transaction():
        if prior_token:
            await connection.execute(
                "DELETE FROM sessions WHERE token_hash=%s", (session_digest(prior_token),)
            )
        try:
            cursor = await connection.execute(
                """INSERT INTO users (email, password_hash, created)
                   VALUES (%s, %s, %s) RETURNING id""",
                (normalized, password_hash, created),
            )
        except errors.UniqueViolation:
            raise ValueError("Account could not be created.") from None
        member_id = (await cursor.fetchone())[0]
        token = new_session_token()
        await connection.execute(
            "INSERT INTO sessions (token_hash, user_id, expires) VALUES (%s, %s, %s)",
            (session_digest(token), member_id, expires),
        )
    return member_id, token


async def authenticate_member(connection, email, password, prior_token=None):
    normalized = email.strip().lower() if isinstance(email, str) and len(email) <= 254 else ""
    key = _email_key(normalized)
    cursor = await connection.execute(
        """SELECT id, password_hash, disabled FROM users
           WHERE lower(btrim(email))=%s""",
        (normalized,),
    )
    member = await cursor.fetchone()
    valid = bool(
        member and not member[2] and isinstance(password, str) and len(password) <= 1024
        and verify_password(password, member[1])
    )
    if not valid:
        async with connection.transaction():
            limited = await record_auth_attempt(connection, key, False)
        if limited:
            raise HTTPException(status_code=429, detail="Too many sign-in attempts. Try again later.")
        raise HTTPException(status_code=401, detail="Unable to sign in.")

    member_id = member[0]
    token = new_session_token()
    expires = datetime.now(timezone.utc) + timedelta(seconds=SESSION_AGE) if await _timestamp_column(connection, "sessions", "expires") else time.time() + SESSION_AGE
    async with connection.transaction():
        await record_auth_attempt(connection, key, True)
        if prior_token:
            await connection.execute("DELETE FROM sessions WHERE token_hash=%s", (session_digest(prior_token),))
        await connection.execute(
            "DELETE FROM sessions WHERE token_hash=%s", (session_digest(token),)
        )
        await connection.execute(
            "INSERT INTO sessions (token_hash, user_id, expires) VALUES (%s, %s, %s)",
            (session_digest(token), member_id, expires),
        )
    return member_id, token


async def identify_member(connection, token):
    if not token:
        return None
    expiry = datetime.now(timezone.utc) if await _timestamp_column(connection, "sessions", "expires") else time.time()
    disabled = await _disabled_expression(connection)
    cursor = await connection.execute(
        f"""SELECT u.id, u.email, u.role FROM sessions s
            JOIN users u ON u.id=s.user_id
            WHERE s.token_hash=%s AND s.expires>%s AND NOT ({disabled})""",
        (session_digest(token), expiry),
    )
    return await cursor.fetchone()


async def logout_member(connection, token):
    if token:
        await connection.execute("DELETE FROM sessions WHERE token_hash=%s", (session_digest(token),))


async def member_entitlement(connection, member_id):
    disabled = await _disabled_expression(connection)
    cursor = await connection.execute(
        f"SELECT u.role FROM users u WHERE u.id=%s AND NOT ({disabled})",
        (member_id,),
    )
    member = await cursor.fetchone()
    if not member:
        return {"active": False, "source": None}
    if member[0] == "admin":
        return {"active": True, "source": "platform_administrator"}
    existing_tables = set()
    for table in (
        "aneira_subscriptions", "aneira_organizations", "aneira_codes",
        "aneira_complimentary_memberships", "aneira_free_trials",
    ):
        if await _table_exists(connection, table):
            existing_tables.add(table)
    checks = [
        ("""SELECT 1 FROM aneira_subscriptions WHERE user_id=%s
            AND plan_code LIKE 'individual_%' AND status IN ('active','trialing')
            AND (period_end IS NULL OR period_end>%s) LIMIT 1""", (member_id, time.time())),
        ("""SELECT 1 FROM aneira_organizations o JOIN aneira_subscriptions s
            ON s.provider_subscription_id=o.subscription_id WHERE o.owner_id=%s
            AND s.status IN ('active','trialing') AND (s.period_end IS NULL OR s.period_end>%s) LIMIT 1""", (member_id, time.time())),
        ("""SELECT 1 FROM aneira_codes WHERE kind='phoenix' AND redeemed_by=%s
            AND revoked=0 AND (expires IS NULL OR expires>%s) LIMIT 1""", (member_id, time.time())),
        ("""SELECT 1 FROM aneira_codes c JOIN aneira_organizations o ON o.id=c.organization_id
            JOIN aneira_subscriptions s ON s.provider_subscription_id=o.subscription_id
            WHERE c.kind='organization' AND c.redeemed_by=%s AND c.revoked=0
            AND (c.expires IS NULL OR c.expires>%s) AND s.status IN ('active','trialing')
            AND (s.period_end IS NULL OR s.period_end>%s) LIMIT 1""", (member_id, time.time(), time.time())),
        ("SELECT 1 FROM aneira_complimentary_memberships WHERE user_id=%s LIMIT 1", (member_id,)),
        ("SELECT 1 FROM aneira_free_trials WHERE user_id=%s AND expires>%s LIMIT 1", (member_id, time.time())),
    ]
    sources = (
        "individual_subscription", "organization_owner", "phoenix",
        "organization", "complimentary", "free_trial",
    )
    for (query, params), source in zip(checks, sources):
        required_tables = {
            "individual_subscription": {"aneira_subscriptions"},
            "organization_owner": {"aneira_organizations", "aneira_subscriptions"},
            "phoenix": {"aneira_codes"},
            "organization": {"aneira_codes", "aneira_organizations", "aneira_subscriptions"},
            "complimentary": {"aneira_complimentary_memberships"},
            "free_trial": {"aneira_free_trials"},
        }[source]
        if not required_tables <= existing_tables:
            continue
        cursor = await connection.execute(query, params)
        if await cursor.fetchone():
            return {"active": True, "source": source}
    return {"active": False, "source": None}


async def require_csrf(request: Request, submitted=None):
    cookie = request.cookies.get("aneira_csrf", "")
    supplied = request.headers.get("x-aneira-csrf") or submitted or ""
    origin = request.headers.get("origin")
    host = request.headers.get("host")
    if origin and host:
        from urllib.parse import urlsplit
        parsed = urlsplit(origin)
        scheme = request.headers.get("x-forwarded-proto", request.url.scheme).split(",", 1)[0].strip()
        if parsed.netloc != host or parsed.scheme != scheme:
            raise HTTPException(status_code=403, detail="Invalid request origin.")
    if not cookie or not hmac.compare_digest(cookie, supplied):
        raise HTTPException(status_code=403, detail="Request verification failed.")


async def require_member(request: Request, connection, entitlement=False):
    member = await identify_member(connection, request.cookies.get("aneira_session"))
    if not member:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    if entitlement:
        access = await member_entitlement(connection, member[0])
        if not access["active"]:
            raise HTTPException(status_code=403, detail="Membership access is unavailable.")
    return member


def csrf_token():
    return secrets.token_urlsafe(32)
