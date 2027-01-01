# Existing Product Boundaries & Atlas Reconciliation

This package intentionally **does not duplicate or reconstruct** any independent sibling ANEIRA product:
- **Cognitive Shuffle** — owned by Rumination Hub / sibling module.
- **Breathing Bubble** — owned by its dedicated independent hub.
- **Rumination Hub** — owned separately.
- **Stillness Key** — referenced here solely as a boundary pointer; do not replicate.
- **CBT Exercises** — owned separately outside Sleep Suite.

## Items for Atlas to Reconcile Against `chdarden23-jpg/Amiera`
1. **Cross-links**: Wire outbound router links only; keep audio engines strictly isolated (stop Sleep Suite audio before handing off if required by host policy).
2. **Existing 9 Timer Values**: Populate `config/timer_config.json` `TIMER-01..09` from the existing repo.
3. **Existing Approved Names & R2 URLs**: Populate `config/r2_asset_registry.json` (`COL-01..06`, `ENV-001..066`, `GFX-001..264`, `STEM-01..21`, `STORY-01..13`, `GUIDED-01..05`, `AFF-01..03`, `ONS-*`, `RESET3AM-01`) with owner-approved names and Cloudflare R2 URLs.
4. **8-Theme Mobile CSS System**: Bind `--ss-*` CSS custom properties in `experience/css/sleep_suite_shell.css` to the existing shared mobile theme tokens.
5. **FastAPI & Database**: Bind `SleepSuitePersistencePort` to ANEIRA's existing PostgreSQL/SQLite pool and mount `build_fastapi_router(..., get_current_member_id=...)` using existing auth.
