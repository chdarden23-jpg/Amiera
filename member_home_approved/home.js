"use strict";
(() => {
 const root=document.documentElement;
 const stage=document.querySelector(".mah-stage");
 const choices=["charcoal","amethyst"];
 const defaults=["future","sleep","guided","breathing"];
 async function readPreferences(){
  const r=await fetch("/api/member-account/preferences",{credentials:"same-origin",cache:"no-store"});
  if(!r.ok)throw Error("Preferences unavailable");return r.json();
 }
 async function saveWidgets(widgets){
  const r=await fetch("/api/member-account/preferences",{method:"PATCH",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({home_widgets:widgets})});
  const data=await r.json();if(!r.ok||JSON.stringify(data.home_widgets)!==JSON.stringify(widgets))throw Error("Widget selection not saved");
 }
 const tools=document.querySelector(".mat-board");
 if(tools){
  const requested=new URLSearchParams(location.search).get("choose");
  const slot=/^[1-4]$/.test(requested||"")?Number(requested)-1:-1;
  if(slot>=0){
   const status=document.getElementById("mah-status");
   let saving=false;
   for(const link of tools.querySelectorAll("[data-tool-key]")){
    link.addEventListener("click",async e=>{
     e.preventDefault();if(saving)return;saving=true;
     try{
      const data=await readPreferences();
      const widgets=Array.isArray(data.home_widgets)&&data.home_widgets.length===4?data.home_widgets.slice():defaults.slice();
      widgets[slot]=link.dataset.toolKey;await saveWidgets(widgets);location.assign("/dashboard/");
     }catch(error){status.textContent="Unable to save tool. Please try again.";}
     finally{saving=false;}
    });
   }
  }
 }

 function remember(theme){
  if(!choices.includes(theme))return;
  document.cookie="aneira_visual_theme="+theme+"; Path=/; Max-Age=31536000; SameSite=Lax"+(location.protocol==="https:"?"; Secure":"");
 }
 if(stage&&choices.includes(root.dataset.aneiraTheme)){
  // Safari's visible viewport changes with the location and browser bars.
  // Fit the original intrinsic image inside the measured visible height,
  // and center the entire artwork plane; its image and overlay geometry stay intact.
  function fitHomeViewport(){
   const vv=window.visualViewport;
   if(root.hasAttribute("data-aneira-account-view")||(vv&&Math.abs(vv.scale-1)>.05)){root.style.removeProperty("--mah-viewport-height");return;}
   const h=vv?.height||window.innerHeight;
   if(Number.isFinite(h)&&h>0)root.style.setProperty("--mah-viewport-height",Math.round(h)+"px");
  }
  fitHomeViewport();
  window.addEventListener("resize",fitHomeViewport,{passive:true});
  window.visualViewport?.addEventListener("resize",fitHomeViewport,{passive:true});
  window.visualViewport?.addEventListener("scroll",fitHomeViewport,{passive:true});
  remember(root.dataset.aneiraTheme);
  const status=document.getElementById("mah-status");
  for(const select of stage.querySelectorAll(".mah-theme")){
   select.addEventListener("change",async()=>{
    const selected=select.value;if(!choices.includes(selected))return;
    select.disabled=true;
    try{
     const r=await fetch("/api/member-account/preferences",{method:"PATCH",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({global_theme:selected})});
     const data=await r.json();if(!r.ok||data.global_theme!==selected)throw Error("Theme not saved");
     remember(selected);location.reload();
    }catch(e){select.value=root.dataset.aneiraTheme;status.textContent="Unable to save color. Please try again.";select.disabled=false;}
   });
  }
  const streak=document.getElementById("am-checkin-streak-count"),affirm=document.getElementById("am-affirmation");
  function update(){
   const count=streak?.textContent.trim()||"";
   for(const node of stage.querySelectorAll(".mah-count")){
    if(node.classList.contains('mah-count-v3')){
     const n=/^\d+$/.test(count)?count:'—';node.textContent=n;node.hidden=false;
     node.dataset.artMatch=String(n==='1');
     node.style.setProperty('--mah-streak-size',n.length===1?'8.6cqw':n.length===2?'5.4cqw':n.length===3?'3.7cqw':'2.6cqw');
    }else if(/^\d+$/.test(count)){node.textContent=count;node.hidden=false;}else node.hidden=true;
   }
   const value=affirm?.textContent.trim()||"";
   for(const node of stage.querySelectorAll(".mah-affirmation")){
    const actual=/^(?:I(?:[’']m|[’']ve|[’']ll|[’']d)?|My|Me|One deliberate step at a time carries me)\b/i.test(value)&&value.length<=105;
    const copy=node.querySelector(".mah-affirmation-copy");
    if(!copy)continue;
    copy.textContent=actual?value:"Complete your Daily Check-In";
    const length=copy.textContent.length;
    if(node.classList.contains('mah-affirmation-v3')){
     node.dataset.artMatch=String(copy.textContent==='My calm focus today supports what matters most.');
     copy.style.setProperty("--mah-copy-size",length>85?"4.1cqw":length>60?"4.65cqw":"5.35cqw");
    }else copy.style.setProperty("--mah-copy-size",length>85?"3.6cqw":length>55?"3.95cqw":"4.2cqw");
   }
  }
  for(const source of [streak,affirm])if(source)new MutationObserver(update).observe(source,{childList:true,characterData:true,subtree:true});
  update();
  readPreferences().then(data=>{
   const widgets=Array.isArray(data.home_widgets)&&data.home_widgets.length===4?data.home_widgets:defaults;
   for(const board of stage.querySelectorAll(".mah-board")){
    const catalog=JSON.parse(board.dataset.mahCatalog),artDefaults=JSON.parse(board.dataset.mahDefaults||JSON.stringify(defaults));
    widgets.forEach((key,i)=>{
     const item=catalog[key],hit=board.querySelector('[data-merchant-widget="'+i+'"]'),change=board.querySelector('[data-merchant-change="'+i+'"]'),face=board.querySelector('[data-widget-face="'+i+'"]');
     if(!item||!hit||!change||!face)return;
     hit.href=item.url;hit.querySelector(".mah-sr").textContent=item.label;
     change.querySelector(".mah-sr").textContent="Change "+item.label;
     face.hidden=key===artDefaults[i]||(!item.aspect&&!item.native);
     if(!face.hidden){
      const card=face.firstElementChild;
      card.classList.toggle('mah-native-card',!!item.native);
      card.textContent=item.native?item.label:'';
      card.style.aspectRatio=item.aspect||'';
      card.style.backgroundImage=item.native?'none':'url("/static/approved-member/tools-'+board.dataset.homeTheme+'.jpg")';
      card.style.backgroundSize=item.size||'';
      card.style.backgroundPosition=item.position||'';
     }
    });
   }
  }).catch(()=>{});
 }
})();
