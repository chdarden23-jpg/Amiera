/* ANEIRA Sleep Suite controller: isolated from Breathing Bubble and existing tools. */
(async function(){'use strict';
const $=id=>document.getElementById(id),escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const root=$('sleepSuiteRoot'),canvas=$('sleepVisualCanvas'),chrome=$('sleepChrome'),sheet=$('sleepSheet'),body=$('sleepSheetBody'),sheetTitle=$('sleepSheetTitle'),error=$('sleepError');
const banner=(message)=>{error.textContent=message;error.hidden=false;clearTimeout(banner.timer);banner.timer=setTimeout(()=>error.hidden=true,5000)};
let boot;
try{const res=await fetch('/api/sleep/bootstrap',{credentials:'same-origin'});if(!res.ok)throw new Error(res.status===401||res.status===403?'Please sign in to ANEIRA to access Sleep & Soundscapes.':'Unable to load Sleep Suite settings.');boot=await res.json();}catch(e){sheet.setAttribute("aria-busy","false");body.textContent=e.message;return;}
const byId=Object.fromEntries(boot.environments.map(e=>[e.id,e]));
const state={settings:{...boot.settings},favorites:new Set(boot.favorites||[]),mixes:boot.custom_mixes||[],env:byId[boot.settings.last_environment_id]||boot.environments[0],mixId:null,realm:'home',query:'',lastMix:boot.last_mix||null,lastPlayed:boot.last_mix?.last_played_environment_id||null,focusOrigin:null,saveQueue:Promise.resolve(),sheet:null,fullscreen:false,nativeFull:false,wake:null,chromeTimer:null,saveTimer:null,playingSince:null,usedRescue:false,usedBlackout:false,logged:false};
let librarySection='suite',manifest=[],manifestStatus='loading',newSession=null,immersive=null,setupScene=null;
const visuals=new window.SleepVisualEngine(canvas);
const audio=new window.SleepAudioEngine({availableStems:boot.available_stems,keepaliveUrl:boot.keepalive_url,
 onPlaybackStateChange:(playing,reason)=>{ $('sleepPlayBtn').textContent=playing?'Pause':'Play sanctuary';$('sleepPlayBtn').setAttribute('aria-pressed',String(playing));root.classList.toggle('playing',playing);if(playing){wakeAcquire();hideLater();}else{wakeRelease();showChrome();}if(immersive?.kind==='sanctuary'){if(playing)hideImmersiveLater();else revealImmersive();refreshImmersiveTransport();}if(reason&&reason!=='paused'&&reason!=='finished')banner(reason);},
 onTimerTick:({remainingSec,mode})=>{$('sleepTimerBadge').textContent=mode==='all_night'?'All night':`${Math.floor(remainingSec/60)}:${String(remainingSec%60).padStart(2,'0')}`;},
 onTimerComplete:({elapsedSec})=>{$('sleepTimerBadge').textContent='Rest complete';logSession(elapsedSec);if(immersive?.kind==='sanctuary'){refreshImmersiveTransport('Rest complete');revealImmersive();}},
 onVisualPulse:(type,power)=>visuals.triggerPulse(type,power)});
const getMix=()=>({...audio.mix,secondary_stem:audio.mix.secondary_stem||state.env.audio.secondary_stem});
function updateHead(){
 $('sleepEnvTitle').textContent=state.mixId?(state.mixes.find(m=>m.id===state.mixId)?.name||state.env.name):state.env.name;
 $('sleepEnvSubtitle').textContent=state.env.subtitle;
 const f=state.favorites.has(state.env.id);$('sleepFavBtn').textContent=f?'♥ Saved':'♡ Save';$('sleepFavBtn').setAttribute('aria-pressed',String(f));$('sleepFavBtn').classList.toggle('is-active',f);
}
const jsonHeaders={'Content-Type':'application/json'};
async function send(url,method,payload){const r=await fetch(url,{method,credentials:'same-origin',headers:jsonHeaders,keepalive:true,body:JSON.stringify(payload)});if(!r.ok)throw Error('Unable to save Sleep Suite changes. Try again.');return r.json();}
function rememberMix(){state.lastMix={base_environment_id:state.env.id,mix:getMix(),warmth_lpf_hz:state.settings.warmth_lpf_hz,last_played_environment_id:state.lastPlayed};saveSettings();}
function flushSettings(){clearTimeout(state.saveTimer);state.saveTimer=null;const settings={...state.settings},last=state.lastMix?JSON.parse(JSON.stringify(state.lastMix)):null;
 state.saveQueue=state.saveQueue.catch(()=>{}).then(async()=>{await send('/api/sleep/settings','POST',settings);if(last)await send('/api/sleep/last-mix','PUT',last);}).catch(e=>banner(e.message));return state.saveQueue;}
function saveSettings(){clearTimeout(state.saveTimer);state.saveTimer=setTimeout(flushSettings,450);}
chrome.addEventListener('focusin',()=>showChrome());
function showChrome(){clearTimeout(state.chromeTimer);chrome.classList.remove('is-hidden');hideLater();}
function hideLater(){clearTimeout(state.chromeTimer);if(!audio.isPlaying||state.sheet||state.settings.dimmer_level<=.01)return;state.chromeTimer=setTimeout(()=>{if(audio.isPlaying&&!state.sheet&&!chrome.contains(document.activeElement))chrome.classList.add('is-hidden')},5200)}
async function wakeAcquire(){if(state.settings.dimmer_level<=.01||document.hidden||!navigator.wakeLock||state.wake)return;try{const lock=await navigator.wakeLock.request('screen');if(!audio.isPlaying||state.settings.dimmer_level<=.01){await lock.release();return;}state.wake=lock;lock.addEventListener('release',()=>{if(state.wake===lock)state.wake=null;});}catch(_){}}
async function wakeRelease(){if(!state.wake)return;try{await state.wake.release()}catch(_){ }state.wake=null;}
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&audio.isPlaying)wakeAcquire()});
function applyDimmer(level){level=Math.max(0,Math.min(1,Number(level)));state.settings.dimmer_level=level;if(level<=.01){state.usedBlackout=true;wakeRelease();}else if(audio.isPlaying)wakeAcquire();
 visuals.setDisplayOptions({dimmerLevel:level,circadianAmber:state.settings.circadian_amber});root.classList.toggle('is-blackout',level<=.01);$('sleepBlackoutWake').hidden=level>.01;chrome.inert=level<=.01||!!state.sheet;if(level<=.01)$('sleepBlackoutWake').focus({preventScroll:true});saveSettings();}
function closeSheet(){if(!state.sheet)return;if(newSession)endNewSession();state.sheet=null;root.classList.remove("ss-library-view");sheet.hidden=true;chrome.inert=state.settings.dimmer_level<=.01;document.querySelectorAll('[data-sheet]').forEach(b=>{b.classList.remove('is-active');b.setAttribute('aria-expanded','false');});if(state.settings.dimmer_level>.01)state.focusOrigin?.focus({preventScroll:true});else $('sleepBlackoutWake').focus({preventScroll:true});hideLater();}
function openSheet(name){if(state.sheet===name){closeSheet();return;}state.focusOrigin=root.classList.contains('ss-library-view')&&!state.sheet?document.querySelector('[data-sheet=library]'):document.activeElement;state.sheet=name;root.classList.toggle('ss-library-view',name==='library');sheet.dataset.panel=name;sheet.hidden=false;sheet.setAttribute('aria-busy','false');$('sleepSheetClose').disabled=false;$('sleepSheetClose').textContent=name==='library'?'Back':'Done';showChrome();chrome.inert=true;clearTimeout(state.chromeTimer);document.querySelectorAll('[data-sheet]').forEach(b=>{b.classList.toggle('is-active',b.dataset.sheet===name);b.setAttribute('aria-expanded',String(b.dataset.sheet===name));});
 if(name==='library'){librarySection='suite';state.realm='home';state.query='';renderLibrary();}else if(name==='mixer')renderMixer();else if(name==='timer')renderTimer();else if(name==='display')renderDisplay();$('sleepSheetClose').focus({preventScroll:true});}
