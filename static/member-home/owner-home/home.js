(() => {
 "use strict";
 const home=document.querySelector('.mh-owner-home');
 if(!home || document.documentElement.hasAttribute('data-aneira-account-view'))return;
 const html=document.documentElement, root='/static/member-home/owner-home/';
 const theme=['amethyst','botanical','charcoal','burgundy'].includes(html.dataset.aneiraTheme)?html.dataset.aneiraTheme:'botanical';
 home.querySelector('.oh-art').src=root+theme+'.jpg';
 for(const el of home.querySelectorAll('[data-patch]')) el.style.backgroundImage='url("'+root+theme+'-'+el.dataset.patch+'.png")';
 const affirmation=home.querySelector('#am-affirmation');
 function fitAffirmation(){
   if(!affirmation)return;
   const box=affirmation.parentElement;
   affirmation.style.removeProperty('font-size');
   const maxSize=parseFloat(getComputedStyle(affirmation).fontSize)||12;
   for(let size=maxSize;size>=11;size-=.5){
     affirmation.style.setProperty('font-size',size+'px','important');
     if(affirmation.getBoundingClientRect().height+2<=box.clientHeight)break;
   }
 }
 if(affirmation){
   new MutationObserver(fitAffirmation).observe(affirmation,{childList:true,characterData:true,subtree:true});
   if(window.ResizeObserver)new ResizeObserver(fitAffirmation).observe(affirmation.parentElement);
   document.fonts?.ready.then(fitAffirmation);
 }
 function size(){
   const v=window.visualViewport;
   if(v&&Math.abs(v.scale-1)>.02)return;
   const w=v?.width||innerWidth,h=v?.height||innerHeight,x=v?.offsetLeft||0,y=v?.offsetTop||0;
   // viewport-fit=auto lets the browser exclude its own controls and
   // device cutouts. The VisualViewport is the actual available rectangle;
   // never infer, add, or subtract physical-screen chrome a second time.
   const center=h/2;
   const width=Math.min(w,h*864/1536),height=width*1536/864;
   for(const [k,n] of Object.entries({x:x+w/2,y:y+center,w:width,h:height}))home.style.setProperty('--oh-'+k,n+'px');
   requestAnimationFrame(fitAffirmation);
 }
 size();window.addEventListener('resize',size,{passive:true});
 visualViewport?.addEventListener('resize',size,{passive:true});
 visualViewport?.addEventListener('scroll',size,{passive:true});
 const endpoint='/api/private-dashboard/home-shortcuts';
 let slots=[null,null,null,null],tools=[],ready=false;
 const tool=id=>tools.find(t=>t.id===id);
 function render(){
   home.querySelectorAll('[data-slot]').forEach((box,i)=>{
     const b=box.querySelector('.oh-slot-main'),edit=box.querySelector('.oh-slot-edit'),mask=home.querySelector('[data-patch="slot-'+(i+1)+'"]'),t=tool(slots[i]);
     b.textContent=t?t.title:'';
     b.setAttribute('aria-label',t?t.title:'Choose favorite tool '+(i+1));
     b.toggleAttribute('data-filled',!!t);edit.hidden=!t;mask.hidden=!t;
   });
 }
 async function load(){
   if(ready)return;
   try{
     const r=await fetch(endpoint,{credentials:'same-origin',cache:'no-store'});
     if(!r.ok)throw Error('Could not load tools');
     const data=await r.json();
     if(data.slots.length!==4 || !Array.isArray(data.tools))throw Error('Invalid response');
     slots=data.slots;tools=data.tools;ready=true;render();
   }catch{console.warn('Your tools could not load. Try again.');}
 }
 function open(i){
   location.assign('/dashboard/all-tools'+(i===null?'':'?slot='+i));
 }
 home.querySelectorAll('[data-slot]').forEach((box,i)=>{
   box.querySelector('.oh-slot-main').addEventListener('click',()=>{const t=tool(slots[i]);if(t)location.assign(t.url);else open(i);});
   box.querySelector('.oh-slot-edit').addEventListener('click',()=>open(i));
 });
 home.querySelector('.oh-all').addEventListener('click',()=>open(null));
 load();
})();
