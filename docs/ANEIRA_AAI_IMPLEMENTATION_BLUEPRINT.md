# ANEIRA — Integrated Goal, Routine & Daily Performance Intelligence

## Implementation blueprint, commercial differentiation, behavioral architecture, and production acceptance

**Product authority:** Queen Chrissie  
**Historical build specification:** AAI release candidate 1.0, dated December 17, 2026. This is not the current deployment workflow.  
**Target:** ANEIRA's existing Python/FastAPI/member-encrypted record store/PostgreSQL compatibility stack.  
**Design constraint:** Current owner-approved Daily Routines and Daily Check-In appearance; no alteration to either screen, existing navigation, intelligence, images, original member data, or membership/billing.  
**Source record:** `research/ANEIRA_Master_Research_and_Implementation.docx` contains the 25-product competitive analysis and behavioral-science register. The prior report contains research-based design proposals, not a claim of proven superiority or measured ANEIRA commercial outcomes.

## 1. Product definition and architectural decision

The product opportunity is not another habit app, a second journal, a point-based game, or a row of disjointed checklists. It is a **single coordinated planning, execution, and outcome-evidence layer** working with ANEIRA's existing Goal Tracking, Daily Routines, and Daily Check-In. The member states the desired result, software turns that result into accessible milestones and routinely executable actions, then measures whether actual execution advances the result. The recommendation layer notices persistent obstacles, check-in-relevant daily resource constraints, missing prerequisites, repeated activity with no outcome movement, and suggestible changes. Changes remain member-authorized.

This release selects a **minimal additive storage architecture** instead of introducing a parallel framework: reuse current `storage.save/load/list_records`, current goal IDs, current routine IDs, current checkoff IDs, authenticated member session, existing goal page, existing FastAPI app, current PostgreSQL compatibility. Analytical computations run in ordinary Python. HTML uses existing structure and locally served same-origin JavaScript/CSS. No new paid AI API, separate job queue, graph database, LLM vendor, billing integration, new routine system, new login screen or new schema is required. The expansion is auditable and reversible.

## 2. Market benchmark — why each feature exists

The earlier market study analyzed at least 25 products: Fabulous, Finch, Habitify, Streaks, Strides, Productive, Done, Habitica, LifeUp, GoalsOnTrack, Coach.me, Way of Life, TickTick, Structured, Motion, Sunsama, Amazing Marvin, Daylio, Reflectly, Routinery, Tusk, HabitNow, Griply, Lunatask, and Todoist.

**Goal structures and targets:** GoalsOnTrack, Griply, Amazing Marvin and Strides provide sophisticated goal, subgoal and metric constructs. ANEIRA needs comparable expressive power, not a hard-coded fitness or productivity schema. A single universal goal definition should support finance, licensing, education, entrepreneurship, work, wellness, household, boundaries, learning and mixed outcomes. Baseline and target must be independent of checkmarks. Release 1.0 implements core target/metric models, milestone weights and dependency validation. Richer goal graphs and composite metrics are next-stage items.

**Routines and day structure:** Routinery and Fabulous demonstrate that clear sequences and repeatable routines reduce entry friction. TickTick, Habitify and Todoist show the value of consolidated recurring actions. ANEIRA's differentiation is leveraging routines that *already exist*, preserving every existing routine action and checkoff. Its canonical one-action-to-many-goals model avoids charging one completed routine twice to time and outcome activity records. Release 1.0 supports the exact same shared routine step if no separate goal action supersedes it; future versions should add member-approved explicit multi-goal action binding with weighted contributions, not infer causality.

**Priority and capacity:** Motion and Sunsama emphasize time-aware daily planning; Lunatask combines workload with mood/energy; Amazing Marvin adds customizable workload strategies. ANEIRA's AAI uses optional daily time allocation, hard prerequisites, personalized importance and existing Check-In signals. Ranking weights are product heuristics, not scientific effect sizes. It presents only three immediately prioritized actions without removing or changing the statuses of all other active goals. It does not autonomously edit user calendars or deadlines.

**Low-friction return and persistence:** Finch and Fabulous emphasize motivating engagement; the earlier qualitative research noted abandonment and re-entry friction. ANEIRA prioritizes resuming with a single executable step, low-capacity alternatives, a contextual “barrier” record and an explanation of the next action. It does not punish missed days, create backlog debts, or manufacture a universal “achievement score.” The existing goal progress UI and original supportive mechanisms stay intact.

