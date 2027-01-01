"""Bridge the archive's ORM to ANEIRA's existing async psycopg pool.
No independent database connection configuration or SQLite engine.
"""
from functools import wraps
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import Request, HTTPException
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text, inspect
from psycopg import Error
from psycopg_pool import PoolTimeout, PoolClosed
from achievement_center.models.database import Base
from achievement_center.adapters.auth import register_session_resolver, existing_session
from achievement_center.adapters.intelligence_provider import register_intelligence_provider
from achievement_center.adapters.research import register_research_provider, ResearchProviderNotConfiguredError
from achievement_center.intelligence.engine import IntelligenceProviderNotConfiguredError


class BorrowedConnection:
    """Close means return to the same application pool, not close its physical connection."""
    def __init__(self, pool, connection):
        self.pool, self.connection = pool, connection
        self.returned = False

    def __getattr__(self, name):
        return getattr(self.connection, name)

    def add_notice_handler(self, handler):
        # Don't attach repeated ORM logging callbacks to foundation connections.
        pass

    async def close(self):
        if not self.returned:
            self.returned = True
            await self.pool.putconn(self.connection)


async def initialize_achievement_center(pool):
    from achievement_center.adapters.gemini import GeminiAchievementProvider, grounded_research
    register_session_resolver(existing_session)
    register_intelligence_provider(GeminiAchievementProvider())
    register_research_provider(grounded_research)
    async def borrow():
        return BorrowedConnection(pool, await pool.getconn())
    engine = create_async_engine("postgresql+psycopg://", async_creator=borrow,
                                 poolclass=NullPool, use_native_hstore=False,
                                 hide_parameters=True, echo=False)
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT pg_advisory_xact_lock(47029675804945)"))
            def additive_schema(sync_conn):
                inspector = inspect(sync_conn)
                existing = set(inspector.get_table_names())
                for table in Base.metadata.sorted_tables:
                    if table.name not in existing:
                        continue
                    columns = {c["name"] for c in inspector.get_columns(table.name)}
                    pk = set(inspector.get_pk_constraint(table.name)["constrained_columns"])
                    if not set(table.columns.keys()) <= columns or pk != {"id", "member_id"}:
                        raise RuntimeError("Existing Achievement Center table requires separate review.")
                Base.metadata.create_all(sync_conn)
            await conn.run_sync(additive_schema)
    except BaseException:
        await engine.dispose()
        raise
    return engine


def local_today(timezone):
    return datetime.now(ZoneInfo(timezone)).date()


async def get_db(request: Request):
    engine = getattr(request.app.state, "achievement_center_engine", None)
    if engine is None:
        raise HTTPException(503, "Achievement Center is temporarily unavailable.")
    async with AsyncSession(engine, expire_on_commit=False, autoflush=False) as session:
        yield session


def with_db(fn):
    """Preserve archive endpoint and schema contracts; run ORM on the async application pool."""
    @wraps(fn)
    async def wrapped(*args, **kwargs):
        session = kwargs.pop("db")
        try:
            return await session.run_sync(lambda db: fn(*args, db=db, **kwargs))
        except (IntelligenceProviderNotConfiguredError, ResearchProviderNotConfiguredError) as exc:
            raise HTTPException(503, str(exc) or "Achievement Center intelligence or research is temporarily unavailable. Please retry.") from None
        except (SQLAlchemyError, Error, PoolTimeout, PoolClosed):
            raise HTTPException(503, "Achievement Center data is temporarily unavailable. Please retry.") from None
    return wrapped
