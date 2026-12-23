# ANEIRA internal source-style retirement manifest

Development branch: `design/aneira-owner-visual-contract-20261223`
Production baseline: `475b314817b0b4de559568e241ee639547cfc222`
Status: source refactor committed for CI verification; visual equivalence NOT certified.

## Bucket A: source-level changes
- `luxury_ui/owner-native.css`: original 841 CSS priorities; removed 830; retained 11 for explicit functional/accessibility behavior; normal declarations moved into `aneira-owner-native` layer.
- `aneira_visual_standard.py`: numerical design contract and all four original theme selector names retained; generated token/role CSS moved into `aneira-tokens` layer.
- dv_exact_ui/mobile.css: retired global html:has(#dv-approved-mobile) body>:not(#dv-approved-mobile) display:none!important
- dv_exact_ui/mobile.css: moved internal presentation rules into aneira-legacy cascade layer; removed 0 competing !important markers; image and functional selectors retained
- grief_home_ui/mobile.css: retired html:has(#gh-approved-home:not([hidden])) body>#app display:none!important
- grief_home_ui/mobile.css: moved internal presentation rules into aneira-legacy cascade layer; removed 2 competing !important markers; image and functional selectors retained
- achievement_center_ui/home-v2.css: moved internal presentation rules into aneira-legacy cascade layer; removed 4 competing !important markers; image and functional selectors retained
- sessions_master/master.css: moved internal presentation rules into aneira-legacy cascade layer; removed 24 competing !important markers; image and functional selectors retained
- aneira_routines_luxe.css: moved internal presentation rules into aneira-legacy cascade layer; removed 3 competing !important markers; image and functional selectors retained

## Surviving owner priorities (Bucket C)
- `html[data-owner-four-originals="20261223"] :is([hidden],[data-an-retired])`: 1 marker(s); functional hidden state, blackout, or screen-reader accessibility.
- `html[data-owner-four-originals="20261223"][data-an-family=checkin] body:has(#result:not([hidden])) #dc-locked#dc-locked`: 1 marker(s); functional hidden state, blackout, or screen-reader accessibility.
- `html[data-owner-four-originals="20261223"][data-an-family=sleep] #sleepBlackoutWake:not([hidden])`: 3 marker(s); functional hidden state, blackout, or screen-reader accessibility.
- `html[data-owner-four-originals="20261223"][data-an-family="grief"] body > #gh-approved-home[hidden]`: 1 marker(s); functional hidden state, blackout, or screen-reader accessibility.
- `html[data-owner-four-originals="20261223"][data-an-family="grief"] #gh-approved-home .gh-sr`: 5 marker(s); functional hidden state, blackout, or screen-reader accessibility.

## Bucket B: approved visuals and functional illustration preservation
- No image, sound, font, or approved reference asset was deleted.
- Achievement Center, goals, breathing and audio graphics are preserved unchanged; approved source CSS declarations retained behind legacy presentation layer.

## Outstanding classification and runtime review
- Unlayered rule, inline-style, and all internal `<style>` block inventory not certified complete.
- Visual parity and previously unavailable internal routes must be verified in actual Chromium jobs.
- No production deployment permitted.

## Mobile homepage functional presentation correction
- All four existing `Change` buttons are visible for empty and filled My Tools slots. Their existing click handlers and `/dashboard/all-tools?slot=N` navigation are unchanged.
- Approved original theme footer artwork is reused as a responsive decorative image slice; no new image was generated.
- The late unlayered decorative `/rumination-assets/dashboard-card.css` link is isolated into `aneira-legacy` on authenticated documents.

## Retired legacy global root painting while preserving locked-goals artwork
- `achievement_center_ui/viewport-fit.css`: replaced exact `html:has(body:is(.ac-engine...))` obsolete fixed Burgundy `background:#3D071B!important` with approved active-theme `background:var(--an-edge)`. Geometry and approved interactive goals styling unchanged.
- `achievement_center_ui/locked-goals.css`: replaced root `html.ac-locked-goals-page` and `body.ac-locked-goals` hardcoded `background:#3D071B!important` with `background:var(--an-edge)`; retained approved image geometry, all goal data / controls / state and art surfaces.

## Rumination menu cosmetic conflict retired at generated presentation source
- `aneira_owner_visual.install_owner_visual`: restricts only two hardcoded plum full-page background selectors in generated `aneira_golden_vault/static/vault.css` to `#panel-shuffle:not([hidden])`, plus its associated mobile `<html>` paint. This retains the active cognitive exercise's original presentation, event handlers, controls, and computational processing but prevents inactive hub menu palette bleed. Generated CSS preconditions are checked; the intelligence module is unchanged.

- `achievement_center_ui/locked-goals.css`: tokenized two additional obsolete fixed burgundy viewport-wide mobile canvas declarations while preserving the intrinsic source-image center band and controls.

## Superseded native-home presentation source retirement
- The old `am-lower-master` “My Recent Activity” presentation is marked `data-an-retired` and `hidden` at internal homepage generation, preserving the underlying DOM and handlers instead of deleting member records or routines.
- Native My Tools buttons no longer inherit pill clipping and arbitrary character-word breaks; all four controls retain existing IDs, navigation, and click handlers.

## Approved interactive art: graphical state parity restored
- Removed 22 flattened Achievement home overrides from `owner-native.css`; native goal form and six anchors remain unchanged. Duplicate original fallback hero is hidden while approved graphical home is active.
- Removed 11 flattening DV intro styles and 8 Grief intro styles; both preserve original image geometry, ARIA hotspot names, and functional state handlers.
- Functional source intro gates hide the underlying workspace ONLY while the existing graphic intro is active on mobile; no approved file was deleted.

## Sessions Hub full-panel duplicate baked-text image retired at source
- `sessions_master/master.css`: the obsolete `.sm-hub-hero img` element has source `display:none` so existing native heading and three actionable journaling controls are not duplicated by the full-panel image; original `sessions_master/hub.jpg` is preserved byte-for-byte.

- `sessions_master/master.css`: retired unauthorized lavender `#ecd6e7` gradient stop, replacing only that single stop with the numerical contract's authorized neutral `#F5E2CF`. Preserved original multistop gradient depth, live controls, and approved assets.

## Retired obsolete member-home CSS transports at the source boundary
- Owner native home alone no longer loads `/dashboard/member_home.css`, `/dashboard/dashboard.css`, or `/rumination-assets/dashboard-card.css`; these legacy sheets competed with the authorized component tokens, white affirmation surface and original footer art.
- The live member-home controller scripts, affirmative content ID, Daily Check-In streak ID, functional API and profile persistence remain unchanged. All three stylesheets continue to exist for unrelated screens where applicable.

## Fixed malformed owner-native stylesheet parser block
- Closed the `.mh-owner-home` selector's previously missing `}` after `container-type:inline-size`; the malformed block was swallowing subsequent CSS rules, including important visual geometry. Preserved exact numerical tokens and native event handlers.

## Correct owner-approved native home hierarchy using existing metallic and theme tokens
- Added the exact approved welcome subtitle, Daily Check-Off and Achievement Center supporting descriptions. No sample affirmation or streak inserted; both remain dynamic.
- Replaced flat/competing single-line home styles at their original selectors with gilded capsule navigation, prominent welcome proportions, ornamented gradient divider, conjoined Daily Check-In and medallion streak, luminous gold affirmation, metallic cartouches, description-bearing daily cards, responsive four My Tools slots with full-length Change controls, and existing theme-specific footer artwork.
- Source-retired redundant later native-home overrides. No standalone CSS overlay file, new artwork, backend logic, API action, or functional JS event handler introduced.

## Critical pre-deployment correction: Daily Check-In render preserved
- Retired 7 flattening declarations for the approved `#dc-locked` Check-In. Removed `.dc-master`, `.dc-pad-top`, and `.dc-pad-bottom` from the generic image-hiding rule.
- Original owner Check-In graphics and functional position selectors retain their unlayered cascade; live modal, streak, result and save hooks are unchanged.
- Native-role binding does not repaint functional graphic controls. Fixed stale Sessions/home geometry/newline tests and original homepage-specific header dimension verification.

## Owner-art Check-In footer placement correction
- `static/owner-checkin/owner.css`: anchored only the existing shared Check-In footer to the bottom of the viewport. The approved art, coordinate-driven functional form, motion, saved streak, and API handlers remain unchanged.
