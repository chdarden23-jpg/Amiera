"""Authenticated real-runtime visual acceptance, isolated synthetic SQLite only.

No production credentials, services, or real member records. Captures the real
application routes, actual browser computed styles and screenshots. No claim
of acceptance for skipped, failing, or uninspected destinations.
"""
import hashlib
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from cryptography.fernet import Fernet
import httpx
import uvicorn
from playwright.sync_api import sync_playwright
from qa import args, repo, out, discover, SIZES

THEMES = ("amethyst", "botanical", "burgundy", "charcoal")
PUBLIC = ("/", "/login", "/create-account", "/register", "/organizations", "/organization",
          "/organizations/admin", "/organizations/enroll", "/contact", "/membership",
          "/privacy-policy", "/terms-of-service")
UNSAFE_GET = ("logout", "signout", "sign-out", "delete", "callback", "webhook", "checkout",
              "billing", "stripe", "payment", "download", "export", "unsubscribe")
OLD_CSS = ("master.css", "art.css", "integration.css", "universal.css", "royal_luxury_finish.css", "plain.css")
SPEC = json.loads((repo/"luxury_ui/owner-four-originals.json").read_text())
ART = json.loads((repo/"luxury_ui/reference-art/manifest.json").read_text())

def public_path(path):
    clean = urlsplit(path).path.rstrip("/") or "/"
    return clean in PUBLIC or clean.startswith(("/organizations/", "/organization/")) or (
        clean.startswith("/static/") and any(v in clean.lower() for v in
        ("public_landing", "public_login", "create_account", "org_", "privacy", "terms")))

