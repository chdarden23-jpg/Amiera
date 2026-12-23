"""Exact approved Check-In and More Feelings artwork, no engine or record changes."""
from pathlib import Path
from hashlib import sha256
import base64
import json
from shutil import copy2

HERE=Path(__file__).parent
MARKER='data-owner-checkin="20261223"'
ORIGINALS={
    'amethyst-checkin.jpg':'406767bf3fde54927e3a0de9ad1261ae08912c0fa6580a4541756d1597a44977',
    'amethyst-feelings.jpg':'eb552ddcf0680adfc13bdc8b38a3dd4a89c71c92a4709ef4347fb07452e5c297',
}
def install_owner_checkin(root:Path):
    target=Path(root)/'static'/'owner-checkin'
    target.mkdir(parents=True,exist_ok=True)
    packed=json.loads((HERE/'aneira_owner_checkin_assets.json').read_text())
    expected={f'{theme}-{name}.jpg' for theme in ('amethyst','botanical','charcoal') for name in ('checkin','feelings')}
    if set(packed)!=expected:raise RuntimeError('Owner Check-In artwork manifest incomplete')
    for name,asset in packed.items():
        raw=base64.b64decode(asset['base64'],validate=True)
        digest=sha256(raw).hexdigest()
        if digest!=asset['sha256'] or (name in ORIGINALS and digest!=ORIGINALS[name]):
            raise RuntimeError('Owner Check-In artwork byte verification failed: '+name)
        (target/name).write_bytes(raw)
    copy2(HERE/'static'/'owner-checkin'/'owner.css',target/'owner.css')
    page=Path(root)/'dashboard'/'daily_checkin.html'
    html=page.read_text()
    if MARKER in html:return
    if html.count('<html lang="en"')!=1 or html.count('id="dc-locked"')!=1 or html.count('id="feelings-dialog"')!=1:
        raise RuntimeError('Canonical Check-In artwork anchors changed')
    # Same native DOM, exact IDs, dialog, submit logic and all stored records.
    html=html.replace('<html lang="en"','<html lang="en" '+MARKER,1)
    page.write_text(html)
