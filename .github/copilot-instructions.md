# ANEIRA site architecture and preservation

- Work only on `aneira-postgres-migration`; do not create a branch or touch `main`.
- Public Home is served by `GET /` from `pages/home.html`. The full-resolution R2 artwork is the entire screen, not a banner in the inner-page template. Do not surround it with duplicate visual headers, Explore sections, or footers. Add accessible links over its artwork controls only after verifying their geometry.
- Every non-exempt inner page loads `/assets/css/design-system.css` and offers navigation to `/`, `/partners/hub`, and `/store`. Do not apply that stylesheet to Public Home or the four dedicated-design hubs: `pages/domestic-violence-hub.html`, `pages/grief-hub.html`, `pages/sleep-soundscapes.html`, and `pages/breathing-bubble.html`.
- Preserve existing pages, routes, foundation destinations, dedicated hub designs, approved artwork, and engineered audio. Do not replace real interactive work with placeholders or invent hotspot coordinates.
- Keep `/admin/partners/*` unavailable to unauthenticated users, matching the owner suite. Never imply that unconnected authentication, database, billing, or other backend services succeeded; explain pending functionality honestly.
- Do not touch Stripe billing or webhooks, Render environment or auto-deploy settings, database configuration, or engineered audio/acoustic files without explicit authorization.
- Follow `AGENTS.md` for the remaining repository rules.

## Production foundation terminology and standards

- This repo (branch `aneira-postgres-migration`) is the active production app / live foundation being built room by room. Do not call or treat it as a "shell" or "structural shell"; the earlier word meant the frame and foundation of a live house, not a throwaway placeholder or stub site.
- Every finished room is a functional module / live feature page, not a stub. Do not revert or downgrade styled pages to "Awaiting Implementation" stubs.
- The quilted-ivory, brushed champagne gold, Playfair Display CSS (`/assets/css/design-system.css`) is the shared design system / master theme stylesheet for all non-exempt inner pages.
- Every artwork-backed homepage or hub screen (Public Home, Domestic Violence Hub, Breathing Bubble, Grief Hub, etc.) is an image-backed interactive screen with clickable hotspot overlays — never a flat non-clickable `<img>` banner. Verify hotspot geometry before adding overlays.
- Never delete any foundation page or route. Never touch `main`, Stripe, Render env vars, DB config, or engineered audio/acoustic files.
