# NGIS Design System — Global Native Mobile UI/UX Architecture (v2.0)

> **Scope**: All portals (**Student**, **Teacher**, **Principal**, **Admin**, **Super Admin**, and **Shared**), mobile web browsers, and installed PWA mode.  
> **Core Centralized Assets**: [`assets/js/ngis-router.js`](../../assets/js/ngis-router.js), [`assets/js/native-ui.js`](../../assets/js/native-ui.js), [`assets/css/native-ui.css`](../../assets/css/native-ui.css), [`assets/css/bottom-nav.css`](../../assets/css/bottom-nav.css), [`assets/js/ngis-select.js`](../../assets/js/ngis-select.js), [`assets/js/mobile-refresh.js`](../../assets/js/mobile-refresh.js), [`assets/css/compact-tables.css`](../../assets/css/compact-tables.css).

---

## 1. Native Navigation & State Preservation (`assets/js/ngis-router.js`)
- Maintain one stable application shell across portal routes without unnecessary full-page reloads.
- Support browser and device Back navigation with compact borderless native Back controls (`.ngis-mobile-back-btn` / `.ngis-native-back`, `>= 44px` touch area).
- **View-State Restoration**: On leaving a route and returning via Back/Forward (`popstate`), `ngis-router.js` snapshots and restores:
  1. Vertical scroll position (`scrollY` with bounded retries cancelled immediately on manual user input).
  2. Active tab selection across `[role="tablist"]`, `.ngis-segmented`, and `.segmented-control`.
  3. Search and filter control values (automatically re-syncing `NGISSelect` custom dropdowns).
- Pages that mount dynamic UI must subscribe to `ngis:page-ready` (in addition to `DOMContentLoaded`) and clean up overlays on `ngis:page-destroy`.

## 2. Native Bottom Tab Bar (`assets/css/bottom-nav.css`)
- Single centralized floating bottom dock (`#ngisChipDock`) on tablet/mobile (`<= 1024px`), hidden on desktop (`>= 1025px`) and short landscape (`max-height: 480px`) or when virtual keyboard / modal / sheet / full-screen view is active.
- **Locked Geometry**: Container height `64px`, active chip height `48px`, icon size `24px`, horizontal margin `16px`, bottom spacing `16px + env(safe-area-inset-bottom)`, fully rounded capsule (`999px`). Never allow page CSS to inflate dock height or introduce a second bottom navigation bar.

## 3. Native-Style Tabs & Segmented Controls
- Use `.ngis-segmented` / `.segmented-control` for closely related views; do not use tabs where a simple filter or list belongs.
- Centralized sliding indicator engine (`native-ui.js` `initSegmentedControls` + `.ngis-seg-slider`) animates `transform`/`width` smoothly over `240ms cubic-bezier(0.22, 1, 0.36, 1)` with zero layout jump, accessible mobile touch height (`>= 40–44px`), and reduced-motion support.

## 4. Bottom Sheets vs. Full-Screen Mobile Views (`assets/js/native-ui.js`)
- **Bottom Sheets (`window.NGIS_SHEET.open` / `openFilters`)**: Use for short filters, sorting, contextual actions (`NGIS_MENU.open({ mobileSheet: true })`), class/subject selection, file actions, and compact previews. Features `22px` upper rounded corners, visible drag handle, swipe-down dismissal, background scroll lock (`body.ngis-sheet-open`), safe-area padding, and automatic bottom-dock hiding.
- **Full-Screen Mobile Views (`window.NGIS_FULLVIEW.open` / `NGIS_SHEET.openFullScreen`)**: Use for long forms, document editors, assignment submissions, complex uploads, examination creation, and full record detail editors. Features compact sticky header with native Back button (`<= 640px`) or Close button (`> 640px`), independently scrollable body (`overscroll-behavior: contain; -webkit-overflow-scrolling: touch`), sticky safe-area footer, unsaved-changes confirmation (`onBeforeClose`), and exact `scrollY` + focus restoration on close.

### 4.1 Responsive Modal & Popup Standard (permanent)
Reference implementation: the **Student Profile quick-view popup** in [`pages/teacher/teacher-roster.html`](../../pages/teacher/teacher-roster.html) (`.sdp-*`). These rules are reusable for every centered dialog and must not be re-implemented per page.

