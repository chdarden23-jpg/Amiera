// For narrated Sleep sessions ONLY. Standalone SleepAudioEngine remains unmodified.
const spokenGainDefaults={voice:.9,background:.30,recordedBedScale:.4};
const mixClamp=(x)=>Math.max(0,Math.min(1,Number(x)||0));
class SpokenEnvironmentEngine extends window.SleepAudioEngine {
 constructor(options={}){super(options);this.narratedBedLevel=spokenGainDefaults.background;this.narratedBed=null;this.narratedNodes=new WeakMap();}
 ensureContext(){
  super.ensureContext();
  if(!this.ctx||!this.master)throw Error('Independent background volume is unavailable.');
  if(!this.narratedBed){
   this.narratedBed=this.ctx.createGain();this.narratedBed.gain.value=this.narratedBedLevel;
   this.master.disconnect();this.master.connect(this.narratedBed);this.narratedBed.connect(this.ctx.destination);
  }
 }
 setNarratedBedLevel(level){this.narratedBedLevel=mixClamp(level);if(this.narratedBed)this.narratedBed.gain.setTargetAtTime(this.narratedBedLevel,this.ctx.currentTime,.08);}
 makePlayer(stem,rate=1){
  const a=super.makePlayer(stem,rate);if(!a)return null;
  if(!this.ctx||!this.narratedBed)throw Error('Independent background volume is unavailable.');
  try{const src=this.ctx.createMediaElementSource(a),gain=this.ctx.createGain();
   gain.gain.value=0;src.connect(gain);gain.connect(this.narratedBed);a.volume=1;
   this.narratedNodes.set(a,{src,gain});return a;
  }catch(_){a.pause();a.removeAttribute('src');a.load();return null;}
 }
 rampBank(bank,v,duration=1300,done=null){
  if(!bank)return;clearInterval(bank.fadeTimer);const start=performance.now();
  const node=k=>bank[k]&&this.narratedNodes.get(bank[k])?.gain;
  const base=['primary','secondary'].map(k=>node(k)?.gain.value||0);
  bank.fadeTimer=setInterval(()=>{
   const q=Math.min(1,Math.max(0,(performance.now()-start)/duration)),ease=Math.sin(q*Math.PI/2);
   for(const[i,k]of['primary','secondary'].entries()){const n=node(k);if(n)n.gain.value=mixClamp(base[i]+((v[k]||0)-base[i])*ease);}
   if(q>=1){clearInterval(bank.fadeTimer);bank.fadeTimer=null;if(done)done();}
  },40);
 }
 stopBank(bank){
  if(bank)for(const k of ['primary','secondary']){
   const a=bank[k],n=a&&this.narratedNodes.get(a);
   if(n){try{n.src.disconnect();n.gain.disconnect();}catch(_){}this.narratedNodes.delete(a);}
  }
  super.stopBank(bank);
 }
}
class SpokenMediaMixer {
 constructor(){
  const C=window.AudioContext||window.webkitAudioContext;if(!C)throw Error('Independent narration and background volume is unavailable.');
  this.ctx=new C();this.voice=this.ctx.createGain();this.recordedBed=this.ctx.createGain();
  this.voice.gain.value=spokenGainDefaults.voice;
  this.recordedBed.gain.value=spokenGainDefaults.background*spokenGainDefaults.recordedBedScale;
  this.voice.connect(this.ctx.destination);this.recordedBed.connect(this.ctx.destination);
  this.voiceSource=null;this.bedSource=null;
 }
 resume(){return this.ctx.state==='running'?Promise.resolve():this.ctx.resume();}
 attachVoice(media){if(this.voiceSource)return;this.voiceSource=this.ctx.createMediaElementSource(media);media.volume=1;this.voiceSource.connect(this.voice);}
 attachBed(media){this.detachBed();this.bedSource=this.ctx.createMediaElementSource(media);media.volume=1;this.bedSource.connect(this.recordedBed);}
 detachBed(){if(this.bedSource){try{this.bedSource.disconnect();}catch(_){}this.bedSource=null;}}
 setVoice(level){this.voice.gain.setTargetAtTime(mixClamp(level),this.ctx.currentTime,.05);}
 setBed(level){this.recordedBed.gain.setTargetAtTime(mixClamp(level)*spokenGainDefaults.recordedBedScale,this.ctx.currentTime,.08);}
 close(){this.detachBed();try{this.voiceSource?.disconnect();this.voice.disconnect();this.recordedBed.disconnect();}catch(_){}this.ctx.close().catch(()=>{});}
}
