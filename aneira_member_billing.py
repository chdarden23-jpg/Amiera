"""Account-scoped read-only membership view, backed by existing entitlements and Stripe."""
from __future__ import annotations

import os
import re
import time
from collections.abc import Mapping
from urllib.parse import urlencode, urlsplit

from fastapi import Depends, HTTPException, Query, Response

ACCESS_LABELS = {
    "complimentary": "Complimentary Membership",
    "phoenix": "Phoenix Access",
    "organization": "Organization Membership",
    "organization_v2": "Organization Membership",
    "organization_owner": "Organization Owner",
    "platform_administrator": "Platform Administrator",
    "individual_subscription": "Individual Membership",
    "free_trial": "Trial Access",
}
RENEWING = {"active", "trialing"}


class StripeReadUnverified(ValueError):
    """A billing record did not match the authenticated account or requested object."""


def _dict(value):
    return value if isinstance(value, Mapping) else {}


def _object_id(value, prefix):
    if isinstance(value, Mapping):
        value = value.get("id")
    if isinstance(value, str) and re.fullmatch(prefix + r"[A-Za-z0-9_]{1,180}", value):
        return value
    return None


def _check(value, prefix, wanted, live, customer=None):
    if (
        not isinstance(value, Mapping)
        or value.get("livemode") is not live
        or _object_id(value, prefix) is None
        or (wanted is not None and value.get("id") != wanted)
        or (customer is not None and _object_id(value.get("customer"), "cus_") != customer)
    ):
        raise StripeReadUnverified("Provider identity mismatch")
    return value


def _get(stripe_get, resource, **params):
    query = urlencode(params, doseq=True)
    return stripe_get(resource + ("?" + query if query else ""))


def _number(value):
    return value if type(value) in (int, float) and value >= 0 else None


def _string(value):
    return value if isinstance(value, str) and value else None


def _currency(value):
    return value if isinstance(value, str) and re.fullmatch("[a-z]{3}", value) else None


def _stripe_https(value):
    if not isinstance(value, str):
        return None
    try:
        url = urlsplit(value)
        host = url.hostname or ""
        if (
            url.scheme == "https" and host.endswith(".stripe.com")
            and not url.username and not url.password and url.port in (None, 443)
        ):
            return value
    except ValueError:
        pass
    return None


def _member_records(db, uid, now):
    row = db.execute(
        """SELECT provider_subscription_id,provider_customer_id,plan_code,status,period_end
           FROM aneira_subscriptions WHERE user_id=? AND plan_code IN (?,?)
           ORDER BY CASE WHEN status IN ('active','trialing')
                         AND (period_end IS NULL OR period_end>?)
                         THEN 0 ELSE 1 END,updated DESC,provider_subscription_id DESC LIMIT 1""",
        (uid, "individual_monthly", "individual_yearly", now),
    ).fetchone()
    grants = db.execute(
        """SELECT 1 FROM aneira_complimentary_memberships WHERE user_id=?""", (uid,)
    ).fetchone()
    codes = db.execute(
        """SELECT expires FROM aneira_codes WHERE redeemed_by=? AND kind='phoenix'
           AND revoked=0 AND (expires IS NULL OR expires>?)
           ORDER BY CASE WHEN expires IS NULL THEN 0 ELSE 1 END,expires DESC LIMIT 1""",
        (uid, now),
    ).fetchone()
    return (dict(row) if row else None), bool(grants), (dict(codes) if codes else None)


def _benefit(source, label, expires_at=None, discount_cents=None, percent_off=None, currency=None):
    return dict(
        source=source, label=label, expires_at=_number(expires_at),
        discount_cents=_number(discount_cents), percent_off=_number(percent_off),
        currency=_currency(currency),
    )


def _discounts(subscription, now):
    expanded = subscription.get("discounts")
    discounts = list(expanded) if isinstance(expanded, list) else []
    if not discounts and subscription.get("discount"):
        discounts.append(subscription["discount"])
    out = []
    coupon_id = os.environ.get("ANEIRA_STRIPE_OPC_COUPON_ID") or "ANEIRA_OPC_4OFF_FOREVER"
    for item in discounts:
        discount = _dict(item)
        end = _number(discount.get("end"))
        coupon = _dict(discount.get("coupon") or _dict(discount.get("source")).get("coupon"))
        if not coupon or (end is not None and end <= now):
            continue
        # Coupon and promotion identifiers/codes are never exposed to the member.
        partner = coupon.get("id") == coupon_id
        out.append(_benefit(
            "benefit_partner" if partner else "stripe_discount",
            "Benefit Partner Discount" if partner else "Membership Discount",
            end, coupon.get("amount_off"), coupon.get("percent_off"), coupon.get("currency"),
        ))
    return out


