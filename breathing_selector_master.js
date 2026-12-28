// Owner-approved exact selector artwork. This is presentation only. All buttons,
// preferences, galleries, audio previews, custom words and session callbacks remain
// the controller's original live elements and listeners.
function installBreathingSelectorMaster(){
 const dock=$('bbDock');
 const controls=[['bbVisualName','ANEIRA Herself','Breathing Ball'],['bbPillBackground','Firefly Forest','Background'],['bbPillProtocol','Physiological Sigh','Rhythm'],['bbPillTime','5 min','Duration & Pace'],['bbPillSound','Hearth & Earth','Ambient Sound'],['bbPillWords','Motivation & Strength','Breath Affirmations']];
 const values=controls.map(([id,baked,label])=>({el:$(id),baked,label}));
 const home=[...document.querySelectorAll('.bb-topbar a')].find(el=>/\bhome\b/i.test((el.getAttribute('aria-label')||'')+' '+el.textContent));
 if(!dock||!home||values.some(v=>!v.el||!v.el.closest('.bb-dock-pill'))||!$('bbStartSession')||!$('bbWrittenBtn')||!$('bbSpokenBtn')||!$('bbSetupSound'))return;
 // Keep original Home anchor and URL, not a replacement navigation route.
 home.classList.add('bb-master-home');home.setAttribute('aria-label','Home');dock.append(home);
 const image=document.createElement('img');image.className='bb-master-art';image.src='/static/breathing_selection_frame.png?v=f7be0f9bbde4';image.alt='';image.draggable=false;
 const lowerImage=image.cloneNode();lowerImage.classList.add('bb-master-art--lower');
 const preview=document.createElement('div');preview.className='bb-master-preview bb-lotus-stage';preview.setAttribute('role','img');
 dock.prepend(image,lowerImage,preview);
 root.dataset.bbMasterSelector='true';
 let previous='';
 function cloneWithUniqueIds(source){
  const clone=source.cloneNode(true),map=new Map();
  clone.querySelectorAll('[id]').forEach(el=>{map.set(el.id,'bb-master-'+el.id);el.id=map.get(el.id);});
  clone.querySelectorAll('*').forEach(el=>{
   for(const attr of [...el.attributes]){
    let value=attr.value;
    if(value.startsWith('#')&&map.has(value.slice(1)))value='#'+map.get(value.slice(1));
    value=value.replace(/url\(#([^\)]+)\)/g,(all,id)=>map.has(id)?'url(#'+map.get(id)+')':all);
    if(value!==attr.value)el.setAttribute(attr.name,value);
   }
  });
  return clone;
 }
 function refresh(){
  if(root.dataset.bbView!=='library')return;
  for(const v of values){
   const text=v.el.textContent.trim();
   v.el.classList.toggle('bb-master-baked-match',text===v.baked);
   v.el.classList.toggle('bb-master-long-value',text.length>22);
   v.el.closest('.bb-dock-pill').setAttribute('aria-label',v.label+': '+text);
  }
  const visual=s.prefs.visual_style_id,background=selectedBackground;
  const key=visual+'|'+background;if(key===previous)return;
  const source=stage.querySelector('.bb-visual[data-visual="'+visual+'"]');
  if(!source)return;
  previous=key;preview.dataset.visual=visual;preview.dataset.bbBackground=background;
  const backdrop=document.createElement('div');backdrop.className='bb-chosen-backdrop';
  if(background!=='original'){const scene=makeBackgroundScene(background,false);if(scene)backdrop.append(scene);}
  else backdrop.hidden=true;
  const scene=cloneWithUniqueIds(source);scene.hidden=false;scene.classList.add('is-active');
  preview.replaceChildren(backdrop,scene);
  preview.setAttribute('aria-label',(VISUAL_LABELS[visual]||'Breathing ball')+' over '+(BACKGROUND_OPTIONS[background]?.name||'Original atmosphere'));
 }
 const observer=new MutationObserver(refresh);
 for(const v of values)observer.observe(v.el,{childList:true,characterData:true,subtree:true});
 observer.observe(root,{attributes:true,attributeFilter:['data-bb-view']});
 refresh();
}
