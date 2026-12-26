# Global Mobile Pull-to-Refresh & Content Reconciliation System

**Status:** Permanent global standard (see `AGENTS.md` § *Global Mobile Pull-to-Refresh &
Content Reconciliation Standard*).
**Architecture:** `assets/js/mobile-refresh.js` + `assets/css/mobile-refresh.css`, auto-loaded
once across all five portals by `assets/js/layout.js`. Gesture tokens live in
`assets/css/design-tokens.css` (`--ngis-ptr-*`).

## 1. Philosophy — Three Mandatory Reference-Video Rules

| Rule | Meaning | Implementation |
|------|---------|----------------|
| **1. Respond at once** | Immediate visual feedback as the finger moves down from the top boundary | `applyPullVisual()` with logarithmic resistance `maxPullPx * (1 - exp(-dy / 160))`; thin circular NGIS green `#176B45` SVG indicator; only the eligible content container is displaced |
| **2. Say when** | Accurate last-updated information, never fabricated | `.ngis-ptr-freshness` relative label (`Updated just now`, `Updated N min ago`, `Updated N hours ago`) + keyboard/tap refresh button; `sessionStorage` timestamp keyed by path + active scope; written **only** after a successful refresh |
| **3. Slide the new in** | Genuinely new records enter smoothly; existing content stays stable | `NGIS_REFRESH.reconcileList()` stable-ID DOM reconciliation with `260ms` slide-and-fade entrance (`.ngis-ptr-item-enter`), subtle in-place update fade (`.ngis-ptr-item-update`), temporary `.ngis-ptr-new-pill` (8s default TTL), and fade/collapse removal |

Frontend-only DEMO architecture: **never** `location.reload()`, never a full DOM rebuild,
never random/synthetic records, never a backend/WebSocket dependency.

## 2. Gesture Parameters & Tokens

`design-tokens.css` is the single source of truth; `mobile-refresh.js` reads them at boot and
on every SPA route sync (`syncConfigFromTokens()`) with safe JS fallbacks:

| Token | Default | Purpose |
|-------|---------|---------|
| `--ngis-ptr-detect` | `10px` | Gesture detection distance |
| `--ngis-ptr-threshold` | `72px` | Refresh activation threshold |
| `--ngis-ptr-max-pull` | `112px` | Maximum visible pull distance |
| `--ngis-ptr-indicator-size` | `26px` | Circular indicator size |
| `--ngis-ptr-area-height` | `52px` | Reserved refresh area |
| `--ngis-ptr-dur-enter` | `160ms` | Indicator entrance |
| `--ngis-ptr-dur-snap` | `240ms` | Snap / restoration |
| `--ngis-ptr-dur-new` | `260ms` | New record entrance |
| `--ngis-ptr-ease` | `cubic-bezier(0.22, 1, 0.36, 1)` | Global motion curve |

`CONFIG.mobileMaxWidth = 1024` and `CONFIG.tsTickMs = 30000` remain JS constants.

## 3. Centralized 8-State Machine

`idle → pulling → ready → refreshing → updated | no-changes | error | cancelled → idle`

- `pulling` / `ready`: touch-tracking, `e.preventDefault()` only when a downward pull is decided.
- `refreshing`: concurrency-guarded via monotonic `runToken`; overlapping runs are ignored.
- `updated` / `no-changes`: genuine success; timestamp written, label refreshed, screen-reader
  announcement made.
- `error`: previous content **and** previous successful timestamp are preserved; concise
  `"Couldn't refresh. Try again."` toast with Retry.
- `cancelled`: release below threshold, touchcancel, orientation change, visibility change, or
  protected state — content snaps back without refreshing.

## 4. Intelligent Page Classification (118 pages)

`NGIS_REFRESH.classifyPage(path)` determines the category from the pathname plus
`data-ptr` body overrides:

- **Category A — Fully supported (56 pages):** dashboards, news/announcements, Lost & Found,
  student roster, directories, learning materials, review queues, notifications, user/class/
  campus/department/subject record lists.
- **Category B — Context-aware (50 pages):** gradebooks, timetables, calendars, academic
  matrices/exams, report/student/teacher profiles, assignment details, editable academic or
  system-configuration workflows. Extra guards prevent refresh while editing an input or
  scrolling an inner matrix/timetable container.
- **Category C — Protected (12 pages):** auth/onboarding/error pages (`404`, `error`,
  `access-denied`, `offline`, `onboarding`), previews/demos (`motion-preview`,
  `design-system-preview`, `empty-states-demo`, `ux-demo`), document viewers
  (`transcript-viewer`), upload modals (`admin-modal-add-subject`), and full-page drag-and-drop
  builders (`principal-timetable-builder`).

`html.ngis-ptr-eligible` is toggled by category; `overscroll-behavior-y: contain` is scoped
exclusively to `html.ngis-ptr-eligible` at `<= 1024px` so native browser refresh conflicts
are avoided without disabling global scrolling.

## 5. Protected State Detection