**Proof of results:** Most habit/task products optimize tracking and completion. ANEIRA's differentiator is the execution–outcome distinction: doing three budgeting tasks does not prove savings increased; completing study sessions does not prove a license was issued; completing business to-dos does not prove a product sold. Release 1.0 records separately measured outcomes, explicit change from baseline, and evidence-gated trend projections. It never declares success from routine checkmarks alone.

**Pricing context from the research snapshot:** ANEIRA's then-stated $64 annual price sat between Todoist Pro ($60) and GoalsOnTrack ($68); reported comparative offers included Griply and TickTick at $49.99, Finch at $69.99, Lunatask at $72, Amazing Marvin at $96, and Sunsama at $204. Offers varied by region and date. Differentiation should therefore rely on integrated user value, not generic task-count volume or claims of market share. Revenue, churn, adoption, conversion and competitive superiority require actual observation; no fabricated TAM or revenue is substituted.

## 3. Scientific and methodological principles

**Goal-setting research:** Locke and Latham: specificity, commitment, feedback, and appropriate challenge inform explicit target and observable outcome. Require goal title and optional due date; support complex goals with separately evidenced steps.

**Implementation intentions:** Gollwitzer/Sheeran support situational action plans. ANEIRA already stores `if_then_rule` and low-capacity steps. AAI preserves these. Future engine may propose editable alternatives, never apply them automatically.

**Progress monitoring:** Harkin et al. (2016) analyzed 138 studies and 19,951 participants, reporting a goal attainment effect around d=0.40 for monitoring interventions in the source material. The product separates action frequency from outcome measurement rather than claiming measurement guarantees success.

**Habit formation:** Lally et al.: repetition in consistent contexts and variable time to automaticity. App logic must distinguish unrecorded, missed, paused, completed and low-capacity; no automatic reset/punishment when a person has not checked in.

**Executive functioning/cognitive load:** Diamond and Sweller support reducing avoidable cognitive administration and ordering executable prerequisites. The dependency DAG refuses cycles; the daily planner shows what can be done, not tasks blocked by unfinished steps.

**Rest and performance:** Sleep restriction has researched relationships with attention and executive functioning. Optional member-reported Check-In input may affect *suggestions only*; absence of a check-in is not a disability, diagnosis, refusal or failure.

**Procrastination/behavioral activation/goal adjustment:** Obstacles include missing clarity, resources, schedule, energy and changing relevance. AAI generates attributed recommendations linked to explicit evidence and requires member choice. No clinical treatment claims are made.

**Autonomy and self-efficacy:** Provide comprehensible next actions, personal definitions, actual results and an explicit decision history. No manipulative emotional inference, punitive streak system or unrequested notification escalation.

## 4. Twelve cooperating intelligence engines and engineering status

| Engine | Input and required output | Current package status | Remaining engineering |
|---|---|---|---|
| E01 Universal Goal Intelligence | Member objectives, type, target, status, success definition | **Partial:** goal record + metric kinds + member settings | Full natural-language intake, universal goal ontology, composite goals |
| E02 Strategic Decomposition | Milestones, ordered actions, prerequisites, fallbacks | **Partial:** existing steps, validated dependency DAG | Original multi-step decomposition proposals, evidence of acceptance |
| E03 Feasibility Intelligence | Time availability, prerequisites, timeline, resources | **Partial:** time budget, eligibility, projection vs deadline | Resource calendars, real constraints, option comparison |
| E04 Routine Integration | Canonical routine-step IDs, real checkoffs, associated goals | **Implemented core:** same existing routine records, shared-step dedup, undo history | Explicit many-to-many member-governed action link editor |
| E05 Daily Readiness Intelligence | Optional check-in sleep/energy/clarity/stress | **Partial:** optional existing energy/stress/clarity adaptive option | Full member-configurable load model, sleep-specific nonmedical context |
| E06 Priority Orchestration | Urgency, importance, prerequisite impact, time budget | **Implemented core:** transparent weighted heuristic, max 3 display suggestions | Resource contention and cross-goal trade-off optimization |
| E07 Execution Intelligence | Actual action completion, step history and routines | **Partial:** existing goals/routines plus AAI read-only reconciliation | One-tap selected actionable item write-back with ledger proof |
| E08 Outcome Measurement | Numeric values/milestones, outcome vs activity | **Implemented core:** baseline/target/observations/percent | Maintenance criterion, composite aggregation, verified outcomes |
| E09 Barrier Intelligence | Explicit impediment events, patterns, linked suggestions | **Implemented core:** authenticated barrier events, 14-day frequency | Longitudinal context and individualized effectiveness comparison |
| E10 Adaptive Recovery | Gaps, alternate steps, member approvals | **Partial:** recovery suggestions, accept/reject record only | Approval-driven plan-version apply/reverse mechanism |
| E11 Longitudinal Performance | Multiweek activity/results, robust forecasting | **Partial:** 7-day review, 28-day execution, strict 3-point trend | Durable historical analytics, seasonality, confidence intervals |
| E12 Strategic Reassessment | Completed/paused/stalled/changed goals | **Partial:** stalled and divergence signals | Structured continue/modify/pause/replace/retire workflow |

