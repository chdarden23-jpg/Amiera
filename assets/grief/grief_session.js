'use strict';

let griefSession;
const griefLetters = [];
const griefScores = {};

const griefHome = document.getElementById('gh-approved-home');
const griefThemeStyle = document.createElement('link');
griefThemeStyle.rel = 'stylesheet';
griefThemeStyle.href = '/assets/css/design-system.css';

function updateGriefTheme() {
  if (griefHome.hidden) {
    try {
      const saved = localStorage.getItem('aneira_hub_theme');
      document.documentElement.dataset.aneiraTheme = ['burgundy', 'charcoal', 'botanical', 'amethyst'].includes(saved) ? saved : 'burgundy';
    } catch (error) {
      console.warn('Unable to read the saved Grief Hub theme:', error);
    }
    if (!griefThemeStyle.isConnected) document.head.append(griefThemeStyle);
  } else {
    griefThemeStyle.remove();
    delete document.documentElement.dataset.aneiraTheme;
  }
}

new MutationObserver(updateGriefTheme).observe(griefHome, {attributes: true, attributeFilter: ['hidden']});
updateGriefTheme();

async function griefRequest(path, method = 'GET', payload) {
  const csrf = document.cookie.split('; ').find(item => item.startsWith('aneira_csrf='));
  const headers = payload === undefined ? {} : {'Content-Type': 'application/json'};
  if (method !== 'GET' && csrf) headers['x-aneira-csrf'] = decodeURIComponent(csrf.slice('aneira_csrf='.length));
  const response = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers,
    body: payload === undefined ? undefined : JSON.stringify(payload),
    cache: 'no-store'
  });
  const result = await response.json();
  if (!response.ok) throw Error(result.detail || `Request failed (${response.status})`);
  return result;
}

