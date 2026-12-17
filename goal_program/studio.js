'use strict';
/* ANEIRA Achievement Studio — live authenticated member-data presentation.
 * Uses existing Goal Tracker and AAI APIs; no fake records, duplicate actions,
 * unapproved goal rewrites or new visual assets.
 */
(() => {
 const $ = id => document.getElementById(id);
 const today = () => { const d=new Date(); return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-'); };
 const elt = (tag, text, cls) => {const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e;};
 const state = {legacy:null,ai:null,selected:null,room:'today',busy:false};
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
   if(!['today','strategy','results'].includes(room))return;
   state.room=room;
   for(const key of ['today','strategy','results']) {
     const sec=$('studio-'+key),btn=document.querySelector('.studio-rooms [data-room="'+key+'"]');
     sec.hidden=key!==room;
     if(key===room)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current');
   }
   window.scrollTo({top:0,behavior:'instant'});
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
 function primary(g){
   if(!g)return {headline:'Establish your first objective',action:'Define the outcome you want to achieve.',
      reason:'Create a goal and list the actions you already know. Your first approved milestones will become the starting strategy.',step:null,focus:null};
   const r=report(g),steps=milestones(g),next=eligibleSteps(g)[0]||null;
   const focus=(state.ai?.focus_actions||[]).find(x=>String(x.goal_id)===String(g.id));
   const s=numberSummary(g);
   if(g.record.status!=='active')return {headline:'Review this objective',action:'Review the recorded plan and its status.',
      reason:'This objective is not currently active. Its milestone and outcome history remain available.',step:null,focus:null};
   if(r.next_step_blocked&&steps.length&&!next){
     const waiting=steps.filter(s=>!s.done);
     const missing=waiting.flatMap(s=>(deps(g)[s.id]||[]).filter(id=>!doneSet(g).has(String(id))));
     const names=[...new Set(missing)].map(id=>steps.find(s=>String(s.id)===String(id))?.title).filter(Boolean);
     return {headline:'A prerequisite is blocking progress',action:'Review your outstanding prerequisites.',
       reason:names.length?'Required first: '+names.join(', ')+'.':r.next_step_blocked,step:null,focus:null};
   }
   if(next){
     const title=next.title||'Review this milestone';
     const low=Boolean(state.ai?.checkin_suggests_lower_load&&g.record?.low_capacity_step_label);
     const action=low?g.record.low_capacity_step_label:title;
     let reason='This is the next incomplete milestone in your recorded strategy for '+g.record.title+'.';
     const affected=steps.filter(s=>(deps(g)[s.id]||[]).map(String).includes(String(next.id))&&!s.done);
     if(affected.length)reason+=' Finishing it unlocks '+affected.map(s=>s.title).join(' and ')+'.';
     else if(g.record?.target_date)reason+=' Your target date is '+datestr(g.record.target_date)+'.';
     if(low)reason+=' Your check-in indicated a lower workload; this uses your own saved alternative action.';
     return {headline:'Your next move',action,reason,step:next,focus};
   }
   if(steps.length&&s.completed===s.total)return {headline:'Milestones complete',action:'Review the recorded result for this objective.',
     reason:'All '+s.total+' milestones are checked. Confirm the actual target outcome in My Results before treating the objective as achieved.',step:null,focus:null};
   if(focus&&focus.title&&focus.title!==fallback)return {headline:'Your next move',action:focus.title,
     reason:'This action is listed in your approved goal plan.'+
       (r.linked_routines?.length?' Linked routines: '+r.linked_routines.map(v=>v.name||'Routine').join(', ')+'.':''),step:null,focus};
   return {headline:'Complete your execution plan',action:'Add the first specific milestone to this objective.',
     reason:'The goal currently has no actionable milestone. Add one in the existing goal editor so ANEIRA can prioritize it.',step:null,focus:null};
 }
 function set(id,text){const e=$(id);if(e)e.textContent=String(text??'');}
 function displayToday(g){
   const s=numberSummary(g),p=primary(g),r=report(g),record=g?.record||{};
   set('studio-today-heading',record.title||'Your first objective');
   set('studio-goal-count',s.total?s.completed+' of '+s.total+' milestones complete':'No milestones established');
   set('studio-recommendation-title',p.headline);
   set('studio-next-action',p.action);set('studio-reason',p.reason);
   $('studio-meter-fill').style.width=s.percent+'%';
   document.querySelector('.studio-meter').setAttribute('aria-valuenow',String(s.percent));
   set('studio-routine-signal',r.linked_routines?.length?
        r.linked_routines.map(x=>x.name||'Routine').join(' · '):
        g?'No routine linked to this goal':'Create an objective to link a routine');
   set('studio-checkin-signal',state.ai?.member_checkin_available?
        (state.ai?.checkin_suggests_lower_load?'Entered · saved alternative actions can be considered':'Entered · considered in daily planning'):
        'Not entered today · standard plan used');
   const outcome=outcomeDescription(g);
   set('studio-evidence-signal',g?
       s.completed+' of '+s.total+' milestones · '+(r.metric_type==='milestones'?'outcome not separately measured':outcome.value):
       'No goal history yet');
   set('studio-explanation',g?
       'ANEIRA selects an eligible action from your saved milestones and their dependencies. Your linked routine completion and optional check-in inform the recommendation. Priority scores are internal estimates; the objective is not marked achieved solely from checkoffs.':
       'Add an objective and milestones to begin. Daily Check-In is optional. ANEIRA will not invent goals or actions.');
   set('studio-primary-action',!g?'Create your first goal':
       p.step?'Review this milestone':s.total&&s.completed===s.total?'Review results':'Open your strategy');
   $('studio-primary-action').dataset.action=!g?'new':s.total&&s.completed===s.total?'results':'strategy';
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
   const g=chosen();displayToday(g);displayStrategy(g);displayResults(g);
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
 function openEditor(){
   const b=$('new');if(!b){stamp('Goal editor unavailable.');return;}
   if(!state.selected){b.click();return;}
   navigate('strategy');$('studio-management').open=true;
   const goal=chosen();const tab=goal?.section||'active';
   const button=document.querySelector('#tabs [data-tab="'+tab+'"]');
   if(button)button.click();
   const box=$('goals');
   let found=[...box.querySelectorAll('.panel')].find(el=>el.querySelector('h2')?.textContent===goal?.record?.title);
   if(found){found.scrollIntoView({block:'nearest'});}else{box.scrollIntoView({block:'nearest'});}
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
   $('studio-primary-action').addEventListener('click',()=>{
     const action=$('studio-primary-action').dataset.action;
     if(action==='new')$('new').click();else navigate(action==='results'?'results':'strategy');
   });
   $('studio-goal-picker').addEventListener('change',e=>chooseGoal(e.target.value));
   $('studio-create-goal').addEventListener('click',()=>{$('new').click();});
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
