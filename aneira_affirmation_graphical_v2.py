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

    # The newly approved replacements are additional original assets. Do not
    # alter the existing five PNG locks or re-encode any supplied artwork.
    from PIL import Image
    for name, digest, dimensions in (
        ("shared-frame-approved.jpg", "aebe2123218c3cfb83c74585e56c171e4f4b6cc24c3ddc53f39bb6732579785f", (709, 1536)),
        ("shared-question-display.png", "2e42eb916ef8c8f39863f7cc2f537ea065212333f2171bc4a04eaf7e09471eb9", (709, 1536)),
        ("calculation-approved.jpg", "55c0559a2730f8ed34ce0b3c5d93f3ed041b8a2a8533086102d4e1fe34dfcd19", (861, 1536)),
        ("results-approved.jpg", "5ce337a13caec728fdb4aa4e2f87f4a199d0406ef70d5401a1f33087fa943a3e", (861, 1536)),
        ("results-display.png", "6c36d5bde1cc219d88d901337eead6bcf9c31cdefba944b056288efcc27769fa", (709, 1265)),
    ):
        original = source_root / "source" / "affirmation-machine-v2" / name
        if sha256(original.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"{name} differs from owner attachment")
        with Image.open(original) as image:
            if image.size != dimensions or image.format != ("PNG" if name.endswith(".png") else "JPEG"):
                raise RuntimeError(f"{name} dimensions or format changed")
            image.verify()
        target = public / name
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
    preload = "".join(
        f'<link rel="preload" as="image" href="/static/affirmation-machine-v2/{name}">'
        for name in ("shared-frame-approved.jpg", "shared-question-display.png", "calculation-approved.jpg", "results-display.png")
    )
    links = (
        preload +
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
        json.dumps({"active": True, "source": "exact original owner artwork and authorized dynamic text surfaces"}),
        encoding="utf-8",
    )
    LOG.info("Owner-approved five-screen presentation activated; original intelligence retained")
