"""Mobile touch acceptance of every native Daily Check-In choice and action."""
import argparse,os,sys,tempfile,threading,time,json,hashlib
from pathlib import Path
import httpx,uvicorn
from cryptography.fernet import Fernet
from playwright.sync_api import sync_playwright,expect

def run():
    args=argparse.ArgumentParser()
    args.add_argument('--engine',choices=('chromium','webkit'),required=True)
    args.add_argument('--out',type=Path,required=True)
    a=args.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory() as td:
        os.environ.update(ANEIRA_DB_BACKEND='sqlite',ANEIRA_DATABASE=td+'/qa.sqlite',
            ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL='1')
        import main
        storage=sys.modules['aneira_app_membership'].storage
        url='http://127.0.0.1:18644'
        server=uvicorn.Server(uvicorn.Config(main.app,host='127.0.0.1',port=18644,log_level='warning'))
        threading.Thread(target=server.run,daemon=True).start()
        for _ in range(200):
            try:
                if httpx.get(url+'/health',timeout=1,trust_env=False).status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(.1)
        else:raise AssertionError('App not running')
        with sync_playwright() as p:
            browser=getattr(p,a.engine).launch(headless=True)
            for theme in ('amethyst','botanical','charcoal'):
                for w,h in [(390,696),(375,669),(430,730)]:
                    email=f'{theme}-{w}@example.invalid';pw='isolated-visual-qa-2917'
                    storage.register(email,pw);token=storage.login(email,pw);uid=int(storage.identify(token))
                    with storage.connect() as db:
                        db.execute('INSERT INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)',(uid,time.time(),uid))
                    storage.save(uid,'member_account_profile','global_theme',{'theme':theme})
                    context=browser.new_context(user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1',viewport={'width':w,'height':h},screen={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True)
                    context.add_cookies([{'name':'aneira_session','value':token,'url':url}])
                    page=context.new_page()
                    page.goto(url+'/dashboard/daily-check-in',wait_until='networkidle')
                    page.wait_for_function("document.documentElement.dataset.anReady==='1'")
                    def tap(locator):
                        locator.wait_for(state="visible")
                        box=locator.bounding_box()
                        assert box and box['width']>0 and box['height']>0,box
                        x=box['x']+box['width']/2;y=box['y']+box['height']/2
                        assert locator.evaluate("(e,p)=>{const hit=document.elementFromPoint(p.x,p.y);return !!hit&&(hit===e||e.contains(hit))}",{"x":x,"y":y}),locator.get_attribute("aria-label") or locator.inner_text()
                        page.touchscreen.tap(x,y)
                    def choices(selector,expected,main=False):
                        loc=page.locator(selector);expect(loc).to_have_count(expected)
                        for i in range(expected):
                            b=loc.nth(i)
                            expect(b).to_have_attribute('aria-pressed','false')
                            before=b.evaluate("(e)=>{const s=getComputedStyle(e);return [s.backgroundColor,s.backgroundImage,s.boxShadow,s.color]}")
                            tap(b);expect(b).to_have_attribute('aria-pressed','true')
                            after=b.evaluate("(e)=>{const s=getComputedStyle(e);return [s.backgroundColor,s.backgroundImage,s.boxShadow,s.color]}")
                            assert before!=after,(selector,i,b.inner_text(),before,after)
                            if main:assert after[2]!='none' and after[0] not in ('rgba(0, 0, 0, 0)','transparent'),(selector,i,b.inner_text(),after)
                            tap(b);expect(b).to_have_attribute('aria-pressed','false')
                    choices('#dc-locked button[data-feeling]',10,True)
                    choices('#dc-locked button[data-focus]',7,True)
                    tap(page.locator('.feelings-open'));expect(page.locator('#feelings-dialog')).to_be_visible()
                    choices('#feelings-dialog button[data-feeling]',23)
                    tap(page.locator('#feelings-dialog .choice-done'));expect(page.locator('#feelings-dialog')).not_to_be_visible()
                    tap(page.locator('.feelings-open'));tap(page.locator('#feelings-dialog .close-feelings'));expect(page.locator('#feelings-dialog')).not_to_be_visible()
                    tap(page.locator('.focus-open'));expect(page.locator('#focus-dialog')).to_be_visible()
                    choices('#focus-dialog button[data-focus]',8)
                    tap(page.locator('#focus-dialog .choice-done'));expect(page.locator('#focus-dialog')).not_to_be_visible()
                    tap(page.locator('.focus-open'));tap(page.locator('#focus-dialog .close-focus'));expect(page.locator('#focus-dialog')).not_to_be_visible()
                    for selector in ['#dc-locked [data-feeling="Happy"]','#dc-locked [data-feeling="Calm"]','#dc-locked [data-focus="Work"]','#dc-locked [data-focus="Health"]']:
                        tap(page.locator(selector));expect(page.locator(selector)).to_have_attribute('aria-pressed','true')
                    page.screenshot(path=str(a.out/f'{a.engine}-{theme}-{w}-selected.png'))
                    for key,value in [('energy',9),('stress',2),('clarity',6),('physical',8)]:
                        page.locator('#'+key).fill(str(value));expect(page.locator('#'+key+'-out')).to_have_text(str(value)+'/10')
                    page.locator('#sleep-hours').fill('8')
                    page.locator('#sleep-quality').select_option('Excellent')
                    page.locator('#other-feeling').fill('Ready')
                    page.locator('#custom-focus').fill('Review my priorities')
                    page.locator('#reflection').fill('A cup of tea')
                    with page.expect_response(lambda r:r.url.endswith('/api/private-dashboard/universal-checkin') and r.request.method=='POST') as saved:
                        tap(page.locator('#submit'))
                    assert saved.value.ok,saved.value.status
                    sent=saved.value.request.post_data_json
                    assert sent['feelings']==['Happy','Calm'] and sent['focus']==['Work','Health'],sent
                    answer=saved.value.json();assert answer.get('grounding_affirmation') and answer.get('daily_mirror')
                    expect(page.locator('#result')).to_be_visible()
                    tap(page.locator('#close-result'));expect(page.locator('#result')).not_to_be_visible()
                    page.reload(wait_until='networkidle')
                    for selector in ['#dc-locked [data-feeling="Happy"]','#dc-locked [data-feeling="Calm"]','#dc-locked [data-focus="Work"]','#dc-locked [data-focus="Health"]']:
                        expect(page.locator(selector)).to_have_attribute('aria-pressed','true')
                    tap(page.locator('#patterns'));page.wait_for_url('**/dashboard/check-in-patterns')
                    context.close()
                    print(f'PASS {theme} {w}x{h}: 48 choices, both dialogs, save, persistence and patterns',flush=True)
            browser.close();server.should_exit=True
        print('PASS all 9 mobile theme/viewport combinations')
if __name__=='__main__':run()