“Implemented core” means the listed code path and isolated tests exist in the package. It does **not** mean end-to-end staging or live ANEIRA deployment has passed.

## 5. Twenty original innovations: traceability from research into engineering

| Innovation from original report | Current realization / required next step |
|---|---|
| I01 Personal Achievement Graph | Goal→step, prerequisite DAG, goal→routine relations implemented partly; cross-goal resource and conflict edges remain planned. |
| I02 Shared-Action Multiplier | Same canonical routine step can support multiple goals and consume the daily budget once; explicit weighted contribution planned. |
| I03 Execution–Outcome Divergence Detection | Rule requires multiple measured observations and repeated activity with unchanged observed value; surfaced as member-approved strategy review. |
| I04 Daily Capacity Allocation | Optional minutes, eligible candidate durations, nonmedical reduced-step suggestion using recorded Check-In. |
| I05 Minimum Viable Progress | Reuses existing `low_capacity_step_label`; user choice preserved; new fallback editor remains an existing Goal Tracker feature. |
| I06 Dependency-Aware Priority | Validated step DAG; blocked work excluded from focus; executable next steps ranked. |
| I07 Recovery Without Accumulated Punishment | Unlogged day is unknown; no backlog accumulation; low-capacity day distinguished. |
| I08 Barrier Memory | Member-entered immutable barrier events; time/resources/clarity recommendations; richer pattern effects pending. |
| I09 Feasibility Gap Detection | Rolling numeric projection versus user-set target date when evidence threshold met; resource modeling pending. |
| I10 Goal Conflict Resolution | No auto-conflict invention; active budget prevents overscheduling; explicit conflicts/settings UI pending. |
| I11 Intelligent Question Economy | Check-In optional; progressive form disclosure; never request data already in existing routines/goals; richer adaptive questioning pending. |
| I12 Stalled-Goal Investigation | Last recorded action, 3-day rule where evidence exists, approval-gated review; member-defined stall thresholds pending. |
| I13 Outcome-Based Completion | Separate outcome status prevents routine execution being mistaken for a real-world result; formal verified completion workflow pending. |
| I14 Reusable Achievement Knowledge | Explicit plan revisions and recommendation decisions; strategy library and opt-in aggregation pending. |
| I15 Opportunity Preservation | Pause/active/completed status maintained; no hidden demotion of fourth active goal; advanced opportunity sequencing pending. |
| I16 Intelligent Maintenance Transition | Maintenance metric type accepted and tracked without false percentages; maintenance-range logic pending. |
| I17 Explainable Personal Recommendations | Evidence text, deterministic explanation, accepted/rejected decision, no silent write. |
| I18 Effort-to-Result Intelligence | Action count + observed outcome alongside one another; actual effort-versus-benefit correlations pending. |
| I19 Rolling Achievement Forecast | ≥3 dated measurements spanning ≥7 days, direction check and horizon ceiling; no guess when data insufficient. |
| I20 Approval-Controlled Strategic Adaptation | All actual config writes originate in member-initiated settings request; plan revisions stored; suggestion decision by itself does not mutate goals. Reversible applying an accepted strategy pending. |

## 6. Canonical end-to-end data flow

