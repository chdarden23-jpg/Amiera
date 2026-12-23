"""Authenticated owner-approved All Tools artwork; real destinations and persistent favorites."""
from pathlib import Path
from shutil import copytree
from hashlib import sha256
from html import escape
import json,base64
from fastapi import Request
from fastapi.responses import HTMLResponse
from aneira_owner_home import TOOLS

HERE=Path(__file__).parent
TILES=(
    ('shuffle','logic','hypnosis'),
    ('freestyle','guided','gratitude'),
    ('create-goal','build-strategy','progress'),
    ('review','routines','follow-up'),
    ('breathing','sleep','affirmations'),
    ('patterns','grief','dv'),
)
ROWS=((107,322),(409,605),(688,831),(840,988),(1065,1244),(1255,1441))
COLS=((29,328),(336,630),(637,935))

def install_owner_tools(runtime,root):
    target=Path(root)/'static'/'owner-tools'
    copytree(HERE/'static'/'owner-tools',target,dirs_exist_ok=True)
    manifest=json.loads((HERE/'aneira_owner_tools_assets.json').read_text())
    if set(manifest)!={f'{theme}-all-tools.jpg' for theme in ('amethyst','botanical','charcoal')}:
        raise RuntimeError('Incomplete All Tools artwork')
    for name,asset in manifest.items():
        raw=base64.b64decode(asset['base64'],validate=True)
        if sha256(raw).hexdigest()!=asset['sha256'] or (name=='amethyst-all-tools.jpg' and asset['sha256']!='8683084da4b3be0d077965921f2a37b9e0b65b72f11d77aa3081f721c4488f5a'):
            raise RuntimeError('All Tools asset digest mismatch')
        (target/name).write_bytes(raw)
    from aneira_authorized_palette import burgundy_derivative
    for source in target.glob('amethyst-all-tools.jpg'):
        if source.suffix.lower() in ('.jpg', '.png', '.webp'):
            burgundy_derivative(source, source.with_name(source.name.replace('amethyst','burgundy',1)))
    @runtime.app.get('/dashboard/all-tools',include_in_schema=False)
    def tools_page(req:Request):
        runtime.uid(req)
        cards=[]
        for row,(y,b) in zip(TILES,ROWS):
            for key,(x,r) in zip(row,COLS):
                title,url=TOOLS[key]
                pos=f'left:{x/961*100:.8f}%;top:{y/1536*100:.8f}%;width:{(r-x)/961*100:.8f}%;height:{(b-y)/1536*100:.8f}%'
                cards.append(f'<a data-tool="{key}" class="ot-hit" href="{escape(url,quote=True)}" aria-label="{escape(title)}" style="{pos}"></a>')
        return HTMLResponse('''<!doctype html><html lang="en" data-owner-tools="20261223"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>All Tools | ANEIRA</title>
<link rel="stylesheet" href="/static/owner-tools/tools.css?v=20261223-authorized-palettes">
<script defer src="/static/owner-tools/tools.js?v=20261223-authorized-palettes"></script></head>
<body><section id="ot-instructions" hidden aria-label="Favorite tool selection"><span id="ot-message" role="status">Choose a tool to add to My Tools.</span><button type="button" id="ot-remove" hidden>Remove</button><a href="/dashboard/">Cancel</a></section>
<main id="ot-area"><div id="ot-stage"><img src="/static/owner-tools/amethyst-all-tools.jpg" alt="All Tools" width="961" height="1536">'''+''.join(cards)+'''</div></main></body></html>''',headers={'Cache-Control':'no-store'})
