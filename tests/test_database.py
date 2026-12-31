import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from database import database_connection, database_url, open_pool
from main import app, health


class DatabaseUnitTests(unittest.TestCase):
    def test_url_normalization_and_legacy_name(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgres://localhost/example"}, clear=True):
            self.assertEqual(database_url(), "postgresql://localhost/example")
        with patch.dict(os.environ, {"ANEIRA_POSTGRES_DSN": "postgresql://localhost/example"}, clear=True):
            self.assertEqual(database_url(), "postgresql://localhost/example")
        with patch.dict(os.environ, {"DATABASE_URL": "not-a-url"}, clear=True):
            with self.assertRaises(ValueError):
                database_url()
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://localhost/test?unknown_parameter=1"}, clear=True):
            self.assertIsNone(asyncio.run(open_pool()))
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(database_url())

    def test_missing_database_does_not_open_a_pool_and_returns_503(self):
        async def exercise():
            with patch.dict(os.environ, {}, clear=True):
                self.assertIsNone(await open_pool())
                async with app.router.lifespan_context(app):
                    self.assertIsNone(app.state.database_pool)
                    self.assertEqual(health()["status"], "ok")
            request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(database_pool=None)))
            with self.assertRaises(HTTPException) as result:
                async with database_connection(request):
                    self.fail("A connection must not be provided.")
            self.assertEqual(result.exception.status_code, 503)

        asyncio.run(exercise())

    def test_connection_outage_returns_503(self):
        async def exercise():
            with patch.dict(os.environ, {"DATABASE_URL": "postgresql://127.0.0.1:1/test"}, clear=True):
                pool = await open_pool()
                try:
                    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(database_pool=pool)))
                    with self.assertRaises(HTTPException) as result:
                        async with database_connection(request):
                            self.fail("A connection must not be provided.")
                    self.assertEqual(result.exception.status_code, 503)
                finally:
                    await pool.close()

        asyncio.run(exercise())