async function choose(env,mix=null,autoplay=true,rescue=false){
 if(state.selecting||audio.starting)return false;state.selecting=true;try{
 if(!audio.isPlaying&&audio.elapsedPlayMs===0){state.logged=false;state.usedRescue=rescue;state.usedBlackout=state.settings.dimmer_level<=.01;}
 const previous={env:state.env,mixId:state.mixId,warmth:state.settings.warmth_lpf_hz};
 state.env=env;state.mixId=mix?.id||null;state.settings.last_environment_id=env.id;
 state.settings.warmth_lpf_hz=mix?.warmth_lpf_hz??env.audio.default_lpf_hz;
 audio.setWarmthHz(state.settings.warmth_lpf_hz);
 if(autoplay){const ok=await audio.play(env,mix?.mix||env.audio.default_mix);if(ok)state.lastPlayed=env.id;if(!ok){if(audio.isPlaying){state.env=previous.env;state.mixId=previous.mixId;state.settings.last_environment_id=previous.env.id;state.settings.warmth_lpf_hz=previous.warmth;audio.setWarmthHz(previous.warmth);}else banner('Audio playback unavailable. Tap Play again to start.');}}
 else await audio.loadEnvironment(env,mix?.mix||null);
 visuals.setEnvironment(state.env);updateHead();rememberMix();return true;
 }finally{state.selecting=false;}
}
function filteredScenes(){const q=state.query.toLocaleLowerCase().trim();return boot.environments.filter(e=>(state.realm==='all'||state.realm==='favorites'&&state.favorites.has(e.id)||state.realm===e.realm)&&( !q||(e.name+' '+e.subtitle+' '+e.realm_name).toLocaleLowerCase().includes(q)))}
function sceneHTML(e){const url=e.visual.image_url||('/static/images/sleep_scenes/'+encodeURIComponent(e.id)+'.webp');return `<button type="button" class="ss-scene-item ${state.env.id===e.id&&!state.mixId?'selected':''}" data-env="${escape(e.id)}"><img class="ss-scene-thumb" src="${escape(url)}" alt="" loading="lazy" decoding="async"><span><strong>${escape(e.name)}</strong><small>${escape(e.realm_name)}</small></span></button>`}
function renderLibrary({retainFocus=false}={}){
 if(librarySection!=='soundscapes'){renderSuite();return;}
 sheetTitle.textContent='Soundscapes';const q=state.query.trim(),isHome=state.realm==='home'&&!q;
 const action=(id,label,sub='')=>`<button type="button" class="ss-library-action" data-realm="${id}"><strong>${escape(label)}</strong>${sub?`<small>${escape(sub)}</small>`:''}</button>`;
 const collections=boot.realms.map(r=>{const scenes=boot.environments.filter(e=>e.realm===r.id);const image=scenes[0]?.visual.image_url||'';return `<button class="ss-collection" type="button" data-realm="${escape(r.id)}"><img src="${escape(image)}" alt="" loading="lazy" decoding="async"><span><strong>${escape(r.name)}</strong><small>${scenes.length} environments</small></span></button>`;}).join('');
 const last=state.lastMix&&byId[state.lastMix.base_environment_id];
 const featured=last||state.env,played=state.lastPlayed&&byId[state.lastPlayed];const featuredHtml=`<div class="ss-last"><img src="${escape(featured.visual.image_url)}" alt="" decoding="async"><div><small>${played&&played.id===featured.id?'LAST PLAYED SANCTUARY':'RETURN TO YOUR NIGHT'}</small><strong>${escape(featured.name)}</strong>${played&&played.id!==featured.id?`<small>Last played: ${escape(played.name)}</small>`:''}<button type="button" class="ss-gold" id="ssRestore">${last?'Restore previous mix':'Choose sanctuary'}</button></div></div>`;
 const results=state.realm==='mixes'&&!q?(state.mixes.length?state.mixes.map(m=>`<div class="ss-mix-card"><button type="button" class="ss-scene-item" data-mix="${m.id}"><strong>${escape(m.name)}</strong><small>${escape(byId[m.base_environment_id]?.name||'')}</small></button><div class="ss-mix-actions"><button type="button" data-rename-mix="${m.id}">Rename</button><button type="button" data-update-mix="${m.id}">Update from current mix</button><button type="button" data-delete-mix="${m.id}">Delete</button></div></div>`).join(''):'<p>No saved mixes yet. Create one in the Mixer.</p>'):
 (boot.environments.filter(e=>q?(e.name+' '+e.subtitle+' '+e.realm_name).toLocaleLowerCase().includes(q.toLocaleLowerCase()):state.realm==='all'||state.realm==='favorites'&&state.favorites.has(e.id)||state.realm===e.realm).map(sceneHTML).join('')||'<p>No matching scenes.</p>');
 body.innerHTML=`<button class="ss-back ss-chip" id="ssSuiteBack" type="button">‹ Sleep Suite</button><p class="ss-library-kicker">66 sanctuaries · 6 collections</p><input class="ss-search" type="search" id="ssSearch" placeholder="Search all 66 sanctuaries" value="${escape(state.query)}" aria-label="Search all 66 sleep environments">`+(isHome?`${featuredHtml}<div class="ss-library-actions">${action('favorites','Favorites',String(state.favorites.size)+' saved')}${action('mixes','My Mixes',String(state.mixes.length)+' saved')}</div><button class="ss-library-action ss-extra-link" id="ssRecorded" type="button"><strong>Ritual &amp; ocean soundscapes</strong><small>Original recorded atmospheres</small></button><h3 class="ss-library-label">Explore collections</h3><div class="ss-collections">${collections}</div><button class="ss-gold ss-browse-all" type="button" data-realm="all">Browse all 66 sanctuaries</button>`:`<div class="ss-library-return">${action('home','All collections')}<span>${q?'Search results':escape(boot.realms.find(r=>r.id===state.realm)?.name||({all:'All sanctuaries',favorites:'Favorites',mixes:'My Mixes'}[state.realm]||''))}</span></div><div class="ss-scene-list" id="ssSceneResults">${results}</div>`);
 $('ssSuiteBack').onclick=()=>navigateSuite('suite');$('ssRecorded')?.addEventListener('click',()=>navigateSuite('recorded'));
 const input=$('ssSearch');input.addEventListener('input',()=>{state.query=input.value;const cur=body.scrollTop;renderLibrary({retainFocus:true});body.scrollTop=cur;});if(retainFocus){input.focus();}
 $('ssRestore')?.addEventListener('click',()=>{openSanctuarySetup(featured,last?state.lastMix:null);});
 body.querySelectorAll('[data-realm]').forEach(b=>b.addEventListener('click',()=>{state.realm=b.dataset.realm;state.query='';renderLibrary();body.scrollTop=0;$('ssSearch').focus();}));
 body.querySelectorAll('[data-env]').forEach(b=>b.addEventListener('click',()=>{const env=byId[b.dataset.env];if(env){openSanctuarySetup(env,null);}}));
 body.querySelectorAll('[data-mix]').forEach(b=>b.addEventListener('click',()=>{const m=state.mixes.find(m=>m.id===Number(b.dataset.mix));if(m&&byId[m.base_environment_id]){openSanctuarySetup(byId[m.base_environment_id],m);}}));
 body.querySelectorAll('[data-rename-mix]').forEach(b=>b.addEventListener('click',()=>{const m=state.mixes.find(x=>x.id===Number(b.dataset.renameMix));const form=document.createElement('form');form.className='ss-mix-edit';form.innerHTML='<label>New mix name <input class="ss-search" maxlength="60" required></label><button type="submit" class="ss-gold">Save name</button><button type="button" class="ss-chip" data-cancel>Cancel</button>';const input=form.querySelector('input');input.value=m.name;b.closest('.ss-mix-card').append(form);b.disabled=true;form.querySelector('[data-cancel]').onclick=()=>{form.remove();b.disabled=false;b.focus();};form.onsubmit=async e=>{e.preventDefault();try{await changeMix(m.id,{name:input.value});}catch(e){banner(e.message);}};input.focus();}));
 body.querySelectorAll('[data-update-mix]').forEach(b=>b.addEventListener('click',async()=>{try{await changeMix(Number(b.dataset.updateMix),{base_environment_id:state.env.id,mix:getMix(),warmth_lpf_hz:state.settings.warmth_lpf_hz});}catch(e){banner(e.message);}}));
 body.querySelectorAll('[data-delete-mix]').forEach(b=>b.addEventListener('click',async()=>{try{const id=Number(b.dataset.deleteMix);await send('/api/sleep/mixes/'+id,'DELETE',{});state.mixes=state.mixes.filter(m=>m.id!==id);if(state.mixId===id)state.mixId=null;updateHead();renderLibrary();}catch(e){banner(e.message);}}));
}
async function changeMix(id,patch){const d=await send('/api/sleep/mixes/'+id,'PATCH',patch);state.mixes=state.mixes.map(m=>m.id===id?d.mix:m);updateHead();renderLibrary();$('ssSearch').focus();}
function renderMixer(){sheetTitle.textContent='Advanced Mixer';const m=audio.mix;
 const sliders=[['primary','Primary environment'],['secondary','Secondary atmosphere'],['mask','Noise masking'],['harmonic','Harmonic warmth']];
 body.innerHTML=sliders.map(([k,label])=>`<div class="ss-row stack"><label for="ss-level-${k}">${label} <output id="ss-output-${k}">${Math.round((m[k]||0)*100)}%</output></label><input type="range" min="0" max="1" step=".02" id="ss-level-${k}" data-mix-level="${k}" value="${m[k]||0}" aria-valuetext="${Math.round((m[k]||0)*100)} percent" ${k==='harmonic'&&!state.env.audio.drone_hz?'disabled aria-describedby="ssHarmonicNote"':''}></div>`).join('')+
 `<p id="ssHarmonicNote" class="ss-muted">${state.env.audio.drone_hz?'Harmonic layer available in this sanctuary.':'This sanctuary has no configured harmonic drone.'}</p><div class="ss-row stack"><label for="ss-secondary">Secondary sound source</label><select class="ss-search" id="ss-secondary">${Object.keys(boot.available_stems).sort().map(st=>`<option value="${escape(st)}" ${((m.secondary_stem||state.env.audio.secondary_stem)===st)?'selected':''}>${escape(st.replaceAll('_',' '))}</option>`).join('')}</select></div>`+
 `<div class="ss-chip-row">${['brown','pink','green'].map(c=>`<button type="button" data-mask="${c}" class="ss-chip ${m.mask_color===c?'is-active':''}" aria-pressed="${m.mask_color===c}">${c[0].toUpperCase()+c.slice(1)} noise</button>`).join('')}</div>`+
 `<div class="ss-row stack"><label for="ssWarmth">Procedural warmth filter <output id="ssWarmthLabel">${state.settings.warmth_lpf_hz} Hz</output></label><input id="ssWarmth" aria-valuetext="${state.settings.warmth_lpf_hz} hertz" type="range" min="260" max="3200" step="20" value="${state.settings.warmth_lpf_hz}"></div>`+
 `<div class="ss-save-row"><input type="text" id="ssMixName" class="ss-search" maxlength="60" placeholder="Name this custom mix" aria-label="Name this custom mix"><button class="ss-gold" type="button" id="ssSaveMix">Save mix</button></div><p class="ss-muted" id="ssMixFeedback">Your mix saves privately to your ANEIRA account.</p>`;
 body.querySelectorAll('[data-mix-level]').forEach(el=>el.addEventListener('input',()=>{const k=el.dataset.mixLevel,v=Number(el.value);audio.setChannelLevel(k,v);$('ss-output-'+k).textContent=Math.round(v*100)+'%';el.setAttribute('aria-valuetext',Math.round(v*100)+' percent');rememberMix();}));
 body.querySelectorAll('[data-mask]').forEach(el=>el.addEventListener('click',()=>{audio.setMaskColor(el.dataset.mask);body.querySelectorAll('[data-mask]').forEach(b=>{b.classList.toggle('is-active',b===el);b.setAttribute('aria-pressed',String(b===el));});rememberMix();}));
 $('ss-secondary').addEventListener('change',()=>{const next=$('ss-secondary').value;if(audio.isPlaying)audio.loadEnvironment(state.env,{...audio.mix,secondary_stem:next}).then(ok=>{if(!ok)renderMixer();rememberMix();});else{audio.mix.secondary_stem=next;rememberMix();}});
 $('ssWarmth').addEventListener('input',e=>{const v=Number(e.target.value);state.settings.warmth_lpf_hz=v;audio.setWarmthHz(v);$('ssWarmthLabel').textContent=v+' Hz';e.target.setAttribute('aria-valuetext',v+' hertz');rememberMix();});
 $('ssSaveMix').addEventListener('click',async()=>{const name=$('ssMixName').value.trim()||state.env.name+' Mix';
  try{const r=await fetch('/api/sleep/mixes',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,base_environment_id:state.env.id,mix:getMix(),warmth_lpf_hz:state.settings.warmth_lpf_hz})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Save failed');state.mixes.unshift(d.mix);$('ssMixName').value='';$('ssMixFeedback').textContent='Saved to My Mixes.';}catch(e){banner(e.message)}
 });
}
function renderTimer(){sheetTitle.textContent='Sleep Timer & Wind-Down';
 const times=[0,15,30,45,60,90,120,240,480];
 body.innerHTML=`<p>Choose an automatic fade to silence, or let sound play all night.</p><div class="ss-chip-row">${times.map(n=>`<button type="button" data-timer="${n}" class="ss-chip ${state.settings.timer_minutes===n?'is-active':''}" aria-pressed="${state.settings.timer_minutes===n}">${n?n+' min':'All night'}</button>`).join('')}</div><div class="ss-row"><label for="ssArc">Adaptive wind-down warmth</label><input id="ssArc" type="checkbox" ${state.settings.wind_down_arc?'checked':''}></div><div class="ss-row stack"><label for="ssFade">Fade-out duration: <output id="ssFadeLabel">${state.settings.fade_out_seconds} seconds</output></label><input type="range" id="ssFade" aria-valuetext="${state.settings.fade_out_seconds} seconds" min="15" max="300" step="15" value="${state.settings.fade_out_seconds}"></div>`;
 body.querySelectorAll('[data-timer]').forEach(btn=>btn.addEventListener('click',()=>{state.settings.timer_minutes=Number(btn.dataset.timer);audio.configureTimer(state.settings.timer_minutes,state.settings.fade_out_seconds,state.settings.wind_down_arc,{restart:true});$('sleepTimerBadge').textContent=state.settings.timer_minutes?`${state.settings.timer_minutes}:00`:'All night';saveSettings();renderTimer();if(setupScene?.advanced)setupBack();body.querySelector('[data-timer="'+state.settings.timer_minutes+'"]')?.focus();}));
 $('ssArc').addEventListener('change',e=>{state.settings.wind_down_arc=e.target.checked;audio.configureTimer(state.settings.timer_minutes,state.settings.fade_out_seconds,state.settings.wind_down_arc);saveSettings();});
 $('ssFade').addEventListener('input',e=>{$('ssFadeLabel').textContent=e.target.value+' seconds';e.target.setAttribute('aria-valuetext',e.target.value+' seconds');});
 $('ssFade').addEventListener('change',e=>{state.settings.fade_out_seconds=Number(e.target.value);audio.configureTimer(state.settings.timer_minutes,state.settings.fade_out_seconds,state.settings.wind_down_arc);saveSettings();});
}
function renderDisplay(){sheetTitle.textContent='Bedside Visual Settings';const dims=[{v:1,label:'Full atmosphere'},{v:.45,label:'Dim'},{v:.15,label:'Ember'},{v:0,label:'OLED blackout'}];
 body.innerHTML=`<div class="ss-chip-row">${dims.map(x=>`<button type="button" class="ss-chip ${Math.abs(state.settings.dimmer_level-x.v)<.02?'is-active':''}" aria-pressed="${Math.abs(state.settings.dimmer_level-x.v)<.02}" data-dim="${x.v}">${x.label}</button>`).join('')}</div><div class="ss-row"><label for="ssAmber">Warm amber color filter</label><input id="ssAmber" type="checkbox" ${state.settings.circadian_amber?'checked':''}></div><p>Blackout keeps the screen pure black while audio continues. Tap the screen to restore it.</p>`;
 body.querySelectorAll('[data-dim]').forEach(b=>b.addEventListener('click',()=>{applyDimmer(Number(b.dataset.dim));if(state.settings.dimmer_level===0)closeSheet();else{renderDisplay();body.querySelector('[data-dim="'+state.settings.dimmer_level+'"]')?.focus();}}));
 $('ssAmber').addEventListener('change',e=>{state.settings.circadian_amber=e.target.checked;visuals.setDisplayOptions({circadianAmber:e.target.checked});saveSettings();});
}
async function fullToggle(){
 if(!state.fullscreen){let enteredNative=false;
  if(root.requestFullscreen&&document.fullscreenEnabled){try{await root.requestFullscreen();enteredNative=true}catch(_){}}
  state.fullscreen=true;state.nativeFull=enteredNative;root.classList.add('ss-fullscreen');document.documentElement.classList.add('ss-no-scroll');$('sleepFullscreenBtn').textContent='Exit full';$('sleepFullscreenBtn').setAttribute('aria-pressed','true');closeSheet();setTimeout(()=>visuals.resize(),120);
 }else{
  const native=state.nativeFull;state.nativeFull=false;state.fullscreen=false;
  if(native&&document.fullscreenElement){try{await document.exitFullscreen()}catch(_){}}
  root.classList.remove('ss-fullscreen');document.documentElement.classList.remove('ss-no-scroll');$('sleepFullscreenBtn').textContent='Expand';$('sleepFullscreenBtn').setAttribute('aria-pressed','false');visuals.resize();
 }
}
document.addEventListener('fullscreenchange',()=>{if(state.nativeFull&&!document.fullscreenElement){state.nativeFull=false;state.fullscreen=false;root.classList.remove('ss-fullscreen');document.documentElement.classList.remove('ss-no-scroll');$('sleepFullscreenBtn').textContent='Expand';$('sleepFullscreenBtn').setAttribute('aria-pressed','false');visuals.resize();}});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&immersive){e.preventDefault();exitImmersive();return;}if(e.key==='Escape'&&state.sheet){e.preventDefault();backFromSetup();return;}if(e.key==='Escape'&&state.settings.dimmer_level<=.01){applyDimmer(.45);showChrome();$('sleepBlackoutBtn').focus();return;}if(e.key==='Escape'&&state.fullscreen&&!document.fullscreenElement)fullToggle();if(e.key==='Tab'&&state.sheet){const items=[...sheet.querySelectorAll('button:not(:disabled),input:not(:disabled),select:not(:disabled),a[href]')].filter(x=>x.getClientRects().length);const first=items[0],last=items.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus();}}});
async function logSession(seconds){if(state.logged||seconds<30)return;state.logged=true;try{const response=await fetch('/api/sleep/sessions',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({environment_id:state.env.id,custom_mix_id:state.mixId,timer_minutes:state.settings.timer_minutes,duration_listened_sec:seconds,used_oled_blackout:state.usedBlackout,used_rescue_mode:state.usedRescue})});if(!response.ok)throw Error('Session log could not be saved');}catch(_){state.logged=false;banner('Session history could not be saved.');}}
$('sleepPlayBtn').addEventListener('click',async()=>{if(audio.isPlaying){audio.pause();return;}if(audio.starting)return;if(audio.elapsedPlayMs===0){state.logged=false;state.usedRescue=false;state.usedBlackout=state.settings.dimmer_level<=.01;}if(await audio.play(state.env)){state.lastPlayed=state.env.id;rememberMix();}});
$('sleepFullscreenBtn').addEventListener('click',fullToggle);
$('sleepFavBtn').addEventListener('click',async()=>{try{const r=await fetch('/api/sleep/favorites/'+encodeURIComponent(state.env.id),{method:'POST',credentials:'same-origin'});if(!r.ok)throw Error('Could not update favorite');const d=await r.json();state.favorites=new Set(d.favorites);updateHead();}catch(e){banner(e.message)}});
$('sleepRescueBtn').addEventListener('click',async()=>{
 state.usedRescue=true;state.settings.timer_minutes=45;state.settings.fade_out_seconds=90;state.settings.circadian_amber=true;state.settings.wind_down_arc=true;
 visuals.setDisplayOptions({circadianAmber:true});audio.configureTimer(45,90,true,{restart:true});applyDimmer(.15);closeSheet();
 await choose(byId[state.settings.rescue_environment_id]||byId.noise_pure_stillness,null,true,true);
});
$('sleepBlackoutBtn').addEventListener('click',()=>{applyDimmer(0);closeSheet();});
$('sleepBlackoutWake').addEventListener('click',()=>{if(immersive){immersive.blackout=false;root.classList.remove('is-blackout');$('sleepBlackoutWake').hidden=true;visuals.setDisplayOptions({dimmerLevel:.45,circadianAmber:state.settings.circadian_amber});revealImmersive();return;}applyDimmer(.45);showChrome();$('sleepBlackoutBtn').focus();});
document.querySelectorAll('[data-sheet]').forEach(btn=>{btn.setAttribute('aria-controls','sleepSheet');btn.setAttribute('aria-expanded','false');btn.addEventListener('click',()=>openSheet(btn.dataset.sheet));});
$('sleepSheetClose').addEventListener('click',backFromSetup);
canvas.addEventListener('click',()=>{if(immersive){revealImmersive();return;}if(state.sheet)closeSheet();else if(chrome.classList.contains('is-hidden'))showChrome();else if(audio.isPlaying)chrome.classList.add('is-hidden');});
window.addEventListener('pagehide',()=>{if(newSession)endNewSession();if(state.saveTimer){clearTimeout(state.saveTimer);send('/api/sleep/settings','POST',state.settings).catch(()=>{});if(state.lastMix)send('/api/sleep/last-mix','PUT',state.lastMix).catch(()=>{});}if(state.logged)return;const secs=Math.floor((audio.elapsedPlayMs+(audio.isPlaying?Date.now()-audio.lastPlayStarted:0))/1000);if(secs<30)return;state.logged=true;try{navigator.sendBeacon('/api/sleep/sessions',new Blob([JSON.stringify({environment_id:state.env.id,custom_mix_id:state.mixId,timer_minutes:state.settings.timer_minutes,duration_listened_sec:secs,used_oled_blackout:state.usedBlackout,used_rescue_mode:state.usedRescue})],{type:'application/json'}));}catch(_){}});
// Original recordings are catalogued separately from the unchanged sanctuary engine.
const categories=[
 ['soundscapes','Sleep Soundscapes','Explore your 66 environmental sanctuaries, personal mixes and original recorded atmospheres.'],
 ['guided','Guided Sleep','Relax from head to toe and gently unwind the day.'],
 ['affirmations','Sleep Affirmations','Optional, clearly audible spoken reminders for confidence, discipline, self-worth and abundance.'],
 ['stories','Sleep Stories','Original bedtime stories for an unhurried journey to rest.']
];
const sceneImage=e=>escape(e?.visual?.image_url||'/static/images/sleep_scenes/'+(e?.id||state.env.id)+'.webp');
const artFor=(cat,i=0)=>boot.environments[(cat==='soundscapes'?0:cat==='guided'?12:cat==='affirmations'?31:45)+i%6]||state.env;
const mainAtlas=(x)=>'<i class="ss-main-atlas ss-tile-'+x+'" aria-hidden="true"></i>';
const affirmationArt=(id)=>({steady_discipline:'tl',gentle_self_worth:'tr',open_to_abundance:'bl'}[id]||null);
const trackArt=(r,cat,i=0)=>affirmationArt(r.id)?'<i class="ss-affirm-atlas ss-tile-'+affirmationArt(r.id)+'" aria-hidden="true"></i>':'<img src="'+sceneImage(byId[r.recommended_environment]||artFor(cat,i))+'" alt="">';
const fileURL=r=>'/static/audio/aneira-new/'+encodeURIComponent(r.filename);
function navigateSuite(section){setupScene=null;librarySection=section;state.realm='home';state.query='';renderLibrary();body.scrollTop=0;sheetTitle.focus?.();}

