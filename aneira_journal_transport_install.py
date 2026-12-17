"""Expose the existing Freestyle provider call without sharing prompts or records."""

from pathlib import Path


def install_journal_transport(root: Path) -> None:
    path = root / "interactive_journal_engine.py"
    source = path.read_text(encoding="utf-8")
    anchors = (
        "def _gemini_reply(",
        "    key = _os.environ.get('GEMINI_API_KEY', '').strip()",
        "    history = []",
        "    # Use the official Gemini Developer API-key header",
        '    candidates = data.get(\'candidates\') or []',
    )
    try:
        start, key, history, transport, candidates = (
            source.index(anchor, source.index(anchors[0])) for anchor in anchors
        )
    except ValueError as exc:
        raise RuntimeError("Freestyle generation transport has changed; cannot share it safely") from exc
    if not start < key < history < transport < candidates:
        raise RuntimeError("Unexpected Freestyle generation transport layout")
    request = source[transport:candidates]
    replacements = (
        ("range(2)", "range(2 if retry else 1)"),
        ("timeout=25", "timeout=timeout"),
        ("status in (429, 500, 502, 503, 504) and attempt == 0", "retry and status in (429, 500, 502, 503, 504) and attempt == 0"),
        ("if attempt == 0:", "if retry and attempt == 0:"),
    )
    for old, new in replacements:
        if request.count(old) != 1:
            raise RuntimeError("Freestyle provider retry or timeout contract changed")
        request = request.replace(old, new, 1)
    shared = (
        "def _generate_journal_payload(payload, *, timeout=25, retry=True):\n"
        + source[key:history] + request + "    return data\n\n\n"
    )
    updated = (
        source[:start] + shared + source[start:key] + source[history:transport]
        + "    data = _generate_journal_payload(payload)\n" + source[candidates:]
    )
    compile(updated, str(path), "exec")
    path.write_text(updated, encoding="utf-8")
