"""Authenticated isolated app and browser regression; provider outputs are explicit fixtures."""
import os,sys,tempfile,time,threading,json
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
import httpx,uvicorn
from cryptography.fernet import Fernet
from playwright.sync_api import sync_playwright
base='http://127.0.0.1:18766'
screenshots=Path(os.environ.get('ANEIRA_ACHIEVEMENT_SCREENSHOTS','achievement-guided-calendar-screenshots'));screenshots.mkdir(parents=True,exist_ok=True)
tmp=tempfile.TemporaryDirectory(prefix='aneira-achievement-qa-')
os.environ.update(ANEIRA_DB_BACKEND='sqlite',ANEIRA_DATABASE=tmp.name+'/qa.sqlite',ANEIRA_ENCRYPTION_KEY=Fernet.generate_key().decode(),ANEIRA_INSECURE_LOCAL='1',ANEIRA_STRIPE_TEST_ONLY='1')
for key in ('ANEIRA_POSTGRES_DSN','DATABASE_URL','ANEIRA_STRIPE_SECRET_KEY','STRIPE_SECRET_KEY','ANEIRA_ADMIN_EMAIL','ANEIRA_ADMIN_PASSWORD','ANEIRA_DEMO_MODE','ANEIRA_MIGRATION_WRITE_FREEZE','ANEIRA_MIGRATION_MODE','GEMINI_API_KEY','GOOGLE_API_KEY'):
 os.environ.pop(key,None)
import main
mod=sys.modules['aneira_app_membership']
from aneira_aai import structured_drafts
server=uvicorn.Server(uvicorn.Config(main.app,host='127.0.0.1',port=18766,log_level='warning'))
threading.Thread(target=server.run,daemon=True).start()
for i in range(400):
 try:
  if httpx.get(base+'/health',timeout=1,trust_env=False).status_code==200:break
 except httpx.HTTPError:pass
 time.sleep(.1)
else:raise RuntimeError('App startup timeout')
def user(label):
 email=label+'@example.invalid';pw='Local-only-test-85!A'
 mod.storage.register(email,pw);token=mod.storage.login(email,pw);uid=int(mod.storage.identify(token))
 with mod.storage.connect() as db:db.execute('INSERT OR IGNORE INTO aneira_complimentary_memberships(user_id,created_at,granted_by) VALUES(?,?,?)',(uid,time.time(),uid))
 assert mod.membership.access(uid)['active'];return uid,token
uid,token=user('ach-qa');uid2,token2=user('ach-other')
c=httpx.Client(base_url=base,trust_env=False,cookies={'aneira_session':token},headers={'Origin':base})
d=date.today();today=d.isoformat();tomorrow=(d+timedelta(days=1)).isoformat();deadline=(d+timedelta(days=15)).isoformat()
def fixture(system,member_data):
 x=json.loads(member_data);goal=x.get('goal','Synthetic goal')
 if not x.get('answers'):return json.dumps({'status':'questions','questions':[{'id':'success','text':'What specific outcome would demonstrate success?'}]})
 return json.dumps({'status':'proposal','goal_title':goal,'success_criteria':'Verified synthetic outcome','target_date':deadline,'strategy':'Prepare the deliverable and record evidence','milestones':[{'id':'m1','title':'Deliver evidence','due_date':deadline,'depends_on':[],'weight':1,'actions':[{'id':'a1','title':'Record evidence today','depends_on':[],'estimated_minutes':15,'scheduled_date':today,'variants':[]},{'id':'a2','title':'Review results tomorrow','depends_on':['a1'],'estimated_minutes':15,'scheduled_date':tomorrow,'variants':[]}]}],'measurements':[{'name':'Verified outcome','kind':'binary','baseline':0,'target':1,'unit':'status'}],'existing_routine_ids':[],'new_routines':[{'name':'Daily evidence','steps':['Review progress'],'recurrence_rule':'DAILY','start_date':today}],'constraints':[],'resources':[],'barriers':[],'contingencies':[],'tips':[]})