def _payment_method(customer, subscription):
    settings = _dict(customer.get("invoice_settings"))
    # This is Stripe's default priority, including legacy card and source objects.
    method = _dict(
        subscription.get("default_payment_method") or subscription.get("default_source")
        or settings.get("default_payment_method") or customer.get("default_source")
    )
    if not method:
        return None
    kind = _string(method.get("type") or method.get("object"))
    details = _dict(method.get(kind)) if kind else {}
    details = details or method
    embedded_customer = method.get("customer")
    if embedded_customer and _object_id(embedded_customer, "cus_") != customer["id"]:
        return None
    brand = _string(details.get("brand") or details.get("bank_name"))
    last4 = details.get("last4")
    if not isinstance(last4, str) or re.fullmatch("[0-9]{4}", last4) is None:
        last4 = None
    return {"type": kind, "brand": brand, "last4": last4} if kind else None


def _invoice_subscription(invoice):
    parent = _dict(invoice.get("parent"))
    details = _dict(parent.get("subscription_details"))
    return _object_id(invoice.get("subscription") or details.get("subscription"), "sub_")


def _ordered_if_owned(inv, expected_sub, expected_customer, live):
    invoice = _check(inv, "in_", None, live, customer=expected_customer)
    if _invoice_subscription(invoice) != expected_sub:
        raise StripeReadUnverified("Invoice belongs to another subscription")
    return invoice


def _invoice_page(stripe_get, sub_id, cust_id, live, after):
    params = dict(customer=cust_id, subscription=sub_id, limit=10)
    # Validate ownership before passing a cursor supplied by the browser upstream.
    if after:
        try:
            _ordered_if_owned(stripe_get("invoices/" + after), sub_id, cust_id, live)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(404, "Invoice page not found.") from exc
        params["starting_after"] = after
    page = _get(stripe_get, "invoices", **params)
    data = _dict(page).get("data")
    if not isinstance(data, list):
        raise StripeReadUnverified("Incomplete invoice page")
    invoices = [_ordered_if_owned(item, sub_id, cust_id, live) for item in data]
    return [
        dict(
            number=_string(inv.get("number")), status=_string(inv.get("status")),
            paid_cents=_number(inv.get("amount_paid")), currency=_currency(inv.get("currency")),
            created_at=_number(inv.get("created")), invoice_url=_stripe_https(inv.get("hosted_invoice_url")),
            invoice_pdf=_stripe_https(inv.get("invoice_pdf")),
        )
        for inv in invoices if inv.get("status") != "draft"
    ], (invoices[-1]["id"] if invoices and page.get("has_more") is True else None)


def _stripe_subscription(stripe_get, sub_id, cust_id, live):
    params = ["default_payment_method", "default_source"]
    try:
        subscription = _get(stripe_get, "subscriptions/" + sub_id, expand=params + ["discounts", "discounts.source.coupon"])
    except RuntimeError:
        # The existing Stripe account can use an older API version with direct coupon objects.
        subscription = _get(stripe_get, "subscriptions/" + sub_id, expand=params + ["discounts"])
    return _check(subscription, "sub_", sub_id, live, customer=cust_id)


def _read_payment_method(stripe_get, subscription, cust_id, live):
    if subscription.get("default_payment_method") or subscription.get("default_source"):
        return _payment_method({"id": cust_id}, subscription)
    customer = _get(stripe_get, "customers/" + cust_id, expand=["invoice_settings.default_payment_method", "default_source"])
    return _payment_method(_check(customer, "cus_", cust_id, live), subscription)


def _normalized_subscription(value, plan_name):
    data = _dict(value.get("items")).get("data") or []
    item = _dict(data[0]) if len(data) == 1 else {}
    price = _dict(item.get("price"))
    recurring = _dict(price.get("recurring"))
    end = _number(item.get("current_period_end") or value.get("current_period_end"))
    status = _string(value.get("status"))
    stops = value.get("cancel_at_period_end") or value.get("cancel_at")
    return dict(
        plan=plan_name,
        status=status,
        billing_cycle=_string(recurring.get("interval")),
        billing_interval_count=_number(recurring.get("interval_count")),
        price_cents=_number(price.get("unit_amount")),
        currency=_currency(price.get("currency")),
        renews_at=(_number(value.get("trial_end")) if status == "trialing" else end)
                  if status in RENEWING and not stops else None,
        ends_at=_number(value.get("ended_at") or value.get("cancel_at") or (end if stops else None)),
    )


