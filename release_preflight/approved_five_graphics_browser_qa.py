"""Browser exercise of the exact GitHub-integrated five-screen art.

Real native browser engine; the route response is simulated so assertions can
inspect the outgoing payload without contacting production or Gemini.
"""
from pathlib import Path
import base64, json, os
from io import BytesIO
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from aneira_affirmation_machine import OPTIONS
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/"affirmation_machine_ui"/"approved_v2.html").read_text()
CSS=(ROOT/"affirmation_machine_ui"/"approved_v2.css").read_text()
JS=(ROOT/"affirmation_machine_ui"/"approved_v2.js").read_text()
for name in ("1.png","4.png","shared-frame-approved.jpg","shared-question-display.png","calculation-approved.jpg","results-display.png"):
    encoded=base64.b64encode((ROOT/"source"/"affirmation-machine-v2"/name).read_bytes()).decode("ascii")
    mime="image/jpeg" if name.endswith(".jpg") else "image/png"
    CSS=CSS.replace(f"/static/affirmation-machine-v2/{name}",f"data:{mime};base64,{encoded}")
NATIVE_BODY=(ROOT/"unified_affirmation_ui"/"index.html").read_text().split('<body class="unified-body">',1)[1].split("</body>",1)[0]
NATIVE_JS=(ROOT/"unified_affirmation_ui"/"app.js").read_text()
CATALOG=json.dumps({"machine":OPTIONS, **{axis:{} for axis in OPTIONS}})
MOCK="""<script>
window.__qa={calls:[],saved:0,favorites:[],shared:[],fail:false};
Object.defineProperty(navigator,'share',{value:async data=>window.__qa.shared.push(data)});
window.fetch=async (url,options={})=>{
 const respond=data=>new Response(JSON.stringify(data),{status:200});
 const deck=[
   {type:'reality',text:'I am worthy of taking the time to acknowledge my own priorities and to care for my energy without having to defend the choices I make, while remembering that meaningful progress and a sense of purpose can coexist with rest and reflection.'},
   {type:'mantra',text:'I am capable of taking the next meaningful step.'},
   {type:'standard',text:'I am committed to making steady and measurable progress.'}
 ];
 if(url.endsWith('/affirmation-unified/catalog'))return respond(__CATALOG__);
 if(url.endsWith('/affirmation-unified')&&options.method==='POST'){
   window.__qa.calls.push(JSON.parse(options.body));
   await new Promise(resolve=>setTimeout(resolve,1600));
   if(window.__qa.fail){window.__qa.fail=false;return new Response(JSON.stringify({detail:'Test provider unavailable'}),{status:503})}
   return respond({id:'qa-only-'+window.__qa.calls.length,cards:deck});
 }
 if(url.endsWith('/affirmation-vault'))return respond({cards:[]});
 if(url.endsWith('/saved-decks')){
   if(options.method==='POST'){window.__qa.saved++;return respond({id:'saved-deck',cards:deck});}
   return respond({decks:[]});
 }
 if(url.endsWith('/favorites')){window.__qa.favorites.push(JSON.parse(options.body).card_id);return respond({});}
 throw Error('Unexpected request: '+url);
};
</script>""".replace("__CATALOG__",CATALOG)
doc=f'<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>{CSS}</style></head><body>{HTML}<dialog id="am-tools"><button id="am-tools-close" type="button">Close</button>{NATIVE_BODY}</dialog>{MOCK}<script>{NATIVE_JS}</script><script>{JS}</script></body></html>'
def verify_exits(page):
    links=page.locator("#am-v2 .am-v2-art-nav").get_by_role("link")
    assert links.count()==2
    for link,label,target in zip(links.all(),("Home","My Account"),("/dashboard/","/my-account")):
        assert link.inner_text()==label and link.get_attribute("href")==target
        bounds=link.bounding_box()
        assert bounds and bounds["height"]>0
        link.click(trial=True)

def geometry(page,native):
    r=page.locator(".am-v2-board").bounding_box()
    assert abs(r["width"]/r["height"]-native[0]/native[1])<.002,r
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1 && document.documentElement.scrollHeight<=innerHeight+1"),r
    return r

def fit(page):
    return page.locator(".am-v2-card span").evaluate_all("""lines=>lines.every(line=>{
       const b=line.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(line);
       return [...range.getClientRects()].every(r=>r.left>=b.left-1&&r.right<=b.right+1&&r.top>=b.top-1&&r.bottom<=b.bottom+1)
    })""")

