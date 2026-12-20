from pathlib import Path
from shutil import copyfile
from hashlib import sha256
from types import SimpleNamespace
import json
import pytest

from release_preflight.verify_approved_five_graphics import verify
from aneira_affirmation_graphical_v2 import build_presentation, install_affirmation_machine_v2

ROOT = Path(__file__).resolve().parents[1]


def fresh_root(tmp_path):
    for folder in ("dashboard", "affirmation_machine_ui", "source/affirmation-machine-v2",
                   "release_preflight", "static"):
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
    copyfile(ROOT / "unified_affirmation_ui" / "index.html",
             tmp_path / "dashboard" / "affirmation_calibrator.html")
    for name in ("approved_v2.html", "approved_v2.css", "approved_v2.js"):
        copyfile(ROOT / "affirmation_machine_ui" / name, tmp_path / "affirmation_machine_ui" / name)
    copyfile(ROOT / "release_preflight" / "approved_five_graphics_manifest.json",
             tmp_path / "release_preflight" / "approved_five_graphics_manifest.json")
    for i in range(1, 6):
        copyfile(ROOT / "source" / "affirmation-machine-v2" / f"{i}.png",
                 tmp_path / "source" / "affirmation-machine-v2" / f"{i}.png")
    return tmp_path


def test_original_exact_png_source_locks():
    files = verify(ROOT)
    assert len(files) == 5
    assert sum([214, 1031, 291]) == 1536
    expected = json.loads((ROOT / "release_preflight" / "approved_five_graphics_manifest.json").read_text())
    for i, file in enumerate(files):
        assert sha256(file.read_bytes()).hexdigest() == expected["assets"][i]["sha256"]


def test_no_regenerated_artwork_and_no_clipped_vault_or_print(tmp_path):
    root = fresh_root(tmp_path)
    old = (root / "dashboard" / "affirmation_calibrator.html").read_text()
    path, rendered, public = build_presentation(root)
    assert path == root / "dashboard" / "affirmation_calibrator.html"
    for i in range(1, 6):
        assert (public / f"{i}.png").read_bytes() == (root / "source" / "affirmation-machine-v2" / f"{i}.png").read_bytes()
    for name in ("id=\"affirmation-form\"", "id=\"vault\"", "id=\"record\"",
                 "id=\"print-vault\"", "id=\"download-vault\"", "id=\"adaptive-workspace\""):
        assert rendered.count(name) == old.count(name) == 1, name
    assert rendered.count("id=\"am-v2\"") == 1
    assert rendered.count("id=\"am-tools\"") == 1
    assert "</dialog><div id=\"print-root\" aria-hidden=\"true\"></div></body>" in rendered
    assert rendered.count("approved_v2.js") == 1
    assert rendered.count("approved_v2.css") == 1


def test_production_waits_for_real_existing_provider_and_preserves_old_page(tmp_path, monkeypatch):
    import aneira_affirmation_graphical_v2 as bridge
    root = fresh_root(tmp_path)
    html = root / "dashboard" / "affirmation_calibrator.html"
    before = html.read_bytes()
    monkeypatch.setenv("RENDER_SERVICE_ID", "srv-db5j8najnfac73amo9i0")
    events = []
    app = SimpleNamespace(router=SimpleNamespace(on_startup=events))
    class RunImmediately:
        def __init__(self, target, **kwargs):
            self.target = target
        def start(self):
            self.target()
    monkeypatch.setattr(bridge, "Thread", RunImmediately)
    def unavailable(*args):
        raise RuntimeError("Simulated provider unavailability")
    install_affirmation_machine_v2(root, app, unavailable)
    assert html.read_bytes() == before
    assert len(events) == 1
    events.pop()()
    assert html.read_bytes() == before
    def provider(inputs, prior, checkin):
        assert inputs["feelings"] and inputs["needs"] and inputs["desired"]
        assert prior == [] and checkin is None
        return [{"type": t, "text": "Valid synthetic card."} for t in ("reality", "mantra", "standard")]
    install_affirmation_machine_v2(root, app, provider)
    events.pop()()
    assert "id=\"am-v2\"" in html.read_text()
    assert (root / "static" / "affirmation-machine-v2" / "release-ready.json").exists()


def test_missing_or_changed_binary_fails_closed(tmp_path):
    root = fresh_root(tmp_path)
    (root / "source" / "affirmation-machine-v2" / "3.png").unlink()
    with pytest.raises(FileNotFoundError):
        verify(root)
    copyfile(ROOT / "source" / "affirmation-machine-v2" / "3.png",
             root / "source" / "affirmation-machine-v2" / "3.png")
    p = root / "source" / "affirmation-machine-v2" / "3.png"
    p.write_bytes(p.read_bytes() + b"\0")
    with pytest.raises(ValueError, match="source differs"):
        verify(root)