assert len(c.get('/api/achievement/routines/presets').json()['presets'])==20
print('Actual app authenticated, 20 approved presets confirmed',flush=True)
with patch.object(structured_drafts,'gemini_provider',fixture),sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('ANEIRA_TEST_BROWSER_PATH'),args=['--no-sandbox','--disable-dev-shm-usage','--single-process','--disable-gpu'])
 ctx=b.new_context(viewport={'width':390,'height':696},device_scale_factor=1,is_mobile=True,has_touch=True);ctx.add_cookies([{'name':'aneira_session','value':token,'url':base}]);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:print('API',r.status,r.url,flush=True) if '/api/achievement/' in r.url and r.status>=400 else None)
 def wait(q):
  try:page.locator(q).first.wait_for(state='visible',timeout=20000)
  except Exception:
   print('WAIT FAILED',q,'status',page.locator('#page-status').text_content() if page.locator('#page-status').count() else None,'errors',errors,'body',page.locator('body').inner_text()[:1500],flush=True);raise
 def snap(name):page.screenshot(path=str(screenshots/(name+'.png')))
 page.goto(base+'/achievement-center');wait('.ac-question-input')
 assert page.get_by_text('What would you like to achieve?',exact=True).is_visible()
 assert page.locator('.ac-card').count()==0
 for w,h in ((375,812),(390,844),(390,696),(709,1266),(768,1024),(1440,900)):
  page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(80);z=page.evaluate('({w:innerWidth,h:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight})');assert z['sw']==w and z['sh']<=h+1,z
  if (w,h)==(390,844):snap('integrated-intake')
 page.set_viewport_size({'width':390,'height':696})
 initial={x:page.locator(x).bounding_box() for x in ['.achievement-shell','.ac-question-input','.ac-inquiry-question','.ac-inquiry-form button.primary','.ac-context-slot','.ac-foot']}
 page.locator('.ac-question-input').fill('Launch a synthetic storefront');page.get_by_role('button',name='Develop my strategy').click()
 page.get_by_text('What specific outcome would demonstrate success?',exact=True).wait_for(timeout=20000)
 later={x:page.locator(x).bounding_box() for x in initial};assert all(abs(initial[x][k]-later[x][k])<=1 for x in initial for k in initial[x]),(initial,later)
 page.locator('.ac-question-input').fill('Verify 10 synthetic results');page.get_by_role('button',name='Continue developing my plan').click()
 wait('.ac-open-refinement');assert page.locator('#ac-screen-nav').is_hidden();assert c.get('/api/achievement/calendar?local_date='+today).json()['goals']==[]
 page.set_viewport_size({'width':390,'height':844});snap('integrated-plan')
 page.get_by_role('button',name='Refine Your Strategy').click();wait('#ac-finalize');snap('integrated-refinement');assert page.locator('.ac-refine-group').count()==6
 assert page.locator('.ac-refine-options button').count()==10
 assert page.locator('#ac-approval-dock button').is_visible()
 page.get_by_role('button',name='View Report').click();assert page.locator('#ac-finalize').is_hidden();assert page.locator('#ac-approval-dock').is_hidden();page.get_by_role('button',name='Refine Your Strategy').click();wait('#ac-finalize')
 page.get_by_role('button',name='Approve my achievement plan').click()
 page.wait_for_url('**/achievement-center/goals/**',timeout=20000);wait('.ac-goal-hero')
 print('Guided intake, stationary frame, continuous plan and approval browser verified',flush=True)
 gid=page.url.split('/')[-1];assert c.get('/api/achievement/goals/'+gid).status_code==200
 assert httpx.get(base+'/api/achievement/goals/'+gid,cookies={'aneira_session':token2},trust_env=False).status_code==404
 snap('integrated-workspace');assert page.locator('.ac-goal-hero').is_visible();assert page.locator('.ac-next-action').is_visible()
 page.goto(base+'/daily-routines');wait('#ar-date-strip button');wait('#ar-calendar-routines details')
 for w,h in ((375,812),(390,844),(390,696),(709,1266),(768,1024),(1440,900)):
  page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(80);z=page.evaluate('({w:innerWidth,h:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight})');assert z['sw']==w and z['sh']<=h+2,z
 page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(150)
 page.locator('#ar-history-open').click();wait('#ar-history-details[open]');page.locator('#ar-history-details .ar-close').click();assert not page.locator('#ar-history-details').is_visible()
 print('Daily route',page.url, 'errors',errors,flush=True)
 page.locator('#ar-date').fill(tomorrow);page.locator('#ar-date').dispatch_event('change');page.get_by_text('Review results tomorrow',exact=True).wait_for(timeout=20000)
 assert page.get_by_text('Record evidence today',exact=True).count()==0
 page.locator('#ar-today-btn').click();page.get_by_text('Record evidence today',exact=True).wait_for(timeout=20000)
 assert page.locator('#ar-list-slot').bounding_box()['height']>100,page.locator('#ar-list-slot').bounding_box();snap('integrated-calendar')
 page.get_by_label('Progress for Record evidence today').select_option('100')
 for i in range(100):
  r=c.get('/api/achievement/goals/'+gid).json()
  if r['milestones'][0]['actions'][0]['done']:break
  page.wait_for_timeout(100)
 else:raise AssertionError('goal completion did not persist')
 page.locator('#ar-templates-open').click();wait('#ar-template-dialog[open]')
 assert page.locator('#aneira-preset-select option').count()>=20
 page.locator('#aneira-preset-select').select_option(index=1);wait('#aneira-preset-dialog[open]');snap('integrated-template');print('Preset button colors',page.locator('#aneira-preset-dialog button[type=button]').first.evaluate('(e)=>({color:getComputedStyle(e).color,background:getComputedStyle(e).backgroundImage})'),flush=True)
 print('Calendar dates, real action completion, existing template picker verified; errors:',errors,flush=True)
 assert not errors
 b.close()
server.should_exit=True
