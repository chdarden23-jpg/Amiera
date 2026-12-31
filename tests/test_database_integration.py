import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from database import database_connection, open_pool


@unittest.skipUnless(os.environ.get("ANEIRA_TEST_DATABASE_URL"), "Isolated PostgreSQL URL not provided")
class DatabaseIntegrationTests(unittest.TestCase):
    def test_pool_query_commit_and_rollback(self):
        async def exercise():
            with patch.dict(os.environ, {"DATABASE_URL": os.environ["ANEIRA_TEST_DATABASE_URL"]}):
                pool = await open_pool()
            request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(database_pool=pool)))
            try:
                async with database_connection(request) as connection:
                    await connection.execute("CREATE TEMP TABLE pool_test (value integer)")
                    await connection.execute("INSERT INTO pool_test VALUES (1)")
                    cursor = await connection.execute("SELECT value FROM pool_test")
                    self.assertEqual(await cursor.fetchone(), (1,))
                with self.assertRaisesRegex(RuntimeError, "rollback test"):
                    async with database_connection(request) as connection:
                        await connection.execute("INSERT INTO pool_test VALUES (2)")
                        raise RuntimeError("rollback test")
                async with database_connection(request) as connection:
                    cursor = await connection.execute("SELECT value FROM pool_test")
                    self.assertEqual(await cursor.fetchall(), [(1,)])
            finally:
                await pool.close()

        asyncio.run(exercise())
