// Existing phase boundary and recording player drive both optional modalities.
const spokenControl=$('bbSpokenBtn'),writtenControl=$('bbWrittenBtn'),setupSound=$('bbSetupSound');
const LAST_MIX_KEY='aneira-breathing-last-mix-v1',HAPTIC_KEY='aneira-breathing-haptics-v1';
let hapticsEnabled=false;
try{hapticsEnabled=localStorage.getItem(HAPTIC_KEY)==='on';}catch(error){}
const hapticsSupported=Boolean(navigator.vibrate&&!/iPhone|iPad|iPod/i.test(navigator.userAgent));
const CURATED_MIXES=[
 {name:'Panic Reset',protocol_id:'physiological_sigh',duration_seconds:120,soundscape_id:'warm_brown',affirmation_deck_id:'safety',visual_style_id:'golden_lotus'},
 {name:'Deep Sleep',protocol_id:'extended_exhale',duration_seconds:1200,soundscape_id:'velvet_rain',affirmation_deck_id:'release',visual_style_id:'rose_quartz_heart'},
 {name:'Morning Confidence',protocol_id:'coherent_5',duration_seconds:300,soundscape_id:'forest_wood',affirmation_deck_id:'motivation',visual_style_id:'winged_heart'},
 {name:'HRV Flow',protocol_id:'resonance_55',duration_seconds:600,soundscape_id:'tidal_swell',affirmation_deck_id:'clarity',visual_style_id:'golden_lotus'},
 {name:'Grounding',protocol_id:'box_breathing',duration_seconds:300,soundscape_id:'hearth_drum',affirmation_deck_id:'tenderness',visual_style_id:'aneira_herself'}
];
function saveLastMix(){
 try{localStorage.setItem(LAST_MIX_KEY,JSON.stringify({prefs:s.prefs,background:selectedBackground,soundEnabled:!audio.isMuted,spokenEnabled:bbNarrator.isEnabled(),hapticsEnabled}));}catch(error){}
}
function restoreLastMix(){
 try{
  const saved=JSON.parse(localStorage.getItem(LAST_MIX_KEY)||'null');
  if(!saved||!saved.prefs)return;
  for(const [key,value] of Object.entries(saved.prefs))if(key in s.prefs)s.prefs[key]=value;
  if(saved.background)chooseBackground(saved.background,false);
  if(typeof saved.soundEnabled==='boolean')audio.setMuted(!saved.soundEnabled);
  if(typeof saved.spokenEnabled==='boolean')bbNarrator.setEnabled(saved.spokenEnabled);
  hapticsEnabled=saved.hapticsEnabled===true;
 }catch(error){notice('The saved breathing mix could not be restored.');}
}
function applyBreathingPreset(preset){
 if(personalSelected)setPersonalMode(false);
 for(const key of ['protocol_id','duration_seconds','soundscape_id','affirmation_deck_id','visual_style_id'])s.prefs[key]=preset[key];
 s.prefs.affirmations_enabled=true;setVisual(preset.visual_style_id);
 audio.setSoundscape(preset.soundscape_id);label();save();saveLastMix();
 if(s.status==='running'||s.status==='paused')s.phasePending=true;
 if(s.drawer==='sound')drawSounds();
 notice(preset.name+' mix selected.');
}
function addPresetChips(parent){
 const row=node('div','bb-chip-row bb-preset-chips');
 for(const preset of CURATED_MIXES){
  const button=node('button','bb-chip',preset.name);button.type='button';
  button.addEventListener('click',()=>applyBreathingPreset(preset));row.append(button);
 }
 parent.append(row);
}
function playPhaseHaptic(phase){
 if(!hapticsEnabled||!hapticsSupported)return;
 if(phase==='inhale')navigator.vibrate([15]);
 else if(phase==='exhale')navigator.vibrate([10,40,10]);
}
function warmAffirmation(deck,index){void bbNarrator.prepare(deck,index).catch(()=>{});}
function setAffirmationVoice(on){
 bbNarrator.setEnabled(on);spokenControl.checked=!!on;
 if(on&&!personalSelected)warmAffirmation(s.prefs.affirmation_deck_id,0);
 label();saveLastMix();
}
function words(key){
 const e=$('bbAffirmationLine'),written=Boolean(s.prefs.affirmations_enabled),spoken=!personalSelected&&bbNarrator.isEnabled();
 e.classList.toggle('is-hidden',!written);
 if(s.status!=='running')return;
 if(key==='settle_in'){if(written)e.textContent='Let your shoulders drop';return;}
 if(personalSelected&&personalLines.length){
  const line=personalLines[Math.max(0,s.affirmationIndex)%personalLines.length];
  if(written)e.textContent=line;
  s.sessionDeck=null; // never log a private text or pretend it's a preset
  if(key==='exhale'&&bbNarrator.isEnabled())void playPersonalVoice(line);
 }else{
  const id=s.prefs.affirmation_deck_id,pair=decks[id]?.pairs[s.affirmationIndex%decks[id].pairs.length];
  if(!pair)return;
  if(written)e.textContent=key==='exhale'?pair.exhale:key==='hold_full'||key==='hold_empty'?pair.hold:pair.inhale;
  s.sessionDeck=id;
  if(spoken&&key==='exhale')bbNarrator.sync(id,s.affirmationIndex);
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
setupSound.addEventListener('change',async()=>{await audio.unlock();audio.setMuted(!setupSound.checked);if(audio.isMuted){bbNarrator.stop();stopPersonalVoice();}syncSoundChoice();saveLastMix();});
$('bbStartSession').addEventListener('click',()=>start());
$('bbReturnLibrary').addEventListener('click',()=>{if(s.status==='running'||s.status==='paused')return;$('bbCheckinCard').hidden=true;setLibraryView('library');});
