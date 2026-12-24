'use strict';
const goalBase='/achievement-center';
const goalId=button=>button.closest('[data-goal-id]').dataset.goalId;
const goalUrl=(id,view)=>goalBase+'/goals/'+encodeURIComponent(id)+'?view='+encodeURIComponent(view);
const go=url=>location.assign(url);
function openCreateGoalModal(){go(goalBase+'/create-goal');}
function switchGoalTab(tab){if(!['active','follow_up','completed'].includes(tab))return;go(goalBase+'/goals?status=active&tab='+encodeURIComponent(tab));}
function openMilestones(id){go(goalUrl(id,'milestones'));}
function openStrategy(id){go(goalBase+'/strategy/'+encodeURIComponent(id));}
function openOverview(id){go(goalUrl(id,'overview'));}
function openRoutines(id){go(goalUrl(id,'routines'));}
function openNotes(id){go(goalUrl(id,'notes'));}
function openCheckOffSteps(id){go(goalUrl(id,'daily'));}
function editGoal(id){go(goalUrl(id,'edit'));}
function completeGoal(id){go(goalUrl(id,'complete'));}
async function deleteGoal(id){
 const status=document.getElementById('goals-status');
 try{
  const path='/api/achievement/goals/'+encodeURIComponent(id);
  const preview=await fetch(path,{credentials:'same-origin',cache:'no-store'});
  if(preview.status===401){go('/login');return;}
  if(!preview.ok)throw Error('Unable to load linked routines. No changes were made.');
  const report=await preview.json();
  const routines=report.linked_routines||[];const removable=routines.filter(r=>r.shared_goal_count===1);const shared=routines.length-removable.length;
if(!confirm('Delete this goal and its goal-specific records?'+(shared?' Routines shared with another goal will be kept.':'')))return;
const params=new URLSearchParams();
if(removable.length&&confirm('Also delete these routines from Daily Check-Off?\n\n'+removable.map(r=>r.name||'Linked routine').join('\n')+'\n\nOK: delete goal and listed routines. Cancel: delete goal only.'))for(const routine of removable)params.append('delete_routine_ids',routine.id);
const query=params.toString()?'?'+params.toString():'';
  const r=await fetch(path+query,{method:'DELETE',credentials:'same-origin',cache:'no-store'});
  if(r.status===401){go('/login');return;}
  if(!r.ok){let j={};try{j=await r.json();}catch(_){}throw Error(typeof j.detail==='string'?j.detail:'Unable to delete goal.');}
  const tab=new URLSearchParams(location.search).get('tab')||'active';switchGoalTab(tab);
 }catch(e){status.hidden=false;status.textContent=e.message;}
}
