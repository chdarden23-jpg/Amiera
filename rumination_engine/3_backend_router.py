"""
ANEIRA Rumination Hub — FastAPI backend and dual SQLite/PostgreSQL persistence.
"""
import os
import random
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
from urllib.parse import urlsplit
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

SDIT_WORD_POOL: List[str] = [
    "acorn", "accordion", "almond", "anchor", "apricot", "apron", "avocado",
    "backpack", "bagel", "bamboo", "banjo", "barrel", "basket", "beacon",
    "beehive", "bellows", "bench", "bicycle", "binoculars", "biscuit", "blanket",
    "blueberry", "bonsai", "bookmark", "boomerang", "bottle", "boulder", "bracket",
    "brick", "bridge", "broccoli", "broom", "brush", "bucket", "buckle", "button",
    "cabbage", "cabin", "cactus", "calendar", "camel", "camera", "candle", "canoe",
    "canvas", "caramel", "cardigan", "carpet", "carrot", "carton", "cashew", "castle",
    "cedar", "celery", "ceramic", "chalet", "chalk", "chandelier", "checkers", "cherry",
    "chestnut", "chimney", "cinnamon", "clarinet", "clay", "clipper", "clock", "clover",
    "coaster", "cobblestone", "coconut", "colander", "compass", "confetti", "cookie",
    "copper", "coral", "cork", "cornbread", "corridor", "cottage", "cotton", "courtyard",
    "cranberry", "crayon", "croissant", "cupboard", "cushion", "daffodil", "daisy",
    "dandelion", "desk", "domino", "doorknob", "doormat", "drawer", "driftwood", "drum",
    "easel", "emerald", "envelope", "espresso", "faucet", "feather", "fern", "fiddle",
    "fig", "fireplace", "flannel", "flashlight", "flute", "folder", "fountain", "funnel",
    "garden", "garland", "gazebo", "ginger", "glacier", "globe", "gondola", "granite",
    "grapefruit", "gravel", "greenhouse", "guitar", "hammock", "harbor", "harmonica",
    "harp", "hazelnut", "hedgerow", "helmet", "hibiscus", "hourglass", "igloo", "inkwell",
    "ivory", "jacket", "jade", "jasmine", "jigsaw", "journal", "jug", "kayak", "kettle",
    "keychain", "kimono", "kite", "knapsack", "ladle", "lamp", "lantern", "latch",
    "lavender", "lemon", "lentil", "library", "lighthouse", "lilac", "lime", "linen",
    "locket", "loom", "luggage", "magnet", "magnolia", "mailbox", "mandarin", "maple",
    "marble", "marigold", "marmalade", "mattress", "meadow", "melon", "metronome",
    "mitten", "mosaic", "moss", "muffin", "mug", "mushroom", "napkin", "nectarine",
    "noodle", "notebook", "nutmeg", "oar", "oatmeal", "olive", "onion", "orange",
    "orchard", "origami", "ottoman", "owl", "paddle", "padlock", "paintbrush", "palette",
    "pancake", "pantry", "papaya", "paperclip", "parasol", "parchment", "parsley",
    "patio", "peach", "peanut", "pear", "pebble", "pecan", "pedestal", "pelican",
    "pencil", "pendulum", "pepper", "pergola", "persimmon", "pewter", "piano", "picnic",
    "pillow", "pinecone", "pineapple", "pistachio", "pitcher", "plaid", "planter",
    "platter", "plum", "pocket", "pomegranate", "pond", "popcorn", "porcelain", "porch",
    "postcard", "pottery", "pretzel", "prism", "pudding", "pulley", "pumpkin", "quartz",
    "quilt", "radish", "railing", "raisin", "rattan", "ribbon", "rivet", "rolling pin",
    "rosemary", "rowboat", "rug", "ruler", "saffron", "sailboat", "sandal", "sandstone",
    "sapphire", "satchel", "saucer", "scarf", "scone", "scooter", "scroll", "seashell",
    "sequoia", "sesame", "shawl", "shelf", "shingle", "shutter", "sidewalk", "sieve",
    "skillet", "slate", "slipper", "snorkel", "snowflake", "sofa", "spatula", "spindle",
    "sponge", "spool", "spoon", "spruce", "stapler", "stepstool", "stone", "stool",
    "strawberry", "stucco", "suitcase", "sunflower", "sundial", "sweater", "sycamore",
    "tablecloth", "tambourine", "tangerine", "tapestry", "tassel", "teacup", "teapot",
    "telescope", "terrace", "terracotta", "thermos", "thimble", "thistle", "thyme",
    "tile", "timber", "toaster", "topaz", "towel", "trellis", "tricycle", "trivet",
    "trolley", "trumpet", "tulip", "turntable", "twine", "typewriter", "ukulele",
    "umbrella", "urn", "vanilla", "vase", "velvet", "veranda", "violin", "waffle",
    "wagon", "walnut", "wardrobe", "watercolor", "watermelon", "weathervane", "wicker",
    "willow", "windmill", "windowsill", "woodpecker", "wool", "wreath", "yarn", "zucchini",
]
SDIT_WORD_POOL = list(dict.fromkeys(SDIT_WORD_POOL))
PRESETS: Dict[str, Dict[str, Any]] = {
    "acute": {"key":"acute","label":"Acute Circuit-Breaker (3 min)","total_sec":180,"phases":[
        {"id":"INTERRUPT","start_sec":0,"end_sec":25,"beat_start_hz":10.0,"beat_end_hz":10.0},
        {"id":"CAPTURE_INDUCE","start_sec":25,"end_sec":125,"beat_start_hz":10.0,"beat_end_hz":6.0},
        {"id":"REDIRECT","start_sec":125,"end_sec":180,"beat_start_hz":6.0,"beat_end_hz":9.5}]},
    "standard": {"key":"standard","label":"Standard Reset (7 min)","total_sec":420,"phases":[
        {"id":"INTERRUPT","start_sec":0,"end_sec":30,"beat_start_hz":10.0,"beat_end_hz":10.0},
        {"id":"CAPTURE_INDUCE","start_sec":30,"end_sec":270,"beat_start_hz":10.0,"beat_end_hz":5.8},
        {"id":"REDIRECT","start_sec":270,"end_sec":420,"beat_start_hz":5.8,"beat_end_hz":9.5}]},
    "deep": {"key":"deep","label":"Deep Redirection (12 min)","total_sec":720,"phases":[
        {"id":"INTERRUPT","start_sec":0,"end_sec":40,"beat_start_hz":10.0,"beat_end_hz":10.0},
        {"id":"CAPTURE_INDUCE","start_sec":40,"end_sec":480,"beat_start_hz":10.0,"beat_end_hz":5.5},
        {"id":"REDIRECT","start_sec":480,"end_sec":720,"beat_start_hz":5.5,"beat_end_hz":9.5}]},
}
ROOT = Path(__file__).resolve().parent
CUES = (
    ("INTERRUPT", "Shift your attention to the tone. Drop your shoulders one inch.", 115, 1800, "neutral_firm", 9.5),
    ("INTERRUPT", "Notice the solid contact of both feet against the floor.", 105, 2200, "downward", 9.5),
    ("CAPTURE_INDUCE", "Let your attention rest on the sound. With every easy breath, allow your body to relax a little more.", 95, 2500, "downward", 9.0),
    ("REDIRECT", "Bring your focus back to the room. Name one concrete action for the next ten minutes.", 108, 2000, "steady_declarative", 9.5),
    ("REDIRECT", "Take one steady exhale. Your attention is anchored and ready to move.", 112, 1500, "downward", 9.5),
)
def build_script_cues(duration_key: str) -> List[Dict[str, Any]]:
    if duration_key not in PRESETS:
        raise ValueError(f"Unknown duration_key: {duration_key}")
    p = PRESETS[duration_key]
    times = [1, 12, p["phases"][1]["start_sec"], p["phases"][2]["start_sec"], p["total_sec"]-12]
    return [
        dict(at_sec=at, phase=phase, text=text, target_wpm=wpm, pause_after_ms=pause,
             inflection=inflection, target_snr_db=snr,
             audio_url=f"/rumination-hub/acoustic/audio/{i}.mp3" if (ROOT/"audio"/f"{i}.mp3").is_file() else None)
        for i,(at,(phase,text,wpm,pause,inflection,snr)) in enumerate(zip(times,CUES),1)
    ]

