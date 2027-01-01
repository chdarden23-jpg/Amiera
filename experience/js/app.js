import { AssetRegistryClient } from "./registry_client.js";
import { ApiPersistenceAdapter } from "./persistence_adapter.js";
import { PersonalSoundMixerEngine } from "./mixer_engine.js";
import { SleepPlaybackEngine } from "./playback_engine.js";

const MODULES = [
  ["sleep_suite_library","Sleep Suite Library"],["story_time_sleep_stories","Story Time & Sleep Stories"],
  ["sleep_talk_down","Sleep Talk Down"],["guided_sleep_meditation","Guided Sleep Meditation"],
  ["guided_sleep_hypnosis","Guided Sleep Hypnosis"],["sleep_affirmations","Sleep Affirmations"],
  ["sleep_and_soundscapes","Sleep & Soundscapes"],["ocean_and_night_sky","Ocean & Night Sky"],
  ["reset_3am","3 AM Reset"],["personal_sound_mixer","Personal Sound Mixer"],
  ["personalized_sleep_library","Personalized Sleep Library"]
];
const MODES=["standard","dim","ember","amber","oled"];
const HOME_GROUPS = [
  ["Sound & Stories","feature", [
    ["story_time_sleep_stories","Nighttime storytelling"],
    ["sleep_and_soundscapes","6 collections · 66 environments"]]],
  ["Guided Sleep","guided", [
    ["sleep_talk_down","Spoken sleep sessions"],
    ["guided_sleep_meditation","Guided meditation"],
    ["guided_sleep_hypnosis","Guided hypnosis"],
    ["sleep_affirmations","Spoken affirmations"]]],
  ["Nighttime Experiences","night", [
    ["ocean_and_night_sky","Atmospheric scenes"],
    ["reset_3am","Nighttime awakening reset"]]],
  ["Your Personal Library","personal", [
    ["personal_sound_mixer","Four independent channels"],
    ["personalized_sleep_library","Favorites & saved mixes"]]]
];
const DESCRIPTIONS = Object.fromEntries(HOME_GROUPS.flatMap(([, , items])=>items));
const LOTUS="/static/sleep-suite/assets/interface/aneira-shared/lotus.png";
const PLAQUE="/static/sleep-suite/assets/interface/aneira-shared/plaque.png";
const RIBBON="/static/sleep-suite/assets/interface/aneira-shared/ribbon.png";

const esc = s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const idOf=r=>r.story_id||r.session_id||r.environment_id||r.scene_id||r.stem_id;
const labelOf=r=>r.title||r.canonical_name||r.name||idOf(r);
const connected=s=>s?.status==="CONNECTED"&&s?.r2_url;
const fmt=v=>Number.isFinite(v)?`${Math.floor(v/60)}:${String(Math.floor(v%60)).padStart(2,"0")}`:"—";
const option=(v,label,selected=false)=>`<option value="${esc(v)}"${selected?" selected":""}>${esc(label)}</option>`;
const button=(attrs,label)=>`<button class="ss-btn" type="button" ${attrs}>${esc(label)}</button>`;

