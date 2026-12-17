'use strict';
/* ANEIRA Goal Planning Assistant. No second goal/routine engine.
   Member approves proposed steps and routine creation explicitly.
   Existing Daily Routines / Daily Check-Off and Daily Check-In stay separate.
*/
(() => {
 const $ = id => document.getElementById(id);
 const localDate = () => {const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');};
 const state={preview:null, routines:[], createdRoutineId:null, busy:false};
 const dialog=()=> $('studio-planner-dialog');
 function say(id,message){const el=$(id);if(el)el.textContent=message||'';}
 function disabled(id,on){const el=$(id);if(el)el.disabled=!!on;}
 async function request(url,method='GET',payload){
   const res=await fetch(url,{method,credentials:'same-origin',cache:'no-store',
       headers:payload===undefined?{}:{'Content-Type':'application/json'},
       body:payload===undefined?undefined:JSON.stringify(payload)});
   let body={};try{body=await res.json();}catch(_){}
   if(!res.ok)throw new Error(typeof body.detail==='string'?body.detail:
       res.status===401?'Sign in to manage your goals.':'Unable to complete the goal planning request.');
   return body;
 }
 function open(){
   state.preview=null;state.createdRoutineId=null;
   $('studio-plan-preview').hidden=true;
   $('studio-planner-form').reset();
   say('studio-plan-status','');say('studio-plan-routine-status','');
   dialog().showModal();
 }
 function close(){if(!state.busy)dialog().close();}
 async function loadRoutines(){
   const snapshot=await request('/api/goal-tracker?local_date='+localDate());
   state.routines=(Array.isArray(snapshot.routines)?snapshot.routines:[]).filter(r=>r&&r.id);
 }
 function renderRoutineOptions(){
   const list=$('studio-plan-matches');list.replaceChildren();
   const recommended=new Set((state.preview?.matching_existing_routines||[]).map(r=>String(r.id)));
   if(!state.routines.length){
     const p=document.createElement('p');p.textContent='No routines saved yet. You can create one below or continue without a routine.';list.append(p);return;
   }
   for(const r of state.routines){
     const row=document.createElement('label');row.className='studio-plan-link';
     const input=document.createElement('input');input.type='checkbox';input.value=String(r.id);
     const label=document.createElement('span');
     label.textContent=r.name+(recommended.has(String(r.id))?' · Suggested match':'');
     row.append(input,label);list.append(row);
   }
 }
 async function preview(event){
   event.preventDefault();
   if(state.busy)return;
   const fields=new FormData($('studio-planner-form'));
   const goal=String(fields.get('goal')||'').trim();
   if(goal.length<8){say('studio-plan-status','Enter a more specific goal.');return;}
   state.busy=true;disabled('studio-plan-generate',true);say('studio-plan-status','');
   try{
     const [plan]=await Promise.all([
       request('/api/goal-tracker/plan-preview','POST',{
         goal,intended_result:String(fields.get('intended_result')||'').trim(),
         category:String(fields.get('category')||''),
         target_date:fields.get('target_date')||null,
         checkin_opt_in:fields.get('checkin_opt_in')==='on',
       }),
       loadRoutines()
     ]);
     if(!Array.isArray(plan.proposed_steps)||!plan.approval_required)throw new Error('The plan was not ready for approval.');
     state.preview=plan;state.createdRoutineId=null;
     $('studio-plan-edit-title').value=plan.goal_title||goal;
     $('studio-plan-edit-result').value=plan.description||'';
     $('studio-plan-steps').value=plan.proposed_steps.join('\n');
     say('studio-plan-measurement','Measurement approach: '+(plan.measurement_suggestion||'Verify the actual result.'));
     say('studio-plan-method','Plan logic: '+(plan.generation_method||'Explainable planning suggestions.'));
     say('studio-plan-checkin-guidance',plan.checkin_context?.used?
          'Optional Check-In context: '+(plan.checkin_context.guidance||'Member-entered values are available.'):
          'Daily Check-In is separate and was not used to generate this proposal.');
     const suggested=plan.new_routine_proposal||{};
     $('studio-plan-routine-name').value=suggested.name||'';
     $('studio-plan-routine-steps').value=(suggested.steps||[]).join('\n');
     say('studio-plan-review-notes',(plan.review_notes||[]).join(' ')||
           'Review every milestone, check its feasibility, and decide which routines to link.');
     renderRoutineOptions();
     $('studio-plan-preview').hidden=false;
     $('studio-plan-preview').scrollIntoView({block:'start',behavior:'smooth'});
   }catch(error){say('studio-plan-status',error.message||'Unable to generate the plan.');}
   finally{state.busy=false;disabled('studio-plan-generate',false);}
 }
 function selectedRoutines(){
   return [...$('studio-plan-matches').querySelectorAll('input[type="checkbox"]:checked')].map(x=>x.value);
 }
 async function createRoutine(){
   if(state.busy||!state.preview)return;
   if(state.createdRoutineId){
     say('studio-plan-routine-status','A supporting routine was already created for this plan.');return;
   }
   const name=$('studio-plan-routine-name').value.trim();
   const steps=$('studio-plan-routine-steps').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
   if(!name||name.length>120||steps.length===0||steps.some(x=>x.length>240)){
     say('studio-plan-routine-status','Enter a routine name and one or more actions, each under 240 characters.');return;
   }
   const already=state.routines.find(r=>String(r.name||'').toLowerCase()===name.toLowerCase());
   if(already){
     const match=[...$('studio-plan-matches').querySelectorAll('input')].find(x=>x.value===String(already.id));
     if(match)match.checked=true;
     state.createdRoutineId=String(already.id);
     disabled('studio-plan-create-routine',true);
     say('studio-plan-routine-status','An existing routine with this name was selected. No duplicate was created.');
     return;
   }
   state.busy=true;disabled('studio-plan-create-routine',true);
   say('studio-plan-routine-status','');
   try{
     const before=new Set(state.routines.map(r=>String(r.id)));
     const response=await request('/api/private-dashboard/routines','POST',{name,steps});
     if(response.saved!==true)throw new Error('Routine creation was not confirmed.');
     await loadRoutines();
     const created=state.routines.filter(x=>!before.has(String(x.id))&&x.name===name);
     if(created.length===1){
       state.createdRoutineId=String(created[0].id);
       renderRoutineOptions();
       const checkbox=[...$('studio-plan-matches').querySelectorAll('input')].find(x=>x.value===state.createdRoutineId);
       if(checkbox)checkbox.checked=true;
       say('studio-plan-routine-status','Routine created in Daily Routines and selected to support this goal.');
     }else{
       say('studio-plan-routine-status','Routine created. Verify it in Daily Routines before linking it to this goal.');
     }
   }catch(error){say('studio-plan-routine-status',error.message||'Unable to create the routine.');disabled('studio-plan-create-routine',false);}
   finally{state.busy=false;}
 }
 async function saveGoal(){
   if(state.busy||!state.preview)return;
   const title=$('studio-plan-edit-title').value.trim();
   const description=$('studio-plan-edit-result').value.trim();
   const steps=$('studio-plan-steps').value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
   if(!title||title.length>260||steps.length<1||steps.some(x=>x.length>260)){
     say('studio-plan-status','Enter a goal title and valid milestones, one per line (260 characters maximum).');return;
   }
   const notes=state.preview.review_notes||[];
   if(notes.some(x=>x.includes('past'))){
     say('studio-plan-status','Change the past target date and generate an updated plan before saving.');return;
   }
   state.busy=true;disabled('studio-plan-save',true);say('studio-plan-status','');
   try{
     const unique=[...new Set(selectedRoutines())];
     const result=await request('/api/goal-tracker','POST',{
       title,category:state.preview.goal_category||'',
       description:description||title,
       goal_type:'milestone',status:'active',steps,
       target_date:state.preview.target_date||null,
       linked_routine_ids:unique,weekly_target_days:4
     });
     if(!result.id)throw new Error('Goal save was not confirmed.');
     say('studio-plan-status','Goal and milestones saved. Opening your goal portfolio.');
     window.dispatchEvent(new Event('aneira:goals-refresh'));
     window.location.reload();
   }catch(error){say('studio-plan-status',error.message||'Unable to save the goal.');}
   finally{state.busy=false;disabled('studio-plan-save',false);}
 }
 function install(){
   for(const id of ['studio-goals-plan','studio-plan-from-strategy']){
     const element=$(id);if(element)element.addEventListener('click',open);
   }
   $('studio-planner-close').addEventListener('click',close);
   $('studio-planner-form').addEventListener('submit',preview);
   $('studio-plan-create-routine').addEventListener('click',createRoutine);
   $('studio-plan-save').addEventListener('click',saveGoal);
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',install,{once:true});else install();
})();