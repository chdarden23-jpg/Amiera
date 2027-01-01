"""Chromium conversation/UI contract, with explicitly test-only provider responses.
No production member, key, or live Gemini call. Keyboard behavior uses viewport resize."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock,patch
from contextlib import asynccontextmanager
from main import app
import rumination_routes
import mimetypes,os
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(os.environ.get('RUMINATION_SCREENSHOT_DIR','/tmp/rumination-screens'));OUT.mkdir(parents=True,exist_ok=True)
BASE='http://aneira-conversation-contract.test'
@asynccontextmanager
async def fixture_connection(request):
 yield object()
with patch.object(rumination_routes,'database_connection',fixture_connection),patch.object(rumination_routes,'require_member',new_callable=AsyncMock),patch.object(rumination_routes,'GeminiDailyProvider') as provider:
 fixture_reply='LOCAL BROWSER TEST RESPONSE — not live intelligence.\n'+'Test text for long-response layout. '*220
 fixture_reply2='LOCAL FOLLOW-UP TEST RESPONSE — not live intelligence.\n'+'More layout text. '*280
 generate=provider.return_value.generate=AsyncMock(side_effect=[fixture_reply,fixture_reply2])
 api=TestClient(app,cookies={'aneira_session':'fixture-only','aneira_csrf':'fixture-only'})
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE','/usr/bin/chromium'),args=['--no-sandbox'])
  c=b.new_context(viewport={'width':709,'height':1266},device_scale_factor=1,is_mobile=True,has_touch=True)
  page=c.new_page();errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def serve(r):
   path=urlparse(r.request.url).path
   if path=='/api/rumination/reality-check':
    data=r.request.post_data_json;requests.append(data)
    response=api.post(path,json=data,headers={'X-ANEIRA-CSRF':'fixture-only'})
    return r.fulfill(status=response.status_code,content_type='application/json',body=response.content)
   f=ROOT/'rumination_hub'/path.removeprefix('/rumination-hub/')
   if f.is_file():return r.fulfill(body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
   return r.fulfill(status=404)
  page.route(BASE+'/**',serve)
  page.goto(BASE+'/rumination-hub/emotion.html');page.wait_for_selector('#stage.master-ready')
  stage=page.locator('#stage').bounding_box();assert stage=={'x':0,'y':0,'width':709,'height':1266}
  member='  First detailed member message.\n'+'Long context without truncation. '*200+'  '
  page.locator('#thought').fill(member);assert page.locator('#thought').input_value()==member
  page.locator('#submit').click();page.wait_for_function("document.querySelectorAll('#transcript .turn').length===2&&!document.querySelector('#submit').disabled")
  assert page.locator('#transcript .member p').text_content()==member
  assert page.locator('#transcript .assistant p').text_content()==fixture_reply
  assert requests[0]=={'thought':member,'history':[]}
  second='  Follow-up question.\n'+'Additional background. '*180+'  '
  page.locator('#thought').fill(second);page.locator('#submit').click();page.wait_for_function("document.querySelectorAll('#transcript .turn').length===4&&!document.querySelector('#submit').disabled")
  assert requests[1]=={'thought':second,'history':[{'role':'member','text':member},{'role':'assistant','text':fixture_reply}]}
  assert page.locator('#transcript .assistant p').last.text_content()==fixture_reply2
  assert generate.await_args.args[1]==requests[1]
  assert page.locator('#transcript').evaluate('(e)=>e.scrollHeight>e.clientHeight')
  page.locator('#transcript').evaluate('(e)=>e.scrollTop=0');assert page.locator('#transcript').evaluate('(e)=>e.scrollTop')==0
  page.locator('#transcript').evaluate('(e)=>e.scrollTop=e.scrollHeight')
  assert page.evaluate('document.documentElement.scrollHeight===innerHeight && document.documentElement.scrollWidth===innerWidth')
  page.locator('#transcript .assistant').last.evaluate('(e)=>e.parentElement.scrollTop=e.offsetTop-e.parentElement.offsetTop')
  page.screenshot(path=str(OUT/'emotion-conversation-test-709x1266.png'))
  page.set_viewport_size({'width':390,'height':844})
  page.locator('#thought').focus();page.locator('#thought').fill('Keyboard accessibility test.')
  page.set_viewport_size({'width':390,'height':440})
  page.wait_for_function("document.body.classList.contains('keyboard-open')")
  for ident in ['#conversation','#thought','#submit']:
   box=page.locator(ident).bounding_box();assert box['y']>=0 and box['y']+box['height']<=441,(ident,box)
  page.screenshot(path=str(OUT/'emotion-keyboard-simulated.png'))
  page.set_viewport_size({'width':390,'height':844});page.wait_for_function("!document.body.classList.contains('keyboard-open')")
  assert page.locator('#thought').input_value()=='Keyboard accessibility test.'
  assert page.locator('#transcript .turn').count()==4
  assert not errors,errors
  print('PASS: two full long messages and responses, exact history transmitted to isolated API/provider fixture, internal scrolling, no page overflow, keyboard-resize access and draft preservation')
  b.close()
