"use strict";
(() => {
 const root=document.getElementById("am-v2");if(!root)return;
 const board=root.querySelector(".am-v2-board"),tools=document.getElementById("am-tools");
 const status=root.querySelector(".am-v2-status"),next=root.querySelector(".am-v2-next"),back=root.querySelector(".am-v2-back");
 const error=root.querySelector(".am-v2-error");
 const deck=root.querySelector(".am-v2-deck"),results=root.querySelector(".am-v2-results");
 const actions=root.querySelector(".am-v2-actions");
 const axes=["feelings","needs","desired"];
 const questions=axes.map((axis,i)=>{
   const panel=root.querySelector('[data-am-v2-question="'+(i+1)+'"]');
   return {axis,panel,choices:new Set(),custom:panel.querySelector("textarea[data-am-v2-custom]")};
 });
 const names=["How do you feel right now?","What do you need right now?","What do you want to feel?","Creating Your Affirmations","Your Affirmations"];
 let stage=1,busy=false,cards=[],focusBack=null;
 const machine=()=>window.AneiraAffirmationMachine;
 const report=s=>{status.textContent=s||""};
 function hit(cls,label,parent,fn){
   const b=document.createElement("button");b.type="button";b.className=cls;b.setAttribute("aria-label",label);
   if(fn)b.addEventListener("click",fn);parent.appendChild(b);return b;
 }
 const engineReady=()=>Boolean(machine()&&machine().catalog()&&typeof machine().generate==="function");
 // The mounted questionnaire is the sole source of inputs for the native
 // engine. Do not substitute preset selections, infer goals, or append text.
 function prepareInputs(){
   const m=machine(),catalog=m.catalog();
   for(const {axis,choices,custom} of questions){
     if(custom.value.length>350)throw Error("Each written response must be 350 characters or fewer.");
     for(const value of choices)if(!catalog[axis]?.includes(value))throw Error("An answer is no longer available. Please edit your answers.");
   }
   for(const {axis,choices,custom} of questions){
     const values=[...choices],prior=m.values(axis);
     if(prior.length!==values.length||prior.some((value,i)=>value!==values[i])){
       for(const value of prior)m.toggle(axis,value);
       for(const value of values)m.toggle(axis,value);
     }
     m.setCustom(axis,custom.value);
   }
 }
 for(const {panel,choices,custom} of questions){
   for(const option of panel.querySelectorAll("button[data-am-v2-value]")){
     option.setAttribute("aria-pressed","false");
     option.addEventListener("click",()=>{
       const value=option.dataset.amV2Value;
       if(choices.has(value))choices.delete(value);else choices.add(value);
       option.setAttribute("aria-pressed",String(choices.has(value)));
       report("");
     });
   }
   custom.addEventListener("input",()=>report(""));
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
 // Secondary tools use a separate top-layer dialog, so exits must live
 // inside it as well; a link behind an open dialog is not actionable.
 const atelier=document.getElementById("ap-advanced-dialog");
 const atelierClose=atelier?.querySelector(".ap-dialog-close");
 if(atelierClose){
   const nav=root.querySelector(".am-v2-nav").cloneNode(true);
   nav.classList.add("am-v2-tools-nav");
   atelierClose.before(nav);nav.append(atelierClose);
 }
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
 function paintActions(){
   actions.replaceChildren();
   const list=[
     ["Save Set",async()=>{if(!cards.length)return;try{await machine().saveDeck();report("Set saved to your Vault.")}catch(e){report(e.message||"Save failed")}}],
     ["Regenerate",()=>void generate()],
     ["Share",async()=>{
       const text=cards.map(x=>x.text).join("\n\n");
       try{if(navigator.share)await navigator.share({title:"My ANEIRA Affirmations",text});
         else if(navigator.clipboard)await navigator.clipboard.writeText(text);
         else throw Error("Sharing unavailable");
       }catch(e){if(e.name!=="AbortError")report(e.message||"Sharing unavailable")}
     }],
     ["Add to Favorites",()=>void favoriteSet()]
   ];
   for(const [label,fn] of list){const b=hit("am-v2-action",label,actions,fn);b.textContent=label;}
 }
 function fitCards(){
   if(stage!==5)return;
   for(const card of deck.querySelectorAll(".am-v2-card")){
     const text=card.textContent;card.style.fontSize=text.length>180?"3.5cqw":text.length>115?"4cqw":"4.5cqw";
     const initial=parseFloat(getComputedStyle(card).fontSize);
     for(let size=initial;card.scrollHeight>card.clientHeight+1&&size>initial*.65;size-=.35){
       card.style.fontSize=Math.max(initial*.65,size-.35)+"px";
     }
   }
 }
 if("ResizeObserver" in window)new ResizeObserver(fitCards).observe(board);
 function drawCards(items){
   cards=items;deck.replaceChildren();
   for(let i=0;i<3;i++){
     const item=items[i];
     const b=hit("am-v2-card",item.text,deck,()=>openTools(i));
     const line=document.createElement("span");line.textContent=item.text;b.appendChild(line);
     if(item.text.length>180)b.style.fontSize="3.5cqw";
     else if(item.text.length>115)b.style.fontSize="4cqw";
   }
 }
 function show(n,focus=true){
   stage=n;root.dataset.state=String(n);
   next.hidden=false;next.disabled=n===4;back.hidden=n===1||n===4||n===5;error.hidden=true;results.hidden=n!==5;
   root.setAttribute("aria-label","ANEIRA Intelligent Affirmations: "+names[n-1]);
   questions.forEach(({panel},i)=>{panel.hidden=n!==i+1;});
   if(n===5){paintActions();fitCards();}
   const caption=["Next: Align Your Goal","Next: Make It Yours","Generate Affirmations","Creating Your Affirmations","Create Another Set"][n-1];
   next.textContent=caption;next.setAttribute("aria-label",caption);
   if(focus){board.tabIndex=-1;board.focus({preventScroll:true})}
 }
 async function generate(){
   if(busy)return;
   if(!engineReady()){report("Existing affirmation intelligence has not loaded.");return}
   const empty=questions.findIndex(({choices,custom})=>!choices.size&&!custom.value.trim());
   if(empty!==-1){show(empty+1);report("Select an answer or write your own response for this question.");return}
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
   }finally{busy=false;next.disabled=stage===4}
 }
 next.addEventListener("click",()=>{
   if(busy)return;
   if(stage<3){const {choices,custom}=questions[stage-1];if(!choices.size&&!custom.value.trim()){report("Select an answer or write your own response.");return;}report("");show(stage+1);}else if(stage===3)void generate();else if(stage===5)show(1);
 });
 back.addEventListener("click",()=>{if(!busy&&stage===2)show(1);else if(!busy&&stage===3)show(2)});
 root.querySelector(".am-v2-retry").addEventListener("click",()=>void generate());
 root.querySelector(".am-v2-edit").addEventListener("click",()=>show(3));
 tools?.querySelector("#am-tools-close")?.addEventListener("click",()=>tools.close());
 tools?.addEventListener("close",()=>focusBack?.focus({preventScroll:true}));
 tools?.addEventListener("click",e=>{if(e.target===tools)tools.close()});
 document.addEventListener("am-ready",()=>report(""));
 document.addEventListener("am-failure",e=>report(e.detail||"Affirmation engine unavailable"));
 document.addEventListener("am-results",e=>{if(e.detail?.cards?.length===3){drawCards(e.detail.cards);show(5,false)}});
 show(1,false);
})();
