"""Authenticated account controls, reusing ANEIRA storage and session contracts."""
from __future__ import annotations

import hmac
import json
import logging
import os
import re
import secrets
import smtplib
import time
from email.message import EmailMessage
from pathlib import Path
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

from aneira_admin_billing import BillingUnverified, StripeMemberships, TERMINAL, _id

LOG = logging.getLogger(__name__)
ROOT = Path(__file__).with_name("account_ui")
PROFILE_KIND = "member_account_profile"
EMAIL_KIND = "member_account_verification"
EMAIL_KEY = "pending"
EMAIL_PATTERN = re.compile(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", re.ASCII)
MAIL_FIELDS = ("ANEIRA_SMTP_HOST", "ANEIRA_SMTP_USER", "ANEIRA_SMTP_PASSWORD", "ANEIRA_SMTP_FROM")
STYLES = ("natural", "direct", "analytical", "casual", "humorous", "reflective")
DETAILS = ("concise", "balanced", "in_depth")


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Profile(Input):
    full_name: str = Field(max_length=120)
    preferred_name: str = Field(max_length=80)


class PasswordChange(Input):
    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=8, max_length=1024)


class Reauthenticate(Input):
    password: str = Field(min_length=1, max_length=1024)


class EmailRequest(Input):
    new_email: str = Field(min_length=3, max_length=254)
    current_password: str = Field(min_length=1, max_length=1024)


class EmailConfirm(Input):
    old_code: str = Field(pattern=r"^[0-9]{8}$")
    new_code: str = Field(pattern=r"^[0-9]{8}$")
    current_password: str = Field(min_length=1, max_length=1024)


class Preferences(Input):
    theme: Literal["classic", "contrast"] | None = None
    global_theme: Literal["botanical", "amethyst", "charcoal"] | None = None
    home_widgets: list[str] | None = Field(default=None,min_length=4,max_length=4)
    voice_enabled: bool | None = None
    style: Literal["natural", "direct", "analytical", "casual", "humorous", "reflective"] | None = None
    detail: Literal["concise", "balanced", "in_depth"] | None = None
    memory_enabled: bool | None = None
    playback_rate: float | None = Field(default=None, ge=0.75, le=1.2, allow_inf_nan=False)


class SupportMessage(Input):
    category: Literal["Account & Billing","Technical Support","Report a Problem","Feedback"]
    message: str = Field(min_length=5,max_length=2000)


class DeleteAccount(Input):
    confirmation: Literal["DELETE MY ACCOUNT"]
    current_password: str = Field(min_length=1, max_length=1024)


def _locked_user(db, user):
    # Lock against competing profile mutations and signup checkout FK inserts.
    db.execute("UPDATE users SET email=email WHERE id=? AND disabled=0", (user,))
    person = db.execute("SELECT email,role,password_hash FROM users WHERE id=? AND disabled=0", (user,)).fetchone()
    if not person:
        raise HTTPException(401, "Sign in to manage your account.")
    return person


def _load_record(storage, db, user, kind, key):
    row = db.execute("SELECT payload FROM records WHERE user_id=? AND kind=? AND item_key=?", (user, kind, key)).fetchone()
    return json.loads(storage.FERNET.decrypt(row["payload"])) if row else None


def _save_record(storage, db, user, kind, key, value):
    encoded = storage.FERNET.encrypt(json.dumps(value, ensure_ascii=False).encode())
    db.execute(
        "INSERT INTO records(user_id,kind,item_key,payload,updated) VALUES(?,?,?,?,?) "
        "ON CONFLICT(user_id,kind,item_key) DO UPDATE SET payload=excluded.payload,updated=excluded.updated",
        (user, kind, key, encoded, time.time()),
    )


def _mail_ready():
    return all(os.environ.get(field, "").strip() for field in MAIL_FIELDS)


