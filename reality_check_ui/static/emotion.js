'use strict';
(()=>{
const $=id=>document.getElementById(id);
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
 const b=$('analyzeEmotion');b.disabled=true;b.setAttribute('aria-busy','true');note('Thinking…');
 try{
   const result=await post('/api/emotion-vs-logic',{trigger,time_of_day:timeContext()});
   $('realityResponse').textContent=result.response || result.objective_reality || '';
   const panel=$('analysis');
   panel.hidden=false;panel.scrollTop=0;note('');
   panel.focus({preventScroll:true});
   const behavior=matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth';
   panel.scrollIntoView({behavior,block:'nearest'});
 }catch(e){note(e.message)}finally{b.disabled=false;b.setAttribute('aria-busy','false')}
});
})();
