"""Authenticate to an isolated boot of the real app and compare mobile and desktop source pixels.
Prerequisites: app dependencies, Pillow, NumPy, Playwright with Chromium/WebKit.
Example: python tools/verify_exact_home.py --out /tmp/aneira-evidence --engine webkit
No production credentials or services are used.
"""
from argparse import ArgumentParser
from base64 import b64encode
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from pathlib import Path
import io
import json
import os
import sys
import tempfile
import threading
import time

import httpx
import numpy as np
from cryptography.fernet import Fernet
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright, expect
import uvicorn

ROOT=Path(__file__).resolve().parents[1]
ASSET=ROOT/'static/member-home/garamond-master/exact'
SOURCE=ASSET/'source-422e67a.jpg'
EXPECTED='422e67aba012e0d7191800e8747ee80e96fb2699313990e73552604376d7086c'
# Designer artwork landmark bounds observed directly on the source at 1024 × 1536.
# Rounded/soft rim edges are recorded at their visible gold perimeter; bands below
# independently determine every rendered overlay position.
LANDMARK={
 'navigation':(0,0,1024,94),'affirmation plaque':(46,92,979,338),
 'Daily Tools capsule':(329,348,696,407),'Core Tools capsule':(329,674,695,731),
 'Specialized Support capsule':(262,1142,762,1205),'streak medallion':(424,445,600,639),
 'lotus bloom':(383,1353,639,1483),'lotus footer':(0,1352,1024,1536),
}
# Regions account for text updates and glyph antialiasing, not general layout motion.
MASK=((156,198,868,326),(455,502,570,612),(49,775,502,817),(48,1027,498,1076))
BOX=(
 (375,667,1),(390,844,1),(430,932,1),(390,844,3),(1024,1536,1),(1440,900,1),
)
def compare_capture(reference, rendered, rect, dpr):
    a=np.array(Image.open(io.BytesIO(reference)).convert('RGB'))
    b=np.array(Image.open(io.BytesIO(rendered)).convert('RGB'))
    x=round(rect['x']*dpr)
    y=round(rect['y']*dpr)
    w=round(rect['width']*dpr)
    h=round(rect['height']*dpr)
    a,b=a[y:y+h,x:x+w],b[y:y+h,x:x+w]
    keep=np.ones(a.shape[:2],dtype=bool)
    f=w/1024
    for l,t,r,bt in MASK:
        keep[max(0,round(t*f)-2):round(bt*f)+2,max(0,round(l*f)-2):round(r*f)+2]=False
    delta=np.abs(a.astype(np.int16)-b.astype(np.int16))
    differences=int(np.any(delta[keep]>0,axis=1).sum())
    max_difference=int(delta[keep].max())
    # Account for a device-pixel compositing boundary in Chromium (a sparse
    # single column, observed at 375 CSS px), not actual source or layout changes.
    assert max_difference<=3 and differences<=max(1,int(keep.sum()*.0005)), (
        differences,max_difference,'static scene pixel difference')
    return {'static_pixels':int(keep.sum()),'different_static_pixels':differences,
        'max_channel_difference':max_difference,'tolerance_channel_levels':3,
        'changed_pixel_fraction_limit':.0005}