```text
Daily Check-In --> dashboard_checkin (original encrypted record)
      |                   |
      |         capacity signals only, OPTIONAL
      v                   v
AAI daily planner <---- Existing Goals (dashboard_goal)
      ^                   | status, step IDs, due dates, linked routine IDs
      |                   v
Daily Routines --> existing routine record + routine checkoff events
      |                   |
      +---- same action / real completion history reconciliation ----+
                                                                  |
AAI outcome observations -----> independently measured goal result |
AAI barrier events -----------> explicit obstacles and evidence     |
AAI decision events ----------> approved or rejected suggestions    |
AAI plan-version events ------> controlled settings chronology      |
                                                                  v
               AAI priority actions + goal reports + weekly review
                               |
                      /goals (original page)
                               |
               member reviews, accepts/rejects, edits explicitly
```

1. Goal creation, deletion and standard editing stay with existing `aneira_goal_tracker_live` endpoints; no replacement CRUD system.
2. Daily Routine records/checkoffs remain authored only by current routines code. AAI reads them by existing IDs and actual date; it never fakes a checkoff or writes into the routines store.
3. Daily Check-In signals remain authored by original Check-In code. AAI receives only allowlisted numeric context, omitting free-text reflections, mood prose and affirmations; it does not change check-in behavior.
4. Goal outcome measurements are new, member-authenticated events under member ID, independent of checkmarks. Each event carries `local_date`, numeric value, note, unique request ID, recorded timestamp, `scope`, and provenance.
5. Historical event reconciliation treats same-day check→uncheck correctly; all routine-step actions are canonical and shared only where their underlying IDs match.
6. Recommendations are projections of record-level facts, not direct edits. Decisions are recorded; a later *separate* member Save Goal/Settings action is required for actual plan change.
7. Frontend is only the already established Goals screen, with the 3 original status tabs, goal editor, cards and pattern panel preserved. New AAI details are initially closed; recommendations reside in nested disclosures.
8. Existing membership, encryption, storage adapter, signed-in account identity and CSRF protection are called directly through current functions; no duplicate auth logic.

## 7. Measurable outcome contract and formulas

**Numeric increase/accumulation:** `raw_pct = 100 × (current − baseline) / (target − baseline)` where `target > baseline`. Negative progress and >100% overachievement retained in `raw_percent`; UI clips display to [0,100]. If no measured `current`, return `unmeasured` and `null` percentages, never zero by invention.

**Numeric reduction:** exactly the same signed ratio, but `target < baseline`. Example 1000 → 0, current 250 gives 75% toward reduction; current 1500 yields negative raw movement and displayed zero. Values are `decimal.Decimal`, not floating rounding throughout the calculation.

**Binary:** confirmed 0 or 1 only; only confirmed 1 indicates completion. No check-off alias becomes a binary outcome without explicit measurement.

**Frequency/duration/quality:** explicit baseline, target and observed value of the named metric. These are not automatically derived from checkoff counts; user or a future approved integration supplies actual observations.

**Weighted milestones:** `pct = Σ(completed_step_weight) / Σ(all_step_weights) × 100`. Default each valid step weight=1; nonpositive/nonfinite weights rejected; empty milestone collection is unmeasured. A milestone record is never assigned a fabricated completion timestamp.

**Maintenance/boundary/exploratory/composite:** valid tracked goal types without a fabricated numeric percentage. Full maintenance-range and composite aggregation are **future scope**, not mislabeled as completed capabilities. The preexisting Goal Tracker still shows its own milestone/rhythm progress independently.

**Forecast:** require ≥3 valid measurement dates spanning ≥7 days. Compute `observed_daily_velocity = (last_value−first_value)/elapsed_days` and project if direction moves toward target; otherwise `not_converging`. Reject future observations, invalid rates, and projected duration >3650 days. Present as observed-rate arithmetic only, not a confidence-validated predictive claim.

**Priority:** candidate score `20 × clamp(0..5, 0.28 importance + 0.20 urgency + 0.17 dependency impact + 0.19 outcome relevance + 0.12 shared-benefit + 0.04 resource fit − 0.12 conflict cost)`. These are transparent proposed engineering weights. **Before** ranking, block unfinished prerequisites. Stable order by score and goal/action IDs. Fit candidates into optional available time and select up to three immediate focus actions without modifying any saved goal status. Deduplicate only matching canonical action keys; assign one time cost and `supports_goal_ids` to the shared action. No invented external calendar, clinical assessment or time data.

