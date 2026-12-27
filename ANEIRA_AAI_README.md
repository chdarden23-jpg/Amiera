# ANEIRA — Adaptive Achievement Intelligence (AAI)

**Complete additive implementation package, release candidate 1.1 — screenshot-matched Goals skin**  
**Owner authority:** Queen Chrissie | **Prepared:** December 17, 2026  
**Application:** ANEIRA — https://aneiraapp.com  
**Repository:** `chdarden23-jpg/Amiera` | **Inspected target:** `aneira-postgres-migration`, commit `0d7927a38a79e4e61c902a12d74a42c3b2ea75df`  
**Historical preparation record:** This document describes the December 17 package as originally delivered, not the current Achievement Center deployment or release policy.

## Integration authority and approved visual reference (2026-12-17)

The member supplied two **current mobile screenshots** of the Daily Routines / Daily Check-Off tool. They are the visual specification: existing ANEIRA banner with lotus and Home button, rose-and-cream background, ornate gold-bordered Today's Progress panel, plum action choices, rounded gold-trimmed routine list, completion history and footer artwork. These existing screens remain untouched. The new Goals view uses the same original artwork source (`aneira_routines_design_assets.base64.txt`) and luxury design language. The original routine/check-in route URLs are resolved from the authenticated member dashboard at runtime; when the member dashboard cannot expose a deep link, the links still open the member dashboard rather than risking a 404.

**This is one unified underlying intelligence system, not a destructive replacement for the Daily Routines or Daily Check-In user interfaces.** The member's saved check-in signals and routine check-off events remain canonical. AAI reads them to calculate goal priorities and measured outcomes. The original affirmations, check-in art, presets, daily routine actions, history and assets are neither renamed nor deleted.

The new Goals view includes: the approved original ANEIRA banner and footer, lotus-framed live count of completed active milestones, prominent Daily Routines and Daily Check-In navigation, the original Goal Tracker tabs, milestone actions and logs, plus an optional advanced-intelligence panel. The original goal tracker JavaScript is not modified. AAI updates when the original goal list changes, including milestone check/uncheck.

**Original package validation state (December 17):** The scoped package is tested locally and all insertion points are verified against branch `aneira-postgres-migration`. It is **not committed, merged, or deployed**, and its layout has not been pixel-tested inside the authenticated running ANEIRA web app. The formal codex-sdlc runtime was absent at inspection; formal orchestration is not a prerequisite for ordinary authorized releases. Render's live `Amiera` service tracks `aneira-postgres-migration` with auto-deploy disabled.

## Deliverables

- `aneira_aai/core.py` — deterministic, typed, storage-independent achievement intelligence, metric engine, candidate prioritization, action prerequisites, routine completion reconciliation, forecast and recovery proposals.
- `aneira_aai/bridge.py` — authenticated FastAPI endpoints connected to the **existing** encrypted ANEIRA member-store API, with PostgreSQL compatibility inherited from ANEIRA's current storage adapter.
- `aneira_aai/__init__.py` — public Python package interface.
- `aneira_aai/art.py` — authenticated reuse of the exact existing Daily Routines banner, lotus, and footer source artwork; no pixel modifications.
- `goal_program/aai.js` — progressively disclosed achievement controls on the **existing** `/goals` page. The current Goal Tracker JavaScript, Daily Check-In, and Daily Routines are not replaced.
- `goal_program/aai.css` — goal-page-only adaptation of the **owner-approved** Daily Routines header, lotus, footer, gold-framed controls and plum/rose/cream design, matching the two reference screenshots. No generated artwork, new icons, global CSS or third-party UI library.
- `install.py` — fail-closed, exact-anchor, dry-run-first installer with local backup and rollback. Patches only `aneira_goal_tracker_live.py` and `goal_program/index.html`; adds six isolated source files. Reads the existing owner-approved artwork archive without modifying it.
- `tests/` — 40 automated tests for metric math, dependency cycles, shared routine credit, checkoff reversals, capacity, forecasting, approval, authorization/CSRF, idempotence, plan revisions, and the installer.
- `docs/IMPLEMENTATION_BLUEPRINT.md` — market-to-feature translation, detailed topology/data flow, engine inventory, proposed future capabilities, acceptance gates, rollout.
- `docs/RELEASE_VALIDATION.md` — baseline inspection, verification checklist, exact run instructions, and unresolved environment-dependent checks.
- `research/ANEIRA_Master_Research_and_Implementation.docx` — prior consolidated competitive and behavioral-science research, retained as a source artifact. That earlier document was already a reconstructed condensed version of the full conversational report, not a verbatim record.

## Existing ANEIRA contracts retained

The inspected branch already has a working `aneira_goal_engine` and `aneira_goal_tracker_live.py`, with data stored under `dashboard_goal`, `dashboard_goal_update`, `dashboard_daily_routine`, `dashboard_routine_checkoff`, and `dashboard_checkin` in the existing encrypted member record store. AAI reads those canonical records; it never copies the member database or replaces existing checkoff, goals, or check-in functions. The pre-existing `aneira_goal_engine` continues to provide Goal Tracker cards, readiness text, streak-style strips, and routine sync. AAI provides a separate, optional outcome/decision layer within that screen.

AAI adds these encrypted record categories, under each current member's user ID, using the existing `save`, `load`, and `list_records` API:

