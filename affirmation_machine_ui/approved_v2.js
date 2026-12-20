"use strict";
(() => {
 const root=document.getElementById("am-v2");if(!root)return;
 const board=root.querySelector(".am-v2-board"),tools=document.getElementById("am-tools");
 const status=root.querySelector(".am-v2-status"),next=root.querySelector(".am-v2-next"),back=root.querySelector(".am-v2-back");
 const input=root.querySelector("#am-v2-input"),count=root.querySelector("#am-v2-count"),error=root.querySelector(".am-v2-error");
 const deck=root.querySelector(".am-v2-deck"),results=root.querySelector(".am-v2-results");
 const moodHost=root.querySelector(".am-v2-moods"),goalHost=root.querySelector(".am-v2-goals");
 const suggestions=root.querySelector(".am-v2-suggestions"),actions=root.querySelector(".am-v2-actions");
 const moods=["Radiant","Calm","Balanced","Reflective","Tender","Overwhelmed","Anxious","Hopeful","Motivated"];
 const goals=["Inner Peace & Calm","Confidence & Self-Belief","Focus & Productivity","Emotional Balance","Healing & Letting Go","Growth & Transformation","Relationships & Connection"];
 const suggestionsList=["Stay consistent","Build self-trust","Release self-doubt"];
 const moodMap={"Radiant":"Happy","Calm":"Peaceful","Balanced":"Content","Reflective":"Curious","Tender":"Vulnerable","Overwhelmed":"Overwhelmed","Anxious":"Anxious","Hopeful":"Hopeful","Motivated":"Motivated"};
 const goalMap={"Inner Peace & Calm":"Calm","Confidence & Self-Belief":"Confident","Focus & Productivity":"Focused","Emotional Balance":"Balanced","Healing & Letting Go":"Free","Growth & Transformation":"Inspired","Relationships & Connection":"Connected"};
 const names=["Emotional State Selection","Goal Alignment Selection","Custom Intention","Creating Your Affirmations","Your Affirmations"];
 let stage=1,mood="Calm",goal="Focus & Productivity",busy=false,cards=[],focusBack=null;
 const machine=()=>window.AneiraAffirmationMachine;
 const report=s=>{status.textContent=s||""};
 const pct=(n,dim)=>(100*n/dim).toFixed(5)+"%";
 const rect=(el,x,y,w,h)=>{el.style.left=pct(x,709);el.style.top=pct(y,1536);el.style.width=pct(w,709);el.style.height=pct(h,1536)};
 function hit(cls,label,geometry,parent,fn){
   const b=document.createElement("button");b.type="button";b.className=cls;b.setAttribute("aria-label",label);
   rect(b,...geometry);if(fn)b.addEventListener("click",fn);parent.appendChild(b);return b;
 }
 const engineReady=()=>Boolean(machine()&&machine().catalog()&&typeof machine().generate==="function");
 const bridgeText={};
 function prepareInputs(){
   const m=machine();
   const extra=input.value.trim();
   const generated={
     feelings:"My current emotional state is "+(moodMap[mood]||mood)+".",
     needs:"My goal today is "+goal+"."+(extra?" Personal intention: "+extra:""),
     desired:"I want to feel "+(goalMap[goal]||goal)+" as I work toward "+goal+"."
   };
   // Preserve all existing native choices and user-authored answers.
   // Replace only this bridge's preceding text during regeneration.
   const nextText={};
   for(const key of Object.keys(generated)){
     const current=m.custom(key).trim(),previous=bridgeText[key]||"";
     const custom=previous&&current.endsWith(previous)?current.slice(0,-previous.length).trim():current;
     nextText[key]=[custom,generated[key]].filter(Boolean).join(" ");
     if(nextText[key].length>350)throw Error("Your "+key+" answer is too long. Shorten your personal intention and try again.");
   }
   for(const key of Object.keys(nextText)){m.setCustom(key,nextText[key]);bridgeText[key]=generated[key];}
 }
 function paintMoods(){
   moodHost.replaceChildren();
   for(let i=0;i<moods.length;i++){
     const value=moods[i],b=hit("am-v2-choice"+(value==="Calm"?" am-v2-baked":""),value,[107+170*(i%3),645+113*Math.floor(i/3),154,102],moodHost,()=>{mood=value;paintMoods();report("")});
     b.dataset.value=value;b.setAttribute("aria-pressed",String(mood===value));
     if((value==="Calm"&&mood!==value)||(value!=="Calm"&&mood===value))b.textContent=value;
   }
 }
 function paintGoals(){
   goalHost.replaceChildren();
   for(let i=0;i<goals.length;i++){
     const value=goals[i],b=hit("am-v2-choice"+(i===2?" am-v2-baked":""),value,[92,601+58*i,526,49],goalHost,()=>{goal=value;paintGoals();report("")});
     b.style.borderRadius="999px";b.setAttribute("aria-pressed",String(goal===value));
     if((i===2&&goal!==value)||(i!==2&&goal===value))b.textContent=value;
   }
 }
 // Only generated cards may open their existing result-specific actions.
 // The original form remains in the DOM solely for its intelligence bridge.
 const oldForm=tools?.querySelector("#affirmation-form");
 if(oldForm){oldForm.hidden=true;oldForm.inert=true;}
 const oldHeader=tools?.querySelector(".unified-header");
 const portal=oldHeader?.querySelector(".ap-portal-link");
 const resultContent=tools?.querySelector("#results .lux-content");
 if(portal&&resultContent)resultContent.append(portal);
 if(oldHeader){oldHeader.hidden=true;oldHeader.inert=true;}
 const duplicateRegenerate=tools?.querySelector("#regenerate");
 if(duplicateRegenerate){duplicateRegenerate.hidden=true;duplicateRegenerate.inert=true;}
 function openTools(index){
   if(stage!==5||!cards.length||!Number.isInteger(index))return;
   if(!engineReady()||!tools){report("Affirmation actions are unavailable.");return}
   focusBack=document.activeElement;tools.showModal();
   machine().openResults(index);
 }
 let favoriting=false;
 async function favoriteSet(){
   if(favoriting||stage!==5||!cards.length)return;
   favoriting=true;
   try{
     const saved=await machine().saveDeck();
     if(!saved?.id||!Array.isArray(saved.cards)||saved.cards.length!==3)throw Error("Unable to identify the saved set.");
     for(const card of saved.cards){
       const response=await fetch("/api/private-dashboard/affirmation-workspace/favorites",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({card_id:saved.id+":"+card.type})});
       if(!response.ok){const data=await response.json().catch(()=>({}));throw Error(typeof data.detail==="string"?data.detail:"Unable to add affirmation to favorites.");}
     }
     await window.AneiraAdaptiveWorkspace?.refresh();
     report("Set added to your Favorites.");
   }catch(e){report(e.message||"Unable to add set to Favorites.");}
   finally{favoriting=false;}
 }
 function paintSuggestions(){
   suggestions.replaceChildren();
   suggestionsList.forEach((value,i)=>hit("am-v2-hotspot","Use "+value,[116,855+i*53,477,43],suggestions,()=>{
     input.value=value;count.textContent=input.value.length+" / 280";input.focus({preventScroll:true});report("");
   }));
 }
 function paintActions(){
   actions.replaceChildren();
   const list=[
     ["Save Set",[117,908,96,99],async()=>{if(!cards.length)return;try{await machine().saveDeck();report("Set saved to your Vault.")}catch(e){report(e.message||"Save failed")}}],
     ["Regenerate",[239,908,105,99],()=>void generate()],
     ["Share",[375,908,96,99],async()=>{
       const text=cards.map(x=>x.text).join("\n\n");
       try{if(navigator.share)await navigator.share({title:"My ANEIRA Affirmations",text});
         else if(navigator.clipboard)await navigator.clipboard.writeText(text);
         else throw Error("Sharing unavailable");
       }catch(e){if(e.name!=="AbortError")report(e.message||"Sharing unavailable")}
     }],
     ["Add to Favorites",[498,908,105,99],()=>void favoriteSet()]
   ];
   for(const [label,position,fn] of list)hit("am-v2-action",label,position,actions,fn);
 }
 function drawCards(items){
   cards=items;deck.replaceChildren();
   for(let i=0;i<3;i++){
     const item=items[i];
     const b=hit("am-v2-card",item.text,[108,638+i*89,489,79],deck,()=>openTools(i));
     const line=document.createElement("span");line.textContent=item.text;b.appendChild(line);
     if(item.text.length>180)b.style.fontSize="clamp(9px,2.25cqw,17px)";
     else if(item.text.length>115)b.style.fontSize="clamp(10px,2.85cqw,21px)";
   }
 }
 function show(n,focus=true){
   stage=n;root.dataset.state=String(n);
   if(n<4){board.classList.remove("am-v2-transition");void board.offsetWidth;board.classList.add("am-v2-transition")}else board.classList.remove("am-v2-transition");
   next.hidden=n===4;back.hidden=n===1||n===4||n===5;error.hidden=true;results.hidden=n!==5;
   root.setAttribute("aria-label","ANEIRA Intelligent Affirmations: "+names[n-1]);
   if(n===3)count.textContent=input.value.length+" / 280";
   if(n===5)paintActions();
   rect(next,...(n===1?[117,1039,475,69]:n===2?[202,1055,414,61]:n===3?[205,1055,390,65]:[120,1054,471,68]));
   rect(back,...(n===2?[98,1055,85,66]:n===3?[116,1055,78,65]:[0,0,0,0]));
   next.setAttribute("aria-label",n===1?"Next: Align Your Goal":n===2?"Next: Make It Yours":n===3?"Generate Affirmations":"Create Another Set");
   if(focus){board.tabIndex=-1;board.focus({preventScroll:true})}
 }
 async function generate(){
   if(busy)return;
   if(!engineReady()){report("Existing affirmation intelligence has not loaded.");return}
   busy=true;next.disabled=true;report("");
   try{
     prepareInputs();show(4,false);
     const result=await machine().generate();
     if(!result?.cards||result.cards.length!==3||result.cards.some(c=>!c?.text))throw Error("Generation did not produce three complete affirmations");
     drawCards(result.cards);show(5);
   }catch(e){
     show(4,false);error.hidden=false;
     error.querySelector(".am-v2-error-text").textContent=e.message||"Generation failed; selections retained.";
     error.querySelector(".am-v2-retry").focus({preventScroll:true});
   }finally{busy=false;next.disabled=false}
 }
 next.addEventListener("click",()=>{
   if(busy)return;
   if(stage===1)show(2);else if(stage===2)show(3);else if(stage===3)void generate();else if(stage===5)show(1);
 });
 back.addEventListener("click",()=>{if(!busy&&stage===2)show(1);else if(!busy&&stage===3)show(2)});
 root.querySelector(".am-v2-retry").addEventListener("click",()=>void generate());
 root.querySelector(".am-v2-edit").addEventListener("click",()=>show(3));
 input.addEventListener("input",()=>{count.textContent=input.value.length+" / 280"});
 tools?.querySelector("#am-tools-close")?.addEventListener("click",()=>tools.close());
 tools?.addEventListener("close",()=>focusBack?.focus({preventScroll:true}));
 tools?.addEventListener("click",e=>{if(e.target===tools)tools.close()});
 document.addEventListener("am-ready",()=>report(""));
 document.addEventListener("am-failure",e=>report(e.detail||"Affirmation engine unavailable"));
 document.addEventListener("am-results",e=>{if(e.detail?.cards?.length===3){drawCards(e.detail.cards);show(5,false)}});
 paintMoods();paintGoals();paintSuggestions();show(1,false);
})();
