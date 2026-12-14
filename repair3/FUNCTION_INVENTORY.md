# ANEIRA — Repair #3 Daily Check-In function inventory

Source baseline: embedded application on `aneira-postgres-migration`. All changes are held on `aneira-repair3-preview`; this branch is not deployed to Render.

## Member route and navigation
- `GET /dashboard/daily-check-in` loads the private authenticated template.
- `GET /dashboard/daily-check-in.css` and `GET /dashboard/daily-check-in.js` load authenticated visual and interaction assets.
- Back to Member Home link points to `/dashboard/`.
- `View My Patterns` button navigates to `/dashboard/check-in-patterns`.
- Localized displayed date is calculated in the browser; `timezone_offset` is sent with GET and POST.
- Streak is loaded from `GET /api/private-dashboard/universal-checkin` and displayed as day count.

## Questions, controls and defaults
1. **How Are You Feeling Today?** — multi-select; 10 featured choices: Happy, Calm, Peaceful, Hopeful, Motivated, Grateful, Confident, Focused, Excited, Content. `More feelings +23` opens an independent modal dialog containing Proud, Inspired, Curious, Relaxed, Loved, Optimistic, Anxious, Overwhelmed, Sad, Irritable, Tired, Stressed, Frustrated, Lonely, Uncertain, Restless, Disconnected, Disappointed, Nervous, Exhausted, Conflicted, Angry, Numb. Each choice is a toggleable `aria-pressed` button. **In your own words** free-text field: `other-feeling`, max 250 characters.
2. **How Are You Doing?** — four 1–10 range sliders: Energy (default 7), Stress (default 4), Mental Clarity (default 7), Physical Well-Being (default 7). Slider outputs update immediately. Sleep (hours) is required, range 0–24, step 0.5, default 7.5; Sleep quality choices Poor, Fair, Good, Excellent (default Good).
3. **What Is Your Focus Today?** — multi-select; six featured choices: Work, Relationships, Health, Finances, Rest, Self-Care. `More options` opens a modal with Family, Learning, Creativity, Fitness, Organization, Personal Growth, Home, Spirituality, Other. **Your specific focus** free-text field: `custom-focus`, max 240 characters.
4. **Name one thing you’re looking forward to today** — optional `reflection` free-text field, max 3,000 characters.
5. **Complete Check-In** submits the form; the button is disabled during an active request and re-enabled on completion or failure.

## Validation and conditional states
- Browser: require at least one selected feeling or nonblank own-words response. Message: `Select a feeling or write your own.`
- Browser: require at least one focus choice or nonblank custom focus. Message: `Choose or write your focus for today.`
- Backend Pydantic: timezone offset -840…840; no more than 12 unique approved feelings; no more than eight unique approved focus areas; each rating 1…10; sleep hours 0…24; four permitted sleep-quality values; text maximums as listed above.
- Backend rejects disallowed and duplicate feeling or focus choices with HTTP 422; rejects missing required feelings/focus even if client checks are bypassed.
- Load errors display `Could not load your check-in`; failed saves display server `detail` or `Check-in could not be saved`.
- Saving status: `Saving your check-in…`; success: `Your check-in is saved.`
- On success, the daily affirmation panel appears; the Close button and Escape key dismiss it. Affirmation modal includes links to Patterns and Member Home. Modal choices can be closed with X, Done or clicking outside, and restore keyboard focus.

## Exact backend write and read paths
- `GET /api/private-dashboard/universal-checkin`: returns today's existing universal check-in, streak and last-seven-day activity.
- `POST /api/private-dashboard/universal-checkin`: authentication, origin/persistent-store checks, schema validation, local-day derivation, same-day upsert (existing key rather than duplicate).
- Atomic transaction persists encrypted `dashboard_checkin` plus encrypted `dashboard_universal_affirmation` and the canonical `daily_affirmations` row. Existing user IDs, database schema and historical records are preserved.
- `GET /api/private-dashboard/universal-checkin-patterns`: consumes the existing `dashboard_checkin` records, returning up to 90 days of ratings, sleep, feelings, focus and streak.
- Existing subscribers of these records: member dashboard, Patterns/CSV export, Daily Affirmation Intelligence, Affirmation Calibrator’s optional `Use Today's Check-In State` mode, Grief Hub context and overload signals, Guided Journaling optional check-in match, Daily Toolbox/Pattern tracking, and streak tracking.
- No changes are made to the backend, routing, existing interaction JS, affirmation engine, pattern calculations, or other tools.

## Layout contract
- Mobile check-in fits within **one initial viewport** without document scrolling; 375×667, 390×844 and 430×932 are screenshot test sizes.
- The popup choice lists are separate dialogs and may scroll independently to show all choices.
- Desktop uses the same complete form with larger two-column panels and revised spacing.
- The visual replacement uses the existing ANEIRA plum, light purple/cream and antique gold design family.
- Isolated actual-route verification and rendered screenshots live at `repair3/verification.json` and `repair3/previews/`, respectively.
