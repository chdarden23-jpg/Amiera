"""PostgreSQL connection management for database-dependent routes."""
from contextlib import asynccontextmanager
import logging
import os
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from psycopg import Error, InterfaceError, OperationalError
from psycopg.conninfo import conninfo_to_dict
from psycopg_pool import AsyncConnectionPool, PoolClosed, PoolTimeout

log = logging.getLogger(__name__)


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


@asynccontextmanager
async def database_connection(request: Request):
    pool = request.app.state.database_pool
    if pool is None:
        raise HTTPException(status_code=503, detail="Database temporarily unavailable.")
    try:
        async with pool.connection() as connection:
            yield connection
    except (PoolClosed, PoolTimeout, OperationalError, InterfaceError):
        log.warning("PostgreSQL connection or transaction failed.")
        raise HTTPException(status_code=503, detail="Database temporarily unavailable.") from None
