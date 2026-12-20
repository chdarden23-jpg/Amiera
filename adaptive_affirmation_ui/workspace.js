"use strict";
(() => {
 const ui=document.getElementById("adaptive-workspace");
 if(!ui)return;
 const $=id=>document.getElementById(id);
 const ROOT="/api/private-dashboard/affirmation-workspace/";
 const store={ledger:[],collections:[],rituals:[],evolution:[],cards:[],favorites:[],selected:new Set(),preferences:{},pending:null,session:null};
 let currentRitual=null;
 const status=msg=>{$("ap-status").textContent=msg||"";};
 const node=(name,klass,text)=>{const el=document.createElement(name);if(klass)el.className=klass;if(text!==undefined)el.textContent=text;return el;};
 function action(label,fn){const b=node("button","",label);b.type="button";b.onclick=async()=>{if(b.disabled)return;b.disabled=true;try{await fn();}catch(e){status(e.message||"This action could not be completed.");}finally{b.disabled=false;}};return b;}
 async function api(path,method="GET",payload){const response=await fetch(ROOT+path,{method,credentials:"same-origin",headers:payload?{"Content-Type":"application/json"}:{},body:payload?JSON.stringify(payload):undefined});const data=await response.json().catch(()=>({detail:"ANEIRA could not read the response."}));if(!response.ok)throw Error(typeof data.detail==="string"?data.detail:"This action could not be completed.");return data;}
 function tab(name,focus=false){
  for(const button of ui.querySelectorAll("[data-ap-tab]")){
   const active=button.dataset.apTab===name;
   button.setAttribute("aria-selected",String(active));button.tabIndex=active?0:-1;
   if(active&&focus)button.focus();
  }
  for(const panel of ui.querySelectorAll(".ap-panel"))panel.hidden=panel.id!=="ap-panel-"+name;
 }
 const tabs=[...ui.querySelectorAll("[data-ap-tab]")];
 for(const button of tabs)button.onclick=()=>tab(button.dataset.apTab);
 const portal=document.querySelector(".ap-portal-link");
 // Advanced secondary tools must live in their own accessible top-layer
 // dialog. The original five-screen tool uses a 100dvh flex layout that
 // necessarily collapses/clips longer advanced pages when nested within it.
 const advancedDialog=document.createElement("dialog");
 advancedDialog.id="ap-advanced-dialog";
 advancedDialog.setAttribute("aria-label","ANEIRA Personal Identity Atelier and Living Collection");
 const advancedClose=node("button","ap-dialog-close","Close Atelier");
 advancedClose.type="button";
 advancedClose.setAttribute("aria-label","Close advanced affirmation workspace");
 advancedClose.onclick=()=>advancedDialog.close();
 advancedDialog.append(advancedClose,ui);
 document.body.append(advancedDialog);
 advancedDialog.addEventListener("close",()=>{
    document.querySelector(".am-tools-open")?.focus({preventScroll:true});
 });
 if(portal)portal.addEventListener("click",event=>{
   event.preventDefault();
   const originalDialog=$("am-tools");
   if(originalDialog?.open)originalDialog.close();
   tab("atelier");
   if(!advancedDialog.open)advancedDialog.showModal();
   advancedDialog.scrollTop=0;
   ui.setAttribute("tabindex","-1");
   ui.focus({preventScroll:true});
 });
 $("adaptive-workspace").querySelector(".ap-tabs").addEventListener("keydown",event=>{
  if(!["ArrowRight","ArrowLeft","Home","End"].includes(event.key))return;
  const i=tabs.indexOf(document.activeElement);
  if(i<0)return;event.preventDefault();
  const index=event.key==="Home"?0:event.key==="End"?tabs.length-1:
   (i+(event.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length;
  tab(tabs[index].dataset.apTab,true);
 });
 function selectedCards(){return store.cards.filter(c=>store.selected.has(String(c.id)));}
 function cardOfType(kind){const current=window.AneiraAffirmationMachine?.getSession();store.session=current;return current?.cards?.find(c=>c.type===kind);}
 function updatePreview(){const c=cardOfType($("ap-card-kind").value);$("ap-card-preview").textContent=c?.text||"Generate a personal deck to refine this declaration.";store.pending=null;$("ap-refined-copy").textContent="Your chosen words will be illuminated here.";$("ap-apply-refinement").disabled=true;}
 $("ap-card-kind").onchange=updatePreview;
 $("ap-refine-button").onclick=async()=>{
  const current=window.AneiraAffirmationMachine?.getSession();
  const kind=$("ap-card-kind").value,card=current?.cards?.find(c=>c.type===kind);
  if(!current||!card){status("Generate a deck in the original Affirmation Machine first.");return;}
  $("ap-refine-button").disabled=true;status("Refining this declaration…");
  try{
   const feedback=$("ap-feedback").value;
   const revised=await api("refine","POST",{
    calibration_id:current.id,card_type:kind,text:card.text,feedback,
    direction:$("ap-refine-direction").value.trim(),keep_history:$("ap-keep-history").checked
   });
   if(revised.type!==kind||!revised.text)throw Error("The refinement response was incomplete.");
   store.pending=revised;$("ap-refined-copy").textContent=revised.text;
   $("ap-apply-refinement").disabled=false;
   await api("feedback","POST",{feedback});
   status("The refined card is ready. The other two declarations are unchanged.");
   await loadEvolution();
  }catch(e){status(e.message);}
  finally{$("ap-refine-button").disabled=false;}
 };
 $("ap-apply-refinement").onclick=async()=>{
  if(!store.pending)return;
  try{
   await window.AneiraAffirmationMachine?.setCard(store.pending.type,store.pending.text);
   status("Your refined declaration is now in the current deck. Save your updated deck to preserve it.");
   updatePreview();
  }catch(e){status(e.message);}
 };
 async function loadPreferences(){
  store.preferences=await api("preferences");
  $("ap-ledger-enable").checked=!!store.preferences.allow_identity_context;
 }
 $("ap-ledger-enable").onchange=async()=>{
  const value=$("ap-ledger-enable").checked;
  try{store.preferences=await api("preferences","PUT",{
   strength:store.preferences.strength||"developmental",
   preferred_style:store.preferences.preferred_style||"elegant",
   last_feedback:store.preferences.last_feedback||"",
   allow_identity_context:value,
   allow_goals_context:!!store.preferences.allow_goals_context,
   allow_checkin_context:!!store.preferences.allow_checkin_context,
   selected_goal_ids:store.preferences.selected_goal_ids||[]
  });status(value?"Only identity entries you explicitly approve can inform future generation.":"Identity Ledger context disabled for future generation.");}
  catch(e){$("ap-ledger-enable").checked=!value;status(e.message);}
 };
 async function loadGoalChoices(){
   const data=await api("context-candidates");
   const host=$("ap-goals-list");host.replaceChildren();
   const selected=new Set(store.preferences.selected_goal_ids||[]);
   if(!data.goals?.length){
     host.append(node("p","ap-instruction","No Achievement Center goals available to select."));
     return;
   }
   for(const goal of data.goals){
     const row=node("div","ap-item"),label=node("label","ap-card-select");
     const check=node("input");check.type="checkbox";
     check.value=goal.id;check.checked=selected.has(goal.id);
     const name=node("span");
     name.append(node("strong","",goal.title||"Unnamed goal"),
         node("small","",goal.status+" · "+goal.completed_milestones+" completed milestones"));
     label.append(check,name);row.append(label);host.append(row);
   }
 }
 $("ap-context-save").onclick=async()=>{
   const selected=[...ui.querySelectorAll("#ap-goals-list input:checked")].map(c=>c.value);
   if(selected.length>8){status("Choose up to eight goals for your affirmation context.");return;}
   store.preferences=await api("preferences","PUT",{
     strength:store.preferences.strength||"developmental",
     preferred_style:store.preferences.preferred_style||"elegant",
     last_feedback:store.preferences.last_feedback||"",
     allow_identity_context:!!store.preferences.allow_identity_context,
     allow_goals_context:$("ap-goals-enable").checked,
     allow_checkin_context:$("ap-checkin-enable").checked,
     selected_goal_ids:selected
   });
   status("Your selected Achievement Center and Daily Check-In permissions are saved.");
 };
 function renderLedger(){
  const host=$("ap-ledger-list");host.replaceChildren();
  if(!store.ledger.length){host.append(node("p","ap-instruction","No identity entries saved."));return;}
  for(const entry of store.ledger){
   const row=node("div","ap-item"),body=node("div"),label=node("strong","",entry.text),type=node("small","",entry.category+" · "+(entry.use_in_generation?"Eligible for approved personalization":"Private reference only"));
   body.append(label,type);
   const actions=node("div","ap-actions");
   actions.append(action("Edit",async()=>{
    const text=window.prompt("Edit this private entry:",entry.text);
    if(text===null)return;
    const updated=await api("identity/"+encodeURIComponent(entry.id),"PUT",{
     category:entry.category,text:text.trim(),use_in_generation:entry.use_in_generation
    });
    status("Identity entry updated.");await loadLedger();
   }),action(entry.use_in_generation?"Stop Using":"Allow Use",async()=>{
    await api("identity/"+encodeURIComponent(entry.id),"PUT",{
     category:entry.category,text:entry.text,use_in_generation:!entry.use_in_generation
    });
    await loadLedger();
   }),action("Delete",async()=>{
    if(!window.confirm("Delete this identity entry permanently?"))return;
    await api("identity/"+encodeURIComponent(entry.id),"DELETE");await loadLedger();
   }));
   row.append(body,actions);host.append(row);
  }
 }
 async function loadLedger(){store.ledger=(await api("identity")).entries||[];renderLedger();}
 $("ap-ledger-save").onclick=async()=>{
  const text=$("ap-ledger-text").value.trim();
  if(!text){status("Enter an identity declaration first.");return;}
  await api("identity","POST",{category:$("ap-ledger-category").value,text,
   use_in_generation:$("ap-ledger-used").checked});
  $("ap-ledger-text").value="";$("ap-ledger-used").checked=false;
  status("Your private entry is saved.");await loadLedger();
 };
 function renderCards(){
  const host=$("ap-library-cards");host.replaceChildren();
  const q=$("ap-library-search").value.toLowerCase().trim();
  const filtered=store.cards.filter(c=>String(c.text||"").toLowerCase().includes(q));
  if(!filtered.length){host.append(node("p","ap-instruction","No saved affirmations match this search."));return;}
  for(const card of filtered){
   const id=String(card.id),row=node("div","ap-item"),label=node("label","ap-card-select"),
    tick=node("input"),body=node("span"),title=node("strong","",card.text);
   tick.type="checkbox";tick.checked=store.selected.has(id);
   tick.onchange=()=>{if(tick.checked)store.selected.add(id);else store.selected.delete(id);};
   body.append(title,node("small","",(card.type||card.card_type||"affirmation").toUpperCase()));
   label.append(tick,body);row.append(label);
   const fav=store.favorites.find(f=>f.card_id===id);
   row.append(action(fav?"Unfavorite":"Favorite",async()=>{
    if(fav)await api("favorites/"+encodeURIComponent(fav.id),"DELETE");
    else await api("favorites","POST",{card_id:id});
    await loadFavorites();renderCards();
   }));
   host.append(row);
  }
 }
 async function loadLibrary(){
  const response=await api("reinforce");store.cards=response.cards||[];
  const ids=new Set(store.cards.map(c=>String(c.id)));
  for(const id of store.selected)if(!ids.has(id))store.selected.delete(id);
  renderCards();
 }
 async function loadFavorites(){store.favorites=(await api("favorites")).favorites||[];}
 $("ap-library-search").oninput=renderCards;
 async function loadCollections(){
  store.collections=(await api("collections")).collections||[];
  const host=$("ap-collections-list");host.replaceChildren();
  if(!store.collections.length){host.append(node("p","ap-instruction","Your bespoke collections will appear here."));return;}
  for(const entry of store.collections){
   const row=node("div","ap-item"),body=node("div");
   body.append(node("strong","",entry.title),node("small","",entry.card_ids.length+" affirmations"));
   const actions=node("div","ap-actions");
   actions.append(action("Select",()=>{
    store.selected=new Set(entry.card_ids);tab("library");
    renderCards();status("This collection is selected. You can now print or play its cards.");
   }),action("Rename",async()=>{
    const title=window.prompt("Collection title:",entry.title);
    if(title===null)return;
    await api("collections/"+encodeURIComponent(entry.id),"PUT",{
     title:title.trim(),card_ids:entry.card_ids
    });await loadCollections();
   }),action("Delete",async()=>{
    if(!window.confirm("Delete this collection? Your original affirmations will remain in the Vault."))return;
    await api("collections/"+encodeURIComponent(entry.id),"DELETE");await loadCollections();
   }));
   row.append(body,actions);host.append(row);
  }
 }
 $("ap-collection-save").onclick=async()=>{
  const title=$("ap-collection-title").value.trim(),selected=[...store.selected];
  if(!title||!selected.length){status("Name the collection and select at least one saved card.");return;}
  await api("collections","POST",{title,card_ids:selected});
  $("ap-collection-title").value="";status("Your personal collection was created.");await loadCollections();
 };
 $("ap-share-cards").onclick=async()=>{
   const cards=selectedCards();
   if(!cards.length){status("Choose the affirmations you want to share.");return;}
   const text=cards.map(c=>c.text).join("\n\n");
   try{
     if(navigator.share){
       await navigator.share({title:"ANEIRA Personal Affirmations",text});
       status("Only your selected declarations were shared. No Ledger or account details were included.");
     }else{
       await navigator.clipboard.writeText(text);
       status("Selected declarations copied for sharing. No Ledger or account details were included.");
     }
   }catch(e){
     if(e.name!=="AbortError")status("Sharing could not be completed on this device.");
   }
 };
 async function loadEvolution(){
  store.evolution=(await api("evolution")).events||[];
  const host=$("ap-evolution-list");host.replaceChildren();
  if(!store.evolution.length){host.append(node("p","ap-instruction","Your affirmation timeline will begin with your first refined card."));return;}
  for(const event of store.evolution){
   const row=node("div","ap-item"),body=node("div");
   body.append(node("strong","",event.after),node("small","","Previously: "+event.before),
    node("small","",new Date(event.created_at*1000).toLocaleDateString()+" · "+event.reason));
   row.append(body,action("Delete",async()=>{
    if(!window.confirm("Delete this historical revision?"))return;
    await api("evolution/"+encodeURIComponent(event.id),"DELETE");await loadEvolution();
   }));host.append(row);
  }
 }
 function ritualInput(){
  return {name:$("ap-ritual-name").value.trim(),card_ids:[...store.selected],
   duration_minutes:Number($("ap-ritual-duration").value),
   repetitions:Number($("ap-ritual-repeats").value),
   pause_seconds:Number($("ap-ritual-pause").value),
   voice:$("ap-ritual-voice").value,ambient:$("ap-ritual-ambient").value};
 }
 async function loadRituals(){
  store.rituals=(await api("rituals")).rituals||[];
  const host=$("ap-ritual-list");host.replaceChildren();
  if(!store.rituals.length){host.append(node("p","ap-instruction","No custom rituals saved yet."));return;}
  for(const ritual of store.rituals){
   const row=node("div","ap-item"),body=node("div");
   body.append(node("strong","",ritual.name),node("small","",ritual.duration_minutes+" min · "+ritual.card_ids.length+" cards"));
   row.append(body,action("Begin",()=>startRitual(ritual)),action("Delete",async()=>{
    if(!window.confirm("Delete this saved ritual?"))return;
    await api("rituals/"+encodeURIComponent(ritual.id),"DELETE");await loadRituals();
   }));host.append(row);
  }
 }
 $("ap-ritual-save").onclick=async()=>{
  const data=ritualInput();
  if(!data.name||!data.card_ids.length){status("Name your ritual and select affirmations in your Living Collection first.");return;}
  await api("rituals","POST",data);
  status("Your ritual configuration is saved.");await loadRituals();
 };
 function stopRitual(){
  const run=currentRitual;currentRitual=null;
  if(run){run.stopped=true;if(run.timer)clearTimeout(run.timer);run.audio?.pause();}
  window.speechSynthesis?.cancel();$("ap-ritual-now").textContent="";
 }
 async function startRitual(settings){
  stopRitual();
  const all=new Map(store.cards.map(c=>[String(c.id),c]));
  const cards=settings.card_ids.map(id=>all.get(id)).filter(Boolean);
  if(!cards.length){status("This ritual needs saved affirmations. Review the Living Collection.");return;}
  if(settings.voice==="personal"&&!window.AneiraAffirmationMachine?.playPersonalOnce){
   status("Record your voice in the original Affirmation Machine first, or select device narration.");return;
  }
  if(settings.voice==="device"&&!window.speechSynthesis){
   status("Device narration is unavailable.");return;
  }
  const run={cards,index:0,repeat:0,settings,stopped:false,paused:false,
   deadline:Date.now()+settings.duration_minutes*60000,timer:null,audio:null};
  currentRitual=run;
  if(settings.ambient==="soft-wind"){
   const ambient=new Audio("/recovery-studio/ocean-night-sky/sounds/soft-wind.mp3");
   ambient.loop=true;ambient.volume=Number($("ap-ritual-ambient-volume").value);
   run.audio=ambient;await ambient.play().catch(()=>status("The ambient track could not start. Spoken affirmations remain available."));
  }
  const next=async()=>{
   if(currentRitual!==run||run.stopped)return;
   if(run.paused){run.timer=setTimeout(next,250);return;}
   if(Date.now()>run.deadline){stopRitual();status("Your affirmation ritual is complete.");return;}
   const c=cards[run.index],say=c.text;
   $("ap-ritual-now").textContent=say;
   const completed=()=>{
    if(currentRitual!==run||run.stopped)return;
    run.repeat++;
    if(run.repeat>=settings.repetitions){run.repeat=0;run.index=(run.index+1)%cards.length;}
    run.timer=setTimeout(next,settings.pause_seconds*1000);
   };
   if(settings.voice==="personal"){
    try{await window.AneiraAffirmationMachine.playPersonalOnce(Number($("ap-ritual-volume").value));}
    catch(e){status(e.message);stopRitual();return;}
    completed();return;
   }
   const voice=new SpeechSynthesisUtterance(say);
   voice.rate=.85;voice.volume=Number($("ap-ritual-volume").value);
   voice.onend=completed;voice.onerror=()=>{status("Narration stopped unexpectedly.");stopRitual();};
   window.speechSynthesis.speak(voice);
  };
  status("Your personal affirmation ritual has begun.");
  next();
 }
 $("ap-ritual-start").onclick=()=>startRitual(ritualInput());
 $("ap-ritual-pause-button").onclick=()=>{
  if(!currentRitual)return;
  currentRitual.paused=!currentRitual.paused;
  if(currentRitual.paused){window.speechSynthesis?.pause();currentRitual.audio?.pause();}
  else{window.speechSynthesis?.resume();currentRitual.audio?.play().catch(()=>{});}
  status(currentRitual.paused?"Ritual paused.":"Ritual resumed.");
 };
 $("ap-ritual-stop").onclick=()=>{stopRitual();status("Ritual stopped.");};
 $("ap-print-pdf").onclick=async()=>{
  const selected=[...store.selected];if(!selected.length){status("Select affirmations in the Living Collection first.");return;}
  const response=await fetch(ROOT+"print-pdf",{method:"POST",credentials:"same-origin",
   headers:{"Content-Type":"application/json"},body:JSON.stringify({
    card_ids:selected,format:$("ap-print-format").value,
    theme:$("ap-print-theme").value,title:$("ap-print-title").value.trim(),
    ink_saving:$("ap-print-ink").checked
   })});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw Error(data.detail||"The PDF could not be created.");}
  const blob=await response.blob();
  if(blob.type!=="application/pdf")throw Error("The export response is not a PDF.");
  const url=URL.createObjectURL(blob),a=node("a");
  a.href=url;a.download="ANEIRA-Personal-Affirmation-Collection.pdf";
  document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
  status("Your professional PDF is ready to download.");
 };
 window.AneiraAdaptiveWorkspace=Object.freeze({
  openAtelier(kind){
   const originalDialog=$("am-tools");
   if(originalDialog?.open)originalDialog.close();
   tab("atelier");
   if(kind)$("ap-card-kind").value=kind;
   updatePreview();
   if(!advancedDialog.open)advancedDialog.showModal();
   advancedDialog.scrollTop=0;
  },
  refresh:()=>Promise.allSettled([loadLibrary(),loadCollections(),loadEvolution()])
 });
 document.addEventListener("am-results",updatePreview);
 document.addEventListener("aneira-vault-updated",()=>void loadLibrary().catch(e=>status(e.message)));
 window.addEventListener("pagehide",stopRitual);
 async function init(){
  try{
   await Promise.all([loadPreferences(),loadLedger(),loadLibrary(),loadFavorites(),
    loadCollections(),loadEvolution(),loadRituals()]);
   await loadGoalChoices();
   updatePreview();
  }catch(e){status(e.message);}
 }
 init();
})();