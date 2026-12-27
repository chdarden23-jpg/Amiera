# ANEIRA — Historical PostgreSQL 18 migration architecture inventory

This records the original migration-preparation snapshot, not current application architecture or deployment policy.

**Source:** exact uploaded repository ZIP, with GitHub `main.py` blob SHA matched to extracted `main.py`.
**Runtime packaging:** repository `main.py` contains two compressed base85 payload segments across `main.py` and `aneira_assets.py`. The actual 611-file app payload is extracted into a temporary directory; `main.py` then injects its FastAPI core. Missing source-level module files at the repository root are therefore expected, not deployment defects.
**Local smoke test:** imported 293 routes and initialized the app using isolated SQLite storage; no live member data was accessed.

## Production infrastructure (read-only connector evidence)
- Historical service configuration at original inspection: `Amiera`, `srv-db5j8najnfac73amo9i0`. The branch and auto-deployment status described by that snapshot have been superseded; see `DEPLOYMENT_AND_ROLLBACK.md` for the current release path. 1 GiB persistent disk at `/var/data`, 1 instance, Virginia, command `uvicorn main:app --host 0.0.0.0 --port $PORT`.
- Separate service `Amiera-`: `srv-db5il9qd0e5s73fjspt0`, different repository and environment; it is **not** used as a migration target.
- PostgreSQL resource `aneira-db`: ID `dpg-dcfmkc5g1s2s73b580k0-a`; v18.7, Virginia, plan 0.1 CPU/256 MB, available; read-only query showed **0 tables** in `public`.
- Render primary service environment includes `ANEIRA_DATABASE`, but connector exposes only variable names. The value was **not** read. The code defaults to `/var/data/aneira.sqlite3` only if no value is configured.
- Education database URL override `ANEIRA_EDU_DATABASE_URL` was **not** present in primary service variable names; its code default is a separate `aneira_education.sqlite3` file adjacent to the main DB. Both production file locations require live confirmation.
- Official custom-domain mapping to this specific service was not independently verified; source code redirects its canonical Render subdomain to `aneiraapp.com`.

## Database modules and data domains
- `storage.py`: accounts, password hashes, sessions, records (encrypted), password resets, administration.
- `membership.py`: Stripe subscriptions, customers, trials, promo codes, webhook events, corporate inquiries.
- `org_licensing.py`: organization accounts, assignments, checkout/events, invitations, seat/entitlement changes.
- `dashboard/`: grief, rumination, daily affirmations, calibrations, vault, check-ins, goals, routines, tracking and encrypted records.
- `breathing_hub/service.py`: breathing preferences and session history; original direct SQLite connection.
- `sleep_suite/repository.py`: settings, favorites, mixes and sessions; original direct SQLite connection.
- `disengagement_engine.py`: session metrics; original direct SQLite connection.
- `aneira_education/models.py`: independent SQLAlchemy SQLite storage for reader progress, check-ins, reflections, worksheets, context tokens.

## Exact tables from the local isolated application startup
**Important:** Counts below are schema **table counts** from synthetic local startup, not production records.

### Main database (33 tables)

| Table | Columns | Foreign keys |
|---|---:|---:|
| `affirmation_calibrations` | 6 | 1 |
| `affirmation_vault` | 8 | 1 |
| `aneira_codes` | 10 | 3 |
| `aneira_complimentary_memberships` | 3 | 0 |
| `aneira_corporate_inquiries` | 9 | 0 |
| `aneira_free_trials` | 3 | 1 |
| `aneira_organizations` | 6 | 2 |
| `aneira_phoenix_notes` | 6 | 1 |
| `aneira_redemption_attempts` | 3 | 1 |
| `aneira_subscriptions` | 8 | 1 |
| `aneira_trial_issuance` | 6 | 0 |
| `aneira_webhook_events` | 2 | 0 |
| `daily_affirmations` | 11 | 1 |
| `disengagement_sessions` | 4 | 0 |
| `emotion_logic_entries` | 10 | 1 |
| `grief_assessments` | 6 | 1 |
| `grief_exercise_logs` | 6 | 1 |
| `grief_profiles` | 4 | 1 |
| `grief_reading_progress` | 4 | 1 |
| `grief_unsent_vault` | 4 | 1 |
| `org_v2_accounts` | 18 | 1 |
| `org_v2_assignments` | 5 | 2 |
| `org_v2_checkout` | 3 | 1 |
| `org_v2_events` | 2 | 0 |
| `org_v2_inquiries` | 9 | 0 |
| `org_v2_invites` | 7 | 2 |
| `org_v2_pending_changes` | 9 | 1 |
| `records` | 6 | 1 |
| `resets` | 4 | 1 |
| `rumination_reflections` | 8 | 1 |
| `rumination_sessions` | 8 | 1 |
| `sessions` | 3 | 1 |
| `users` | 6 | 0 |

### Education database (5 tables)

| Table | Columns | Foreign keys |
|---|---:|---:|
| `aneira_edu_chapter_reflections` | 6 | 0 |
| `aneira_edu_chapter_worksheets` | 6 | 0 |
| `aneira_edu_context_tokens` | 7 | 0 |
| `aneira_edu_micro_checkins` | 10 | 0 |
| `aneira_edu_page_progress` | 6 | 0 |

## Change scope

New runtime path is controlled by `ANEIRA_DB_BACKEND=postgres` (default: SQLite). The PostgreSQL target must contain `aneira_migration_control` with verified status before the app can connect. The account-admin bootstrap does not reset migrated owner password hashes. Existing SQLite behavior remains the default. 
Results from the connected Code Tytor review are not considered independent end-to-end validation.

## Critical blockers and unverified facts

1. Cannot read production SQLite files or their WAL files through current Render connector. **No production backup has been obtained or tested.**
2. Production SQLite paths cannot be verified without inspecting the live `ANEIRA_DATABASE` value and the disk; no credential values should be pasted in chat.
3. No production-data rehearsal and no real PostgreSQL DML/transaction tests were possible; the Render Postgres query connector is read-only and local runtime lacks Postgres binaries and psycopg packages.
4. GitHub connector returned HTTP 403 `Resource not accessible by integration` on creation of dedicated migration branch; repository was left unchanged.
5. No release approval was requested or granted; no deployment, backend-switch, destructive operation, or production database write performed.
