(()=>{
 const html=document.documentElement,stage=document.querySelector('#ot-stage');
 if(!stage)return;
 const theme=['amethyst','botanical','charcoal','burgundy'].includes(html.dataset.aneiraTheme)?html.dataset.aneiraTheme:'botanical';
 stage.querySelector('img').src='/static/owner-tools/'+theme+'-all-tools.jpg';
 const raw=new URLSearchParams(location.search).get('slot');
 if(!/^[0-3]$/.test(raw??''))return;
 const slot=Number(raw),instructions=document.querySelector('#ot-instructions'),message=document.querySelector('#ot-message'),remove=document.querySelector('#ot-remove');
 html.dataset.otSelect='';instructions.hidden=false;
 const endpoint='/api/private-dashboard/home-shortcuts';
 let slots=null,busy=false;
 const loaded=fetch(endpoint,{credentials:'same-origin',cache:'no-store'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{
  if(!Array.isArray(data.slots)||data.slots.length!==4)throw Error();
  slots=data.slots;remove.hidden=!slots[slot];
  for(const a of stage.querySelectorAll('[data-tool]')) if(slots.includes(a.dataset.tool)&&slots[slot]!==a.dataset.tool)a.setAttribute('aria-disabled','true');
  return true;
 }).catch(()=>{message.textContent='Could not load your favorites. Please reopen My Tools.';return false});
 async function save(tool){
  if(busy)return;
  busy=true;message.textContent='Saving your favorite…';
  try{
   if(!await loaded||!slots)throw Error();
   if(tool&&slots.includes(tool)&&slots[slot]!==tool){message.textContent='That tool is already in My Tools. Choose another.';busy=false;return}
   const next=[...slots];next[slot]=tool;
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
