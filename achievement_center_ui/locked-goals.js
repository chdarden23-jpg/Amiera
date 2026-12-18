'use strict';
/* Existing authenticated achievement endpoints and goal-specific views remain authoritative. */
window.AneiraLockedGoals=async function(ctx){
 const {base,root,status,read,today,esc,run,deleteGoal}=ctx;
 const A=base+'/assets/';document.documentElement.classList.add('ac-locked-goals-page');document.body.classList.add('ac-locked-goals');document.body.dataset.goalsRenderer='approved-source-v2';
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
  root.replaceChildren();const stage=make('div','lg-stage');stage.setAttribute('role','region');stage.setAttribute('aria-label','My Current Goals');root.append(stage);
  stage.append(image('my-current-goals-master.webp','lg-art'),image('my-current-goals-fields.png'),image('my-current-goals-track.png'));
  hit(stage,'ANEIRA Achievement Center',base,0,0,518,132);hit(stage,'Achievement Center',base,520,0,333,132);hit(stage,'Home','/dashboard/',854,0,170,132);hit(stage,'Create New Goal',base+'/create-goal',270,284,486,92);
  const tabs=[['active','Active',99,245],['followup','Needs Follow-Up',350,327],['completed','Completed',680,250]];
  if(selection!=='active'){
   stage.append(image('my-current-goals-tabs.png'));
   const t=tabs.find(t=>t[0]===selection);stage.append(rect(make('span','lg-tab-pill'),t[2]+5,402,t[3]-10,64));
   for(const [key,label,x,w] of tabs)field(stage,'lg-tab-label'+(key===selection?' selected':''),label,x,400,w,70);
  }
  for(const [key,label,x,w] of tabs){const el=hit(stage,label,()=>{selection=key;expanded=null;render();},x,389,w,88);el.setAttribute('aria-pressed',String(key===selection));}
  const rows=(data.goals||[]).filter(r=>selection==='followup'?follow(r):r.status===selection);
  if(!rows.some(r=>r.goal_id===expanded))expanded=rows[0]?.goal_id||null;
  const r=rows.find(r=>r.goal_id===expanded);
  if(!r){const empty=rect(make('div','lg-empty','No goals in this view.'),47,528,929,690);stage.append(empty);stage.append(image('my-current-goals-no-link.png'));field(stage,'lg-collapsed-title','No other goals',70,1300,740,85);return;}
  const gid=r.goal_id,m=metric(r),raw=m?m.progress.display_percent:r.execution_percent;
  const pct=raw==null||!Number.isFinite(Number(raw))?null:Math.max(0,Math.min(100,Number(raw)));
  field(stage,'lg-title',r.title,82,526,865,108);field(stage,'lg-meta',meta(r),86,634,867,32);
  if(pct!==null){const fill=rect(make('span','lg-fill'),78,675,Math.min(738,874*pct/100),35);stage.append(fill);field(stage,'lg-percent lg-centered',Math.round(pct)+'%',825,665,116,50);const bar=rect(make('div','lg-hit'),74,666,881,55);bar.setAttribute('role','progressbar');bar.setAttribute('aria-label',m?'Measured goal outcome':'Milestone execution');bar.setAttribute('aria-valuemin','0');bar.setAttribute('aria-valuemax','100');bar.setAttribute('aria-valuenow',String(Math.round(pct)));bar.style.pointerEvents='none';stage.append(bar);}else field(stage,'lg-percent lg-centered','—',825,665,116,50);
  const left=m&&m.current!=null&&m.target!=null?value(m.current,m.unit)+' of '+value(m.target,m.unit):pct==null?'Progress not measured':'Milestone execution';
  field(stage,'',left,86,727,408,48);field(stage,'lg-centered',r.milestones_completed+' of '+r.milestones_total+' milestones complete',535,727,420,48);
  const next=r.eligible_actions?.[0]?.title||r.next_milestone?.title||(r.status==='completed'?'Goal completed.':r.milestones_total>0&&r.milestones_completed===r.milestones_total?'Review your achievement and confirm completion.':'No next action recorded.');
  field(stage,'lg-next',next,280,797,680,66);
  const controls=[['View / Update Milestones',target(gid,'milestones'),55,881],['View / Reassess Strategy',base+'/strategy/'+esc(gid),522,881],['View Overview',target(gid,'overview'),55,970],['View / Manage Routines',target(gid,'routines'),522,970],['Add / View Notes',target(gid,'notes'),55,1055],['Daily Check-Off Steps',target(gid,'daily'),522,1055]];
  for(const [label,url,x,y] of controls)hit(stage,label,url,x,y,445,83);
  // The existing endpoint refuses changes to completed achievements. Preserve visual labels but do not misroute.
  if(r.status!=='completed'){hit(stage,'Edit Goal',target(gid,'edit'),77,1150,247,72);hit(stage,'Complete Goal',target(gid,'complete'),352,1150,312,72);}else{for(const [label,x,w] of [['Edit Goal',77,247],['Complete Goal',352,312]]){const b=rect(make('button','lg-hit'),x,1150,w,72);b.type='button';b.disabled=true;b.setAttribute('aria-label',label+' — goal already completed');stage.append(b);}}
  hit(stage,'Delete Goal',()=>deleteGoal(gid,async()=>{expanded=null;await load();}),694,1150,258,72);
  const rest=rows.filter(v=>v.goal_id!==gid);
  if(!rest.length){stage.append(image('my-current-goals-no-link.png'));field(stage,'lg-collapsed-title','No other goals',70,1300,740,85);}else{
   const more=rect(make('div','lg-more'),0,1260,1024,190);more.setAttribute('aria-label','Additional goals');stage.append(more);
   for(const other of rest){const item=make('div','lg-more-item');more.append(item);field(item,'lg-collapsed-title',other.title,70,38,735,51,1024,190);field(item,'',meta(other),70,94,735,44,1024,190);hit(item,'View Goal: '+other.title,()=>{expanded=other.goal_id;render();},805,45,175,90,1024,190);}
  }
  // Long member data stays accessible, without shrinking the source, hiding text, or changing card proportions.
  const check=()=>{if(!stage.isConnected)return;for(const e of stage.querySelectorAll('.lg-field')){delete e.dataset.overflow;e.style.removeProperty('font-size');if(e.classList.contains('lg-title')&&e.scrollHeight>e.clientHeight+1){const original=parseFloat(getComputedStyle(e).fontSize);const minimum=Math.min(original,Math.max(13,stage.clientWidth*.034));let size=original;while(e.scrollHeight>e.clientHeight+1&&size>minimum){size=Math.max(minimum,size-.5);e.style.fontSize=size+'px';}}if(e.scrollHeight>e.clientHeight+1)e.dataset.overflow='true';}};
  requestAnimationFrame(check);document.fonts?.ready.then(check);if(observer)observer.disconnect();observer=new ResizeObserver(check);observer.observe(stage);
 }
 await load();
};
