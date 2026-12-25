from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse

from .word_engine import ALLOWED_DURATIONS_SEC, WORD_BANK, AntiClusteringScheduler, estimate_word_count

router = APIRouter(tags=["Cognitive Shuffle"])
BASE_DIR = Path(__file__).resolve().parent


@router.get("/", response_class=HTMLResponse)
async def shuffle_page() -> HTMLResponse:
    return HTMLResponse((BASE_DIR / "templates" / "shuffle.html").read_text(encoding="utf-8"))


@router.get("/api/session", response_class=JSONResponse)
async def api_generate_session(
    duration_sec: int = Query(180),
    inter_word_gap_sec: float = Query(2.4, ge=1.0, le=6.0),
    speech_rate: float = Query(0.88, ge=0.65, le=1.25),
    count: int | None = Query(None, ge=1, le=len(WORD_BANK)),
) -> JSONResponse:
    if duration_sec not in ALLOWED_DURATIONS_SEC:
        raise HTTPException(400, detail=f"duration_sec must be one of {list(ALLOWED_DURATIONS_SEC)}")
    target = count if count is not None else estimate_word_count(duration_sec, inter_word_gap_sec, speech_rate)
    words = AntiClusteringScheduler().generate_session(target)
    return JSONResponse({
        "duration_sec": duration_sec,
        "allowed_durations_sec": list(ALLOWED_DURATIONS_SEC),
        "inter_word_gap_sec": inter_word_gap_sec,
        "speech_rate": speech_rate,
        "word_count": len(words),
        "bank_size": len(WORD_BANK),
        "words": words,
    })
