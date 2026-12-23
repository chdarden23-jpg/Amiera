"""Exact approved Check-In and More Feelings artwork, no engine or record changes."""
from pathlib import Path
from hashlib import sha256
import base64
import json
from shutil import copy2

HERE=Path(__file__).parent
MARKER='data-owner-checkin="20261223"'
ORIGINALS={
    'amethyst-checkin.jpg':'d9989275723b3d7aa7ab4cf374392a169acd109cbf8d099b52af6efa0cd87b34',
    'amethyst-feelings.jpg':'9cb0728b6a94377d70c0ac2e6a1a14b5e551e355ec4d6a53ce18f5ef79fd53f7',
}
def install_owner_checkin(root:Path):
    import re
    page=Path(root)/'dashboard'/'daily_checkin.html'
    html=page.read_text()
    if 'id="dc-locked"' not in html or 'id="feelings-dialog"' not in html:
        raise RuntimeError('Canonical Check-In controls missing')
    html=re.sub(r'<link\b[^>]*(?:checkin-themes/appearance.css|mirror-complete.png)[^>]*>', '', html)
    html=re.sub(r'<script\b[^>]*checkin-themes/appearance.js[^>]*></script>', '', html)
    html=re.sub(r'<div class="(?:dc-pad-top|dc-pad-bottom|dc-master)"[^>]*></div>', '', html)
    html=re.sub(r'<div class="ack-art ack-mirror-art"[^>]*>.*?</div>', '', html, flags=re.S)
    html=re.sub(r'<span class="(?:heading-mark|app-monogram|streak-glow|patterns-bars)"[^>]*>.*?</span>', '', html)
    html=re.sub(r'<button id="dc-change"[^>]*>.*?</button>', '<a id="dc-change" href="/my-account#appearance">Change Color</a>', html)
    html=re.sub(r'<dialog id="dc-colors"[^>]*>.*?</dialog>', '', html, flags=re.S)
    html=html.replace('data-dc-appearance="rose" ', '')
    page.write_text(html)
    js=page.with_suffix('.js')
    controller=js.read_text()
    controller=re.sub(r'/\* Fit only the live text.*?\n\}\)\(\);\n','',controller,flags=re.S)
    js.write_text(controller)
    page.with_suffix('.css').write_text((HERE/'static'/'owner-checkin'/'owner.css').read_text())
