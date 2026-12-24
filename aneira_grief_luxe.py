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
    markup = _install_approved_mobile_home(page, css, markup)
    page.write_text(markup, encoding="utf-8")


GRIEF_HOME_UI = HERE / "grief_home_ui"
GRIEF_HOME_SHA256 = "2cad2b9b05829956d9a76059751f77ddf325869ce6a225a1c83c515d4e40ab87"


def _art_button(label, action, bounds):
    x0, y0, x1, y1 = bounds
    assert 0 <= x0 < x1 <= 709 and 214 <= y0 < y1 <= 1245
    rect = x0 / 709, (y0 - 214) / 1031, (x1 - x0) / 709, (y1 - y0) / 1031
    style = ";".join(f"{name}:{value:.8%}" for name,value in zip(("left","top","width","height"),rect))
    return f'<button type="button" class="gh-hotspot" aria-label="{label}" data-gh-open="{action}" style="{style}"></button>'


def _install_approved_mobile_home(page, css, markup):
    """Use the exact supplied 709×1536 image and preserve the existing workspace."""
    from hashlib import sha256
    import re
    import struct

    image = (GRIEF_HOME_UI / "approved.png").read_bytes()
    if (sha256(image).hexdigest() != GRIEF_HOME_SHA256 or image[:8] != b"\x89PNG\r\n\x1a\n"
            or struct.unpack(">II", image[16:24]) != (709,1536)):
        raise RuntimeError("Owner-approved Grief Hub artwork did not match its source")
    ui_css = (GRIEF_HOME_UI / "mobile.css").read_text(encoding="utf-8")
    ui_js = (GRIEF_HOME_UI / "mobile.js").read_text(encoding="utf-8")
    token = sha256(image + ui_css.encode() + ui_js.encode()).hexdigest()[:12]
    buttons = "".join(_art_button(*spec) for spec in (
        ("Enter Track A: Bereavement and Death Loss", "A", (122, 463, 352, 740)),
        ("Enter Track B: Major Life Loss", "B", (358, 463, 588, 740)),
        ("Wave Reset: Immediate grief support", "wave", (116, 1115, 594, 1210)),
    ))
    panel = (
        '<section id="gh-approved-home" aria-label="Grief Hub home">'
        '<nav class="gh-home-nav" aria-label="Grief Hub navigation"><a href="/dashboard/">Home</a>'
        '<a href="/my-account">My Account</a></nav>'
        '<div class="gh-workspace"><div class="gh-art">'
        f'<img src="/grief-hub/assets/approved-home.png?v={token}" width="709" height="1536" alt="" decoding="sync" fetchpriority="high">'
        '<p class="gh-sr">Understanding loss. Navigating grief. Rebuilding life. '
        '24 educational chapters, 7 interactive workspaces, 4 structured assessments, and personalized practical tools. '
        'Self-directed support for your individual loss. Assessments are not diagnostic.</p>'
        + buttons + '</div></div>'
        '<p id="gh-home-error" class="gh-home-error" role="alert"></p></section>'
    )
    markup, n = re.subn(r'<body\b[^>]*>', lambda m: m.group()+panel, markup, count=1, flags=re.I)
    if n != 1 or markup.count('<div class="footnav">') != 1:
        raise RuntimeError("Grief Hub mobile entry points changed")
    markup = markup.replace('<div class="footnav">', '<div class="footnav"><a class="gh-return-home" href="/grief-hub/">Grief Hub Home</a>', 1)
    old_bar = '<a class="brand" href="/dashboard/" aria-label="ANEIRA dashboard">ANEIRA</a><a class="home" href="/dashboard/">Dashboard</a>'
    new_bar = ('<a class="brand" href="/grief-hub/" aria-label="Grief Hub Home">ANEIRA</a>'
               '<a class="home" href="/dashboard/">Home</a><a class="gh-account-link" href="/my-account">My Account</a>')
    if markup.count(old_bar) != 1:
        raise RuntimeError("Grief Hub workspace navigation changed")
    markup = markup.replace(old_bar, new_bar, 1)

    markup = markup.replace('grief_hub.css?v=20261217-luxe', f'grief_hub.css?v={token}', 1)
    markup = markup.replace('src="/grief-hub/assets/grief_hub.js"', f'src="/grief-hub/assets/grief_hub.js?v={token}"', 1)

    controller = page.with_suffix(".js")
    js = controller.read_text(encoding="utf-8")
    original = "subtype:b.dataset.track==='B'?$('track-subtype').value:''});closeSheet();await refresh()"
    replacement = ("subtype:b.dataset.track==='B'?$('track-subtype').value:''});"
                   "if(griefHomeTrackPending){await refresh();closeSheet();openGriefWorkspace();}"
                   "else{closeSheet();await refresh()}")
    if js.count(original) != 1 or js.count("function closeSheet(){") != 1:
        raise RuntimeError("Existing Grief Hub track controls changed")
    js = js.replace(original, replacement, 1).replace("function closeSheet(){", "function closeSheet(){griefHomeTrackPending=false;", 1)

    route = page.with_suffix(".py")
    python = route.read_text(encoding="utf-8")
    guard = " if name not in ('grief_hub.js','grief_hub.css'):"
    if python.count(guard) != 1:
        raise RuntimeError("Existing authenticated Grief Hub asset route changed")
    # Authentication in the existing route runs before the asset whitelist.
    python = python.replace(guard, " if name=='approved-home.png':return FileResponse(HERE/name,media_type='image/png')\n"+guard, 1)

    (page.parent / "approved-home.png").write_bytes(image)
    route.write_text(python, encoding="utf-8")
    controller.write_text(js+"\n"+ui_js, encoding="utf-8")
    with css.open("a", encoding="utf-8") as file:
        file.write("\n"+ui_css)
    return markup
