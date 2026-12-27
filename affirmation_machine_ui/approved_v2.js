"use strict";
(() => {
 const root=document.getElementById("am-v2");if(!root)return;
 // Match the same visible-viewport fitting contract used by the exact member
 // artwork. Dynamic Safari chrome can temporarily disagree with CSS dvh.
 // Retain normal browser zoom/accessibility and do not rescale under a keyboard.
 function fitAffirmationViewport(){
   const vv=window.visualViewport,doc=document.documentElement;
   if(vv&&Math.abs(vv.scale-1)>.05){doc.style.removeProperty("--am-viewport-height");return;}
   if(root.contains(document.activeElement)&&document.activeElement.matches("textarea,input")&&vv&&window.innerHeight-vv.height>120)return;
   const h=vv?.height||window.innerHeight;
   if(Number.isFinite(h)&&h>0)doc.style.setProperty("--am-viewport-height",Math.round(h)+"px");
 }
 fitAffirmationViewport();
 window.addEventListener("resize",fitAffirmationViewport,{passive:true});
 window.visualViewport?.addEventListener("resize",fitAffirmationViewport,{passive:true});
 window.visualViewport?.addEventListener("scroll",fitAffirmationViewport,{passive:true});
 root.addEventListener("focusout",()=>requestAnimationFrame(fitAffirmationViewport));

 const board=root.querySelector(".am-v2-board"),tools=document.getElementById("am-tools");
 const status=root.querySelector(".am-v2-status"),next=root.querySelector(".am-v2-next"),back=root.querySelector(".am-v2-back");
 const error=root.querySelector(".am-v2-error");
 const deck=root.querySelector(".am-v2-deck"),results=root.querySelector(".am-v2-results");
 const actions=document.createElement("div");actions.className="am-v2-secondary-actions";actions.setAttribute("role","group");actions.setAttribute("aria-label","Affirmation set actions");
 const actionStatus=document.createElement("p");actionStatus.className="am-v2-secondary-status";actionStatus.setAttribute("role","status");actionStatus.setAttribute("aria-live","polite");
 const axes=["feelings","needs","desired"];
 const questions=axes.map((axis,i)=>{
   const panel=root.querySelector('[data-am-v2-question="'+(i+1)+'"]');
   return {axis,panel,choices:new Set(),custom:panel.querySelector("textarea[data-am-v2-custom]")};
 });
 const names=["How do you feel right now?","What do you need right now?","What do you want to feel?","Creating Your Affirmations","Your Affirmations"];
 let stage=1,busy=false,cards=[],focusBack=null;
 const machine=()=>window.AneiraAffirmationMachine;
 const report=s=>{status.textContent=s||"";actionStatus.textContent=s||""};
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
 if(resultContent)resultContent.prepend(actions,actionStatus);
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
     ["Regenerate",()=>{if(tools?.open)tools.close();void generate();}],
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
 const reducedMotion=()=>window.matchMedia("(prefers-reduced-motion: reduce)").matches;
 function fitCards(){
   if(stage!==5)return;
   for(const card of deck.querySelectorAll(".am-v2-card")){
     const line=card.querySelector("span");if(!line)continue;
     const available=line.getBoundingClientRect();
     if(!available.width||!available.height)continue;
     // Measure real rendered lines, including long single tokens and the
     // full 240-character engine limit. Nothing is truncated or hidden.
     const max=board.clientWidth*.047;
     const range=document.createRange();range.selectNodeContents(line);
     function fits(px){
       card.style.fontSize=px+"px";
       const rects=[...range.getClientRects()];
       const box=line.getBoundingClientRect();
       return rects.length>0&&rects.every(r=>r.left>=box.left+1&&r.right<=box.right-1&&r.top>=box.top+1&&r.bottom<=box.bottom-1);
     }
     let lo=5,hi=Math.max(lo,max);
     if(!fits(hi)){for(let n=0;n<14;n++){const mid=(lo+hi)/2;if(fits(mid))lo=mid;else hi=mid;}card.style.fontSize=Math.max(5,lo-.35).toFixed(2)+"px";}
   }
 }
 if("ResizeObserver" in window)new ResizeObserver(fitCards).observe(board);
 document.fonts?.ready.then(fitCards);
 let animationToken=0,interactionToken=0;
 function revealResults(){
   root.classList.remove("am-awakening-complete","am-awakening-reveal");
   show(5);
   if(!reducedMotion()){
     void board.offsetWidth;
     root.classList.add("am-awakening-reveal");
     const token=++animationToken;
     setTimeout(()=>{if(token===animationToken){root.classList.remove("am-awakening-reveal");fitCards()}},3650);
   }
 }
 function touchPlaque(index,button){
   if(stage!==5||!cards.length)return;
   if(!reducedMotion()){
     button.classList.remove("am-v2-touched");void button.offsetWidth;button.classList.add("am-v2-touched");
     // The secondary dialog opens whether or not CSS animations are supported.
     const token=++interactionToken;
     setTimeout(()=>{button.classList.remove("am-v2-touched");if(token===interactionToken&&stage===5)openTools(index)},180);
   }else openTools(index);
 }
 function drawCards(items){
   cards=items;deck.replaceChildren();
   for(let i=0;i<3;i++){
     const item=items[i];
     const b=hit("am-v2-card",item.text,deck,()=>touchPlaque(i,b));
     const line=document.createElement("span");line.textContent=item.text;b.appendChild(line);
     // A small, deterministic set of transparent light points; no bitmap
     // decoration, no continuous movement after the one-time reveal.
     for(let j=0;j<10;j++){
       const point=document.createElement("i");point.className="am-v2-particle";point.setAttribute("aria-hidden","true");
       const a=j*Math.PI*2/10;
       point.style.setProperty("--px",(50+44*Math.cos(a))+"%");
       point.style.setProperty("--py",(51+43*Math.sin(a))+"%");
       point.style.setProperty("--dx",(Math.cos(a)*16)+"px");
       point.style.setProperty("--dy",(Math.sin(a)*16)+"px");
       point.style.setProperty("--spark-delay",(j*.019)+"s");
       b.appendChild(point);
     }
   }
 }
 function show(n,focus=true){
   if(n!==5){++animationToken;root.classList.remove("am-awakening-reveal")}
   if(n!==4)root.classList.remove("am-awakening-complete");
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
     // Only a successful, complete native response starts the golden release.
     drawCards(result.cards);
     if(!reducedMotion()){
       root.classList.add("am-awakening-complete");
       await new Promise(resolve=>setTimeout(resolve,400));
     }
     revealResults();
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
