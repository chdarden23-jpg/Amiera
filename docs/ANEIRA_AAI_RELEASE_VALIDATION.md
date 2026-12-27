# ANEIRA AAI — Release validation, source authority and evidence register

**Historical package prepared 2026-12-17.** This records that package's original isolated tests and review status, not current Achievement Center deployment state or general release policy.

## Repository source baseline (connector-read evidence)

- Repository: `chdarden23-jpg/Amiera`
- Target branch: `aneira-postgres-migration`
- Branch commit observed during inspection: `0d7927a38a79e4e61c902a12d74a42c3b2ea75df`
- `aneira_goal_tracker_live.py`: `ba25bcc2a533e742375e817aaba85c8e4c0acb37`
- `goal_program/index.html`: `6b9ff7946507346afdfef061bf8343e337405ac1`
- `aneira_routines_luxe.css`: `306e25fd3794df8bbdc3c6e03499ee0c400a3114`
- `aneira_checkin_master.py`: `1b770a511634c2dfdda9e726b5a3277ba9356c07`
- `static/checkin-master/approved.css`: `9c705cac8e196f5620ab4a5a905414d8e2a52be4`
- `aneira_goal_engine` modules read: `engine.py`, `models.py`, `capacity.py`, `patterns.py`, `verify.py`; full Goal Tracker JavaScript/HTML read.
- Existing required content anchors found exactly once in the inspected goal tracker/router and goal HTML. Installer also verifies those anchors against the actual local checkout before any change.
- No `.sdlc/project.yaml` or `AGENTS.md` found on target branch at inspected locations; therefore **codex-sdlc formal coordinator orchestration is not initialized and has not been executed**. Formal SDLC orchestration was not part of this package's delivery; it is optional and is not an application deployment prerequisite.

## Automated evidence and reproducible checks

Run from the **extracted package directory**:

```bash
python -m pytest -q --disable-warnings --maxfail=1
node --check goal_program/aai.js
python -m compileall -q aneira_aai install.py
```

Expected test coverage includes:

1. Numeric baseline/target increase and decrease with finite Decimal math, zero, overachievement, negative outcomes, missing inputs, binary validation.
2. Weighted milestones, empty denominators and invalid weights.
3. Cross-step prerequisites with cycle/unknown/duplicate rejection.
4. Stable priority/blocked work logic and optional daily minute budget.
5. Full active-goal preservation, separate maximum of 3 focus actions.
6. Optional Check-In signal and existing member-defined reduced step.
7. Routine linkage across goals, canonical shared step allocation once, genuine independent steps separate.
8. Existing routine checkoff completed→undone reconciliation, routine history in the 7-day cross-tool review.
9. Unrecorded dates treated as unknown, not missed.
10. Rolling forecast with sufficient dates and correct direction; nonconvergence rejection.
11. Divergence and barrier evidence generated without changing member goals.
12. FastAPI signed-in membership enforcement, cross-member 404, mutation CSRF, goal configuration revision lock, repeat-event idempotency, accepted suggestions never silently change goals.
13. Fail-closed one-time HTML/router installer patching and refusal to install twice.

## Required evidence NOT yet obtained

- No ANEIRA production/release branch checkout available in this isolated container; direct `install.py /local/repo` validation against actual bytes still needed before merge.
- No test credentials, disposable PostgreSQL database connection, or ANEIRA running service used. PostgreSQL transaction load tests, data encryption round-trip, multi-worker race and real SQL behavior remain untested here.
- No screenshot/pixel comparison with live owner-approved Daily Routines or Daily Check-In; the goal-only stylesheet matches the **inspected approved routine CSS** and references the **exact unchanged banner, lotus and footer files** from the original approved source archive. Verify the rendered result against current approved reference screenshots across mobile/desktop. Current live UI may differ from inspected branch.
- No production API/CSP/membership/session end-to-end smoke tests performed.
- No live member data read or modified. No commit, push, PR, Render deployment, payment, or schema migration performed.
- No browser automation of original Goal Tracker create/edit/log or current routine/check-in regressions completed in this package environment.

## Exact patch inventory

**Existing files locally altered by installer (2):**

- `aneira_goal_tracker_live.py` — include AAI router on original goal route tree, permit two additional same-origin goal CSS/JS assets, serve authenticated original routine artwork, preserve explicit active statuses.
- `goal_program/index.html` — inject two same-origin assets, original approved ANEIRA brand banner, lotus milestone progress, deep-linked tool navigation and footer, one compact focus section, and a closed enhancement panel; add goal-only CSS class.

