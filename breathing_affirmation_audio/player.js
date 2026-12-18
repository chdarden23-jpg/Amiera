// Cache and decode the prerecorded voice independently of the breathing clock.
// A recording can start only when the controller marks a breath-cycle boundary.
function createAffirmationNarrator(audio, report, hasSession, clipId){
  const downloads=new Map(), decoded=new Map();
  let enabled=false, node=null;
  function stop(){
    if(node){try{node.stop();}catch(_){}node=null;}
  }
  function download(id){
    if(!downloads.has(id)){
      const req=fetch('/static/audio/breathing-affirmations/'+id+'.mp3',
        {credentials:'same-origin'}).then(r=>{
          if(!r.ok)throw Error('Narration clip unavailable');
          return r.arrayBuffer();
        });
      downloads.set(id,req);
      void req.catch(()=>{if(downloads.get(id)===req)downloads.delete(id);});
    }
    return downloads.get(id);
  }
  function prepare(deck,index){
    const id=clipId(deck,index), ctx=audio.ctx;
    const raw=download(id);
    if(!ctx)return raw;
    let record=decoded.get(id);
    if(!record||record.ctx!==ctx){
      record={ctx,buffer:null};
      record.ready=raw.then(bytes=>ctx.decodeAudioData(bytes.slice(0))).then(buffer=>record.buffer=buffer);
      decoded.set(id,record);
      void record.ready.catch(()=>{if(decoded.get(id)===record)decoded.delete(id);});
    }
    return record.ready;
  }
  function sync(deck,index){
    if(!enabled||!hasSession())return;
    stop();
    // If a download is late, leave this line readable rather than speaking it
    // late over a different breath. Prepare the next line in the background.
    void prepare(deck,index).catch(()=>{if(enabled&&hasSession())report('Voice unavailable. The breathing rhythm can continue.');});
    void prepare(deck,index+1).catch(()=>{});
    const record=decoded.get(clipId(deck,index));
    if(audio.isMuted||!record?.buffer||record.ctx!==audio.ctx)return;
    const source=audio.ctx.createBufferSource();
    source.buffer=record.buffer;
    const voice=audio.ctx.createGain();voice.gain.value=.3;
    source.connect(voice).connect(audio.ctx.destination);
    node=source;
    source.onended=()=>{source.disconnect();voice.disconnect();if(node===source)node=null;};
    source.start();
  }
  return {setEnabled(on){enabled=on;if(!on)stop();},isEnabled:()=>enabled,prepare,sync,stop};
}
