# NGIS System Guidelines & Project Rules

## Mobile Responsive Navigation Requirements
> **CRITICAL RULE**: All mobile responsive views and layouts MUST have a hamburger menu button to open the navigation sidebar.

### 1. Mandatory Hamburger Menu on Mobile
- Every mobile view (`*-mobile-view`, mobile app bar, or screen width <= 768px/1024px) across all portals (**Student**, **Teacher**, **Parent**, **Principal**, **Admin**, and **Shared**) MUST include an accessible, visible hamburger menu button.
- When clicked/tapped, this button opens the mobile sidebar drawer.

### 2. Standard Attributes & Selectors
To integrate seamlessly with `assets/js/layout.js`, always include:
- `data-action="toggle-sidebar"`
- Class `hamburger-btn` and/or `mobile-hamburger-btn` (or `htb-hamburger`)
- `aria-label="Open menu"`
- `aria-expanded="false"`
- `title="Open navigation"`

### 3. Iconography & Styling
- **Preferred (system standard)**: Thin outlined 24×24 SVG list glyph (`stroke-width: 1.5`) via the shared engine: `<span data-ngis-icon="menu"></span>` (hydrated by `assets/js/action-icons.js`).
- Equally acceptable (auto-normalized fallbacks): `<i class="ph ph-list text-xl"></i>` or `<span class="material-symbols-outlined">menu</span>`.
- Ensure a minimum touch target size of 38-44px.
- Use smooth interaction feedback (`active:scale-95` / transition) and ensure theme support (`[data-theme="dark"]`).

## Mobile Back Navigation System
> **STANDARD**: Every subpage and detail view across all portals displays a mobile-only Back button (`<= 1024px`) managed centrally by `assets/js/hero.js` + `assets/js/layout.js` (`NGISBackNav`).

- Hidden on desktop (`>= 1025px`) and excluded on root portal dashboards (`student.html`, `teacher.html`, `admin.html`, `principal.html`, `admin-services.html` for staff, `index.html`).
- Placed inside `.hero-body` directly above `.hero-date` and `.hero-title` on Hero subpages, or at the top of non-hero subpages / compact headers.
- Enforces portal-scoped history tracking (never crosses portal boundaries), smart parent-route fallback, SPA navigation (`NGISRouter.navigate`), and unsaved-changes confirmation (`"Discard unsaved changes?"`).

