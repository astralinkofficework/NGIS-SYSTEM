# Global Mobile Pull-to-Refresh — Architecture Audit & Page Classification

Scope: all 118 HTML pages under `pages/{student,teacher,admin,principal,shared}` and the
centralized engine `assets/js/mobile-refresh.js` + `assets/css/mobile-refresh.css`.

## 1. Existing centralized architecture (confirmed)

`assets/js/layout.js` auto-loads `mobile-refresh.css?v=1.1` and `mobile-refresh.js?v=1.1`
globally across every portal (shell resources, injected once). `assets/css/design-tokens.css`
owns `--ngis-ptr-*` tokens. `AGENTS.md` §"Global Mobile Pull-to-Refresh & Content
Reconciliation Standard (2026-12-13 — Permanent Lock)" protects the architecture.

Already implemented and working:
- 8-state machine (`idle | pulling | ready | refreshing | updated | no-changes | error | cancelled`).
- Touch gesture detection at top boundary only, horizontal/upward swipe exclusion, logarithmic
  resistance, 10/72/112px thresholds, no `location.reload()`, no full DOM rebuild.
- Thin circular NGIS green `#176B45` SVG indicator, freshness label + accessible refresh button,
  screen-reader live region, `prefers-reduced-motion` support, dark theme tokens.
- `reconcileList()` stable-ID content reconciliation (`data-record-id`, `data-ptr-sig`,
  `ngis-ptr-item-enter`, `ngis-ptr-new-pill`, animateCap).
- Protected overlay / form / upload / dirty-state guards and `simulatePull()` test helper.
- Scoped `overscroll-behavior-y: contain` only on `html.ngis-ptr-eligible` at `<=1024px`.

## 2. Defects reproduced in the live app (root causes)

| # | Defect | Reproduction | Root cause |
|---|--------|--------------|------------|
| 1 | SPA navigation never re-classifies the destination page | `teacher.html` → SPA → `teacher-profile.html`: `getState().category === 'A'` while `classifyPage() === 'B'` | `mobile-refresh.js:675` listens for `ngis:spa-navigated`, which is dispatched **nowhere**. `ngis-router.js` dispatches `ngis:page-destroy`, `ngis:page-ready`, `ngis:navigated` on `document`. |
| 2 | Last-updated / accessible refresh label disappears after SPA navigation | Same navigation: `#ngisPtrFreshness` absent | Label is mounted inside `<main>` content, which SPA replaces; no re-mount on `ngis:page-ready`. |
| 3 | Protected-state false positive blocks pull-to-refresh on ordinary pages | `teacher-roster.html` at rest: `getState().isBlocked === true` | `isProtectedState()` checks every `[role="dialog"]` with `opacity > 0.05` but ignores hidden ancestors. Dormant `.sdp-card.ngis-mobile-sheet-card` sits inside a `display:none` parent with `opacity:0.7` / `0×0` rect. |
| 4 | Teacher data layer overrides per-page classification | `teacher-profile.html` / `teacher-calendar.html`: `classifyPage() === 'B'` but `state.category === 'A'` | `ngis-teacher-data.js` `bindManualRefresh()` registers `category: previous ? previous.category : 'A'` once at boot; that static category persists across all SPA routes and overrides `classifyPage()`. |
| 5 | JS CONFIG hardcodes gesture constants instead of reading CSS tokens | `NGIS_REFRESH.config === {detectPx:10, thresholdPx:72, maxPullPx:112}` | `design-tokens.css` defines `--ngis-ptr-detect`, `--ngis-ptr-threshold`, `--ngis-ptr-max-pull`, `--ngis-ptr-indicator-size` but JS never reads them — token edits have no effect. |
| 6 | Missing documented gate artifacts | `docs/MOBILE-REFRESH-SYSTEM.md` and `tests/test_mobile_refresh_regression.py` are referenced by `AGENTS.md` but absent from this working tree | Need to create both so the permanent rule is enforceable. |
| 7 | Only one page registers an `onRefresh` content updater | `student-assignments-ui.js` only; other 117 pages use the generic `ngis:refresh` fallback | Default fallback only re-hydrates icons and dispatches a custom event; no standardized demo-data reconciliation on lists/feeds/dashboards. |

## 3. Intelligent page classification (118 pages)

Refined classification rules (in priority order):
- **Category C (Protected)**: auth/onboarding/error/system-preview/document-viewer/upload-modal
  pages, plus explicit `data-ptr="disabled"`.
- **Category B (Context-aware)**: gradebooks, timetables, calendars, academic matrices/exams,
  report/student/teacher profiles, assignment details, editable academic or system-configuration
  workflows, form/verify/builder pages.
- **Category A (Fully supported)**: dashboards, news/announcements, Lost & Found, rosters,
  directories, learning materials, notification lists, review queues, read-only user/class/
  campus/department/subject/list management pages.

Target distribution (approximate, after refinement):
- Category A: ~65 pages (dashboards, lists, news, announcements, rosters, directories, Lost & Found)
- Category B: ~40 pages (academic/context-aware + configuration/edit workflows)
- Category C: ~13 pages (auth/onboarding/error/preview/viewer/modal + shared demos)

## 4. Conflict inventory

- **Scroll containers**: `hasScrolledAncestor()` guards inner scroll containers
  (`.ngis-matrix-scroll`, `.ks-timetable-scroll`, `[data-ptr-ignore]`). Category B pages
  with horizontal timetable/matrix scroll must keep local horizontal scroll untouched.
- **Bottom dock / topbar / safe area**: `applyPullVisual()` displaces only `getContentTarget()`;
  `#ngisChipDock`, `.hero`, `#ngisGlobalNavbar` are never moved. Verified by design.
- **Native browser refresh**: `overscroll-behavior-y: contain` is scoped to
  `html.ngis-ptr-eligible` at `<=1024px` only; no global `preventDefault` on touch events.
- **Overlays**: `isProtectedState()` must detect effective visibility (ancestor chain) to avoid
  false positives from dormant hidden sheets/modals while still blocking genuine open overlays.
- **SPA transition**: `ngis:page-destroy` / `ngis:page-ready` / `ngis:navigated` are the
  canonical router events; refresh must cancel stale runs, clear registration, re-classify,
  and re-mount the freshness label on each route.

## 5. Implementation plan

1. Fix SPA event integration in `mobile-refresh.js` (canonical `document` events), re-mount
   freshness label on `ngis:page-ready`, and add a `syncPage()` public hook.
2. Fix `isProtectedState()` effective visibility for dialogs (ancestor chain + client rects).
3. Read `--ngis-ptr-*` CSS tokens into `CONFIG` with fallback defaults.
4. Make `ngis-teacher-data.js` preserve the page classification instead of forcing `'A'`.
5. Add a centralized demo-data refresh bus (`ngis:refresh` consumers + `reconcileList` helper)
   with context preservation and accurate timestamps, plus targeted registrations for key
   Category A lists/feeds/dashboards where safe.
6. Add `docs/MOBILE-REFRESH-SYSTEM.md` and `tests/test_mobile_refresh_regression.py`
   (all 5 portals, portrait 320–480px + landscape, SPA navigation, protected states,
   reconciliation, accessibility, dock/topbar immutability).
7. Update `AGENTS.md` only if a new permanent rule is needed (existing lock stays intact).
