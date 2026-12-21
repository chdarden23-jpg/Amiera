"""Authenticated delivery of authored ANEIRA Education recordings."""

import json
import re
from pathlib import Path

from fastapi import Depends, HTTPException, Request
from fastapi.responses import FileResponse

ROOT = Path(__file__).with_name("education_narration_audio")
PROFILE = {"engine": "Kokoro v1.0", "voice": "af_heart", "locale": "en-us", "speed": 0.96}
KEY = re.compile(r"m0[1-3]-c(?:0[1-9]|1[0-9]|20)-p[0-9]{2}")


def install_education_narration(runtime):
    manifest = ROOT / "manifest.json"
    entries = {}
    if manifest.is_file():
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        if payload.get("profile") != PROFILE or not isinstance(payload.get("pages"), dict):
            raise RuntimeError("Unexpected ANEIRA Education narration manifest")
        entries = payload["pages"]
        for key, entry in entries.items():
            if not KEY.fullmatch(key) or not re.fullmatch(r"[0-9a-f]{64}", entry.get("sha256", "")):
                raise RuntimeError("Invalid ANEIRA Education narration reference")
            if not (ROOT / f"{key}.mp3").is_file():
                raise RuntimeError("ANEIRA Education narration recording is missing")

    @runtime.app.get('/education/narration/{key}.mp3', include_in_schema=False)
    def education_recording(key: str, request: Request,
                            _member: str = Depends(runtime._edu_member_id)):
        if not KEY.fullmatch(key) or key not in entries:
            raise HTTPException(status_code=404, detail="No ANEIRA recording for this page")
        return FileResponse(ROOT / f"{key}.mp3", media_type="audio/mpeg",
                            headers={"Cache-Control": "private, max-age=3600",
                                     "ETag": '"' + entries[key]["sha256"] + '"'})
