(() => {
  const headers = () => ({ "Content-Type": "application/json" });
  const toLocalISO = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const todayISO = () => toLocalISO(new Date());
  let selectedDate = todayISO();
  let editingRoutineId = null;
  const $ = (id) => document.getElementById(id);

  function el(tag, attrs = {}, text = "") {
    const node = document.createElement(tag);
    Object.entries(attrs).forEach(([k, v]) => {
      if (k === "className") node.className = v;
      else node.setAttribute(k, v);
    });
    if (text) node.textContent = text;
    return node;
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, { ...opts, credentials: "same-origin", headers: { ...headers(), ...(opts.headers || {}) } });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  }

  function renderDateStrip() {
    const strip = $("dc-date-strip");
    strip.replaceChildren();
    const base = new Date(selectedDate + "T12:00:00");
    for (let i = -3; i <= 3; i++) {
      const d = new Date(base);
      d.setDate(base.getDate() + i);
      const iso = toLocalISO(d);
      const btn = el("button", { type: "button", className: "dc-day-btn" + (iso === selectedDate ? " active" : "") },
        d.toLocaleDateString(undefined, { weekday: "short", day: "numeric" }));
      btn.onclick = () => { selectedDate = iso; loadDay(); };
      strip.appendChild(btn);
    }
    $("dc-date-picker").value = selectedDate;
  }

  async function loadDay() {
    renderDateStrip();
    const data = await api(`/api/daily-routines/day?target_date=${encodeURIComponent(selectedDate)}`);
    const label = selectedDate === todayISO() ? "Today's Progress" : `Progress for ${selectedDate}`;
    $("dc-progress-heading").textContent = `${label}: ${data.progress.completed} / ${data.progress.total} (${data.progress.percent}%)`;
    $("dc-progress-fill").style.width = `${data.progress.percent}%`;

    const rList = $("dc-routines-list");
    rList.replaceChildren();
    if (!data.routine_groups.length) rList.appendChild(el("p", {}, "No recurring routines scheduled for this date."));

    data.routine_groups.forEach((rg) => {
      const det = el("details", { className: "dc-routine-group", open: "open" });
      const sum = el("summary");
      sum.appendChild(el("span", {}, `${rg.name} (${rg.recurrence_rule})`));
      const right = el("span", { style: "display:flex;gap:8px;align-items:center;" });
      right.appendChild(el("span", {}, `${rg.completed_count}/${rg.total_count}`));
      const editBtn = el("button", { type: "button", className: "dc-day-btn" }, "Edit");
      editBtn.onclick = (e) => {
        e.preventDefault();
        editingRoutineId = rg.id;
        $("rt-name").value = rg.name;
        $("rt-rule").value = rg.recurrence_rule;
        $("rt-steps").value = rg.steps.map((s) => s.title).join("\n");
        $("dc-routine-dialog").showModal();
      };
      const delBtn = el("button", { type: "button", className: "dc-day-btn" }, "Delete");
      delBtn.onclick = async (e) => {
        e.preventDefault();
        if (!confirm(`Delete routine "${rg.name}"?`)) return;
        await api(`/api/daily-routines/${encodeURIComponent(rg.id)}`, { method: "DELETE" });
        loadDay();
      };
      right.append(editBtn, delBtn);
      sum.appendChild(right);
      det.appendChild(sum);

      rg.steps.forEach((st) => {
        const row = el("label", { className: "dc-step-row" });
        const cb = el("input", { type: "checkbox" });
        cb.checked = !!st.completed;
        cb.onchange = async () => {
          await api("/api/daily-routines/complete", {
            method: "POST",
            body: JSON.stringify({
              item_type: "routine_step", item_id: st.id, routine_id: rg.id,
              goal_id: rg.goal_id, local_date: selectedDate, completed: cb.checked,
            }),
          });
          loadDay();
        };
        row.append(cb, el("span", {}, st.title));
        det.appendChild(row);
      });
      rList.appendChild(det);
    });

    const aList = $("dc-dated-actions-list");
    aList.replaceChildren();
    if (!data.dated_goal_actions.length) aList.appendChild(el("p", {}, "No dated goal actions scheduled for this date."));
    data.dated_goal_actions.forEach((act) => {
      const row = el("label", { className: "dc-step-row" });
      const cb = el("input", { type: "checkbox" });
      cb.checked = !!act.completed;
      cb.onchange = async () => {
        await api("/api/daily-routines/complete", {
          method: "POST",
          body: JSON.stringify({
            item_type: "dated_action", item_id: act.action_id,
            goal_id: act.goal_id, local_date: selectedDate, completed: cb.checked,
          }),
        });
        loadDay();
      };
      row.append(cb, el("span", {}, act.title));
      aList.appendChild(row);
    });

    const mList = $("dc-milestones-list");
    mList.replaceChildren();
    if (!data.upcoming_milestones.length) mList.appendChild(el("p", {}, "No upcoming milestones."));
    data.upcoming_milestones.forEach((m) => {
      mList.appendChild(el("div", { style: "padding:6px 0;" }, `${m.event_date}: ${m.title}`));
    });

    const hList = $("dc-history-list");
    hList.replaceChildren();
    if (!data.completion_history.length) hList.appendChild(el("p", {}, "No completions recorded yet."));
    data.completion_history.forEach((h) => {
      hList.appendChild(el("div", { style: "font-size:14px;" }, `${h.local_date} — ${h.item_type} completed`));
    });
  }

  $("dc-templates-btn").onclick = async () => {
    const dlg = $("dc-template-dialog");
    const data = await api("/api/daily-routines/presets");
    const body = dlg.querySelector("p") || el("p");
    body.textContent = data.connected
      ? `Select any of ${data.count} approved ANEIRA routine templates to customize and save.`
      : data.contract;
    dlg.showModal();
  };

  $("dc-date-picker").onchange = (e) => { selectedDate = e.target.value || todayISO(); loadDay(); };
  $("dc-today-btn").onclick = () => { selectedDate = todayISO(); loadDay(); };
  $("dc-new-routine-btn").onclick = () => { editingRoutineId = null; $("rt-name").value = ""; $("rt-steps").value = ""; $("dc-routine-dialog").showModal(); };
  $("rt-cancel-btn").onclick = () => $("dc-routine-dialog").close();
  $("tpl-close-btn").onclick = () => $("dc-template-dialog").close();
  $("rt-save-btn").onclick = async () => {
    const name = $("rt-name").value.trim();
    const rule = $("rt-rule").value;
    const steps = $("rt-steps").value.split("\n").map((s) => s.trim()).filter(Boolean);
    if (!name) return;
    if (editingRoutineId) {
      await api(`/api/daily-routines/${encodeURIComponent(editingRoutineId)}`, {
        method: "PATCH",
        body: JSON.stringify({ name, recurrence_rule: rule, steps }),
      });
    } else {
      await api("/api/daily-routines", {
        method: "POST",
        body: JSON.stringify({ name, recurrence_rule: rule, start_date: selectedDate, steps }),
      });
    }
    $("dc-routine-dialog").close();
    editingRoutineId = null;
    loadDay();
  };

  loadDay();
})();
