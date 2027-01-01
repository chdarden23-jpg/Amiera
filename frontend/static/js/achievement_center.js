(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  let recognition=null;
  const state = {draftId:null, goalId:null, proposalId:null, qaHistory:[], currentQuestion:null,
    readyToGenerate:false, editIndex:null, busy:false, retry:null, generationKey:null, overview:null, approvedVersionId:null};
  const el = (tag, value, cls) => {
    const node = document.createElement(tag);
    if (value !== undefined && value !== null) node.textContent = String(value);
    if (cls) node.className = cls;
    return node;
  };
  const br = () => el("br");
  const append = (parent, ...children) => { parent.append(...children); return parent; };
  const p = value => el("p", value);
  const heading = value => el("h3", value, "ac-section-heading");
  const card = (...children) => append(el("div", null, "ac-list-item"), ...children);
  const title = value => el("strong", value, "ac-card-title");
  const group = (...children) => append(el("div", null, "ac-chip-actions"), ...children);
  const list = items => append(el("ul"), ...items.map(x => el("li", x)));
  const chip = (name, fn) => { const b=el("button",name,"ac-chip-btn");b.type="button";b.onclick=()=>run(fn);return b; };
  const link = (name, url) => {const a=el("a",name,"ac-chip-btn");a.href=url;return a;};
  const accordion = (name, open, ...body) => {const d=el("details",null,"ac-accordion");d.open=open;return append(d,el("summary",name),...body);};
  const base = "/api/achievement";
  const draftPath = () => base + "/drafts/" + encodeURIComponent(state.draftId);
  const goalPath = () => base + "/goals/" + encodeURIComponent(state.goalId);
  function csrf() { return document.cookie.split(";").map(x=>x.trim()).find(x=>x.startsWith("aneira_csrf="))?.split("=")[1] || ""; }
  async function api(url, opts={}) {
    const res=await fetch(url,{...opts,credentials:"same-origin",headers:{"Content-Type":"application/json","X-ANEIRA-CSRF":csrf(),...(opts.headers||{})}});
    if (!res.ok) {
      let detail; try {detail=(await res.json()).detail;} catch {}
      const message=res.status===401?"Please sign back in to continue.":res.status===403?"Membership access or session verification is unavailable.":
        typeof detail==="string"?detail: detail?.message || "Request failed ("+res.status+").";
      throw new Error(message);
    }
    return res.json();
  }
  const post=(url,data)=>api(url,{method:"POST",body:JSON.stringify(data)});
  function showView(view) {
    if(view!=="view-intake"&&recognition)recognition.stop();
    for (const id of ["view-entry","view-intake","view-processing","view-overview","view-workspace"]) $(id).classList.toggle("hidden",id!==view);
    for (const [id,expected] of [["intake-controls","view-intake"],["intake-extra-controls","view-intake"],
      ["entry-controls","view-entry"],["overview-controls","view-overview"],["workspace-controls","view-workspace"]]) $(id).classList.toggle("hidden",view!==expected);
    $("ac-center").scrollTop=0;
  }
  function error(message, retry) {
    state.retry=retry; $("ac-retry").classList.toggle("hidden",!retry);
    $("ac-error-message").textContent=message;
    $("ac-error-panel").classList.remove("hidden");
    $("ac-save-state").textContent="Connection or request interrupted";
    $("ac-center").scrollTop=0;
  }
  function clearError() { $("ac-error-panel").classList.add("hidden");state.retry=null; }
  function setBusy(busy) {
    state.busy=busy;
    document.querySelectorAll(".ac-viewport button, .ac-viewport input[type=checkbox]").forEach(b=>{ if (!b.closest("dialog")) b.disabled=busy; });
  }
  async function run(fn) {
    if(state.busy) return;
    clearError(); setBusy(true);
    try {await fn();} catch(e) {error(e.message || "Request failed. Please retry.",fn);}
    finally {setBusy(false);}
  }
  $("ac-retry").onclick=()=>{const retry=state.retry;if(retry)run(retry);};
  async function boot(auto=true) {
    const entry=await api(base+"/entry-state");
    if(auto&&!entry.has_saved_goals&&!entry.has_unfinished_drafts) return startNewDraft();
    renderEntry(entry);
  }
  function renderEntry(entry) {
    showView("view-entry"); $("ac-progress-label").textContent="Saved Goals & Drafts"; $("ac-save-state").textContent="Saved";
    $("entry-drafts-list").replaceChildren(...entry.drafts.map(d=>card(title("Unfinished Draft"),
      p(d.current_step_index+" answers"),chip("Resume Draft",()=>resumeDraft(d.id)))));
    $("entry-goals-list").replaceChildren(...entry.goals.map(g=>card(title(g.title),p(g.status),chip("Open Workspace",()=>openWorkspace(g.id)))));
    if (!entry.goals.length&&!entry.drafts.length) $("entry-goals-list").append(p("No saved goals yet."));
  }
  async function startNewDraft() {
    const data=await post(base+"/drafts",{timezone:Intl.DateTimeFormat().resolvedOptions().timeZone||"America/New_York"});
    state.draftId=data.draft_id;state.qaHistory=[];state.editIndex=null;state.generationKey=null;state.approvedVersionId=null;
    applyQuestion(data.next_question);showView("view-intake");
  }
  async function resumeDraft(id) {
    const data=await api(base+"/drafts/"+encodeURIComponent(id));
    state.draftId=data.draft_id;state.qaHistory=data.qa_history||[];state.editIndex=null;state.generationKey=null;state.approvedVersionId=null;
    applyQuestion(data.next_question);showView("view-intake");
  }
  function applyQuestion(q) {
    if(recognition){const active=recognition;recognition=null;$("btn-dictate").textContent="Dictate";active.abort();}
    if(!q) throw new Error("The next question is unavailable. Resume the draft and retry.");
    state.currentQuestion=q;state.readyToGenerate=!!q.ready_to_generate;
    $("intake-answer").value="";
    $("intake-answer").placeholder=state.readyToGenerate?"Optionally add a final note before generating…":"Write your answer in ordinary language…";
    $("intake-question").textContent=state.readyToGenerate?"All essential intake context is saved. Ready to generate your strategy.":q.question_text;
    $("btn-continue").textContent=state.readyToGenerate?"Generate My Strategy":"Continue";
    $("btn-skip").classList.toggle("hidden",state.readyToGenerate||!!q.is_required);
    $("ac-progress-label").textContent=state.readyToGenerate?state.qaHistory.length+" answers saved — Ready":"Question "+(state.qaHistory.length+1);
    $("ac-save-state").textContent="Draft saved";
  }
  async function answer(skipped=false) {
    const q=state.editIndex!==null?state.qaHistory[state.editIndex]:state.currentQuestion;
    if(!q) throw new Error("No active question. Resume your draft.");
    const value=$("intake-answer").value;
    if(!skipped&&!value.trim()&&(q.is_required||q.category_key==="outcome")) throw new Error("Please answer this question before continuing.");
    const d=await post(draftPath()+"/answer",{category_key:q.category_key,question_text:q.question_text,answer_text:skipped?"":value,skipped,
      sequence_num:state.editIndex!==null?q.sequence_num:undefined});
    state.qaHistory=d.qa_history;state.editIndex=null;applyQuestion(d.next_question);state.generationKey=null;
  }
  $("btn-continue").onclick=()=>run(async()=>{
    if(state.readyToGenerate&&state.editIndex===null) {
      if($("intake-answer").value.trim()) {
        const d=await post(draftPath()+"/answer",{category_key:"final_note",question_text:"Final note",answer_text:$("intake-answer").value,skipped:false});
        state.qaHistory=d.qa_history;applyQuestion(d.next_question);
      }
      if(state.readyToGenerate) await generateStrategy();
    } else await answer();
  });
  $("btn-skip").onclick=()=>run(()=>answer(true));
  $("btn-back").onclick=()=>{
    if(state.busy||!state.qaHistory.length)return;
    const idx=state.editIndex===null?state.qaHistory.length-1:Math.max(0,state.editIndex-1);
    state.editIndex=idx;const prev=state.qaHistory[idx];
    $("intake-question").textContent=prev.question_text;$("intake-answer").value=prev.answer_text||"";
    $("btn-continue").textContent="Save Edit & Continue";$("btn-skip").classList.add("hidden");
    $("ac-progress-label").textContent="Editing Question "+(idx+1);
  };
  $("btn-dictate").onclick=()=>{
    if(recognition){recognition.stop();return;}
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR){error("Voice dictation is not supported in this browser.",null);return;}
    try {
      const rec=new SR();recognition=rec;rec.lang=navigator.language||"en-US";
      const reset=()=>{if(recognition!==rec)return;recognition=null;$("btn-dictate").textContent="Dictate";};
      rec.onresult=e=>{
        // Only final speech results from the active question; preserve typed text.
        if(recognition!==rec)return;
        const parts=[];
        for(let i=e.resultIndex;i<e.results.length;i++)if(e.results[i].isFinal)parts.push(e.results[i][0].transcript);
        if(parts.length)$("intake-answer").value+=($("intake-answer").value?" ":"")+parts.join(" ");
      };
      rec.onend=reset;
      rec.onerror=()=>{if(recognition!==rec)return;reset();error("Voice dictation unavailable. You can still type your answer.",null);};
      rec.start();$("btn-dictate").textContent="Stop Dictation";
    } catch {recognition=null;$("btn-dictate").textContent="Dictate";error("Voice dictation unavailable. You can still type your answer.",null);}
  };
  $("btn-new-goal").onclick=()=>run(startNewDraft);
  $("btn-new-from-workspace").onclick=()=>run(startNewDraft);
  $("btn-goals").onclick=()=>run(()=>boot(false));
  $("btn-overview-back").onclick=()=>run(()=>boot(false));
  async function generateStrategy() {
    state.generationKey ||= crypto.randomUUID();
    showView("view-processing");$("ac-save-state").textContent="Generating…";
    try {
      const res=await post(draftPath()+"/generate",{idempotency_key:state.generationKey});
      state.goalId=res.goal_id;state.proposalId=res.proposal_id;renderOverview(res.payload,res.review);
    } catch(e) {showView("view-intake");throw e;}
  }

  function dialog(name, fields, submit, submitLabel="Save") {
    const d=$("ac-form-dialog"), f=$("ac-dialog-form"), target=$("ac-dialog-fields");
    $("ac-dialog-title").textContent=name; $("ac-dialog-submit").textContent=submitLabel;
    $("ac-dialog-error").classList.add("hidden");
    target.replaceChildren();
    for(const field of fields) {
      const input=el(field.type==="textarea"?"textarea":"input",null,"ac-field");
      if(field.type!=="textarea")input.type=field.type||"text";
      input.id="ac-dialog-"+field.key;input.name=field.key;input.required=!!field.required;
      if(field.type==="number")input.step="any";
      if(field.value!==undefined&&field.value!==null) input.value=field.value;
      const label=el("label",field.label);label.htmlFor=input.id;target.append(label,input);
    }
    f.onsubmit=async event=>{
      event.preventDefault();
      if(state.busy)return;
      const values=Object.fromEntries(new FormData(f));
      setBusy(true);$("ac-dialog-submit").disabled=true;$("ac-dialog-error").classList.add("hidden");
      try {await submit(values);d.close();} catch(e){$("ac-dialog-error").textContent=e.message;$("ac-dialog-error").classList.remove("hidden");}
      finally {setBusy(false);$("ac-dialog-submit").disabled=false;}
    };
    $("ac-dialog-cancel").onclick=()=>{if(!state.busy)d.close();};
    if(!d.open)d.showModal();
  }
  function revise(action, label) {
    dialog(label,[{key:"notes",label:"What would you like to change?",type:"textarea",required:true}],async v=>{
      const res=await post(goalPath()+"/proposals/"+encodeURIComponent(state.proposalId)+"/revise",{revision_action:action,notes:v.notes});
      state.proposalId=res.proposal_id;renderOverview(res.payload,res.review);
    },"Revise Strategy");
  }
  function research(fromReview=false) {
    dialog("Research Something for Me",[{key:"query_text",label:"Research question",type:"textarea",required:true}],async v=>{
      const res=await post(goalPath()+"/research",v);
      if(fromReview) {
        state.overview.p.research_references=[...(state.overview.p.research_references||[]),res];
        renderOverview(state.overview.p,state.overview.review);
      } else await openWorkspace(state.goalId,true);
    },"Research");
  }
  const revisionChips=()=>group(...[["add_milestone","Add More Milestones"],["break_down","Break My Steps Down Further"],
    ["adjust_timeline","Adjust My Timeline"],["explore_strategy","Explore Another Strategy"],["curate_routines","Curate or Modify Supporting Routines"]]
      .map(([a,b])=>chip(b,()=>revise(a,b))));
  function researchCards(records) {
    if(!records?.length)return [p("No saved research yet.")];
    return records.map(r=>card(title(r.query_text),p(r.synthesis),p(r.implications||""),p(r.limitations||""),...(r.is_fixture?[p("Test fixture — not live web research.")]:[]),
      ...(r.sources||[]).filter(s=>{try{return new URL(s.url).protocol==="https:";}catch{return false;}}).map(s=>{
        const a=link(s.title||"View source",s.url);a.target="_blank";a.rel="noopener noreferrer";return a;
      })));
  }
  function renderOverview(plan, review) {
    state.overview={p:plan,review};showView("view-overview");$("ac-progress-label").textContent="Collaborative Strategy Review";$("ac-save-state").textContent="Proposal saved";
    const v=$("view-overview");v.replaceChildren(
      heading("1. Goal Title & Exact Objective"),card(title(plan.goal_title),p(plan.exact_objective)),
      heading("2. Original Intake Record"),...((plan.intake_record||[]).map(q=>card(title("Q"+q.sequence_num+": "+q.question_text),p(q.answer_text||"[Skipped]")))),
      heading("3. Starting Position & Completed Work"),card(p("Start: "+plan.starting_position),p("Completed: "+plan.completed_work)),
      heading("4. Success Criteria & Target Date"),card(p(plan.success_criteria),p("Target: "+(plan.target_date||"Not yet dated"))),
      heading("5. Recommended Strategy & Rationale"),card(p(plan.recommended_strategy),p(plan.rationale)),
      heading("6. Ordered Milestones"),...(plan.milestones||[]).map(m=>card(title(m.title),p(m.due_date?"Due "+m.due_date:"Unscheduled"),p("Criteria: "+m.completion_criteria))),
      heading("7. Concrete Actions"),...(plan.actions||[]).map(a=>card(title(a.title),p(a.deliverable),p(a.scheduled_date||"Unscheduled"))),
      heading("8. Supporting Recurring Routines"),...(plan.routines||[]).map(r=>card(title(r.name),p(r.recurrence_rule),list((r.steps||[]).map(s=>s.title)))),
      heading("9. Resources & Genuine Requirements"),card(p(plan.resources_and_requirements)),
      heading("10. Obstacles & Contingencies"),...(plan.obstacles_and_contingencies||[]).map(o=>card(title(o.obstacle),p(o.contingency))),
      heading("11. Measurements"),...(plan.measurements||[]).map(m=>card(title(m.metric_name),p("Baseline: "+(m.baseline_value??"Unknown")+" | Target: "+(m.target_value??"TBD")+" "+(m.unit||"")))),
      heading("12. Proposed Execution Calendar"),...(plan.proposed_calendar||[]).map(e=>card(title(e.title),p(e.date))),
      heading("13. Research & Saved Sources"),...researchCards(plan.research_references),
      heading("14. Collaborative Review ("+(review.passed?"Validated":"Needs Review")+")"),revisionChips(),chip("Research Something for Me",()=>research(true)),...(state.approvedVersionId?[chip("Return to Current Approved Strategy",()=>openWorkspace(state.goalId,true))]:[]));
  }
  $("btn-approve-strategy").onclick=()=>run(async()=>{
    await post(goalPath()+"/approve",{proposal_id:state.proposalId});await openWorkspace(state.goalId,true);
  });
  function completion(item,type) {
    const label=el("label",null,"ac-check");
    const check=el("input");check.type="checkbox";check.checked=item.completed??item.status==="completed";
    check.onchange=()=>{const intended=check.checked;run(async()=>{try{await post(goalPath()+"/complete",{item_type:type,item_id:item.id,completed:intended});await openWorkspace(state.goalId,true);}
      catch(e){check.checked=!intended;throw e;}});};
    return append(label,check,el("span",item.title));
  }
  function statusChange(status) {return async()=>{await api(goalPath()+"/status",{method:"PATCH",body:JSON.stringify({status})});if(status==="deleted")await boot(false);else await openWorkspace(state.goalId,true);};}
  function deleteGoal(){dialog("Remove Saved Goal",[],async()=>{await statusChange("deleted")();},"Remove Goal");}
  function note() {dialog("Goal Notes",[{key:"content",label:"Note or update",type:"textarea",required:true}],async v=>{await post(goalPath()+"/notes",v);await openWorkspace(state.goalId,true);});}
  function milestone() {dialog("Add Milestone",[{key:"title",label:"Milestone title",required:true},{key:"description",label:"Description",type:"textarea"},{key:"due_date",label:"Due date",type:"date"},{key:"completion_criteria",label:"Completion criteria",type:"textarea",required:true}],async v=>{v.due_date ||= null;await post(goalPath()+"/milestones",v);await openWorkspace(state.goalId,true);});}
  function measurement() {dialog("Record Measurement",[{key:"metric_name",label:"Metric",required:true},{key:"baseline_value",label:"Baseline",type:"number"},{key:"current_value",label:"Current value",type:"number"},{key:"target_value",label:"Target",type:"number"},{key:"unit",label:"Unit"},{key:"observation_method",label:"Observation method",type:"textarea"}],async v=>{for(const k of ["baseline_value","current_value","target_value"])v[k]=v[k]===""?null:Number(v[k]);await post(goalPath()+"/measurements",v);await openWorkspace(state.goalId,true);});}
  async function openWorkspace(id,showApproved=false) {
    const sameWorkspace=state.goalId===id&&!$("view-workspace").classList.contains("hidden");
    const openSections=sameWorkspace?new Set([...$("view-workspace").querySelectorAll("details[open]>summary")].map(x=>x.textContent)):null;
    const previousScroll=sameWorkspace?$("ac-center").scrollTop:0;
    const w=await api(base+"/goals/"+encodeURIComponent(id));state.goalId=id;state.approvedVersionId=w.goal.active_version_id;
    if(w.current_proposal?.status==="proposed"&&(!showApproved||!state.approvedVersionId)) {state.proposalId=w.current_proposal.proposal_id;renderOverview(w.current_proposal.payload,w.current_proposal.review);return;}
    state.proposalId=w.current_proposal?.proposal_id||null;
    showView("view-workspace");$("ac-progress-label").textContent="Living Goal Workspace";$("ac-save-state").textContent="Saved";
    const progress=el("progress",null,"ac-progress");progress.max=100;
    const planPct=w.progress.execution_completion_pct;
    if(planPct===null){progress.hidden=true;}else{progress.value=planPct;}
    progress.setAttribute("aria-label","Milestones and actions completed");
    const done=new Set(w.actions.filter(a=>a.status==="completed").map(a=>a.id));
    const next=w.actions.find(a=>a.status!=="completed"&&(a.dependency_ids||[]).every(id=>done.has(id)));
    const activeVersion=w.versions.find(v=>v.id===w.goal.active_version_id);
    const active=activeVersion?.snapshot;
    $("view-workspace").replaceChildren(
      accordion("1. Goal and Current Strategy",true,card(title(w.goal.title),p(w.goal.objective_text),p("Target: "+(w.goal.target_date||"Unscheduled")),p(active?.recommended_strategy||""),p(w.goal.success_criteria||""),p(activeVersion?"Approved start: "+activeVersion.approved_start_date:""),...(w.current_proposal?.status==="proposed"?[chip("Review Pending Revision",()=>openWorkspace(state.goalId))]:[]))),
      accordion("2. Progress and Next Action",true,card(p("Milestones: "+w.progress.milestones_completed+"/"+w.progress.milestones_total+" | Actions: "+w.progress.actions_completed+"/"+w.progress.actions_total),progress,p(planPct===null?"No finite plan items yet.":planPct+"% plan items completed ("+w.progress.execution_completed+"/"+w.progress.execution_total+")"),p(w.progress.task_completion_pct+"% action completion"),p("Recorded routine completions: "+w.progress.routine_step_completions),p(next?"Next action: "+next.title:w.actions.some(a=>a.status!=="completed")?"Pending actions remain; prerequisites are not complete.":"No pending dated action.")),...w.measurements.filter((m,i,all)=>all.findIndex(x=>x.metric_name===m.metric_name)===i).map(m=>card(title(m.metric_name),p("Baseline: "+(m.baseline_value??"Unknown")+" · Current: "+(m.current_value??"Unknown")+" · Target: "+(m.target_value??"Unknown")+" "+m.unit))),chip("Record Measurement",measurement),...(w.measurements.length?[accordion("Measurement History",false,...w.measurements.map(m=>card(title(m.metric_name),p(m.recorded_at?.slice(0,10)||""),p("Baseline: "+(m.baseline_value??"Unknown")+" · Current: "+(m.current_value??"Unknown")+" · Target: "+(m.target_value??"Unknown")+" "+m.unit),p(m.observation_method||""))))]:[])),
      accordion("3. Milestones and Dated Actions",false,...w.milestones.map(m=>card(completion(m,"milestone"),p(m.due_date||"Unscheduled"),p(m.completion_criteria))),...w.actions.map(a=>card(completion(a,"dated_action"),p(a.scheduled_date||"Unscheduled"),p(a.deliverable))),chip("Add Milestone",milestone),...(w.calendar||[]).map(e=>card(title(e.title),p(e.date+" · "+e.status)))),
      accordion("4. Supporting Routines",false,...w.routines.map(r=>card(title(r.name),p(r.recurrence_rule+(r.start_date?" · Starts "+r.start_date:"")),p(r.scheduled_today?"Scheduled today ("+w.local_date+")":"Not scheduled today ("+w.local_date+")"),...r.steps.map(s=>completion(s,"routine_step"))))),
      accordion("5. Research & Documents",false,...researchCards(w.research),chip("Research Something for Me",()=>research(false)),group(...[["complete_overview","Overview PDF"],["intake_qa","Intake PDF"],["approved_strategy","Approved Strategy PDF"],["research_report","Research PDF"],["milestone_detail","Milestone Detail PDF"]].map(([a,b])=>link(b,goalPath()+"/exports/"+a)))),
      accordion("6. Notes and Updates",false,...w.notes.map(n=>card(p(n.content))),chip("Add Goal Note",note)),
      accordion("7. Review and Adjust Strategy",false,p("Plan versions saved: "+w.versions.length),...w.versions.map(v=>accordion("Approved version "+v.version_number,false,p("Start: "+v.approved_start_date),p(v.snapshot?.recommended_strategy||""),p(v.snapshot?.rationale||""),...((v.snapshot?.milestones||[]).map(m=>card(title(m.title),p(m.completion_criteria),p(m.due_date||"Unscheduled")))),...((v.snapshot?.actions||[]).map(a=>card(title(a.title),p(a.deliverable),p(a.scheduled_date||"Unscheduled")))),...((v.snapshot?.routines||[]).map(r=>card(title(r.name),p(r.recurrence_rule),list((r.steps||[]).map(s=>s.title))))))),...w.revisions.map(r=>card(p(r.summary))),...(state.proposalId?[revisionChips()]:[])),
      accordion("8. Goal Management",false,p("Current status: "+w.goal.status),group(chip("Resume Active Goal",statusChange("active")),chip("Pause",statusChange("paused")),chip("Mark Complete",statusChange("completed")),chip("Archive",statusChange("archived")),chip("Remove Saved Goal",deleteGoal)))
    );
    if(openSections){
      $("view-workspace").querySelectorAll("details").forEach(d=>{d.open=openSections.has(d.querySelector("summary")?.textContent);});
      $("ac-center").scrollTop=previousScroll;
    }
  }
  run(boot);
})();
