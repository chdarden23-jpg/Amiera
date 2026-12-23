"""Owner-selected homepage artwork. Shared frame, data engines and other pages remain unchanged."""
from pathlib import Path
from shutil import copytree
from html import escape
import re
import hashlib
import base64
import json
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

MARKER = 'data-owner-home="20261223"'
ASSET = '/static/member-home/owner-home/'
ROOT = Path(__file__).with_name('static') / 'member-home' / 'owner-home'
MASTER_HASH = 'df9fe42f0e8eec29573d718fc0957a772050439dfe977b8074a3787add9ac6be'
SLOTS = [(60,764,192,881),(212,764,345,881),(364,764,498,881),(516,764,649,881)]
# All URLs are existing published destinations. Admin previews are not listed.
TOOLS = {
 'breathing': ('Breathing Bubble','/breathing'),
 'sleep': ('Sleep Suite / Soundscapes','/sleep-suite'),
 'affirmations': ('Intelligent Affirmations','/affirmations'),
 'sessions': ('Sessions Hub','/interactive-journaling'),
 'rumination': ('Rumination Hub','/rumination-hub'),
 'logic': ('Emotion vs. Logic','/rumination-hub/emotion-vs-logic'),
 'grief': ('Grief Hub','/grief-hub/'),
 'dv': ('Domestic Violence Hub','/dv-hub/'),
 'patterns': ('Patterns & Tracking','/dashboard/check-in-patterns'),
}
KIND = 'member_home_shortcuts'
KEY = 'slots'

def _rect(box):
    x,y,r,b = box
    return f'left:{100*x/709:.9f}%;top:{100*y/1031:.9f}%;width:{100*(r-x)/709:.9f}%;height:{100*(b-y)/1031:.9f}%'

def _link(label, href, box):
    return f'<a class="oh-hit" href="{href}" aria-label="{escape(label)}" style="{_rect(box)}"></a>'

def _patch(name,box):
    return f'<span class="oh-patch" data-patch="{name}" aria-hidden="true" style="{_rect(box)}"></span>'

def _markup(affirmation,streak):
    slots = []
    for n,box in enumerate(SLOTS,1):
        slots.append(f'<div class="oh-slot" data-slot="{n-1}" style="{_rect(box)}">'
                     f'<button type="button" class="oh-slot-main" aria-label="Choose favorite tool {n}"></button>'
                     f'<button type="button" class="oh-slot-edit" aria-label="Change favorite tool {n}" hidden>Change</button></div>')
    # The fallback directory is a dialog on this page, not another website
    # page; the owner will supply the permanent All Tools screen separately.
    return (
      '<div class="mh-owner-home" data-member-home-champagne="20261217" '+MARKER+'>'
      '<img class="oh-art" src="'+ASSET+'amethyst.png" alt="" width="709" height="1031" draggable="false">'
      + _link('My Account','/my-account',(532,28,698,91))
      + _link('Daily Check-In','/dashboard/daily-check-in',(52,255,653,366))
      + _patch('streak',(518,270,557,311))
      + f'<div class="oh-streak" style="{_rect((499,270,579,311))}">{streak}</div>'
      + _patch('affirmation',(92,443,622,485))
      + f'<div class="oh-affirmation" style="{_rect((75,433,635,498))}">{affirmation}</div>'
      + _link('Daily Check-Off','/daily-routines',(54,585,346,691))
      + _link('Achievement Center','/achievement-center',(363,585,656,691))
      + ''.join(slots)
      + ''.join(f'<span class="oh-favorite-mask" data-patch="slot-{n}" hidden style="{_rect((cx-20,792,cx+21,837))}"></span>' for n,cx in enumerate((126,279,431,583),1))
      + f'<button class="oh-hit oh-all" aria-label="All Tools" style="{_rect((153,900,556,967))}" type="button"></button>'
      + '</div>')

