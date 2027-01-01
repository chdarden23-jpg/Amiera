# Rumination Hub isolated integration

Owner-approved ZIP: ANEIRA_Rumination_Hub_Complete.zip, 909163 bytes, SHA-256 b1a5d70998916ffa83ad246ac141da1aceb7a5016fbe84873417fd4a92ff5254.
All 22 listed archive checksums verified. The ZIP contains 24 entries including one directory and 23 files. Original artwork is checked against artwork-sha256.txt. Original engine and CSS are unchanged. Hypnosis uses the original 925×1536 canvas; others 1024×1536.

## Connections
- Existing /rumination-hub and member session/entitlement path; exact nested routes for three experiences and existing Home navigation.
- /api/rumination/reality-check uses existing server-side Gemini provider transport and model, same-origin CSRF, existing authenticated member check, no client credential or free-text filtering, no persisted member text. No fallback response.
- Owner authorized GEMINI_API_KEY use exclusively for Reality Check. No Render value retrieved or modified. Actual live response remains unverified: candidate route is not deployed and the Render connector does not execute server runtime commands.
- Hypnosis sources and Shuffle music remain unconfigured until exact owner-approved production playback URLs are provided. History identified four retired narration files, one previously coming-soon session, and procedural Shuffle audio. None was substituted or restored.

## Verification
Run `npm test` here. From repository root run `python -m pytest tests/test_rumination_integration.py tests/test_foundation.py`. Browser test:
`PYTHONPATH=. CHROMIUM_EXECUTABLE=/path/to/chromium python rumination_hub/tests/browser_integration.py`.
The browser regression loads actual candidate files in Chromium via same-origin local routing and exercises the actual isolated API's missing-session response. It does not claim successful live Gemini or audio playback. The backend contract test uses explicitly local test fixtures, not production responses. Screenshots are isolated Chromium renderings, not physical iOS Safari.
