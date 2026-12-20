"""Install approved ANEIRA five-screen graphical presentation without touching intelligence.

Only activate after five exact owner-approved PNGs are available and the
existing configured Gemini provider has passed a real three-card preflight.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from threading import Thread
import json
import logging
import os

from release_preflight.verify_approved_five_graphics import verify

LOG = logging.getLogger("aneira.affirmations.approved_graphics")


def build_presentation(root: Path):
    approved = verify(root)
    public = root / "static" / "affirmation-machine-v2"
    public.mkdir(parents=True, exist_ok=True)
    for i, original in enumerate(approved, 1):
        target = public / f"{i}.png"
        if not target.exists() or sha256(target.read_bytes()).digest() != sha256(original.read_bytes()).digest():
            copyfile(original, target)

    source = root / "affirmation_machine_ui"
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
        '<button class="am-close" id="am-tools-close" type="button">Close</button>',
        1,
    )
    page = page.replace(print_root, "", 1).replace(
        "</body>", "</dialog>" + print_root + "</body>", 1
    )
    return path, page, public


def install_affirmation_machine_v2(root, app=None, verify_live=None):
    """Keep existing interface intact until exact assets and live provider validate."""
    root = Path(root)
    if not (root / "source" / "affirmation-machine-v2" / "1.png").is_file():
        raise FileNotFoundError("Five approved artwork files have not reached GitHub; no v2 activation")

    path, page, public = build_presentation(root)

    def activate():
        temporary = path.with_suffix(".approved-pending")
        temporary.write_text(page, encoding="utf-8")
        temporary.replace(path)
        (public / "release-ready.json").write_text(
            json.dumps({"active": True, "source": "five owner-approved unmodified PNGs"}),
            encoding="utf-8",
        )

    if os.environ.get("RENDER_SERVICE_ID") != "srv-db5j8najnfac73amo9i0":
        activate()
        return

    if app is None or verify_live is None:
        raise RuntimeError("Real Gemini provider verification is required for production activation")

    def check_live():
        inputs = {
            "feelings": ["Anxious"], "needs": ["Clarity"], "desired": ["In Control"],
            "feeling_text": "I feel anxious.",
            "need_text": "I need clarity on my priorities.",
            "desired_text": "I want to act with steadiness.",
        }
        try:
            cards = verify_live(inputs, [], None)
            if [card.get("type") for card in cards] != ["reality", "mantra", "standard"]:
                raise ValueError("Configured provider returned invalid card structure")
            if not all(card.get("text", "").strip() for card in cards):
                raise ValueError("Configured provider returned missing or empty affirmations")
            activate()
            LOG.info("Owner-approved five-screen presentation activated; original provider retained")
        except Exception:
            LOG.exception("New five-screen preflight failed; existing interface unchanged")

    app.router.on_startup.append(
        lambda: Thread(target=check_live, name="approved-five-screen-gate", daemon=True).start()
    )
