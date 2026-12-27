/* Presentation only. Original session handlers, data, voice and provider are retained. */
(() => {
  'use strict';
  if(new URLSearchParams(location.search).get('via')==='dv-hub')return;
  const by=(id)=>document.getElementById(id), body=document.body;
  const main=body.querySelector('main'), free=by('master-free'), modeList=by('mode-list');
  if(!main||!free||!modeList||!by('aneira-journal-focus'))return;
  const add=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt)n.textContent=txt;return n};
  const nativeLink=by('aneira-journal-focus');
  const otherSheets=[...document.querySelectorAll('link[rel="stylesheet"],style')].filter(node=>node!==nativeLink);
  const prior=otherSheets.map(node=>[node,node.disabled===true]);
  const brand=()=>{const n=add('div','jf-brand');const img=add('img');img.src='/interactive-journaling/brand.png';img.alt='';n.append(img,add('span','','ANEIRA'));return n};
  const labelButton=(button,label)=>{button.classList.remove('sm-hit');button.replaceChildren(document.createTextNode(label));return button};
  const makeModal=(id,title)=>{
    const dialog=add('dialog','jf-dialog');dialog.id=id;dialog.setAttribute('aria-labelledby',id+'-title');
    const head=add('header','jf-dialog-head');const h=add('h2','',title);h.id=id+'-title';
    const close=add('button','jf-close','Close');close.type='button';
    close.addEventListener('click',()=>dialog.close());head.append(h,close);
    const content=add('div','jf-dialog-content');dialog.append(head,content);
    main.append(dialog);return {dialog,content,close};
  };
  // Reuse the actual native hub controls; remove only their obsolete decorative hero.
  const hubHero=modeList.querySelector('.sm-hub-hero');
  hubHero.replaceChildren(brand(),add('h1','','Sessions Hub'),add('p','','Interactive Journaling'));
  modeList.querySelector('.sm-hub-finish')?.remove();
  const header=main.querySelector(':scope > header');
  header.prepend(brand());
  // Reuse the original avatar and portrait action, rather than inventing a new character.
  const freeTop=free.querySelector('.sm-free-top'), freeFoot=free.querySelector('.sm-free-foot');
  const back=labelButton(freeTop.querySelector('[data-sm-action="hub"]'),'Sessions');
  const settingsButton=labelButton(freeTop.querySelector('[data-sm-action="settings"]'),'Settings');
  const portrait=labelButton(freeTop.querySelector('[data-sm-action="portrait"]'),'View ANEIRA’s portrait');
  const portraitImage=add('img');portraitImage.src='/interactive-journaling/avatar.webp';portraitImage.alt='ANEIRA';
  portrait.replaceChildren(portraitImage);
  portrait.setAttribute('aria-label','View ANEIRA’s portrait');
  const nav=add('nav','jf-chat-nav');nav.setAttribute('aria-label','Journal navigation');nav.append(back,brand(),settingsButton);
  const hello=add('div','jf-greeting');hello.append(portrait,add('div','jf-greeting-copy','I’m here, Queen… What’s on your mind today?'));
  freeTop.replaceChildren(nav,hello);
  const finish=labelButton(freeFoot.querySelector('[data-sm-action="free-save"]'),'Finish & Save');
  // New and History remain available through their original native settings actions.
  freeFoot.replaceChildren(finish);
  const settings=free.querySelector('.freestyle-tools-disclosure');
  const settingsModal=makeModal('jf-settings','Conversation settings');
  settingsModal.content.append(settings);
  by('freestyle-new').addEventListener('click',()=>settingsModal.dialog.close());
  // No engineering-cost wording in the member-facing field. The value remains unchanged.
  const voice=by('freestyle-voice-source');
  const device=voice?.querySelector('option[value="device"]');if(device)device.textContent='Device voice';
  settingsButton.addEventListener('click',e=>{
    e.stopPropagation();
    settings.open=true;
    if(!settingsModal.dialog.open)settingsModal.dialog.showModal();
    settingsButton.setAttribute('aria-expanded','true');
  });
  settingsModal.dialog.addEventListener('close',()=>{settings.open=false;settingsButton.setAttribute('aria-expanded','false');if(body.dataset.sessionsMaster==='freestyle')settingsButton.focus({preventScroll:true})});
  // Existing history controls mutate hidden; adapt that presentation to an accessible modal.
  const oldHistory=by('history-panel');
  const historyModal=add('dialog','jf-dialog jf-history-dialog');historyModal.id='history-panel';historyModal.hidden=true;
  historyModal.setAttribute('aria-label','Journal history');
  historyModal.append(...oldHistory.childNodes);oldHistory.replaceWith(historyModal);
  historyModal.addEventListener('cancel',e=>{e.preventDefault();historyModal.hidden=true;by('history-toggle').setAttribute('aria-expanded','false')});
  historyModal.addEventListener('close',()=>{historyModal.hidden=true;by('history-toggle').setAttribute('aria-expanded','false')});
  const takeaway=by('takeaway-wrap'), saveModal=makeModal('jf-save-dialog','Finish & Save');
  saveModal.content.append(takeaway);
  saveModal.dialog.addEventListener('close',()=>{takeaway.hidden=true});
  const syncOverlays=()=>{
    const native=body.dataset.journalFocus==='true';
    if(!native){if(historyModal.open)historyModal.close();if(saveModal.dialog.open)saveModal.dialog.close();return}
    if(!historyModal.hidden){
      if(settingsModal.dialog.open)settingsModal.dialog.close();
      if(!historyModal.open)historyModal.showModal();
    }else if(historyModal.open)historyModal.close();
    if(!takeaway.hidden&&!saveModal.dialog.open)saveModal.dialog.showModal();
    if(takeaway.hidden&&saveModal.dialog.open)saveModal.dialog.close();
  };
  const fitViewport=()=>{
    const v=window.visualViewport;
    if(v&&Math.abs(v.scale-1)<.01)body.style.setProperty('--jf-view-height',Math.round(v.height)+'px');
    else body.style.removeProperty('--jf-view-height');
  };
  window.visualViewport?.addEventListener('resize',fitViewport,{passive:true});
  const state=()=>{
    fitViewport();
    const mode=body.dataset.sessionsMaster;
    const native=mode==='hub'||mode==='freestyle';
    body.dataset.journalFocus=String(native);
    for(const [node,wasDisabled] of prior)node.disabled=native||wasDisabled;
    nativeLink.disabled=!native;
    if(mode!=='freestyle'&&settingsModal.dialog.open)settingsModal.dialog.close();
    if(!native){
      // Prompted visual sheets remain byte-for-byte as installed.
    }
    // The shared return nav is redundant only where the existing native Home/Sessions control is present.
    for(const n of body.querySelectorAll(':scope > nav.aneira-return-nav'))n.hidden=native;
    syncOverlays();
    if(native&&mode==='freestyle'){
      requestAnimationFrame(()=>{const thread=by('thread');thread.scrollTop=thread.scrollHeight});
    }
  };
  new MutationObserver(state).observe(body,{attributes:true,attributeFilter:['data-sessions-master']});
  const observer=new MutationObserver(syncOverlays);observer.observe(historyModal,{attributes:true,attributeFilter:['hidden']});observer.observe(takeaway,{attributes:true,attributeFilter:['hidden']});
  // History open/rename/delete listeners remain those installed by original controller.
  document.addEventListener('aneira:journal-render',state);
  document.addEventListener('aneira:journal-hub',state);
  state();
})();