- **Root-cause rule — shared backdrop grid.** When a backdrop is `display: grid; place-items: center`, it **must** also declare `grid-template-columns: minmax(0, 1fr)`. Without an explicit track the implicit `auto` column sizes to the card's max-content and the card's `width: 100%` collapses to shrink-to-fit — the historical "desktop popup far too narrow / mobile layout on desktop" defect. This one rule in [`ui-cleanup.css`](../../assets/css/ui-cleanup.css) §10.5 fixes every popup family in that selector list. Never compensate per page with a hardcoded `width: min(calc(100% - Npx), …)`.
- **Anatomy** — fixed header + ONE scrollable body + fixed footer. The body owns scrolling (`flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch`); the header and footer stay visible. Flat white sections separated by a single `1px #E1E9E3` hairline — no nested rounded cards, no repeated name/status, no eyebrow boxes.
- **Desktop / tablet (`>= 641px`)** — centered card `600–640px` wide, `max-height: 85dvh`, `16px` radius, pure white, `24px` internal padding, `20px` section spacing. Page-local desktop geometry must be scoped inside `@media (min-width: 641px)` and id-qualified so it outranks [`ui-cleanup.css`](../../assets/css/ui-cleanup.css)'s `[id$="Modal"].fixed.inset-0 > div` radius/border/shadow contract.
- **Mobile (`<= 640px`)** — the global native bottom sheet in [`native-ui.css`](../../assets/css/native-ui.css) (`.ngis-mobile-sheet-backdrop` / `.ngis-mobile-sheet-card`, `22px` top radius, full width, grab handle) owns `width`, `max-height`, `margin`, `border-radius`, `padding-bottom` and `animation`. Page rules must **not** redeclare any of those; they may only adjust control sizing and icon swaps. Hide the bottom dock (automatic via `body.ngis-modal-open`) and prevent background scrolling.
- **Page-managed dialogs adopt the shared engine.** Call `NGIS_MODAL.adopt(backdropEl, { box, onEscape })` on open and `adapter.release()` after the exit animation. Never write `document.body.style.overflow` inline; the engine supplies scroll lock, background-scroll prevention, scroll-position restore, focus trap and Escape handling. The close animation must finish (`animationend` + a timer fallback) **before** `hidden` is applied, and a rapid re-open must cancel any in-flight close.
- **Typography** — Satoshi / Plus Jakarta Sans, regular `400` and medium `500` only; student/record name `20–22px`, section titles `16px`, values `14–15px`, secondary labels `13px`, thin `18–20px` outlined SVG icons. Long values use `min-width: 0` + `overflow-wrap: anywhere` on a two-column label/value grid.

## 5. Native-Style Menus & Dropdowns
- Never build ad-hoc per-page dropdowns. Use `window.NGISSelect` (automatically transforms `<select>` into a clean emerald popover on `>= 640px` and a swipeable native bottom sheet on `< 640px`) and `window.NGIS_MENU` (with checkmark selected state, keyboard navigation, and optional mobile bottom-sheet promotion).

## 6. Scrolling, Gestures & Virtual Keyboard Handling
- Preserve natural browser scrolling (`overflow-x: clip`, zero competing nested page scroll containers, zero stuck `overflow: hidden` locks after overlay dismissal).
- `native-ui.js` tracks `window.visualViewport` (`--ngis-kb-inset`, `--ngis-vvh`, `body.ngis-kb-open`) so sheets, full-screen views, and focused inputs remain comfortably above the virtual keyboard without hiding action footers.
- Supported mobile gestures (tap, swipe-down sheet dismiss, pull-to-refresh via `mobile-refresh.js`, native Back/text selection) always preserve visible accessible button alternatives and never override OS gestures.

## 7. Mobile Forms & Anti-Zoom Standard
- All visible interactive mobile inputs (`<= 768px`), textareas, selects, and search fields (including `#sidebarSearchInput` and `.ngis-dd-search-input`) enforce `font-size: 16px !important` to prevent iOS Safari auto-zoom.
- `native-ui.js` `enhanceMobileForms()` automatically applies appropriate `inputmode` (`search`, `email`, `tel`, `decimal`), `enterkeyhint`, and `autocomplete` hints when unspecified.

## 8. Responsive Tables & Grouped Mobile Lists
- Ordinary record tables inherit [`assets/css/compact-tables.css`](../../assets/css/compact-tables.css) and present compact grouped rows (`.ngis-grouped-list` / `.ngis-mob-dir-list`) on mobile containing primary label, secondary context, status pill, and navigation chevron/menu.
- Specialized 2D academic matrices and timetables preserve structured horizontal scroll inside dedicated containers without breaking page-level width.

