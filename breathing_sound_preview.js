// Audition an existing soundscape through the unmodified engine, independently of the session.
const AMBIENT_IDS=new Set(['velvet_drone','warm_brown','tidal_swell','velvet_rain',...Object.keys(RECORDED_AMBIENCE)]);
let previewAudio=null,previewTimer=null,previewToken=0,previewId=null;
function syncPreviewButtons(){
 $('bbDrawerBody').querySelectorAll('[data-preview]').forEach(button=>{
  const active=button.dataset.preview===previewId;
  button.textContent=active?'Stop':'Preview';
  button.setAttribute('aria-pressed',String(active));
 });
}
function stopSoundPreview(){
 previewToken++;clearTimeout(previewTimer);previewTimer=null;previewId=null;
 if(previewAudio&&previewAudio.isRunning)previewAudio.stopSessionAudio();
 syncPreviewButtons();
}
async function auditionSound(id){
 if(!AMBIENT_IDS.has(id))return;
 if(previewId===id){stopSoundPreview();return}
 stopSoundPreview();const token=previewToken;
 if(!previewAudio)previewAudio=bindRecordedAmbience(new window.BreathingAudioEngine({
  soundscapeId:id,phaseCuesEnabled:false,ambientVolume:s.prefs.ambient_volume,
  cueVolume:s.prefs.cue_volume,voiceCuesEnabled:false
 }));
 const ok=await previewAudio.unlock();
 if(token!==previewToken||s.drawer!=='sound')return;
 if(!ok){notice('Sound preview is unavailable on this device.');return}
 previewAudio.setSoundscape(id);
 previewAudio.setVolumes(s.prefs.ambient_volume,s.prefs.cue_volume);
 previewAudio.setMuted(false);previewAudio.startSessionAudio();
 // Tidal preview uses the same existing mid-breath modulation.
 previewAudio.updateBreathModulation(.5);
 previewId=id;syncPreviewButtons();
 // Retain the original preview timing for original generated soundscapes.
 // Recorded clips get the same audition length after the clip has loaded.
 if(isRecordedAmbience(id)){
  const ready=await previewAudio.recordedReady;
  if(token!==previewToken||previewId!==id||s.drawer!=='sound')return;
  if(!ready){stopSoundPreview();return;}
 }
 previewTimer=setTimeout(stopSoundPreview,6500);
}
function drawSounds(){
 const root=initDrawer('Choose Your Soundscape'),grid=node('div','bb-option-grid');
 root.appendChild(grid);
 for(const x of b.soundscapes.filter(item=>AMBIENT_IDS.has(item.id))){
  const row=node('div','bb-sound-row');grid.append(row);
  option(row,x.name,ANEIRA_SOUNDSCAPE_DETAILS[x.id]||x.subtitle,
   x.id===s.prefs.soundscape_id,'',async()=>{
    stopSoundPreview();await audio.unlock();s.prefs.soundscape_id=x.id;
    audio.setSoundscape(x.id);label();save();if(s.drawer==='sound')closeDrawer();
   });
  const preview=node('button','bb-preview-sound','Preview');preview.type='button';
  preview.dataset.preview=x.id;preview.setAttribute('aria-label','Preview '+x.name);
  preview.setAttribute('aria-pressed','false');
  preview.addEventListener('click',()=>{void auditionSound(x.id)});row.append(preview);
 }
 slider(root,'Soundscape Volume','ambient_volume',0,1,.05,()=>{
  audio.setVolumes(s.prefs.ambient_volume,s.prefs.cue_volume);
  if(previewAudio)previewAudio.setVolumes(s.prefs.ambient_volume,s.prefs.cue_volume);
 });
 // Restore the independent, optional transition cue and its established volume control.
 const transition=document.createElement('input');transition.type='checkbox';transition.checked=transitionCueEnabled;
 control(root,'Inhale / exhale ding',transition);
 transition.addEventListener('change',()=>setTransitionCue(transition.checked));
 slider(root,'Cue Volume','cue_volume',0,1,.05,()=>audio.setVolumes(s.prefs.ambient_volume,s.prefs.cue_volume));
 const voiceVolume=document.createElement('input');
 voiceVolume.type='range';voiceVolume.min='0';voiceVolume.max='1';voiceVolume.step='.05';
 voiceVolume.value=String(audio.voiceVolume??1);voiceVolume.setAttribute('aria-label','Narration Volume');
 control(root,'Narration Volume',voiceVolume);
 voiceVolume.addEventListener('input',()=>audio.setVoiceVolume(voiceVolume.value));
 syncPreviewButtons();
}
