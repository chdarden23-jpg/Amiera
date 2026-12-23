"""End-to-end browser acceptance of native Check-In and artwork-backed tool shortcuts."""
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
                for w,h in [(709,1265),(390,696),(375,669)]:
                    email=f'{theme}-{w}@example.invalid';pw='isolated-visual-qa-2917'
                    storage.register(email,pw);token=storage.login(email,pw);uid=int(storage.identify(token))
                    with storage.connect() as db:
                        db.execute('INSERT INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)',(uid,time.time(),uid))
                    storage.save(uid,'member_account_profile','global_theme',{'theme':theme})
                    context=browser.new_context(viewport={'width':w,'height':h},screen={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True)
                    context.add_cookies([{'name':'aneira_session','value':token,'url':url}])
                    # Explicitly reproduce a tap before the favorite GET completes.
                    context.add_init_script('''(()=>{const nativeFetch=window.fetch;window.fetch=(input,opts)=>{if(location.pathname==='/dashboard/all-tools'&&String(input).includes('/api/private-dashboard/home-shortcuts')&&(!opts?.method||opts.method==='GET'))return new Promise(resolve=>setTimeout(resolve,900)).then(()=>nativeFetch(input,opts));return nativeFetch(input,opts)}})()''')
                    page=context.new_page()
                    def fit(selector):
                        page.wait_for_function(f"document.documentElement.dataset.anReady==='1' && !!document.querySelector('{selector}')")
                        facts=page.evaluate("""selector=>{const e=document.querySelector(selector),b=e.getBoundingClientRect(),header=document.querySelector('#an-universal-header').getBoundingClientRect(),footer=document.querySelector('#an-universal-footer').getBoundingClientRect();return {y:b.y,end:b.bottom,x:b.x,width:b.width,height:b.height,top:header.bottom,bottom:footer.top,vw:visualViewport.width,headerTop:header.top,footerBottom:footer.bottom,vh:visualViewport.height,rootColor:getComputedStyle(document.documentElement).backgroundColor,bodyColor:getComputedStyle(document.body).backgroundColor,themeMeta:document.querySelector('meta[name=theme-color]').content}}""",selector)
                        assert abs(facts['headerTop'])<=2,facts
                        assert 'viewport-fit=auto' in page.locator('meta[name=viewport]').get_attribute('content')
                        assert abs(facts['footerBottom']-facts['vh'])<=2,facts
                        expected={'amethyst':('rgb(33, 11, 53)','#210B35'),'botanical':('rgb(16, 45, 39)','#102D27'),'charcoal':('rgb(38, 38, 42)','#26262A')}[theme]
                        assert facts['rootColor']==expected[0] and facts['bodyColor']==expected[0],facts
                        assert facts['themeMeta'].upper()==('#210B35' if theme=='amethyst' else expected[1]),facts
                        assert facts['y']>=facts['top']-2 and facts['end']<=facts['bottom']+2,facts
                        assert abs((facts['y']+facts['end'])/2-(facts['bottom']+facts['top'])/2)<=2,facts
                        assert abs(facts['width']/facts['height']-(963 if selector=='#feelings-dialog' else 961)/1536)<.003,facts
                        assert abs(facts['x']+facts['width']/2-facts['vw']/2)<2,facts
                    prefix=f'{a.engine}-{theme}-{w}'
                    page.goto(url+'/dashboard/daily-check-in',wait_until='networkidle');fit('#dc-locked')
                    page.screenshot(path=str(a.out/(prefix+'-checkin.png')))
                    page.locator('[data-feeling="Happy"]').click()
                    page.locator('.feelings-open').click();expect(page.locator('#feelings-dialog')).to_be_visible();fit('#feelings-dialog')
                    page.locator('#feelings-dialog [data-feeling="Proud"]').click()
                    expect(page.locator('#feelings-dialog [data-feeling="Proud"]')).to_have_attribute('aria-pressed','true')
                    page.screenshot(path=str(a.out/(prefix+'-feelings.png')))
                    page.locator('#feelings-dialog .choice-done').click()
                    page.locator('[data-focus="Work"]').click()
                    for key,value in [('energy',9),('stress',2),('clarity',6),('physical',8)]:
                        page.locator('#'+key).fill(str(value));expect(page.locator('#'+key+'-out')).to_have_text(str(value)+'/10')
                        assert page.locator('#'+key+'-out').evaluate("(e)=>getComputedStyle(e).backgroundImage")!='none'
                    page.locator('#sleep-hours').fill('8')
                    page.locator('#sleep-quality').select_option('Excellent')
                    page.locator('#other-feeling').fill('Ready')
                    page.locator('#custom-focus').fill('Review my priorities')
                    page.locator('#reflection').fill('A cup of tea')
                    with page.expect_response(lambda r:r.url.endswith('/api/private-dashboard/universal-checkin') and r.request.method=='POST') as saved:
                        page.locator('#submit').click()
                    assert saved.value.ok,saved.value.status
                    answer=saved.value.json();assert answer.get('grounding_affirmation') and answer.get('daily_mirror')
                    expect(page.locator('#result')).to_be_visible()
                    page.goto(url+'/dashboard/',wait_until='networkidle')
                    expect(page.locator('#am-affirmation')).to_have_text(answer['grounding_affirmation'])
                    page.get_by_role('button',name='Choose favorite tool 1').click()
                    expect(page.locator('#ot-instructions')).to_be_visible()
                    expect(page.locator('#ot-message')).to_have_text('Choose a tool to add to My Tools.')
                    page.locator('[data-tool="breathing"]').click();page.wait_for_url('**/dashboard/')
                    expect(page.get_by_role('button',name='Breathing Bubble')).to_be_visible()
                    page.reload(wait_until='networkidle');expect(page.get_by_role('button',name='Breathing Bubble')).to_be_visible()
                    page.get_by_role('button',name='Change favorite tool 1').click();page.locator('#ot-remove').click()
                    page.wait_for_url('**/dashboard/');expect(page.get_by_role('button',name='Choose favorite tool 1')).to_be_visible()
                    page.get_by_role('button',name='All Tools').click();page.wait_for_url('**/dashboard/all-tools');fit('#ot-stage')
                    expect(page.locator('.ot-hit')).to_have_count(18)
                    page.screenshot(path=str(a.out/(prefix+'-all-tools.png')))
                    page.locator('[data-tool="shuffle"]').click();expect(page.locator('#briefing')).to_be_visible()
                    context.close()
            browser.close();server.should_exit=True
        print('PASS all nine Check-In, More Feelings and All Tools combinations, native Check-In result and favorite persistence')
if __name__=='__main__':run()
