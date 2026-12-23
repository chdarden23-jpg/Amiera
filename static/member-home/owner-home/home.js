(() => {
 "use strict";
 const home=document.querySelector('.mh-owner-home');
 if(!home || document.documentElement.hasAttribute('data-aneira-account-view'))return;
 // Native flow replaces fixed-art fitting; leave shortcut bindings untouched.
 const endpoint='/api/private-dashboard/home-shortcuts';
 let slots=[null,null,null,null],tools=[],ready=false;
 const tool=id=>tools.find(t=>t.id===id);
 function render(){
   home.querySelectorAll('[data-slot]').forEach((box,i)=>{
     const b=box.querySelector('.oh-slot-main'),edit=box.querySelector('.oh-slot-edit'),mask=home.querySelector('[data-patch="slot-'+(i+1)+'"]'),t=tool(slots[i]);
     b.textContent=t?t.title.replace('Soundscapes','Sound\u00adscapes').replace('Hypnosis','Hypno\u00adsis'):'Choose favorite tool';
     b.setAttribute('aria-label',t?t.title:'Choose favorite tool '+(i+1));
     b.toggleAttribute('data-filled',!!t);edit.hidden=false;if(mask)mask.hidden=!t;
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
