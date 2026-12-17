"""Isolated ANEIRA Stillness Key integration. Existing record schema and member access."""
from pathlib import Path
from uuid import uuid4
from urllib.parse import urlsplit
import re

from fastapi import Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
import stillness_key_engine as sk

HERE = Path(__file__).resolve().parent
KIND = "stillness_key_session"


class PersistentHub(sk.StillnessKeyHub):
    def __init__(self, storage):
        super().__init__()
        self.storage = storage

    def record_session(self, user_id, architecture, duration_seconds,
                       pre_arousal_0_10, post_arousal_0_10,
                       recovery_latency_seconds=None, metadata=None):
        metadata = dict(metadata or {})
        if architecture == sk.ArchitectureID.IL:
            try:
                entry = sk.InteroceptiveLimbicEntry(
                    trigger_context=str(metadata["trigger_context"]),
                    conscious_stance_score=int(metadata["conscious_stance_score"]),
                    autonomic_reactivity_0_10=int(metadata["autonomic_reactivity_0_10"]),
                    recovery_latency_seconds=int(recovery_latency_seconds),
                    somatic_anchor=str(metadata.get("somatic_anchor", "jaw_and_chest_release")),
                    notes=str(metadata.get("notes", "")),
                )
                metadata = entry.evaluate()
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Complete the interoceptive check-in fields.") from exc
        if architecture == sk.ArchitectureID.SW and metadata.get("entry_type") == "morning":
            try:
                awakenings = int(metadata["overnight_awakenings"])
                bpm = metadata.get("morning_resting_bpm")
                bpm = int(bpm) if bpm is not None else None
                rating = int(metadata["restoration_rating_0_10"])
                if awakenings < 0 or (bpm is not None and bpm <= 0) or not 0 <= rating <= 10:
                    raise ValueError
                metadata = {"entry_type": "morning", **sk.SleepSlowWaveConfig(
                    overnight_awakenings=awakenings, morning_resting_bpm=bpm,
                    restoration_rating_0_10=rating).build_sleep_protocol()}
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Complete the morning recovery fields.") from exc
        # Use the supplied engine's record validation without accumulating process-local state.
        record = sk.StillnessKeyHub().record_session(
            user_id, architecture, duration_seconds, pre_arousal_0_10,
            post_arousal_0_10, recovery_latency_seconds, metadata)
        record["session_id"] = "sk_" + uuid4().hex
        record["architecture"] = architecture.value
        self.storage.save(int(user_id), KIND, record["session_id"], record)
        return record

    def get_longitudinal_summary(self, user_id):
        snapshot = sk.StillnessKeyHub()
        snapshot._sessions = [
            sk.SessionRecord(**row["data"])
            for row in self.storage.list_records(int(user_id), KIND)
            if str(row["data"].get("user_id")) == user_id
        ]
        snapshot._sessions.sort(key=lambda row: row.timestamp_utc, reverse=True)
        return snapshot.get_longitudinal_summary(user_id)


def install(app, storage, membership, root, *, admin_only=False):
    sk.hub_engine = PersistentHub(storage)

    def member(request):
        profile = storage.identify_profile(request.cookies.get("aneira_session"))
        if not profile or profile.get("disabled"):
            raise HTTPException(401, "Sign in required")
        if admin_only and profile.get("role") != "admin":
            raise HTTPException(403, "Administrator preview only")
        uid = int(profile["id"])
        if profile["role"] != "admin" and not membership.access(uid)["active"]:
            raise HTTPException(403, "Active membership required")
        return uid

    async def own_record(request: Request):
        uid = str(member(request))
        if request.method == "POST":
            origin = request.headers.get("origin")
            if origin and urlsplit(origin).hostname != request.url.hostname:
                raise HTTPException(403, "Cross-site request rejected")
            try:
                payload = await request.json()
            except ValueError:
                raise HTTPException(422, "Invalid JSON")
            if not isinstance(payload, dict) or payload.get("user_id") != uid:
                raise HTTPException(403, "Account mismatch")
        elif "user_id" in request.path_params and request.path_params["user_id"] != uid:
            raise HTTPException(403, "Account mismatch")

    app.include_router(sk.router, dependencies=[Depends(own_record)])

    @app.get("/stillness-key", response_class=HTMLResponse, include_in_schema=False)
    def stillness_page(request: Request):
        try:
            uid = member(request)
        except HTTPException as exc:
            if admin_only and exc.status_code == 403:
                raise
            return RedirectResponse("/login" if exc.status_code == 401 else "/create-account", status_code=303)
        html = (HERE / "templates" / "stillness_key.html").read_text(encoding="utf-8")
        return HTMLResponse(html.replace("__STILLNESS_MEMBER_ID__", str(uid)))

    @app.get("/stillness-key/player.js", include_in_schema=False)
    def stillness_player(request: Request):
        member(request)
        return FileResponse(HERE / "static" / "stillness_key.js", media_type="application/javascript")

    # A new link only: no existing raster art, click target, or layout rule is rewritten.
    home = Path(root) / "dashboard" / "index.html"
    html = home.read_text(encoding="utf-8")
    if admin_only:
        updated = re.sub(r'<a\b[^>]*\bid="stillness-key-nav"[^>]*>.*?</a>', '', html, flags=re.S)
        if updated != html:
            home.write_text(updated, encoding="utf-8")
        return
    if 'id="stillness-key-nav"' not in html:
        match = re.search(r'(<section id="hubs" aria-label="Specialized Support Hubs">.*?</section>)', html, re.S)
        if not match:
            raise RuntimeError("Stillness Key: dashboard navigation anchor changed")
        link = ('<a id="stillness-key-nav" href="/stillness-key" '
                'style="position:absolute;z-index:6;bottom:2%;left:3%;'
                'display:inline-flex;align-items:center;justify-content:center;'
                'padding:7px 11px;min-height:44px;max-width:39%;text-align:center;'
                'border:1px solid #C5A059;border-radius:999px;background:#2D1E3E;'
                'color:#FAF8F5;font:600 clamp(11px,2.9vw,16px)/1.15 Georgia,serif;'
                'text-decoration:none">The Stillness Key</a>')
        html = html[:match.end()] + link + html[match.end():]
        home.write_text(html, encoding="utf-8")
