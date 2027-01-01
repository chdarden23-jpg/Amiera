from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urlparse
import mimetypes, json, os
from fastapi.testclient import TestClient
from main import app
api=TestClient(app)
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(os.environ.get('RUMINATION_SCREENSHOT_DIR','/tmp/rumination-screens'));OUT.mkdir(parents=True,exist_ok=True)
BASE='http://aneira-integration.test'
PAGES={'hub':'/rumination-hub','emotion':'/rumination-hub/emotion.html','hypnosis':'/rumination-hub/hypnosis.html','shuffle':'/rumination-hub/shuffle.html'}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE','/usr/bin/chromium'),args=['--no-sandbox'])
 c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
 page=c.new_page();errs=[];posts=[];page.on('pageerror',lambda e:errs.append(str(e)))
 def serve(route):
  path=urlparse(route.request.url).path
  if path=='/api/rumination/reality-check':
   posts.append(route.request.post_data_json)
   # Actual isolated FastAPI endpoint; no member session or provider mock.
   result=api.post(path,json=route.request.post_data_json)
   assert result.status_code==401
   return route.fulfill(status=result.status_code,content_type='application/json',body=result.content)
  if path in ('/rumination-hub','/rumination-hub/','/rumination-hub/index.html'): f=ROOT/'pages/rumination-hub.html'
  elif path=='/member-home': f=ROOT/'pages/member-home.html'
  elif path.startswith('/rumination-hub/'): f=ROOT/'rumination_hub'/path.removeprefix('/rumination-hub/')
  else: f=ROOT/path.lstrip('/')
  if f.is_file():return route.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
  return route.fulfill(status=404)
 page.route(BASE+'/**',serve)
 page.route('https://**',lambda r:r.abort())
 page.goto(BASE+PAGES['hub'])
 for label,kind in [('Open Comparison','emotion'),('Open Hypnosis','hypnosis')]:
  page.get_by_role('link',name=label).click();assert urlparse(page.url).path==PAGES[kind]
  page.get_by_role('link',name='Home').click();assert urlparse(page.url).path=='/member-home';page.goto(BASE+PAGES['hub'])
 page.get_by_role('link',name='Open Comparison').click();thought='  Here is my thought.\nImportant background — exact text.  ';page.locator('#thought').fill(thought);assert page.locator('#thought').input_value()==thought
 page.locator('#submit').click();page.wait_for_function("document.querySelector('#status').textContent.includes('Sign in to continue.')");assert posts==[{'thought':thought,'history':[]}];assert not page.locator('#submit').is_disabled()
 page.goto(BASE+PAGES['hypnosis'])
 for n in range(5):
  page.locator(f'#session{n}').click();assert page.locator(f'#session{n}').get_attribute('aria-pressed')=='true'
  assert 'not configured' in page.locator('#status').inner_text()
 for id in ['play','pause','restart','stop']:page.locator('#'+id).click()
 page.get_by_role('link',name='Rumination Hub').click();assert urlparse(page.url).path=='/rumination-hub/index.html'
 page.get_by_role('link',name='Open Shuffle').click();page.wait_for_selector('#vault[open]')
 assert page.locator('#vaultText').inner_text()=='Listen to the music and focus on the screen. As each word appears, picture it in your mind.'
 page.screenshot(path=str(OUT/'shuffle-instruction-390x844.png'))
 for digit in ['3','2','1']:
  page.wait_for_function("(digit)=>document.querySelector('#vaultText').textContent===digit",arg=digit)
  page.screenshot(path=str(OUT/f'shuffle-countdown-{digit}-390x844.png'))
 page.wait_for_function("!document.querySelector('#vault').open && !!document.querySelector('#word').textContent")
 page.locator('#pause').click();v=page.locator('#remaining').inner_text();prog=page.locator('#progress').evaluate('(e)=>e.value');page.wait_for_timeout(1200);assert page.locator('#remaining').inner_text()==v and page.locator('#progress').evaluate('(e)=>e.value')==prog
 w=page.locator('#word').inner_text();page.locator('#skip').click();assert page.locator('#word').inner_text()!=w
 page.locator('#play').click();page.wait_for_timeout(1100);assert page.locator('#progress').evaluate('(e)=>e.value')>prog
 for n,target in [(90,'01:30'),(120,'02:00'),(180,'03:00')]:
  page.locator(f'[data-duration="{n}"]').click();assert page.locator('#remaining').inner_text()==target
  page.locator('#play').click();page.wait_for_timeout(100);page.locator('#restart').click();page.wait_for_timeout(100);assert page.locator('#progress').evaluate('(e)=>e.value')<1.0
  page.locator('#stop').click();assert page.locator('#remaining').inner_text()==target
 page.get_by_role('link',name='Rumination Hub').click();assert urlparse(page.url).path=='/rumination-hub/index.html'
 print('PASS browser navigation, complete uncensored input transmission, 401 error recovery, 5 hypnosis selections (OWNER SLOTS EMPTY), shuffle instruction/countdown, word, pause/skip/resume/restart/stop, all durations (MUSIC SLOT EMPTY)')
 rows=[]
 for width,height in [(390,844),(709,1266),(768,1024),(1366,768),(1920,1080)]:
  page.set_viewport_size({'width':width,'height':height})
  for name,path in PAGES.items():
   page.goto(BASE+path);page.wait_for_load_state('networkidle')
   d=page.evaluate("""()=>{let s=document.querySelector('#stage'),r=s.getBoundingClientRect(),a=document.querySelector('.art'),cs=getComputedStyle(document.body);return {x:r.x,y:r.y,w:r.width,h:r.height,natural:[a.naturalWidth,a.naturalHeight],aw:s.style.getPropertyValue('--aw'),ah:s.style.getPropertyValue('--ah'),scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],viewport:[innerWidth,innerHeight],quilt:cs.backgroundImage!=='none',controls:[...document.querySelectorAll('.placed')].map(e=>{let b=e.getBoundingClientRect();return [e.id||e.ariaLabel||e.dataset.duration,b.x,b.y,b.right,b.bottom]})}}""")
   assert d['x']>=-1 and d['y']>=-1 and d['x']+d['w']<=width+1 and d['y']+d['h']<=height+1
   assert d['scroll'][0]<=width and d['scroll'][1]<=height,(name,d['scroll'])
   assert abs(d['x']+(d['w']/2)-width/2)<1 and abs(d['y']+(d['h']/2)-height/2)<1
   assert d['quilt'] and all(x>=-1 and y>=-1 and r<=width+1 and bot<=height+1 for _,x,y,r,bot in d['controls'])
   assert list(map(int,(d['aw'],d['ah'])))==d['natural']
   if width in (390,709):assert abs(d['w']-width)<1
   assert abs(d['h']-d['w']*1266/709)<1
   if width==709:assert abs(d['h']-1266)<1
   rows.append({'page':name,'viewport':[width,height],**{k:v for k,v in d.items() if k!='controls'},'controls':len(d['controls'])})
   page.screenshot(path=str(OUT/f'{name}-{width}x{height}.png'))
 assert not errs,errs
 print('PASS 20 browser viewport checks: dimensions, centering, all hotspots in viewport, zero page scroll, CSS quilt, no uncaught JS errors')
 # actual Chromium safe-area override (mobile, top/bottom and landscape-type horizontal)
 page.set_viewport_size({'width':390,'height':844})
 cdp=c.new_cdp_session(page)
 for name,path in PAGES.items():
  page.goto(BASE+path);cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':{'top':47,'bottom':34,'left':0,'right':0}})
  page.wait_for_timeout(100);r=page.locator('#stage').bounding_box()
  assert r['y']>=47-1 and r['y']+r['height']<=844-34+1,(name,r)
  page.screenshot(path=str(OUT/f'{name}-safe-area.png'))
 cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':{'top':0,'bottom':0,'left':0,'right':0}})
 print('PASS all four simulated 47px/34px safe-area fits')
 (OUT/'browser-layout-results.json').write_text(json.dumps(rows,indent=2))
 b.close()