function ensureSetupPanel(){
 state.sheet='library';root.classList.remove('ss-immersive');root.classList.add('ss-library-view');sheet.dataset.panel='library';sheet.hidden=false;sheet.setAttribute('aria-busy','false');chrome.inert=true;$('sleepSheetClose').textContent='Back';$('sleepSheetClose').disabled=false;
}
function backFromSetup(){
 if(immersive){exitImmersive();return;}
 if(newSession){let cat=newSession.category;endNewSession();navigateSuite(cat==='soundscapes'?'recorded':cat);return;}
 if(setupScene){if(setupScene.advanced){setupScene.advanced=false;renderSanctuarySetup();return;}navigateSuite('soundscapes');return;}
 if(librarySection!=='suite'){navigateSuite(librarySection==='recorded'?'soundscapes':'suite');return;}
 location.href='/dashboard/';
}
function timerOptions(selected){return [0,15,30,45,60,90,120,240,480].map(n=>'<option value="'+n+'"'+(Number(selected)===n?' selected':'')+'>'+(n?n+' minutes':'All night')+'</option>').join('');}
function displayOptions(selected){return [[1,'Full atmosphere'],[.45,'Dim'],[.15,'Ember'],[0,'OLED blackout']].map(([n,t])=>'<option value="'+n+'"'+(Number(selected)===n?' selected':'')+'>'+t+'</option>').join('');}
async function openSanctuarySetup(env,mix=null,rescue=false){
 ensureSetupPanel();if(audio.isPlaying)audio.pause();if(newSession)endNewSession();setupScene={env,mix,rescue,advanced:false,volume:1};
 await choose(env,mix,false,rescue);
 if(!setupScene||setupScene.env!==env)return;
 if(rescue){state.settings.timer_minutes=45;state.settings.fade_out_seconds=90;state.settings.circadian_amber=true;state.settings.wind_down_arc=true;state.settings.dimmer_level=.15;saveSettings();}
 setupScene.baseMix={...getMix()};renderSanctuarySetup();
}
function renderSanctuarySetup(){
 ensureSetupPanel();if(!setupScene)return;const sc=setupScene,env=state.env;sheetTitle.textContent='Sleep Soundscapes';
 body.innerHTML='<button type="button" class="ss-chip ss-back" id="ssSceneBack">‹ Library</button><div class="ss-session-art"><img alt="" src="'+sceneImage(env)+'"></div><section class="ss-session-detail"><h3>'+escape(sc.mix?.name||env.name)+'</h3><p>'+escape(env.subtitle)+'</p><div class="ss-row stack"><label for="ssMainSound">Sound volume <output id="ssMainSoundValue">'+Math.round(sc.volume*100)+'%</output></label><input id="ssMainSound" type="range" min="0" max="1" step=".05" value="'+sc.volume+'"></div><div class="ss-setup-grid"><div class="ss-row stack"><label for="ssSceneTimer">Sleep timer</label><select class="ss-search" id="ssSceneTimer">'+timerOptions(state.settings.timer_minutes)+'</select></div><div class="ss-row stack"><label for="ssSceneDisplay">Display</label><select class="ss-search" id="ssSceneDisplay">'+displayOptions(state.settings.dimmer_level)+'</select></div></div><div class="ss-setup-options"><button type="button" class="ss-chip" id="ssSceneFavorite">'+(state.favorites.has(env.id)?'♥ Saved':'♡ Save')+'</button><button type="button" class="ss-chip" id="ssSceneAdvanced">Advanced Mixer</button><button type="button" class="ss-chip" id="ssSceneTimerAdvanced">Timer &amp; wind-down</button><button type="button" class="ss-chip" id="ssSceneDisplayAdvanced">Visual settings</button><button type="button" class="ss-chip" id="ssSceneRescue">3 AM Reset</button></div><button id="ssSceneBegin" class="ss-gold ss-begin" type="button">Begin</button></section>';
 $('ssSceneBack').onclick=()=>navigateSuite('soundscapes');
 $('ssMainSound').oninput=e=>{sc.volume=Number(e.target.value);for(const k of ['primary','secondary','mask','harmonic'])audio.setChannelLevel(k,(sc.baseMix[k]||0)*sc.volume);$('ssMainSoundValue').textContent=Math.round(sc.volume*100)+'%';rememberMix();};
 $('ssSceneTimer').onchange=e=>{state.settings.timer_minutes=Number(e.target.value);audio.configureTimer(state.settings.timer_minutes,state.settings.fade_out_seconds,state.settings.wind_down_arc,{restart:true});saveSettings();};
 $('ssSceneDisplay').onchange=e=>{state.settings.dimmer_level=Number(e.target.value);saveSettings();};
 $('ssSceneFavorite').onclick=async()=>{try{const r=await fetch('/api/sleep/favorites/'+encodeURIComponent(env.id),{method:'POST',credentials:'same-origin'});if(!r.ok)throw Error('Could not update favorite');state.favorites=new Set((await r.json()).favorites);$('ssSceneFavorite').textContent=state.favorites.has(env.id)?'♥ Saved':'♡ Save';updateHead();}catch(e){banner(e.message);}};
 $('ssSceneAdvanced').onclick=()=>{sc.advanced=true;renderMixer();setupBack();};
 $('ssSceneTimerAdvanced').onclick=()=>{sc.advanced=true;renderTimer();setupBack();};
 $('ssSceneDisplayAdvanced').onclick=()=>{sc.advanced=true;renderSetupDisplay();};
 $('ssSceneRescue').onclick=()=>openSanctuarySetup(byId[state.settings.rescue_environment_id]||byId.noise_pure_stillness,null,true);
 $('ssSceneBegin').onclick=async()=>{const btn=$('ssSceneBegin');btn.disabled=true;state.logged=false;state.usedRescue=sc.rescue;state.usedBlackout=state.settings.dimmer_level<=.01;audio.elapsedPlayMs=0;audio.configureTimer(state.settings.timer_minutes,state.settings.fade_out_seconds,state.settings.wind_down_arc,{restart:true});visuals.setEnvironment(env);visuals.setDisplayOptions({dimmerLevel:state.settings.dimmer_level,circadianAmber:state.settings.circadian_amber});
 try{if(await audio.play(env)){if(setupScene!==sc){audio.pause();return;}state.lastPlayed=env.id;rememberMix();enterImmersive('sanctuary',env,state.settings.dimmer_level);}}catch(_){banner('Unable to start this sanctuary. Please try again.');}finally{btn.disabled=false;}};
 body.scrollTop=0;
}
function setupBack(){const b=document.createElement('button');b.type='button';b.className='ss-chip ss-back';b.textContent='‹ Session setup';b.onclick=()=>{if(setupScene){setupScene.advanced=false;setupScene.baseMix={...getMix()};setupScene.volume=1;renderSanctuarySetup();}};body.prepend(b);}
function renderSetupDisplay(){sheetTitle.textContent='Visual settings';body.innerHTML='<div class="ss-row stack"><label for="ssSetupDim">Display</label><select class="ss-search" id="ssSetupDim">'+displayOptions(state.settings.dimmer_level)+'</select></div><div class="ss-row"><label for="ssSetupAmber">Warm amber color filter</label><input id="ssSetupAmber" type="checkbox" '+(state.settings.circadian_amber?'checked':'')+'></div><p>OLED blackout keeps the display black during playback. Tap the screen for essential controls.</p>';setupBack();$('ssSetupDim').onchange=e=>{state.settings.dimmer_level=Number(e.target.value);saveSettings();};$('ssSetupAmber').onchange=e=>{state.settings.circadian_amber=e.target.checked;saveSettings();};}
function enterImmersive(kind,env,display=1){
 immersive={kind,env,display,blackout:display<=.01,timer:null};root.classList.remove('ss-library-view','ss-recorded-player');root.classList.add('ss-immersive');document.documentElement.classList.add('ss-no-scroll');sheet.hidden=true;state.sheet=null;chrome.inert=true;
 const art=$('sleepImmersiveArt');art.hidden=true;if(env){visuals.setEnvironment(env);visuals.setDisplayOptions({dimmerLevel:display,circadianAmber:state.settings.circadian_amber});}
 $('sleepImmersiveTransport').hidden=false;$('sleepImmersiveTransport').classList.remove('is-visible');$('sleepImmersiveTransport').inert=true;
 $('sleepImmersiveTap').hidden=false;root.classList.toggle('is-blackout',immersive.blackout);$('sleepBlackoutWake').hidden=!immersive.blackout;
 if(immersive.blackout)root.classList.add('ss-session-black');
 refreshImmersiveTransport();visuals.resize();setTimeout(()=>visuals.resize(),100);
}
function refreshImmersiveTransport(message){
 if(!immersive)return;const playing=immersive.kind==='sanctuary'?audio.isPlaying:!!newSession?.playing;
 $('sleepImmersivePause').textContent=playing?'Pause':'Resume';$('sleepImmersivePause').setAttribute('aria-pressed',String(!playing));$('sleepImmersiveStatus').textContent=message||(!playing?'Paused':'');
}
function hideImmersiveLater(){if(!immersive)return;clearTimeout(immersive.timer);immersive.timer=setTimeout(()=>{if(!immersive)return;const playing=immersive.kind==='sanctuary'?audio.isPlaying:!!newSession?.playing;if(playing){$('sleepImmersiveTransport').classList.remove('is-visible');$('sleepImmersiveTransport').inert=true;}},4000);}
function revealImmersive(){if(!immersive)return;root.classList.remove('is-blackout','ss-session-black');$('sleepBlackoutWake').hidden=true;$('sleepImmersiveTransport').classList.add('is-visible');$('sleepImmersiveTransport').inert=false;refreshImmersiveTransport();hideImmersiveLater();}
function exitImmersive(){
 if(!immersive)return;const mode=immersive.kind;clearTimeout(immersive.timer);immersive=null;root.classList.remove('ss-immersive','ss-session-black','is-blackout');document.documentElement.classList.remove('ss-no-scroll');$('sleepImmersiveArt').hidden=true;$('sleepImmersiveArt').removeAttribute('src');$('sleepImmersiveTransport').hidden=true;$('sleepImmersiveTransport').inert=true;$('sleepImmersiveTap').hidden=true;$('sleepBlackoutWake').hidden=true;
 if(mode==='sanctuary'){audio.pause();const secs=Math.floor(audio.elapsedPlayMs/1000);if(!state.logged&&secs>=30)logSession(secs);audio.elapsedPlayMs=0;ensureSetupPanel();renderSanctuarySetup();}
 else{const cat=newSession?.category||'stories';endNewSession();visuals.setEnvironment(state.env);visuals.setDisplayOptions({dimmerLevel:state.settings.dimmer_level,circadianAmber:state.settings.circadian_amber});ensureSetupPanel();navigateSuite(cat==='soundscapes'?'recorded':cat);}
}
$('sleepImmersiveTap').onclick=revealImmersive;
$('sleepImmersivePause').onclick=async()=>{if(!immersive)return;if(immersive.kind==='sanctuary'){if(audio.isPlaying)audio.pause();else await audio.play(state.env);}else if(newSession){if(newSession.playing)newSession.pause();else await newSession.start();}refreshImmersiveTransport();revealImmersive();};
$('sleepImmersiveExit').onclick=exitImmersive;

