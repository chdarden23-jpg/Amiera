"""Render the installed player through an existing top-up cycle on mobile."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from copy import deepcopy
import argparse,asyncio,json,sys
from PIL import Image
from playwright.async_api import async_playwright
p=argparse.ArgumentParser();p.add_argument("runtime",type=Path);p.add_argument("--chromium");p.add_argument("--output",type=Path,default=Path("breathing-mobile-evidence"));p.add_argument("--widths",nargs="*",type=int,default=[320,390,430]);args=p.parse_args()
root=args.runtime.resolve();sys.path.insert(0,str(root))
from breathing_hub.service import BreathingService
tmp=TemporaryDirectory();service=BreathingService(Path(tmp.name)/"fixture.sqlite",root/"static");boot=service.bootstrap(1)
html=(root/"breathing_hub/breathing_bubble.html").read_text()
masters={
'golden_lotus':('ANEIRA_true_circle_breathing_bubble.png','7197330b3a758e2ac72f1f1dab57f822c131b5e673d02449f4c6b01947ae1701'),
'rose_quartz_heart':('rose-quartz-breathing-bubble.png','e8bb1605cd3c20f0dc8d9cf5a5d5732dc4ce55d7ef8790ebc7121dfc4db80092'),
'winged_heart':('winged-heart-breathing-bubble.png','c767bd743adab5e0aabcf4986d969b47fef85e8662e52f9a636fedc344d192c6'),
'aneira_herself':('ANEIRA-meditating-figure.png','b8cd4c498dd462bcebfb6510a1332d2ad1aea4d4aeb9a337780c1d7573e03907')}
for name,digest in masters.values():
 path=root/"static"/name;assert sha256(path.read_bytes()).hexdigest()==digest
 im=Image.open(path);assert im.mode=="RGBA"
 w,h=im.size;assert all(im.getpixel(x)[3]==0 for x in [(0,0),(w-1,0),(0,h-1),(w-1,h-1)])
out=args.output;out.mkdir(parents=True,exist_ok=True)
SAMPLE="""() => {const stage=document.querySelector('#bbLotusStage'),a=stage.querySelector('.bb-visual.is-active .bb-locked-master'),c=document.querySelector('#bbGlitterCanvas'),r=a.getBoundingClientRect(),s=stage.getBoundingClientRect(),g=c.getContext('2d'),d=g.getImageData(0,0,c.width,c.height).data;
const ids={golden_lotus:[.5,.5,.492],rose_quartz_heart:[.487,.481,.468],winged_heart:[.495,.494,.404],aneira_herself:[.5,.486,.49]},[fx,fy,fr]=ids[stage.dataset.visual],cx=(r.x-s.x+r.width*fx)*c.width/s.width,cy=(r.y-s.y+r.height*fy)*c.height/s.height;let maxAlpha=0,extent=0,area=0,rr=0,gg=0,bb=0,n=0;for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){const i=(y*c.width+x)*4,al=d[i+3];maxAlpha=Math.max(maxAlpha,al);if(al>10){const rad=Math.hypot(x+.5-cx,y+.5-cy);extent=Math.max(extent,rad);area++;if(rad>r.width*fr){rr+=d[i]*al;gg+=d[i+1]*al;bb+=d[i+2]*al;n+=al}}}
const scales=c.width/s.width, radius=extent/scales,phase=document.querySelector('#bbPhasePill').getBoundingClientRect(), aff=document.querySelector('#bbAffirmationLine').getBoundingClientRect();let rings=[];for(let f of [.25,.5,.75]) {const radial=(r.width*fr*scales)*(stage.dataset.visual==='golden_lotus'?.57:1)+f*(extent-r.width*fr*scales*(stage.dataset.visual==='golden_lotus'?.57:1));let count=0;for(let k=0;k<72;k++){const t=k*Math.PI*2/72,x=Math.round(cx+radial*Math.cos(t)),y=Math.round(cy+radial*Math.sin(t));if(x>=0&&x<c.width&&y>=0&&y<c.height&&d[(y*c.width+x)*4+3]>8)count++}rings.push(count)}
return {art:[r.x,r.y,r.width,r.height],stage:[s.x,s.y,s.width,s.height],signal:Number(stage.style.getPropertyValue('--breath')),phase:document.querySelector('#bbPhasePill').textContent,extent:radius,maxAlpha,area,outerRGB:n?[rr/n,gg/n,bb/n]:null,coverage:rings,clearance:s.y+cy*c.height/c.height/(c.height/s.height)-radius-phase.bottom,fit:Math.min(cx/scales,s.width-cx/scales,cy/scales,s.height-cy/scales)-r.width*fr*1.5,clip:getComputedStyle(a).clipPath,affirmation:[aff.x+aff.width/2,aff.y+aff.height/2],alphaCorners:a.complete&&a.naturalWidth>0,source:a.getAttribute('src')};}"""
async def run(browser, visual,w,h,exact=False):
 config=deepcopy(boot);config['preferences'].update(visual_style_id=visual,protocol_id='physiological_sigh',duration_seconds=60,affirmation_deck_id='motivation',phase_cues_enabled=False,ambient_volume=0)
 if exact: # test-only 3/1/6 input; production protocol is never edited.
  q=next(q for q in config['protocols'] if q['id']=='physiological_sigh');q.update(inhale=3,inhale_topup=1,exhale=6)
 page=await browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce' if exact else 'no-preference')
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 await page.add_init_script("localStorage.setItem('aneira_breathing_background_v1','night_water');localStorage.setItem('aneira_breathing_transition_cue_v1','off');")
 async def fulfill(route):
  rel=route.request.url.split('aneira-test.local/',1)[1].split('?',1)[0];path=root/rel
  if rel==visual+'.html':await route.fulfill(content_type='text/html',body=html.replace('<!-- BB_BOOTSTRAP -->',json.dumps(config)))
  elif rel.startswith('api/'):await route.fulfill(status=200,json={})
  elif path.is_file():await route.fulfill(path=str(path))
  else:await route.fulfill(status=404,body='')
 await page.route('http://aneira-test.local/**',fulfill)
 await page.goto('http://aneira-test.local/'+visual+'.html')
 await page.locator('#bbStartSession').click(timeout=8000)
 await page.wait_for_function("document.querySelector('#bbShell').dataset.bbView==='session'",timeout=8000)
 # Sample the live timing function, including the actual top-up in the phase display.
 await page.wait_for_function("document.querySelector('#bbPhasePill').textContent.startsWith('Inhale') && +document.querySelector('#bbLotusStage').style.getPropertyValue('--breath')<.18",timeout=8000)
 low=await page.evaluate(SAMPLE)
 await page.wait_for_function("document.querySelector('#bbPhasePill').textContent.startsWith('Top-Up') && +document.querySelector('#bbLotusStage').style.getPropertyValue('--breath')>.96",timeout=8000)
 peak=await page.evaluate(SAMPLE);await page.screenshot(path=str(out/f'{visual}-{w}x{h}-peak.png'))
 await page.wait_for_function("document.querySelector('#bbPhasePill').textContent.startsWith('Exhale') && +document.querySelector('#bbLotusStage').style.getPropertyValue('--breath')<.12",timeout=9000)
 end=await page.evaluate(SAMPLE);await page.screenshot(path=str(out/f'{visual}-{w}x{h}-end.png'))
 data=[low,peak,end];print(visual,w,h,[(d['phase'],round(d['signal'],3),round(d['extent'],1),round(d['clearance'],1),d['maxAlpha'],d['coverage']) for d in data],flush=True)
 (out/f'{visual}-{w}x{h}.json').write_text(json.dumps(dict(samples=data,errors=errors,fixture_3_1_6=exact),indent=2))
 assert all(d['alphaCorners'] and masters[visual][0] in d['source'] for d in data)
 assert all(max(abs(d['art'][j]-low['art'][j]) for j in range(4))<.05 for d in data)
 assert all(d['art'][0]>=d['stage'][0]-.1 and d['art'][1]>=d['stage'][1]-.1 and d['art'][0]+d['art'][2]<=d['stage'][0]+d['stage'][2]+.1 and d['art'][1]+d['art'][3]<=d['stage'][1]+d['stage'][3]+.1 for d in data)
 assert peak['extent']>low['extent']+6 and peak['extent']>end['extent']+6,(visual,data)
 assert peak['clearance']>=10,(visual,peak)
 assert peak['fit']>=0,(visual,peak)
 if visual=='aneira_herself':assert peak['clip']=='circle(49% at 50% 48.6%)',peak
 assert 120<=peak['maxAlpha']<=133 and min(peak['coverage'])>=68,(visual,peak)
 assert all(abs(d['affirmation'][0]-(d['art'][0]+d['art'][2]/2))<1 and abs(d['affirmation'][1]-(d['art'][1]+d['art'][3]/2))<1 for d in data)
 r,g,b=peak['outerRGB']
 assert (visual=='winged_heart' and r-g<15 and g-b<18) or (visual=='rose_quartz_heart' and r>g>b and r-b>55) or (visual=='golden_lotus' and b>r>g) or (visual=='aneira_herself' and b>g and r>g),(visual,peak['outerRGB'])
 assert not errors,errors
 await page.close()
async def reference(b):
 # Preserve mobile coverage for the separately approved fifth visual.
 config=deepcopy(boot);config['preferences'].update(visual_style_id='purple_gold_shimmer',duration_seconds=60,phase_cues_enabled=False,ambient_volume=0)
 page=await b.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 async def fulfill(route):
  rel=route.request.url.split('aneira-test.local/',1)[1].split('?',1)[0];path=root/rel
  if rel=='reference.html':await route.fulfill(content_type='text/html',body=html.replace('<!-- BB_BOOTSTRAP -->',json.dumps(config)))
  elif rel.startswith('api/'):await route.fulfill(status=200,json={})
  elif path.is_file():await route.fulfill(path=str(path))
  else:await route.fulfill(status=404,body='')
 await page.route('http://aneira-test.local/**',fulfill)
 await page.goto('http://aneira-test.local/reference.html')
 await page.locator('#bbStartSession').click(timeout=8000)
 await page.wait_for_function("document.querySelector('#bbShell').dataset.bbView==='session'",timeout=8000)
 sample="""() => {const a=document.querySelector('#bbLotusStage .bb-visual.is-active .bb-light-sphere'),c=document.querySelector('#bbGlitterCanvas'),r=a.getBoundingClientRect(),s=c.getBoundingClientRect(),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let extent=0;for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++)if(d[(y*c.width+x)*4+3]>10)extent=Math.max(extent,Math.hypot(x-(r.x-s.x+r.width/2),y-(r.y-s.y+r.height/2)));return {rect:[r.x,r.y,r.width,r.height],extent}}"""
 await page.wait_for_function("document.querySelector('#bbPhasePill').textContent.startsWith('Inhale') && +document.querySelector('#bbLotusStage').style.getPropertyValue('--breath')<.12",timeout=8000)
 low=await page.evaluate(sample)
 await page.wait_for_function("document.querySelector('#bbPhasePill').textContent.startsWith('Inhale') && +document.querySelector('#bbLotusStage').style.getPropertyValue('--breath')>.95",timeout=8000)
 peak=await page.evaluate(sample)
 assert all(abs(x-y)<.05 for x,y in zip(low['rect'],peak['rect']))
 assert peak['extent']>low['extent']+6 and not errors,(low,peak,errors)
 print('separate Purple & Gold Shimmer reference preserved',low,peak,flush=True)
 await page.screenshot(path=str(out/'purple_gold_shimmer-reference.png'));await page.close()
async def home(b,w,h):
 config=deepcopy(boot)
 page=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 async def fulfill(route):
  rel=route.request.url.split('aneira-test.local/',1)[1].split('?',1)[0];path=root/rel
  if rel=='home.html':await route.fulfill(content_type='text/html',body=html.replace('<!-- BB_BOOTSTRAP -->',json.dumps(config)))
  elif rel.startswith('api/'):await route.fulfill(status=200,json={'preferences':config['preferences']})
  elif path.is_file():await route.fulfill(path=str(path))
  else:await route.fulfill(status=404,body='')
 await page.route('http://aneira-test.local/**',fulfill)
 await page.goto('http://aneira-test.local/home.html')
 await page.locator('.bb-master-art').first.wait_for()
 assert await page.locator('#bbSpokenBtn').is_checked()
 assert await page.locator('#bbWrittenBtn').is_checked()
 assert await page.locator('#bbSetupSound').is_checked()
 metrics=await page.evaluate("""() => {
  const art=document.querySelector('.bb-master-art'),r=art.getBoundingClientRect();
  const button=document.querySelector('#bbStartSession').getBoundingClientRect();
  return {art:[r.x,r.y,r.width,r.height],fit:getComputedStyle(art).objectFit,
   button:[button.x,button.y,button.right,button.bottom],viewport:[innerWidth,innerHeight],
   scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight]};
 }""")
 assert metrics['fit']=='contain' and abs(metrics['art'][2]/metrics['art'][3]-709/1266)<.002,metrics
 assert abs(metrics['art'][1])<1 and h-metrics['button'][3]<=h*.025,metrics
 assert metrics['button'][0]>=0 and metrics['button'][1]>=0 and metrics['button'][2]<=w and metrics['button'][3]<=h,metrics
 assert metrics['scroll'][0]<=w and metrics['scroll'][1]<=h,metrics
 await page.screenshot(path=str(out/f'home-{w}x{h}.png'))
 await page.locator('[data-drawer="words"]').click()
 await page.locator('.bb-personal-opener').click()
 await page.locator('.bb-personal-input').fill('My own affirmation')
 await page.get_by_role('button',name='Save & Use').click()
 assert await page.locator('#bbSpokenBtn').is_checked()
 assert await page.locator('#bbSpokenBtn').is_enabled()
 assert 'written only' in await page.locator('#bbUiNotice').inner_text()
 assert await page.locator('#bbUiNotice').evaluate("""el => {
  const r=el.getBoundingClientRect(), top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
  return top===el || el.contains(top);
 }""")
 await page.screenshot(path=str(out/f'home-personal-{w}x{h}.png'))
 await page.locator('#bbSpokenBtn').uncheck()
 assert not await page.locator('#bbSpokenBtn').is_checked()
 await page.locator('[data-drawer="words"]').click()
 await page.locator('#bbDrawer .bb-option-card').filter(has_text='Safety & Grounding').first.click()
 assert not await page.locator('#bbSpokenBtn').is_checked()
 assert await page.locator('#bbUiNotice').inner_text()==''
 assert not errors,errors
 print('home',w,h,metrics,flush=True)
 await page.close()
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path=args.chromium,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-timer-throttling'],headless=True)
  for w,h in [(320,568),(390,844),(430,932),(709,1266)]:
   await home(b,w,h)
  for w in args.widths:
   h={320:568,375:812,390:844,430:932}[w]
   results=await asyncio.gather(*(run(b,v,w,h,exact=(w==390)) for v in masters),return_exceptions=True)
   for v,r in zip(masters,results):
    if isinstance(r,BaseException):print('FAILED',v,w,repr(r),flush=True)
   assert not any(isinstance(r,BaseException) for r in results),results
  await reference(b)
  await b.close()
asyncio.run(main())
