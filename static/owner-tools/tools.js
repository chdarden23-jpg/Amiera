(()=>{
 const html=document.documentElement,stage=document.querySelector('#ot-stage');
 if(!stage)return;
 const theme=['amethyst','botanical','charcoal'].includes(html.dataset.aneiraTheme)?html.dataset.aneiraTheme:'botanical';
 stage.querySelector('img').src='/static/owner-tools/'+theme+'-all-tools.jpg';
 const raw=new URLSearchParams(location.search).get('slot');
 if(!/^[0-3]$/.test(raw??''))return;
 const slot=Number(raw),instructions=document.querySelector('#ot-instructions'),message=document.querySelector('#ot-message'),remove=document.querySelector('#ot-remove');
 html.dataset.otSelect='';instructions.hidden=false;
 const endpoint='/api/private-dashboard/home-shortcuts';
 let slots=null,busy=false;
 fetch(endpoint,{credentials:'same-origin',cache:'no-store'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{
  slots=data.slots;remove.hidden=!slots[slot];
  for(const a of stage.querySelectorAll('[data-tool]')) if(slots.includes(a.dataset.tool)&&slots[slot]!==a.dataset.tool)a.setAttribute('aria-disabled','true');
 }).catch(()=>message.textContent='Could not load your favorites. Please try again.');
 async function save(tool){
  if(busy||!slots)return;
  busy=true;const next=[...slots];next[slot]=tool;
  try{
   const r=await fetch(endpoint,{method:'PUT',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({slots:next})});
   if(!r.ok)throw Error();
   location.assign('/dashboard/');
  }catch{message.textContent='Could not save. Please try again.';busy=false}
 }
 stage.addEventListener('click',e=>{
  const a=e.target.closest('[data-tool]');if(!a)return;
  e.preventDefault();if(a.getAttribute('aria-disabled')!=='true')save(a.dataset.tool);
 });
 remove.addEventListener('click',()=>save(null));
})();
