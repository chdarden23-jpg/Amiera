// Optional narration of the current written line; independent of timing and soundscapes.
function createAffirmationNarrator(audio, report, hasSession, clipId){
  const cache=new Map();
  let enabled=false, current=null, lastKey=null, generation=0, node=null, gain=null;
  function stop(){
    generation++;
    if(node){try{node.stop();}catch(_){}node=null;}
    if(gain){gain.disconnect();gain=null;}
  }
  function get(id){
    if(!cache.has(id)){
      const pending=fetch('/static/audio/breathing-affirmations/'+id+'.mp3',
        {credentials:'same-origin'}).then(r=>{
          if(!r.ok)throw Error('Narration clip unavailable');
          return r.arrayBuffer();
        }).then(bytes=>audio.ctx.decodeAudioData(bytes));
      cache.set(id,pending);
      void pending.catch(()=>{if(cache.get(id)===pending)cache.delete(id);});
    }
    return cache.get(id);
  }
  async function play(id,manual){
    if(audio.isMuted){if(manual)report('Turn Sound On to hear the affirmation.');return;}
    stop();
    const ticket=generation;
    try{
      if(manual&&!(await audio.unlock()))throw Error('Audio unavailable');
      if(!audio.ctx||ticket!==generation)return;
      const buffer=await get(id);
      if(ticket!==generation||audio.isMuted||(!manual&&(!enabled||!hasSession())))return;
      const source=audio.ctx.createBufferSource();
      source.buffer=buffer;
      if(hasSession()){source.connect(audio.voiceBus);}
      else{
        gain=audio.ctx.createGain();
        gain.gain.value=.3;
        source.connect(gain).connect(audio.ctx.destination);
      }
      node=source;
      source.onended=()=>{
        source.disconnect();
        if(node===source){
          node=null;
          if(gain){gain.disconnect();gain=null;}
        }
      };
      source.start();
    }catch(_){if(ticket===generation)report('The recording could not play. Try Replay Affirmation.');}
  }
  function auto(){
    if(!enabled||!current||!hasSession()||audio.isMuted||lastKey===current.key)return;
    lastKey=current.key;
    void play(current.id,false);
  }
  return {
    setEnabled(on){enabled=on;if(on){lastKey=null;auto();}else stop();},
    isEnabled:()=>enabled,
    sync(deck,index,cycle){
      const id=clipId(deck,index);
      current={id,key:cycle+':'+id};
      auto();
    },
    replay(deck,index){void play(clipId(deck,index),true);},
    stop(){lastKey=null;stop();},
    resume(){lastKey=null;auto();},
  };
}
