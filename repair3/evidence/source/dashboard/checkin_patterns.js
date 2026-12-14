
(()=>{'use strict';const $=id=>document.getElementById(id);
 const endpoint='/api/private-dashboard/';let checkinData=null,toolboxData=null;
 const status=[];
 async function json(path){const r=await fetch(endpoint+path,{credentials:'same-origin',cache:'no-store'});if(!r.ok)throw Error('Unable to load '+path.replace(/-/g,' '));return r.json();}
 function text(id,value){$(id).textContent=String(value);}
 function populateCheckins(data){
  checkinData=data;
  text('streak',Number(data.streak||0)+' days');text('count',Number(data.count||0));
  for(const key of ['energy','stress','clarity','physical']){
   const plot=$(key+'-bars');plot.replaceChildren();
   const vals=(data.days||[]).slice(0,14).reverse().map(row=>row[key]).filter(v=>v!==null&&v!==undefined&&v!==''&&Number.isFinite(Number(v))).map(Number);
   text(key,vals.length?(vals.reduce((a,b)=>a+b,0)/vals.length).toFixed(1)+'/10':'—');
   for(const value of vals){const bar=document.createElement('div');bar.className='bar';bar.style.height=(Math.max(0,Math.min(10,value))*10)+'%';bar.title=value+'/10';plot.appendChild(bar);}
  }
  for(const key of ['feelings','focus']){
   const target=$(key);target.replaceChildren();const counts=new Map();
   for(const row of data.days||[])for(const item of Array.isArray(row[key])?row[key]:[]){const name=String(item).trim();if(name)counts.set(name,(counts.get(name)||0)+1);}
   for(const [name,count] of [...counts.entries()].sort((a,b)=>b[1]-a[1]).slice(0,7)){
    const el=document.createElement('div');el.className='row';const left=document.createElement('span');left.textContent=name;
    const right=document.createElement('strong');right.textContent=count+' '+(count===1?'day':'days');el.append(left,right);target.append(el);
   }
   if(!counts.size){const empty=document.createElement('p');empty.textContent='No recorded '+(key==='feelings'?'feelings':'focus areas')+' yet.';target.appendChild(empty);}
  }
  if(!data.count)status.push('Your patterns will appear here as you complete daily check-ins.');
 }
 function populateToolbox(data){
  toolboxData=data;
  text('reflections-recorded',data.daily_reflections_recorded??0);
  text('active-goals',data.goals_active??0);
  text('completed-goals',data.goals_completed??0);
  text('routine-steps',data.routine_steps_completed??0);
 }
 async function load(){
  // Independent requests: a failed toolbox summary must never erase saved check-in metrics.
  const [checks,tools]=await Promise.allSettled([json('universal-checkin-patterns'),json('toolbox-patterns')]);
  if(checks.status==='fulfilled')populateCheckins(checks.value);else status.push('Check-in data: '+checks.reason.message);
  if(tools.status==='fulfilled')populateToolbox(tools.value);else status.push('Daily Toolbox data: '+tools.reason.message);
  try{const pattern=await json('affirmation-patterns');text('ai-calibrations',pattern.total);
   for(const [id,values] of [['ai-midday-states',pattern.midday_states],['ai-top-needs',pattern.top_needs]]){
    const root=$(id);root.replaceChildren();if(!values.length){const p=document.createElement('p');p.className='ai-mini';p.textContent='No entries yet.';root.append(p);}
    for(const [label,n] of values){const line=document.createElement('div');line.className='ai-small-row';const name=document.createElement('span');name.textContent=label;const count=document.createElement('strong');count.textContent=String(n);line.append(name,count);root.append(line);}
   }
  }catch(error){status.push('Affirmation patterns could not load.');}

  try{const response=await fetch('/api/grief/state',{credentials:'same-origin',cache:'no-store'});if(response.ok){const grief=await response.json();text('grief-chapters',grief.completed.length);const completed=(grief.logs||[]).filter(x=>['completed','extracted','locked'].includes(x.action)).length;const scored=Object.keys(grief.assessments||{}).length;text('grief-summary',completed+' completed exercise records · '+scored+' assessment types scored');}else{text('grief-summary','Grief Hub summary unavailable.');}}catch(error){text('grief-summary','Grief Hub summary unavailable.');}
  $('message').textContent=status.join(' ');
 }
 $('am-print-patterns').addEventListener('click',()=>window.print());
 $('am-download-patterns').addEventListener('click',async()=>{
  try{
   const [checks,tools]=await Promise.all([json('universal-checkin-patterns'),json('toolbox-patterns')]);
   const byCheckin=new Map((checks.days||[]).map(x=>[x.date,x]));const byDate=new Map((tools.days||[]).map(x=>[x.date,x]));
   const dates=[...new Set([...byCheckin.keys(),...byDate.keys()])].sort().reverse();
   const cols=['date','feelings','focus','energy','stress','clarity','physical','sleep_hours','sleep_quality','daily_checkins','daily_reflections','routine_steps_completed','goal_updates','goal_steps_completed'];
   const quote=value=>'"'+String(Array.isArray(value)?value.join('; '):value??'').replace(/"/g,'""')+'"';
   const rows=[cols.join(','),...dates.map(day=>cols.map(key=>quote(key==='date'?day:(byCheckin.get(day)||{})[key]??(byDate.get(day)||{})[key])).join(','))];
   const blob=new Blob([rows.join('\r\n')],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob);
   const link=document.createElement('a');link.href=url;link.download='aneira-patterns.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }catch(error){$('message').textContent=error.message;}
 });
 load();
})();