**New files locally copied by installer (6):**

- `aneira_aai/__init__.py`
- `aneira_aai/core.py`
- `aneira_aai/bridge.py`
- `aneira_aai/art.py`
- `goal_program/aai.css`
- `goal_program/aai.js`

**Out-of-scope / must NOT modify:** `dashboard/` Daily Routines and Check-In pages/scripts, `aneira_routines_luxe.css`, `static/checkin-master/approved.css`, `aneira_goal_engine/` existing modules, `postgres_compat.py`, `main.py`, `aneira_embedded_bundle.py`, homepage, audio/voice modules, unrelated site pages, memberships and Stripe.

## Smoke-test sequence for staging

1. Snapshot branch/commit and run approved baseline tests.
2. Dry-run installer; inspect its exact file manifest and confirm SHA/anchors.
3. At the time, the package was prepared for isolated review. Inspect `git diff --name-only` and verify exactly eight file paths if evaluating that historical installer.
4. Run the package's 40+ unit/API/installer tests and existing `python -m aneira_goal_engine.verify`; run ANEIRA original full test suite under proper dependencies.
5. With two disposable members, verify no cross-user reads or writes to AAI goal settings, measurements, barriers, versions or decisions.
6. Verify expired session, inactive membership, missing CSRF, wrong goal, duplicate request ID, stale revision, invalid baseline, cycle, and future observation all fail correctly.
7. With >3 active goals, verify all remain active; only three daily focus suggestions visible. Save, edit and log existing goals successfully.
8. With the same routine linked to two goals, complete one canonical step and verify one completion with cross-goal visibility; undo and verify updated state; repeat completion twice to verify dedup.
9. Record actual numeric outcomes distinct from routine completion; check percentage, unknown state, timeline projection only after valid observations, no fabricated completion.
10. Record a time-related barrier, accept/reject suggestion and verify neither action rewrites goal; use explicit Save Goal to change it.
11. Submit and retrieve Daily Check-In; confirm original Daily Mirror and Grounding Affirmation both render and remain saved, unchanged.
12. Test Daily Routines create/edit/delete/presets/check-off/history; no original rendering differences.
13. Compare rendered Goals page to the approved Routine/Check-In visual reference on iPhone viewport, desktop and keyboard; no icons, substitutes, global CSS or art changes.
14. Verify CSP allows `/goals/aai.js`, scripts run, dashboard auth hooks work; inspect runtime logs and request rate. Confirm support for local timezone date.
15. The historical package needed review before release; ordinary current releases use the existing owner-authorized deployment path. No destructive migration necessary. Roll back if any relevant criterion fails.

## Truthful completion status

**Delivered:** complete source/install/test package with existing-repo source-informed integration, 37 passing isolated tests at build time, explanatory blueprint and prior research. **Not delivered:** an initialized formal codex-sdlc run, a PR, a production deploy, end-to-end app testing, or an exact live screenshot match. Those require authorized ANEIRA checkout/runtime and owner-approved release process.

## December 17 screenshot-conformant visual release additions

- Reference screenshot A: expanded No Contact routine, 0/27 steps, gold checkboxes, lily-pink/cream list content; screenshot B: collapsed list, Completion History, ornate footer. Screenshots establish the visual source of truth for the member experience. No unauthorized icons, rounded generic dashboard redesign, brown/purple substitution, or modifications to the existing tool are included.
- Owner-approved source archive: `aneira_routines_design_assets.base64.txt`, confirmed present on the target GitHub branch. Added `aneira_aai/art.py` to reuse exact original images via a member-authenticated, asset-allowlisted `/goals/approved-art/{asset}` route.
- Goal-specific header and footer use the actual original routine artwork. A lotus progress panel counts actual completed active milestones and never conflates routine check-offs with outcome measurements.
- Existing Daily Routines, its 20 available templates, and existing Daily Check-In remain untouched. New Goals page offers deep links resolved from the authenticated member dashboard rather than assumed route names.
- Added source list MutationObserver so AAI refreshes after the unchanged original goal UI rerenders.
- Verified original GitHub anchor counts (one each) again on December 17; tested package locally (40 passing pytest checks, JavaScript syntax, Python compile). **Not a live or production smoke test.**
