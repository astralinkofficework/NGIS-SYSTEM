# NGIS-SYSTEM — Global Native-Style UI/UX Design System (Permanent Lock)

> **Status**: Permanently Locked · Applies across all 5 portals (**Student**, **Teacher**, **Principal**, **Admin**, **Super Admin**) + **Shared**, **Auth**, **Profile**, **Settings**, **Offline**, and **PWA** views.

## 1. Core Design Philosophy — Native, Not AI-Generated
- **One unified visual language**: NGIS Forest Green (`#176B45`), pure white elevated surfaces (`#FFFFFF`), calm neutral workspace canvas (`#F7F9F7`), dark charcoal body text (`#29352E`), muted secondary text (`#64746A`), subtle hairline dividers (`#EEF2EF` / `#E1E9E3`).
- **Typography**: Plus Jakarta Sans / Satoshi, strictly regular (`400`) and medium (`500`) weights — **never bold (`>= 700`)**. Tabular numerals (`font-variant-numeric: tabular-nums`) on KPIs, counts, and GPAs.
- **Anti-clutter rules**: Avoid unnecessary nested boxes inside cards, decorative colored icon backgrounds, random accent colors, stacked mobile `<select>` walls, oversized outlined Back pills, or redundant title filler paragraphs.
- **Preserve purpose-specific layouts**: Lost & Found (photo-first marketplace grid), Announcements & News (editorial cards), Dashboard Quick Access (Icons8 3D Fluency in Student & Teacher portals only), Academic Timetables (subject-colored period grids), and Gradebooks/Matrices retain their domain layouts.

## 2. The Six Native-Style Reference Principles

### 01. Native-Style Bottom Navigation (`assets/css/bottom-nav.css` + `assets/js/layout.js`)
- Protected `#ngisChipDock` capsule: `64px` track height, `48px` active pill height, `24px` thin outlined SVG icons, `12–16px + env(safe-area-inset-bottom)` bottom clearance.
- **Active pill color lock**: `#ngisChipDock .ngis-chip-item.is-active` is permanently locked to `#176B45` with `#FFFFFF` icon/text across **all 5 portals** (never orange or portal-overridden `--color-primary`).
- Automatically hidden whenever a bottom sheet (`body.ngis-sheet-open`), modal (`body.ngis-modal-open`), sidebar drawer, or mobile virtual keyboard (`body.ngis-kb-open`) is active.

### 02. Native-Style Back Navigation (`assets/css/native-ui.css` + `assets/js/hero.js` + `assets/js/layout.js`)
- Borderless leading thin SVG chevron + compact label (`color: #176B45`, pure white on dark hero surfaces), minimum `44 × 44px` mobile touch target, zero outlined pill chrome.
- Standardizes `.ngis-mobile-back-btn`, `.ngis-native-back`, `.ngis-panel-back`, `.art-back-btn`, `.ld-back-btn`, `.sr-mobile-back-btn`, `.bw-back-btn`, and `.exed-back-btn` across all portals.
- Never display duplicate Back and Close actions for the same step.

### 03. Native-Style Mobile Bottom Sheets (`window.NGIS_SHEET` in `assets/js/native-ui.js`)
- Upper corner radius `22px`, pure white background, centered `36 × 4px` neutral drag handle (`#CFD8D2`), circular soft-gray `36 × 36px` close button (`#F1F5F2`), safe-area footer padding, `100dvh` height constraint.
- **Filter Sheet Helper (`NGIS_SHEET.openFilters`)**: Grouped `50px+` option rows separated by `#EEF2EF` hairlines, green `#176B45` SVG checkmark on selected options, optional `Reset`, and full-width `#176B45` `Apply Filters` CTA (`46px`, `10px` radius).
- **Opt-in Modal Transformation**: Add `.ngis-mobile-sheet-backdrop` + `.ngis-mobile-sheet-card` to compact modals (`#studentDetailModal`, `#examRescheduleModal`) to transform seamlessly into bottom sheets at `<= 640px`.
- **Responsive Modal & Popup Contract (permanent)**: Centered dialogs use a fixed header + ONE scrollable body + fixed footer. A `display: grid; place-items: center` backdrop **must** declare `grid-template-columns: minmax(0, 1fr)` — otherwise the implicit `auto` track sizes to max-content and a `width: 100%` card collapses to shrink-to-fit (the "narrow desktop popup / mobile layout on desktop" defect). Desktop/tablet geometry (`600–640px` wide, `max-height: 85dvh`, `16px` radius, id-qualified) is scoped to `@media (min-width: 641px)`; at `<= 640px` the `.ngis-mobile-sheet-*` bottom sheet owns `width`/`max-height`/`margin`/`border-radius`/`padding-bottom`/`animation` and page rules must not redeclare them. Page-managed dialogs call `NGIS_MODAL.adopt(...)` on open and `adapter.release()` only after the exit animation completes. Reference: [`pages/teacher/teacher-roster.html`](../pages/teacher/teacher-roster.html) `.sdp-*`.
- Supports drag-down dismissal without conflicting with internal body scrolling, plus `onBeforeClose` unsaved-changes protection and deterministic Escape/backdrop scroll-lock cleanup.

