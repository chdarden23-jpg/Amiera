'use strict';
(()=>{
const $=id=>document.getElementById(id);
let currentId=null,anchor=null;
function note(message){$('emotionStatus').textContent=message}
async function post(url,data={}){
 let response;
 try{response=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify(data)})}
 catch(e){throw Error('Connection unavailable. Please retry.');}
 const value=await response.json().catch(()=>({}));
 if(!response.ok)throw Error(value.detail||'Unable to complete the request.');
 return value;
}
function timeContext(){const now=new Date();return new Intl.DateTimeFormat(undefined,{weekday:'long',hour:'numeric',minute:'2-digit',timeZoneName:'short'}).format(now)}
$('analyzeEmotion').addEventListener('click',async()=>{
 const trigger=$('emotionText').value.trim();if(trigger.length<15){note('Include the triggering event and what keeps replaying.');return}
 const b=$('analyzeEmotion');b.disabled=true;b.setAttribute('aria-busy','true');note('Separating attachment, assumptions, and objective details.');
 try{
   const result=await post('/api/emotion-vs-logic',{trigger,time_of_day:timeContext()});
   currentId=result.analysis_id;anchor=result.logic_anchor;
   for(const key of ['attachment_pull','cognitive_trap','objective_reality','logic_anchor']){const field=$(key);field.textContent=result[key]||'';field.closest('article').hidden=!field.textContent.trim();}
   $('anchorBreathing').disabled=!anchor;
   $('analysis').hidden=false;note('');$('analysis').scrollIntoView({behavior:'smooth',block:'start'});
 }catch(e){note(e.message)}finally{b.disabled=false;b.setAttribute('aria-busy','false')}
});
async function save(){if(!currentId){note('Complete the breakdown first.');return false}await post('/api/emotion-vs-logic/'+encodeURIComponent(currentId)+'/save');return true}
$('saveEmotion').addEventListener('click',async()=>{try{if(await save())note('Analysis saved to your private Vault.')}catch(e){note(e.message)}});
$('anchorBreathing').addEventListener('click',async()=>{
 try{if(await save()){
   // The breathing-page extension displays this member-owned anchor without
   // altering ANEIRA's original breathing orb or session behavior.
   window.location.assign('/breathing-bubble/?anchor_ref='+encodeURIComponent(currentId));
 }}catch(e){note(e.message)}
});
$('unpackEmotion').addEventListener('click',()=>{if(!currentId){note('Complete the breakdown first.');return}window.location.assign('/rumination-hub?source='+encodeURIComponent(currentId))});
})();
