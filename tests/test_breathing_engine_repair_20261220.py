"""Shared helpers for tests using the packaged runtime."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def unpack_original(root: Path) -> None:
    from aneira_runtime_archive import write_runtime_archive
    memory = io.BytesIO()
    write_runtime_archive(memory)
    memory.seek(0)
    with zipfile.ZipFile(memory) as archive:
        archive.extractall(root)
