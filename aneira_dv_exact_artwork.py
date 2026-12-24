"""Install the exact owner-supplied mobile DV index, without changing its routes."""
from hashlib import sha256
from html import escape
from pathlib import Path
import struct

SOURCE = Path(__file__).with_name("dv_exact_ui")
DIGEST = "e2f0ae6522684c8d068dc0a6f3596212798230b924cf01447859645302419bc2"
WIDTH, HEIGHT, TOP, ART_HEIGHT = 709, 1536, 214, 1031
# Measured from the supplied pixels: left, top, right, bottom. No UI text or
# graphics are painted on the cards; keyboard focus remains visible.
ZONES = (
    ("Assessments — Start Here", "/assessments/", (32, 554, 677, 730)),
    ("Education Center", "/education/", (32, 746, 348, 873)),
    ("Journal Atelier", "/journal-studio/?via=dv-hub", (361, 746, 677, 873)),
    ("Guided Journaling", "/interactive-journaling?via=dv-hub", (32, 884, 348, 1013)),
    ("Emotion-Led Interactives", "/emotions/", (361, 884, 677, 1013)),
    ("Interactive Affirmations", "/recovery-studio/affirmations/?via=dv-hub", (32, 1025, 348, 1152)),
    ("I Feel Triggered", "/recovery-studio/triggered?via=dv-hub", (361, 1025, 677, 1152)),
)
EXIT = ('<a class="dv-x-exit" href="https://www.google.com/" rel="noreferrer" '
        'onclick="try{event.preventDefault();window.location.replace(\'https://www.google.com\');return false;}catch(e){return true;}" '
        'title="Leave this website. This does not clear browser history.">Quick Exit</a>')


def _zone(name, href, box):
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= WIDTH and TOP <= y0 < y1 <= TOP + ART_HEIGHT):
        raise ValueError("DV artwork hotspot falls outside the functional panel")
    left, top = x0 * 100 / WIDTH, (y0 - TOP) * 100 / ART_HEIGHT
    width, height = (x1 - x0) * 100 / WIDTH, (y1 - y0) * 100 / ART_HEIGHT
    return (f'<a class="dv-x-hotspot" href="{escape(href, quote=True)}" aria-label="{escape(name, quote=True)}" '
            f'style="left:{left:.8f}%;top:{top:.8f}%;width:{width:.8f}%;height:{height:.8f}%"></a>')


def _install_assessment_mobile_layout(root):
    # Keep the canonical assessment chooser, wording, and destinations.
    folder = Path(root) / "assessments"
    page = folder / "index.html"
    markup = page.read_text(encoding="utf-8")
    if '/assessments/mobile-fit.css' in markup:
        return
    if markup.count("</head>") != 1 or 'data-aneira-layout="assessments-index"' not in markup:
        raise RuntimeError("Assessment index structure changed")
    stylesheet = (SOURCE / "assessment-mobile.css").read_bytes()
    version = sha256(stylesheet).hexdigest()[:12]
    (folder / "mobile-fit.css").write_bytes(stylesheet)
    page.write_text(markup.replace("</head>",
        f'<link rel="stylesheet" href="/assessments/mobile-fit.css?v={version}"></head>', 1),
        encoding="utf-8")


def _install_integrated_assessment_fit(root):
    folder = Path(root) / "integrated-assessment"
    page = folder / "index.html"
    markup = page.read_text(encoding="utf-8")
    href = "/integrated-assessment/phone-fit.css"
    if href in markup:
        return
    if markup.count("</head>") != 1 or 'data-aneira-layout="integrated-assessment-index"' not in markup:
        raise RuntimeError("Integrated assessment index structure changed")
    css = (SOURCE / "integrated-phone.css").read_bytes()
    version = sha256(css).hexdigest()[:12]
    (folder / "phone-fit.css").write_bytes(css)
    script = (SOURCE / "integrated-phone.js").read_bytes()
    script_version = sha256(script).hexdigest()[:12]
    (folder / "phone-fit.js").write_bytes(script)
    page.write_text(markup.replace("</head>",
        f'<link rel="stylesheet" href="{href}?v={version}">'
        f'<script defer src="/integrated-assessment/phone-fit.js?v={script_version}"></script></head>',
        1), encoding="utf-8")


