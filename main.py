from pathlib import Path
from contextlib import asynccontextmanager
import json
from urllib.parse import parse_qs

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from psycopg import Error
from psycopg_pool import PoolClosed, PoolTimeout

from database import (
    SESSION_AGE,
    authenticate_member,
    create_member,
    csrf_token,
    database_connection,
    identify_member,
    initialize_database,
    logout_member,
    member_entitlement,
    open_pool,
    require_csrf,
)
from grief_routes import router as grief_router
from daily_checkin_routes import router as daily_checkin_router
from rumination_routes import router as rumination_router
from sleep_suite_routes import router as sleep_suite_router
from sleep_suite_store import initialize_sleep_suite_schema
from daily_checkin_schema import initialize_daily_checkin_schema
from achievement_center.routes import router as achievement_center_router
from achievement_center.integration import initialize_achievement_center
from sqlalchemy.exc import SQLAlchemyError
import logging

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.database_pool = await open_pool()
    app.state.database_ready = False
    app.state.daily_checkin_ready = False
    app.state.sleep_suite_ready = False
    app.state.achievement_center_engine = None
    if app.state.database_pool is not None:
        try:
            await initialize_database(app.state.database_pool)
            app.state.database_ready = True
        except (Error, PoolClosed, PoolTimeout, RuntimeError, ValueError):
            log.error("ANEIRA PostgreSQL schema initialization failed.")
        if app.state.database_ready:
            try:
                await initialize_daily_checkin_schema(app.state.database_pool)
                app.state.daily_checkin_ready = True
            except (Error, PoolClosed, PoolTimeout, RuntimeError, ValueError):
                log.error("Daily Check-In schema is unavailable.")
            try:
                await initialize_sleep_suite_schema(app.state.database_pool)
                app.state.sleep_suite_ready = True
            except (Error, PoolClosed, PoolTimeout, RuntimeError, ValueError):
                log.error("Sleep Suite schema is unavailable.")
            try:
                app.state.achievement_center_engine = await initialize_achievement_center(app.state.database_pool)
            except (SQLAlchemyError, Error, PoolClosed, PoolTimeout, RuntimeError, ValueError):
                log.error("Achievement Center schema is unavailable.")
    try:
        yield
    finally:
        if app.state.achievement_center_engine is not None:
            await app.state.achievement_center_engine.dispose()
        if app.state.database_pool is not None:
            await app.state.database_pool.close()


