"""Exact Sleep Suite routes mounted on the existing ANEIRA app."""
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from database import database_connection, require_member, require_csrf
from core.aneira_sleep_suite.api_adapter import build_fastapi_router
from core.aneira_sleep_suite.configured_registry import load_registry
from sleep_suite_store import PostgresSleepSuitePersistenceAdapter

async def get_current_member_id(request: Request):
    if not request.cookies.get("aneira_session"):
        raise HTTPException(401,"Sign in to continue.")
    async with database_connection(request) as conn:
        member=await require_member(request,conn,entitlement=True)
        if request.method not in ("GET","HEAD"):
            await require_csrf(request)
    if not getattr(request.app.state,"sleep_suite_ready",False):
        raise HTTPException(503,"Sleep Suite persistence is unavailable.")
    return member[0]

router = APIRouter()
registry = load_registry()
router.include_router(build_fastapi_router(registry=registry,persistence_context=PostgresSleepSuitePersistenceAdapter.bind,get_current_member_id=get_current_member_id))
ROOT=Path(__file__).resolve().parent/"experience"

def asset(path,mime):
    def serve():
        return FileResponse(ROOT/path,media_type=mime)
    router.add_api_route("/sleep-suite/"+path,serve,methods=["GET"],include_in_schema=False,name="sleep_suite_asset_"+path)

for path,mime in (
    ("css/theme_tokens.css","text/css"),("css/sleep_suite_shell.css","text/css"),
    ("js/app.js","application/javascript"),("js/persistence_adapter.js","application/javascript"),
    ("js/registry_client.js","application/javascript"),("js/playback_engine.js","application/javascript"),("js/mixer_engine.js","application/javascript"),
):
    asset(path,mime)
