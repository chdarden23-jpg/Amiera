"""Browser exercise of the exact GitHub-integrated five-screen art.

The browser engine is synthetic; separately test the real configured Gemini
provider before enabling ANEIRA's production presentation.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import base64, json, os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/"affirmation_machine_ui"/"approved_v2.html").read_text()
CSS=(ROOT/"affirmation_machine_ui"/"approved_v2.css").read_text()
JS=(ROOT/"affirmation_machine_ui"/"approved_v2.js").read_text()
for i in range(1,6):
    encoded=base64.b64encode((ROOT/"source"/"affirmation-machine-v2"/f"{i}.png").read_bytes()).decode("ascii")
    CSS=CSS.replace(f"/static/affirmation-machine-v2/{i}.png",f"data:image/png;base64,{encoded}")
FAKE="""<script>
window.__qa={calls:[],saved:0,tools:[],favorites:[]};
window.fetch=async (url,options)=>{if(url.endsWith('/favorites')){window.__qa.favorites.push(JSON.parse(options.body).card_id);return new Response('{}',{status:200});}throw Error('Unexpected request');};
window.AneiraAffirmationMachine=(()=>{
 const state={feelings:[],needs:[],desired:[]},custom={feelings:'',needs:'',desired:''};
 return {
 catalog(){return {feelings:['Anxious'],needs:['Clarity'],desired:['Focused']};},
 values:k=>state[k],
 toggle(k,v){if(state[k].includes(v))state[k].splice(state[k].indexOf(v),1);else state[k].push(v);},
 custom:k=>custom[k],
 setCustom(k,v){custom[k]=v},
 async generate(){
  window.__qa.calls.push({custom:{...custom}});
  await new Promise(resolve=>setTimeout(resolve,700));
  return {id:'qa-only',cards:[
   {type:'reality',text:'I am capable of making deliberate decisions.'},
   {type:'mantra',text:'I am ready to take the next meaningful step.'},
   {type:'standard',text:'I am making steady and measurable progress.'}
  ]};
 },
 async saveDeck(){window.__qa.saved++;return {id:"saved-deck",cards:[{type:"reality"},{type:"mantra"},{type:"standard"}]};},
 openResults(i){window.__qa.tools.push(i);}
 };
})();
</script>"""
doc=f'<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>{CSS}</style></head><body>{HTML}<dialog id="am-tools"><button id="am-tools-close" type="button">Close</button><h2>Vault</h2></dialog>{FAKE}<script>{JS}</script></body></html>'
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
        assert page.locator("#am-v2").get_attribute("data-state")=="1"
        assert page.locator(".am-v2-moods button").count()==9
        assert page.locator(".am-v2-goals button").count()==7
        assert page.locator("svg").count()==0
        assert page.locator(".am-v2-tools-open,.am-v2-crest").count()==0
        assert not page.locator("#am-tools").evaluate("(el)=>el.open")
        page.get_by_role("button",name="Anxious",exact=True).click()
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-emotional-state.png"))
        page.locator(".am-v2-next").click()
        assert page.locator("#am-v2").get_attribute("data-state")=="2"
        page.get_by_role("button",name="Growth & Transformation").click()
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-goal-alignment.png"))
        page.locator(".am-v2-next").click()
        assert page.locator("#am-v2").get_attribute("data-state")=="3"
        page.locator("#am-v2-input").fill("I will finish my book this year.")
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-custom-intention.png"))
        page.locator(".am-v2-next").click()
        page.wait_for_selector('#am-v2[data-state="4"]',timeout=5000)
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-processing.png"))
        page.wait_for_selector('#am-v2[data-state="5"]',timeout=10000)
        if label in ("iphone-390","iphone-393"):page.screenshot(path=str(out/f"{w}-results.png"))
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

        assert "Anxious" in qa["calls"][0]["custom"]["feelings"],label
        assert "Growth & Transformation" in qa["calls"][0]["custom"]["needs"],label
        assert "finish my book" in qa["calls"][0]["custom"]["needs"],label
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
        reports.append({"viewport":label,"size":[w,h],"scroll":qa["scroll"],"board":qa["board"],"errors":errors})
        page.close()
    browser.close()
(out/"qa.json").write_text(json.dumps(reports,indent=2))
print("PASS real Chromium five stages x nine sizes, safe-area no scrolling, dynamic engine values, result texts, Vault, zero JS errors")