## 9. Motion, Visual Design & Safe Areas
- **Motion Timing**: Press `100–150ms`, tabs `220–280ms`, menus `180–220ms`, sheets & page views `250–350ms`; all animations are interruptible and collapse under `prefers-reduced-motion: reduce`.
- **Visual Identity**: Regular (`400`) and Medium (`500`) weights only (**NO BOLD**), NGIS Forest Green `#176B45`, crisp white surfaces `#FFFFFF`, neutral canvas `#F7F9F7`, thin 24×24 outlined SVGs (`stroke-width: 1.5`).
- **Safe Areas**: Every page declares `viewport-fit=cover`, uses `100dvh` / `var(--ngis-vvh)` and `env(safe-area-inset-*)`, and maintains clean white safe-area chrome across portrait, landscape, and installed PWA mode.

## 10. Lost & Found Mobile Pattern
The shared Lost & Found marketplace applies this standard directly: the single Report Item action uses a bottom sheet on `<= 1024px`, secondary filters use `NGIS_SHEET.openFilters`, item details use `NGIS_FULLVIEW` with native Back, and the report form uses a full-screen sheet with a fixed safe-area footer. See [`lost-found.md`](lost-found.md) for the complete photo-first design rules.

## 11. Mandatory Automated Regression Gate
Run `python tests/test_native_mobile_architecture.py` (covers the **Five Mandatory Native Experience Tests**: Navigation, Tabs, Sheets/Full-Screen Views, Scrolling & Anti-Zoom Forms, and Multi-Viewport/Landscape Responsiveness across `320px–1440px` + `844×390` across all 5 portals) alongside `python tools/check_statusbar.py` and `python tests/probe_lost_found_marketplace.py` for the Lost & Found module.

## 12. Student Profile Tabs, Identity & Activity Privacy
- [`pages/student/student-profile.html`](../../pages/student/student-profile.html) renders exactly two sections: **Personal Information** and **Activity Logs**. Keep them as equal-width `.ngis-segmented` tabs with an in-page panel at phone widths; do not replace them with the Teacher account-settings mobile list. Restore only valid `?section=personal|activity` state and support keyboard tab navigation.
- The global navbar resolves identity from `/api/auth/me`; Student name and saved avatar use `/api/account/me` and must match the authenticated Student role. Do not take a displayed name/photo from `localStorage.ngis_user`, hard-coded persona data or URL parameters. When identity verification fails or any account API returns `401`, close the account menu and any open account editor/photo view, clear profile/activity state, remove stale identity, and disable account actions until a fresh server identity is verified. Retry re-verifies identity before reloading profile data.
- Main Class and Other Classes are rendered by `NGISStudentClasses` from the authenticated `self` enrollment. The profile and navbar class hosts must be strict (`data-ngis-student-classes-strict="true"`); unavailable data stays unavailable rather than showing a demo or inferred enrollment.
- Student profile edits are restricted to API-advertised fields (`phone`, `address`, `dob`, `gender`); Change Photo is shown only when `canChangePhoto` is true. School-managed name, email, campus, enrollment, department and class remain read-only. The Teacher profile stays read-only for official fields and photo.
- `/api/student/profile/activity-logs` is authenticated Student-only and self-scoped from the verified token, regardless of query parameters. Responses contain only allowlisted Student-facing event labels/timestamps and use `private, no-store`; never return actor IDs, raw audit reasons/details or private event payloads. Escape timeline text, restrict icons to the known action-icon registry, group chronologically, and omit fabricated activity.
- Activity loads on first section visit and valid URL restoration. Refresh replaces the current page only after success; Load Older Activity appends unique events; failed requests preserve loaded records and provide a working retry. Photo/profile failures retain the existing photo and entered form values; upload progress remains indeterminate unless the server reports real progress.
- Regression gates: `py -3.14 -m unittest tests.test_account_settings_regression`, `py -3.14 tests/probe_account_settings.py` (live server required), and `py -3.14 tests/test_student_classes_component.py`. The account probe covers an expired-session `401`, stale-profile clearing, desktop/mobile action lockout and re-verification recovery. Browser-emulated geometry does not certify physical iOS/Android keyboard or safe-area behavior.