class ShortcutInput(BaseModel):
    slots: list[str | None] = Field(min_length=4,max_length=4)

def clean_slots(values):
    if not isinstance(values,list) or len(values)!=4:
        return [None]*4
    seen=set()
    result=[]
    for v in values:
        v=v if isinstance(v,str) and v in TOOLS and v not in seen else None
        if v: seen.add(v)
        result.append(v)
    return result

def install_owner_home(runtime, root):
    if hashlib.sha256((ROOT/'amethyst.png').read_bytes()).hexdigest()!=MASTER_HASH:
        raise RuntimeError('Selected homepage master bytes differ')
    target = Path(root)/'static'/'member-home'/'owner-home'
    copytree(ROOT,target,dirs_exist_ok=True)
    # Publish theme artwork and live-field overlays in one bulk repository tree.
    # The selected original remains a direct PNG; all derivatives restore losslessly.
    packed=json.loads(Path(__file__).with_name('aneira_owner_home_assets.json').read_text())
    for name,asset in packed.items():
        if Path(name).name!=name or not name.endswith('.png'):
            raise RuntimeError('Invalid homepage asset name')
        data=base64.b64decode(asset['base64'],validate=True)
        if hashlib.sha256(data).hexdigest()!=asset['sha256']:
            raise RuntimeError('Homepage theme asset digest mismatch')
        (target/name).write_bytes(data)
    page = Path(root)/'dashboard'/'index.html'
    html = page.read_text(encoding='utf8')
    if MARKER not in html:
        start=html.index('<div class="mh-champagne mh-exact-home"')
        end=html.index('<div class="am-lower-master"',start)
        old=html[start:end]
        aff=re.findall(r'<div id="am-affirmation"[^>]*>.*?</div>',old,re.S)
        streak=re.findall(r'<strong id="am-checkin-streak-count"[^>]*>.*?</strong>',old,re.S)
        if len(aff)!=1 or len(streak)!=1:
            raise RuntimeError('Existing live home bindings missing')
        # Keep identifiers and live-region attributes; explicitly do not
        # display the example artwork affirmation or sample streak as data.
        aff_html=re.sub(r'>.*?</div>$','>Check in to see your affirmation.</div>',aff[0],count=1,flags=re.S)
        html=html[:start]+_markup(aff_html,streak[0])+html[end:]
        html=re.sub(r'(/dashboard/member_home\.js)(?:\?[^\"<>]*)?',r'\1?v=20261223-owner-home',html,count=1)
        page.write_text(html,encoding='utf8')
        script=Path(root)/'dashboard'/'member_home.js'
        js=script.read_text(encoding='utf8').replace("closest('.mh-exact-home')","closest('.mh-owner-home')")
        script.write_text(js,encoding='utf8')

    app,storage,member=runtime.app,runtime.storage,runtime.uid
    @app.get('/api/private-dashboard/home-shortcuts')
    def get_shortcuts(request:Request):
        uid=member(request)
        saved=storage.load(uid,KIND,KEY) or {}
        return {'slots':clean_slots(saved.get('slots')),'tools':[
            {'id':k,'title':v[0],'url':v[1]} for k,v in TOOLS.items()]}
    @app.put('/api/private-dashboard/home-shortcuts')
    def put_shortcuts(payload:ShortcutInput,request:Request):
        uid=member(request)
        origin=request.headers.get('origin')
        host=request.headers.get('host')
        import os
        if not host or (origin!=f'https://{host}' and not (
            os.environ.get('ANEIRA_INSECURE_LOCAL')=='1' and
            request.url.hostname in ('testserver','localhost','127.0.0.1') and origin==f'http://{host}')):
            raise HTTPException(403,'Invalid request origin.')
        slots=clean_slots(payload.slots)
        if slots!=payload.slots:
            raise HTTPException(422,'Choose four valid, distinct tools or empty slots.')
        storage.save(uid,KIND,KEY,{'slots':slots})
        return {'slots':slots}