class SDITBatchRequest(BaseModel):
    count: int = Field(default=30, ge=1, le=200)
    exclude: List[str] = Field(default_factory=list)
    seed: Optional[int] = Field(default=None, description="Optional deterministic seed for testing")
class SDITBatchResponse(BaseModel):
    count: int
    words: List[str]
    pool_size: int

class SessionLogInput(BaseModel):
    preset_key: Literal["acute", "standard", "deep"]
    hardware_profile: Literal["headphones", "speaker"]
    cadence_mode: Literal["standard", "adaptive"] = "standard"
    duration_sec: int = Field(..., ge=1, le=7200)
    words_shown: int = Field(default=0, ge=0)
    pre_intensity: Optional[int] = Field(default=None, ge=1, le=10)
    post_intensity: Optional[int] = Field(default=None, ge=1, le=10)
class SessionLogCreate(SessionLogInput):
    user_id: str = Field(..., min_length=1, max_length=128)
class SessionLogResponse(SessionLogCreate):
    session_id: str
    created_at: str

class SessionRepository:
    def __init__(self, database_url: Optional[str] = None) -> None:
        if database_url is None:
            database_url = os.getenv("DATABASE_URL") or os.getenv("ANEIRA_POSTGRES_DSN")
            if os.getenv("ANEIRA_DB_BACKEND", "").lower() == "postgres" and not database_url:
                raise RuntimeError("ANEIRA PostgreSQL connection is not configured")
            if not database_url:
                database_url = "sqlite:///" + os.getenv("ANEIRA_DATABASE", "./rumination_hub.db")
        self.database_url = database_url
        self.is_postgres = self.database_url.startswith(("postgres://", "postgresql://"))
        self._init_schema()
    def _connect(self):
        if self.is_postgres:
            url = self.database_url.replace("postgres://", "postgresql://", 1)
            try:
                import psycopg
                return psycopg.connect(url)
            except ImportError:
                import psycopg2
                return psycopg2.connect(url)
        path = self.database_url.replace("sqlite:///", "", 1)
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        return conn
    def _placeholder(self) -> str:
        return "%s" if self.is_postgres else "?"
    def _init_schema(self) -> None:
        ddl = """
        CREATE TABLE IF NOT EXISTS rumination_acoustic_sessions (
            session_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, preset_key TEXT NOT NULL,
            hardware_profile TEXT NOT NULL, cadence_mode TEXT NOT NULL, duration_sec INTEGER NOT NULL,
            words_shown INTEGER NOT NULL, pre_intensity INTEGER, post_intensity INTEGER, created_at TEXT NOT NULL
        )
        """
        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(ddl)
                conn.commit()
        finally:
            conn.close()
    def create(self, payload: SessionLogCreate) -> SessionLogResponse:
        sid = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        ph = self._placeholder()
        sql = f"""
        INSERT INTO rumination_acoustic_sessions (
            session_id, user_id, preset_key, hardware_profile, cadence_mode,
            duration_sec, words_shown, pre_intensity, post_intensity, created_at
        ) VALUES ({", ".join([ph] * 10)})
        """
        vals = (sid,payload.user_id,payload.preset_key,payload.hardware_profile,payload.cadence_mode,
                payload.duration_sec,payload.words_shown,payload.pre_intensity,payload.post_intensity,now)
        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(sql, vals)
                conn.commit()
        finally:
            conn.close()
        return SessionLogResponse(session_id=sid, created_at=now, **payload.model_dump())
    def list_by_user(self, user_id: str, limit: int = 20) -> List[SessionLogResponse]:
        ph = self._placeholder()
        sql = f"""
        SELECT session_id, user_id, preset_key, hardware_profile, cadence_mode, duration_sec,
               words_shown, pre_intensity, post_intensity, created_at
        FROM rumination_acoustic_sessions WHERE user_id = {ph} ORDER BY created_at DESC LIMIT {ph}
        """
        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(sql, (user_id, limit))
                rows = cur.fetchall()
        finally:
            conn.close()
        results = []
        for r in rows:
            if isinstance(r, sqlite3.Row):
                results.append(SessionLogResponse(**dict(r)))
            else:
                cols = ["session_id","user_id","preset_key","hardware_profile","cadence_mode","duration_sec",
                        "words_shown","pre_intensity","post_intensity","created_at"]
                results.append(SessionLogResponse(**dict(zip(cols, r))))
        return results