async function loadManifest(){
 try{
  const res=await fetch('/static/audio/aneira-new/manifest.json',{credentials:'same-origin'});
  if(!res.ok)throw Error('Recording library is unavailable.');
  const data=await res.json();if(!Array.isArray(data))throw Error('Invalid recording library.');
  manifest=data.filter(r=>r&&r.status==='complete'&&r.format_verified===true&&/^[a-z0-9_]+$/.test(r.id||'')&&r.filename===r.id+'.m4a'&&typeof r.title==='string'&&typeof r.description==='string'&&Number(r.duration_seconds)>0&&['guided','affirmations','stories','soundscapes'].includes(r.category));
  manifestStatus='ready';
 }catch(_){manifestStatus='error';}
 if(state.sheet==='library'&&!newSession&&!setupScene&&librarySection!=='soundscapes')renderLibrary();
}
function renderSuite(){
 if(newSession)return;
 if(librarySection==='suite'){
  sheetTitle.textContent='Sleep Suite';
  body.innerHTML='<div class="ss-suite-intro"><p class="ss-library-kicker">YOUR PRIVATE SANCTUARY</p><h3>Find your way to rest</h3></div><div class="ss-suite-grid">'+categories.map(([id,title,desc],i)=>'<button type="button" data-category="'+id+'" class="ss-suite-tile">'+mainAtlas(['tl','tr','bl','br'][i])+'<span><strong>'+escape(title)+'</strong><small>'+escape(desc)+'</small></span></button>').join('')+'</div>';
  body.querySelectorAll('[data-category]').forEach(b=>b.onclick=()=>navigateSuite(b.dataset.category));return;
 }
 const cat=librarySection==='recorded'?'soundscapes':librarySection;
 sheetTitle.textContent=librarySection==='recorded'?'Ritual & Ocean':categories.find(c=>c[0]===cat)?.[1]||'Sleep Suite';
 const tracks=manifest.filter(r=>r.category===cat);
 if(cat==='stories')tracks.sort((a,b)=>(a.recommended_environment?a.sequence:999)-(b.recommended_environment?b.sequence:999));
 body.innerHTML='<button class="ss-chip ss-back" id="ssTrackBack" type="button">‹ '+(librarySection==='recorded'?'Soundscapes':'Sleep Suite')+'</button><div class="ss-track-list">'+(tracks.map((r,i)=>'<button type="button" class="ss-track'+(cat==='affirmations'?' ss-affirm-card':'')+'" data-track="'+escape(r.id)+'">'+trackArt(r,cat,i)+'<span><strong>'+escape(r.title)+'</strong><small>'+escape(r.recommended_environment&&r.story_category?r.story_category:r.description)+'</small><em>'+Math.ceil(r.duration_seconds/60)+' min'+(r.loop?' · Repeatable':'')+'</em></span></button>').join('')||'<p role="status">'+(manifestStatus==='loading'?'Loading recordings…':manifestStatus==='error'?'Unable to load recordings. Please try again.':'No recordings are available yet.')+'</p>')+'</div>'+(manifestStatus==='error'?'<button class="ss-gold" id="ssRetry" type="button">Retry</button>':'');
 $('ssTrackBack').onclick=()=>navigateSuite(librarySection==='recorded'?'soundscapes':'suite');
 $('ssRetry')?.addEventListener('click',()=>{manifestStatus='loading';renderSuite();loadManifest();});
 body.querySelectorAll('[data-track]').forEach(b=>b.onclick=()=>{const t=manifest.find(r=>r.id===b.dataset.track);if(t)openNewSession(t);});
}
function newMedia(src){const el=new Audio();el.preload='metadata';el.src=src;return el;}
function disposeBackground(engine){
 if(!engine)return;
 engine.generation++;engine.pause();
 for(const bank of engine.banks)engine.stopBank(bank);
 document.removeEventListener('visibilitychange',engine._visibility);
 if(engine.ctx)engine.ctx.close().catch(()=>{});
}
function endNewSession(){
 const s=newSession;if(!s)return;newSession=null;s.generation++;
 clearInterval(s.interval);s.media.pause();s.media.removeAttribute('src');s.media.load();
 if(s.bgMedia){s.bgMedia.pause();s.bgMedia.removeAttribute('src');s.bgMedia.load();}
 disposeBackground(s.bgEngine);s.mixAudio?.close();audio.updateMediaSession();try{navigator.mediaSession?.setActionHandler('stop',null);}catch(_){}
 root.classList.remove('ss-recorded-player');
}
function openNewSession(track){
 if(newSession)endNewSession();if(audio.isPlaying)audio.pause();
 const media=newMedia(fileURL(track)),recorded=track.category==='soundscapes';
 const s=newSession={track,category:track.category,media,bgMedia:null,bgEngine:null,mixAudio:null,bgChoice:track.category==='stories'&&byId[track.recommended_environment]?'env:'+track.recommended_environment:'none',bgLevel:.30,level:recorded?.65:.9,display:1,repeat:!!track.loop,timer:0,remaining:0,lastTick:0,playing:false,generation:0,interval:null};
 media.volume=recorded?s.level:1;media.loop=s.repeat;
 sheetTitle.textContent=recorded?'Soundscape':categories.find(c=>c[0]===track.category)?.[1]||'Sleep Suite';root.classList.add('ss-recorded-player');
 body.innerHTML='<button class="ss-chip ss-back" id="ssSessionBack" type="button">‹ Library</button><div class="ss-session-art"><img src="'+sceneImage(byId[track.recommended_environment]||artFor(track.category))+'" alt=""></div><div class="ss-session-detail"><h3>'+escape(track.title)+'</h3><p>'+escape(track.recommended_environment&&track.story_category?track.story_category:track.description)+'</p><p id="ssSessionStatus" role="status">Ready when you are</p><div class="ss-session-actions"><button class="ss-gold" id="ssSessionPlay" type="button">Begin</button></div><div class="ss-row stack"><label for="ssSessionVolume">'+(recorded?'Sound':'Voice')+' volume <output id="ssVoiceValue">'+Math.round(s.level*100)+'%</output></label><input id="ssSessionVolume" type="range" min="0" max="1" step=".05" value="'+s.level+'"></div>'+(!recorded?'<div class="ss-row stack"><label for="ssBackground">Optional background soundscape</label><select class="ss-search" id="ssBackground"><option value="none">No background</option><optgroup label="Original recorded atmospheres">'+manifest.filter(r=>r.category==='soundscapes').map(r=>'<option value="record:'+escape(r.id)+'">'+escape(r.title)+'</option>').join('')+'</optgroup>'+boot.realms.map(realm=>'<optgroup label="'+escape(realm.name)+'">'+boot.environments.filter(e=>e.realm===realm.id).map(e=>'<option value="env:'+escape(e.id)+'">'+escape(e.name)+'</option>').join('')+'</optgroup>').join('')+'</select><label for="ssBackgroundVolume">Background volume <output id="ssBgValue">30%</output></label><input id="ssBackgroundVolume" type="range" min="0" max="1" step=".05" value=".30"></div>':'')+'<div class="ss-row"><label for="ssRepeat">Repeat '+(recorded?'soundscape':'recording')+'</label><input id="ssRepeat" type="checkbox" '+(s.repeat?'checked':'')+'></div><div class="ss-row stack"><label for="ssSessionTimer">Sleep timer</label><select class="ss-search" id="ssSessionTimer"><option value="0">No timer</option>'+[15,30,45,60,90,120,240,480].map(n=>'<option value="'+n+'">'+n+' minutes</option>').join('')+'</select></div><div class="ss-row stack"><label for="ssRecordedDisplay">Display</label><select class="ss-search" id="ssRecordedDisplay">'+displayOptions(s.display)+'</select></div></div>';
 const beginRow=body.querySelector('.ss-session-actions');body.querySelector('.ss-session-detail').append(beginRow);beginRow.classList.add('ss-begin-row');
 if($('ssBackground'))$('ssBackground').value=s.bgChoice;
 const status=t=>{if(newSession===s)$('ssSessionStatus').textContent=t;};
 const update=()=>{if(newSession===s){$('ssSessionPlay').textContent='Begin';refreshImmersiveTransport();}};
 function bgLevel(){s.mixAudio?.setBed(s.bgLevel);s.bgEngine?.setNarratedBedLevel(s.bgLevel);}
 function pause(){s.generation++;s.playing=false;s.media.pause();s.bgMedia?.pause();if(s.bgEngine?.starting){s.bgEngine.generation++;for(const bank of s.bgEngine.banks)s.bgEngine.stopBank(bank);}s.bgEngine?.pause();try{if(navigator.mediaSession)navigator.mediaSession.playbackState='paused';}catch(_){}if(s.lastTick&&s.timer)s.remaining=Math.max(0,s.remaining-Date.now()+s.lastTick);s.lastTick=0;clearInterval(s.interval);update();status('Paused');if(immersive){refreshImmersiveTransport();revealImmersive();}}
 function stop(msg='Stopped'){pause();s.media.currentTime=0;if(s.bgMedia)s.bgMedia.currentTime=0;s.remaining=s.timer*60000;update();status(msg);if(immersive){refreshImmersiveTransport(msg);revealImmersive();refreshImmersiveTransport(msg);}}
 async function start(){
  const g=++s.generation;const btn=$('ssSessionPlay');btn.disabled=true;
  // Both media starts are initiated synchronously in the explicit Start gesture.
  try{
  let tasks=[];if(!recorded){if(!s.mixAudio){s.mixAudio=new SpokenMediaMixer();s.mixAudio.attachVoice(s.media);}s.mixAudio.setVoice(s.level);s.mixAudio.setBed(s.bgLevel);tasks.push(s.mixAudio.resume());}tasks.push(s.media.play());
  if(s.bgChoice.startsWith('record:')){
   if(!s.bgMedia){const track=manifest.find(x=>x.id===s.bgChoice.slice(7));if(track){s.bgMedia=newMedia(fileURL(track));s.bgMedia.loop=true;s.mixAudio.attachBed(s.bgMedia);s.mixAudio.setBed(s.bgLevel);}}
   if(s.bgMedia)tasks.push(s.bgMedia.play());
  }else if(s.bgChoice.startsWith('env:')){
   const e=byId[s.bgChoice.slice(4)];if(e){if(!s.bgEngine){s.bgEngine=new SpokenEnvironmentEngine({availableStems:boot.available_stems,keepaliveUrl:boot.keepalive_url});s.bgEngine.configureTimer(0,15,false);s.bgEngine.setWarmthHz(e.audio.default_lpf_hz);}
   s.bgEngine.setNarratedBedLevel(s.bgLevel);
   tasks.push(s.bgEngine.play(e,e.audio.default_mix).then(ok=>{if(!ok)throw Error('Background sound unavailable');}));}
  }
  await Promise.all(tasks);if(newSession!==s||g!==s.generation){s.media.pause();s.bgMedia?.pause();s.bgEngine?.pause();return;}s.playing=true;bgLevel();if(!immersive)enterImmersive('recorded',(s.bgChoice.startsWith('env:')&&byId[s.bgChoice.slice(4)])||byId[track.recommended_environment]||artFor(track.category),s.display);else hideImmersiveLater();try{if(navigator.mediaSession){navigator.mediaSession.metadata=new MediaMetadata({title:track.title,artist:'ANEIRA · Sleep Suite'});navigator.mediaSession.playbackState='playing';navigator.mediaSession.setActionHandler('play',start);navigator.mediaSession.setActionHandler('pause',pause);navigator.mediaSession.setActionHandler('stop',()=>stop());}}catch(_){}s.lastTick=Date.now();status('Playing');update();clearInterval(s.interval);s.interval=setInterval(()=>{if(!s.playing||!s.timer)return;const remaining=s.remaining-Date.now()+s.lastTick;if(remaining<=0){stop('Rest complete');return;}status('Playing · '+Math.ceil(remaining/60000)+' min remaining');},1000);}
  catch(_){if(newSession===s&&g===s.generation){pause();status('Audio could not start. Tap Begin to try again.');}}
  finally{if(newSession===s)btn.disabled=false;}
 }
 $('ssSessionBack').onclick=()=>{endNewSession();navigateSuite(recorded?'recorded':track.category);};
 s.pause=pause;s.start=start;s.stop=stop;$('ssSessionPlay').onclick=start;
 media.addEventListener('ended',()=>{if(newSession===s&&!s.repeat)stop('Recording complete');});
 media.addEventListener('error',()=>{if(newSession===s){pause();status('Recording unavailable. Return to the library and try again.');}});
 $('ssSessionVolume').oninput=e=>{s.level=Number(e.target.value);if(recorded)media.volume=s.level;else s.mixAudio?.setVoice(s.level);$('ssVoiceValue').textContent=Math.round(s.level*100)+'%';};
 $('ssRecordedDisplay').onchange=e=>{s.display=Number(e.target.value);};
 $('ssRepeat').onchange=e=>{s.repeat=e.target.checked;media.loop=s.repeat;};
 $('ssSessionTimer').onchange=e=>{s.timer=Number(e.target.value);s.remaining=s.timer*60000;s.lastTick=s.playing?Date.now():0;};
 $('ssBackgroundVolume')?.addEventListener('input',e=>{s.bgLevel=Number(e.target.value);bgLevel();$('ssBgValue').textContent=Math.round(s.bgLevel*100)+'%';});
 $('ssBackground')?.addEventListener('change',e=>{if(s.playing)pause();s.bgMedia?.pause();s.mixAudio?.detachBed();disposeBackground(s.bgEngine);s.bgMedia=null;s.bgEngine=null;s.bgChoice=e.target.value;});
}

// Boot strictly loads a scene without auto-playing audio before an explicit user gesture.
audio.configureTimer(state.settings.timer_minutes,state.settings.fade_out_seconds,state.settings.wind_down_arc);
visuals.setDisplayOptions({dimmerLevel:state.settings.dimmer_level,circadianAmber:state.settings.circadian_amber});
visuals.setEnvironment(state.env);visuals.start();
audio.setWarmthHz(state.settings.warmth_lpf_hz);
if(state.lastMix&&byId[state.lastMix.base_environment_id]){state.env=byId[state.lastMix.base_environment_id];state.settings.last_environment_id=state.env.id;state.settings.warmth_lpf_hz=state.lastMix.warmth_lpf_hz;visuals.setEnvironment(state.env);audio.setWarmthHz(state.settings.warmth_lpf_hz);}audio.loadEnvironment(state.env,state.lastMix?.mix||null);updateHead();
$('sleepBlackoutWake').hidden=true;
$('sleepTimerBadge').textContent=state.settings.timer_minutes?`${state.settings.timer_minutes}:00`:'All night';
// The existing library is the first view on every entry; no playback is started.
openSheet('library');loadManifest();
})();