def _install_dv_assessment_pair_fit(root):
    assets = {kind: (SOURCE / f"assessment-pair.{kind}").read_bytes()
              for kind in ("css", "js")}
    for route in ("rcdi", "ipsd"):
        folder = Path(root) / route
        page = folder / "index.html"
        markup = page.read_text(encoding="utf-8")
        prefix = f"/{route}/phone-assessment."
        if prefix in markup:
            continue
        if markup.count("</head>") != 1 or f'data-aneira-layout="{route}-index"' not in markup:
            raise RuntimeError(f"{route} assessment index structure changed")
        for kind, content in assets.items():
            (folder / f"phone-assessment.{kind}").write_bytes(content)
        css, js = (sha256(assets[kind]).hexdigest()[:12] for kind in ("css", "js"))
        page.write_text(markup.replace("</head>",
            f'<link rel="stylesheet" href="{prefix}css?v={css}">'
            f'<script defer src="{prefix}js?v={js}"></script></head>', 1), encoding="utf-8")


def _install_dv_triggered_fit(root):
    root = Path(root)
    folder = root / "dv-hub"
    page = root / "aneira_triggered" / "index.html"
    markup = page.read_text(encoding="utf-8")
    if '/dv-hub/triggered-phone.css' in markup:
        return
    if markup.count("</head>") != 1 or 'data-aneira-layout="aneira-triggered-index"' not in markup:
        raise RuntimeError("Triggered entry structure changed")
    assets = {kind: (SOURCE / f"triggered-phone.{kind}").read_bytes()
              for kind in ("css", "js")}
    for kind, content in assets.items():
        (folder / f"triggered-phone.{kind}").write_bytes(content)
    css, js = (sha256(assets[kind]).hexdigest()[:12] for kind in ("css", "js"))
    page.write_text(markup.replace("</head>",
        f'<link rel="stylesheet" href="/dv-hub/triggered-phone.css?v={css}">'
        f'<script defer src="/dv-hub/triggered-phone.js?v={js}"></script></head>',
        1), encoding="utf-8")


def install_dv_exact_artwork(root):
    _install_assessment_mobile_layout(root)
    _install_integrated_assessment_fit(root)
    _install_dv_assessment_pair_fit(root)
    _install_dv_triggered_fit(root)
    from aneira_dv_affirm_journal_phone import install_dv_affirm_journal_phone
    install_dv_affirm_journal_phone(root)
    from aneira_dv_reports_mobile import install_dv_reports_mobile
    install_dv_reports_mobile(root)
    from aneira_education_phone import install_education_phone
    install_education_phone(root)
    from aneira_dv_emotional_mobile import install_emotions_mobile
    install_emotions_mobile(root)
    hub_dir = Path(root) / "dv-hub"
    page = hub_dir / "index.html"
    markup = page.read_text(encoding="utf-8")
    if 'id="dv-approved-mobile"' in markup:
        return
    if markup.count("</head>") != 1 or markup.count("<body>") != 1:
        raise RuntimeError("DV page structure changed; refusing to replace the original markup")
    source = (SOURCE / "approved.png").read_bytes()
    if (sha256(source).hexdigest() != DIGEST or source[:8] != b"\x89PNG\r\n\x1a\n"
            or struct.unpack(">II", source[16:24]) != (WIDTH, HEIGHT)):
        raise RuntimeError("Owner-approved DV artwork did not match the original")
    (hub_dir / "approved-mobile.png").write_bytes(source)
    stylesheet = (SOURCE / "mobile.css").read_bytes()
    version = sha256(stylesheet).hexdigest()[:12]
    (hub_dir / "approved-mobile.css").write_bytes(stylesheet)
    hotspots = "".join(_zone(*item) for item in ZONES)
    panel = ('<section id="dv-approved-mobile" aria-label="Domestic Violence Hub">'
             '<nav class="dv-x-nav" aria-label="Domestic Violence Hub navigation">'
             '<a href="/dashboard/">Home</a><a href="/my-account">My Account</a>' + EXIT + '</nav>'
             '<main class="dv-x-workspace"><div class="dv-x-art" aria-label="Domestic Violence Hub tools">'
             '<img src="/dv-hub/approved-mobile.png" width="709" height="1536" alt="" '
             'decoding="sync" fetchpriority="high">' + hotspots + '</div></main></section>')
    markup = markup.replace("</head>",
        f'<link rel="stylesheet" href="/dv-hub/approved-mobile.css?v={version}"></head>', 1)
    page.write_text(markup.replace("<body>", "<body>" + panel, 1), encoding="utf-8")
