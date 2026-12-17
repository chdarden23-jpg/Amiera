'use strict';
/* ANEIRA Achievement Intelligence: progressive disclosure in the EXISTING Goals page.
 * No edits to check-in, routine controls, master artwork, or existing goal JS.
 */
(() => {
  const root = document.getElementById('aai-intelligence');
  const todayRoot = document.getElementById('aai-today');
  if (!root || !todayRoot) return;
  const content = document.getElementById('aai-content');
  const notice = document.getElementById('aai-message');
  const localDate = () => {
    const d = new Date();
    return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
  };
  const element = (tag, text, className) => {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = String(text);
    if (className) e.className = className;
    return e;
  };
  const field = (label, name, value = '', type = 'text') => {
    const l = element('label', label);
    const input = element('input');
    input.name = name;
    input.type = type;
    if (value !== null && value !== undefined) input.value = String(value);
    l.append(input);
    return l;
  };
  const action = (text, fn, klass = '') => {
    const button = element('button', text, klass);
    button.type = 'button';
    button.onclick = async () => {
      button.disabled = true;
      try { await fn(); } catch (e) { notice.textContent = e.message; }
      finally { button.disabled = false; }
    };
    return button;
  };
  const requestId = () => (crypto.randomUUID ? crypto.randomUUID().replace(/-/g, '') :
    [Date.now().toString(36), Math.random().toString(36).slice(2)].join('_'));
  const api = '/api/goal-tracker/achievement';
  async function call(path, method = 'GET', body) {
    const response = await fetch(api + path, {
      method, credentials: 'same-origin', cache: 'no-store',
      headers: {'Content-Type': 'application/json'},
      body: body === undefined ? undefined : JSON.stringify(body)
    });
    const data = await response.json();
    if (!response.ok) {
      const details = data.detail;
      throw new Error(typeof details === 'string' ? details : 'Unable to complete this request.');
    }
    return data;
  }
  let snapshot;
  let budget = null;
  let requestSequence = 0;
  function formatProgress(goal) {
    const o = goal.outcome;
    if (o.status === 'measured') return `${o.display_percent}% measured outcome`;
    if (o.status === 'unmeasured') return 'Outcome not yet measured';
    if (o.status === 'tracked_without_percentage') return 'Maintenance tracked without a percentage';
    if (o.status === 'qualitative') return 'Qualitative outcome';
    return 'No valid outcome percentage yet';
  }
  function makeToday() {
    todayRoot.replaceChildren();
    const milestones = snapshot.milestone_progress || {completed: 0, total: 0};
    const copy = document.getElementById('aai-total-progress');
    const fill = document.getElementById('aai-progress-fill');
    if (copy) copy.textContent = milestones.total > 0
      ? `${milestones.completed} of ${milestones.total} active milestones complete`
      : `${snapshot.active_goal_count} active goal(s) · Check-In and routines connected`;
    if (fill) fill.style.width = milestones.total > 0
      ? `${Math.min(100, (milestones.completed / milestones.total) * 100)}%` : '0%';
    const label = element('p', 'Today’s priority actions', 'aai-subhead');
    todayRoot.append(label);
    if (!snapshot.focus_actions.length) {
      todayRoot.append(element('p', snapshot.active_goal_count ? 'No executable step fits the current limits. Review prerequisites or the time budget.' : 'No active goals yet.'));
      return;
    }
    const list = element('ol', undefined, 'aai-focus-list');
    for (const item of snapshot.focus_actions) {
      const li = element('li');
      li.append(element('strong', item.title), element('span', ` · ${item.minutes} min · priority ${item.priority}`));
      list.append(li);
    }
    todayRoot.append(list);
    if (snapshot.shared_routine_count) {
      todayRoot.append(element('p', `${snapshot.shared_routine_count} existing routine(s) support multiple goals; work is not duplicated.`, 'aai-muted'));
    }
    if (snapshot.member_checkin_available && snapshot.checkin_suggests_lower_load) {
      todayRoot.append(element('p', 'Today’s Check-In supports offering a smaller action. Your routine and Check-In data remain unchanged.', 'aai-muted'));
    }
  }
  function makeSettings(g) {
    const s = g.settings;
    const details = element('details', undefined, 'aai-subdetails');
    details.append(element('summary', 'Outcome definition & priorities'));
    const form = element('form', undefined, 'aai-form');
    const metric = element('label', 'Outcome measurement');
    const choice = element('select'); choice.name = 'metric_type';
    const types = [
      ['milestones','Completed milestones'],['increase','Increase toward a target'],
      ['decrease','Reduce toward a target'],['frequency','Frequency target'],
      ['duration','Duration target'],['binary','Confirmed yes/no result'],
      ['quality','Quality metric'],['maintenance','Maintain a condition'],
      ['boundary','Boundary tracking'],['exploratory','Exploratory'],
      ['composite','Composite outcome']
    ];
    for (const [value, text] of types) {
      const option = element('option', text); option.value = value;
      option.selected = s.metric_type === value; choice.append(option);
    }
    metric.append(choice); form.append(metric);
    const baseline = field('Baseline (numeric outcomes)', 'baseline', s.baseline, 'number');
    const target = field('Target (numeric outcomes)', 'target', s.target, 'number');
    for (const node of [baseline, target]) node.querySelector('input').step = 'any';
    form.append(baseline, target, field('Measurement unit', 'unit', s.unit));
    const priority = field('Personal importance (1–5)', 'importance', s.importance, 'number');
    priority.querySelector('input').min = '1'; priority.querySelector('input').max = '5';
    const minutes = field('Estimated minutes per action', 'estimated_minutes', s.estimated_minutes, 'number');
    minutes.querySelector('input').min = '1'; minutes.querySelector('input').max = '1440';
    form.append(priority, minutes);
    const syncFields = () => {
      const numeric = ['increase','decrease','frequency','duration','binary','quality'].includes(choice.value);
      baseline.hidden = !numeric || choice.value === 'binary';
      target.hidden = !numeric || choice.value === 'binary';
    };
    choice.onchange = syncFields; syncFields();
    const submit = element('button', 'Save outcome settings', 'gold');
    submit.type = 'submit';
    form.append(submit);
    form.onsubmit = async ev => {
      ev.preventDefault(); submit.disabled = true;
      try {
        const fd = new FormData(form);
        const metricType = String(fd.get('metric_type'));
        const numeric = ['increase','decrease','frequency','duration','binary','quality'].includes(metricType);
        const payload = {
          metric_type: metricType,
          baseline: metricType === 'binary' ? '0' : (numeric ? fd.get('baseline') || null : null),
          target: metricType === 'binary' ? '1' : (numeric ? fd.get('target') || null : null),
          unit: String(fd.get('unit') || ''),
          importance: Number(fd.get('importance')),
          estimated_minutes: Number(fd.get('estimated_minutes')),
          weights: {}, dependencies: {}, expected_revision: s.revision || 0
        };
        // Existing milestone weights/dependencies are retained unless edited through the API.
        payload.weights = s.weights || {};
        payload.dependencies = s.dependencies || {};
        await call('/' + encodeURIComponent(g.goal_id) + '/settings', 'PUT', payload);
        notice.textContent = 'Outcome settings saved. Original goal and routine history preserved.';
        await refresh();
      } catch (e) { notice.textContent = e.message; }
      finally { submit.disabled = false; }
    };
    details.append(form);
    return details;
  }
  function makeMeasurement(g) {
    const allowed = ['increase','decrease','frequency','duration','binary','quality'];
    if (!allowed.includes(g.metric_type)) return null;
    const detail = element('details', undefined, 'aai-subdetails');
    detail.append(element('summary', 'Record actual outcome'));
    const form = element('form', undefined, 'aai-form');
    const number = field(`Current measured value${g.measurement_unit ? ' (' + g.measurement_unit + ')' : ''}`, 'value', g.last_observation, 'number');
    number.querySelector('input').step = g.metric_type === 'binary' ? '1' : 'any';
    number.querySelector('input').required = true;
    if (g.metric_type === 'binary') { number.querySelector('input').min = '0'; number.querySelector('input').max = '1'; }
    form.append(number, field('Measurement date', 'local_date', localDate(), 'date'),
      field('Optional note', 'note'));
    const save = element('button', 'Record measured result', 'gold'); save.type = 'submit'; form.append(save);
    form.onsubmit = async ev => {
      ev.preventDefault(); save.disabled = true;
      try {
        const fd = new FormData(form);
        await call('/' + encodeURIComponent(g.goal_id) + '/measurement', 'POST', {
          request_id: requestId(), local_date: String(fd.get('local_date')),
          value: String(fd.get('value')), note: String(fd.get('note') || '')
        });
        notice.textContent = 'Measured outcome saved independently of routine completions.';
        await refresh();
      } catch (e) { notice.textContent = e.message; }
      finally { save.disabled = false; }
    };
    detail.append(form); return detail;
  }
  function makeBarrier(g) {
    const detail = element('details', undefined, 'aai-subdetails');
    detail.append(element('summary', 'Report a barrier'));
    const form = element('form', undefined, 'aai-form');
    const label = element('label', 'What blocked progress?');
    const select = element('select'); select.name = 'code';
    const types = [['time','Not enough time'],['schedule','Scheduling conflict'],
      ['clarity','Next step unclear'],['energy','Capacity today'],
      ['resources','Missing resources'],['access','Access or permission'],
      ['dependency','Waiting on a prerequisite'],['changed_plan','Goal circumstances changed'],['other','Other']];
    for (const [value, text] of types) {
      const opt = element('option', text); opt.value = value; select.append(opt);
    }
    label.append(select); form.append(label, field('Optional detail', 'note'));
    const save = element('button', 'Record barrier'); save.type = 'submit'; form.append(save);
    form.onsubmit = async ev => {
      ev.preventDefault(); save.disabled = true;
      try {
        const fd = new FormData(form);
        await call('/' + encodeURIComponent(g.goal_id) + '/barrier', 'POST', {
          request_id: requestId(), local_date: localDate(), code: String(fd.get('code')),
          note: String(fd.get('note') || '')
        });
        notice.textContent = 'Barrier recorded. Existing goals and routines remain unchanged.';
        await refresh();
      } catch (e) { notice.textContent = e.message; }
      finally { save.disabled = false; }
    };
    detail.append(form); return detail;
  }
  function makeRecommendations(g) {
    const proposals = g.recommendations.filter(p => p.decision === 'proposed');
    if (!proposals.length) return null;
    const detail = element('details', undefined, 'aai-subdetails');
    detail.append(element('summary', `Suggested adjustments (${proposals.length})`));
    for (const proposal of proposals) {
      const entry = element('section', undefined, 'aai-proposal');
      entry.append(element('p', proposal.text), element('small', proposal.evidence, 'aai-muted'));
      const actions = element('div', undefined, 'aai-buttons');
      const decide = async decision => {
        await call('/' + encodeURIComponent(g.goal_id) + '/proposal/' + proposal.id + '/decision', 'POST', {
          local_date: localDate(), decision, request_id: requestId()
        });
        notice.textContent = decision === 'accepted'
          ? 'Suggestion accepted. Use Edit Goal to authorize any permanent change.'
          : 'Suggestion dismissed. Your plan was not changed.';
        await refresh();
      };
      actions.append(action('Accept suggestion', () => decide('accepted'), 'gold'),
                     action('Dismiss', () => decide('rejected')));
      entry.append(actions); detail.append(entry);
    }
    return detail;
  }
  function makeGoal(g) {
    const section = element('section', undefined, 'aai-goal');
    section.append(element('h3', g.title || 'Untitled Goal'),
                   element('p', formatProgress(g), 'aai-subhead'));
    if (g.last_observation !== null && g.last_observation !== undefined) {
      section.append(element('p', `Latest recorded result: ${g.last_observation} ${g.measurement_unit || ''}`, 'aai-muted'));
    }
    if (g.forecast.status === 'projected') {
      section.append(element('p', `Observed-rate projection: ${g.forecast.projected_date} (${g.forecast.observed_dates} measurement dates).`, 'aai-muted'));
    }
    if (g.next_step_blocked) section.append(element('p', g.next_step_blocked, 'aai-muted'));
    else if (g.status === 'active') section.append(element('p', `Next step: ${g.next_step}`, 'aai-muted'));
    for (const part of [makeSettings(g), makeMeasurement(g), makeBarrier(g), makeRecommendations(g)]) {
      if (part) section.append(part);
    }
    return section;
  }
  function makeContent() {
    content.replaceChildren();
    const toolbar = element('div', undefined, 'aai-toolbar');
    const form = element('form', undefined, 'aai-timeform');
    const label = field('Time available today (optional minutes)', 'minutes', budget, 'number');
    const input = label.querySelector('input'); input.min = '0'; input.max = '1440';
    const button = element('button', 'Recalculate', 'gold'); button.type = 'submit';
    form.append(label, button);
    form.onsubmit = ev => { ev.preventDefault(); budget = input.value === '' ? null : Number(input.value); refresh(); };
    toolbar.append(form);
    content.append(toolbar);
    if (snapshot.blocked_goals.length) {
      content.append(element('p', `${snapshot.blocked_goals.length} goal(s) have unresolved prerequisites.`, 'aai-muted'));
    }
    for (const goal of snapshot.goals) content.append(makeGoal(goal));
    content.append(element('p', 'Measures are distinct from activity. No suggestion changes your plan without your action.', 'aai-muted'));
  }
  async function refresh() {
    const seq = ++requestSequence;
    const minutes = budget === null ? '' : '&available_minutes=' + encodeURIComponent(String(budget));
    try {
      const incoming = await call('?local_date=' + localDate() + minutes);
      if (seq !== requestSequence) return;
      snapshot = incoming;
      makeToday();
      if (root.open) makeContent();
    } catch (e) { if (seq === requestSequence) notice.textContent = e.message; }
  }
  root.addEventListener('toggle', () => { if (root.open) { if (snapshot) makeContent(); else refresh(); } });
  // Existing Goal Tracker renders independently. Its completion and undo events
  // reconstruct its list, so observe that one existing container and refresh
  // only AAI's derived information. The original tracker.js is not modified.
  const existingList = document.getElementById('goals');
  if (existingList && typeof MutationObserver !== 'undefined') {
    let pending = null;
    const observer = new MutationObserver(() => {
      if (pending !== null) clearTimeout(pending);
      pending = setTimeout(() => { pending = null; refresh(); }, 160);
    });
    observer.observe(existingList, {childList: true});
  }
  // Discover the actual member-home deep links. Never assume a URL for the
  // original protected Daily Routines or Daily Check-In pages.
  (async () => {
    const links = document.querySelectorAll('.aai-integrated-navigation a[data-aai-tool]');
    if (!links.length) return;
    try {
      const response = await fetch('/dashboard/', {credentials: 'same-origin', cache: 'no-store'});
      if (!response.ok) return;
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const anchors = [...doc.querySelectorAll('a[href]')];
      for (const link of links) {
        const type = link.dataset.aaiTool;
        const matcher = type === 'routines' ? /(?:daily\s*)?routines/i : /daily\s*check[-\s]?in/i;
        const matched = anchors.find(a => matcher.test(a.textContent || '') ||
                              matcher.test(a.getAttribute('aria-label') || ''));
        if (!matched) continue;
        const target = new URL(matched.getAttribute('href'), window.location.origin);
        if (target.origin !== window.location.origin || !target.pathname.startsWith('/dashboard/')) continue;
        link.href = target.pathname + target.search;
      }
    } catch (_) { /* /dashboard/ remains the functional fallback */ }
  })();
  refresh();
})();
