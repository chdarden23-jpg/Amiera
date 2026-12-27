/* Native visual engineering only. All existing nodes and event handlers survive.
 * Freestyle and the DV-specific guided experience run their previous presentation. */
(() => {
 'use strict';
 if(new URLSearchParams(location.search).get('via')==='dv-hub')return;
 const by=id=>document.getElementById(id), body=document.body;
 const main=body.querySelector('main'), hub=by('mode-list'), prompted=by('master-prompted');
 const native=by('aneira-sessions-native');
 if(!main||!hub||!prompted||!native)return;
 const make=(tag,cls,txt)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(txt)n.textContent=txt;return n};
 const logo=()=>{const n=make('div','sj-brand');const img=make('img');img.src='/interactive-journaling/brand.png';img.alt='';n.append(img,make('span','','ANEIRA'));return n};
 const lotus=()=>{const n=make('img','sj-footer-lotus');n.src='/interactive-journaling/brand.png';n.alt='';n.setAttribute('aria-hidden','true');return n};
 const button=(n,txt)=>{n.classList.remove('sm-hit');n.classList.add('sj-action');n.replaceChildren(document.createTextNode(txt));n.setAttribute('aria-label',txt);return n};
 // Existing hub header controls remain the same functional nodes. They are hidden
 // in Freestyle by the original stylesheet, exactly as before this installer.
 const head=main.querySelector(':scope > header');
 const home=head.querySelector('.back'), history=by('history-toggle'), brand=head.querySelector('.jf-brand');
 const nav=make('nav','sj-hub-nav');nav.setAttribute('aria-label','Sessions navigation');
 nav.append(home,history);head.replaceChildren(brand,nav);
 // Elegant purpose identifiers, native vector strokes rather than artwork.
 const svgNamespace='http://www.w3.org/2000/svg';
 const symbols={
  freestyle:['M5 5h23v14H15l-6 5v-5H5z','M16 24h11l5 4v-5h4V12h-5','M10 10h13M10 14h9'],
  guided:['M6 6h12q4 0 4 4v22q-4-4-9-4H5V8z','M34 6H23v26q4-4 9-4h3V8z','M9 12h7M9 17h7M27 12h4M27 17h4'],
  gratitude:['M20 32S5 22 5 13q0-8 8-8 5 0 7 5 3-5 8-5 8 0 8 8 0 9-16 19z','M14 35h12']
 };
 for(const card of hub.querySelectorAll('[data-mode]')){
  const svg=document.createElementNS(svgNamespace,'svg');svg.setAttribute('viewBox','0 0 40 40');svg.setAttribute('aria-hidden','true');svg.classList.add('sj-identifier');
  for(const d of symbols[card.dataset.mode]||[]){const path=document.createElementNS(svgNamespace,'path');path.setAttribute('d',d);svg.append(path)}
  card.prepend(svg);
 }
 // Preserve all of the Guided and Gratitude handlers on their existing nodes.
 const gTop=prompted.querySelector('.sm-guided-top'), tTop=prompted.querySelector('.sm-gratitude-top');
 const gBack=button(gTop.querySelector('[data-sm-action="hub"]'),'‹ Sessions Hub');gBack.classList.add('sj-guided-only');
 const tBack=button(tTop.querySelector('[data-sm-action="hub"]'),'‹ Sessions Hub');tBack.classList.add('sj-gratitude-only');
 const top=make('header','sj-prompt-header');const topnav=make('div','sj-prompt-nav');
 topnav.append(gBack,tBack,logo());top.append(topnav,make('h1','sj-guided-only','Guided Journaling'),make('h1','sj-gratitude-only','Gratitude Journaling'));
 const controls=make('div','sj-controls sj-guided-only');
 const selectRow=make('div','sj-select-row');
 const topicSlot=by('master-topic-slot'), topic=by('topic'), prompt=by('master-prompt-select');
 topicSlot.className='sj-field';const topicLabel=make('label','','Choose a Topic');topicLabel.htmlFor='topic';topicSlot.prepend(topicLabel);
 const promptSlot=make('div','sj-field'),promptLabel=make('label','','Choose a Prompt');promptLabel.htmlFor='master-prompt-select';
 promptSlot.append(promptLabel,prompt);selectRow.append(topicSlot,promptSlot);
 const consent=by('master-match-slot'),match=by('match');
 consent.className='sj-consent';consent.replaceChildren(match,document.createTextNode('Consider my latest Daily Check-In'));
 const different=button(gTop.querySelector('[data-sm-action="different"]'),'Different Question');
 const controlRow=make('div','sj-control-row');controlRow.append(consent,different);controls.append(selectRow,controlRow);
 const questionPanel=prompted.querySelector('.sm-prompt-panel');
 questionPanel.className='sj-question';
 const question=by('master-question');
 const change=button(questionPanel.querySelector('[data-sm-action="choose"]'),'Change Question');change.classList.add('sj-gratitude-only');
 questionPanel.replaceChildren(question,change);
 const writing=prompted.querySelector('.sm-paper');writing.className='sj-writing';
 const footer=make('footer','sj-footer');
 const gFoot=prompted.querySelector('.sm-guided-foot'),tFoot=prompted.querySelector('.sm-gratitude-foot');
 const gNew=button(gFoot.querySelector('[data-sm-action="prompt-new"]'),'New Journal');gNew.classList.add('sj-guided-only');
 const tNew=button(tTop.querySelector('[data-sm-action="prompt-new"]'),'New Journal');tNew.classList.add('sj-gratitude-only');
 const gSave=button(gFoot.querySelector('[data-sm-action="prompt-save"]'),'Finish & Save');gSave.classList.add('sj-guided-only');
 const tSave=button(tFoot.querySelector('[data-sm-action="prompt-save"]'),'Finish & Save');tSave.classList.add('sj-gratitude-only');
 footer.append(gNew,tNew,lotus(),gSave,tSave);
 const sidebar=make('div','sj-sidebar');sidebar.append(controls,questionPanel);
 prompted.replaceChildren(top,sidebar,writing,footer);
 // Match existing async busy state without replacing application logic or handlers.
 const syncBusy=()=>{const busy=Boolean(by('start')?.disabled);
  for(const n of prompted.querySelectorAll('[data-sm-action]')) {
   if(busy)n.setAttribute('aria-disabled','true');
   else n.removeAttribute('aria-disabled');
  }
 };
 new MutationObserver(syncBusy).observe(by('start'),{attributes:true,attributeFilter:['disabled']});
 syncBusy();
 // Switch the entire scoped sheet, not competing overrides. Existing Freestyle
 // state manager retains sole control when its mode is active.
 const sheets=[...document.querySelectorAll('link[rel="stylesheet"],style')].filter(n=>n!==native);
 const originalMedia=new Map(sheets.map(n=>[n,n.getAttribute('media')]));
 const restoreMedia=()=>{for(const [n,media] of originalMedia){if(media===null)n.removeAttribute('media');else n.setAttribute('media',media)}};
 const fit=()=>{const v=window.visualViewport;if(v&&Math.abs(v.scale-1)<.01)body.style.setProperty('--sj-height',Math.round(v.height)+'px');else body.style.removeProperty('--sj-height')};
 const state=()=>{
  const mode=body.dataset.sessionsMaster;
  if(!['hub','guided','gratitude'].includes(mode)){
   body.removeAttribute('data-sessions-native');body.style.removeProperty('--sj-height');restoreMedia();native.setAttribute('media','not all');native.disabled=true;return;
  }
  body.dataset.sessionsNative=mode;fit();
  // A media gate prevents any late-loading legacy sheet from entering the cascade.
  sheets.forEach(n=>{n.setAttribute('media','not all');n.disabled=true});native.removeAttribute('media');native.disabled=false;
  // The existing Sessions navigation remains accessible; do not duplicate it.
  for(const n of body.querySelectorAll(':scope > nav.aneira-return-nav'))n.hidden=true;
 };
 window.visualViewport?.addEventListener('resize',()=>{if(body.dataset.sessionsNative)fit()},{passive:true});
 new MutationObserver(state).observe(body,{attributes:true,attributeFilter:['data-sessions-master']});
 document.addEventListener('aneira:journal-render',state);
 document.addEventListener('aneira:journal-hub',state);
 state();
})();
