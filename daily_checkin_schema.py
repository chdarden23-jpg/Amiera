"""Additive schema for the clean independent Daily Check-In engine."""
from database import _user_id_type, _table_columns, _column_data_type

TABLE = "aneira_daily_checkins"
COLUMNS = {
    "member_id", "checkin_date", "timezone", "feelings", "focus", "energy", "stress",
    "mental_clarity", "physical_well_being", "sleep_hours", "sleep_quality",
    "specific_focus_ciphertext", "looking_forward_ciphertext", "mirror_ciphertext",
    "affirmation_ciphertext", "revision", "submission_id", "created_at", "updated_at",
}


async def initialize_daily_checkin_schema(pool):
    # Only this new table, no external calls, no changes to existing member tables.
    async with pool.connection() as connection:
        async with connection.transaction():
            await connection.execute("SELECT pg_advisory_xact_lock(%s)", (0x414E454952410D01,))
            member_type = await _user_id_type(connection)
            exists = await connection.execute("SELECT to_regclass(%s)", (TABLE,))
            exists = (await exists.fetchone())[0] is not None
            if exists:
                marker = await connection.execute("SELECT obj_description(to_regclass(%s), 'pg_class')", (TABLE,))
                if (await marker.fetchone())[0] != "ANEIRA independent Daily Check-In engine v1":
                    raise RuntimeError("Existing Daily Check-In table is not the approved independent engine table.")
            await connection.execute(f"""CREATE TABLE IF NOT EXISTS {TABLE} (
                member_id {member_type} NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                checkin_date DATE NOT NULL,
                timezone TEXT NOT NULL,
                feelings JSONB NOT NULL,
                focus JSONB NOT NULL,
                energy SMALLINT,
                stress SMALLINT,
                mental_clarity SMALLINT,
                physical_well_being SMALLINT,
                sleep_hours NUMERIC,
                sleep_quality TEXT,
                specific_focus_ciphertext BYTEA,
                looking_forward_ciphertext BYTEA,
                mirror_ciphertext BYTEA NOT NULL,
                affirmation_ciphertext BYTEA NOT NULL,
                revision BIGINT NOT NULL,
                submission_id UUID NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                PRIMARY KEY (member_id, checkin_date)
            )""")
            if not exists:
                await connection.execute("COMMENT ON TABLE aneira_daily_checkins IS 'ANEIRA independent Daily Check-In engine v1'")
            if set(await _table_columns(connection, TABLE)) != COLUMNS:
                raise RuntimeError("Daily Check-In table exists with an incompatible schema.")
            for col in ("specific_focus_ciphertext", "looking_forward_ciphertext", "mirror_ciphertext", "affirmation_ciphertext"):
                if await _column_data_type(connection, TABLE, col) != "bytea":
                    raise RuntimeError("Daily Check-In encrypted columns have an incompatible schema.")
            if await _column_data_type(connection, TABLE, "checkin_date") != "date":
                raise RuntimeError("Daily Check-In date column has an incompatible schema.")
            cur = await connection.execute("""SELECT array_agg(a.attname::text ORDER BY k.ord)
                FROM pg_constraint c
                CROSS JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS k(attnum,ord)
                JOIN pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=k.attnum
                WHERE c.conrelid=to_regclass(%s) AND c.contype='p' GROUP BY c.oid""", (TABLE,))
            row = await cur.fetchone()
            if not row or row[0] != ["member_id", "checkin_date"]:
                raise RuntimeError("Daily Check-In member/date key is unavailable.")
