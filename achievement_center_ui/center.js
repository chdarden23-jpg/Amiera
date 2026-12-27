'use strict';
(() => {
 const base='/achievement-center', api='/api/achievement', $=id=>document.getElementById(id);
 const parts=location.pathname.slice(base.length).split('/').filter(Boolean).map(decodeURIComponent);
 const root=$('page-content'), status=$('page-status'), deck=$('ac-screen-nav');
 const isCurrent=parts[0]==='goals'&&!parts[1]&&new URLSearchParams(location.search).get('status')==='active';
 const engine=true;
 if(engine)document.body.classList.add('ac-engine');
 let panels=[],tracked=new Set(),activePanel=0,lastTitle='',preferredPanel=null;
 function activatePanel(){}
 function refreshDeck(){deck.hidden=true;for(const el of root.querySelectorAll('[data-ac-off]'))el.removeAttribute('data-ac-off');}
 function choosePanel(id){refreshDeck();const target=typeof id==='string'?$(id):id;target?.scrollIntoView({block:'start',behavior:'instant'});}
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
 async function whileResearching(fn){show('Finding public sources…');try{return await fn();}finally{show('');}}
 async function run(button,fn){if(button.disabled)return;button.disabled=true;show('');if(engine)document.body.dataset.acBusy='true';try{await fn();}catch(e){show(e.message||'Unable to complete this request.');}finally{button.disabled=false;delete document.body.dataset.acBusy;refreshDeck();}}
 async function req(path,method='GET',body){const r=await fetch(path,{method,credentials:'same-origin',cache:'no-store',headers:body===undefined?{}:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});if(r.status===401){location.assign('/login');throw new Error('Sign in required.');}let data={};try{data=await r.json();}catch(_){}if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:'Request failed ('+r.status+').');return data;}
 const read=(path)=>req(api+path);
 const send=(path,data={},method='POST')=>req(api+path,method,data);
 function title(t){if(t!==lastTitle){panels=[];activePanel=0;lastTitle=t;}document.getElementById('ac-approval-dock')?.remove();delete root.dataset.machine;delete root.dataset.view;$('page-title').textContent=t;document.title=t+' | ANEIRA';root.replaceChildren();root.scrollTop=0;$('destination').hidden=false;}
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
  title('Achievement Center');root.dataset.machine='overview';
  try{
    const [goals,drafts]=await Promise.all([read('/goals?local_date='+today()),read('/drafts')]);
    if(!goals.goals.length&&!drafts.drafts.length)return createGoal();
    append(root,btn('Create New Goal',()=>{try{sessionStorage.removeItem('aneira-achievement-draft');sessionStorage.removeItem('aneira-achievement-intake');}catch(_){}return createGoal(true);},true));
    if(drafts.drafts.length){const block=section(root,'Unfinished goals');for(const d of drafts.drafts){const row=node('div',null,{class:'ac-change'}),controls=actions();append(controls,btn('Resume draft',async()=>showPlan(root,await read('/goals/draft/'+esc(d.draft_id)))),textbtn('Delete draft',()=>deleteDraft(d.draft_id)));append(row,p(d.goal),controls);block.append(row);}}
    const block=section(root,'My Goals');if(!goals.goals.length)append(block,p('No approved goals yet.'));
    for(const g of goals.goals){const row=node('div',null,{class:'ac-change'});append(row,h(g.title,3),p(goalStatus(g)+' · '+g.milestones_completed+' of '+g.milestones_total+' milestones'),append(actions(),goalLink(g),textbtn('Delete goal',()=>deleteGoal(g.goal_id,home))));block.append(row);}
  }catch(e){show(e.message);append(root,btn('Retry',home));}
 }
  function machineCard(name){const s=section(root,name);s.classList.add('ac-machine-card');return s;}
 function singleScreen(t){title(t==='Create a Goal Manually'?t:'Intelligent Goal Intake');root.dataset.machine='single';root.dataset.view=t==='Create a Goal Manually'?'manual':'guided';deck.hidden=true;root.scrollTop=0;}
 function inquiryCard(caption){const card=node('section',null,{class:'ac-guided'});const banner=node('div',null,{class:'ac-inquiry-banner'});append(banner,h('Adaptive inquiry',3),p(caption,'muted'));card.append(banner);root.append(card);return card;}
 function inquiryArrangement(card,f,input,context,back,progress){
   const question=input.previousElementSibling;question.classList.add('ac-inquiry-question');input.classList.add('ac-question-input');
   const consent=node('div',null,{class:'ac-context-slot'});if(context)consent.append(context);
   const statusLine=node('div',null,{class:'ac-inquiry-progress'});if(progress)statusLine.append(progress);else statusLine.setAttribute('aria-hidden','true');
   const secondary=node('div',null,{class:'ac-secondary-slot'});if(back)secondary.append(back);
   // Fixed tracks persist across initial/adaptive/processing states; empty tracks reserve the same geometry.
   f.f.classList.add('ac-inquiry-form');f.f.replaceChildren(question,input,consent,statusLine,f.b,secondary);
 }
 function researchFindings(report){
    const content=node('div'), synthesis=report.synthesis||{};
    const answer=p(synthesis.answer||'This saved research predates the answer view. Research again to generate a direct answer.');answer.style.whiteSpace='pre-wrap';
    append(content,h('Findings',4),answer);
    const sources=node('details');append(sources,node('summary','Sources'));
    const seen=new Set();
    for(const s of report.sources||[]){
      if(!/^https:\/\//i.test(s.url||''))continue;
      const key=(s.title||s.url).normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
      if(seen.has(key))continue;seen.add(key);
      append(sources,node('a',(s.id?'['+s.id+'] ':'')+(s.title||'Source'),{href:s.url,target:'_blank',rel:'noopener noreferrer'}));
    }
    if(!seen.size)append(sources,p('No eligible source extracts were retrieved.'));
    if(report.limitations?.length)append(sources,list(report.limitations));
    append(content,sources);return content;
  }
  
 function showPlan(container,draft,returnToApproval=false){
  currentDraft.id=draft.draft_id;currentDraft.version=draft.version;currentDraft.plan=draft.response;
  if(draft.approved_goal_id){try{sessionStorage.removeItem('aneira-achievement-draft');}catch(_){}location.assign(base+'/goals/'+esc(draft.approved_goal_id));return;}
  try{sessionStorage.setItem('aneira-achievement-draft',draft.draft_id);}catch(_){}
  const r=draft.response;
  if(r.status==='questions'){
   const questions=r.questions||[];let index=0;const key='aneira-achievement-question-'+draft.draft_id+'-'+draft.version;let answers={...(draft.pending_answers||{})};try{answers={...answers,...JSON.parse(sessionStorage.getItem(key)||'{}')};}catch(_){}const missing=questions.findIndex(q=>!answers[q.id]);index=missing<0?Math.max(0,questions.length-1):missing;const saveAnswers=()=>{try{sessionStorage.setItem(key,JSON.stringify(answers));}catch(_){}};
   if(!questions.length){show('The planning response contained no questions.');return;}
   function renderQuestion(){
    singleScreen('Develop Your Plan');
    const card=inquiryCard('Question '+(index+1)+' of '+questions.length+' in current set');const q=questions[index];
    const progress=meter(100*(index+1)/questions.length);
    const f=form(card,index===questions.length-1?'Continue developing my plan':'Next question',async()=>{
      answers[q.id]=input.value.trim();saveAnswers();if(!answers[q.id]){input.setCustomValidity('Please answer this question.');input.reportValidity();input.setCustomValidity('');return;}
      await send('/goals/draft/'+esc(currentDraft.id)+'/partial-answers',{version:currentDraft.version,answers:{...answers}},'PUT');
      if(index<questions.length-1){index++;renderQuestion();return;}
      show('Developing and reviewing your personalized plan…');
      const back=card.querySelector('button.secondary');if(back)back.disabled=true;
      try{const result=await send('/goals/draft/'+esc(currentDraft.id)+'/respond',{version:currentDraft.version,answers:{...answers}});show('');try{sessionStorage.removeItem(key);}catch(_){}showPlan(root,result);}
      catch(error){f.b.textContent='Retry developing my plan';throw error;}finally{if(back)back.disabled=false;}
    });
    const input=field(f.f,q.text,'textarea',answers[q.id]||'',true);input.classList.add('ac-question-input');input.maxLength=4000;input.addEventListener('input',()=>{answers[q.id]=input.value;saveAnswers();});
    const back=index>0?btn('Previous question',()=>{answers[q.id]=input.value;saveAnswers();index--;renderQuestion();}):null;inquiryArrangement(card,f,input,null,back,progress);
   }
   renderQuestion();return;
  }
  title('Your Achievement Plan');root.dataset.machine='overview';root.dataset.view='report';panels=[];activePanel=0;
  const summary=machineCard('Goal & strategy');summary.classList.add('ac-report-intro');append(summary,h(r.goal_title,3),p(draft.original_goal||r.goal_title),p(r.target_date?'Target date: '+r.target_date:'Target date not set','ac-target'),h('Definition of success',3),p(r.success_criteria),h('Strategic approach',3),p(r.strategy));
  const w=r.workload_assessment;if(w){append(summary,p('Known estimated work: '+w.known_effort_minutes+' minutes.'));if(w.minimum_gap_minutes>0)append(summary,p('Known work exceeds stated available time by at least '+w.minimum_gap_minutes+' minutes. Your original goal remains unchanged.'));if(w.unknown_or_recurring_action_ids?.length)append(summary,p('Some recurring or unestimated work is not yet included in this total.'));}
  const named=new Map(r.milestones.flatMap(m=>[[m.id,m.title],...m.actions.map(x=>[x.id,x.title])]));
  const milestones=machineCard('Key milestones');milestones.classList.add('ac-report-milestones');
  for(const [i,m] of r.milestones.entries()){const item=node('section',null,{class:'ac-milestone-row'});append(item,h((i+1)+'. '+m.title,3),p(m.due_date?'Due '+m.due_date:'No deadline set','muted'));if(m.completion_criteria)append(item,p(m.completion_criteria));if(m.depends_on?.length)append(item,p('Requires: '+m.depends_on.map(x=>named.get(x)||x).join(', '),'muted'));for(const act of m.actions){append(item,p(act.title+(act.scheduled_date?' · '+act.scheduled_date:' · Unscheduled')+(act.estimated_minutes?' · Estimated '+act.estimated_minutes+' minutes':'')));if(act.depends_on?.length)append(item,p('Requires: '+act.depends_on.map(x=>named.get(x)||x).join(', '),'muted'));if(act.variants?.length)append(item,list(act.variants.map(v=>v.title+' · '+v.estimated_minutes+' min')));}milestones.append(item);}
  const metric=machineCard('How you will measure achievement');for(const m of r.measurements)append(metric,p(m.name+' — '+m.kind+(m.baseline!==null?' · Baseline '+m.baseline:'')+(m.target!==null?' · Target '+m.target+' '+m.unit:'')));
  for(const [key,label] of [['constraints','Requirements and limits'],['tips','Tips for Success'],['resources',"What You'll Need"],['barriers','What Could Get in Your Way'],['contingencies','Your Backup Plan']]){if(r[key]?.length)append(machineCard(label),list(r[key]));}
  if(r.new_routines?.length){const support=machineCard('Supporting routines');for(const routine of r.new_routines)append(support,h(routine.name,3),p(routine.recurrence_rule||'DAILY','muted'),list(routine.steps));}
  if(draft.intake_answers?.length){const intake=node('details',null,{class:'line ac-appendix'});append(intake,node('summary','Appendix: Questions & Answers'));for(const answer of draft.intake_answers){const [q,...rest]=answer.split('\nMember answer: ');append(intake,h(q,3),p(rest.join('\nMember answer: ')));}root.append(intake);}
  // Native responsive groups: preserve the same report nodes and mobile reading order.
  const reportPrimary=node('div',null,{class:'ac-report-primary'}),reportSecondary=node('div',null,{class:'ac-report-secondary'});
  const reportSections=[...root.children];for(const el of reportSections){(el===summary||el===milestones?reportPrimary:reportSecondary).append(el);}
  append(root,reportPrimary,reportSecondary);
  const approvalCard=machineCard("Refine Your Strategy");approvalCard.id='ac-finalize';approvalCard.setAttribute('data-ac-atomic','');
  const links=[],created=[];
  const content=node('div',null,{class:'ac-approval-content'});approvalCard.append(content);
  const labels={strategy:'Goal and strategy',schedule:'Timeline, milestones and actions',measurements:'Success measurements',routines:'Supporting routines',guidance:'Requirements, resources and alternatives'};
  const path='/goals/draft/'+esc(currentDraft.id);
  const requestOptions=["Add more milestones","Break my steps down further","Adjust my timeline","Adjust my daily commitment","Explore another strategy","Add or change supporting routines","Discuss my plan with ANEIRA","Research something for me","Review and customize my Daily Check-Off"];
  function back(){content.replaceChildren();content.append(menu,approve.f);dock.hidden=root.dataset.view!=='approval';}
  function closeButton(){return btn('Back to final approval',back);}
  function renderResearch(parent,records){
    for(const item of [...(records||[])].reverse()){
      const box=node('div',null,{class:'ac-change'});
      append(box,h(item.request,3),p(item.date,'muted'));
      append(box,researchFindings(item.report||{}));
       parent.append(box);
    }
  }
  function reviewProposal(result){
    dock.hidden=true;content.replaceChildren(h('Review proposed changes',3),p('Only selected groups will be applied. Connected deadlines and actions are reviewed together.'));
    if(!Object.keys(result.changes||{}).length){append(content,p('No changes were proposed.'),closeButton());return;}
    const formBox=node('div');const selected=[];
    for(const [key,change] of Object.entries(result.changes)){
      const card=node('div',null,{class:'ac-change'});const check=checkbox(card,labels[key]||key,true);selected.push([key,check]);
      for(const [name,value] of Object.entries(change)){
        if(JSON.stringify(value)===JSON.stringify(r[name]))continue;
        const detail=node('details',null,{open:''});append(detail,node('summary',name.replaceAll('_',' ')));
        const readable=(v)=>{
          if(name==='milestones')return (v||[]).map(m=>m.title+(m.due_date?' — '+m.due_date:'')+'\n'+(m.actions||[]).map(a=>a.title+(a.estimated_minutes?' ('+a.estimated_minutes+' min)':'')).join('\n')).join('\n\n');
          if(name==='new_routines')return (v||[]).map(x=>x.name+'\n'+x.steps.join('\n')).join('\n\n');
          if(Array.isArray(v))return v.map(x=>typeof x==='string'?x:JSON.stringify(x)).join('\n');
          return v??'Not set';
        };
        const old=p(readable(r[name]));old.style.whiteSpace='pre-wrap';const fresh=p(readable(value));fresh.style.whiteSpace='pre-wrap';
        append(detail,h('Current',4),old,h('Proposed',4),fresh);card.append(detail);
      }
      formBox.append(card);
    }
    append(content,formBox,btn('Apply selected changes',async()=>{const keys=selected.filter(x=>x[1].checked).map(x=>x[0]);if(!keys.length)throw new Error('Select at least one change.');const x=await send(path+'/apply-refinement',{version:currentDraft.version,id:result.id,selected:keys});showPlan(root,x,true);},true),closeButton());
  }
  function refine(option){
    dock.hidden=true;content.replaceChildren(h(option,3));
    const isResearch=option==='Research something for me',isDiscussion=option==='Discuss my plan with ANEIRA';
    const f=form(content,isResearch?'Research and save findings':isDiscussion?'Ask ANEIRA':'Review My Requested Changes',async()=>{
      const value=input.value.trim();if(!value)throw new Error('Tell ANEIRA what you need.');
      show(isResearch?'Finding public sources…':'Reviewing your request…');
      if(isResearch){const x=await whileResearching(()=>send(path+'/research-library',{version:currentDraft.version,revision:value}));showPlan(root,x,true);const saved=root.querySelector('[data-saved-research]');if(saved)saved.open=true;return;}
      if(isDiscussion){const x=await send(path+'/discussion',{version:currentDraft.version,revision:value});answer.replaceChildren(h('ANEIRA',4),p(x.answer));return;}
      const x=await send(path+'/refinement',{version:currentDraft.version,revision:(option==='Anything else'?value:option+': '+value).slice(0,4000)});reviewProposal(x);
    });
    const input=field(f.f,isResearch?'What would you like ANEIRA to research?':isDiscussion?'What would you like to discuss?':'What would you like to change?','textarea','',true);input.maxLength=3800;f.finish();const answer=node('div');append(content,answer,closeButton());
    if(isResearch)renderResearch(content,draft.research_library||[]);
  }
  function previewDaily(){
    dock.hidden=true;content.replaceChildren(h('Review My Daily Check-Off',3),p('Review the planned actions by milestone. Their dependencies determine when they become available. Edit proposed routines here; existing linked routines stay unchanged.'));
    const edits=structuredClone(r.milestones),routines=structuredClone(r.new_routines||[]);
    const area=node('div');
    function render(){
      area.replaceChildren();
      for(const m of edits){
        const block=node('div',null,{class:'ac-change'});append(block,h(m.title,4));
        for(const act of m.actions){
          const row=node('div');const name=field(row,'Action','text',act.title,true);name.maxLength=260;name.addEventListener('input',()=>act.title=name.value);
          const sched=field(row,'Scheduled date','date',act.scheduled_date||'');sched.min=today();if(m.due_date)sched.max=m.due_date;sched.addEventListener('input',()=>act.scheduled_date=sched.value||null);
          const mins=field(row,'Estimated minutes','number',act.estimated_minutes??'');mins.min=1;mins.max=1440;mins.addEventListener('input',()=>act.estimated_minutes=mins.value?Number(mins.value):null);
          row.append(btn('Remove action',()=>{m.actions=m.actions.filter(a=>a!==act);render();}));block.append(row);
        }
        block.append(btn('Add action',()=>{m.actions.push({title:'',estimated_minutes:null});render();}));area.append(block);
      }
      for(const routine of routines){
        const block=node('div',null,{class:'ac-change'});const name=field(block,'Routine name','text',routine.name,true);name.maxLength=120;name.addEventListener('input',()=>routine.name=name.value);
        const recur=select(block,'Repeats',[['DAILY','Every day'],['WEEKDAYS','Weekdays'],['WEEKENDS','Weekends'],...((routine.recurrence_rule&&!['DAILY','WEEKDAYS','WEEKENDS'].includes(routine.recurrence_rule))?[[routine.recurrence_rule,routine.recurrence_rule]]:[])],routine.recurrence_rule||'DAILY');recur.addEventListener('change',()=>routine.recurrence_rule=recur.value);const start=field(block,'Start date','date',routine.start_date||'');start.min=today();start.addEventListener('input',()=>routine.start_date=start.value||null);
        const steps=field(block,'Routine steps — one per line','textarea',routine.steps.join('\n'),true);steps.addEventListener('input',()=>routine.steps=steps.value.split(/\r?\n/));
        block.append(btn('Remove proposed routine',()=>{routines.splice(routines.indexOf(routine),1);render();}));area.append(block);
      }
      area.append(btn('Add supporting routine',()=>{routines.push({name:'',steps:['']});render();}));
      if(existingInfo.length){const block=node('div');append(block,h('Existing routines proposed for linking',4));for(const x of existingInfo)append(block,h(x.name,4),list(x.steps));area.append(block);}
    }
    append(content,area,btn('Save Daily Check-Off changes',async()=>{
      const x=await send(path+'/daily-preview',{version:currentDraft.version,milestones:edits.map(m=>({id:m.id,actions:m.actions.map(a=>({id:a.id,title:a.title.trim(),estimated_minutes:a.estimated_minutes??null,scheduled_date:a.scheduled_date||null}))})),new_routines:routines.map(x=>({name:x.name.trim(),steps:x.steps.map(s=>s.trim()).filter(Boolean),recurrence_rule:x.recurrence_rule||'DAILY',start_date:x.start_date||null}))});showPlan(root,x,true);
    },true),closeButton());render();
  }
  const menu=node('div',null,{class:'ac-final-menu'});
  const summaryLink=btn('View Report',()=>displayReport());summaryLink.classList.add('ac-view-report');append(menu,summaryLink,h('Collaborative Strategy Refinement',3));
  const refinementList=node('div',null,{class:'ac-refine-list'});
  const grouped=[['Milestones & Actions',[0,1]],['Timeline & Workload',[2,3]],['Strategic Consultation',[4,6]],['Execution Planning',[5,8]],['Research',[7]],['Additional Changes',[]]];
  for(const [heading,indices] of grouped){const group=node('details',null,{class:'ac-refine-group'});append(group,node('summary',heading));const items=node('div',null,{class:'ac-refine-options'});for(const idx of indices){const option=requestOptions[idx];items.append(btn(option,()=>idx===8?previewDaily():refine(option)));}if(!indices.length)items.append(btn('Anything else you would like to change?',()=>refine('Anything else')));append(group,items);refinementList.append(group);}menu.append(refinementList);
  append(menu,p('No routines or dated actions are added to Daily Check-Off until you approve the plan.','ac-approval-note'));
  const reportNodes=[...root.children].filter(el=>el!==approvalCard);
  const refineButton=btn('Refine Your Strategy',()=>displayApproval(),true);refineButton.classList.add('ac-open-refinement');root.insertBefore(refineButton,approvalCard);
  function displayReport(){root.dataset.view='report';$('page-title').textContent='Your Achievement Plan';for(const el of reportNodes)el.hidden=false;refineButton.hidden=false;approvalCard.hidden=true;dock.hidden=true;root.scrollTop=0;}
  function displayApproval(){root.dataset.view='approval';$('page-title').textContent='Refine Your Strategy';for(const el of reportNodes)el.hidden=true;refineButton.hidden=true;approvalCard.hidden=false;dock.hidden=false;root.scrollTop=0;}

  if(draft.research_library?.length){const d=node('details',null,{'data-saved-research':'',class:'ac-saved-research'});append(d,node('summary','Saved research ('+draft.research_library.length+')'));renderResearch(d,draft.research_library);menu.append(d);}
  const approve=form(content,'Approve my achievement plan',async()=>{show('Saving your approved achievement plan…');const result=await send(path+'/approve',{version:currentDraft.version,existing_routine_ids:links.filter(x=>x[1].checked).map(x=>x[0]),new_routine_indices:created.filter(x=>x[1].checked).map(x=>x[0])});if(!result.goal_id)throw new Error('Goal approval was not confirmed.');try{sessionStorage.removeItem('aneira-achievement-draft');}catch(_){}location.assign(base+'/goals/'+esc(result.goal_id));});
  append(approve.f,h('Supporting routines',3),p('Approved actions and selected supporting routines appear in Daily Check-Off. Uncheck any routine you do not want to link or create.','muted'));
  const existing=node('div'),existingInfo=[];approve.f.append(existing);
  for(const [i,routine] of (r.new_routines||[]).entries()){const detail=node('details',null,{open:''});append(detail,node('summary','Routine steps: '+routine.name),p((routine.recurrence_rule||'DAILY')+(routine.start_date?' · From '+routine.start_date:'')),list(routine.steps));created.push([i,checkbox(approve.f,'Create '+routine.name+' in Daily Check-Off',true)]);approve.f.append(detail);}
  approve.f.id='ac-approve-form';approve.b.setAttribute('form',approve.f.id);
  const dock=node('div',null,{id:'ac-approval-dock'});dock.hidden=true;dock.append(approve.b);$('destination').append(dock);back();
  async function loadExisting(){if(!(r.existing_routine_ids||[]).length)return;approve.b.disabled=true;existing.replaceChildren(p('Loading your existing routines…'));try{const x=await read('/routines');if(!approvalCard.isConnected)return;const names=new Map(x.routines.map(r=>[r.key,r.data]));existing.replaceChildren();links.length=0;existingInfo.length=0;for(const id of r.existing_routine_ids){const data=names.get(id);links.push([id,checkbox(existing,'Link '+(data?.name||id),true)]);if(data)existingInfo.push({name:data.name,steps:(data.steps||[]).map(s=>s.text)});}approve.b.disabled=false;}catch(e){if(!approvalCard.isConnected)return;existing.replaceChildren(p(e.message||'Could not load routines.'),btn('Retry loading routines',loadExisting));}}
  loadExisting();refreshDeck();if(returnToApproval)displayApproval();else displayReport();
 }
 async function createGoal(forceNew=false){
  title('Create My Goal');let initial='';try{initial=sessionStorage.getItem('aneira-achievement-intake')||'';}catch(_){}
  try{const draftId=sessionStorage.getItem('aneira-achievement-draft');if(!forceNew&&!initial&&draftId){const previous=await read('/goals/draft/'+esc(draftId));showPlan(root,previous);return;}}catch(e){show(e.message||'Unable to restore draft.');}
  function manual(){
   singleScreen('Create a Goal Manually');const card=machineCard('Goal details');
   const mf=form(card,'Save my goal',async()=>{const steps=milestones.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);if(!steps.length)throw new Error('Enter at least one milestone.');const x=await req('/api/goal-tracker','POST',{title:mt.value.trim(),description:desc.value.trim(),goal_type:'milestone',status:'active',steps,target_date:date.value||null});if(!x.id)throw new Error('Goal was not saved.');location.assign(base+'/goals/'+esc(x.id));});
   const mt=field(mf.f,'Goal title','text',initial,true),desc=field(mf.f,'Success criteria','textarea','',true),date=field(mf.f,'Target date','date'),milestones=field(mf.f,'Milestones — one per line','textarea','',true);mf.finish();card.append(btn('Back to guided planning',intake));
  }
  function intake(){singleScreen('Create My Goal');const card=inquiryCard('Tell ANEIRA what you want to accomplish');
   const f=form(card,'Develop my strategy',async()=>{show('Developing your personalized plan…');try{sessionStorage.setItem('aneira-achievement-intake',goal.value.trim());}catch(_){}const x=await send('/goals/draft',{goal:goal.value.trim(),local_date:today(),checkin_opt_in:opt.checked});try{sessionStorage.removeItem('aneira-achievement-intake');}catch(_){}show('');showPlan(root,x);});
   const goal=field(f.f,'What would you like to achieve?','textarea',initial,true);goal.maxLength=1200;goal.classList.add('ac-question-input');const opt=checkbox(f.f,'Allow ANEIRA to use relevant Daily Check-In information for this goal');const consent=opt.closest('label');inquiryArrangement(card,f,goal,consent,btn('Create a goal manually',()=>{initial=goal.value;manual();}),null);
  }
  intake();
 }

 function goalStatus(r){return String(r.status||'active').replace(/^./,x=>x.toUpperCase());}
 async function deleteDraft(id){
  if(!confirm('Delete this unfinished goal and its saved answers?'))return;
  await req(api+'/goals/draft/'+esc(id),'DELETE');
  try{
   if(sessionStorage.getItem('aneira-achievement-draft')===id){
    sessionStorage.removeItem('aneira-achievement-draft');
    sessionStorage.removeItem('aneira-achievement-intake');
   }
   for(const key of Object.keys(sessionStorage))if(key.startsWith('aneira-achievement-question-'+id+'-'))sessionStorage.removeItem(key);
  }catch(_){}
  await home();
 }
 async function deleteGoal(gid,after){if(!confirm('Delete this goal and its goal-specific records? Existing independent routines and check-ins will be retained.'))return;await req(api+'/goals/'+esc(gid),'DELETE');await after();}
 async function currentGoals(){return home();}
  function overviewValue(container,label,value){if(value===null||value===undefined||value==='')return;append(container,h(label,3),Array.isArray(value)?list(value.map(x=>typeof x==='string'?x:JSON.stringify(x))):p(typeof value==='boolean'?(value?'Yes':'No'):value));}
 async function goalReport(gid,view){
  const r=await read('/goals/'+esc(gid)+'?local_date='+today());const g=r.goal;
  title(view==='overview'?'Goal Overview':view==='research'?'Research & Documents':view==='notes'?'Goal Notes':'Daily Check-Off Steps');append(root,a('Back to My Current Goals',base+'/goals?status=active'),h(r.title));
  if(view==='research'){
   const page=section(root,'Research and documents');page.setAttribute('data-ac-atomic','');
   const path='/goals/'+esc(gid)+'/research-library';const listArea=node('div');
   function render(records){listArea.replaceChildren();if(!records.length)listArea.append(p('No research saved yet.'));for(const item of [...records].reverse()){const d=node('div',null,{class:'ac-change'});append(d,h(item.request,3),p(item.date,'muted'),researchFindings(item.report||{}));listArea.append(d);}}
   const f=form(page,'Research and save findings',async()=>{const x=await whileResearching(()=>send(path,{question:question.value.trim(),goal_id:gid}));render(x.records);question.value='';});const question=field(f.f,'What would you like ANEIRA to research?','textarea',new URLSearchParams(location.search).get('topic')||'',true);question.maxLength=4000;f.finish();
   const download=actions();append(download,a('Download Goal Overview PDF',api+'/goals/'+esc(gid)+'/document'),a('Download Research PDF',api+'/goals/'+esc(gid)+'/document?kind=research'));append(page,download,listArea);render((await read(path)).records);return;
  }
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
  root.dataset.machine='overview';root.scrollTop=0;refreshDeck();
  append(root,a('Download Goal Overview PDF',api+'/goals/'+esc(gid)+'/document'));
  const extra=await read('/goals/'+esc(gid)+'/overview');const initial=section(root,'Original goal and intake');
  overviewValue(initial,'Created',g.created_at?new Date(g.created_at*1000).toLocaleDateString():null);overviewValue(initial,'Original goal',extra.original_goal||g.title);overviewValue(initial,'Success criteria',g.description);overviewValue(initial,'Target date',g.target_date);overviewValue(initial,'Status',goalStatus(r));
  if(extra.answers?.length){const s=section(root,'Questions and answers');for(const entry of extra.answers){const i=entry.indexOf('\nMember answer: ');if(i<0){s.append(p(entry));continue;}append(s,h(entry.slice(0,i),3),p(entry.slice(i+'\nMember answer: '.length)));}}else initial.append(p('No saved intake questions for this goal.','muted'));
  const plan=g.achievement_plan||{};const planSection=section(root,'Approved strategy');
  for(const [key,label] of [['strategy','Strategy'],['constraints','Requirements and limits'],['tips','Tips for Success'],['resources',"What You'll Need"],['barriers','What Could Get in Your Way'],['contingencies','Your Backup Plan'],['checkin_opt_in','Daily Check-In authorization']])overviewValue(planSection,label,plan[key]);
  const progressSection=section(root,'Milestones and progress');append(progressSection,p(r.milestones_completed+' of '+r.milestones_total+' milestones complete'),meter(r.execution_percent));
  for(const m of r.milestones||[]){append(progressSection,h(m.title,3),p((m.done?'Completed':'In progress')+(m.due_date?' · '+m.due_date:'')),m.completion_criteria?p(m.completion_criteria):null);for(const a of m.actions||[])append(progressSection,p(a.title+' · '+(a.done?'Completed':(a.progress||0)+'%')));}
  const rs=section(root,'Linked routines and daily check-off steps');for(const rr of extra.routines||[]){append(rs,h(rr.name,3),list(rr.steps||[]));}if(!extra.routines?.length)rs.append(p('No linked routines.'));for(const m of r.milestones||[])for(const a of m.actions||[])append(rs,p(a.title+' · '+(a.done?'Completed':'Not completed')));
  const updates=section(root,'Updates and notes');for(const item of extra.updates||[]){append(updates,p(item.date||'','muted'),p(item.text));}for(const n of g.member_notes||[])append(updates,p(new Date(n.created_at*1000).toLocaleString(),'muted'),p(n.text));if(!extra.updates?.length&&!g.member_notes?.length)updates.append(p('No recorded updates or notes.'));
 }

 async function goals(){
  if(new URLSearchParams(location.search).get('status')==='active')return currentGoals();
  const currentOnly=new URLSearchParams(location.search).get('status')==='active';title(currentOnly?'My Current Goals':'Goals & Milestones');append(root,p('Your achievement portfolio.'),a('Create a goal',base+'/create-goal'));
  const x=await read('/goals?local_date='+today());const filter=node('select');for(const key of ['all','active','paused','someday','archived','completed'])filter.append(node('option',key==='all'?'All goals':key,{value:key}));filter.value=currentOnly?'active':'all';root.append(filter);const area=node('div');root.append(area);
  const render=()=>{area.replaceChildren();const rows=x.goals.filter(g=>filter.value==='all'||g.status===filter.value);if(!rows.length)area.append(p('No goals in this view.'));for(const r of rows){const s=line();append(s,h(r.title),p(r.status+' · '+r.milestones_completed+' of '+r.milestones_total+' milestones complete'),r.next_milestone?p('Next: '+r.next_milestone.title):null,append(actions(),goalLink(r),textbtn('Delete goal',()=>deleteGoal(r.goal_id,goals))));area.append(s);}};filter.addEventListener('change',render);render();
 }
 async function goalWorkspace(gid){
  const view=new URLSearchParams(location.search).get('view');if(['overview','notes','daily','research'].includes(view))return goalReport(gid,view);
  const r=await read('/goals/'+esc(gid)+'?local_date='+today());title('My Current Goal');root.dataset.machine='overview';root.dataset.view='workspace';const g=r.goal;
  const overviewPanel=node('div',null,{class:'ac-workspace-summary'}),menuPanel=node('div',null,{class:'ac-workspace-menu'});append(root,overviewPanel,menuPanel);
  function group(name,open=false){const box=node('details',null,{class:'line'});box.open=open;box.append(node('summary',name));menuPanel.append(box);return box;}
  const hero=node('section',null,{class:'ac-goal-hero'});append(hero,h(r.title),p('Status: '+r.status+(g.target_date?' · Target date: '+g.target_date:'')));overviewPanel.append(hero);
  const allActions=r.milestones.flatMap(m=>m.actions||[]),completed=allActions.filter(a=>a.completed||a.done||a.status==='completed').length;
  const stat=node('section',null,{class:'ac-goal-stats'});const score=Number.isFinite(r.execution_percent)?Math.round(r.execution_percent):null;const radial=node('div',null,{class:'ac-goal-ring'});radial.style.setProperty('--percent',(score??0)+'%');append(radial,node('strong',score===null?'—':score+'%'),node('small','Execution'));append(stat,radial,p('Milestones '+r.milestones_completed+' of '+r.milestones_total),p('Actions '+completed+' of '+allActions.length));overviewPanel.append(stat);
  const next=node('section',null,{class:'ac-next-action'});const nextAction=r.status==='active'?(r.eligible_actions||[])[0]:null;append(next,h('Next Action',3),p(nextAction?nextAction.title+(nextAction.due_date?' · Due '+nextAction.due_date:''):r.next_milestone&&r.status==='active'?'Next milestone: '+r.next_milestone.title:'No eligible action currently available'));if(nextAction?.milestone_id)next.append(a('Open milestone',base+'/goals/'+esc(gid)+'/milestones/'+esc(nextAction.milestone_id)));overviewPanel.append(next);
  const info=group('View Current Strategy');append(info,p(g.description),p('Status: '+r.status+(g.target_date?' · Target '+g.target_date:'')),p(g.achievement_plan?.strategy||''),a('Full Goal Overview and Intake',base+'/goals/'+esc(gid)+'?view=overview'),a('View measured progress',base+'/progress/'+esc(gid)));
  const ms=group('Milestones and Dated Actions');ms.id='goal-milestones';
  for(const m of r.milestones){const item=line();append(item,h(m.title,3),p((m.done?'Completed':m.blocked?'Waiting for prerequisites':m.overdue?'Overdue':'In progress')+(m.due_date?' · '+m.due_date:'')),meter(m.execution_percent),a('Open milestone',base+'/goals/'+esc(gid)+'/milestones/'+esc(m.id)));ms.append(item);}
  if(r.status!=='completed'){
   const mform=form(ms,'Add milestone',async()=>{await send('/goals/'+esc(gid)+'/milestones',{title:mt.value.trim(),due_date:md.value||null,depends_on:[]});await goalWorkspace(gid);});const mt=field(mform.f,'New milestone','text','',true),md=field(mform.f,'Deadline','date');mform.finish();
   const ed=node('details');ed.id='goal-edit';if(view==='edit')ed.open=true;append(ed,node('summary','Edit goal and priorities'));info.append(ed);
   const f=form(ed,'Save changes',async()=>{await send('/goals/'+esc(gid),{title:et.value.trim(),description:edesc.value.trim(),target_date:dt.value||null,priority:Number(pr.value),checkin_opt_in:opt.checked},'PATCH');await goalWorkspace(gid);});const et=field(f.f,'Goal title','text',g.title,true),edesc=field(f.f,'Success criteria','textarea',g.description,true),dt=field(f.f,'Target date','date',g.target_date),pr=select(f.f,'Priority',[['1','1 — Low'],['2','2'],['3','3'],['4','4'],['5','5 — Highest']],String(g.priority||3)),opt=checkbox(f.f,'Use authorized Daily Check-In context',!!g.achievement_plan?.checkin_opt_in);f.finish();
  }
  const routines=group('Supporting Routines');routines.id='goal-routines';for(const rr of r.linked_routines){const row=actions();const execution=(r.routine_execution_today||[]).find(x=>x.id===rr.id);append(row,p(rr.name+(execution?' · Today: '+execution.completed_today+' of '+execution.total_steps+' steps':'')),btn('Unlink',async()=>{await send('/goals/'+esc(gid)+'/routines/unlink',{routine_id:rr.id});await goalWorkspace(gid);}));routines.append(row);}
  const all=await read('/routines');const linked=new Set(r.linked_routines.map(x=>x.id));const available=all.routines.filter(x=>!linked.has(x.key));if(available.length){const f=form(routines,'Link existing routine',async()=>{await send('/goals/'+esc(gid)+'/routines/link',{routine_id:pick.value});await goalWorkspace(gid);});const pick=select(f.f,'Routine',available.map(x=>[x.key,x.data.name]),available[0].key);f.finish();}
  append(routines,a('Create a supporting routine',base+'/routines/create?goal='+esc(gid)),a('Open Daily Check-Off','/daily-routines'),p('Daily Check-Off records goal action progress and routine execution directly here.','muted'));
  const research=group('Research & Saved Documents');append(research,a('Research and saved documents',base+'/goals/'+esc(gid)+'?view=research'),a('Download Goal Overview PDF',api+'/goals/'+esc(gid)+'/document'));
  const notes=group('Notes and Updates');append(notes,a('Add or view goal notes',base+'/goals/'+esc(gid)+'?view=notes'));
  const adjust=group('Strategy Review & Reassessment');append(adjust,a('Discuss and review my strategy',base+'/strategy/'+esc(gid)),a('Reassess My Goal',base+'/strategy/'+esc(gid)+'?view=reassess'));
  const lifecycle=group('Goal Management');if(r.status!=='completed'){lifecycle.id='goal-complete';const row=actions();append(row,btn(r.status==='paused'?'Resume goal':'Pause goal',async()=>{await send('/goals/'+esc(gid)+(r.status==='paused'?'/resume':'/pause'));await goalWorkspace(gid);}),btn('Archive goal',async()=>{await send('/goals/'+esc(gid),{status:'archived'},'PATCH');await goals();}));lifecycle.append(row);const f=form(lifecycle,'Confirm achievement',async()=>{await send('/goals/'+esc(gid)+'/complete',{verification:proof.value.trim()});location.assign(base+'/achievements');});const proof=field(f.f,'Evidence of the achieved outcome','textarea','',true);f.finish();}
  append(lifecycle,textbtn('Delete goal',()=>deleteGoal(gid,()=>location.assign(base+'/goals?status=active'))));
  if(['milestones','routines','edit','complete'].includes(view)){const box=$('goal-'+view);if(box)box.open=true;choosePanel(box);}
 }
 async function milestone(gid,mid){
  const r=await read('/goals/'+esc(gid));const m=r.milestones.find(x=>x.id===mid);if(!m)throw new Error('Milestone not found.');title(m.title);append(root,a('Back to '+r.title,base+'/goals/'+esc(gid)),p(m.done?'Completed':m.blocked?'Waiting for prerequisites':'In progress'),meter(m.execution_percent));
  if(m.completion_criteria)root.append(p(m.completion_criteria));
  const tools=section(root,'Work on this milestone');append(tools,a('Research this for me',base+'/goals/'+esc(gid)+'?view=research&topic='+esc('Research requirements and practical resources for '+m.title)),a('Discuss or refine with ANEIRA',base+'/strategy/'+esc(gid)),a('Download achievement document',api+'/goals/'+esc(gid)+'/document'));
  for(const act of m.actions||[]){const s=section(root,act.title);append(s,p(act.done?'Completed':act.eligible?'Available':'Waiting for prerequisites'),meter(act.progress||0));if(act.estimated_minutes)append(s,p('Estimated '+act.estimated_minutes+' minutes','muted'));if(act.variants?.length)append(s,list(act.variants.map(v=>v.title+' · '+v.estimated_minutes+' minutes')));
   if(!act.done&&!m.done){const row=actions();if(act.eligible)append(row,btn('Complete action',async()=>{await send('/actions/'+esc(act.id)+'/complete',{request_id:uid()});await milestone(gid,mid);},true));append(row,textbtn('Delete action',async()=>{if(confirm('Delete this unstarted action?')){await req(api+'/actions/'+esc(act.id),'DELETE');await milestone(gid,mid);}}));s.append(row);const f=form(s,'Record progress',async()=>{await send('/actions/'+esc(act.id),{progress:Number(percent.value),request_id:uid(),note:note.value},'PATCH');await milestone(gid,mid);});const percent=field(f.f,'Actual action progress (%)','number',act.progress||0,true);percent.min=0;percent.max=100;percent.step=1;const note=field(f.f,'Optional execution note','textarea');f.finish();
    const d=node('details');append(d,node('summary','Edit action'));s.append(d);const e=form(d,'Save action',async()=>{await send('/actions/'+esc(act.id),{title:name.value.trim(),estimated_minutes:minutes.value?Number(minutes.value):null,scheduled_date:scheduled.value||null},'PATCH');await milestone(gid,mid);});const name=field(e.f,'Action title','text',act.title,true),minutes=field(e.f,'Estimated minutes','number',act.estimated_minutes||''),scheduled=field(e.f,'Scheduled date','date',act.scheduled_date||'');scheduled.min=today();minutes.min=1;minutes.max=1440;e.finish();}
  }
  if(!m.done){const f=form(section(root,'Add implementation action'),'Add action',async()=>{await send('/milestones/'+esc(mid)+'/actions',{title:at.value.trim(),estimated_minutes:minutes.value?Number(minutes.value):null,scheduled_date:scheduled.value||null,depends_on:[]});await milestone(gid,mid);});const at=field(f.f,'Action','text','',true),minutes=field(f.f,'Estimated minutes','number'),scheduled=field(f.f,'Scheduled date','date');scheduled.min=today();minutes.min=1;minutes.max=1440;f.finish();
   const e=form(section(root,'Edit milestone'),'Save milestone',async()=>{await send('/milestones/'+esc(mid),{title:mt.value.trim(),due_date:md.value||null},'PATCH');await milestone(gid,mid);});const mt=field(e.f,'Milestone title','text',m.title,true),md=field(e.f,'Deadline','date',m.due_date);e.finish();
   const c=form(section(root,'Verify milestone completion'),'Complete milestone',async()=>{await send('/milestones/'+esc(mid),{done:true,verification:evidence.value.trim()},'PATCH');await milestone(gid,mid);});const evidence=field(c.f,'Completion evidence','textarea','',true);c.finish();
   append(root,textbtn('Delete milestone',async()=>{if(confirm('Delete this unstarted milestone?')){await req(api+'/milestones/'+esc(mid),'DELETE');location.assign(base+'/goals/'+esc(gid));}}));}
 }
 async function strategy(gid){
  title('Strategy Center');const x=gid?await read('/strategy/'+esc(gid)):await read('/strategy?local_date='+today());const rows=gid?[x]:x.goals;
  for(const r of rows){const s=section(root,r.title);if(!gid)s.append(a('Open goal strategy',base+'/strategy/'+esc(r.goal_id)));else if(r.status!=='completed')s.append(a('Reassess My Goal',base+'/strategy/'+esc(r.goal_id)+'?view=reassess'));if(r.goal.achievement_plan?.strategy)append(s,p(r.goal.achievement_plan.strategy));for(const n of r.recommendations||[])append(s,p(n.title||n.message||n.text||n.kind||'Recommendation'),n.reason?p(n.reason,'muted'):null);}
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
  if(!create){append(root,a('Create or curate a routine',base+'/routines/create'));const r=await read('/routines');if(!r.routines.length)root.append(p('No saved routines yet.'));for(const x of r.routines){const s=section(root,x.data.name);append(s,list(x.data.steps.map(y=>y.text)));const edit=node('details');append(edit,node('summary','Edit routine'));const f=form(edit,'Save routine',async()=>{const steps=acts.value.split(/\r?\n/).map(v=>v.trim()).filter(Boolean);if(!steps.length)throw Error('Enter at least one routine step.');await req('/api/private-dashboard/routines/'+esc(x.key),'PUT',{name:name.value.trim(),steps});await routines(false);});const name=field(f.f,'Routine name','text',x.data.name,true),acts=field(f.f,'Routine steps — one per line','textarea',x.data.steps.map(y=>y.text).join('\n'),true);f.finish();append(s,edit,textbtn('Delete routine',async()=>{if(!confirm('Delete this routine and its check-off history?'))return;await req('/api/private-dashboard/routines/'+esc(x.key),'DELETE');await routines(false);}));}append(root,a('Open Daily Check-Off','/daily-routines'));return;}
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