app = FastAPI(title="ANEIRA", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.include_router(grief_router)
app.include_router(daily_checkin_router)
app.include_router(rumination_router)
app.include_router(sleep_suite_router)
app.include_router(achievement_center_router)
ROOT = Path(__file__).parent
app.mount("/static/sleep-suite/assets", StaticFiles(directory=ROOT / "frontend" / "static" / "sleep-suite" / "assets"), name="sleep_suite_assets")
ROUTES = json.loads((ROOT / "routes.json").read_text())


@app.middleware("http")
async def canonical_public_domain(request: Request, call_next):
    if (
        request.url.hostname == "amiera-qzt4.onrender.com"
        and request.method in ("GET", "HEAD")
        and request.url.path not in ("/health", "/healthz")
        and not request.url.path.startswith("/api/")
    ):
        target = request.url.replace(scheme="https", netloc="aneiraapp.com")
        return RedirectResponse(str(target), status_code=308)
    return await call_next(request)


@app.middleware("http")
async def private_grief_cache_control(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(("/api/grief/", "/api/achievement/", "/api/sleep-suite/")):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
@app.get("/healthz")
def health():
    return {"status": "ok", "mode": "foundation"}

@app.post("/api/billing/stripe/webhook")
def billing_unavailable():
    return JSONResponse({"detail": "Billing integration temporarily unavailable"}, status_code=503)

@app.get("/assets/css/design-system.css", include_in_schema=False)
def design_system_stylesheet():
    return FileResponse(ROOT / "assets" / "css" / "design-system.css", media_type="text/css")

@app.get("/assets/design/quilted-ivory.svg", include_in_schema=False)
def quilted_ivory_texture():
    return FileResponse(ROOT / "assets" / "design" / "quilted-ivory.svg", media_type="image/svg+xml")

@app.get("/assets/design/day-streak-medallion.webp", include_in_schema=False)
def day_streak_medallion():
    return FileResponse(ROOT / "assets" / "design" / "day-streak-medallion.webp", media_type="image/webp")

@app.get("/assets/js/design-system.js", include_in_schema=False)
def design_system_script():
    return FileResponse(ROOT / "assets" / "js" / "design-system.js", media_type="text/javascript")

app.add_api_route("/assets/css/master-luxury.css", lambda: FileResponse(ROOT / "assets" / "css" / "master-luxury.css", media_type="text/css"), methods=["GET"], include_in_schema=False, name="master_luxury_stylesheet")
app.add_api_route("/assets/js/master-theme.js", lambda: FileResponse(ROOT / "assets" / "js" / "master-theme.js", media_type="text/javascript"), methods=["GET"], include_in_schema=False, name="master_theme_script")

@app.get("/static/css/achievement_center.css", include_in_schema=False)
def achievement_center_stylesheet():
    return FileResponse(ROOT / "frontend" / "static" / "css" / "achievement_center.css", media_type="text/css")

@app.get("/static/js/achievement_center.js", include_in_schema=False)
def achievement_center_script():
    return FileResponse(ROOT / "frontend" / "static" / "js" / "achievement_center.js", media_type="application/javascript")

@app.get("/static/css/daily_checkoff.css", include_in_schema=False)
def daily_checkoff_stylesheet():
    return FileResponse(ROOT / "frontend" / "static" / "css" / "daily_checkoff.css", media_type="text/css")

@app.get("/static/js/daily_checkoff.js", include_in_schema=False)
def daily_checkoff_script():
    return FileResponse(ROOT / "frontend" / "static" / "js" / "daily_checkoff.js", media_type="application/javascript")

async def _form_values(request: Request):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type == "application/json":
        try:
            payload = await request.json()
        except ValueError:
            raise HTTPException(400, "Invalid request.") from None
        if not isinstance(payload, dict):
            raise HTTPException(400, "Invalid request.")
        return payload, False
    if content_type == "application/x-www-form-urlencoded":
        try:
            fields = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True, max_num_fields=20)
        except (UnicodeDecodeError, ValueError):
            raise HTTPException(400, "Invalid request.") from None
        return {key: values[-1] for key, values in fields.items()}, True
    raise HTTPException(415, "Unsupported request format.")


def _session_cookie(response: Response, request: Request, token: str):
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme).split(",", 1)[0].strip()
    response.set_cookie(
        "aneira_session",
        token,
        httponly=True,
        secure=scheme == "https",
        samesite="lax",
        max_age=SESSION_AGE,
        path="/",
    )


def _clear_session_cookie(response: Response):
    response.delete_cookie("aneira_session", httponly=True, samesite="lax", path="/")


def _csrf_cookie(response: Response, request: Request, token: str):
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme).split(",", 1)[0].strip()
    response.set_cookie(
        "aneira_csrf",
        token,
        httponly=False,
        secure=scheme == "https",
        samesite="lax",
        max_age=3600,
        path="/",
    )


def page_handler(spec, has_id=False):
    async def page(request: Request):
        # Private operational pages remain closed until verified role authentication is implemented.
        is_guest_grief = spec["file"] == "pages/grief-hub.html"
        if spec["access"] not in ("public", "member") and not is_guest_grief:
            return HTMLResponse("Authentication required", status_code=401, headers={"Cache-Control": "no-store"})
        html = (ROOT / spec["file"]).read_text()
        design_exceptions = {
            "pages/home.html",
            "pages/domestic-violence-hub.html",
            "pages/grief-hub.html",
            "pages/breathing-bubble.html",
            "pages/sleep-soundscapes.html",
            "pages/rumination-hub.html",
            "rumination_hub/emotion.html",
            "rumination_hub/hypnosis.html",
            "rumination_hub/shuffle.html",
        }
        if spec["file"] not in design_exceptions | {"pages/achievement-center.html", "pages/daily-check-off.html"}:
            html = html.replace('<html lang="en">', '<html lang="en" data-aneira-master="artwork">', 1)
        if spec["file"] not in design_exceptions | {"pages/achievement-center.html"}:
            html = html.replace("</body>", '<script defer src="/assets/js/design-system.js"></script>\n</body>', 1)
        response = HTMLResponse(html, headers={"Cache-Control": "no-store", "X-ANEIRA-Access": spec["access"]})
        if spec["file"] in ("pages/member-sign-in.html", "pages/become-a-member.html", "pages/grief-hub.html"):
            token = csrf_token()
            if spec["file"] == "pages/member-sign-in.html":
                html = html.replace(
                    '<form id="sign-in-form" method="post" action="/member-sign-in">',
                    f'<form id="sign-in-form" method="post" action="/member-sign-in"><input type="hidden" name="csrf_token" value="{token}">',
                    1,
                )
            elif spec["file"] == "pages/become-a-member.html":
                html = html.replace(
                    '<form id="member-registration-form" method="post" action="/api/register">',
                    f'<form id="member-registration-form" method="post" action="/api/register"><input type="hidden" name="csrf_token" value="{token}">',
                    1,
                )
            response = HTMLResponse(html, headers={"Cache-Control": "no-store", "X-ANEIRA-Access": spec["access"]})
            _csrf_cookie(response, request, token)
        if spec["access"] == "member" and not is_guest_grief:
            pool = request.app.state.database_pool
            if pool is None or not request.app.state.database_ready:
                return HTMLResponse("Database temporarily unavailable.", status_code=503, headers={"Cache-Control": "no-store"})
            try:
                async with database_connection(request) as connection:
                    member = await identify_member(connection, request.cookies.get("aneira_session"))
                    if not member:
                        return RedirectResponse("/member-sign-in", status_code=303, headers={"Cache-Control": "no-store"})
                    entitlement = await member_entitlement(connection, member[0])
                    if not entitlement["active"]:
                        return HTMLResponse("Membership access is unavailable.", status_code=403, headers={"Cache-Control": "no-store"})
                    if spec["file"] in {"pages/rumination-hub.html", "rumination_hub/emotion.html",
                                        "rumination_hub/hypnosis.html", "rumination_hub/shuffle.html", "pages/sleep-soundscapes.html"} and not request.cookies.get("aneira_csrf"):
                        _csrf_cookie(response, request, csrf_token())
            except HTTPException as error:
                return HTMLResponse(error.detail, status_code=error.status_code, headers={"Cache-Control": "no-store"})
        return response
    if not has_id:
        return page

    async def page_with_id(id: str, request: Request):
        return await page(request)

    return page_with_id

