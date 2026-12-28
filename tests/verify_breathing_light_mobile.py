from playwright.sync_api import sync_playwright
from pathlib import Path
import json,time,argparse
from hashlib import sha256
parser=argparse.ArgumentParser(description="Run the actual installed breathing page through a complete mobile cycle.")
parser.add_argument("runtime",type=Path,help="Runtime directory after production installers have run")
parser.add_argument("--chromium",default=None)
parser.add_argument("--output",type=Path,default=Path("breathing-mobile-evidence"))
args=parser.parse_args()
root=args.runtime.resolve()
from sys import path as module_path
module_path.insert(0,str(root))
from breathing_hub.service import BreathingService
from tempfile import TemporaryDirectory
tmp=TemporaryDirectory()
service=BreathingService(Path(tmp.name)/"fixture.sqlite",root/"static")
boot=service.bootstrap(1)
html=(root/"breathing_hub/breathing_bubble.html").read_text()
masters={"locked_golden_lotus.jpg":"78d725d71e0e17253a296e27a61ece08ff57bcad99c968f1280296444c2a3456","locked_rose_quartz_heart.jpg":"31f792119edec387b7294d42769e5d4eca35835d4ece6dd1a21952523599e7bb","locked_winged_heart.jpg":"6ad9e4753b64a4325e40414d05a83dd0dbafb8922988401fcc087cbe4de4ca2a","locked_aneira_herself.jpg":"a78285b826eb2b2fb2da816bf6ed9dca1b52a88abc4a96aaaa59a13038ccf0a4"}
for name,digest in masters.items():
 assert sha256((root/"static"/name).read_bytes()).hexdigest()==digest
ids=['purple_gold_shimmer','golden_lotus','rose_quartz_heart','winged_heart','aneira_herself']
out=args.output;out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=args.chromium,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'],headless=True)
 for visual in ids:
  page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
  errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  def fulfill(route):
   rel=route.request.url.split('aneira-test.local/',1)[1].split('?',1)[0]
   path=root/rel
   if rel==visual+'.html':
    boot['preferences']['visual_style_id']=visual
    route.fulfill(content_type='text/html',body=html.replace('<!-- BB_BOOTSTRAP -->',json.dumps(boot)))
   elif rel.startswith('api/'):route.fulfill(status=200,json={})
   elif path.is_file():route.fulfill(path=str(path))
   else:route.fulfill(status=404,body='')
  page.route('http://aneira-test.local/**',fulfill)
  page.goto('http://aneira-test.local/'+visual+'.html');page.wait_for_timeout(250)
  assert page.locator('#bbLotusStage').get_attribute('data-visual')==visual;print(visual,'start',page.locator('#bbLotusStage').get_attribute('data-visual'),errors,flush=True)
  page.locator('#bbStartSession').click(timeout=5000)
  page.wait_for_function("document.querySelector('#bbShell').dataset.bbView==='session'",timeout=7000)
  page.wait_for_function("document.querySelector('#bbPhasePill').textContent.startsWith('Inhale')",timeout=6000)
  data=[]
  for i in range(11):
   d=page.evaluate("""() => {const stage=document.querySelector('#bbLotusStage'), a=stage.querySelector('.bb-visual.is-active .bb-locked-master,.bb-visual.is-active .bb-light-sphere'), c=document.querySelector('#bbGlitterCanvas'), r=a.getBoundingClientRect(), s=stage.getBoundingClientRect(), g=c.getContext('2d'), pixels=g.getImageData(0,0,c.width,c.height).data;let mass=0,dist=0;const cx=(r.x-s.x+r.width/2)*c.width/s.width,cy=(r.y-s.y+r.height/2)*c.height/s.height;for(let y=0;y<c.height;y+=2)for(let x=0;x<c.width;x+=2){const v=pixels[(y*c.width+x)*4+3],d=Math.hypot(x-cx,y-cy);if(d>r.width*.5){mass+=v;dist+=v*d}}return {xywh:[r.x,r.y,r.width,r.height],stage:[s.x,s.y,s.width,s.height],signal:parseFloat(stage.style.getPropertyValue('--breath')),phase:document.querySelector('#bbPhasePill').textContent,mean:dist/mass,mass,affirmation:document.querySelector('#bbAffirmationLine').getBoundingClientRect().toJSON()}}""")
   data.append(d)
   if i in [0,4,9]:page.screenshot(path=str(out/f'{visual}-{i}.png'))
   if i!=10:page.wait_for_timeout(940)
  assert all(d['xywh'][0]>=d['stage'][0]-0.01 and d['xywh'][1]>=d['stage'][1]-0.01 and d['xywh'][0]+d['xywh'][2]<=d['stage'][0]+d['stage'][2]+.01 and d['xywh'][1]+d['xywh'][3]<=d['stage'][1]+d['stage'][3]+.01 for d in data)
  assert all(abs(d['affirmation']['x']+d['affirmation']['width']/2-(d['xywh'][0]+d['xywh'][2]/2))<1 and abs(d['affirmation']['y']+d['affirmation']['height']/2-(d['xywh'][1]+d['xywh'][3]/2))<1 for d in data)
  assert max(abs(data[0]['xywh'][j]-d['xywh'][j]) for d in data for j in range(4))<.01,(visual,data)
  assert max(d['signal'] for d in data)>.92 and min(d['signal'] for d in data)<.08,(visual,data)
  assert max(d['mean'] for d in data)>min(d['mean'] for d in data)+2,(visual,data)
  assert not errors,errors
  print(visual,'PASS',[(d['phase'],round(d['signal'],2),round(d['mean'],1)) for d in data],flush=True)
  (out/f'{visual}.json').write_text(json.dumps(data,indent=2))
  page.close()
 browser.close()
