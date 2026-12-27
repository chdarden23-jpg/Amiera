from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

from . import storage
from .llm_bridge import analyze
from .semantic_analysis import LogicAIUnavailable

router = APIRouter(tags=["Emotion vs. Logic"])
BASE_DIR = Path(__file__).resolve().parent


class AnalysisRequest(BaseModel):
    message: str = Field(max_length=12000)
    context: str = Field(default="", max_length=32000)
    previous_reply: str = Field(default="", max_length=4000)
    local_time: str = Field(default="", max_length=80)

    @field_validator("message")
    @classmethod
    def message_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Please enter a message.")
        return value.strip()


def _history_key(key: str) -> str:
    if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
        raise HTTPException(400, detail="Invalid history key")
    return key


@router.get("/", response_class=HTMLResponse)
async def emotion_logic_page() -> HTMLResponse:
    return HTMLResponse((BASE_DIR / "templates" / "emotion_logic.html").read_text(encoding="utf-8"))


def _member_transport(http_request: Request):
    # The standalone package is exercised without the production app. In the
    # installed ANEIRA runtime reuse the established session and entitlement,
    # and the exact existing server-side Gemini transport (no new credentials).
    try:
        from interactive_journal_engine import _generate_journal_payload
    except ModuleNotFoundError as exc:
        if exc.name == "interactive_journal_engine":
            return None
        raise
    import storage as member_storage
    import membership
    profile = member_storage.identify_profile(http_request.cookies.get("aneira_session"))
    if not profile:
        raise HTTPException(401, detail="Sign in required")
    if profile["role"] != "admin" and not membership.access(profile["id"])["active"]:
        raise HTTPException(403, detail="Active ANEIRA membership required")
    return _generate_journal_payload


@router.post("/api/analyze", response_class=JSONResponse)
def api_analyze(request: AnalysisRequest, http_request: Request, x_history_key: str = Header(...)) -> JSONResponse:
    key = _history_key(x_history_key)
    transport = _member_transport(http_request)
    try:
        result = analyze(request.message, request.context, transport=transport, previous_reply=request.previous_reply, local_time=request.local_time)
    except LogicAIUnavailable as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    result["id"] = storage.save_turn(key, request.message, result)
    return JSONResponse(result, headers={"Cache-Control": "no-store"})


@router.get("/api/history", response_class=JSONResponse)
def api_history(x_history_key: str = Header(...)) -> JSONResponse:
    return JSONResponse({"turns": storage.list_turns(_history_key(x_history_key))}, headers={"Cache-Control": "no-store"})


@router.delete("/api/history/{record_id}", response_class=JSONResponse)
def api_delete_history(record_id: int, x_history_key: str = Header(...)) -> JSONResponse:
    if not storage.delete_turn(_history_key(x_history_key), record_id):
        raise HTTPException(404, detail="Record not found")
    return JSONResponse({"deleted": True}, headers={"Cache-Control": "no-store"})
