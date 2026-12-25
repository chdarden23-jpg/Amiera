from pathlib import Path
from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .hypnosis.routes import router as hypnosis_router
from .cognitive_shuffle.routes import router as shuffle_router
from .emotion_logic.routes import router as emotion_logic_router

BASE_DIR = Path(__file__).resolve().parent

def create_rumination_hub_router() -> APIRouter:
    """Mount all 3 independent tools under /rumination-hub with zero cross-tool coupling."""
    router = APIRouter(prefix="/rumination-hub", tags=["Rumination Hub"])

    @router.get("/", response_class=HTMLResponse)
    async def hub_index() -> HTMLResponse:
        shell_path = BASE_DIR / "templates" / "hub_shell.html"
        return HTMLResponse(content=shell_path.read_text(encoding="utf-8"))

    router.include_router(hypnosis_router, prefix="/hypnosis")
    router.include_router(shuffle_router, prefix="/cognitive-shuffle")
    router.include_router(emotion_logic_router, prefix="/emotion-logic")
    return router

def mount_hub_static(app) -> None:
    """Attach scoped static directories for the hub shell and each standalone tool."""
    app.mount(
        "/rumination-hub/static",
        StaticFiles(directory=str(BASE_DIR / "static")),
        name="rumination_hub_static",
    )
    app.mount(
        "/rumination-hub/hypnosis/static",
        StaticFiles(directory=str(BASE_DIR / "hypnosis" / "static")),
        name="hypnosis_static",
    )
    app.mount(
        "/rumination-hub/cognitive-shuffle/static",
        StaticFiles(directory=str(BASE_DIR / "cognitive_shuffle" / "static")),
        name="cognitive_shuffle_static",
    )
    app.mount(
        "/rumination-hub/emotion-logic/static",
        StaticFiles(directory=str(BASE_DIR / "emotion_logic" / "static")),
        name="emotion_logic_static",
    )
