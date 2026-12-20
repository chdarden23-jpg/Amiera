"""Payment contract regressions without Stripe writes, real cards or production data."""
import ast
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import time
from types import SimpleNamespace
import uuid

import httpx
import pytest

_METHOD_KEY = "allowed_payment_method_types[0]"
_LEGACY_KEY = "payment_method_types[0]"
_VERSION = "2026-12-16.endive"
_BASE = "https://aneiraapp.com"
_EMAIL = "checkout-qa@example.invalid"
_PATH = "https://api.stripe.com/v1/checkout/sessions"
_PLANS = {"individual_monthly": {"cents": 700, "interval": "month"},
          "individual_yearly": {"cents": 6400, "interval": "year"}}

def _core_namespace(storage, request, lookup=None):
    tree = ast.parse((Path(__file__).resolve().parents[1] / "main.py").read_text())
    literal = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                   and any(getattr(t, "id", "") == "_CORE" for t in node.targets))
    core = ast.parse(ast.literal_eval(literal))
    names = {"_SIGNUP_PRICES", "_LegacySignupPaymentMethodsRejected", "_signup_payload",
             "_signup_payment_request", "_same_signup_selection", "_signup_checkout"}
    parts = [n for n in core.body if getattr(n, "name", "") in names or
             (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in names for t in n.targets))]
    def stripe_get(path):
        if path.startswith("prices/"):
            interval, amount = ("month", 700) if "MONTHLY" in path else ("year", 6400)
            return {"active": True, "livemode": True, "currency": "usd",
                    "unit_amount": amount, "recurring": {"interval": interval, "interval_count": 1}}
        assert lookup
        return lookup(path)
    ns = {"membership": SimpleNamespace(httpx=SimpleNamespace(request=request, HTTPError=httpx.HTTPError),
          _stripe_key=lambda: "synthetic", stripe_get=stripe_get, PLANS=_PLANS),
          "_signup_payment_mode": lambda: True, "storage": storage,
          "json": json, "os": os, "time": time, "uuid": uuid,
          "_signup_reconcile": lambda *_: {"active": True}}
    exec(compile(ast.Module(body=parts, type_ignores=[]), "<checkout>", "exec"), ns)
    return ns

@pytest.fixture
def storage(tmp_path, monkeypatch):
    monkeypatch.setenv("ANEIRA_STRIPE_MONTHLY_PRICE_ID", "price_MONTHLY")
    monkeypatch.setenv("ANEIRA_STRIPE_ANNUAL_PRICE_ID", "price_ANNUAL")
    path = tmp_path / "test.sqlite"
    @contextmanager
    def connect():
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
    with connect() as db:
        db.executescript("""
          CREATE TABLE aneira_subscriptions(user_id INTEGER, plan_code TEXT, status TEXT);
          CREATE TABLE aneira_signup_checkout(user_id INTEGER PRIMARY KEY, attempt TEXT, payload TEXT,
            session_id TEXT, created REAL);
        """)
    return SimpleNamespace(connect=connect)

def _response(status=200, *, param=None, kind="invalid_request_error"):
    data = {"id": "cs_live_synthetic", "status": "open", "url": "https://checkout.stripe.com/test",
            "payment_method_types": ["card"]}
    if status != 200:
        data = {"error": {"type": kind, "param": param, "message": "synthetic private provider detail"}}
    return httpx.Response(status, request=httpx.Request("POST", _PATH), json=data)

def _row(storage, user=1):
    with storage.connect() as db:
        return db.execute("SELECT * FROM aneira_signup_checkout WHERE user_id=?", (user,)).fetchone()

def _seed_legacy(storage, ns, *, session=None, age=0):
    old = ns["_signup_payload"](1, _EMAIL, "individual_monthly", "", _BASE)
    old[_LEGACY_KEY] = old.pop(_METHOD_KEY)
    with storage.connect() as db:
        db.execute("INSERT INTO aneira_signup_checkout VALUES(?,?,?,?,?)",
                   (1, "original", json.dumps(old, sort_keys=True), session, time.time() - age))
    return old

