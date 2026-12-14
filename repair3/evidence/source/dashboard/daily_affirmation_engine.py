"""ANEIRA mainstream check-in affirmation dialogue director.

Pure-Python state reasoning with encrypted SQLite records already managed by storage.
The DV/recovery affirmation system is deliberately excluded.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
from typing import Any

import storage

KIND = 'dashboard_universal_affirmation'
BANNED = ('gentle', 'at your own pace', 'your journey', 'no pressure',
          'optional', 'be kind to yourself', 'honor your feelings',
          'give yourself grace')
LEADS = (
    'Ground in this affirmation for the day:',
    'Carry this with you today:',
    'Anchor your day with this:',
)
# Each is a separate dialogue structure, not an isolated feeling-to-quote template.
MIRROR_STRUCTURES = (
    '{state}. {direction}. {context}.',
    '{direction}. At the same time, {state_lower}. {context}.',
    '{state}; {direction_lower}. {context}.',
    '{context}. {state}. {direction}.',
    '{state}. Against that backdrop, {context_lower}. {direction}.',
    '{direction}—and {state_lower}. {context}.',
    '{context}. Your check-in also shows that {state_lower}. {direction}.',
    '{state}. In practical terms, {direction_lower}. {context}.',
    '{direction}. {context}. That sits alongside the fact that {state_lower}.',
    '{context}. Meanwhile, {direction_lower}; {state_lower}.',
    '{state}. You also have this in view: {context_lower}. {direction}.',
    '{direction}. With that established, {state_lower}. {context}.',
)
# First-person language is chosen for the *state*, not assigned randomly.
GROUNDINGS = {
 'clarity_under_load': (
  'I use the clarity I have. I decide what deserves my energy.',
  'I am clear about my priorities. I direct my limited energy deliberately.',
  'My energy is limited; my decisions still belong to me.',
  'I put my attention where it counts, not where it gets demanded.',
 ),
 'pressure_and_priorities': (
  'I choose my priorities. Stress does not choose them for me.',
  'I can face what matters without treating everything as urgent.',
  'My attention has a direction. I decide the next action.',
  'I separate what needs action from what needs to wait.',
 ),
 'stress_shift': (
  'I see the shift. I decide what comes next.',
  'I use what changed to make a deliberate choice.',
  'I measure today by what is here now.',
  'I recognize the change. I move with purpose.',
 ),
 'rest_budget': (
  'I account for my energy. I decide what is worth doing today.',
  'I do not need to ignore fatigue to keep my priorities in view.',
  'I make practical decisions with the energy I have.',
  'My focus remains mine even when my body needs rest.',
 ),
 'goal_momentum': (
  'I recognize the work I completed. I can choose my next step.',
  'My recorded actions count. I keep my next priority clear.',
  'I have evidence of movement. I decide what comes next.',
  'I acknowledge the step taken and keep the larger goal in sight.',
 ),
 'routine_momentum': (
  'I follow through on what I have chosen to practice.',
  'My repeated actions give my priorities structure.',
  'I can build consistency through actions I actually complete.',
  'I use my routines to support what matters to me.',
 ),
 'emotional_load': (
  'I can name what is here and still choose my direction.',
  'I recognize my state. I retain authority over my next choice.',
  'I do not erase what I feel to decide what matters.',
  'My circumstances are real, and my decisions are still mine.',
 ),
 'forward_focus': (
  'I keep my chosen focus in view and decide the next action.',
  'My priorities are specific. I act on what I can actually address.',
  'I set the direction for my attention today.',
  'I know what I am focusing on. I can take the next concrete step.',
 ),
}
# Twelve structural possibilities times four state-matched cadences.
# IDs incorporate the structure and actual state so a cooldown is measurable.


def _clean(value: Any, limit: int = 100) -> str:
    """User-provided text remains factual, short, and not executable markup."""
    result = re.sub(r'\s+', ' ', str(value or '')).strip().strip(' .!?,;:')
    result = re.sub(r'[<>\x00-\x1f]', '', result)
    return result[:limit].rstrip(' ,;:')


def _safe_to_echo(value: str) -> bool:
    return bool(value) and not any(term in value.casefold() for term in BANNED)


def _words(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9']+", value.casefold()))


def similarity(left: str, right: str) -> float:
    """Mean unigram + bigram Jaccard score; exact duplicates score 1."""
    a = re.findall(r"[a-z0-9']+", left.casefold())
    b = re.findall(r"[a-z0-9']+", right.casefold())
    def jac(x: set, y: set) -> float:
        return len(x & y) / len(x | y) if x or y else 1.0
    return (jac(set(a), set(b)) + jac(set(zip(a, a[1:])), set(zip(b, b[1:])))) / 2


def _date_from_timestamp(stamp: Any, offset: int = 0) -> str:
    try:
        return (datetime.fromtimestamp(float(stamp), timezone.utc)
                - timedelta(minutes=int(offset))).date().isoformat()
    except (ValueError, OverflowError, TypeError):
        return ''


def _checkin_days(user: int, day: str) -> list[dict]:
    rows = []
    for r in storage.list_records(user, 'dashboard_checkin'):
        data = r['data']
        if data.get('universal_version') != 1:
            continue
        rd = data.get('local_date') or _date_from_timestamp(data.get('timestamp') or r['updated'], data.get('timezone_offset', 0))
        if rd and rd < day:
            rows.append((rd, float(data.get('timestamp') or r['updated']), data))
    rows.sort(key=lambda x: (x[0], x[1]), reverse=True)
    seen = set()
    result = []
    for rd, _, data in rows:
        if rd in seen:
            continue
        seen.add(rd)
        result.append(data)
        if len(result) == 10:
            break
    return result


def _goal_context(user: int, day: str, focus: str) -> dict:
    goal_rows = [r for r in storage.list_records(user, 'dashboard_goal')
                 if r['data'].get('scope', 'mainstream') == 'mainstream']
    active = [r['data'] for r in goal_rows if r['data'].get('status', 'active') == 'active']
    active.sort(key=lambda g: (
        len(_words(g.get('title', '')) & _words(focus)),
        float(g.get('last_progress_at') or g.get('updated_at') or 0)), reverse=True)
    selected = active[0] if active else {}
    name = _clean(selected.get('title'), 90)
    step = next((_clean(s.get('title'), 85) for s in selected.get('steps', []) if not s.get('done')), '')
    today_steps = 0
    for r in goal_rows:
        for step_row in r['data'].get('steps', []):
            if step_row.get('done') and _date_from_timestamp(step_row.get('completed_at')) == day:
                today_steps += 1
    updates = 0
    for r in storage.list_records(user, 'dashboard_goal_update'):
        if r['data'].get('scope', 'mainstream') != 'mainstream':
            continue
        if _date_from_timestamp(r['data'].get('timestamp') or r['updated']) == day:
            updates += 1
    return dict(active_goal=name, next_step=step, steps_today=today_steps, updates_today=updates)


def _routine_context(user: int, day: str) -> dict:
    routines = storage.list_records(user, 'dashboard_daily_routine')
    allowed = {r['key'] for r in routines if r['data'].get('scope', 'mainstream') == 'mainstream'}
    by_day: dict[str, int] = {}
    for r in storage.list_records(user, 'dashboard_routine_checkoff'):
        d = r['data']
        if d.get('routine_id') not in allowed or not d.get('completed'):
            continue
        when = d.get('local_date')
        if when and when <= day:
            by_day[when] = by_day.get(when, 0) + 1
    streak = 0
    current = datetime.fromisoformat(day).date()
    while by_day.get(current.isoformat(), 0):
        streak += 1
        current -= timedelta(days=1)
        if streak >= 90:
            break
    return dict(steps_today=by_day.get(day, 0), streak=streak, saved=len(allowed))


def _reflections_context(user: int, day: str) -> dict:
    today = storage.load(user, 'dashboard_daily_reflection', day) or {}
    answers = today.get('answers') or []
    if isinstance(answers, dict):
        answers = list(answers.values())
    adjustment = _clean(answers[3], 100) if len(answers) >= 4 else ''
    return dict(has_reflection=bool(today), next_adjustment=adjustment)


def blackboard(user: int, p: Any, day: str) -> dict:
    """Current user data + real links + previous-day changes; no psychological inference."""
    previous = _checkin_days(user, day)
    prior = previous[0] if previous else None
    deltas = {}
    if prior:
        for metric in ('energy', 'stress', 'clarity', 'physical'):
            try:
                deltas[metric] = int(getattr(p, metric)) - int(prior[metric])
            except (KeyError, TypeError, ValueError):
                pass
    focus = _clean(getattr(p, 'custom_focus', ''), 110)
    if not _safe_to_echo(focus):
        focus = ' and '.join(_clean(f, 45).lower() for f in getattr(p, 'focus', [])[:2])
    if not _safe_to_echo(focus):
        focus = ''
    return {
        'feelings': [_clean(x, 34) for x in getattr(p, 'feelings', [])[:3]],
        'own_words': _clean(getattr(p, 'other_feeling', ''), 115),
        'energy': int(p.energy), 'stress': int(p.stress),
        'clarity': int(p.clarity), 'physical': int(p.physical),
        'sleep_hours': float(p.sleep_hours), 'sleep_quality': str(p.sleep_quality),
        'focus': focus,
        'look_forward': _clean(getattr(p, 'reflection', ''), 115),
        'deltas': deltas,
        'prior_date': prior.get('local_date') if prior else None,
        'goals': _goal_context(user, day, focus),
        'routines': _routine_context(user, day),
        'reflections': _reflections_context(user, day),
    }


def _state_and_theme(b: dict) -> tuple[str, str]:
    e, s, c, ph = (b[x] for x in ('energy', 'stress', 'clarity', 'physical'))
    delta = b['deltas']
    focus = b['focus'].lower()
    if e <= 4 and c >= 7:
        return f'Your energy is {e}/10 while your mental clarity is {c}/10', 'clarity_under_load'
    if s >= 7 and any(x in focus for x in ('work', 'rest', 'financial', 'finance', 'self-care')):
        return f'Your stress is {s}/10, with {b["focus"]} among your priorities', 'pressure_and_priorities'
    if delta.get('stress', 0) <= -3:
        return f'Your stress is now {s}/10, down {abs(delta["stress"])} points from your last check-in', 'stress_shift'
    if delta.get('energy', 0) >= 3:
        return f'Your energy is {e}/10, up {delta["energy"]} points from your last check-in', 'stress_shift'
    if b['goals']['steps_today'] or b['goals']['updates_today']:
        n = b['goals']['steps_today']
        if n:
            return f'You have {n} completed goal {"step" if n == 1 else "steps"} recorded today', 'goal_momentum'
        return 'You recorded progress toward a goal today', 'goal_momentum'
    if b['routines']['steps_today'] or b['routines']['streak'] >= 3:
        n = b['routines']['steps_today']
        streak = b['routines']['streak']
        if streak >= 3:
            return f'You have routine completion recorded across {streak} consecutive days', 'routine_momentum'
        return f'You completed {n} routine {"step" if n == 1 else "steps"} today', 'routine_momentum'
    if e <= 4 or ph <= 4 or b['sleep_hours'] < 5 or b['sleep_quality'] == 'Poor':
        return f'Your energy is {e}/10, physical well-being is {ph}/10, and your sleep quality is {b["sleep_quality"].lower()}', 'rest_budget'
    if s >= 7 or set(b['feelings']) & {'Anxious', 'Overwhelmed', 'Sad', 'Frustrated', 'Exhausted', 'Angry', 'Stressed', 'Numb'}:
        labels = ' and '.join(x.lower() for x in b['feelings'][:2]) or 'a demanding day'
        return f'You selected {labels}, and your stress rating is {s}/10', 'emotional_load'
    feelings = ' and '.join(x.lower() for x in b['feelings'][:2])
    if feelings:
        return f'You checked in feeling {feelings}, with energy at {e}/10 and clarity at {c}/10', 'forward_focus'
    return f'Your check-in records energy at {e}/10 and mental clarity at {c}/10', 'forward_focus'


def _direction(b: dict) -> str:
    focus = b['focus']
    if focus:
        return f'You named {focus} as your focus today'
    return 'You identified a focus for today'


def _context(b: dict, theme: str, variant: int) -> str:
    """Select the second fact based on real data and the state relationship."""
    candidates = []
    if _safe_to_echo(b['own_words']):
        candidates.append(f'In your own words, you wrote “{b["own_words"]}”')
    if _safe_to_echo(b['look_forward']):
        candidates.append(f'You named “{b["look_forward"]}” as something you look forward to')
    if b['goals']['steps_today'] and theme != 'goal_momentum':
        n = b['goals']['steps_today']
        candidates.append(f'Your goals show {n} completed {"step" if n == 1 else "steps"} today')
    if b['routines']['steps_today'] and theme != 'routine_momentum':
        n = b['routines']['steps_today']
        candidates.append(f'Your routines show {n} completed {"step" if n == 1 else "steps"} today')
    if _safe_to_echo(b['goals']['active_goal']):
        candidates.append(f'Your active goal is {b["goals"]["active_goal"]}')
    if _safe_to_echo(b['reflections']['next_adjustment']):
        candidates.append(f'Your reflection records this adjustment: “{b["reflections"]["next_adjustment"]}”')
    if b['deltas'].get('stress', 0) >= 3:
        candidates.append(f'Your stress is up {b["deltas"]["stress"]} points since your previous check-in')
    if b['deltas'].get('energy', 0) <= -3:
        candidates.append(f'Your energy is down {abs(b["deltas"]["energy"])} points since your previous check-in')
    if b['reflections']['has_reflection']:
        candidates.append('You also recorded a daily reflection')
    if not candidates:
        candidates.append(f'You rated your physical well-being {b["physical"]}/10 and reported {b["sleep_hours"]:g} hours of sleep')
    return candidates[variant % len(candidates)]


def _grounding(b: dict, theme: str, variant: int) -> str:
    """Sixteen distinct state-matched cadences per theme (four bases x four endings)."""
    base = GROUNDINGS[theme][variant % 4]
    ending_index = variant // 4
    focus = b['focus']
    if focus:
        endings = (
            f'My focus today is {focus}.',
            f'I direct my next choice toward {focus}.',
            f'I keep {focus} in view as I make decisions.',
            f'I decide what action belongs to {focus} today.',
        )
    else:
        endings = {
            'clarity_under_load': ('I use the clarity available.', 'I decide what can wait.', 'I keep my energy limits in view.', 'I choose a clear next action.'),
            'pressure_and_priorities': ('I separate the urgent from the important.', 'I decide which demand comes first.', 'I retain control of my attention.', 'I choose one priority to address.'),
            'stress_shift': ('I recognize what changed.', 'I use the information I have.', 'I can act on my current circumstances.', 'I decide what follows this change.'),
            'rest_budget': ('I account for what my body reports.', 'I make choices based on the energy available.', 'I can adjust the workload.', 'I keep the next decision practical.'),
            'goal_momentum': ('I know which action is recorded.', 'I recognize the work already done.', 'I can identify another practical step.', 'I keep the goal visible.'),
            'routine_momentum': ('I can see the actions I completed.', 'I recognize the pattern of follow-through.', 'I keep my routines connected to my priorities.', 'I choose what to repeat tomorrow.'),
            'emotional_load': ('I name what is present.', 'I decide where my attention belongs.', 'I know the state I am working with.', 'I choose the direction of my next action.'),
            'forward_focus': ('I know what I selected.', 'I identify what comes next.', 'I take direction from my stated priorities.', 'I choose the action I can address.'),
        }[theme]
    return f'{base} {endings[ending_index]}'


def _format_mirror(state: str, direction: str, context: str, structure: int) -> str:
    template = MIRROR_STRUCTURES[structure]
    def uncap(text):
        return text[0].lower() + text[1:] if text else text
    result = template.format(state=state, state_lower=uncap(state),
        direction=direction, direction_lower=uncap(direction),
        context=context, context_lower=uncap(context))
    result = re.sub(r'\.\.+', '.', result)
    return result


def _history(user: int, day: str) -> list[dict]:
    records = [r for r in storage.list_records(user, KIND) if r['key'] < day]
    records.sort(key=lambda r: r['key'], reverse=True)
    return [r['data'] for r in records[:10]]


def compose(user: int, p: Any, day: str, selector=None) -> dict:
    """Compose from real data; reject cooled-down dialogue IDs and near-duplicates."""
    b = blackboard(user, p, day)
    state, theme = _state_and_theme(b)
    direction = _direction(b)
    previous = _history(user, day)
    used_mirrors = {x.get('mirror_id') for x in previous}
    used_grounds = {x.get('grounding_id') for x in previous}
    used_leads = {x.get('lead_in') for x in previous[:2]}
    proposals = []
    for mirror_idx in range(len(MIRROR_STRUCTURES)):
        mirror_id = f'mirror-{mirror_idx + 1:02}'
        if mirror_id in used_mirrors:
            continue
        for ground_idx in range(16):
            grounding_id = f'grounding-{ground_idx + 1:02}'
            if grounding_id in used_grounds:
                continue
            # Context rotates independently; each ID still names the syntax position.
            context = _context(b, theme, mirror_idx + ground_idx)
            mirror = _format_mirror(state, direction, context, mirror_idx)
            grounding = _grounding(b, theme, ground_idx)
            for lead_idx in range(len(LEADS)):
                lead = LEADS[lead_idx]
                if lead in used_leads:
                    continue
                full = f'{mirror}\n\n{lead}\n{grounding}'
                if any(term in full.casefold() for term in BANNED):
                    continue
                scores = [similarity(full, r.get('full_text', '')) for r in previous]
                if any(x >= .52 for x in scores):
                    continue
                # Low overlap, with extra preference for rotating theme/context and syntax.
                score = max(scores, default=0) + (0.06 if any(x.get('theme') == theme for x in previous[:2]) else 0)
                # Stable order for reproducibility; vary with actual daily signal and date.
                rotation = (sum(map(ord, day)) + b['energy'] * 3 + b['stress'] * 7 + b['clarity']) % 12
                score += ((mirror_idx - rotation) % 12) * .002
                score += ground_idx * .0002 + lead_idx * .00003
                proposals.append((score, mirror_id, grounding_id, theme, lead, mirror, grounding, full))
            # Avoid exploding the candidate space for ordinary check-ins.
    if not proposals:
        # An explicit refusal to recycle repeated language is preferable to a hidden stale quote.
        # With 12x16x12 combinations, normal 10-day history should always offer room.
        raise RuntimeError('No distinct daily affirmation composition available')
    ranked = sorted(proposals, key=lambda x: x[0])
    # ANEIRA Gemini intelligence selects only among validated, grounded candidates.
    # Default legacy behavior remains unchanged when no selector is supplied.
    chosen = ranked[0]
    if selector is not None:
        choices = []
        seen_mirrors, seen_grounds = set(), set()
        for proposal in ranked:
            if proposal[1] in seen_mirrors and proposal[2] in seen_grounds:
                continue
            choices.append({'full_text':proposal[7], 'mirror_id':proposal[1],
                            'grounding_id':proposal[2], 'theme':proposal[3]})
            seen_mirrors.add(proposal[1]);seen_grounds.add(proposal[2])
            if len(choices)>=8:break
        try:
            selected = selector(choices)
            if type(selected) is int and 0 <= selected < len(choices):
                chosen = next(p for p in ranked if p[7]==choices[selected]['full_text'])
        except Exception:
            chosen = ranked[0]
    _, mirror_id, grounding_id, theme, lead, mirror, grounding, full = chosen
    return {'mirror_text': mirror, 'lead_in': lead, 'grounding_text': grounding,
        'full_text': full, 'mirror_id': mirror_id, 'grounding_id': grounding_id,
        'theme': theme, 'checkin_date': day}
