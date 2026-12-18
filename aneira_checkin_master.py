"""Install owner-supplied Check-In artwork without replacing live controls or logic."""
import re
from pathlib import Path
from hashlib import sha256
from PIL import Image

MARKER = 'data-checkin-master="20261216"'
LOCKED_MARKER = 'data-dc-locked="20261218"'
LOCKED_ASSET = "daily-check-in-original.jpg"
LOCKED_SHA256 = "4301884809d1b72612f27911dad20712a98dd3bf996128ab1a7dc7f8a77bfbfc"
DIR = 'checkin-master'
MIRROR = (1086, (0, 440, 789, 1004, 1448))


def _art():
    width, bounds = MIRROR
    return (f'<div class="ack-art ack-mirror-art" aria-hidden="true">'
            f'<img alt="" draggable="false" decoding="sync" loading="eager" fetchpriority="high" '
            f'width="{width}" height="{bounds[-1]}" src="/static/{DIR}/mirror-complete.png"></div>')


def _once(html, original, replacement):
    if html.count(original) != 1:
        raise RuntimeError("Daily Check-In master contract changed: " + original[:100])
    return html.replace(original, replacement, 1)


def verify_daily_checkin_integrity(css_payload: str, artwork: bytes) -> bool:
    """Fail the release if the original asset or the single-frame layout changes."""
    if sha256(artwork).hexdigest() != LOCKED_SHA256:
        raise RuntimeError("Daily Check-In source image fingerprint changed")
    required = (
        "100dvh", "env(safe-area-inset-top", "env(safe-area-inset-bottom",
        "aspect-ratio:2/3", "width:min(100%,calc(var(--dc-usable) * 2 / 3))",
        "#dc-locked > .dc-master", "#dc-locked #submit", "#dc-locked #patterns",
    )
    missing = [token for token in required if token not in css_payload]
    if missing:
        raise RuntimeError(f"Daily Check-In layout contract missing: {missing}")
    compact = "".join(css_payload.split())
    rules = re.sub(r"/\*.*?\*/", "", compact, flags=re.S)
    vertical_distribution = any(
        "justify-content:space-between" in declarations and
        ("flex-direction:column" in declarations or ".checkin-inner-stack" in selector)
        for selector, declarations in re.findall(r"([^{}]+)\{([^{}]*)\}", rules)
    )
    if vertical_distribution or any(token in compact for token in (
        ".dc-fitted-art", "--dc-extra", "--dc-gap-",
        "background-size:100%100%", "min-height:var(--dc-usable)",
    )):
        raise RuntimeError("Daily Check-In must not stretch the artwork or its card spacing")
    return True


def install_checkin_master(root: Path) -> None:
    source = Path(__file__).with_name('static') / DIR
    target = root / 'static' / DIR
    target.mkdir(parents=True, exist_ok=True)
    original = (source / LOCKED_ASSET).read_bytes()
    locked_css = (source / "daily-check-in-locked.css").read_text(encoding="utf-8")
    verify_daily_checkin_integrity(locked_css, original)
    # Reassemble the approved source tiles losslessly; no scaling, recoloring or
    # alterations to their pixels. This prevents independent tile-paint races.
    width, bounds = MIRROR
    with Image.new("RGBA", (width, bounds[-1])) as complete:
        profile = None
        for i, (start, stop) in enumerate(zip(bounds, bounds[1:])):
            with Image.open(source / f"mirror-{i}.webp") as tile:
                if tile.size != (width, stop - start):
                    raise RuntimeError("Approved Daily Mirror tile geometry changed")
                if i == 0:
                    profile = tile.info.get("icc_profile")
                complete.paste(tile.convert("RGBA"), (0, start))
        complete.save(target / "mirror-complete.png", format="PNG", compress_level=3,
                      **({"icc_profile": profile} if profile else {}))
    (target / LOCKED_ASSET).write_bytes(original)
    html_file = root / 'dashboard' / 'daily_checkin.html'
    css_file = root / 'dashboard' / 'daily_checkin.css'
    html = html_file.read_text(encoding='utf-8')
    if LOCKED_MARKER not in html:
        html = _once(html, '<main class="checkin-shell">',
                     f'<main id="dc-locked" {LOCKED_MARKER}>'
                     f'<img class="dc-master" alt="" aria-hidden="true" width="1024" height="1536" '
                     f'decoding="sync" fetchpriority="high" draggable="false" src="/static/{DIR}/{LOCKED_ASSET}">')
        html = _once(html, 'aria-label="Daily affirmation" hidden>',
                     'aria-label="Daily affirmation" hidden>'+_art())
        html = _once(html, '<section id="result"', f'</main><div class="checkin-shell dc-mirror-host" {MARKER}><section id="result"')
        html = _once(html, '</main><dialog id="feelings-dialog"', '</div><dialog id="feelings-dialog"')
        html = _once(html, 'href="/dashboard/daily-check-in.css"', 'href="/dashboard/daily-check-in.css?v=aneira-checkin-tight-frame-20261218"')
        html = _once(html, 'name="theme-color" content="#21102f"', 'name="theme-color" content="#38091f"')
        html = _once(html, '</head>', '<link rel="preload" as="image" href="/static/checkin-master/mirror-complete.png"></head>')
        html_file.write_text(html, encoding='utf-8')
    css_file.write_text((source / 'existing-mirror-only.css').read_text(encoding='utf-8') +
                        '\n' + locked_css, encoding='utf-8')
