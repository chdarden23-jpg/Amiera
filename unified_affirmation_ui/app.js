"use strict";
(() => {
 const $=id=>document.getElementById(id), root="/api/private-dashboard/";
 const selected={feelings:new Set(),needs:new Set(),desired:new Set()};
 let session=null, vault=[],working=false,recording=null,recordedURL="",playback=null,recorder=null,mic=null,ambient=null,audioCtx=null;
 const status=s=>{$("status").textContent=s||"";};
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;};
 const button=(text,fn)=>{const b=make("button","ai-secondary",text);b.type="button";b.addEventListener("click",async()=>{if(b.disabled)return;b.disabled=true;try{await fn(b);}catch(e){status(e.message||"Unable to complete that action.");}finally{if(b.isConnected&&!b.dataset.saved)b.disabled=false;}});return b;};
 async function api(path,method="GET",payload){const r=await fetch(root+path,{method,credentials:"same-origin",headers:payload?{"Content-Type":"application/json"}:{},body:payload?JSON.stringify(payload):undefined});let data;try{data=await r.json();}catch{throw Error("ANEIRA could not read the response. Please try again.");}if(!r.ok)throw Error(typeof data.detail==="string"?data.detail:"Please check your selections and try again.");return data;}

 const panels=[...document.querySelectorAll(".lux-panel")];
 function panel(name){return panels.find(p=>p.dataset.panel===name);}
 function openPanel(name,open=true){const target=panel(name);if(!target||target.hidden)return;for(const p of panels)if(p!==target)p.open=false;target.open=open;if(open){const body=target.querySelector(".lux-content");if(body)body.scrollTop=0;}}
 function selectionSummary(name){const values=[...selected[name]],field={feelings:"feeling-text",needs:"need-text",desired:"desired-text"}[name];const custom=$(field).value.trim();const text=[values.slice(0,2).join(" · "),values.length>2?"+"+(values.length-2)+" more":"",custom?"Personal note":""].filter(Boolean).join(" · ");$("selection-"+name).textContent=text||"Select your answers";}
 for(const p of panels){p.querySelector(":scope > summary").addEventListener("click",e=>{e.preventDefault();openPanel(p.dataset.panel,!p.open);});}
 for(const b of document.querySelectorAll("[data-close]"))b.onclick=()=>{openPanel(b.dataset.close,false);panel(b.dataset.close).querySelector(":scope > summary").focus();};
 for(const [name,id] of Object.entries({feelings:"feeling-text",needs:"need-text",desired:"desired-text"}))$(id).addEventListener("input",()=>selectionSummary(name));
 function groups(name,values){const host=$(name);host.replaceChildren();let i=0;for(const [title,items] of Object.entries(values)){const d=make("details","choice-group");d.open=i++===0;const summary=make("summary","",title);const choices=make("div","choices");for(const value of items){const text=name==="desired"?"I want to feel "+value.toLowerCase():value;const b=make("button","ai-pill",text);b.type="button";b.dataset.value=value;b.setAttribute("aria-pressed","false");b.onclick=()=>{if(selected[name].has(value))selected[name].delete(value);else selected[name].add(value);b.setAttribute("aria-pressed",String(selected[name].has(value)));const count=items.filter(v=>selected[name].has(v)).length;summary.textContent=title+(count?" · "+count+" selected":"");selectionSummary(name);};choices.append(b);}d.append(summary,choices);host.append(d);}}
 function day(){const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");}
 function inputs(){return {feelings:[...selected.feelings],needs:[...selected.needs],desired:[...selected.desired],feeling_text:$("feeling-text").value.trim(),need_text:$("need-text").value.trim(),desired_text:$("desired-text").value.trim(),use_checkin:$("checkin").checked,local_date:day(),timezone_offset:new Date().getTimezoneOffset(),previous_id:session?.id||""};}
 async function generate(machine=false){if(working)return null;const useMachine=machine===true;const data=inputs();for(const [k,t] of [["feelings","feeling_text"],["needs","need_text"],["desired","desired_text"]])if(!data[k].length&&!data[t]){const msg="Please complete all three questions.";status(msg);if(useMachine)throw Error(msg);openPanel(k);return null;}working=true;$("generate").disabled=true;$("regenerate").disabled=true;status("Creating your personal affirmations…");try{const result=await api("affirmation-unified","POST",data);if(typeof result.id!=="string"||!Array.isArray(result.cards)||result.cards.length!==3||result.cards.some(c=>typeof c.text!=="string"||!c.text.trim()))throw Error("ANEIRA could not read the generated cards.");session=result;renderCards();status("Your affirmations are ready.");openPanel("results");if(!useMachine)document.dispatchEvent(new CustomEvent("am-results",{detail:result}));return result;}catch(e){status(e.message);if(useMachine)throw e;return null;}finally{working=false;$("generate").disabled=false;$("regenerate").disabled=false;}}
 function cardKind(c){return c.type||c.card_type||"reality";}
 function artwork(c,print=false){const el=make("article",print?"print-card":"ai-card");el.dataset.kind=cardKind(c);el.append(make("div","art-brand","A N E I R A"),make("p","ai-card-copy",c.text));return el;}
 function copy(c){if(navigator.clipboard?.writeText)return navigator.clipboard.writeText(c.text).then(()=>status("Affirmation copied."));const el=make("textarea","",c.text);el.style.position="fixed";el.style.left="-9999px";document.body.append(el);el.select();const ok=document.execCommand("copy");el.remove();if(!ok)throw Error("Clipboard access is unavailable.");status("Affirmation copied.");}
 function speak(c){if(!("speechSynthesis" in window))throw Error("Audio replay is unavailable on this device.");speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(c.text);u.rate=.85;speechSynthesis.speak(u);}
 function printCards(items){if(!items.length){status("Select an affirmation to print.");return;}const holder=$("print-root");delete holder.dataset.machineDeck;holder.replaceChildren(...items.map(c=>artwork(c,true)));window.print();}
 function linesFor(ctx,text,maxWidth){const lines=[];let line="";for(const word of text.split(/\s+/)){const next=line?line+" "+word:word;if(ctx.measureText(next).width<=maxWidth){line=next;continue;}if(line){lines.push(line);line="";}if(ctx.measureText(word).width<=maxWidth){line=word;continue;}for(const ch of word){if(line&&ctx.measureText(line+ch).width>maxWidth){lines.push(line);line="";}line+=ch;}}if(line)lines.push(line);return lines;}
 async function image(c,lock=false){await document.fonts?.ready;const canvas=document.createElement("canvas");canvas.width=lock?1170:2550;canvas.height=lock?2532:3300;const w=canvas.width,h=canvas.height,ctx=canvas.getContext("2d");if(!ctx)throw Error("Artwork export is unavailable.");const grad=ctx.createLinearGradient(0,0,w,h);grad.addColorStop(0,"#2D1E3E");grad.addColorStop(.75,"#56324D");grad.addColorStop(1,"#8C2D38");ctx.fillStyle=grad;ctx.fillRect(0,0,w,h);const glow=ctx.createRadialGradient(w*.9,h*.05,0,w*.9,h*.05,w*.75);glow.addColorStop(0,cardKind(c)==="standard"?"#874754":cardKind(c)==="mantra"?"#735279":"#684a6a");glow.addColorStop(1,"#684a6a00");ctx.fillStyle=glow;ctx.fillRect(0,0,w,h);ctx.strokeStyle="#C5A059";ctx.lineWidth=w*.0025;const margin=w*.055;ctx.strokeRect(margin,margin,w-2*margin,h-2*margin);ctx.lineWidth=w*.0008;ctx.strokeRect(margin*1.25,margin*1.25,w-margin*2.5,h-margin*2.5);ctx.fillStyle="#E4C98D";ctx.textAlign="center";ctx.textBaseline="middle";ctx.font=Math.round(w*.038)+"px Garamond, Georgia, serif";ctx.fillText("A N E I R A",w/2,h*.17);let size=w*.058,lines;do{ctx.font=Math.round(size)+"px Garamond, Georgia, serif";lines=linesFor(ctx,c.text,w*.77);if(lines.length*size*1.36<=h*.53)break;size*=.94;}while(size>w*.025);ctx.fillStyle="#FAF8F5";lines.forEach((line,i)=>ctx.fillText(line,w/2,h*.51+(i-(lines.length-1)/2)*size*1.36));return new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(Error("Artwork export failed.")),"image/png"));}
 async function download(c,lock=false){const blob=await image(c,lock);const url=URL.createObjectURL(blob),a=make("a");a.href=url;a.download="ANEIRA-affirmation-"+(lock?"lock-screen-":"")+Date.now()+".png";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);}
 // A collection is a single printable HTML document, preserving full-resolution
 // vector text and the original ANEIRA card gradients. No private context is included.
 async function downloadCollection(items){if(!items.length){status("Select an affirmation to download.");return;}if(items.length===1){await download(items[0]);return;}const urls=[];for(const c of items){const b=await image(c);urls.push(await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(b);}));}const doc='<!doctype html><html lang="en"><meta charset="utf-8"><title>ANEIRA affirmations</title><style>@page{size:letter;margin:0}body{margin:0;background:#F7F1E7}img{display:block;width:100%;max-width:8.5in;margin:auto;break-after:page}img:last-child{break-after:auto}@media print{img{width:8.5in;height:11in}}</style>'+urls.map(u=>'<img alt="ANEIRA affirmation" src="'+u+'">').join("")+'</html>';const url=URL.createObjectURL(new Blob([doc],{type:"text/html"})),a=make("a");a.href=url;a.download="ANEIRA-affirmation-collection.html";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);}
 function checked(host,items){return [...$(host).querySelectorAll("input[data-card-index]:checked")].map(e=>items[Number(e.dataset.cardIndex)]).filter(Boolean);}
 function unit(c,i,isVault){const el=make("div","card-unit");el.append(artwork(c));const label=make("label","select-card");const cb=make("input");cb.type="checkbox";cb.dataset.cardIndex=i;label.append(cb,document.createTextNode(" Select for printing / download"));el.append(label);const actions=make("div","card-actions");if(!isVault){const sessionId=session.id;actions.append(button("Save to Vault",async b=>{await api("affirmation-vault","POST",{calibration_id:sessionId,card_type:c.type});b.textContent="Saved";b.dataset.saved="true";status("Saved to your Vault.");await loadVault();}));}actions.append(button("Copy",()=>copy(c)),button("Print",()=>printCards([c])),button("Download artwork",()=>download(c)),button("Lock-screen card",()=>download(c,true)),button("Replay",()=>speak(c)));if(isVault)actions.append(button("Delete",async()=>{
  if(!window.confirm("Delete this saved affirmation?"))return;
  if(c.workspace_deck_id)await api("affirmation-workspace/saved-decks/"+
    encodeURIComponent(c.workspace_deck_id)+"/"+encodeURIComponent(c.card_type||c.type),"DELETE");
  else await api("affirmation-vault/"+encodeURIComponent(c.id),"DELETE");
  await loadVault();status("Affirmation removed.");
 }));
 if(!isVault)actions.append(button("Refine this affirmation",()=>window.AneiraAdaptiveWorkspace?.openAtelier(c.type)));el.append(actions);return el;}
 function renderCards(){$("cards").replaceChildren(...session.cards.map((c,i)=>unit(c,i,false)));$("results").hidden=false;}
 async function loadVault(){try{
  const [legacy,library]=await Promise.all([api("affirmation-vault"),
    api("affirmation-workspace/saved-decks").catch(()=>({decks:[]}))]);
  const complete=(library.decks||[]).flatMap(deck=>(deck.cards||[]).map(c=>({
   ...c,id:deck.id+":"+c.type,card_type:c.type,workspace_deck_id:deck.id,
   source_calibration:deck.calibration_id
  })));
  vault=[...(legacy.cards||[]),...complete];
  $("vault-count").textContent=vault.length+" saved "+(vault.length===1?"affirmation":"affirmations");
  $("vault").replaceChildren(...(vault.length?vault.map((c,i)=>unit(c,i,true)):
   [make("p","","Your saved affirmations will appear here.")]));
  document.dispatchEvent(new CustomEvent("aneira-vault-updated",{detail:{count:vault.length}}));
 }catch(e){$("vault").textContent=e.message;}}
 async function startRecord(){if(recorder&&recorder.state==="recording"){recorder.stop();return;}if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder)throw Error("Voice recording is unavailable.");mic=await navigator.mediaDevices.getUserMedia({audio:true});try{audioCtx=new (window.AudioContext||window.webkitAudioContext)();await audioCtx.resume();const dest=audioCtx.createMediaStreamDestination();audioCtx.createMediaStreamSource(mic).connect(dest);ambient=new Audio("/recovery-studio/ocean-night-sky/sounds/soft-wind.mp3");ambient.loop=true;const source=audioCtx.createMediaElementSource(ambient),gain=audioCtx.createGain();gain.gain.value=.14;source.connect(gain);gain.connect(dest);gain.connect(audioCtx.destination);await ambient.play().catch(()=>{});recorder=new MediaRecorder(dest.stream);const chunks=[];recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};recorder.onstop=()=>{ambient?.pause();mic?.getTracks().forEach(t=>t.stop());audioCtx?.close().catch(()=>{});if(recordedURL)URL.revokeObjectURL(recordedURL);recording=new Blob(chunks,{type:recorder.mimeType||"audio/webm"});recordedURL=URL.createObjectURL(recording);$("play").disabled=false;$("stop").disabled=false;$("record").textContent="Record my voice";};recorder.start();$("record").textContent="Finish recording";status("Recording your voice.");}catch(e){mic?.getTracks().forEach(t=>t.stop());ambient?.pause();audioCtx?.close().catch(()=>{});throw e;}}
 $("affirmation-form").onsubmit=e=>{e.preventDefault();generate();};$("regenerate").onclick=generate;$("refresh-vault").onclick=loadVault;
 $("print-selected").onclick=()=>printCards(checked("cards",session?.cards||[]));$("download-selected").onclick=()=>downloadCollection(checked("cards",session?.cards||[])).catch(e=>status(e.message));$("print-vault").onclick=()=>printCards(checked("vault",vault));$("download-vault").onclick=()=>downloadCollection(checked("vault",vault)).catch(e=>status(e.message));
 $("record").onclick=()=>startRecord().catch(e=>status(e.message));$("play").onclick=()=>{if(!recordedURL)return;playback?.pause();playback=new Audio(recordedURL);playback.loop=true;playback.play().catch(e=>status(e.message));};$("stop").onclick=()=>{playback?.pause();if(playback)playback.currentTime=0;};
 window.addEventListener("pagehide",()=>{mic?.getTracks().forEach(t=>t.stop());ambient?.pause();playback?.pause();audioCtx?.close().catch(()=>{});if(recordedURL)URL.revokeObjectURL(recordedURL);});
 let machineCatalog=null;
 const fields={feelings:"feeling-text",needs:"need-text",desired:"desired-text"};
 window.AneiraAffirmationMachine=Object.freeze({
  catalog:()=>machineCatalog, values:k=>[...selected[k]], custom:k=>$(fields[k]).value,
  setCustom(k,value){$(fields[k]).value=value;selectionSummary(k);},
  toggle(k,value){if(!machineCatalog?.[k]?.includes(value))return;
    const choices=selected[k];if(choices.has(value))choices.delete(value);else choices.add(value);
    for(const c of $(k).querySelectorAll("[data-value]"))c.setAttribute("aria-pressed",String(choices.has(c.dataset.value)));
    selectionSummary(k);},
  generate:()=>generate(true),
  async saveDeck(){
    if(!session?.id||session.cards?.length!==3)throw Error("Generate your affirmations first.");
    const result=await api("affirmation-workspace/saved-decks","POST",{
      calibration_id:session.id,cards:session.cards.map(c=>({type:c.type,text:c.text}))
    });
    await loadVault();return result;
  },
  printDeck(){printCards(session?.cards||[]);},
  getSession:()=>session?{id:session.id,cards:session.cards.map(c=>({...c}))}:null,
  getVault:()=>vault.map(c=>({...c})),
  async playPersonalOnce(volume=0.8){
    if(!recordedURL)throw Error("Record your personal voice in the Affirmation Machine first.");
    const audio=new Audio(recordedURL);
    audio.volume=Math.max(0,Math.min(1,Number(volume)||0));
    return new Promise((resolve,reject)=>{
      audio.onended=()=>{audio.removeAttribute("src");resolve();};
      audio.onerror=()=>reject(Error("Personal recording could not be replayed."));
      audio.play().catch(reject);
    });
  },
  refreshVault:loadVault,
  printCards,
  downloadCollection,
  async setCard(kind,value){
    if(!session)throw Error("Generate your affirmations first.");
    const card=session.cards.find(c=>c.type===kind);
    if(!card)throw Error("Card not found.");
    card.text=value;
    renderCards();
    document.dispatchEvent(new CustomEvent("am-results",{detail:session}));
  },
  openResults(i){openPanel("results");const cards=$("cards").querySelectorAll(".card-unit");if(i!=null&&cards[i]){cards[i].scrollIntoView({block:"nearest"});cards[i].querySelector("button")?.focus();}},
 });
 async function init(){try{const data=await api("affirmation-unified/catalog");machineCatalog=data.machine;for(const k of Object.keys(selected))groups(k,{"Affirmation Machine":machineCatalog[k],...Object.fromEntries(Object.entries(data[k]).map(([label,values])=>[label,values.filter(value=>!machineCatalog[k].includes(value))]))});$("generate").disabled=false;document.dispatchEvent(new Event("am-ready"));}catch(e){status(e.message);document.dispatchEvent(new CustomEvent("am-failure",{detail:e.message}));}await loadVault();}
 init();
})();
