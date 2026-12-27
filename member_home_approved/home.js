"use strict";
(() => {
 const root=document.documentElement,stage=document.querySelector(".mah-stage"),tools=document.querySelector(".mat-board");
 const choices=["charcoal","amethyst"];
 const defaultsByTheme={charcoal:["freestyle","sleep","guided","breathing"],amethyst:["future","sleep","guided","breathing"]};
 const fallback=()=>defaultsByTheme[root.dataset.aneiraTheme]||defaultsByTheme.amethyst;
 async function readPreferences(){
  const r=await fetch("/api/member-account/preferences",{credentials:"same-origin",cache:"no-store"});
  if(!r.ok)throw Error("Preferences unavailable");return r.json();
 }
 async function saveWidgets(widgets){
  const r=await fetch("/api/member-account/preferences",{method:"PATCH",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({home_widgets:widgets})});
  const data=await r.json();if(!r.ok||JSON.stringify(data.home_widgets)!==JSON.stringify(widgets))throw Error("Widget selection not saved");
 }
 function fitViewport(){
  const vv=window.visualViewport;
  if(root.hasAttribute("data-aneira-account-view")||(vv&&Math.abs(vv.scale-1)>.05)){root.style.removeProperty("--mah-viewport-height");return;}
  const h=vv?.height||window.innerHeight;
  if(Number.isFinite(h)&&h>0)root.style.setProperty("--mah-viewport-height",Math.round(h)+"px");
 }
 if(tools||(stage&&choices.includes(root.dataset.aneiraTheme))){
  fitViewport();
  window.addEventListener("resize",fitViewport,{passive:true});
  window.visualViewport?.addEventListener("resize",fitViewport,{passive:true});
  window.visualViewport?.addEventListener("scroll",fitViewport,{passive:true});
 }
 if(tools){
  const requested=new URLSearchParams(location.search).get("choose");
  const slot=/^[1-4]$/.test(requested||"")?Number(requested)-1:-1;
  if(slot>=0){
   tools.querySelector(".mat-choose").hidden=false;
   const status=document.getElementById("mah-status");let saving=false;
   for(const link of tools.querySelectorAll("[data-tool-key]")){
    link.addEventListener("click",async e=>{
     e.preventDefault();if(saving)return;saving=true;
     tools.setAttribute("aria-busy","true");
     try{
      const data=await readPreferences(),widgets=Array.isArray(data.home_widgets)&&data.home_widgets.length===4?data.home_widgets.slice():fallback().slice();
      widgets[slot]=link.dataset.toolKey;await saveWidgets(widgets);location.assign("/dashboard/");
     }catch(error){status.textContent="Unable to save tool. Please try again.";status.classList.add("mah-visible-status");}
     finally{saving=false;tools.removeAttribute("aria-busy");}
    });
   }
  }
 }
 if(stage&&choices.includes(root.dataset.aneiraTheme)){
  document.cookie="aneira_visual_theme="+root.dataset.aneiraTheme+"; Path=/; Max-Age=31536000; SameSite=Lax"+(location.protocol==="https:"?"; Secure":"");
  const streak=document.getElementById("am-checkin-streak-count"),affirm=document.getElementById("am-affirmation");
  function update(){
   const count=streak?.textContent.trim()||"";
   for(const node of stage.querySelectorAll(".mah-count"))node.textContent=/^\d+$/.test(count)?count:"—";
   const value=affirm?.textContent.trim()||"";
   const actual=/^(?:I(?:[’']m|[’']ve|[’']ll|[’']d)?|My|Me|One deliberate step at a time carries me)\b/i.test(value)&&value.length<=105;
   for(const copy of stage.querySelectorAll(".mah-affirmation-copy"))copy.textContent=actual?value:"Complete your Daily Check-In";
  }
  for(const source of [streak,affirm])if(source)new MutationObserver(update).observe(source,{childList:true,characterData:true,subtree:true});
  update();
  readPreferences().then(data=>{
   for(const board of stage.querySelectorAll(".mah-board")){
    const catalog=JSON.parse(board.dataset.mahCatalog),defaults=JSON.parse(board.dataset.mahDefaults);
    const widgets=Array.isArray(data.home_widgets)&&data.home_widgets.length===4?data.home_widgets:defaults;
    widgets.forEach((key,i)=>{
     const item=catalog[key],hit=board.querySelector('[data-merchant-widget="'+i+'"]'),change=board.querySelector('[data-merchant-change="'+i+'"]');
     if(!item||!hit||!change)return;
     hit.href=item.url;hit.querySelector(".mah-widget-label").textContent=item.label;
     change.setAttribute("aria-label","Change "+item.label);
    });
   }
  }).catch(()=>{});
 }
})();
