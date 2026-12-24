"""Install DV-only phone presentation for two existing recovery experiences."""
from hashlib import sha256
from pathlib import Path

SOURCE = Path(__file__).with_name("dv_exact_ui")


def install_dv_affirm_journal_phone(root):
    assets = {}
    for ext in ("css", "js"):
        name = f"dv-studio-phone.{ext}"
        data = (SOURCE / name).read_bytes()
        assets[ext] = f"/static/{name}?v={sha256(data).hexdigest()[:12]}"
        (Path(root) / "static" / name).write_bytes(data)
    for folder, layout in (
        ("aneira_affirmations", "aneira-affirmations-index"),
        ("journal_studio", "journal-studio-index"),
    ):
        page = Path(root) / folder / "index.html"
        markup = page.read_text(encoding="utf-8")
        if "/static/dv-studio-phone.js" in markup:
            continue
        if markup.count("</head>") != 1 or f'data-aneira-layout="{layout}"' not in markup:
            raise RuntimeError(f"DV studio index changed: {folder}")
        page.write_text(markup.replace("</head>",
            f'<link rel="stylesheet" href="{assets["css"]}">'
            f'<script defer src="{assets["js"]}"></script></head>', 1), encoding="utf-8")
