"""Install approved ANEIRA five-screen graphical presentation without touching intelligence.

Verify exact artwork in the repository checkout. Presentation activation is
independent of provider availability; actual generation retains validation.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import json
import logging

from release_preflight.verify_approved_five_graphics import verify

LOG = logging.getLogger("aneira.affirmations.approved_graphics")


def build_presentation(root: Path, source_root: Path | None = None):
    root = Path(root)
    source_root = Path(source_root) if source_root is not None else root
    approved = verify(source_root)
    public = root / "static" / "affirmation-machine-v2"
    public.mkdir(parents=True, exist_ok=True)
    for i, original in enumerate(approved, 1):
        target = public / f"{i}.png"
        if not target.exists() or sha256(target.read_bytes()).digest() != sha256(original.read_bytes()).digest():
            copyfile(original, target)

    source = source_root / "affirmation_machine_ui"
    css = (source / "approved_v2.css").read_bytes()
    js = (source / "approved_v2.js").read_bytes()
    html = (source / "approved_v2.html").read_text(encoding="utf-8")
    token = sha256(css + js + html.encode("utf-8")).hexdigest()[:16]
    (public / "approved_v2.css").write_bytes(css)
    (public / "approved_v2.js").write_bytes(js)

    path = root / "dashboard" / "affirmation_calibrator.html"
    page = path.read_text(encoding="utf-8")
    expected = '<body class="unified-body">'
    print_root = '<div id="print-root" aria-hidden="true"></div>'
    if page.count(expected) != 1 or page.count(print_root) != 1 or page.count("</body>") != 1:
        raise RuntimeError("Original Affirmations Vault / print DOM changed; refusing unsafe replacement")
    links = (
        f'<link rel="stylesheet" href="/static/affirmation-machine-v2/approved_v2.css?v={token}">'
        f'<script defer src="/static/affirmation-machine-v2/approved_v2.js?v={token}"></script>'
    )
    page = page.replace("</head>", links + "</head>", 1)
    page = page.replace(
        expected,
        '<body class="unified-body am-v2-body">' + html +
        '<dialog id="am-tools" aria-label="Affirmations, Vault, Identity Atelier and Living Collection">'
        '<nav class="am-v2-nav am-v2-tools-nav" aria-label="ANEIRA navigation">'
        '<a href="/dashboard/">Home</a><a href="/my-account">My Account</a>'
        '<button class="am-close" id="am-tools-close" type="button">Close</button></nav>',
        1,
    )
    page = page.replace(print_root, "", 1).replace(
        "</body>", "</dialog>" + print_root + "</body>", 1
    )
    return path, page, public


def install_affirmation_machine_v2(root, app=None, verify_live=None, *, source_root=None):
    """Publish verified PNGs to the runtime, never fall back to old imagery.

    Compatibility arguments are retained. Gemini generation, validation,
    and error recovery remain in the existing authenticated engine.
    """
    root = Path(root)
    path, page, public = build_presentation(root, source_root)
    temporary = path.with_suffix(".approved-pending")
    temporary.write_text(page, encoding="utf-8")
    temporary.replace(path)
    (public / "release-ready.json").write_text(
        json.dumps({"active": True, "source": "native CSS stages; archived original approved PNGs retained"}),
        encoding="utf-8",
    )
    LOG.info("Owner-approved five-screen presentation activated; original intelligence retained")
