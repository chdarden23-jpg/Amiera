/* ANEIRA Breathing Bubble: native, non-TTS Web Audio DSP. */
(function(global){'use strict';
class BreathingAudioEngine{
 constructor(opts={}){
  this.ctx=null;this.master=null;this.compressor=null;this.limiter=null;
  this.ambientBus=null;this.ambientDuck=null;this.cueBus=null;this.voiceBus=null;
  this.reverbInput=null;this.reverbWet=null;this.reverbFilter=null;
  this.soundscapeId=opts.soundscapeId||'velvet_drone';
  this.phaseCuesEnabled=opts.phaseCuesEnabled!==false;
  this.ambientVolume=opts.ambientVolume??.65;this.cueVolume=opts.cueVolume??.55;
  this.voiceVolume=1;this.isMuted=false;this.isRunning=false;
  this.layers=new Set();this.currentLayer=null;this.noise={};
  this.tidalFilter=null;this.tidalGain=null;this.generation=0;this.activeCues=new Set();
  this.ducked=false;
 }
 async unlock(){
  const AC=global.AudioContext||global.webkitAudioContext;if(!AC)return false;
  if(!this.ctx){this.ctx=new AC();this.setup();}
  try{if(this.ctx.state!=='running')await this.ctx.resume();return true;}
  catch(error){return false;}
 }
 setup(){
  const c=this.ctx;
  this.master=c.createGain();this.master.gain.value=.0001;
  this.compressor=c.createDynamicsCompressor();
  this.compressor.threshold.value=-14;this.compressor.knee.value=24;
  this.compressor.ratio.value=2;this.compressor.attack.value=.015;this.compressor.release.value=.35;
  this.limiter=c.createDynamicsCompressor();
  this.limiter.threshold.value=-1;this.limiter.knee.value=0;
  this.limiter.ratio.value=20;this.limiter.attack.value=.001;this.limiter.release.value=.05;
  this.ambientBus=c.createGain();this.ambientBus.gain.value=.0001;
  this.ambientDuck=c.createGain();this.ambientDuck.gain.value=1;
  this.cueBus=c.createGain();this.cueBus.gain.value=this.cueVolume;
  this.voiceBus=c.createGain();this.voiceBus.gain.value=this.voiceVolume;
  this.ambientBus.connect(this.ambientDuck).connect(this.compressor);
  this.cueBus.connect(this.compressor);this.voiceBus.connect(this.compressor);
  this.reverbInput=c.createGain();this.reverbWet=c.createGain();this.reverbWet.gain.value=.22;
  this.reverbFilter=c.createBiquadFilter();this.reverbFilter.type='lowpass';this.reverbFilter.frequency.value=3500;
  const convolver=c.createConvolver();convolver.buffer=this.makeImpulse(3);
  this.reverbInput.connect(convolver).connect(this.reverbFilter).connect(this.reverbWet).connect(this.compressor);
  this.compressor.connect(this.master).connect(this.limiter).connect(c.destination);
 }
 makeImpulse(seconds){
  const c=this.ctx,length=Math.floor(c.sampleRate*seconds),buffer=c.createBuffer(2,length,c.sampleRate);
  for(let ch=0;ch<2;ch++){
   const data=buffer.getChannelData(ch);
   for(let i=0;i<length;i++){
    const t=i/length,decay=Math.pow(1-t,3.8);
    data[i]=(Math.random()*2-1)*decay*(ch===0?1:.94);
   }
  }
  return buffer;
 }
 ramp(param,target,seconds){
  if(!param||!this.ctx)return;
  const t=this.ctx.currentTime;param.cancelScheduledValues(t);
  param.setValueAtTime(param.value,t);param.linearRampToValueAtTime(target,t+seconds);
 }
 getNoise(kind){
  if(this.noise[kind])return this.noise[kind];
  const sr=this.ctx.sampleRate,n=sr*50,b=this.ctx.createBuffer(2,n,sr);
  for(let channel=0;channel<2;channel++){
   const data=b.getChannelData(channel);let v=0,b0=0,b1=0,b2=0,b3=0,b4=0,b5=0,b6=0;
   for(let i=0;i<n;i++){
    const w=Math.random()*2-1;
    if(kind==='brown'){v=(v+.02*w)/1.02;data[i]=v*3.2;}
    else{b0=.99886*b0+w*.0555179;b1=.99332*b1+w*.0750759;b2=.969*b2+w*.153852;b3=.8665*b3+w*.3104856;b4=.55*b4+w*.5329522;b5=-.7616*b5-w*.016898;data[i]=(b0+b1+b2+b3+b4+b5+b6+w*.5362)*.09;b6=w*.115926;}
   }
   const fade=Math.floor(sr*2.5);
   for(let i=0;i<fade;i++){
    const x=(i+.5)/fade,a=Math.cos(x*Math.PI/2),z=Math.sin(x*Math.PI/2),tail=n-fade+i;
    data[tail]=data[tail]*a+data[i]*z;
   }
  }
  this.noise[kind]=b;return b;
 }
 createLayer(id){
  const c=this.ctx,gain=c.createGain();gain.gain.value=.0001;gain.connect(this.ambientBus);
  const layer={id,gain,nodes:[gain],timers:new Set(),disposed:false};
  const track=node=>{layer.nodes.push(node);return node;};
  const source=(kind)=>{const s=track(c.createBufferSource());s.buffer=this.getNoise(kind);s.loop=true;s.connect(gain);s.start();return s;};
  const send=(node,amount=.12)=>{const s=track(c.createGain());s.gain.value=amount;node.connect(s).connect(this.reverbInput);return s;};
  const osc=(freq,type,level,filter,pan)=>{
   const o=track(c.createOscillator()),v=track(c.createGain());
   o.type=type;o.frequency.value=freq;v.gain.value=level;
   if(pan!==undefined&&c.createStereoPanner){const p=track(c.createStereoPanner());p.pan.value=pan;o.connect(v).connect(p).connect(filter);return o;}
   o.connect(v).connect(filter);return o;
  };
  if(id==='velvet_drone'){
   const filter=track(c.createBiquadFilter());filter.type='lowpass';filter.frequency.value=1225;filter.Q.value=.707;
   const eq=track(c.createBiquadFilter());eq.type='peaking';eq.frequency.value=2000;eq.Q.value=1;eq.gain.value=-2.5;filter.connect(eq).connect(gain);send(eq,.12);
   for(const [f,type,level,pan] of [[110,'sine',.085,-.18],[110.32,'sine',.085,.18],[164.81,'triangle',.075,-.12],[165.29,'triangle',.075,.12],[220,'sine',.065,-.1],[220.64,'sine',.065,.1],[293.66,'sine',.03,0]])osc(f,type,level,filter,pan);
   const lfo=track(c.createOscillator()),depth=track(c.createGain());lfo.frequency.value=.08;depth.gain.value=375;lfo.connect(depth).connect(filter.frequency);lfo.start();
  }else if(id==='warm_brown'){
   const s=source('brown'),high=track(c.createBiquadFilter()),low=track(c.createBiquadFilter()),presence=track(c.createBiquadFilter()),v=track(c.createGain());
   high.type='highpass';high.frequency.value=85;low.type='lowpass';low.frequency.value=700;low.Q.value=.707;
   presence.type='lowshelf';presence.frequency.value=350;presence.gain.value=2;v.gain.value=.34;
   s.connect(high).connect(low).connect(presence).connect(v).connect(gain);
  }else if(id==='tidal_swell'){
   const brown=source('brown'),pink=source('pink'),mix=track(c.createGain()),low=track(c.createBiquadFilter()),v=track(c.createGain());
   mix.gain.value=.24;low.type='lowpass';low.frequency.value=350;low.Q.value=.707;v.gain.value=.24;
   brown.connect(mix);pink.connect(mix);mix.connect(low).connect(v).connect(gain);send(v,.14);
   this.tidalFilter=low;this.tidalGain=v;
  }else if(id==='velvet_rain'){
   const pink=source('pink'),brown=source('brown'),high=track(c.createBiquadFilter()),low=track(c.createBiquadFilter()),dip=track(c.createBiquadFilter()),bed=track(c.createGain()),warm=track(c.createBiquadFilter()),warmGain=track(c.createGain());
   high.type='highpass';high.frequency.value=260;low.type='lowpass';low.frequency.value=3700;
   dip.type='peaking';dip.frequency.value=3000;dip.Q.value=1;dip.gain.value=-2.5;bed.gain.value=.2;
   warm.type='lowpass';warm.frequency.value=280;warmGain.gain.value=.12;
   pink.connect(high).connect(low).connect(dip).connect(bed).connect(gain);brown.connect(warm).connect(warmGain).connect(gain);
   const drop=()=>{
    if(layer.disposed)return;
    const when=c.currentTime+.02,duration=.12+Math.random()*.16,o=track(c.createOscillator()),env=track(c.createGain()),bp=track(c.createBiquadFilter());
    o.type='sine';o.frequency.setValueAtTime(1700+Math.random()*2100,when);
    bp.type='bandpass';bp.frequency.value=1500+Math.random()*2500;bp.Q.value=2;
    env.gain.setValueAtTime(.0001,when);env.gain.exponentialRampToValueAtTime(.012,when+.008);env.gain.exponentialRampToValueAtTime(.0001,when+duration);
    if(c.createStereoPanner){const p=track(c.createStereoPanner());p.pan.value=Math.random()*1.6-.8;o.connect(bp).connect(env).connect(p).connect(gain);}
    else o.connect(bp).connect(env).connect(gain);
    o.start(when);o.stop(when+duration+.02);
    const timer=setTimeout(()=>{layer.timers.delete(timer);drop();},1100+Math.random()*2700);layer.timers.add(timer);
   };
   drop();
  }
  this.layers.add(layer);return layer;
 }
 disposeLayer(layer){
  if(!layer||layer.disposed)return;layer.disposed=true;
  for(const timer of layer.timers)clearTimeout(timer);layer.timers.clear();
  for(const node of layer.nodes){try{if(typeof node.stop==='function')node.stop();node.disconnect();}catch(error){}}
  this.layers.delete(layer);if(this.currentLayer===layer)this.currentLayer=null;
 }
 activateLayer(layer){
  const previous=this.currentLayer;this.currentLayer=layer;
  if(previous&&previous!==layer){
   this.ramp(previous.gain.gain,.0001,1.35);
   setTimeout(()=>this.disposeLayer(previous),1400);
  }
  if(layer&&this.isRunning)this.ramp(layer.gain.gain,1,1.35);
 }
 startLayer(){
  if(!this.ctx)return;this.tidalFilter=null;this.tidalGain=null;
  const layer=this.createLayer(this.soundscapeId);this.activateLayer(layer);return layer;
 }
 clearNodes(){for(const layer of [...this.layers])this.disposeLayer(layer);this.tidalFilter=null;this.tidalGain=null;}
 startSessionAudio(){
  if(!this.ctx)return;this.isRunning=true;this.generation++;
  this.startLayer();
  this.ramp(this.ambientBus.gain,this.ambientVolume,1.35);
  this.ramp(this.master.gain,this.isMuted?.0001:1,1.35);
  if(this.currentLayer)this.ramp(this.currentLayer.gain.gain,1,1.35);
 }
 stopSessionAudio(){
  if(!this.ctx)return;this.isRunning=false;const gen=++this.generation;
  this.ramp(this.ambientBus.gain,.0001,1.35);this.ramp(this.master.gain,.0001,1.35);
  this.stopCues();setTimeout(()=>{if(gen===this.generation&&!this.isRunning)this.clearNodes();},1450);
 }
 stopCues(){
  for(const cue of this.activeCues){try{if(cue.env)this.ramp(cue.env.gain,.0001,.25);if(cue.nodes)for(const node of cue.nodes)if(node.stop)node.stop(this.ctx.currentTime+.3);}catch(error){}}
  this.activeCues.clear();
 }
 setMuted(value){this.isMuted=Boolean(value);if(this.ctx&&this.master)this.ramp(this.master.gain,this.isMuted?.0001:(this.isRunning?1:.0001),1.2);}
 setSoundscape(id){
  if(id===this.soundscapeId)return;this.soundscapeId=id;
  if(!this.ctx||!this.isRunning)return;
  this.startLayer();
 }
 setVolumes(ambient,cue){
  this.ambientVolume=Math.max(0,Math.min(1,Number(ambient)));this.cueVolume=Math.max(0,Math.min(1,Number(cue)));
  if(this.ctx){const t=this.ctx.currentTime;if(this.isRunning)this.ambientBus.gain.setTargetAtTime(this.ambientVolume,t,.3);this.cueBus.gain.setTargetAtTime(this.cueVolume,t,.3);}
 }
 setVoiceVolume(value){this.voiceVolume=Math.max(0,Math.min(1,Number(value)));if(this.ctx&&this.voiceBus)this.voiceBus.gain.setTargetAtTime(this.voiceVolume,this.ctx.currentTime,.05);}
 duckAmbient(active){
  if(!this.ctx||!this.ambientDuck)return;this.ducked=Boolean(active);
  const t=this.ctx.currentTime,g=this.ambientDuck.gain;g.cancelScheduledValues(t);g.setValueAtTime(g.value,t);
  g.linearRampToValueAtTime(active?.56:1,t+(active?.35:1));
 }
 updateBreathModulation(level){
  if(!this.ctx||!this.tidalFilter)return;level=Math.max(0,Math.min(1,level));const t=this.ctx.currentTime;
  this.tidalFilter.frequency.setTargetAtTime(350+1850*level,t,.12);
  if(this.tidalGain)this.tidalGain.gain.setTargetAtTime(.18+.2*level,t,.12);
 }
 playPad(start,end,duration,volume){
  if(!this.ctx||this.isMuted)return;const c=this.ctx,t=c.currentTime,d=Math.max(.45,duration);
  const s=c.createOscillator(),tr=c.createOscillator(),tg=c.createGain(),f=c.createBiquadFilter(),e=c.createGain();
  s.type='sine';tr.type='triangle';tg.gain.value=.25;f.type='lowpass';f.frequency.value=920;f.Q.value=.707;
  for(const o of [s,tr]){o.frequency.setValueAtTime(start,t);if(end!==start)o.frequency.exponentialRampToValueAtTime(end,t+d*.75);}
  const attack=Math.min(.26,d*.24),release=Math.min(.5,d*.48);
  e.gain.setValueAtTime(.0001,t);e.gain.linearRampToValueAtTime(volume,t+attack);
  e.gain.setValueAtTime(volume*.85,Math.max(t+attack+.01,t+d-release));e.gain.exponentialRampToValueAtTime(.0001,t+d);
  s.connect(f);tr.connect(tg).connect(f);f.connect(e).connect(this.cueBus);
  const send=c.createGain();send.gain.value=.1;f.connect(send).connect(this.reverbInput);
  s.start();tr.start();s.stop(t+d+.04);tr.stop(t+d+.04);
  const cue={env:e,nodes:[s,tr]};this.activeCues.add(cue);
  setTimeout(()=>{this.activeCues.delete(cue);for(const n of [s,tr,tg,f,e,send]){try{n.disconnect();}catch(error){}}},(d+.2)*1000);
 }
 triggerPhaseCue(phase,duration){
  if(!this.ctx||this.isMuted||!this.phaseCuesEnabled)return;
  this.stopCues();const d=Math.min(6,Math.max(.6,duration));
  switch(phase){
   case 'settle_in':this.playPad(293.66,293.66,1.8,.14);break;
   case 'inhale':this.playPad(293.66,440,Math.min(d*.85,3.2),.18);break;
   case 'inhale_topup':this.playPad(440,493.88,Math.min(d*.9,1.3),.15);break;
   case 'hold_full':this.playPad(369.99,369.99,Math.min(d*.85,3),.10);this.playPad(440,440,Math.min(d*.85,3),.08);break;
   case 'exhale':this.playPad(369.99,293.66,Math.min(d*.85,3.8),.18);this.playPad(220,220,Math.min(d*.75,3),.1);break;
   case 'hold_empty':this.playPad(293.66,220,Math.min(d*.75,2.2),.08);break;
   case 'complete':this.playPad(293.66,293.66,2.4,.13);this.playPad(369.99,369.99,2.2,.10);this.playPad(440,440,2,.09);break;
  }
 }
}
global.BreathingAudioEngine=BreathingAudioEngine;
})(window);
