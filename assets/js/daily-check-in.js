(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const form = $("check-form");
  if (!form) return;
  const submit = form.querySelector('button[type="submit"]');
  const selected = {feelings: new Set(), focus: new Set()};
  const metrics = {};
  const controls = {};
  let dirty = false;
  let saving = false;
  let revision = null;
  let revisionDate = null;
  let pending = null;
  const endpoint = "/api/private-dashboard/universal-checkin";
  const originalLabel = submit ? submit.textContent : "Complete Check-In";

  function setText(id, text) {
    const el = $(id);
    if (el) el.textContent = text ?? "";
  }

  function choices(id, group, names) {
    const container = $(id);
    if (!container) return;
    names.forEach(name => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "art-pill";
      button.textContent = name;
      button.dataset.checkinGroup = group;
      button.dataset.checkinChoice = name;
      button.setAttribute("aria-pressed", "false");
      button.addEventListener("click", () => {
        const active = !selected[group].has(name);
        if (active) selected[group].add(name); else selected[group].delete(name);
        button.setAttribute("aria-pressed", String(active));
        dirty = true;
      });
      container.append(button);
    });
  }
  choices('feelings', 'feelings', ['Happy','Calm','Peaceful','Hopeful','Motivated','Grateful']);
  choices('extra-feelings', 'feelings', ['Proud','Inspired','Curious','Relaxed','Loved','Optimistic','Anxious','Overwhelmed','Sad','Irritable','Tired','Stressed','Frustrated','Lonely','Uncertain','Restless','Disconnected','Disappointed','Nervous','Exhausted','Conflicted','Angry','Numb']);
  choices('focus', 'focus', ['Work','Relationships','Health','Finances','Rest','Self-Care','Family']);
  choices('extra-focus', 'focus', ['Personal Growth','Education','Career','Goals','Home','Organization','Creativity','Spirituality','Healing','Social Life','Boundaries','Productivity','Business']);
  for (const [key, title] of [["energy","Energy"],["stress","Stress"],["mental_clarity","Mental Clarity"],["physical_well_being","Physical Well-Being"]]) {
    const container = $("metrics");
    if (!container) continue;
    const label = document.createElement("label");
    label.htmlFor = key;
    label.className = "metric";
    const name = document.createElement("span");
    name.textContent = title;
    const output = document.createElement("output");
    output.htmlFor = key;
    output.textContent = "—/10";
    label.append(name, output);
    const input = document.createElement("input");
    input.type = "range";
    input.id = key;
    input.min = "1";
    input.max = "10";
    input.step = "1";
    input.setAttribute("aria-valuetext", "Not selected");
    metrics[key] = null;
    controls[key] = {input, output};
    const update = () => {
      metrics[key] = Number(input.value);
      output.textContent = input.value + "/10";
      input.setAttribute("aria-valuetext", input.value + " out of 10");
      dirty = true;
    };
    input.addEventListener("input", update);
    input.addEventListener("change", update);
    container.append(label, input);
  }
  document.querySelectorAll("[data-open]").forEach(button => button.addEventListener("click", () => {
    const dialog = $(button.dataset.open);
    if (dialog) dialog.showModal();
  }));
  document.querySelectorAll("[data-close]").forEach(button => button.addEventListener("click", () => {
    const dialog = button.closest("dialog");
    if (dialog) dialog.close();
  }));
  form.addEventListener("input", () => { dirty = true; });
  form.addEventListener("change", () => { dirty = true; });

  function localContext() {
    const now = new Date();
    const local_date = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"), String(now.getDate()).padStart(2, "0")].join("-");
    return {local_date, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone};
  }

  function csrf() {
    const item = document.cookie.split("; ").find(part => part.startsWith("aneira_csrf="));
    return item ? item.slice("aneira_csrf=".length) : "";
  }

  function display(result, openDialog = false, celebrate = false) {
    setText("check-in-streak", result.checkin_streak);
    setText("daily-mirror", result.today_exists ? result.mirror_text : "");
    setText("daily-affirmation", result.today_exists ? result.affirmation_text : "");
    const dialog = $("mirror-dialog");
    const reveal = $("streak-reveal");
    const medallion = $("streak-medallion");
    const numeral = $("streak-medallion-number");
    const count = result.checkin_streak;
    const hasStreak = result.today_exists && Number.isSafeInteger(count) && count > 0;
    if (dialog) dialog.classList.remove("streak-celebrating");
    if (reveal) reveal.hidden = !hasStreak;
    if (numeral) {
      numeral.textContent = hasStreak ? String(count) : "";
      numeral.style.setProperty("--streak-digits", hasStreak ? String(String(count).length) : "1");
    }
    if (medallion) medallion.setAttribute("aria-label", hasStreak ? String(count) + " Day Streak" : "Day Streak");
    if (openDialog && result.today_exists && dialog) {
      if (!dialog.open) dialog.showModal();
      dialog.scrollTop = 0;
      if (celebrate && hasStreak) dialog.classList.add("streak-celebrating");
    }
  }

  function restore(data) {
    if (!data) return;
    for (const group of ["feelings", "focus"]) {
      selected[group].clear();
      for (const value of data[group] || []) selected[group].add(value);
      document.querySelectorAll("[data-checkin-group]").forEach(button => {
        if (button.dataset.checkinGroup === group) {
          button.setAttribute("aria-pressed", String(selected[group].has(button.dataset.checkinChoice)));
        }
      });
    }
    for (const [key, control] of Object.entries(controls)) {
      const v = data[key] ?? null;
      metrics[key] = v;
      if (v === null) {
        control.input.value = "";
        control.output.textContent = "—/10";
        control.input.setAttribute("aria-valuetext", "Not selected");
      } else {
        control.input.value = String(v);
        control.output.textContent = v + "/10";
        control.input.setAttribute("aria-valuetext", v + " out of 10");
      }
    }
    for (const [id, value] of [["sleep",data.sleep_hours],["sleep-quality",data.sleep_quality],
        ["specific-focus",data.specific_focus],["looking-forward",data.looking_forward]]) {
      const el = $(id);
      if (el) el.value = value ?? "";
    }
  }

  async function loadToday(restoreForm) {
    const context = localContext();
    const response = await fetch(endpoint + "?" + new URLSearchParams(context), {credentials: "include", cache: "no-store"});
    if (response.status === 401) throw new Error("Please sign back in to save your check-in");
    if (!response.ok) throw new Error("Unable to load check-in — retry");
    const result = await response.json();
    revision = result.revision;
    revisionDate = context.local_date;
    if (restoreForm && !dirty && result.today_exists) restore(result.checkin);
    display(result, restoreForm && !dirty);
  }

  const initialLoad = loadToday(true).catch(error => {
    if (submit && !saving) submit.textContent = error.message || "Unable to load check-in — retry";
  });

  form.addEventListener("submit", event => {
    event.preventDefault();
    if (saving) return;
    const fields = new FormData(form);
    const detail = {
      feelings: [...selected.feelings], focus: [...selected.focus], ...metrics,
      sleep_hours: fields.get("sleep") === "" ? null : Number(fields.get("sleep")),
      sleep_quality: fields.get("sleep_quality") || null,
      specific_focus: fields.get("specific_focus"),
      looking_forward: fields.get("looking_forward"),
    };
    form.dispatchEvent(new CustomEvent("aneira:check-in", {detail, bubbles: true, cancelable: true}));
  });

  form.addEventListener("aneira:check-in", async event => {
    event.preventDefault();
    if (saving) return;
    const data = event.detail;
    if (!data || !Object.values(data).some(v => v !== null && v !== "" && !(Array.isArray(v) && v.length === 0))) {
      if (submit) submit.textContent = "Complete at least one check-in input";
      return;
    }
    saving = true;
    if (submit) {
      submit.disabled = true;
      submit.textContent = "Saving…";
    }
    let message = originalLabel;
    const local = localContext();
    try {
      await initialLoad;
      if (!csrf()) await loadToday(false);
      const fingerprint = JSON.stringify({local, data});
      if (!pending || pending.fingerprint !== fingerprint) {
        pending = {fingerprint, id: crypto.randomUUID(), revision: revisionDate === local.local_date ? revision : null};
      }
      const response = await fetch(endpoint, {
        method: "POST", credentials: "include", cache: "no-store",
        headers: {"Content-Type": "application/json", "X-ANEIRA-CSRF": csrf()},
        body: JSON.stringify({...local, ...data, submission_id: pending.id, expected_revision: pending.revision}),
      });
      if (response.status === 401) throw new Error("Please sign back in to save your check-in");
      if (response.status === 409) {
        await loadToday(false);
        pending = null;
        throw new Error("Today's check-in changed — retry to update");
      }
      if (!response.ok) {
        let detail = null;
        try { detail = (await response.json()).detail; } catch (_) {}
        throw new Error(typeof detail === "string" ? detail : "Unable to save check-in — retry");
      }
      const result = await response.json();
      if (local.local_date === localContext().local_date) {
        revision = result.revision;
        revisionDate = local.local_date;
        display(result, true, response.status === 200);
      } else {
        // A request crossing local midnight was stored under its original date.
        await loadToday(false);
      }
      pending = null;
    } catch (error) {
      message = error.message === "Failed to fetch" ? "Connection unavailable — retry" : (error.message || "Unable to save check-in — retry");
    } finally {
      saving = false;
      if (submit) {
        submit.disabled = false;
        submit.textContent = message;
      }
    }
  });
})();
