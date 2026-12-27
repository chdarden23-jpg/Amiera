# ANEIRA — Historical migration validation / evidence status

This is the original migration-package validation record, not current deployment status. It does not impose release requirements on routine application changes.

| Evidence | Result |
|---|---|
| Uploaded ZIP extraction | Success — original wrapper recognized and embedded app extracted |
| Source match with GitHub live `main.py` | Verified — Git blob SHA `a9126f52780c08c6cf54869b095d5235774453d2` |
| Render primary web service | Verified — `srv-db5j8najnfac73amo9i0` |
| Render persistent disk | Verified configured — `/var/data`, 1 GiB |
| Actual SQLite database location | Unverified — `ANEIRA_DATABASE` value unavailable; default code path not proof |
| Other SQLite source | Verified in code — distinct education file unless override; live path unavailable |
| Render PostgreSQL 18 availability | Verified via connector — available and version 18.7 |
| PostgreSQL public schema | Verified — 0 tables at read-only query time |
| Existing FastAPI import | Success — 293 routes on local SQLite |
| Existing regression suite | **22 passed** |
| New adapter / manifest tests | **14 passed** |
| Python compile check | Passed for extracted app |
| Local test SQLite backup | Passed — synthetic 33 main + 5 education tables, integrity/fk checks |
| Live PostgreSQL DML + schema tests | NOT EXECUTED (no permitted writable isolated connection) |
| Production data backup and restoration | NOT EXECUTED (live SQLite file unavailable) |
| Production reconciliation and rehearsal | NOT EXECUTED |
| Post-cutover persistence | NOT EXECUTED |
| Full zero-loss rollback rehearsal | NOT EXECUTED |
| GitHub migration branch | BLOCKED — 403 `Resource not accessible by integration` |
| Production code changes/deploy | NONE |

**Do not conflate passing local SQLite/adapter tests with end-to-end production migration success.**