@pytest.mark.parametrize("plan,price", [
    ("individual_monthly", "price_MONTHLY"), ("individual_yearly", "price_ANNUAL")])
def test_paid_signup_requests_card_only_on_stable_endive(storage, plan, price):
    def transport(method, url, *, data, headers, **_):
        assert (method, url) == ("POST", _PATH)
        assert _row(storage)["attempt"] == headers["Idempotency-Key"].removeprefix("aneira-signup-")
        assert headers["Stripe-Version"] == _VERSION
        assert _LEGACY_KEY not in data and data[_METHOD_KEY] == "card"
        assert data["line_items[0][price]"] == price
        assert data["mode"] == "subscription" and data["payment_method_collection"] == "always"
        assert data["metadata[plan_code]"] == data["subscription_data[metadata][plan_code]"] == plan
        return _response()
    ns = _core_namespace(storage, transport)
    assert ns["_signup_checkout"](1, _EMAIL, plan, "", _BASE)["url"].startswith("https://checkout.stripe.com/")
    assert _row(storage)["session_id"] == "cs_live_synthetic"

def test_retries_definitive_legacy_validation_failure_with_committed_fresh_key(storage):
    calls = []
    def transport(method, url, *, data, headers, **_):
        calls.append((data, headers))
        attempt = headers["Idempotency-Key"].removeprefix("aneira-signup-")
        if attempt == "original":
            assert data == old and "Stripe-Version" not in headers
            return _response(400, param="payment_method_types")
        assert _row(storage)["attempt"] == attempt
        assert data[_METHOD_KEY] == "card" and headers["Stripe-Version"] == _VERSION
        return _response()
    ns = _core_namespace(storage, transport)
    old = _seed_legacy(storage, ns)
    assert ns["_signup_checkout"](1, _EMAIL, "individual_monthly", "", _BASE)["url"]
    assert len(calls) == 2 and _row(storage)["session_id"] == "cs_live_synthetic"
    assert _row(storage)["attempt"] != "original"

@pytest.mark.parametrize("status,param,age", [(400,"line_items",0), (409,"payment_method_types",0),
                                             (503,"payment_method_types",0), (400,"payment_method_types",24*3600)])
def test_ambiguous_and_stale_attempts_do_not_rotate(storage, status, param, age):
    calls = []
    def transport(*a, **k):
        calls.append(k)
        return _response(status, param=param)
    ns = _core_namespace(storage, transport)
    _seed_legacy(storage, ns, age=age)
    with pytest.raises(RuntimeError):
        ns["_signup_checkout"](1, _EMAIL, "individual_monthly", "", _BASE)
    assert len(calls) == (0 if age else 1)
    assert _row(storage)["attempt"] == "original"
    assert _row(storage)["session_id"] is None

def test_existing_open_session_for_same_plan_is_reused(storage):
    def lookup(path):
        assert path == "checkout/sessions/cs_live_synthetic"
        return _response().json()
    ns = _core_namespace(storage, lambda *a,**k: pytest.fail("Unexpected Stripe write"), lookup)
    _seed_legacy(storage, ns, session="cs_live_synthetic")
    assert ns["_signup_checkout"](1, _EMAIL, "individual_monthly", "", _BASE)["url"]
    assert _row(storage)["attempt"] == "original"

def test_recorded_paid_session_is_reconciled_without_creating_or_expiring(storage):
    def lookup(path):
        assert path == "checkout/sessions/cs_live_synthetic"
        return {**_response().json(), "status": "complete"}
    ns = _core_namespace(storage, lambda *a,**k: pytest.fail("Unexpected Stripe write"), lookup)
    _seed_legacy(storage, ns, session="cs_live_synthetic")
    assert ns["_signup_checkout"](1, _EMAIL, "individual_yearly", "", _BASE) == {"membership_active": True}
    assert _row(storage)["attempt"] == "original"
