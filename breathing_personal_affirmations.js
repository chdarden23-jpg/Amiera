// Device-local private text, namespaced to the authenticated member; never sent in API payloads.
// Existing approved recording catalog remains unchanged. Personal affirmations are written only.
const personalKey='aneira_breath_personal_v1:'+String(b.personal_affirmation_scope||'unavailable');
const personalPersistence=Boolean(b.personal_affirmation_scope);
const PERSONAL_NOTICE='Written only — record your voice to enable spoken playback';
const PERSONAL_MAX_LINES=20,PERSONAL_MAX_CHARS=160;
const personalVoiceSupported=Boolean(window.MediaRecorder&&navigator.mediaDevices?.getUserMedia&&window.indexedDB);
let personalVoiceDb,personalRecorder=null,personalRecordLine='',personalVoiceSource=null,personalVoiceGeneration=0;
function openPersonalVoiceDb(){
 if(!personalVoiceSupported)return Promise.resolve(null);
 if(!personalVoiceDb)personalVoiceDb=new Promise((resolve,reject)=>{
  const request=indexedDB.open('aneira-breathing-personal-voice',1);
  request.onupgradeneeded=()=>{if(!request.result.objectStoreNames.contains('clips'))request.result.createObjectStore('clips',{keyPath:'id'});};
  request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error||Error('Voice storage unavailable'));
 });
 return personalVoiceDb;
}
async function personalVoiceRequest(mode,operation){
 const db=await openPersonalVoiceDb();if(!db)return null;
 return new Promise((resolve,reject)=>{
  const tx=db.transaction('clips',mode),store=tx.objectStore('clips'),request=operation(store);
  request.onsuccess=()=>resolve(request.result??null);request.onerror=()=>reject(request.error||Error('Voice recording storage failed'));
 });
}
function personalVoiceId(line){return personalKey+':voice:'+line;}
function getPersonalVoice(line){return personalVoiceRequest('readonly',store=>store.get(personalVoiceId(line)));}
function savePersonalVoice(line,blob){return personalVoiceRequest('readwrite',store=>store.put({id:personalVoiceId(line),blob,updatedAt:Date.now()}));}
function stopPersonalVoice(){
 personalVoiceGeneration++;
 if(personalVoiceSource){try{personalVoiceSource.stop();}catch(error){}personalVoiceSource=null;}
 audio.duckAmbient?.(false);
}
async function playPersonalVoice(line){
 if(!personalSelected||!bbNarrator.isEnabled()||!audio.ctx||audio.isMuted)return false;
 const ticket=++personalVoiceGeneration;
 try{
  const record=await getPersonalVoice(line);if(!record?.blob)return false;
  const buffer=await audio.ctx.decodeAudioData(await record.blob.arrayBuffer());
  if(ticket!==personalVoiceGeneration||!personalSelected||audio.isMuted)return false;
  stopPersonalVoice();const source=audio.ctx.createBufferSource();source.buffer=buffer;source.connect(audio.voiceBus);
  personalVoiceSource=source;audio.duckAmbient?.(true);
  source.onended=()=>{if(personalVoiceSource===source){personalVoiceSource=null;audio.duckAmbient?.(false);}};
  source.start();return true;
 }catch(error){notice('Your voice recording could not be played.');return false;}
}
async function recordPersonalVoice(line,button,status){
 if(!personalVoiceSupported){button.hidden=true;return;}
 if(personalRecorder){personalRecorder.stop();return;}
 if(personalRecordingRequest)return;
 if(!line){notice('Write and save an affirmation before recording your voice.');return;}
 personalRecordingRequest=true;button.disabled=true;
 try{
  const stream=await navigator.mediaDevices.getUserMedia({audio:true});
  const chunks=[],recorder=new MediaRecorder(stream);personalRecorder=recorder;personalRecordLine=line;
  personalRecordingRequest=false;button.disabled=false;
  button.textContent='Stop recording';status.textContent='Recording your voice…';
  recorder.ondataavailable=event=>{if(event.data.size)chunks.push(event.data);};
  recorder.onerror=()=>{notice('Voice recording could not be completed.');};
  recorder.onstop=async()=>{
   stream.getTracks().forEach(track=>track.stop());
   if(personalRecorder===recorder)personalRecorder=null;
   button.textContent='Record my voice';status.textContent='';
   const blob=new Blob(chunks,{type:recorder.mimeType||'audio/webm'});
   if(!blob.size)return;
   try{await savePersonalVoice(personalRecordLine,blob);notice('Your voice recording is saved only on this device.');if(personalSelected)void updatePersonalVoiceNotice();}
   catch(error){notice('Your voice recording could not be saved on this device.');}
  };
  recorder.start();
 }catch(error){personalRecordingRequest=false;button.disabled=false;notice('Microphone access is unavailable. Check your browser permission and try again.');}
}
function sanitizePersonalLines(raw){
 return (Array.isArray(raw)?raw:String(raw||'').split(/\r?\n/))
  .map(line=>String(line).trim().slice(0,PERSONAL_MAX_CHARS)).filter(Boolean).slice(0,PERSONAL_MAX_LINES);
}
let personalLines=[],personalSelected=false;
let personalRecordingRequest=false;
if(personalPersistence){
 try{
  const saved=JSON.parse(localStorage.getItem(personalKey)||'{}');
  personalLines=sanitizePersonalLines(saved.lines||[]);
  personalSelected=Boolean(saved.selected&&personalLines.length);
 }catch(_){}
}
function persistPersonal(){
 if(!personalPersistence)return;
 try{localStorage.setItem(personalKey,JSON.stringify({lines:personalLines,selected:personalSelected}));}
 catch(_){notice('Personal affirmations could not be saved on this device.');}
}
function setPersonalMode(on){
 on=Boolean(on&&personalLines.length);
 if(on&&!personalSelected){
  bbNarrator.stop();
  s.prefs.affirmations_enabled=true;writtenControl.checked=true;
 }else if(!on&&personalSelected){
  if(bbNarrator.isEnabled())warmAffirmation(s.prefs.affirmation_deck_id,0);
 }
 personalSelected=on;
 if(on){stopPersonalVoice();void updatePersonalVoiceNotice();}
 else if($('bbUiNotice').textContent===PERSONAL_NOTICE)notice('');
 s.affirmationIndex=0;
 // This stores only the selected mode and private lines locally; never changes the preset deck ID.
 persistPersonal();label();save();
}
function initializePersonalMode(){
 if(personalSelected)void updatePersonalVoiceNotice();
}
async function updatePersonalVoiceNotice(){
 if(!personalSelected||!personalLines.length)return;
 try{
  const saved=await Promise.all(personalLines.map(line=>getPersonalVoice(line)));
  if(personalSelected)notice(saved.some(record=>record?.blob)?'Your recorded voice will play at the start of exhale.':PERSONAL_NOTICE);
 }catch(error){notice(PERSONAL_NOTICE);}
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
 const voiceStatus=node('p','bb-option-sub','');voiceStatus.setAttribute('aria-live','polite');
 const voiceTools=node('div','bb-personal-controls');
 const lineChoice=document.createElement('select');lineChoice.setAttribute('aria-label','Choose an affirmation to record');
 const updateLineChoices=()=>{
  const lines=sanitizePersonalLines(field.value),selected=lineChoice.value;
  lineChoice.replaceChildren();
  lines.forEach((line,index)=>{const option=document.createElement('option');option.value=line;option.textContent='Affirmation '+(index+1)+': '+line.slice(0,42);lineChoice.append(option);});
  if(lines.includes(selected))lineChoice.value=selected;
 };
 updateLineChoices();field.addEventListener('input',updateLineChoices);
 const recordButton=node('button','bb-option-card bb-personal-action','Record my voice');recordButton.type='button';recordButton.hidden=!personalVoiceSupported;
 const playButton=node('button','bb-option-card bb-personal-action','Play recording');playButton.type='button';playButton.hidden=!personalVoiceSupported;
 recordButton.addEventListener('click',()=>{void recordPersonalVoice(lineChoice.value,recordButton,voiceStatus);});
 playButton.addEventListener('click',()=>{if(lineChoice.value)void playPersonalVoice(lineChoice.value);});
 if(!personalVoiceSupported)voiceStatus.textContent='Voice recording is unavailable in this browser.';
 voiceTools.append(lineChoice,recordButton,playButton);panel.append(voiceTools,voiceStatus);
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
  stopPersonalVoice();personalLines=[];persistPersonal();drawWords();
 });
 controls.append(saveButton,clearButton);
 panel.append(controls);
 opener.addEventListener('click',()=>{
  const open=panel.hidden;panel.hidden=!open;opener.setAttribute('aria-expanded',String(open));
  if(open)field.focus({preventScroll:true});
 });
 parent.append(opener,panel);
}
