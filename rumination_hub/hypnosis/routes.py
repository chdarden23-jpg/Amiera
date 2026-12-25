from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from .track_specs import list_tracks, get_track

router = APIRouter(tags=["Hypnosis"])
BASE_DIR = Path(__file__).resolve().parent

@router.get("/", response_class=HTMLResponse)
async def hypnosis_page() -> HTMLResponse:
    return HTMLResponse((BASE_DIR / "templates" / "hypnosis.html").read_text(encoding="utf-8"))

@router.get("/api/tracks", response_class=JSONResponse)
async def api_list_tracks() -> JSONResponse:
    return JSONResponse({"tracks": list_tracks()})

@router.get("/api/tracks/{track_id}", response_class=JSONResponse)
async def api_get_track(track_id: str) -> JSONResponse:
    track = get_track(track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return JSONResponse(track)
