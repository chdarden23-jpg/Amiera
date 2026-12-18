"use strict";
(() => {
 const root=document.getElementById("am-machine");
 const old=window.AneiraAffirmationMachine;
 const form=root.querySelector("#am-form"), titles=["How Do You Feel Right Now?","What Do You Need Right Now?","What Do You Want to Feel?","Creating Your Personalized Affirmations","Your Personalized Affirmations Are Ready"];
 const axe=["feelings","needs","desired"], hints=["Or type and add how you feel…","Or type and add what you need…","e.g., I am strong. I am confident. I am in control…"];
 const baked=[6,1,6], art="/static/affirmation-machine/";
 const input=root.querySelector("#am-input"), choices=root.querySelector(".am-choices"), go=root.querySelector(".am-next"), title=root.querySelector("#am-title"), notice=root.querySelector(".am-notice");
 const deck=root.querySelector(".am-deck"), tools=document.getElementById("am-tools");
 const actions=root.querySelector(".am-results-actions"), more=actions.querySelector(".am-more");
 const save=actions.querySelector(".am-save"), print=actions.querySelector(".am-print");
 const preview=document.getElementById("am-card-dialog"), previewCard=preview.querySelector(".am-preview-card");
 let previewOpener=null, saving=false, displayedCards=[];
 const first=root.querySelector(".am-first-dot"),second=root.querySelector(".am-second-dot");
 const recovery=root.querySelector(".am-recovery"), retry=recovery.querySelector(".am-retry"), edit=recovery.querySelector(".am-edit");
 let step=1, busy=false, values=null, lastFocus=null;
 const viewport=window.visualViewport;
 const device=window.matchMedia("(max-width: 700px) and (orientation: portrait)");
 function sizeMobile(){
   // Don't shrink or zoom the artwork in response to the software keyboard.
   if(!device.matches||document.activeElement===input)return;
   const h=viewport?.height;
   if(h&&viewport.scale>=.99&&viewport.scale<=1.01)document.documentElement.style.setProperty("--am-live-vh",Math.floor(h)+"px");
   else document.documentElement.style.removeProperty("--am-live-vh");
 }
 sizeMobile();
 viewport?.addEventListener("resize",sizeMobile);
 window.addEventListener("orientationchange",()=>setTimeout(sizeMobile,150));
 input.addEventListener("blur",()=>setTimeout(sizeMobile,250));
 const printArt=[];
 const preload=Promise.all(["question-2","question-3","chamber","dispense","teal-top","teal-bottom","purple-top","purple-bottom","neutral-1","neutral-2","neutral-3","card-1","card-2","card-3"].map(name=>{
   const img=new Image();img.src=art+name+".png";
   if(name.startsWith("card-"))printArt[Number(name.slice(-1))-1]=img;
   return img.decode();
 }));
 // Attach the rejection handler immediately, even before an interaction.
 let preloadError=false;void preload.catch(()=>{preloadError=true;});
 function report(s){notice.textContent=s||"";}
 function draw(){
   if(!values||step>3)return;
   const i=step-1,k=axe[i],selected=old.values(k);
   choices.replaceChildren(...values[k].map((value,j)=>{
     const b=document.createElement("button");b.type="button";b.className="am-choice";b.setAttribute("aria-label",value);b.dataset.value=value;
     if(j===baked[i]){
       b.dataset.neutral="";b.style.setProperty("--am-neutral-art",'url("'+art+"neutral-"+step+'.png")');
     }
     b.setAttribute("aria-pressed",String(selected.includes(value)));
     b.onclick=()=>{old.toggle(k,value);b.setAttribute("aria-pressed",String(old.values(k).includes(value)));report("");};
     return b;
   }));
   input.value=old.custom(k);input.placeholder=hints[i];go.textContent=i===2?"Generate My Affirmations":"Continue";
 }
 function show(target,focus=true){
   step=target;root.dataset.state=String(target); title.textContent=titles[target-1];recovery.hidden=true;
   form.hidden=target>3;deck.hidden=target!==5;actions.hidden=target!==5;
   for(const e of root.querySelectorAll(".am-home,.am-account,.am-tools-open"))e.hidden=target===5;
   first.hidden=target<2||target>3;second.hidden=target!==3;
   draw();if(focus)title.focus({preventScroll:true});
 }
 function results(result){
   displayedCards=result.cards;
   save.disabled=false;save.textContent="Save to Vault";report("");
   for(const [i,card] of [...deck.children].entries()){
     const c=result.cards[i]; const label=card.querySelector("span");
     label.textContent=c.text;card.setAttribute("aria-label",c.text+" Read full card");
     // The engine allows 35–240 characters. Expand neither the card nor its frame.
     const size=c.text.length>186?2.25:c.text.length>145?2.55:c.text.length>105?2.88:3.27;
     card.style.setProperty("--am-card-font",size+"cqw");
   }
   show(5,!tools.open);
   for(const card of deck.children){
     const label=card.firstElementChild;
     const style=getComputedStyle(card);
     const available=card.clientHeight-parseFloat(style.paddingTop)-parseFloat(style.paddingBottom);
     let size=parseFloat(card.style.getPropertyValue("--am-card-font"));
     while(label.scrollHeight>available+.5&&size>1.65){
       size-=.10;card.style.setProperty("--am-card-font",size.toFixed(2)+"cqw");
     }
   }
 }
 function ready(){
   values=old.catalog();if(!values)return;
   if(axe.some(k=>!Array.isArray(values[k])||values[k].length!==12)){report("Affirmation choices could not be loaded.");return;}
   go.disabled=false;draw();
 }
 function openTools(source,i){lastFocus=source;tools.showModal();if(i!==undefined)old.openResults(i);}
 document.getElementById("am-tools-close").onclick=()=>tools.close();
 tools.addEventListener("close",()=>{draw();lastFocus?.focus({preventScroll:true});});
 tools.addEventListener("click",e=>{if(e.target===tools)tools.close();});
 for(const el of root.querySelectorAll(".am-tools-open"))el.onclick=()=>openTools(el,step===5?0:undefined);
 for(const card of deck.children)card.onclick=()=>{
   previewOpener=card;
   previewCard.dataset.number=card.dataset.number;
   const copy=card.querySelector("span").textContent;
   previewCard.querySelector("p").textContent=copy;
   previewCard.style.setProperty("--am-preview-font",copy.length>170?"1.02rem":copy.length>115?"1.15rem":"1.35rem");
   preview.showModal();
 };
 preview.querySelector(".am-preview-close").onclick=()=>preview.close();
 preview.addEventListener("close",()=>previewOpener?.focus({preventScroll:true}));
 preview.addEventListener("click",e=>{if(e.target===preview)preview.close();});
 more.onclick=()=>{if(step===5&&!saving)void generateMachine();};
 print.onclick=()=>{
   if(step!==5||displayedCards.length!==3)return;
   const holder=document.getElementById("print-root");
   holder.dataset.machineDeck="";
   holder.replaceChildren(...displayedCards.map((c,i)=>{
     const page=document.createElement("section");page.className="am-print-page";
     const card=document.createElement("figure");card.className="am-print-card";card.dataset.number=String(i+1);
     const tile=printArt[i];tile.alt="";tile.width=tile.naturalWidth;tile.height=tile.naturalHeight;
     const copy=document.createElement("p");copy.textContent=c.text;
     copy.style.setProperty("--am-print-size",(c.text.length>182?14:c.text.length>115?17:20)+"pt");
     card.append(tile,copy);page.append(card);return page;
   }));
   window.print();
 };
 save.onclick=async()=>{
   if(saving||step!==5||save.disabled)return;
   saving=true;save.disabled=true;more.disabled=true;report("");
   save.textContent="Saving…";
   try{await old.saveDeck();save.textContent="Saved";report("All three affirmations saved to your Vault.");}
   catch(e){save.disabled=false;save.textContent="Save to Vault";report(e.message||"Could not save right now. Try again.");}
   finally{saving=false;more.disabled=false;}
 };
 first.onclick=()=>{report("");show(1);};second.onclick=()=>{report("");show(2);};
 input.addEventListener("input",()=>{if(step<=3)old.setCustom(axe[step-1],input.value);report("");});
 async function generateMachine(){
   if(busy||!values)return;
   busy=true;go.disabled=true;retry.disabled=true;report("");
   try{
     await preload;show(4);
     const lighting=matchMedia("(prefers-reduced-motion: reduce)").matches
       ? Promise.resolve() : new Promise(resolve=>setTimeout(resolve,1550));
     const [result]=await Promise.all([old.generate(),lighting]);
     if(!result)throw Error("Generation did not complete. Your answers are still here.");
     results(result);
   }catch(err){
     show(4,false);
     recovery.querySelector(".am-recovery-copy").textContent=err.message||"Generation did not complete. Try again when you’re ready.";
     recovery.hidden=false;
     recovery.querySelector("h2").focus({preventScroll:true});
   }finally{
     busy=false;go.disabled=false;retry.disabled=false;
   }
 }
 retry.onclick=generateMachine;
 edit.onclick=()=>{if(!busy){report("");show(3);}};
 form.addEventListener("submit",async evt=>{
   evt.preventDefault();if(!values||busy||step>3)return;
   const k=axe[step-1];
   if(!old.values(k).length&&!old.custom(k).trim()){report("Choose an answer or enter your own words.");input.focus();return;}
   if(preloadError){report("The artwork could not load. Reload to try again.");return;}
   if(step<3){const from=step;busy=true;try{await preload;if(step===from)show(from+1);}catch{report("The artwork could not load. Reload to try again.");}finally{busy=false;}return;}
   await generateMachine();
 });
 document.addEventListener("am-ready",ready);
 document.addEventListener("am-failure",e=>report(e.detail||"The Affirmation Machine could not start."));
 document.addEventListener("am-results",e=>{if(!preloadError)void preload.then(()=>results(e.detail)).catch(()=>{});});
 ready();
})();