reports=[]
out=ROOT/"qa-artifacts"/"five-graphics";out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=os.getenv("ANEIRA_QA_CHROMIUM"),args=["--no-sandbox"])
    for label,w,h in (("iphone-390",390,696),("iphone-393",393,852),
                     ("iphone-375",375,812),("iphone-se",375,667),
                     ("iphone-safari-visible",375,669),("short-browser-viewport",375,570),
                     ("landscape",812,375),("tablet",768,1024),("desktop",1440,900),
                     ("native",709,1266)):
        page=browser.new_page(viewport={"width":w,"height":h},device_scale_factor=1,has_touch=True,reduced_motion="reduce" if label=="desktop" else "no-preference")
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.set_content(doc,wait_until="load")
        page.wait_for_function("Boolean(window.AneiraAffirmationMachine?.catalog())")
        page.evaluate("document.documentElement.dataset.aneiraTheme='amethyst'")
        assert page.locator("#am-v2").get_attribute("data-state")=="1"
        assert page.locator("[data-am-v2-question] button[data-am-v2-value]").count()==39
        assert page.locator("[data-am-v2-custom][maxlength='350']").count()==3
        first=geometry(page,(709,1266))
        verify_exits(page)
        if label=="native":
            im=Image.open(ROOT/"source/affirmation-machine-v2/shared-frame-approved.jpg").crop((0,135,709,1401)).convert("RGB")
            assert ImageChops.difference(im,Image.open(BytesIO(page.screenshot())).convert("RGB")).getbbox() is None
        if label=="iphone-390":
            page.locator(".am-v2-next").click()
            assert page.locator("#am-v2").get_attribute("data-state")=="1"
        texts=("F"*350,"My current priority is meaningful practice.","I want to hear my own words.")
        expected={}
        markers=("emotional-state","goal-alignment","custom-intention")
        for i,(axis,values) in enumerate(OPTIONS.items(),1):
            panel=page.locator(f'[data-am-v2-question="{i}"]')
            assert panel.is_visible()
            assert geometry(page,(709,1266))==first,(label,i,"shared frame moved")
            verify_exits(page)
            opts=panel.locator("button[data-am-v2-value]")
            assert opts.evaluate_all("opts=>opts.map(o=>o.dataset.amV2Value)")==list(values)
            assert opts.evaluate_all("opts=>opts.every(o=>o.getAttribute('aria-pressed')==='false')")
            if label=="iphone-390":
                for option in opts.all():
                    option.click()
                    assert option.get_attribute("aria-pressed")=="true"
                    option.click()
                    assert option.get_attribute("aria-pressed")=="false"
            opts.first.click();opts.last.click()
            panel.locator("textarea").fill(texts[i-1])
            expected[axis]=[values[0],values[-1]]
            expected[("feeling_text","need_text","desired_text")[i-1]]=texts[i-1]
            if i>1:
                page.locator(".am-v2-back").click()
                assert page.locator(f'[data-am-v2-question="{i-1}"] textarea').input_value()==texts[i-2]
                page.locator(".am-v2-next").click()
                assert panel.locator("textarea").input_value()==texts[i-1]
            if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-{markers[i-1]}.png"))
            page.locator(".am-v2-next").click()
        page.wait_for_selector('#am-v2[data-state="4"]')
        assert not page.locator("#am-v2").evaluate("el=>el.classList.contains('am-awakening-complete')")
        geometry(page,(861,1536));verify_exits(page)
        assert not page.locator(".am-v2-cta").is_visible()
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-processing.png"))
        page.wait_for_selector('#am-v2[data-state="5"]',timeout=15000)
        geometry(page,(709,1265));verify_exits(page)
        assert page.locator("#am-v2").evaluate("el=>el.classList.contains('am-awakening-reveal')")== (label!="desktop")
        assert fit(page),(label,"plaque lettering overflow",page.locator(".am-v2-card span").evaluate_all("""lines=>lines.map(line=>{const b=line.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(line);return {box:b.toJSON(),text:[...range.getClientRects()].map(r=>r.toJSON()),font:getComputedStyle(line).fontSize}})"""))
        assert not page.get_by_role("button",name="Save Set",exact=True).is_visible()
        assert page.locator(".am-v2-card").count()==3
        assert page.locator(".am-v2-card span").first.inner_text().startswith("I am worthy")
        payload=page.evaluate("window.__qa.calls[0]")
        assert {k:payload[k] for k in expected}==expected
        assert payload["previous_id"]==""
        if label in ("iphone-390","iphone-393"):
            page.wait_for_timeout(3700)
            page.screenshot(path=str(out/f"{w}-results.png"))
        # Each plaque opens the original secondary tools, with the set actions
        # moved into that dialog and no extra button on the primary art.
        page.locator(".am-v2-card").first.click()
        page.wait_for_selector("#am-tools[open]")
        for action in ("Save Set","Regenerate","Share","Add to Favorites"):
            assert page.get_by_role("button",name=action,exact=True).is_visible()
        if label=="iphone-390":
            page.get_by_role("button",name="Save Set",exact=True).click()
            page.wait_for_function("window.__qa.saved===1")
            page.get_by_role("button",name="Share",exact=True).click()
            page.wait_for_function("window.__qa.shared.length===1")
            page.get_by_role("button",name="Add to Favorites",exact=True).click()
            page.wait_for_function("window.__qa.favorites.length===3")
            assert page.evaluate("window.__qa.favorites")==["saved-deck:reality","saved-deck:mantra","saved-deck:standard"]
            for id in ("print-selected","download-selected","record","play","stop","panel-vault","print-vault","download-vault","adaptive-workspace"):
                assert page.locator("#"+id).count()==1,id
            page.evaluate("window.__qa.fail=true")
        page.get_by_role("button",name="Regenerate",exact=True).click()
        page.wait_for_function("window.__qa.calls.length===2")
        if label=="iphone-390":
            page.wait_for_selector(".am-v2-error:not([hidden])")
            assert not page.locator("#am-v2").evaluate("el=>el.classList.contains('am-awakening-complete')||el.classList.contains('am-awakening-reveal')")
            page.locator(".am-v2-retry").click()
            page.wait_for_function("window.__qa.calls.length===3")
        page.wait_for_selector('#am-v2[data-state="5"]',timeout=15000)
        assert fit(page)
        second=page.evaluate("window.__qa.calls[1]")
        assert {k:second[k] for k in expected}==expected
        assert second["previous_id"]=="qa-only-1"
        page.locator(".am-v2-next").click()
        assert page.locator("#am-v2").get_attribute("data-state")=="1"
        assert not errors,(label,errors)
        reports.append({"viewport":label,"size":[w,h],"errors":errors,"source_proportions":True})
        page.close()
    browser.close()
(out/"qa.json").write_text(json.dumps(reports,indent=2))
print("PASS ten viewport sizes, exact first source, 39 options and retained answers, proportional calculation/results, successful-only animation, full plaque text, existing secondary actions, failure/retry, zero JS errors")
