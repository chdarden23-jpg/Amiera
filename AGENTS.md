ANEIRA Repository Rules (Mandatory)

• Single active branch only: commit ONLY to aneira-postgres-migration. Do NOT create fix/, copilot/, feature/, repair/, preview/, stage/, verify/, or dated branches. Do NOT touch main.
• Scope rule: only edit the exact folder or files explicitly requested for the current task. Do NOT modify unrelated pages, routes, styles, or backend files.
• Protected core: do NOT touch Stripe, webhooks, Render environment variables, database settings, Postgres migrations, or existing customer accounts unless explicitly instructed.
• Deleted tool rule: the Disengagement Chamber is permanently deleted. Do NOT recreate, restore, redirect, or add any stub or 404 route for it.
• Audio and media isolation: finished acoustics, hypnosis/meditation narration, Sleep Suite audio, Breathing Bubble audio, and approved artwork belong on Cloudflare R2 (read-only playback URLs). Do NOT add Web Audio filters, compressors, limiters, mute-default overrides, or gain clamps. Do NOT regenerate approved artwork.
• Styling rule: use one shared theme source of truth for the main luminous lotus theme (everywhere except the 4 dedicated-design hubs: Sleep Suite, Breathing Bubble, Domestic Violence Hub, and Grief Hub). Do NOT stack overriding CSS files or duplicate inline style blocks; delete superseded CSS instead of patching over it.
• Proof rule: every change must report exact file paths edited, exact line changes, commit SHA, and Render deploy status.

Site architecture and preservation rules:
• Public Home is served by GET / from pages/home.html. The full-resolution R2 artwork is the screen, not a banner inside the inner-page template. Do not surround it with duplicate visual headers, Explore sections, or footers; place accessible links over artwork controls only after verifying their geometry.
• Every non-exempt inner page loads /assets/css/design-system.css and offers navigation to /, /partners/hub, and /store. Do not apply the inner-page stylesheet to Public Home or to the four dedicated-design hubs: domestic-violence-hub.html, grief-hub.html, sleep-soundscapes.html, and breathing-bubble.html.
• Preserve all existing pages, routes, foundation destinations, dedicated hub designs, approved artwork, and engineered audio. Do not replace real interactive work with placeholders or invent hotspot coordinates.
• Keep /admin/partners/* unavailable to unauthenticated users, matching the owner suite. Never imply that unconnected authentication, database, billing, or other backend services succeeded; explain pending functionality honestly.
• Work only on aneira-postgres-migration; never touch main, Stripe billing or webhooks, Render environment or auto-deploy settings, or database configuration without explicit authorization.

Production foundation terminology and standards:
• This repo (branch aneira-postgres-migration) is the active production app / live foundation being built room by room. Do not call or treat it as a "shell" or "structural shell"; the earlier word meant the frame and foundation of a live house, not a throwaway placeholder or stub site.
• Every finished room is a functional module / live feature page, not a stub. Do not revert or downgrade styled pages to "Awaiting Implementation" stubs.
• The quilted-ivory, brushed champagne gold, Playfair Display CSS (/assets/css/design-system.css) is the shared design system / master theme stylesheet for all non-exempt inner pages.
• Every artwork-backed homepage or hub screen (Public Home, Domestic Violence Hub, Breathing Bubble, Grief Hub, etc.) is an image-backed interactive screen with clickable hotspot overlays — never a flat non-clickable <img> banner. Verify hotspot geometry before adding overlays.
• Never delete any foundation page or route. Never touch main, Stripe, Render env vars, DB config, or engineered audio/acoustic files.
