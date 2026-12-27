# ANEIRA — Current deployment path and historical database cutover checklist

## Ordinary application releases

As configured on 2026-12-27, the production service is Render **Amiera** (`srv-db5j8najnfac73amo9i0`) in the existing owner workspace, tracking `aneira-postgres-migration` in `chdarden23-jpg/Amiera`. Automatic deployment is off; publication is initiated by an authorized manual deployment of the intended commit. Verify the branch head, relevant tests, live deployment status and affected behavior. The owner can authorize an ordinary production release at any point when the requested change is ready. Development sprint labels, historical review-only packages, and SDLC orchestration status are not independent production release prohibitions.

The remaining checklist documents the original proposed SQLite-to-PostgreSQL cutover. Its backup, rehearsal, freeze and data-preservation requirements are specific to actual database migrations or backend switches; they are not ordinary application release gates. Historical evidence is retained in Git history.

## Non-negotiable prerequisites

1. Identify the correct live Render web service: `srv-db5j8najnfac73amo9i0`; independently confirm domain ownership/mapping and review the authoritative `ANEIRA_DATABASE` value **inside Render**, without copying it into chat.
2. Confirm the real SQLite main file and separate education file on the 1 GiB persistent disk. Inspect SQLite integrity and `PRAGMA foreign_key_check`. Preserve WAL-backed data using SQLite's online backup API; copying a live `.sqlite3` file alone is NOT sufficient.
3. Create and verify encrypted, restorable off-service copies. Keep originals untouched. Preserve the exact existing `ANEIRA_ENCRYPTION_KEY` and education key so encrypted user content remains decryptable. Test restoring both copies in an isolated location.
4. Confirm authenticated owner, sessions, memberships, Stripe IDs, promo/complimentary access, education, journal, goals, routines, and organization records on the rehearsal snapshot. Record counts/digests.
5. For a new database migration, use a dedicated review branch. Confirm source diff is restricted to database compatibility, migration tests/utilities and freeze guard; confirm 36 local tests and perform real PostgreSQL tests using an isolated schema (not the production `public` schema).

## Rehearsal

1. Use an online, consistent SQLite snapshot of both databases while normal operation continues. Run `migration/snapshot.py` where the persistent disk is mounted; keep the snapshot and manifest in access-restricted off-service backup storage.
2. Supply `ANEIRA_POSTGRES_DSN` exclusively through Render's secure environment; never paste its value into a chat, file or code commit. Make sure this account is granted CREATE SCHEMA if doing an isolated rehearsal.
3. Run `migration/migrate.py --main-snapshot <main_backup> --education-snapshot <education_backup> --backup-manifest <verified_manifest> --report <private_report_path> --target-schema aneira_rehearsal --create-schema --apply`.
4. Require every source table, every row, all encrypted BLOB fields, every foreign key, index, generated sequence, and source-vs-destination digest to reconcile exactly. The script is transactional and refuses to use a non-empty schema.
5. Run actual PostgreSQL integration tests against this isolated schema/DSN; test live-app code on test accounts, including Stripe webhook replay/idempotency and organizational isolation. Do not use real Stripe side effects or live customers in test traffic.
6. Test SQLite restore and test rollback on isolated deployment. Any rehearsal failure blocks production cutover.

## Final authorized cutover

**Do not perform this sequence until the owner explicitly authorizes the exact reviewed deployment and the production backup plus rehearsal are verified.**

1. Disable all new writes using the dormant `ANEIRA_MIGRATION_WRITE_FREEZE=1` switch on approved code (including webhook POSTs, which return HTTP 503 for retry). Confirm the original deployment now rejects writes and that no worker can write in the background. Treat in-flight requests separately; wait for them to complete before snapshot. Verify an actual write barrier rather than assuming middleware alone covers all writers.
2. From the mounted disk, take fresh SQLite snapshots **after** write freeze with `snapshot.py`. Securely copy the files and manifest off the web service. Verify integrity, counts and digests; these authoritative final backups supersede the rehearsal snapshots.
3. With PostgreSQL 18 `public` verified empty and securely configured, run the transfer script with `--target-schema public --apply --final-cutover-authorized` against the final snapshots, with no `--create-schema`. Every row and per-table digest must match. The script writes the verified migration marker only after all checks pass.
4. Deploy only the authorized branch commit and set `ANEIRA_DB_BACKEND=postgres` and `ANEIRA_POSTGRES_DSN` securely in Render. Never reuse `ANEIRA_DATABASE` to carry a Postgres URL because it is also needed for the source path reference. Preserve Fernet/Stripe/Gemini secrets exactly.
5. Verify fast startup; sign in existing owner/member; register synthetic new member; verify paid, promo, complimentary and organization access; journal create/read; education progress; goals/routines; affirmations; grief; rumination; sleep; breathing; admin actions; database connectivity; persistence after restart; and Stripe webhook replay/idempotency. Monitor failures without exposing personal records in logs.
6. Clear freeze only after verified production checks. Confirm member writes and webhook retries are processed and re-verified after resume. Retain original SQLite backups securely until the authorized retention decision.

## Rollback / irreversible boundary

- **Before PostgreSQL accepts any new writes:** keep freeze enabled, restore the previous approved deployment/SQLite backend settings, confirm the **original** SQLite disk data remains intact, verify accounts, and then lift freeze. Do not delete either data source.
- **After PostgreSQL accepts writes:** simply pointing ANEIRA at the older SQLite snapshot will **lose new PostgreSQL activity**. Safe rollback requires a separately tested, complete reverse synchronization of all post-cutover writes or a freeze-and-forward-repair strategy. Neither reverse synchronization nor a real-world rollback test was executed here. Treat that as a hard release gate; there is no proven zero-data-loss post-write rollback yet.
- For a new database migration, confirm the current service configuration and cutover authorization before deploying. The original branch-creation HTTP 403 and former `main` auto-deploy configuration were historical observations, superseded by the ordinary release path above.
