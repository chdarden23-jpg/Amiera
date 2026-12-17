'use strict';
(()=>{
const $=id=>document.getElementById(id);
const history=[];
function note(message){$('emotionStatus').textContent=message}
async function post(url,data={}){
 let response;
 try{response=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify(data)})}
 catch(e){throw Error('Connection unavailable. Please retry.');}
 const value=await response.json().catch(()=>({}));
 if(!response.ok)throw Error(typeof value.detail==='string'?value.detail:'Unable to complete the request.');
 return value;
}
function timeContext(){const now=new Date();return new Intl.DateTimeFormat(undefined,{weekday:'long',hour:'numeric',minute:'2-digit',timeZoneName:'short'}).format(now)}
function appendTurn(text,member){
 const node=document.createElement('p');
 node.style.margin='0 0 .85em';
 if(member){node.style.fontStyle='italic';node.style.opacity='.82'}
 node.textContent=(member?'You: ':'')+text;
 $('realityResponse').append(node);
 return node;
}
$('analyzeEmotion').addEventListener('click',async()=>{
 const input=$('emotionText'),b=$('analyzeEmotion');
 const trigger=input.value.trim();
 if(trigger.length<2){note('Enter a thought or reply.');return}
 b.disabled=true;b.setAttribute('aria-busy','true');note('Thinking…');
 try{
   const result=await post('/api/emotion-vs-logic',{trigger,time_of_day:timeContext(),history:history.slice(-12)});
   const reply=result.response || result.objective_reality || '';
   if(!reply.trim())throw Error('Reality Check did not return an answer. Please retry.');
   history.push({role:'user',text:trigger},{role:'model',text:reply});
   appendTurn(trigger,true);const latest=appendTurn(reply,false);
   if(input.value.trim()===trigger)input.value='';
   input.placeholder=result.needs_context?'Add the background or answer ANEIRA’s question…':'Write a follow-up…';
   const panel=$('analysis');
   panel.hidden=false;note('');
   panel.focus({preventScroll:true});
   panel.scrollTop=latest.getBoundingClientRect().top-panel.getBoundingClientRect().top+panel.scrollTop;
   const behavior=matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth';
   panel.scrollIntoView({behavior,block:'nearest'});
 }catch(e){note(e.message)}finally{b.disabled=false;b.setAttribute('aria-busy','false')}
});
})();
