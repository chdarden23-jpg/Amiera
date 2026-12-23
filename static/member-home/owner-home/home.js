(() => {
 "use strict";
 const home=document.querySelector('.mh-owner-home');
 if(!home || document.documentElement.hasAttribute('data-aneira-account-view'))return;
 const html=document.documentElement, root='/static/member-home/owner-home/';
 const theme=['amethyst','botanical','charcoal'].includes(html.dataset.aneiraTheme)?html.dataset.aneiraTheme:'botanical';
 home.querySelector('.oh-art').src=root+theme+'.jpg';
 for(const el of home.querySelectorAll('[data-patch]')) el.style.backgroundImage='url("'+root+theme+'-'+el.dataset.patch+'.png")';
 const affirmation=home.querySelector('#am-affirmation');
 function fitAffirmation(){
   if(!affirmation)return;
   const box=affirmation.parentElement;
   affirmation.style.removeProperty('font-size');
   const maxSize=parseFloat(getComputedStyle(affirmation).fontSize)||12;
   for(let size=maxSize;size>=8;size-=.5){
     affirmation.style.setProperty('font-size',size+'px','important');
     if(affirmation.getBoundingClientRect().height+4<=box.clientHeight)break;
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
   // Safari supplies its actual content viewport; do not reserve fictional
   // bands. Installed standalone uses the actual OS insets, not artwork ratios.
   const standalone=(navigator.standalone===true||matchMedia('(display-mode: fullscreen)').matches||matchMedia('(display-mode: standalone)').matches);
   const cs=getComputedStyle(html);
   const top=standalone?parseFloat(cs.getPropertyValue('--oh-system-top'))||0:0;
   const bottom=standalone?parseFloat(cs.getPropertyValue('--oh-system-bottom'))||0:0;
   const usable=Math.max(0,h-top-bottom);
   // The owner approved a physical-screen center, not the center of Safari's
   // shorter content viewport. Her measured portrait screenshot has a 97/709
   // top-chrome to screen-width ratio. Use the measured gap only on iOS Safari
   // and fit the exact artwork proportionally within the visible lower space.
   const iosSafari=/iPhone|iPod/.test(navigator.userAgent)&&/Safari\//.test(navigator.userAgent)&&!/(CriOS|FxiOS|EdgiOS)/.test(navigator.userAgent);
   const portrait=screen.height>screen.width;
   const chrome=Math.max(0,screen.height-h);
   const topChrome=Math.min(chrome,w*97/709);
   const shift=!standalone&&iosSafari&&portrait?Math.max(0,chrome/2-topChrome):0;
   const center=top+usable/2+Math.min(shift,usable*.15);
   const available=2*Math.min(center-top,top+usable-center);
   const width=Math.min(w,available*709/1265),height=width*1265/709;
   for(const [k,n] of Object.entries({x:x+w/2,y:y+center,w:width,h:height}))home.style.setProperty('--oh-'+k,n+'px');
   requestAnimationFrame(fitAffirmation);
 }
 size();window.addEventListener('resize',size,{passive:true});
 visualViewport?.addEventListener('resize',size,{passive:true});
 visualViewport?.addEventListener('scroll',size,{passive:true});
 const endpoint='/api/private-dashboard/home-shortcuts';
 const dialog=document.createElement('dialog');dialog.id='oh-picker';dialog.setAttribute('aria-label','Choose a tool');
 dialog.innerHTML='<h2></h2><div class="oh-status" role="status"></div><div class="oh-options"></div><button class="oh-close" type="button">Close</button>';
 document.body.append(dialog);
 dialog.querySelector('.oh-close').addEventListener('click',()=>dialog.close());
 let slots=[null,null,null,null],tools=[],ready=false,active=null,saving=false;
 const options=dialog.querySelector('.oh-options'),status=dialog.querySelector('.oh-status');
 const defaults=[
 ['Daily Check-In','/dashboard/daily-check-in'],['Daily Check-Off','/daily-routines'],['Achievement Center','/achievement-center']
 ];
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
   }catch{status.textContent='Your tools could not load. Try again.';}
 }
 function open(i){
   active=i;status.textContent='';options.replaceChildren();
   dialog.querySelector('h2').textContent=i===null?'All Tools':'Choose your favorite tool';
   if(!dialog.open)dialog.showModal();
   load().then(()=>{
     if(active!==i || !dialog.open)return;
     options.replaceChildren();
     if(i===null){
       for(const [title,url] of [...defaults,...tools.map(t=>[t.title,t.url])]){
         const a=document.createElement('a');a.textContent=title;a.href=url;options.append(a);
       }
     } else {
       for(const t of tools){
         if(slots.includes(t.id)&&slots[i]!==t.id)continue;
         const b=document.createElement('button');b.type='button';b.textContent=t.title;b.addEventListener('click',()=>save(i,t.id));options.append(b);
       }
       if(slots[i]){
         const b=document.createElement('button');b.type='button';b.textContent='Remove shortcut';b.addEventListener('click',()=>save(i,null));options.append(b);
       }
     }
   });
 }
 async function save(i,id){
   if(saving||!ready)return;
   saving=true;
   const next=[...slots];next[i]=id;
   try{
     const r=await fetch(endpoint,{method:'PUT',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({slots:next})});
     if(!r.ok)throw Error();
     slots=(await r.json()).slots;render();dialog.close();
   }catch{status.textContent='Could not save this shortcut. Please try again.';}
   finally{saving=false;}
 }
 home.querySelectorAll('[data-slot]').forEach((box,i)=>{
   box.querySelector('.oh-slot-main').addEventListener('click',()=>{const t=tool(slots[i]);if(t)location.assign(t.url);else open(i);});
   box.querySelector('.oh-slot-edit').addEventListener('click',()=>open(i));
 });
 home.querySelector('.oh-all').addEventListener('click',()=>open(null));
 load();
})();
