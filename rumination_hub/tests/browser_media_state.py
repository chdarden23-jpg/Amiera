"""Browser media-state contract only: NO audio bytes, recording substitution or real playback."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import mimetypes, os
ROOT=Path(__file__).resolve().parents[2]
BASE='http://aneira-media-contract.test'
# Instrument the media API before the production module executes. No AudioContext,
# audio generation, external requests, media decoding, or audio data are involved.
HARNESS="""window.__media=[];
window.Audio=class extends EventTarget{
 constructor(){super();this._src='';this._time=0;this.duration=NaN;this.paused=true;this.loop=false;this.loads=0;this.plays=0;this.pauses=0;window.__media.push(this)}
 set src(value){this._src=value} get src(){return this._src}
 getAttribute(name){return name==='src'?this._src:null}
 removeAttribute(name){if(name==='src')this._src=''}
 set currentTime(value){this._time=value;this.dispatchEvent(new Event('timeupdate'))} get currentTime(){return this._time}
 load(){this.loads++;this._time=0;this.duration=this._src?120:NaN;this.dispatchEvent(new Event(this._src?'loadedmetadata':'emptied'))}
 async play(){if(!this._src)throw Error('No configured source');this.plays++;this.paused=false}
 pause(){this.pauses++;this.paused=true}
};"""
# Inject slot identifiers only in the intercepted test response. They are not URLs,
# never saved in production source, never fetched, and never played as audio.
CONFIG="""\nObject.keys(audioAssets.hypnosis).forEach((name,i)=>audioAssets.hypnosis[name]='test-slot:'+i);
audioAssets.shuffleMusic='test-slot:shuffle';
const realSource=connections.hypnosisSource;
connections.hypnosisSource=async(name,args)=>{
 if(window.__delaySelection&&name==='Quiet the Overthinking'){await new Promise(resolve=>{window.__releaseSelection=resolve})}
 return realSource(name,args);
};"""
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE','/usr/bin/chromium'),args=['--no-sandbox'])
 c=b.new_context(viewport={'width':390,'height':844})
 c.add_init_script(HARNESS)
 page=c.new_page()
 def serve(route):
  path=urlparse(route.request.url).path
  f=ROOT/'rumination_hub'/path.removeprefix('/rumination-hub/')
  if not f.is_file():return route.fulfill(status=404)
  content=f.read_bytes()
  if f.name=='connections.js':content+=CONFIG.encode()
  route.fulfill(body=content,content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
 page.route(BASE+'/**',serve)
 page.goto(BASE+'/rumination-hub/hypnosis.html');page.wait_for_load_state('networkidle')
 for i in range(5):
  page.locator('#session'+str(i)).click()
  page.wait_for_function("(i)=>window.__media[0].src==='test-slot:'+i",arg=i)
  assert page.locator('#total').inner_text()=='02:00'
  page.locator('#play').click();assert page.evaluate('!window.__media[0].paused')
  page.locator('#seek').evaluate("(e)=>{e.value=42;e.dispatchEvent(new Event('input'))}")
  assert page.locator('#elapsed').inner_text()=='00:42'
  page.locator('#pause').click();assert page.evaluate('window.__media[0].paused')
  page.locator('#restart').click();assert page.evaluate('window.__media[0].currentTime')==0
  page.locator('#play').click()
  page.locator('#stop').click();assert page.evaluate('window.__media[0].paused&&window.__media[0].currentTime===0')
 # Rapid switching cancels old selection and rejects stale resolution.
 page.evaluate('window.__delaySelection=true')
 page.locator('#session0').click();page.wait_for_function('!!window.__releaseSelection')
 page.locator('#session4').click();page.wait_for_function("window.__media[0].src==='test-slot:4'")
 page.evaluate('window.__releaseSelection()');page.wait_for_timeout(100)
 assert page.evaluate("window.__media[0].src==='test-slot:4'")
 page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))")
 assert page.evaluate("window.__media[0].paused&&!window.__media[0].src")
 print('PASS test-only media state: each of five distinct slots, actual metadata-driven display contract, play/pause/seek/restart/stop, stale selection cancellation and page cleanup')
 page.clock.install()
 page.goto(BASE+'/rumination-hub/shuffle.html');page.wait_for_load_state('networkidle')
 page.wait_for_function("window.__media[0].src==='test-slot:shuffle'")
 for duration in (90,120,180):
  page.locator(f'[data-duration="{duration}"]').click()
  page.locator('#play').click();page.clock.run_for(1100)
  assert page.evaluate('!window.__media[0].paused && window.__media[0].loop')
  assert page.locator('#progress').evaluate('(e)=>e.value')>=1
  page.locator('#pause').click();progress=page.locator('#progress').evaluate('(e)=>e.value')
  assert page.evaluate('window.__media[0].paused')
  page.clock.run_for(2000);assert page.locator('#progress').evaluate('(e)=>e.value')==progress
  page.locator('#play').click();page.clock.run_for(1000);assert page.evaluate('!window.__media[0].paused')
  page.locator('#restart').click();page.clock.run_for(100);assert page.locator('#progress').evaluate('(e)=>e.value')<1
  page.clock.fast_forward(duration*1000)
  assert page.locator('#remaining').inner_text()=='00:00'
  assert page.evaluate('window.__media[0].paused&&window.__media[0].currentTime===0')
  page.locator('#play').click();page.clock.run_for(100);page.locator('#stop').click()
  assert page.locator('#progress').evaluate('(e)=>e.value')==0 and page.evaluate('window.__media[0].paused')
 page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))")
 assert page.evaluate("window.__media[0].paused&&!window.__media[0].src")
 print('PASS test-only media state: Shuffle independent slot, synchronized start/pause/resume/restart/stop, accelerated completion at 90/120/180 seconds and page cleanup')
 b.close()