def _send_codes(old, new, old_code, new_code):
    # Use the same authenticated TLS relay as the existing password reset flow.
    with smtplib.SMTP_SSL(os.environ["ANEIRA_SMTP_HOST"], int(os.environ.get("ANEIRA_SMTP_PORT", "465")), timeout=10) as smtp:
        smtp.login(os.environ["ANEIRA_SMTP_USER"], os.environ["ANEIRA_SMTP_PASSWORD"])
        for address, code in ((old, old_code), (new, new_code)):
            m = EmailMessage()
            m["From"] = os.environ["ANEIRA_SMTP_FROM"]
            m["To"] = address
            m["Subject"] = "Confirm your ANEIRA email change"
            m.set_content(f"Your ANEIRA verification code is {code}. It expires in 15 minutes. If you did not request this change, ignore this message.")
            smtp.send_message(m)


def _stripe_check(db, m, user, email):
    """Read-only verification. Self-service deletion never changes Stripe billing."""
    db.execute("UPDATE aneira_signup_checkout SET attempt=attempt WHERE user_id=?", (user,))
    checkout = db.execute("SELECT session_id FROM aneira_signup_checkout WHERE user_id=?", (user,)).fetchone()
    rows = db.execute("SELECT provider_subscription_id,provider_customer_id FROM aneira_subscriptions WHERE user_id=?", (user,)).fetchall()
    if checkout is not None and not checkout["session_id"]:
        raise BillingUnverified()
    if not m.stripe_available():
        raise BillingUnverified()
    key = m._stripe_key()
    with httpx.Client(base_url="https://api.stripe.com/v1/", auth=(key, ""), timeout=10) as client:
        stripe = StripeMemberships(client, key.startswith(("sk_live_", "rk_live_")))
        customers = {c["id"] for c in stripe.pages("customers", "cus_", email=email) if (c.get("email") or "").lower() == email.lower()}
        linked = {_id(r["provider_subscription_id"],"sub_"):r["provider_customer_id"] for r in rows}
        if checkout:
            sid = _id(checkout["session_id"], "cs_")
            session = stripe.request("GET", "checkout/sessions/"+sid)
            stripe.checked(session, "cs_", sid)
            if str(session.get("client_reference_id")) != str(user):
                raise BillingUnverified()
            if session.get("status") == "open":
                raise HTTPException(409, "Finish or let your open checkout expire before deleting this account.")
            if session.get("status") == "complete":
                linked.setdefault(_id(session.get("subscription"), "sub_"), None)
            elif session.get("status") != "expired":
                raise BillingUnverified()
        found = {}
        for ident, expected in linked.items():
            sub = stripe.request("GET", "subscriptions/"+ident)
            stripe.checked(sub, "sub_", ident)
            customer = _id(sub.get("customer"), "cus_")
            if expected and expected != customer:
                raise BillingUnverified()
            customers.add(customer)
            found[ident] = sub
        for customer in customers:
            for sub in stripe.pages("subscriptions", "sub_", customer=customer, status="all"):
                if sub.get("customer") != customer:
                    raise BillingUnverified()
                found.setdefault(sub["id"],sub)
        for sub in found.values():
            if sub.get("status") not in TERMINAL:
                raise HTTPException(409, "Manage or cancel active billing before deleting your ANEIRA account.")


