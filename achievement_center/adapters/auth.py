"""Fail-closed adapter using the existing verified ANEIRA session and entitlement."""
from typing import Callable, Optional
from fastapi import HTTPException, Request, Response
from database import database_connection, require_member, require_csrf, csrf_token

_session_resolver: Optional[Callable] = None

def register_session_resolver(fn: Callable) -> None:
    global _session_resolver
    _session_resolver = fn

async def existing_session(request: Request):
    async with database_connection(request) as conn:
        member = await require_member(request, conn, entitlement=True)
        if request.method not in ("GET", "HEAD"):
            await require_csrf(request)
        return str(member[0])

async def resolve_member_id(request: Request, response: Response) -> str:
    if not request.cookies.get("aneira_session"):
        raise HTTPException(401, "Sign in to continue.", headers={"Cache-Control": "no-store"})
    if _session_resolver is None:
        raise HTTPException(401, "Authenticated ANEIRA member session required.")
    member_id = await _session_resolver(request)
    if not member_id:
        raise HTTPException(401, "Sign in to continue.")
    response.headers["Cache-Control"] = "no-store"
    if request.method == "GET" and not request.cookies.get("aneira_csrf"):
        scheme = request.headers.get("x-forwarded-proto", request.url.scheme).split(",", 1)[0].strip()
        response.set_cookie("aneira_csrf", csrf_token(), httponly=False, secure=scheme == "https", samesite="lax", max_age=3600, path="/")
    return str(member_id)
