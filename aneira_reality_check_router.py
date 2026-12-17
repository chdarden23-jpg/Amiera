"""Standalone Reality Check page, API and records; no Golden Vault imports."""
from pathlib import Path
import json
import shutil
import tempfile
import time
import uuid
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from aneira_reality_check_live import CSS
from aneira_reality_check_engine import analyze, RealityCheckUnavailable

ROOT = Path(__file__).resolve().parent
class EmotionRequest(BaseModel):
    trigger: str = Field(min_length=15, max_length=8000)
    time_of_day: str = Field(min_length=2, max_length=80)

def install(app, storage, membership):
    router = APIRouter()
    templates = Jinja2Templates(directory=str(ROOT / "reality_check_ui/templates"))
    connect = storage.connect
    assets = Path(tempfile.mkdtemp(prefix="aneira_reality_check_assets_"))
    shutil.copytree(ROOT / "reality_check_ui/static", assets, dirs_exist_ok=True)
    (assets / "reality-check.css").write_text(
        CSS.replace("/rumination-assets/", "/reality-check-assets/") +
        "\n#analysis[hidden]{display:none!important}\n" +
        "#analysis{display:block;margin:20px auto 32px;width:88%;padding:0;background:none;border:0;box-shadow:none}\n" +
        "#realityResponse{white-space:pre-wrap;overflow-wrap:anywhere;font:400 clamp(16px,4.1cqw,23px)/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:#FAF8F5}\n", encoding="utf-8")
    artwork = ROOT / "static/reality-master"
    for name in ("header", "portrait", "title", "input", "button"):
        shutil.copyfile(artwork / f"{name}.webp", assets / f"reality-master-{name}.webp")
    (assets / "reality-master.css").write_text(
        (artwork / "master.css").read_text(encoding="utf-8").replace("/rumination-assets/", "/reality-check-assets/"),
        encoding="utf-8")
    shutil.copyfile(ROOT / "static/fonts/checkin/cormorant-garamond-600.woff2", assets / "reality-check-cormorant.woff2")
    shutil.copyfile(ROOT / "static/fonts/checkin/OFL.txt", assets / "reality-check-font-OFL.txt")

    def current_member(request: Request):
        profile = storage.identify_profile(request.cookies.get("aneira_session"))
        if not profile:
            raise HTTPException(401, "Sign in required")
        uid = int(profile["id"])
        if profile["role"] != "admin" and not membership.access(uid)["active"]:
            raise HTTPException(403, "Active membership required")
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            if origin and urlsplit(origin).hostname != request.url.hostname:
                raise HTTPException(403, "Cross-site request rejected")
        return uid

    @router.get("/emotion-vs-logic", response_class=HTMLResponse)
    @router.get("/emotion-vs-logic/", response_class=HTMLResponse)
    @router.get("/emotion-versus-logic", response_class=HTMLResponse)
    def emotion_page(request: Request, uid: int = Depends(current_member)):
        return templates.TemplateResponse(request, "emotion.html", {})

    @router.post("/api/emotion-vs-logic")
    def analyze_emotion(payload: EmotionRequest, uid: int = Depends(current_member)):
        # Sync route executes in FastAPI's worker pool, as Freestyle Journaling does.
        try:
            result = analyze(payload.trigger, payload.time_of_day)
        except RealityCheckUnavailable as exc:
            raise HTTPException(503, str(exc)) from None
        item_id = str(uuid.uuid4())
        with connect() as db:
            db.execute("INSERT INTO aneira_emotion_logic_sessions VALUES (?,?,?,?,?,?,?)",
                (item_id, uid, payload.trigger, payload.time_of_day,
                 json.dumps(result, ensure_ascii=False), 0, time.time()))
        return {"analysis_id": item_id, **result}

    @router.get("/api/emotion-vs-logic/{analysis_id}")
    def get_emotion(analysis_id: str, uid: int = Depends(current_member)):
        with connect() as db:
            row = db.execute("SELECT trigger,analysis_json,saved FROM aneira_emotion_logic_sessions WHERE id=? AND user_id=?",
                             (analysis_id, uid)).fetchone()
        if row is None:
            raise HTTPException(404, "Analysis not found")
        return {"analysis_id": analysis_id, "trigger": row[0], **json.loads(row[1]), "saved": bool(row[2])}

    @router.post("/api/emotion-vs-logic/{analysis_id}/save")
    def save_emotion(analysis_id: str, uid: int = Depends(current_member)):
        # Preserve existing saved records and explicit user-requested tool links.
        with connect() as db:
            row = db.execute("SELECT trigger,time_of_day,analysis_json,saved FROM aneira_emotion_logic_sessions WHERE id=? AND user_id=?",
                             (analysis_id, uid)).fetchone()
            if row is None:
                raise HTTPException(404, "Analysis not found")
            if not row[3]:
                db.execute("INSERT INTO aneira_rumination_vault VALUES (?,?,?,?,?)",
                    (str(uuid.uuid4()), uid, "emotion_vs_logic", json.dumps({"trigger":row[0],
                    "time_of_day":row[1],"analysis":json.loads(row[2])},ensure_ascii=False), time.time()))
                db.execute("UPDATE aneira_emotion_logic_sessions SET saved=1 WHERE id=? AND user_id=?", (analysis_id,uid))
        return {"saved":True,"analysis_id":analysis_id}

    # Supersede only the former Reality Check paths, leaving every other route intact.
    prior = list(app.router.routes)
    app.include_router(router)
    added = app.router.routes[len(prior):]
    owned = {"/emotion-vs-logic", "/emotion-vs-logic/", "/emotion-versus-logic",
             "/api/emotion-vs-logic", "/api/emotion-vs-logic/{analysis_id}",
             "/api/emotion-vs-logic/{analysis_id}/save"}
    app.router.routes[:] = added + [r for r in prior if getattr(r, "path", None) not in owned]
    app.mount("/reality-check-assets", StaticFiles(directory=str(assets)), name="aneira-independent-reality-check-assets")
