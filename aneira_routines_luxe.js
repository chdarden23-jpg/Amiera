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
    <header class="ar-top" aria-label="ANEIRA Daily Tools"><a class="ar-home" href="/dashboard/" aria-label="Return to Member Home">Home</a><div class="ar-header-art" role="img" aria-label="ANEIRA Daily Tools"></div></header>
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
  $('ar-list-slot').append(list);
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
   const boxes=[...list.querySelectorAll('.routine-item .routine-step input[type=checkbox]')],done=boxes.filter(x=>x.checked).length;
   $('ar-completed').textContent=done+' of '+boxes.length;
   const pct=boxes.length?Math.round(done/boxes.length*100):0;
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
  decorate();
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();