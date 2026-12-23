/* Mobile presentation for the existing Triggered pathway. The native Triggered state
   and every original control continue to own their behavior. */
(() => {
 'use strict';
 if(new URLSearchParams(location.search).get('via')!=='dv-hub' && document.documentElement.dataset.anFamily!=='triggered')return;
 const root=document.getElementById('root');
 const mq=matchMedia('(max-width:650px) and (orientation:portrait)');
 if(!root)return;
 const eligible=()=>mq.matches&&(window.visualViewport?.scale??1)<=1.05;
 const el=(tag,text,cls)=>{
  const n=document.createElement(tag);
  if(text)n.textContent=text;if(cls)n.className=cls;
  if(tag==='button')n.type='button';
  return n;
 };
 const hide=(n,value)=>{if(n){n.hidden=value;n.classList.toggle('dt-hidden',value);}};
 function isEntry(){
  return root.querySelector(':scope>.panel>.entry-grid');
 }
 let flow=null,stage=null,scheduled=false,lastPage=0;
 const observer=new MutationObserver(queue);
 function queue(){
  if(scheduled)return;scheduled=true;
  requestAnimationFrame(()=>{
   scheduled=false;observer.disconnect();
   try{
    const grid=isEntry(), panel=root.querySelector(':scope>.panel');
    const enabled=eligible()&&!!panel;
    if(!enabled||!grid||flow?.grid!==grid){flow?.restore();flow=null;}
    if(!enabled||grid||stage?.panel!==panel){stage?.restore();stage=null;}
    document.documentElement.classList.toggle('dt-phone',enabled);
    if(!enabled)return;
    if(grid){
     if(!flow)flow=setup(grid);
     else flow.fit();
    }else if(panel.querySelector(':scope>.controls')){
     if(!stage)stage=setupStage(panel);
     else if(!root.contains(document.activeElement)||!document.activeElement.matches('textarea,input'))
       stage.fit();
    }
   }finally{observer.observe(root,{childList:true});}
  });
 }
 function setup(grid){
  const [left,right]=grid.children;
  const controls=right.querySelector(':scope>.controls');
  const notes=right.querySelector(':scope>.controls + .sub');
  const headings=[...right.querySelectorAll(':scope>h2')];
  const details=right.querySelector(':scope>details');
  const input=right.querySelector(':scope>textarea');
  if(!controls||!notes||!left||headings.length!==3||!details||!input)return null;
  const units=(first,stop)=>{
   const arr=[];for(let n=first;n&&n!==stop;n=n.nextElementSibling)arr.push(n);
   return arr;
  };
  function groups(title,show,selector,limit){
   const all=[...grid.querySelectorAll(selector)], n=Math.max(1,Math.ceil(all.length/limit));
   return Array.from({length:n},(_,i)=>({
     title:title+(n>1?' · choices '+(i*limit+1)+(i*limit+1===Math.min((i+1)*limit,all.length)?'':'–'+Math.min((i+1)*limit,all.length))+' of '+all.length:''),
     show,group:all,buttons:all.slice(i*limit,(i+1)*limit)
   }));
  }
  const pages=[
   ...groups('Feelings',[left],'[data-toggle^="feelings:"]',6),
   {title:'Intensity',show:units(headings[0],headings[1])},
   ...groups('What brought it up?',units(headings[1],headings[2]),'[data-set^="scenario:"]',6),
   ...groups('What would help?',units(headings[2],details),'[data-set^="need:"]',6),
   {title:'Experience pathways',show:[details]},
   {title:'Anything else?',show:[input.previousElementSibling,input]}
  ];
  const all=[...left.children,...right.children,left];
  const grouped=[...new Set(pages.flatMap(x=>x.group??[]))];
  const nav=el('nav','', 'dt-pager');nav.setAttribute('aria-label','Reflection sections');
  const prev=el('button','Back','secondary'),next=el('button','Next section','secondary');
  const title=el('span','', 'dt-step-title');title.setAttribute('aria-live','polite');
  const pager=el('div','', 'dt-topics');pager.setAttribute('aria-label','Experience pathway pages');
  const earlier=el('button','Previous topics','secondary'),later=el('button','More topics','secondary');
  const count=el('span','', 'dt-count');count.setAttribute('aria-live','polite');
  pager.append(count,earlier,later);
  details.appendChild(pager);
  grid.before(nav);nav.append(title,prev,next);
  let index=Math.min(lastPage,pages.length-1),topicPage=0;
  const tiles=[...details.querySelectorAll('.choose>button')];
  const chunk=matchMedia('(max-width:360px)').matches?2:4;
  function showTopics(){
   const start=topicPage*chunk;
   tiles.forEach((n,i)=>hide(n,i<start||i>=start+chunk));
   count.textContent='Pathways '+(start+1)+'–'+Math.min(start+chunk,tiles.length)+' of '+tiles.length;
   earlier.disabled=topicPage===0;later.disabled=start+chunk>=tiles.length;
  }
  function display(){
   lastPage=index;
   all.forEach(n=>hide(n,true));
   for(const n of pages[index].show)hide(n,false);
   if(pages[index].show.includes(left))[...left.children].forEach(n=>hide(n,false));
   grouped.forEach(n=>hide(n,false));
   const current=pages[index];
   current.group?.forEach(n=>hide(n,!current.buttons.includes(n)));
   hide(controls,false);hide(notes,false);
   title.textContent=(index+1)+' of '+pages.length+' · '+pages[index].title;
   prev.disabled=index===0;next.disabled=index===pages.length-1;
   showTopics();
  }
  const switchTo=i=>{index=i;display();(document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo({top:0,behavior:'instant'});};
  prev.onclick=()=>{switchTo(index-1);if(prev.disabled)next.focus({preventScroll:true});};
  next.onclick=()=>{switchTo(index+1);if(next.disabled)prev.focus({preventScroll:true});};
  earlier.onclick=()=>{topicPage--;showTopics();if(earlier.disabled)later.focus({preventScroll:true});};
  later.onclick=()=>{topicPage++;showTopics();if(later.disabled)earlier.focus({preventScroll:true});};
  display();
  return {grid,fit:display,restore(){[...all,...tiles,...grouped].forEach(n=>hide(n,false));nav.remove();pager.remove();}};
 }
 // Stage and reflection screens use the same original elements in
 // adjacent sections only when they cannot fit together. Animations remain
 // mounted; timers, pressed state and native action listeners still own data.
 function setupStage(panel){
  const controls=panel.querySelector(':scope>.controls');
  const staticCopy=[...panel.children].filter(n=>n.matches('.kicker,.headline,.stepbar,.controls,#save-status'));
  const units=[], boxes=[];
  function walk(parent){
   const items=[...parent.children];
   for(let i=0;i<items.length;i++){
    const n=items[i];
    if(staticCopy.includes(n))continue;
    if(n.matches('.choose,.activity-gallery,.activity-choices,.experience-body,.result,.reading,.reflections')){
     boxes.push(n);
     if(n.children.length)walk(n);else units.push([n]);
     continue;
    }
    const right=items[i+1];
    if(right&&((n.matches('label')&&right.matches('textarea,input'))||
      (n.matches('h2,h3,p:has(>strong:only-child)')&&right.matches('p:not(:has(>strong:only-child))')))){
      units.push([n,right]);i++;continue;
    }
    units.push([n]);
   }
  }
  walk(panel);
  const nav=el('nav','', 'dt-stage-pager');
  nav.setAttribute('aria-label','This step’s sections');
  const label=el('span','', 'dt-step-title');
  label.setAttribute('aria-live','polite');
  const prev=el('button','Previous section','secondary');
  const next=el('button','More in this step','secondary');
  nav.append(label,prev,next);
  let pages=[], current=0;
  function visibility(set){
   const visible=new Set(set.flat());
   for(const row of units) for(const n of row)hide(n,!visible.has(n));
   for(const box of boxes)hide(box,!Array.from(visible).some(n=>box.contains(n)));
  }
  function reset(){
   nav.remove();
   for(const row of units) for(const n of row)if(n.classList.contains('dt-hidden'))hide(n,false);
   for(const box of boxes)if(box.classList.contains('dt-hidden'))hide(box,false);
  }
  function fits(){
   if(document.documentElement.dataset.anReady==="1"){const body=document.body;return body.scrollHeight<=body.clientHeight+1&&body.scrollWidth<=body.clientWidth+1;}
   return document.documentElement.scrollHeight<=window.innerHeight;
  }
  function paginate(){
   reset();
   if(fits()||units.length<2)return;
   controls.before(nav);
   label.textContent='Section 00 of 00';
   pages=[];let part=[];
   for(const row of units){
    const trial=[...part,row];
    visibility(trial);
    if(part.length&&!fits()){pages.push(part);part=[row];}
    else part=trial;
   }
   if(part.length)pages.push(part);
   if(pages.length<=1){reset();return;}
   current=Math.min(current,pages.length-1);
   show();
  }
  function show(){
   visibility(pages[current]);
   label.textContent='Section '+(current+1)+' of '+pages.length;
   prev.disabled=current===0;next.disabled=current===pages.length-1;
  }
  prev.onclick=()=>{current--;show();if(prev.disabled)next.focus({preventScroll:true});};
  next.onclick=()=>{current++;show();if(next.disabled)prev.focus({preventScroll:true});};
  paginate();
  return {panel,fit:paginate,restore:reset};
 }
 observer.observe(root,{childList:true});queue();window.addEventListener('resize',queue,{passive:true});window.addEventListener('aneira:workspace-changed',queue);mq.addEventListener?.('change',queue);
})();
