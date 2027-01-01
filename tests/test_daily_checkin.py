"""Synthetic fixtures only. Set ANEIRA_DCI_TEST_DSN to a disposable local PostgreSQL database."""
import asyncio
from datetime import date, datetime, timedelta, timezone
import json
import os
from unittest import TestCase, IsolatedAsyncioTestCase, mock, skipUnless
from uuid import uuid4

from cryptography.fernet import Fernet
from httpx import ASGITransport, AsyncClient
import psycopg
from psycopg_pool import AsyncConnectionPool
from daily_checkin_contract import INPUT_FIELDS, SLIDERS, FEELINGS, FOCUS, validate_submission, CheckInValidationError
from daily_checkin_crypto import CheckInCrypto, EncryptionUnavailable
from daily_checkin_gemini import GeminiDailyProvider, GeminiHTTPError
from daily_checkin_intelligence import build_context, compose_daily, IntelligenceUnavailable
from daily_checkin_schema import initialize_daily_checkin_schema
from daily_checkin_store import consecutive_streak

MIRROR = "You're balancing limited energy and work with the anticipation of dinner."
AFFIRMATION = "I am capable of choosing a meaningful priority while making space for dinner."
TEXT = "I'm furious at the fucking delay; <literal> & café — keep every character."


def input_for(day="2027-01-01", **changes):
    return {"local_date": day, "timezone": "America/New_York", "submission_id": str(uuid4()),
            "feelings": ["Angry", "Hopeful"], "focus": ["Work", "Family"],
            "energy": 3, "stress": 8, "mental_clarity": 4, "physical_well_being": 6,
            "sleep_hours": 7.5, "sleep_quality": "Fair", "specific_focus": TEXT,
            "looking_forward": "Dinner with my sister", **changes}


class SyntheticProvider:
    def __init__(self, fail_second=False):
        self.calls = []
        self.fail_second = fail_second

    async def generate(self, instruction, context, field):
        self.calls.append((instruction, context, field))
        if field == "affirmation_text" and self.fail_second:
            raise IntelligenceUnavailable("synthetic provider failure")
        return MIRROR if field == "mirror_text" else AFFIRMATION


class ContractAndStreakTests(TestCase):
    def test_exact_active_chip_lists_and_all_ten_fields(self):
        self.assertEqual(len(FEELINGS), 29)
        self.assertEqual(len(FOCUS), 20)
        _, _, _, _, data = validate_submission(input_for(feelings=["Angry", "Angry", "Hopeful"]))
        self.assertEqual(set(data), set(INPUT_FIELDS))
        self.assertEqual(data["feelings"], ["Angry", "Hopeful"])
        self.assertEqual(data["specific_focus"], TEXT)
        self.assertEqual(data["sleep_hours"], 7.5)
        for value in ("Poor", "Fair", "Good", "Excellent", None):
            self.assertEqual(validate_submission(input_for(sleep_quality=value))[-1]["sleep_quality"], value)
        with self.assertRaises(CheckInValidationError):
            validate_submission(input_for(feelings=["unknown"]))
        with self.assertRaises(CheckInValidationError):
            validate_submission(input_for(energy=0))
        with self.assertRaises(CheckInValidationError):
            validate_submission(input_for(sleep_hours=25))

    def test_unanswered_metrics_not_imputed(self):
        data = validate_submission(input_for(**{name: None for name in SLIDERS}, sleep_quality=None))[-1]
        context = build_context(data)
        self.assertIsNone(context["slider_average"])
        self.assertEqual(context["slider_relationships"], [])
        self.assertTrue(set(SLIDERS) <= set(context["not_answered"]))
        self.assertIn("sleep_quality", context["not_answered"])
        self.assertEqual(context["reported"]["specific_focus"], TEXT)
        mixed = validate_submission(input_for(energy=None, stress=8, mental_clarity=4, physical_well_being=None))[-1]
        self.assertEqual(build_context(mixed)["slider_average"], 6)

    def test_calendar_streak_dst_duplicates_gap_and_yesterday(self):
        for today in (date(2027,3,14), date(2027,11,7), date(2028,3,1), date(2027,1,1)):
            prior = today - timedelta(days=1)
            prior2 = today - timedelta(days=2)
            self.assertEqual(consecutive_streak([today, prior, prior2, today], today), 3)
            self.assertEqual(consecutive_streak([prior, prior2], today), 2)
            self.assertEqual(consecutive_streak([prior2], today), 0)
            self.assertEqual(consecutive_streak([today, prior2], today), 1)
            self.assertEqual(consecutive_streak([today+timedelta(days=1)], today), 0)

    def test_fernet_exact_unicode_and_no_missing_key_fallback(self):
        c = CheckInCrypto(Fernet.generate_key())
        cipher = c.encrypt(TEXT)
        self.assertNotIn(TEXT.encode(), cipher)
        self.assertEqual(c.decrypt(cipher), TEXT)
        self.assertEqual(c.decrypt(c.encrypt("")), "")
        self.assertIsNone(c.encrypt(None))
        with self.assertRaises(EncryptionUnavailable):
            CheckInCrypto(None)


