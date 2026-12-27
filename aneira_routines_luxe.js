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
    <header class="ar-top" aria-label="ANEIRA"><div class="ar-header-art" role="img" aria-label="ANEIRA">ANEIRA™</div></header>
    <section class="ar-frame"><h1 class="ar-page-title">Daily Check-Off</h1>
    <section class="ar-calendar ar-ornate" aria-label="Choose calendar date"><div class="ar-calendar-nav"><button id="ar-prev-day" type="button" aria-label="Previous day">‹</button><input id="ar-date" type="date" aria-label="Calendar date"><button id="ar-today-btn" type="button">Today</button><button id="ar-next-day" type="button" aria-label="Next day">›</button></div><div id="ar-date-strip" class="ar-date-strip"></div></section>
    <section class="ar-progress ar-ornate" aria-labelledby="ar-progress-title"><div class="ar-progress-copy"><h2 id="ar-progress-title">Today's Progress</h2><div class="ar-progress-caption"><strong id="ar-completed">0 of 0</strong><span>steps complete</span></div></div><div class="ar-progress-meter"><div class="ar-track" role="progressbar" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100" aria-label="Today's routine steps completed"><div class="ar-fill"></div></div><strong id="ar-percent">0%</strong></div></section>
    <section class="ar-today" aria-labelledby="ar-today-title"><div class="ar-list" id="ar-list-slot"></div></section>
    <div class="ar-options" aria-label="Routine options">
      <button class="ar-option ar-my-routines" type="button" id="ar-manage-open">Manage Routines</button>
      <button class="ar-option ar-templates" type="button" id="ar-templates-open">Routine Templates</button>
      <button class="ar-option" type="button" id="ar-history-open">Completion History</button>
    </div>
    <div id="ar-message-slot"></div></section>
    <footer class="ar-footer"><a href="/achievement-center">My Goals</a><a href="/daily-routines" aria-current="page">Daily Check-Off</a><a href="/dashboard/">Home</a></footer>
    <dialog id="ar-history-details" class="ar-manager-dialog" aria-labelledby="ar-history-title"><div class="ar-dialog-heading"><h2 id="ar-history-title">Completion History</h2><button class="ar-close" type="button" aria-label="Close history">×</button></div><div class="ar-history-content" id="ar-history-slot"></div></dialog>
    <dialog id="ar-manager-dialog" class="ar-manager-dialog" aria-labelledby="ar-manager-title"><div class="ar-dialog-heading"><h2 id="ar-manager-title">My Routines</h2><button class="ar-close" type="button" aria-label="Close routine management">×</button></div><p>Create new routines or select a saved routine to edit or delete.</p><div id="ar-manage-slot"></div></dialog>
    <dialog id="ar-template-dialog" class="ar-template-dialog" aria-labelledby="ar-templates-title"><div class="ar-dialog-heading"><h2 id="ar-templates-title">Routine Templates</h2><button class="ar-close" type="button" aria-label="Close templates">×</button></div><p>Choose from 20 optional presets and customize before saving.</p><div id="ar-preset-slot"></div></dialog>
  `;
  card.replaceWith(page);
  const goalPanel=document.createElement('section');goalPanel.id='ar-goal-actions';goalPanel.className='ar-goal-actions';
  const routineView=document.createElement('div');routineView.id='ar-calendar-routines';
  const milestonePanel=document.createElement('section');milestonePanel.id='ar-milestones';milestonePanel.className='ar-goal-actions';
  // Keep canonical toolbox controls mounted for routine editing and presets, but present a single calendar list.
  list.hidden=true;routineView.className='ar-data-section';goalPanel.classList.add('ar-data-section');milestonePanel.classList.add('ar-data-section');$('ar-list-slot').append(routineView,goalPanel,milestonePanel,list);
  const day=()=>{const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');};
  const shift=(iso,n)=>{const d=new Date(iso+'T12:00:00');d.setDate(d.getDate()+n);return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');};
  const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
  let selected=day(),requestNo=0,calendarData=null;
  async function request(path,method='GET',body){const r=await fetch(path,{method,credentials:'same-origin',cache:'no-store',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Unable to load calendar.');return data;}
  function updateProgress(){
    const boxes=[...routineView.querySelectorAll('input[type=checkbox]'),...goalPanel.querySelectorAll('input[type=checkbox]')],done=boxes.filter(x=>x.checked).length;
    $('ar-completed').textContent=done+' of '+boxes.length;const pct=boxes.length?Math.round(done/boxes.length*100):0;
    page.querySelector('.ar-track').setAttribute('aria-valuenow',String(pct));page.querySelector('.ar-fill').style.width=pct+'%';$('ar-percent').textContent=pct+'%';
  }
  function renderDate(){ $('ar-date').value=selected;const strip=$('ar-date-strip');strip.replaceChildren();for(let n=-new Date(selected+'T12:00:00').getDay(),end=n+6;n<=end;n++){const iso=shift(selected,n),d=new Date(iso+'T12:00:00'),b=make('button',undefined);b.type='button';b.setAttribute('aria-label',d.toLocaleDateString(undefined,{dateStyle:'full'}));b.setAttribute('aria-pressed',String(iso===selected));b.append(make('small',d.toLocaleDateString(undefined,{weekday:'short'})),make('strong',String(d.getDate())));b.onclick=()=>choose(iso);strip.append(b);} $('ar-progress-title').textContent=selected===day()?"Today's Progress":'Progress for '+new Date(selected+'T12:00:00').toLocaleDateString(undefined,{month:'short',day:'numeric'});const label=$('ar-today-title');if(label)label.textContent='Recurring Routines';}
  function group(parent,title,count,id,steps){const d=make('details',undefined,'ar-routine-details');d.dataset.group=id;d.open=openGroups.has(id);if(!renderedGroups.has(id))d.open=id.startsWith('goal-');const summary=make('summary');summary.append(make('strong',title,'ar-routine-name'),make('small',count,'ar-routine-count'));d.append(summary,steps);parent.append(d);renderedGroups.add(id);}
  let openGroups=new Set(),renderedGroups=new Set();
  function renderCalendar(data){openGroups=new Set([...page.querySelectorAll('details[data-group][open]')].map(x=>x.dataset.group));routineView.replaceChildren();goalPanel.replaceChildren();milestonePanel.replaceChildren();const today=selected===day();
    routineView.append(make('h2','Recurring Routines','ar-goal-heading'));routineView.firstChild.id='ar-today-title';if(!data.routines.length)routineView.append(make('p','No routines scheduled for this date.','routine-empty'));
    for(const routine of data.routines){const items=make('div',undefined,'ar-step-list');for(const step of routine.steps){const label=make('label',undefined,'routine-step'),cb=make('input');cb.type='checkbox';cb.checked=step.completed;cb.disabled=!today;label.append(cb,make('span',step.text));items.append(label);cb.onchange=async()=>{cb.disabled=true;try{await request('/api/private-dashboard/routines/check-off','POST',{routine_id:routine.id,step_id:step.id,local_date:selected,completed:cb.checked});await loadCalendar();}catch(e){message.textContent=e.message;cb.checked=!cb.checked;cb.disabled=false;}};}group(routineView,routine.name,routine.steps.filter(x=>x.completed).length+' / '+routine.steps.length,'routine-'+routine.id,items);}
    goalPanel.append(make('h3','Dated Goal Actions','ar-goal-heading'));if(!data.goals.length)goalPanel.append(make('p','No approved goal actions for this date.'));
    for(const g of data.goals){const items=make('div',undefined,'ar-goal-steps');for(const action of g.actions){const row=make('div',undefined,'ar-goal-row'),label=make('label',undefined,'ar-goal-check'),cb=make('input');cb.type='checkbox';cb.checked=action.completed;cb.disabled=!today||!action.eligible;label.append(cb,make('span',action.title));row.append(label,make('small',[action.milestone,action.overdue?'Overdue':action.scheduled_date||'Unscheduled'].filter(Boolean).join(' · '),'ar-goal-meta'));cb.onchange=async()=>{cb.disabled=true;try{await request('/api/achievement/daily-checkoff/'+encodeURIComponent(action.id),'POST',{progress:100,local_date:selected,request_id:crypto.randomUUID?crypto.randomUUID():String(Date.now())+Math.random()});await loadCalendar();}catch(e){message.textContent=e.message;cb.checked=action.completed;cb.disabled=!action.eligible;}};if(today&&action.eligible){const partial=make('select');partial.setAttribute('aria-label','Progress for '+action.title);for(const p of [...new Set([action.progress,25,50,75,100])].filter(p=>p>=action.progress)){const o=make('option',p+'%');o.value=String(p);partial.append(o);}partial.value=String(action.progress);partial.onchange=async()=>{try{await request('/api/achievement/daily-checkoff/'+encodeURIComponent(action.id),'POST',{progress:Number(partial.value),local_date:selected,request_id:crypto.randomUUID?crypto.randomUUID():String(Date.now())+Math.random()});await loadCalendar();}catch(e){message.textContent=e.message;}};row.append(partial);}items.append(row);}group(goalPanel,g.title,g.actions.filter(a=>a.completed).length+' / '+g.actions.length,'goal-'+g.goal_id,items);}
    milestonePanel.append(make('h3','Upcoming Milestones','ar-goal-heading'));if(!data.milestones.length)milestonePanel.append(make('p','No upcoming milestones in this date range.'));for(const m of data.milestones){const a=make('a',m.date+' · '+m.title);a.href='/achievement-center/goals/'+encodeURIComponent(m.goal_id)+'/milestones/'+encodeURIComponent(m.id);milestonePanel.append(a,make('small',m.goal_title||''));}
    updateProgress();
  }
  async function loadCalendar(){const number=++requestNo;try{const x=await request('/api/achievement/calendar?local_date='+encodeURIComponent(selected)+'&reference_date='+day());if(number===requestNo){calendarData=x;renderCalendar(x);}}catch(e){if(number===requestNo){message.textContent=e.message;routineView.replaceChildren(make('p','Calendar could not load.'));const retry=make('button','Retry');retry.onclick=loadCalendar;routineView.append(retry);}}}
  function choose(iso){selected=iso;renderDate();loadCalendar();}
  $('ar-date').onchange=e=>choose(e.target.value||day());$('ar-prev-day').onclick=()=>choose(shift(selected,-1));$('ar-next-day').onclick=()=>choose(shift(selected,1));$('ar-today-btn').onclick=()=>choose(day());renderDate();
  $('ar-history-slot').append(history);
  $('ar-manage-slot').append(toolbar,chooser);
  $('ar-preset-slot').append(presets);
  $('ar-message-slot').append(message);
  const manager=$('ar-manager-dialog'),templates=$('ar-template-dialog'),historyDialog=$('ar-history-details');$('ar-history-open').addEventListener('click',()=>historyDialog.showModal());
  $('ar-manage-open').addEventListener('click',()=>manager.showModal());
  $('ar-templates-open').addEventListener('click',()=>templates.showModal());
  for(const dialog of [manager,templates,historyDialog]){
   dialog.querySelector('.ar-close').addEventListener('click',()=>dialog.close());
   dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});
  }
  manager.addEventListener('click',e=>{if(e.target.closest('#new-routine,#edit-routine'))manager.close();},{capture:true});
  const presetSelect=$('aneira-preset-select');
  presetSelect?.addEventListener('change',()=>{if(presetSelect.value!=='')templates.close();},{capture:true});
  const observer=new MutationObserver(()=>loadCalendar());observer.observe(list,{childList:true});
  document.body.classList.add('aneira-routines-luxe');
  loadCalendar();window.addEventListener('pageshow',loadCalendar);document.addEventListener('visibilitychange',()=>{if(!document.hidden)loadCalendar();});

 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();