// Controller-local playback of recorded Breathing Bubble ambience.
const RECORDED_AMBIENCE = Object.freeze({
 moonlit_frame_drum:'/static/audio/aneira-new/moonlit_frame_drum.m4a',
 forest_wood:'/static/audio/aneira-new/forest_wood.m4a',
 hearth_drum:'/static/audio/aneira-new/hearth_drum.m4a'
});
const RECORDED_TRIM_DB=Object.freeze({
 moonlit_frame_drum:0,forest_wood:0,hearth_drum:0
});
const RECORDED_LOOP_OVERLAP=2;
function isRecordedAmbience(id){return Object.prototype.hasOwnProperty.call(RECORDED_AMBIENCE,id);}
function bindRecordedAmbience(engine){
 const originalLayer=engine.startLayer,cache=new Map();
 let request=0;
 engine.startLayer=function(){
  const id=this.soundscapeId,ticket=++request;
  if(!isRecordedAmbience(id))return originalLayer.call(this);
  if(!this.ctx||!this.isRunning)return;
  this.tidalFilter=null;this.tidalGain=null;
  const context=this.ctx,generation=this.generation,gain=context.createGain();
  gain.gain.value=.0001;gain.connect(this.ambientBus);
  const layer={id,gain,nodes:[gain],timers:new Set(),disposed:false};
  this.layers.add(layer);
  const pendingActive=()=>ticket===request&&!layer.disposed&&this.isRunning&&this.generation===generation&&this.ctx===context&&this.soundscapeId===id;
  const active=()=>pendingActive()&&this.currentLayer===layer;
  let pending=cache.get(id);
  if(!pending){
   pending=fetch(RECORDED_AMBIENCE[id],{credentials:'same-origin'}).then(response=>{
    if(!response.ok)throw Error('Ambient sound not available');
    return response.arrayBuffer();
   }).then(buffer=>context.decodeAudioData(buffer));
   cache.set(id,pending);
   void pending.catch(()=>{if(cache.get(id)===pending)cache.delete(id);});
  }
  this.recordedReady=pending.then(buffer=>{
   if(!pendingActive()){this.disposeLayer(layer);return false;}
   const trim=context.createGain();trim.gain.value=1;
   trim.connect(gain);layer.nodes.push(trim);
   const fadeOut=Float32Array.from({length:64},(_,i)=>Math.cos((i/63)*Math.PI/2));
   const fadeIn=Float32Array.from({length:64},(_,i)=>Math.sin((i/63)*Math.PI/2));
   const duration=buffer.duration,overlap=Math.min(RECORDED_LOOP_OVERLAP,duration*.1);
   if(duration<=overlap*2)throw Error('Recorded ambience is too short to loop smoothly');
   this.activateLayer(layer);
   const schedule=(source,segment,startAt)=>{
    if(!active())return;
    if(!source){
     source=context.createBufferSource();segment=context.createGain();
     source.buffer=buffer;source.connect(segment).connect(trim);
     segment.gain.setValueAtTime(1,startAt);
     source.start(startAt);
     layer.nodes.push(source,segment);
    }
    const nextAt=startAt+duration-overlap;
    segment.gain.setValueCurveAtTime(fadeOut,nextAt,overlap);
    const next=context.createBufferSource(),nextGain=context.createGain();
    next.buffer=buffer;next.connect(nextGain).connect(trim);
    nextGain.gain.setValueCurveAtTime(fadeIn,nextAt,overlap);
    next.start(nextAt);source.stop(nextAt+overlap+.01);
    layer.nodes.push(next,nextGain);
    const timer=setTimeout(()=>{
     layer.timers.delete(timer);
     if(active())schedule(next,nextGain,nextAt);
    },Math.max(0,(nextAt-context.currentTime)*1000));
    layer.timers.add(timer);
   };
   schedule(null,null,context.currentTime+.03);
   return true;
  }).catch(()=>{
   if(pendingActive())notice('This ambient sound is unavailable at the moment.');
   this.disposeLayer(layer);
   return false;
  });
 };
 return engine;
}
bindRecordedAmbience(audio);
