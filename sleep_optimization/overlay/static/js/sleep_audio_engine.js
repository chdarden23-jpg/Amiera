/* ANEIRA Sleep & Soundscapes: self-hosted native media + Web Audio 4-channel mixer.
   Native HTMLAudioElements play the 20 encoded master stems for best iOS background behavior;
   Web Audio adds masking, tonal warmth and stochastic textures when supported. */
(function(global){'use strict';
const clamp=(n,a,b)=>Math.min(b,Math.max(a,Number(n)||0));
const isIOS=/iPhone|iPad|iPod/i.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
class SleepAudioEngine{
 constructor(o={}){
  this.stems=o.availableStems||{};this.keepaliveUrl=o.keepaliveUrl||'';
  this.onPlaybackStateChange=o.onPlaybackStateChange||(()=>{});this.onTimerTick=o.onTimerTick||(()=>{});this.onTimerComplete=o.onTimerComplete||(()=>{});this.onVisualPulse=o.onVisualPulse||(()=>{});
  this.ctx=null;this.master=null;this.maskGain=null;this.harmonicGain=null;this.eventsGain=null;this.filter=null;this.limiter=null;this.maskSources=[];this.harmSources=[];this.noiseBuffers={};
  this.banks=[this.createBank(),this.createBank()];this.activeBank=0;this.generation=0;this.activeEnv=null;this.isPlaying=false;this.mix={primary:.78,secondary:.35,mask:.24,harmonic:0,mask_color:'brown'};
  this.warmthHz=1200;this.windDownArc=true;this.timerMinutes=45;this.fadeOutSeconds=60;
  this.timer=null;this.timerRemainingMs=45*60000;this.timerStartedMs=0;this.elapsedPlayMs=0;this.lastPlayStarted=0;this.fadeProgress=0;
  this.eventTimer=null;this.eventSources=new Set();this.soundStatus='ready';this.lastPlaybackError='';
  this._visibility=()=>{if(!document.hidden&&this.isPlaying)this.recoverActive();};
  document.addEventListener('visibilitychange',this._visibility);
 }
 createBank(){return {primary:null,secondary:null,fadeTimer:null,stopTimer:null};}
 ensureContext(){
  if(this.ctx)return;
  const A=global.AudioContext||global.webkitAudioContext;if(!A)return;
  try{
   const c=this.ctx=new A();this.filter=c.createBiquadFilter();this.filter.type='lowpass';this.filter.frequency.value=this.warmthHz;
   const high=c.createBiquadFilter();high.type='highpass';high.frequency.value=75;
   this.limiter=c.createDynamicsCompressor();Object.assign(this.limiter.threshold,{value:-13});this.limiter.knee.value=14;this.limiter.ratio.value=4;this.limiter.attack.value=.018;this.limiter.release.value=.27;
   this.master=c.createGain();this.master.gain.value=.75;
   this.maskGain=c.createGain();this.harmonicGain=c.createGain();this.eventsGain=c.createGain();this.eventsGain.gain.value=.1;
   for(const n of [this.maskGain,this.harmonicGain,this.eventsGain])n.connect(high);
   high.connect(this.filter);this.filter.connect(this.limiter);this.limiter.connect(this.master);this.master.connect(c.destination);
   this.updateProceduralMix();
   c.addEventListener?.('statechange',()=>{if(!this.isPlaying||c.state==='running')return;const bank=this.banks[this.activeBank],count=['primary','secondary'].filter(k=>bank[k]&&!bank[k].paused&&!bank[k].error).length;if(!count){this.pause();this.onPlaybackStateChange(false,'Audio interrupted. Tap Play to resume.');}else{this.soundStatus='degraded';this.onPlaybackStateChange(true,'Procedural layers interrupted; native sound continues.');}});
  }catch(e){this.ctx=null;this.lastPlaybackError=String(e);}
 }
 unlock(){
  try{if(navigator.audioSession)navigator.audioSession.type='playback';}catch(_){ }
  this.ensureContext();
  if(this.ctx&&this.ctx.state!=='running')this.ctx.resume().catch(()=>{});
  return true;
 }
 noise(color){
  if(this.noiseBuffers[color])return this.noiseBuffers[color];
  const c=this.ctx,n=c.sampleRate*5,b=c.createBuffer(1,n,c.sampleRate),x=b.getChannelData(0);let last=0;
  let s0=0,s1=0,s2=0,s3=0,s4=0,s5=0,s6=0;
  for(let i=0;i<n;i++){
   const w=Math.random()*2-1;
   if(color==='green'){x[i]=w*.35;}else if(color==='brown'){last=(last+.02*w)/1.02;x[i]=last*3.2;}
   else{s0=.99886*s0+w*.0555179;s1=.99332*s1+w*.0750759;s2=.969*s2+w*.153852;s3=.8665*s3+w*.3104856;s4=.55*s4+w*.5329522;s5=-.7616*s5-w*.016898;x[i]=(s0+s1+s2+s3+s4+s5+s6+w*.5362)*.09;s6=w*.115926;}
  }
  // Blend last 200ms onto first 200ms to avoid discontinuous buffers.
  const samples=Math.floor(c.sampleRate*.2);
  for(let i=0;i<samples;i++){const r=i/(samples-1);x[n-samples+i]=x[n-samples+i]*(1-r)+x[i]*r;}
  x[n-1]=x[0];this.noiseBuffers[color]=b;return b;
 }
 stopNodes(nodes){for(const n of nodes){try{if(typeof n.stop==='function')n.stop();n.disconnect();}catch(_){}}nodes.length=0;}
 buildProcedural(){
  if(!this.ctx||!this.isPlaying)return;
  const c=this.ctx;this.eventsGain.gain.setTargetAtTime(.1,c.currentTime,.15);this.stopNodes(this.maskSources);this.stopNodes(this.harmSources);
  const color=this.mix.mask_color;
  const src=c.createBufferSource();src.buffer=this.noise(color);src.loop=true;
  const f=c.createBiquadFilter();f.type=color==='green'?'bandpass':'lowpass';f.frequency.value=color==='green'?500:color==='pink'?1500:390;f.Q.value=.75;
  src.connect(f);f.connect(this.maskGain);src.start();this.maskSources.push(src,f);
  const root=Number(this.activeEnv?.audio?.drone_hz||0);
  if(root>0){const low=c.createBiquadFilter();low.type='lowpass';low.frequency.value=520;low.connect(this.harmonicGain);this.harmSources.push(low);
   for(const [hz,gain] of [[root,.20],[root*1.4983,.10],[root*2,.07],[root*2.665,.025]]){
    const osc=c.createOscillator(),g=c.createGain();osc.type='sine';osc.frequency.value=hz;g.gain.value=gain;osc.connect(g);g.connect(low);osc.start();this.harmSources.push(osc,g);
   }
  }
  this.updateProceduralMix();
 }
 updateProceduralMix(){
  if(!this.ctx)return;const t=this.ctx.currentTime;
  if(this.maskGain)this.maskGain.gain.setTargetAtTime(.19*clamp(this.mix.mask,0,1)*Math.pow(10,-3*this.fadeProgress),t,.18);
  if(this.harmonicGain)this.harmonicGain.gain.setTargetAtTime(.28*clamp(this.mix.harmonic,0,1)*Math.pow(10,-3*this.fadeProgress),t,.18);
 }
 stem(id){return this.stems[id]||null;}
 makePlayer(stem,rate=1){
  const url=this.stem(stem);if(!url)return null;
  const a=new Audio();a.src=url;a.loop=true;a.preload='auto';a.playsInline=true;a.playbackRate=rate;a.volume=0;return a;
 }
 volumes(m=this.mix){return {primary:.58*clamp(m.primary,0,1),secondary:.32*clamp(m.secondary,0,1)};}
 rampBank(bank,v,duration=1300,done=null){
  if(!bank)return;
  clearInterval(bank.fadeTimer);const start=performance.now();const base=[bank.primary?.volume||0,bank.secondary?.volume||0];
  bank.fadeTimer=setInterval(()=>{
    const q=clamp((performance.now()-start)/duration,0,1);const ease=Math.sin(q*Math.PI/2);
    for(const [i,key] of ['primary','secondary'].entries()){const a=bank[key];if(a)a.volume=clamp(base[i]+((v[key]||0)-base[i])*ease,0,1);}
    if(q>=1){clearInterval(bank.fadeTimer);bank.fadeTimer=null;if(done)done();}
  },40);
 }
 stopBank(bank){
  if(!bank)return;clearInterval(bank.fadeTimer);clearTimeout(bank.stopTimer);bank.fadeTimer=null;bank.stopTimer=null;
  for(const key of ['primary','secondary']){try{bank[key]?.pause();bank[key]?.removeAttribute('src');bank[key]?.load();}catch(_){ }bank[key]=null;}
 }
 async loadEnvironment(env,overrides=null){
  if(!env||this.transitioning)return false;
  const previous={env:this.activeEnv,mix:{...this.mix}},nextMix={...env.audio.default_mix,mask_color:env.audio.mask_color,secondary_stem:env.audio.secondary_stem,...(overrides||{})};
  for(const key of ['primary','secondary','mask','harmonic'])nextMix[key]=clamp(nextMix[key],0,1);
  if(!['brown','pink','green'].includes(nextMix.mask_color))nextMix.mask_color='brown';
  if(!env.audio.drone_hz)nextMix.harmonic=0;
  if(!this.stem(nextMix.secondary_stem))nextMix.secondary_stem=env.audio.secondary_stem;
  this.activeEnv=env;this.mix=nextMix;this.updateMediaSession();
  if(!this.isPlaying){return true;}
  this.transitioning=true;try{
  const token=++this.generation,next=1-this.activeBank,old=this.banks[this.activeBank],bank=this.banks[next];this.stopBank(bank);
  bank.primary=this.makePlayer(env.audio.primary_stem);bank.secondary=this.makePlayer(nextMix.secondary_stem,.987);
  const results=await this.startBank(bank);
  if(token!==this.generation){return false;}
  const usable=results.success||await this.proceduralReady();if(token!==this.generation)return false;
  if(!usable){
   this.stopBank(bank);this.activeEnv=previous.env;this.mix=previous.mix;this.updateMediaSession();this.onPlaybackStateChange(true,'New sound unavailable; previous sanctuary continues.');return false;
  }
  if(this.ctx?.state==='running')this.buildProcedural();
  this.activeBank=next;const v=this.volumes(),a=Math.pow(10,-3*this.fadeProgress);this.rampBank(bank,{primary:v.primary*a,secondary:v.secondary*a},1600);this.rampBank(old,{primary:0,secondary:0},1400,()=>{if(this.banks[this.activeBank]!==old)this.stopBank(old);});
  this.scheduleMicroEvent();this.watchBank(bank);this.publishStatus(results);return true;
  }finally{this.transitioning=false;}
 }
 async recoverActive(){
  if(!this.isPlaying||this.recovering)return;this.recovering=true;const token=this.generation,bank=this.banks[this.activeBank];
  try{if(this.ctx&&this.ctx.state!=='running')await Promise.race([this.ctx.resume().catch(()=>{}),new Promise(resolve=>setTimeout(resolve,800))]);if(token!==this.generation||!this.isPlaying)return;
   const results=await this.startBank(bank);if(token!==this.generation||!this.isPlaying)return;
   if(this.ctx?.state==='running'&&!this.maskSources.length)this.buildProcedural();
   if(!results.success&&!(await this.proceduralReady())){this.pause();this.onPlaybackStateChange(false,'Playback interrupted. Tap Play to resume.');return;}
   this.publishStatus(results);
  }finally{this.recovering=false;}
 }
 async startBank(bank){
  const candidates=['primary','secondary'].filter(k=>bank[k]);
  const results=await Promise.all(candidates.map(async k=>{try{const el=bank[k];if(el.error)return false;if(el.paused){let timeout;try{await Promise.race([el.play(),new Promise((_,reject)=>{timeout=setTimeout(()=>reject(Error('Media start timed out')),8000);})]);}catch(e){el.pause();throw e;}finally{clearTimeout(timeout);}}return !el.paused;}catch(e){this.lastPlaybackError=String(e);return false;}}));
  return {success:results.some(Boolean),complete:candidates.length===2&&results.every(Boolean)};
 }
 async proceduralReady(){
  if(!this.ctx)return false;
  try{if(this.ctx.state!=='running')await Promise.race([this.ctx.resume(),new Promise(resolve=>setTimeout(resolve,800))]);}catch(_){}
  return this.ctx.state==='running'&&(this.mix.mask>0||(this.activeEnv?.audio?.drone_hz>0&&this.mix.harmonic>0));
 }
 publishStatus(results){
  this.soundStatus=results.complete?'playing':results.success?'degraded':'procedural';this.updateMediaSession();this.onPlaybackStateChange(true,results.complete?undefined:results.success?'Some audio layers unavailable; remaining layers continue.':'Native audio unavailable; synthesized audio continues.');
 }
 watchBank(bank){
  for(const key of ['primary','secondary']){const el=bank[key];if(!el?.addEventListener)continue;
   const check=()=>{if(!this.isPlaying||this.banks[this.activeBank]!==bank)return;
    const nativeCount=['primary','secondary'].filter(k=>bank[k]&&!bank[k].paused&&!bank[k].error).length,native=nativeCount>0;
    const synth=this.ctx?.state==='running'&&(this.mix.mask>0||(this.activeEnv?.audio?.drone_hz&&this.mix.harmonic>0));
    if(!native&&!synth){this.pause();this.soundStatus='interrupted';this.onPlaybackStateChange(false,'Playback interrupted. Tap Play to resume.');}
    else if(nativeCount<2)this.publishStatus({success:native,complete:false});
   };el.addEventListener('error',check);el.addEventListener('pause',check);el.addEventListener('ended',check);
  }
 }
 async play(env,overrides=null){
  this.unlock();
  if(this.isPlaying){if((env&&env.id!==this.activeEnv?.id)||overrides)return this.loadEnvironment(env||this.activeEnv,overrides);return true;}
  if(this.starting)return false;
  if(env&&(overrides||env.id!==this.activeEnv?.id))this.loadEnvironment(env,overrides);
  if(!this.activeEnv)return false;
  this.starting=true;const token=++this.generation;const bank=this.banks[this.activeBank];this.stopBank(bank);
  bank.primary=this.makePlayer(this.activeEnv.audio.primary_stem);bank.secondary=this.makePlayer(this.mix.secondary_stem||this.activeEnv.audio.secondary_stem,.987);
  try{
   const results=await this.startBank(bank);const synth=results.success?this.ctx?.state==='running':await this.proceduralReady();
   if(token!==this.generation)return false;
   if(!results.success&&!synth){this.stopBank(bank);this.isPlaying=false;this.soundStatus='failed';this.onPlaybackStateChange(false,'Audio playback unavailable. Tap Play to retry.');return false;}
   this.isPlaying=true;this.lastPlayStarted=Date.now();this.fadeProgress=this.timerMinutes?clamp(1-this.timerRemainingMs/Math.max(1,Math.min(this.timerMinutes*60000,this.fadeOutSeconds*1000)),0,1):0;
   if(this.ctx?.state==='running')this.buildProcedural();
   const target=this.volumes(),attenuation=Math.pow(10,-3*this.fadeProgress);this.rampBank(bank,{primary:target.primary*attenuation,secondary:target.secondary*attenuation},1800);
   if(this.timerMinutes>0&&this.timerRemainingMs<=0)this.timerRemainingMs=this.timerMinutes*60000;
   this.timerStartedMs=Date.now();this.startTimer();this.scheduleMicroEvent();this.watchBank(bank);this.publishStatus(results);return true;
  }finally{this.starting=false;}
 }
 pause({completed=false}={}){
  if(!this.isPlaying)return;
  this.isPlaying=false;this.generation++;this.elapsedPlayMs+=Math.max(0,Date.now()-this.lastPlayStarted);this.lastPlayStarted=0;
  if(this.timerMinutes>0)this.timerRemainingMs=Math.max(0,this.timerRemainingMs-(Date.now()-this.timerStartedMs));
  clearInterval(this.timer);this.timer=null;clearTimeout(this.eventTimer);this.eventTimer=null;
  for(const bank of this.banks){this.rampBank(bank,{primary:0,secondary:0},900,()=>{if(!this.isPlaying)this.stopBank(bank);});}
  if(this.ctx){const t=this.ctx.currentTime;for(const n of [this.maskGain,this.harmonicGain,this.eventsGain])n?.gain.setTargetAtTime(0,t,.15);const token=this.generation;setTimeout(()=>{if(!this.isPlaying&&!this.starting&&token===this.generation){this.stopNodes(this.maskSources);this.stopNodes(this.harmSources);for(const n of this.eventSources){try{n.stop();}catch(_){}}this.eventSources.clear();this.ctx.suspend?.().catch(()=>{});}},900);}
  this.soundStatus=completed?'finished':'paused';this.updateMediaSession();this.onPlaybackStateChange(false,this.soundStatus);
 }
 configureTimer(minutes,fade,arc,{restart=false}={}){
  const duration=clamp(minutes,0,480),changed=duration!==this.timerMinutes;
  this.timerMinutes=duration;this.fadeOutSeconds=clamp(fade,15,300);this.windDownArc=!!arc;
  if(changed||restart){this.timerRemainingMs=duration*60000;this.timerStartedMs=Date.now();this.fadeProgress=0;if(this.isPlaying){this.applyMixLevels();if(this.ctx)this.eventsGain.gain.setTargetAtTime(.1,this.ctx.currentTime,.15);this.startTimer();}}
 }
 startTimer(){
  clearInterval(this.timer);if(!this.isPlaying)return;
  this.timer=setInterval(()=>{
   if(!this.isPlaying)return;
   const since=Date.now()-this.timerStartedMs;const remaining=this.timerMinutes?Math.max(0,this.timerRemainingMs-since):null;
   const progress=this.timerMinutes?clamp((this.timerMinutes*60000-remaining)/(this.timerMinutes*60000),0,1):0;
   if(this.ctx&&this.filter){const f=this.windDownArc?this.warmthHz*(1-.62*progress):this.warmthHz;this.filter.frequency.setTargetAtTime(f,this.ctx.currentTime,.8);}
   if(remaining!==null){
    const fade=Math.min(this.timerMinutes*60000,this.fadeOutSeconds*1000),p=clamp(1-remaining/Math.max(1,fade),0,1);
    const oldProgress=this.fadeProgress;this.fadeProgress=p;if(p>0||oldProgress>0){clearInterval(this.banks[this.activeBank].fadeTimer);this.banks[this.activeBank].fadeTimer=null;const a=Math.pow(10,-3*p),v=this.volumes();const bank=this.banks[this.activeBank];
     if(bank.primary)bank.primary.volume=clamp(a*v.primary,0,1);
     if(bank.secondary)bank.secondary.volume=clamp(a*v.secondary,0,1);
     if(this.ctx){this.maskGain.gain.setTargetAtTime(.19*this.mix.mask*a,this.ctx.currentTime,.3);this.harmonicGain.gain.setTargetAtTime(.28*this.mix.harmonic*a,this.ctx.currentTime,.3);this.eventsGain.gain.setTargetAtTime(.1*a,this.ctx.currentTime,.3);}
    }
   }
   this.onTimerTick({remainingSec:remaining===null?null:Math.ceil(remaining/1000),mode:remaining===null?'all_night':'countdown',elapsedSec:Math.floor((this.elapsedPlayMs+Date.now()-this.lastPlayStarted)/1000),sessionProgress:progress});
   if(remaining!==null&&remaining<=0){const duration=Math.floor((this.elapsedPlayMs+Date.now()-this.lastPlayStarted)/1000);this.pause({completed:true});this.onTimerComplete({elapsedSec:duration});this.timerRemainingMs=this.timerMinutes*60000;this.elapsedPlayMs=0;}
  },1000);
 }
 applyMixLevels(){
  const b=this.banks[this.activeBank];if(b&&!this.isPlaying){return;}
  if(b){const a=Math.pow(10,-3*this.fadeProgress),v=this.volumes();this.rampBank(b,{primary:v.primary*a,secondary:v.secondary*a},150);}
  this.updateProceduralMix();
 }
 setChannelLevel(k,val){if(!['primary','secondary','mask','harmonic'].includes(k))return;this.mix[k]=k==='harmonic'&&!this.activeEnv?.audio?.drone_hz?0:clamp(val,0,1);this.applyMixLevels();}
 setMaskColor(color){if(!['brown','pink','green'].includes(color))return;this.mix.mask_color=color;if(this.ctx&&this.isPlaying)this.buildProcedural();}
 setWarmthHz(hz){this.warmthHz=clamp(hz,260,3200);if(this.ctx)this.filter.frequency.setTargetAtTime(this.warmthHz,this.ctx.currentTime,.3);}
 scheduleMicroEvent(){
  clearTimeout(this.eventTimer);if(!this.isPlaying)return;
  const type=this.activeEnv?.audio?.event_type;
  if(!type||type==='none')return;
  const mean={droplet:3500,thunder:17500,crackle:2200,gust:11500,wave:9000,shimmer:14000}[type]||12000;
  const ms=clamp(-Math.log(Math.max(.001,Math.random()))*mean,1200,mean*3);
  this.eventTimer=setTimeout(()=>{if(this.isPlaying){this.microEvent(type);this.scheduleMicroEvent();}},ms);
 }
 microEvent(type){
  if(!this.ctx||this.ctx.state!=='running')return;
  const c=this.ctx,t=c.currentTime,dest=this.eventsGain;
  if(type==='shimmer'||type==='droplet'){
   const o=c.createOscillator(),g=c.createGain();o.type='sine';const f=type==='shimmer'?([294,330,392,440][Math.floor(Math.random()*4)]):(700+Math.random()*950);
   o.frequency.value=f;const len=type==='shimmer'?4:.18,attack=type==='shimmer'?1:.015;
   g.gain.setValueAtTime(.0001,t);g.gain.linearRampToValueAtTime(type==='shimmer'?.055:.035,t+attack);g.gain.exponentialRampToValueAtTime(.0001,t+len);
   o.connect(g);g.connect(dest);this.eventSources.add(o);o.onended=()=>{this.eventSources.delete(o);o.disconnect();g.disconnect();};o.start(t);o.stop(t+len+.05);return;
  }
  const src=c.createBufferSource();src.buffer=this.noise(type==='crackle'?'pink':'brown');const filt=c.createBiquadFilter();filt.type=type==='crackle'?'bandpass':'lowpass';filt.frequency.value=type==='crackle'?1850:type==='thunder'?170:420;
  const g=c.createGain(),len=type==='crackle'?.10:type==='thunder'?5.3:6.0,atk=type==='crackle'?.01:type==='thunder'?.8:1.3;
  g.gain.setValueAtTime(.0001,t);g.gain.linearRampToValueAtTime(type==='crackle'?.1:.19,t+atk);g.gain.exponentialRampToValueAtTime(.0001,t+len);
  src.connect(filt);filt.connect(g);g.connect(dest);this.eventSources.add(src);src.onended=()=>{this.eventSources.delete(src);src.disconnect();filt.disconnect();g.disconnect();};src.start(t,Math.random()*1.2);src.stop(t+len+.1);
  if(type==='thunder')this.onVisualPulse('lightning',.3+Math.random()*.45);
  if(type==='crackle')this.onVisualPulse('ember',.6);
 }
 updateMediaSession(){
  try{if(!navigator.mediaSession)return;
   if(this.activeEnv&&'MediaMetadata' in global)navigator.mediaSession.metadata=new MediaMetadata({title:this.activeEnv.name,artist:'ANEIRA · Sleep & Soundscapes',album:'Private Sanctuaries'});
   navigator.mediaSession.playbackState=this.isPlaying?'playing':'paused';
   navigator.mediaSession.setActionHandler('play',()=>this.play());
   navigator.mediaSession.setActionHandler('pause',()=>this.pause());
  }catch(_){ }
 }
 }
 global.SleepAudioEngine=SleepAudioEngine;
})(window);
