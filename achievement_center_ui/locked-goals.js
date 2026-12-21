'use strict';
/* Existing authenticated achievement endpoints and goal-specific views remain authoritative. */
window.AneiraLockedGoals=async function(ctx){
 const {base,root,status,read,today,esc,run,deleteGoal}=ctx;
 const A=base+'/assets/';document.documentElement.classList.add('ac-locked-goals-page');document.body.classList.add('ac-locked-goals');document.body.dataset.goalsRenderer='approved-source-v4';
 const make=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=String(txt);return e;};
 const rect=(e,x,y,w,h,sw=1024,sh=1536)=>{Object.assign(e.style,{left:100*x/sw+'%',top:100*y/sh+'%',width:100*w/sw+'%',height:100*h/sh+'%'});return e;};
 const image=(file,cls='lg-overlay')=>{const el=make('img',cls);el.src=A+file;el.alt='';el.draggable=false;el.setAttribute('aria-hidden','true');return el;};
 const field=(p,cls,txt,x,y,w,h,sw,sh)=>{const e=rect(make('div','lg-field '+cls,txt),x,y,w,h,sw,sh);p.append(e);return e;};
 const hit=(p,label,fn,x,y,w,h,sw,sh)=>{const e=rect(make(typeof fn==='string'?'a':'button','lg-hit'),x,y,w,h,sw,sh);e.setAttribute('aria-label',label);if(typeof fn==='string')e.href=fn;else{e.type='button';e.addEventListener('click',()=>run(e,fn));}p.append(e);return e;};
 const stat=r=>String(r.status||'active').replace(/^./,v=>v.toUpperCase());
 const date=raw=>{if(!raw)return '';const d=new Date(raw+'T12:00:00');return Number.isNaN(+d)?raw:d.toLocaleDateString(undefined,{month:'long',year:'numeric'});};
 const meta=r=>stat(r)+(r.goal?.target_date?' · Target: '+date(r.goal.target_date):'');
 const target=(gid,v)=>base+'/goals/'+esc(gid)+'?view='+esc(v);
 const metric=r=>(r.metrics||[]).find(m=>m.id===r.goal?.aai?.primary_metric_id&&m.progress?.display_percent!=null)||(r.metrics||[]).find(m=>m.progress?.display_percent!=null);
 const value=(v,u)=>{if(v==null)return '';const n=Number(v);if(!Number.isFinite(n))return String(v);return /^(usd|\$|dollars?)$/i.test(u||'')?n.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2}):n.toLocaleString(undefined,{maximumFractionDigits:4})+(u?' '+u:'');};
 const follow=r=>r.status==='active'&&((r.recommendations||[]).some(x=>x.kind==='follow_up')||(r.milestones||[]).some(x=>x.overdue&&!x.done));
 const query=new URLSearchParams(location.search);const tab=query.get('tab');let selection=['active','followup','completed'].includes(tab)?tab:tab==='follow_up'?'followup':'active',expanded=query.get('goal'),data,observer;
 async function load(){status.textContent='Loading your goals…';try{data=await read('/goals?local_date='+today());status.textContent='';render();}catch(e){status.textContent=e.message||'Unable to load goals.';}}
 function render(){
  if(observer)observer.disconnect();
  root.replaceChildren();const stage=make('div','lg-stage lg-fluid');stage.setAttribute('role','region');stage.setAttribute('aria-label','My Current Goals');root.append(stage);
  // The supplied source artwork supplies the complete branded top, title,
  // ornamental flourish and create button. No distortion or mock goal data.
  const header=make('div','lg-source-header');stage.append(header);
  header.append(image('my-current-goals-master.webp','lg-art'));
  hit(header,'ANEIRA Achievement Center',base,0,0,518,132,1024,490);
  hit(header,'Achievement Center',base,520,0,333,132,1024,490);
  hit(header,'Home','/dashboard/',854,0,170,132,1024,490);
  hit(header,'My Account','/my-account',786,0,238,132,1024,490);
  hit(header,'Create New Goal',base+'/create-goal',270,284,486,92,1024,490);
  const wide=make('div','lg-wide-title');const wideTitle=make('h1','','My Current Goals');const wideCreate=make('a','lg-wide-create','Create New Goal');wideCreate.href=base+'/create-goal';wide.append(wideTitle,wideCreate);header.append(wide);
  const tabs=make('div','lg-live-tabs');tabs.setAttribute('role','group');tabs.setAttribute('aria-label','Goal status');header.append(tabs);
  for(const [key,label] of [['active','Active'],['followup','Needs Follow-Up'],['completed','Completed']]){
   const b=make('button','lg-live-tab'+(key===selection?' selected':''),label);b.type='button';b.setAttribute('aria-pressed',String(key===selection));
   b.addEventListener('click',()=>{selection=key;expanded=null;render();});tabs.append(b);
  }
  const workspace=make('div','lg-workspace');stage.append(workspace);
  const rows=(data.goals||[]).filter(r=>selection==='followup'?follow(r):r.status===selection);
  if(!rows.some(r=>r.goal_id===expanded))expanded=rows[0]?.goal_id||null;
  const r=rows.find(r=>r.goal_id===expanded);
  const card=make('section','lg-live-card');workspace.append(card);
  const link=(parent,label,url,cls='lg-action')=>{const a=make('a',cls,label);a.href=url;parent.append(a);return a;};
  const button=(parent,label,fn,cls='lg-action')=>{const b=make('button',cls,label);b.type='button';b.addEventListener('click',()=>run(b,fn));parent.append(b);return b;};
  if(!r){
   card.classList.add('lg-empty-card');card.append(make('p','lg-empty-message','No goals in this view.'));
   return;
  }
  const gid=r.goal_id,m=metric(r),raw=m?m.progress.display_percent:r.execution_percent;
  const pct=raw==null||!Number.isFinite(Number(raw))?null:Math.max(0,Math.min(100,Number(raw)));
  const head=make('div','lg-goal-head'),copy=make('div','lg-goal-copy');
  copy.append(make('h2','lg-title',r.title),make('p','lg-meta',meta(r)));head.append(copy,make('span','lg-percent',pct===null?'—':Math.round(pct)+'%'));card.append(head);
  const bar=make('div','lg-live-track');bar.setAttribute('role','progressbar');bar.setAttribute('aria-label',m?'Measured goal outcome':'Milestone execution');bar.setAttribute('aria-valuemin','0');bar.setAttribute('aria-valuemax','100');if(pct!==null)bar.setAttribute('aria-valuenow',String(Math.round(pct)));
  const fill=make('span','lg-live-fill');fill.style.width=(pct??0)+'%';bar.append(fill);card.append(bar);
  const left=m&&m.current!=null&&m.target!=null?value(m.current,m.unit)+' of '+value(m.target,m.unit):pct==null?'Progress not measured':'Milestone execution';
  const stats=make('div','lg-stats');stats.append(make('span','',left),make('span','',r.milestones_completed+' of '+r.milestones_total+' milestones complete'));card.append(stats);
  const next=r.eligible_actions?.[0]?.title||r.next_milestone?.title||(r.status==='completed'?'Goal completed.':r.milestones_total>0&&r.milestones_completed===r.milestones_total?'Review your achievement and confirm completion.':'No next action recorded.');
  const nextRow=make('p','lg-next');nextRow.append(make('strong','','Next action: '),document.createTextNode(next));card.append(nextRow);
  const state=make('div','lg-stats lg-state');state.append(make('span','','Linked routines: '+(r.linked_routines||[]).length),make('span','',String(r.goal?.achievement_plan?.strategy||'').trim()?'Strategy established':'Strategy not established'));card.append(state);
  const grid=make('div','lg-live-actions');card.append(grid);
  link(grid,'View Milestones',target(gid,'milestones'));
  link(grid,'View Strategy',base+'/strategy/'+esc(gid));
  link(grid,'Linked Routines',target(gid,'routines'));
  link(grid,'View Progress',base+'/progress/'+esc(gid));
  const footer=make('div','lg-goal-footer');card.append(footer);
  if(r.status!=='completed'){link(footer,'Edit Goal',target(gid,'edit'),'lg-footer-link');link(footer,'Complete Goal',target(gid,'complete'),'lg-footer-link');}
  else {for(const label of ['Edit Goal','Complete Goal']){const b=make('button','lg-footer-link',label);b.type='button';b.disabled=true;b.setAttribute('aria-label',label+' — goal already completed');footer.append(b);}}
  button(footer,'Delete Goal',async()=>{await deleteGoal(gid,async()=>{expanded=null;await load();});},'lg-footer-link');
  const rest=rows.filter(v=>v.goal_id!==gid);
  if(rest.length){const more=make('div','lg-live-more');more.setAttribute('aria-label','Additional goals');workspace.append(more);
   for(const other of rest){const item=make('div','lg-live-card lg-compact');const text=make('div','lg-compact-copy');text.append(make('h3','lg-collapsed-title',other.title),make('p','lg-meta',meta(other)));item.append(text);
   const b=button(item,'View Goal',async()=>{expanded=other.goal_id;render();},'lg-footer-link');b.setAttribute('aria-label','View Goal: '+other.title);more.append(item);}
  }
 }
 await load();
};
