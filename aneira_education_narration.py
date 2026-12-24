"""Member-only delivery of recordings; public source control holds ciphertext."""

import base64
from hashlib import sha256
import json
import logging
import os
from pathlib import Path
import re
import tempfile
from threading import Lock

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from fastapi import Depends, HTTPException
from fastapi.responses import FileResponse

ROOT = Path(__file__).with_name("education_narration_audio")
PROFILE = {"engine": "Kokoro v1.0", "voice": "af_heart", "locale": "en-us", "speed": 0.96}
KEY = re.compile(r"m0[1-3]-c(?:0[1-9]|1[0-9]|20)-p[0-9]{2}")
LOG = logging.getLogger(__name__)


def load_pack(root, private_key):
    if not (root / "manifest.json").is_file():
        return {}, {}
    payload = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    entries = payload.get("pages", {})
    wrapped = payload.get("wrapped_keys", {})
    if payload.get("profile") != PROFILE or len(entries) != 204 or len(wrapped) != 12:
        raise ValueError("Invalid sealed Education pack metadata")
    recipient = serialization.load_pem_private_key(
        base64.b64decode(private_key, validate=True), password=None)
    unlock = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                          algorithm=hashes.SHA256(), label=None)
    keys = {name: Fernet(recipient.decrypt(base64.b64decode(blob, validate=True), unlock))
            for name, blob in wrapped.items()}
    for key, entry in entries.items():
        if (not KEY.fullmatch(key) or not re.fullmatch(r"[0-9a-f]{64}", entry.get("sha256", ""))
                or entry.get("shard") not in keys or not 10_000 <= entry.get("bytes", 0) <= 4_000_000
                or not (root / f"{key}.enc").is_file()):
            raise ValueError("Invalid sealed Education recording reference")
    return entries, keys


def install_education_narration(runtime):
    private_key = os.environ.get("ANEIRA_EDU_NARRATION_PRIVATE_KEY", "")
    try:
        entries, keys = load_pack(ROOT, private_key)
    except Exception:
        # Refuse audio rather than falling back to unrelated voices or taking ANEIRA down.
        LOG.error("ANEIRA Education voice pack could not be loaded")
        entries, keys = {}, {}

    # Only authorized requests can materialize a recording, in a private process temp directory.
    cache = tempfile.TemporaryDirectory(prefix="aneira_education_voice_")
    lock = Lock()

    @runtime.app.get('/education/narration/{key}.mp3', include_in_schema=False)
    def education_recording(key: str, _member: str = Depends(runtime._edu_member_id)):
        if not KEY.fullmatch(key) or key not in entries:
            raise HTTPException(status_code=404, detail="No ANEIRA recording for this page")
        entry = entries[key]
        with lock:
            path = Path(cache.name) / f"{key}.mp3"
            if not path.is_file():
                try:
                    media = keys[entry["shard"]].decrypt((ROOT / f"{key}.enc").read_bytes())
                except (OSError, InvalidToken) as exc:
                    raise HTTPException(503, "ANEIRA narration is unavailable") from exc
                if len(media) != entry["bytes"] or sha256(media).hexdigest() != entry["sha256"]:
                    raise HTTPException(503, "ANEIRA narration is unavailable")
                with path.open("xb") as stream:
                    stream.write(media)
        return FileResponse(path, media_type="audio/mpeg",
                            headers={"Cache-Control": "private, no-store",
                                     "ETag": '"' + entry["sha256"] + '"'})
