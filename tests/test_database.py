import asyncio
import base64
import hashlib
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from starlette.requests import Request

from database import database_connection, database_url, open_pool, require_csrf, verify_password
from main import app, health


class DatabaseUnitTests(unittest.TestCase):
    def test_historical_scrypt_password_format_remains_valid(self):
        password = "legacy member passphrase"
        salt = bytes(range(16))
        derived = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
        encoded = "scrypt$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(derived).decode()
        self.assertTrue(verify_password(password, encoded))
        self.assertFalse(verify_password("incorrect passphrase", encoded))

    def test_csrf_requires_matching_cookie_and_request_origin(self):
        def make_request(origin="http://aneira.test", csrf_cookie="token"):
            headers = [(b"host", b"aneira.test"), (b"origin", origin.encode())]
            if csrf_cookie:
                headers.append((b"cookie", f"aneira_csrf={csrf_cookie}".encode()))
            return Request({
                "type": "http", "method": "POST", "scheme": "http",
                "server": ("aneira.test", 80), "client": ("127.0.0.1", 1),
                "path": "/api/grief/profile", "raw_path": b"/api/grief/profile",
                "query_string": b"", "headers": headers,
            })

        asyncio.run(require_csrf(make_request(), "token"))
        with self.assertRaises(HTTPException) as missing:
            asyncio.run(require_csrf(make_request(csrf_cookie=""), "token"))
        self.assertEqual(missing.exception.status_code, 403)
        with self.assertRaises(HTTPException) as foreign:
            asyncio.run(require_csrf(make_request(origin="http://attacker.test"), "token"))
        self.assertEqual(foreign.exception.status_code, 403)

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

    def test_database_startup_failure_does_not_block_public_application(self):
        async def exercise():
            with patch.dict(os.environ, {"DATABASE_URL": "postgresql://127.0.0.1:1/test"}, clear=True):
                async with app.router.lifespan_context(app):
                    self.assertFalse(app.state.database_ready)
                    self.assertEqual(health()["status"], "ok")

        asyncio.run(exercise())
