"""Authenticated isolated browser acceptance for the owner homepage (no production data)."""
import argparse,os,sys,tempfile,threading,time,json,hashlib
from pathlib import Path
import httpx,uvicorn
from cryptography.fernet import Fernet
from playwright.sync_api import sync_playwright,expect

def run():
    arg=argparse.ArgumentParser()
    arg.add_argument('--engine',choices=('chromium','webkit'),default='webkit')
    arg.add_argument('--out',type=Path,required=True)
    args=arg.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
    with tempfile.TemporaryDirectory() as td:
        os.environ.update(ANEIRA_DB_BACKEND='sqlite',ANEIRA_DATABASE=td+'/qa.sqlite',
            ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL='1')
        import main
        from aneira_owner_home import MASTER_HASH
        storage=sys.modules['aneira_app_membership'].storage
        url='http://127.0.0.1:18643'
        server=uvicorn.Server(uvicorn.Config(main.app,host='127.0.0.1',port=18643,log_level='warning'))
        threading.Thread(target=server.run,daemon=True).start()
        for _ in range(200):
            try:
                if httpx.get(url+'/health',timeout=1,trust_env=False).status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(.1)
        else:raise AssertionError('App not running')
        email='owner-visual-qa@example.invalid';pw='isolated-visual-qa-2917';storage.register(email,pw)
        token=storage.login(email,pw);uid=int(storage.identify(token))
        with storage.connect() as db:
            db.execute('INSERT INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)',(uid,time.time(),uid))
        with httpx.Client(base_url=url,cookies={'aneira_session':token},headers={'Origin':url},trust_env=False) as c:
            r=c.post('/api/private-dashboard/universal-checkin',json={'timezone_offset':0,'feelings':['Calm','Focused'],'focus':['Work'],'energy':8,'stress':3,'clarity':8,'physical':7,'sleep_hours':7.5,'sleep_quality':'Good','reflection':'having tea','custom_focus':'finishing my artwork'})
            r.raise_for_status();expected=r.json()['grounding_affirmation']
            assert hashlib.sha256(c.get('/static/member-home/owner-home/amethyst.jpg').content).hexdigest()==MASTER_HASH
        with sync_playwright() as p:
            browser=getattr(p,args.engine).launch(headless=True)
            evidence=[]
            for theme in ('amethyst','botanical','charcoal'):
                storage.save(uid,'member_account_profile','global_theme',{'theme':theme})
                for w,h,screen_h in [(709,1265,1265),(390,696,696),(375,669,669),(709,1265,1536),(390,696,845),(360,600,800),(430,730,932)]:
                    context=browser.new_context(viewport={'width':w,'height':h},screen={'width':w,'height':screen_h},device_scale_factor=1,is_mobile=True,has_touch=True,user_agent=('Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148' if screen_h==h else 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1'))
                    context.add_cookies([{'name':'aneira_session','value':token,'url':url}])
                    page=context.new_page();errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
                    page.goto(url+'/dashboard/',wait_until='networkidle')
                    expect(page.locator('.mh-owner-home')).to_be_visible()
                    expect(page.locator('#am-affirmation')).to_have_text(expected,timeout=10000)
                    expect(page.locator('#am-checkin-streak-count')).to_have_text('1',timeout=10000)
                    page.wait_for_function("document.querySelector('.oh-art').complete && document.querySelector('.oh-art').naturalWidth===864")
                    facts=page.evaluate("""()=>{const b=document.querySelector('.mh-owner-home').getBoundingClientRect(),a=document.querySelector('#am-affirmation'),s=getComputedStyle(a),p=a.parentElement.getBoundingClientRect(),t=a.getBoundingClientRect(),range=document.createRange();range.selectNodeContents(a);const glyph=range.getBoundingClientRect();return {width:b.width,height:b.height,x:b.x,y:b.y,vw:visualViewport.width,vh:visualViewport.height,color:s.color,background:s.backgroundColor,border:s.borderTopWidth,shadow:s.boxShadow,font:s.fontSize,labelFont:getComputedStyle(document.querySelector(".oh-affirmation-label")).fontSize,textHeight:t.height,boxHeight:p.height,scrollHeight:a.scrollHeight,clientHeight:a.clientHeight,glyphTop:glyph.top,glyphBottom:glyph.bottom,boxTop:p.top,boxBottom:p.bottom,src:document.querySelector('.oh-art').src,header:!!document.querySelector('#an-universal-header'),footer:!!document.querySelector('#an-universal-footer')};}""")
                    page.screenshot(path=str(args.out/f'{args.engine}-{theme}-{w}x{h}-screen{screen_h}.png'))
                    # The actual available VisualViewport, regardless of UA or reported screen size.
                    assert abs(facts['x']+facts['width']/2-facts['vw']/2)<=2,facts
                    assert abs(facts['y']+facts['height']/2-facts['vh']/2)<=2,facts
                    assert facts['y']>=-1 and facts['y']+facts['height']<=h+1,facts
                    assert abs(facts['width']/facts['height']-864/1536)<.002,facts
                    assert "viewport-fit=auto" in page.locator("meta[name=viewport]").get_attribute("content")
                    root_color=page.locator("html").evaluate("(el)=>getComputedStyle(el).backgroundColor")
                    assert root_color == {'amethyst':'rgb(33, 11, 53)','botanical':'rgb(16, 45, 39)','charcoal':'rgb(38, 38, 42)'}[theme],root_color
                    assert facts['background']=='rgba(0, 0, 0, 0)' and facts['border']=='0px' and facts['shadow']=='none',facts
                    assert float(facts['font'][:-2])>float(facts['labelFont'][:-2]),facts
                    assert facts['textHeight']<=facts['boxHeight']+1 and facts['glyphTop']>=facts['boxTop']-1 and facts['glyphBottom']<=facts['boxBottom']+1,facts
                    assert not facts['header'] and not facts['footer'] and facts['src'].endswith(theme+'.jpg'),facts
                    assert not errors,errors
                    evidence.append({'theme':theme,'size':[w,h],**facts})
                    context.close()
            browser.close()
            (args.out/'metrics.json').write_text(json.dumps(evidence,indent=2))
        server.should_exit=True
        print('PASS authenticated browser visual geometry, exact source, transparent live affirmation, live streak, all three themes')

if __name__=='__main__':run()