class IntelligenceTests(IsolatedAsyncioTestCase):
    async def test_all_fields_and_two_stages(self):
        data = validate_submission(input_for())[-1]
        p = SyntheticProvider()
        result = await compose_daily(data, p)
        self.assertEqual(result, {"mirror_text": MIRROR, "affirmation_text": AFFIRMATION})
        self.assertEqual([c[2] for c in p.calls], ["mirror_text", "affirmation_text"])
        self.assertEqual(p.calls[0][1]["reported"], data)
        self.assertEqual(p.calls[1][1]["context"]["reported"], data)
        self.assertEqual(p.calls[1][1]["daily_mirror"], MIRROR)
        changed = dict(data, sleep_quality="Poor", looking_forward="A walk")
        self.assertNotEqual(build_context(changed), build_context(data))

    async def test_gemini_missing_key_and_model_404_fallback(self):
        calls = []
        def transport(model, key, payload):
            calls.append((model,payload))
            if model == "gemini-3.5-flash-lite":
                raise GeminiHTTPError(404)
            field = payload["generationConfig"]["responseSchema"]["required"][0]
            value = MIRROR if field == "mirror_text" else AFFIRMATION
            return {"candidates":[{"content":{"parts":[{"text": json.dumps({field: value})}]}}]}
        data = validate_submission(input_for())[-1]
        with self.assertRaises(IntelligenceUnavailable):
            await compose_daily(data, GeminiDailyProvider(key="", transport=transport))
        self.assertEqual(calls, [])
        self.assertEqual((await compose_daily(data, GeminiDailyProvider(key="synthetic",model="gemini-3.5-flash-lite",transport=transport)))["affirmation_text"], AFFIRMATION)
        self.assertEqual([x[0] for x in calls], ["gemini-3.5-flash-lite","gemini-3.1-flash-lite","gemini-3.1-flash-lite"])
        self.assertEqual(json.loads(calls[1][1]["contents"][0]["parts"][0]["text"])["reported"], data)

    async def test_no_canned_fallback_on_second_stage_failure(self):
        with self.assertRaises(IntelligenceUnavailable):
            await compose_daily(validate_submission(input_for())[-1], SyntheticProvider(fail_second=True))

    async def test_malformed_output_fails(self):
        class Bad:
            async def generate(self, instruction, context, field):
                return MIRROR if field=="mirror_text" else "Generic answer."
        with self.assertRaises(IntelligenceUnavailable):
            await compose_daily(validate_submission(input_for())[-1], Bad())


