# NGIS-SYSTEM — SPA Navigation Lifecycle Architecture

> **Status:** Permanent approved standard (Master MVP, 2026-12-24).
> Applies to **every portal** (Student, Teacher, Admin, Principal, Super Admin) and every future page.
> Owner-enforced rules are also recorded in `AGENTS.md` ("GLOBAL SPA NAVIGATION, SKELETON LOADING & SINGLE SHELL").

---

## 1. Routing Architecture

NGIS-SYSTEM is a vanilla-JavaScript multi-page application with a **client-side SPA router** layered on top of static HTML pages, so direct URL entry, deep links, and backend route gating continue to work.

| Component | Responsibility |
|---|---|
| `assets/js/ngis-router.js` | Central SPA router: click delegation, `history.pushState`/`replaceState`, `popstate`, scoped script execution, lifecycle teardown, progress bar, skeleton lifecycle, error state |
| `assets/js/layout.js` | Shared shell renderer: `#sidebar`, shell CSS/JS injection & tail-order coordinator, `window.NGISLayout` (`syncRoute`, `canStayInMountedPortal`, `getPortalRole`) |
| `assets/js/navbar.js` | `#ngisGlobalNavbar` master topbar: hamburger, global search, calendar/notifications/grid, user profile chip |
| `assets/js/hero.js` | Page hero banner (`#heroBanner`, inside `.main`); idempotent detached body panels |
| `assets/js/chip-nav.js` | `#ngisChipDock` mobile bottom navigation |
| `assets/js/skeleton-system.js` + `assets/css/skeleton-system.css` | Reusable, page-type-matched skeleton builders & neutral styling |

**Eligibility:** `canInterceptAnchor()` intercepts plain left-clicks on same-origin `.html` links without `download`, `data-no-spa`, `data-full-reload`, or modified keys. Excluded files (`index.html`, `404.html`, `transcript-viewer.html`, etc.), `/api/`, `/assets/`, `/data/`, external links, and downloads fall through to native browser behavior. `resolveRedirectStub()` follows meta-refresh / `location.replace` redirect stubs transparently.

---

## 2. Navigation Lifecycle

```
click / popstate
  |
  +- 1. BEGIN
  |    +- preventDefault (click)
  |    +- checkUnsavedChanges()  --cancel--> restore popstate URL / stop
  |    +- abort activeAbort (previous navigation)
  |    +- navId = ++navCounter; controller = new AbortController()
  |    +- saveCurrentScroll()  (capture outgoing scroll/tabs/filters BEFORE DOM replacement)
  |    +- progressStart(navId)
  |    +- showRouteSkeleton(resolvedUrl, navId)   <-- IMMEDIATE, synchronous
  |    +- close mobile drawer / global search
  |
  +- 2. PREPARE
  |    +- fetchDestinationHtml() (with X-NGIS-SPA, X-Actor, AbortSignal, 15s timeout)
  |    +- role/portal isolation via canStayInMountedPortal() (full load on cross-portal)
  |    +- preparePageStyles() (stage destination CSS with media="not all" until commit)
  |    +- ensureDestinationVendors() + collectPageScripts() + fetchScriptText() (cached)
  |    +- navId !== navCounter guard at every async boundary
  |
  +- 3. RENDER (atomic commit, single synchronous block)
  |    +- ngis:page-destroy event
  |    +- history.pushState (or reuse key on popstate)
  |    +- teardownCurrentPage() (disposers, abortControllers, listeners, timers, old page nodes/CSS)
  |    +- stagedStyles.mount()
  |    +- syncShellHtmlState() / syncShellBodyState()
  |    +- liveMain.replaceWith(importedMain)   <-- skeleton removed atomically
  |    +- mount detached page-owned modals/drawers
  |    +- execute destination scripts inside new lifecycle scope
  |    +- shell sync: NGIS.hydrate, NGISLayout.syncRoute, NGISChipNav.syncRoute, NGIS_NAVBAR.syncRoute
  |
  +- 4. COMPLETE
       +- syncAndCompileTailwind() (if destination uses Tailwind)
       +- ngis:page-ready / ngis:navigated events
       +- restoreViewState() (popstate) / restoreScrollPosition()
       +- progressComplete(navId)
```

The user never sees a half-rendered destination: the previous page's content is replaced by the destination skeleton at step 1, and the skeleton is replaced atomically by completed content at step 3.

---

## 3. Skeleton System

`showRouteSkeleton(url, navId)` runs **synchronously at navigation start** — no delay, no spinner over a broken page. It replaces `.main`'s inner content with `#ngisRouteSkeleton` while keeping the global shell mounted.

`classifySkeletonType(url)` maps the destination filename to one of six layouts:

| Type | Destinations | Placeholders |
|---|---|---|
| `dashboard` | `teacher.html`, `student.html`, `admin.html`, `principal.html`, `*dashboard*` | Page title, description, KPI grid, main content, tables/lists |
| `table` | default (rosters, submissions, lessons, directories) | Heading, search/filter toolbar, column headers, rows, pagination |
| `form` | `*settings*`, `*create*`, `*edit*`, `*register*`, `*upload*`, `*incident*`, `*message*` | Form title, section headings, input/select placeholders, action buttons |
| `profile` | `*profile*`, `*account*`, `*detail*` | Avatar, name/role, information sections, supporting details |
| `report` | `*report*`, `*transcript*`, `*gradebook*`, `*grades*`, `*analytics*` | Report heading, action toolbar, student info, report table/preview |
| `calendar` | `*calendar*`, `*timetable*`, `*schedule*` | Heading, navigation controls, 7-column calendar grid, event placeholders |

