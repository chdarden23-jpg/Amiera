"""Transaction-local implementation of the package's synchronous persistence port.
The request binds it to an existing ANEIRA async PostgreSQL connection. Every
query uses the verified session's member identifier; writes flush before return.
"""
import copy
from contextlib import asynccontextmanager
from dataclasses import asdict
from psycopg.types.json import Jsonb
from database import _user_id_type, database_connection
from core.aneira_sleep_suite.configured_registry import CONFIG
from core.aneira_sleep_suite.models import MemberSleepProfile, SessionLogEntry
from core.aneira_sleep_suite.persistence import deserialize_profile, serialize_profile

async def initialize_sleep_suite_schema(pool):
    async with pool.connection() as conn:
        async with conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(%s)", (0x414E454952411503,))
            member_type = await _user_id_type(conn)
            ddl = (CONFIG / "schema_proposal.sql").read_text().format(member_id_type=member_type)
            await conn.execute(ddl, prepare=False)

class PostgresSleepSuitePersistenceAdapter:
    def __init__(self, conn, member_id, profile, logs):
        self.conn, self.member_id = conn, member_id
        self.profile, self.logs = profile, logs
        self.dirty = False
        self.new_logs = []

    def _owner(self, member_id):
        if str(member_id) != str(self.member_id):
            raise ValueError("Member mismatch")

    def get_profile(self, member_id):
        self._owner(member_id)
        return copy.deepcopy(self.profile)

    def save_profile(self, profile):
        self._owner(profile.member_id)
        self.profile = copy.deepcopy(profile)
        self.dirty = True

    def append_session_log(self, entry):
        self._owner(entry.member_id)
        self.new_logs.append(copy.deepcopy(entry))

    def list_session_logs(self, member_id, *, limit=100):
        self._owner(member_id)
        return copy.deepcopy((self.logs + self.new_logs)[-limit:])

    async def flush(self):
        if self.dirty:
            payload = serialize_profile(self.profile)
            mixes = payload.pop("saved_mixes")
            await self.conn.execute(
                """INSERT INTO sleep_suite_member_profiles(member_id,profile) VALUES (%s,%s)
                   ON CONFLICT(member_id) DO UPDATE SET profile=excluded.profile,updated_at=now()""",
                (self.member_id, Jsonb(payload)),
            )
            for mix_id, mix in mixes.items():
                self._owner(mix["member_id"])
                await self.conn.execute(
                    """INSERT INTO sleep_suite_saved_mixes(member_id,mix_id,payload) VALUES(%s,%s,%s)
                       ON CONFLICT(member_id,mix_id) DO UPDATE SET payload=excluded.payload""",
                    (self.member_id, mix_id, Jsonb(mix)),
                )
            await self.conn.execute(
                "DELETE FROM sleep_suite_saved_mixes WHERE member_id=%s AND NOT (mix_id=ANY(%s::text[]))",
                (self.member_id, list(mixes)),
            )
        for entry in self.new_logs:
            await self.conn.execute(
                """INSERT INTO sleep_suite_session_logs(member_id,log_id,payload) VALUES(%s,%s,%s)
                   ON CONFLICT(member_id,log_id) DO NOTHING""",
                (self.member_id, entry.log_id, Jsonb(asdict(entry))),
            )

    @classmethod
    @asynccontextmanager
    async def bind(cls, request, member_id, *, write=False, logs=False):
        async with database_connection(request) as conn:
            async with conn.transaction():
                # Only member-specific writes serialize; no external calls inside transaction.
                if write:
                    await conn.execute(
                        "INSERT INTO sleep_suite_member_profiles(member_id) VALUES(%s) ON CONFLICT DO NOTHING",
                        (member_id,),
                    )
                cur = await conn.execute(
                    "SELECT profile FROM sleep_suite_member_profiles WHERE member_id=%s" +
                    (" FOR UPDATE" if write else ""), (member_id,),
                )
                row = await cur.fetchone()
                raw = dict(row[0]) if row else {}
                raw["member_id"] = str(member_id)
                cur = await conn.execute("SELECT mix_id,payload FROM sleep_suite_saved_mixes WHERE member_id=%s", (member_id,))
                raw["saved_mixes"] = {key: value for key, value in await cur.fetchall()}
                history = []
                if logs:
                    cur = await conn.execute(
                        "SELECT payload FROM sleep_suite_session_logs WHERE member_id=%s ORDER BY created_at DESC LIMIT 100",
                        (member_id,),
                    )
                    history = [SessionLogEntry(**value) for (value,) in reversed(await cur.fetchall())]
                adapter = cls(conn, member_id, deserialize_profile(raw), history)
                yield adapter
                if write:
                    await adapter.flush()
