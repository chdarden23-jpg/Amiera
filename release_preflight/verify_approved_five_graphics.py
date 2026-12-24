"""ANEIRA approved five-screen artwork release gate.

Never reconstruct, recolor or silently replace member-approved graphics.
All five images must ship intact with the presentation module.  No provider,
account, payment or member data is touched by these checks.
"""
from __future__ import annotations

from pathlib import Path
from hashlib import sha256
import json

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "release_preflight" / "approved_five_graphics_manifest.json"


def verify(root: Path = ROOT) -> list[Path]:
    from PIL import Image

    manifest = json.loads((root / "release_preflight" / "approved_five_graphics_manifest.json").read_text())
    canvas = manifest["canvas"]
    safe = manifest["safeAreas"]
    if (canvas["width"], canvas["height"]) != (709, 1536):
        raise AssertionError("Owner-approved canvas cannot change")
    if (safe["top"], safe["artwork"], safe["bottom"]) != (214, 1031, 291):
        raise AssertionError("Owner-approved safe areas cannot change")
    if sum(safe.values()) != canvas["height"]:
        raise AssertionError("Artwork and safe areas must fill entire viewport")
    paths = []
    for item in manifest["assets"]:
        i = int(item["screen"])
        path = root / "source" / "affirmation-machine-v2" / f"{i}.png"
        if not path.is_file():
            raise FileNotFoundError(f"Screen {i}: image absent. Do not deploy an image-less release.")
        if sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"Screen {i}: source differs from owner's exact approved PNG")
        with Image.open(path) as image:
            if image.size != (709, 1536) or image.format != "PNG":
                raise ValueError(f"Screen {i}: wrong image format or pixel dimensions")
            image.verify()
        paths.append(path)
    if len(paths) != 5:
        raise AssertionError("Expected exactly five production screen graphics")
    return paths


if __name__ == "__main__":
    for image in verify():
        print(f"APPROVED {image.name}: 709x1536, SHA-256 verified")
