"""Install owner-supplied Check-In artwork without replacing live controls or logic."""
from pathlib import Path
from PIL import Image

MARKER = 'data-checkin-master="20261216"'
CSS_MARKER = 'ANEIRA_CHECKIN_MASTER_20261216'
DIR = 'checkin-master'
ART = {
    'form': (709, (0, 244, 811, 1118, 1536)),
    'mirror': (1086, (0, 440, 789, 1004, 1448)),
}
CONTROLS = ('active', 'inactive', 'thumb', 'meter-fill', 'meter-empty')


def _art(group):
    width, bounds = ART[group]
    if group == "mirror":
        # One decoded artwork, rather than four independently painted tiles.
        return (f'<div class="ack-art ack-mirror-art" aria-hidden="true">'
                f'<img alt="" draggable="false" decoding="sync" loading="eager" fetchpriority="high" '
                f'width="{width}" height="{bounds[-1]}" src="/static/{DIR}/mirror-complete.png"></div>')
    imgs = ''.join(
        f'<img alt="" draggable="false" decoding="async" width="{width}" height="{stop-start}" '
        f'src="/static/{DIR}/{group}-{i}.webp">'
        for i, (start, stop) in enumerate(zip(bounds, bounds[1:]))
    )
    return f'<div class="ack-art ack-{group}-art" aria-hidden="true">{imgs}</div>'


def _once(html, original, replacement):
    if html.count(original) != 1:
        raise RuntimeError("Daily Check-In master contract changed: " + original[:100])
    return html.replace(original, replacement, 1)


def install_checkin_master(root: Path) -> None:
    source = Path(__file__).with_name('static') / DIR
    target = root / 'static' / DIR
    target.mkdir(parents=True, exist_ok=True)
    for name in (*CONTROLS, *(f'{group}-{i}' for group in ART for i in range(4))):
        (target / f'{name}.webp').write_bytes((source / f'{name}.webp').read_bytes())
    # Reassemble the approved source tiles losslessly; no scaling, recoloring or
    # alterations to their pixels. This prevents independent tile-paint races.
    width, bounds = ART["mirror"]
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
    html_file = root / 'dashboard' / 'daily_checkin.html'
    css_file = root / 'dashboard' / 'daily_checkin.css'
    html = html_file.read_text(encoding='utf-8')
    if MARKER not in html:
        html = _once(html, '<main class="checkin-shell">', f'<main class="checkin-shell" {MARKER}>'+_art('form'))
        html = _once(html, 'aria-label="Daily affirmation" hidden>', 'aria-label="Daily affirmation" hidden>'+_art('mirror'))
        html = _once(html, '<form id="daily-form">', '<form id="daily-form"><div class="checkin-fields">')
        html = _once(html, '<div class="submit-area">', '</div><div class="submit-area">')
        # The art contains the approved fixed labels. Native labels remain accessible.
        html = _once(html, 'href="/dashboard/daily-check-in.css"', 'href="/dashboard/daily-check-in.css?v=aneira-checkin-viewport-fit-20261218"')
        html = _once(html, '</head>', '<link rel="preload" as="image" href="/static/checkin-master/mirror-complete.png"></head>')
        html_file.write_text(html, encoding='utf-8')
    css = css_file.read_text(encoding='utf-8')
    if CSS_MARKER not in css:
        css_file.write_text(css.rstrip() + '\n' + (source / 'approved.css').read_text(encoding='utf-8'), encoding='utf-8')
