(() => {
  const headers = () => ({
    "Content-Type": "application/json",
  });
  const esc = (val) => String(val ?? "").replace(/[&<>"']/g, (ch) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]
  ));

  const state = {
    draftId: null,
    goalId: null,
    proposalId: null,
    qaHistory: [],
    currentQuestion: null,
    readyToGenerate: false,
    editIndex: null,
  };

  const $ = (id) => document.getElementById(id);

  function showView(viewId) {
    ["view-entry", "view-intake", "view-processing", "view-overview", "view-workspace"].forEach((id) => {
      $(id).classList.toggle("hidden", id !== viewId);
    });
    $("intake-controls").classList.toggle("hidden", viewId !== "view-intake");
    $("intake-extra-controls").classList.toggle("hidden", viewId !== "view-intake");
    $("entry-controls").classList.toggle("hidden", viewId !== "view-entry");
    $("overview-controls").classList.toggle("hidden", viewId !== "view-overview");
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, { ...opts, credentials: "same-origin", headers: { ...headers(), ...(opts.headers || {}) } });
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(txt || `Request failed (${res.status})`);
    }
    return res.json();
  }

  async function boot() {
    try {
      const entry = await api("/api/achievement/entry-state");
      if (!entry.has_saved_goals && !entry.has_unfinished_drafts) {
        await startNewDraft();
        return;
      }
      renderEntry(entry);
    } catch (e) {
      $("ac-save-state").textContent = "Connection error — retry";
    }
  }

  function renderEntry(entry) {
    showView("view-entry");
    $("ac-progress-label").textContent = "Saved Goals & Drafts";
    const dList = $("entry-drafts-list");
    dList.innerHTML = "";
    entry.drafts.forEach((d) => {
      const div = document.createElement("div");
      div.className = "ac-list-item";
      div.innerHTML = `<strong>Unfinished Draft</strong> (${d.current_step_index} answers) <button class="ac-chip-btn" type="button">Resume Draft</button>`;
      div.querySelector("button").onclick = () => resumeDraft(d.id);
      dList.appendChild(div);
    });

    const gList = $("entry-goals-list");
    gList.innerHTML = "";
    entry.goals.forEach((g) => {
      const div = document.createElement("div");
      div.className = "ac-list-item";
      div.innerHTML = `<strong>${esc(g.title)}</strong> (${esc(g.status)})<br/><button class="ac-chip-btn" type="button">Open Workspace</button>`;
      div.querySelector("button").onclick = () => openWorkspace(g.id);
      gList.appendChild(div);
    });
  }

  async function startNewDraft() {
    const data = await api("/api/achievement/drafts", {
      method: "POST",
      body: JSON.stringify({ timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "America/New_York" }),
    });
    state.draftId = data.draft_id;
    state.qaHistory = [];
    state.editIndex = null;
    applyQuestion(data.next_question);
    showView("view-intake");
  }

  async function resumeDraft(draftId) {
    const data = await api(`/api/achievement/drafts/${draftId}`);
    state.draftId = data.draft_id;
    state.qaHistory = data.qa_history || [];
    state.editIndex = null;
    applyQuestion(data.next_question);
    showView("view-intake");
  }

  function applyQuestion(q) {
    state.currentQuestion = q;
    state.readyToGenerate = !!q.ready_to_generate;
    if (q.ready_to_generate) {
      $("intake-question").textContent = "All essential intake context is saved. Ready to generate your strategy.";
      $("intake-answer").value = "";
      $("intake-answer").placeholder = "Optionally add any final note before generating...";
      $("btn-continue").textContent = "Generate My Strategy";
      $("ac-progress-label").textContent = `${state.qaHistory.length} answers saved — Ready`;
    } else {
      $("intake-question").textContent = q.question_text;
      $("intake-answer").value = "";
      $("btn-continue").textContent = "Continue";
      $("ac-progress-label").textContent = `Question ${state.qaHistory.length + 1}`;
      $("btn-skip").classList.toggle("hidden", !!q.is_required);
    }
    $("ac-save-state").textContent = "Draft saved";
  }

  $("btn-continue").onclick = async () => {
    $("intake-error").classList.add("hidden");
    if (state.readyToGenerate && state.editIndex === null) {
      await generateStrategy();
      return;
    }
    const answer = $("intake-answer").value.trim();
    const targetQ = state.editIndex !== null ? state.qaHistory[state.editIndex] : state.currentQuestion;
    if (!answer && targetQ.is_required) {
      $("intake-error").textContent = "Please provide an answer before continuing.";
      $("intake-error").classList.remove("hidden");
      return;
    }
    try {
      const data = await api(`/api/achievement/drafts/${state.draftId}/answer`, {
        method: "POST",
        body: JSON.stringify({
          category_key: targetQ.category_key,
          question_text: targetQ.question_text,
          answer_text: answer,
          skipped: false,
          sequence_num: state.editIndex !== null ? targetQ.sequence_num : undefined,
        }),
      });
      state.qaHistory = data.qa_history;
      state.editIndex = null;
      applyQuestion(data.next_question);
    } catch (e) {
      $("intake-error").textContent = "Save failed. Your text is preserved — retry.";
      $("intake-error").classList.remove("hidden");
    }
  };

  $("btn-skip").onclick = async () => {
    if (!state.currentQuestion || state.currentQuestion.is_required) return;
    const data = await api(`/api/achievement/drafts/${state.draftId}/answer`, {
      method: "POST",
      body: JSON.stringify({
        category_key: state.currentQuestion.category_key,
        question_text: state.currentQuestion.question_text,
        answer_text: "",
        skipped: true,
      }),
    });
    state.qaHistory = data.qa_history;
    applyQuestion(data.next_question);
  };

  $("btn-back").onclick = () => {
    if (state.qaHistory.length === 0) return;
    const idx = state.editIndex === null ? state.qaHistory.length - 1 : Math.max(0, state.editIndex - 1);
    state.editIndex = idx;
    const prev = state.qaHistory[idx];
    $("intake-question").textContent = prev.question_text;
    $("intake-answer").value = prev.answer_text || "";
    $("btn-continue").textContent = "Save Edit & Continue";
    $("ac-progress-label").textContent = `Editing Question ${idx + 1}`;
  };

  $("btn-dictate").onclick = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      $("intake-error").textContent = "Voice dictation is not supported in this browser.";
      $("intake-error").classList.remove("hidden");
      return;
    }
    const rec = new SR();
    rec.lang = "en-US";
    rec.onresult = (e) => {
      const text = e.results[0][0].transcript;
      $("intake-answer").value += ($("intake-answer").value ? " " : "") + text;
    };
    rec.start();
  };

  $("btn-new-goal").onclick = () => startNewDraft();

  async function generateStrategy() {
    showView("view-processing");
    $("ac-save-state").textContent = "Generating...";
    try {
      const res = await api(`/api/achievement/drafts/${state.draftId}/generate`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      state.goalId = res.goal_id;
      state.proposalId = res.proposal_id;
      renderOverview(res.payload, res.review);
    } catch (e) {
      showView("view-intake");
      $("intake-error").textContent = "Generation failed — draft preserved. Click Generate My Strategy to retry.";
      $("intake-error").classList.remove("hidden");
    }
  }

  function renderOverview(p, review) {
    showView("view-overview");
    $("ac-progress-label").textContent = "Collaborative Strategy Review";
    const el = $("view-overview");
    const qaHtml = (p.intake_record || []).map((q) => `<div><strong>Q${esc(q.sequence_num)}:</strong> ${esc(q.question_text)}<br/><em>${esc(q.answer_text || "[Skipped]")}</em></div>`).join("<br/>");
    const msHtml = (p.milestones || []).map((m) => `<div class="ac-list-item"><strong>${esc(m.title)}</strong> ${m.due_date ? `(Due ${esc(m.due_date)})` : ""}<br/>Criteria: ${esc(m.completion_criteria)}</div>`).join("");
    const actHtml = (p.actions || []).map((a) => `<li>${esc(a.title)} ${a.scheduled_date ? `[${esc(a.scheduled_date)}]` : "[Unscheduled]"}</li>`).join("");
    const rtHtml = (p.routines || []).map((r) => `<div class="ac-list-item"><strong>${esc(r.name)}</strong> (${esc(r.recurrence_rule)})<ul>${(r.steps || []).map((s) => `<li>${esc(s.title)}</li>`).join("")}</ul></div>`).join("");

    el.innerHTML = `
      <h3 class="ac-section-heading">1. Goal Title &amp; Exact Objective</h3>
      <p><strong>${esc(p.goal_title)}</strong><br/>${esc(p.exact_objective)}</p>
      <h3 class="ac-section-heading">2. Original Intake Record</h3>
      ${qaHtml}
      <h3 class="ac-section-heading">3. Starting Position &amp; Completed Work</h3>
      <p>Start: ${esc(p.starting_position)}<br/>Completed: ${esc(p.completed_work)}</p>
      <h3 class="ac-section-heading">4. Success Criteria &amp; Target Date</h3>
      <p>${esc(p.success_criteria)}<br/>Target: ${esc(p.target_date || "Not yet dated")}</p>
      <h3 class="ac-section-heading">5. Recommended Strategy &amp; Rationale</h3>
      <p>${esc(p.recommended_strategy)}<br/><em>${esc(p.rationale)}</em></p>
      <h3 class="ac-section-heading">6. Ordered Milestones</h3>${msHtml}
      <h3 class="ac-section-heading">7. Concrete Actions</h3><ul>${actHtml}</ul>
      <h3 class="ac-section-heading">8. Supporting Recurring Routines</h3>${rtHtml}
      <h3 class="ac-section-heading">9. Resources &amp; Genuine Requirements</h3><p>${esc(p.resources_and_requirements)}</p>
      <h3 class="ac-section-heading">10. Obstacles &amp; Contingencies</h3>
      ${(p.obstacles_and_contingencies || []).map((o) => `<p><strong>${esc(o.obstacle)}:</strong> ${esc(o.contingency)}</p>`).join("")}
      <h3 class="ac-section-heading">11. Measurements</h3>
      ${(p.measurements || []).map((m) => `<p>${esc(m.metric_name)} — Baseline: ${esc(m.baseline_value ?? "Unknown")} | Target: ${esc(m.target_value ?? "TBD")}</p>`).join("")}
      <h3 class="ac-section-heading">12. Proposed Execution Calendar</h3>
      <p>${(p.proposed_calendar || []).length} dated items ready upon approval (none added yet).</p>
      <h3 class="ac-section-heading">13. Research &amp; Saved Sources</h3>
      <p>${(p.research_references || []).length} saved research record(s).</p>
      <h3 class="ac-section-heading">14. Collaborative Review (${review.passed ? "Validated" : "Needs Review"})</h3>
      <div class="ac-chip-actions">
        <button class="ac-chip-btn" onclick="window._acRevise('add_milestone')">Add More Milestones</button>
        <button class="ac-chip-btn" onclick="window._acRevise('break_down')">Break My Steps Down Further</button>
        <button class="ac-chip-btn" onclick="window._acRevise('adjust_timeline')">Adjust My Timeline</button>
        <button class="ac-chip-btn" onclick="window._acRevise('explore_strategy')">Explore Another Strategy</button>
        <button class="ac-chip-btn" onclick="window._acRevise('curate_routines')">Curate or Modify Supporting Routines</button>
        <button class="ac-chip-btn" onclick="window._acResearch()">Research Something for Me</button>
        <a class="ac-chip-btn" href="/daily-routines">Review Daily Check-Off</a>
      </div>
    `;
  }

  window._acRevise = async (action) => {
    const notes = prompt(`Enter details for "${action.replace("_", " ")}":`) || "";
    const res = await api(`/api/achievement/goals/${state.goalId}/proposals/${state.proposalId}/revise`, {
      method: "POST",
      body: JSON.stringify({ revision_action: action, notes }),
    });
    state.proposalId = res.proposal_id;
    renderOverview(res.payload, res.review);
  };

  window._acResearch = async () => {
    const q = prompt("What should ANEIRA research for this goal?") || "";
    if (!q.trim()) return;
    await api(`/api/achievement/goals/${state.goalId}/research`, {
      method: "POST",
      body: JSON.stringify({ query_text: q }),
    });
    alert("Research saved to this goal.");
  };

  $("btn-approve-strategy").onclick = async () => {
    await api(`/api/achievement/goals/${state.goalId}/approve`, {
      method: "POST",
      body: JSON.stringify({ proposal_id: state.proposalId }),
    });
    await openWorkspace(state.goalId);
  };

  async function openWorkspace(goalId) {
    state.goalId = goalId;
    const w = await api(`/api/achievement/goals/${goalId}`);
    showView("view-workspace");
    $("ac-progress-label").textContent = "Living Goal Workspace";
    const el = $("view-workspace");
    el.innerHTML = `
      <details class="ac-accordion" open><summary>1. Goal and Current Strategy</summary>
        <p><strong>${esc(w.goal.title)}</strong><br/>${esc(w.goal.objective_text)}<br/>Target: ${esc(w.goal.target_date || "Unscheduled")}</p>
      </details>
      <details class="ac-accordion" open><summary>2. Progress and Next Action</summary>
        <p>Milestones: ${esc(w.progress.milestones_completed)}/${esc(w.progress.milestones_total)} | Actions: ${esc(w.progress.actions_completed)}/${esc(w.progress.actions_total)} (${esc(w.progress.task_completion_pct)}%)<br/>Routine completions: ${esc(w.progress.routine_step_completions)}</p>
      </details>
      <details class="ac-accordion"><summary>3. Milestones and Dated Actions</summary>
        ${w.milestones.map((m) => `<div class="ac-list-item"><strong>${esc(m.title)}</strong> (${esc(m.due_date || "Unscheduled")}) — ${esc(m.status)}</div>`).join("")}
      </details>
      <details class="ac-accordion"><summary>4. Supporting Routines</summary>
        ${w.routines.map((r) => `<div class="ac-list-item"><strong>${esc(r.name)}</strong> (${esc(r.recurrence_rule)})</div>`).join("")}
      </details>
      <details class="ac-accordion"><summary>5. Research &amp; Documents</summary>
        <div class="ac-chip-actions">
          <a class="ac-chip-btn" href="/api/achievement/goals/${encodeURIComponent(goalId)}/exports/complete_overview">Download Overview PDF</a>
          <a class="ac-chip-btn" href="/api/achievement/goals/${encodeURIComponent(goalId)}/exports/intake_qa">Download Intake PDF</a>
          <a class="ac-chip-btn" href="/api/achievement/goals/${encodeURIComponent(goalId)}/exports/research_report">Download Research PDF</a>
        </div>
      </details>
      <details class="ac-accordion"><summary>6. Notes and Updates</summary>
        ${w.notes.map((n) => `<p>${esc(n.content)}</p>`).join("") || "<p>No notes yet.</p>"}
      </details>
      <details class="ac-accordion"><summary>7. Review and Adjust Strategy</summary>
        <p>Plan versions saved: ${w.versions.length}</p>
      </details>
      <details class="ac-accordion"><summary>8. Goal Management</summary>
        <div class="ac-chip-actions">
          <button class="ac-chip-btn" onclick="window._acStatus('paused')">Pause</button>
          <button class="ac-chip-btn" onclick="window._acStatus('completed')">Mark Complete</button>
          <button class="ac-chip-btn" onclick="window._acStatus('archived')">Archive</button>
        </div>
      </details>
    `;
  }

  window._acStatus = async (status) => {
    await api(`/api/achievement/goals/${state.goalId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    openWorkspace(state.goalId);
  };

  boot();
})();