def install_account(runtime):
    from aneira_member_billing import install_billing
    from aneira_member_directory import install_directory
    from aneira_member_records import install_records
    from aneira_member_reminders import Store, install_reminders
    reminder_store = Store(runtime.storage.connect)
    import freestyle_intelligence
    import org_licensing

    app, storage, membership = runtime.app, runtime.storage, runtime.membership
    member = runtime.uid
    router = APIRouter()

    def origin(request):
        # Mutations and personalized recommendation requests must originate on ANEIRA.
        site = request.headers.get("origin")
        host = request.headers.get("host")
        if not host or site != f"https://{host}":
            if not (os.environ.get("ANEIRA_INSECURE_LOCAL")=="1" and host and site==f"http://{host}" and request.url.hostname in ("testserver","localhost","127.0.0.1")):
                raise HTTPException(403, "Invalid request origin.")

    def verify(request, row, password):
        key = runtime.login_attempt_key(request, row["email"])
        if runtime.login_blocked(key):
            raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
        if not storage.check_pw(password, row["password_hash"]):
            runtime.record_login_attempt(key, False)
            raise HTTPException(403, "The current password is incorrect.")
        runtime.record_login_attempt(key, True)

    def check_session(db, request, user):
        token = request.cookies.get("aneira_session")
        if not token or not db.execute("SELECT 1 FROM sessions WHERE user_id=? AND token_hash=? AND expires>?",
                                       (user,storage.digest(token),time.time())).fetchone():
            raise HTTPException(401,"Sign in to manage your account.")
        return storage.digest(token)

    def invalidate_resets(db,user):
        db.execute("DELETE FROM resets WHERE user_id=?", (user,))

    def rotate(db, user, response, request):
        token=secrets.token_urlsafe(40)
        db.execute("DELETE FROM sessions WHERE user_id=?", (user,))
        db.execute("INSERT INTO sessions(token_hash,user_id,expires) VALUES(?,?,?)",
                   (storage.digest(token),user,time.time()+storage.SESSION_AGE))
        response.set_cookie("aneira_session",token,httponly=True,secure=runtime.session_cookie_secure(request),
                            samesite="lax",max_age=storage.SESSION_AGE,path="/")

    @app.middleware("http")
    async def member_account_link(request, call_next):
        if request.method in ("GET","HEAD") and request.url.path in ("/dashboard","/dashboard/") and request.query_params.get("view")=="account":
            return RedirectResponse("/my-account",status_code=303,headers={"Cache-Control":"no-store"})
        return await call_next(request)

    native_protected_path = runtime._protected_path
    def protected_path(path,method):
        if path.startswith("/api/member-account/"):
            return False  # Every account endpoint checks the existing session itself. No unpaid tool access.
        return native_protected_path(path,method)
    runtime._protected_path = protected_path

    @router.get("/my-account",include_in_schema=False)
    @router.get("/my-account/",include_in_schema=False)
    def account(request: Request):
        if not storage.identify(request.cookies.get("aneira_session")):
            return RedirectResponse("/login",status_code=303)
        profile = storage.identify_profile(request.cookies.get("aneira_session"))
        if not profile or profile.get("disabled"):
            return RedirectResponse("/login",status_code=303)
        if profile.get("role") == "admin":
            page = (ROOT/"index.html").read_text(encoding="utf-8")
            anchor = '</div>\n<form id="logout-form"'
            previews = ('<details id="administrator-previews"><summary><span><strong>Administrator Previews</strong>'
                        '<small>Private tools awaiting publication.</small></span></summary>'
                        '<div class="panel"><a class="action" href="/stillness-key">The Stillness Key</a>'
                        '<a class="action" href="/betrayal-recovery">Betrayal Recovery</a>'
                        '<a class="action" href="/daily-reflections">Daily Reflection Diary</a>'
                        '<a class="action" href="/disengagement-chamber/">Disengagement Chamber</a></div></details>\n')
            if page.count(anchor) != 1:
                raise RuntimeError("Administrator preview account anchor changed")
            return HTMLResponse(page.replace(anchor, previews + anchor, 1),headers={"Cache-Control":"no-store"})
        return FileResponse(ROOT/"index.html",media_type="text/html",headers={"Cache-Control":"no-store"})

    @router.get("/member-account-static/{asset}",include_in_schema=False)
    def static(asset: str):
        if asset not in ("account.css","account.js"):
            raise HTTPException(404)
        return FileResponse(ROOT/asset)

    def member_profile(user):
        with storage.connect() as db:
            person = db.execute("SELECT email,role FROM users WHERE id=? AND disabled=0", (user,)).fetchone()
            if not person:
                raise HTTPException(401,"Sign in to manage your account.")
            profile = _load_record(storage,db,user,PROFILE_KIND,"current") or {}
            old = _load_record(storage,db,user,"aneira_account_profile","first_name") or {}
        return {"email":person["email"],"full_name":profile.get("full_name",""),
                "preferred_name":profile.get("preferred_name",old.get("first_name","")),
                "email_change_available":person["role"]!="admin" and _mail_ready(),
                "account_deletion_available":person["role"]!="admin"}

    @router.get("/api/member-account/profile")
    def profile(user: int=Depends(member)):
        return member_profile(user)

    @router.patch("/api/member-account/profile")
    def edit_profile(p: Profile, request: Request, user: int=Depends(member)):
        origin(request)
        names={k:" ".join(v.split()) for k,v in p.model_dump().items()}
        with storage.connect() as db:
            _locked_user(db,user)
            check_session(db,request,user)
            _save_record(storage,db,user,PROFILE_KIND,"current",names)
            if names["preferred_name"]:
                _save_record(storage,db,user,"aneira_account_profile","first_name",{"first_name":names["preferred_name"]})
            else:
                db.execute("DELETE FROM records WHERE user_id=? AND kind=? AND item_key=?",
                           (user,"aneira_account_profile","first_name"))
        return member_profile(user)

    @router.post("/api/member-account/password")
    def change_password(p: PasswordChange, request: Request, response: Response, user: int=Depends(member)):
        origin(request)
        with storage.connect() as db:
            row=_locked_user(db,user)
            check_session(db,request,user)
            verify(request,row,p.current_password)
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (storage.pw_hash(p.new_password),user))
            invalidate_resets(db,user)
            db.execute("DELETE FROM records WHERE user_id=? AND kind=? AND item_key=?", (user,EMAIL_KIND,EMAIL_KEY))
            rotate(db,user,response,request)
        return {"updated":True}

    @router.post("/api/member-account/email/request")
    def request_email(p: EmailRequest, request: Request, user: int=Depends(member)):
        origin(request)
        if not _mail_ready():
            raise HTTPException(503,"Email changes are unavailable. Use Help & Support.")
        new=p.new_email.strip().lower()
        if not EMAIL_PATTERN.fullmatch(new) or new==os.environ.get("ANEIRA_ADMIN_EMAIL","").strip().lower():
            raise HTTPException(422,"Enter a different valid email address.")
        one,two=(f"{secrets.randbelow(100000000):08d}" for _ in range(2))
        with storage.connect() as db:
            row=_locked_user(db,user)
            check_session(db,request,user)
            verify(request,row,p.current_password)
            if row["role"]=="admin":
                raise HTTPException(403,"Administrator email is managed separately.")
            old=row["email"]
            if old==new:
                raise HTTPException(422,"Enter a different email address.")
            prior=_load_record(storage,db,user,EMAIL_KIND,EMAIL_KEY) or {}
            now=time.time()
            sends=prior.get("sends",0) if now-prior.get("window",0)<3600 else 0
            if sends>=4 or now-prior.get("issued",0)<60:
                raise HTTPException(429,"Wait before requesting another code.")
            if db.execute("SELECT 1 FROM users WHERE email=?", (new,)).fetchone():
                raise HTTPException(409,"This address cannot be used.")
            pending={"old":old,"new":new,"old_digest":storage.digest(one),"new_digest":storage.digest(two),
                     "expires":now+900,"window":prior.get("window",now) if sends else now,"issued":now,"sends":sends+1,"tries":0}
            _save_record(storage,db,user,EMAIL_KIND,EMAIL_KEY,pending)
        try:
            _send_codes(old,new,one,two)
        except (OSError,ValueError,smtplib.SMTPException):
            LOG.warning("Account email verification relay failed")
            raise HTTPException(503,"Verification email could not be delivered. Please try again.") from None
        return {"sent":True}

    @router.post("/api/member-account/email/confirm")
    def confirm_email(p: EmailConfirm, request: Request, response: Response, user: int=Depends(member)):
        origin(request)
        valid=False
        try:
            with storage.connect() as db:
                row=_locked_user(db,user)
                check_session(db,request,user)
                verify(request,row,p.current_password)
                pending=_load_record(storage,db,user,EMAIL_KIND,EMAIL_KEY) or {}
                if row["role"]=="admin" or row["email"]!=pending.get("old") or pending.get("expires",0)<=time.time() or pending.get("tries",0)>=5:
                    raise HTTPException(409,"Request new verification codes.")
                valid = hmac.compare_digest(pending["old_digest"],storage.digest(p.old_code)) & hmac.compare_digest(pending["new_digest"],storage.digest(p.new_code))
                if not valid:
                    pending["tries"]+=1
                    _save_record(storage,db,user,EMAIL_KIND,EMAIL_KEY,pending)
                else:
                    db.execute("UPDATE aneira_signup_checkout SET attempt=attempt WHERE user_id=?", (user,))
                    checkout=db.execute("SELECT 1 FROM aneira_signup_checkout WHERE user_id=? AND session_id IS NULL", (user,)).fetchone()
                    if checkout:
                        raise HTTPException(409,"Complete the pending checkout before changing your email.")
                    db.execute("UPDATE users SET email=? WHERE id=?", (pending["new"],user))
                    db.execute("DELETE FROM records WHERE user_id=? AND kind=? AND item_key=?", (user,EMAIL_KIND,EMAIL_KEY))
                    invalidate_resets(db,user)
                    rotate(db,user,response,request)
        except storage._pg_integrity_error():
            raise HTTPException(409,"This address cannot be used.") from None
        if not valid:
            raise HTTPException(422,"The verification codes did not match.")
        return {"updated":True}

    @router.get("/api/member-account/preferences")
    def preferences(user: int=Depends(member)):
        saved=storage.load(user,PROFILE_KIND,"appearance") or {}
        voice=freestyle_intelligence.load_preferences(storage,user)
        from aneira_luxury_presentation import load_global_theme
        from aneira_member_home_approved import validated_widgets
        widget_data=storage.load(user,PROFILE_KIND,"home_widgets") or {}
        selected_global_theme=load_global_theme(storage,user)
        return {"home_widgets":validated_widgets(widget_data.get("widgets"),selected_global_theme),"theme":saved.get("theme","classic"),"global_theme":selected_global_theme,"voice_preferences_supported":True,"conversation_preferences_supported":True,
                "voice_enabled":voice["voice_enabled"],"style":voice["style"],"detail":voice["detail"],
                "memory_enabled":voice["memory_enabled"],"playback_rate":voice["voice_rate"],"styles":STYLES,"details":DETAILS}

    @router.patch("/api/member-account/preferences")
    def edit_preferences(p: Preferences, request: Request, user: int=Depends(member)):
        origin(request)
        fields=p.model_dump(exclude_none=True)
        theme=fields.pop("theme",None)
        global_theme=fields.pop("global_theme",None)
        widgets=fields.pop("home_widgets",None)
        if widgets is not None:
            from aneira_member_home_approved import WIDGETS
            if any(key not in WIDGETS for key in widgets):
                raise HTTPException(422,"Unknown homepage tool.")
            storage.save(user,PROFILE_KIND,"home_widgets",{"widgets":widgets})
        if global_theme:
            storage.save(user,PROFILE_KIND,"global_theme",{"theme":global_theme})
        if "playback_rate" in fields:
            fields["voice_rate"]=fields.pop("playback_rate")
        if theme:
            storage.save(user,PROFILE_KIND,"appearance",{"theme":theme})
        if fields:
            freestyle_intelligence.update_preferences(storage,user,fields)
        return preferences(user)

    @router.get("/api/member-account/sessions")
    def sessions(request: Request, user: int=Depends(member)):
        with storage.connect() as db:
            digest=check_session(db,request,user)
            count=db.execute("SELECT count(*) FROM sessions WHERE user_id=? AND token_hash<>? AND expires>?",
                             (user,digest,time.time())).fetchone()[0]
        return {"current":True,"other_sessions":count}

    @router.post("/api/member-account/sessions/revoke-others")
    def revoke(p: Reauthenticate, request: Request, user: int=Depends(member)):
        origin(request)
        with storage.connect() as db:
            row=_locked_user(db,user)
            digest=check_session(db,request,user)
            verify(request,row,p.password)
            db.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?", (user,digest))
        return {"current":True,"other_sessions":0}

    @router.post("/api/member-account/support",status_code=201)
    def support(p: SupportMessage,request: Request,user: int=Depends(member)):
        origin(request)
        body=p.message.strip()
        if len(body)<5:
            raise HTTPException(422,"Enter your support message.")
        person=member_profile(user)
        kind="Member Support: "+p.category
        # Canonical existing inquiry queue, as with the approved contact form.
        # Do not attach journal, mood, account export, or other records.
        contact=person["preferred_name"] or person["full_name"] or "ANEIRA Member"
        ticket=membership.create_inquiry(kind,contact,person["email"],"",body)
        return {"reference":ticket}

    @router.get("/api/member-account/export")
    def export(request: Request,user: int=Depends(member)):
        data=runtime.export(user)
        # Do not export internal short-lived verification secrets.
        data["records"]=[r for r in data["records"] if r["kind"]!=EMAIL_KIND]
        data["profile"]=member_profile(user)
        data["reminder_preferences"]=reminder_store.read(user)
        return Response(json.dumps(data,ensure_ascii=False),media_type="application/json",
                        headers={"Content-Disposition":'attachment; filename="ANEIRA-account-export.json"'})

    @router.get("/api/export",include_in_schema=False)
    def native_export(user: int=Depends(member)):
        data=runtime.export(user)
        data["records"]=[r for r in data["records"] if r["kind"]!=EMAIL_KIND]
        return data

    @router.delete("/api/member-account/account")
    @router.delete("/api/account",include_in_schema=False)
    def delete_account(p: DeleteAccount, request: Request,response: Response,user: int=Depends(member)):
        origin(request)
        if membership.owned_organizations(user) or org_licensing.list_owned(user):
            raise HTTPException(409,"Contact Support before deleting your organization owner account.")
        with storage.connect() as db:
            row=_locked_user(db,user)
            check_session(db,request,user)
            verify(request,row,p.current_password)
            if row["role"]=="admin":
                raise HTTPException(403,"Administrator accounts are managed separately.")
            try:
                _stripe_check(db,membership,user,row["email"])
            except (BillingUnverified,httpx.HTTPError,ValueError):
                raise HTTPException(503,"We couldn’t verify billing. No account data was deleted.") from None
            db.execute("DELETE FROM users WHERE id=?", (user,))
        response.delete_cookie("aneira_session",path="/")
        return {"deleted":True}

    # Replace the old session-only deletion endpoint with the same protected contract.
    app.router.routes[:]=[
        r for r in app.router.routes if not
        ((getattr(r,"path","")=="/api/account" and "DELETE" in (getattr(r,"methods",None) or ())) or
         (getattr(r,"path","")=="/api/export" and "GET" in (getattr(r,"methods",None) or ())))
    ]
    sections={"profile":"personal-profile","membership":"membership-information","progress":"my-progress",
              "library":"my-library","preferences":"personalization","reminders":"notifications","privacy":"privacy-security",
              "support":"help-support","benefits":"member-benefits","legal":"legal-information","signout":"sign-out"}
    install_directory(router,member,origin,section_ids=sections,catalog=(),hide_private_previews=True)
    install_billing(router,member,origin)
    install_records(router,member,origin)
    install_reminders(router,member,origin,app=app,store=reminder_store)
    app.include_router(router)
