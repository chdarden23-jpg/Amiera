"""Rumination-only exact static routes and authenticated Reality Check adapter."""
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from database import database_connection, require_member, require_csrf
from daily_checkin_gemini import GeminiDailyProvider
from daily_checkin_intelligence import IntelligenceUnavailable

router = APIRouter()
ROOT = Path(__file__).parent / "rumination_hub"

def register_asset(path, mime):
    def asset():
        return FileResponse(ROOT / path, media_type=mime)
    router.add_api_route("/rumination-hub/" + path, asset, methods=["GET"],
                         include_in_schema=False, name="rumination_asset_" + path)

for _path, _mime in (
    ("style.css", "text/css"),
    ("app.js", "application/javascript"),
    ("connections.js", "application/javascript"),
    ("engine.js", "application/javascript"),
    ("assets/hub.webp", "image/webp"),
    ("assets/emotion.webp", "image/webp"),
    ("assets/hypnosis.webp", "image/webp"),
    ("assets/shuffle.webp", "image/webp"),
):
    register_asset(_path, _mime)

INSTRUCTION = (
    "Provide a genuine ANEIRA Emotion vs. Logic reality check on the member's thought and context. "
    "Challenge assumptions, examine the evidence provided, distinguish established facts from "
    "interpretations and emotions, identify uncertainties, and offer clear reasoning tied to the "
    "member's actual circumstances. Do not invent facts or claim another person's intentions are known. "
    "Return your natural, personalized analysis as the response text; do not use a fixed template."
)

@router.post("/api/rumination/reality-check")
async def reality_check(request: Request):
    headers = {"Cache-Control": "no-store"}
    if not request.cookies.get("aneira_session"):
        raise HTTPException(401, "Sign in to continue.", headers=headers)
    async with database_connection(request) as conn:
        await require_member(request, conn, entitlement=True)
        await require_csrf(request)
    try:
        payload = await request.json()
    except (ValueError, UnicodeError):
        raise HTTPException(422, "Invalid Reality Check submission.", headers=headers) from None
    thought = payload.get("thought") if isinstance(payload, dict) else None
    if not isinstance(thought, str) or not thought.strip():
        raise HTTPException(422, "Enter a thought to continue.", headers=headers)
    try:
        response = await GeminiDailyProvider().generate(INSTRUCTION, {"thought": thought}, "response")
    except IntelligenceUnavailable:
        raise HTTPException(503, "Reality Check intelligence is temporarily unavailable.", headers=headers) from None
    if not response.strip():
        raise HTTPException(503, "Reality Check returned no response.", headers=headers)
    return JSONResponse({"response": response}, headers=headers)