export class SleepSuiteApp {
  constructor({persistence=new ApiPersistenceAdapter()}={}) {
    this.persistence=persistence;this.registry=new AssetRegistryClient();this.mixer=new PersonalSoundMixerEngine();
    this.playback=new SleepPlaybackEngine({onStateChange:s=>this.renderFooter(s)});
    this.activeModule="sleep_suite_library";this.isEntry=true;this.profile=null;this.selection=null;this.collection="";
    this.searchText="";this.searchHits=null;this.selectedMix=null;this.pending=Promise.resolve();
    this.lastSnap={state:"idle"};this.logStart=null;this.initialized=false;this.mixSnapshot=null;
  }
  async init({manifestUrl="/api/sleep-suite/manifest",timerConfigUrl="/api/sleep-suite/timer-config"}={}) {
    try {
      const [profile,_,timers]=await Promise.all([
        this.persistence.loadProfile(),this.registry.loadFromUrl(manifestUrl),
        fetch(timerConfigUrl,{credentials:"include",cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Timer configuration unavailable.");return r.json();})
      ]);
      this.profile=profile;this.initialized=true;this.playback.loadTimerConfig(timers);
      this.applyDisplayMode(profile.display_preferences?.mode||"standard",false);
      this.applyAudioPreferences(profile.audio_preferences);this.render();this.setStatus("State: idle");
    } catch(e) {this.setStatus(e.message);const body=document.getElementById("ss-body");if(body){body.textContent="Sleep Suite could not load. ";const b=document.createElement("button");b.className="ss-btn";b.textContent="Retry";b.onclick=()=>this.init({manifestUrl,timerConfigUrl});body.append(b);}}
  }
  run(fn) {this.pending=this.pending.catch(()=>{}).then(fn).catch(e=>this.setStatus(e.message));return this.pending;}
  setStatus(message){const el=document.getElementById("ss-status");if(el)el.textContent=message;}
  applyDisplayMode(mode,save=true){
    if(!MODES.includes(mode))return;
    document.getElementById("ss-stage").dataset.displayMode=mode;
    document.querySelectorAll("[data-mode]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.mode===mode)));
    if(save&&this.profile){const update={...this.profile.display_preferences,mode};
      this.profile.display_preferences=update;this.run(async()=>{this.profile.display_preferences=await this.persistence.saveDisplayPreferences(update);});}
  }
  applyAudioPreferences(p){if(!p)return;this.playback.setVolumes({master:p.master_volume,narration:p.narration_volume,ambient:p.ambient_volume});
    this.playback.fadeOutSeconds=p.default_fade_out_seconds;this.playback.fadeCurve=p.default_fade_curve;this.mixer.setMasterVolume(p.master_volume);
    const timerKey=p.continuous_all_night_default?"continuous":p.default_timer_slot_id||"";
    if(timerKey!==this.appliedTimerKey){
      this.appliedTimerKey=timerKey;
      if(timerKey==="continuous")this.playback.setContinuousAllNight();
      else if(timerKey&&this.playback.timerSlots.some(s=>s.slot_id===timerKey&&s.duration_seconds))this.playback.selectTimerSlot(timerKey);
    }}
  saveAudioPreferences(p){this.profile.audio_preferences=p;this.applyAudioPreferences(p);this.run(async()=>{this.profile.audio_preferences=await this.persistence.saveAudioPreferences(p);});}
  records(module=this.activeModule){
    const m=this.registry.manifest;
    if(module==="story_time_sleep_stories")return m.stories||[];
    if(["sleep_talk_down","guided_sleep_meditation","guided_sleep_hypnosis"].includes(module))return (m.guided_sessions||[]).filter(r=>r.module_id===module);
    if(module==="sleep_affirmations")return m.affirmations||[];
    if(module==="sleep_and_soundscapes")return (m.environments||[]).filter(r=>!this.collection||r.collection_id===this.collection);
    if(module==="ocean_and_night_sky")return m.ocean_night_sky_scenes||[];
    if(module==="reset_3am")return m.reset_3am?[m.reset_3am]:[];
    return [];
  }
  stopPlayback(reason="stop"){
    this.finishSession(this.lastSnap,reason);
    if(this.playback.state!=="idle")this.playback.stop();
  }
  finishSession(snap,reason){
    if(snap?.contentId&&this.logStart){
      const id=snap.contentId,position=snap.positionSec||0,start=this.logStart,module=this.activeModule;
      this.run(async()=>{await this.persistence.savePosition(id,position);if(this.profile)this.profile.playback_positions[id]=position;
        await this.persistence.log({module_id:module,content_id:id,started_at_iso:start,ended_at_iso:new Date().toISOString(),
          elapsed_seconds:Math.max(0,(Date.now()-Date.parse(start))/1000),continuous_all_night:Boolean(snap.continuousAllNight),
          completed:reason==="completed",end_reason:reason});});
      this.logStart=null;
    }
  }
  stopMixer(){this.mixSnapshot=this.mixer.exportSnapshot();this.mixer.dispose();this.mixer=new PersonalSoundMixerEngine();this.mixer.restoreSnapshot(this.mixSnapshot);}
  navigate(moduleId){
    if(!MODULES.some(([id])=>id===moduleId)||!this.initialized)return;
    if(moduleId!==this.activeModule){this.stopPlayback("navigation");this.stopMixer();}
    this.activeModule=moduleId;this.isEntry=false;this.selection=null;this.collection="";this.searchHits=null;this.render();
  }
  getFavorite(r){const m=this.profile;return r.environment_id?["environment",m.favorite_environment_ids]:r.story_id?["story",m.favorite_story_ids]:r.session_id&&r.session_id!=="RESET3AM-01"?["session",m.favorite_session_ids]:null;}
  listMarkup(records){return `<div class="ss-grid">${records.map(r=>{
    const id=idOf(r),fav=this.getFavorite(r),title=labelOf(r);
    const details=r.synopsis||r.subtitle||"";
    return `<article class="ss-card"><strong>${esc(title)}</strong>${details?`<p class="ss-muted">${esc(details)}</p>`:""}<div class="ss-row">
      ${button(`data-content="${esc(id)}"`,"Open")}
      ${fav?button(`data-favorite="${esc(fav[0])}" data-id="${esc(id)}" aria-pressed="${fav[1].includes(id)}"`,fav[1].includes(id)?"Saved":"Favorite"):""}</div></article>`;
  }).join("")}</div>`;}
  displayMarkup(){const mode=this.profile.display_preferences.mode;return `<div class="ss-row ss-display-controls">${MODES.map(m=>button(`data-mode="${m}" aria-pressed="${m===mode}"`,m.toUpperCase())).join("")}</div>`;}
  timerMarkup(){return `<label>Sleep timer <select class="ss-select" id="ss-timer">
    ${option("","Select timer",!this.playback.continuousAllNight&&!this.profile.audio_preferences.default_timer_slot_id)}${this.playback.timerSlots.map(s=>`<option value="${esc(s.slot_id)}"${!s.duration_seconds?" disabled":""}${s.slot_id===this.profile.audio_preferences.default_timer_slot_id&&!this.playback.continuousAllNight?" selected":""}>${esc(s.label||s.slot_id+(s.duration_seconds?"":" — unconfigured"))}</option>`).join("")}
    ${option("continuous","Continuous all night",this.playback.continuousAllNight)}</select></label>`;}
  selectedMarkup(){
    const r=this.selection;
    const hasAmbient=connected(r.ambient_slot||r.default_ambient_slot);
    return `<section class="ss-card ss-selected"><h2>${esc(labelOf(r))}</h2>
      <div class="ss-row">${button('id="ss-play"',"Play")}${button('id="ss-pause"',"Pause")}${button('id="ss-resume"',"Resume")}
      ${button('id="ss-restart"',"Restart")}${button('id="ss-stop"',"Stop")}${hasAmbient?button('id="ss-play-ambient"',"Ambient only"):""}</div>
      <label>Playback <input id="ss-position" type="range" min="0" max="1" value="0" step=".1" disabled></label><output id="ss-time">0:00 / —</output>
      ${this.timerMarkup()}${this.activeModule==="ocean_and_night_sky"?button('id="ss-fs-btn"',"Fullscreen"):""}</section><div class="ss-media-artwork" id="ss-media-artwork" aria-hidden="true" hidden></div>`;
  }
  stemSelect(ch,kind){return `<label>${kind==="primary"?"Primary":"Secondary"} stem <select class="ss-select" data-ch-stem="${ch.index}" data-kind="${kind}">
      ${option("","No stem",!ch.config[kind+"_stem_id"])}${(this.registry.manifest.stems||[]).map(s=>option(s.stem_id,s.name||s.stem_id,ch.config[kind+"_stem_id"]===s.stem_id)).join("")}</select></label>`;}
  mixerMarkup(){return `<section class="ss-card"><label>Master volume <input type="range" min="0" max="1" step=".01" value="${esc(this.mixer.masterVolume)}" id="ss-mixer-master"></label></section>
    ${this.mixer.channels.map(ch=>`<article class="ss-card"><strong>${esc(ch.channelId)}</strong>
      ${this.stemSelect(ch,"primary")}${this.stemSelect(ch,"secondary")}
      <label>Volume <input type="range" min="0" max="1" step=".01" value="${esc(ch.config.volume)}" data-ch-vol="${ch.index}"></label>
      <label>Crossfade <input type="range" min="0" max="1" step=".01" value="${esc(ch.config.crossfade_balance)}" data-ch-balance="${ch.index}"></label>
      <label>Mute <input type="checkbox" data-ch-mute="${ch.index}" ${ch.config.muted?"checked":""}></label>
      <label>Noise <select class="ss-select" data-ch-noise="${ch.index}">${["none","brown","pink","green"].map(c=>option(c,c,ch.config.noise_color===c)).join("")}</select></label>
      <label>Noise level <input type="range" min="0" max="1" step=".01" value="${esc(ch.config.noise_level)}" data-ch-noise-level="${ch.index}"></label>
      <label>Adaptive warmth <input type="checkbox" data-ch-warmth="${ch.index}" ${ch.config.warmth.enabled?"checked":""}></label>
      <div class="ss-row">${button(`data-ch-start="${ch.index}"`,"Start")}${button(`data-ch-stop="${ch.index}"`,"Stop")}</div></article>`).join("")}
      <section class="ss-card"><h2>Saved mix</h2><label>Mix name <input class="ss-input" id="ss-mix-name" value="${esc(this.selectedMix?.name||"")}"></label>
      <label>Mix notes <textarea class="ss-input" id="ss-mix-notes">${esc(this.selectedMix?.notes||"")}</textarea></label>
      ${button('id="ss-save-mix"',this.selectedMix?"Update mix":"Save mix")}${this.selectedMix?button('id="ss-new-mix"',"New mix"):""}</section>`;
  }
  personalizedMarkup(){
    const m=this.registry.manifest,p=this.profile;
    const all=[...(m.environments||[]),...(m.stories||[]),...(m.guided_sessions||[]),...(m.affirmations||[])];
    const hit=this.searchHits?new Set(Object.values(this.searchHits).flat()):null;
    const favorites=new Set([...p.favorite_environment_ids,...p.favorite_session_ids,...p.favorite_story_ids]);
    const result=all.filter(r=>hit?hit.has(idOf(r)):favorites.has(idOf(r)));
    return `<form id="ss-search-form" class="ss-row"><label>Search <input class="ss-input" id="ss-search" value="${esc(this.searchText)}"></label>
      <button class="ss-btn" type="submit">Search</button></form>
      ${p.last_environment_id?button(`data-content="${esc(p.last_environment_id)}"`,"Open last environment"):""}<p class="ss-muted">${hit?"Search results":"Favorites"}</p>${this.listMarkup(result)}
      <h2>Saved mixes</h2>${Object.values(p.saved_mixes||{}).filter(mix=>!hit||hit.has(mix.mix_id)).map(mix=>`<article class="ss-card"><strong>${esc(mix.name)}</strong><p>${esc(mix.notes)}</p>
        <div class="ss-row">${button(`data-restore="${esc(mix.mix_id)}"`,"Restore / edit")}${button(`data-delete="${esc(mix.mix_id)}"`,"Delete")}</div></article>`).join("")}
      <h2>Audio preferences</h2>${["master_volume","narration_volume","ambient_volume"].map(k=>`<label>${esc(k.replace("_"," "))} <input type="range" min="0" max="1" step=".01" data-audio-pref="${k}" value="${esc(p.audio_preferences[k])}"></label>`).join("")}
      <label>Fade-out seconds <input class="ss-input" type="number" min="0" step="1" data-audio-pref="default_fade_out_seconds" value="${esc(p.audio_preferences.default_fade_out_seconds)}"></label>
      <label>Fade curve <select class="ss-select" id="ss-fade-curve">${["linear","exponential","equal_power"].map(v=>option(v,v,p.audio_preferences.default_fade_curve===v)).join("")}</select></label>
      <label>Continuous story playback <input type="checkbox" id="ss-continuous-story" ${p.audio_preferences.continuous_story_playback?"checked":""}></label>`;
  }
  render(){
    const title=document.getElementById("ss-module-title"),body=document.getElementById("ss-body");
    title.textContent=MODULES.find(([id])=>id===this.activeModule)?.[1]||"Sleep Suite";
    if(this.activeModule==="sleep_suite_library"){
      body.innerHTML=`<div class="ss-library-title">
        <img class="ss-emblem" src="${LOTUS}" alt="">
        <div class="ss-title-plaque"><img class="ss-plaque-art" src="${PLAQUE}" alt="">
          <div class="ss-plaque-copy"><h2>Sleep Suite</h2><p>Your nighttime sanctuary</p></div></div>
      </div><div class="ss-home-groups">${HOME_GROUPS.map(([heading,style,items])=>`
        <section class="ss-home-group ss-home-${style}" aria-label="${esc(heading)}">
          <h2 class="ss-group-heading"><span>${esc(heading)}</span></h2>
          <div class="ss-grid ss-home-grid">${items.map(([id,detail])=>`
            <button type="button" class="ss-btn ss-home-tile" data-nav="${esc(id)}">
              <span class="ss-tile-name">${esc(MODULES.find(([key])=>key===id)[1])}</span>
              <span class="ss-tile-detail">${esc(detail)}</span>
            </button>`).join("")}</div>
        </section>`).join("")}</div>${this.displayMarkup()}`;
    } else if(this.activeModule==="personal_sound_mixer")body.innerHTML=this.mixerMarkup();
    else if(this.activeModule==="personalized_sleep_library")body.innerHTML=this.personalizedMarkup();
    else{
      const collections=this.activeModule==="sleep_and_soundscapes"?`<label>Collection <select class="ss-select" id="ss-collection">${option("","All collections",!this.collection)}${(this.registry.manifest.collections||[]).map(c=>option(c.collection_id,c.name||c.collection_id,c.collection_id===this.collection)).join("")}</select></label>`:"";
      body.innerHTML=collections+(this.activeModule==="ocean_and_night_sky"?this.displayMarkup():"")+(this.selection?this.selectedMarkup():"")+this.listMarkup(this.records());
    }
    if(this.activeModule!=="sleep_suite_library"){
      const intro=document.createElement("div");
      intro.className="ss-module-intro";
      const ornament=document.createElement("img");ornament.src=RIBBON;ornament.alt="";
      const description=document.createElement("p");description.textContent=DESCRIPTIONS[this.activeModule]||"Sleep Suite";
      intro.append(ornament,description);body.prepend(intro);
    }
    this.renderArtwork();
    this.bind(body);
  }
  renderArtwork(){
    const box=document.getElementById("ss-artwork-stack");box.replaceChildren();
    const moduleIndex=MODULES.findIndex(([id])=>id===this.activeModule)+1;
    const artworkId=this.isEntry?"UI-HOME":`UI-MOD-${String(moduleIndex).padStart(2,"0")}`;
    const backdrop=(this.registry.manifest.interface_artwork||[]).find(a=>a.asset_id===artworkId)?.slot;
    if(connected(backdrop)){const image=document.createElement("img");image.className="ss-artwork-layer ss-interface-backdrop";image.src=backdrop.r2_url;image.alt="";box.append(image);}
    const r=this.selection, media=document.getElementById("ss-media-artwork");if(!r||!media)return;
    const slots=r.environment_id?this.registry.getEnvironmentGraphics(r.environment_id).map(g=>({slot:g.slot,role:g.layer_role})):
      r.visual_layer_slots?r.visual_layer_slots.map((slot,i)=>({slot,role:["background","midground","foreground","atmosphere"][i]})):
      [r.artwork_slot,r.cover_slot].map(slot=>({slot,role:null}));
    const anim={background:"ss-anim-breathe",midground:"ss-anim-drift-slow",foreground:"ss-anim-breathe",atmosphere:r.scene_id?"ss-anim-twinkle":"ss-anim-mist"};
    for(const {slot,role} of slots.filter(v=>connected(v.slot))){const img=document.createElement("img");img.className="ss-artwork-layer"+(anim[role]?" "+anim[role]:"");img.src=slot.r2_url;img.alt="";media.append(img);}
    media.hidden=!media.childElementCount;
  }
  findRecord(id){const m=this.registry.manifest;return [...(m.environments||[]),...(m.stories||[]),...(m.guided_sessions||[]),...(m.affirmations||[]),...(m.ocean_night_sky_scenes||[]),m.reset_3am].find(r=>r&&idOf(r)===id);}
  selectRecord(id){
    const r=this.findRecord(id);if(!r)return;
    if(this.activeModule==="personalized_sleep_library"){const module=r.environment_id?"sleep_and_soundscapes":r.story_id?"story_time_sleep_stories":r.module_id||"sleep_affirmations";this.navigate(module);}
    this.stopPlayback("selection");this.selection=r;
    if(r.environment_id)this.run(async()=>{this.profile=await this.persistence.remember(r.environment_id);});
    this.render();
  }
  async playSelected(ambientOnly=false){
    const r=this.selection;if(!r)return;
    this.stopPlayback("restart");
    let asset=r.narration_slot||r.spoken_slot||r.acoustic_slot, ambient=r.ambient_slot||r.default_ambient_slot;
    let loopPrimary=Boolean(r.scene_id||r.environment_id||ambientOnly),extraAmbientUrls=[];
    if(r.environment_id){
      const stems=(r.default_stem_ids||[]).map(id=>this.registry.getStemById(id)?.slot).filter(connected);
      asset=stems[0];ambient=stems[1];extraAmbientUrls=stems.slice(2).map(connected);
    }
    if(ambientOnly){asset=ambient;ambient=null;extraAmbientUrls=[];}
    await this.playback.play({contentId:idOf(r),title:labelOf(r),narrationUrl:connected(asset)||null,
      ambientUrl:connected(ambient)||null,loopPrimary,extraAmbientUrls,
      startAt:loopPrimary?0:this.profile.playback_positions[idOf(r)]||0});
    if(this.playback.state==="playing")this.logStart=new Date().toISOString();
  }
  async startChannel(index){
    const ch=this.mixer.channels[index],a=this.registry.getStemById(ch.config.primary_stem_id),b=this.registry.getStemById(ch.config.secondary_stem_id);
    if(!connected(a?.slot)&&!connected(b?.slot)&&ch.config.noise_color==="none"){this.setStatus("State: asset_unavailable");return;}
    await this.mixer.setChannelStem(index,"primary",ch.config.primary_stem_id,connected(a?.slot)||null);
    await this.mixer.setChannelStem(index,"secondary",ch.config.secondary_stem_id,connected(b?.slot)||null);
    await this.mixer.startChannel(index);this.setStatus("State: playing");
  }
  bind(b){
    const one=(s,fn)=>b.querySelector(s)?.addEventListener("click",fn);
    const all=(s,event,fn)=>b.querySelectorAll(s).forEach(el=>el.addEventListener(event,()=>fn(el)));
    all("[data-nav]","click",el=>this.navigate(el.dataset.nav));
    all("[data-mode]","click",el=>this.applyDisplayMode(el.dataset.mode));
    all("[data-content]","click",el=>this.selectRecord(el.dataset.content));
    all("[data-favorite]","click",el=>this.run(async()=>{this.profile=(await this.persistence.favorite(el.dataset.favorite,el.dataset.id)).profile;this.render();}));
    b.querySelector("#ss-collection")?.addEventListener("change",e=>{this.collection=e.target.value;this.render();});
    one("#ss-play",()=>this.playSelected().catch(e=>this.setStatus(e.message)));one("#ss-play-ambient",()=>this.playSelected(true).catch(e=>this.setStatus(e.message)));one("#ss-pause",()=>{this.playback.pause();const s=this.lastSnap;if(s.contentId)this.run(()=>this.persistence.savePosition(s.contentId,s.positionSec||0));});
    one("#ss-resume",()=>this.run(()=>this.playback.resume()));one("#ss-restart",()=>this.playback.restart());one("#ss-stop",()=>this.stopPlayback());
    one("#ss-fs-btn",()=>{const art=document.getElementById("ss-media-artwork");if(art?.requestFullscreen&&!art.hidden)art.requestFullscreen().catch(()=>this.setStatus("Fullscreen is unavailable in this browser."));else this.setStatus("Fullscreen is unavailable in this browser.");});
    b.querySelector("#ss-position")?.addEventListener("input",e=>this.playback.seek(Number(e.target.value)));
    b.querySelector("#ss-timer")?.addEventListener("change",e=>{const value=e.target.value;if(!value)return;this.saveAudioPreferences({...this.profile.audio_preferences,default_timer_slot_id:value==="continuous"?null:value,continuous_all_night_default:value==="continuous"});});
    b.querySelector("#ss-mixer-master")?.addEventListener("input",e=>this.mixer.setMasterVolume(e.target.value));
    all("[data-ch-vol]","input",el=>this.mixer.setChannelVolume(Number(el.dataset.chVol),el.value));
    all("[data-ch-mute]","change",el=>this.mixer.setChannelMuted(Number(el.dataset.chMute),el.checked));
    all("[data-ch-stem]","change",el=>{const ch=this.mixer.channels[Number(el.dataset.chStem)];ch.config[el.dataset.kind+"_stem_id"]=el.value||null;ch.revision++;
      if(ch.isPlaying){const s=this.registry.getStemById(el.value);this.run(()=>this.mixer.setChannelStem(ch.index,el.dataset.kind,el.value||null,connected(s?.slot)||null));}});
    all("[data-ch-balance]","input",el=>{const ch=this.mixer.channels[Number(el.dataset.chBalance)];ch.config.crossfade_balance=Number(el.value);ch.revision++;if(this.mixer.ctx)ch.applyParams(this.mixer.ctx);});
    all("[data-ch-noise]","change",el=>{const ch=this.mixer.channels[Number(el.dataset.chNoise)];if(ch.isPlaying)this.mixer.setChannelNoise(ch.index,el.value,ch.config.noise_level||.25);else{ch.config.noise_color=el.value;ch.config.noise_level=ch.config.noise_level||.25;ch.revision++;}});
    all("[data-ch-noise-level]","input",el=>{const ch=this.mixer.channels[Number(el.dataset.chNoiseLevel)];ch.config.noise_level=Number(el.value);ch.revision++;if(this.mixer.ctx)ch.applyParams(this.mixer.ctx);});
    all("[data-ch-warmth]","change",el=>{const ch=this.mixer.channels[Number(el.dataset.chWarmth)];ch.config.warmth.enabled=el.checked;ch.revision++;if(this.mixer.ctx)ch.applyParams(this.mixer.ctx);});
    all("[data-ch-start]","click",el=>this.startChannel(Number(el.dataset.chStart)).catch(e=>this.setStatus(e.message)));
    all("[data-ch-stop]","click",el=>{this.mixer.stopChannel(Number(el.dataset.chStop));if(!this.mixer.channels.some(c=>c.isPlaying))this.setStatus("State: stopped");});
    one("#ss-save-mix",()=>{const payload={...this.mixer.exportSnapshot(),name:b.querySelector("#ss-mix-name").value,notes:b.querySelector("#ss-mix-notes").value};this.run(async()=>{const saved=await this.persistence.saveMix(payload,this.selectedMix?.mix_id);this.profile.saved_mixes[saved.mix_id]=saved;this.selectedMix=saved;this.render();});});
    one("#ss-new-mix",()=>{this.selectedMix=null;this.render();});
    all("[data-restore]","click",el=>{const mix=this.profile.saved_mixes[el.dataset.restore];this.navigate("personal_sound_mixer");this.mixer.restoreSnapshot(mix);this.selectedMix=mix;this.render();});
    all("[data-delete]","click",el=>this.run(async()=>{await this.persistence.deleteMix(el.dataset.delete);delete this.profile.saved_mixes[el.dataset.delete];this.render();}));
    b.querySelector("#ss-search-form")?.addEventListener("submit",e=>{e.preventDefault();this.searchText=b.querySelector("#ss-search").value;this.run(async()=>{this.searchHits=await this.persistence.search(this.searchText);this.render();});});
    all("[data-audio-pref]","change",el=>this.saveAudioPreferences({...this.profile.audio_preferences,[el.dataset.audioPref]:Number(el.value)}));
    b.querySelector("#ss-fade-curve")?.addEventListener("change",e=>this.saveAudioPreferences({...this.profile.audio_preferences,default_fade_curve:e.target.value}));
    b.querySelector("#ss-continuous-story")?.addEventListener("change",e=>this.saveAudioPreferences({...this.profile.audio_preferences,continuous_story_playback:e.target.checked}));
  }
  renderFooter(snap){
    const prior=this.lastSnap;
    if(snap.state==="stopped"&&this.logStart){
      this.finishSession(prior,snap.endReason||"stopped");
      const next=(snap.endReason==="completed"&&this.activeModule==="story_time_sleep_stories"&&this.profile.audio_preferences.continuous_story_playback)?this.selection?.continuous_next_story_id:null;
      if(next)queueMicrotask(()=>{if(this.activeModule==="story_time_sleep_stories"){this.selection=this.findRecord(next);this.render();this.playSelected().catch(e=>this.setStatus(e.message));}});
    }
    this.lastSnap=snap;this.setStatus(`State: ${snap.state}${snap.lastError?" — "+snap.lastError:""}`);
    const time=document.getElementById("ss-time");if(time)time.textContent=fmt(snap.positionSec)+" / "+fmt(snap.durationSec);
    const pos=document.getElementById("ss-position");if(pos){pos.disabled=!Number.isFinite(snap.durationSec);pos.max=snap.durationSec||1;pos.value=snap.positionSec||0;}
  }
}
if(typeof document!=="undefined"){
  window.addEventListener("DOMContentLoaded",()=>{
    const app=new SleepSuiteApp();window.__ANEIRA_SLEEP_SUITE__=app;
    document.getElementById("ss-home-btn")?.addEventListener("click",()=>app.navigate("sleep_suite_library"));
    window.addEventListener("pagehide",()=>{app.stopPlayback("navigation");app.stopMixer();});
    app.init();
  });
}
