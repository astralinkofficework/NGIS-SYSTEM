# Mobile navigation regression investigation — 2026-12-05

Latest status: see `docs/LIVE-VERIFICATION-2026-12-06.md`. Localhost now works;
32 focused live cases passed, with complete verification still blocked by
external stylesheet/font delivery. Earlier connection failures below are historical.

December 6 follow-up: rendered navigation components have now passed checks
against every shell page's local styles. See
`docs/NAVIGATION-FOLLOWUP-2026-12-06.md` for the additional reduced-motion fix,
popup restoration fix and current results. Full application-route verification
is still incomplete.

Status: code corrections implemented; source/isolated behavior checks pass.
Rendered verification remains incomplete. This is not a complete resolution sign-off.

## Confirmed causes and evidence

| Area | Finding | Evidence |
| --- | --- | --- |
| Oversized dock | Commit `e32e1da` (`fix teacher portal`, December 3) introduced a publisher that reads `getBoundingClientRect().height` and writes it into `--ngis-dock-height`, which is also the dock's CSS height input. An early inflated measurement can become its permanent height and content reservation. The same boot can install duplicate observers/listeners. | Git blame and replay of the committed publisher in an isolated VM. Supplying an early 512px box writes `512px` into both the size token and clearance formula. The current cleanup removes those inline tokens. This replay is not a browser screenshot or proof of the user's first bad paint. |
| Loading order | The dock was injected independently of the stylesheet imported through the global design system. That allowed an unstyled navigation tree to mount. | Shared loader and chip initializer source. The initializer now waits for the direct dock stylesheet. Cold-load behavior is checked for every configured portal. |
| Small-phone dimensions | The shared stylesheet also had a separate small-phone variant with 8px margins, 6px padding, 44px item height and 20px icons. | Existing `bottom-nav.css` media query. Removed dimension overrides so the approved dimensions remain consistent. |
| Popup restoration | Mobile CSS treated any retained `.modal-backdrop`/`.drawer-backdrop` without a `[hidden]` attribute as open, even when hidden through a CSS class. | Removed those structural visibility assumptions; the shared modal/scroll-lock state and actual sidebar/dialog state remain authoritative. |
| Topbar blur | The mobile blur protection omitted the actual `#ngisGlobalNavbar`. Its runtime fallback only handled fixed/sticky headers at the viewport top, while the canonical navbar is relative. Descendant/pseudo filter protection was also incomplete. | Canonical navbar creation dates to `11034517`; later blur guards did not cover this owner. Coverage is corrected centrally, including SPA/late asset loads. A live recurring blur was not reproduced, so attribution of that particular visual symptom remains unverified. Intentional modal backdrops remain separate. |
| Roster failures | Failed, forbidden and malformed responses were collapsed into `[]`, then presented as zero students. The page also initially showed hardcoded statistics and selected Grade 10-A independently of authorized data. | Actual controller source and isolated HTTP/application/network failure tests. The current controller keeps loading/error states distinct from a validated empty array. |
| Roster data | The database's current year is 2026–2027. All 220 stored enrollments and 142 stored teacher assignments are for 2025–2026; there are no current-year rows. There are 240 saved student records. | Read-only SQLite connection (`mode=ro`) and saved student overlay count. The current-year resolver introduced in `e32e1da` filters enrollments by the active year, so an empty general teacher scope is consistent with this data. The live session/API response could not be checked. |

The latest upload rollout did not add the dock measurement publisher or the
current-year filtering. The uncommitted Teacher layout edits also did not add
that publisher. Historical academic relationships were not modified during this fix.

## Corrections

- `assets/css/bottom-nav.css`: bounded 64px dock and track, 48px items, 24px
  outlined icons, 8px padding, 16px margins/bottom offset, one horizontal row,
  999px radius. Inherited min-height, padding, margin, aspect ratio and flex
  stretching cannot enlarge it. Short labels truncate when needed. Existing
  keyboard focus and dark variants retain the required specificity.
- `assets/js/layout.js`: removes the measurement feedback loop and stale inline
  tokens; loads the shared stylesheet directly; extends the canonical mobile
  header filter guard to late loads and SPA navigation.
- `assets/js/chip-nav.js`: waits for stylesheet readiness before mounting the
  real component; keeps the existing destinations and interactions.
- `assets/css/mobile-shell.css`, `assets/css/navbar.css`, `assets/js/navbar.js`:
  cover the actual topbar with the white/zero-filter policy, remove false popup
  visibility assumptions, and refresh asset versions.
- `pages/teacher/teacher-roster.html`: explicit loading/error/confirmed-empty
  states, retry without replacing the table, authorized class options, no
  hardcoded initial class/statistics or invented GPA, uncached reads and guarded
  late responses after navigation. Historical enrollments and permissions remain
  intact. Empty scope directs the user to an administrator for assignment/year checks.
- `service-worker.js`, `tests/test_materials_shared.cjs`: public-shell cache
  `ngis-static-v2.3.4`, with prior shell caches removed and private data excluded.
- `AGENTS.md`: mandatory geometry, stylesheet ownership, body-only clearance,
  popup restoration, honest roster state and verification requirements.

## Actual verification

The combined command is `node tools/verify_mobile_navigation.cjs`. Its saved
inventory discovers 112 HTML pages that load the shared layout.

| Check executed | Result |
| --- | --- |
| `test_mobile_nav_regression.cjs` | 84 checks passed: component contracts, delayed CSS mounting, six portal roles, every configured active item, keyboard behavior and short-viewport/portrait recovery. Source/VM checks, not computed geometry. |
| `test_roster_loading.cjs` | 26 checks passed: loading, 401/403/404/500, malformed/application errors, network failure, confirmed empty scope and a valid non-Grade-10 roster. |
| `test_portal_navigation.cjs` | 71 checks passed. |
| `test_responsive_shared.cjs` | 23 lifecycle checks passed, including nested modal locks, viewport changes, editor orientation and release/restoration. |
| `test_materials_shared.cjs` | 16 modal/cache checks passed. |
| `test_upload_feedback.cjs` | 30 existing upload checks passed. |
| `test_bulk_upload_feedback.cjs` / `test_news_upload_recovery.cjs` | 13 / 7 checks passed. |
| `test_teacher_controls.cjs` / `test_search_shared.cjs` | 11 / 16 checks passed. |
| Responsive / Teacher source unit suites | 5 / 7 tests passed. |
| JavaScript syntax, roster inline-script compilation, Python probe compilation, changed-file whitespace checks | Passed. |
| Application/browser gate | Incomplete; application health endpoint at `127.0.0.1:3000` unavailable. **0 pages rendered/tested.** |

Separate browser attempts also failed: Playwright startup exceeded 15 seconds;
the in-app browser reported no available route; an isolated installed Chrome
headless preflight exited before producing a rendered document (exit 2147483651).
No old screenshots are being used as evidence.

`tests/probe_mobile_navigation.py` now defines the actual browser gate for all
discovered shell pages: widths 320/375/390/430/768/1024, short landscape,
desktop boundary, each active item, scrolling, shared popup hide/restore,
topbar filters and an injected 34px safe-area token. These cases have **not**
passed a rendered run here. Optional per-role browser storage states can be
provided through `NGIS_QA_STORAGE_DIR`; no credentials are printed or embedded.

Remaining: run that rendered matrix with a working local app/browser and verify
physical iOS Safari/PWA and Android. Current-year enrollments/teaching assignments
also require a genuine administrative setup decision; this fix does not copy
historical students into a new academic year to make the screen appear populated.

Machine-readable evidence and test logs are in
`scratch/mobile-navigation-verification/summary.json` and `root-cause.json`.
