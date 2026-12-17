"""Approved artwork must be sourced, never redrawn or recolored."""
import base64
import io
from pathlib import Path
import zipfile

import pytest
from aneira_aai.art import approved_routines_art


def test_art_loader_returns_original_webp(tmp_path):
    original = b'RIFF\x04\x00\x00\x00WEBPdummy_image'
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr('aneira_routine_banner.webp', original)
    source = tmp_path / 'approved.txt'
    source.write_text(base64.b64encode(stream.getvalue()).decode('ascii'))
    approved_routines_art.cache_clear()
    assert approved_routines_art('banner', source) == original
    with pytest.raises(ValueError):
        approved_routines_art('unknown', source)


def test_original_art_missing_fails_closed(tmp_path):
    source = tmp_path / 'absent.txt'
    with pytest.raises(FileNotFoundError):
        approved_routines_art('lotus', source)
