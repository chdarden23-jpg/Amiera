import {masterPresentation} from './presentation.js';
import {Engine,fmt} from './engine.js';import {connections as c} from './connections.js';
await masterPresentation();
const $=id=>document.getElementById(id),page=document.body.dataset.page,status=t=>$('status').textContent=t;let disposed=false;const audio=new Audio();let generation=0,abort=new AbortController();
function cleanup(){generation++;audio.pause();audio.removeAttribute('src');audio.load();abort.abort()}
window.addEventListener('pagehide',()=>{disposed=true;cleanup()});
if(c.homeURL)document.querySelector('a[aria-label="Home"]').href=c.homeURL;else document.querySelector('a[aria-label="Home"]').addEventListener('click',e=>{e.preventDefault();status('ANEIRA Home connection pending integration.')});
if($('closeResult'))$('closeResult').onclick=()=>{$('result').hidden=true};
if(page==='emotion'){
 const input=$('thought'),submit=$('submit'),transcript=$('transcript'),chamber=$('conversation');
 const history=[];let pending=false,focusHeight=window.innerHeight;
 function appendTurn(role,text){
  const item=document.createElement('article');item.className='turn '+role;
  const label=document.createElement('span');label.className='turn-label';label.textContent=role==='member'?'You':'Emotion vs. Logic';
  const content=document.createElement('p');content.textContent=text;
  item.append(label,content);transcript.append(item);transcript.hidden=false;
  chamber.classList.add('has-conversation');transcript.scrollTop=transcript.scrollHeight;return item;
 }
 function syncKeyboard(){
  const viewport=window.visualViewport;const height=viewport?.height??window.innerHeight;
  const focused=document.activeElement===input;
  const open=focused&&focusHeight-height>100;
  document.body.classList.toggle('keyboard-open',open);
  document.documentElement.style.setProperty('--visible-height',height+'px');
  document.documentElement.style.setProperty('--visible-top',(viewport?.offsetTop??0)+'px');
 }
 input.addEventListener('focus',()=>{focusHeight=window.visualViewport?.height??window.innerHeight;syncKeyboard()});
 input.addEventListener('blur',syncKeyboard);
 window.visualViewport?.addEventListener('resize',syncKeyboard);
 window.visualViewport?.addEventListener('scroll',syncKeyboard);
 window.addEventListener('resize',syncKeyboard);
 submit.addEventListener('pointerdown',event=>{if(document.body.classList.contains('keyboard-open'))event.preventDefault()});
 submit.onclick=async()=>{
  const thought=input.value;if(!thought.trim()){input.focus();return}
  if(pending||disposed)return;
  pending=true;submit.disabled=true;input.readOnly=true;chamber.setAttribute('aria-busy','true');status('Processing…');
  const memberTurn=appendTurn('member',thought);
  try{
   const result=await c.realityCheck({thought,history:history.map(turn=>({...turn})),signal:abort.signal});
   if(disposed)return;
   if(typeof result!=='string'||!result.trim())throw Error('Expected text response');
   history.push({role:'member',text:thought},{role:'assistant',text:result});
   input.value='';appendTurn('assistant',result);status('');
   input.placeholder='Continue the conversation…';
  }catch(error){
   if(!disposed){
    memberTurn.remove();if(!history.length){transcript.hidden=true;chamber.classList.remove('has-conversation')}
    status('Reality Check failed: '+error.message);
   }
  }finally{
   if(!disposed){pending=false;submit.disabled=false;input.readOnly=false;chamber.removeAttribute('aria-busy');syncKeyboard()}
  }
 };
}
if(page==='hypnosis'){let selected=-1;const names=['Quiet the Overthinking','Break the Thought Loop','Release the Trauma Bond','Emotional Reset','Reclaim Your Control'];const render=()=>{$('elapsed').textContent=fmt(audio.currentTime||0);$('total').textContent=Number.isFinite(audio.duration)?fmt(audio.duration):'--:--';$('seek').max=Number.isFinite(audio.duration)?audio.duration:1;$('seek').value=audio.currentTime||0};for(const event of ['timeupdate','durationchange','loadedmetadata','ended','emptied'])audio.addEventListener(event,render);audio.addEventListener('error',()=>{if(audio.getAttribute('src'))status('Audio could not be loaded.')});for(let i=0;i<5;i++)$('session'+i).onclick=async()=>{cleanup();abort=new AbortController();let token=generation;selected=i;for(let j=0;j<5;j++)$('session'+j).setAttribute('aria-pressed',String(i===j));render();if(!c.hypnosisSource){status('Hypnosis audio connection pending integration.');return}try{status('Loading audio…');let src=await c.hypnosisSource(names[i],{signal:abort.signal});if(token!==generation||disposed)return;if(!src){status('Hypnosis audio not configured for this session.');return}audio.src=src;audio.load();status('')}catch(e){if(token===generation)status(e.message)}};$('play').onclick=()=>{if(!audio.getAttribute('src'))return status(selected<0?'Select a session.':'Audio not connected or loading.');audio.play().catch(e=>status(e.message))};$('pause').onclick=()=>audio.pause();$('restart').onclick=()=>{if(audio.getAttribute('src'))audio.currentTime=0};$('stop').onclick=()=>{audio.pause();if(audio.getAttribute('src'))audio.currentTime=0};$('seek').oninput=()=>{if(Number.isFinite(audio.duration))audio.currentTime=Number($('seek').value)};render()}
if(page==='shuffle'){const e=new Engine();let musicReady=false,interval=null;audio.loop=true;function render(){$('word').textContent=e.word.toUpperCase();$('remaining').textContent=fmt(Math.ceil(e.duration-e.elapsed/1000));$('progress').max=e.duration;$('progress').value=e.elapsed/1000;document.querySelectorAll('[data-duration]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.duration===e.duration)))}function halt(){clearInterval(interval);interval=null;audio.pause()}function tick(){e.tick();render();if(e.state==='complete'){halt();if(musicReady)audio.currentTime=0}}async function play(){if(e.state==='running'||disposed)return;let token=++generation;if(musicReady){try{await audio.play()}catch(err){status('Music playback failed: '+err.message);return}if(token!==generation||disposed){if(e.state!=='running')audio.pause();return}}else status('Background music not configured; word session is available.');e.play();render();if(interval===null)interval=setInterval(tick,50)}function stop(){generation++;halt();if(musicReady)audio.currentTime=0;e.reset();render()}$('play').onclick=play;$('pause').onclick=()=>{generation++;e.pause();halt();render()};$('stop').onclick=stop;$('restart').onclick=()=>{stop();play()};$('skip').onclick=()=>{e.skip();render()};document.querySelectorAll('[data-duration]').forEach(b=>b.onclick=()=>{stop();e.duration=+b.dataset.duration;render()});$('category').onchange=()=>{stop()};window.addEventListener('pagehide',halt);render();if(c.shuffleMusicSource){try{const src=await c.shuffleMusicSource({signal:abort.signal});if(src&&!disposed){audio.src=src;audio.load();musicReady=true}}catch(err){if(!disposed)status('Music connection failed: '+err.message)}}if(new URLSearchParams(location.search).has('intro')&&!disposed){const v=$('vault'),t=$('vaultText');v.addEventListener('cancel',ev=>ev.preventDefault());t.textContent='Listen to the music and focus on the screen. As each word appears, picture it in your mind.';v.showModal();const wait=ms=>new Promise(r=>setTimeout(r,ms));await wait(5500);for(let n=3;n>0&&!disposed;n--){t.textContent=n;t.style.fontSize='4rem';t.style.color='#e4c98c';await wait(1000)}if(!disposed){v.close();play()}}}
