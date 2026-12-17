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



ACCOUNT_CSS = r"""
/* ANEIRA_ACCOUNT_RELOCATION_20261216 — presentation relocation only; original images unchanged. */
.aneira-member-home .am-account-nav { display:none; }
.aneira-member-home .am-lower-viewport {
  width:51.5%; margin-inline:auto; overflow:hidden;
}
.aneira-member-home .am-lower-viewport .am-lower-display {
  width:194.1747572815534%; max-width:none; container-type:inline-size;
}
html:not([data-aneira-account-view]) .aneira-member-home .am-lower-master #personal-records,
html:not([data-aneira-account-view]) .aneira-member-home .am-lower-master .am-lower-foot,
html:not([data-aneira-account-view]) .aneira-member-home .am-lower-master .am-metrics,
html:not([data-aneira-account-view]) .aneira-member-home .am-lower-master .am-bottom-grid > .am-panel:has(#am-journals) {
  display:none!important;
}
html[data-aneira-account-view] .aneira-member-home .am-master-stage { display:none!important; margin:0!important; }
html[data-aneira-account-view] .aneira-member-home .am-account-nav {
  display:flex; align-items:center; justify-content:space-between; gap:12px;
  padding:18px clamp(14px,4vw,32px); color:#FFF0CA;
}
html[data-aneira-account-view] .aneira-member-home .am-account-nav h1 {margin:0;font:400 clamp(24px,5vw,36px)/1.2 Georgia,serif;}
html[data-aneira-account-view] .aneira-member-home .am-account-nav a {color:inherit;font:400 18px/1.2 Georgia,serif;}
/* Show each original board at its original scale, without the adjacent lotus or other board. */
html:not([data-aneira-account-view]) .aneira-member-home .am-lower-viewport .am-lower-headings {clip-path:inset(0 54.5% 0 0);}
html[data-aneira-account-view] .aneira-member-home .am-lower-viewport {width:48.5%;}
html[data-aneira-account-view] .aneira-member-home .am-lower-viewport .am-lower-display {width:206.1855670103093%; transform:translateX(-51.5%);}
html[data-aneira-account-view] .aneira-member-home .am-lower-viewport .am-lower-headings {clip-path:inset(0 0 0 57%);}
html[data-aneira-account-view] .aneira-member-home .am-lower-master #am-activity,
html[data-aneira-account-view] .aneira-member-home .am-lower-master .am-bottom-grid > .am-panel:has(#am-activity) {display:none!important;}
html[data-aneira-account-view] .aneira-member-home .am-lower-master #personal-records {margin-top:12px!important;}
.aneira-member-home .am-account-status {color:#FFF0CA;padding:0 16px;font:400 16px/1.4 Georgia,serif;}
"""

ACCOUNT_JS = r"""
(function () {
  const account = new URLSearchParams(location.search).get('view') === 'account';
  if (!account) return;
  document.documentElement.setAttribute('data-aneira-account-view', '');
  document.addEventListener('DOMContentLoaded', function () {
    document.title = 'My Account | ANEIRA';
    const records = document.getElementById('personal-records');
    if (records) records.open = true;
  });
  // The existing membership card is retained. Its billing control must no longer open the trial.
  document.addEventListener('click', async function (event) {
    const control = event.target.closest('a,button');
    if (!control || !control.closest('#personal-records')) return;
    const label = (control.textContent || '').trim().replace(/\s+/g,' ').toLowerCase();
    const href = control.getAttribute('href') || '';
    if (label !== 'manage membership' && !/^\/membership\/?(?:[?#].*)?$/.test(href)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    const status = document.getElementById('am-account-status');
    if (control.dataset.portalBusy) return;
    control.dataset.portalBusy = '1';
    try {
      const response = await fetch('/api/membership/portal', {method:'POST',credentials:'same-origin',headers:{'Accept':'application/json'}});
      const result = await response.json();
      if (!response.ok || !result.url) throw new Error(result.detail || 'No billing portal is available for this membership.');
      location.assign(result.url);
    } catch (error) {
      if (status) status.textContent = error.message;
    } finally {delete control.dataset.portalBusy;}
  }, true);
})();
"""

def _relocate_account_view(html: str) -> str:
    if 'data-aneira-account-nav' in html:
        return html
    # Retain every existing live element and script, including their original IDs.
    # The two views expose different sections of that same account-specific DOM.
    html, changed = re.subn(
        r'(data-master-link="account"[^>]*\bhref=")/membership/(")',
        r'\g<1>/dashboard/?view=account\2', html, count=1)
    if changed != 1:
        raise RuntimeError("ANEIRA account: existing My Account anchor not found")
    anchor = f'<div class="am-lower-master" {MARKER}><div class="am-lower-display">'
    if html.count(anchor) != 1:
        raise RuntimeError("ANEIRA account: lower view anchor not found")
    html = html.replace(anchor, f'<div class="am-lower-master" {MARKER}>'
        '<div class="am-account-nav" data-aneira-account-nav><a href="/dashboard/">My ANEIRA</a><h1>My Account</h1></div>'
        '<div id="am-account-status" class="am-account-status" role="status" aria-live="polite"></div>'
        '<div class="am-lower-viewport"><div class="am-lower-display">', 1)
    close = '</div><details class="am-existing" id="personal-records">'
    if html.count(close) != 1:
        raise RuntimeError("ANEIRA account: existing records boundary not found")
    html = html.replace(close, '</div>' + close, 1)
    script = '<script src="/static/member-home/lower-master/account-view.js"></script>'
    if html.count('</head>') != 1:
        raise RuntimeError("ANEIRA account: document head not found")
    return html.replace('</head>', script + '</head>', 1)

def install_home_lower_master(root: Path) -> None:
    source = Path(__file__).with_name('static') / 'member-home' / 'lower-master'
    target = root / 'static' / 'member-home' / 'lower-master'
    target.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        (target / f'{name}.webp').write_bytes((source / f'{name}.webp').read_bytes())
    html_path = root / 'dashboard' / 'index.html'
    css_path = root / 'dashboard' / 'member_home.css'
    html = html_path.read_text(encoding='utf-8')
    installed = _relocate_account_view(_replace_lower(html))
    (target / 'account-view.js').write_text(ACCOUNT_JS, encoding='utf-8')
    if installed != html:
        html_path.write_text(installed, encoding='utf-8')
    css = css_path.read_text(encoding='utf-8')
    if CSS_MARKER not in css:
        css = css.rstrip() + '\n' + (source / 'approved.css').read_text(encoding='utf-8')
    if 'ANEIRA_ACCOUNT_RELOCATION_20261216' not in css:
        css = css.rstrip() + '\n' + ACCOUNT_CSS + '\n'
    if css != css_path.read_text(encoding='utf-8'):
        css_path.write_text(css, encoding='utf-8')
