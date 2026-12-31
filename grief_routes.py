import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from grief_curriculum import MODULES, TRACK_B_APPLICATION, chapters

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets" / "grief"
CATALOG = json.loads((ASSETS / "catalog.json").read_text())
router = APIRouter()


class TrackSelection(BaseModel):
    track: str
    subtype: str = Field(default="", max_length=100)


@router.get("/grief-hub/assets/{name}")
def grief_asset(name: str):
    assets = {
        "approved-home.png": ROOT / "grief_home_ui" / "approved.png",
        "grief_hub.js": ASSETS / "grief_hub.js",
        "grief_session.js": ASSETS / "grief_session.js",
        "grief_hub.css": ASSETS / "grief_hub.css",
    }
    if name not in assets:
        raise HTTPException(404, "Asset not found")
    return FileResponse(assets[name])


@router.get("/api/grief/state")
def grief_state():
    return {
        "profile": {"track": "A", "subtype": ""},
        "tracks": CATALOG["TRACKS"],
        "chapters": [
            {**chapter, "track_application": "", "track_b_application": TRACK_B_APPLICATION[chapter["module"]]}
            for chapter in chapters()
        ],
        "modules": [{"number": i, "title": module[0], "count": len(module[1])} for i, module in enumerate(MODULES, 1)],
        "exercises": CATALOG["EXERCISES"],
        "assessment_catalog": CATALOG["ASSESSMENTS"],
        "completed": [],
        "assessments": {},
        "logs": [],
        "vault_count": 0,
        "anniversaries": [],
        "context": {"track": "A", "track_name": CATALOG["TRACKS"]["A"], "metrics": {}, "overload": False, "mode": "unknown"},
        "persistence": "none",
    }


@router.post("/api/grief/profile")
def grief_profile(profile: TrackSelection):
    if profile.track not in CATALOG["TRACKS"]:
        raise HTTPException(422, "Unknown grief track")
    if profile.track == "B" and profile.subtype not in ("health", "pregnancy", "infant_death", "uprooting", ""):
        raise HTTPException(422, "Unknown major-loss subtype")
    return {"track": profile.track, "subtype": profile.subtype, "label": CATALOG["TRACKS"][profile.track], "persisted": False}
