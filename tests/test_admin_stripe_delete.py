"""Actual admin HTTP action and database, with disposable Stripe fixtures."""
import importlib
import os
import sys
from collections import Counter
from urllib.parse import parse_qs

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

import aneira_admin_billing as billing


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("admin-billing")
    with pytest.MonkeyPatch.context() as env:
        env.setenv("ANEIRA_DB_BACKEND", "sqlite")
        env.setenv("ANEIRA_DATABASE", str(path / "app.sqlite3"))
        env.setenv("ANEIRA_ENCRYPTION_KEY", Fernet.generate_key().decode())
        env.setenv("ANEIRA_ADMIN_EMAIL", "owner@example.invalid")
        env.setenv("ANEIRA_ADMIN_PASSWORD", "localtest-owner-123!")
        env.setenv("ANEIRA_STRIPE_SECRET_KEY", "sk_test_localfixture")
        env.setenv("ANEIRA_INSECURE_LOCAL", "1")
        if (dsn := os.environ.get("ANEIRA_ADMIN_DELETE_DISPOSABLE_PG")):
            from urllib.parse import urlsplit
            from release_preflight.real_app_qa import prepare_verified_database
            assert urlsplit(dsn).hostname in ("127.0.0.1", "localhost")
            prepare_verified_database(dsn, path)
            env.setenv("ANEIRA_DB_BACKEND", "postgres")
            env.setenv("ANEIRA_POSTGRES_DSN", dsn)
        main = importlib.import_module("main")
        with TestClient(main.app) as smoke:
            assert "Stripe billing verified." in smoke.get("/admin/workspace.js").text
            yield main.app, sys.modules["aneira_app_membership"].storage


def sub(sub_id, customer, status, user=None, plan=None, price=None):
    metadata = {}
    if user is not None:
        metadata["user_id"] = str(user)
    if plan is not None:
        metadata["plan_code"] = plan
    return {"id": sub_id, "customer": customer, "status": status, "livemode": False,
            "metadata": metadata, "items": {"data": [{"price": {"id": price}}]}}


@pytest.fixture
def setup(app, monkeypatch):
    api, storage = app
    client = TestClient(api)
    reply = client.post("/api/login", json={"email": "owner@example.invalid", "password": "localtest-owner-123!"})
    assert reply.status_code == 200, reply.text
    counter = Counter()
    from uuid import uuid4
    email = uuid4().hex + "@example.invalid"
    storage.register(email, "localtest-member-123!")
    with storage.connect() as db:
        uid = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()["id"]
    result = {"client": client, "email": email, "uid": uid, "subs": {}, "counter": counter,
              "customers": [{"id": "cus_member", "email": email, "livemode": False}],
              "storage": storage, "fail": set(), "session": None}

    def handle(request):
        key = (request.method, request.url.path)
        counter[key] += 1
        if key in result["fail"]:
            return httpx.Response(404, json={"error": {"code": "resource_missing"}})
        route = request.url.path
        if route == "/v1/customers":
            assert request.url.params["email"] == email
            data = result["customers"]
            if result.get("paginate") and "starting_after" not in request.url.params:
                return httpx.Response(200, json={"data": data[:1], "has_more": True})
            if result.get("paginate"):
                assert request.url.params["starting_after"] == data[0]["id"]
                data = data[1:]
            return httpx.Response(200, json={"data": data, "has_more": False})
        if route == "/v1/subscriptions":
            assert request.url.params["status"] == "all"
            matching = [s for s in result["subs"].values() if s["customer"] == request.url.params["customer"]]
            return httpx.Response(200, json={"data": matching, "has_more": False})
        if route.startswith("/v1/subscriptions/"):
            record = result["subs"][route.rsplit("/", 1)[1]]
            if request.method == "DELETE":
                assert parse_qs(request.content.decode()) == {"invoice_now": ["false"], "prorate": ["false"]}
                record["status"] = "canceled"
            return httpx.Response(200, json=record)
        if route.startswith("/v1/checkout/sessions/"):
            session = result["session"]
            assert session
            if request.method == "POST":
                assert route.endswith("/expire")
                session["status"] = "expired"
            return httpx.Response(200, json=session)
        raise AssertionError(f"Unexpected Stripe call: {key}")

    actual_stop = billing.stop_membership_billing
    def with_mock(*args):
        with httpx.Client(base_url="https://api.stripe.com/v1/", transport=httpx.MockTransport(handle)) as stripe:
            return actual_stop(*args, client=stripe)
    monkeypatch.setattr(billing, "stop_membership_billing", with_mock)
    yield result
    client.close()