`isProtectedState()` blocks the gesture whenever:
- category is `C`, or `body[data-ptr="disabled"]`;
- a shell lock class is present (`ngis-sheet-open`, `ngis-modal-open`, `ngis-viewport-lock`,
  `exed-mobile-open`, `exres-modal-open`, `ngis-kb-open`);
- an active scrim/menu/sheet/upload/drag indicator is open;
- a **genuinely visible** `[role="dialog"]` is open — verified through the full ancestor chain
  (`display`, `visibility`, `opacity`) and client rects so dormant `opacity:0.7` sheets inside
  `display:none` parents never falsely block ordinary pages;
- unsaved changes exist (`NGISBackNav.isDirty()`, `[data-dirty="true"]`, `form.is-dirty`);
- a Category B form field is focused or the active element is `contentEditable`;
- any registered `canRefresh()` returns `false`.

## 6. SPA Navigation Lifecycle Integration

`ngis-router.js` dispatches canonical `document` events. `mobile-refresh.js` binds:
- `ngis:page-destroy` — cancels the gesture, bumps `runToken` (stale refresh runs can never
  update the new page), clears the page-level registration, and resets to `idle`.
- `ngis:page-ready` / `ngis:navigated` — calls `syncPage()`: re-reads CSS tokens, re-classifies
  the destination (respecting an explicit page-level registration), re-mounts the freshness
  label inside the new `<main>` header, and restores the per-page/per-scope timestamp.

`NGIS_REFRESH.syncPage()` is also exposed for pages that re-render their header dynamically.

## 7. Registration Contract (Page & Shell Providers)

```js
// Page-scoped provider (cleared on ngis:page-destroy)
window.NGIS_REFRESH.register({
  category: 'A',               // optional explicit override
  scope: 'student-assignments',// scopes the last-updated timestamp
  canRefresh: function () { return !state.modalOpen; },
  onRefresh: function (ctx) {
    // Re-render from local demo data, preserving tabs/search/filters/sort/page
    return Promise.resolve({ added: 0, updated: 0, removed: 0 });
  }
});

// Shell-level provider (survives SPA routes; never overrides classification)
window.NGIS_REFRESH.register({ persistent: true, scope: 'teacher-data', onRefresh: fn });
```

Both page and shell providers are composed; results are summed. When no provider registers,
the default frontend-only refresh dispatches `ngis:refresh` on `window` with
`detail.report(delta)` so any page/list module can reconcile from its own local demo store and
report real `{ added, updated, removed }` counts, then re-hydrates icons via `NGIS.hydrate()`.

Registered providers in this codebase:
- `assets/js/student-assignments-ui.js` (`student-assignments`, page-scoped)
- `assets/js/ngis-teacher-data.js` (`teacher-data`, persistent shell provider)

## 8. Content Reconciliation API

```js
var delta = window.NGIS_REFRESH.reconcileList(container, nextItems, {
  idKey: 'id',
  renderItem: function (item, ctx) { return '<li ...>' + item.title + '</li>'; },
  signature: function (item) { return item.title + '|' + item.status; },
  showNewBadge: true,     // only for genuinely new, useful records
  newPillTtlMs: 8000,     // temporary "New" indicator lifecycle
  animateCap: 12          // never animate hundreds of records at once
});
// -> { added, updated, removed, animated }
```

- New records are inserted in their exact sorted/filtered position with a slide-and-fade
  entrance and optional temporary `New` pill.
- Updated records are replaced in place with a subtle opacity fade, never jumped to the top.
- Removed records fade/collapse via `NGIS_MOTION.removeRecord` when available.
- Unchanged records keep their exact DOM nodes (`liveChildAt` skips fading removals) and are
  never re-animated.
- `NGIS_REFRESH.updateStat(el, nextValue, { format, duration })` tweens a dashboard KPI from
  its **previous** value to the new value (never from zero), skipping unchanged values and
  reduced-motion users.

## 9. Protected Mobile Shell & Accessibility

- `#ngisChipDock` (64px, 48px active pill, 24px icons), `#ngisGlobalNavbar`, `#sidebar`,
  pure-white `#FFFFFF` top safe area, and safe-area insets are never moved, stretched, or
  resized — `applyPullVisual()` displaces only `getContentTarget()`.
- Accessible alternative: `.ngis-ptr-freshness-btn` (44px touch target via `::after`, `aria-label`,
  `:focus-visible` outline) triggers the same refresh without a gesture.
- Screen-reader `#ngisPtrLive` (`role="status"`, `aria-live="polite"`) announces refresh start,
  completion, and failure.
- `prefers-reduced-motion: reduce` disables slide/rotation/transform animations and shortens
  refresh timing.
- Dark theme tokens provided for indicator and freshness label.

## 10. Regression Gate

```
py -3.14 tests/test_mobile_refresh_regression.py
```
Covers all 5 portals, portrait widths 320/360/375/390/414/430/480 + mobile landscape, the
three mandatory rules, 8-state machine, protected states, Category A/B/C classification, SPA
navigation re-classification and freshness re-mount, stable-ID reconciliation, dashboard stat
tweening, accessibility, dock/topbar immutability, and no full-page reload.
Run browser suites sequentially (dev server `auth_ip_limit` is 30/minute).
