# Navigation / Rendering Root-Cause Analysis (2026-12-24)

## Symptoms reproduced
Navigating between pages shows duplicated school logo/name, duplicated profile/header content,
stray "K" chevron + "Find a page…" search, misaligned shell, and no skeleton loading state.

## Confirmed root causes (measured with Playwright)

### 1. Two independent shell renderers both emit a full brand + search + profile
- `assets/js/layout.js` `buildSidebar()` (~line 2067): `#sidebar .side-brand-info`
  (NGIS crest + "NGIS" + "New Gateway International School"), `.sidebar-collapse-btn`
  (chevron visually reads as "K"), `.sb-search-wrap` ("Find a page…").
- `assets/js/navbar.js` `buildNavbarElement()` (~line 363): `#ngisGlobalNavbar`
  `.ngis-nav-brand-wrap` (crest + "NGIS" + "New Gateway International School"),
  global search, calendar/bell/grid, profile chip.
- On Teacher portal `teacher-spacing.css` HID the topbar brand/collapse/sidebar-search
  with CSS (band-aid). On Student/Admin/Principal portals BOTH brands are visible
  (`allBrandText: 2`) — the screenshot's duplicate branding & profile.

### 2. Accumulating duplicate DOM insertion on SPA navigation
- `assets/js/hero.js` is loaded as a page script on 93 pages and is NOT in
  `isSharedShellScript()` in `ngis-router.js`, so it is re-executed on every
  navigation. It unconditionally appends `#htbDropdown`, `#htbNotifPanel`,
  `#htbSearchPanel` to `document.body` (lines 628, 898, 976).
- `SHELL_ROOT_IDS` omits those IDs, so teardown/detached handling is inconsistent.
- Measured: `#htbDropdown` 1 -> 2 -> 3 -> 4 across 4 navigations.
- `hero.js` also emits a third hidden `.hero-topbar` with `.htb-brand-wrap` +
  `.htb-profile-chip`, adding another brand/profile to the DOM.

### 3. No skeleton in the navigation lifecycle
- `ngis-router.js` only flashes a thin top progress bar (delayed 160ms) while the
  OLD page stays visible until destination HTML + all scripts + all styles finish,
  then does a single `liveMain.replaceWith(importedMain)` swap.
- `skeleton-system.js` already provides dashboard/table/form/profile/cards builders
  but is not wired into navigation.

## Fix plan (root cause, global, all portals)
1. Canonical single shell: sidebar owns the brand on desktop; remove duplicate
   desktop topbar brand + sidebar "K" collapse + "Find a page…" at their DOM source
   in `navbar.js` and `layout.js`. Remove the CSS-hiding band-aids in
   `teacher-spacing.css`. Keep mandatory hamburger + mobile brand.
2. Make `hero.js` body-panel injection idempotent (remove existing by id before
   append) and expand `SHELL_ROOT_IDS` in the router.
3. Add `report` and `calendar` skeleton builders; wire an immediate, page-type-
   matched route skeleton into `ngis-router.js` navigation lifecycle.
4. Clean error state + Retry, script-text caching, stale-render guards.
5. Regression tests, AGENTS.md permanent rules, architecture doc.
