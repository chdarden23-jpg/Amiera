// Device-local private text, namespaced to the authenticated member; never sent in API payloads.
// Existing approved recording catalog remains unchanged. Personal affirmations are written only.
const personalKey='aneira_breath_personal_v1:'+String(b.personal_affirmation_scope||'unavailable');
const personalPersistence=Boolean(b.personal_affirmation_scope);
const PERSONAL_MAX_LINES=20,PERSONAL_MAX_CHARS=160;
function sanitizePersonalLines(raw){
 return (Array.isArray(raw)?raw:String(raw||'').split(/\r?\n/))
  .map(line=>String(line).trim().slice(0,PERSONAL_MAX_CHARS)).filter(Boolean).slice(0,PERSONAL_MAX_LINES);
}
let personalLines=[],personalSelected=false,priorSpoken=false;
if(personalPersistence){
 try{
  const saved=JSON.parse(localStorage.getItem(personalKey)||'{}');
  personalLines=sanitizePersonalLines(saved.lines||[]);
  personalSelected=Boolean(saved.selected&&personalLines.length);
  priorSpoken=Boolean(saved.priorSpoken);
 }catch(_){}
}
function persistPersonal(){
 if(!personalPersistence)return;
 try{localStorage.setItem(personalKey,JSON.stringify({lines:personalLines,selected:personalSelected,priorSpoken}));}
 catch(_){notice('Personal affirmations could not be saved on this device.');}
}
function setPersonalMode(on){
 on=Boolean(on&&personalLines.length);
 if(on&&!personalSelected){
  priorSpoken=bbNarrator.isEnabled();
  bbNarrator.setEnabled(false);bbNarrator.stop();
  s.prefs.affirmations_enabled=true;writtenControl.checked=true;
 }else if(!on&&personalSelected){
  bbNarrator.setEnabled(priorSpoken);
  if(priorSpoken)warmAffirmation(s.prefs.affirmation_deck_id,0);
 }
 personalSelected=on;spokenControl.disabled=on;spokenControl.checked=!on&&bbNarrator.isEnabled();
 spokenControl.closest('label').title=on?'Personal affirmations are written only.':'';
 s.affirmationIndex=0;
 // This stores only the selected mode and private lines locally; never changes the preset deck ID.
 persistPersonal();label();save();
}
function initializePersonalMode(){
 if(personalSelected){
  bbNarrator.setEnabled(false);spokenControl.checked=false;spokenControl.disabled=true;
  spokenControl.closest('label').title='Personal affirmations are written only.';
 }
}
function drawPersonalEditor(parent){
 const opener=node('button','bb-option-card bb-personal-opener','Add my own affirmation');opener.type='button';
 opener.setAttribute('aria-expanded','false');opener.setAttribute('aria-controls','bbPersonalEditor');
 const panel=node('section','bb-personal-affirmations');panel.id='bbPersonalEditor';panel.hidden=true;
 const heading=node('h3','bb-personal-heading','My Affirmations');
 panel.append(heading,node('p','bb-option-sub','Written only · One affirmation per line. Saved privately on this device.'));
 const field=document.createElement('textarea');field.className='bb-personal-input';field.rows=4;
 field.maxLength=PERSONAL_MAX_LINES*(PERSONAL_MAX_CHARS+1);field.value=personalLines.join('\n');
 field.setAttribute('aria-label','Write your personal affirmations');field.placeholder='Write an affirmation…';
 panel.append(field);
 const controls=node('div','bb-personal-controls');
 const saveButton=node('button','bb-option-card bb-personal-action','Save & Use');saveButton.type='button';
 const clearButton=node('button','bb-option-card bb-personal-action','Clear');clearButton.type='button';
 saveButton.addEventListener('click',()=>{
  const next=sanitizePersonalLines(field.value);
  if(!next.length){field.setCustomValidity('Enter at least one affirmation.');field.reportValidity();return;}
  field.setCustomValidity('');personalLines=next;
  if(!personalSelected)setPersonalMode(true);else{persistPersonal();label();}
  closeDrawer();
 });
 field.addEventListener('input',()=>field.setCustomValidity(''));
 clearButton.addEventListener('click',()=>{
  if(personalSelected)setPersonalMode(false);
  personalLines=[];persistPersonal();drawWords();
 });
 controls.append(saveButton,clearButton);
 panel.append(controls);
 opener.addEventListener('click',()=>{
  const open=panel.hidden;panel.hidden=!open;opener.setAttribute('aria-expanded',String(open));
  if(open)field.focus({preventScroll:true});
 });
 parent.append(opener,panel);
}
