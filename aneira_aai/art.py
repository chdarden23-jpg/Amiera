"""Serve the exact, preapproved Daily Routines artwork in the integrated Goals view.

No images are generated, altered, recolored, or stored in the member database.
The data is decoded from the immutable ANEIRA source archive and cached.
"""
from __future__ import annotations

import base64
from functools import lru_cache
import io
from pathlib import Path
import zipfile

_ALLOWED = frozenset({'banner', 'footer', 'lotus', 'manage', 'template', 'history'})


@lru_cache(maxsize=6)
def approved_routines_art(name: str, source: Path | None = None) -> bytes:
    if name not in _ALLOWED:
        raise ValueError('Unknown approved artwork')
    if source is None:
        source = Path(__file__).resolve().parent.parent / 'aneira_routines_design_assets.base64.txt'
    encoded = Path(source).read_text(encoding='ascii').strip()
    raw = base64.b64decode(encoded, validate=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        image = archive.read(f'aneira_routine_{name}.webp')
    if not (image[:4] == b'RIFF' and image[8:12] == b'WEBP'):
        raise ValueError('Approved image is not valid WEBP')
    return image
