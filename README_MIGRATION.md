# ANEIRA PostgreSQL 18 — Historical migration source bundle

**Historical record of the original migration-package preparation, not current release status or instructions.** Current ordinary application releases use the existing production branch and Render service described in `DEPLOYMENT_AND_ROLLBACK.md`.

The runtime source remains SQLite by default. `main.py` and `aneira_assets.py` contain the rebuilt embedded ANEIRA application. The new PostgreSQL layer is included in that payload and also provided as readable root-level `postgres_compat.py`.

The `migration/` scripts are separately readable at the repository root and within the embedded application bundle. The backup script needs filesystem access to BOTH the authoritative production main and education SQLite files, which the connected Render API did not provide.

The original preparation encountered a branch-creation HTTP 403; that event is historical. The migration rehearsal and backup requirements apply only to an actual database migration or backend cutover, not to routine application releases.

See `ARCHITECTURE_INVENTORY.md`, `VALIDATION_STATUS.md`, and `DEPLOYMENT_AND_ROLLBACK.md` for evidence and gates. No production member data is included in this package.