**Weekly review:** last seven days' observed/logged actions, deduplicated completed routine days, low-capacity days, outcome observation count, explicitly reported barriers, flag for stalled/prerequisite/strategy divergence. Unrecorded is unknown—not automatically failed or skipped. This is not a clinical score or a definitive success probability.

## 8. API and data contracts

Existing routes are left intact:

- `GET /goals` and `GET /goals/{asset}` (only extends static asset allowlist).
- `GET /api/goal-tracker?local_date=YYYY-MM-DD`: original cards, patterns, routines, existing progress.
- `POST /api/goal-tracker`; `PUT /api/goal-tracker/{gid}`: existing goal creation/change, status, steps, routine links.
- `POST /api/goal-tracker/{gid}/log`: existing execution and milestone events.

Additive member-authenticated AAI routes:

- `GET /api/goal-tracker/achievement?local_date=YYYY-MM-DD[&available_minutes=NN]`: all member goal reports, real linked routines, optional Check-In flags, 3 prioritized suggestions, 7-day review and evidence-gated recommendations.
- `PUT /api/goal-tracker/achievement/{gid}/settings`: user-specified metric type, baseline, target, unit, importance (1–5), estimated minutes (1–1440), weights and dependencies, `expected_revision`; both stores the version and updates existing member-owned goal `aai` config. **Requires CSRF**.
- `POST /api/goal-tracker/achievement/{gid}/measurement`: explicit `local_date`, `value`, `note`, `request_id`; record with stable idempotent key; repeated identical retry returns already_saved, contradictory retry is 409.
- `POST /api/goal-tracker/achievement/{gid}/barrier`: explicitly reported barrier code and note, date, idempotency key.
- `POST /api/goal-tracker/achievement/{gid}/proposal/{pid}/decision`: accepted/rejected recommendation decision for a currently available, authentic proposal; records decision only and returns `plan_altered:false`.
- `GET /api/goal-tracker/achievement/{gid}/versions`: only that member's goal configuration history.

**Authorization:** every AAI route calls the existing member authenticator; every mutation calls existing `protect(req)` CSRF; member-owned goal lookup happens before writes. No client-provided user IDs are trusted. All stored records are encrypted by the existing member store contract. Every `list_records` scope remains `mainstream`, and `uid` is derived from current member session. Arbitrary IDs that do not belong to that member return 404; unauthorized sessions fail. Any schema/route ownership changes must fail in compatibility preflight rather than downgrade protection.

**Validation:** numeric baseline/target finite, directionally sensible, nonzero denominator; binary target 1 and observations 0/1; unique valid milestone step IDs; unknown dependency and cycles rejected; event request IDs constrained; date cannot be in the future; time budget 0–1440; data length and positive weights bounded; versions use optimistic revision guard. Member note is never analyzed or exported to other tools.

**Storage semantics:** existing PostgreSQL migration uses ANEIRA's legacy SQLite-compatible record API through `postgres_compat.py`. This package **does not** assert the underlying DB table design; new AAI records go through existing encrypted member storage. At scale, evaluate paginated reads and query cost before adding indexed relational side tables. If future side tables are justified, use transactional outbox, composite member foreign keys, constrained indexes, migration rollback, backfill, and preservation of encryption policy; do **not** create dual canonical copies.

## 9. Experience design and functional continuity

A. Preserve currently installed Daily Routines luxury page: header artwork, maroon/plum, dusty rose, warm cream, gold ornamentation, textured gradients, 20 templates, manage routine controls, daily checkoffs, today completion and history. Do not edit its HTML, CSS, JS or data.

B. Preserve current Daily Check-In approved art, meter controls, sleep/mood/focus inputs, streak, save flow, dynamic Daily Mirror and first-person Grounding Affirmation. Do not edit its HTML, CSS, JS, server-side affirmation logic or data.

C. Match the **existing goal page** to the current owner-approved Routine color/typography tokens in a strictly goal-scoped stylesheet. No other pages may be styled. Keep existing goal tabs, goal editor, 14-day strips, cards and pattern panel. This does not authorize a redesign or changing the approved artwork of other pages.

