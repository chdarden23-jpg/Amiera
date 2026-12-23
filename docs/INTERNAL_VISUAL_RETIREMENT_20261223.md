# ANEIRA internal master architecture — root correction

Base production release: `2833b06a625b40799618f3cf7285d44527d27732`.

## Architectural source of the regression

Local internal stylesheet links and inline styles were not consistently sent through the existing structural CSS layer. Consequently, unlayered legacy viewport dimensions, card padding and control declarations could outrank the shared master contract. The previous responsive transport also registered a legacy resize routine for scoped pages. A successful fetch/build was not proof of a correct visual layout.

The repository uses one master contract (`aneira_visual_standard.py`, `luxury_ui/owner-native.css` and native role bindings in `luxury_ui/owner-native-roles.js`). The existing authenticated presentation integration (`aneira_owner_visual.py`, `luxury_ui/universal.js`) now retires conflicting source declarations, layers remaining structural legacy rules below the contract, and does not run the old viewport calculator on master pages. No additional middleware, graphical layout wrapper or functional controller was added.

All four authorized palettes inherit the same native layout and component geometry. The authenticated document root owns the single mobile viewport; the existing body scrolls in the central functional region. A 390 × 844 viewport uses the owner-marked 613.72px region and equal 115.14px reserves. Short pages retain the reserved bands and long pages scroll inside the region. The mobile browser receives a single viewport-fit=cover declaration and selected lighter authorized theme-color before scripts execute. The homepage retains the existing approved independent ornaments and its actual intrinsic home composition; unrelated pages do not inherit homepage art.

The shared roles govern navigation links, title treatments, inputs, native checkboxes/radios, progress displays, tables, cards, modals and controls. Legacy source spacing and obsolete colors are retired across active internal CSS. Content-intensive pages preserve all existing content, real handlers, links, audio scenes, assessment UI and scroll access. The populated Daily Check-Off view has the original controls and history, compact aligned numerical counters, and existing navigation links in the shared brand treatment. Existing source visual-only scrolling calls use the real application scroll region, not the old window viewport.

Public homepage, organization/EAP, registration and authentication landing pages remain fixed and outside this scope. Admin-only private previews and deliberately withdrawn routes are not promoted to regular member features. Source assets needed only by exempt or preview pages are not deleted. No account, payment, customer-data, computational-engine, API contract or database changes are introduced by this visual correction.
