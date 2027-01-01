# Experience Package — Integration & Presentation Guide

## Responsive Presentation Standards
- Single-screen locked viewport (`100dvh`, `overflow: hidden`); scrolling occurs **only** inside `.ss-scroll-chamber`.
- **Master mobile standard:** `709 × 1266 px`
- **Supported responsive breakpoints:** `390 × 844`, `709 × 1266`, `768 × 1024`, `1366 × 768`, `1920 × 1080`.
- **Safe areas:** Uses `env(safe-area-inset-*)` with `viewport-fit=cover`.

## Display Modes (Ocean & Night Sky & Suite-Wide)
Controlled via `data-display-mode` on `#ss-stage`: `standard`, `dim`, `ember`, `amber`, `oled` (true black `#000000` background). Persisted in `MemberSleepProfile.display_preferences`.

## Isolated Audio Engines
- `SleepPlaybackEngine` (`js/playback_engine.js`) handles narration + ambient bed, 9 configurable timer slots, continuous all-night mode, progressive equal-power fade-out, `mediaSession`, `wakeLock`, and `visibilitychange`.
- `PersonalSoundMixerEngine` (`js/mixer_engine.js`) handles 4 independent Web Audio API channels with real-time brown/pink/green noise buffers, lowpass adaptive warmth filter, and feature-detected `StereoPannerNode`. Mutating one channel never restarts unrelated channels.
- Neither engine creates an `AudioContext` or calls `.play()` automatically on page load.

## ANEIRA connection points
- Member page: /sleep-soundscapes; existing navigation remains unchanged.
- Same-origin data: /api/sleep-suite/manifest, /api/sleep-suite/timer-config, /api/sleep-suite/profile and the scoped preference, favorite, mix, position, search and session-log routes (see core/docs/RECONCILIATION.md).
- Owner media slots: edit core/config/r2_asset_registry.json using exact approved asset URLs only. Allowed hostname in core/config/r2_integration_template.json. All 358 slots currently null intentionally. No production audio recordings have been fetched or synthesized.
- Theme tokens: experience/css/theme_tokens.css is the exact color/material declaration subset from the current ANEIRA master stylesheet, selected by the existing assets/js/master-theme.js. It includes no quilt or global-layout CSS. Only existing shared lotus artwork is used on the entry screen.
- The proposed manuscripts remain outside all production files.
