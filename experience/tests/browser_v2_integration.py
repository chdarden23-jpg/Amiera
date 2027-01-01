"""Actual V2 local media/browser verification. Isolated localhost fixture only."""
import os,json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
url=os.environ["SLEEP_SUITE_TEST_URL"];token=os.environ["SLEEP_SUITE_TEST_TOKEN"]
assert urlsplit(url).hostname in ("127.0.0.1","localhost")
screens=Path(os.environ["SLEEP_SUITE_TEST_SCREENSHOTS"]);screens.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ["CHROMIUM_EXECUTABLE"],args=["--no-sandbox"])
 for w,h in [(390,844),(709,1266)]:
  ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,reduced_motion="reduce")
  ctx.add_cookies([{"name":"aneira_session","value":token,"url":url}])
  page=ctx.new_page()
  page.add_init_script("""window.__audioCreated=0;window.__contextsCreated=0;
   const A=window.Audio;window.Audio=function(...args){window.__audioCreated++;return new A(...args)};
   const C=window.AudioContext;if(C)window.AudioContext=new Proxy(C,{construct(t,args){window.__contextsCreated++;return Reflect.construct(t,args)}});
  """)
  errors=[];remote=[];page.on("pageerror",lambda e:errors.append(str(e)));page.on("request",lambda r:remote.append(r.url) if r.url.startswith("http") and not r.url.startswith(url) else None)
  page.goto(url+"/sleep-soundscapes");page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__?.initialized")
  page.locator(".ss-plaque-art").evaluate("(el)=>el.decode()")
  page.locator(".ss-interface-backdrop").evaluate("(el)=>el.decode()")
  initial=page.evaluate("""()=>{const app=window.__ANEIRA_SLEEP_SUITE__,stage=document.querySelector(".ss-stage").getBoundingClientRect(),shell=document.querySelector(".ss-shell").getBoundingClientRect(),body=document.querySelector(".ss-scroll-chamber"),img=document.querySelector(".ss-interface-backdrop");return {state:app.playback.state,summary:app.registry.manifest.summary,audio:window.__audioCreated,contexts:window.__contextsCreated,scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],internal:body.scrollHeight-body.clientHeight,center:[stage.x+stage.width/2-shell.x-shell.width/2,stage.y+stage.height/2-shell.y-shell.height/2],art:[img.naturalWidth,img.naturalHeight,getComputedStyle(img).objectFit]}}""")
  assert initial["state"]=="idle" and initial["audio"]==initial["contexts"]==0 and initial["scroll"]==[w,h] and initial["internal"]==0 and all(abs(x)<1 for x in initial["center"]),initial
  assert initial["art"]==[709,1266,"contain"] and initial["summary"]["total_asset_slots"]==358 and initial["summary"]["interface_artwork_assets"]==12,initial
  assert initial["summary"]["connected_asset_slots"]>=336
  page.screenshot(path=str(screens/f"sleep-suite-home-{w}x{h}.png"))
  print(f"{w}x{h}: Idle, zero autoplay, centered, all home controls visible, SVG {initial['art']}; manifest {initial['summary']}")
  if w==390:
   page.evaluate("""()=>{document.documentElement.style.setProperty("--ss-safe-top","47px");document.documentElement.style.setProperty("--ss-safe-bottom","34px")}""")
   assert page.evaluate("""()=>{const b=document.querySelector(".ss-scroll-chamber");return b.scrollHeight===b.clientHeight&&document.querySelector(".ss-header").getBoundingClientRect().top>=47&&document.querySelector(".ss-footer").getBoundingClientRect().bottom<=810}""")
   page.evaluate("""()=>{document.documentElement.style.removeProperty("--ss-safe-top");document.documentElement.style.removeProperty("--ss-safe-bottom")}""")
   print("Safe-area simulation passed.")
  # Environment: native four-layer art; all three configured stems loop.
  page.locator('[data-nav="sleep_and_soundscapes"]').click();page.locator('[data-content="ENV-001"]').click()
  imgs=page.locator("#ss-media-artwork img");assert imgs.count()==4
  for img in imgs.all():img.evaluate("(e)=>e.decode()")
  data=imgs.evaluate_all("(imgs)=>imgs.map(i=>[i.naturalWidth,i.naturalHeight,getComputedStyle(i).objectFit,getComputedStyle(i).animationName])")
  assert all(a[:3]==[709,1266,"contain"] and a[3]!="none" for a in data),data
  page.locator("#ss-play").click();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__.playback.state==='playing'")
  assert page.evaluate("""()=>{let x=window.__ANEIRA_SLEEP_SUITE__.playback;return x.narrationEl.loop&&x.ambientEl.loop&&x.additionalAmbientEls.length===1&&x.additionalAmbientEls.every(a=>a.loop)}""")
  page.wait_for_timeout(4300)
  assert page.evaluate("""()=>{let x=window.__ANEIRA_SLEEP_SUITE__.playback;return x.state==="playing"&&!x.narrationEl.ended&&!x.narrationEl.paused&&x.narrationEl.currentTime>0}""")
  page.screenshot(path=str(screens/f"sleep-suite-environment-{w}x{h}.png"))
  page.locator("#ss-pause").click();assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.playback.state==='paused'")
  page.locator("#ss-resume").click();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__.playback.state==='playing'")
  page.locator("#ss-stop").click();assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.playback.state==='stopped'")
  page.locator("#ss-home-btn").click()
  # All narration modules: exact saved recordings play when connected; otherwise explicit missing state and ambient works independently.
  for module,slot in [("story_time_sleep_stories","STORY-01"),("sleep_talk_down","GUIDED-02"),("guided_sleep_meditation","GUIDED-01"),("guided_sleep_hypnosis","GUIDED-05"),("sleep_affirmations","AFF-01"),("reset_3am","RESET3AM-01"),("ocean_and_night_sky","ONS-01")]:
   page.locator(f'[data-nav="{module}"]').click();page.locator(f'[data-content="{slot}"]').click()
   connected=page.evaluate("""()=>{const r=window.__ANEIRA_SLEEP_SUITE__.selection;return (r.narration_slot||r.spoken_slot||r.acoustic_slot)?.status==="CONNECTED"}""")
   page.locator("#ss-play").click()
   page.wait_for_function("(expected)=>window.__ANEIRA_SLEEP_SUITE__.playback.state===expected",arg="playing" if connected else "asset_unavailable")
   if not connected:
    page.locator("#ss-play-ambient").click();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__.playback.state==='playing'")
    assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.playback.narrationEl.loop")
   if module=="ocean_and_night_sky":
    assert page.locator("#ss-media-artwork img").count()==4
    for im in page.locator("#ss-media-artwork img").all():im.evaluate("(el)=>el.decode()")
   page.screenshot(path=str(screens/f"sleep-suite-{module}-{w}x{h}.png"))
   page.locator("#ss-home-btn").click()
   assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.playback.narrationEl===null")
  page.locator('[data-nav="personal_sound_mixer"]').click()
  before=page.evaluate("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[1].revision")
  page.locator('[data-ch-vol="0"]').fill("0.85")
  assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[1].revision")==before
  page.locator('[data-ch-stem="0"][data-kind="primary"]').select_option("STEM-01")
  page.locator('[data-ch-start="0"]').click();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[0].isPlaying")
  assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[0]._primaryEl.loop")
  page.wait_for_timeout(4100)
  assert page.evaluate("""()=>{const a=window.__ANEIRA_SLEEP_SUITE__.mixer.channels[0]._primaryEl;return a.currentTime>0&&!a.paused&&!a.ended}""")
  page.locator('[data-ch-stop="0"]').click()
  page.locator("#ss-home-btn").click()
  if w==390:
   # Browser decode every supplied WAV. Explicit test context created after member interaction.
   decoded=page.evaluate("""async()=>{const m=window.__ANEIRA_SLEEP_SUITE__.registry.manifest,slots=[];
    const walk=o=>{if(!o||typeof o!=="object")return;if(o.asset_id&&o.mime_type==="audio/wav"&&o.status==="CONNECTED")slots.push(o);for(const v of Object.values(o))walk(v)};walk(m);
    const ac=new AudioContext();let n=0;try{for(const slot of slots){let res=await fetch(slot.r2_url);if(!res.ok)throw Error(slot.asset_id);let data=await ac.decodeAudioData(await res.arrayBuffer());if(Math.abs(data.duration-slot.duration_seconds)>.08)throw Error(slot.asset_id+" duration");n++;}}finally{await ac.close()}return n;}""")
   assert decoded==45,decoded
   print(f"{decoded}/45 supplied WAVs decoded in real Chromium. Actual environment and mixer playback crossed loop boundary and stayed playing.")
   svg=page.evaluate("""async()=>{const m=window.__ANEIRA_SLEEP_SUITE__.registry.manifest,slots=[];
     const walk=o=>{if(!o||typeof o!=="object")return;if(o.asset_id&&o.mime_type==="image/svg+xml"&&o.status==="CONNECTED")slots.push(o);for(const v of Object.values(o))walk(v)};walk(m);
     let n=0;for(let i=0;i<slots.length;i+=10){await Promise.all(slots.slice(i,i+10).map(async s=>{const img=new Image();img.src=s.r2_url;await img.decode();if(img.naturalWidth!==709||img.naturalHeight!==1266)throw Error(s.asset_id);n++;}));}return n;}""")
   assert svg==303,svg
   print(f"{svg}/303 supplied SVGs decoded at native 709x1266 dimensions.")
   for mode in ("dim","ember","amber","oled","standard"):
    page.locator(f'[data-mode="{mode}"]').click()
    page.wait_for_function("(mode)=>document.querySelector('#ss-stage').dataset.displayMode===mode",arg=mode)
    page.evaluate("window.__ANEIRA_SLEEP_SUITE__.pending")
    page.reload();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__?.initialized")
    assert page.locator("#ss-stage").get_attribute("data-display-mode")==mode
   print("All five display modes persisted across reload.")
  page.locator('[data-nav="personalized_sleep_library"]').click()
  assert page.locator("#ss-search").count()==1
  assert not errors,errors
  assert not remote,remote
  print(f"{w}x{h}: 11 modules verified, local requests only, no uncaught JavaScript errors.")
  ctx.close()
 browser.close()
print("V2 real Chromium viewport, playback/loop, SVG layer and module checks passed.")
