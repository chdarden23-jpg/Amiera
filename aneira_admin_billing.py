"""Verify and end ANEIRA membership billing before deleting the local account."""
import os
import re

import httpx

INDIVIDUAL_PLANS = frozenset({"individual_monthly", "individual_yearly"})
TERMINAL = frozenset({"canceled", "incomplete_expired"})
BILLING_STATUSES = frozenset({"active", "trialing", "past_due", "unpaid", "paused", "incomplete"})
# The older $4.99 ANEIRA price still exists on active subscriptions.
LEGACY_PRICE = "price_1UPbYh2Ei05ZtJegRPneD1Kd"


class BillingUnverified(RuntimeError):
    """Account deletion must not proceed until billing is confirmed."""


def _id(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"[A-Za-z0-9_]+", value):
        raise BillingUnverified("Unexpected Stripe identifier")
    return value


class StripeMemberships:
    def __init__(self, client, live):
        self.client = client
        self.live = live

    def request(self, method, path, **kwargs):
        reply = self.client.request(method, path, **kwargs)
        reply.raise_for_status()
        value = reply.json()
        if not isinstance(value, dict):
            raise BillingUnverified("Unexpected Stripe response")
        return value

    def checked(self, value, prefix, object_id=None):
        if not isinstance(value, dict) or value.get("livemode") is not self.live:
            raise BillingUnverified("Stripe account mode could not be verified")
        actual_id = _id(value.get("id"), prefix)
        if object_id is not None and actual_id != object_id:
            raise BillingUnverified("Stripe returned a different object")
        return actual_id

    def pages(self, path, prefix, **fields):
        seen = set()
        while True:
            page = self.request("GET", path, params={"limit": 100, **fields})
            rows, more = page.get("data"), page.get("has_more")
            if not isinstance(rows, list) or type(more) is not bool or (more and not rows):
                raise BillingUnverified("Incomplete Stripe list")
            for row in rows:
                last = self.checked(row, prefix)
                if last in seen:
                    raise BillingUnverified("Stripe pagination did not advance")
                seen.add(last)
                yield row
            if not more:
                break
            fields["starting_after"] = last

    def expire_checkout(self, checkout, user_id):
        session_id = _id(checkout, "cs_")
        path = "checkout/sessions/" + session_id
        session = self.request("GET", path)
        self.checked(session, "cs_", session_id)
        if (session.get("mode") != "subscription" or
                str(session.get("client_reference_id")) != str(user_id)):
            raise BillingUnverified("Checkout ownership could not be verified")
        if session.get("status") == "open":
            try:
                session = self.request("POST", path + "/expire")
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code != 400:
                    raise
                # A checkout can complete between GET and expire. Reconcile
                # that subscription instead of assuming that expiry worked.
                session = self.request("GET", path)
            self.checked(session, "cs_", session_id)
        if session.get("status") == "complete":
            return _id(session.get("subscription"), "sub_")
        if session.get("status") != "expired":
            raise BillingUnverified("Checkout is not closed")
        return None


def _plan_is_individual(subscription, known_prices):
    plan = (subscription.get("metadata") or {}).get("plan_code")
    if plan:
        return plan in INDIVIDUAL_PLANS
    items = (subscription.get("items") or {})
    return bool(items.get("data")) and not items.get("has_more") and all(
        (item.get("price") or {}).get("id") in known_prices for item in items["data"]
    )


def stop_membership_billing(db, membership, prices, user_id, email, *, client=None):
    """Reconcile Stripe directly; local subscription rows alone are not authoritative."""
    linked = db.execute(
        """SELECT provider_subscription_id,provider_customer_id
           FROM aneira_subscriptions WHERE user_id=?""", (user_id,)
    ).fetchall()
    # Same row lock as checkout creation. The outer deletion transaction also
    # locks the user row so that a new signup checkout cannot acquire its FK.
    db.execute("UPDATE aneira_signup_checkout SET attempt=attempt WHERE user_id=?", (user_id,))
    checkout = db.execute(
        "SELECT session_id FROM aneira_signup_checkout WHERE user_id=?", (user_id,)
    ).fetchone()
    if checkout is not None and not checkout["session_id"]:
        raise BillingUnverified("A pending checkout has not been reconciled")
    if not membership.stripe_available():
        raise BillingUnverified("Stripe is not configured; billing cannot be verified")
    key = membership._stripe_key()
    live = key.startswith(("sk_live_", "rk_live_"))
    known_prices = {os.environ.get(env) or fallback for env, fallback in prices.values()}
    if live:
        known_prices.add(LEGACY_PRICE)
    if client is not None:
        return _stop(StripeMemberships(client, live), linked, checkout, known_prices, user_id, email)
    with httpx.Client(base_url="https://api.stripe.com/v1/", auth=(key, ""), timeout=15) as client:
        return _stop(StripeMemberships(client, live), linked, checkout, known_prices, user_id, email)


