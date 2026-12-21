"""Install a presentation-only reader for native DV assessment results."""
from hashlib import sha256
from pathlib import Path

SOURCE = Path(__file__).with_name("dv_exact_ui")
ROUTES = ("integrated-assessment", "rcdi", "ipsd")


def install_dv_reports_mobile(root):
    assets = {kind: (SOURCE / f"reports-mobile.{kind}").read_bytes()
              for kind in ("css", "js")}
    versions = {kind: sha256(content).hexdigest()[:12]
                for kind, content in assets.items()}
    for route in ROUTES:
        folder = Path(root) / route
        index = folder / "index.html"
        markup = index.read_text(encoding="utf-8")
        prefix = f"/{route}/reports-mobile."
        if prefix in markup:
            continue
        if markup.count("</head>") != 1 or f'data-aneira-layout="{route}-index"' not in markup:
            raise RuntimeError(f"{route} assessment index structure changed")
        for kind, content in assets.items():
            (folder / f"reports-mobile.{kind}").write_bytes(content)
        index.write_text(markup.replace("</head>",
            f'<link rel="stylesheet" href="{prefix}css?v={versions["css"]}">'
            f'<script defer src="{prefix}js?v={versions["js"]}"></script></head>', 1),
            encoding="utf-8")
