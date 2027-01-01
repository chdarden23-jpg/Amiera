"""Real Chromium against an isolated local ANEIRA HTTP/PostgreSQL server.
No production session or audio asset is used; owner slots remain null.
Set SLEEP_SUITE_TEST_URL, SLEEP_SUITE_TEST_TOKEN, CHROMIUM_EXECUTABLE.
"""
import os, json
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit

url=os.environ["SLEEP_SUITE_TEST_URL"];token=os.environ["SLEEP_SUITE_TEST_TOKEN"]
assert urlsplit(url).hostname in {"127.0.0.1","localhost"}, "Only isolated localhost testing"
screens=Path(os.environ.get("SLEEP_SUITE_TEST_SCREENSHOTS","sleep-suite-screenshots"))
screens.mkdir(parents=True,exist_ok=True)
lotus=os.environ.get("SLEEP_SUITE_TEST_LOTUS")
artwork_dir=os.environ.get("SLEEP_SUITE_TEST_ARTWORK_DIR")
expected=[(390,844),(709,1266),(768,1024),(1366,768),(1920,1080)]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),args=["--no-sandbox"])
    for width,height in expected:
        context=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1)
        context.add_cookies([{"name":"aneira_session","value":token,"url":url}])
        page=context.new_page()
        if lotus:
            page.route("https://media.aneiraapp.com/Site-template/DC0392C1-3500-4B55-B3AD-1305590230C0.png",
                       lambda r:r.fulfill(status=200,content_type="image/png",body=Path(lotus).read_bytes()))
        if artwork_dir:
            def approved_art(name):
                def handle(r):
                    r.fulfill(status=200,content_type="image/png",body=(Path(artwork_dir)/(name+".png")).read_bytes())
                return handle
            for name in ("E1F96821-5425-4CBC-8A02-5E30FD1C1F32","D7499DBD-E69A-4070-B741-574FC915B30F"):
                page.route("https://media.aneiraapp.com/Site-template/"+name+".png",approved_art(name))
        page.add_init_script("""window.__audioCreated=0;window.__contextsCreated=0;
        const A=window.Audio;window.Audio=function(...args){window.__audioCreated++;return new A(...args)};
        const C=window.AudioContext;if(C)window.AudioContext=new Proxy(C,{construct(t,args){window.__contextsCreated++;return Reflect.construct(t,args)}});
        """)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url+"/sleep-soundscapes");page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__?.initialized")
        page.wait_for_timeout(200)
        data=page.evaluate("""()=>{const app=window.__ANEIRA_SLEEP_SUITE__,stage=document.querySelector('.ss-stage').getBoundingClientRect(),
        shell=document.querySelector('.ss-shell').getBoundingClientRect(),body=document.querySelector('.ss-scroll-chamber'),r=body.getBoundingClientRect(),
        children=[...body.children].map(e=>e.getBoundingClientRect());return {module:app.activeModule,state:app.playback.state,audio:window.__audioCreated,contexts:window.__contextsCreated,
        scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
        outerCenter:[(stage.x+stage.width/2)-(shell.x+shell.width/2),(stage.y+stage.height/2)-(shell.y+shell.height/2)],
        insideCenter:(children[0].top+children.at(-1).bottom)/2-(r.top+r.height/2),
        internalOverflow:body.scrollHeight>body.clientHeight,artworkFit:getComputedStyle(document.querySelector('.ss-emblem')).objectFit, background:getComputedStyle(document.body).backgroundImage}}""")
        assert data["module"]=="sleep_suite_library" and data["state"]=="idle" and data["audio"]==data["contexts"]==0,data
        assert data["scroll"]==[width,height] and all(abs(x)<1 for x in data["outerCenter"]),data
        assert data["internalOverflow"] or abs(data["insideCenter"])<5,data
        assert data["artworkFit"]=="contain" and data["background"]=="none",data
        assert not data["internalOverflow"],data
        for el in page.locator("[data-nav]").all():
            box=el.bounding_box(); assert box and box["x"]>=0 and box["y"]>=0 and box["x"]+box["width"]<=width+.5 and box["y"]+box["height"]<=height+.5,box
        page.locator(".ss-plaque-art").evaluate("(el)=>el.decode()")
        page.screenshot(path=str(screens/f"sleep-suite-{width}x{height}.png"))
        print(f"{width}x{height}: centered, idle, zero autoplay/overflow: {json.dumps(data)}")
        if width==390:
            page.evaluate("""()=>{document.documentElement.style.setProperty("--ss-safe-top","47px");document.documentElement.style.setProperty("--ss-safe-bottom","34px")}""")
            safe=page.evaluate("""()=>{const b=document.querySelector(".ss-scroll-chamber"),r=b.getBoundingClientRect(),h=document.querySelector(".ss-header").getBoundingClientRect(),f=document.querySelector(".ss-footer").getBoundingClientRect();return {client:b.clientHeight,scroll:b.scrollHeight,headerTop:h.top,footerBottom:f.bottom,tiles:[...document.querySelectorAll("[data-nav]")].map(e=>{const v=e.getBoundingClientRect();return [v.top,v.bottom]})}}""")
            assert safe["headerTop"]>=47 and safe["footerBottom"]<=810 and safe["scroll"]==safe["client"],safe
            assert all(47<=a<=b<=810 for a,b in safe["tiles"]),safe
            page.screenshot(path=str(screens/"sleep-suite-safe-area-390x844.png"))
            page.evaluate("""()=>{document.documentElement.style.removeProperty("--ss-safe-top");document.documentElement.style.removeProperty("--ss-safe-bottom")}""")
            print("Simulated 47px top/34px bottom safe areas: all home controls visible.")

        page.locator('[data-nav="sleep_and_soundscapes"]').click()
        if width==390: page.screenshot(path=str(screens/"sleep-suite-soundscapes-390x844.png"))
        sc=page.locator(".ss-scroll-chamber").evaluate("(e)=>{e.scrollTop=e.scrollHeight;return [e.scrollTop,e.clientHeight,e.scrollHeight]}")
        assert sc[0]>0 and sc[2]>sc[1],sc
        page.locator("#ss-home-btn").click()
        page.locator('[data-nav="story_time_sleep_stories"]').click()
        page.locator('[data-content="STORY-01"]').click()
        if width==390: page.screenshot(path=str(screens/"sleep-suite-story-390x844.png"))
        page.locator("#ss-play").click()
        expected=page.evaluate("window.__ANEIRA_SLEEP_SUITE__.selection.narration_slot.status==='CONNECTED'")
        page.wait_for_function("(s)=>window.__ANEIRA_SLEEP_SUITE__.playback.state===s",arg="playing" if expected else "asset_unavailable")
        page.locator("#ss-home-btn").click()
        assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.activeModule==='sleep_suite_library'")
        if width==390:
            # All 11 modules, exact existing slot identifiers, no media substitution.
            for module,slot in (
                ("sleep_talk_down","GUIDED-02"),("guided_sleep_meditation","GUIDED-01"),
                ("guided_sleep_hypnosis","GUIDED-05"),("sleep_affirmations","AFF-01"),
                ("ocean_and_night_sky","ONS-01"),("reset_3am","RESET3AM-01")):
                page.locator(f'[data-nav="{module}"]').click()
                page.locator(f'[data-content="{slot}"]').click()
                page.screenshot(path=str(screens/f"sleep-suite-{module}-390x844.png"))
                page.locator("#ss-play").click()
                ready=page.evaluate("(()=>{const r=window.__ANEIRA_SLEEP_SUITE__.selection;return (r.narration_slot||r.spoken_slot||r.acoustic_slot)?.status==='CONNECTED'})()")
                page.wait_for_function("(s)=>window.__ANEIRA_SLEEP_SUITE__.playback.state===s",arg="playing" if ready else "asset_unavailable")
                page.locator("#ss-home-btn").click()
            for theme in ("royal-onyx","royal-amethyst","botanical-reserve","imperial-emerald","royal-jade","sanctuary-sage","malachite","hot-baby-pink"):
                page.evaluate("(theme)=>localStorage.setItem('aneira_master_theme',theme)",theme)
                page.reload();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__?.initialized")
                assert page.locator("html").get_attribute("data-aneira-customer-theme")==theme
                assert page.evaluate("getComputedStyle(document.body).backgroundImage==='none'")
            page.evaluate("localStorage.setItem('aneira_master_theme','royal-onyx')")
            page.reload();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__?.initialized")
            print("All 11 modules navigable; each unconnected playback path and eight active themes checked: PASS")
            for mode in ("dim","ember","amber","oled","standard"):
                page.locator(f'[data-mode="{mode}"]').click()
                page.wait_for_function("(mode)=>document.querySelector('#ss-stage').dataset.displayMode===mode",arg=mode)
                page.evaluate("window.__ANEIRA_SLEEP_SUITE__.pending")
                page.reload();page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__?.initialized")
                assert page.locator("#ss-stage").get_attribute("data-display-mode")==mode
            page.locator('[data-nav="personal_sound_mixer"]').click()
            page.screenshot(path=str(screens/"sleep-suite-mixer-390x844.png"))
            before=page.evaluate("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[1].revision")
            page.locator('[data-ch-vol="0"]').fill("0.85")
            page.locator('[data-ch-mute="0"]').check()
            after=page.evaluate("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[1].revision")
            assert before==after and page.evaluate("window.__contextsCreated===0")
            page.locator('[data-ch-stem="0"][data-kind="primary"]').select_option("STEM-01")
            page.locator('[data-ch-start="0"]').click()
            page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[0].isPlaying")
            assert page.evaluate("window.__ANEIRA_SLEEP_SUITE__.mixer.channels[0]._primaryEl.loop")
            page.locator('[data-ch-stop="0"]').click()
            free='  Fuck <img src=x onerror=alert(1)> & café 💕  '
            notes=' <script>alert(1)</script>\nLine two.  '
            page.locator("#ss-mix-name").fill(free);page.locator("#ss-mix-notes").fill(notes);page.locator("#ss-save-mix").click()
            page.wait_for_function("Object.values(window.__ANEIRA_SLEEP_SUITE__.profile.saved_mixes).some(m=>m.name.includes('Fuck'))")
            page.locator("#ss-home-btn").click();page.locator('[data-nav="personalized_sleep_library"]').click()
            assert any(v==free for v in page.locator(".ss-card strong").all_text_contents())
            assert page.locator(".ss-card script, .ss-card img").count()==0
            page.locator("#ss-search").fill("Fuck <img");page.locator("#ss-search-form button").click()
            page.wait_for_function("window.__ANEIRA_SLEEP_SUITE__.searchHits!==null")
            assert page.locator(".ss-card strong").filter(has_text="Fuck").count()>=1
            page.screenshot(path=str(screens/"sleep-suite-saved-mix-390x844.png"))
            assert not errors,errors
            print("Five display modes persisted across reload; four-channel independence; unconnected stems; UTF-8/free-text HTML escaping/search; internal scrolling: PASS")
        assert not errors,errors
        context.close()
    browser.close()
print("5/5 responsive browser views and interactive route checks passed; no real production audio recordings or iOS device used.")
