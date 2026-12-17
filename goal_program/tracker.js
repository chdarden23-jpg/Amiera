'use strict';
(() => {
 const $=id=>document.getElementById(id);
 const status=$('status'), form=$('form'), dialog=$('editor');
 let tab='active', current=null, model=null;
 const names={milestone:'Milestone',rhythm:'Rhythm',boundary:'Boundary'};
 const marks={completed:'Completed',low_capacity:'Low capacity',paused:'Paused',unlogged:'Unlogged'};
 const node=(name,text,cls)=>{const e=document.createElement(name);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
 const day=()=>{const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')};
 const api='/api/goal-tracker';
 async function call(path,method='GET',payload){
  const r=await fetch(api+path,{method,credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:payload===undefined?undefined:JSON.stringify(payload)});
  const body=await r.json();if(!r.ok)throw new Error(typeof body.detail==='string'?body.detail:'Unable to save this change.');return body;
 }
 function button(label,fn,css){const b=node('button',label,css);b.type='button';b.onclick=()=>Promise.resolve(fn()).catch(e=>{status.textContent=e.message});return b}
 function open(g){
  if(!model)return;
  current=g?.id||null;form.reset();$('form-status').textContent='';
  $('editor-heading').textContent=current?'Edit Goal':'New Goal';
  const r=g?.record||{};
  for(const name of ['title','category','description','full_step_label','low_capacity_step_label','if_then_rule','target_date','checkpoint_date']){
   form.elements[name].value=r[name]|| (name==='low_capacity_step_label'?r.fallback||'':'');
  }
  form.elements.status.value=['active','someday','paused','completed','archived'].includes(r.status)?r.status:(g?.section||'active');
  form.elements.goal_type.value=g?.goal_type||'milestone';
  form.elements.weekly_target_days.value=r.weekly_target_days||4;
  form.elements.steps.value=(r.steps||[]).map(s=>s.title).join('\n');
  const chosen=r.linked_routine_ids||[r.routine_id].filter(Boolean);
  $('routines').replaceChildren(node('legend','Linked Daily Routines'));
  for(const routine of model.routines){
    const label=node('label'),field=node('input');field.type='checkbox';field.name='routine';field.value=routine.id;field.checked=chosen.includes(routine.id);label.append(field,document.createTextNode(routine.name));$('routines').append(label);
  }
  if(!model.routines.length)$('routines').append(node('p','No daily routines yet.'));
  dialog.showModal();
 }
 async function log(g, fields){
  await call('/'+encodeURIComponent(g.id)+'/log','POST',{date:day(),...fields});await refresh();status.textContent='Progress saved.';
 }
 function render(){
  const root=$('goals');root.replaceChildren();
  $('capacity').textContent=model.capacity.rationale;
  const cards=new Map(model.cards.map(c=>[c.goal_id,c]));
  const list=model.goals.filter(g=>g.section===tab);
  if(!list.length)root.append(node('p','No '+(tab==='someday'?'planned':tab)+' goals.','panel'));
  for(const g of list){
   const r=g.record,c=cards.get(g.id),panel=node('article',undefined,'panel');
   const head=node('div',undefined,'goal-head');head.append(node('h2',r.title),button('Edit',()=>open(g)));panel.append(head);
   panel.append(node('p',[names[g.goal_type],r.category,g.status_label==='paused'?'Paused':null].filter(Boolean).join(' · '),'eyebrow'));
   if(r.description)panel.append(node('p',r.description));
   if(r.if_then_rule)panel.append(node('p',r.if_then_rule));
   if(r.target_date)panel.append(node('p','Target '+r.target_date));
   if(c){panel.append(node('p',c.using_low_capacity?'Low-capacity step: '+c.recommended_step:'Today’s step: '+c.recommended_step));}
   if(c?.linked_routine_ids?.length||r.routine_id||(r.linked_routine_ids||[]).length){
    const ids=r.linked_routine_ids||[r.routine_id];panel.append(node('p','Linked: '+model.routines.filter(x=>ids.includes(x.id)).map(x=>x.name).join(', '),'eyebrow'));
   }
   const progress=node('div',undefined,'progress'), meter=node('progress');meter.max=100;meter.value=g.progress_percent;meter.setAttribute('aria-label','Goal progress');
   progress.append(meter,node('span',String(g.progress_percent)+'%'));panel.append(progress);
   const strip=node('div',undefined,'strip');strip.setAttribute('aria-label','Last fourteen days');
   for(const date of g.strip){const cell=node('span',undefined,date.tone);cell.title=date.date+': '+marks[date.status];cell.setAttribute('aria-label',cell.title);strip.append(cell);}
   panel.append(strip);
   if(tab==='active'||tab==='someday'){
    if(g.goal_type==='milestone')for(const s of r.steps||[]){
      const label=node('label',undefined,'step'),ck=node('input');ck.type='checkbox';ck.checked=!!s.done;ck.onchange=()=>log(g,{step_id:s.id,done:ck.checked}).catch(e=>{ck.checked=!ck.checked;status.textContent=e.message});label.append(ck,document.createTextNode(s.title));panel.append(label);
    }
    if(tab==='active'){
     const actions=node('div',undefined,'actions');actions.append(button('Log completion',()=>log(g,{status:'completed'}),'gold'));
     if(c?.can_toggle_low_capacity)actions.append(button('Log low-capacity step',()=>log(g,{status:'low_capacity'})));
     actions.append(button('Defer action',()=>log(g,{status:'paused'})));panel.append(actions);
    }
   }
   root.append(panel);
  }
  const panel=$('report'),p=model.patterns;panel.replaceChildren();
  panel.append(node('p','Show-up rate: '+p.overall_show_up_rate+'%'));
  if(!p.insights.length)panel.append(node('p','Patterns appear as you log progress.'));
  for(const i of p.insights){panel.append(node('h3',i.headline),node('p',i.detail));}
 }
 async function refresh(){model=await call('?local_date='+day());render()}
 $('new').onclick=()=>open(null);$('close').onclick=()=>dialog.close();
 $('tabs').onclick=e=>{const b=e.target.closest('[data-tab]');if(!b||!model)return;tab=b.dataset.tab;for(const x of $('tabs').querySelectorAll('button'))x.setAttribute('aria-pressed',String(x===b));render()};
 form.onsubmit=async e=>{
  e.preventDefault();$('save').disabled=true;$('form-status').textContent='';
  const fd=new FormData(form),o=Object.fromEntries(fd);
  const body={...o,steps:o.steps.split('\n').map(s=>s.trim()).filter(Boolean),weekly_target_days:Number(o.weekly_target_days),target_date:o.target_date||null,checkpoint_date:o.checkpoint_date||null,linked_routine_ids:fd.getAll('routine')};
  delete body.routine;
  try{await call(current?'/'+encodeURIComponent(current):'',current?'PUT':'POST',body);dialog.close();await refresh();status.textContent='Goal saved.';}catch(e){$('form-status').textContent=e.message}finally{$('save').disabled=false}
 };
 window.addEventListener('aneira:goals-refresh',()=>{refresh().catch(e=>{status.textContent=e.message;});});
 window.addEventListener('aneira:goal-create',()=>{if(model)open(null);});
 window.addEventListener('aneira:goal-edit',event=>{
   const id=String(event.detail?.id||'');
   const goal=model?.goals?.find(g=>String(g.id)===id);
   if(goal){open(goal);}else{status.textContent='Goal unavailable. Refresh and try again.';}
 });
 refresh().catch(e=>{status.textContent=e.message;$('capacity').textContent='';});
})();
