"""Real local ANEIRA browser audit. No production services or real user records.
Run once for the checkpoint and again for the isolated implementation.
The register reports unexercised parameterized routes, failed screens, and gaps;
an injected stylesheet alone is never a passing functional result.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit, quote
from cryptography.fernet import Fernet
import httpx
import uvicorn
from playwright.sync_api import sync_playwright
from visual_contract import check_visual_contract

parser=argparse.ArgumentParser()
parser.add_argument("--repo",required=True)
parser.add_argument("--out",required=True)
parser.add_argument("--candidate",action="store_true")
parser.add_argument("--priority",action="store_true")
parser.add_argument("--theme",choices=("botanical","amethyst","charcoal","burgundy"))
parser.add_argument("--viewport",type=int,choices=(320,375,390,414,768,1024,1440))
parser.add_argument("--nested",action="store_true")
parser.add_argument("--home-only",action="store_true")
parser.add_argument("--approval-only",action="store_true")
parser.add_argument("--only-path",choices=("/dashboard/daily-check-in","/rumination-hub","/achievement-center","/grief-hub","/dv-hub/"))
parser.add_argument("--engine",choices=("chromium","webkit"),default="chromium")
args=parser.parse_args()
repo=Path(args.repo).resolve()
out=Path(args.out).resolve()
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(repo))
os.chdir(repo)

SEEDS=(
"/","/login","/create-account","/register","/membership","/contact","/terms-of-service","/privacy-policy","/static/terms_of_service.html","/static/privacy_policy.html","/breathing","/journal","/rumination",
"/dashboard/","/dashboard/all-tools","/my-account","/dashboard/daily-check-in","/dashboard/check-in-patterns","/daily-routines",
"/achievement-center","/achievement-center/create-goal","/achievement-center/goals","/achievement-center/goals?status=active",
"/achievement-center/strategy","/achievement-center/routines","/achievement-center/routines/create","/achievement-center/progress",
"/achievement-center/achievements","/achievement-center/reviews","/breathing-bubble","/sleep-suite","/affirmations",
"/interactive-journaling","/interactive-journaling#history-toggle","/rumination-hub","/rumination-hub#panel-shuffle",
"/rumination-hub/emotion-vs-logic","/grief-hub","/dv-hub/","/dv-hub/goals","/education/","/emotions/","/assessments/",
"/journal-studio/","/recovery-studio/triggered","/recovery-studio/affirmations/","/daily-reflections","/dashboard/toolbox-reflections","/dashboard/toolbox-reflections.html","/disengagement-chamber/")
SIZES=((320,568),(375,667),(390,844),(414,896),(768,1024),(1024,768),(1440,900))
def excluded(path):
    p=path.rstrip("/")
    return (p.startswith(("/api/","/admin","/auth/")) or p in ("/health","/release-version") or
            bool(re.search(r"\.(?:js|css|png|webp|jpe?g|svg|mp3|wav|ogg|ttf|woff2?|pdf|zip|json|ico)$",p,re.I)) or
            any(x in p for x in ("/assets/","/static/","/fonts/")))

def discover(app):
    paths=set(SEEDS); parameters=[]; mounts=[]
    for route in app.routes:
        path=getattr(route,"path","")
        if not path:continue
        methods=getattr(route,"methods",None)
        if methods is None:
            directory=getattr(getattr(route,"app",None),"directory",None)
            if directory and not excluded(path) and path!="/static":
                mounts.append(path)
                for f in Path(directory).rglob("*.html"):
                    relative=f.relative_to(directory).as_posix()
                    paths.add(path.rstrip("/")+"/"+quote(relative,safe="/"))
            continue
        if "GET" not in methods or excluded(path):continue
        if "{" in path:
            parameters.append(path);continue
        paths.add(path)
    return sorted(paths),sorted(set(parameters)),mounts

def browser_metrics(page):
    return page.evaluate("""()=>{
      const r=document.documentElement,b=document.body;
      const visible=e=>{const z=e.getBoundingClientRect(),s=getComputedStyle(e);return z.width>0&&z.height>0&&s.visibility!=='hidden'&&s.display!=='none'};
      const off=[...document.querySelectorAll('button,input,select,textarea,a[href]')].filter(visible).map(e=>{const z=e.getBoundingClientRect();return {id:e.id||'',text:(e.textContent||e.getAttribute('aria-label')||'').trim().slice(0,70),left:Math.round(z.left),right:Math.round(z.right)}}).filter(z=>(z.left<-2||z.right>innerWidth+2)&&z.left>-9000);
      return {theme:r.dataset.aneiraTheme||null,mode:r.dataset.aneiraMode||null,master:[...document.styleSheets].some(s=>s.href?.includes('/static/luxury/master.css')),width:innerWidth,scrollWidth:Math.max(r.scrollWidth,b?.scrollWidth||0),height:innerHeight,scrollHeight:Math.max(r.scrollHeight,b?.scrollHeight||0),offscreenControls:off.slice(0,30),headings:[...document.querySelectorAll('h1,h2')].filter(visible).slice(0,5).map(e=>({text:e.textContent.trim().slice(0,70),family:getComputedStyle(e).fontFamily})),controlCount:[...document.querySelectorAll('button,input,select,textarea,a[href]')].filter(visible).length,
      singleScreenAudit:(()=>{
        const member=r.dataset.anFamily, footer=document.querySelector('#an-universal-footer'), footTop=footer?.getBoundingClientRect().top??innerHeight;
        const root=member==='checkin'?document.querySelector('#dc-locked'):member==='rumination'?document.querySelector('.rumination-tool-nav'):null;
        if(!root)return null;
        const bb=root.getBoundingClientRect(),nodes=[...root.querySelectorAll('button,input,select,textarea,a[href]')].filter(visible);
        const out=nodes.map(e=>{const z=e.getBoundingClientRect();return {id:e.id||e.dataset.feeling||e.dataset.focus||'',top:+z.top.toFixed(1),bottom:+z.bottom.toFixed(1),height:+z.height.toFixed(1)}}); 
        const clips=nodes.filter(e=>!e.matches('textarea,input[type="text"],input[type="search"],input[type="email"]')&&(e.scrollWidth>e.clientWidth+1.5||e.scrollHeight>e.clientHeight+1.5)).map(e=>({id:e.id||e.dataset.feeling||e.dataset.focus||'',scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight}));
        const collisions=[];
        for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
          const a=nodes[i].getBoundingClientRect(),b=nodes[j].getBoundingClientRect();
          const x=Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left)),y=Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
          if(x>2&&y>2&&x*y>25)collisions.push([nodes[i].id||nodes[i].dataset.feeling||nodes[i].dataset.focus||'',nodes[j].id||nodes[j].dataset.feeling||nodes[j].dataset.focus||'',+x.toFixed(1),+y.toFixed(1)]);
        }
        return {family:member,firstControlPaint:nodes[0]?getComputedStyle(nodes[0]).backgroundImage:null,workspaceTop:document.querySelector('#an-universal-header')?.getBoundingClientRect().bottom??0,workspaceBottom:footTop,rootTop:bb.top,rootBottom:bb.bottom,contentBottom:out.length?Math.max(...out.map(z=>z.bottom)):bb.bottom,offscreen:out.filter(z=>z.bottom>footTop+1||z.top<0),shortTargets:out.filter(z=>z.height<43.5),clippedControls:clips,collidingControls:collisions,controls:out};
      })(),
      accountFit:(()=>{
        const a=document.querySelector('#account.account');
        if(!a || r.dataset.anFamily!=='account')return null;
        const header=document.querySelector('#an-universal-header'),footer=document.querySelector('#an-universal-footer');
        const top=header?.getBoundingClientRect().bottom??0, bottom=footer?.getBoundingClientRect().top??innerHeight;
        const cards=[...a.querySelectorAll('.sections>details>summary')].filter(visible);
        const themeChoices=[...a.querySelectorAll('.an-banner-choice')].filter(visible);
        const controls=[...themeChoices,...cards,...a.querySelectorAll('#directory-query,#directory-form button,#sign-out')].filter(visible);
        const outside=controls.map(e=>{const z=e.getBoundingClientRect();return {text:e.textContent.trim().slice(0,70),top:z.top,bottom:z.bottom,left:z.left,right:z.right,height:z.height}}).filter(z=>z.top<top-1||z.bottom>bottom+1||z.left< -1||z.right>innerWidth+1);
        return {workspaceTop:top,workspaceBottom:bottom,bodyClientHeight:b.clientHeight,bodyScrollHeight:b.scrollHeight,themeChoices:themeChoices.length,sections:cards.length,expanded:a.querySelectorAll('.sections>details[open]').length,outside,pass:outside.length===0&&themeChoices.length===4&&cards.length>=10&&b.scrollHeight<=b.clientHeight+1};
      })(),
      bodyBackground:getComputedStyle(b).backgroundImage,fonts:{inter:document.fonts.check('16px Inter'),display:document.fonts.check('30px "Playfair Display"')}}
    }""")

def main():
    with tempfile.TemporaryDirectory(prefix="aneira-luxury-qa-") as d:
        os.environ.update(ANEIRA_DB_BACKEND="sqlite",ANEIRA_DATABASE=str(Path(d)/"synthetic.sqlite3"),
                          ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1",ANEIRA_MIGRATION_MODE="off")
        for k in ("ANEIRA_POSTGRES_DSN","DATABASE_URL","ANEIRA_DEMO_MODE","STRIPE_SECRET_KEY","STRIPE_API_KEY","GEMINI_API_KEY","TINYFISH_API_KEY"):
            os.environ.pop(k,None)
        import main as application
        mod=sys.modules["aneira_app_membership"]
        server=uvicorn.Server(uvicorn.Config(application.app,host="127.0.0.1",port=8765,log_level="warning"))
        thread=threading.Thread(target=server.run,daemon=True)
        thread.start()
        base="http://127.0.0.1:8765"
        report={"candidate":args.candidate,"routes":[],"parameters":[],"mounts":[],"checks":{},"browser":[],"nested":[],"public_anonymous":[],"private_diary":[],"limitations":["External AI, Stripe and media-device behavior are not verified by this isolated run. No production credentials are used."]}
        try:
            for _ in range(160):
                try:
                    if httpx.get(base+"/health",timeout=1).status_code==200:break
                except httpx.HTTPError:pass
                if not thread.is_alive():raise RuntimeError("Application boot failed")
                time.sleep(.25)
            else:raise RuntimeError("Application not ready")
            users=[]
            for i in range(2):
                email=f"luxury-qa-{i}@example.invalid";password="Synthetic-only-Luxury-4217"
                mod.storage.register(email,password)
                token=mod.storage.login(email,password)
                uid=int(mod.storage.identify(token))
                with mod.storage.connect() as db:
                    db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
                users.append((uid,token))
            client=httpx.Client(base_url=base,cookies={"aneira_session":users[0][1]},headers={"Origin":base},timeout=20,follow_redirects=True)
            other=httpx.Client(base_url=base,cookies={"aneira_session":users[1][1]},headers={"Origin":base},timeout=20,follow_redirects=True)
            report["checks"]["membership"]=bool(mod.membership.access(users[0][0])["active"])
            ornament=client.get("/static/luxury/satin-gilt-wave.svg")
            report["checks"]["gold_ornament_status"]=ornament.status_code
            report["checks"]["gold_ornament_present"]=ornament.status_code==200 and b"<svg" in ornament.content
            original=client.get("/api/member-account/preferences")
            report["checks"]["preferences_api"]=original.status_code
            if args.candidate:
                old=original.json()
                for theme in ("amethyst","botanical","charcoal","burgundy"):
                    saved=client.patch("/api/member-account/preferences",json={"global_theme":theme})
                    assert saved.status_code==200,saved.text
                    assert saved.json()["global_theme"]==theme
                    assert saved.json()["theme"]==old["theme"]
                    assert saved.json()["voice_enabled"]==old["voice_enabled"]
                    with httpx.Client(base_url=base,cookies={"aneira_session":users[0][1]},timeout=20) as second_device:
                        assert second_device.get("/api/member-account/preferences").json()["global_theme"]==theme
                        assert f'data-aneira-theme="{theme}"' in second_device.get("/my-account").text
                    assert other.get("/api/member-account/preferences").json()["global_theme"]=="botanical"
                    for path in ("/grief-hub","/dv-hub/"):
                        html=client.get(path)
                        assert html.status_code==200 and 'data-aneira-mode="specialized"' in html.text and f'data-aneira-theme="{theme}"' in html.text, path
                report["checks"]["theme_roundtrip_cross_device_and_member_isolation"]=True
            # Exercise actual parameterized goal destinations with synthetic
            # approved records using the existing test plan. External provider
            # remains mocked in this isolated verification only.
            fixture_paths=[]
            try:
                from unittest.mock import patch
                from datetime import date,timedelta
                sys.path.insert(0,str(repo/"tests"))
                from test_structured_planning import plan
                p=plan()
                p["target_date"]=(date.today()+timedelta(days=60)).isoformat()
                # The reusable unit-test plan links a fixture routine r1. This
                # integration account starts empty; never bypass ownership validation.
                p["existing_routine_ids"]=[]
                p["milestones"][0]["weight"]=3
                p["milestones"][0]["actions"][0]["estimated_minutes"]=30
                p["milestones"][0]["actions"][0]["variants"]=[{"title":"Review one expense","estimated_minutes":5}]
                with patch("aneira_aai.structured_drafts.gemini_provider",lambda *_:json.dumps(p)):
                    draft=client.post("/api/achievement/goals/draft",json={"goal":"Save for a car","local_date":date.today().isoformat()})
                assert draft.status_code==200,draft.text
                approval=client.post("/api/achievement/goals/draft/"+draft.json()["draft_id"]+"/approve",json={"version":1,"existing_routine_ids":[],"new_routine_indices":[]})
                assert approval.status_code==200,approval.text
                gid=approval.json()["goal_id"]
                goal=client.get("/api/achievement/goals/"+gid)
                assert goal.status_code==200,goal.text
                mid=goal.json()["milestones"][0]["id"]
                fixture_paths=["/achievement-center/goals/"+gid,"/achievement-center/goals/"+gid+"/milestones/"+mid,"/achievement-center/strategy/"+gid,"/achievement-center/progress/"+gid]
                report["checks"]["synthetic_goal_fixture"]=True
            except Exception as exc:
                report["checks"]["synthetic_goal_fixture"]={"error":str(exc)[:500]}
            paths,parameters,mounts=discover(application.app)
            paths=sorted(set(paths+fixture_paths))
            public_links=set()
            for path in ("/","/login","/contact","/create-account"):
                for link in re.findall(r'href=["\']([^"\']+)["\']',client.get(path).text,re.I):
                    target=urlsplit(link.replace("&amp;","&"))
                    if not target.scheme and not target.netloc and target.path.startswith("/") and not re.search(r"\.(css|js|png|jpg|webp|svg|mp4|woff2?)$",target.path,re.I):
                        public_links.add(target.path+("?" + target.query if target.query else ""))
            paths=sorted(set(paths)|public_links)
            if args.only_path: paths=[args.only_path]
            report["public_links"]=sorted(public_links)
            parameters=sorted(set(parameters+["/achievement-center/goals/{goal_id}","/achievement-center/goals/{goal_id}/milestones/{milestone_id}","/achievement-center/strategy/{goal_id}","/achievement-center/progress/{goal_id}"]))
            report["parameters"]=[{"route":p,"status":"synthetic destination included" if fixture_paths and p.startswith("/achievement-center/") else "fixture required; not exhaustively exercised"} for p in parameters]
            report["mounts"]=mounts
            for path in paths:
                try:
                    rsp=client.get(path)
                    html="text/html" in rsp.headers.get("content-type","")
                    row={"path":path,"status":rsp.status_code,"destination":str(rsp.url).removeprefix(base),"html":html,
                         "master":html and "/static/luxury/master.css" in rsp.text,
                         "script_hashes":[hashlib.sha256(x.encode()).hexdigest() for x in re.findall(r"<script\b[^>]*>.*?</script\s*>",rsp.text,re.I|re.S)] if html else []}
                    report["routes"].append(row)
                except Exception as e:report["routes"].append({"path":path,"error":str(e)})
            pages=[r["path"] for r in report["routes"] if r.get("html") and r.get("status")==200]
            if args.home_only:pages=[p for p in pages if p in ("/","/dashboard/","/app/")]
            if args.approval_only:pages=[p for p in pages if p in ("/","/dashboard/","/achievement-center","/dashboard/daily-check-in","/rumination-hub","/my-account")]
            if args.priority:
                wanted=("/", "/dashboard/", "/daily-routines", "/dashboard/daily-check-in", "/achievement-center", "/achievement-center/create-goal", "/achievement-center/goals?status=active", "/interactive-journaling", "/affirmations", "/sleep-suite", "/rumination-hub", "/my-account", "/grief-hub", "/dv-hub/", "/create-account", "/dashboard/toolbox-reflections", "/dashboard/toolbox-reflections.html", "/login", "/contact", "/dashboard/check-in-patterns", "/organization/index.html", "/organizations", "/organizations/admin", "/organizations/enroll", "/build-your-future/index.html", "/recovery-studio/index.html", "/rumination-hub/emotion-vs-logic", "/breathing-bubble")
                pages=[p for p in pages if p in wanted or p in fixture_paths or p in public_links]
            if args.only_path: pages=[p for p in pages if p==args.only_path]
            with sync_playwright() as p:
                browser=getattr(p,args.engine).launch(headless=True)
                try:
                    if args.candidate:
                        for name in ("Cormorant Garamond","Bodoni Moda","Playfair Display","Source Serif 4","Inter"):
                            fpage=browser.new_page(viewport={"width":1440,"height":1000})
                            fpage.goto((repo/"luxury_ui/typography.html").as_uri(),wait_until="load")
                            info=fpage.evaluate("""async name=>{const faces=await document.fonts.load('600 32px "'+name+'"');await document.fonts.ready;return {family:name,loaded:faces.some(f=>f.status==='loaded'),count:faces.length}}""",name)
                            assert info["loaded"],info
                            report["checks"]["font_"+name]=info
                            if name=="Inter":fpage.screenshot(path=str(out/"typography-actual-fonts.png"),full_page=True)
                            fpage.close()
                    themes=(args.theme,) if args.theme else (("botanical","amethyst","charcoal","burgundy") if args.candidate else ("checkpoint",))
                    for theme in themes:
                        if args.candidate:assert client.patch("/api/member-account/preferences",json={"global_theme":theme}).status_code==200
                        for w,h in SIZES:
                            if args.viewport and w!=args.viewport:continue
                            ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,has_touch=w<=1024)
                            ctx.add_cookies([{"name":"aneira_session","value":users[0][1],"url":base}])
                            ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                            page=ctx.new_page()
                            errors=[]
                            page.on("pageerror",lambda error:errors.append(str(error)[:400]))
                            for path in pages:
                                errors.clear()
                                row={"path":path,"requested_theme":theme,"viewport":[w,h]}
                                try:
                                    response=page.goto(base+path,wait_until="domcontentloaded",timeout=20000)
                                    page.wait_for_timeout(250)
                                    page.evaluate("document.fonts.ready")
                                    row["http"]=response.status if response else (200 if "#" in path else None)
                                    row.update(browser_metrics(page))
                                    if page.locator(".mh-exact-home").count() and page.locator(".mh-exact-home").is_visible():
                                        row["home_fit"]=page.evaluate("""()=>{
                                          const h=document.querySelector('.mh-exact-home'), rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,bottom:r.bottom,right:r.right}};
                                          const cards=[...h.querySelectorAll('[data-home-tool]')].map(a=>({key:a.dataset.homeTool,box:rect(a),text:rect(a.querySelector('.mh-mobile-copy')),description:a.querySelector('.mh-mobile-copy').textContent}));
                                          return {stage:rect(h),footer:rect(h.querySelector('footer')),header:rect(h.querySelector('header')),cards,bodyHeight:document.documentElement.scrollHeight,viewportHeight:innerHeight,viewportWidth:innerWidth,medal:rect(h.querySelector('[data-home-streak]'))}
                                        }""")
                                        row["home_visual_restore"]=page.evaluate("""()=>{
                                          const h=document.querySelector('.mh-exact-home'), a=h.querySelector('.mh-extract-affirmation'), s=getComputedStyle(a);
                                          const d=[...h.querySelectorAll('.mh-extract-daily [data-home-tool]')];
                                          const heads=[...h.querySelectorAll('.mh-extract-daily-heading,.mh-extract-core-heading,.mh-extract-support-heading')];
                                          return {plaque:parseFloat(s.borderTopWidth)===0 && s.boxShadow==='none' && getComputedStyle(a.querySelector('.mh-mobile-band')).visibility==='visible',canvas:getComputedStyle(h).backgroundImage,champagne:d.length===3&&d.every(e=>getComputedStyle(e,'::before').borderImageSource.includes('grief.webp')),compactHeadings:heads.length===3&&heads.every(e=>parseFloat(getComputedStyle(e).borderTopWidth)===0),themeColor:document.querySelector('meta[name="theme-color"]')?.content,viewport:document.querySelector('meta[name="viewport"]')?.content}
                                        }""")
                                        f=row["home_fit"]
                                        row["home_single_screen"]=f["bodyHeight"]<=h+1 and f["footer"]["bottom"]<=h+1 and f["header"]["y"]>=-1 and len(f["cards"])==10 and all(x["box"]["h"]>=44 and x["box"]["x"]>=-1 and x["box"]["right"]<=w+1 and x["box"]["bottom"]<=h+1 and x["text"]["bottom"]<=x["box"]["bottom"]+1 and x["text"]["y"]>=x["box"]["y"]-1 for x in f["cards"])
                                    row["errors"]=list(errors)
                                    if args.candidate:
                                        row["visual_contract"]=check_visual_contract(page, theme)
                                    row["overflow"]=row["scrollWidth"]>row["width"]+1
                                    row["pass"]=not row["overflow"] and not row["offscreenControls"] and not row["errors"] and row["http"]==200 and (not args.candidate or (row["master"] and row["theme"]==theme and (row.get("visual_contract",{}).get("status")!="checked" or row.get("visual_contract",{}).get("pass",False))))
                                    name=re.sub(r"[^a-zA-Z0-9]+","-",path).strip("-")[:80] or "landing"
                                    key=hashlib.sha256(path.encode()).hexdigest()[:7]
                                    if row.get("accountFit") and not row["accountFit"]["expanded"] and w>=375:row["pass"]=row["pass"] and row["accountFit"]["pass"]
                                    if w<=600 and "home_single_screen" in row:row["pass"]=row["pass"] and row["home_single_screen"]
                                    if w<=600 and row.get("singleScreenAudit"):
                                        audit=row["singleScreenAudit"]
                                        row["single_screen_geometry_pass"]=not audit["offscreen"] and not audit["shortTargets"] and not audit["clippedControls"] and not audit["collidingControls"] and audit["rootTop"]>=audit["workspaceTop"]-1 and audit["contentBottom"]<=audit["workspaceBottom"]+1
                                        row["pass"]=row["pass"] and row["single_screen_geometry_pass"]
                                        if audit["family"]=="rumination":
                                            row["gold_art_pass"]=manifest_or_gold=bool(report["checks"].get("gold_ornament_present")) and "satin-gilt-wave.svg" in (audit.get("firstControlPaint") or "")
                                            row["pass"]=row["pass"] and row["gold_art_pass"]
                                    page.screenshot(path=str(out/f"{theme}-{w}x{h}-{name}-{key}.png"),full_page=True,timeout=15000,animations="disabled")
                                except Exception as e:row["error"]=str(e)[:700];row["pass"]=False
                                report["browser"].append(row)
                                (out/"register.json").write_text(json.dumps(report,indent=2))
                            # Exercise actual existing UI controls rather than
                            # treating route HTML as verification of all states.
                            if args.candidate and (args.priority or args.nested):
                                actions=[
                                  ("/my-account","#personalization > summary","appearance", "#appearance"),
                                  ("/daily-routines","#ar-manage-open","routine-manager","dialog#ar-manager-dialog[open]"),
                                  ("/daily-routines","#ar-templates-open","routine-presets","dialog#ar-template-dialog[open]"),
                                  ("/daily-routines","#ar-history-details > summary","routine-history","#ar-history-details[open]"),
                                  ("/dashboard/daily-check-in","#dc-change","checkin-colors","dialog#dc-colors[open]"),
                                  ("/dashboard/daily-check-in",".feelings-open","checkin-feelings","dialog[open]"),
                                  ("/dashboard/daily-check-in",".focus-open","checkin-focus","dialog[open]"),
                                  ("/interactive-journaling","#history-toggle","journal-history","#history-panel:not([hidden])"),
                                  ("/interactive-journaling","[data-mode=freestyle]","freestyle-setup",None),
                                  ("/interactive-journaling","[data-mode=guided]","guided-setup",None),
                                  ("/interactive-journaling","[data-mode=gratitude]","gratitude-setup",None),
                                  ("/rumination-hub","role:button:Cognitive Shuffle","shuffle-briefing","dialog#briefing[open]"),
                                  ("/sleep-suite","button[data-sheet=library],button[data-sheet=scenes],button:has-text(\"66 Scenes\")","sleep-environments","#sleepSheet:not([hidden])"),
                                  ("/sleep-suite","role:button:Mixer","sleep-mixer",None),
                                  ("/sleep-suite","role:button:Timer","sleep-timer",None),
                                  ("/sleep-suite","role:button:Display","sleep-display",None),
                                  ("/grief-hub",'#gh-approved-home .gh-hotspot[data-gh-open="A"]',"grief-track-a",None),
                                  ("/grief-hub",'#gh-approved-home .gh-hotspot[data-gh-open="B"]',"grief-track-b",None),
                                  ("/grief-hub",'#gh-approved-home .gh-hotspot[data-gh-open="wave"]',"grief-wave-reset",None),
                                ]
                                for path,selector,label,expected in actions:
                                    errors.clear()
                                    row={"path":path,"state":label,"requested_theme":theme,"viewport":[w,h]}
                                    try:
                                        page.goto(base+path,wait_until="domcontentloaded",timeout=18000)
                                        page.wait_for_timeout(160)
                                        if selector.startswith("role:"):
                                            _,role,name=selector.split(":",2)
                                            locator=page.get_by_role(role,name=name,exact=True)
                                        else:locator=page.locator(selector)
                                        before=page.locator("body").inner_text(timeout=3000)
                                        before_state=page.evaluate("()=>[...document.querySelectorAll('dialog[open],details[open],[aria-expanded=true]')].map(e=>e.id||e.className).join('|')")
                                        locator.first.click(timeout=2500)
                                        page.wait_for_timeout(300)
                                        after=page.locator("body").inner_text(timeout=3000)
                                        after_state=page.evaluate("()=>[...document.querySelectorAll('dialog[open],details[open],[aria-expanded=true]')].map(e=>e.id||e.className).join('|')")
                                        row["state_changed"]=before!=after or before_state!=after_state
                                        row["expected_state_visible"]=page.locator(expected).first.is_visible() if expected else None
                                        row.update(browser_metrics(page))
                                        row["errors"]=list(errors)
                                        row["overflow"]=row["scrollWidth"]>row["width"]+1
                                        row["pass"]=not row["errors"] and not row["overflow"] and not row["offscreenControls"] and (row["expected_state_visible"] if expected else row["state_changed"])
                                        page.screenshot(path=str(out/f"{theme}-{w}x{h}-nested-{label}.png"),full_page=True,timeout=12000,animations="disabled")
                                    except Exception as exc:row["error"]=str(exc)[:500];row["pass"]=False
                                    report["nested"].append(row)
                                (out/"register.json").write_text(json.dumps(report,indent=2))
                            if args.candidate and (args.nested or args.priority):
                                if theme=="botanical":
                                    public_ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1)
                                    public_ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                                    pp=public_ctx.new_page()
                                    for path in ("/","/login","/create-account?plan=annual","/contact","/static/privacy-policy.html","/static/terms-of-service.html","/breathing","/rumination"):
                                        row={"path":path,"viewport":[w,h]}
                                        try:
                                            resp=pp.goto(base+path,wait_until="domcontentloaded",timeout=18000)
                                            pp.evaluate("document.fonts.ready")
                                            row.update(browser_metrics(pp));row["http"]=resp.status if resp else None
                                            row["pass"]=row["http"]==200 and row["scrollWidth"]<=w+1 and row["theme"] in ("botanical","protected")
                                            key=hashlib.sha256(path.encode()).hexdigest()[:7]
                                            pp.screenshot(path=str(out/f"anonymous-{w}x{h}-{key}.png"),full_page=True,timeout=12000,animations="disabled")
                                        except Exception as exc:row["error"]=str(exc)[:500];row["pass"]=False
                                        report["public_anonymous"].append(row)
                                    public_ctx.close()
                                # Second account becomes administrator only inside the temporary
                                # synthetic database, after the member-isolation assertions.
                                # Preserve existing private access guards and do not expose the
                                # private diary to a regular member.
                                try:
                                    with mod.storage.connect() as db:
                                        db.execute("UPDATE users SET role='admin' WHERE id=?",(users[1][0],))
                                    assert mod.storage.identify_profile(users[1][1])["role"]=="admin"
                                    assert other.patch("/api/member-account/preferences",json={"global_theme":theme}).status_code==200
                                    adm=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,has_touch=w<=1024)
                                    adm.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else route.abort())
                                    adm.add_cookies([{"name":"aneira_session","value":users[1][1],"url":base}])
                                    ap=adm.new_page()
                                    for state in ("cover","write","read"):
                                        row={"state":state,"requested_theme":theme,"viewport":[w,h]}
                                        try:
                                            rsp=ap.goto(base+"/daily-reflections",wait_until="domcontentloaded",timeout=18000)
                                            row["http"]=rsp.status if rsp else None
                                            ap.wait_for_timeout(350)
                                            if state!="cover":
                                                if ap.locator("#diary-name-dialog[open]").is_visible():
                                                    ap.locator("#diary-name-input").fill("QA")
                                                    ap.locator("#diary-name-form button[type=submit]").click()
                                                ap.locator("#diary-cover").click(timeout=4000)
                                                ap.locator("#diary-choose-"+state).click(timeout=7000)
                                                ap.wait_for_timeout(350)
                                            row.update(browser_metrics(ap))
                                            row["pass"]=row["http"]==200 and row["scrollWidth"]<=w+1 and row["theme"]==theme
                                            ap.screenshot(path=str(out/f"{theme}-{w}x{h}-private-diary-{state}.png"),full_page=True,timeout=12000,animations="disabled")
                                        except Exception as exc:row["error"]=str(exc)[:500];row["pass"]=False
                                        report["private_diary"].append(row)
                                    adm.close()
                                except Exception as exc:
                                    report["private_diary"].append({"viewport":[w,h],"requested_theme":theme,"error":str(exc)[:500],"pass":False})
                                (out/"register.json").write_text(json.dumps(report,indent=2))
                            ctx.close()
                finally:browser.close()
            report["checks"]["public_anonymous_cases"]=len(report["public_anonymous"])
            report["checks"]["public_anonymous_passed"]=sum(x.get("pass",False) for x in report["public_anonymous"])
            report["checks"]["private_diary_cases"]=len(report["private_diary"])
            report["checks"]["private_diary_passed"]=sum(x.get("pass",False) for x in report["private_diary"])
            report["checks"]["nested_cases"]=len(report["nested"])
            report["checks"]["nested_passed"]=sum(x.get("pass",False) for x in report["nested"])
            report["checks"]["browser_cases"]=len(report["browser"])
            report["checks"]["browser_passed"]=sum(x.get("pass",False) for x in report["browser"])
            if args.candidate:
                checked=[x for x in report["browser"] if x.get("visual_contract",{}).get("checks")]
                report["checks"]["visual_contract_cases"]=len(checked)
                report["checks"]["visual_contract_passed"]=sum(x["visual_contract"]["pass"] for x in checked)
                report["checks"]["visual_contract_failures"]=[{"path":x["path"],"viewport":x["viewport"],"theme":x["requested_theme"],"checks":[c for c in x["visual_contract"]["checks"] if not c["pass"]]} for x in checked if not x["visual_contract"]["pass"]]
                report["checks"]["visual_contract_uncovered"]=[{"path":x["path"],"theme":x["requested_theme"],"viewport":x["viewport"]} for x in report["browser"] if not x.get("visual_contract",{}).get("checks")]
        finally:
            (out/"register.json").write_text(json.dumps(report,indent=2))
            server.should_exit=True
            thread.join(timeout=15)

if __name__=="__main__":
    main()
    manifest=json.loads((out/"register.json").read_text())
    failures={k:[{"path":r.get("path"),"state":r.get("state"),"error":r.get("error"),"offscreen":r.get("singleScreenAudit",{}).get("offscreen",[])} for r in manifest.get(k,[]) if not r.get("pass",False)]
              for k in ("browser","nested","public_anonymous","private_diary")}
    bad={k:v for k,v in failures.items() if v}
    bad_visual=manifest.get("checks",{}).get("visual_contract_failures",[])
    if bad or bad_visual:
        print(json.dumps({"ERROR":"Actual browser regression: not a passing graphical candidate",
                          "failures":{k:v[:8] for k,v in bad.items()},
                          "visual_failures":bad_visual[:8]},indent=2))
        raise SystemExit(1)
    print("Verified inspected cases passed. This is not certification of uninspected destinations.")