for route, spec in ROUTES.items():
    if route.startswith("/admin/partners/"):
        spec = {**spec, "access": "partner-administration"}
    app.add_api_route(route, page_handler(spec, "{id}" in route), methods=["GET"], name=route)


@app.post("/member-sign-in", include_in_schema=False)
async def member_sign_in(request: Request):
    payload, is_form = await _form_values(request)
    await require_csrf(request, payload.get("csrf_token"))
    pool = request.app.state.database_pool
    if pool is None or not request.app.state.database_ready:
        raise HTTPException(503, "Database temporarily unavailable.")
    async with database_connection(request) as connection:
        member_id, token = await authenticate_member(
            connection,
            payload.get("email", ""),
            payload.get("password", ""),
            request.cookies.get("aneira_session"),
        )
    response = RedirectResponse("/member-home", status_code=303) if is_form else JSONResponse({"authenticated": True})
    _session_cookie(response, request, token)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/login", include_in_schema=False)
async def api_login(request: Request):
    return await member_sign_in(request)


@app.post("/api/register", include_in_schema=False)
async def member_register(request: Request):
    payload, is_form = await _form_values(request)
    await require_csrf(request, payload.get("csrf_token"))
    pool = request.app.state.database_pool
    if pool is None or not request.app.state.database_ready:
        raise HTTPException(503, "Database temporarily unavailable.")
    try:
        async with database_connection(request) as connection:
            _, token = await create_member(
                connection,
                payload.get("email", ""),
                payload.get("password", ""),
                request.cookies.get("aneira_session"),
            )
    except ValueError as error:
        raise HTTPException(400, str(error)) from None
    response = RedirectResponse("/member-sign-in", status_code=303) if is_form else JSONResponse({"created": True}, status_code=201)
    _session_cookie(response, request, token)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/logout", include_in_schema=False)
async def api_logout(request: Request):
    payload, _ = await _form_values(request)
    await require_csrf(request, payload.get("csrf_token"))
    pool = request.app.state.database_pool
    if pool is None or not request.app.state.database_ready:
        raise HTTPException(503, "Database temporarily unavailable.")
    async with database_connection(request) as connection:
        await logout_member(connection, request.cookies.get("aneira_session"))
    response = JSONResponse({"authenticated": False}, headers={"Cache-Control": "no-store"})
    _clear_session_cookie(response)
    return response


@app.get("/api/me", include_in_schema=False)
async def api_me(request: Request):
    async with database_connection(request) as connection:
        member = await identify_member(connection, request.cookies.get("aneira_session"))
        if not member:
            raise HTTPException(401, "Sign in to continue.")
        entitlement = await member_entitlement(connection, member[0])
        return JSONResponse(
            {"authenticated": True, "membership_active": entitlement["active"]},
            headers={"Cache-Control": "no-store"},
        )
