"""Real application browser verification using an isolated synthetic member."""
import argparse, json, os, re, sys, tempfile, threading, time
from pathlib import Path
import httpx, uvicorn
from cryptography.fernet import Fernet
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
from aneira_visual_standard import THEMES
p=argparse.ArgumentParser()
p.add_argument("--theme",choices=THEMES,required=True)
p.add_argument("--width",type=int,required=True)
p.add_argument("--out",type=Path,required=True)
args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
report=[]
SEEDS=("/dashboard/","/my-account","/dashboard/all-tools","/dashboard/daily-check-in","/dashboard/check-in-patterns","/daily-routines","/achievement-center","/achievement-center/create-goal","/achievement-center/goals","/achievement-center/strategy","/achievement-center/routines","/achievement-center/progress","/achievement-center/achievements","/achievement-center/reviews","/breathing-bubble","/sleep-suite","/affirmations","/interactive-journaling","/rumination-hub","/rumination-hub/emotion-vs-logic","/rumination-hub/acoustic/","/grief-hub/","/dv-hub/","/dv-hub/goals","/education/","/emotions/","/assessments/","/journal-studio/","/recovery-studio/triggered","/recovery-studio/affirmations/","/daily-reflections","/disengagement-chamber/","/stillness-key","/betrayal-recovery/")
PUBLIC=("/","/login","/create-account","/organizations")
UNAVAILABLE={"/daily-reflections","/disengagement-chamber/","/stillness-key","/betrayal-recovery/"}
with tempfile.TemporaryDirectory(prefix="aneira-owner-qa-") as temp:
    os.environ.update(ANEIRA_DB_BACKEND="sqlite",ANEIRA_DATABASE=str(Path(temp)/"test.sqlite3"),ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1",ANEIRA_MIGRATION_MODE="off")
    for key in ("ANEIRA_POSTGRES_DSN","DATABASE_URL","ANEIRA_DEMO_MODE","STRIPE_SECRET_KEY","STRIPE_API_KEY","GEMINI_API_KEY","TINYFISH_API_KEY"):
        os.environ.pop(key,None)
    import main as application
    mod=sys.modules["aneira_app_membership"]
    server=uvicorn.Server(uvicorn.Config(application.app,host="127.0.0.1",port=8765,log_level="warning"))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    base="http://127.0.0.1:8765"
    try:
        for _ in range(160):
            try:
                if httpx.get(base+"/health",timeout=1).status_code==200:break
            except httpx.HTTPError:pass
            if not thread.is_alive():raise RuntimeError("Application boot failed")
            time.sleep(.25)
        else:raise RuntimeError("Application not ready")
        email="owner-visual-qa@example.invalid"; password="Synthetic-only-Owner-Visual-4217"
        mod.storage.register(email,password)
        token=mod.storage.login(email,password)
        uid=int(mod.storage.identify(token))
        with mod.storage.connect() as db:
            db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
        with httpx.Client(base_url=base,cookies={"aneira_session":token},headers={"Origin":base},timeout=30) as client:
            response=client.patch("/api/member-account/preferences",json={"global_theme":args.theme})
            assert response.status_code==200,response.text
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch()
            context=browser.new_context(viewport={"width":args.width,"height":844 if args.width==390 else 1024 if args.width==768 else 900})
            context.add_cookies([{"name":"aneira_session","value":token,"url":base}])
            page=context.new_page()
            for path in (*SEEDS,*PUBLIC):
                row={"route":path}
                try:
                    response=page.goto(base+path,wait_until="domcontentloaded",timeout=30000)
                    page.evaluate("document.fonts.ready")
                    page.wait_for_timeout(250)
                    row.update(page.evaluate("""()=>{
                      const h=document.documentElement,b=document.body;
                      const c=e=>e?getComputedStyle(e):null;
                      const rect=e=>e?Object.fromEntries(['top','bottom','height','width'].map(k=>[k,e.getBoundingClientRect()[k]])):null;
                      const header=document.querySelector('[data-an-role=header]'),footer=document.querySelector('[data-an-role=footer]');
                      const aff=document.querySelector('[data-an-role=affirmation]');
                      const visible=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&c(e).visibility!=='hidden'&&c(e).display!=='none'};
                      return {scope:h.dataset.ownerFourOriginals||null,theme:h.dataset.aneiraTheme||null,edge:c(h).getPropertyValue('--an-edge').trim(),rootBackground:c(h).backgroundColor,bodyBackground:c(b).backgroundImage,fonts:{inter:[...document.fonts].some(f=>f.family.replaceAll('"','')==='Inter'&&f.status==='loaded'),playfair:[...document.fonts].some(f=>f.family.replaceAll('"','')==='Playfair Display'&&f.status==='loaded')},header:rect(header),footer:rect(footer),footerPosition:c(footer)?.position||null,viewport:innerHeight,documentHeight:Math.max(h.scrollHeight,b.scrollHeight),overflow:Math.max(h.scrollWidth,b.scrollWidth)>innerWidth+2,affirmation:aff?{background:c(aff).backgroundImage,color:c(aff).color}:null,controls:[...document.querySelectorAll('button,input,select,textarea,a[href]')].filter(visible).length,roles:[...new Set([...document.querySelectorAll('[data-an-role]')].map(e=>e.dataset.anRole))],legacy:[...document.styleSheets].map(s=>s.href||'').filter(x=>/\\/static\\/luxury\\/(plain|master|art|integration|universal|royal_luxury_finish)\\.css/.test(x))};
                    }"""))
                    if path in ("/dashboard/", "/achievement-center", "/rumination-hub", "/dashboard/check-in-patterns"):
                        row["cascade_debug"]=page.evaluate("""()=>{
                            const css=e=>{if(!e)return null;const s=getComputedStyle(e);return {tag:e.tagName,classes:e.className,inline:e.getAttribute('style'),backgroundColor:s.backgroundColor,backgroundImage:s.backgroundImage,color:s.color,font:s.fontFamily}};
                            return {html:css(document.documentElement),body:css(document.body),home:css(document.querySelector('.mh-owner-home')),main:css(document.querySelector('[data-an-role="main"]')),shell:css(document.querySelector('.am-shell')),stylesheets:[...document.styleSheets].map(sheet=>({href:sheet.href,owner:sheet.ownerNode?.tagName,preview:sheet.ownerNode?.tagName==='STYLE'?sheet.ownerNode.textContent.slice(0,160):''}))};
                        }""")
                    row["http"]=response.status if response else None
                    row["final_url"]=page.url
                    if path=="/dashboard/":
                        row["tools_change_controls"]=page.locator(".oh-slot-edit").count()
                        row["tools_change_visible"]=page.locator(".oh-slot-edit:visible").count()
                        row["streak_joined"]=page.locator(".oh-checkin #am-checkin-streak-count").count()==1
                        row["owner_header_independent"]=page.locator("#an-universal-header").count()==0
                        row["retired_recent_hidden"]=page.evaluate("""()=>{const e=document.querySelector('.am-lower-master');return !e||e.hidden||getComputedStyle(e).display==='none'}""")
                        row["home_component_debug"]=page.evaluate("""()=>{const css=s=>{const e=document.querySelector(s);if(!e)return null;const c=getComputedStyle(e);return {selector:s,display:c.display,width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height,font:c.font,background:c.backgroundImage,backgroundColor:c.backgroundColor,minHeight:c.minHeight,position:c.position,padding:c.padding,borderRadius:c.borderRadius,wordBreak:c.wordBreak,overflowWrap:c.overflowWrap}};return ['.oh-native-footer','.oh-slot-main','.oh-slot-edit','.oh-affirmation','#am-affirmation','.am-lower-master'].map(css)}""")
                    if path=="/dashboard/daily-check-in":
                        row["approved_checkin_art"]=page.evaluate("""()=>{const frame=document.querySelector('#dc-locked'),art=frame?.querySelector('.dc-master'),s=art?getComputedStyle(art):null,r=frame?.getBoundingClientRect();return {frameWidth:r?.width||0,frameHeight:r?.height||0,imageVisible:!!art&&s.display!=='none',imageBackground:s?.backgroundImage||'none',feelingsControl:!!document.querySelector('#feelings-dialog')}}""")
                    if path=="/rumination-hub":
                        row["rumination_native"]=page.evaluate("""()=>{const panel=document.querySelector("#panel-shuffle"),nav=document.querySelector(".rumination-tool-nav");if(!panel||!panel.hidden||!nav)return null;return {background:getComputedStyle(nav).backgroundImage,buttons:[...nav.querySelectorAll("a,button")].filter(e=>getComputedStyle(e).display!=="none").length,hiddenPanel:panel.hidden}}""")
                    if path=="/grief-hub/":
                        row["grief_native"]=page.evaluate("""()=>{const root=document.getElementById("gh-approved-home");if(!root||root.hidden)return null;return {hotspots:root.querySelectorAll("[data-gh-open]").length,imageVisible:(()=>{const img=root.querySelector(".gh-art img");return !!img&&getComputedStyle(img).display!=="none"})(),workspaceHidden:(()=>{const app=document.querySelector("body>#app");return !app||getComputedStyle(app).display==="none"})(),accessible:[...root.querySelectorAll("[data-gh-open]")].every(b=>!!b.getAttribute("aria-label"))}}""")
                    if path=="/interactive-journaling":
                        row["sessions_native"]=page.evaluate("""()=>{const hero=document.querySelector("body[data-sessions-master=hub] .sm-hub-hero");if(!hero)return null;const image=hero.querySelector("img");return {imageHidden:!image||getComputedStyle(image).display==="none",heading:!!hero.querySelector("h1"),cards:document.querySelectorAll("#mode-list .mode-option").length}}""")
                    if path=="/achievement-center":
                        row["achievement_native"]=page.evaluate("""()=>{const x=document.querySelector("#home.ac-v2"),plane=x?.querySelector(".ac-source-plane"),cards=[...document.querySelectorAll("#home.ac-v2 .ac-card")];return {photoVisible:(!!plane&&getComputedStyle(plane).display!=="none")||[...x.querySelectorAll(".ac-photo")].some(e=>getComputedStyle(e).display!=="none"),duplicateHidden:(()=>{const h=document.querySelector("main.achievement-shell>header.approved-art");return !h||h.hidden||getComputedStyle(h).display==="none"})(),cards:cards.length,liveLinks:cards.every(c=>!!c.getAttribute("href"))}}""")
                    if path=="/dv-hub/":
                        row["dv_links"]=page.locator("#dv-approved-mobile .dv-x-hotspot").count()
                        row["quick_exit"]=page.locator("#dv-approved-mobile .dv-x-exit").count()
                        row["dv_display"]=page.locator("#dv-approved-mobile").evaluate("(el)=>getComputedStyle(el).display")
                    if path in UNAVAILABLE and row["http"] in (403,404):
                        row["availability"]="unavailable; failed visual verification (no silent skip)"
                        row["pass"]=False
                    elif path in PUBLIC:
                        row["pass"]=not row["scope"]
                    else:
                        expected=THEMES[args.theme]["edge"].lower()
                        footer=row["footer"]
                        row["pass"]=bool(row["http"]==200 and row["scope"]=="20261223" and row["theme"]==args.theme and row["edge"].lower()==expected and row["fonts"]["inter"] and row["fonts"]["playfair"] and row["header"] and (44<=row["header"]["height"]<=112 if path=="/dashboard/" else 35.5<=row["header"]["height"]<=44.5) and footer and (row["footerPosition"]=="fixed" if path=="/dashboard/daily-check-in" else row["footerPosition"]=="static") and footer["bottom"]>=row["viewport"]-2 and not row["overflow"] and not row["legacy"] and row["controls"]>0 and (path!="/dashboard/" or (row.get("tools_change_controls")==4 and row.get("tools_change_visible")==4 and row.get("streak_joined") and row.get("owner_header_independent") and row.get("retired_recent_hidden"))) and (path!="/dv-hub/" or (row["dv_links"]==7 and row["quick_exit"]==1)) and (path!="/achievement-center" or (row["achievement_native"]["photoVisible"] and row["achievement_native"]["duplicateHidden"] and row["achievement_native"]["cards"]==6 and row["achievement_native"]["liveLinks"])) and (path!="/grief-hub/" or row["grief_native"] is None or (row["grief_native"]["hotspots"]==3 and row["grief_native"]["imageVisible"] and row["grief_native"]["workspaceHidden"] and row["grief_native"]["accessible"])) and (path!="/interactive-journaling" or row["sessions_native"] is None or (row["sessions_native"]["imageHidden"] and row["sessions_native"]["heading"] and row["sessions_native"]["cards"]>=3)) and (path!="/rumination-hub" or row["rumination_native"] is None or (row["rumination_native"]["hiddenPanel"] and row["rumination_native"]["buttons"]>0 and "linear-gradient" in row["rumination_native"]["background"])))
                    page.screenshot(path=str(args.out/(re.sub(r"[^a-zA-Z0-9]+","_",path).strip("_") or "public_home"))+".png",full_page=True,timeout=20000)
                except Exception as error:
                    row["pass"]=False
                    row["error"]=str(error)
                report.append(row)
            browser.close()
    finally:
        server.should_exit=True
        thread.join(timeout=10)
        (args.out/"report.json").write_text(json.dumps(report,indent=2))
assert report and all(r.get("pass") is True for r in report), "Actual browser verification failed, including any unavailable routes; see report.json."