TEST_DSN = os.getenv("ANEIRA_DCI_TEST_DSN")
@skipUnless(TEST_DSN, "Dedicated disposable PostgreSQL DSN not supplied")
class PostgresApiTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import main
        from database import session_digest
        self.app = main.app
        self.schema = "dci_test_" + uuid4().hex
        # Test-only isolated schema; never targets production application tables.
        self.admin = await psycopg.AsyncConnection.connect(TEST_DSN, autocommit=True)
        await self.admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.pool = AsyncConnectionPool(TEST_DSN, kwargs={"options": f"-csearch_path={self.schema}"}, open=False, min_size=1, max_size=3)
        await self.pool.open()
        async with self.pool.connection() as conn:
            await conn.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT NOT NULL, role TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0)")
            await conn.execute("CREATE TABLE sessions(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires TIMESTAMPTZ NOT NULL)")
            await conn.execute("CREATE TABLE aneira_complimentary_memberships(user_id INTEGER PRIMARY KEY)")
            await conn.execute("INSERT INTO users VALUES (1,'a@example.invalid','user',0),(2,'b@example.invalid','user',0)")
            await conn.execute("INSERT INTO aneira_complimentary_memberships VALUES (1),(2)")
            for member, token in [(1,"synthetic-a"),(2,"synthetic-b")]:
                await conn.execute("INSERT INTO sessions VALUES (%s,%s,%s)",(session_digest(token),member,datetime.now(timezone.utc)+timedelta(days=1)))
            await conn.execute("INSERT INTO sessions VALUES (%s,1,%s)",(session_digest("expired"),datetime.now(timezone.utc)-timedelta(days=1)))
        await initialize_daily_checkin_schema(self.pool)
        await initialize_daily_checkin_schema(self.pool)
        self.app.state.database_pool = self.pool
        self.app.state.database_ready = True
        self.app.state.daily_checkin_ready = True
        self.key = Fernet.generate_key()
        self.env = mock.patch.dict(os.environ, {"ANEIRA_ENCRYPTION_KEY": self.key.decode()})
        self.env.start()
        self.provider = SyntheticProvider()
        self.patch = mock.patch("daily_checkin_routes.GeminiDailyProvider", return_value=self.provider)
        self.patch.start()
        self.client = AsyncClient(transport=ASGITransport(app=self.app), base_url="http://testserver")
        self.endpoint = "/api/private-dashboard/universal-checkin"
        self.home = "/api/private-dashboard/daily-affirmation-context"

    async def asyncTearDown(self):
        await self.client.aclose()
        self.patch.stop()
        self.env.stop()
        await self.pool.close()
        self.app.state.database_pool = None
        self.app.state.database_ready = False
        self.app.state.daily_checkin_ready = False
        await self.admin.execute(f'DROP SCHEMA "{self.schema}" CASCADE')
        await self.admin.close()

    def sign_in(self, token):
        self.client.cookies.clear()
        if token:
            self.client.cookies.set("aneira_session", token)
            self.client.cookies.set("aneira_csrf", "synthetic-csrf")
        self.client.headers["x-aneira-csrf"] = "synthetic-csrf"

    async def get(self, endpoint=None, day="2027-01-01", **extra):
        return await self.client.get(endpoint or self.endpoint, params={"local_date":day,"timezone":"America/New_York",**extra})

    async def test_all_inputs_atomic_ciphertext_parity_and_idempotency(self):
        self.sign_in("synthetic-a")
        data = input_for(expected_revision=0)
        res = await self.client.post(self.endpoint, json=data)
        self.assertEqual(res.status_code, 200, res.text)
        saved = res.json(); self.assertEqual(saved["checkin_streak"], 1)
        self.assertEqual(saved["mirror_text"], MIRROR)
        self.assertEqual(saved["affirmation_text"], AFFIRMATION)
        self.assertEqual(saved["checkin"]["specific_focus"], TEXT)
        self.assertEqual(saved["checkin"]["sleep_hours"], 7.5)
        self.assertEqual(saved["checkin"]["sleep_quality"], "Fair")
        self.assertEqual((await self.get()).json(), saved)
        home = (await self.get(self.home)).json()
        self.assertEqual(home["affirmation_text"], AFFIRMATION)
        self.assertEqual(home["checkin_streak"], 1)
        self.assertNotIn("mirror_text",home)
        self.assertEqual(len(self.provider.calls),2)
        self.assertEqual((await self.client.post(self.endpoint,json=data)).json(),saved)
        self.assertEqual(len(self.provider.calls),2)
        async with self.pool.connection() as conn:
            cur = await conn.execute("SELECT specific_focus_ciphertext, looking_forward_ciphertext, mirror_ciphertext, affirmation_ciphertext FROM aneira_daily_checkins WHERE member_id=1")
            row = await cur.fetchone()
            self.assertEqual([Fernet(self.key).decrypt(bytes(x)).decode() for x in row],
                             [TEXT, "Dinner with my sister", MIRROR, AFFIRMATION])
            self.assertTrue(all(TEXT.encode() not in bytes(x) for x in row))
        update = input_for(expected_revision=1, **{name:None for name in SLIDERS}, sleep_quality=None)
        updated = await self.client.post(self.endpoint,json=update)
        self.assertEqual(updated.status_code,200,updated.text)
        self.assertEqual(updated.json()["revision"],2)
        self.assertEqual(updated.json()["checkin_streak"],1)
        self.assertTrue(all(updated.json()["checkin"][name] is None for name in SLIDERS))
        self.assertIsNone(updated.json()["checkin"]["sleep_quality"])
        self.assertIsNone(self.provider.calls[-2][1]["slider_average"])
        async with self.pool.connection() as conn:
            cur=await conn.execute("SELECT count(*) FROM aneira_daily_checkins WHERE member_id=1")
            self.assertEqual((await cur.fetchone())[0],1)

    async def test_401_cross_member_isolation_and_fixed_field_validation(self):
        self.sign_in(None)
        self.assertEqual((await self.get()).status_code,401)
        self.assertEqual((await self.client.post(self.endpoint,json={})).status_code,401)
        self.sign_in("expired")
        self.assertEqual((await self.get()).status_code,401)
        self.sign_in("synthetic-a")
        self.assertEqual((await self.client.post(self.endpoint,json=input_for())).status_code,200)
        self.sign_in("synthetic-b")
        self.assertFalse((await self.get(member_id=1)).json()["today_exists"])
        self.assertIsNone((await self.get(self.home,member_id=1)).json()["affirmation_text"])
        self.assertEqual((await self.get()).json()["checkin_streak"],0)
        self.assertEqual((await self.client.post(self.endpoint,json=input_for(member_id=1))).status_code,422)
        self.assertEqual((await self.client.post(self.endpoint,json=input_for(feelings=["not a chip"]))).status_code,422)
        self.assertEqual((await self.client.post(self.endpoint,json=input_for(specific_focus="B's private text"))).status_code,200)
        self.sign_in("synthetic-a")
        self.assertEqual((await self.get()).json()["checkin"]["specific_focus"],TEXT)

    async def test_provider_or_database_failure_rolls_back_and_no_prior_affirmation_as_today(self):
        self.sign_in("synthetic-a")
        self.assertEqual((await self.client.post(self.endpoint,json=input_for(day="2026-12-31"))).status_code,200)
        home = (await self.get(self.home)).json()
        self.assertEqual(home["checkin_streak"],1)
        self.assertIsNone(home["affirmation_text"])
        self.provider.fail_second=True
        failed = await self.client.post(self.endpoint,json=input_for())
        self.assertEqual(failed.status_code,503)
        self.assertFalse((await self.get()).json()["today_exists"])
        self.provider.fail_second=False
        with mock.patch("daily_checkin_routes.checkin_streak", side_effect=psycopg.OperationalError("synthetic failure after write")):
            failed = await self.client.post(self.endpoint,json=input_for())
            self.assertEqual(failed.status_code,503)
        self.assertFalse((await self.get()).json()["today_exists"])
        self.assertEqual((await self.client.post(self.endpoint,json=input_for())).json()["checkin_streak"],2)

    async def test_double_click_same_id_concurrent_atomic_save(self):
        self.sign_in("synthetic-a")
        payload = input_for(expected_revision=0)
        a,b = await asyncio.gather(self.client.post(self.endpoint,json=payload),
                                   self.client.post(self.endpoint,json=payload))
        self.assertEqual([a.status_code,b.status_code],[200,200])
        self.assertEqual(a.json(),b.json())
        self.assertEqual(a.json()["checkin_streak"],1)
        async with self.pool.connection() as conn:
            cur=await conn.execute("SELECT count(*) FROM aneira_daily_checkins WHERE member_id=1")
            self.assertEqual((await cur.fetchone())[0],1)

    async def test_concurrent_same_day_revisions_conflict_without_overwrite(self):
        self.sign_in("synthetic-a")
        first = await self.client.post(self.endpoint,json=input_for(expected_revision=0))
        self.assertEqual(first.status_code,200)
        old = await self.client.post(self.endpoint,json=input_for(expected_revision=0,specific_focus="stale"))
        self.assertEqual(old.status_code,409)
        self.assertEqual((await self.get()).json()["checkin"]["specific_focus"],TEXT)