### 04. Native-Style Contextual Menus & Mobile Toolbars (`window.NGIS_MENU` + `.ngis-mob-filter-bar`)
- Anchored floating popover (`12–14px` radius, subtle elevation, `40–44px` rows, green `#176B45` SVG checkmark on selected option, automatic viewport edge clamping, ArrowUp/ArrowDown/Home/End/Escape keyboard nav).
- **Mobile 2-Button Filter + Sort Bar (`.ngis-mob-filter-bar`)**: Replaces stacked mobile `<select>` dropdowns with two equal-width `44px` triggers (`Filters` → `NGIS_SHEET.openFilters`, `Sort` → `NGIS_MENU.open`), live active-filter badge count, and bidirectional sync with desktop controls (reference implementation: `pages/teacher/teacher-roster.html`).
- **Zero duplicate `<select>` arrows**: Legacy overlapping `select + .material-symbols-outlined.pointer-events-none` icons are globally suppressed so every native `<select>` displays one centralized chevron.

### 05. Grouped List Architecture (`.ngis-grouped-section` / `.ngis-grouped-list`)
- Merges related settings, profile metadata, permissions, and account rows into one white rounded container (`12px` radius, `1px solid #E1E9E3`) with internal `#EEF2EF` hairlines.
- Standard row minimum `52px` (`64px` two-line), `16px` horizontal padding, `20px` leading thin SVG icons on clean transparent surfaces, trailing chevrons **strictly** on navigable rows (omitted on static info or switch rows).
- Standardized across `pages/admin/admin-settings.html`, `pages/teacher/teacher-profile.html`, `pages/student/student-profile.html`, and `pages/principal/principal-profile.html`.

### 06. Unified System Icon Standard (`assets/js/action-icons.js`)
- Thin outlined `24 × 24` SVGs (`stroke-width: 1.5`, `currentColor`), zero decorative background boxes around ordinary icons, zero functional UI emojis across HTML and JS.
- Scale: `16px` inline, `18px` buttons/tables, `20px` lists/sidebar, `22–24px` topbar, `24px` bottom dock.

## 3. Overlay Selection Matrix
| Use Case | Approved Component |
|---|---|
| Short action / sort / quick selection lists | `NGIS_MENU` anchored contextual menu |
| Mobile filters, compact item previews, quick selectors | `NGIS_SHEET` / `.ngis-mobile-sheet-*` bottom sheet |
| Long editing forms, evaluation preview, profile/exam editors | Full-screen mobile workspace (`100dvh`, sticky header/footer) |
| Centered record quick-view / profile popup (`>= 641px`) | Responsive centered modal — `600–640px`, `85dvh`, `16px` radius, `.ngis-mobile-sheet-*` at `<= 640px` (`.sdp-*` reference) |
| Delete confirmations, short warnings, universal upload feedback | Compact centered dialog (`Uploading → Success` / `Uploading → Error`) |

## 4. Global Tokens (`assets/css/design-tokens.css`)
- **8-step spacing scale**: `--ngis-space-1` (`4px`) through `--ngis-space-10` (`40px`).
- **Fluid page padding**: `--ngis-page-px` (`12px` compact mobile → `16px` mobile → `20px` tablet → `24px` desktop → `32px` large desktop).
- **Protected controls & radii**: `--ngis-touch-min: 44px`, `--ngis-radius-card: 12px`, `--ngis-radius-sheet: 22px`, `--ngis-radius-menu: 12px`, `--ngis-z-sheet: 960`, `--ngis-z-menu: 980`.

## 5. Automated Regression Gates
Every design change must keep these gates green:
1. `python tests/test_global_native_ui_regression.py` (10 viewports + mobile landscape, 5 portals, bottom dock `#176B45` lock, mobile Filters sheet + Sort menu, grouped lists, Back navigation, icon hygiene)
2. `python tests/test_motion_system_regression.py` (interruptible motion & reduced-motion)
3. `python tools/check_statusbar.py` (pure white `#FFFFFF` top safe area across all pages)
