# ANEIRA PostgreSQL 18 — Prepared source bundle

**Status: local preparation only. NOT deployed. NOT migrated. No production SQLite backup has been obtained.**

The runtime source remains SQLite by default. `main.py` and `aneira_assets.py` contain the rebuilt embedded ANEIRA application. The new PostgreSQL layer is included in that payload and also provided as readable root-level `postgres_compat.py`.

The `migration/` scripts are separately readable at the repository root and within the embedded application bundle. The backup script needs filesystem access to BOTH the authoritative production main and education SQLite files, which the connected Render API did not provide.

**Do not upload/merge this package to the auto-deployed main branch.** The connected GitHub integration refused creation of a dedicated branch (HTTP 403). First obtain GitHub branch-write permission, review the diff, verify a live-data backup, run a real PostgreSQL rehearsal, and receive explicit owner approval for deployment.

See `ARCHITECTURE_INVENTORY.md`, `VALIDATION_STATUS.md`, and `DEPLOYMENT_AND_ROLLBACK.md` for evidence and gates. No production member data is included in this package.
