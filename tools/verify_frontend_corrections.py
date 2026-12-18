"""Run authenticated frontend acceptance against the actual isolated application.
WebKit emulation is not physical Safari or browser toolbar testing.
All test records are synthetic and local, never production."""
import argparse, json, os, sys, tempfile, threading, time, traceback
from pathlib import Path
from cryptography.fernet import Fernet
import httpx
import uvicorn
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser()
p.add_argument("--repo",type=Path,required=True)
p.add_argument("--engine",choices=["chromium","webkit"],required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--baseline",action="store_true")
a=p.parse_args()
a.out=a.out.resolve()
a.out.mkdir(parents=True,exist_ok=True)
os.chdir(a.repo.resolve())
sys.path.insert(0,str(Path.cwd()))
tmp=tempfile.TemporaryDirectory(prefix="aneira-frontend-qa-")
os.environ.update(ANEIRA_DB_BACKEND="sqlite",ANEIRA_DATABASE=tmp.name+"/qa.sqlite",ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL="1")
import main
storage=sys.modules["aneira_app_membership"].storage
from aneira_checkin_freehand import compose_daily
url="http://127.0.0.1:18643"
server=uvicorn.Server(uvicorn.Config(main.app,host="127.0.0.1",port=18643,log_level="warning"))
threading.Thread(target=server.run,daemon=True).start()
for i in range(200):
    try:
        if httpx.get(url+"/health",timeout=1,trust_env=False).status_code==200:break
    except httpx.HTTPError:pass
    time.sleep(.1)
else:raise RuntimeError("Actual application failed to start")
sizes=[(375,667),(390,720),(390,844),(430,800),(430,932),(768,940),(820,1180),(1024,768),(1440,900)]
reports=[]
failures=[]
def check(condition, label, report):
    if not condition:
        report.setdefault("failures",[]).append(label)
        failures.append(report["size"]+" "+label)
def measure(page, selector):
    return page.locator(selector).evaluate("""e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight,scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,font:s.fontSize,weight:s.fontWeight,background:s.backgroundImage}}""")
def view(page):
    return page.evaluate("""()=>({w:visualViewport.width,h:visualViewport.height,scale:visualViewport.scale,docHeight:document.documentElement.scrollHeight,docWidth:document.documentElement.scrollWidth,scrollY:scrollY})""")
def fit(box,v):
    return box["y"]>=-1 and box["x"]>=-1 and box["bottom"]<=v["h"]+1 and box["right"]<=v["w"]+1
def snap(page,label):
    page.evaluate("document.fonts.ready")
    page.evaluate("""async()=>{await Promise.all([...document.images].filter(i=>i.getBoundingClientRect().width&&i.getBoundingClientRect().height).map(i=>i.decode()));await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))}""")
    page.screenshot(path=str(a.out/(label+".png")),animations="disabled")
def new_user(tag):
    email="frontend-qa-"+tag+"@example.invalid"
    password="isolated-frontend-only-2835"
    storage.register(email,password)
    token=storage.login(email,password)
    uid=int(storage.identify(token))
    with storage.connect() as db:
        db.execute("INSERT INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)",(uid,time.time(),uid))
    return uid,token
for mood in ("Calm","Hopeful","Motivated","Overwhelmed"):
    for phrase in ("finishing my report", "preparing a large project and " * 40, ""):
        result=compose_daily({"moods":[mood],"looking_forward_to":phrase,"specific_focus":"Work","clarity_level":8,"stress_level":7})
        assert result["daily_mirror"][0].isupper() and result["daily_mirror"].endswith(".")
        assert result["daily_mirror"].count(". ")==1
        assert result["grounding_affirmation"].endswith(".")
        assert result["grounding_text"]==result["grounding_affirmation"]
        assert len(result["daily_mirror"])<=190 and len(result["grounding_affirmation"])<=105
with sync_playwright() as pw:
    browser=getattr(pw,a.engine).launch()
    for w,h in sizes:
        tag=f"{w}x{h}"
        report={"size":tag,"engine":a.engine}
        reports.append(report)
        ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,is_mobile=w<=700,has_touch=w<=1199)
        uid,token=new_user(tag)
        ctx.add_cookies([{"name":"aneira_session","value":token,"url":url}])
        page=ctx.new_page()
        try:
            page.goto(url+"/dashboard/",wait_until="networkidle")
            home=page.locator(".mh-exact-home")
            home.wait_for()
            page.evaluate("document.fonts.ready")
            v=view(page)
            report["home"]={"viewport":v,"stage":measure(page,".mh-exact-home"),"footer":measure(page,".mh-extract-lotus")}
            check(home.locator("[data-home-tool]").count()==12,"home cards missing",report)
            check(home.locator("[data-home-streak]").count()==1,"original streak missing",report)
            if w<1200:
                check(fit(report["home"]["footer"],v),"home footer outside visible viewport",report)
                check(v["docHeight"]<=v["h"]+1,"home height conflict: "+str(v["docHeight"]-v["h"])+" CSS pixels",report)
                for card in home.locator("[data-home-tool]").all():
                    key=card.get_attribute("data-home-tool")
                    check(fit(measure(page, f'[data-home-tool="{key}"]'),v),"card outside viewport: "+key,report)
                    check(card.evaluate("""e=>{const r=e.getBoundingClientRect(),t=e.querySelector('.mh-mobile-copy').getBoundingClientRect();return t.top>=r.top-1&&t.bottom<=r.bottom+1&&t.left>=r.left-1&&t.right<=r.right+1}"""),"card description overflow: "+key,report)
            snap(page,tag+"-home")
            page.goto(url+"/dashboard/daily-check-in",wait_until="networkidle")
            page.locator("#daily-form").wait_for()
            page.evaluate("document.fonts.ready")
            v=view(page)
            boxes={s:measure(page,s) for s in ["#reflection","#submit",".feelings-panel",".wellbeing-panel","#sleep-hours","#sleep-quality",".focus-chips",".checkin-fields"]}
            report["checkin"]={"viewport":v,"boxes":boxes}
            check(boxes[".feelings-panel"]["right"]<=boxes[".wellbeing-panel"]["x"]+1,"primary panels not side by side",report)
            check(abs(boxes["#sleep-hours"]["bottom"]-boxes["#sleep-quality"]["bottom"])<=1,"sleep input alignment",report)
            check(page.locator(".focus-chips").evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==4,"focus must have 4 columns",report)
            if w<=700:
                check(fit(boxes["#reflection"],v),"reflection not entirely visible",report)
                check(fit(boxes["#submit"],v),"submit not entirely visible",report)
                check(boxes["#reflection"]["bottom"]<=boxes["#submit"]["y"]+1,"submit overlaps reflection",report)
                check(boxes[".checkin-fields"]["scrollHeight"]<=boxes[".checkin-fields"]["clientHeight"]+1,"internal form overflow",report)
                check(v["docHeight"]<=v["h"]+1,"checkin document overflow: "+str(v["docHeight"]-v["h"])+" CSS pixels",report)
            snap(page,tag+"-checkin")
            page.locator('[data-feeling="Calm"]').click()
            for modal,opener,choice in [("feelings-dialog",".feelings-open","[data-feeling='Proud']"),("focus-dialog",".focus-open","[data-focus='Learning']")]:
                page.locator(opener).click()
                dialog=page.locator("#"+modal)
                dialog.wait_for()
                dialog.locator(choice).click()
                check(dialog.locator(choice).get_attribute("aria-pressed")=="true",modal+" selection failed",report)
                snap(page,tag+"-"+modal)
                dialog.locator(".choice-done").click()
                check(not dialog.is_visible(),modal+" close failed",report)
            page.locator('[data-focus="Work"]').click()
            page.locator("#sleep-hours").fill("7.5")
            page.locator("#sleep-quality").select_option("Good")
            page.locator("#reflection").fill("finishing my artwork")
            with page.expect_response(lambda response: "/api/private-dashboard/universal-checkin" in response.url and response.request.method=="POST") as pending:
                page.locator("#submit").click()
            response=pending.value
            check(response.ok,"checkin submission failed: "+str(response.status),report)
            result=response.json()
            page.locator("#result").wait_for()
            page.evaluate("document.fonts.ready")
            rendered=page.locator("#affirmation .aneira-v2-text").all_text_contents()
            check(rendered==[result.get("daily_mirror"),result.get("grounding_affirmation")],"generated text differs from visible DOM",report)
            saved=storage.load(uid,"dashboard_checkin",result["id"])
            check(saved["daily_mirror"]==result["daily_mirror"] and saved["grounding_affirmation"]==result["grounding_affirmation"],"saved text differs from generated text",report)
            v=view(page)
            mirror=measure(page,"#result")
            report["mirror"]={"viewport":v,"frame":mirror,"texts":[]}
            check(fit(mirror,v),"mirror frame outside viewport",report)
            if not a.baseline:
                artwork=page.locator(".ack-mirror-art img")
                check(artwork.count()==1,"Mirror still has independently painted tiles",report)
                artwork.evaluate("i=>i.decode()")
                check(artwork.evaluate("i=>i.complete&&i.naturalWidth===1086&&i.naturalHeight===1448"),"complete Mirror image not decoded",report)
                artbox=measure(page,".ack-mirror-art img")
                check(abs(artbox["h"]-mirror["h"])<=1 and abs(artbox["bottom"]-mirror["bottom"])<=1,"Mirror artwork does not cover full frame",report)
                report["mirror"]["artwork"]=artbox
            for i in range(len(rendered)):
                box=measure(page,f"#affirmation .aneira-v2-text:nth-of-type({i+1})")
                report["mirror"]["texts"].append(box)
                check(box["scrollHeight"]<=box["clientHeight"]+1,"mirror/grounding text does not fit artwork box "+str(i),report)
            snap(page,tag+"-mirror")
            page.locator("#close-result").click()
            check(not page.locator("#result").is_visible(),"mirror close failed",report)
            if not a.baseline:
                page.goto(url+"/dashboard/",wait_until="networkidle")
                page.wait_for_function("(text)=>document.querySelector('#am-affirmation')?.textContent.trim()===text",arg=result["grounding_affirmation"],timeout=10000)
                page.wait_for_function("()=>document.querySelector('#am-checkin-streak-count')?.textContent.trim()==='1'",timeout=10000)
                snap(page,tag+"-home-after-checkin")
        except Exception as exc:
            report["exception"]=traceback.format_exc()
            failures.append(tag+" "+repr(exc))
            try:snap(page,tag+"-failure")
            except Exception:pass
        finally:
            ctx.close()
    browser.close()
(a.out/"metrics.json").write_text(json.dumps({"reports":reports,"failures":failures,"mode":"isolated authenticated app; emulated browser viewport, not physical Safari"},indent=2))
print(json.dumps({"engine":a.engine,"baseline":a.baseline,"failures":failures},indent=2))
for report in reports:
    if report.get("failures"):
        print("MEASUREMENTS",json.dumps({"size":report["size"],"home":{k:{kk:vv for kk,vv in val.items() if kk!="background"} for k,val in report.get("home",{}).items()},"mirror":[{k:v for k,v in box.items() if k!="background"} for box in report.get("mirror",{}).get("texts",[])],"checkin":{ "viewport":report.get("checkin",{}).get("viewport"),"boxes":{k:{kk:vv for kk,vv in val.items() if kk!="background"} for k,val in report.get("checkin",{}).get("boxes",{}).items()}}},separators=(",",":")))
server.should_exit=True
if failures and not a.baseline:sys.exit(1)