async function griefApi(path, method = 'GET', payload) {
  if (path === '/api/grief/state') {
    if (!griefSession) griefSession = await griefRequest(path);
    if (!griefSession.persisted) griefSession.vault_count = griefLetters.length;
    return griefSession;
  }
  if (path === '/api/grief/profile') {
    const result = await griefRequest(path, method, payload);
    if (result.persisted) griefSession = await griefRequest('/api/grief/state');
    griefSession.profile = {track: result.track, subtype: result.subtype};
    griefSession.context.track = result.track;
    griefSession.context.track_name = result.label;
    for (const chapter of griefSession.chapters) {
      chapter.track_application = result.track === 'B' ? chapter.track_b_application : '';
    }
    return result;
  }
  if (path === '/api/grief/chapters') {
    if (!griefSession.chapters.some(chapter => chapter.id === payload.chapter_id)) throw Error('Unknown chapter');
    if (griefSession.persisted) {
      const result = await griefRequest(path, method, payload);
      griefSession = await griefRequest('/api/grief/state');
      return result;
    }
    griefSession.completed = griefSession.completed.filter(id => id !== payload.chapter_id);
    if (payload.completed) griefSession.completed.push(payload.chapter_id);
    return {persisted: false};
  }
  if (path === '/api/grief/vault' && method === 'GET') {
    return griefSession.persisted ? griefRequest(path) : {entries: griefLetters};
  }
  if (path.startsWith('/api/grief/vault/') && method === 'DELETE') {
    if (griefSession.persisted) {
      const result = await griefRequest(path, method);
      griefSession = await griefRequest('/api/grief/state');
      return result;
    }
    const id = decodeURIComponent(path.slice('/api/grief/vault/'.length));
    const index = griefLetters.findIndex(entry => entry.id === id);
    if (index < 0) throw Error('Entry not found');
    griefLetters.splice(index, 1);
    return {deleted: true, persisted: false};
  }
  const id = crypto.randomUUID();
  const created = Date.now() / 1000;
  if (path === '/api/grief/wave') {
    if (griefSession.persisted) {
      const result = await griefRequest(path, method, {...payload, request_id: id});
      griefSession = await griefRequest('/api/grief/state');
      return result;
    }
    griefSession.logs.push({id, exercise_id: 'wave', action: 'completed', created});
    return {id, source: 'guided reset', persisted: false,
      anchor: 'Name the surface supporting your feet, loosen your shoulders, and take one slower exhale. Choose the next immediate task when you are ready.'};
  }
  if (path === '/api/grief/exercises') {
    if (griefSession.persisted) {
      const result = await griefRequest(path, method, {...payload, request_id: id});
      griefSession = await griefRequest('/api/grief/state');
      return result;
    }
    const exercise = griefSession.exercises.find(item => item.id === payload.exercise_id);
    if (!exercise) throw Error('Unknown exercise');
    const values = payload.values;
    if (exercise.id === 'oscillation' && !values.restoration_action.trim()) throw Error('Add a restoration action');
    if (exercise.id === 'letter' && payload.action !== 'delete' && !values.draft.trim()) throw Error('Write your letter first');
    if (exercise.id === 'affirmation' && (!values.source_log_id || !values.core_truth.trim())) throw Error('Choose an exercise and enter a core truth');
    if (exercise.id === 'letter' && payload.action === 'lock') {
      griefLetters.push({id, created, recipient_or_subject: values.recipient_or_subject, draft: values.draft});
    }
    if (exercise.id === 'anniversary') {
      if (!values.date) throw Error('Enter a date');
      const date = new Date(`${values.date}T00:00:00`);
      if (Number.isNaN(date.getTime())) throw Error('Enter a valid date');
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      griefSession.anniversaries.push({
        event: values.event, date: values.date, replacement: values.replacement,
        days_until: Math.round((date - today) / 86400000)
      });
    }
    const action = payload.action === 'delete' ? 'ritual_delete' : payload.action === 'extract' ? 'extracted' : payload.action === 'lock' ? 'locked' : 'completed';
    griefSession.logs.push({id, exercise_id: exercise.id, action, created});
    if (exercise.id === 'oscillation') griefSession.context.mode = values.mode;
    const truth = (values.core_truth || '').trim();
    const extracted = exercise.id === 'letter' && payload.action === 'extract' ? values.draft.trim().split('\n')[0].slice(0, 300) : null;
    return {id, deleted: payload.action === 'delete', locked: payload.action === 'lock',
      affirmation: exercise.id === 'affirmation' ? (truth.toLowerCase().startsWith('i ') ? truth : 'I can recognize ' + truth[0].toLowerCase() + truth.slice(1)) : extracted,
      persisted: false};
  }
  if (path === '/api/grief/assessments') {
    if (griefSession.persisted) {
      const result = await griefRequest(path, method, {...payload, request_id: id});
      griefSession = await griefRequest('/api/grief/state');
      return result;
    }
    const assessment = griefSession.assessment_catalog[payload.instrument];
    if (!assessment || payload.answers.length !== assessment.items.length || payload.answers.some(value => !Number.isInteger(value) || value < 0 || value > 4)) throw Error('Each answer must be 0–4');
    if (payload.instrument === 'redflag' && (payload.months_since_death === null || payload.months_since_death < 0 || payload.months_since_death > 1200)) throw Error('Enter months since the death');
    const score = payload.answers.reduce((sum, answer) => sum + answer, 0);
    const previous = griefScores[payload.instrument];
    const baseline = previous ? previous.baseline : score;
    const alert = Boolean(payload.safety_concern || (payload.instrument === 'redflag' && payload.months_since_death >= 12 && score >= 22 && payload.answers[7] >= 3));
    const notice = payload.safety_concern
      ? 'You indicated a current safety concern. If you may act on thoughts of self-harm or are in immediate danger, call 911 in the U.S. or your local emergency number. You can call or text 988 in the U.S. for immediate crisis support.'
      : alert ? 'Your responses show substantial persistent grief-related disruption. Contact a licensed mental health professional for an evaluation. If you are in immediate danger, call 911; in the U.S. you can call or text 988.' : '';
    const dimensions = {};
    if (payload.instrument === 'oscillation') {
      const loss = payload.answers.slice(0, 3).reduce((a, b) => a + b, 0);
      const avoidance = payload.answers.slice(3).reduce((a, b) => a + b, 0);
      dimensions.pattern = loss >= 9 && loss > avoidance + 2 ? 'rumination_lock' : avoidance >= 9 && avoidance > loss + 2 ? 'avoidance_lock' : 'mixed_or_balanced';
    }
    griefScores[payload.instrument] = {baseline, latest: score};
    griefSession.assessments[payload.instrument] = {latest: score, previous: previous ? previous.latest : null, delta: previous ? score - previous.latest : null, redflag: alert};
    return {score, maximum: assessment.items.length * 4, baseline, delta_from_baseline: score - baseline, dimensions, alert, notice, persisted: false};
  }
  throw Error('Unknown Grief Hub action');
}