def main():
    ap=ArgumentParser()
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--engine',choices=['chromium','webkit'],default='chromium')
    ap.add_argument('--executable')
    ap.add_argument('--port',type=int,default=18640)
    ap.add_argument('--upload',type=Path,default=SOURCE)
    ap.add_argument('--serve-preview',action='store_true',help='Keep the isolated loopback server and test data active after QA.')
    args=ap.parse_args()
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    raw=args.upload.read_bytes()
    assert sha256(raw).hexdigest()==EXPECTED and raw==SOURCE.read_bytes()
    with Image.open(io.BytesIO(raw)) as image:
        assert image.size==(1024,1536) and image.format=='JPEG'
        original=image.convert('RGB')
    source_plane=np.array(original)
    derived=np.array(Image.open(ASSET/'composition.webp').convert('RGB'))
    manifest=json.loads((ASSET/'geometry.json').read_text())
    unchanged=np.ones((1536,1024),dtype=bool)
    for l,t,r,b in manifest['glyph_mask_bounds'].values():unchanged[t:b,l:r]=False
    assert np.array_equal(source_plane[unchanged],derived[unchanged])
    # Normalizes both browsers' decoded reference to the same verified source RGB
    # that the losslessly encoded application plane contains.
    normalized=io.BytesIO()
    original.save(normalized,format='PNG')
    reference_uri='data:image/png;base64,'+b64encode(normalized.getvalue()).decode()
    sys.path.insert(0,str(ROOT))
    tmp=tempfile.TemporaryDirectory(prefix='aneira-baseline-')
    os.environ.update(ANEIRA_DB_BACKEND='sqlite',ANEIRA_DATABASE=tmp.name+'/qa.sqlite',
        ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL='1')
    import main as app
    from aneira_home_champagne import CARDS,CARD_BOXES,EXACT_SLICES
    storage=sys.modules['aneira_app_membership'].storage
    today=datetime.now(timezone.utc).date()
    url=f'http://127.0.0.1:{args.port}'
    server=uvicorn.Server(uvicorn.Config(app.app,host='127.0.0.1',port=args.port,log_level='warning'))
    threading.Thread(target=server.run,daemon=True).start()
    for _ in range(150):
        try:
            if httpx.get(url+'/health',timeout=1,trust_env=False).status_code==200:break
        except httpx.HTTPError:pass
        time.sleep(.1)
    else:raise RuntimeError('Local app did not start')
    def create(tag):
        email=f'visual-baseline-{tag}@example.invalid'
        pw='isolated-preview-only-8517'
        storage.register(email,pw)
        token=storage.login(email,pw)
        uid=int(storage.identify(token))
        with storage.connect() as db:
            db.execute('INSERT INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)',(uid,time.time(),uid))
        return uid,token
    uid,token=create('active')
    _,blank_token=create('empty')
    for i in range(1,18):
        date=(today-timedelta(days=i)).isoformat()
        storage.save(uid,'dashboard_checkin',date,{'universal_version':1,'local_date':date,
            'timestamp':time.time()-86400*i,'timezone_offset':0,'feeling':'Calm',
            'affirmation':'My focus stays on the next step.'})
    def client(session=None):
        return httpx.Client(base_url=url,cookies={'aneira_session':session} if session else {},
            timeout=10,headers={'Origin':url},trust_env=False)
    with client(token) as c:
        r=c.post('/api/private-dashboard/universal-checkin',json={'feelings':['Focused'],'focus':['Work'],
            'energy':8,'stress':3,'clarity':8,'physical':8,'sleep_hours':7.5,'sleep_quality':'Good',
            'reflection':'finishing my artwork','timezone_offset':0})
        r.raise_for_status()
        result=r.json()
        expected=result['grounding_affirmation']
        saved=storage.load(uid,'dashboard_checkin',result['id'])
        assert saved['grounding_affirmation']==expected and saved['daily_mirror']==result['daily_mirror']
        assert expected!=saved['daily_mirror'] and c.get('/api/private-dashboard/state').json()['checkin_metrics']['streak']==18
        assert all(c.get(x).status_code==403 for x in ('/stillness-key','/betrayal-recovery'))
        assert 'Guided Reflection' not in c.get('/rumination-hub').text
    with client() as c:
        assert c.get('/dashboard/').status_code in (302,303,307,401)
        assert c.get('/api/private-dashboard/state').status_code in (401,403)
    if args.serve_preview:
        print('Preview server active on loopback:',url,flush=True)
        while not server.should_exit:time.sleep(1)
        return

    def metrics(page):
        return page.evaluate("""()=>{
            const gauge=document.createElement('div');gauge.style.cssText='position:absolute;visibility:hidden;height:100dvh;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)';
            document.body.append(gauge);
            const g=getComputedStyle(gauge);const dvh=parseFloat(g.height);
            const safe=[g.paddingTop,g.paddingRight,g.paddingBottom,g.paddingLeft].map(parseFloat);
            gauge.remove();
            return {innerWidth,innerHeight,dpr:devicePixelRatio,dvh,safe,zoom:visualViewport.scale,
              visualWidth:visualViewport.width,visualHeight:visualViewport.height,
              visualTop:visualViewport.offsetTop,visualLeft:visualViewport.offsetLeft};
        }""")
    targets=[]
    clicks=[]
    with sync_playwright() as p:
        engine=getattr(p,args.engine)
        options=({'executable_path':args.executable} if args.executable else {})
        browser=engine.launch(**options)
        for width,height,dpr in BOX:
            ctx=browser.new_context(viewport={'width':width,'height':height},
                is_mobile=width<500,has_touch=width<500,device_scale_factor=dpr,
                timezone_id='UTC')
            ctx.add_cookies([{'name':'aneira_session','value':token,'url':url}])
            pg=ctx.new_page()
            pg.goto(url+'/dashboard/',wait_until='networkidle')
            pg.evaluate('document.fonts.ready')
            image=pg.locator('.mh-exact-artwork')
            assert image.count()==1
            pg.evaluate("document.querySelector('.mh-exact-artwork').decode()")
            expect(pg.locator('#am-affirmation')).to_have_text(expected)
            expect(pg.locator('#am-checkin-streak-count')).to_have_text('18')
            assert pg.locator('.mh-exact-home').evaluate("(e)=>!e.innerText.includes('Daily Mirror')&&!e.innerText.includes('Grounding Affirmation')")
            expect(pg.locator('[data-home-tool]')).to_have_count(12)
            assert pg.evaluate('document.documentElement.scrollWidth===innerWidth')
            assert pg.locator('.mh-exact-spacer').count()==0
            assert pg.locator('.mh-exact-home a[href*=stillness],.mh-exact-home a[href*=betrayal]').count()==0
            adapted=not image.is_visible()
            stage=pg.locator('.mh-exact-home').bounding_box() if adapted else image.bounding_box()
            scale=stage['width']/1024
            errors=[]
            measured={}
            if adapted:
                assert pg.locator('.mh-mobile-copy:visible').count()==12
                assert pg.locator('.mh-mobile-band:visible').count()==6
                for name in EXACT_SLICES:
                    measured[name]=pg.locator('.mh-extract-'+name).bounding_box()
                assert pg.locator('.mh-mobile-band').evaluate_all("""els=>els.every(e=>{
                    const r=e.getBoundingClientRect();
                    return e.naturalWidth>0&&Math.abs(r.width*e.naturalHeight/e.naturalWidth-r.height)<1;
                })""")
                # Verify every live caption stays within its actual clickable card.
                assert pg.locator('[data-home-tool]').evaluate_all("""els=>els.every(e=>{
                    const r=e.getBoundingClientRect(), t=e.querySelector('.mh-mobile-copy');
                    const range=document.createRange();range.selectNodeContents(t);
                    return r.height>=44&&r.width>=44&&[...range.getClientRects()].every(b=>
                        b.left>=r.left-1&&b.right<=r.right+1&&b.top>=r.top-1&&b.bottom<=r.bottom+1);
                })""")
                footer=measured['lotus']
                assert abs(footer['y']+footer['height']-stage['y']-stage['height'])<2
                assert stage['height']>=metrics(pg)['visualHeight']-2
                for a,b in (('checkin','checkoff'),('achievement','reflection'),('breathing','sleep'),
                            ('affirmations','sessions'),('rumination','chamber'),('grief','dv')):
                    l=pg.locator(f'[data-home-tool={a}]').bounding_box()
                    r=pg.locator(f'[data-home-tool={b}]').bounding_box()
                    assert abs(l['y']-r['y'])<1 and l['x']+l['width']<=r['x']+1
                    assert l['width']/l['height']>1.2 and r['width']/r['height']>1.2
                errors=[0]
            else:
                assert abs(stage['height']-1536*scale)<.05
                for name,(t,b) in EXACT_SLICES.items():
                    measured[name]=r=pg.locator('.mh-extract-'+name).bounding_box()
                    errors+=[abs(r['y']-stage['y']-t*scale),abs(r['x']-stage['x']),
                             abs(r['height']-(b-t)*scale),abs(r['width']-stage['width'])]
                for name,(l,t,r,b) in CARD_BOXES.items():
                    a=pg.locator(f'[data-home-tool={name}]').bounding_box()
                    errors+=[abs(a['x']-stage['x']-l*scale),abs(a['y']-stage['y']-t*scale),
                             abs(a['width']-(r-l)*scale),abs(a['height']-(b-t)*scale)]
                assert max(errors)<.06,(max(errors),width)
            assert pg.locator('.mh-exact-value:visible').evaluate_all("""els=>els.every(e=>{
                const r=e.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(e);
                return [...range.getClientRects()].every(b=>b.left>=r.left-1&&b.right<=r.right+1&&b.top>=r.top-1&&b.bottom<=r.bottom+1)
            })""")
            data=metrics(pg)
            stem=f'{args.engine}-{width}x{height}-dpr{dpr}'
            phone=pg.screenshot(path=str(out/(stem+'-viewport.png')),animations='disabled')
            actual=pg.screenshot(path=str(out/(stem+'-full-page.png')),full_page=True,animations='disabled')
            ref=ctx.new_page()
            ref.set_content('<meta name="viewport" content="width=device-width,initial-scale=1"><style>'
                'body{margin:0;background:#f4e2d0}img{display:block;width:100%;height:auto;max-width:1024px;margin:auto}</style>'
                f'<img src="{reference_uri}" width="1024" height="1536">')
            ref.evaluate("document.images[0].decode()")
            control=ref.screenshot(path=str(out/(stem+'-source.png')),full_page=True,animations='disabled')
            stats={'status':'mobile adaptation; visual approval required'} if adapted else compare_capture(control,actual,stage,dpr)
            visible={**LANDMARK,**CARD_BOXES}
            measured_components={name:{'source_bounds':[l,t,r,b],
               'source_normalized':[l/1024,t/1536,r/1024,b/1536],
               'source_aspect':(r-l)/(b-t),
               'verified_raster_bounds_css':None if adapted else [stage['x']+l*scale,stage['y']+t*scale,
                 stage['x']+r*scale,stage['y']+b*scale]}
                 for name,(l,t,r,b) in visible.items()}
            item={'viewport':data,'scene':stage,'viewport_minus_art_css':data['visualHeight']-stage['height'],
                'max_layout_delta_css_px':None if adapted else max(errors),'static_compare':stats,'rendered_sections':measured,
                'source_and_rendered_components':measured_components}
            targets.append(item)
            print(stem,stats,'max geometry delta',None if adapted else max(errors),'height difference',item['viewport_minus_art_css'],flush=True)
            if width<500 and dpr==1:
                left=Image.open(io.BytesIO(control)).convert('RGB')
                right=Image.open(io.BytesIO(actual)).convert('RGB')
                sheet=Image.new('RGB',(left.width+right.width+12,max(left.height,right.height)+26),'#301222')
                sheet.paste(left,(0,26));sheet.paste(right,(left.width+12,26))
                draw=ImageDraw.Draw(sheet)
                draw.text((8,7),'Canonical artwork · browser rendered',fill='#fff1df')
                draw.text((left.width+20,7),'Authenticated application · same width',fill='#fff1df')
                sheet.save(out/(stem+'-side-by-side.png'))
            if width==390 and dpr==1:
                route_targets=[(f'[data-home-tool={k}]',v[0]) for k,v in CARDS.items()]+[
                    ('[data-master-link=account]','/my-account'),('[data-home-streak]','/dashboard/daily-check-in'),
                    ('.mh-extract-header a:nth-of-type(1)','/dashboard/'),('.mh-extract-header a:nth-of-type(2)','/dashboard/')]
                for sel,target in route_targets:
                    pg.goto(url+'/dashboard/',wait_until='domcontentloaded')
                    link=pg.locator('.mh-exact-home '+sel)
                    assert link.get_attribute('href')==target
                    with pg.expect_navigation(wait_until='domcontentloaded') as nav:link.click()
                    assert nav.value.status==200 and '/login' not in pg.url
                    clicks.append({'destination':target,'opened':pg.url.removeprefix(url),'response':nav.value.status})
            ctx.close()
        ctx=browser.new_context()
        ctx.add_cookies([{'name':'aneira_session','value':blank_token,'url':url}])
        pg=ctx.new_page();pg.goto(url+'/dashboard/',wait_until='networkidle')
        expect(pg.locator('#am-affirmation')).to_have_text('')
        expect(pg.locator('#am-checkin-streak-count')).to_have_text('0')
        browser.close()
    (out/(args.engine+'-verified.json')).write_text(json.dumps({
        'fingerprint':EXPECTED,'source_dimensions':[1024,1536],
        'source_margin_px':{'daily_outer':[39,38],'core_outer':[38,37],'support_outer':[38,37]},
        'source_gutters_px':{'daily_between_cards':[163,161],'core_between_columns':9,'support_between_columns':11,
          'core_vertical':[7,5],'daily_vertical':[9,10]},
        'source_inter_section_px':{'plaque_to_daily_heading':10,'daily_to_core_heading':14,
            'last_core_to_support_heading':15,'support_to_lotus':6},
        'implementation_scope':'test-only authenticated SQLite; no production data or writes',
        'gate_results':{'real_saved_checkin':True,'persisted_streak':18,'isolated_empty_member':True,
            'guest_auth_required':True,'ordinary_member_admin_tools_denied':True,'overlay_text_fits':True},
        'navigation':clicks,'targets':targets},indent=2)+'\n')
    server.should_exit=True

if __name__=='__main__':
    main()
