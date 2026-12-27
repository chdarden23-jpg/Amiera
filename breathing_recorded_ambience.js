// Controller-local playback of the new original recorded ambient options.
// The previous native engine, phase cues, voice bus and timing remain untouched.
const RECORDED_AMBIENCE = Object.freeze({
 moonlit_frame_drum:'/static/audio/aneira-new/moonlit_frame_drum.m4a',
 forest_wood:'/static/audio/aneira-new/forest_wood.m4a',
 hearth_drum:'/static/audio/aneira-new/hearth_drum.m4a',
 whale_dream:'/static/audio/aneira-new/whale_dream.m4a'
});
function isRecordedAmbience(id){return Object.prototype.hasOwnProperty.call(RECORDED_AMBIENCE,id);}
function bindRecordedAmbience(engine){
 const originalLayer=engine.startLayer, cache=new Map();
 let request=0;
 engine.startLayer=function(){
  const id=this.soundscapeId, ticket=++request;
  if(!isRecordedAmbience(id))return originalLayer.call(this);
  if(!this.ctx||!this.isRunning)return;
  this.clearNodes();
  const context=this.ctx, generation=this.generation;
  const active=()=>ticket===request&&this.isRunning&&this.generation===generation&&this.soundscapeId===id&&this.ctx===context;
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
   if(!active())return false;
   const source=context.createBufferSource();
   source.buffer=buffer;source.loop=true;
   source.connect(this.ambientBus);
   this.nodes.push(source); // native clearNodes() handles stop, pause and switching
   source.start();
   return true;
  }).catch(()=>{
   if(active())notice('This ambient sound is unavailable at the moment.');
   return false;
  });
 };
 return engine;
}
bindRecordedAmbience(audio);
