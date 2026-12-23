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
    from aneira_authorized_palette import burgundy_derivative
    for source in target.glob('amethyst-*.jpg'):
        if source.suffix.lower() in ('.jpg', '.png', '.webp'):
            burgundy_derivative(source, source.with_name(source.name.replace('amethyst','burgundy',1)))
    copy2(HERE/'static'/'owner-checkin'/'owner.css',target/'owner.css')
    page=Path(root)/'dashboard'/'daily_checkin.html'
    html=page.read_text()
    if MARKER in html:return
    if html.count('<html lang="en"')!=1 or html.count('id="dc-locked"')!=1 or html.count('id="feelings-dialog"')!=1:
        raise RuntimeError('Canonical Check-In artwork anchors changed')
    # Same native DOM, exact IDs, dialog, submit logic and all stored records.
    html=html.replace('<html lang="en"','<html lang="en" '+MARKER,1)
    page.write_text(html)