def get_account_billing(uid, after=None):
    """Read canonical access plus strictly scoped Stripe details; never performs billing mutations."""
    import membership
    import org_licensing
    import storage

    now = time.time()
    access = membership.access(uid)
    source = access.get("source")
    result = dict(
        membership={"active": bool(access.get("active")), "source": source,
                    "label": ACCESS_LABELS.get(source, "No Active Membership")},
        subscription=None, payment_method=None, invoices=[], benefits=[],
        can_manage_billing=False, billing_data_status="not_linked", next_invoice_cursor=None,
    )
    with storage.connect() as db:
        row, has_grant, phoenix = _member_records(db, uid, now)
    benefits = result["benefits"]
    if has_grant or source == "complimentary":
        benefits.append(_benefit("complimentary", "Complimentary Membership"))
    if phoenix or source == "phoenix":
        benefits.append(_benefit("phoenix", "Phoenix Access", (phoenix or {}).get("expires")))
    org = access if source in ("organization", "organization_v2", "organization_owner") else org_licensing.entitlement(uid)
    if org:
        benefits.append(_benefit("organization", "Organization Membership"))
    if source == "free_trial":
        benefits.append(_benefit("trial", "Trial Access", membership.trial_status(uid).get("expires_at")))
    if not row:
        if after:
            raise HTTPException(404, "Invoice page not found.")
        return result
    plan_name = (membership.PLANS.get(row["plan_code"]) or {}).get("name", "Individual Membership")
    result["subscription"] = dict(
        plan=plan_name, status=row["status"], billing_cycle=None,
        billing_interval_count=None, price_cents=None, currency=None, renews_at=None, ends_at=None,
    )
    result["billing_data_status"] = "unavailable"
    sid = _object_id(row.get("provider_subscription_id"), "sub_")
    cid = _object_id(row.get("provider_customer_id"), "cus_")
    if not sid or not cid or not membership.stripe_available():
        if after:
            raise HTTPException(404, "Invoice page not found.")
        return result
    live = "_live_" in membership._stripe_key()
    if live and os.environ.get("ANEIRA_STRIPE_TEST_ONLY") == "1":
        return result
    stripe_get = membership.stripe_get
    try:
        subscription = _stripe_subscription(stripe_get, sid, cid, live)
        owner = _dict(subscription.get("metadata")).get("user_id")
        if owner is not None and str(owner) != str(uid):
            raise StripeReadUnverified("Account metadata mismatch")
    except (ValueError, RuntimeError):
        if after:
            raise HTTPException(404, "Invoice page not found.")
        return result

    # Use the current provider values, never copy prices from the public catalog.
    result["subscription"] = _normalized_subscription(subscription, plan_name)
    result["billing_data_status"] = "verified"
    # The canonical portal uses the newest linked customer, even if prior plans exist.
    # Only surface that action here if it will operate on the same verified customer.
    with storage.connect() as db:
        portal = db.execute(
            """SELECT provider_customer_id FROM aneira_subscriptions WHERE user_id=?
               AND provider_customer_id IS NOT NULL ORDER BY updated DESC LIMIT 1""", (uid,)
        ).fetchone()
    result["can_manage_billing"] = bool(portal and portal["provider_customer_id"] == cid)
    benefits.extend(_discounts(subscription, now))
    try:
        result["payment_method"] = _read_payment_method(stripe_get, subscription, cid, live)
    except (ValueError, RuntimeError):
        result["billing_data_status"] = "partial"
    try:
        invoices, cursor = _invoice_page(stripe_get, sid, cid, live, after)
        result["invoices"], result["next_invoice_cursor"] = invoices, cursor
    except (ValueError, RuntimeError):
        result["billing_data_status"] = "partial"
    return result


def install_billing(router, member, origin):
    """Expose the member-specific summary. Changes remain in the existing Stripe Portal."""
    @router.get("/api/member-account/billing")
    def billing(
        response: Response,
        viewer=Depends(member),
        after: str | None = Query(default=None, pattern=r"^in_[A-Za-z0-9_]{1,180}$"),
    ):
        response.headers["Cache-Control"] = "private, no-store"
        uid = viewer.get("id") if isinstance(viewer, Mapping) else viewer
        if type(uid) is not int:
            raise HTTPException(401, "Sign in required.")
        return get_account_billing(uid, after=after)