D. New content: `Today's priority actions` compact above goal cards, while the explanation, outcome measurements, settings, barrier entry and member-approved recommendations are behind a native `details` section after goal cards. No new global navbar entry, gamification, icons, popup paywalls, animated widgets, third-party analytics or pervasive modals.

E. All member content inserted through DOM `textContent`, not unsafe `innerHTML`. All new JS loaded same-origin with `defer` to satisfy `script-src 'self'` CSP. Native buttons/forms preserve keyboard access, visible focus, screen-reader status feedback and form validation.

F. Responsive behavior must be checked for iPhone safe areas and original one-screen Daily Routine and Daily Check-In approved viewports; those existing two screens are **never changed**, and the expanded Goals page can scroll within its own existing page flow. Do not assume copied CSS tokens imply exact pixel equivalence; reference screenshots and browser measurement are mandatory before rollout.

## 10. Seven practical member workflows (exact expected state changes)

1. **Savings goal:** member creates `Emergency reserve` with steps. Adds outcome `increase`, baseline 200, target 2000 USD. The Go-to-goal progress remains milestone progress, whereas AAI outcome progress remains unmeasured until member records an actual balance. Recording 650 yields 25% outcome progress; completing more budget routines alone does not change 25%.
2. **Nursing license renewal:** member sets prerequisites (`collect documentation` before `submit application`), and a yes/no documented outcome. Next-step selection respects unfinished prerequisites; applications completed is not “license awarded” unless measured by member.
3. **Small-business launch:** member links existing `Financial Reset` and `Focus & Productivity` routines to the goal. The same underlying `Financial Reset` routine step can support multiple goals once; different business milestones still require separate work.
4. **Education:** member records real practice assessment scores toward target and sessions separately. Flat scores despite frequent sessions produce a *suggestion* to review the strategy; software does not infer intelligence, abilities, diagnoses or completion.
5. **Household readiness:** member selects a recurring routine and an explicit measurable weekly completion target. Checkoff undo is reflected in today's routine progress; absence of a checkoff does not imply failure or alter the goal.
6. **Daily constrained workload:** member enters 30 minutes; planner offers up to three dependency-eligible steps that fit the budget, with shared routine steps counted once. Check-In with a low energy indicator can surface the existing member-defined smaller step, but no medical conclusion.
7. **Stalled goal:** repeated barriers or 3+ days without *previously observed* action triggers an evidence-based suggestion to clarify, shrink, resource or reassess. User accepts or dismisses; only explicit separate editing changes the actual goal. `someday`, `paused`, `completed` and `archived` statuses are left intact.

## 11. Test and acceptance requirements

**A01** Existing goal page still opens for authenticated active member; unauthenticated users cannot access it. **A02** Existing `/api/goal-tracker` JSON shape intact. **A03** Existing create/edit/log endpoints intact. **A04** Existing 20 daily routine templates work. **A05** Existing checkoff undo correct. **A06** Existing goals linked to multiple routines work. **A07** Check-In form remains unchanged. **A08** Mirror and Grounding Affirmation generated and saved separately. **A09** Check-In optional for goal plan. **A10** Users can have >3 saved active goals without silent demotion. **A11** Exactly up to three actionable suggestions appear without modifying statuses. **A12** Actual shared routine action costs one time slot. **A13** Different action IDs are not conflated.

**A14** Milestone weighted percentages correct; no fake denominator. **A15** Increase and decrease correct. **A16** Valid zero and negative progress kept mathematically. **A17** Missing numeric values are unknown, not 0. **A18** Binary requires actual 0/1 observation. **A19** Dependency cycles and unknown references blocked. **A20** Blocked candidates cannot rank. **A21** Budget 0–1440 validated, with no over-allocation. **A22** Forecast only with sufficient independent data and aligned velocity. **A23** Contradictory observations and idempotency retries rejected. **A24** Undo of routine step reflected, even if previous true event remains. **A25** Missing days never automatically count as failure. **A26** Divergence suggestion requires recorded activity and actual outcome evidence. **A27** Barrier-specific recommendations use member-reported barriers, not psychological assumptions.

