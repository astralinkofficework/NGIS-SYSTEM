# Navigation follow-up — December 6, 2026

Later live verification: localhost is now reachable. Focused live navigation,
popup and roster checks passed; external stylesheet/font delivery still blocks
complete application verification. See `docs/LIVE-VERIFICATION-2026-12-06.md`
for current results, cache version and additional fixes. The results below
describe the earlier component/style run and its then-current connection blocker.

The shared navigation corrections passed the complete rendered component/style
matrix. Full application-route verification remains blocked by local connection
failures; this is not an end-to-end application sign-off.

## Additional corrections

- The global reduced-motion rule in `assets/css/interactions.css` (the universal
  transform reset was added in commit `92dcbbec`, November 25) sets
  `transform: none !important`. This removed the dock's `translateX(-50%)`
  centering while retaining `left: 50%`, pushing it halfway off the screen.
  Chrome reproduced the clipped dock. `assets/css/bottom-nav.css` now centers
  it with left/right anchoring and automatic inline margins. Hide/show motion
  is vertical only, so structural alignment survives reduced-motion settings.
- Removed the remaining `body:has(.modal.show)` visibility assumption. Retained
  closed modal nodes cannot suppress the dock after the shared modal owner
  releases it. Existing `body.modal-open`/shared scroll-lock states still hide it
  while a popup is open.
- The approved 64px dock, 48px items, 24px outlined icons, spacing, destinations
  and active appearance are preserved.
- Public-shell cache is now `ngis-static-v2.3.5`; private API responses and
  uploaded files remain excluded from caching.

## Verification changes

`tools/verify_mobile_navigation.cjs` now accepts browser evidence only from a
unique current run. It requires a successful browser process and every required
page/viewport case with executed assertions. Stale results, timeouts, empty
results and incomplete matrices cannot become passes; browser assertion failures
remain failures. `tests/test_mobile_navigation_runner.cjs` covers these rules.

`tests/probe_navigation_styles.py` renders the real shared dock, modal manager,
scroll-lock code and local styles from the 112 shell pages in installed Chrome.
Shared pages are checked under every configured role. Fixtures use a reserved
test origin, fulfill their own HTML and block external requests. They contain
no school records and invoke no application APIs.

The matrix covers 320/375/390/430/768/1024px, short landscape and the desktop
boundary; each configured active item, icon alignment, horizontal clearance,
scrolling, popup hide/restore, retained closed modal nodes, topbar filters and a
34px simulated safe-area inset. Primary portal fixtures also exercise regular
motion; the complete matrix exercises reduced motion.

These are rendered component/style checks, distinct from full application
journeys. External Tailwind/font delivery, API permissions, real roster loading
and physical iOS/Android/PWA behavior are not certified by these fixtures.

## Results

- 86 navigation source/lifecycle checks passed.
- 26 roster loading/data-state checks passed.
- 14 verification-integrity checks passed.
- Existing portal navigation (71), responsive/modal lifecycle (23), modal/cache
  (16) and upload feedback (30) checks passed.
- Rendered component matrix: **passed** in installed Chrome. All **1,398 cases**
  passed across **112 pages' styles**, **174 page/role fixtures** and eight viewport
  sizes, plus regular-motion checks on the six primary portal fixtures. The run
  executed 195,544 individual assertions with zero failing cases. These are
  component/style fixtures, not 112 fully rendered application journeys.
- Full application-route gate: incomplete. During verification Flask started and reported listening,
  but curl and Chrome cannot reach `http://127.0.0.1:3000` in this environment.
  Chrome itself now passes its rendering preflight with the installed executable.

Detailed component results: `scratch/navigation-styles-final/results.json`.
Full-route/source summary: `scratch/mobile-navigation-verification/summary.json`.
Verified fixture screenshots: `scratch/navigation-styles-final/verified-student-320.png`,
`verified-student-390.png`, `verified-teacher-320.png`, `verified-teacher-390.png`.

## Files changed in this follow-up

`assets/css/bottom-nav.css`, `service-worker.js`,
`tools/verify_mobile_navigation.cjs`, `tests/probe_mobile_navigation.py`,
`tests/probe_navigation_styles.py`, `tests/test_mobile_nav_regression.cjs`,
`tests/test_mobile_navigation_runner.cjs`, `tests/test_materials_shared.cjs`,
`AGENTS.md` and this report. Earlier topbar and roster corrections are preserved.
