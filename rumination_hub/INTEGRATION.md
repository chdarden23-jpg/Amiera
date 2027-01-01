# Rumination Hub isolated integration

Owner-approved ZIP: ANEIRA_Rumination_Hub_Complete.zip, 909163 bytes, SHA-256 b1a5d70998916ffa83ad246ac141da1aceb7a5016fbe84873417fd4a92ff5254.
All 23 listed archive checksums verified. The ZIP contains 24 files, including the checksum manifest. Original artwork is checked against artwork-sha256.txt. Original engine and CSS are unchanged. Hypnosis uses the original 925×1536 canvas; others 1024×1536.

## Connections
- Existing /rumination-hub and member session/entitlement path; exact nested routes for three experiences and existing Home navigation.
- /api/rumination/reality-check uses existing server-side Gemini provider transport and model, same-origin CSRF, existing authenticated member check, no client credential or free-text filtering, no persisted member text. No fallback response.
- Owner authorized GEMINI_API_KEY use exclusively for Reality Check. No Render value retrieved or modified. Actual live response remains unverified: candidate route is not deployed and the Render connector does not execute server runtime commands.
- Audio configuration is intentionally separate from application engineering. In `rumination_hub/connections.js`, assign each of `audioAssets.hypnosis['Quiet the Overthinking']`, `['Break the Thought Loop']`, `['Release the Trauma Bond']`, `['Emotional Reset']`, and `['Reclaim Your Control']` its own approved playable URL; set `audioAssets.shuffleMusic` to the approved background music URL. All six slots intentionally default to null. Replace individual URLs without changing the engine, timing, artwork or UI. Do not put secrets in the client file. Confirm final assets' HTTP media type, byte-range support and browser playback separately when the owner connects them.
- Hypnosis uses the selected source's real HTMLMediaElement duration/current time and resets/cancels previous selection. Shuffle uses the original single Engine clock; music, when configured, plays with the session, pauses/stops on control actions, and loops until automatic completion. Browser autoplay rejection is reported rather than silently bypassed. There are no substitute recordings, no audio synthesis, and no gain/DSP changes.

## Verification
Run `npm test` here. From repository root run `python -m pytest tests/test_rumination_integration.py tests/test_foundation.py`. Browser test:
`PYTHONPATH=. CHROMIUM_EXECUTABLE=/path/to/chromium python rumination_hub/tests/browser_integration.py`.
Media-state contract: `PYTHONPATH=. CHROMIUM_EXECUTABLE=/path/to/chromium python rumination_hub/tests/browser_media_state.py`.
The browser regression loads actual candidate files in Chromium via same-origin local routing and exercises the actual isolated API's missing-session response. It does not claim successful live Gemini or audio playback. A separate browser media-state harness verifies independent slots and play/pause/seek/restart/stop, stale selection cleanup and Shuffle synchronization using test-only HTMLMediaElement method instrumentation; it never requests or produces any audio bytes. The backend contract test uses explicitly local test fixtures, not production responses. Screenshots are isolated Chromium renderings, not physical iOS Safari.
