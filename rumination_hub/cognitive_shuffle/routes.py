from pathlib import Path
import math

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse, JSONResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape

from .engine import CognitiveShuffleConfig, WORD_POOLS, build_anti_cluster_sequence, build_recorded_session, RECORDED_WORDS

router = APIRouter(tags=["Cognitive Shuffle"])
ROOT = Path(__file__).resolve().parents[2]
templates = Environment(
    loader=FileSystemLoader(ROOT / "templates"),
    autoescape=select_autoescape(["html"]),
)


@router.get("/", response_class=HTMLResponse)
async def shuffle_page() -> HTMLResponse:
    return HTMLResponse(templates.get_template("rumination/cognitive_shuffle_widget.html").render(
        config=CognitiveShuffleConfig()
    ))


@router.get("/api/session", response_class=JSONResponse)
async def api_generate_session(
    duration_sec: int = Query(CognitiveShuffleConfig.duration_sec, gt=0),
    inter_word_gap_sec: float = Query(CognitiveShuffleConfig.word_gap_sec, gt=0, allow_inf_nan=False),
    speech_rate: float = Query(0.88, ge=0.65, le=1.25),
    count: int | None = Query(None, ge=1),
    pool_name: str = Query("everyday_objects"),
    seed: int | None = Query(None),
    unique: bool = Query(False),
) -> JSONResponse:
    if pool_name not in WORD_POOLS:
        return JSONResponse({"detail": "Unknown word pool"}, status_code=400)
    if count is None and not math.isfinite(duration_sec / inter_word_gap_sec):
        return JSONResponse({"detail": "Duration and gap produce an invalid word count"}, status_code=422)
    target = count if count is not None else math.ceil(duration_sec / inter_word_gap_sec)
    recorded = pool_name == "everyday_objects" and (unique or duration_sec in (90, 120, 180))
    if recorded:
        words = build_recorded_session(target, seed)
        bank_size = len(RECORDED_WORDS)
    else:
        # Compatibility for the old developer-only extended duration/pool API.
        sequence = build_anti_cluster_sequence(pool_name, target, seed if seed is not None else 42)
        words = [{"index": i, "word": word, "category": pool_name} for i, word in enumerate(sequence)]
        bank_size = len(WORD_POOLS[pool_name])
    return JSONResponse({
        "duration_sec": duration_sec,
        "inter_word_gap_sec": inter_word_gap_sec,
        "speech_rate": speech_rate,
        "word_count": len(words),
        "bank_size": bank_size,
        "words": words,
    })
