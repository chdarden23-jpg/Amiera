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
    target.mkdir(parents=True,exist_ok=True)
    from shutil import copy2
    copy2(HERE/'static'/'owner-tools'/'tools.js',target/'tools.js')
    @runtime.app.get('/dashboard/all-tools',include_in_schema=False)
    def tools_page(req:Request):
        runtime.uid(req)
        cards=[]
        for row,(y,b) in zip(TILES,ROWS):
            for key,(x,r) in zip(row,COLS):
                title,url=TOOLS[key]
                cards.append(f'<a data-tool="{key}" class="ot-hit" href="{escape(url,quote=True)}" aria-label="{escape(title)}" data-an-role="card">{escape(title)}</a>')
        return HTMLResponse('''<!doctype html><html lang="en" data-owner-tools="20261223"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>All Tools | ANEIRA</title>
<script defer src="/static/owner-tools/tools.js?v=20261223-authorized-palettes"></script></head>
<body><section id="ot-instructions" hidden aria-label="Favorite tool selection"><span id="ot-message" role="status">Choose a tool to add to My Tools.</span><button type="button" id="ot-remove" hidden>Remove</button><a href="/dashboard/">Cancel</a></section>
<main id="ot-area" data-an-role="main"><h1 data-an-role="page-title">All Tools</h1><div id="ot-stage" data-an-role="grid">'''+''.join(cards)+'''</div></main></body></html>''',headers={'Cache-Control':'no-store'})
