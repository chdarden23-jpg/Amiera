'use strict';
(() => {
 const base='/achievement-center', api='/api/achievement', $=id=>document.getElementById(id);
 const parts=location.pathname.slice(base.length).split('/').filter(Boolean).map(decodeURIComponent);
 const root=$('page-content'), status=$('page-status');
 const today=()=>{const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');};
 const uid=()=>crypto.randomUUID?crypto.randomUUID():String(Date.now())+'-'+Math.random().toString(36).slice(2);
 const esc=encodeURIComponent;
 function node(tag,text,attrs={}){const n=document.createElement(tag);if(text!==undefined&&text!==null)n.textContent=String(text);for(const [k,v] of Object.entries(attrs)){if(v!==null&&v!==undefined)n.setAttribute(k,String(v));}return n;}
 function append(parent,...children){parent.append(...children.filter(Boolean));return parent;}
 const p=(text,cls)=>node('p',text,cls?{class:cls}:{});
 const h=(text,level=2)=>node('h'+level,text);
 const a=(text,href)=>node('a',text,{href});
 const line=()=>node('section',null,{class:'line'});
 const actions=()=>node('div',null,{class:'actions'});
 const btn=(text,fn,primary=false)=>{const b=node('button',text,{type:'button',class:primary?'primary':'secondary'});b.addEventListener('click',()=>run(b,fn));return b;};
 const textbtn=(text,fn)=>{const b=btn(text,fn);b.className='text-action';return b;};
 function show(text){status.textContent=text||'';}
 async function run(button,fn){if(button.disabled)return;button.disabled=true;show('');try{await fn();}catch(e){show(e.message||'Unable to complete this request.');}finally{button.disabled=false;}}
 async function req(path,method='GET',body){const r=await fetch(path,{method,credentials:'same-origin',cache:'no-store',headers:body===undefined?{}:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});if(r.status===401){location.assign('/login');throw new Error('Sign in required.');}let data={};try{data=await r.json();}catch(_){}if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:'Request failed ('+r.status+').');return data;}
 const read=(path)=>req(api+path);
 const send=(path,data={},method='POST')=>req(api+path,method,data);
 function title(t){$('page-title').textContent=t;document.title=t+' | ANEIRA';root.replaceChildren();$('destination').hidden=false;}
 function field(form,label,type='text',value='',required=false){const id='f-'+uid(), l=node('label',label,{for:id});const input=node(type==='textarea'?'textarea':'input',null,{id,type:type==='textarea'?null:type});input.value=value??'';input.required=required;append(form,l,input);return input;}
 function select(form,label,options,value=''){const id='s-'+uid();const n=node('select',null,{id});for(const [key,name] of options)n.append(node('option',name,{value:key}));n.value=value;append(form,node('label',label,{for:id}),n);return n;}
 function checkbox(form,label,checked=false){const n=node('input',null,{type:'checkbox'});n.checked=checked;const l=node('label',null,{class:'check'});append(l,n,node('span',label));form.append(l);return n;}
 function form(parent,label,fn){const f=node('form');const b=node('button',label,{type:'submit',class:'primary'});f.addEventListener('submit',e=>{e.preventDefault();run(b,fn);});parent.append(f);return {f,b,finish:()=>f.append(b)};}
 function list(items){const ul=node('ul');for(const item of items||[])ul.append(node('li',item));return ul;}
 function meter(value){if(value===null||value===undefined||!Number.isFinite(Number(value)))return p('No verified measurement yet.','muted');const v=Math.min(100,Math.max(0,Number(value)));const bar=node('div',null,{class:'progress-bar',role:'progressbar','aria-valuemin':0,'aria-valuemax':100,'aria-valuenow':Math.round(v)});bar.append(node('span',null,{style:'width:'+v+'%'}));return bar;}
 function section(parent,name){const s=line();append(s,h(name));parent.append(s);return s;}
 const goalLink=(r)=>a(r.title,base+'/goals/'+esc(r.goal_id));
 const currentDraft={id:null,version:null,plan:null};
 async function home(){
  document.body.classList.add('ac-home-v2');$('home').hidden=false;
  $('home-goal').addEventListener('submit',e=>{e.preventDefault();const v=$('home-input').value.trim();if(!v)return;sessionStorage.setItem('aneira-achievement-intake',v);location.assign(base+'/create-goal');});
  try{const w=await read('/workspace?local_date='+today());$('current-goal').textContent=w.current_goal?.title||'No active goal yet';$('next-milestone').textContent=w.next_milestone?.title||'Your next milestone will appear here.';}catch(e){$('current-goal').textContent='Unable to load your workspace.';$('next-milestone').textContent='Open Goals & Milestones to try again.';}
 }
 function showPlan(container,draft){
  currentDraft.id=draft.draft_id;currentDraft.version=draft.version;currentDraft.plan=draft.response;
  if(draft.approved_goal_id){sessionStorage.removeItem("aneira-achievement-draft");location.assign(base+"/goals/"+esc(draft.approved_goal_id));return;}
  try{sessionStorage.setItem("aneira-achievement-draft",draft.draft_id);}catch(_){}
  const r=draft.response;container.replaceChildren();
  if(r.status==='questions'){
   append(container,h('Develop your plan'),p('Answer the questions ANEIRA needs to make your strategy specific to your achievement.'));
   const f=form(container,'Continue developing my plan',async()=>{const answers={};for(const [id,input] of fields)if(input.value.trim())answers[id]=input.value.trim();show('Developing your plan…');const x=await send('/goals/draft/'+esc(currentDraft.id)+'/respond',{version:currentDraft.version,answers});show('');showPlan(container,x);});
   const fields=r.questions.map(q=>[q.id,field(f.f,q.text,'textarea','',true)]);f.finish();return;
  }
  append(container,h(r.goal_title),p(r.success_criteria),p(r.target_date?'Target date: '+r.target_date:'Target date not set'),h('Your strategy'),p(r.strategy));
  for(const m of r.milestones){const s=section(container,m.title);append(s,p(m.due_date?'Due '+m.due_date:'No deadline set','muted'));if(m.completion_criteria)append(s,p(m.completion_criteria));for(const act of m.actions){append(s,p(act.title+(act.estimated_minutes?' · Estimated '+act.estimated_minutes+' minutes':'')));if(act.variants?.length)append(s,list(act.variants.map(v=>v.title+' · '+v.estimated_minutes+' min')));}}
  const metric=section(container,'How you will measure achievement');for(const m of r.measurements)append(metric,p(m.name+' — '+m.kind+(m.baseline!==null?' · Baseline '+m.baseline:'')+(m.target!==null?' · Target '+m.target+' '+m.unit:'')));
  for(const [key,label] of [['constraints','Constraints'],['resources','Resources'],['barriers','Potential barriers'],['contingencies','Alternative strategies']]){if(r[key]?.length)append(section(container,label),list(r[key]));}
  const revise=form(container,'Revise this strategy',async()=>{show('Revising your proposal…');const x=await send('/goals/draft/'+esc(currentDraft.id)+'/revise',{version:currentDraft.version,revision:revision.value.trim()});show('');showPlan(container,x);});const revision=field(revise.f,'What would you like to change?','textarea','',true);revise.finish();
  const approve=form(container,'Approve my achievement plan',async()=>{const result=await send('/goals/draft/'+esc(currentDraft.id)+'/approve',{version:currentDraft.version,existing_routine_ids:links.filter(x=>x[1].checked).map(x=>x[0]),new_routine_indices:created.filter(x=>x[1].checked).map(x=>x[0])});if(!result.goal_id)throw new Error('Goal approval was not confirmed.');try{sessionStorage.removeItem('aneira-achievement-draft');}catch(_){}location.assign(base+'/goals/'+esc(result.goal_id));});
  append(approve.f,h('Supporting routines'),p('Approved actions and selected supporting routines appear in Daily Check-Off. Uncheck a routine only if you do not want to create it.','muted'));const links=[];const created=[];
  (async()=>{try{const x=await read('/routines');const names=new Map(x.routines.map(r=>[r.key,r.data.name]));for(const id of r.existing_routine_ids||[])links.push([id,checkbox(approve.f,'Link '+(names.get(id)||id),true)]);}catch(e){show(e.message);}})();
  for(const [i,routine] of (r.new_routines||[]).entries()){created.push([i,checkbox(approve.f,'Create '+routine.name+' in Daily Check-Off',true)]);approve.f.append(list(routine.steps));}
  approve.finish();
 }
 async function createGoal(){
  title('Create My Goal');let initial='';try{initial=sessionStorage.getItem('aneira-achievement-intake')||'';}catch(_){}
  const planContainer=node('div');
  const f=form(root,'Develop my strategy',async()=>{show('Developing your personalized plan…');try{sessionStorage.setItem('aneira-achievement-intake',goal.value.trim());}catch(_){}const x=await send('/goals/draft',{goal:goal.value.trim(),local_date:today(),checkin_opt_in:opt.checked});try{sessionStorage.removeItem('aneira-achievement-intake');}catch(_){}show('');showPlan(planContainer,x);});
  const goal=field(f.f,'What would you like to achieve?','textarea',initial,true);const opt=checkbox(f.f,'Allow ANEIRA to use relevant Daily Check-In information for this goal');f.finish();root.append(planContainer);
  try{const draftId=sessionStorage.getItem('aneira-achievement-draft');if(!initial&&draftId){const previous=await read('/goals/draft/'+esc(draftId));showPlan(planContainer,previous);}}catch(_){}
  const d=node('details');append(d,node('summary','Create a goal manually'));root.append(d);
  const mf=form(d,'Save my goal',async()=>{const steps=milestones.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);if(!steps.length)throw new Error('Enter at least one milestone.');const x=await req('/api/goal-tracker','POST',{title:mt.value.trim(),description:desc.value.trim(),goal_type:'milestone',status:'active',steps,target_date:date.value||null});if(!x.id)throw new Error('Goal was not saved.');location.assign(base+'/goals/'+esc(x.id));});
  const mt=field(mf.f,'Goal title','text',initial,true),desc=field(mf.f,'Success criteria','textarea','',true),date=field(mf.f,'Target date','date'),milestones=field(mf.f,'Milestones — one per line','textarea','',true);mf.finish();
 }

 function currentGoalMode(){document.body.classList.add('ac-current-goals');}
 function goalView(gid,view){return base+'/goals/'+esc(gid)+'?view='+esc(view);}
 function goalStatus(r){return String(r.status||'active').replace(/^./,x=>x.toUpperCase());}
 function targetLabel(raw){if(!raw)return '';const d=new Date(raw+'T12:00:00');return Number.isNaN(d.valueOf())?raw:d.toLocaleDateString(undefined,{month:'long',year:'numeric'});}
 function currentHeader(){
  const nav=node('header',null,{class:'cg-header'});
  const brand=a('',base);brand.className='cg-brand';
  append(brand,node('strong','ANEIRA®'),node('span','ACHIEVEMENT CENTER'));
  const ac=a('Achievement Center',base);const home=a('Home','/dashboard/');
  append(nav,brand,ac,home);$('destination').prepend(nav);
 }
 function followup(r){return r.status==='active'&&((r.recommendations||[]).some(x=>x.kind==='follow_up')||(r.milestones||[]).some(x=>x.overdue&&!x.done));}
 function goalMetric(r){const metrics=r.metrics||[];return metrics.find(m=>m.id===r.goal?.aai?.primary_metric_id&&m.progress?.display_percent!=null)||metrics.find(m=>m.progress?.display_percent!=null);}
 function moneyOrUnit(value,unit){const n=Number(value);if(value===null||value===undefined||!Number.isFinite(n))return String(value??'');if(/^(usd|\$|dollars?)$/i.test(unit||''))return n.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2});return n.toLocaleString(undefined,{maximumFractionDigits:4})+(unit?' '+unit:'');}
 async function currentGoals(){
  currentGoalMode();title('My Current Goals');if(!$('destination').querySelector('.cg-header'))currentHeader();
  const create=a('Create New Goal',base+'/create-goal');create.className='cg-create';root.append(create);
  const tabs=node('div',null,{class:'cg-tabs',role:'group','aria-label':'Filter goals'}), area=node('div',null,{class:'cg-list'});
  append(root,tabs,area);const data=await read('/goals?local_date='+today());
  let selected='active', expanded=null;const filters=[['active','Active'],['followup','Needs Follow-Up'],['completed','Completed']];
  function render(){
   tabs.replaceChildren();area.replaceChildren();
   for(const [key,label] of filters){const b=node('button',label,{type:'button','aria-pressed':String(selected===key)});b.addEventListener('click',()=>{selected=key;expanded=null;render();});tabs.append(b);}
   const rows=(data.goals||[]).filter(r=>selected==='followup'?followup(r):r.status===selected);
   if(!rows.length){area.append(p('No goals in this view.','cg-empty'));return;}
   if(!rows.some(r=>r.goal_id===expanded))expanded=rows[0].goal_id;
   for(const r of rows){
    const gid=r.goal_id, open=expanded===gid, card=node('article',null,{class:'cg-card'+(open?' cg-expanded':'')});
    const head=node('div',null,{class:'cg-card-head'}), text=node('div'), target=targetLabel(r.goal?.target_date);
    append(text,h(r.title),p(goalStatus(r)+(target?' · Target: '+target:''),'cg-meta'));head.append(text);
    if(!open){const toggle=node('button','View Goal',{type:'button',class:'cg-expand','aria-expanded':'false'});toggle.addEventListener('click',()=>{expanded=gid;render();area.querySelector('.cg-expanded')?.scrollIntoView({block:'nearest'});});head.append(toggle);}
    card.append(head);area.append(card);if(!open)continue;
    const metric=goalMetric(r), percent=metric?metric.progress.display_percent:r.execution_percent;
    if(percent!==null&&percent!==undefined&&Number.isFinite(Number(percent))){const v=Math.max(0,Math.min(100,Number(percent)));const track=node('div',null,{class:'cg-progress',role:'progressbar','aria-label':metric?'Measured goal outcome':'Milestone execution','aria-valuemin':0,'aria-valuemax':100,'aria-valuenow':Math.round(v)});append(track,node('span',null,{class:'cg-progress-fill',style:'width:'+v+'%'}),node('strong',Math.round(v)+'%',{class:'cg-percent'}));card.append(track);}
    const summary=node('div',null,{class:'cg-summary'});if(metric&&metric.current!=null&&metric.target!=null)summary.append(p(moneyOrUnit(metric.current,metric.unit)+' of '+moneyOrUnit(metric.target,metric.unit)));else summary.append(p(percent==null?'Progress not yet measured':(metric?'Measured outcome':'Milestone execution')));summary.append(p(r.milestones_completed+' of '+r.milestones_total+' milestones complete'));card.append(summary);
    const next=r.eligible_actions?.[0]?.title||r.next_milestone?.title||(r.status==='completed'?'Goal completed.':r.milestones_total>0&&r.milestones_completed===r.milestones_total?'Review your achievement and confirm completion.':'No next action recorded.');
    const nextLine=p('', 'cg-next');append(nextLine,node('strong','Next action: '),node('span',next));card.append(nextLine);
    const controls=node('div',null,{class:'cg-controls'});
    const links=[['View / Update Milestones',goalView(gid,'milestones')],['View / Reassess Strategy',base+'/strategy/'+esc(gid)],['View Overview',goalView(gid,'overview')],['View / Manage Routines',goalView(gid,'routines')],['Add / View Notes',goalView(gid,'notes')],['Daily Check-Off Steps',goalView(gid,'daily')]];
    for(const [label,href] of links){const link=a(label,href);link.className='cg-control';controls.append(link);}card.append(controls);
    const manage=node('div',null,{class:'cg-manage'});
    if(r.status!=='completed'){append(manage,a('Edit Goal',goalView(gid,'edit')),a('Complete Goal',goalView(gid,'complete')));}
    const del=textbtn('Delete Goal',async()=>{if(!confirm('Delete this goal and its goal-specific records? Independent routines and check-ins will be retained.'))return;await req(api+'/goals/'+esc(gid),'DELETE');await currentGoals();});manage.append(del);card.append(manage);
   }
  }render();
 }
 function overviewValue(container,label,value){if(value===null||value===undefined||value==='')return;append(container,h(label,3),Array.isArray(value)?list(value.map(x=>typeof x==='string'?x:JSON.stringify(x))):p(typeof value==='boolean'?(value?'Yes':'No'):value));}
 async function goalReport(gid,view){
  const r=await read('/goals/'+esc(gid)+'?local_date='+today());const g=r.goal;
  title(view==='overview'?'Goal Overview':view==='notes'?'Goal Notes':'Daily Check-Off Steps');append(root,a('Back to My Current Goals',base+'/goals?status=active'),h(r.title));
  if(view==='notes'){
   const notes=section(root,'Saved notes');for(const n of g.member_notes||[]){append(notes,p(new Date(n.created_at*1000).toLocaleString(),'muted'),p(n.text));}if(!(g.member_notes||[]).length)notes.append(p('No notes yet.'));
   const f=form(root,'Save note',async()=>{await send('/goals/'+esc(gid)+'/notes',{text:note.value.trim()});await goalReport(gid,view);});const note=field(f.f,'New note','textarea','',true);note.maxLength=4000;f.finish();return;
  }
  if(view==='daily'){
   const daily=await read('/daily-checkoff?local_date='+today());const group=daily.goals.find(x=>x.goal_id===gid);const items=group?.actions||[];
   if(!items.length)root.append(p('No eligible actions are scheduled for today.'));
   for(const act of items){const s=section(root,act.title);append(s,p(act.milestone||''),meter(act.progress));if(act.eligible)append(s,btn('Complete action',async()=>{await send('/daily-checkoff/'+esc(act.id),{progress:100,local_date:today(),request_id:uid()});await goalReport(gid,view);},true));else s.append(p(act.completed?'Completed':'Not currently eligible'));}
   append(root,a('Open Daily Check-Off','/daily-routines'));return;
  }
  const extra=await read('/goals/'+esc(gid)+'/overview');const initial=section(root,'Original goal and intake');
  overviewValue(initial,'Created',g.created_at?new Date(g.created_at*1000).toLocaleDateString():null);overviewValue(initial,'Original goal',extra.original_goal||g.title);overviewValue(initial,'Success criteria',g.description);overviewValue(initial,'Target date',g.target_date);overviewValue(initial,'Status',goalStatus(r));
  if(extra.answers?.length){const s=section(root,'Questions and answers');for(const entry of extra.answers){const i=entry.indexOf('\nMember answer: ');if(i<0){s.append(p(entry));continue;}append(s,h(entry.slice(0,i),3),p(entry.slice(i+'\nMember answer: '.length)));}}else initial.append(p('No saved intake questions for this goal.','muted'));
  const plan=g.achievement_plan||{};const planSection=section(root,'Approved strategy');
  for(const [key,label] of [['strategy','Strategy'],['constraints','Constraints'],['resources','Resources'],['barriers','Potential barriers'],['contingencies','Alternative strategies'],['checkin_opt_in','Daily Check-In authorization']])overviewValue(planSection,label,plan[key]);
  const progressSection=section(root,'Milestones and progress');append(progressSection,p(r.milestones_completed+' of '+r.milestones_total+' milestones complete'),meter(r.execution_percent));
  for(const m of r.milestones||[]){append(progressSection,h(m.title,3),p((m.done?'Completed':'In progress')+(m.due_date?' · '+m.due_date:'')),m.completion_criteria?p(m.completion_criteria):null);for(const a of m.actions||[])append(progressSection,p(a.title+' · '+(a.done?'Completed':(a.progress||0)+'%')));}
  const rs=section(root,'Linked routines and daily check-off steps');for(const rr of extra.routines||[]){append(rs,h(rr.name,3),list(rr.steps||[]));}if(!extra.routines?.length)rs.append(p('No linked routines.'));for(const m of r.milestones||[])for(const a of m.actions||[])append(rs,p(a.title+' · '+(a.done?'Completed':'Not completed')));
  const updates=section(root,'Updates and notes');for(const item of extra.updates||[]){append(updates,p(item.date||'','muted'),p(item.text));}for(const n of g.member_notes||[])append(updates,p(new Date(n.created_at*1000).toLocaleString(),'muted'),p(n.text));if(!extra.updates?.length&&!g.member_notes?.length)updates.append(p('No recorded updates or notes.'));
 }

 async function goals(){
  if(new URLSearchParams(location.search).get('status')==='active')return currentGoals();
  const currentOnly=new URLSearchParams(location.search).get('status')==='active';title(currentOnly?'My Current Goals':'Goals & Milestones');append(root,p('Your achievement portfolio.'),a('Create a goal',base+'/create-goal'));
  const x=await read('/goals?local_date='+today());const filter=node('select');for(const key of ['all','active','paused','someday','archived','completed'])filter.append(node('option',key==='all'?'All goals':key,{value:key}));filter.value=currentOnly?'active':'all';root.append(filter);const area=node('div');root.append(area);
  const render=()=>{area.replaceChildren();const rows=x.goals.filter(g=>filter.value==='all'||g.status===filter.value);if(!rows.length)area.append(p('No goals in this view.'));for(const r of rows){const s=line();append(s,h(r.title),p(r.status+' · '+r.milestones_completed+' of '+r.milestones_total+' milestones complete'),r.next_milestone?p('Next: '+r.next_milestone.title):null,goalLink(r));area.append(s);}};filter.addEventListener('change',render);render();
 }
 async function goalWorkspace(gid){
  const view=new URLSearchParams(location.search).get('view');if(['overview','notes','daily'].includes(view))return goalReport(gid,view);
  const r=await read('/goals/'+esc(gid)+'?local_date='+today());title(r.title);const g=r.goal;
  append(root,p(g.description),p('Status: '+r.status+(g.target_date?' · Target '+g.target_date:'')),p('Milestones '+r.milestones_completed+' / '+r.milestones_total),meter(r.execution_percent));
  const nav=actions();append(nav,a('Review my strategy',base+'/strategy/'+esc(gid)),a('View measured progress',base+'/progress/'+esc(gid)));root.append(nav);
  if(g.achievement_plan?.strategy)append(section(root,'Approved strategy'),p(g.achievement_plan.strategy));
  const ms=section(root,'Milestones & implementation');ms.id='goal-milestones';
  for(const m of r.milestones){const item=line();append(item,h(m.title,3),p((m.done?'Completed':m.blocked?'Waiting for prerequisites':m.overdue?'Overdue':'In progress')+(m.due_date?' · '+m.due_date:'')),meter(m.execution_percent),a('Open milestone',base+'/goals/'+esc(gid)+'/milestones/'+esc(m.id)));ms.append(item);}
  if(r.status!=='completed'){
   const mform=form(ms,'Add milestone',async()=>{await send('/goals/'+esc(gid)+'/milestones',{title:mt.value.trim(),due_date:md.value||null,depends_on:[]});await goalWorkspace(gid);});const mt=field(mform.f,'New milestone','text','',true),md=field(mform.f,'Deadline','date');mform.finish();
   const ed=node('details');ed.id='goal-edit';if(view==='edit')ed.open=true;append(ed,node('summary','Edit goal and priorities'));root.append(ed);
   const f=form(ed,'Save changes',async()=>{await send('/goals/'+esc(gid),{title:et.value.trim(),description:edesc.value.trim(),target_date:dt.value||null,priority:Number(pr.value),checkin_opt_in:opt.checked},'PATCH');await goalWorkspace(gid);});const et=field(f.f,'Goal title','text',g.title,true),edesc=field(f.f,'Success criteria','textarea',g.description,true),dt=field(f.f,'Target date','date',g.target_date),pr=select(f.f,'Priority',[['1','1 — Low'],['2','2'],['3','3'],['4','4'],['5','5 — Highest']],String(g.priority||3)),opt=checkbox(f.f,'Use authorized Daily Check-In context',!!g.achievement_plan?.checkin_opt_in);f.finish();
  }
  const routines=section(root,'Supporting routines');routines.id='goal-routines';for(const rr of r.linked_routines){const row=actions();const execution=(r.routine_execution_today||[]).find(x=>x.id===rr.id);append(row,p(rr.name+(execution?' · Today: '+execution.completed_today+' of '+execution.total_steps+' steps':'')),btn('Unlink',async()=>{await send('/goals/'+esc(gid)+'/routines/unlink',{routine_id:rr.id});await goalWorkspace(gid);}));routines.append(row);}
  const all=await read('/routines');const linked=new Set(r.linked_routines.map(x=>x.id));const available=all.routines.filter(x=>!linked.has(x.key));if(available.length){const f=form(routines,'Link existing routine',async()=>{await send('/goals/'+esc(gid)+'/routines/link',{routine_id:pick.value});await goalWorkspace(gid);});const pick=select(f.f,'Routine',available.map(x=>[x.key,x.data.name]),available[0].key);f.finish();}
  append(routines,a('Create a supporting routine',base+'/routines/create?goal='+esc(gid)),a('Open Daily Check-Off','/daily-routines'),p('Daily Check-Off records goal action progress and routine execution directly here.','muted'));
  if(r.status!=='completed'){const lifecycle=section(root,'Manage goal');lifecycle.id='goal-complete';const row=actions();append(row,btn(r.status==='paused'?'Resume goal':'Pause goal',async()=>{await send('/goals/'+esc(gid)+(r.status==='paused'?'/resume':'/pause'));await goalWorkspace(gid);}),btn('Archive goal',async()=>{await send('/goals/'+esc(gid),{status:'archived'},'PATCH');await goals();}));lifecycle.append(row);const f=form(lifecycle,'Confirm achievement',async()=>{await send('/goals/'+esc(gid)+'/complete',{verification:proof.value.trim()});location.assign(base+'/achievements');});const proof=field(f.f,'Evidence of the achieved outcome','textarea','',true);f.finish();}
  append(root,textbtn('Delete goal',async()=>{if(!confirm('Delete this goal and its goal-specific records? Existing independent routines and check-ins will be retained.'))return;await req(api+'/goals/'+esc(gid),'DELETE');location.assign(base+'/goals');}));
  if(['milestones','routines','edit','complete'].includes(view))requestAnimationFrame(()=>document.getElementById('goal-'+view)?.scrollIntoView({block:'start'}));
 }
 async function milestone(gid,mid){
  const r=await read('/goals/'+esc(gid));const m=r.milestones.find(x=>x.id===mid);if(!m)throw new Error('Milestone not found.');title(m.title);append(root,a('Back to '+r.title,base+'/goals/'+esc(gid)),p(m.done?'Completed':m.blocked?'Waiting for prerequisites':'In progress'),meter(m.execution_percent));
  if(m.completion_criteria)root.append(p(m.completion_criteria));
  for(const act of m.actions||[]){const s=section(root,act.title);append(s,p(act.done?'Completed':act.eligible?'Available':'Waiting for prerequisites'),meter(act.progress||0));if(act.estimated_minutes)append(s,p('Estimated '+act.estimated_minutes+' minutes','muted'));if(act.variants?.length)append(s,list(act.variants.map(v=>v.title+' · '+v.estimated_minutes+' minutes')));
   if(!act.done&&!m.done){const row=actions();if(act.eligible)append(row,btn('Complete action',async()=>{await send('/actions/'+esc(act.id)+'/complete',{request_id:uid()});await milestone(gid,mid);},true));append(row,textbtn('Delete action',async()=>{if(confirm('Delete this unstarted action?')){await req(api+'/actions/'+esc(act.id),'DELETE');await milestone(gid,mid);}}));s.append(row);const f=form(s,'Record progress',async()=>{await send('/actions/'+esc(act.id),{progress:Number(percent.value),request_id:uid(),note:note.value},'PATCH');await milestone(gid,mid);});const percent=field(f.f,'Actual action progress (%)','number',act.progress||0,true);percent.min=0;percent.max=100;percent.step=1;const note=field(f.f,'Optional execution note','textarea');f.finish();
    const d=node('details');append(d,node('summary','Edit action'));s.append(d);const e=form(d,'Save action',async()=>{await send('/actions/'+esc(act.id),{title:name.value.trim(),estimated_minutes:minutes.value?Number(minutes.value):null},'PATCH');await milestone(gid,mid);});const name=field(e.f,'Action title','text',act.title,true),minutes=field(e.f,'Estimated minutes','number',act.estimated_minutes||'');minutes.min=1;minutes.max=1440;e.finish();}
  }
  if(!m.done){const f=form(section(root,'Add implementation action'),'Add action',async()=>{await send('/milestones/'+esc(mid)+'/actions',{title:at.value.trim(),estimated_minutes:minutes.value?Number(minutes.value):null,depends_on:[]});await milestone(gid,mid);});const at=field(f.f,'Action','text','',true),minutes=field(f.f,'Estimated minutes','number');minutes.min=1;minutes.max=1440;f.finish();
   const e=form(section(root,'Edit milestone'),'Save milestone',async()=>{await send('/milestones/'+esc(mid),{title:mt.value.trim(),due_date:md.value||null},'PATCH');await milestone(gid,mid);});const mt=field(e.f,'Milestone title','text',m.title,true),md=field(e.f,'Deadline','date',m.due_date);e.finish();
   const c=form(section(root,'Verify milestone completion'),'Complete milestone',async()=>{await send('/milestones/'+esc(mid),{done:true,verification:evidence.value.trim()},'PATCH');await milestone(gid,mid);});const evidence=field(c.f,'Completion evidence','textarea','',true);c.finish();
   append(root,textbtn('Delete milestone',async()=>{if(confirm('Delete this unstarted milestone?')){await req(api+'/milestones/'+esc(mid),'DELETE');location.assign(base+'/goals/'+esc(gid));}}));}
 }
 async function strategy(gid){
  title('Strategy Center');const x=gid?await read('/strategy/'+esc(gid)):await read('/strategy?local_date='+today());const rows=gid?[x]:x.goals;
  for(const r of rows){const s=section(root,r.title);if(!gid)s.append(a('Open goal strategy',base+'/strategy/'+esc(r.goal_id)));if(r.goal.achievement_plan?.strategy)append(s,p(r.goal.achievement_plan.strategy));for(const n of r.recommendations||[])append(s,p(n.title||n.message||n.kind||'Recommendation'),n.reason?p(n.reason,'muted'):null);}
  if(!gid){const cap=form(root,'Evaluate my available time',async()=>{const z=await read('/strategy?local_date='+today()+'&available_minutes='+Number(minutes.value));output.replaceChildren(h('Suggested actions'),...z.capacity_allocation.actions.map(y=>p(y.title+' · '+y.duration_minutes+' min')),p('Allocated '+z.capacity_allocation.allocated_minutes+' minutes.'));});const minutes=field(cap.f,'Available time (minutes)','number','',true);minutes.min=0;minutes.max=1440;cap.finish();const output=node('div');root.append(output);}
  const consultResult=node('div');const c=form(root,'Ask ANEIRA',async()=>{show('Analyzing your strategy…');const reply=await send('/strategy/consult',{goal_id:gid||null,question:q.value.trim()});show('');consultResult.replaceChildren(h('Strategic guidance'),p(reply.answer));});const q=field(c.f,'What would you like to work through?','textarea','',true);c.finish();root.append(consultResult);
  if(gid){const proposalArea=section(root,'Strategic reassessment');const f=form(proposalArea,'Develop a revised strategy',async()=>{show('Developing alternatives…');const r=await send('/strategy/reassess',{goal_id:gid,question:change.value.trim()});show('');renderProposal(proposalArea,r,gid);});const change=field(f.f,'What has changed or become difficult?','textarea','',true);f.finish();for(const proposal of x.strategic_proposals||[])if(proposal.status==='proposed')renderProposal(proposalArea,proposal,gid);
   const barrierArea=section(root,'Barriers & solutions');for(const b of x.barriers||[]){append(barrierArea,p(b.note||b.code));if(!b.resolved_at){const f=form(barrierArea,'Record resolution',async()=>{await send('/barriers/'+esc(b.id)+'/resolve',{resolution:res.value.trim()});await strategy(gid);});const res=field(f.f,'How was this barrier resolved?','textarea','',true);f.finish();}else append(barrierArea,p('Resolved: '+b.resolution,'muted'));}
   const barrierForm=form(barrierArea,'Report barrier',async()=>{await send('/barriers',{goal_id:gid,code:code.value,note:note.value.trim(),local_date:today()});await strategy(gid);});const code=select(barrierForm.f,'Barrier type',['time','schedule','clarity','energy','resources','access','dependency','changed_plan','other'].map(x=>[x,x]),'other'),note=field(barrierForm.f,'What is blocking your progress?','textarea','',true);barrierForm.finish();
  }
 }
 function renderProposal(parent,r,gid){const s=line();append(s,h('Proposed change',3),p(r.explanation));for(const [key,value] of Object.entries(r.changes||{}))append(s,p(key.replaceAll('_',' ')+': '+(typeof value==='object'?JSON.stringify(value):String(value))));const row=actions();append(row,btn('Approve changes',async()=>{await send('/recommendations/'+esc(r.id)+'/approve');await strategy(gid);},true),btn('Reject changes',async()=>{await send('/recommendations/'+esc(r.id)+'/reject');await strategy(gid);}));s.append(row);parent.append(s);}
 async function routines(create){
  title(create?'Create Routine':'My Routines');
  if(!create){append(root,a('Create routine',base+'/routines/create'),p('Your existing Daily Routines and Check-Offs remain the execution workspace.'));const r=await read('/routines');for(const x of r.routines){const s=section(root,x.data.name);append(s,list(x.data.steps.map(y=>y.text)),a('Manage in Daily Routines', '/daily-routines'));}return;}
  const gid=new URLSearchParams(location.search).get('goal');
  const pr=await read('/routines/presets');const f=form(root,'Save my routine',async()=>{const steps=acts.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);if(!steps.length)throw new Error('Enter at least one routine step.');const x=await req('/api/private-dashboard/routines','POST',{name:name.value.trim(),steps});if(!x.saved||!x.id)throw new Error('Routine creation was not confirmed.');if(gid)await send('/goals/'+esc(gid)+'/routines/link',{routine_id:x.id});location.assign(base+'/routines');});const preset=select(f.f,'Customize an existing preset',[['','Create from scratch'],...pr.presets.map((x,i)=>[String(i),x.name])]);const name=field(f.f,'Routine name','text','',true),acts=field(f.f,'Routine steps — one per line','textarea','',true);preset.addEventListener('change',()=>{if(preset.value!==''){const x=pr.presets[Number(preset.value)];name.value=x.name;acts.value=x.steps.join('\n');}});f.finish();
  const area=section(root,'Develop a routine with ANEIRA');const aform=form(area,'Suggest routine',async()=>{show('Developing your routine…');const x=await send('/routines/suggest',{goal_id:gid||null,intention:intention.value.trim()});show('');result.replaceChildren(h(x.name),p(x.reason),list(x.steps),btn('Approve routine',async()=>{await send('/routines/approve',{proposal_id:x.id});location.assign(base+'/routines');},true));});const intention=field(aform.f,'What should this routine help you accomplish?','textarea','',true);aform.finish();const result=node('div');area.append(result);
 }
 async function progress(gid){
  title('Progress & Achievements');const x=gid?await read('/progress/'+esc(gid)+'?local_date='+today()):await read('/progress?local_date='+today());const rows=gid?[x]:x.goals;const nav=actions();append(nav,a('Achievement history',base+'/achievements'),a('Strategic reviews',base+'/reviews'));root.append(nav);
  for(const r of rows){const s=section(root,r.title);append(s,p('Milestones: '+r.milestones_completed+' of '+r.milestones_total),meter(r.execution_percent),p('Recorded routine steps: '+r.routine_steps_completed),p('Execution and actual outcome are measured separately.','muted'));if(!gid)append(s,a('View goal measurements',base+'/progress/'+esc(r.goal_id)));
   for(const m of r.metrics){const d=line();append(d,h(m.name,3),p('Current: '+(m.current===null||m.current===undefined?'Not recorded':m.current+' '+m.unit)+(m.target!==null?' · Target '+m.target+' '+m.unit:'')),meter(m.progress?.display_percent));if(m.remaining!==null)append(d,p('Remaining: '+m.remaining+' '+m.unit));if(m.required_weekly_rate!==null)append(d,p('Required weekly rate: '+Number(m.required_weekly_rate).toFixed(2)+' '+m.unit));if(m.forecast?.projected_date)append(d,p('Estimated completion: '+m.forecast.projected_date));if(gid&&r.status!=='completed'&&m.id!=='primary'){const f=form(d,'Record measured result',async()=>{await send('/measurements',{goal_id:r.goal_id,metric_id:m.id,value:val.value,local_date:when.value,request_id:uid(),note:note.value});await progress(gid);});const val=field(f.f,'Actual observed value','number','',true);val.step='any';const when=field(f.f,'Date','date',today(),true),note=field(f.f,'Evidence or note','textarea');f.finish();const q=form(d,'Calculate alternative timeline',async()=>{const x=await send('/forecast/'+esc(r.goal_id)+'/scenario',{metric_id:m.id,deadline:deadline.value,weekly_capacity:capacity.value});projection.textContent=x.status==='calculated'?'Required per week: '+x.required_weekly_rate+' · Feasibility gap: '+x.feasibility_gap+(x.projected_completion?' · Estimated completion: '+x.projected_completion:''):'Record actual outcomes before calculating a scenario.';});const deadline=field(q.f,'Alternative deadline','date','',true),capacity=field(q.f,'Available progress per week','number','',true);capacity.min=0;capacity.step='any';q.finish();const projection=p('');d.append(projection);}s.append(d);}
  }
 }
 async function history(){title('Achievement History');const r=await read('/history');if(!r.achievements.length)root.append(p('Verified achievements will appear here.'));for(const g of r.achievements){const s=section(root,g.title);append(s,p(new Date(g.completed_at*1000).toLocaleDateString()),p(g.verification),g.strategy?p(g.strategy):null);for(const m of g.metrics||[])append(s,p(m.name+': '+(m.current??'Not recorded')+' '+m.unit));}}
 async function reviews(){title('Strategic Reviews');const f=form(root,'Generate review',async()=>{await send('/reviews/generate',{start:start.value,end:end.value});await reviews();});const d=new Date();d.setDate(d.getDate()-6);const start=field(f.f,'Start date','date',[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-'),true),end=field(f.f,'End date','date',today(),true);f.finish();const r=await read('/reviews');for(const review of r.reviews){const s=section(root,review.start+' — '+review.end);for(const g of review.goals){append(s,h(g.title,3),p('Recorded routine execution days: '+g.routine_execution_days.length),p('Milestones completed: '+g.milestones_completed));for(const m of g.metrics)append(s,p(m.name+' · '+m.observations.length+' recorded observations'));for(const rec of g.recommendations||[])append(s,p(rec.title||rec.kind||'Strategic recommendation'));}}}
 async function init(){if(!parts.length)return home();$('destination').hidden=false;try{if(parts[0]==='create-goal')return await createGoal();if(parts[0]==='goals')return parts[3]?await milestone(parts[1],parts[3]):parts[1]?await goalWorkspace(parts[1]):await goals();if(parts[0]==='strategy')return await strategy(parts[1]);if(parts[0]==='routines')return await routines(parts[1]==='create');if(parts[0]==='progress')return await progress(parts[1]);if(parts[0]==='achievements')return await history();if(parts[0]==='reviews')return await reviews();title('Achievement Center');show('This page does not exist.');}catch(e){show(e.message||'Unable to open this workspace.');}}
 init();
})();