def sample_sdit_words(req: SDITBatchRequest) -> SDITBatchResponse:
    excluded = {w.strip().lower() for w in req.exclude}
    candidates = [w for w in SDIT_WORD_POOL if w.lower() not in excluded]
    rng = random.Random(req.seed)
    if len(candidates) >= req.count:
        chosen = rng.sample(candidates, req.count)
    else:
        chosen = list(candidates)
        rng.shuffle(chosen)
        # Excluded words must remain excluded even if fewer words are available.
    return SDITBatchResponse(count=len(chosen), words=chosen, pool_size=len(SDIT_WORD_POOL))

def install(app, storage, membership, database_url=None):
    repo = SessionRepository(database_url)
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
        return str(uid)

    router = APIRouter(prefix="/api/rumination-engine", tags=["Rumination Hub"])
    @router.get("/presets")
    def get_presets(uid: str = Depends(current_member)) -> Dict[str, Any]:
        return {"presets": list(PRESETS.values())}
    @router.post("/sdit-words", response_model=SDITBatchResponse)
    def post_sdit_words(req: SDITBatchRequest, uid: str = Depends(current_member)) -> SDITBatchResponse:
        return sample_sdit_words(req)
    @router.get("/scripts/{duration_key}")
    def get_script(duration_key: str, uid: str = Depends(current_member)) -> Dict[str, Any]:
        if duration_key not in PRESETS:
            raise HTTPException(status_code=404, detail=f"Unknown preset: {duration_key}")
        return {"duration_key": duration_key, "cues": build_script_cues(duration_key)}
    @router.post("/sessions", response_model=SessionLogResponse)
    def post_session(payload: SessionLogInput, uid: str = Depends(current_member)) -> SessionLogResponse:
        if payload.duration_sec != PRESETS[payload.preset_key]["total_sec"]:
            raise HTTPException(422, "Duration does not match preset")
        return repo.create(SessionLogCreate(user_id=uid, **payload.model_dump()))
    @router.get("/sessions/{user_id}", response_model=List[SessionLogResponse])
    def get_sessions(user_id: str, limit: int = 20, uid: str = Depends(current_member)):
        if user_id != uid:
            raise HTTPException(403, "Session ownership required")
        return repo.list_by_user(user_id=uid, limit=min(100,max(1,limit)))

    ui = APIRouter()
    @ui.get("/rumination-hub/acoustic")
    def acoustic_redirect(uid: str = Depends(current_member)):
        from fastapi.responses import RedirectResponse
        return RedirectResponse("/rumination-hub/acoustic/")
    @ui.get("/rumination-hub/acoustic/")
    @ui.get("/rumination-hub/acoustic/4_rumination_hub.html")
    def acoustic_page(uid: str = Depends(current_member)):
        return FileResponse(ROOT/"4_rumination_hub.html",media_type="text/html")
    @ui.get("/rumination-hub/acoustic/{filename}")
    def acoustic_module(filename: str, uid: str = Depends(current_member)):
        if filename not in {"1_web_audio_engine.js","2_session_state_machine.js","hub_controller.js"}:
            raise HTTPException(404,"Unknown asset")
        return FileResponse(ROOT/filename,media_type="application/javascript")
    @ui.get("/rumination-hub/acoustic/audio/{filename}")
    def acoustic_audio(filename: str, uid: str = Depends(current_member)):
        if filename not in {f"{i}.mp3" for i in range(1,6)} or not (ROOT/"audio"/filename).is_file():
            raise HTTPException(404,"Unknown narration clip")
        return FileResponse(ROOT/"audio"/filename,media_type="audio/mpeg")
    app.include_router(router)
    app.include_router(ui)
