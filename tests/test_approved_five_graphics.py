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
    for name in ("shared-frame-approved.jpg","shared-question-display.png","calculation-approved.jpg","results-approved.jpg","results-display.png"):
        copyfile(ROOT/"source"/"affirmation-machine-v2"/name,tmp_path/"source"/"affirmation-machine-v2"/name)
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
    for name in ("shared-frame-approved.jpg","shared-question-display.png","calculation-approved.jpg","results-approved.jpg","results-display.png"):
        assert (public/name).read_bytes()==(root/"source"/"affirmation-machine-v2"/name).read_bytes()
    for name in ("id=\"affirmation-form\"", "id=\"vault\"", "id=\"record\"",
                 "id=\"print-vault\"", "id=\"download-vault\"", "id=\"adaptive-workspace\""):
        assert rendered.count(name) == old.count(name) == 1, name
    assert rendered.count("id=\"am-v2\"") == 1
    assert rendered.count("id=\"am-tools\"") == 1
    assert "</dialog><div id=\"print-root\" aria-hidden=\"true\"></div></body>" in rendered
    assert rendered.count("approved_v2.js") == 1
    assert rendered.count("approved_v2.css") == 1


def test_production_activates_checkout_art_in_separate_runtime(tmp_path, monkeypatch):
    from aneira_affirmation_machine import install_affirmation_machine
    runtime = tmp_path / "extracted-runtime"
    (runtime / "dashboard").mkdir(parents=True)
    html = runtime / "dashboard" / "affirmation_calibrator.html"
    copyfile(ROOT / "unified_affirmation_ui" / "index.html", html)
    monkeypatch.setenv("RENDER_SERVICE_ID", "srv-db5j8najnfac73amo9i0")
    def unavailable(*args):
        raise AssertionError("Artwork installation must not consume a provider request")
    install_affirmation_machine(runtime, verify_live=unavailable)
    rendered = html.read_text()
    assert 'id="am-v2"' in rendered
    assert 'id="am-machine"' not in rendered
    assert "/static/affirmation-machine/" not in rendered
    public = runtime / "static" / "affirmation-machine-v2"
    for i in range(1, 6):
        assert (public / f"{i}.png").read_bytes() == (ROOT / "source" / "affirmation-machine-v2" / f"{i}.png").read_bytes()
    assert json.loads((public / "release-ready.json").read_text())["active"]
    assert not (runtime / "static" / "affirmation-machine").exists()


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


def test_machine_does_not_expose_duplicate_questionnaire_controls():
    markup = (ROOT / "affirmation_machine_ui" / "approved_v2.html").read_text()
    script = (ROOT / "affirmation_machine_ui" / "approved_v2.js").read_text()
    assert "All Options" not in markup
    assert "am-v2-tools-open" not in markup
    assert "am-v2-crest" not in markup
    assert "oldForm.hidden=true" in script
    assert "oldForm.inert=true" in script
    assert "stage!==5" in script
    assert "favoriteSet()" in script


@pytest.mark.parametrize("theme,color", [("botanical","#102D27"),("amethyst","#210B35")])
def test_machine_chrome_follows_site_theme_without_moving_artwork(tmp_path,theme,color):
    from aneira_luxury_presentation import decorate_html

    _,page,_ = build_presentation(fresh_root(tmp_path))
    rendered = decorate_html(page.encode(), "/affirmations", theme).decode()
    assert rendered.count('name="theme-color"') == 1
    assert f'name="theme-color" content="{color}"' in rendered
    assert rendered.count('name="viewport"') == 1
    assert 'content="width=device-width,initial-scale=1,viewport-fit=cover"' in rendered
    assert f'data-aneira-theme="{theme}"' in rendered
    dv = decorate_html(b'<html><head><meta name="theme-color" content="#572780"></head>'
                       b'<body></body></html>', "/dv-hub/", theme)
    assert b'content="#572780"' in dv
    assert b'data-aneira-theme="protected"' in dv


def test_results_proportional_display_changes_only_sample_lettering():
    from PIL import Image, ImageChops, ImageDraw
    source=ROOT/"source"/"affirmation-machine-v2"
    original=Image.open(source/"results-approved.jpg").convert("RGB")
    assert original.size==(861,1536)
    expected=original.resize((709,1265),Image.Resampling.LANCZOS)
    actual=Image.open(source/"results-display.png").convert("RGB")
    assert actual.size==(709,1265)
    # Include only the three explicitly approved glyph rectangles and
    # the Lanczos filter support, not the ornate frame or leaf controls.
    unchanged=Image.new("L",expected.size,255);draw=ImageDraw.Draw(unchanged)
    for x,y,r,b in ((184,538,685,667),(215,780,662,909),(180,1022,691,1150)):
        draw.rectangle((int(x*709/861)-4,int(y*1265/1536)-4,int(r*709/861)+4,int(b*1265/1536)+4),fill=0)
    diff=ImageChops.difference(expected,actual)
    assert diff.getbbox() is not None
    for channel in diff.split():assert ImageChops.multiply(channel,unchanged).getbbox() is None
