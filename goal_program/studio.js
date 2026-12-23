'use strict';
/* ANEIRA Achievement Studio — live authenticated member-data presentation.
 * Uses existing Goal Tracker and AAI APIs; no fake records, duplicate actions,
 * unapproved goal rewrites or new visual assets.
 */
(() => {
 const $ = id => document.getElementById(id);
 const today = () => { const d=new Date(); return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-'); };
 const elt = (tag, text, cls) => {const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e;};
 const state = {legacy:null,ai:null,selected:null,room:'goals',filter:'all',busy:false};
 const fallback = 'Define one observable next action';
 function stamp(text){$('studio-error').textContent=text||'';}
 async function request(path, method='GET', payload) {
   const r=await fetch(path,{method,credentials:'same-origin',cache:'no-store',
       headers:{'Content-Type':'application/json'},body:payload===undefined?undefined:JSON.stringify(payload)});
   let body;try{body=await r.json();}catch(_){body={};}
   if(!r.ok)throw new Error(typeof body.detail==='string'?body.detail:
        r.status===401?'Sign in is required to access your goals.':'Unable to load the achievement information.');
   return body;
 }
 function routes(){
   const portal=$('studio-legacy-portal'), legacy=$('studio-legacy-tools');
   if(portal&&legacy)portal.append(legacy);
   const aai=$('aai-intelligence'),patterns=$('patterns');
   if(aai)$('studio-intelligence-portal').append(aai);
   if(patterns)$('studio-patterns-portal').append(patterns);
 }
 function navigate(room){
   if(!['goals','strategy','results'].includes(room))return;
   state.room=room;
   for(const key of ['goals','strategy','results']) {
     const sec=$('studio-'+key),btn=document.querySelector('.studio-rooms [data-room="'+key+'"]');
     sec.hidden=key!==room;
     if(key===room)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current');
   }
   (document.documentElement.hasAttribute("data-owner-four-originals") ? document.body : window).scrollTo({top:0,behavior:'instant'});
 }
 function allGoals(){return Array.isArray(state.legacy?.goals)?state.legacy.goals:[];}
 function reports(){return Array.isArray(state.ai?.goals)?state.ai.goals:[];}
 function chosen(){return allGoals().find(g=>String(g.id)===String(state.selected))||null;}
 function report(g){return reports().find(x=>String(x.goal_id)===String(g?.id))||{};}
 function milestones(g){return Array.isArray(g?.record?.steps)?g.record.steps.filter(s=>s&&s.id):[];}
 function doneSet(g){return new Set(milestones(g).filter(s=>s.done).map(s=>String(s.id)));}
 function deps(g){return report(g).settings?.dependencies||{};}
 function eligibleSteps(g){
   const finished=doneSet(g),dependencies=deps(g);
   return milestones(g).filter(s=>!s.done&&
     (Array.isArray(dependencies[s.id])?dependencies[s.id]:[]).every(id=>finished.has(String(id))));
 }
 function datestr(value){return value?String(value).slice(0,10):'';}
 function numberSummary(g){
   const steps=milestones(g);const count=steps.filter(s=>s.done).length;
   return {completed:count,total:steps.length,percent:steps.length?Math.round(count*100/steps.length):0};
 }
 function outcomeDescription(g){
   const r=report(g),out=r.outcome||{},kind=r.metric_type||'milestones';
   const unit=r.measurement_unit?(' '+r.measurement_unit):'';
   if(kind==='milestones')return {name:'Separate outcome measurement',value:'Not configured',
     note:'Milestone completion measures execution. Set a numeric or binary outcome in the detailed measurement controls if the goal requires separate result verification.'};
   if(kind==='maintenance'||kind==='exploratory'||kind==='composite')return {name:'Recorded outcome',value:'Review evidence',
     note:'This objective uses a non-percentage measurement. Review the recorded evidence in advanced measurement.'};
   if(out.status==='measured'&&r.last_observation!==null&&r.last_observation!==undefined){
     const target=r.settings?.target;
     return {name:'Recorded result',value:String(r.last_observation)+unit,
       note:'Member-recorded result'+(target!==null&&target!==undefined?' · target '+target+unit:'')+
       '. Action completion and outcome observations remain separately recorded.'};
   }
   return {name:'Recorded result',value:'Not yet measured',
     note:'No outcome measurement has been recorded. Set the target and record the actual value in the measurement controls.'};
 }

 function set(id,text){const e=$(id);if(e)e.textContent=String(text??'');}
 function goalStatus(g){
   const status=g?.record?.status||g?.section||'active';
   if(status==='someday'||status==='paused')return 'planned';
   if(['active','completed','archived'].includes(status))return status;
   return 'planned';
 }
 function displayGoals(){
   const goals=allGoals(),active=goals.filter(g=>goalStatus(g)==='active').length;
   const planned=goals.filter(g=>goalStatus(g)==='planned').length;
   const completed=goals.filter(g=>goalStatus(g)==='completed').length;
   set('studio-goals-summary',goals.length?
      goals.length+' saved goal'+(goals.length===1?'':'s')+' · '+active+' active · '+planned+' planned · '+completed+' completed':
      'No goals saved. Create your first goal to establish a plan and milestones.');
   const list=$('studio-goals-list');list.replaceChildren();
   const filtered=goals.filter(g=>state.filter==='all'||goalStatus(g)===state.filter);
   if(!filtered.length){
     list.append(elt('p',goals.length?'No goals in this category. Select another filter.':
          'Create a goal, define your result, and add the milestones necessary to achieve it.','studio-empty'));
     return;
   }
   const rank={active:0,planned:1,completed:2,archived:3};
   filtered.sort((a,b)=>(rank[goalStatus(a)]??4)-(rank[goalStatus(b)]??4));
   for(const g of filtered){
     const r=g.record||{},m=numberSummary(g),card=elt('article',undefined,'studio-goal-entry');
     const top=elt('div',undefined,'studio-goal-entry-head');
     const caption=elt('p',goalStatus(g).toUpperCase()+' GOAL','studio-label');
     const title=elt('h3',r.title||'Untitled goal','studio-goal-name');
     title.title=r.title||'Untitled goal';
     const heading=elt('div');heading.append(caption,title);
     top.append(heading);card.append(top);
     const metrics=elt('div',undefined,'studio-goal-entry-meta');
     metrics.append(elt('span',m.total?m.completed+' of '+m.total+' milestones completed':'Milestones not established'));
     if(r.target_date)metrics.append(elt('span','Target: '+datestr(r.target_date)));
     card.append(metrics);
     const track=elt('div',undefined,'studio-goal-entry-progress');
     track.setAttribute('role','progressbar');track.setAttribute('aria-label','Milestone completion');
     track.setAttribute('aria-valuemin','0');track.setAttribute('aria-valuemax','100');
     track.setAttribute('aria-valuenow',String(m.percent));
     const bar=elt('span');bar.style.width=m.percent+'%';track.append(bar);card.append(track);
     const controls=elt('div',undefined,'studio-goal-entry-actions');
     const plan=elt('button','Open Goal Plan','studio-secondary');plan.type='button';
     plan.addEventListener('click',()=>{chooseGoal(g.id);navigate('strategy');});
     const edit=elt('button','Edit Goal','studio-text-action');edit.type='button';
     edit.addEventListener('click',()=>editGoal(g.id));
     const remove=elt('button','Delete','studio-text-action');remove.type='button';
     remove.addEventListener('click',()=>askDelete(g.id));
     controls.append(plan,edit,remove);card.append(controls);list.append(card);
   }
 }
 function statusOf(g,step,eligible,completed){
   if(step.done)return ['COMPLETED',''];
   if(eligible.has(String(step.id)))return ['NEXT','Ready to complete'];
   const missing=(deps(g)[step.id]||[]).filter(id=>!completed.has(String(id)));
   if(missing.length){
      const labels=missing.map(id=>milestones(g).find(s=>String(s.id)===String(id))?.title).filter(Boolean);
      return ['PREREQUISITE',labels.length?'Requires '+labels.join(', '):'Waiting for prerequisites'];
   }
   return ['PLANNED','Part of the current strategy'];
 }
 function displayStrategy(g){
   const record=g?.record||{},steps=milestones(g),finished=doneSet(g),eligible=new Set(eligibleSteps(g).map(s=>String(s.id))),r=report(g);
   $('studio-edit-goal').hidden=!g;$('studio-delete-goal').hidden=!g;
   set('studio-strategy-goal',record.title||'Create an objective');
   set('studio-strategy-description',record.description||'Define your intended result and the actions needed to reach it.');
   const desc=$('studio-strategy-description'),more=$('studio-description-expand');
   desc.classList.add('studio-description-clamped');more.hidden=String(record.description||'').length<180;
   more.setAttribute('aria-expanded','false');more.textContent='Read full objective details';
   set('studio-strategy-target',g?
      (record.target_date?'Target date: '+datestr(record.target_date):'No target date set')+
      (record.category?' · '+record.category:''):
      'No goal information recorded yet');
   const list=$('studio-milestone-list');list.replaceChildren();
   if(!g){
     list.append(elt('p','Create a goal with specific milestones. ANEIRA will organize the recorded steps without inventing a plan.','studio-empty'));
   }else if(!steps.length){
     list.append(elt('p','No milestones recorded. Use “Manage goal details and settings” to add the actions and prerequisites.','studio-empty'));
   }
   for(const [index,step] of steps.entries()){
     const row=elt('div',undefined,'studio-milestone');
     const n=elt('span',String(index+1).padStart(2,'0'),'studio-milestone-num'),copy=elt('div');
     const [status,why]=statusOf(g,step,eligible,finished);
     copy.append(elt('small',status),elt('h3',step.title||'Untitled milestone'));
     if(why)copy.append(elt('p',why));
     row.append(n,copy);list.append(row);
   }
   const next=eligibleSteps(g)[0],button=$('studio-complete-milestone');
   set('studio-milestone-name',next?.title||(
       g?(steps.length?'No incomplete eligible milestones':'Add a milestone to establish the next action'):'Create your first objective'));
   button.hidden=!next;button.dataset.stepId=next?String(next.id):'';
   $('studio-milestone-next').hidden=!g;
   set('studio-strategy-routines',r.linked_routines?.length?
       r.linked_routines.map(v=>v.name||'Daily Routine').join(' · '):'No linked routine');
   const picker=$('studio-goal-picker');const options=allGoals();
   const current=picker.value;picker.replaceChildren();
   for(const x of options){
     const name=x.record?.title||'Untitled objective',opt=elt('option',name);
     opt.value=String(x.id);opt.selected=String(x.id)===String(state.selected);picker.append(opt);
   }
   if(!options.length){const opt=elt('option','No goals created');opt.value='';picker.append(opt);}
 }
 function displayResults(g){
   const s=numberSummary(g),r=report(g),out=outcomeDescription(g);
   set('studio-results-milestones',g?s.completed+' / '+s.total:'No records');
   set('studio-results-measure-label',out.name);set('studio-results-outcome',out.value);
   set('studio-results-note',out.note);
   let headline='Start with an objective',detail='Define a goal and the result that will demonstrate progress.';
   if(g){
     if(r.next_step_blocked){headline='A prerequisite is blocking the current plan';detail=r.next_step_blocked;}
     else if(r.divergence){headline='Recorded activity is not changing the outcome';
       detail='Recent actions were logged but the outcome measure stayed unchanged. Review the strategy and approved measurements.';}
     else if(r.weekly_review?.suggest_review){headline='A strategic review is due';
       detail='Your recorded execution suggests reviewing the next action, constraints, or measurement. The plan remains unchanged until you edit it.';}
     else if(r.forecast?.projected_date){headline='Outcome projection available';
       detail='The recorded measurement trend projects '+r.forecast.projected_date+'. This is an estimate based on existing observations.';}
     else if(s.total&&s.completed===s.total){headline='All milestones recorded complete';
       detail='Review whether the objective itself is achieved and whether a separate outcome value needs to be recorded.';}
     else{headline='Execution and outcomes remain separate';
       detail=s.total?String(s.completed)+' of '+String(s.total)+' milestones are recorded complete. '+(r.metric_type==='milestones'?'No separate outcome has been configured.':'Outcome measurements are tracked independently.'):'Add milestones to begin collecting execution evidence.';}
   }
   set('studio-review-title',headline);set('studio-review-body',detail);
 }
 function render(){
   const g=chosen();displayGoals();displayStrategy(g);displayResults(g);
 }
 async function refresh(){
   if(state.busy)return;state.busy=true;stamp('');
   try{
     const date=today(),[legacy,ai]=await Promise.all([
       request('/api/goal-tracker?local_date='+date),
       request('/api/goal-tracker/achievement?local_date='+date)]);
     state.legacy=legacy;state.ai=ai;
     const list=allGoals(),active=list.filter(g=>g.record?.status==='active');
     if(!list.some(g=>String(g.id)===String(state.selected))){
       const primaryGoal=(ai.focus_actions||[]).map(x=>active.find(g=>String(g.id)===String(x.goal_id))).find(Boolean);
       state.selected=primaryGoal?.id||active[0]?.id||list[0]?.id||null;
     }
     render();
   }catch(err){stamp(err.message||'Unable to load your authenticated goal information.');}
   finally{state.busy=false;}
 }
 function chooseGoal(id){state.selected=id;render();}

 function createGoal(){
   const start=()=>window.dispatchEvent(new Event('aneira:goal-create'));
   start();
   if(!$('editor').open){
     setTimeout(()=>{
       if($('editor').open)return;
       start();
       if(!$('editor').open)stamp('Goal editor unavailable. Reload the page and try again.');
     },450);
   }
 }
 function editGoal(id){
   const match=allGoals().find(g=>String(g.id)===String(id));
   if(!match){stamp('Goal not found. Reload your goals.');return;}
   state.selected=match.id;
   window.dispatchEvent(new CustomEvent('aneira:goal-edit',{detail:{id:String(match.id)}}));
   if(!$('editor').open)stamp('The goal editor is loading. Select Edit Goal again.');
 }
 function askDelete(id){
   const goal=allGoals().find(g=>String(g.id)===String(id));
   if(!goal){stamp('Goal not found. Reload your goals.');return;}
   $('studio-delete-dialog').dataset.goalId=String(goal.id);
   set('studio-delete-name',goal.record?.title||'Untitled goal');
   set('studio-delete-error','');
   $('studio-delete-dialog').showModal();
 }
 async function confirmDelete(){
   const dialog=$('studio-delete-dialog'),gid=dialog.dataset.goalId;
   if(!gid)return;
   const button=$('studio-delete-confirm');button.disabled=true;
   try{
     await request('/api/goal-tracker/'+encodeURIComponent(gid),'DELETE');
     dialog.close();dialog.dataset.goalId='';state.selected=null;
     window.dispatchEvent(new Event('aneira:goals-refresh'));
     await refresh();navigate('goals');
     stamp('Goal deleted. Daily Routines and Check-In records are unchanged.');
   }catch(e){set('studio-delete-error',e.message||'Unable to delete this goal.');}
   finally{button.disabled=false;}
 }
 async function completeMilestone(){
   const g=chosen(),stepId=$('studio-complete-milestone').dataset.stepId;
   if(!g||!stepId)return;
   const step=eligibleSteps(g).find(s=>String(s.id)===stepId);
   if(!step){stamp('Milestone prerequisites have changed. Reload the plan.');return;}
   const b=$('studio-complete-milestone');b.disabled=true;
   try{
     await request('/api/goal-tracker/'+encodeURIComponent(g.id)+'/log','POST',
       {date:today(),step_id:stepId,done:true});
     set('studio-milestone-response','Milestone completion recorded.');
     await refresh();
   }catch(e){stamp(e.message||'Unable to record the milestone.');}
   finally{b.disabled=false;}
 }
 async function resolveToolLinks(){
   try{
     const r=await fetch('/dashboard/',{credentials:'same-origin',cache:'no-store'});
     if(!r.ok)return;
     const doc=new DOMParser().parseFromString(await r.text(),'text/html');
     const anchors=[...doc.querySelectorAll('a[href]')];
     for(const type of ['routines','checkin']){
       const match=type==='routines'?/(?:daily\s*)?routines/i:/daily\s*check[-\s]?in/i;
       const a=anchors.find(el=>match.test(el.textContent||'')||match.test(el.getAttribute('aria-label')||''));
       if(!a)continue;
       const url=new URL(a.getAttribute('href'),location.origin);
       if(url.origin!==location.origin||!url.pathname.startsWith('/dashboard/'))continue;
       for(const el of document.querySelectorAll('[data-studio-tool="'+type+'"]'))el.href=url.pathname+url.search;
     }
   }catch(_){/* Member home remains the safe fallback. */}
 }
 function init(){
   routes();
   document.querySelectorAll('.studio-rooms [data-room]').forEach(b=>b.addEventListener('click',()=>navigate(b.dataset.room)));
   document.querySelectorAll('[data-studio-room]').forEach(el=>el.addEventListener('click',e=>{e.preventDefault();navigate(el.dataset.studioRoom)}));
   $('studio-goals-create').addEventListener('click',createGoal);
   document.querySelectorAll('[data-studio-filter]').forEach(button=>button.addEventListener('click',()=>{
     state.filter=button.dataset.studioFilter;
     document.querySelectorAll('[data-studio-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
     displayGoals();
   }));
   $('studio-edit-goal').addEventListener('click',()=>{if(state.selected)editGoal(state.selected);});
   $('studio-delete-goal').addEventListener('click',()=>{if(state.selected)askDelete(state.selected);});
   $('studio-delete-cancel').addEventListener('click',()=>$('studio-delete-dialog').close());
   $('studio-delete-confirm').addEventListener('click',confirmDelete);
   $('studio-goal-picker').addEventListener('change',e=>chooseGoal(e.target.value));
   $('studio-create-goal').addEventListener('click',createGoal);
   $('studio-description-expand').addEventListener('click',()=>{const node=$('studio-strategy-description');const clamped=node.classList.toggle('studio-description-clamped');$('studio-description-expand').textContent=clamped?'Read full objective details':'Collapse objective details';$('studio-description-expand').setAttribute('aria-expanded',String(!clamped));});
   $('studio-complete-milestone').addEventListener('click',completeMilestone);
   const old=$('goals');let timer=null;
   if(old){
     const observer=new MutationObserver(()=>{clearTimeout(timer);timer=setTimeout(refresh,220);});
     observer.observe(old,{childList:true,subtree:false});
   }
   resolveToolLinks();refresh();
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
