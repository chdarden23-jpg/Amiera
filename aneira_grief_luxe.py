"""Grief Hub visual skin only. Preserve its active markup hooks, JS and API."""
import base64
import io
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _image(value):
    if value[:4] != b"RIFF" or value[8:12] != b"WEBP":
        raise RuntimeError("Invalid Grief Hub artwork")
    return "data:image/webp;base64," + base64.b64encode(value).decode("ascii")


def install_grief_luxe(root: Path):
    page = root / "dashboard" / "grief_hub.html"
    css = page.with_suffix(".css")
    markup = page.read_text(encoding="utf-8")
    if 'id="aneira-grief-reference"' in markup:
        return
    if markup.count("</head>") != 1 or markup.count('id="wave-quick"') != 1 or markup.count('id="sheet-body"') != 1:
        raise RuntimeError("Grief Hub markup changed; refusing to alter its existing controls")
    assets = {"MASTHEAD": base64.b64decode((HERE / "aneira_grief_masthead.webp.b64").read_text().strip(), validate=True)}
    source = base64.b64decode((HERE / "aneira_routines_design_assets.base64.txt").read_text().strip(), validate=True)
    with zipfile.ZipFile(io.BytesIO(source)) as archive:
        for label in ("footer", "lotus"):
            assets[label.upper()] = archive.read(f"aneira_routine_{label}.webp")
    style = (HERE / "aneira_grief_luxe.css").read_text(encoding="utf-8")
    for label, blob in assets.items():
        key = f"__GRIEF_{label}__"
        if key not in style:
            raise RuntimeError("Grief Hub artwork anchor missing")
        style = style.replace(key, _image(blob))
    css.write_text(css.read_text(encoding="utf-8") + "\n" + style, encoding="utf-8")
    # Existing CSS endpoint remains the source; load it last, after global layout
    # sheets, so the mobile and desktop scope wins without changing those sheets.
    link = '<link rel="stylesheet" href="/grief-hub/assets/grief_hub.css" defer>'
    if markup.count(link) != 1:
        raise RuntimeError("Grief Hub stylesheet reference changed")
    markup = markup.replace(link, "", 1)
    markup = markup.replace("</head>", '<link rel="stylesheet" id="aneira-grief-reference" href="/grief-hub/assets/grief_hub.css?v=20261217-luxe">\n</head>', 1)
    page.write_text(markup, encoding="utf-8")