**A28** Recommendation decision never silently rewrites goal. **A29** Revision lock prevents accidental stale update. **A30** Member can retrieve their own plan history. **A31** Another member's goals, history, measures, barriers and decisions never leak. **A32** CSRF required on all mutations. **A33** Existing encrypted PostgreSQL compatibility works through real integration tests. **A34** No database migration or external paid API required. **A35** CSS/JS only apply to original goal page, no changes to other pages. **A36** Original check-in and routine reference visuals unchanged. **A37** Mobile and desktop goal page pass visual reference approval. **A38** Render/CSP and signed-in session behavior verified in staging. **A39** No change to existing home navigation, billing, Stripe, other intelligence engines or audio work. **A40** Rollback restores original two patched source files and removes only added AAI files.

Automated package tests verify **isolated** implementations of key requirements, not all 40 application-wide acceptance criteria. For changes specific to this historical AAI package, use its relevant end-to-end and browser verification; ordinary application releases follow current deployment guidance.

## 12. Historical proposed AAI integration sequence

**Phase 0 — source fidelity:** Confirm live deployment branch, latest SHA, all site assets and original 3-tool contracts. Freeze screenshots of Daily Routine, Daily Check-In and Goals on both desktop and iPhone. Confirm branch diff and baseline test pass before local changes.

**Phase 1 — additive integration:** Run installer dry-run; apply in a local checkout or isolated review branch. Verify exactly seven new/changed file paths: original goal tracker Python+HTML modified, 5 new AAI package/goal script/style modules. Restore backups or discard branch if preflight fails. Never touch `aneira_embedded_bundle.py` or run unwanted visual installers.

**Phase 2 — service verification:** Run `python -m pytest` package test suite, original goal engine verification and ANEIRA's full original tests, PostgreSQL service smoke tests and zero-knowledge member isolation checks with disposable accounts. Exercise all AAI endpoint error paths, duplicate request retries, concurrent settings version, 4th active goal, no-checkin scenario, zero values, routine undo, and actual dates.

**Phase 3 — visual and accessibility verification:** Manually compare authenticated rendered Goals page with approved Daily Routines/Check-In references at all owner-relevant breakpoints; ensure gold/plum/cream/rose palette and controls behave. User approves screenshot comparison; no unauthorized redesign, no unrelated CSS cascade, no changes to existing artwork.

**Phase 4 — rollout of this package:** Verify relevant authorized changes; use the ordinary release workflow described in `DEPLOYMENT_AND_ROLLBACK.md`; capture error rate, latency, database queries, member engagement and data correctness. Roll back affected goal files via backups/branch commit and remove additive source files if any critical regression; no destructive database rollback required because new records are in existing member store.

**Phase 5 — high-impact enhancements:** Add a deeper intake decomposition engine (member-approval), composite/maintenance metrics, explicitly governed cross-goal conflict graph, actual time vs outcome efficiency, recovery plan-version *apply* and undo, per-member explanations, optional reminders after user opt-in, slow query optimizations. Each enhancement is independently testable and must preserve the original three tools.

## 13. Commercial telemetry, evaluation and privacy

Measure the *feature's product value*, not clinical outcomes: goal setup completion, percentage creating a measurable outcome, routine-link reuse rate, daily actionable suggestion use, recommendation accept/reject and later real plan edits, percentage of real outcome entries per active goal, week-4 re-engagement, first measurable milestone and member reported value. Use opt-in aggregation and ANEIRA's existing consent/privacy terms. Do not send personal reflection, medical, relationship, check-in text, or goal notes to unrelated vendors. Validate actual paid conversion/retention before business forecast; the earlier market competitor prices are context, not guarantees.

For evaluation, compare before/after or appropriately controlled member groups for setup friction and sustained usage, not by cherry-picking enthusiastic app reviews. Report missing data rather than imputing private competitor revenue or claiming proven engagement lift.

## 14. Product-authority lock and scope boundaries

Nothing in this package authorizes a new home tile, fourth independent tracker, renamed routine controls, a synthetic “AI companion,” changed check-in questions, new theme colors, substituted photos/art, deleted workflow stages, changed membership system, additional API costs, or direct database writes. This historical package is not itself authorization for a release; an owner-authorized ordinary release follows current deployment guidance. The current approved Routine and Check-In screens must stay as they are. If the real branch differs from inspected source or the user has newer approved design files, integration should be re-audited before committing. This package delivers an executable additive engine with a clear status ledger—not a claim that all proposed research mechanisms have already shipped.
