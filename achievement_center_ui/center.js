'use strict';
(() => {
 const base='/achievement-center', api='/api/achievement', $=id=>document.getElementById(id);
 const parts=location.pathname.slice(base.length).split('/').filter(Boolean).map(decodeURIComponent);
 const root=$('page-content'), status=$('page-status'), deck=$('ac-screen-nav');
 const isCurrent=parts[0]==='goals'&&!parts[1]&&new URLSearchParams(location.search).get('status')==='active';
 const engine=parts.length>0&&!isCurrent;
 if(engine)document.body.classList.add('ac-engine');
 let panels=[],tracked=new Set(),activePanel=0,lastTitle='',preferredPanel=null;
 function activatePanel(i,focus=false){
   if(!panels.length)return;
   activePanel=Math.max(0,Math.min(panels.length-1,i));
   const visible=new Set(panels[activePanel].items);
   for(const el of tracked)el.toggleAttribute('data-ac-off',!visible.has(el));
   $('ac-screen-select').value=String(activePanel);
   $('ac-screen-back').disabled=activePanel===0;$('ac-screen-next').disabled=activePanel===panels.length-1;
   $('ac-screen-count').textContent=(activePanel+1)+' of '+panels.length;
   root.scrollTop=0;
   if(focus)root.focus({preventScroll:true});
 }
 function panelLabel(el){return el.dataset.screenLabel||el.querySelector('h2,h3,summary,button[type=submit]')?.textContent||'';}
 function refreshDeck(){
   if(!engine||!deck)return;
   if(root.dataset.machine==='single'){deck.hidden=true;return;}
   const previous=panels[activePanel],prior=previous?.label;panels=[];tracked=new Set();
   const standalone=el=>el.matches('section,form,details,[data-screen-label]');
   function add(label,items){if(items.length)panels.push({label:label||$('page-title').textContent||'Workspace',items:[...new Set(items)]});}
   function split(parent,parents=[],label=''){
     const children=[...parent.children];
     let plain=[],persistent=[];
     if(parent!==root){for(const child of children){if(child.matches('h2,h3,h4'))persistent.push(child);else break;}}
     const context=[...parents,...persistent];
     const flush=()=>{if(plain.length){add(panelLabel(plain[0])||label,[...context,...plain]);plain=[];}};
     for(const el of children){
       if(persistent.includes(el))continue;
       if(el.dataset.screenLabel&&!el.children.length&&!el.textContent.trim())continue;
       tracked.add(el);
       if(standalone(el)){
         flush();
         const name=panelLabel(el)||label;
         const nested=el.matches('section')&&[...el.children].some(standalone);
         if(nested)split(el,[...context,el],name);
         else add(parent!==root&&label&&label!==name?label+' — '+name:name,[...context,el]);
       }else plain.push(el);
     }
     flush();
     if(parent!==root&&!children.some(el=>!persistent.includes(el)))add(label,context);
   }
   split(root);
   // Previously paged nodes may have been replaced; clear stale flags on all current
   // descendants that are no longer part of the active pagination inventory.
   for(const el of root.querySelectorAll('[data-ac-off]'))if(!tracked.has(el))el.removeAttribute('data-ac-off');
   if(!panels.length){deck.hidden=true;return;}
   const picker=$('ac-screen-select');picker.replaceChildren(...panels.map((g,i)=>node('option',g.label,{value:i})));
   const preferred=preferredPanel;preferredPanel=null;
   let index=preferred?panels.findIndex(g=>typeof preferred==='string'?g.items.some(el=>el.id===preferred)||g.label===preferred:g.items.includes(preferred)):-1;
   if(index<0&&previous)index=panels.findIndex(g=>g.label===prior&&g.items.some(el=>previous.items.includes(el)));if(index<0&&prior)index=panels.findIndex(g=>g.label===prior);
   if(index<0)index=Math.min(activePanel,panels.length-1);
   deck.hidden=panels.length<2;
   activatePanel(index);
 }
 function choosePanel(id){preferredPanel=id;refreshDeck();}
 if(engine&&deck){$('ac-screen-back').addEventListener('click',()=>activatePanel(activePanel-1,true));$('ac-screen-next').addEventListener('click',()=>activatePanel(activePanel+1,true));$('ac-screen-select').addEventListener('change',e=>activatePanel(Number(e.target.value),true));}
 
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
 async function run(button,fn){if(button.disabled)return;button.disabled=true;show('');if(engine)document.body.dataset.acBusy='true';try{await fn();}catch(e){show(e.message||'Unable to complete this request.');}finally{button.disabled=false;delete document.body.dataset.acBusy;refreshDeck();}}
 async function req(path,method='GET',body){const r=await fetch(path,{method,credentials:'same-origin',cache:'no-store',headers:body===undefined?{}:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});if(r.status===401){location.assign('/login');throw new Error('Sign in required.');}let data={};try{data=await r.json();}catch(_){}if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:'Request failed ('+r.status+').');return data;}
 const read=(path)=>req(api+path);
 const send=(path,data={},method='POST')=>req(api+path,method,data);
 function title(t){if(t!==lastTitle){panels=[];activePanel=0;lastTitle=t;}delete root.dataset.machine;$('page-title').textContent=t;document.title=t+' | ANEIRA';root.replaceChildren();$('destination').hidden=false;}
 function field(form,label,type='text',value='',required=false){const id='f-'+uid(), l=node('label',label,{for:id});const input=node(type==='textarea'?'textarea':'input',null,{id,type:type==='textarea'?null:type});input.value=value??'';input.required=required;append(form,l,input);return input;}
 function select(form,label,options,value=''){const id='s-'+uid();const n=node('select',null,{id});for(const [key,name] of options)n.append(node('option',name,{value:key}));n.value=value;append(form,node('label',label,{for:id}),n);return n;}
 function checkbox(form,label,checked=false){const n=node('input',null,{type:'checkbox'});n.checked=checked;const l=node('label',null,{class:'check'});append(l,n,node('span',label));form.append(l);return n;}
 function form(parent,label,fn){const f=node('form',null,{'data-screen-label':label});const b=node('button',label,{type:'submit',class:'primary'});f.addEventListener('submit',e=>{e.preventDefault();run(b,fn);});parent.append(f);return {f,b,finish:()=>f.append(b)};}
 function list(items){const ul=node('ul');for(const item of items||[])ul.append(node('li',item));return ul;}
 function meter(value){if(value===null||value===undefined||!Number.isFinite(Number(value)))return p('No verified measurement yet.','muted');const v=Math.min(100,Math.max(0,Number(value)));const bar=node('div',null,{class:'progress-bar',role:'progressbar','aria-valuemin':0,'aria-valuemax':100,'aria-valuenow':Math.round(v)});bar.append(node('span',null,{style:'width:'+v+'%'}));return bar;}
 function section(parent,name){const s=line();s.dataset.screenLabel=name;append(s,h(name));parent.append(s);return s;}
 const goalLink=(r)=>a(r.title,base+'/goals/'+esc(r.goal_id));
 const currentDraft={id:null,version:null,plan:null};
 async function home(){
  document.body.classList.add('ac-home-v2');$('home').hidden=false;
  $('home-goal').addEventListener('submit',e=>{e.preventDefault();const v=$('home-input').value.trim();if(!v)return;sessionStorage.setItem('aneira-achievement-intake',v);location.assign(base+'/create-goal');});
  try{const w=await read('/workspace?local_date='+today());$('current-goal').textContent=w.current_goal?.title||'No active goal yet';$('next-milestone').textContent=w.next_milestone?.title||'Your next milestone will appear here.';}catch(e){$('current-goal').textContent='Unable to load your workspace.';$('next-milestone').textContent='Open Goals & Milestones to try again.';}
 }
 function machineCard(name){const s=section(root,name);s.classList.add('ac-machine-card');return s;}
 function singleScreen(t){title(t);root.dataset.machine='single';deck.hidden=true;root.scrollTop=0;}
 function renderEvidence(parent,report,draft=null){
  if(!report&&!draft)return;report=report||{};
  const research=report.public_research||{},analysis=report.native_analysis||{};
  if(draft||(research.sources||[]).length||research.status==='no_evidence'||(analysis.results||[]).length||(analysis.held||[]).length||(report.target_requirements||[]).length){
   const card=section(parent,'Research & evidence');card.classList.add('ac-machine-card');
   if(research.status&&research.status!=='not_requested')card.append(p(research.status==='leads_retrieved'?'Public research leads — review the original sources before relying on a fact.':'No public source records were retrieved.'));
   for(const x of research.sources||[]){const detail=node('details');append(detail,node('summary','['+x.id+'] '+x.title),p(x.kind),p(x.text),p('Retrieved '+x.retrieved_at+(x.published?' · Published '+x.published:''),'muted'));try{const u=new URL(x.url);if(u.protocol==='https:')append(detail,a('Open original source',u.href));}catch(_){}card.append(detail);}
   if(research.status!=='not_requested')for(const x of research.limitations||[])card.append(p(x,'muted'));
   for(const x of report.target_requirements||[])card.append(p('Required daily pace: '+x.daily_rate_if_incremental_or_zero_baseline+' '+x.unit),p(x.condition,'muted'));
   for(const x of analysis.results||[]){const detail=node('details');append(detail,node('summary',x.label+' ('+x.method+')'),p(x.basis));const result=x.result||{};if(x.method==='S07'&&result.pooled){const r=result.pooled.purchase_rate;append(detail,p('Observed purchase rate: '+(r.rate==null?'Not measured':(r.rate*100).toFixed(2)+'%')),p('Recorded exposure: '+result.pooled.exposed+' · buyers: '+result.pooled.buyers));if(r.interval)detail.append(p('95% interval: '+r.interval.map(v=>(v*100).toFixed(2)+'%').join(' to ')));}else if(x.method==='S17')detail.append(p('Posterior mean: '+(result.posterior_mean*100).toFixed(2)+'%'));else if(x.method==='S09')detail.append(p('Concentration index (supplied firms): '+Number(result.hhi).toFixed(1)));else if(x.method==='S10')detail.append(p('Highest modeled revenue among supplied prices: '+Number(result.max_revenue.revenue).toFixed(2)+' at price '+result.max_revenue.price));detail.append(p(JSON.stringify(result),'muted'));card.append(detail);}
   for(const x of analysis.held||[])card.append(p(x.method+': '+x.reason,'muted'));
   if(draft){const f=form(card,'Research and refine strategy',async()=>{show('Researching public evidence and reviewing your strategy…');const next=await send('/goals/draft/'+esc(draft.draft_id)+'/research',{version:draft.version,public_research_topic:topic.value.trim()});show('');showPlan(root,next);});const topic=field(f.f,'Public research topic — no personal or confidential details','text',(draft.response.research_topics||[])[0]||'',true);topic.maxLength=240;f.finish();}
  }
 }
 function showPlan(container,draft){
  currentDraft.id=draft.draft_id;currentDraft.version=draft.version;currentDraft.plan=draft.response;
  if(draft.approved_goal_id){try{sessionStorage.removeItem('aneira-achievement-draft');}catch(_){}location.assign(base+'/goals/'+esc(draft.approved_goal_id));return;}
  try{sessionStorage.setItem('aneira-achievement-draft',draft.draft_id);}catch(_){}
  const r=draft.response;
  if(r.status==='questions'){
   const answers=Object.create(null);const questions=r.questions||[];let index=0;
   if(!questions.length){show('The planning response contained no questions.');return;}
   function renderQuestion(){
    singleScreen('Develop Your Plan');
    const card=machineCard('Question '+(index+1)+' of '+questions.length);const q=questions[index];
    const progress=meter(100*(index+1)/questions.length);card.append(progress);
    let researchTopic=null,researchConsent=null;
    const f=form(card,index===questions.length-1?'Continue developing my plan':'Next question',async()=>{
      answers[q.id]=input.value.trim();if(!answers[q.id]){input.setCustomValidity('Please answer this question.');input.reportValidity();input.setCustomValidity('');return;}
      if(index<questions.length-1){index++;renderQuestion();return;}
      show('Developing and reviewing your personalized plan…');
      const back=card.querySelector('button.secondary');if(back)back.disabled=true;
      try{const result=await send('/goals/draft/'+esc(currentDraft.id)+'/respond',{version:currentDraft.version,answers:{...answers},public_research_topic:researchConsent?.checked?(researchTopic?.value.trim()||''):''});show('');showPlan(root,result);}
      catch(error){f.b.textContent='Retry developing my plan';throw error;}finally{if(back)back.disabled=false;}
    });
    const input=field(f.f,q.text,'textarea',answers[q.id]||'',true);input.classList.add('ac-question-input');input.maxLength=4000;if(index===questions.length-1){const opt=node('details');append(opt,node('summary','Add public research (optional)'),p('Research only public topics. Do not include personal or confidential information.','muted'));if(r.research_topics?.length)opt.open=true;researchTopic=field(opt,'Public research topic','text',r.research_topics?.[0]||'');researchTopic.maxLength=240;researchConsent=checkbox(opt,'Use this topic for public research');f.f.append(opt);}f.finish();
    if(index>0)card.append(btn('Previous question',()=>{answers[q.id]=input.value;index--;renderQuestion();}));
   }
   renderQuestion();return;
  }
  title('Your Achievement Plan');panels=[];activePanel=0;
  const summary=machineCard('Goal & strategy');append(summary,h(r.goal_title,3),p(r.success_criteria),p(r.target_date?'Target date: '+r.target_date:'Target date not set'),h('Your strategy',3),p(r.strategy));
  for(const [i,m] of r.milestones.entries()){const s=machineCard('Milestone '+(i+1)+': '+m.title);append(s,p(m.due_date?'Due '+m.due_date:'No deadline set','muted'));if(m.completion_criteria)append(s,p(m.completion_criteria));for(const act of m.actions){append(s,p(act.title+(act.estimated_minutes?' · Estimated '+act.estimated_minutes+' minutes':'')));if(act.variants?.length)append(s,list(act.variants.map(v=>v.title+' · '+v.estimated_minutes+' min')));}}
  renderEvidence(root,r.evidence_report,draft);
  const metric=machineCard('How you will measure achievement');for(const m of r.measurements)append(metric,p(m.name+' — '+m.kind+(m.baseline!==null?' · Baseline '+m.baseline:'')+(m.target!==null?' · Target '+m.target+' '+m.unit:'')));
  for(const [key,label] of [['constraints','Constraints'],['resources','Resources'],['barriers','Potential barriers'],['contingencies','Alternative strategies']]){if(r[key]?.length)append(machineCard(label),list(r[key]));}
  const revisionCard=machineCard('Revise your strategy');
  const revise=form(revisionCard,'Revise this strategy',async()=>{show('Revising your proposal…');const x=await send('/goals/draft/'+esc(currentDraft.id)+'/revise',{version:currentDraft.version,revision:revision.value.trim()});show('');showPlan(root,x);});const revision=field(revise.f,'What would you like to change?','textarea','',true);revision.maxLength=4000;revise.finish();
  const approvalCard=machineCard('Supporting routines & approval');const links=[],created=[];
  const approve=form(approvalCard,'Approve my achievement plan',async()=>{show('Saving your approved achievement plan…');const result=await send('/goals/draft/'+esc(currentDraft.id)+'/approve',{version:currentDraft.version,existing_routine_ids:links.filter(x=>x[1].checked).map(x=>x[0]),new_routine_indices:created.filter(x=>x[1].checked).map(x=>x[0])});if(!result.goal_id)throw new Error('Goal approval was not confirmed.');try{sessionStorage.removeItem('aneira-achievement-draft');}catch(_){}location.assign(base+'/goals/'+esc(result.goal_id));});
  append(approve.f,p('Approved actions and selected supporting routines appear in Daily Check-Off. Uncheck a routine if you do not want to link or create it.','muted'));
  const existing=node('div');approve.f.append(existing);
  for(const [i,routine] of (r.new_routines||[]).entries()){const detail=node('details');append(detail,node('summary','Routine steps: '+routine.name),list(routine.steps));created.push([i,checkbox(approve.f,'Create '+routine.name+' in Daily Check-Off',true)]);approve.f.append(detail);}
  approve.finish();
  async function loadExisting(){if(!(r.existing_routine_ids||[]).length)return;approve.b.disabled=true;existing.replaceChildren(p('Loading your existing routines…'));try{const x=await read('/routines');if(!approvalCard.isConnected)return;const names=new Map(x.routines.map(r=>[r.key,r.data.name]));existing.replaceChildren();links.length=0;for(const id of r.existing_routine_ids)links.push([id,checkbox(existing,'Link '+(names.get(id)||id),true)]);approve.b.disabled=false;}catch(e){if(!approvalCard.isConnected)return;existing.replaceChildren(p(e.message||'Could not load routines.'),btn('Retry loading routines',loadExisting));}}
  loadExisting();refreshDeck();activatePanel(0);
 }
 async function createGoal(){
  title('Create My Goal');let initial='';try{initial=sessionStorage.getItem('aneira-achievement-intake')||'';}catch(_){}
  try{const draftId=sessionStorage.getItem('aneira-achievement-draft');if(!initial&&draftId){const previous=await read('/goals/draft/'+esc(draftId));showPlan(root,previous);return;}}catch(e){show(e.message||'Unable to restore draft.');}
  function manual(){
   singleScreen('Create a Goal Manually');const card=machineCard('Goal details');
   const mf=form(card,'Save my goal',async()=>{const steps=milestones.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);if(!steps.length)throw new Error('Enter at least one milestone.');const x=await req('/api/goal-tracker','POST',{title:mt.value.trim(),description:desc.value.trim(),goal_type:'milestone',status:'active',steps,target_date:date.value||null});if(!x.id)throw new Error('Goal was not saved.');location.assign(base+'/goals/'+esc(x.id));});
   const mt=field(mf.f,'Goal title','text',initial,true),desc=field(mf.f,'Success criteria','textarea','',true),date=field(mf.f,'Target date','date'),milestones=field(mf.f,'Milestones — one per line','textarea','',true);mf.finish();card.append(btn('Back to guided planning',intake));
  }
  function intake(){singleScreen('Create My Goal');const card=machineCard('Your goal');
   const f=form(card,'Develop my strategy',async()=>{show('Developing your personalized plan…');try{sessionStorage.setItem('aneira-achievement-intake',goal.value.trim());}catch(_){}let inputs={};if(typed.value.trim()){try{inputs=JSON.parse(typed.value);if(!inputs||Array.isArray(inputs)||typeof inputs!=='object')throw Error();}catch(_){throw Error('Measured data must be a JSON object, or leave it empty.');}}const x=await send('/goals/draft',{goal:goal.value.trim(),local_date:today(),checkin_opt_in:opt.checked,public_research_topic:topic.value.trim(),analytical_inputs:inputs});try{sessionStorage.removeItem('aneira-achievement-intake');}catch(_){}show('');showPlan(root,x);});
   const goal=field(f.f,'What would you like to achieve?','textarea',initial,true);goal.maxLength=1200;goal.classList.add('ac-question-input');const opt=checkbox(f.f,'Allow ANEIRA to use relevant Daily Check-In information for this goal');const research=node('details');append(research,node('summary','Research public information (optional)'),p('Enter a public topic only, without personal or confidential details. ANEIRA will look for source-linked information relevant to this goal.','muted'));const topic=field(research,'Public research topic','text');topic.maxLength=240;const advanced=node('details');append(advanced,node('summary','Advanced measured data (optional)'),p('Use real observed values only, e.g. {"S07":{"cohorts":[{"exposed":100,"intent":30,"buyers":12}]}}. Additional methods: S08 causal scenarios, S09 comparable firms, S10 price observations, S12 cash flow, S17 explicit priors/counts, S22 forecasts, S23 opportunities and S24 option comparisons.','muted'));const typed=field(advanced,'Structured observations','textarea');typed.maxLength=10000;research.append(advanced);f.f.append(research);f.finish();card.append(btn('Create a goal manually',()=>{initial=goal.value;manual();}));
  }
  intake();
 }

 function goalStatus(r){return String(r.status||'active').replace(/^./,x=>x.toUpperCase());}
 async function deleteGoal(gid,after){if(!confirm('Delete this goal and its goal-specific records? Existing independent routines and check-ins will be retained.'))return;await req(api+'/goals/'+esc(gid),'DELETE');await after();}
 async function currentGoals(){
  title('My Current Goals');return window.AneiraLockedGoals({base,root,status,read,today,esc,run,deleteGoal});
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
  const plan=g.achievement_plan||{};renderEvidence(root,plan.evidence_report);const planSection=section(root,'Approved strategy');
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
  const nav=actions();append(nav,a('Review my strategy',base+'/strategy/'+esc(gid)),a('Reassess My Goal',base+'/strategy/'+esc(gid)+'?view=reassess'),a('View measured progress',base+'/progress/'+esc(gid)),a('View Overview',base+'/goals/'+esc(gid)+'?view=overview'),a('Add / View Notes',base+'/goals/'+esc(gid)+'?view=notes'),a('Daily Check-Off Steps',base+'/goals/'+esc(gid)+'?view=daily'));root.append(nav);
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
  append(root,textbtn('Delete goal',()=>deleteGoal(gid,()=>location.assign(base+'/goals?status=active'))));
  if(['milestones','routines','edit','complete'].includes(view))choosePanel('goal-'+view);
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
  for(const r of rows){const s=section(root,r.title);if(!gid)s.append(a('Open goal strategy',base+'/strategy/'+esc(r.goal_id)));else if(r.status!=='completed')s.append(a('Reassess My Goal',base+'/strategy/'+esc(r.goal_id)+'?view=reassess'));if(r.goal.achievement_plan?.strategy)append(s,p(r.goal.achievement_plan.strategy));for(const n of r.recommendations||[])append(s,p(n.title||n.message||n.text||n.kind||'Recommendation'),n.reason?p(n.reason,'muted'):null);}
  if(!gid){const cap=form(root,'Evaluate my available time',async()=>{const z=await read('/strategy?local_date='+today()+'&available_minutes='+Number(minutes.value));output.replaceChildren(h('Suggested actions'),...z.capacity_allocation.actions.map(y=>p(y.title+' · '+y.duration_minutes+' min')),p('Allocated '+z.capacity_allocation.allocated_minutes+' minutes.'));choosePanel(output);});const minutes=field(cap.f,'Available time (minutes)','number','',true);minutes.min=0;minutes.max=1440;cap.finish();const output=node('section',null,{class:'line','data-screen-label':'Suggested actions'});root.append(output);}
  const consultResult=node('section',null,{class:'line','data-screen-label':'Strategic guidance'});const c=form(root,'Ask ANEIRA',async()=>{show('Analyzing your strategy…');const reply=await send('/strategy/consult',{goal_id:gid||null,question:q.value.trim()});show('');consultResult.replaceChildren(h('Strategic guidance'),p(reply.answer));choosePanel(consultResult);});const q=field(c.f,'What would you like to work through?','textarea','',true);c.finish();root.append(consultResult);
  if(gid){const proposalArea=section(root,'Reassess My Goal');proposalArea.id='strategy-reassess';const f=form(proposalArea,'Develop a revised strategy',async()=>{show('Developing alternatives…');const r=await send('/strategy/reassess',{goal_id:gid,question:change.value.trim()});show('');const proposal=renderProposal(proposalArea,r,gid);choosePanel(proposal);});const change=field(f.f,'What has changed or become difficult?','textarea','',true);f.finish();for(const proposal of x.strategic_proposals||[])if(proposal.status==='proposed')renderProposal(proposalArea,proposal,gid);
   const barrierArea=section(root,'Barriers & solutions');for(const b of x.barriers||[]){append(barrierArea,p(b.note||b.code));if(!b.resolved_at){const f=form(barrierArea,'Record resolution',async()=>{await send('/barriers/'+esc(b.id)+'/resolve',{resolution:res.value.trim()});await strategy(gid);});const res=field(f.f,'How was this barrier resolved?','textarea','',true);f.finish();}else append(barrierArea,p('Resolved: '+b.resolution,'muted'));}
   const barrierForm=form(barrierArea,'Report barrier',async()=>{await send('/barriers',{goal_id:gid,code:code.value,note:note.value.trim(),local_date:today()});await strategy(gid);});const code=select(barrierForm.f,'Barrier type',['time','schedule','clarity','energy','resources','access','dependency','changed_plan','other'].map(x=>[x,x]),'other'),note=field(barrierForm.f,'What is blocking your progress?','textarea','',true);barrierForm.finish();
   if(new URLSearchParams(location.search).get('view')==='reassess')choosePanel('strategy-reassess');
  }
 }
 function renderProposal(parent,r,gid){const s=line();s.dataset.screenLabel='Proposed strategic change';s.classList.add('ac-proposal-result');append(s,h('Proposed change',3),p(r.explanation));for(const [key,value] of Object.entries(r.changes||{})){const change=node('div',null,{class:'ac-change'});append(change,h(key.replaceAll('_',' '),4),Array.isArray(value)?list(value.map(v=>typeof v==='object'?(v.title||JSON.stringify(v))+(v.estimated_minutes?' · '+v.estimated_minutes+' min':''):String(v))):p(value===null?'Not set':String(value)));s.append(change);}const row=actions();append(row,btn('Approve changes',async()=>{await send('/recommendations/'+esc(r.id)+'/approve');await strategy(gid);},true),btn('Reject changes',async()=>{await send('/recommendations/'+esc(r.id)+'/reject');await strategy(gid);}));s.append(row);parent.append(s);return s;}
 async function routines(create){
  title(create?'Create Routine':'My Routines');
  if(!create){append(root,a('Create routine',base+'/routines/create'),p('Your existing Daily Routines and Check-Offs remain the execution workspace.'));const r=await read('/routines');for(const x of r.routines){const s=section(root,x.data.name);append(s,list(x.data.steps.map(y=>y.text)),a('Manage in Daily Routines', '/daily-routines'));}return;}
  const gid=new URLSearchParams(location.search).get('goal');
  const pr=await read('/routines/presets');const f=form(root,'Save my routine',async()=>{const steps=acts.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);if(!steps.length)throw new Error('Enter at least one routine step.');const x=await req('/api/private-dashboard/routines','POST',{name:name.value.trim(),steps});if(!x.saved||!x.id)throw new Error('Routine creation was not confirmed.');if(gid)await send('/goals/'+esc(gid)+'/routines/link',{routine_id:x.id});location.assign(base+'/routines');});const preset=select(f.f,'Customize an existing preset',[['','Create from scratch'],...pr.presets.map((x,i)=>[String(i),x.name])]);const name=field(f.f,'Routine name','text','',true),acts=field(f.f,'Routine steps — one per line','textarea','',true);preset.addEventListener('change',()=>{if(preset.value!==''){const x=pr.presets[Number(preset.value)];name.value=x.name;acts.value=x.steps.join('\n');}});f.finish();
  const area=section(root,'Develop a routine with ANEIRA');const aform=form(area,'Suggest routine',async()=>{show('Developing your routine…');const x=await send('/routines/suggest',{goal_id:gid||null,intention:intention.value.trim()});show('');result.replaceChildren(h(x.name),p(x.reason),list(x.steps),btn('Approve routine',async()=>{await send('/routines/approve',{proposal_id:x.id});location.assign(base+'/routines');},true));choosePanel(result);});const intention=field(aform.f,'What should this routine help you accomplish?','textarea','',true);aform.finish();const result=node('section',null,{class:'line','data-screen-label':'Proposed routine'});area.append(result);
 }
 async function progress(gid){
  title('Progress & Achievements');const x=gid?await read('/progress/'+esc(gid)+'?local_date='+today()):await read('/progress?local_date='+today());const rows=gid?[x]:x.goals;const nav=actions();append(nav,a('Achievement history',base+'/achievements'),a('Strategic reviews',base+'/reviews'));root.append(nav);
  for(const r of rows){const s=section(root,r.title);append(s,p('Milestones: '+r.milestones_completed+' of '+r.milestones_total),meter(r.execution_percent),p('Recorded routine steps: '+r.routine_steps_completed),p('Execution and actual outcome are measured separately.','muted'));if(!gid)append(s,a('View goal measurements',base+'/progress/'+esc(r.goal_id)));
   for(const m of r.metrics){const d=line();append(d,h(m.name,3),p('Current: '+(m.current===null||m.current===undefined?'Not recorded':m.current+' '+m.unit)+(m.target!==null?' · Target '+m.target+' '+m.unit:'')),meter(m.progress?.display_percent));if(m.remaining!==null)append(d,p('Remaining: '+m.remaining+' '+m.unit));if(m.required_weekly_rate!==null)append(d,p('Required weekly rate: '+Number(m.required_weekly_rate).toFixed(2)+' '+m.unit));if(m.forecast?.projected_date)append(d,p('Estimated completion: '+m.forecast.projected_date));if(gid&&r.status!=='completed'&&m.id!=='primary'){const f=form(d,'Record measured result',async()=>{await send('/measurements',{goal_id:r.goal_id,metric_id:m.id,value:val.value,local_date:when.value,request_id:uid(),note:note.value});await progress(gid);});const val=field(f.f,'Actual observed value','number','',true);val.step='any';const when=field(f.f,'Date','date',today(),true),note=field(f.f,'Evidence or note','textarea');f.finish();const q=form(d,'Calculate alternative timeline',async()=>{const x=await send('/forecast/'+esc(r.goal_id)+'/scenario',{metric_id:m.id,deadline:deadline.value,weekly_capacity:capacity.value});projection.textContent=x.status==='calculated'?'Required per week: '+x.required_weekly_rate+' · Feasibility gap: '+x.feasibility_gap+(x.projected_completion?' · Estimated completion: '+x.projected_completion:''):'Record actual outcomes before calculating a scenario.';});const deadline=field(q.f,'Alternative deadline','date','',true),capacity=field(q.f,'Available progress per week','number','',true);capacity.min=0;capacity.step='any';q.finish();const projection=p('');d.append(projection);}s.append(d);}
  }
 }
 async function history(){title('Achievement History');const r=await read('/history');if(!r.achievements.length)root.append(p('Verified achievements will appear here.'));for(const g of r.achievements){const s=section(root,g.title);append(s,p(new Date(g.completed_at*1000).toLocaleDateString()),p(g.verification),g.strategy?p(g.strategy):null);for(const m of g.metrics||[])append(s,p(m.name+': '+(m.current??'Not recorded')+' '+m.unit));}}
 async function reviews(){title('Strategic Reviews');const f=form(root,'Generate review',async()=>{await send('/reviews/generate',{start:start.value,end:end.value});await reviews();});const d=new Date();d.setDate(d.getDate()-6);const start=field(f.f,'Start date','date',[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-'),true),end=field(f.f,'End date','date',today(),true);f.finish();const r=await read('/reviews');for(const review of r.reviews){const s=section(root,review.start+' — '+review.end);for(const g of review.goals){append(s,h(g.title,3),p('Recorded routine execution days: '+g.routine_execution_days.length),p('Milestones completed: '+g.milestones_completed));for(const m of g.metrics)append(s,p(m.name+' · '+m.observations.length+' recorded observations'));for(const rec of g.recommendations||[])append(s,p(rec.title||rec.kind||'Strategic recommendation'));}}}
 async function init(){if(!parts.length)return home();$('destination').hidden=false;if(engine){show('Opening your workspace…');document.body.dataset.acBusy='true';}try{if(parts[0]==='create-goal')return await createGoal();if(parts[0]==='goals')return parts[3]?await milestone(parts[1],parts[3]):parts[1]?await goalWorkspace(parts[1]):await goals();if(parts[0]==='strategy')return await strategy(parts[1]);if(parts[0]==='routines')return await routines(parts[1]==='create');if(parts[0]==='progress')return await progress(parts[1]);if(parts[0]==='achievements')return await history();if(parts[0]==='reviews')return await reviews();title('Achievement Center');show('This page does not exist.');}catch(e){show(e.message||'Unable to open this workspace.');}finally{if(status.textContent==='Opening your workspace…')show('');delete document.body.dataset.acBusy;refreshDeck();}}
 init();
})();