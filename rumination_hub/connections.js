// Existing same-origin member session; no credentials in browser code.
const csrf=()=>{const value=document.cookie.split('; ').find(part=>part.startsWith('aneira_csrf='));return value?decodeURIComponent(value.slice('aneira_csrf='.length)):''};
export const connections={
 homeURL:'/member-home',
 realityCheck:async({thought,signal})=>{
  const response=await fetch('/api/rumination/reality-check',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-ANEIRA-CSRF':csrf()},body:JSON.stringify({thought}),signal});
  if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(typeof body.detail==='string'?body.detail:'Reality Check temporarily unavailable.')}
  const body=await response.json();if(typeof body.response!=='string'||!body.response.trim())throw new Error('Reality Check returned no response.');
  return body.response;
 },
 // No approved production URLs have yet been identified. Do not invent or substitute assets.
 hypnosisSource:null,
 shuffleMusicSource:null
};