def main():
    theme = args.theme
    assert theme in THEMES and args.viewport
    width, height = next((w,h) for w,h in SIZES if w == args.viewport)
    report = {"theme":theme, "viewport":[width,height], "browser":args.engine,
              "routes":[], "public":[], "skipped":[], "parameterized":[], "asset_checks":[],
              "failures":[], "limitations":["Only isolated synthetic accounts. Visual screenshot review and live production verification remain separate gates."]}
    report_file = out/"register.json"
    def save():
        report_file.write_text(json.dumps(report,indent=2))
    def failure(path, reason):
        report["failures"].append({"path":path,"reason":str(reason)[:1000]})
    with tempfile.TemporaryDirectory(prefix="aneira-owner-reference-") as d:
        os.environ.update(ANEIRA_DB_BACKEND="sqlite", ANEIRA_DATABASE=str(Path(d)/"synthetic.sqlite3"),
                          ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(), ANEIRA_INSECURE_LOCAL="1",
                          ANEIRA_MIGRATION_MODE="off")
        for k in ("ANEIRA_POSTGRES_DSN","DATABASE_URL","ANEIRA_DEMO_MODE","STRIPE_SECRET_KEY",
                  "STRIPE_API_KEY","GEMINI_API_KEY","TINYFISH_API_KEY"):
            os.environ.pop(k,None)
        import main as application
        from aneira_luxury_presentation import page_mode
        mod = sys.modules["aneira_app_membership"]
        server = uvicorn.Server(uvicorn.Config(application.app,host="127.0.0.1",port=8765,log_level="warning"))
        thread=threading.Thread(target=server.run,daemon=True);thread.start()
        base="http://127.0.0.1:8765"
        try:
            for _ in range(240):
                try:
                    if httpx.get(base+"/health",timeout=1).status_code==200:break
                except httpx.HTTPError:pass
                if not thread.is_alive():raise RuntimeError("Application boot failed")
                time.sleep(.25)
            else:raise RuntimeError("Application not ready")
            email="owner-reference-qa@example.invalid";password="Synthetic-Only-Reference-QA-4217"
            mod.storage.register(email,password)
            token=mod.storage.login(email,password);uid=int(mod.storage.identify(token))
            with mod.storage.connect() as db:
                db.execute("INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
            with httpx.Client(base_url=base,cookies={"aneira_session":token},headers={"Origin":base},timeout=20,follow_redirects=False) as client, httpx.Client(base_url=base,timeout=20,follow_redirects=False) as anonymous:
                prefs=client.patch("/api/member-account/preferences",json={"global_theme":theme})
                assert prefs.status_code==200 and prefs.json()["global_theme"]==theme
                for name, info in ART["assets"].items():
                    response=client.get("/static/luxury/reference-art/"+name)
                    ok=response.status_code==200 and hashlib.sha256(response.content).hexdigest()==info["sha256"]
                    report["asset_checks"].append({"name":name,"status":response.status_code,"sha256_match":ok})
                    if not ok:failure(name,"Installed asset missing or corrupt")
                for path in PUBLIC:
                    response=anonymous.get(path)
                    present=b'data-owner-four-originals=' in response.content or b'/static/luxury/reference-art/' in response.content
                    report["public"].append({"path":path,"status":response.status_code,"internal_marker":present})
                    if present:failure(path,"Protected external destination received internal design")
                paths,params,_=discover(application.app)
                report["parameterized"]=params
                pages=[]
                for path in sorted(set(paths)):
                    if public_path(path) or any(s in urlsplit(path).path.lower() for s in UNSAFE_GET):
                        report["skipped"].append({"path":path,"reason":"protected or non-presentation endpoint"});continue
                    try:
                        response=client.get(path)
                        if response.status_code!=200 or "text/html" not in response.headers.get("content-type",""):
                            report["skipped"].append({"path":path,"status":response.status_code,"reason":"not an available HTML destination in isolated account"});continue
                        if page_mode(urlsplit(path).path,response.content)=="public":
                            report["skipped"].append({"path":path,"reason":"external presentation"});continue
                        if b'data-owner-four-originals="20261223"' not in response.content:
                            failure(path,"Authenticated HTML destination did not receive current design")
                        pages.append(path)
                    except Exception as exc:failure(path,exc)
                assert any(urlsplit(p).path.rstrip("/")=="/dashboard" for p in pages),"Internal homepage not exercised"
                assert len(pages)>=10,"Insufficient real internal destinations"
                with sync_playwright() as p:
                    browser=getattr(p,args.engine).launch(headless=True)
                    context=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,has_touch=width<=1024)
                    context.add_cookies([{"name":"aneira_session","value":token,"url":base}])
                    context.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                    page=context.new_page()
                    errors=[]
                    page.on("pageerror",lambda e:errors.append(str(e)[:500]))
                    for path in pages:
                        row={"path":path};errors.clear()
                        try:
                            response=page.goto(base+path.split("#",1)[0],wait_until="domcontentloaded",timeout=20000)
                            if "#" in path:page.goto(base+path,wait_until="domcontentloaded",timeout=20000)
                            page.evaluate("document.fonts.ready");page.wait_for_timeout(250)
                            row["http"]=response.status if response else 0
                            metrics=page.evaluate("""async ()=>{
                              const r=document.documentElement,b=document.body,s=getComputedStyle(r);
                              const vis=e=>{const q=e.getBoundingClientRect(),v=getComputedStyle(e);return q.width>0&&q.height>0&&v.display!=='none'&&v.visibility!=='hidden'&&v.opacity!=='0'};
                              const home=document.querySelector('.mh-owner-home[data-approved-native-home]');
                              const urls=[...document.styleSheets].map(x=>x.href||'');
                              const fonts={};for(const n of ['Playfair Display','Inter']){const loaded=await document.fonts.load('400 18px "'+n+'"');fonts[n]=loaded.some(f=>f.status==='loaded');}
                              const controls=[...b.querySelectorAll('button,a[href],input,select,textarea')].filter(vis).filter(e=>!(e.getAttribute('href')?.startsWith('#')&&e.textContent.trim().toLowerCase().startsWith('skip to ')&&document.activeElement!==e)).map(e=>{const x=e.getBoundingClientRect();return {label:(e.textContent||e.getAttribute('aria-label')||e.id||'').trim().slice(0,80),left:x.left,right:x.right}});
                              const box=e=>{const x=e.getBoundingClientRect();return {top:x.top,bottom:x.bottom,left:x.left,right:x.right,width:x.width,height:x.height}};
                              const headings=[...b.querySelectorAll('h1,h2,h3')].filter(vis).slice(0,12).map(e=>({text:e.textContent.trim().slice(0,100),font:getComputedStyle(e).fontFamily}));
                              const art={};for(const part of ['left','right','divider','landscape','cartouche','footer','satin','frame','action'])art[part]=s.getPropertyValue('--an-art-'+part).trim();
                              const result={scope:r.dataset.ownerFourOriginals,theme:r.dataset.aneiraTheme,mode:r.dataset.aneiraMode,family:r.dataset.anFamily||'',ink:s.getPropertyValue('--an-ink').trim(),metal:s.getPropertyValue('--an-metal').trim(),art,urls,fonts,headings,home:!!home,header:document.querySelectorAll('#an-universal-header').length,headerHeight:document.querySelector('#an-universal-header')?.getBoundingClientRect().height||0,scrollWidth:Math.max(r.scrollWidth,b.scrollWidth),width:innerWidth,offscreen:controls.filter(x=>x.left<-2||x.right>innerWidth+2),obsoleteDecorations:[...document.querySelectorAll('.oh-art,.oh-patch,#ot-stage>img,.dc-master,.gh-art img,.dv-x-art img')].filter(vis).map(e=>e.className||e.id||e.src)};
                              if(home){
                                const selectors=['.oh-approved-nav','.oh-approved-welcome','.oh-approved-checkin','.oh-approved-affirmation','.oh-approved-daily','.oh-approved-my','.oh-approved-all'];
                                const sections=selectors.map(sel=>{const e=home.querySelector(sel);return e?{selector:sel,...box(e),background:getComputedStyle(e).backgroundImage}:null});
                                const affirmation=home.querySelector('#am-affirmation');
                                result.homeGeometry={sections,streak:!!home.querySelector('.oh-approved-checkin #am-checkin-streak-count'),affirmation:affirmation?.textContent.trim(),affirmationInk:affirmation?getComputedStyle(affirmation).color:null,slots:home.querySelectorAll('.oh-slot-main').length,changeControls:home.querySelectorAll('.oh-slot-edit').length,daily:home.querySelectorAll('.oh-daily-grid>a').length,height:innerHeight};
                              }
                              return result;
                            }""")
                            row["metrics"]=metrics;row["errors"]=list(errors)
                            problems=[]
                            if row["http"]!=200 or metrics["scope"]!="20261223" or metrics["theme"]!=theme:problems.append("HTTP/scope/theme mismatch")
                            if metrics["ink"].lower()!=SPEC["themes"][theme]["ink"].lower():problems.append("Active theme ink differs")
                            if not all(metrics["fonts"].values()):problems.append("Required web font did not load")
                            if not all(color.lower() in metrics["metal"].lower() for color in SPEC["universal_metal"]["gradient"]):problems.append("Universal metallic token differs")
                            for part,url in metrics["art"].items():
                                expected=("universal-"+part if part in ("frame","action") else theme+"-"+part)+".webp"
                                if expected not in url:problems.append("Theme asset mismatch: "+part)
                            if any(url.endswith("/"+old) or ("/"+old+"?") in url for url in metrics["urls"] for old in OLD_CSS if "/static/luxury/" in url):problems.append("Superseded internal stylesheet loaded")
                            if metrics["scrollWidth"]>width+2 or metrics["offscreen"]:problems.append("Horizontal clipping or offscreen control")
                            if errors:problems.append("Browser JS errors")
                            if metrics["obsoleteDecorations"]:problems.append("Visible superseded decorative artwork")
                            if metrics["home"]:
                                g=metrics["homeGeometry"]
                                if metrics["header"]!=0 or not g["streak"] or not g["affirmation"] or g["slots"]!=4 or g["changeControls"]!=4 or g["daily"]!=2:problems.append("Native homepage binding/header missing")
                                sections=g["sections"]
                                if any(x is None for x in sections) or any(x["top"]< -1 or x["bottom"]>height+1 or x["left"]< -1 or x["right"]>width+1 for x in sections if x):problems.append("Homepage sections clipped")
                                if all(sections) and any(a["bottom"]>b["top"]+2 for a,b in zip(sections,sections[1:])):problems.append("Homepage sections overlap")
                            elif metrics["header"]!=1 or not 35<=metrics["headerHeight"]<=64:problems.append("Standard compact header missing or incorrect height")
                            if problems:failure(path,"; ".join(problems))
                            row["pass"]=not problems
                            key=hashlib.sha256(path.encode()).hexdigest()[:12]
                            page.screenshot(path=str(out/(key+".png")),full_page=True,animations="disabled",timeout=15000)
                        except Exception as exc:
                            row["pass"]=False;row["error"]=str(exc)[:1000];failure(path,exc)
                        report["routes"].append(row);save()
                    context.close();browser.close()
        finally:
            save();server.should_exit=True;thread.join(timeout=15)
    print(json.dumps({"theme":theme,"viewport":[width,height],"rendered":len(report["routes"]),"passed":sum(x.get("pass",False) for x in report["routes"]),"assets":len(report["asset_checks"]),"failures":report["failures"][:30]},indent=2))
    if report["failures"]:raise SystemExit(1)

if __name__=="__main__":
    main()
