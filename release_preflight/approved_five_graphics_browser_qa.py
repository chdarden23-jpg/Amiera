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
for i in range(1,6):
    encoded=base64.b64encode((ROOT/"source"/"affirmation-machine-v2"/f"{i}.png").read_bytes()).decode("ascii")
    CSS=CSS.replace(f"/static/affirmation-machine-v2/{i}.png",f"data:image/png;base64,{encoded}")
NATIVE_BODY=(ROOT/"unified_affirmation_ui"/"index.html").read_text().split('<body class="unified-body">',1)[1].split("</body>",1)[0]
NATIVE_JS=(ROOT/"unified_affirmation_ui"/"app.js").read_text()
CATALOG=json.dumps({"machine":OPTIONS, **{axis:{} for axis in OPTIONS}})
MOCK="""<script>
window.__qa={calls:[],saved:0,favorites:[]};
window.fetch=async (url,options={})=>{
 const respond=data=>new Response(JSON.stringify(data),{status:200});
 const deck=[
   {type:'reality',text:'I am capable of making deliberate decisions.'},
   {type:'mantra',text:'I am ready to take the next meaningful step.'},
   {type:'standard',text:'I am making steady and measurable progress.'}
 ];
 if(url.endsWith('/affirmation-unified/catalog'))return respond(__CATALOG__);
 if(url.endsWith('/affirmation-unified')&&options.method==='POST'){
   window.__qa.calls.push(JSON.parse(options.body));
   await new Promise(resolve=>setTimeout(resolve,1600));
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
def verify_exits(page, selector, min_top=0):
    links=page.locator(selector).get_by_role("link")
    assert links.count()==2
    for link,label,target in zip(links.all(),("Home","My Account"),("/dashboard/","/my-account")):
        assert link.inner_text()==label and link.get_attribute("href")==target
        bounds=link.bounding_box()
        assert bounds and bounds["height"]>=44 and bounds["y"]>=min_top
        link.click(trial=True)

reports=[]
out=ROOT/"qa-artifacts"/"five-graphics";out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=os.getenv("ANEIRA_QA_CHROMIUM"),args=["--no-sandbox"])
    for label,w,h,top,bottom in (
        ("iphone-390",390,844,47,34),("iphone-393",393,852,59,34),
        ("iphone-375",375,812,44,34),("iphone-se",375,667,0,0),
        ("iphone-safari-visible",375,669,0,34),("short-browser-viewport",375,570,0,0),
        ("landscape",812,375,0,0),("tablet",768,1024,0,0),("desktop",1440,900,0,0)
    ):
        page=browser.new_page(viewport={"width":w,"height":h},device_scale_factor=1,has_touch=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_content(doc,wait_until="load")
        # Chromium cannot synthesize a notched device's env() values. Override
        # just these properties to exercise the same layout with asymmetric insets.
        if top or bottom:
            page.locator("#am-v2").evaluate("""(el, insets) => {
                el.style.setProperty('--am-safe-top', insets[0] + 'px');
                el.style.setProperty('--am-safe-bottom', insets[1] + 'px');
            }""", [top,bottom])
        if label == "iphone-390":
            snapshots={}
            for theme,rgb in (("botanical",(16,45,39)),("amethyst",(33,11,53))):
                page.evaluate("(theme)=>document.documentElement.dataset.aneiraTheme=theme", theme)
                snapshots[theme]=Image.open(BytesIO(page.screenshot(
                    path=str(out/f"390-insets-{theme}.png"), animations="disabled"))).convert("RGB")
                assert snapshots[theme].getpixel((w//2,top//2))==rgb
                assert snapshots[theme].getpixel((w//2,h-bottom//2))==rgb
            assert snapshots["botanical"].crop((0,top+1,w,h-bottom-1)).tobytes()==snapshots["amethyst"].crop((0,top+1,w,h-bottom-1)).tobytes()
            page.evaluate("document.documentElement.dataset.aneiraTheme='botanical'")
        verify_exits(page, "#am-v2 > .am-v2-nav", top)
        assert page.locator("#am-v2").get_attribute("data-state")=="1"
        assert page.locator("[data-am-v2-question] button[data-am-v2-value]").count()==36
        assert page.locator("[data-am-v2-custom][maxlength='350']").count()==3
        assert page.locator("svg").count()==0
        assert page.locator(".am-v2-tools-open,.am-v2-crest").count()==0
        assert not page.locator("#am-tools").evaluate("(el)=>el.open")
        page.wait_for_function("Boolean(window.AneiraAffirmationMachine?.catalog())")
        # The first frame and geometry remain visible and pixel-identical
        # outside the explicitly changing inner chamber and existing CTA.
        board=page.locator(".am-v2-board")
        frame=lambda: board.evaluate("""el=>{const img=getComputedStyle(el,'::before').backgroundImage;window.__firstMachineImage??=img;return {rect:el.getBoundingClientRect().toJSON(),sameImage:img===window.__firstMachineImage}}""")
        first_frame=frame()
        if label=="iphone-390":
            page.locator(".am-v2-next").click()
            assert page.locator("#am-v2").get_attribute("data-state")=="1"
        expected={}
        texts=("F"*350,"My current priority is meaningful practice.","I want to hear my own words.")
        text_fields=("feeling_text","need_text","desired_text")
        markers=("emotional-state","goal-alignment","custom-intention")
        for i,(axis,values) in enumerate(OPTIONS.items(),1):
            panel=page.locator(f'[data-am-v2-question="{i}"]')
            verify_exits(page, "#am-v2 > .am-v2-nav", top)
            assert panel.is_visible(),(label,i)
            assert frame()==first_frame,(label,i,"frame changed")
            options=panel.locator("button[data-am-v2-value]")
            assert options.evaluate_all("opts=>opts.map(o=>o.dataset.amV2Value)")==list(values)
            assert options.evaluate_all("""opts=>opts.every(o=>{
                const range=document.createRange();range.selectNodeContents(o);
                const t=range.getBoundingClientRect(),r=o.getBoundingClientRect(),s=getComputedStyle(o);
                return t.width<=r.width-parseFloat(s.borderLeftWidth)-parseFloat(s.borderRightWidth)-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight)+1;
            })"""),(label,i,"label overflow")
            assert options.evaluate_all("opts=>opts.every(o=>o.getAttribute('aria-pressed')==='false')")
            if label=="iphone-390":
                for option in options.all():
                    option.click()
                    assert option.get_attribute("aria-pressed")=="true"
                    option.click()
                    assert option.get_attribute("aria-pressed")=="false"
            options.nth(0).click()
            options.nth(1).click()
            options.nth(11).click()
            options.nth(1).click()
            assert options.nth(0).get_attribute("aria-pressed")=="true"
            assert options.nth(11).get_attribute("aria-pressed")=="true"
            assert options.nth(1).get_attribute("aria-pressed")=="false"
            panel.locator("[data-am-v2-custom]").fill(texts[i-1])
            expected[axis]=[values[0],values[11]]
            expected[text_fields[i-1]]=texts[i-1]
            if i>1:
                page.locator(".am-v2-back").click()
                assert page.locator(f'[data-am-v2-question="{i-1}"] [data-am-v2-custom]').input_value()==texts[i-2]
                assert page.locator(f'[data-am-v2-question="{i-1}"] [aria-pressed="true"]').count()==2
                page.locator(".am-v2-next").click()
                assert panel.locator("[data-am-v2-custom]").input_value()==texts[i-1]
                assert panel.locator('[aria-pressed="true"]').count()==2
            if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-{markers[i-1]}.png"))
            page.locator(".am-v2-next").click()
        page.wait_for_selector('#am-v2[data-state="4"]',timeout=5000)
        assert frame()==first_frame,(label,"processing frame changed")
        assert page.locator(".am-v2-progress").is_visible()
        verify_exits(page, "#am-v2 > .am-v2-nav", top)
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-processing.png"))
        page.wait_for_selector('#am-v2[data-state="5"]',timeout=10000)
        assert frame()==first_frame,(label,"result frame changed")
        verify_exits(page, "#am-v2 > .am-v2-nav", top)
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-results.png"))
        if label in ("iphone-390","iphone-393"):
            reference=Image.open(out/f"{w}-emotional-state.png").convert("RGB")
            r=first_frame["rect"]
            # These regions exclude only the dynamic center, existing CTA and status.
            upper=max(0,int(r["y"]+r["height"]*.35)-2)
            lower=min(h,int(r["y"]+r["height"]*.73)+2)
            edge=int(w*.12)
            for name in ("goal-alignment","custom-intention","processing","results"):
                actual=Image.open(out/f"{w}-{name}.png").convert("RGB")
                for region in ((0,0,w,upper),(0,lower,w,h),(0,upper,edge,lower),(w-edge,upper,w,lower)):
                    assert ImageChops.difference(reference.crop(region),actual.crop(region)).getbbox() is None,(label,name,region)
        qa=page.evaluate("""() => ({
          state:document.querySelector('#am-v2').dataset.state,
          scroll:document.documentElement.scrollHeight>innerHeight+1||document.documentElement.scrollWidth>innerWidth+1,
          board:(()=>{let r=document.querySelector('.am-v2-board').getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}})(),
          cards:[...document.querySelectorAll('.am-v2-card span')].map(x=>x.textContent),
          calls:window.__qa.calls
        })""")
        assert qa["state"]=="5" and len(qa["cards"])==3,(label,qa)
        assert not qa["scroll"],(label,qa["board"])
        board=qa["board"]
        if w<=700 and h>w:
            art_top=board["y"]+board["height"]*214/1536
            art_bottom=board["y"]+board["height"]*1245/1536
            assert abs(art_top-top)<0.1 and abs(art_bottom-(h-bottom))<0.1,(label,"art must match safe area",art_top,art_bottom)
            assert abs(board["x"])<0.1 and abs(board["width"]-w)<0.1,(label,"not full-width",board)
        else:
            assert abs(board["width"]*1536/709-board["height"])<=1.5,(label,"distorted desktop/tablet/landscape source",board)

        assert {k:qa["calls"][0][k] for k in expected}==expected,(label,qa["calls"][0])
        assert qa["calls"][0]["previous_id"]==""
        page.get_by_role("button",name="Regenerate").click()
        page.wait_for_function("window.__qa.calls.length===2")
        page.wait_for_selector('#am-v2[data-state="5"]',timeout=10000)
        second=page.evaluate("window.__qa.calls[1]")
        assert {k:second[k] for k in expected}==expected,(label,second)
        assert second["previous_id"]=="qa-only-1"
        assert not errors,(label,errors)
        if label=="iphone-390":
            page.get_by_role("button",name="Save Set").click()
            page.wait_for_function("window.__qa.saved===1")
            page.get_by_role("button",name="Add to Favorites").click()
            page.wait_for_function("window.__qa.favorites.length===3")
            assert not page.locator("#am-tools").evaluate("(el)=>el.open")
            assert page.evaluate("window.__qa.favorites")==["saved-deck:reality","saved-deck:mantra","saved-deck:standard"]
            page.locator(".am-v2-card").first.click()
            assert page.locator("#am-tools").evaluate("(el)=>el.open")
            page.locator("#am-tools-close").click()
            page.locator(".am-v2-next").click()
            assert page.locator("#am-v2").get_attribute("data-state")=="1"
            first=page.locator('[data-am-v2-question="1"]')
            assert first.locator("[data-am-v2-custom]").input_value()==texts[0]
            first.locator("button[data-am-v2-value]").first.click()
            first.locator("[data-am-v2-custom]").fill("")
            for _ in range(3):page.locator(".am-v2-next").click()
            page.wait_for_function("window.__qa.calls.length===3")
            page.wait_for_selector('#am-v2[data-state="5"]',timeout=10000)
            third=page.evaluate("window.__qa.calls[2]")
            changed={**expected,"feelings":[OPTIONS["feelings"][-1]],"feeling_text":""}
            assert {k:third[k] for k in changed}==changed,third
            assert third["previous_id"]=="qa-only-2"
            assert not errors,errors

        reports.append({"viewport":label,"size":[w,h],"scroll":qa["scroll"],"board":qa["board"],"errors":errors})
        page.close()
    browser.close()
(out/"qa.json").write_text(json.dumps(reports,indent=2))
print("PASS real Chromium five stages x nine sizes, safe-area no scrolling, all 36 options, back/forward retention, exact six-field native generation and regeneration, Vault/Favorites, zero JS errors")