- `dashboard_goal_aai_measurement` — idempotent member-entered outcome observations.
- `dashboard_goal_aai_barrier` — idempotent member-entered barrier evidence.
- `dashboard_goal_aai_decision` — immutable accepted/rejected recommendation decisions.
- `dashboard_goal_aai_version` — append-only plan configuration revisions.

AAI configuration is an additive `aai` object on each existing `dashboard_goal` record. No new PostgreSQL table or schema migration is required for this release candidate. All records retain `scope='mainstream'` and member isolation. Existing saved goals, routines, routine templates, check-in answers, Daily Mirror, Grounding Affirmation, member homepage, and the unrelated app modules remain unchanged by the installer.

## Local installation — exact executable commands

Use an actual local checkout of the inspected ANEIRA branch. The extracted package is separate from the target checkout.

```bash
# 1. Retrieve the intended ANEIRA branch (do not use a different branch without re-auditing).
git clone --branch aneira-postgres-migration https://github.com/chdarden23-jpg/Amiera.git Amiera

# 2. Run this package's test suite in the extracted package directory.
cd /path/to/aneira_aai_package
python -m pytest -q
node --check goal_program/aai.js

# 3. Check for exact compatibility without writing anything.
python install.py /path/to/Amiera

# 4. Only after reading the report and comparing the approved visual references,
#    apply locally with originals backed up OUTSIDE the repository.
python install.py /path/to/Amiera --apply

# 5. Run ANEIRA's existing goal engine verifier and other repo tests.
cd /path/to/Amiera
python -m aneira_goal_engine.verify
python -m pytest -q tests

# 6. Review the expected files and integration/UI results for this historical installer.
git status --short
git diff -- aneira_goal_tracker_live.py goal_program/index.html
```

The installer is **dry-run by default**. It fails rather than altering unexpected source anchors, creating duplicate installation, or overwriting existing AAI files. `--apply` modifies only the **local checkout** and explicitly does **not** commit, push, migrate PostgreSQL, or deploy to Render.

## Active, user-visible intelligence in this release

1. Goal outcome definition separate from logged actions: numeric accumulation, reduction, frequency, duration, quality, binary completion, weighted milestones, and tracking-only types.
2. Accurate, explicit outcome percentages (including 0, over-target, negative progress, and unknown when values are missing). Independent action/routine execution remains visible in the original Goal Tracker.
3. Member-configured importance, outcome target, baseline, action estimate, step weights, and dependency graph (through the typed API; core UI exposes primary metric settings).
4. Prerequisite-respecting, capacity-aware daily action selection, up to **three suggested focus actions** without demoting other active goals to Someday. Optional member-entered daily time budget; no time data fabricated.
5. Cross-goal routine linkage from existing stored links and checkoffs, with shared-action deduplication when the exact same underlying incomplete routine step serves multiple goals. Different genuine goal steps remain separate.
6. Same-day checkoff undo recognition, 28-day execution evidence, seven-day review windows, last-action visibility; missing check-ins/logs do not count as failure.
7. Contextual optional use of existing Daily Check-In `energy`, `stress`, and `clarity` if present; no journal text, self-reflection, medical inference or changes to the Daily Check-In itself.
8. Evidence-gated rolling numeric projection (3 distinct observations spanning 7+ days); no unsupported forecasts.
9. Detection of repeated recorded action without measured outcome movement, member-reported barriers, stalled goals, feasibility gaps, incomplete prerequisites.
10. Explainable recommendations **only**; acceptance records the user's decision, but does not silently rewrite any saved goal. Editing and saving remains an explicit member action.
11. Idempotent measurement/barrier events; basic API ownership, membership, CSRF, and revision checks; versioned goal measurement configuration.
12. Progressive disclosure within the approved Goals page; original Daily Routine and Daily Check-In pages and their style assets are untouched.

## What is intentionally not claimed as production-complete

The earlier research proposed twenty original innovations and twelve cooperating engines. This release candidate **implements parts of those designs**, not every end-to-end future item. Automatic text-to-goal decomposition, full cross-goal conflict governance, universal multi-input composite measures, continuous notification delivery, autonomous calendar rescheduling, predictive confidence intervals, reversible plan version restores, and a full end-to-end PostgreSQL production load test are **not implemented or verified**. The detailed blueprint distinguishes delivered components from next-phase research and engineering requirements. No unrelated enterprise dependencies or externally billed AI APIs are added.

## Historical package validation checklist

- Re-check target branch and commit; validate exact existing Goal Tracker HTML, Python router, and dashboard auth contracts.
- Verify no breakage to the pre-existing 3 visible focus cards, unlimited active goals, member-owned data, existing `/goals` and `/api/goal-tracker` endpoints, routine daily completion and undo, and Daily Check-In affirmations.
- Run both new tests and the ANEIRA production app's existing tests against its **real database configuration** using disposable test member accounts.
- Verify mobile/desktop rendering against the owner-approved Daily Routines and Daily Check-In references, including safe-area/full-screen behavior and keyboard accessibility; do not assume visual equivalence from copied tokens.
- Validate authenticated users, expired sessions, membership, CSRF, member data isolation, cache/CSP, and Render health on a staging environment.
- For changes to this package, verify a rollback point and the relevant owner-approved behavior. Ordinary current releases follow `DEPLOYMENT_AND_ROLLBACK.md`.

See `docs/RELEASE_VALIDATION.md` for the evidence register and `docs/IMPLEMENTATION_BLUEPRINT.md` for full design and commercial rationale.
