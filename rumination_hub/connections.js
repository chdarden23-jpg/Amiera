// Existing same-origin member session; no credentials in browser code.
const csrf=()=>{const value=document.cookie.split('; ').find(part=>part.startsWith('aneira_csrf='));return value?decodeURIComponent(value.slice('aneira_csrf='.length)):''};
// Owner configuration: assign approved playable audio URLs independently.
// null is intentional; do not substitute another recording.
export const audioAssets={
 hypnosis:{
  'Quiet the Overthinking':null,
  'Break the Thought Loop':null,
  'Release the Trauma Bond':null,
  'Emotional Reset':null,
  'Reclaim Your Control':null
 },
 shuffleMusic:null
};
export const connections={
 homeURL:'/member-home',
 realityCheck:async({thought,history,signal})=>{
  const response=await fetch('/api/rumination/reality-check',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-ANEIRA-CSRF':csrf()},body:JSON.stringify({thought,history}),signal});
  if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(typeof body.detail==='string'?body.detail:'Reality Check temporarily unavailable.')}
  const body=await response.json();if(typeof body.response!=='string'||!body.response.trim())throw new Error('Reality Check returned no response.');
  return body.response;
 },
 // Only the explicitly configured slot is returned. No fallback, gain changes, or audio generation.
 hypnosisSource:async(sessionName,{signal})=>{signal?.throwIfAborted();return audioAssets.hypnosis[sessionName]??null},
 shuffleMusicSource:async({signal})=>{signal?.throwIfAborted();return audioAssets.shuffleMusic}
};
