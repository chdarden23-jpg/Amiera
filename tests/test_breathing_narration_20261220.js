// Independent Node tests for the actual deployed prerecorded narration player.
// No browser, production session, credentials, or generated audio are needed.
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');

async function main(){
 let now = 100, active = true, fetchCount = 0, notices = [];
 let delayId = null, releaseRequest = null;
 const sources = [], gains = [], urls = [];
 const voiceBus = { name:'shared-voice-bus' };
 const master = { name:'shared-master' };
 const context = {
  decodeAudioData: async bytes => ({duration:3,bytes:bytes.byteLength}),
  createBufferSource(){
   const src={
    buffer:null, started:false, stopped:false, output:null, onended:null,
    connect(node){this.output=node;return node;},
    start(){this.started=true;},
    stop(){this.stopped=true;},
    disconnect(){this.output=null;}
   };
   sources.push(src);return src;
  },
  createGain(){
   const node={
    gain:{value:0},output:null,
    connect(next){this.output=next;return next;},
    disconnect(){this.output=null;}
   };
   gains.push(node);return node;
  },
 };
 const audio = {ctx:context,voiceBus,master,isMuted:false};
 function fetchRecording(url){
  fetchCount++; urls.push(url);
  if(delayId && url.split('?')[0].endsWith('/'+delayId+'.mp3'))
   return new Promise(resolve => { releaseRequest=()=>resolve({
    ok:true,arrayBuffer:async()=>new ArrayBuffer(256)
   }); });
  return Promise.resolve({ok:true,arrayBuffer:async()=>new ArrayBuffer(256)});
 }
 const sandbox={Map,Promise,Error,Boolean,performance:{now:()=>now},fetch:fetchRecording};
 const player = fs.readFileSync(path.join(__dirname,'../breathing_affirmation_audio/player.js'),'utf8');
 const factory=vm.runInNewContext(player+';createAffirmationNarrator',sandbox);
 const narrator=factory(audio,msg=>notices.push(msg),()=>active,(deck,index)=>deck+'-'+(index+1),{'clarity-1':'newclip123'});
 const flush=()=>new Promise(resolve=>setImmediate(resolve));

 // Preserve explicit opt-in: no voice before the toggle is selected.
 await narrator.prepare('safety',0);
 narrator.sync('safety',0);
 await flush();
 assert.equal(sources.length,0,'Opt-in disabled must remain silent');

 narrator.setEnabled(true);
 narrator.sync('safety',0);
 await flush();
 assert.equal(sources.length,1);
 assert.equal(sources[0].started,true);
 assert.equal(gains[0].output,voiceBus,'Narration must use shared voice mixer');
 assert.notEqual(gains[0].output,context,'Never bypass the master gain');
 assert.equal(gains[0].gain.value,1,'Avoid double voice attenuation');

 narrator.sync('safety',1);
 await flush();
 assert.equal(sources.length,2);
 assert.equal(sources[0].stopped,true,'Next cycle must stop previous voice');
 assert.equal(sources[1].started,true);
 narrator.setEnabled(false);
 assert.equal(sources[1].stopped,true,'Turning affirmations off stops speech immediately');

 narrator.setEnabled(true);
 narrator.sync('release',0);
 narrator.stop();  // Simulate pause/termination before asynchronous decode.
 await flush();
 assert.equal(sources.length,2,'Cancelled preparation may not start audio');

 delayId='clarity-1';
 narrator.sync('clarity',0);
 await flush();
 assert.ok(urls.some(url=>url.endsWith('/clarity-1.mp3?v=newclip123')),'New wording must not play a cached old clip');
 assert.equal(sources.length,2);
 now += 700; // Late beyond the 500ms breath boundary.
 releaseRequest();
 await flush();await flush();
 assert.equal(sources.length,2,'Stale recording cannot play into a later breath');

 audio.isMuted=true;
 narrator.sync('safety',0);
 await flush();
 assert.equal(sources.length,2,'Muted audio cannot create a new source');
 narrator.stop();
 assert.equal(notices.length,0,'Expected non-error states are silent');

 console.log('PASS: opt-in, prefetch, mixer routing, no overlap, stop, stale audio, mute');
 console.log('Downloaded unique recordings during test:',fetchCount);
}
main().catch(e=>{console.error(e);process.exitCode=1});
