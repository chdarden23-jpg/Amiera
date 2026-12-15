from pathlib import Path
def once(s,a,b):
 n=s.count(a)
 if n!=1: raise RuntimeError(f"ANEIRA brand/voice repair anchor {n}: {a[:80]}")
 return s.replace(a,b,1)
def install_brand_voice_repair(stage):
 root=Path(stage)/"aneira_golden_vault"
 p=root/"templates"/"base.html";s=p.read_text()
 s=once(s,'<span class="brand-mark">✧</span> ANEIRA','<span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 70 44" width="42" height="32" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round"><path d="M35 37C22 27 26 15 35 3c9 12 13 24 0 34Z"/><path d="M35 37C17 32 13 19 17 11c12 2 21 11 18 26ZM35 37c18-5 22-18 18-26-12 2-21 11-18 26Z"/><path d="M35 38C17 42 6 34 4 25c16-1 28 3 31 13Zm0 0c18 4 29-4 31-13-16-1-28 3-31 13Z"/><path d="M12 41c12 3 34 3 46 0"/></svg></span> ANEIRA')
 p.write_text(s)
 p=root/"static"/"hub.js";s=p.read_text()
 anchor="let brain=new window.AneiraChamberAudio();"
 inject="""let prefetched=null,prefetchPromise=null;
function prefetchObjects(){
 const duration=minutes;
 const task=fetch('/api/rumination/objects?duration='+duration,{credentials:'same-origin',headers:{Accept:'application/json'}})
 .then(async response=>{if(!response.ok)throw Error('Sequence unavailable');return response.json()})
 .then(data=>{if(duration===minutes&&Array.isArray(data.objects)&&data.objects.length===duration*20){prefetched={minutes:duration,objects:data.objects};return prefetched}return null})
 .catch(()=>null);
 prefetchPromise=task;return task;
}
prefetchObjects();
"""
 s=once(s,anchor,anchor+"\n"+inject)
 a=s.index('async function initialize(){');b=s.index("$('vaultStart').addEventListener('click',initialize);",a)
 s=s[:a]+"""async function initialize(){
 if(running)return;
 const b=$('vaultStart'),token=++launchToken;
 const controller=new AbortController();launchAbort=controller;
 busy(b,true);note('Preparing the interruption sequence.');
 try{
   const cached=prefetched?.minutes===minutes?prefetched:null;
   // iOS Safari requires first utterance during direct button click.
   if(cached){words=cached.objects;brain.speak(words[0]);}
   const audioReady=brain.initialize();
   let result=cached;
   if(!result){
     const timer=setTimeout(()=>controller.abort(),10000);
     let response;
     try{response=await fetch('/api/rumination/objects?duration='+minutes,{credentials:'same-origin',headers:{Accept:'application/json'},signal:controller.signal})}
     finally{clearTimeout(timer)}
     if(token!==launchToken)return;
     result=await response.json().catch(()=>({}));
     if(!response.ok)throw Error(typeof result.detail==='string'?result.detail:'The interruption sequence could not load.');
   }
   if(!Array.isArray(result.objects)||result.objects.length!==minutes*20)throw Error('The interruption sequence is incomplete.');
   await audioReady;
   if(token!==launchToken)return;
   words=result.objects;elapsed=0;activeIndex=cached?0:-1;completed=false;
   $('vaultCompletion').hidden=true;$('vaultWord').textContent=cached?words[0]:'INITIALIZING';
   started=performance.now();enterRunning();frame=requestAnimationFrame(frameLoop);note('');
   prefetched=null;prefetchObjects();
 }catch(e){
   if(token!==launchToken)return;
   note(e.name==='AbortError'?'Connection timed out. Select INITIALIZE VAULT to retry.':e.message);
   $('vaultStart').disabled=false;
 }finally{if(token===launchToken){launchAbort=null;busy(b,false);if(running)b.disabled=true}}
}
"""+s[b:]
 s=once(s,"minutes=Number(button.dataset.minutes);document.querySelectorAll('[data-minutes]')","minutes=Number(button.dataset.minutes);prefetched=null;prefetchObjects();document.querySelectorAll('[data-minutes]')")
 s=once(s,"try{$('briefing').hidden=true;note('');$('vaultStart').focus()}","try{$('briefing').hidden=true;note('');$('vaultStart').focus();prefetchObjects()}")
 p.write_text(s)
 p=root/"static"/"audio.js";s=p.read_text()
 s=once(s,"const preferred=voices.find(v=>v.lang.startsWith('en')&&/compact|samantha|default|english/i.test(v.name))||voices.find(v=>v.lang.startsWith('en'));","const preferred=voices.find(v=>v.lang.startsWith('en')&&/compact|robot|synth|fred/i.test(v.name))||voices.find(v=>v.lang.startsWith('en')&&v.localService)||voices.find(v=>v.lang.startsWith('en'));")
 s=once(s,"window.speechSynthesis.speak(msg);","msg.onerror=(event)=>{if(event.error!=='interrupted'&&event.error!=='canceled'){const el=document.getElementById('status');if(el)el.textContent='Speech playback unavailable: check Safari audio permissions and device volume.'}};\n    window.speechSynthesis.speak(msg);\n    if(window.speechSynthesis.paused)window.speechSynthesis.resume();")
 p.write_text(s)
 p=root/"static"/"vault.css";s=p.read_text()+"""
/* ANEIRA member-sign-in design: dark aubergine, cream serif, rounded gold controls. */
:root{--black:#190820;--plum:#291032;--gold:#e6b962;--ivory:#fff6ec;--muted:#e5d8e2;--line:rgba(225,175,104,.35);--card:#291034}
body{background:radial-gradient(ellipse at 50% 0,#391542 0,#1b0926 52%,#17071e 100%);color:#fff6ef}
.topbar{background:#250d30;border-bottom:1px solid #b98a60}.brand{font-family:Georgia,serif;font-weight:400;letter-spacing:.19em;color:#fff8f0;display:inline-flex;align-items:center;gap:12px}.brand-mark{color:#d5a95f;display:inline-flex;align-items:center;line-height:1}
h1,h2,h3{font-family:Georgia,serif;font-weight:400;color:#fff5ed}
.gold-button{background:linear-gradient(180deg,#ffe3a0,#edbf66 65%,#dda648);border:1px solid #f9d998;color:#261126;border-radius:18px;box-shadow:inset 0 2px #fff7d188,0 8px 22px #0003;font-size:13px;letter-spacing:.02em}
.outline-button{border-radius:18px;background:#29112f;border:1px solid #c69a6a;color:#fff1e6}.text-button{color:#fff0e1}
.briefing{background:linear-gradient(150deg,#2d1137,#1b0925);border:1px solid #d6a86b;border-radius:28px;box-shadow:0 18px 70px #0009;padding:clamp(18px,3vw,32px)}
.briefing h2{color:#fff6ed;font-weight:400}.briefing h3{color:#f1d0a0}.briefing-instruction{border-radius:21px;background:#34163e;color:#fff7ef;font-weight:500}.notice-row{background:#301338;border:1px solid #7e5871;border-left:2px solid #c79c69;border-radius:18px}.notice-row strong{color:#f9dfb6}
.tabs{border-radius:25px;background:#27102e;border:1px solid #b68d6a}.tab{border-radius:20px}.tab.active{background:#3a1945;border:1px solid #d5ab72;color:#fff5e7}
.step-page,.analysis-card{border-radius:25px;background:#28112f;border:1px solid #b88b69}.duration button{border-radius:100px;background:#2e1438}.duration .selected{background:#583050;border-color:#e2b56d}
@media(max-width:640px){.brand{gap:6px;letter-spacing:.11em}.brand-mark svg{width:34px;height:27px}.briefing{border-radius:22px}}
"""
 p.write_text(s)