## Icon System Requirements
> **STANDARD**: All functional UI icons use **thin, lightweight outlined 24×24 SVG icons** (`viewBox="0 0 24 24"`, `fill="none"`, `stroke="currentColor"`, `stroke-width="1.5"`, `stroke-linecap="round"`, `stroke-linejoin="round"`) based on the MIT-licensed **Feather Icons / Tabler Icons** collections from [SVG Repo](https://www.svgrepo.com/collections/), centralized in `assets/js/action-icons.js` and `assets/css/action-icons.css`.

- Render icons through the shared engine: `NGIS.icon(name)` in JS templates, or `<span data-ngis-icon="name"></span>` in HTML.
- Legacy Material Symbols / Phosphor glyphs across sidebars, topbars, bottom navigation, cards, tables, modals, and buttons are auto-normalized to 24×24 thin outlined SVGs by `action-icons.js` (`normalizeIconFonts`).
- Do not add solid/filled UI icons, bold strokes, duplicate icon assignments across unrelated features, extra icon fonts, or interface emojis (`🔔`, `⚠️`, `📎`, etc.). Preserve `fill` properties strictly on non-interface artwork (`data-icon-preserve-fill="true"`, school seals, QR codes).
- **Selected/Hover/Focus Invariant**: Navigation and button icons MUST stay outlined (`fill="none"`, `stroke="currentColor"`, `stroke-width: 1.5`) across default, hover, active/pressed, keyboard-focus, disabled, and active/selected states (never switch to filled blobs when selected).
- **Standard Sizing Scale**:
  - Sidebar section headings: `16px`
  - Sidebar navigation: `20px`
  - Table actions: `16–18px`
  - Buttons: `18–20px`
  - Topbar: `22px`
  - Mobile bottom navigation: `24px`
  - Feature cards: `24–28px`
- **Canonical Semantic Mappings**: Academic Calendar `calendar`, Class Timetable `timetable` (calendar with clock), Student Notebook `notebook`, Academic Departments `departments` (graduation cap), Services Hub `grid` (four-square grid), Lost & Found `lostFound` (search with package), Announcements `megaphone`, Notifications `bell`, My Profile `user`, Help & Support `help` (circle with question mark), Settings `settings`, Dashboard `dashboard`, Search `search`, Back `back`, Close `close`, Edit `edit`, Delete `delete`, Download `download`, Preview `view`, Save `bookmark` / Saved `bookmarkAdded`, Add `add`, Filter `filter`, Messages `mail`, Grades `grades`, Assignments `documents`, Exams `exams`, Lessons `book`, Teachers `teachers`, Students `users`, Expand `chevronDown`, Collapse `chevronUp`, More `more`, Success `checkCircle`, Warning `warning`, Info `info`, Logout `logout`.

## Retired Modules (Do Not Re-Introduce)
- **Attendance Module Permanently Removed**: The legacy Attendance system (tables, APIs, pages, sidebar links, widgets, KPI cards) has been permanently retired. Retired API endpoints return HTTP `410 RESOURCE_RETIRED`. Do not re-add attendance navigation items, metrics, or schema tables.

## 3D Illustrated Icon System (Icons8 3D Fluency)
> **STANDARD**: For high-level academic concepts, dashboard quick action cards, empty states, and modal headers, use the official Icons8 3D Fluency asset suite bundled in `assets/images/icons-3d/` with helper engine `assets/js/icons-3d.js`.
> **ROLE SCOPE RESTRICTION**: Icons8 3D Fluency applies strictly and exclusively to the **Student** and **Teacher** Portals. Do NOT introduce 3D icons into Admin, Principal, or Super Admin portals.

### 1. Architectural Role Division
- **3D Illustrated Icons (Icons8 3D Fluency PNGs)**: Used selectively for high-level academic entities, dashboard primary action cards, empty states, and modal titles in Student and Teacher portals to add warmth, clarity, and modern visual depth.
- **Thin Outlined SVG Action Icons**: Retained for all utility buttons, table action rows, form controls, close/back/filter triggers, search bars, and compact sidebar navigation.
- **NEVER** use 3D icons inside sidebar navigation, inline table chevrons, or compact form inputs.

### 2. Surface & Framing Rules
- **No Decorative Backgrounds**: 3D icons appear directly on the page or card surface with `background: transparent !important`.
- **Prohibited**: Do NOT place 3D icons inside colored circular pills, rounded squares, gradient boxes, or drop-shadow badge containers. The 3D illustration provides its own depth and tactile dimension.

### 3. Sizing Scale
- **Quick Action Cards**: 28×28 px (`width: 28px; height: 28px;`)
- **Card Section Headers**: 22×22 px (`width: 22px; height: 22px;`)
- **List Item Identifiers**: 20×20 px (`width: 20px; height: 20px;`)
- **Modal Headers**: 28×28 px (`width: 28px; height: 28px;`)
- **Empty States & Hero Callouts**: 48–56 px (`width: 48px; height: 48px;`)

### 4. Implementation & Reusability
- HTML: `<img src="../../assets/images/icons-3d/timetable.png" width="22" height="22" class="ngis-3d-icon" alt="Timetable">` or `<span data-ngis-3d="timetable" data-size="22"></span>`.
- JavaScript: `NGIS3D.html('concept', { size: 28, alt: '...' })`.
- Licensing: Free usage under Icons8 Good Boy License with visible attribution in footer (`<a href="https://icons8.com" ...>Icons8</a>`).

## Surface and Accent Requirements

- **Master Accent Color & Single Brand Hierarchy**:
  - **Primary Accent**: Official NGIS Forest Green (`#176B45` / `#0F5132`). Used exclusively for primary actions, active navigation items, selected interactive states, and important links.
  - **Neutral Surfaces**: Pure white (`#FFFFFF`) for cards and elevated panels; subtle neutral canvas (`#F7F9F7`) for workspace backgrounds.
  - **Typography**: Dark neutral charcoal text (`#29352E` / `var(--color-text)`) for headings and body; muted secondary text (`#64746A` / `var(--color-text-secondary)`).
  - **Borders**: Subtle neutral dividers (`#E1E9E3` / `var(--color-border)`).
  - **Semantic Colors**: Reserved strictly for actual conditions (Success `#176B45`, Warning `#D97706`, Danger `#DC2626`, Informational `#2563EB`).
  - **Prohibited**: Random multi-color badges, rainbow avatar initials (purple, cyan, pink, indigo), glowing colored shadows (such as `rgba(36, 85, 214, ...)`), or arbitrary accent colors across unrelated widgets.
- **Button Hierarchy**:
  - **Primary**: Brand Forest Green (`.btn-primary`, `.ngis-btn-primary`, `bg-[#176B45] text-white`).
  - **Secondary**: Neutral bordered surface (`.btn-secondary`, `.ngis-btn-secondary`, `bg-white border border-[#E1E9E3] text-[#29352E]`).
  - **Tertiary / Ghost**: Minimal or transparent control (`.btn-ghost`, `.ngis-btn-ghost`, `bg-transparent hover:bg-[#F7F9F7] text-[#29352E]`).
  - **Destructive**: Semantic error treatment (`.btn-danger`, `.ngis-btn-danger`, `bg-[#DC2626] text-white`).
- **Global Icon Refinement Standard (The icon carries the color; its surface remains clean)**:
  - Icons appear directly on the parent page or card surface without decorative colored backgrounds or shapes.
  - Do NOT wrap ordinary icons in decorative colored squares, circles, pills, or background overlays (`bg-amber-100`, `bg-emerald-50`, `bg-rose-100`, `bg-[#F7F9F7]`, `rounded-full`, `rounded-xl`, etc. are forbidden on ordinary icon wrappers).
  - Color the icon itself using `color`, `stroke`, `fill`, or Tailwind text utilities (`text-emerald-700`, `text-amber-600`, `text-[#176B45]`, `text-slate-500`, `--color-icon-default`).
  - Alignment wrappers preserve consistent dimensions and flex/grid centering (`w-9 h-9 flex items-center justify-center shrink-0`, `.smx-kpi-icon`, `.ks-kpi-icon`, `.ngis-icon-slot`) with transparent background.
  - Preserve functional button surfaces (`<button>`, `.btn-*`, action chips), interactive controls, selected navigation cues, and meaningful text status badges.
- **Metadata and Badges**:
  - Ordinary metadata (class cohorts, room IDs, department names, subject codes, record counts) must use neutral text or subtle neutral pills (`bg-slate-100 text-slate-700 border-slate-200`). Do not assign random colored badges to non-state metadata.
  - Preserve academically meaningful timetable subject colors (Khmer, Math, Physics, English, etc.).
- Extend the component that owns the markup and styling. Check its desktop, tablet and mobile consumers before introducing a new variant.

## Typography Requirements
> **CRITICAL RULE**: NO BOLD FONTS. Avoid heavy weights across all pages.

### 1. Light & Clean Weight Palette
- Do NOT use bold, extrabold, or black font weights (`font-bold`, `font-extrabold`, `font-black`, `font-weight: 700`, `font-weight: 800`).
- Headings, labels, badges, and numbers should use `font-medium` (`font-weight: 500`) or `font-normal` (`font-weight: 400`).
- Avoid `<strong>` and `<b>` tags with heavy 700/800 weights; keep them subtle (maximum `font-weight: 500`).
- Ensure all Tailwind configs define font sizes with `fontWeight: "500"` or `"400"`, never `"700"` or `"800"`.

## Global UI/UX Standards (8 Permanent Principles)
1. **Action-Oriented Buttons**: Always use `Verb + Object` labels (e.g., `Save Changes`, `Download Report`, `Publish Grades`). Never leave ambiguous labels like `OK`, `Submit`, or `Yes`.
2. **Meaningful Semantic Colors**: Restrict `#176B45` (Success/Primary), `#D97706` (Warning/Pending), `#DC2626` (Danger/Error), and `#2563EB` (Info) strictly to true functional states.
3. **Actionable Error Messages**: State what happened, why, and the next recovery step (`assets/js/error-messages.js` & `assets/js/ux-system.js`); never leak raw SQL, stack traces, or internal URLs.
4. **Complete Interactive States**: Support hover, `:active` press (`scale(0.98)`), `:focus-visible`, selected, disabled, and loading (`aria-busy="true"`) states with global double-submit locking.
5. **Concise UX Copy**: Remove filler words (`successfully`, `please note that`) and keep titles, confirmations, and toasts direct.
6. **Keyword-First Labels**: Lead filter tabs, menu links, and card titles with strong scannable keywords (`Name (A–Z)`, `Publish Report`, `Academic Merit`).
7. **Consistent Segmented Controls**: Use `.ngis-segmented` / `.segmented-control` with uniform padding, equal-width tabs (`flex: 1 1 0`), and high-contrast `#176B45` active state.
8. **Cleaner Form Required Rules**: Display *"All fields are required unless marked optional."* above multi-field forms and mark only optional inputs with `(optional)`.

## Page Header & Title Consistency
- Every page and detail subpage must set a meaningful `document.title` and visible heading (`H1`) via `window.HERO_CONFIG`.
- Detail/drill-down views use `window.HERO_CONFIG = { mode: 'compact', ... }` rendered consistently by `assets/js/hero.js` (`.ngis-compact-header`).

## Pagination Design Standard (Single Canonical Bar)
> **PERMANENT RULE**: One canonical pagination design across ALL pages. `assets/js/ngis-pagination.js` (auto-loaded by `layout.js`) provides both the `NGIS_PAGINATION.create()` component and a global auto-normalizer that restyles every hand-rolled pagination bar to this design — do NOT create new custom pagination styles per page. Opt out only with `[data-ngis-pag-skip]`.

1. **Visual spec**: Gray pill buttons `#F7F9F7` (no borders, 8px radius, 32px min height, 12.5px text, weight 500); "Previous" with a left chevron and "Next Page" with a right chevron (thin 2px-stroke SVG, 14px); numbered square buttons; active page = `#176B45` green with white numeral; hover `#EFF3F0` (no transform); disabled `#EBEFEA` background with `#8FA095` text; ellipsis `…` separators in `#8FA095`.
2. **Canonical classes**: `.ngis-pagination-wrapper`, `.ngis-pagination-controls`, `.ngis-pag-btn`, `.ngis-pag-prev` / `.ngis-pag-next` / `.ngis-pag-number`, `.is-active`, `.is-disabled`, `.ngis-pag-ellipsis` — styled with `!important` in `assets/css/design-system.css`.
3. **Labels**: "Previous" / "Next Page" (never bare "Next"), `aria-label="Previous page"` / `"Next page"`. Content navigation that is NOT pagination ("Next lesson", "Next article", wizard steps) keeps its own labels and is never restyled.
4. **Normalizer behavior**: detects pagination structurally (page numbers + prev/next pairs, aria-labels, icon glyphs, colored active markers like `btn-primary` / `bg-emerald` / arbitrary `bg-[#...]`), re-tags buttons after dynamic re-renders via a debounced MutationObserver, and never writes `aria-current`/`aria-disabled` itself (pages that rewrite `className` would otherwise create detection feedback loops).
5. **New pages**: prefer `NGIS_PAGINATION.create({ container, totalItems, pageSize, itemLabel, onPageChange })`; hand-rolled bars are still auto-normalized, so no page needs bespoke pagination CSS.

## Undo Notification System (Reversible Academic Actions)
> **PERMANENT RULE**: All completed reversible academic actions (grade saves, report publishing, work uploads) use the shared Undo notification system — `assets/js/undo-toast.js` + `assets/css/undo-toast.css` (`window.NGISUndo.begin({ title, description, durationMs, onUndo, onExpire })`). Do NOT create per-page toast variants or duplicate countdown logic.

1. **Toast design**: Dark charcoal `#1F2B24` surface, 12px rounded corners, white title (font-weight 500) with a thin outlined SVG check icon, muted description (`rgba(255,255,255,.62)`), subtle green Undo action (`#7ED9A4`), circular SVG countdown ring with 5→1 numerals, thin animated progress line. Entrance slide-up + fade 250ms; dismissal slide-down + fade 200ms. Desktop: bottom-right; mobile: above bottom navigation + device safe area; tablet: adapted width.
2. **Backend safety (mandatory)**: Undo must be server-supported, never frontend-only for graded/persisted operations. Grade saves use `POST /api/assignments/<id>/grade/pending` (records a pending op, applies nothing) → `POST .../grade/<opId>/undo` (within window + 2s grace) → `POST .../grade/<opId>/finalize` or lazy server-side finalization on the next read. Report uploads use `POST /api/academic/transcripts/<id>/undo-upload` (server-validated 12s window; restores the replaced previous version — upload files are unique per upload so prior versions stay recoverable — and audits `ACADEMIC_REPORT_UPLOAD_UNDONE`). The frontend timer is informational only — the server finalizes even if the browser closes.
3. **Audit history**: `GRADE_PENDING`, `GRADE_UNDONE`, `GRADE_FINALIZED` events are recorded via `ACADEMIC.audit`.
4. **Undo restoration**: restores previous values (server `previous` payload is authoritative), re-renders the row with expand + fade-in (~300ms, `tr.row-restoring`), restores the previously selected student only (never another), re-enables the editing interface, updates KPIs, and confirms with "Changes restored."
5. **Duplicate prevention**: one active pending operation per student/assignment (`OPERATION_IN_FLIGHT` 409). Expired undo attempts return actionable 409 messages ("Edit the grade through the Graded filter").
6. **Countdown expiry never blocks editing**: graded work remains editable via the Graded filter and existing revision workflows; approved/published records follow the proper revision process.
7. **Draft-only reversals** (uploads/forms that have not reached a backend) may restore form values and files client-side, clearly scoped to the user's own draft.

## Individual Evaluation Workflows (Single-Student Selection)
> **PERMANENT RULE**: In individual student evaluation interfaces (e.g. `teacher-submissions.html`), checkbox selection is **single-selection only** — checking one student automatically unchecks the previous one. Never re-introduce multiple-checkbox selection or a "Select All" control in these workflows. Legitimate bulk-action buttons that operate on a whole assignment set (not checkbox-driven) are preserved.

1. **Single-Row Selection**: At most one student row is selected at a time; selection and the Evaluation Preview panel always show the same student. Selecting a student highlights the row (existing `.selected-row` style), loads the correct student data in the preview, scrolls the row into view, and clears the previous student's evaluation data.
2. **Automatic Row Removal After Grading**: Only after the backend records the grade save (`POST /api/assignments/<id>/grade/pending` returns 202) may the row be removed from pending-style views with a ~280ms fade-out + height collapse (`tr.row-removing`). Rows stay visible under "All Submissions" / "Graded" views — submissions and records are never deleted. Counters (KPIs) update immediately; no page refresh required.
3. **Draft Protection**: Unsaved rubric/feedback edits are preserved to the student record when switching between students; on save failure the row, selection, and entered data are all preserved for retry, with an actionable error message.
4. **Save Integrity**: Publish actions use a duplicate-submission guard, show a loading state (`Publishing…`, `aria-busy`), and never simulate success from frontend-only changes — success feedback only after backend confirmation.
5. **Animations** (~200–300ms, fade/height/opacity only) must respect `prefers-reduced-motion: reduce`.

## Teacher Portal Unified Design System (MASTER MVP)
> **PERMANENT RULE**: All pages inside the **Teacher Portal** (`pages/teacher/*.html` and shared pages loaded with `role/portal = "teacher"`) MUST follow the centralized Teacher Portal Design System implemented in `assets/css/teacher-portal.css` and `assets/js/teacher-portal.js` (documented in detail in `docs/TEACHER-PORTAL-DESIGN-SYSTEM.md`). Changes are strictly scoped to `body[data-role="teacher"]` / `body[data-portal="teacher"]` and MUST NOT alter Student, Admin, Principal, or Super Admin portals.

1. **Unified Page Header & Mandatory Divider**:
   - Use `.tp-page-header` inside `.tp-workspace` (or `.main > .page` / `.main #examsWorkspace > .exw`) on light `#F7F9F7` background — never add a green `.hero-body` banner or duplicate horizontal dividers in Teacher pages.
   - Required structure: thin outlined 24×24 SVG icon (`.tp-title-icon`) + non-uppercase `font-weight: 500` page title (`.tp-page-title`) + optional subtitle (`.tp-page-subtitle`) + right-aligned `.tp-page-actions` (`.tp-btn-secondary` / `.tp-btn-primary`) + one straight `1px solid #E1E9E3` bottom border (`border-bottom`).
   - Shared pages loaded with `portal=teacher` (such as `pages/shared/announcements.html?portal=teacher`) that have no visible `<h1>` automatically receive `.tp-page-header--injected` from `NGISTeacherPortal.sync()`.
2. **Statistics & Summary Cards (`.tp-kpi-grid` / `.tp-kpi-card`)**:
   - White card (`#FFFFFF`), `1px solid #E1E9E3`, `12px` radius, `22–24px` padding, uppercase `12px` label (`.tp-kpi-label`), `32px` medium (`500`) tabular value (`.tp-kpi-value`) + thin outlined SVG icon right-aligned in `.tp-kpi-mid` (`.tp-kpi-icon` — NO decorative colored icon backgrounds or pill boxes), and muted supporting line (`.tp-kpi-desc`).
3. **Data Tables & Single-Selection Academic Evaluation**:
   - Wrap tables in `.tp-table-card` / `.tp-table-scroll` with `<table class="tp-table">`: light muted green header row (`#E8F3ED` / `#3D5245` text, uppercase `11px` weight `500`), crisp white rows with `#EEF2EF` dividers, subtle `#F9FBFA` hover, and `.selected-row` `#E8F3ED` highlight.
   - `teacher-reports.html` and `teacher-submissions.html` (and any individual student evaluation page) MUST enforce strict manual single-row checkbox selection (0 initial selections, checking a row unchecks all others) with NO "Select All" control.
4. **Pagination, Filters & Buttons**:
   - All paginated Teacher lists use `NGIS_PAGINATION.create(...)` (canonical `Previous | 1 | 2 | ... | Next Page` bar).
   - Search inputs inside `.tp-filter-bar` / `.tp-search-box` MUST carry `data-ngis-search-skip="true"` so `ngis-search.js` does not inject a second overlapping magnifying glass or clear button. All `.tp-input` and `.tp-select` controls standardize on `38px` height (`8px` radius, `#CBD5CE` border).
   - Primary buttons use `.tp-btn-primary` (`#176B45` fill, white text/icons); secondary buttons use `.tp-btn-secondary`.
5. **Thin Outlined SVG Icons Only (No 3D Icons / Emojis in Teacher Portal)**:
   - Teacher Portal pages MUST use thin outlined 24×24 SVG icons (`stroke-width="1.5"`, `fill="none"`) via `NGIS.icon(name)` / `data-ngis-icon`. Never re-introduce Icons8 3D PNGs or emoji glyphs anywhere inside the Teacher Portal; `NGISTeacherPortal.replaceIcons()` enforces this dynamically on load and SPA transitions (`ngis:page-ready`).


