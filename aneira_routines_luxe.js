/* ANEIRA Daily Routines / Daily Check-Off — existing toolbox.js, API and presets unchanged. */
(() => {
 'use strict';
 function init(){
  if(document.body.dataset.toolbox!=='routines'||document.body.classList.contains('aneira-routines-luxe'))return;
  const shell=document.querySelector('main.shell'),card=shell?.querySelector('section.card');
  const $=id=>document.getElementById(id);
  const ids=['routine-list','new-routine','edit-routine','delete-routine','routine-select','aneira-preset-picker','routine-dialog','aneira-preset-dialog','message'];
  if(!shell||!card||ids.some(id=>!$(id))||!card.querySelector('.routine-history')){console.error('ANEIRA routine UI hooks missing; original page retained');return;}
  const list=$('routine-list'),toolbar=card.querySelector('.routine-toolbar'),chooser=card.querySelector('.routine-choose'),presets=$('aneira-preset-picker'),history=card.querySelector('.routine-history'),message=$('message');
  if(!toolbar||!chooser)return;
  const page=document.createElement('div');page.className='aneira-routine-dashboard';
  page.innerHTML=`
    <header class="ar-top" aria-label="ANEIRA Daily Tools"><a class="ar-home" href="/dashboard/" aria-label="Return to Member Home">Home</a><a class="ar-account" href="/my-account">My Account</a><div class="ar-header-art" role="img" aria-label="ANEIRA Daily Tools"></div></header>
    <h1 class="ar-page-title">Daily Routines / Daily Check-Off</h1>
    <section class="ar-progress ar-ornate" aria-labelledby="ar-progress-title"><div class="ar-lotus" aria-hidden="true"></div><div class="ar-progress-copy"><h2 id="ar-progress-title">Today's Progress</h2><div class="ar-progress-caption"><strong id="ar-completed">0 of 0</strong><span>steps complete</span></div><div class="ar-track" role="progressbar" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100" aria-label="Today's routine steps completed"><div class="ar-fill"></div></div></div></section>
    <div class="ar-options" aria-label="Routine options">
      <button class="ar-option ar-my-routines" type="button" id="ar-manage-open"><span class="ar-option-art ar-manage-icon" aria-hidden="true"></span><span><strong>My Routines</strong><small>Create · Curate · Edit</small></span></button>
      <button class="ar-option ar-templates" type="button" id="ar-templates-open"><span class="ar-option-art ar-template-icon" aria-hidden="true"></span><span><strong>Routine Templates</strong><small>20 optional presets</small></span></button>
    </div>
    <section class="ar-today ar-ornate" aria-labelledby="ar-today-title"><h2 id="ar-today-title">Today's Routine Steps</h2><div class="ar-list" id="ar-list-slot"></div></section>
    <details class="ar-history ar-ornate" id="ar-history-details"><summary><span class="ar-history-icon" aria-hidden="true"></span><span><strong>Completion History</strong><small>Review previously completed routines</small></span><span class="ar-chevron" aria-hidden="true">›</span></summary><div class="ar-history-content" id="ar-history-slot"></div></details>
    <footer class="ar-footer-art" aria-hidden="true"></footer>
    <dialog id="ar-manager-dialog" class="ar-manager-dialog" aria-labelledby="ar-manager-title"><div class="ar-dialog-heading"><h2 id="ar-manager-title">My Routines</h2><button class="ar-close" type="button" aria-label="Close routine management">×</button></div><p>Create new routines or select a saved routine to edit or delete.</p><div id="ar-manage-slot"></div></dialog>
    <dialog id="ar-template-dialog" class="ar-template-dialog" aria-labelledby="ar-templates-title"><div class="ar-dialog-heading"><h2 id="ar-templates-title">Routine Templates</h2><button class="ar-close" type="button" aria-label="Close templates">×</button></div><p>Choose from 20 optional presets and customize before saving.</p><div id="ar-preset-slot"></div></dialog>
    <div id="ar-message-slot"></div>
  `;
  card.replaceWith(page);
  const goalPanel=document.createElement('section');goalPanel.id='ar-goal-actions';goalPanel.className='ar-goal-actions';goalPanel.hidden=true;
  $('ar-list-slot').append(goalPanel,list);
  const day=()=>{const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');};
  const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
  let goalRows=[],goalCapacity={},refreshing=false;
  async function goalRequest(path,method='GET',body){const r=await fetch('/api/achievement/daily-checkoff'+path,{method,credentials:'same-origin',cache:'no-store',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Could not load goal actions.');return data;}
  function renderGoals(){
   const opened=new Set([...goalPanel.querySelectorAll('details[open]')].map(d=>d.dataset.goal));
   goalPanel.replaceChildren();goalPanel.hidden=!goalRows.length;
   if(!goalRows.length){updateProgress();return;}
   goalPanel.append(make('h3','Goal Actions','ar-goal-heading'));
   const budget=make('form',undefined,'ar-goal-row');
   const label=make('label','Minutes available for goals after routines');
   const mins=make('input');mins.type='number';mins.min='0';mins.max='1440';mins.required=true;mins.value=goalCapacity.available_minutes??'';mins.setAttribute('aria-label','Available goal minutes');
   const save=make('button','Allocate my time');save.type='submit';
   label.append(mins);budget.append(label,save);goalPanel.append(budget);
   budget.onsubmit=async e=>{e.preventDefault();save.disabled=true;try{const x=await goalRequest('/capacity','PUT',{minutes:Number(mins.value),local_date:day()});goalRows=x.goals||[];goalCapacity=x.capacity||{};renderGoals();}catch(err){message.textContent=err.message;}finally{save.disabled=false;}};
   const optional=make('details',undefined,'ar-routine-details');optional.append(make('summary','Additional eligible work'));
   let optionalCount=0;
   for(const group of goalRows){
    const details=make('details',undefined,'ar-routine-details');details.dataset.goal=group.goal_id;details.open=opened.has(group.goal_id)||goalRows.length===1;
    const summary=make('summary');summary.append(make('strong',group.title,'ar-routine-name'),make('small',group.actions.filter(a=>a.completed).length+' / '+group.actions.length,'ar-routine-count'));details.append(summary);
    const steps=make('div',undefined,'ar-goal-steps'),extra=make('div',undefined,'ar-goal-steps');
    for(const action of group.actions){
     const row=make('div',undefined,'ar-goal-row'),label=make('label',undefined,'ar-goal-check'),input=make('input');input.type='checkbox';input.checked=action.completed;input.disabled=!action.eligible;input.setAttribute('aria-label','Complete '+action.title);label.append(input,make('span',action.title));row.append(label,make('small',action.milestone+(action.estimated_minutes?' · '+action.estimated_minutes+' min':''),'ar-goal-meta'));
     const send=async(progress)=>{input.disabled=true;try{await goalRequest('/'+encodeURIComponent(action.id),'POST',{progress,local_date:day(),request_id:crypto.randomUUID?crypto.randomUUID():String(Date.now())+Math.random()});await loadGoals();}catch(e){input.checked=action.completed;input.disabled=!action.eligible;message.textContent=e.message;}};
     input.onchange=()=>send(100);
     if(action.eligible){const partial=make('select');partial.setAttribute('aria-label','Progress for '+action.title);for(const p of [0,25,50,75,100].filter(p=>p>=action.progress)){const option=make('option',p+'%');option.value=String(p);partial.append(option);}if(![0,25,50,75,100].includes(action.progress)){const option=make('option',action.progress+'%');option.value=String(action.progress);partial.prepend(option);}partial.value=String(action.progress);partial.onchange=()=>send(Number(partial.value));row.append(partial);}
     else if(action.completed)row.append(make('small','Completed','ar-goal-meta'));
     // Keep approved actions visible before a member chooses a daily time budget.
     if(action.allocation_status==='optional'){extra.append(row);optionalCount++;}
     else steps.append(row);
    }
    if(steps.childElementCount){details.append(steps);goalPanel.append(details);}
    if(extra.childElementCount){optional.append(make('h4',group.title),extra);}
   }
   if(optionalCount)goalPanel.append(optional);
   updateProgress();
  }
  async function loadGoals(){if(refreshing)return;refreshing=true;try{const x=await goalRequest('?local_date='+day());goalRows=x.goals||[];goalCapacity=x.capacity||{};renderGoals();}catch(e){goalPanel.hidden=false;goalPanel.replaceChildren(make('p',e.message));const retry=make('button','Retry goal actions');retry.type='button';retry.onclick=loadGoals;goalPanel.append(retry);}finally{refreshing=false;}}

  $('ar-history-slot').append(history);
  $('ar-manage-slot').append(toolbar,chooser);
  $('ar-preset-slot').append(presets);
  $('ar-message-slot').append(message);
  const manager=$('ar-manager-dialog'),templates=$('ar-template-dialog');
  $('ar-manage-open').addEventListener('click',()=>manager.showModal());
  $('ar-templates-open').addEventListener('click',()=>templates.showModal());
  for(const dialog of [manager,templates]){
   dialog.querySelector('.ar-close').addEventListener('click',()=>dialog.close());
   dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});
  }
  manager.addEventListener('click',e=>{if(e.target.closest('#new-routine,#edit-routine'))manager.close();},{capture:true});
  const presetSelect=$('aneira-preset-select');
  presetSelect?.addEventListener('change',()=>{if(presetSelect.value!=='')templates.close();},{capture:true});
  function updateProgress(){
   const boxes=[...list.querySelectorAll('.routine-item .routine-step input[type=checkbox]')],goalBoxes=[...goalPanel.querySelectorAll('.ar-goal-check input[type=checkbox]')].filter(x=>!x.closest('details')||x.closest('details').dataset.goal),allBoxes=[...boxes,...goalBoxes],done=allBoxes.filter(x=>x.checked).length;
   $('ar-completed').textContent=done+' of '+allBoxes.length;
   const pct=allBoxes.length?Math.round(done/allBoxes.length*100):0;
   page.querySelector('.ar-track').setAttribute('aria-valuenow',String(pct));
   page.querySelector('.ar-fill').style.width=pct+'%';
   list.querySelectorAll('.routine-item').forEach(item=>{
    const steps=[...item.querySelectorAll('.routine-step input[type=checkbox]')],completed=steps.filter(x=>x.checked).length;
    const count=item.querySelector('.ar-routine-count'),mark=item.querySelector('.ar-routine-indicator');
    if(count)count.textContent=completed+' / '+steps.length;
    if(mark)mark.classList.toggle('complete',steps.length>0&&completed===steps.length);
   });
  }
  function decorate(){
   for(const item of list.querySelectorAll(':scope > .routine-item')){
    if(item.dataset.aneiraLuxe==='1')continue;
    item.dataset.aneiraLuxe='1';
    const heading=item.querySelector('h2');if(!heading)continue;
    const details=document.createElement('details');details.className='ar-routine-details';
    const summary=document.createElement('summary'),mark=document.createElement('span'),title=document.createElement('strong'),count=document.createElement('small'),arrow=document.createElement('span');
    mark.className='ar-routine-indicator';mark.setAttribute('aria-hidden','true');
    title.className='ar-routine-name';title.textContent=heading.textContent;
    count.className='ar-routine-count';count.setAttribute('aria-label','Steps checked off');
    arrow.className='ar-chevron';arrow.setAttribute('aria-hidden','true');arrow.textContent='›';
    summary.append(mark,title,count,arrow);heading.remove();
    const children=document.createElement('div');children.className='ar-step-list';
    for(const child of [...item.children])children.append(child);
    details.append(summary,children);item.append(details);
   }
   updateProgress();
  }
  const observer=new MutationObserver(decorate);observer.observe(list,{childList:true});
  list.addEventListener('change',e=>{if(e.target.matches('.routine-step input[type=checkbox]')){queueMicrotask(updateProgress);setTimeout(updateProgress,650);}});
  document.body.classList.add('aneira-routines-luxe');
  decorate();loadGoals();window.addEventListener('pageshow',loadGoals);document.addEventListener('visibilitychange',()=>{if(!document.hidden)loadGoals();});
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();