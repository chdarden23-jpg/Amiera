# Cloudflare R2 Integration Readiness Guide

## Connecting Approved Assets
1. Add your approved Cloudflare R2 custom domain(s) to `config/r2_integration_template.json` (`allowed_r2_hosts`).
2. Populate `r2_url` (HTTPS only), optional `checksum_sha256`, `mime_type`, `duration_seconds`, and `width_px`/`height_px` in `config/r2_asset_registry.json` or call `registry.connect_asset_url(slot, url)`.
3. Replace or update any URL without rebuilding the application.

## Unconnected & Unavailable Asset Handling
- `r2_url: null` is marked `UNCONNECTED_OWNER_SLOT` (intentional, not a defect).
- Attempting playback on an unconnected slot cleanly transitions `PlaybackEngine` to `asset_unavailable` with a non-crashing message.
- `fixture://` URIs are strictly rejected unless `allow_fixture_uris=True` / `allow_fixture=True` in automated tests.
