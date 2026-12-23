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
MASTER_HASH = 'ce81b1457c512644b0feb9c9f6586be4bb1a565ba8e52ad10c8e89e440cebda7'
SLOTS = [(51,1096,225,1255),(248,1096,420,1255),(445,1096,617,1255),(638,1096,813,1255)]
# All URLs are existing published destinations. Admin previews are not listed.
TOOLS = {
 'breathing': ('Breathing Bubble','/breathing'),
 'sleep': ('Sleep & Soundscapes','/sleep-suite'),
 'affirmations': ('Affirmation Machine','/affirmations'),
 'sessions': ('Sessions Hub','/interactive-journaling'),
 'rumination': ('Rumination Hub','/rumination-hub'),
 'logic': ('Emotion vs. Logic','/rumination-hub/emotion-vs-logic'),
 'grief': ('Grief Hub','/grief-hub/'),
 'dv': ('Domestic Violence Hub','/dv-hub/'),
 'patterns': ('View Patterns & Tracking','/dashboard/check-in-patterns'),
 'shuffle': ('Cognitive Shuffle','/rumination-hub#cognitive-shuffle'),
 'hypnosis': ('Hypnosis Reset','/rumination-hub/acoustic/'),
 'freestyle': ('Freestyle Journal','/interactive-journaling?mode=freestyle'),
 'guided': ('Guided Journal','/interactive-journaling?mode=guided'),
 'gratitude': ('Gratitude Journal','/interactive-journaling?mode=gratitude'),
 'create-goal': ('Create Goal','/achievement-center/create-goal'),
 'build-strategy': ('Build Strategy','/achievement-center/strategy'),
 'progress': ('Progress Tracker','/achievement-center/progress'),
 'review': ('Review & Adjust','/achievement-center/reviews'),
 'routines': ('Daily Routines','/achievement-center/routines'),
 'follow-up': ('Goal Follow-Up','/achievement-center/goals?status=active&tab=follow_up'),
}
KIND = 'member_home_shortcuts'
KEY = 'slots'

def _rect(box):
    x,y,r,b = box
    return f'left:{100*x/864:.9f}%;top:{100*y/1536:.9f}%;width:{100*(r-x)/864:.9f}%;height:{100*(b-y)/1536:.9f}%'

def _link(label, href, box):
    return f'<a class="oh-hit" href="{href}" aria-label="{escape(label)}" style="{_rect(box)}">{escape(label)}</a>'

def _patch(name,box):
    return f'<span class="oh-patch" data-patch="{name}" aria-hidden="true" style="{_rect(box)}"></span>'

def _markup(affirmation,streak):
    # Native presentation only: IDs, destinations and favorite-slot handlers
    # are retained. No illustration or example streak is used as live data.
    slots = []
    for n in range(1,5):
        slots.append(
            f'<div class="oh-slot" data-slot="{n-1}" data-an-role="card">'
            f'<button type="button" class="oh-slot-main" aria-label="Choose favorite tool {n}" data-an-role="secondary"></button>'
            f'<button type="button" class="oh-slot-edit" aria-label="Change favorite tool {n}" data-an-role="secondary">Change</button></div>')
    return (
        '<div class="mh-owner-home" data-member-home-champagne="20261217" '+MARKER+'>'
        '<header class="oh-native-header" data-an-role="header">'
        '<span class="oh-wordmark">ANEIRA</span><nav aria-label="ANEIRA navigation">'
        '<a href="/dashboard/">Home</a><a href="/dashboard/all-tools">All Tools</a>'
        '<a href="/my-account">My Account</a></nav></header>'
        '<main class="oh-native-main" data-an-role="main">'
        '<h1 data-an-role="welcome">Welcome Back</h1>'
        '<p class="oh-welcome-caption">Your Daily Toolkit for Clarity, Focus &amp; Progress</p>'
        '<div data-an-role="divider" aria-hidden="true"></div>'
        '<section class="oh-checkin" data-an-role="card" aria-label="Daily Check-In">'
        '<h2 data-an-role="cartouche">Daily Check-In</h2>'
        '<a class="oh-hit" href="/dashboard/daily-check-in" data-an-role="primary">Check In Now</a>'
        f'<div class="oh-streak" aria-label="Check-In Streak">{streak}<span>Day Streak</span></div></section>'
        '<section class="oh-affirmation" data-an-role="affirmation">'
        '<h2 class="oh-affirmation-label">Your Daily Affirmation</h2>'
        f'{affirmation}</section>'
        '<h2 data-an-role="cartouche">Daily Tools</h2>'
        '<div class="oh-daily" data-an-role="grid">'
        '<a class="oh-hit" data-an-role="card" href="/daily-routines"><strong>Daily Check-Off</strong><span>Stay on track and build momentum.</span></a>'
        '<a class="oh-hit" data-an-role="card" href="/achievement-center"><strong>Achievement Center</strong><span>Set goals, take action and measure progress.</span></a></div>'
        '<h2 data-an-role="cartouche">My Tools</h2>'
        '<div class="oh-favorites" data-an-role="favorites">'+''.join(slots)+'</div>'
        '<button class="oh-hit oh-all" type="button" data-an-role="primary" aria-label="All Tools">All Tools</button>'
        '</main><footer class="oh-native-footer" data-an-role="footer" aria-label="ANEIRA"></footer></div>')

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
    target = Path(root)/'static'/'member-home'/'owner-home'
    copytree(ROOT,target,dirs_exist_ok=True)
    # Publish theme artwork and live-field overlays in one bulk repository tree.
    # The selected original JPEG and the derived live-field masks restore byte-for-byte.
    packed=json.loads(Path(__file__).with_name('aneira_owner_home_assets.json').read_text())
    expected={f'{theme}.jpg' for theme in ('amethyst','botanical','charcoal')} | {f'{theme}-{part}.png' for theme in ('amethyst','botanical','charcoal') for part in ('affirmation','streak','slot-1','slot-2','slot-3','slot-4')}
    if set(packed)!=expected:raise RuntimeError('Homepage artwork manifest incomplete')
    for name,asset in packed.items():
        if Path(name).name!=name or not name.endswith(('.png','.jpg')):
            raise RuntimeError('Invalid homepage asset name')
        data=base64.b64decode(asset['base64'],validate=True)
        if hashlib.sha256(data).hexdigest()!=asset['sha256'] or (name=='amethyst.jpg' and hashlib.sha256(data).hexdigest()!=MASTER_HASH):
            raise RuntimeError('Homepage theme asset digest mismatch')
        (target/name).write_bytes(data)
    from aneira_authorized_palette import burgundy_derivative
    for source in target.glob('amethyst*'):
        if source.suffix.lower() in ('.jpg', '.png', '.webp'):
            burgundy_derivative(source, source.with_name(source.name.replace('amethyst','burgundy',1)))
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
        # Retain original activity DOM and data handlers, but retire its
        # superseded presentation from the approved native homepage.
        html=html.replace('<div class="am-lower-master"',
                          '<div class="am-lower-master" data-an-retired="owner-native-home" hidden',1)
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