**Visual rules:** flat neutral tokens (`--sk-base: #EEF4F0`, `--sk-border: #E1E9E3`, dark-mode overrides), no gradients inside `#ngisRouteSkeleton`, restrained opacity pulse (`ngisSkeletonPulse`), `prefers-reduced-motion` safe, `aria-busy="true"` + `role="status"`, CLS-minimizing padding (`var(--page-py, 24px) var(--page-px, 28px)`). `fallbackSkeletonHtml()` protects against `skeleton-system.js` not yet loaded.

---

## 4. Shared Application Shell (Single-Shell Invariant)

Rendered exactly once and kept mounted across all internal navigation:

- `#sidebar` — school brand + navigation + footer (`layout.js buildSidebar()`)
- `#ngisGlobalNavbar` — hamburger + global search + calendar/notifications/grid + profile chip (`navbar.js`)
- `#ngisChipDock`, `#mobBottomNav` — mobile navigation
- `#toasts`, `#ngisProgress` — feedback/loading chrome

**Single-brand rule:** The school crest + "NGIS / New Gateway International School" appears **exactly once** at every width. The sidebar brand (`.side-brand-info`) and the desktop topbar brand (`.ngis-nav-desktop-row .ngis-nav-brand-wrap`) are mutually exclusive by shell state:

- Docked sidebar (`>1024px`, not collapsed) → sidebar brand visible, topbar desktop brand hidden.
- Drawer mode (`768–1024px`) or collapsed sidebar → topbar brand visible (sidebar off-canvas).
- `<=767px` → mobile topbar row brand visible (sidebar off-canvas).

**Root-cause fixes applied (not CSS hiding):**
- Removed the stray sidebar "K" chevron / "Find a page…" filter from `layout.js buildSidebar()` and its re-injection block; removed the CSS-hiding band-aids from `teacher-spacing.css`.
- `navbar.js` builds the desktop topbar brand once; `navbar.css` makes it mutually exclusive with the docked sidebar brand by shell state.
- `hero.js mountBodyPanel(id, node)` removes any existing `#id` before appending `#htbDropdown`, `#htbNotifPanel`, `#htbSearchPanel` — eliminating duplicate DOM accumulation across navigations.
- `SHELL_ROOT_IDS` in `ngis-router.js` protects all shell-owned runtime panel IDs from teardown/detached misclassification.

---

## 5. Page Initialization & Cleanup

`ngis-router.js` monkey-patches `document.addEventListener`, `window.addEventListener`, `setTimeout`, `setInterval`, and `fetch` while `capturingScope` is true during destination script execution. `createEmptyScope()` records listeners, timers, `AbortController`s, and disposers. `teardownCurrentPage()` increments `routeGeneration`, runs disposers, aborts controllers, removes scoped listeners/timers, removes `[data-ngis-page-node='1']` detached nodes and `[data-ngis-page-style='1']` stylesheets, and dismisses floating overlays. Scoped script execution (`extractTopLevelDecls` + `executeScopedCode`) prevents `const`/`let`/`class` collisions across pages.

---

## 6. Request Cancellation & Stale-Render Protection

- `activeAbort` aborts the previous destination fetch as soon as a new navigation begins.
- Each navigation has a monotonic `navId` checked against `navCounter` at every async boundary (post-fetch, post-styles, post-Tailwind, post-commit) so an older navigation can never render.
- `routeGeneration` + the scoped `fetch` wrapper return a never-resolving promise for requests belonging to a superseded generation, preventing stale API responses from mutating the new page.
- A 15s `requestTimeout` aborts hung destination fetches.

---

## 7. Caching Strategy

- `fetchScriptText()` uses a bounded (64-entry) session cache keyed by full script URL (including `?v=` version), avoiding repeated downloads of unchanged shared JS without serving stale versions.
- `NGISProgress` / `NGISLayout` / `NGISRouter` shared resources are never re-created.
- **Permission safety:** no permission-dependent or user-specific HTML/data is cached in the router; destination HTML is always fetched with `X-Actor` and backend role gating. `canStayInMountedPortal()` forces a full navigation on cross-portal transitions so backend auth gating is never bypassed.

---

## 8. Error Handling

- Failed destination loads (`fetch` error, non-OK, 500/429) show `#ngisNavigationError` with a clean, non-technical message and a **Retry** button that calls `NGISRouter.navigate(url)` client-side. The shell stays functional and no internal error string is leaked.
- If navigation is aborted because a newer navigation took over, the abort is silently ignored so the latest destination wins.
- `showNavigationError()` calls `clearRouteSkeleton()` so the UI is never stuck on a skeleton.

---

## 9. Browser History & Responsive Behavior

- `history.scrollRestoration = "manual"`; `captureViewState()` / `restoreViewState()` preserve scroll position, active tabs, and filter values per history key (in-memory + sessionStorage, capped at 25 entries).
- `popstate` triggers the same lifecycle (including skeleton) and restores the saved scroll/view state.
- Verified at 320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920px: exactly one topbar, one visible brand, one profile, mandatory hamburger, no horizontal overflow.

---

## 10. Performance Standards

- Immediate skeleton + top progress bar (zero artificial delay).
- Bounded script-text cache; `loadExternalTagOnce()` vendor dedupe.
- `preparePageStyles()` stages CSS with `media="not all"` and mounts in one synchronous block to avoid FOUC; `layout.js` tail-order coordinator keeps cascade-winning sheets last with a single observer (no ping-pong).
- Only `.main` is replaced on navigation — the shell is never reconstructed.

---

## 11. Regression Testing

Mandatory gate: `py -3.14 tests/test_navigation_lifecycle.py` (74 checks), covering all 18 Master MVP acceptance cases plus all portals and responsive widths 320–1920. Run before any commit touching navigation, shell, or shared layouts.
