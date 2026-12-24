import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
const code=await readFile(new URL('./2_session_state_machine.js',import.meta.url),'utf8');
const {RuminationSessionController,DURATION_PRESETS}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const requested=[],played=[],phases=[],ramps=[],records=[];
globalThis.fetch=async(url,opts)=>{
 requested.push(url);
 if(url.endsWith('/sessions')){records.push(JSON.parse(opts.body));return {ok:true};}
 assert.ok(url.includes('/scripts/'),url);
 const key=url.split('/').at(-1),p=DURATION_PRESETS[key];
 return {ok:true,json:async()=>({cues:[{at_sec:p.phases[1].startSec,phase:'CAPTURE_INDUCE',text:'Listen to the sound.',audio_url:'/voice/3.mp3'}]})};
};
const engine={options:{profile:'headphones'},rampBeatFrequency:(...args)=>ramps.push(args),getBeatHz:()=>10,triggerInterrupt:()=>{},playVoiceCue:async url=>played.push(url),stop:async()=>{}};
for(const key of Object.keys(DURATION_PRESETS)){
 const c=new RuminationSessionController(engine,{onPhaseChange:p=>phases.push(p.id),onWord:()=>{throw Error('Hypnosis must not present object words');}});
 await c.prepare(key);
 const p=DURATION_PRESETS[key];
 for(let sec=0;sec<p.totalSec;sec++)c._step(sec);
 await c._finish();
 assert.deepEqual(phases.splice(0),['INTERRUPT','CAPTURE_INDUCE','REDIRECT']);
 assert.equal(records.at(-1).words_shown,0);
}
assert.equal(played.length,3);
assert.equal(ramps.length,9);
assert.equal(requested.filter(u=>u.includes('sdit-words')).length,0);
console.log('PASS all three full hypnosis timelines: audio induction, zero shuffle requests, zero word events, zero words logged');
