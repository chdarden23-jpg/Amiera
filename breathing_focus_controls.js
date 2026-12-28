// Existing phase boundary and recording player drive both optional modalities.
const spokenControl=$('bbSpokenBtn'),writtenControl=$('bbWrittenBtn'),setupSound=$('bbSetupSound');
function warmAffirmation(deck,index){void bbNarrator.prepare(deck,index).catch(()=>{});}
function setAffirmationVoice(on){
 bbNarrator.setEnabled(on);spokenControl.checked=!!on;
 if(on&&!personalSelected)warmAffirmation(s.prefs.affirmation_deck_id,0);
 label();
}
function words(key){
 const e=$('bbAffirmationLine'),written=Boolean(s.prefs.affirmations_enabled),spoken=!personalSelected&&bbNarrator.isEnabled();
 e.classList.toggle('is-hidden',!written);
 if(!written&&!spoken)return;
 if(s.status!=='running'||s.index!==0||s.phaseMs>=1)return;
 const id=s.prefs.affirmation_deck_id;
 if(personalSelected&&personalLines.length){
  if(written)e.textContent=personalLines[Math.max(0,s.affirmationIndex)%personalLines.length];
  s.sessionDeck=null; // never log a private text or pretend it's a preset
 }else{
  if(written)e.textContent=affirmationLine(id,s.affirmationIndex).text;
  s.sessionDeck=id;
  if(spoken)bbNarrator.sync(id,s.affirmationIndex);
 }
}
spokenControl.addEventListener('change',()=>setAffirmationVoice(spokenControl.checked));
writtenControl.checked=Boolean(s.prefs.affirmations_enabled);spokenControl.checked=bbNarrator.isEnabled();initializePersonalMode();
writtenControl.addEventListener('change',()=>{s.prefs.affirmations_enabled=writtenControl.checked;label();save();});
function setLibraryView(view){
 root.dataset.bbView=view;
 $('bbReturnLibrary').hidden=view!=='complete';
 $('bbStartSession').disabled=view!=='library';
 requestAnimationFrame(()=>{resize();if(view==='session')$('bbBreatheBtn').focus({preventScroll:true});});
}
function drawVisual(){
 const body=initDrawer('Choose Your Breathing Ball');
 const list=node('div','bb-visual-library bb-picker-gallery');list.id='bbVisualLibrary';list.setAttribute('role','group');list.setAttribute('aria-label','Breathing balls');
 body.append(node('p','bb-picker-hint','Scroll to browse all '+Object.keys(VISUAL_LABELS).length+' breathing balls.'),list);
 const illustrated=node('div','bb-picker-column'),plain=node('div','bb-picker-column');list.append(illustrated,plain);
 const illustratedIds=new Set(['golden_lotus','rose_quartz_heart','winged_heart','aneira_herself']);
 for(const [id,title] of Object.entries(VISUAL_LABELS)){
   const scene=stage.querySelector('.bb-visual[data-visual="'+id+'"]');
   const button=node('button','bb-library-card');button.type='button';button.dataset.choice=id;
   const preview=node('div','bb-preview');preview.setAttribute('aria-hidden','true');
   const duplicate=scene.cloneNode(true);duplicate.hidden=false;duplicate.removeAttribute('data-visual');duplicate.classList.add('is-active');duplicate.querySelector('.bb-lotus-night-backdrop')?.remove();
   for(const element of duplicate.querySelectorAll('[id]')){
     const original=element.id,replacement=original+'-preview';element.id=replacement;
     for(const shape of duplicate.querySelectorAll('[fill],[stroke]'))for(const attr of ['fill','stroke']){
       if(shape.getAttribute(attr)==='url(#'+original+')')shape.setAttribute(attr,'url(#'+replacement+')');
     }
   }
   preview.append(duplicate);button.append(preview,node('span','bb-library-name',title));
   button.addEventListener('click',()=>{setVisual(id);save();closeDrawer();});
   button.setAttribute('aria-pressed',String(id===s.prefs.visual_style_id));
   (illustratedIds.has(id)?illustrated:plain).append(button);
 }
 updateLibrarySelection();
}
function buildVisualLibrary(){chooseBackground(selectedBackground,false);}
function updateLibrarySelection(){
 $('bbDock').querySelectorAll('[data-choice]').forEach(card=>card.setAttribute('aria-pressed',String(card.dataset.choice===s.prefs.visual_style_id)));
}
function syncSoundChoice(){
 $('bbSoundBtn').textContent=audio.isMuted?'Sound Off':'Sound On';
 $('bbSoundBtn').setAttribute('aria-pressed',String(!audio.isMuted));
 setupSound.checked=!audio.isMuted;
}
setupSound.addEventListener('change',async()=>{await audio.unlock();audio.setMuted(!setupSound.checked);if(audio.isMuted)bbNarrator.stop();syncSoundChoice();});
$('bbStartSession').addEventListener('click',()=>start());
$('bbReturnLibrary').addEventListener('click',()=>{if(s.status==='running'||s.status==='paused')return;$('bbCheckinCard').hidden=true;setLibraryView('library');});