def _stop(stripe, rows, checkout, known_prices, user_id, email):
    # Only exact account matches are used. Stripe's list email filter is case
    # sensitive; ANEIRA stores sign-up addresses normalized to lowercase.
    email = email.strip().lower()
    customers = {
        row["id"] for row in stripe.pages("customers", "cus_", email=email)
        if str(row.get("email") or "").strip().lower() == email
    }
    linked = {}
    for row in rows:
        sub_id = _id(row["provider_subscription_id"], "sub_")
        expected_customer = row["provider_customer_id"]
        if expected_customer:
            customers.add(_id(expected_customer, "cus_"))
        linked[sub_id] = expected_customer
    if checkout is not None:
        sub_id = stripe.expire_checkout(checkout["session_id"], user_id)
        if sub_id:
            linked.setdefault(sub_id, None)

    found = {}
    for sub_id, expected_customer in linked.items():
        sub = stripe.request("GET", "subscriptions/" + sub_id)
        stripe.checked(sub, "sub_", sub_id)
        actual_customer = _id(sub.get("customer"), "cus_")
        if expected_customer and expected_customer != actual_customer:
            raise BillingUnverified("Linked Stripe customer mismatch")
        customers.add(actual_customer)
        found[sub_id] = sub
    for customer in sorted(customers):
        for sub in stripe.pages("subscriptions", "sub_", customer=customer, status="all"):
            if sub.get("customer") != customer:
                raise BillingUnverified("Subscription customer mismatch")
            found.setdefault(sub["id"], sub)

    cancellable = []
    for sub_id, sub in found.items():
        if sub.get("status") in TERMINAL:
            continue
        metadata = sub.get("metadata") or {}
        if sub_id not in linked and not _plan_is_individual(sub, known_prices):
            continue
        if metadata.get("user_id") not in (None, "", str(user_id)):
            raise BillingUnverified("A Stripe subscription belongs to a different ANEIRA account")
        if sub.get("status") not in BILLING_STATUSES:
            raise BillingUnverified("Stripe subscription state could not be verified")
        cancellable.append(sub_id)

    for sub_id in sorted(cancellable):
        path = "subscriptions/" + sub_id
        canceled = stripe.request("DELETE", path, data={"invoice_now": "false", "prorate": "false"})
        stripe.checked(canceled, "sub_", sub_id)
        if canceled.get("status") != "canceled" or canceled.get("customer") != found[sub_id].get("customer"):
            raise BillingUnverified("Stripe did not confirm cancellation")
    return len(cancellable)


def patch_admin_delete(core):
    """Replace only the billing gate in the existing administrator action."""
    start = core.index("  subscriptions=db.execute(", core.index("def admin_account_delete("))
    end = core.index("   for table in tables:", start)
    replacement = """ import sqlite3 as _aneira_sqlite
 import httpx as _admin_billing_http
 from aneira_admin_billing import BillingUnverified, stop_membership_billing
 try:
  with storage.connect() as db:
   postgres=os.environ.get('ANEIRA_DB_BACKEND','sqlite').lower()=='postgres'
   if not postgres:db.execute('BEGIN IMMEDIATE')
   lock=' FOR UPDATE' if postgres else ''
   current=db.execute('SELECT email FROM users WHERE id=?'+lock,(target_id,)).fetchone()
   if not current:raise HTTPException(404,'Account not found')
   if current['email'].strip().lower()!=p.confirm_email.strip().lower():raise HTTPException(409,'Account changed during deletion')
   try:
    stopped=stop_membership_billing(db,membership,_SIGNUP_PRICES,target_id,current['email'])
   except (BillingUnverified,_admin_billing_http.HTTPError,ValueError,TypeError,KeyError) as exc:
    raise HTTPException(503,'Stripe billing could not be verified or canceled. The account was not deleted.') from exc
   table_query=("SELECT tablename FROM pg_tables WHERE schemaname=current_schema()" if postgres
    else "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
   tables=[row[0] for row in db.execute(table_query)]
"""
    core = core[:start] + replacement + core[end:]
    old_columns = """    columns={col[1] for col in db.execute('PRAGMA table_info("'+table+'")')}"""
    core = core.replace(old_columns, """    columns={col[1]:col[2] for col in db.execute('PRAGMA table_info("'+table+'")')}""", 1)
    old_where = """      db.execute('DELETE FROM "'+table+'" WHERE "'+column+'"=?',(target_id,))"""
    new_where = """      lhs='"'+column+'"'
      target=target_id
      if postgres and columns[column] not in ('smallint','integer','bigint'):
       lhs='CAST('+lhs+' AS text)'
       target=str(target_id)
      db.execute('DELETE FROM "'+table+'" WHERE '+lhs+'=?',(target,))"""
    if core.count(old_where) != 1:
        raise RuntimeError("Admin Delete owner cleanup anchor changed")
    core = core.replace(old_where, new_where, 1)
    old = " return {'deleted':True,'email':account['email']}"
    if core.count(old) != 1:
        raise RuntimeError("Admin Delete response anchor changed")
    core = core.replace(old, " return {'deleted':True,'email':account['email'],'stripe_subscriptions_canceled':stopped}", 1)
    previous = "say('Account deleted.');"
    if core.count(previous) != 1:
        raise RuntimeError("Admin Delete confirmation anchor changed")
    return core.replace(previous, "say('Account deleted. Stripe billing verified.');", 1)
