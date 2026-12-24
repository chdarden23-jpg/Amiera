import { RuminationAudioEngine } from './1_web_audio_engine.js';
import { RuminationSessionController, DURATION_PRESETS } from './2_session_state_machine.js';
const el = Object.fromEntries(Object.entries({profile:'profileSelect',duration:'durationSelect',phase:'phaseLabel',cue:'cueText',time:'timeDisplay',beat:'beatDisplay',fill:'progressFill',start:'startBtn',pause:'pauseBtn',interrupt:'interruptBtn',stop:'stopBtn',volume:'volume'}).map(([k,v])=>[k,document.getElementById(v)]));
const fmt = s => String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');
const engine = new RuminationAudioEngine({profile:el.profile.value});
let busy = false;
const controller = new RuminationSessionController(engine,{
 onTick:({elapsedSec,totalSec,beatHz})=>{el.time.textContent=fmt(elapsedSec)+' / '+fmt(totalSec);el.beat.textContent='Beat: '+beatHz.toFixed(2)+' Hz';el.fill.style.width=(elapsedSec/totalSec*100)+'%';},
 onPhaseChange:p=>{el.phase.textContent=({INTERRUPT:'INTERRUPTION',CAPTURE_INDUCE:'HYPNOTIC INDUCTION',REDIRECT:'POSITIVE REDIRECTION'})[p.id] || p.id;},
 onCue:()=>{el.cue.textContent='Listen to the spoken guidance.';},
 onComplete:summary=>{el.phase.textContent='COMPLETE';el.cue.textContent=summary.saved?'Session complete.':'Session complete. History could not be saved.';el.fill.style.width='100%';el.time.textContent=fmt(summary.durationSec)+' / '+fmt(summary.durationSec);setRunningUI(false);},
});
function setRunningUI(running){
 el.start.disabled=running;el.duration.disabled=running;
 el.pause.disabled=!running;el.interrupt.disabled=!running;el.stop.disabled=!running;
 if(!running)el.pause.textContent='Pause';
}
el.profile.addEventListener('change',async()=>{el.profile.disabled=true;try{await engine.setProfile(el.profile.value);}finally{el.profile.disabled=false;}});
el.volume.addEventListener('input',()=>engine.setMasterGain(Number(el.volume.value)/100));
el.duration.addEventListener('change',()=>{el.time.textContent='00:00 / '+fmt(DURATION_PRESETS[el.duration.value].totalSec);});
el.start.addEventListener('click',async()=>{
 if(busy)return;busy=true;el.start.disabled=true;el.duration.disabled=true;
 try{await engine.unlock();await controller.prepare(el.duration.value);await controller.start();setRunningUI(true);}
 catch(error){await controller.stop();el.cue.textContent='Audio could not start. Press Start to retry.';setRunningUI(false);}
 finally{busy=false;}
});
el.pause.addEventListener('click',async()=>{
 if(busy)return;busy=true;
 try{if(controller.isPaused){await controller.resume();el.pause.textContent='Pause';el.interrupt.disabled=false;}
 else{await controller.pause();el.pause.textContent='Resume';el.interrupt.disabled=true;}}
 finally{busy=false;}
});
el.interrupt.addEventListener('click',()=>engine.triggerInterrupt('dropout'));
el.stop.addEventListener('click',async()=>{
 if(busy)return;busy=true;setRunningUI(false);el.start.disabled=true;
 try{await controller.stop();el.phase.textContent='READY';el.cue.textContent='Session stopped.';el.fill.style.width='0%';el.time.textContent='00:00 / '+fmt(DURATION_PRESETS[el.duration.value].totalSec);el.beat.textContent='Beat: 10.00 Hz';}
 finally{setRunningUI(false);busy=false;}
});
window.addEventListener('pagehide',()=>{controller.stop().then(()=>engine.dispose());});
