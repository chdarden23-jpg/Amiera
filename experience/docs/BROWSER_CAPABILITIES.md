# Browser Capabilities & Platform Limitations

| Capability | API | Chrome/Edge | Safari / iOS Safari | Notes |
|---|---|---|---|---|
| 4-Channel Audio / DSP | Web Audio API | Full | Supported (requires user gesture to unlock) | `AudioContext` is never created on page load. |
| Lock-Screen Controls | `navigator.mediaSession` | Full | Partial (iOS 15+, requires active `<audio>` playback; Web Audio-only nodes may not display lock-screen controls reliably) | Keep an active `<audio>` element bound when playing narration/stems. |
| Screen Wake Lock | `navigator.wakeLock` | Full (HTTPS) | Supported iOS 16.4+ Safari | Re-requested automatically on `visibilitychange`. |
| Fullscreen | `requestFullscreen()` | Full | Limited on iPhone iOS Safari (not supported on arbitrary `<div>` elements; iPadOS/desktop supported) | Gracefully feature-detected; falls back to `100dvh` single-screen shell. |
| Background Audio | HTML5 `<audio>` + Web Audio | Full | iOS Safari suspends pure Web Audio when screen locks unless an active `<audio>` stream is playing; OS timers may throttle | Timers use wall-clock delta (`Date.now()`) reconciliation on `visibilitychange`. |

## Verification Status Note
This sandbox has **no Node.js, npm, Playwright, Chromium, or Firefox runtime installed**. JavaScript modules and CSS were statically checked via Python (brace/paren balance, HTTPS-only, no autoplay), and `tests/browser_verification.mjs` is provided for Atlas/Chrissie to run in a real browser/Node environment.

## Integrated candidate verification
The integrated candidate was tested using local Chromium and a disposable PostgreSQL database with fictional member sessions. Five target viewports, member-scoped routes, internal scrolling, idle entry, persisted display modes, mixer channel independence, null media status, escaped free text and responsive theme tokens were exercised. No physical Safari/iPhone or real production audio recordings were tested.
