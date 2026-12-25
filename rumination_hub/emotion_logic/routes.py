from pathlib import Path

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, field_validator

from . import storage
from .llm_bridge import analyze

router = APIRouter(tags=["Emotion vs. Logic"])
BASE_DIR = Path(__file__).resolve().parent


class AnalysisRequest(BaseModel):
    message: str
    context: str = ""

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


@router.post("/api/analyze", response_class=JSONResponse)
def api_analyze(request: AnalysisRequest, x_history_key: str = Header(...)) -> JSONResponse:
    key = _history_key(x_history_key)
    result = analyze(request.message, request.context)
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
