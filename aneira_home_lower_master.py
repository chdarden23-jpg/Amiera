"""Owner-approved lower member home: original crops over the existing live fields."""
from pathlib import Path
import re

MARKER = 'data-approved-home-lower="20261216"'
CSS_MARKER = 'ANEIRA_APPROVED_LOWER_HOME_20261216'
NAMES = ('headings', 'boards', 'records-control', 'foot')
ASSET_PATH = '/static/member-home/lower-master'
UPPER = 'data-approved-home-master="20261216"'


def _image(name: str, width: int, height: int) -> str:
    return (f'<img class="am-lower-picture am-lower-{name}" src="{ASSET_PATH}/{name}.webp" '
            f'alt="" width="{width}" height="{height}" decoding="async" draggable="false">')


def _replace_lower(html: str) -> str:
    if MARKER in html:
        return html
    if html.count(UPPER) != 1:
        raise RuntimeError("ANEIRA lower artwork requires the unchanged approved upper homepage")
    start = html.index('<div class="am-bottom-grid">', html.index(UPPER))
    details = html.index('<details class="am-existing" id="personal-records">', start)
    end = html.index('</details>', details) + len('</details>')
    panels, records = html[start:details], html[details:end]
    for live in ('am-activity', 'am-journals', 'am-saved'):
        if panels.count(f'id="{live}"') != 1:
            raise RuntimeError(f"ANEIRA lower artwork: missing or ambiguous existing {live}")
    label = 'Personal Dashboard &amp; Saved Records'
    original_summary = f'<summary>{label}</summary>'
    if records.count(original_summary) != 1:
        raise RuntimeError("ANEIRA lower artwork: existing native summary changed")
    records = records.replace(original_summary,
        f'<summary>{_image("records-control", 1190, 431)}<span class="am-lower-sr">{label}</span></summary>', 1)
    result = (html[:start] + f'<div class="am-lower-master" {MARKER}><div class="am-lower-display">'
              + _image('headings', 1190, 241) + _image('boards', 1190, 492)
              + panels + '</div>' + records + _image('foot', 1190, 158) + '</div>' + html[end:])
    result, count = re.subn(r'(/dashboard/member_home\.css)(?:\?[^\"<>]*)?',
                           r'\1?v=approved-lower-master-20261216', result, count=1)
    if count != 1:
        raise RuntimeError("ANEIRA lower artwork: dashboard stylesheet not found")
    return result


def install_home_lower_master(root: Path) -> None:
    source = Path(__file__).with_name('static') / 'member-home' / 'lower-master'
    target = root / 'static' / 'member-home' / 'lower-master'
    target.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        (target / f'{name}.webp').write_bytes((source / f'{name}.webp').read_bytes())
    html_path = root / 'dashboard' / 'index.html'
    css_path = root / 'dashboard' / 'member_home.css'
    html = html_path.read_text(encoding='utf-8')
    installed = _replace_lower(html)
    if installed != html:
        html_path.write_text(installed, encoding='utf-8')
    css = css_path.read_text(encoding='utf-8')
    if CSS_MARKER not in css:
        css_path.write_text(css.rstrip() + '\n' + (source / 'approved.css').read_text(encoding='utf-8'), encoding='utf-8')
