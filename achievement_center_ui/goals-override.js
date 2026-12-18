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
 if(!confirm('Delete this goal and its goal-specific records? Independent routines and check-ins will be retained.'))return;
 const status=document.getElementById('goals-status');
 try{
  const r=await fetch('/api/achievement/goals/'+encodeURIComponent(id),{method:'DELETE',credentials:'same-origin',cache:'no-store'});
  if(r.status===401){go('/login');return;}
  if(!r.ok){let j={};try{j=await r.json();}catch(_){}throw Error(typeof j.detail==='string'?j.detail:'Unable to delete goal.');}
  const tab=new URLSearchParams(location.search).get('tab')||'active';switchGoalTab(tab);
 }catch(e){status.hidden=false;status.textContent=e.message;}
}