def delete(s, *, content=None):
    return s["client"].post(f'/api/admin/accounts/{s["uid"]}/delete',
                            json={"confirm_email": content or s["email"]})


def exists(s):
    with s["storage"].connect() as db:
        return db.execute("SELECT 1 FROM users WHERE id=?", (s["uid"],)).fetchone() is not None


def test_missing_local_link_cancels_live_subscription(setup):
    s = setup
    s["subs"]["sub_legacy"] = sub("sub_legacy", "cus_member", "active", s["uid"], "individual_monthly")
    s["subs"]["sub_other_product"] = sub("sub_other_product", "cus_member", "active")
    r = delete(s)
    assert r.status_code == 200, r.text
    assert r.json()["stripe_subscriptions_canceled"] == 1 and not exists(s)
    assert s["subs"]["sub_legacy"]["status"] == "canceled"
    assert s["subs"]["sub_other_product"]["status"] == "active"


def test_duplicate_customers_and_checkout_expiry(setup):
    s = setup
    s["paginate"] = True
    s["customers"].append({"id": "cus_member2", "email": s["email"], "livemode": False})
    s["subs"]["sub_a"] = sub("sub_a", "cus_member", "trialing", s["uid"], "individual_monthly")
    s["subs"]["sub_b"] = sub("sub_b", "cus_member2", "paused", s["uid"], "individual_yearly")
    with s["storage"].connect() as db:
        db.execute("INSERT INTO aneira_signup_checkout(user_id,attempt,payload,session_id,created) VALUES(?,?,?,?,?)",
                   (s["uid"], "attempt", "{}", "cs_test_check", 1))
    s["session"] = {"id": "cs_test_check", "status": "open", "livemode": False,
                    "mode": "subscription", "client_reference_id": str(s["uid"])}
    r = delete(s)
    assert r.status_code == 200, r.text
    assert r.json()["stripe_subscriptions_canceled"] == 2
    assert s["session"]["status"] == "expired"
    assert not exists(s)


def test_stale_local_status_and_changed_billing_email(setup):
    s = setup
    with s["storage"].connect() as db:
        db.execute("""INSERT INTO aneira_subscriptions
            (provider_subscription_id,user_id,provider_customer_id,plan_code,status,updated)
            VALUES(?,?,?,?,?,?)""", ("sub_stale", s["uid"], "cus_old", "individual_monthly", "canceled", 1))
    s["subs"]["sub_stale"] = sub("sub_stale", "cus_old", "active", s["uid"], "individual_monthly")
    r = delete(s)
    assert r.status_code == 200, r.text
    assert r.json()["stripe_subscriptions_canceled"] == 1
    assert not exists(s)


@pytest.mark.parametrize("conflict", ["customer_lookup", "cancel_404", "other_user"])
def test_unconfirmed_stripe_keeps_account(setup, conflict):
    s = setup
    s["subs"]["sub_retry"] = sub("sub_retry", "cus_member", "active",
                                 s["uid"] + (1 if conflict == "other_user" else 0), "individual_yearly")
    if conflict == "customer_lookup":
        s["fail"].add(("GET", "/v1/customers"))
    if conflict == "cancel_404":
        s["fail"].add(("DELETE", "/v1/subscriptions/sub_retry"))
    r = delete(s)
    assert r.status_code == 503, r.text
    assert exists(s) and s["subs"]["sub_retry"]["status"] == "active"


def test_free_account_and_wrong_email(setup):
    s = setup
    r = delete(s, content="different@example.invalid")
    assert r.status_code == 422 and not s["counter"] and exists(s)
    r = delete(s)
    assert r.status_code == 200, r.text
    assert r.json()["stripe_subscriptions_canceled"] == 0 and not exists(s)
