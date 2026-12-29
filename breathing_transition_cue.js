// Fixed-pitch transition ding taken from ANEIRA's existing public golden_lotus.js.
// Preserve the original sine tone, frequency, envelope, duration and filter.
// Route through the member's existing cue bus; never enable the swept phase pads.
const TRANSITION_CUE_KEY='aneira_breath_transition_ding';
let transitionCueEnabled=true;
try { transitionCueEnabled=localStorage.getItem(TRANSITION_CUE_KEY)!=='off'; } catch (_) {}
function setTransitionCue(enabled){
 transitionCueEnabled=Boolean(enabled);
 try{localStorage.setItem(TRANSITION_CUE_KEY,transitionCueEnabled?'on':'off')}catch(_){}
}
function playTransitionCue(phase,engine=audio){
 if(!transitionCueEnabled||!engine.ctx||engine.isMuted||!engine.isRunning||!engine.cueBus)return;
 if(phase!=='inhale'&&phase!=='exhale')return;
 const a=engine.ctx,at=a.currentTime+.02,dur=.95,volume=.032,freq=phase==='inhale'?783.99:587.33;
 const osc=a.createOscillator(),env=a.createGain(),filter=a.createBiquadFilter();
 osc.type='sine';osc.frequency.setValueAtTime(freq,at);
 filter.type='lowpass';filter.frequency.value=1800;
 env.gain.setValueAtTime(.0001,at);
 env.gain.exponentialRampToValueAtTime(Math.max(.0002,volume),at+.13);
 env.gain.exponentialRampToValueAtTime(.0001,at+dur);
 osc.connect(filter);filter.connect(env);env.connect(engine.cueBus);
 // Participate in the existing stopCues lifecycle for pause, mute, and finish.
 const record={env,nodes:[osc]};
 engine.activeCues.add(record);
 osc.onended=()=>{engine.activeCues.delete(record);for(const n of [osc,filter,env]){try{n.disconnect()}catch(_){}}};
 osc.start(at);osc.stop(at+dur+.03);
}
