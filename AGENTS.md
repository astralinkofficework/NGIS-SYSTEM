> **READ THIS FILE COMPLETELY BEFORE EDITING ANY HTML, CSS, OR JS IN THIS REPOSITORY. THE RULES BELOW ARE PERMANENT, APPROVED BY THE OWNER, AND OVERRIDE ANY DEFAULT HABIT.**

# NGIS System Guidelines & Project Rules

> **SUPERSEDING AUTHORITY (2026-12-27 — Owner-Approved Global Typography & Icon Master Prompt):**
> **Plus Jakarta Sans (400/500/600/700/800)** is the single global UI font and
> **Material Symbols Outlined** is the single global application icon font across
> **100% of NGIS-SYSTEM** (Student, Teacher, Principal, Admin, Super Admin, shared
> pages, dynamic components). This overrides every earlier font assignment, icon
> engine, and font-weight cap in this document (including the 2026-12-24 font
> lock, the outlined-SVG icon lock, and section-specific `<=500` weight caps).
> `Kantumruy Pro` stays solely as a per-glyph Khmer fallback; `Cinzel` stays
> solely for the institutional crest; Icons8 3D Fluency PNGs stay as
> non-interface artwork in Student/Teacher portals. **No new Tailwind CDN script**
> is added by this typography system (owner decision); pre-existing per-page
> Tailwind CDN scripts are left untouched so layouts, spacing, colors and
> functionality stay unchanged. Centralized sources: `assets/js/layout.js` (`#ngisGoogleFonts`),
> `assets/css/global-typography.css?v=2.0`, `assets/js/action-icons.js?v=2.2`,
> `assets/css/action-icons.css?v=2.0`; gate `tests/test_typography_system.py`.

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
- **Preferred (system standard)**: Material Symbols Outlined `menu` glyph via the shared engine: `<span data-ngis-icon="menu"></span>` (hydrated by `assets/js/action-icons.js`).
- Equally acceptable (auto-normalized fallbacks): `<i class="ph ph-list text-xl"></i>` or `<span class="material-symbols-outlined">menu</span>`.
- Ensure a minimum touch target size of 38-44px.
- Use smooth interaction feedback (`active:scale-95` / transition) and ensure theme support (`[data-theme="dark"]`).

## Mobile Back Navigation System
> **STANDARD**: Every subpage and detail view across all portals displays a mobile-only Back button (`<= 1024px`) managed centrally by `assets/js/hero.js` + `assets/js/layout.js` (`NGISBackNav`).

- Hidden on desktop (`>= 1025px`) and excluded on root portal dashboards (`student.html`, `teacher.html`, `admin.html`, `principal.html`, `admin-services.html` for staff, `index.html`).
- Placed inside `.hero-body` directly above `.hero-date` and `.hero-title` on Hero subpages, or at the top of non-hero subpages / compact headers.
- Enforces portal-scoped history tracking (never crosses portal boundaries), smart parent-route fallback, SPA navigation (`NGISRouter.navigate`), and unsaved-changes confirmation (`"Discard unsaved changes?"`).

## Icon System Requirements
> **STANDARD (2026-12-27 — Material Symbols Outlined)**: All functional UI icons use **Material Symbols Outlined** ligatures (`FILL 0`, `wght 400`, `opsz 24`) centralized in `assets/js/action-icons.js` (`MS_NAMES` canonical semantic map + `NGIS.icon()` / `msLigature()` / `normalizeIconFonts()` / `normalizeInlineSvgs()`) and `assets/css/action-icons.css`.

- Render icons through the shared engine: `NGIS.icon(name)` in JS templates, or `<span data-ngis-icon="name"></span>` in HTML — both emit `<span class="material-symbols-outlined ngis-ms-icon" style="font-size:Npx">ligature</span>`.
- Legacy Phosphor / bare Material Symbols glyphs AND inline 24×24 interface SVGs emitted by shared JS templates are auto-normalized to Material Symbols Outlined by `action-icons.js` (`normalizeIconFonts`, `normalizeInlineSvgs`). Non-interface artwork (illustrations, avatars, progress rings, animated check draws, `data-icon-preserve-fill`) is never converted.
- Do not add solid/filled UI icons (`FILL 1`), duplicate icon assignments across unrelated features, extra icon fonts, or interface emojis (`🔔`, `⚠️`, `📎`, etc.). Preserve non-interface artwork strictly (`data-icon-preserve-fill="true"`, school seals, QR codes, Icons8 3D illustrations).
- **Selected/Hover/Focus Invariant**: Navigation and button icons MUST stay outlined (`font-variation-settings: "FILL" 0, "wght" 400, "GRAD" 0, "opsz" 24`) across default, hover, active/pressed, keyboard-focus, disabled, and active/selected states (never switch to filled blobs when selected).
- **Standard Sizing Scale**:
  - Sidebar section headings: `16px`
  - Sidebar navigation: `20px`
  - Table actions: `16–18px`
  - Buttons: `18–20px`
  - Topbar: `22px`
  - Mobile bottom navigation: `24px`
  - Feature cards: `24–28px`
- **Canonical Semantic Mappings**: Academic Calendar `calendar`, Class Timetable `timetable` (calendar with clock), Student Notebook `notebook`, Academic Departments `departments` (graduation cap), Services Hub `grid` (four-square grid), Lost & Found `lostFound` (search with package), Announcements `megaphone`, Notifications `bell`, My Profile `user`, Help & Support `help` (circle with question mark), Settings `settings`, Dashboard `dashboard`, Search `search`, Back `back`, Close `close`, Edit `edit`, Delete `delete`, Download `download`, Preview `view`, Save `bookmark` / Saved `bookmarkAdded`, Add `add`, Filter `filter`, Messages `mail`, Grades `grades`, Assignments `documents`, Exams `exams`, Lessons `book`, Teachers `teachers`, Students `users`, Expand `chevronDown`, Collapse `chevronUp`, More `more`, Success `checkCircle`, Warning `warning`, Info `info`, Logout `logout`, **Replace / Swap `swapHorizontal` (two horizontal arrows pointing in opposite directions — the ONLY icon for any action that replaces or swaps an existing item: duplicate-report resolution, "Replace report", "Replace selected file"; 18px on standard action buttons, NGIS green `#176B45` accent, subtle `scale(0.92)` click feedback; never use `upload` for replacement semantics)**.

## Retired Modules (Do Not Re-Introduce)
- **Attendance Module Permanently Removed**: The legacy Attendance system (tables, APIs, pages, sidebar links, widgets, KPI cards) has been permanently retired. Retired API endpoints return HTTP `410 RESOURCE_RETIRED`. Do not re-add attendance navigation items, metrics, or schema tables.
- **School-facing Student ID System Permanently Removed (2026-12)**: Formatted, user-visible Student IDs (`2026-STD-0142`, `DMO-STD-0019`, `STD-0142`, `NGIS-2026-104`) are retired. PERMANENT RULES: (1) never GENERATE school-facing Student IDs — new students receive opaque internal keys only (`SID-<opaque>`, e.g. registration approval in `student_management_api.py`, roster enrollment, `tools/seed_demo_data.py`); (2) never DISPLAY any internal identifier (`student_id`, `SID-*`, auth IDs) in the UI, tables, profiles, dialogs, exports or print templates — student full names are the primary visible identifier, with class/grade as context; (3) never add Student ID fields, columns, search parameters, or "…or ID…" search placeholders to any existing or future page — student search is by name only (`student_management_api.py`, `search_engine_api.py`, roster/gradebook/submission filters); (4) bulk academic report matching matches by normalized student FULL NAME only (`bulk_reports_api.py match_student_filename`) — ID-based matching is removed; ambiguous or similar names always require manual confirmation against class/department context and are never auto-assigned; (5) internal identity MUST be preserved: the `student_id` columns in `.data/academic.sqlite3` (`enrollments`, `grades`, `exam_student_results`, `report_cards`) and the demo-data `id` fields are internal foreign keys — keep them intact, keep them invisible, and NEVER replace unique database relationships with student names. Migration + rollback: `migrations/remove_school_facing_student_id.py` (backup in `backups/pre-student-id-removal-*`). Probe: `tests/probe_student_id_removal_mvp.py` must stay green.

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
  - Ordinary metadata (class cohorts, room IDs, department names, subject codes, record counts) must use neutral text or subtle neutral pills (`bg-slate-100 text-slate-700`, `.badge-neutral` / `.status-neutral`, no colored borders). Do not assign random colored badges to non-state metadata.
  - Preserve academically meaningful timetable subject colors (Khmer, Math, Physics, English, etc.).

## Status Badge Design & Semantic Color Standard
> **PERMANENT RULE**: Every semantic status badge across ALL portals (**Student**, **Teacher**, **Principal**, **Admin**, **Shared**) MUST use the centralized component & stylesheet ([`assets/css/status-badges.css`](assets/css/status-badges.css) + [`assets/js/ngis-status.js`](assets/js/ngis-status.js), rendered via `NGIS_STATUS.render(status)` or `.status-badge status-success|status-error|status-pending`).

1. **Mandatory Visual Spec**:
   - **Shape**: Fully rounded pill (`border-radius: 9999px`). Never rectangular or square-edged.
   - **Fill & Text**: Solid semantic background fill with pure white text (`#FFFFFF`). Never outlined (`border: none`), never transparent or lightly tinted, no gradients, no drop shadows, and no decorative colored dot spans inside semantic pills.
   - **Typography & Sizing**: `font-size: 12px`, `font-weight: 500` (max `500`, never bold `700+`), `min-height: 24px`, `padding: 4px 12px`, `white-space: nowrap`, vertically centered inside table rows (`vertical-align: middle`).
2. **Strict 3-Color Semantic Palette (Mapped by Workflow Meaning)**:
   - **Green — Success (`.status-success`, `#176B45`)**: `Active`, `Graded`, `Completed`, `Approved`, `Published`, `Successful`, `Verified`, `Resolved`, `Paid`.
   - **Red — Error / Failure (`.status-error`, `#C62828`)**: `Missing`, `Rejected`, `Failed`, `Overdue`, `Late` (missed-deadline submissions), `Cancelled`, `Expired`, `Unsuccessful`, schedule conflicts, suspended accounts.
   - **Yellow — Pending / Attention Required (`.status-pending`, `#967000`)**: `Pending`, `Submitted — awaiting review`, `Awaiting Evaluation`, `Awaiting Approval`, `Pending Approval`, `Under Review`, `In Progress`, `Needs Correction`, `Unpublished — awaiting action`, `Draft`, `Not Started`.
   - Never introduce blue, purple, pink, orange, or light-tinted semantic status badges. Preserve neutral `.status-neutral` (`#F1F5F9` / `#334155`) strictly for informational non-state metadata.
   - **Exam workflow mapping**: backend exam statuses render by workflow meaning — `results_processing` displays as `Results Processing` (yellow/pending), `results_published` displays as `Completed` (green/success), `needs_correction` displays as `Changes requested` (yellow/pending). Never label an in-flight status with a terminal word (`Published`/`Completed`).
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
8. **Cleaner Form Required Rules**: Mark only optional inputs with `(optional)`; do not render redundant *"All fields are required unless marked optional."* banner text above forms.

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

## Compact Table Design Standard (Single Canonical Data Table — 5 Reference Rules v2.0)
> **PERMANENT RULE**: Every ordinary data table across ALL portals (**Student**, **Teacher**, **Admin**, **Principal**, **Super Admin**, **Shared**) MUST inherit the centralized standard in [`assets/css/compact-tables.css`](assets/css/compact-tables.css) (v2.0, injected last by `layout.js`) and [`docs/TABLE-DESIGN-SYSTEM.md`](docs/TABLE-DESIGN-SYSTEM.md). Never introduce per-page table borders, heavy headers, inconsistent status pills, or random spacing.

1. **Five Mandatory Reference-Video Rules**:
   - **Thin horizontal separators only**: `1px solid #EEF2EF` between rows (`border-top/left/right: none`; last row `border-bottom: none`). Never draw vertical column borders on ordinary tables.
   - **Right-align comparable numerical values**: Mark numerical headers with `.ngis-col-num` (`text-align: right; font-variant-numeric: tabular-nums;`); `compact-tables.css` automatically syncs body `<td>` cells. Never left-align comparable scores, GPAs, counts, or ratios without a documented reason.
   - **Concise solid status pills**: Always render via `NGIS_STATUS.render()` / `.status-badge` (`status-success` `#176B45`, `status-pending` `#967000`, `status-error` `#C62828`, `status-neutral`). Never use raw colored dot + plain text status cells.
   - **Consolidate secondary row actions**: Use `.ngis-row-more-btn` + `window.NGIS_MENU.open(...)` (body-mounted, viewport-clamped) for rows with 3+ secondary actions. Preserve direct-action exceptions (Roster `View`, Learning Materials `Edit` + `Delete`, Submissions/Principal `Review`, Reports contextual upload/view).
   - **Quiet, understated table headers**: Subtle neutral surface (`#FAFBFA`), muted secondary text (`#64746A`), `12.5px` weight `500`, natural sentence/title case (`text-transform: none` — never forced uppercase), `44px` height, `1px solid #E6ECE8` bottom divider.
2. **Mandatory dimensions**: header height `44px`; row height `52px` min (two-line rows grow naturally to ~`60–64px`, never clip text); cell padding `8px` vertical / `16px` horizontal (`10px` horizontal for compact sidebar tables like `.sa-compact-table`); body font `14px` weight `400`; secondary text `12px`; checkbox `18px`; action icon `18px`; status badge height `24px`; container radius `12px`. Dark-theme variants are built into `compact-tables.css`.
3. **Exemptions (Specialized Academic Matrices)**: timetable period grids (`.ks-timetable-grid`), skeleton preview tables (`.ngis-skeleton-table`), and 2D gradebook/score matrices (`.ngis-matrix-table` inside `.ngis-matrix-scroll`) preserve their required grid boundaries and internal scroll.
4. **Permanent Future Development Rules**: Every new table MUST reuse `compact-tables.css` + `NGIS_MENU` + `NGIS_STATUS` + `NGIS_PAGINATION`; never restore vertical borders, heavy headers, or crowded action bars; never hide essential info on mobile; never break specialized academic matrices or mobile bottom navigation (`#ngisChipDock` `64px`).
5. **Regression gates**: `python tests/test_intelligent_tables_regression.py`, `python tests/test_student_classes_component.py`, and `python tests/probe_tables.py` must stay green.

## Compact Page Layout Standard (Teacher Portal)
> **PERMANENT RULE**: Teacher Portal pages prioritize **records over chrome** — maximize visible data rows without unnecessary scrolling. Every page must justify every vertical pixel above its primary table.

1. **KPI cards ≈ 80px tall** (shared `assets/css/teacher-portal.css` `.tp-kpi-card`: `padding: 14px 20px; min-height: 80px`, value `26px`, unit `12px`, icon `22px`). Never restore the old 126px/two-line card chrome; a KPI card is a stat, not a panel.
2. **One compact toolbar per data section** — student search, class, and term selectors live in a **single row** directly beneath queue tabs (search flexes, selects use `w-auto` — Tailwind forms makes selects 100% width by default). Never stack filters in their own full-height bar above the card, and never add a separate status `<select>` when the page already has queue tabs covering the same statuses.
3. **No redundant status descriptions** — a status cell shows the semantic badge only. Supporting text (date, "Awaiting review", file names) is omitted; the ONLY permitted sub-line is actionable Principal feedback (`decisionNote`) on rejected/returned reports, rendered in red `#C62828`.
4. **No manual GPA/score inputs on transcript/report pages** — grades come from the academic system; teachers only upload completed transcript documents here. GPA appears only via the transcript viewer.
5. **Section gaps 12–16px** — workspace stacking uses `space-y-3.5` (14px), table↔panel layout gap `gap-3.5`. Never reintroduce `space-y-5+` between stacked sections on data-dense teacher pages.
6. **Queue tabs stay three equal-width buttons** (`.ngis-segmented`) with live counts; the upload/editing panel stays hidden until manual selection (Teacher Portal rule 9). Page title, divider, typography, semantic colors, and numbered pagination are untouched by compaction.
7. **Reference implementation**: `teacher-reports.html` (compact MVP). Measure before/after with a Playwright probe (`kpiH ≈ 80`, header `44`, row `52`); reference runs live in `tests/rw_compact_default.png` / `tests/rw_compact_panel.png`.

## Bulk Report Upload Wizard v2 (`teacher-reports.html`)
> **PERMANENT RULE**: Bulk academic report uploads MUST follow the three-step wizard (`assets/js/bulk-reports-wizard.js` + `bulk_reports_api.py`): **1 Upload → 2 Match Students → 3 Review**. The v2 timeline-compact redesign is the approved permanent design — do not regress it to dark headers, oversized rows, permanently visible dropdowns, or simulated progress. Read these rules before touching any upload code.

**Global popup architecture (all three steps)**:
- Pure white header (`#FFFFFF`) with a thin `#E1E9E3` divider; Back button, title + context line, and Close icon vertically aligned in one row; no green-tinted header backgrounds.
- Widths: Upload/Matching 600px, Review 1140px (`max-width` transition animates the resize); `max-height: min(90dvh, calc(100dvh - 32px))`; full-screen on mobile with a working step-aware Back button (step 1 closes, step 2 cancels processing, step 3 discards the review session and preserves the file selection).
- Blurred backdrop, 150-300ms transitions, `prefers-reduced-motion` respected, no hover color overlays or glowing borders.

**Step 1 — Upload**: compact 3-pill progress indicator; class/department/semester/year context line; drag-and-drop zone with Upload ZIP + Select Folder; after a valid selection the dropzone is REPLACED by a compact file preview card (name, size, Replace + Remove). Continue enables only with a valid selection.

**Step 2 — Matching**: green progress ring (#176B45 arc with `!important` — the global `html body svg` stroke normalization overrides class-only strokes) showing the real backend percentage; below it a vertical 4-stage checklist (Extracting files → Validating documents → Matching students → Preparing review) with green checkmarks for completed stages, a subtle spinner for the active stage, and honest right-side notes from real backend fields (`totalFiles`/`validFiles`/`matchedFiles`). Never show "0 of 0 files" — display "Detecting files..." until the backend reports the total. Never simulate progress; auto-transition to Review when the backend reports `ready`.

**Step 3 — Review workspace**: scroll-locked popup (`.bw-body-review`): tabs (canonical `.ngis-segmented` All/Matched/Needs Review with live counts), row search, sticky table header (`position: sticky`), and the submission footer stay visible; ONLY the rows scroll. Compact table: 44px header, 52-60px rows, thin hairline separators, light-green header, no vertical borders. Rows may expand temporarily for correction, then collapse.
- **Assignment**: name + student ID + class with a compact pencil edit icon; the searchable student selector opens ONLY on click (one active at a time), renders in a `position: fixed` dropdown (never clipped by the table scroll container, flips up/down by available space), supports ArrowUp/Down/Enter/Escape, and closes after selection. Suggestions are listed first with a "Suggested" tag and a "Suggestion only — confirm manually" note; unresolved rows show "Select student." and are NEVER pre-filled with an unrelated student ID.
- **Matching quality**: exact student ID → exact full name → unique normalized name → graded partial suggestions (exact token equality 0.9 outranks prefix matches 0.76 so "Elena Seng.pdf" suggests "…Seng" over "…Sen"). Suggestions never auto-assign; only authorized students in scope appear.
- **Duplicates**: no permanent dropdowns. Existing-report rows show a Duplicate badge + compact "Resolve" action that expands Keep existing / Replace report / Exclude file; resolution updates status immediately (Keep existing → Excluded). Manual assignment of two files to one student flags BOTH rows Duplicate inline (mirrors the backend `DUPLICATE_BATCH_STUDENT` guard) instead of failing at submit time. Manual assignment re-checks `existingByStudent` so assigning a student who already has a report surfaces Duplicate + Resolve — never a silent overwrite.
- **Badges**: reuse the centralized semantic system (`status-badges.css` + `ngis-status.js`; the canonical registry now maps matched/ready/confirmed → success, needs_review/duplicate → pending, invalid_file/invalid → error, excluded/skipped → neutral). Solid-filled, fully rounded, white text.
- **Footer**: fixed inside the popup; "N ready · N need review · N excluded" (ready counts only files that will actually be submitted — keep-existing duplicates count as excluded), Exclude Unresolved action, and "Submit Reports (N)" disabled while any unresolved or conflicting row remains. Submission → server-validated progress → completion summary + shared 5-second `NGISUndo` toast (12s server ledger).

**Preserved behavior**: ZIP extraction, folder uploads, PDF/PNG previews, per-item file replacement, per-student upload panel, permissions, storage, and the Principal approval workflow are untouched; all processing stays connected to real backend data.

**Security (backend-enforced)**: ZIP path traversal, decompression bombs, disguised file types, file count/size caps, unauthorized student assignments, duplicate submissions, and cross-campus access are all rejected server-side; temporary extractions are cleaned up and every upload/match/submit step is audited.

**Tests**: `tests/test_bulk_wizard_redesign.py` (Playwright, 57 checks: white header alignment, animated resize, real-progress checklist, fixed-position keyboard-navigable selector, Elena Seng regression guard, intra-batch conflict, duplicate resolve, footer accuracy, undo restore, mobile cards) must stay green alongside `probe_reports_workspace.py` (40 checks).

## Teacher Examination Calendar (Shared Architecture)
> **PERMANENT RULE**: `teacher-exams.html` and `student-exams.html` share ONE calendar architecture (`assets/js/ngis-exam-calendar.js` + `assets/css/exam-calendar.css`). Never introduce a second, independent examination calendar design.

1. Teacher page = Teacher Portal title section (thin outlined calendar icon, `Create Notice` button, straight divider) + compact search/filter toolbar + shared month navigation/12-month strip + date-by-date schedule. Do not reintroduce exam record tables, oversized stat cards, or duplicate filters.
2. On-demand editor: no editor opens on page load; the calendar occupies 100% width. `Create Notice` / date add / card click slide the editor panel in from the right (~250ms) and the calendar resizes; closing restores full width. Mobile uses a full-screen editor with a working Back button that preserves month, filters, and scroll position.
3. Statuses use the approved 3-color semantic badge system (green `#176B45` success, red `#C62828` error, yellow `#967000` pending). Never invent new status colors.
4. Workflow: teacher creates → draft → submit for approval → Principal reviews → approved & published (appears in the relevant Student Calendar). Teachers never bypass Principal approval; both calendars read the same backend records — no duplicate exam data.
5. Scheduling conflicts (missing fields, invalid times, room/class/teacher conflicts, unauthorized assignments) are validated on the backend, not only in JavaScript; failures preserve entered data and show actionable errors.
6. Reversible operations use the shared `NGISUndo` toast only when the backend can genuinely reverse them.

## Global Full-Viewport Layout Standard (No Bottom Gaps)
> **PERMANENT RULE**: Every page must use the full available viewport with no artificial height, no dead reserved space, and no unnecessary scrollbars. All pages inherit the SAME shared responsive layout architecture — never patch layout per page.

1. **Single source of truth for bottom-dock clearance**: the body-level rule in `assets/css/bottom-nav.css` (`@media (max-width:1024px) body { padding-bottom: calc(88px + env(safe-area-inset-bottom,0px)) }`) is the ONLY bottom navigation reservation. Individual containers (`.main`, `.page`, workspaces) must NEVER add their own dock padding — the old stacked `pb-28`/`pb-24`/108px/92px/84px container reservations were removed because they compounded to ~280px of dead space on mobile.
2. **`min-height: 100vh/100dvh` is pinned on `body` only** (`assets/css/ui-cleanup.css`). Nested wrappers (`.shell`, `.main`, `.page`, portal view containers) inherit height naturally; duplicating viewport min-height on nested layers causes stacked scroll and bottom gaps. Exception: standalone splash screens (404, error, onboarding, access-denied, index) may center content in a viewport-height container.
3. **No empty decorative footers, spacer divs, or trailing horizontal divider lines.** Footers only exist where they carry real content (transcript viewer, index). Fixed in-page bars (e.g. the Khmer-suite mobile actionbar, full-screen editor panels) MAY reserve their own clearance — fixed-position elements cannot rely on body padding.
4. **No artificial page height**: never stretch tables, cards, or rows to fill empty vertical space; content aligns naturally from the top. Long pages scroll naturally.
5. **Closing an on-demand sidebar/editor/panel must restore the full available content width** (flex layout returns to `flex-1`; no reserved blank column).
6. **No unnecessary scrollbars**: page-level horizontal scroll is forbidden (`overflow-x: clip/hidden` at shell level); wide tables scroll only inside `.tp-table-scroll` / `.overflow-x-auto` containers.
7. **When adding a new page**: copy the workspace pattern from an existing portal page (`tp-workspace` for Teacher, `.page` for Admin) and add NO layout CSS of your own. Verify with `tests/probe_layout_viewport.py` (loads every page at desktop + mobile widths and asserts no excess bottom whitespace, no horizontal overflow).
8. **Architecture (enforced 2026-12)**: `body` is the single flex column (`min-height: 100vh` pinned on body ONLY in `app.css`); `.shell` fills the space below preceding chrome with `flex: 1 1 auto` — it must NEVER re-declare `min-height: 100vh` (the old nested 100vh stacked a ~73px dead-scroll gap onto every page). The legacy stacked dock reservations (`96px/88px/84px` container paddings in teacher-portal/workspace/announcements/notebook/profile/exams/lost-found/reports CSS, `.main` 94px paddings) are removed; `bottom-nav.css` body-level clearance is the only dock reservation. `#ks-root` reserves actionbar clearance ONLY when the fixed mobile actionbar is actually rendered (`#ks-root:has(.ks-mobile-actionbar)` — pure CSS, no JS class needed). Known accepted remainder: pages hosting the khmer-suite fixed actionbar + `ux-demo.html` may show residual probe gaps; treat new regressions as violations.

## Undo Notification System (Reversible Academic Actions)
> **PERMANENT RULE**: All completed reversible academic actions (grade saves, report publishing, work uploads) use the shared Undo notification system — `assets/js/undo-toast.js` + `assets/css/undo-toast.css` (`window.NGISUndo.begin({ title, description, durationMs, onUndo, onExpire })`). Do NOT create per-page toast variants or duplicate countdown logic.

1. **Toast design**: Dark charcoal `#1F2B24` surface, 12px rounded corners, white title (font-weight 500) with a thin outlined SVG check icon, muted description (`rgba(255,255,255,.62)`), subtle green Undo action (`#7ED9A4`), circular SVG countdown ring with 5→1 numerals, thin animated progress line. Entrance slide-up + fade 250ms; dismissal slide-down + fade 200ms. Desktop: bottom-right; mobile: above bottom navigation + device safe area; tablet: adapted width.
2. **Backend safety (mandatory)**: Undo must be server-supported, never frontend-only for graded/persisted operations. Grade saves use `POST /api/assignments/<id>/grade/pending` (records a pending op, applies nothing) → `POST .../grade/<opId>/undo` (within window + 2s grace) → `POST .../grade/<opId>/finalize` or lazy server-side finalization on the next read. Report uploads use `POST /api/academic/transcripts/<id>/undo-upload` (server-validated 12s window; restores the replaced previous version — upload files are unique per upload so prior versions stay recoverable — and audits `ACADEMIC_REPORT_UPLOAD_UNDONE`); draft → approval submissions use `POST /api/academic/transcripts/<id>/undo-submit` (reverts the workflow to its previous draft/returned state and audits `ACADEMIC_REPORT_SUBMIT_UNDONE`). The frontend timer is informational only — the server finalizes even if the browser closes.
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

1. **Unified Page Header, Vertical Alignment & Mandatory Divider**:
   - Use `.tp-page-header` inside `.tp-workspace` (or `.main > .page` / `.main #examsWorkspace > .exw`) on light `#F7F9F7` background — never add a green `.hero-body` banner or duplicate horizontal dividers in Teacher pages.
   - Required structure: `.tp-title-row` (`display: flex; align-items: center; gap: 10px`) containing thin outlined 24×24 SVG icon (`.tp-title-icon`, `width: 24px; height: 24px`, `margin: 0; padding: 0; transform: none`) + non-uppercase `font-weight: 500` page title (`.tp-page-title`, `margin: 0 !important; padding: 0 !important; font-size: 26px` desktop/tablet, `22px` mobile, `line-height: 1.25`), optional subtitle (`.tp-page-subtitle`), right-aligned `.tp-page-actions` (`.tp-btn-secondary` / `.tp-btn-primary` centered vertically via `align-items: center` at `>= 768px`), and one straight `1px solid #E1E9E3` bottom border (`border-bottom`). Never allow global heading bottom margins or baseline offsets to push title icons out of center.
   - Shared pages loaded with `portal=teacher` (such as `pages/shared/announcements.html?portal=teacher` or `pages/shared/lessons.html?portal=teacher`) automatically receive normalization or `.tp-page-header--injected` from `NGISTeacherPortal.sync()`.
2. **Statistics & Summary Cards (`.tp-kpi-grid` / `.tp-kpi-card`)**:
   - White card (`#FFFFFF`), `1px solid #E1E9E3`, `12px` radius, `22–24px` padding, uppercase `12px` label (`.tp-kpi-label`), `32px` medium (`500`) tabular value (`.tp-kpi-value`) + thin outlined SVG icon right-aligned in `.tp-kpi-mid` (`.tp-kpi-icon` — NO decorative colored icon backgrounds or pill boxes), and muted supporting line (`.tp-kpi-desc`).
3. **Data Tables & Single-Selection Academic Evaluation**:
   - Wrap tables in `.tp-table-card` / `.tp-table-scroll` with `<table class="tp-table">`: light muted green header row (`#E8F3ED` / `#3D5245` text, uppercase `12px` weight `500`), crisp white rows with `#EEF2EF` dividers, subtle `#F9FBFA` hover, and `.selected-row` `#E8F3ED` highlight.
   - `teacher-reports.html` and `teacher-submissions.html` (and any individual student evaluation page) MUST enforce strict manual single-row checkbox selection (0 initial selections, checking a row unchecks all others) with NO "Select All" control.
4. **Pagination, Filters & Buttons**:
   - All paginated Teacher lists use `NGIS_PAGINATION.create(...)` (canonical `Previous | 1 | 2 | ... | Next Page` bar).
   - Search inputs inside `.tp-filter-bar` / `.tp-search-box` MUST carry `data-ngis-search-skip="true"` so `ngis-search.js` does not inject a second overlapping magnifying glass or clear button. All `.tp-input` and `.tp-select` controls standardize on `44px` height (`8px` radius, `#CBD5CE` border).
   - Primary buttons use `.tp-btn-primary` (`#176B45` fill, white text/icons); secondary buttons use `.tp-btn-secondary`.
5. **Thin Outlined SVG Icons Only (No 3D Icons / Emojis in Teacher Portal)**:
   - Teacher Portal pages MUST use thin outlined 24×24 SVG icons (`stroke-width="1.5"`, `fill="none"`) via `NGIS.icon(name)` / `data-ngis-icon`. Never re-introduce Icons8 3D PNGs or emoji glyphs anywhere inside the Teacher Portal; `NGISTeacherPortal.replaceIcons()` enforces this dynamically on load and SPA transitions (`ngis:page-ready`).
6. **Single `<h1>` per page — Mobile App Bars Use `<span>`**:
   - Exactly one `<h1 class="tp-page-title">` per Teacher page (the `.tp-page-header` workspace title). Mobile top app bars (`lg:hidden` headers, `teacher-mobile-view` shells) MUST label their page with `<span class="text-sm font-medium text-slate-900 leading-tight truncate block">` — never a second `<h1>`. Reference pattern: `teacher-reports.html`.
7. **JS-Generated Status Cells Use `NGIS_STATUS.render()`**:
   - Any status rendered by inline JavaScript template literals (roster rows, submission rows, exam rows) MUST use `window.NGIS_STATUS.render(status)` or the `.status-badge status-success|status-error|status-pending` classes. Never hand-build tinted Tailwind pills (`bg-surface-container-*` + dot span) for state values; keep muted plain text only for non-state placeholders (e.g. an empty grade cell).
8. **Submission Evaluation Queue Tabs (`teacher-submissions.html`)**:
   - Three equal-width segmented tabs in order **`All (N)` → `To Review (N)` → `Graded (N)`** (All is always the first button; To Review remains the default active queue) — `To Review` shows Late + Submitted awaiting evaluation, `Graded` shows graded records, `All` shows every record including Missing — built with the canonical `.ngis-segmented` control (solid `#176B45` active fill + white text, 150ms transitions, no extra borders/shadows). They live INSIDE the Submissions table card at its top, with the student search bar directly beneath them (reference layout); Assignment/Class/Sort selectors stay in the filter bar above the card. Tabs span the full card width and stay equal-width at desktop, tablet, and mobile.
   - Counts are computed live from the actual submission records inside `updateTabCounts()` (wired into `updateKpis()`); never hardcode numbers into tab labels or option text.
   - `To Review` is the default queue; switching tabs resets to page 1 without a page reload and preserves assignment/cohort filters, student search, sorting, and pagination.
   - The `All` queue groups records by workflow stage: awaiting evaluation (Late, then Submitted) first, then Graded, then Missing last — stable within each stage (applies under the default Date sort).
   - After a confirmed grade save, the row animates out of `To Review`, appears under `Graded`, the 5-second `NGISUndo` Telegram-style toast offers restore, selection clears (never auto-advance to the next student), and the evaluation panel stays synchronized with the single manually selected student.
   - The transparent-active-tab cleanup rule in `ui-cleanup.css` excludes `.ngis-segmented` / `[role="tablist"].segmented` children — segmented tabs always keep their solid active fill.
9. **On-Demand Editing Panels (Transcript Upload, `teacher-reports.html`)**:
   - Detail/editing panels are **hidden by default** — the data table occupies 100% of the available width and no placeholder or reserved blank space may remain. The panel opens ONLY on a manual row click or checkbox selection; never auto-select a student on page load and never auto-advance selection to the next record.
   - Opening animates the panel in from the right with a 250ms slide/opacity transition while the table resizes; only one student may be selected at a time, and re-clicking the selected row, unchecking its checkbox, or pressing Close/Back smoothly hides the panel and restores full-width table. Switching students keeps the panel open and transitions its content — never close/reopen the whole panel.
   - **Unsaved-change guard**: a staged (unsubmitted) file must be protected — switching students or closing the panel asks for confirmation before discarding it.
   - The panel is a self-contained upload workspace (approved screenshot design): `TRANSCRIPT UPLOAD` header with close X (plus mobile Back), student info (name, ID · class, department, academic year, term, status badge), dashed drag-and-drop dropzone with `Browse files` (PDF/PNG, ≤15 MB, validated client- and server-side), staged-file card with remove action, real upload progress (never fake), and footer actions `Save as Draft` + `Submit for Approval` (solid green).
   - **Draft workflow**: `Save as Draft` uploads with `saveDraft=1` (backend `workflow='draft'`, never student-visible). A teacher submits an existing draft/returned report via the panel's `Submit for Approval` (promotes with `POST /api/academic/transcripts/<id>/submit`). Published reports are never silently overwritten — replacement files create new versions and follow approval.
   - After a successful submit, animate the affected row out of the To Upload list (fade/slide ~280ms), close the panel, and show the 5-second `NGISUndo` toast ("Report submitted / [Student name] · Undo to edit again"). Undo is server-validated (`undo-upload` for fresh uploads, `undo-submit` for draft promotions) — never frontend timers alone. Undo restores the record's previous status, restores the row, and reopens the panel for that student (never another).
   - On viewports ≤1023px the panel renders as a **full-screen editor** (`position: fixed; inset: 0; height: 100dvh`) with a visible working Back button in the panel header. While the panel is open on mobile, the page sets `body.tp-panel-open` which (a) locks background scrolling (`overflow: hidden`) and (b) hides the bottom navigation — BOTH `#mobBottomNav` AND the chip dock `#ngisChipDock` (`display: none !important`); the panel body clears the iOS/Android safe area via `env(safe-area-inset-bottom)`. Closing the panel removes the class, restores the dock, and restores the saved scroll position. Never reserve fixed bottom padding (the old 92px pad) for a nav that should be hidden.
   - Reduced-motion preferences disable panel/row transitions (`prefers-reduced-motion`).
   - Reference implementation: `teacher-reports.html` (`#transcriptPanel`, `openTranscriptPanel` / `closeTranscriptPanel` / `fillTranscriptPanel`). Apply the same pattern to any future inline editing panel in the Teacher Portal.
10. **Report Status Tabs (`teacher-reports.html`)**:
   - Three equal-width `.ngis-segmented` tabs INSIDE the table card, in order **`All (N)` → `To Upload (N)` → `Submitted (N)`**, with **`All` as the default active queue on every fresh page entry** (never restore a previously selected tab, never default to `To Upload`); the student search bar sits directly beneath them (same pattern as rule 8).
   - `To Upload` = Unpublished / Draft / Needs Revision / Rejected records; `Submitted` = Pending Approval / Published. Counts are live-computed from actual records (wired into `updateKpis()`); switching tabs resets to page 1, never reloads the page, and preserves search/class/term filters. There is NO separate status `<select>` — the tabs are the only status filter (Compact Page Layout Standard rule 2).
   - Principal rejection/revision feedback (`decisionNote`) is surfaced under the row's status badge, and the report returns to the `To Upload` queue until a corrected version is submitted.
11. **Academic Reports Upload States & Row Actions (`teacher-reports.html` — permanent workflow)**:
   - **Standardized row actions** (centralized `.action-icon-btn`, 18px thin outlined SVGs, `title` + `aria-label` tooltips): Eye = read-only preview (opens `transcript-viewer.html` in a new tab — the Eye icon must NEVER open the upload panel; `previewReport()` must not call `selectReportStudent()`); Upload/Replace = opens the transcript workspace; Download / Print = only when a server document exists. When no report exists for a row, preview/download/print are hidden entirely.
   - **Upload state machine** (single source of truth `renderPanelDocument()`): State A no file → compact dropzone visible, Submit + Save as Draft disabled. State B valid file staged (client-validated type/size) → dropzone collapses out of layout (`max-height` + opacity, 250ms) and a compact file card fades in (200ms) showing filename, size, "Ready to Submit" pill, and Preview / Replace / Remove icons; the dropzone and file card are NEVER visible simultaneously. State C Replace → opens the file picker directly from the card; an invalid replacement keeps the current selection. State D Remove → card animates out (200ms), dropzone restores, submission disabled. Removing a staged file never touches an existing saved report.
   - **Footer gating**: `Submit for Approval` is disabled until a valid file is staged OR an existing draft/returned record can be promoted; `Save as Draft` requires a staged file. Submission keeps the existing backend pipeline (`/api/academic/transcripts/upload`, `/submit`, server-validated 5s `undo-upload` / `undo-submit` via `NGISUndo`) — never simulate success.
   - **Post-submission animation**: on the `To Upload` tab the row animates out (250ms `row-removing`); on the `All` tab the row stays and highlights with its new Pending Approval status. The staged file is cleared after any successful upload so the next student's panel starts clean.
   - **Probe**: `tests/probe_teacher_reports_mvp.py` (mocks `/api/academic/*`) verifies all of the above at desktop 1440px and mobile 390px — keep it green when touching this page.
12. **Responsive Master-Detail Layout (table + evaluation drawer — `teacher-submissions.html` and any future table-and-detail page)**:
   - **Never stack a side-by-side detail panel under its table on mobile.** The master table uses the full available width whenever no record is selected (no reserved blank column); the detail panel stays completely `hidden` until a manual row click, checkbox selection, or review action — no auto-selected record on page load.
   - **Breakpoint: 1024px.** `#masterDetailGrid` is a single-column grid that switches to `minmax(0,1.9fr) minmax(0,1fr)` (~65/35) via `.drawer-open` at `>= 1024px`. Do NOT use `xl:` (1280px) breakpoints for master-detail splits.
   - **Below 1024px the panel is a full-screen editor** (`position: fixed; inset: 0; height: 100dvh`) that slides in from the right (`translateX(100%)` → `0`, 250ms open / 200ms close) with a visible Back button and Close icon in its header. Opening sets `body.tp-panel-open` which locks background scrolling and hides BOTH `#mobBottomNav` and `#ngisChipDock`; the panel body (`#drawerContent`) scrolls independently while the header and action footer stay fixed, with `env(safe-area-inset-bottom)` footer clearance. Closing restores the dock, the saved scroll position, and the list state (filters, search, pagination preserved — never re-render from scratch).
   - **Compact mobile list rows**: hide secondary table columns below 1024px via the shared `.col-hide-mobile` class on both `th` and `td` (submissions hides #, Submitted, Grade — those values live in the detail panel). Keep name truncated, student ID `whitespace-nowrap` on one line, class/status/action visible, no horizontal overflow at 320px.
   - **Interactions**: re-clicking the selected row or unchecking its checkbox closes the panel and restores full width; the Review action (ungraded rows) opens the evaluation panel directly (the document preview modal remains for graded rows); row selection 150ms highlight; the panel content swaps with `ngis-panel-swap`; respect `prefers-reduced-motion`.
   - Reference implementation: `teacher-submissions.html` (`#masterDetailGrid`, `openEvaluationDrawer` / `closeEvaluationDrawer`, `col-hide-mobile`). Probe: `tests/probe_teacher_submissions_mvp.py` (desktop 1440/1920, tablet 768, mobile 390/320) — keep it green.



## Confidential Incident Reports Workspace (Timeline Standard)
> **PERMANENT STANDARD**: Incident Reports (`teacher-incident-reports.html`, `principal-incident-reports.html`) use the timeline-based workspace — vertical chronological timeline of compact report cards, NOT traditional tables or Kanban boards. Do not replace it with a table or board in future updates.

- **Shared engine**: `assets/js/incident-reports.js` (`NGISIncidentWorkspace.init({ mode: 'teacher' | 'principal' })`) + `assets/css/incident-reports.css`. Both portals share one codebase; mode flag controls capabilities only.
- **Backend**: `incident_reports_api.py` blueprint (`/api/incidents*`), SQLite tables `incident_reports / incident_attachments / incident_events / incident_undo_ops / incident_notifications / incident_meta`, private attachment storage under `.data/incident_storage/` (blocked from direct static access in `server.py`). Seeded once via `seeded_v1` meta flag.
- **Workflow**: Teacher submits → Principal acknowledges → Principal starts review / responds → Principal resolves. Teachers can never change Principal-controlled statuses. Statuses: `submitted / acknowledged / under_review / resolved` (+ `withdrawn` via Undo).
- **Card workflow indicator**: 3 connected stages Submitted → Under Review → Resolved (acknowledged counts within the review stage). Completed = green filled circle + white check; current = golden-yellow outlined; upcoming = neutral gray outlined; completed connections green, others light gray. Real backend timestamps render under completed stages. Never fabricate stages.
- **Detail panel**: on-demand only — no report is auto-selected on page load; timeline is full width until a card click splits ~60/40 with the right panel. One selection at a time; closing restores full width. Panel shows header (category icon, title, reference ID, status, close), 2-column incident info, description, attachments (preview + download via authorized endpoints), and a report-specific activity timeline (submitted / acknowledged / review started / response / resolved with actor + timestamp).
- **Create modal**: blurred backdrop popup, single-step form, auto-fills authenticated teacher/campus/department/assigned Principal context from `/api/incidents/context`. Escalation checkbox routes confidentially to School Administration Oversight (hidden from the named Principal). Urgent safety notice with campus phone is mandatory in the form.
- **Undo**: server-enforced 5s window (+2s grace, `incident_undo_ops`); Undo is refused once acknowledged/reviewed (`ALREADY_REVIEWED` 409). Success toast uses the shared Undo Notification System (`undo-toast.js`/`undo-toast.css`) with animated countdown; draft is restored client-side after successful withdraw. Notifications never render before backend confirmation (201).
- **Security**: students/parents/staff always 403; teachers see only own reports; principals only `routing_target='principal'` reports for their campus; superadmin oversees escalated reports; duplicate submissions blocked by token + 30s identical-content guard; attachment access is per-report authorized with signature validation (PDF/PNG/JPEG/WebP/DOCX) and 10 MB / 5-file limits.
- **Responsive**: desktop split workspace; tablet/mobile single-column timeline with full-screen detail (mobile has a Back button in the panel) and responsive horizontal workflow indicators. All transitions 200–300ms via the centralized animation system; skeleton loading on first fetch; `prefers-reduced-motion` respected.
- **Tests**: `tests/test_incident_reports.py` (API workflow) and `tests/test_incident_reports_e2e.py` (Playwright UI + responsive). Both must stay green.

## Error & System Notice Pages (404 / 403 / 429 / 500 / 503 / Access Restricted)
> **PERMANENT STANDARD**: Every standalone error/system page (`404.html` at root, `pages/shared/404.html`, `pages/shared/error.html?code=…`, `pages/shared/access-denied.html`) MUST be built from the shared component — `assets/css/error-pages.css` (`.ngis-err-*` classes) + `assets/js/error-page.js` (`NGISErrorPage`). Do NOT hand-roll page-local error layouts, charcoal/green-mix buttons, or per-page badge styles ever again.

- **Shared architecture**: one fluid centered card (max-width 560px, `clamp`-friendly padding, no fixed widths, no horizontal overflow) containing, top to bottom and all center-aligned: thin outlined SVG illustration (`.ngis-err-art`, presets in `NGISErrorPage.art`), code badge (`.ngis-err-badge` with `is-danger`/`is-warning`/`is-info` variants), title, description, action buttons, optional diagnostic meta panel (`.ngis-err-meta`), footer help line.
- **Action buttons**: exactly **44px height**, equal padding (`0 22px`), 10px radius, 13.5px/500 typography, 8px icon gap. Desktop (≥ 560px viewport): side by side, centered. Mobile (≤ 560px): stacked vertically with equal full widths (CSS grid `1fr` columns). Primary = NGIS Forest Green `#176B45` (hover `#155C3B`); secondary = neutral white surface with `#CBD5CE` border (hover `#F7F9F7`); subtle `scale(0.98)` press feedback only — no hover color overlays, glow, or bounce.
- **Header**: every error page injects the shared slim header via `NGISErrorPage.renderHeader()` (NGIS green brand mark + school name + "Portal Home" escape link). Standalone error pages are exempt from the mobile sidebar-drawer hamburger rule because no portal sidebar exists on them — the header's Portal Home link is the required escape hatch. Never add a dead hamburger button.
- **Redirects**: "Return to Dashboard" MUST use `NGISErrorPage.dashboardUrl()` — role-aware (`ngis_active_portal`/`ngis_role`/`ngis_user`): student → student.html, teacher → teacher.html, principal → principal.html, admin → admin.html, staff → admin-services.html?portal=staff, superadmin → admin.html?portal=superadmin, guests → index.html. "Go Back" MUST use `NGISErrorPage.goBack()` — navigates history only when a same-origin referrer proves a valid in-app previous page exists; otherwise falls back to the role dashboard.
- **Server wiring**: Flask 404 handler serves the canonical `404.html`; the 500 handler redirects non-API traffic to `/pages/shared/error.html?code=500` (Server Error copy + Reload action) instead of mislabeled 404 copy. API routes always keep JSON errors.
- **Icons & motion**: thin outlined 24×24 SVG only (shared action-icons engine, hydrated after any JS injection); ~150ms transitions; `prefers-reduced-motion` respected.
- **Tests**: `tests/test_error_pages.py` (Playwright, all pages × desktop/mobile: centering, 44px equal-height buttons, side-by-side/stacked layouts, overflow, role-aware dashboard links, Go Back fallback, server 404/500 routes) must stay green.

## Global Offline Page (Connection Unavailable) — PERMANENT
> **PERMANENT STANDARD (approved 2026-12)**: When the application genuinely cannot be reached (failed navigation, network offline, server unavailable), EVERY portal — Student, Teacher, Admin, Principal, Super Admin, login pages, all authorized routes, and installed-PWA mode — MUST display the ONE approved offline page: `pages/shared/offline.html`. Do NOT create per-portal offline pages, and do NOT redesign this page without explicit authorization.

- **Architecture**: `pages/shared/offline.html` is fully **self-contained** (inline CSS, inline JS, inline SVG illustration; zero external requests) so it renders identically with the network completely dead. `service-worker.js` precaches it at install (`SHELL_ASSETS`, cache `ngis-static-v2.4.0`) and returns the cached copy for any failed **navigation**; the URL stays on the originally requested route (retry = reload of that same route — no portal switch, no redirect loop). A legacy inline plain-text string remains only as last-resort fallback if the precache is missing.
- **No app shell**: NO top navigation, NO NGIS logo header, NO "School Management System" text, NO sidebar, NO bottom navigation, NO footer, NO troubleshooting cards, router instructions, or IT-support sections. Standalone full-screen interface (normal pages untouched).
- **Structure (exactly this, nothing more)**: centered illustration (inline SVG: laptop + disconnected plugs + Wi-Fi arcs + red warning badge + leaves on a soft circle) → title "Connection unavailable" → two actions. **No supporting message paragraph** — deliberately removed in the approved 2026-12 revision; do not re-add it. Plus subtle decorative wave shapes (#EAF4EE / #D7EADF) at top-right, bottom-left, bottom-right that must never cause overflow.
- **Buttons**: "Try Again" = solid `#176B45`, white text, white refresh SVG icon, 10px radius, 48px height; "Check Connection" = white surface, thin green border (#D7EADF), green text, green Wi-Fi SVG icon, same dimensions. Desktop: side by side (16px gap, ≥200px width each); mobile (≤767px): stacked full-width, 12px gap. Feedback is a single inline line under the buttons — never a popup.
- **Connection logic (accuracy rules)**: reachability probe is `fetch('/api/__ngis-conn-probe__?t=…', {cache:'no-store'})` — the service worker never intercepts `/api/`, so ANY response (even 401/404) proves the server is reachable; a thrown error means it is not. `navigator.onLine` only chooses the failure wording ("No internet connection." vs "NGIS is currently unavailable."). Never display fake success; "Connection restored." appears only after a real probe succeeds, followed by fade-out → reload of the original route. Single-flight guards prevent concurrent retries; the `online` event auto-probes. Valid 403/404 responses are NEVER replaced by the offline page.
- **Motion & typography**: staggered entrance (bg 250ms → illustration 600ms → title 350ms → buttons 350ms, `cubic-bezier(0.22, 1, 0.36, 1)`), subtle Wi-Fi/warning/plug loops, `prefers-reduced-motion` disables everything. App font stack exactly as `design-system.css`: `'Plus Jakarta Sans', 'Kantumruy Pro', system-ui` via the same Google Fonts link as normal pages. Title #1C5236 (weight 500, 24px→42px by breakpoint); white background, `theme-color` #FFFFFF, safe-area insets, `100dvh` centering, 24px padding.
- **Dev preview only**: `docs/ui-previews/offline-preview.html` drives states via `?ngis-sim=offline|online` — that query parameter is the ONLY way simulation activates.
- **Tests**: `tests/probe_offline_page.py` (Playwright, 58 checks) must stay green.

## Shared Upload Feedback — Overlay Anchor Guard (2026-12)
> **PERMANENT**: every real upload across portals uses `assets/js/upload-feedback.js` + `assets/css/upload-feedback.css` (Uploading → Success/Error; no fake progress or processing screens).

- **Overlay anchor guard (root cause fix 2026-12)**: the dialog root reports `aria-busy="true"` while uploading, and the global `[aria-busy="true"]` submission guard in `ui-states.css` would otherwise force `position: relative / pointer-events: none !important` onto it — collapsing the fixed full-screen overlay back into document flow (dialog drifts off-viewport; "not responsive" bug). `upload-feedback.css` therefore declares `.ngis-upload-feedback[role="dialog"] { position: fixed !important; pointer-events: auto !important; }` (specificity 0,2,0 beats the guard's 0,1,0). NEVER remove this guard; never add global `[aria-busy]` layout rules without checking overlay roots.
- **Geometry contract**: in every state (uploading/success/error), the backdrop must cover the viewport, the card stays centered horizontally and vertically, all text/buttons remain inside the viewport at 320–1920px and landscape, and Cancel/Try Again remain clickable during busy state.
- **Tests**: `tests/probe_upload_feedback_live.py` (45 checks) must stay green. (`tests/probe_upload_feedback.py` covers the design-review demo overlay via the port-8933 preview server.)

## Modal & Popup Standard (Scroll Lock, Dropdowns, Icon Actions)
> **PERMANENT STANDARD**: Every modal, popup, dialog and drawer across all portals MUST follow this standard. Root-cause components — never per-page `document.body.style.overflow` toggles.

- **Scroll lock (`NGIS_MODAL_LOCK`)**: open/close via the shared helper in `assets/js/layout.js` — `NGIS_MODAL_LOCK.lock()` / `unlock()`. It freezes background scrolling with `position: fixed` + saved offset, tags `html`/`body` with `ngis-modal-open`, and restores the exact page scroll position on close. Never write `document.body.style.overflow = "hidden"` inline. The global CSS rule for `.ngis-modal-open` (design-system.css) must NEVER use `touch-action: none` — touch-action is consulted on ancestors and would kill touch scrolling INSIDE modal content.
- **Scroll containment**: every vertically scrollable area inside a modal MUST set `overscroll-behavior: contain` (+ `-webkit-overflow-scrolling: touch`) so wheel/trackpad/touch never chains to the background page. Reusable class: `.ngis-modal-scroll` (design-system.css).
- **Modal layout**: centered horizontally & vertically; desktop `max-height: 90dvh` with `display: flex; flex-direction: column` — header, progress/step indicators and action footer are `flex-shrink: 0` siblings of the scrollable body; ONLY the body/content/table area scrolls. If a step wrapper sits between the body and the scroll area it MUST join the flex height chain (`flex: 1; min-height: 0`) or the content will clip instead of scroll. Mobile (≤ 1023px): full-screen sheet (`100dvh`, no radius).
- **Attached dropdowns (fixed-position)**: any dropdown anchored inside a scrollable modal MUST be `position: fixed`, appended to `body` (never clipped by scroll containers), with: width matched to its input's **unscaled** layout box (`offsetWidth` — `getBoundingClientRect()` is inflated by the global hover scale), clamped `left` + `max-width: calc(100vw - 24px)` (no horizontal overflow), `max-height` ≤ 240px with internal scrolling + `overscroll-behavior: contain`, left-aligned option text, automatic flip-up when space below is insufficient, exactly one open at a time, outside-click + Escape to close, live repositioning while the container scrolls (capture scroll listener) and while the input resizes (`ResizeObserver`).
- **Icon action buttons**: row/table action buttons are icon-only thin outlined SVGs (shared `data-ngis-icon` engine) at a **consistent 18px**, ≥ 28px touch targets, with an accessible name (`aria-label`, e.g. "Resolve duplicate report") — native `title` attributes are stripped globally by `ux-system.js`, so `aria-label` IS the accessible tooltip. Subtle press feedback only (`scale(0.92)` transition). Replacement/duplicate-resolution actions use the canonical `swapHorizontal` glyph in NGIS green `#176B45`; destructive actions use danger `#C62828`.
- **Reference implementation**: the Bulk Upload Reports wizard (`teacher-reports.html` + `assets/js/bulk-reports-wizard.js`).
- **Tests**: `tests/test_bulk_popup_ux.py` (desktop/tablet/mobile: scroll lock + restore, inner wheel scroll, frozen background, header/steps/footer visibility, overscroll containment, 90dvh/full-screen geometry, dropdown width/flip/single-open/viewport clamping, resolve icon + 18px actions, no horizontal overflow, no JS errors) must stay green.

## Mobile Viewport & Safe-Area Standard (Global Fullscreen PWA Shell)
> **PERMANENT STANDARD**: One shared mobile viewport, safe-area and overlay architecture for EVERY existing and future page. No page-specific fullscreen workarounds, no duplicated `env(safe-area-inset-*)` padding, no grey strips, no exposed background gaps.

- **Centralized tokens & layers**: `assets/css/mobile-shell.css` is the SINGLE source of truth for safe-area tokens (`--ngis-sa-top/bottom/left/right` = `env(safe-area-inset-*)`), the full-bleed `html` app background (**`#FFFFFF`** — the status-bar area must always blend into the white topbar; never expose a grey/green strip under overscroll/keyboard/overlays), scroll-lock (`html.ngis-viewport-lock`), sidebar drawer coverage, scrim/backdrop coverage, modal safe-area padding, standalone-PWA topbar integration and keyboard handling. Components may consume the tokens; they must NOT re-declare raw `env()` defaults.
- **Bootstrap (automatic)**: `assets/js/layout.js` injects, idempotently, on every page that loads it: `viewport-fit=cover` (upgrades an existing viewport meta), `mobile-shell.css`, `manifest.webmanifest`, `apple-touch-icon`, `apple-mobile-web-app-capable=yes`, `mobile-web-app-capable=yes`, `apple-mobile-web-app-status-bar-style=default`, `apple-mobile-web-app-title=NGIS`, `theme-color=#FFFFFF`. Pages that do NOT load `layout.js` must carry these tags statically in `<head>` (see `index.html`, `pages/admin/admin-modal-add-subject.html`, `admin-timetable-management.html`, `admin-users.html`, `pages/student/student-announcements.html`, `pages/teacher/teacher-announcements.html`, `teacher-departments.html`, `teacher-documents.html`, `teacher-gradebook.html`). EVERY page MUST include `viewport-fit=cover`.
- **PWA display mode**: `manifest.webmanifest` uses `"display": "fullscreen"` with `"display_override": ["fullscreen", "standalone", "minimal-ui"]` (standalone fallback), `theme_color #FFFFFF`, `background_color #FFFFFF` (white, matching the topbar — never grey/green), icons generated from the NGIS logo in `assets/icons/` (`icon-192/512.png` any + `icon-maskable-192/512.png` maskable + `apple-touch-icon.png` 180px). iOS status bar: `black-translucent` is FORBIDDEN — it was the root cause of the recurring grey-green bar and white status icons (it forces white status text over whatever the page paints underneath: dimming overlays → grey, green heroes → green, and `theme-color` is ignored by iOS so the old "white theme-color" fixes could never work). The standard is `default`: iOS renders the bar itself — pure white with dark icons — outside the web viewport where no page, hero, gradient or overlay can ever paint. (Native fullscreen removal still requires the optional future Capacitor shell — do NOT convert the project without approval.)
- **Sidebar drawer (≤1024px)**: covers the absolute full viewport (`top:0; bottom:0; height:100dvh`), its white surface extends under the notch/Dynamic Island/home indicator, and drawer CONTENT stays inside the safe area via the shell's `padding-top/bottom` tokens. Scrim dims/blurs the background only; scroll locks via `sidebar-open`; the chip dock hides while open and restores on close.
- **Overlays (modals, popups, drawers, upload windows)**: backdrops are `position:fixed; inset:0; height:100dvh` — never a partial strip; they always stack above the bottom navigation; the chip dock is force-hidden while any scrim/backdrop/scroll-lock is active (`body:has(.scrim.show)`, `body.ngis-viewport-lock`, `body.ngis-kb-open` rules in mobile-shell.css). Mobile backdrops add safe-area padding around the card; modal content scrolls internally with `overscroll-behavior: contain`.
- **Status-bar background standard (PERMANENT)**: the iOS/Android status-bar area must ALWAYS read as one continuous white surface with the topbar — no grey-green strip, no leftover dim/blur, no duplicate top spacing. `theme-color` must be `#FFFFFF` on every page (static meta OR layout.js injection + normalization, which rewrites any legacy `#29352E`/`#176B45` value and strips `prefers-color-scheme` media restrictions). `manifest.webmanifest` uses white `theme_color`/`background_color`. With `status-bar-style=default` the OS-owned bar is immune to overlay dimming, blur and hero colors by construction; overlay effects must still be fully removed on close — `NGIS_MODAL_LOCK.forceCleanup()` guarantees cleanup on bfcache/session restoration (`pageshow` persisted, visibilitychange residue check) — root surfaces (`html`, `body`) are never blurred or dimmed (mobile-shell.css §4c), backdrops animate opacity only, and no page may hardcode its own status-bar fix.
- **Global Responsive Modal & Form Standard (PERMANENT)**: ALL popups, modals, dialogs and form overlays follow the shared architecture — `assets/css/modal-foundation.css` (injected globally by `layout.js`) + `assets/js/modal-system.js v2.0` (`window.NGIS_MODAL`). Never build a page-local modal system. Required anatomy: white header (title + outline SVG icon + one close control, thin `#E1E9E3` divider, 15px/500 weight), independently scrollable body (`overflow-y:auto; overscroll-behavior:contain`, 16px mobile padding), footer with 44–48px Cancel/Submit buttons and `env(safe-area-inset-bottom)` padding. Desktop (>640px): centered, max-width ~620px, fade+scale 200ms. Mobile (≤640px): long FORM dialogs are full-screen sheets with a 250ms slide-up; small confirmations stay compact + centered (`.ngis-modal-panel--compact`). Backdrop (rgba dim + blur) must cover the whole viewport — z-index above topbar and bottom navigation; background scrolling locks and position restores on close; scroll chains only inside the body. Inputs: 44px min-height, 16px font-size on mobile (prevents iOS zoom). NO auto-focus on touch devices. Context/recipient loading must use the shared spinner state (`.ngis-modal-context`), swap to real data immediately, and offer an actionable Retry on failure — a modal may NEVER sit stuck on a loading placeholder, and submission stays disabled until required recipient information is verified. New pages may declare modals declaratively (`data-modal-open="#overlay-id"` + `data-modal-close`, overlay carries `ngis-modal-backdrop-root` + `hidden`); page-animated overlays adopt the system via `NGIS_MODAL.adopt(el, {box, autoFocus:false, onEscape})` and release it on close. Respect `prefers-reduced-motion`.
- **Keyboard**: `layout.js` tracks the virtual keyboard via the VisualViewport API (`body.ngis-kb-open`, >120px shrink — capability detection, no device sniffing) and CSS hides floating navigation while it is open; `100dvh`/`svh` units (never fixed `100vh`) keep panels correct during keyboard resize.
- **Probes**: `tests/probe_mobile_shell_mvp.py` (30 checks: bootstrap tags, sidebar/scrim/dock geometry, modal coverage, keyboard class, static-tag pages, 320→1920px overflow sweep) must stay green; `tests/probe_layout_viewport.py` remains the global viewport regression gate.

## Dialog Icon Standard (Global Icon Restoration)
> **PERMANENT STANDARD**: Confirmation dialog icons must always render, everywhere, on every portal.

- **Engine API**: `NGIS.hydrate(root)` AND `NGIS.hydrateIcons(root)` are BOTH canonical aliases of the hydration function (`assets/js/action-icons.js`). Shared modules may call either name — never add a third. Dynamic dialogs MUST hydrate the freshly mounted subtree (backdrop element) immediately after `appendChild`; hydration helpers fall back gracefully: `window.NGIS && (NGIS.hydrateIcons || NGIS.hydrate)`.
- **Icon names MUST exist in the registry**: `svgMarkup()` returns an empty string for unknown names, which renders an EMPTY icon container. Common legacy names are aliased centrally in `ALIASES` (trash3/trash→delete, box-arrow-right→logout, person-x→user, send-check→send, shield-exclamation→shieldExclamation, exclamation-triangle→warning, clipboard→notebook, alarm-clock→clock). When adding a new icon name, add the PATH first; verify with `window.NGIS.icon(name)` (returns '' when missing).
- **Two icon systems coexist — do not mix them**: the NGIS outlined-SVG engine (`data-ngis-icon` / `NGIS.icon`) and the Material Symbols ligature font (`<span class="material-symbols-outlined">name</span>`, e.g. khmer-suite-ui, school-information, workspace modules). Material names (attach_file, folder_off, all_inclusive…) are valid ONLY inside `material-symbols-outlined` spans.
- **Dialog badge standard** (`.ngis-dialog-icon-badge`, interactions.css): **48px container, 24px icon**, radius 12px. Semantic tones: `is-danger` (red #fef2f2/#dc2626), `is-warning` (amber #fefce8/#a16207), `is-success` (green), `is-info` (blue), `is-primary` (brand green). Tone is inferred from the icon (danger for destructive, warning for warning/alert icons, success for check/send icons, info for info icons) and can be forced via `opts.tone`.
- **No empty containers**: pass `icon: "none"` (or omit the badge markup) when a dialog needs no icon — the badge div must never render empty. The Student Portal dialog variant is intentionally badge-free.
- **Fallback dialog** (`ngis-components.js`): renders real `data-ngis-icon` SVGs (never Material ligature text) and hydrates after mount. Note: ux-system.js overwrites `window.ngisConfirm` where both load; the fallback exists for pages without ux-system.
- **Probe**: `tests/probe_dialog_icons_mvp.py` (18 checks: alias existence, warning triangle in danger container, 24px/48px geometry, all semantic tones, icon:none, all 4 portals desktop + mobile, page-wide hydration, zero JS errors) must stay green when touching dialogs or the icon engine.

## Single-Back-Navigation Rule (Duplicate Button Prevention)
> **PERMANENT STANDARD**: Never display two Back affordances serving the same navigation purpose within one view — on any page, portal, error state, empty state, detail view, dialog or upload workflow.

- **One purpose = one button**: if a breadcrumb, mobile appbar back icon, or error card already navigates to the same destination as a page-level Back button, the page-level button MUST be removed (including its now-empty container — no leftover spacing). Preserve breadcrumb + mobile appbar back (they serve different breakpoints) but remove redundant page-level duplicates.
- **Discovery**: audit at runtime, not by reading HTML alone — count simultaneously-visible back affordances grouped by navigation target (`href`/`onclick`). Reference auditor logic lives in `tests/probe_nav_dedupe_mvp.py` (`DUP_JS`). Dynamic error/empty states must be force-rendered before auditing.
- **Error/empty-state cards**: contextual Back (e.g. "Back to Library") inside the card is correct ONLY when no page-level Back remains visible in that state. When both would show, keep the contextual one.
- **Contextual labels required**: "Back to Library", "Back to Reports", "Back to Roster" — never a bare "Back" when the destination is known.
- **Try Again semantics**: the retry icon is ALWAYS the refresh SVG (`data-ngis-icon="refresh"` — never the eye/view icon). Show "Try Again" only when a retry handler exists (`onRetry`); otherwise use "Reload Page"/"Refresh Page". Unrelated actions sharing the footer strip (Audit Logs, Export Dossier, Assign Faculty) stay — they are genuinely different purposes.
- **Reference fixes**: `pages/shared/lesson-details.html` + `pages/shared/js/lesson-details.js` (eye→refresh), `pages/admin/admin-campus.html`, `pages/admin/admin-department-detail.html`, `pages/teacher/teacher-student-profile.html` (redundant page-level Back removed, breadcrumb kept).
- **Probe**: `tests/probe_nav_dedupe_mvp.py` (28 checks across the 4 affected pages, desktop 1440 + mobile 390) must stay green; extend the runtime auditor when adding detail/detail-error pages.

## Teacher Portal Master MVP — Permanent Rules (2026-12-02)

These rules apply automatically to every existing and future page. The user must never have to repeat them.

### Status Bar & Safe Area
- Always declare `<meta name="theme-color" content="#FFFFFF">` on every page. The top safe-area background is pure white (#FFFFFF), never grey, tinted or blurred.
- Overlay backdrops never dim or blur the top safe area; closing an overlay restores everything immediately.

### Topbar
- Never reintroduce topbar blur, frosted glass, translucent topbar backgrounds or gradients. Blur only while a real modal or sidebar is open.

### Popups & Modals
- All popups use the centralized architecture (`modal-foundation.css` + `modal-system.js`): fixed viewport container, fixed header, fixed footer, scrollable body, no horizontal overflow, locked background, 44px controls, 16px mobile input text, safe-area and keyboard handling, reduced-motion support.
- **Shared backdrop grid (PERMANENT ROOT-CAUSE RULE)**: any shared backdrop rule that centres a card with `display:grid; place-items:center` MUST also declare a definite track — `grid-template-columns: minmax(0, 1fr)`. Without it the implicit `auto` column sizes to the card's max-content, so the card's own `width:100%` resolves against an indefinite track and collapses to shrink-to-fit. That single omission is the historical cause of "desktop popup is far too narrow / mobile layout appearing on desktop". Never fix it per page with a hardcoded `width: min(calc(100% - Npx), …)` — that re-breaks on any narrow desktop viewport.
- **Quick-view / profile popup anatomy (reference: `pages/teacher/teacher-roster.html` `.sdp-*`)**: one card = fixed header (`.sdp-head`: 52px round avatar, name 20–22px /500, enrolment status 13px underneath, single close control right-aligned) + ONE scrollable body (`.sdp-body`: `flex:1 1 auto; min-height:0; overflow-y:auto; overscroll-behavior:contain`) + fixed footer (`.sdp-foot`: desktop right-aligned 44px primary, mobile full-width 48px + `env(safe-area-inset-bottom)`). Information lives in flat white sections separated by a single `1px #E1E9E3` divider — no nested rounded cards, no repeated name/status in the body. Long labels/values must use `min-width:0` + `overflow-wrap:anywhere` on a two-column grid (`.sdp-row`: label 13px / value 14.5px). Icons are 18–20px thin outlined SVGs. Section titles 16px.
- **Desktop/tablet vs mobile ownership (PERMANENT)**: page-local desktop geometry for a popup MUST be scoped inside `@media (min-width: 641px)` (600–640px wide, `max-height: 85dvh`, 16px radius — id-qualified so it outranks `ui-cleanup.css`'s global `[id$="Modal"].fixed.inset-0 > div` contract). At `≤640px` the global native bottom sheet in `native-ui.css` (`.ngis-mobile-sheet-backdrop` / `.ngis-mobile-sheet-card`, 22px top radius, full width, grab handle) owns `width`, `max-height`, `margin`, `border-radius`, `padding-bottom` and `animation` — page rules must NOT redeclare any of those.
- **Page-managed popups adopt the shared engine**: call `NGIS_MODAL.adopt(backdropEl, { box, onEscape })` on open and `adapter.release()` after the exit animation completes — this supplies scroll lock, `body.ngis-modal-open` (which hides the mobile dock), scroll-position restore, focus trap, Escape and focus restoration. NEVER write `document.body.style.overflow` inline. The close animation must finish (animationend, with a timer fallback) BEFORE `hidden` is applied, and a rapid re-open must cancel any in-flight close.
- **Name hook**: never assign `textContent` to the header `<h3 id="modalStudentName">` — write into its inner `<span id="modalStudentFullName">`, otherwise the span node is destroyed and both the accessible name and the automated title hook break.
- Incident report recipient verification is never bypassed.
- **Create Incident Report modal contract** (`teacher-incident-reports.html`): the shared foundation must match the real `.inc-modal-overlay.ngis-modal-panel--form` class (never assume `.ngis-modal-overlay`). On viewports `>= 641px`, center a white `720px` dialog (`max-width: 800px`, at least `24px` viewport gutters), `max-height: min(90dvh, calc(var(--ngis-overlay-height) - 48px))`, `16px` radius and subtle shadow. This scoped wide-form exception must not widen the attachment-preview dialog or other modal families.
- At `<= 640px`, the Create form is a true edge-to-edge `100dvh` sheet anchored to `--ngis-overlay-top/--ngis-overlay-height`; Back replaces Close, the header/footer remain stationary and safe-area aware, and only the form body scrolls (`min-height: 0`, `overflow-y: auto`, `overscroll-behavior: contain`). Hide the bottom dock while the shared scroll lock is active. Fields remain at least `44px` high with `16px` input text; form rows use `16px` gaps and collapse to one column on mobile.
- On mobile the closed Create overlay must remain `display:none`; scope full-screen `display:flex` to `.is-open` so an invisible sheet never intercepts page controls.
- Keep open/close ownership in `NGIS_MODAL.adopt()`: retain the scroll/focus lock through the full exit animation, release after close, cancel stale close timers on reopen, and keep unsaved values/files intact when the user rejects a discard confirmation. Submission remains disabled until the authenticated reporter and assigned Principal/escalation recipient are verified. Preserve the current attachment limits, validation, routing, backend submission and Undo flow.
- **Regression gate**: `tests/test_incident_reports_e2e.py` and `tests/probe_modal_foundation_mvp.py` cover the modal at `320, 375, 390, 430, 768, 1024, 1440, 1920px`, plus keyboard-viewport resizing, scrolling, focus/Escape, discard/cancel, attachment upload, validation and backend submission. Physical mobile keyboard/safe-area behavior must be reported separately from browser emulation.

### Navigation
- Never show two Back buttons with the same purpose. Contextual labels only. Try Again only when meaningful, with the refresh icon. Shared header and error-state components only.

### Student IDs
- Never generate school-facing Student IDs. Never display internal database identifiers in the UI. Never add Student ID fields to forms, tables, exports or profiles. Student full names are the primary visible identifier. Internal opaque keys stay invisible and are never replaced by names. Removed features (Attendance, Group Chat, Student ID, unnecessary GPA) are never reintroduced.

### Search
- Every search input inherits the centralized search design (`ngis-search.css`): search icon left, clear icon right, aligned, no duplicate icons, no horizontal overflow, 16px mobile input text. Search uses actual authorized records.

### Language
- Use simple English per the centralized copy registry (`ngis-copy.js`): Class (not Cohort), Email (not Institutional Email), Teacher (not Faculty Member), To Review (not Awaiting Evaluation), Total Students (not Cohort Enrolled), Student Status (not Academic Standing). Consistent terms across all portals. Never expose raw HTTP codes to users.

### Student Roster
- Row actions contain only the eye/view icon unless the user approves a change.

### Teacher Dashboard
- Approved layout: greeting/hero → 4 statistics cards → quick access → Today's Classes / Pending Actions / Principal Updates → Exams / Report Progress / Announcements. Greeting follows device local time and the authenticated teacher's name — never hardcode names. Every component uses real backend data (`/api/teacher/*`, permission-scoped).
- The greeting hero lives in [teacher.html](file:///c:/Users/oudom/OneDrive/Desktop/NGIS-SYSTEM/pages/teacher/teacher.html) and is styled by `pages/teacher/css/teacher-workspace.css`; its data engine is `pages/teacher/js/teacher-dashboard.js` (skeletons → real data, per-section empty/error + retry). Don't move that data logic into the page.
- The hero carries the standard structure (`div.tw-hero-text.tp-page-header > .tp-page-heading > .tp-title-row > h1.tp-page-title`). `assets/js/teacher-portal.js` runs `ensureTeacherPageHeader()` on every teacher page and, if `hasStandardPageHeader()` is false, it hijacks the first visible `<h1>` and rewrites it into `.tp-page-header--normalized`, **stripping its id**. Keeping the hero in this pattern makes the guard early-return, so `#twHeroGreeting` / `#twHeroDate` / `#twHeroSub` stay addressable. Never "simplify" the hero back to a bare `<h1>`.
- Because `.tp-page-header` chrome (divider/margin/row-flip at ≥768px) is scoped `html body[data-role="teacher"]` in `assets/css/teacher-portal.css`, the hero neutralizes it with an equal-or-higher specificity block in `teacher-workspace.css` (`html body[data-role="teacher"] .tw-hero .tw-hero-text.tp-page-header`). Any hero restyle must keep those overrides.
- Principal Updates are derived from teacher-scoped exam/transcript workflow data (`needs_correction` / `needs_revision` / `approved` / `published`). Never call `/api/principal/approvals` from a teacher page — it is principal-only (403).

### General
- Fix shared architecture, never page patches. Analyze before coding. Test before claiming success. Reuse existing components. No new frameworks.

### Pre-merge checklist
- [ ] theme-color #FFFFFF meta present on any new page
- [ ] no topbar/safe-area blur outside the overlay layer
- [ ] modals use modal-system.js architecture (fixed header/footer, scrollable body)
- [ ] no duplicate Back buttons; error cards own the only Back/Try Again
- [ ] no school-facing Student IDs in UI, exports, or placeholders
- [ ] search inputs follow ngis-search design with clear button
- [ ] user-facing text follows ngis-copy.js terminology dictionary
- [ ] roster rows show only the eye icon
- [ ] teacher dashboard hero keeps the `.tp-page-header` structure (one h1, no injected duplicate header)
- [ ] no hardcoded user names — identity comes from /api/auth/me
- [ ] reduced-motion respected; no console errors; no horizontal overflow at 320–1920px

## Teacher Learning Materials — Permanent Rules (2026-12-02)

### Lesson table (teacher-lessons.html and any page reusing the pattern)
- Row actions are only Edit (pencil) and Delete (trash) — never Eye/Preview or Download in teacher management rows. Student-side viewing/downloading is unaffected.
- Icons: thin outlined SVG via data-ngis-icon, 18px, with accessible aria-label + title tooltips; consistent vertical alignment.
- Statistics shown must be verified data only. No hardcoded reach percentages, progress bars, "Cloud Vault Sync", or growth deltas. Student Views KPI is computed by summing lesson records.
- Desktop keeps the compact table; below 640px render rows as responsive cards (data-label pattern) — never squeeze the desktop table. Pagination keeps bottom-nav clearance.

### Lesson upload/edit popup
- Desktop: compact centered dialog (max-w-xl, max-h 90vh). Mobile: full-screen form. Fixed header and footer; only the form body scrolls vertically; no horizontal movement; background scroll locked (NGIS_MODAL_LOCK + body.modal-open hides the bottom dock).
- Toggle display via the page CSS pin (`#uploadModal.hidden{display:none!important}`) — never rely on Tailwind `hidden` vs `sm:flex` order.
- Entrance 250ms, exit 200ms through NGIS_MOTION and NGIS_MODAL, respecting prefers-reduced-motion.

### Wording (this workflow)
- Upload Lesson (not "Upload Lesson for Class"), Class (not Target Class), Subject (not Subject & Unit), File Type (not Resource Format), PDF (not PDF Doc), Presentation (not Presentation Slide), Attach Files (not Course Documents & Materials), Views (not Views & Reach). No eyebrow text like "Academic Material Dispatch", no redundant helper descriptions, one form-wide required-fields note and no repeated asterisks.

### File type selection
- Equal-sized grid; selected = solid NGIS green (#176B45) with white text/icon; unselected = white with dark text; single selection only; 150ms transitions.

### File upload UX
- Dropzone fades out and collapses (250ms) once files are attached; compact file cards (200ms entrance) show filename, size, replace and remove icons; compact "Add Files" action; dropzone restores when the list empties. Validate type + 50MB per file. Multi-file upload preserved.

### Search & filters
- Reuse the ngis-search standard (icon left, clear icon right). Reset uses the refresh SVG icon button with aria-label, never an oversized text button.

## iOS Status Bar — Root Cause & Permanent Standard (2026-12-02)

### Root cause (identified, not patched)
- `apple-mobile-web-app-status-bar-style=black-translucent` (static on 125 pages AND injected by layout.js) forces iOS standalone to render status text in WHITE and lets web content paint under the bar. Dimming overlays (`bg-black/40`) → grey; green heroes → green; hence the recurring "grey-green bar + icons turning white".
- `theme-color` support depends on Safari/iOS version and display mode — the previous fixes (white theme-color on 198 pages, white html/body backgrounds) could never resolve it. That is why the issue kept coming back.

### Permanent standard
- `apple-mobile-web-app-status-bar-style` MUST be `default` everywhere. iOS then renders the bar itself: pure white, dark (black) system text/icons, outside the web viewport — no page, overlay, hero or overscroll can ever affect it. This is the centralized fix; page-level status-bar handling is forbidden.
- `layout.js` owns the config: injects `default` when missing and REWRITES any other value at runtime. Pages not loading layout.js carry the metas statically.
- `theme-color` stays `#FFFFFF` on every page (for Chrome/Android/desktop PWA), single tag, no `prefers-color-scheme` media split.
- `manifest.webmanifest`: `theme_color`/`background_color` `#FFFFFF` unchanged. Manifest colors are web hints; iOS controls native chrome and requires device validation.
- Overlay hygiene: open/close must always pair lock/unlock; `NGIS_MODAL_LOCK.forceCleanup()` runs on bfcache `pageshow` and clears stray lock classes on `visibilitychange` residue.

### PWA cache
- `service-worker.js` v2.1: network-first scripts/styles/manifest; no session-specific navigation/API/upload caching; versioned `ngis-static-v*` shell caches, with only old NGIS shell caches deleted on activate. Bump `NGIS_CACHE_VERSION` on every release that changes markup/assets. Registered once, centrally, in `layout.js`.

### Automated regression gate (run before every merge)
```
python3 tools/check_statusbar.py
```
Checks: no black-translucent anywhere; status-bar-style=default on every static meta; theme-color=#FFFFFF with no media attr on every page (or layout.js coverage); manifest white; no JS injecting other status-bar values. Exits non-zero on violations.


## Materials and Viewport Architecture - Verified Source Contract (2026-12-02)

This section supersedes earlier page-local popup recommendations and absolute iOS guarantees above.

- Teacher materials use `pages/teacher/js/teacher-lessons.js` and `css/teacher-lessons.css`. Desktop rows expose only Edit Lesson and Delete Lesson; mobile uses separate compact cards, so canonical table dimensions remain intact. Student viewing/downloading controls are retained.
- Upload/edit uses `NGIS_MODAL.open/close` and the shared foundation anatomy (`ngis-modal-panel--form`, header/body/footer). Never restore a page-local timer-based modal system or add another bottom-dock padding reservation. Only the body scrolls. No ancestor `touch-action:none` on modal/sidebar locks: it prevents descendant touch scrolling.
- File objects remain intact until multipart submission. `lesson_management_api.py` owns SQLite persistence, private attachment storage, content/type/size checks, class/subject/owner authorization and student access. Keep all attachments on edit unless explicitly removed/replaced. Never report success or animate deletion until backend success. Failed saves preserve the form and selected files.
- Legacy seed view counts are unverified and display as an em dash. New counts measure actual authenticated student attachment opens, not unique reach; never invent percentages.
- Equal-sized file-type radios use the native checked state as their single source of truth. Replacement actions use `swapHorizontal`, reset uses `refresh`. Dropzone outgoing content completes its 250ms collapse before 200ms file-card entrance. Motion/modal entrance/exit use centralized 250ms/200ms timings and honor reduced motion.
- `layout.js` owns `NGIS_VIEWPORT`, deduplicating and normalizing viewport/status metadata on initial load, head mutations, and pageshow. Static initial Apple style remains `default`, theme-color white. Do not claim iOS ignores theme-color universally or that HTML can force native indicator colors on every iOS version.
- Shared modal ownership is idempotent and keeps scroll locks until exit completes. `canClose` blocks dismissal during active submission. Restore handling reconciles live dialogs before cleaning stale locks; it must not unlock a visible dialog. Shared modal motion never animates a root backdrop filter.
- Service worker `ngis-static-v2.1.0`: network-first shell scripts/styles/manifest, no authenticated document or API caching, private upload exclusion, offline connection screen, only old NGIS shell caches deleted. Keep cookies, localStorage, IndexedDB and unrelated caches. Update checks bypass the HTTP cache and run on resume; never force reload an unsaved form.
- Regression gates: `py -3.14 tests/test_learning_materials_api.py`, `node tests/test_materials_shared.cjs`, `py -3.14 tools/check_statusbar.py`, and `py -3.14 tests/probe_learning_materials.py` where Playwright browser access is available. Browser/device results must be reported separately from API/source checks. Physical iPhone launch/login/logout/sidebar/upload/navigation/scroll/refresh/reopen remains mandatory before declaring the recurring iOS issue fixed.


## Global Scrolling Standard — Mouse Wheel, Touch & Scroll Lock (2026-12-03)

### Root cause (verified, not patched)
`overscroll-behavior: contain` was applied to **in-flow** content containers
(`.table-responsive`, `.ngis-table-wrap`, `.exw-table-wrap`, `.scroll-container`,
`.overflow-y-auto`). `overflow-x:auto` makes those wrappers compute
`overflow-y:auto` with **zero vertical scroll range**, so the wrapper consumed the
wheel/touch gesture and never chained it to the page. Result: the page did not
scroll whenever the pointer was over a table — i.e. on almost every data page.
This is why the "mouse wheel does not scroll" bug kept returning after page-level
CSS patches.

### Permanent rules
- `overscroll-behavior: contain` is allowed **only on overlay scroll bodies**
  (modal/dialog bodies, drawer bodies, `.side-nav`, dropdown panels). Never on
  in-flow content containers.
- In-flow scrollers use `overscroll-behavior-x: contain` (blocks iOS back-swipe)
  and `overscroll-behavior-y: auto` (always chains to the page).
- The viewport (`document.scrollingElement`) is the only page scroller. `body`
  must never become a scroll container (`overflow-y: visible`).
- No `overflow: hidden`/`clip` on `html`/`body` except through the lock manager.
- No wheel/touch `preventDefault()` outside an overlay's own scroll body.

### One scroll-lock owner
- `NGIS_SCROLL_LOCK` (assets/js/layout.js) is the **only** scroll-lock API:
  `acquire(owner)` / `release(owner)` / `releaseAll()`.
- Reference-counted: nested overlays cannot unlock each other.
- Self-healing: a 500ms watchdog releases the lock when no visible overlay
  remains, so a missed close handler can never freeze the application.
- Hard release on `pagehide`, `pageshow` and route change.
- Legacy classes (`.modal-open`, `.sidebar-open`, `.ngis-modal-open`) are
  **visual state only** (dock hiding, scrim). They must never be the only thing
  keeping the page locked.

## Bottom Navigation Clearance & Floating Action Standard (2026-12-03)

- Four tokens in `bottom-nav.css` are the single source of truth:
  `--ngis-dock-height` (64px), `--ngis-dock-edge` (16px),
  `--ngis-dock-gap` (16px), `--ngis-dock-clearance` (height + edge + gap +
  `env(safe-area-inset-bottom)`).
- `layout.js` measures the real dock (ResizeObserver) and republishes
  `--ngis-dock-height` / `--ngis-dock-clearance` / `--ngis-fab-bottom` on
  `:root`. Never hardcode dock geometry anywhere else.
- Body clearance is the **only** dock reservation (`body { padding-bottom:
  var(--ngis-dock-clearance) }`). Containers must not add their own dock padding.
- Floating actions use `.ngis-fab` (a full button) or `.ngis-fab-anchor`
  (a wrapper for a pre-styled button). Both sit at `--ngis-fab-bottom`
  (dock top + 16px) and `z-index: 88` — strictly **below** the dock (90), so a
  FAB can never cover the navigation.
- Bottom-anchored toolbars use `.ngis-mobile-actionbar`. Toasts use
  `var(--ngis-dock-clearance) + 8px` on mobile.
- FABs, action bars and toasts are withdrawn together with the dock while an
  overlay is open (`body.ngis-modal-open`, `.modal-open`, `.sidebar-open`,
  `dialog[open]`).
- `body.ngis-dock-hidden` collapses the clearance for pages that legitimately
  hide the dock — no dead space.
- Never position a floating control with a raw `bottom:` pixel value.

## Mobile Topbar & Status Bar — Permanent Appearance Standard (2026-12-03)

- The mobile topbar and the top safe area are **always** solid `#FFFFFF`,
  opacity 1, `backdrop-filter: none`, `filter: none`, no gradient, no mask,
  no pseudo-element glass layer, no content visible behind them.
- `mobile-shell.css` §8 is the enforcement point and uses `!important`;
  `layout.js` additionally strips any late `backdrop-filter`/`filter`/tint from
  a fixed/sticky topbar at runtime (belt and braces).
- `apple-mobile-web-app-status-bar-style` stays `default`; `theme-color` stays
  `#FFFFFF` on every page; manifest colors unchanged.
- Backdrops may dim/blur **behind** an open modal, but they are siblings of the
  page and must be removed on close. Nothing may leave a residual dim on the
  top safe area.
- Do not redesign the topbar (dimensions, icons, typography, functionality).

## Search, Filter & Dropdown Standard (2026-12-03)

Single component, owned by `assets/css/ngis-search.css` (spec-lock block at the
end of the file wins over any page/portal rule):

| Property | Value |
|---|---|
| Height | 44px (search, filter selects, dropdowns) |
| Border radius | 8px |
| Icon size | 18px, in-flow on the left (never absolutely positioned) |
| Horizontal padding | 12–14px |
| Gap between controls | 10–12px |
| Font — desktop | 14px |
| Font — mobile | 16px (prevents iOS focus zoom) |

- Clear (X) appears on the right only while the field has a value
  (`.ngis-search-clear`, 160ms fade/scale).
- One icon per field. No duplicated icon + pseudo-element + background-image.
- Desktop: search and filters in one row, equal heights. Tablet: wrap naturally.
  Mobile: full-width search, filters underneath, two per row, no overflow.
- Transitions 150–200ms; no hover overlays, glow borders or layout jumps.
- Reuse `.ngis-search` / `.tp-select`. Do not create another search markup.

## Detail Page Navigation Inheritance & Page Transitions (2026-12-03)

- Detail pages inherit the navigation state of their **parent module**:
  sidebar active link and mobile dock tab. Never highlight Dashboard, and never
  highlight an unrelated tab because the filename contains a keyword.
  Registered in `layout.js` (`DETAIL_PARENT_TAB`) and `chip-nav.js`
  (`DETAIL_PARENT_TAB`). Current mapping:
  `teacher-student-profile.html → Student Roster / Classes`.
- Internal detail navigation must go through `NGISRouter.navigate()` — never
  `window.location` — so the sidebar, topbar, dock and session stay mounted.
- List state (search, filters, sort, page) persists in `sessionStorage`
  (`ngis:roster:state`) and is restored on return; scroll position is restored
  by the router's scroll memory.
- Transitions (one implementation in `interactions.css` + `layout.js`):
  exit = fade + `translateX(-16px)` 200ms; enter = fade from `translateX(16px)`
  280ms; `cubic-bezier(0.22, 1, 0.36, 1)`. Old content never overlaps new
  content; no white flash; `prefers-reduced-motion` disables both.

## Teacher Student Profile — Permanent Content Rule (2026-12-03)

`pages/teacher/teacher-student-profile.html` contains **only**:

1. Student overview — avatar, full name, class, advisor, status, GPA (real
   record only) and **Tasks Done as a single count**.
2. Personal Information — full name, class, gender, campus, department, advisor,
   status.
3. Guardian & Contact — guardian, relationship, guardian email, phone.

- **Never reintroduce** Academic & Grades or Teacher Observations tabs/panels,
  academic charts, or observation forms. There is no tab navigation — the
  single section is rendered directly under the overview.
- "Tasks Done" shows the actual completed count only: no target, no slash, no
  percentage, no progress bar. It is computed from the student's
  submitted/graded submissions in their class. A failed request shows `—`,
  never a misleading `0`.
- Missing record fields render as `—` / "Not recorded". Never invent contact
  details, achievements, roles or statistics. Never display school-facing
  student IDs or internal identifiers.
- Read-only. No editing controls.

## Student Profile — Permanent Design Rules (2026-12-22)

`pages/student/student-profile.html` is a clean, modern, responsive account settings page
shared design language with the Teacher Profile. It uses `assets/js/account-settings.js`
and `assets/css/account-settings.css` as the single shared implementation.

1. **Compact Horizontal Profile Header**: Replace the tall profile card with a compact
   horizontal row containing: avatar (80px desktop, 64-72px mobile), student full name
   (24px desktop, 20px mobile), Main Class · Department (13-14px), Campus + Enrollment
   status (13px), and Change Photo action. No decorative gradients, no surrounding card
   boxes, no heavy shadows.

2. **Main Class & Other Classes**: Main Class is primary academic information rendered
   via `NGISStudentClasses` with `data-ngis-student-classes-strict="true"` — never demo
   fallback. Other Classes uses the compact bordered trigger with thin SVG chevron and
   smooth rotation, shown as a dedicated row in the Academic Information section — never
   permanently expanded.

3. **Simplified Navigation**: Only two tabs — Personal Information and Activity Logs —
   using `ngis-segmented.ac-tabs` with `data-ngis-sliding-tabs` and green active indicator.
   Tabs never sit inside an oversized container; mobile tabs have equal widths and never
   overflow.

4. **Personal Information — View Mode**: Grouped info rows, not editable forms. Sections:
   Personal Details (Date of Birth, Gender), Contact Information (School Email, Phone
   Number, Home Address), Academic Information (Main Class, Campus, Enrollment Status).
   Small Edit button for editable sections. Read-only info uses readable text, never
   disabled input boxes. Full Name and Email appear once (header + details, not repeated).

5. **Edit Information Experience**: Desktop opens compact centered modal (560-640px,
   max-height 90dvh, fixed header/footer, scrollable body). Mobile opens full-screen view
   with safe areas, Back/Close header, fixed Save Changes button, bottom navigation hidden,
   background scroll locked. Only `phone`, `address`, `dob`, `gender` are editable —
   official names, email, class, campus, enrollment status are read-only.

6. **Activity Logs**: Compact chronological list grouped by date, thin SVG icons, activity
   title, short description, date/time. No oversized cards or tables. Only authenticated
   student's own audit events — API enforces self-scope, never URL-manipulatable.

7. **Profile Photo**: Actual authenticated student's photo with initials fallback. Compact
   Change Photo action, preview before saving, validate JPG/PNG/WebP ≤5MB, actual upload
   progress, avatar updates only after backend success, synchronizes with top navigation.

8. **Identity Verification**: All data from `/api/account/me` and `/api/auth/me` using the
   authenticated Bearer token. Never `localStorage.ngis_user` as identity authority.
   Session expiration clears profile data, closes editors, disables actions. Strict Main
   Class host fails closed when API unavailable — never demo fallback.

9. **Typography & Design System**: Plus Jakarta Sans, weights 400/500 only (no bold).
   Page title 26-28px desktop / 22-24px mobile. Section titles 16-18px. Info values 14-15px.
   Secondary labels 12-13px. Icons thin SVG 18-20px. NGIS green #176B45 accent.
   No Inter, gradients, emojis, heavy shadows, or new color palettes.

10. **Responsive**: Test at 320, 375, 390, 430, 768, 1024, 1280, 1440, 1920px. Single
    column mobile with 16px padding, 44px touch targets, safe-area handling, no horizontal
    overflow, no clipped text. Long names/addresses/emails wrap naturally.

## Global Responsive Audit Gate (2026-12-03)

```
py -3.14 tests/probe_global_shell_audit.py --json scratch/audit.json
```
Server on `http://127.0.0.1:8933`. For every page × {mobile 390, desktop 1440}:
wheel scrolling actually moves the page, no residual lock, no invisible
blocking overlay, no page-level horizontal overflow, mobile topbar opaque with
no blur, dock never covers a floating action (≥16px gap) and never covers the
last content row, and search controls meet the table above.

Additional gates that must stay green:
`tests/check_ux_copy.py`, `tests/test_teacher_portal_standards.py`,
`tests/test_no_attendance_and_ui_standards.py`, `tests/probe_pagination.py`,
`tests/probe_learning_materials.py`.

## Shared Responsive Controls and Editors (2026-12-03)

These ownership rules supersede earlier 38px control rules and page-owned
scroll-lock implementations.

- `ngis-search.js` enhances only the search field, never a complete filter
  toolbar. `ngis-search.css` owns its single white boundary, 44px height, 8px
  radius, 18px in-flow icon, 14px desktop / 16px phone text, and clear action.
  Inherit the application's current font. Do not append another spec-lock
  stylesheet block or recreate search geometry in `ui-cleanup.css`.
- `data-ngis-search-skip="true"` preserves page-owned search/clear handlers.
  Recognizable search shells still inherit shared geometry without injected
  controls. Do not move a neighboring filter's clear button into the search.
- Every overlay uses `NGIS_SCROLL_LOCK` ownership. `NGIS_MODAL_LOCK` is a legacy
  adapter into that same manager. A body class alone is never evidence of a live
  overlay. Cleanup must preserve visible dialogs and original inline styles.
- Desktop master/detail editors use `.ngis-workspace-panel`, with sibling
  `.ngis-modal-panel__head`, `__body`, and `__foot` sections. Only the body scrolls.
  Call `NGIS_PANEL.open(panel, {onEscape})` after making the panel visible and
  `NGIS_PANEL.close(panel)` after its exit completes.
- Through 1024px, `NGIS_PANEL` mounts editors on body outside transformed page
  ancestors, adopts shared dialog focus/scroll handling, and hides the dock.
  Above 1024px it restores their exact workspace position and releases the
  background lock. Never leave a reserved panel column after close.
- Mobile editor navigation has one contextual Back control; desktop uses Close.
  Use `.ngis-panel-back` / `.ngis-panel-close` for shared responsive visibility.
  Guard closing, switching students and repeated actions during submissions.
- Visual viewport height/offset are published centrally by `modal-system.js`.
  Use `--ngis-overlay-height` and `--ngis-overlay-top`, with dynamic-viewport
  fallbacks, to keep headers and footers reachable when a keyboard opens.
- Never simulate upload percentages or processing stages. When an endpoint
  exposes no progress, display an indeterminate pending state until it responds.
- Preserve secure internal IDs in requests and relationships; never put them in
  report-panel metadata or other visible text.
- The public shell cache is now `ngis-static-v2.2.1`. Activation deletes old NGIS
  shell caches only; user sessions and unrelated caches are preserved.
- Run `node tests/test_search_shared.cjs`,
  `node tests/test_responsive_shared.cjs`, `node tests/test_materials_shared.cjs`,
  and `py -3.14 -m unittest discover -s tests -p test_responsive_source.py`.
  These verify behavior/source integration; they do not certify browser geometry.
- The browser audit accepts `--widths` and `--heights` to cover the requested
  responsive matrix. A blocked run exits nonzero and records `pages_tested: 0`.
  Never reuse earlier screenshots or JSON as evidence for a new implementation.
  Physical iOS Safari/PWA and Android validation remain separate requirements.

### Follow-up navigation and overlay regression contracts

- Search icon detection must recognize glyphs, not any class containing
  `search`. Never remove a results dropdown, loading state or academic result
  content during normalization. Programmatic query changes call
  `NGISSearch.sync(input)` without dispatching another filtering request.
- Each modal owns its focus-return target. A background dialog closing must
  not take focus away from the top dialog; resizing an open editor to desktop
  must not focus its former opener. Restore only connected targets.
- On page restoration, visible retained dialogs and sidebars reacquire scroll
  ownership. Visibility-hidden dialogs must leave both the modal stack and lock.
- `tests/test_portal_navigation.cjs` checks the real shared sidebar/dock objects:
  every target exists, primary portal scopes stay separate, and every mobile
  target selects its own tab. Run it together with `tests/portal-routing.test.py`.
  Do not require the retired Digital ID or superseded dashboard markup in tests.
- Teacher Schedule opens `teacher-timetable.html`. Admin Classes and Grades
  open `admin-classes.html` and `admin-grades.html`. Do not restore nonexistent
  `teacher-schedule.html`, `admin-courses.html` or `admin-reports.html` targets.

### Verification command and evidence

- `py -3.14 tools/verify_responsive.py` is the combined source/API/browser entry
  point. It starts/stops only its own local server, checks browser startup, runs
  isolated material-write workflows and the complete requested viewport matrix.
- `tests/browser_support.py` owns the optional `NGIS_QA_BROWSER` executable
  selection for the shared browser probes. Never alter sandbox/security flags
  or weaken application permissions to get tests running.
- The command saves logs and a machine-readable summary. Failed viewport checks
  capture actual screenshots. Browser failures, timeouts, skipped checks and
  quick runs must never become a complete automated pass.
- `tests/test_verification_runner.py` guards the summary status rules. Physical
  iPhone/PWA/Android verification remains explicitly separate from automation.

## Main Class Display & Priority (Permanent)

The Main Class must always be the primary class shown in general student
information. Additional Classes are secondary. Department-specific academic
workflows must use the relevant class enrollment.

- `student_classes.py` is the centralized resolver. The explicit assignment lives
  in `student_main_classes` in the academic SQLite database, per student and
  academic year. Never derive Main Class from array position, a legacy `class`
  value, a grade, or a preferred department. Missing, inactive or previous-year
  assignments display exactly `Main class not assigned`.
- General dashboards, profiles, account information, directories, search and
  identity cards consume `mainClassLabel` / `mainClass` and the shared
  `assets/js/student-classes.js` component. Other Classes use secondary text or
  an expandable disclosure. Internal student and class keys stay invisible.
- Only verified Admin/Super Admin sessions within the student's authorized
  campus/department scope can change Main Class. Use
  `PUT /api/students/<internal-key>/main-class` with the selected enrollment,
  current revision, academic year and change reason. The assignment and audit
  commit atomically. Principal, teacher, parent and student sessions cannot
  change it; actor headers cannot grant this permission.
- A Main Class change never rewrites enrollments, grades, assignments, exams,
  reports, lessons or timetables. Class-scoped roster responses carry an
  explicit `contextClass`; academic consumers display that enrollment instead
  of the general Main Class. Never replace internal relationships with names.
- Never infer assignments during migration or account creation. Until an
  administrator chooses an active current-year enrollment, the student remains
  unassigned. The schema installer backs up the academic database before its
  first additive migration. Removing an enrollment clears the affected Main
  Class and preserves its revision ledger.
- Reads are uncached. Shared components refresh on save, tab focus, visibility,
  cross-tab notification and a 15-second visible-page interval. Preserve open
  edits; stale revisions/years require a reload rather than silent overwrite.
- Academic year activation normalizes configuration `SY-*` / full-year labels
  to the existing academic year identity through
  `academic_store.sync_current_academic_year`. Insert a missing catalog year
  before setting it current; preserve enrollment and grade foreign keys. Never
  move historical enrollments into a new year to make Main Class selectable.
  New-account forms default to the actual configured current year.
- Keep `py -3.14 -m unittest tests.test_student_main_class` and
  `node tests/test_student_classes.cjs` green. The combined verification runner
  includes both. Source/API checks never substitute for rendered browser or
  physical-device verification.


## Teacher Portal Layout Ownership — 2026-12-05

- The Teacher-only master design prompt governs page layout; preserve every
  module's purpose and all existing academic/upload/approval permissions.
- `teacher-portal.css` owns spacing tokens 4/8/12/16/20/24/32/40px and responsive
  gutters 12px (<375), 16px (375–640), 20px (641–1024), 24px (1025–1439),
  32px (1440+). Page/workspace width is fluid with no per-page cap or padding
  utilities. Dashboard hero and content consume the same gutter.
- `compact-tables.css` alone owns table padding, row/header geometry and text;
  never recreate those dimensions in Teacher CSS. Keep search, status badges,
  pagination, shell navigation and modal/scroll ownership in their shared owners.
- Body alone reserves the mobile dock. Never add a second dashboard/workspace
  reservation. Do not resize or restyle the protected topbar/dock as cards.
- `NGISTeacherPortal.normalizeControls()` adopts Teacher-owned fields through
  `.tp-input`, `.tp-select`, `.tp-textarea`. Preserve values, handlers, required
  and disabled states. Search/shell controls, special inputs and comboboxes keep
  their owners. Use `data-tp-control-skip` for a justified purpose-specific field.
  An explicit non-Teacher role never normalizes on a stale route.
- Header normalization preserves live H1/wrapper IDs and real context nodes;
  omit generic descriptions and retain current class/year context. Preserve the
  authenticated Dashboard greeting and existing approved Quick Access 3D art;
  all functional controls/navigation remain outlined SVGs.
- Run `node tests/test_teacher_controls.cjs` plus Teacher standards, shared search,
  responsive/editor, material cache and navigation regressions. Dependency/source
  discovery and behavior checks do not certify rendered layouts or devices.
- Keep the current bulk wizard and real matching checklist in this layout task.
  Do not connect demo upload code to live workflows or alter backend behavior.
- Read `docs/TEACHER-PORTAL-DESIGN-SYSTEM.md` for the current ownership table.
  Capture new before/after evidence only through actual browser runs; never reuse
  older screenshots or invent a UI score when the browser is blocked.

## Shared Upload Feedback — All Portals (2026-12-05)

- The user's latest directive authorizes the centered responsive live upload
  popup across all upload pages. `assets/js/layout.js` loads
  `upload-feedback.js` and `upload-feedback.css`; the router retains the observer.
- Use one shared popup for real multipart requests and saved encoded profile,
  registration and announcement images. Local selection/preview is not success.
  Keep demo assets isolated; never introduce artificial progress or success.
- Async bulk uploads explicitly own feedback until backend readiness. Preserve
  the matching checklist, manual review, duplicate decisions, permissions,
  Principal approval and Undo. Cancellation requires backend confirmation.
- Upload text and icons stay centered; long filenames wrap inside the card.
  Retain the fixed-overlay aria-busy guard and shared modal/scroll ownership.
- Current public-shell cache: `ngis-static-v2.3.7`. Never cache private uploads.
- Run `test_upload_feedback.cjs`, `test_upload_rollout.cjs`,
  `test_bulk_upload_feedback.cjs`, `test_news_upload_recovery.cjs` and shared
  responsive/material/navigation checks. Source/VM tests do not certify rendered
  browser geometry; use `tests/probe_upload_feedback_live.py` for that gate.

## Mobile Bottom Navigation Contract (2026-12-05)

This fixed component contract supersedes older dock dimensions, clearance
formulas, measurement instructions and small-phone shrinking. Restore the approved appearance; do not
create per-page navigation variants.

- `assets/css/bottom-nav.css` alone owns dock geometry: 64px border-box height,
  minimum and maximum; 48px item height in every state; 24px outlined icons;
  8px track padding; 16px horizontal clearance; 16px bottom offset plus one
  safe-area inset; 999px capsule radius; 480px maximum width; one non-wrapping
  horizontal row. Labels may truncate; the component must never grow vertically.
- The dock/track/items reset inherited padding, margins, aspect ratio and flex
  stretching through component selectors. Desktop and short-viewport hiding
  remain responsive. Fullscreen dialogs, drawers and keyboards hide the dock;
  closing them restores its original geometry and releases only their lock.
- Never write measured DOM height to `--ngis-dock-height` or use a ResizeObserver
  to size the element being observed. Never reserve clearance on nested content.
  Body alone reserves 64px + 16px edge + 16px gap + one bottom safe-area inset;
  hidden/absent dock states release this reservation. Do not infer a visible
  popup merely from a retained backdrop lacking a `[hidden]` attribute.
- The actual `#ngisGlobalNavbar` and retained sticky application headers are
  covered by the mobile white-surface/zero-filter policy in `mobile-shell.css`.
  Keep modal backdrops separate from the header itself. Recheck after SPA loads.
- Roster loading and failures show unavailable statistics, never zero counts.
  Only a successful validated response may show a genuinely empty roster. Derive
  class filters from authorized returned placements; preserve academic-year and
  class permissions. Never move historical enrollments to fill an empty screen.
- Public-shell release cache is `ngis-static-v2.3.7`; private APIs/uploads remain
  uncached. Navigation assets are loaded centrally and survive SPA navigation.
- Run `node tools/verify_mobile_navigation.cjs`. Its inventory covers all shell
  pages; it must report `incomplete` if browser/API verification is blocked.
  `tests/probe_mobile_navigation.py` covers viewport sizes, all active items,
  scrolling, popup hide/restore and a simulated safe-area inset. Source/VM
  assertions do not certify rendered geometry or physical iOS/Android/PWA use.

### Navigation follow-up verification (2026-12-06)

- Center the dock structurally with left/right anchoring and automatic inline
  margins. Do not depend on a translateX transform for layout: the shared
  reduced-motion layer clears transforms. Hide/show transforms are vertical only.
- Shared modal ownership determines whether the dock is hidden. A retained
  `.modal.show` node alone is not evidence of an open popup.
- `tests/probe_navigation_styles.py` renders the real component and local page
  styles in Chrome without API access. Its fixtures must remain clearly separate
  from full application-route, backend and physical-device verification.
- `tools/verify_mobile_navigation.cjs` must accept browser evidence only from its
  unique current run, successful process and complete page/viewport matrix. Failed
  assertions stay failures; stale, partial and missing results must never pass.
- Run `node tests/test_mobile_navigation_runner.cjs` when changing verification
  reporting. No test may label a partial fixture run as a complete pass.

### Roster recovery and academic-year context

- The roster heading and empty state use the academic year returned by the
  authorized API; never hardcode a previous year in the page title context.
- A missing or ambiguous active year is a configuration error for the teacher
  roster, not a confirmed zero. Preserve administrator directory access and
  historical enrollment relationships.
- Loading/error/empty panels use `.ngis-table-state` outside the horizontally
  scrolling `.ngis-table-region`. Recovery controls must remain reachable on a
  narrow screen without horizontal scrolling.
- Shared Teacher workspaces and table cards explicitly own their declared
  column orientation. Essential structural rules cannot depend solely on an
  external utility stylesheet.
- `tests/probe_live_navigation_steps.py` tests real portal routes and the lesson
  dialog, plus isolated browser fault injection for roster failures. External
  dependency errors keep the overall report partial even when these checks pass.

## Teacher Services Hub Retirement and Independent Lost & Found (2026-12-06)

- Teacher Portal must not contain Services Hub: never reintroduce it in sidebar,
  dashboard, help shortcuts, mobile navigation, global search or future pages.
- `services_policy.py` owns the backend restriction. Teacher sessions cannot use
  shared service-request APIs or another portal's Services page. The retired
  Teacher HTML route remains denied even in anonymous previews.
- Preserve Services Hub in Student, Admin, Principal and other authorized portals.
  Shared service-request APIs require an existing authenticated session; existing
  Admin/Principal consumers attach their normal token. Historical requests remain
  intact, including old Teacher requests required by administrative oversight.
- Navigation retirement filters apply to effective published, draft, cached and
  permissions/search views. Keep stored version/audit history. Reject future
  navigation publication that tries to restore Teacher Services Hub.
- Teacher must retain independent Lost & Found navigation and Quick Access.
  `assets/js/lost-found-view.js` is its shared Student/Teacher catalog, detail and
  upload markup. Both use `pages/student/css/student-lost-found.css` and
  `pages/student/js/student-lost-found.js`; role selects the surrounding header
  and existing authenticated API permissions, never a duplicate catalog design.
  Preserve photos, descriptions, locations, collection details and backend data.
- Keep dashboard Quick Access Icons8 3D art, with functional navigation/actions
  using thin outlined SVGs. No empty shortcut cards or placeholder grid cells.
- Never remove shared functionality without checking its consumers and tests.

## Minimal Global Page Titles (2026-12-06)

This section supersedes earlier recommendations for optional generic subtitles
and dashboard supporting paragraphs (including the old `twHeroSub` requirement).

- Every page title and hero section stays minimal: do not render unnecessary
  descriptive paragraphs beneath its title. Remove rendering at the source;
  never hide paragraphs with CSS or a global text-deleting observer.
- `assets/js/hero.js`, the Student hero builder, exam/system/workspace builders
  and dashboard CMS hydration obey this rule, including SPA and future pages.
- Keep titles, icons, dates, Back controls, page actions, search, hero decoration,
  article/lesson descriptions, form instructions, validation/error recovery,
  record references and meaningful academic context. A class name alone or an
  element class/ID never determines whether it is removable.
- Real Main Class and current year context are meaningful data, not generic
  descriptions. Preserve `data-ngis-header-context` and
  `data-ngis-student-classes`. Generic paragraph IDs are not preservation rules.
- The Main Class is always primary in general student information; Additional
  Classes remain secondary. Department-specific academic workflows must use the
  actual enrollment for that department, never Main Class or array position.
  `student_classes.py` remains authoritative; only authorized Admin/Super Admin
  sessions may change Main Class. Never infer or backfill assignments.
- Shared heroes size naturally after description removal. Retain only the space
  needed by real overlapping controls; no fixed empty description heights.
- Run `tools/audit_page_headers.py` and `tests/test_page_title_descriptions.py`.
  The structural source migration and preservation manifest are in
  `docs/audit/title-description-removal.json`; inspect context before reusing it.
- Also run Teacher Services policy, Main Class API/component, portal navigation,
  shared responsive/modal and status-bar checks. Browser evidence must record
  dependency/runtime failures separately; blocked delivery is never full sign-off.

## Teacher Calendar & Timetable Standards (2026-12-06)
- **Single source of truth**: `pages/teacher/teacher-calendar.html` is the canonical Teacher Portal schedule and calendar view (both desktop sidebar and mobile bottom dock link here).
- **Consistent subject colors**: Reuse `window.KSData.getSubjectColor()` (`assets/js/khmer-suite-data.js`) and `SUBJECT_DEFS` (`timetable_models.py`) across all timetable views; never assign random or per-portal colors.
- **Configured periods & breaks**: Render actual configured school days, morning/afternoon shifts, period start/end times, and break/lunch gaps from `/api/timetable/state` — never hardcode times or periods.
- **Clean subject blocks & empty cells**: Use clean rectangular colored blocks (`Subject` / `Class · Teacher Code` / optional `Room`) and plain white empty cells without dashed "Free" boxes or oversized card shadows.
- **Compact rows & workload**: Keep compact row heights (period ~66px, break ~42px, header ~46px) and compute Teaching Hours from actual configured period durations (`p.end - p.start`), hiding Teaching Hours by Class when empty.
- **Authenticated teacher default & backend guard**: Default to the currently authenticated teacher; hide the `Select Teacher` dropdown for regular teachers and enforce teacher-only self-access in `timetable_api.py` (`get_published_teacher`), reserving cross-teacher selection for Admin, Principal, and Super Admin.
- **Day-focused mobile layout**: Below `560px`, render the day-chip selector (`Mon`–`Sat`, NGIS green active state) and vertical period list from the same published timetable data, with `data-ngis-pag-skip` on Monthly Calendar controls.

## Global Responsive Regression Prevention (2026-12-08)
- **Single source of truth for shell geometry**:
  - Bottom navigation (`#ngisChipDock`, `assets/css/bottom-nav.css`): `64px` height, `48px` active pill, `24px` icons, `8px` padding, `16px` horizontal margin, strictly hidden at `>= 1025px`, and never stretched by dashboard card or page-level `.card` / `.active` rules.
  - Dynamic viewport sizing: full-screen mobile overlays, drawers, and sidebars pair `100vh` fallback with `100dvh` (`assets/css/app.css`, `assets/css/mobile-header.css`, `assets/css/design-system.css`).
  - Top safe area: pure `#FFFFFF` `theme-color` and `viewport-fit=cover` across all pages; no `backdrop-filter` blur on topbars.
  - Scroll lock & popups: always use `NGIS_SCROLL_LOCK` and `NGIS_PANEL` (`assets/css/modal-foundation.css`, `assets/js/ux-system.js`) so nested overlays release locks cleanly.
- **Mandatory regression gates before accepting shared UI changes**:
  - `node tests/test_responsive_shared.cjs` (23 lifecycle checks)
  - `python -m unittest tests/test_responsive_source.py` (source isolation contracts)
  - `python tools/check_statusbar.py` (viewport, safe-area & manifest contracts)
  - `python tests/test_global_responsive_regression.py` (10-viewport Playwright matrix across all portals + interactive sidebar/modal lifecycle)

## Lost & Found Photo-First Marketplace (v2.0 — Permanent Lock)
- **Single shared implementation**: `assets/js/lost-found-view.js`, `pages/student/css/student-lost-found.css`, and `pages/student/js/student-lost-found.js` are the canonical renderer, styles and controller for both `student-lost-found.html` and `teacher-lost-found.html`. Never fork a second catalog design. Teacher Services Hub stays permanently removed and backend role permissions remain authoritative.
- **Retired layout**: The promotional hero, “Lost something? Found something?” copy, decorative photo collage, oversized controls card, category thumbnails, duplicate Report Lost/Report Found header buttons, visual freshness chip and duplicate detail Close/footer Close are permanently removed. The page has exactly one primary `Report Item` action.
- **Page order**: compact icon+title header + single Report Item button → toolbar (search, campus, sort, grid/list toggle) → compact icon category strip → All/Lost/Found segmented tabs and ONE result count → photo-first grid → existing pagination. No statistics, banners, subtitles or extra cards.
- **Report action**: Desktop uses `NGIS_MENU.open()` with `Report Lost Item` / `Report Found Item`; mobile (`<= 1024px`) uses `NGIS_SHEET` as a native bottom sheet. Both feed the existing upload workflow; preview, replace, remove and validation must remain intact.
- **Cards & photos**: 1:1 photograph inside a 10–12px radius, status pill (Found/Returned `#176B45`, Lost `#C62828`, Pending Review `#967000`), title max 2 lines, and `Location · Date` only. Descriptions and instructions stay in details. Stored Unsplash URLs resolve to cached local copies under `assets/images/lostfound/`; a genuinely missing or failed image uses a category SVG icon plus a small `No photo` label. Never use an eye icon or invent a photo for a real report.
- **Responsive grid**: `.lf-shell` owns `container-type: inline-size; container-name: lf-shell`. Grid columns are container-driven: 1 at extremely narrow content width, 2 on phones, 3 on tablets/standard desktop, 4 on large desktop, 5 at very wide widths. Category strip is the only horizontally scrolling region; the page itself never overflows.
- **Details & forms**: Desktop detail is a compact `<= 880px` modal with one close control and a single-column fallback when no photo exists. Mobile detail uses `NGIS_FULLVIEW` with native Back, full-screen scroll and dock hidden. Mobile report form uses full-screen `NGIS_SHEET` with fixed header/footer and safe-area padding.
- **Data integrity**: Each card renders by stable `id`/`refId`. Repeated identical titles (for example `9007`–`9010`) are legitimate separate reports and must never be deduplicated by title. Search, filters, sorting, campus scoping and role permissions are unchanged.
- **Regression gate**: `tests/probe_lost_found_marketplace.py` must stay green — 296 checks covering both portals at `320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920px`, plus report menu/sheet, filters, stable IDs, image fallbacks, desktop/mobile details and pagination.

## UI/UX Interaction & Performance Standards (2026-12-10)
- **Balanced headlines & tabular numbers**: Headings use `text-wrap: balance` (`assets/css/design-system.css`); numeric KPIs, dates, times, and pagination counts use `font-variant-numeric: tabular-nums`.
- **Touch targets & shortcut hints**: Small icon buttons (`icon-btn`, modal close buttons, clear buttons) expand their touch hit-area via `@media (pointer: coarse)` `::after` (`inset: -6px`) while keeping icons at `18px`. Desktop keyboard shortcut hints (`.htb-search-kbd`, `.ngis-nav-search-kbd`) are hidden on mobile/touch viewports (`<= 1024px` or `pointer: coarse`).
- **Idempotency protection**: `server.py` enforces `X-Idempotency-Key` deduplication (`30s` bounded cache + in-flight `409` guard) on `POST` mutations; client upload/submission flows (e.g. `student-lost-found.js`) attach per-submission idempotency keys rather than relying solely on disabled buttons.
- **Scope discipline**: Existing `NGISUndo`, `NGISRouter`, `NGISSkeleton`, and `NGIS_SCROLL_LOCK` systems are reused; never add OTP/verification code flows where none exist, and never optimistically confirm sensitive academic mutations (grade submission, report publication, enrollment, deletion).

## Global Motion Design & Microinteraction Standards (2026-12-13 — Permanent Lock)
- **Full specification & 13-technique Applicability Matrix**: Read [`docs/MOTION-DESIGN-SYSTEM.md`](docs/MOTION-DESIGN-SYSTEM.md) before modifying animations or interactive transitions on any page. Development-only interactive sandbox: [`pages/shared/motion-preview.html`](pages/shared/motion-preview.html) (never expose simulated preview actions to production workflows).
- **Centralized engine & tokens**: All microinteractions use `window.NGIS_MOTION` (`assets/js/motion.js` v3.2, auto-loaded by `layout.js`), `assets/css/interactions.css`, and canonical motion tokens in `assets/css/design-tokens.css` (`--ngis-ease-native: cubic-bezier(0.22, 1, 0.36, 1)`, `--ngis-dur-press: 100ms`, `--ngis-dur-hover: 150ms`, `--ngis-dur-menu-in: 190ms`, `--ngis-dur-menu-out: 150ms`, `--ngis-dur-sheet-in: 320ms`, `--ngis-dur-sheet-out: 240ms`, `--ngis-dur-page: 260ms`).
- **Approved techniques (11 of 13)**: Button press (`0.97` scale, disabled excluded), GPU sliding tab indicators (`[data-ngis-sliding-tabs]` / `NGIS_MOTION.initSlidingTabs`, protecting `64px` `#ngisChipDock`), interruptible number counters (`NGIS_MOTION.animateCounter` with `tabular-nums`, never on IDs/dates/editable marks), smooth expanding cards (`.ngis-other-classes` CSS grid collapse + `expandHeight`), interruptible icon morphing (`NGIS_MOTION.morphIcon` + SVG chevron rotation), opt-in contextual expanding buttons (`.ngis-expand-btn`, desktop hover/focus only, never in dense table rows), directional slide navigation (`NGISRouter` forward/back), keyed FLIP animated sorting (`NGIS_MOTION.flipSort` via `data-flip-id`, capped `<= 60` rows), authorized drag-and-drop feedback (Exam Calendar, Timetable Builder, upload dropzones), mandatory interruptible animations across all overlays/tabs/counters, genuine backend-backed 5s Undo (`NGISUndo` / `NGISUI.toast`), plus smooth image fade-in (`NGIS_MOTION.initImageFade` / `.ngis-img-fade`).
- **Intentionally excluded (2 of 13)**: **Mouse Spotlight (06)** (prohibited — conflicts with pure white surface / no-colored-hover-overlay rule) and global **Magnetic Buttons/Cards (05)** (legacy `pointermove` card-tracking loop removed from `motion.js` to preserve stable academic controls and zero continuous mousemove overhead).
- **Accessibility, shell protection & regression gates**: Always honor `prefers-reduced-motion: reduce` (snap counters, disable slides/scales), never apply permanent transforms to shell ancestors of `position: fixed` navigation, and run `python tests/test_motion_system_regression.py` + `python tests/test_global_native_ui_regression.py` + `python tools/check_statusbar.py` before accepting shared motion changes.

## Intelligent Table Design System (2026-12-10 — Permanent Lock)
- **Full specification**: Read [`docs/TABLE-DESIGN-SYSTEM.md`](docs/TABLE-DESIGN-SYSTEM.md) before creating or modifying any table across Teacher, Principal, or Admin portals.
- **Single centralized table standard**: All data tables across Teacher, Principal, and Admin portals inherit `assets/css/compact-tables.css` (`44px` header `#E8F3ED`, `52px` min row height `#FFFFFF`, `8px 16px` cell padding, `14px` body / `12px` secondary, `18px` checkboxes & action icons, `24px` solid semantic pills from `status-badges.css`, `12px` container radius) plus shared `.ngis-id-cell` (36px avatar + name + supporting line), `.ngis-doc-cell` (icon + filename + format/meta), `.ngis-col-num` (right-aligned `tabular-nums`), `.ngis-col-status`, `.ngis-col-date`, `.ngis-col-actions`, and `.ngis-mobile-records` (`<= 767px` compact grouped mobile record rows with zero horizontal clipping and 40–44px touch targets).
- **Combine related info & remove redundancy**: Combine avatar + full name + email/username into one `.ngis-id-cell` (Roster: 6 cols, no separate Email; Admin Users: no separate Username; Teacher Profiles: no duplicate Teacher ID; Reports/Submissions: no `#` or separate photo column; Lessons: combined Document cell; Timetable Monitoring: consolidated 9 cols). Never remove underlying DB or CSV export fields.
- **Contextual actions & status**: Show only meaningful solid semantic status pills (never legacy dot-badges or redundant labels) and state-appropriate row actions (Roster: Eye view; Learning Materials: Edit & Delete only; Reports: `upload` for new / `swapHorizontal` for Replace; Submissions: Review/View/Alert; User Directories: View/Edit/More).
- **Specialized table exceptions**: Gradebooks, examination mark matrices, weekly timetables (`.ks-timetable-grid`), and timetable builders preserve independent academic columns with contained horizontal scroll (`.ngis-matrix-scroll`) rather than collapsing into mobile record lists.
- **Regression gates**: `python tests/test_intelligent_tables_regression.py --base http://127.0.0.1:3000` (9 viewports across Teacher/Principal/Admin) and `python tests/probe_tables.py --base http://127.0.0.1:3000` (`0` violations) must pass before accepting table changes.

## Examination Detail & Editor Panel Architecture (2026-12-10)
- **Self-contained semantic CSS (no Tailwind CDN dependency)**: `pages/teacher/teacher-exams.html` and `assets/css/exam-calendar.css` own all layout, panel, detail view, form, chip, and button classes (`.excal-layout`, `.exed-panel`, `.exed-header`, `.exed-body`, `.exed-footer`, `.exed-detail-*`, `.exed-form`, `.exed-class-chip`, `.exed-btn-*`). Never rely on unbundled utility classes for examination panel structure.
- **Separate Read-Only vs. Editable views**: Submitted, approved, results-processing, results-published, completed, and cancelled examinations render a clean read-only detail view (`#examDetailView`: title, single header status pill, Subject, Department, Examination Type, Date, Time, Room, neutral Assigned Class pills, Instructions, Attachments) — never disabled form inputs or duplicated `View Only` buttons. Create/draft/needs-correction/rejected states use the full editor. The bounded published-schedule exception below may use `#examFormView` only for date, time, room, and instructions; assessment identity, class assignment, and attachments remain locked.
- **No duplicated instructions, controls, or overlapping elements**: Keep zero `"All fields are required unless marked optional."` helper notes inside `<form id="examEditorForm">`, one status badge inside `.exed-header`, one Back action on mobile (`<= 1023px`, hiding desktop Close `×`), and scoped `.exed-field > label` rules so `.exed-class-chip` checkboxes never collide with class names.
- **Responsive panel & calendar resizing**: Wide desktop (`>= 1280px`) uses a `420–480px` sticky right-side split panel with `24px` padding and automatic full-width calendar expansion on close; compact desktop/tablet (`1024–1279px`) uses a slide-over drawer with `.exed-backdrop` so the calendar never gets crushed; mobile (`<= 1023px`) uses a full-screen `100dvh` surface with stationary header/footer, safe-area insets, hidden mobile bottom navigation, and interruptible close timers (`clearTimeout`) that always release scroll locks.
- **Regression gate**: `python tests/test_teacher_exams_panel_regression.py --base http://127.0.0.1:3000` must pass across all 9 viewports (`320px–1920px`) plus related portal exam pages (`student-exams.html`, `admin-exams.html`, `principal-exams.html`).

## Main Class & Other Classes Display Component (2026-12-10 — Permanent Standard)
- **Single centralized component**: `assets/js/student-classes.js` (`window.NGISStudentClasses`) + `assets/css/student-classes.css` own all Main Class and Other Classes rendering across Teacher, Student, Principal, and Admin portals. Future pages and agents MUST reuse `NGISStudentClasses.html(student, { variant })` / `NGISStudentClasses.contextHtml(student, classId)` instead of hand-rolling class markup or `<details>` disclosures.
- **Visual hierarchy & Main Class priority**: Always display Main Class as primary structured two-line text (`Grade 11B` at 14px weight 500, `Khmer Studies Department` at 12.5–13px weight 400) — never flat `Main Class: Department — Grade` strings. When Main Class is unassigned, display `Main class not assigned` and NEVER promote an Additional Class to Main Class. Department-specific academic views (`contextHtml`) display the student's actual enrolled class in that department without an `Other Classes` disclosure.
- **No default browser triangle markers & no oversized pill badges**: Default `<details>`/`<summary>` browser triangles are forbidden. Use `.ngis-other-classes` with `<button type="button" class="ngis-oc-toggle" aria-expanded aria-controls>` and thin outlined 15×15 SVG chevron (`stroke-width="1.5"`) rotating `180deg` smoothly (`200ms cubic-bezier(0.22, 1, 0.36, 1)`). Never wrap Main Class and Other Classes together inside an oversized rounded pill badge or green container box.
- **Contextual variants**:
  - `table` (`ngis-sc--table`): Compact left-aligned table cell & full-width mobile record row; expanding one row animates smoothly (`280ms` expand / `220ms` collapse, interruptible CSS grid-row + fade) without rebuilding the table, disturbing checkboxes, or triggering row-click modals.
  - `popup` (`ngis-sc--popup`): Dedicated full-width **Classes** section inside Student Preview popups (`Main Class` eyebrow + structured grade/department + hairline divider + `Other Classes (N)`). Dead `Message` button removed; `View Full Profile` preserved.
  - `profile` (`ngis-sc--profile`): Structured enrollment block directly on the white profile header card surface (no badge box), with `Main Class` eyebrow and expandable `Other Classes (N)` list.
  - `summary` (`ngis-sc--summary`) & `data-main-compact`: General summaries, Student Portal hero/profile, and single-line topbar chips (`Grade 11B · Department`).
- **Actual enrollment rules**: `Other Classes (N)` counts reflect actual enrollment data, display each Additional Class as its own compact structured row (`Grade` + `Department`), and NEVER render `Other Classes (0)` when a student has no Additional Classes. Respect `prefers-reduced-motion: reduce`, keyboard navigation (`Enter`/`Space`), `aria-hidden`, and `inert` on collapsed panels.
- **Regression gate**: `python tests/test_student_classes_component.py` (all 9 viewports `320px–1920px`, Roster/Popup/Profile/cross-portal smoke, edge cases, rapid clicks, keyboard & reduced-motion) must pass.

## Examination Calendar Drag & Drop Rescheduling (2026-12-10 — Permanent Standard; Published-Schedule Exception 2026-12-20)
- **Server-authorized drag & drop**: On `pages/teacher/teacher-exams.html` (`assets/js/teacher-exams-calendar.js` + `assets/js/ngis-exam-calendar.js` + `assets/css/exam-calendar.css`), only records authorized for the authenticated actor carry `data-draggable="true"` and `[data-exam-drag-handle]`. Teachers may move their own `draft`, `needs_correction`, `rejected`, `submitted`, and `approved` schedules under the existing approval rules. A published record is draggable/editable only for its owning Teacher, while its date is today or later, `result_status` is `not_started`, and no score, non-default attendance, feedback, correction history, or result lock exists. Principal/Admin permissions remain subject to their existing role/status gates. The API enforces these conditions; client state is not authority.
- **Bounded post-publication correction**: A qualifying Teacher may update only exam date, start/end time, room, and instructions, using the existing `PUT /api/exams/simple/<id>` record. Title, subject, department, exam type, campus, assigned classes, attachments, exam ID, lifecycle/approval/result states, roster, and result rows remain unchanged. Assessment identity or class-scope changes return `409` and require Principal review. A published exam that has passed or has academic activity cannot be rescheduled/cancelled through this Teacher workflow.
- **Safe removal and cancellation**: Published future schedules with no academic activity may be cancelled by their owning Teacher; cancellation keeps the exam and every roster/result row, removes the schedule from the Student calendar query, and can be undone only after conflict revalidation. The Teacher “Archive” action is a reversible soft archive (`status='deleted'`) for eligible draft/returned/rejected/cancelled records only. It never physically deletes the exam, result rows, attachments, or audit history; it is blocked if academic activity exists. The legacy `DELETE /api/exams/<id>` route must retain these protections and must never cascade-delete student results.
- **Proposed preview → explicit confirmation**: Dropping onto a valid weekday (`.exam-date-row[data-date]` with `data-weekend="false"`) creates an unsaved visual preview (`.is-reschedule-preview`) and opens `#examRescheduleModal` (**Reschedule Examination**) showing Previous date, New date, time/room context, any Principal approval notice (`approved` → `submitted` re-review), and class/subject+type/room/teacher conflict validation. For eligible published records, the modal explains that the correction remains published and updates in the Student calendar on its next successful load. The API rejects invalid dates/times, weekends, and scheduling conflicts. Dropping on the original date or an invalid date returns the card without a write.
- **Real persistence, shared toast & server-backed Undo**: Saves persist to SQLite through the existing `PUT /api/exams/simple/<id>` endpoint, update the calendar in place, and show the shared toast. `undoAvailable` exposes the existing five-second Undo affordance backed by `POST /api/exams/simple/<id>/undo-update`, which revalidates conflicts and refuses to overwrite a later change. Failed writes restore the original visual position and show an error. Archive Undo restores the archived status in place; cancellation Undo revalidates the original slot. No workflow may claim push/email notification delivery: audit entries are not notifications. Student calendar visibility reflects stored state on the next successful read.
- **Accessible & mobile alternatives**: Mobile touch uses the dedicated drag handle (`touch-action: none`) or controlled long-press so ordinary vertical scrolling is never blocked; the card's `•••` popover provides keyboard/mobile **Move to Date…** via `#exresDateInput`. The schedule-only published editor uses locked assessment fields with only safe schedule fields enabled. Respect `prefers-reduced-motion: reduce`.
- **Reusable modal state**: `#examRescheduleModal` must clear `disabled` and `aria-busy` from its Save/Cancel buttons and restore the `Save Changes` label both when opening and when closing (`resetRescheduleBusyUI`). Global `[aria-busy="true"]` styles apply `pointer-events:none`, so a stale busy flag from one successful save would silently block every later Move to Date / drag confirmation in the same session without any visible error. Reuse this cleanup pattern for other long-lived confirmation modals.
- **Regression gates**: `py -3.14 -m unittest tests.test_simplified_exams -v`, `py -3.14 tests/test_exam_drag_drop_reschedule.py`, `py -3.14 tests/test_teacher_exams_panel_regression.py --base http://127.0.0.1:3000`, `py -3.14 tests/test_teacher_api_authz_live.py`, `py -3.14 tests/probe_teacher_exam_drag_live.py`, and `py -3.14 tests/test_teacher_published_exam_management.py` must pass. The API and live suites cover published correction limits, ownership, cancellation, archive/Undo, academic-data preservation, Student visibility, repeated reschedules, and the published editor across the responsive viewport matrix. Run browser suites sequentially; concurrent runs can exhaust the dev server's `auth_ip_limit` (30/minute) and produce infrastructure-only HTTP 429 console noise.

## Global Native-Style UI/UX Design System (2026-12-13 — Permanent Lock)
- **Single centralized architecture**: `assets/css/native-ui.css?v=1.2` + `assets/js/native-ui.js?v=1.1` (auto-loaded across ALL portals by `assets/js/layout.js`), documented in `docs/NATIVE-UI-DESIGN-SYSTEM.md`, plus canonical spacing/motion/padding tokens in `assets/css/design-tokens.css` (`--ngis-space-1..10`, `--ngis-page-pad-xl..xs`, `--ngis-control-h: 44px`, `--ngis-row-h: 52px`, `--ngis-row-h-tall: 64px`, `--ngis-radius-sheet: 22px`, `--ngis-ease-native: cubic-bezier(0.22, 1, 0.36, 1)`).
- **6 Permanent Native Design Rules**:
  1. **Native-style tab bar**: Protect `#ngisChipDock` (`assets/css/bottom-nav.css`) at `64px` height, `48px` active pill locked to official NGIS Forest Green `#176B45` across all 5 portals (never overridden by portal `--color-primary`), `24px` icons, `8px` padding, `16px` margin, strictly hidden `>= 1025px`. Never let page card styles stretch or obscure it.
  2. **Native-style Back button**: `.ngis-mobile-back-btn` (`NGISBackNav`) and contextual back controls (`.ngis-native-back`, `.ngis-panel-back`, `.art-back-btn`, `.ld-back-btn`, `.sr-mobile-back-btn`, `.bw-back-btn`, `.exed-back-btn`) MUST render as clean, borderless leading chevrons (`#176B45` on light surfaces, `#FFFFFF` on dark hero headers), `>= 44×44px` mobile touch target, zero outlined pill border, zero duplicate Back/Close buttons.
  3. **Native-style mobile bottom sheets (`window.NGIS_SHEET`, `NGIS_SHEET.openFilters` & `.ngis-mobile-sheet-backdrop/.ngis-mobile-sheet-card`)**: Pure white bottom sheets (`22px` rounded upper corners, subtle grab handle, circular soft-gray `×` close button, `320ms` slide-up / `240ms` slide-down, safe-area padding, swipe-down dismissal that never fights inner scroll and respects `onBeforeClose()` for unsaved changes) on mobile (`<= 640px`) for short item details, grouped filter sheets (`Apply Filters` CTA), and compact confirmations (`#studentDetailModal`, `#examRescheduleModal`). Keep long forms full-screen (`ngis-modal-panel--form`) and destructive alerts centered (`ngis-modal-panel--compact`).
  4. **Native-style contextual menus & compact mobile filter bar (`window.NGIS_MENU` + `.ngis-mob-filter-bar`)**: Pure white floating menu (`12px` radius, hairline border, `40–44px` items, green trailing checkmark on selected item, viewport-edge clamping, keyboard `ArrowUp`/`ArrowDown`/`Home`/`End`/`Escape`, focus return). On dense mobile filter pages (`teacher-roster.html`), replace stacked `<select>` walls with a 2-button `.ngis-mob-filter-bar` (`Filters` → `NGIS_SHEET.openFilters`, `Sort` → `NGIS_MENU.open`). Overlapping `select + .material-symbols-outlined.pointer-events-none` duplicate chevrons are globally suppressed.
  5. **Grouped list architecture (`.ngis-grouped-section > .ngis-grouped-list > .ngis-grouped-row`)**: Consolidate related settings/profile/account rows (`admin-settings.html`, `teacher-profile.html`, `student-profile.html`, `principal-profile.html`) into one clean white `12px`-radius container (`52px` min single-line / `64px` two-line, `16px` horizontal padding, `20px` leading icon on transparent surface, `12px` icon-to-text gap, `#EEF2EF` inset dividers, trailing `16px` chevron ONLY on navigable rows `.ngis-grouped-row--nav`). Preserve photo-first marketplace grids (Lost & Found), editorial news layouts, Icons8 3D Quick Access, and subject-colored timetables.
  6. **Unified Material Symbols Outlined icon system**: Functional UI icons exclusively use Material Symbols Outlined ligatures (`action-icons.js`, `FILL 0`, `wght 400`, `opsz 24`, clean transparent icon surfaces). Zero raw UI emoji characters across `pages/` and `assets/js/`.
- **Regression gates**: `python tests/test_global_native_ui_regression.py` (10 viewports + mobile landscape across all 5 portals + interactive Back/Sheet/Filter-Sheet/Menu/Grouped-List/Dock-Color/Profile/Icon-hygiene checks) and `python tools/check_statusbar.py` must pass before merging shared UI changes.

## Global Mobile Pull-to-Refresh & Content Reconciliation Standard (2026-12-13 — Permanent Lock)
- **Single centralized architecture**: `assets/js/mobile-refresh.js` + `assets/css/mobile-refresh.css` (auto-loaded across ALL portals by `assets/js/layout.js`), documented in `docs/MOBILE-REFRESH-SYSTEM.md`, with tokens in `assets/css/design-tokens.css` (`--ngis-ptr-detect: 10px`, `--ngis-ptr-threshold: 72px`, `--ngis-ptr-max-pull: 112px`, `--ngis-ptr-indicator-size: 26px`, `--ngis-ptr-dur-new: 260ms`, `--ngis-ptr-ease: cubic-bezier(0.22, 1, 0.36, 1)`).
- **Three Mandatory Reference-Video Rules**:
  1. **Respond at once**: Immediate visual feedback on downward pull at top scroll boundary (`<= 1024px`) with logarithmic resistance and thin NGIS green `#176B45` circular SVG indicator (never blue, never full-screen blocking spinner).
  2. **Say when**: Live relative timestamp (`.ngis-ptr-freshness`: `Updated just now`, `Updated N min ago`) paired with an accessible keyboard/tap refresh trigger — updated **only** on genuine refresh success and preserved on failure/cancellation.
  3. **Slide the new in (`NGIS_REFRESH.reconcileList`)**: Stable-ID reconciliation inserts genuinely new records in their exact sorted/filtered position with a `260ms` slide-and-fade entrance (`.ngis-ptr-item-enter`) and optional temporary `.ngis-ptr-new-pill`, updates changed rows in-place, collapses removed rows, and never re-animates unchanged items.
- **Permanent Rules**:
  - All eligible mobile pages MUST reuse `window.NGIS_REFRESH` — never create duplicate per-page pull-to-refresh implementations.
  - Every new mobile page MUST be classified (`Category A` full, `Category B` context-aware, or `Category C` protected via `data-ptr="disabled"`).
  - **Never** use `location.reload()` or full-page reloads for application refresh; **never** reset active search, filters, tabs, sort, or pagination unnecessarily.
  - **Never** interrupt unsaved forms (`NGISBackNav.isDirty()`, `[data-dirty="true"]`), open modals/sheets/menus, active uploads, or drag-and-drop gestures.
  - **Never** move, stretch, or resize `#ngisChipDock` (`64px`), topbar, sidebar, or pure-white `#FFFFFF` top safe area during pull-to-refresh.
  - **Regression gate**: `python tests/test_mobile_refresh_regression.py` must stay green.

## Student Assignments & Tasks Standard (v3.0 — Permanent Lock)
- **Single source of truth**: `pages/student/student-assignments.html` + `assets/css/student-assignments.css` (v3.0) + `assets/js/student-assignments-store.js` (v3.0) + `assets/js/student-assignments-ui.js` (v3.0) + `assets/js/motion.js` sliding-tab engine. Complete specification: [`docs/design-system/student-assignments.md`](docs/design-system/student-assignments.md).
- **Mandatory Permanent Rules**:
  1. **Four-Tab Navigation (`All` Default)**: MUST include `All`, `To Do`, `Submitted`, and `Graded` with live scoped counts calculated from `NGIS_STUDENT_ASSIGNMENTS.getCounts(scope)`. `All` is ALWAYS the default initial tab (unless a valid `?tab=` URL param restores state). Never hardcode counts or duplicate assignments.
  2. **Self-Protected Segmented Control**: `.sa-tabs` MUST keep `position: relative` and `.sa-tabs > .ngis-seg-indicator` MUST stay `position: absolute` (and `motion.js` `syncSlidingTabs` MUST always add `.ngis-has-slider` + re-init on `ngis:page-enter`). Never render an empty first segment or misaligned indicator on direct load or SPA navigation.
  3. **Contextual Row & Card Interactivity**: Every assignment row, card, and chevron MUST be interactive via the single centralized `openAssignment(id)` router: `To Do`/`Overdue` → **Assignment Details**; `Submitted` → **Submission Details (`Submission` tab)**; `Graded` → **Submission Details (`Feedback` tab)**. Never leave decorative chevrons or non-functional rows.
  4. **Compact Container-Aware To Do Cards**: `@container sa-content (min-width: 680px)` adapts 1–2 columns automatically when the desktop sidebar toggles. Entire card opens Assignment Details; keep ONE green primary `Submit Assignment` (or `Submit Late Work`) button — never use a red button for overdue items (red is strictly for the `Overdue` badge/text), and never restore the redundant `View Assignment` button.
  5. **Desktop 5-Rule Compact Tables & Mobile Grouped Lists**: Desktop (`>= 768px`) renders 5-rule compact tables for `All`, `Submitted`, and `Graded` (combining Title + Subject in the Assignment column, right-aligned tabular `Score`, `—` for ungraded). Mobile (`<= 767px`) replaces desktop tables with structured grouped lists (`.sa-mobile-list`) — never render clipped desktop tables on mobile.
  6. **SPA-Safe Body-Mounted Popups**: `#saModalBackdrop` MUST be ensured on `document.body` via `ensureModalShell()` and cleaned up on `ngis:page-destroy` with single guarded listener registration (`window.__NGIS_SA_LISTENER_BOUND`) so `NGISRouter` SPA navigation never drops popups or binds duplicate listeners. Desktop uses centered modals (`680px`); mobile (`<= 640px`) uses native bottom sheets (`22px` top radius, fixed `Close` footer, hiding `#ngisChipDock`, locking scroll).
  7. **Complete Submission Details & Honest States**: Submission Details MUST contain working `Submission`, `Instructions`, and `Feedback` tabs. Ungraded records MUST NEVER display fake `0/100` scores or fake feedback. Submitting saves locally (`ngis_demo_student_assignments_v3`), updates counts across all 4 tabs, keeps the record in `All`, and transitions cleanly through `Assignment Submitted!` confirmation → `Submission Details` (zero stacked modals).
  8. **Academic Scope, Global Motion & Frontend-Only DEMO**: Respect `?dept=` and `?classId=` URL parameters across ALL four tabs (including `All`). Reuse global motion tokens for directional tab transitions and popup animations. Never introduce backend dependencies into the frontend-only DEMO.
  9. **Regression Gate**: `python tests/test_student_assignments_regression.py` (11 viewports `320px–1920px` + landscape + sidebar toggle + SPA navigation + full E2E workflow) must stay green.

## Other Classes Dropdown & Global Dropdown Positioning Standard (v3.0 — Permanent)
> **PERMANENT RULE**: All **Main Class** and **Other Classes** displays across **Student**, **Teacher**, **Admin**, **Principal**, and **Super Admin** portals MUST use the centralized component [`assets/js/student-classes.js`](assets/js/student-classes.js) (`window.NGISStudentClasses` v3.0) + [`assets/css/student-classes.css`](assets/css/student-classes.css) and global floating layer [`assets/js/native-ui.js`](assets/js/native-ui.js) (`NGIS_MENU` / `NGIS_SHEET`). Complete specification: [`docs/design-system/dropdowns-and-class-display.md`](docs/design-system/dropdowns-and-class-display.md).

1. **Academic Hierarchy**: Main Class is always primary; Additional Classes are always secondary (`Other Classes (N)`). Never promote an Additional Class when Main Class is missing (`Main class not assigned`). Hide the trigger when `0` additional classes exist. Department-specific pages display exact department enrollment via `NGISStudentClasses.contextHtml()`.
2. **Trigger Design**: Clean `#FFFFFF` bordered button (`1px solid #DDE5E0`, `8px` radius, `padding: 0 12px`, flush-left with zero negative margins, no shadows, no green hover wash), `34px` compact table / `36px` standard / `44px` minimum mobile touch target, thin `16px` outlined SVG chevron (`stroke-width: 1.5`) rotating `180deg` (`180ms`) with `#176B45` active accent. Strictly Regular (`400`) and Medium (`500`) weights only.
3. **Context-Aware Presentation**:
   - **Desktop Tables (`variant: 'table'`, `>= 768px`)**: Body-mounted anchored floating popover (`.ngis-oc-popover`, `220–300px`, max-height `320px`, `z-index: var(--ngis-z-menu, 980)`) that never expands table row heights, never clips inside `.overflow-x-auto` containers, and automatically flips above the trigger when near the bottom viewport edge.
   - **Profiles, Popups & Short Mobile Lists (`1–3` classes)**: Smooth inline expandable section (`.ngis-oc-collapse`) directly beneath Main Class.
   - **Mobile Long Lists (`4+` classes) & Class Selection (`<= 640px`)**: Shared native-style bottom sheet (`window.NGIS_SHEET`) with drag handle, `Other Classes` title, close icon, bottom safe-area support, scroll lock, and `#ngisChipDock` hidden while open.
   - **Compact Single-Line Headers/Subbars**: Use `data-main-compact` (never inject an expandable trigger into narrow topbar account menus or breadcrumb bars).
4. **Read-Only vs Selectable Semantics**: Read-only `Other Classes` lists render non-interactive `<li>` rows (academic SVG icon + Department + Class + `1px` dividers, zero random department colors) and NEVER mutate enrollments. Interactive class pickers MUST use `NGISStudentClasses.openClassSelector()` (`NGIS_MENU` with `#176B45` checkmark / mobile `NGIS_SHEET`).
5. **Global Dropdown Lifecycle & Clipping Prevention**: Both `.ngis-oc-popover` and `NGIS_MENU` mount on `document.body`, enforce single-open behavior, track scroll in capture phase (`document.addEventListener('scroll', ..., true)`), clamp width/height to viewport, close on outside click / `Escape` (restoring focus to trigger) / SPA navigation (`popstate`, `hashchange`, `ngis:navigate`, `ngis:page-destroy`), respect `prefers-reduced-motion`, and work cleanly in frontend-only DEMO mode without backend dependencies.
6. **Regression Gate**: `python tests/test_student_classes_component.py` (10 viewports `320px–1920px`) must stay green.

## Student Dashboard Responsive Architecture Standard (v3.0 — Permanent)
> **PERMANENT RULE**: The Student Portal Dashboard ([`pages/student/student.html`](pages/student/student.html)) MUST preserve the container-aware responsive architecture documented in [`docs/design-system/student-dashboard.md`](docs/design-system/student-dashboard.md).

1. **Welcome Hero Alignment & Formatting**: `.workspace-hero-body` MUST share the same `1360px` container alignment and horizontal padding (`32px` desktop / `24px` tablet / `16px` mobile) as `.workspace-shell` with zero extra left offset on `.workspace-hero-text`. Display Main Class inline with an explicit separator (`Grade 10A · Khmer Studies Department`) and reuse `NGISStudentClasses` (`data-main-variant="table"`) so `Other Classes (N) ⌄` opens an anchored floating popover on desktop (never expanding the hero) and a clean inline list on mobile.
2. **School Illustration**: `.workspace-hero-art` MUST sit as a flex sibling (`max-width: min(340px, 38%)`, `object-fit: contain`) on `>= 860px` (never overlapping welcome text) and hide cleanly at `<= 859px`.
3. **Container-Aware Quick Access & Dashboard Deck**: `.workspace-shell` owns `container-type: inline-size; container-name: ws-shell;`. Quick Access MUST use a responsive grid (`5` cols `>= 820px`, `3` cols `540–819px`, `2` cols `< 540px` — never a clipped horizontal scroll strip). `.workspace-deck-3col` MUST adapt by container width (`3` cols `>= 1020px`, `2` cols `680–1019px` with Announcements spanning full-width below, `1` col `< 680px`) so opening/closing the desktop sidebar never squeezes 3 narrow columns.
4. **Centralized Tasks & Enrollment Parity**: Tasks & Deadlines MUST read live from `window.NGIS_STUDENT_ASSIGNMENTS` (`Upcoming`, `Past`, `Overdue` with fade-out → swap → fade-in transitions and zero hardcoded stale counts) and open the shared `window.NGIS_SA_UI` assignment/submission modals; Today's Classes and My Classes MUST match the student's actual demo enrollment (`Grade 10A`) with natural subject wrapping; mobile uses natural task list height and `96px` bottom clearance above `#ngisChipDock`.
5. **Regression Gate**: `python tests/test_student_dashboard_regression.py` (10 viewports `320px–1920px` + landscape + sidebar toggle + interactive checks) must stay green.

## Global Custom Select Dropdown Standard (`NGISSelect` v1.0 — Permanent)
> **PERMANENT RULE**: Never render unstyled OS-native HTML `<select>` dropdown popups anywhere in NGIS-SYSTEM (across **Student**, **Teacher**, **Admin**, **Principal**, **Super Admin**, **Shared**, and standalone modal pages). Every single-select `<select>` MUST use the centralized custom dropdown engine [`assets/js/ngis-select.js`](assets/js/ngis-select.js) (`window.NGISSelect`) + [`assets/css/ngis-select.css`](assets/css/ngis-select.css), auto-loaded globally by `assets/js/layout.js`. Complete specification: [`docs/design-system/dropdowns-and-class-display.md`](docs/design-system/dropdowns-and-class-display.md).

1. **Zero OS-Native Popups & Collision-Free DOM**: `NGISSelect` automatically upgrades all static and dynamically-injected single `<select>` elements (via `MutationObserver` + `ngis:page-enter`) using the collision-free `.ngis-dd*` namespace (never colliding with legacy `.ngis-select` styles). Opt out only for specialized multi-selects or explicitly marked `[data-ngis-select-skip="true"]`.
2. **Visual & Brand Spec**: Rounded trigger (`10px` radius) with subtle `1px solid #E1E9E3` border, `#FFFFFF` surface, rotating thin `16px` outlined SVG chevron (`stroke-width: 1.5`), soft `#176B45` focus ring, `min-height: 44px` desktop and mobile, `padding: 0 14px`, `font-size: 14px` weight `500`, `gap: 10px`. Desktop (`>= 640px`) opens a body-mounted detached popover (`12px` radius, `1px solid #E1E9E3` border, soft elevation shadow, smart bottom-edge flip, `min-width: 220px` / `max-width: 320px`, `max-height: 340px`, `8px` gap from trigger). Option items use `#F2F7F4` sage hover and `#E8F3ED` emerald selected fill with `#176B45` medium text (`font-weight: 500` — strictly NO bold) + thin SVG checkmark — **zero OS-default blue highlight**. Optional `.ngis-dd-count` count indicator separated from label (smaller, neutral `#64746A`, turns `#176B45` when active).
3. **Automatic Built-in Search (`8+` Options)**: Any dropdown with `8` or more options automatically renders an inline search filter (`data-ngis-search-skip="true"`) inside the popover/sheet with instant filtering, clear trigger, and empty state.
4. **Mobile Bottom Sheet (`< 640px`)**: Triggers maintain `>= 44px` touch targets; opening renders a smooth slide-up native bottom sheet (`22px` top corners, swipe-to-dismiss handle, header title, close button, `>= 48px` option rows, `env(safe-area-inset-bottom)` clearance, scroll lock, and `#ngisChipDock` hiding via `body.ngis-dd-sheet-open`).
5. **Two-Way Sync, Accessibility & Single-Open Coordination**: Keeps native `<select>` synchronized for `FormData`, `change`/`input` events, form `reset`, programmatic `.value` / `.selectedIndex` updates, and dynamic `<option>` mutations; provides full ARIA combobox/listbox roles and keyboard navigation (`ArrowDown`/`ArrowUp`/`Home`/`End`/`Enter`/`Space`/`Escape`/type-to-select); coordinates single-open behavior with `NGIS_MENU`, `NGIS_SHEET`, and `NGISStudentClasses` and auto-closes on SPA navigation.
6. **Regression Gate**: `python tests/test_ngis_select_regression.py` must stay green alongside `tests/test_student_classes_component.py` and `tests/test_global_native_ui_regression.py`.
## Teacher Dashboard Responsive Architecture Standard (v2.0 — Permanent)
> **PERMANENT RULE**: The Teacher Portal Dashboard ([`pages/teacher/teacher.html`](pages/teacher/teacher.html)) MUST remain a clean, compact daily teaching overview following [`docs/design-system/teacher-dashboard.md`](docs/design-system/teacher-dashboard.md).

1. **Overview Philosophy & Compact Welcome**: Keep the welcome section compact (date, time-aware teacher greeting matching the active user, single `mobile-refresh.js` freshness indicator, ONE primary `Grading Queue` CTA + compact contextual `More` menu holding *Lesson Plans*, *Digital Faculty ID*, and *Full Timetable*). Never stack 3 large buttons on mobile, never display full announcement paragraphs or verbose stat subtitles, and never restore Services Hub.
2. **Container-Aware Quick Access (No Overview Stat Strip)**: `.tw-shell` owns `container-type: inline-size; container-name: tw-shell;`. Do not render the legacy `#twStats` overview statistics strip above Quick Access. Quick Access preserves all 8 approved Icons8 3D shortcuts in 8 columns (`>= 1040px`), 4×2 (`400–1039px`), 3 columns (`360–399px`), or 2×4 (`< 360px`) with discreet footer attribution.
3. **Two Independently Stacked Workspace Columns (60% / 40%)**: Wide desktop (`>= 880px` container) stacks *Today's Classes*, *Pending Actions*, and *Upcoming Examinations* in the 60% main column and *Principal Updates*, *Academic Reports*, and *School Announcements* in the 40% side column — never force 6 cards into a rigid 3-column grid with blank vertical voids. Below `880px`, flatten into one prioritized mobile column (`Today's Classes → Pending Actions → Principal Updates → Upcoming Examinations → Academic Reports → School Announcements`).
4. **Permanent Zero-Overlap Rows & Section Headers**: Reuse `.tw-sec-head` (inline count attached to title, wrapping action link without overlap) and block-level `.tw-row-info` (`min-width: 0`) so subject names, class/room subtitles, status pills, and chevrons never concatenate or bleed outside cards. Academic Reports uses ONE primary green published progress bar (`X of Y published · Z% complete`) + 4 compact count rows.
5. **Frontend-Only Local DEMO & Regression Gate**: Compute all counts and previews from one consistent local dataset (zero `/api/teacher/*` dependency), support pull-to-refresh without interrupting active modals, and keep `python tests/test_teacher_dashboard_regression.py` (12 viewports `320px–2560px` + landscape + sidebar toggle + long-text & empty-state stress checks) green.

## Global Native Mobile Experience Standard (v2.0 — Permanent)
> **PERMANENT RULE**: Every portal (**Student**, **Teacher**, **Principal**, **Admin**, **Super Admin**, and **Shared**) MUST adhere to native iOS/Android mobile interaction principles documented in [`docs/design-system/native-mobile.md`](docs/design-system/native-mobile.md) using shared centralized components — never build ad-hoc page-specific mobile dialogs, dropdowns, or navigation bars.

1. **Navigation & View-State Restoration (`assets/js/ngis-router.js`)**: Maintain one stable shell via SPA navigation; Back/Forward (`popstate`) restores scroll position (with bounded user-interruptible retries), active tab selection, and search/filter values. Dynamic page modules must mount on `ngis:page-ready` and tear down overlays on `ngis:page-destroy`.
2. **Bottom Tab Bar Contract (`assets/css/bottom-nav.css`)**: Single `#ngisChipDock` (`64px` height, `48px` active chip, `24px` icons, `16px` margin, `16px + env(safe-area-inset-bottom)` bottom offset) visible on `<= 1024px`, hidden on `>= 1025px`, short landscape (`max-height: 480px`), and whenever sheets, full-screen views, or the virtual keyboard are open.
3. **Bottom Sheets vs. Full-Screen Views (`assets/js/native-ui.js`)**: Use `NGIS_SHEET.open` / `openFilters` (`22px` upper radius, drag handle, swipe-down dismiss) for short filters, sorting, contextual actions, and quick previews. Use `NGIS_FULLVIEW.open` / `NGIS_SHEET.openFullScreen` (sticky native Back header, scrollable body, sticky safe-area footer, unsaved-changes guard) for long forms, editors, and complex workflows.
4. **Segmented Tabs, Menus & Anti-Zoom Forms (`assets/css/native-ui.css`, `assets/js/ngis-select.js`)**: Segmented controls inherit `.ngis-seg-slider` (`240ms`, `>= 40–44px` mobile touch target); menus/selects reuse `NGIS_MENU` and `NGISSelect`; all visible mobile inputs/textareas/selects (`<= 768px`, including `#sidebarSearchInput`) enforce `font-size: 16px !important` to prevent iOS auto-zoom, with automatic `inputmode` / `enterkeyhint` / `autocomplete` hints and `visualViewport` keyboard protection (`--ngis-kb-inset`, `--ngis-vvh`, `body.ngis-kb-open`).
5. **Grouped Mobile Lists, Safe Areas & Regression Gate**: Ordinary tables adapt cleanly to compact grouped rows on mobile while academic matrices preserve bounded horizontal scroll; all pages declare `viewport-fit=cover` and respect `prefers-reduced-motion`. Keep `python tests/test_native_mobile_architecture.py` (all 5 Mandatory Native Experience Tests across all 5 portals and `320px–1440px` + landscape) green.

## STRICT UI RULE — Dropdown & Select Trigger Boxes (NGISSelect v2.0 — Permanent)
> **PERMANENT RULE**: All dropdown triggers, filter select boxes, and dense toolbar selectors across every portal MUST use the centralized two-variant `NGISSelect` v2.0 system ([`assets/css/ngis-select.css`](assets/css/ngis-select.css) + [`assets/js/ngis-select.js`](assets/js/ngis-select.js)).

1. **NEVER** create custom ad-hoc rounded pill boxes or unenhanced native `<select>` elements for filters or toolbars.
2. **ALWAYS** use **Variant A (`.ui-select-trigger`)** for filter/page controls (`10px` radius, `#FFFFFF` surface, `1px solid #E1E9E3` border, subtle elevation, `44px` height desktop and mobile, `padding: 0 14px`, `font-size: 14px` weight `500`, thin `16×16` outlined SVG chevron rotating `180deg` (`200ms`), soft emerald active state `.is-active` `#ECFDF5` / `#A7F3D0` / `#065F46` whenever a filter is applied, optional separated `.ngis-dd-count` indicator).
3. **ALWAYS** use **Variant B (`.ui-select-trigger--ghost` / `data-select-variant="ghost"`)** for dense editor and ribbon toolbars (`Heading 1`, `100%`, font family, alignment, line spacing, mode) — borderless by default (`44px` height, `10px` radius, `padding: 0 14px`, `font-size: 14px` weight `500`, `#F7F9F7` hover, `#ECFDF5` open tint with `#176B45` border), separated by crisp `1px × 18px` `#E1E9E3` vertical dividers inside a single horizontal ribbon.
4. **NEVER** cap non-block filter triggers with narrow hardcoded `max-width` values or allow labels to awkwardly truncate mid-word (e.g., `Modified (Ne...`). Keep `width: auto; min-width: fit-content; white-space: nowrap;` and concise scannable labels (`Sort: Newest`).
5. **Count indicator**: Use `.ngis-dd-count` span separated from the main label — smaller typography (`11.5px`), neutral `#64746A` text, turns `#176B45` when active/filter-applied, never in parentheses, never an oversized circular badge. Hide when count is `0` or irrelevant.

---

## Student Academic Reports & Records — Document Library (v2.0 — Permanent Lock)
> **PERMANENT RULE**: `pages/student/student-grades.html` is a clean **academic document library**, not a dashboard. The old green banner, date-above-title, academic statistics cards (Term / Year / Class / Department / Enrollment Status), duplicate "Academic Records Library" heading, per-row View/Download buttons, and permanently visible two-panel viewer are **permanently retired**. Do not reintroduce them.

1. **Page structure (only these five blocks)**: (1) `h1.sr-page-title` + compact `.sr-page-context` enrollment line; (2) `.sr-toolbar` with search + academic-year select; (3) one `.ngis-segmented.sr-tabs` [data-ngis-sliding-tabs] control — All / Monthly / Semester / Annual, All default; (4) grouped `.sr-records` list; (5) on-demand viewer outside `<main>`. `HERO_CONFIG.showHeroBody = false` — topbar only, no banner. Existing page background, no large wrapper card.
2. **Typography**: inherit the approved global font stack (Plus Jakarta Sans / Kantumruy Pro); no page-local `font-family`. Title `29px` desktop / `27px` tablet (768–1023) / `23px` mobile, weight 500. Document titles `15.5px` desktop / `15px` mobile; secondary `12.5–13px`; controls `14px`. Weights limited to 400/500. NOTE: `design-system.css` forces `h1` to `28px !important` — `.sr-page-title` is explicitly excluded from that rule via `:not(.sr-page-title)`; keep that exclusion.
3. **Data & filtering**: fetch `/api/student/academic-reports` once, then filter **client-side** so category counts always agree with the selected year and search query. Search matches title, reporting period, and file name. Group rows by academic year; `64–76px` rows that wrap long titles; whole row is the click target with a right chevron. Compact department-specific class in the context line — never substitute the Main Class. Only the current demo student's published documents may appear.
4. **Viewer**: no document loads on page load. Clicking a row opens a centered popup `<= 1000px` wide, `<= 90dvh` tall, fixed header, scrollable body, close button top-right. Desktop Back button stays hidden (`.sr-viewer-back { display: none !important; }` — global button rule forces `inline-flex !important`). Mobile (`<= 767px`) opens a true full-screen `100dvh` viewer with native Back, clamped 2-line title, Download + Close; Print is hidden on mobile (`#srViewerPrint { display: none !important; }`). Viewer title is `16.5px` desktop / `14.5px` mobile via `html body h2.sr-viewer-title` — `design-system.css` forces `h2` to `22px !important`, so keep that scoped override. Show real PDF.js canvas or real image blob only — never fabricate report content.
5. **Viewer controls**: keep only previous/next page + page indicator (multi-page PDFs only), zoom in/out, fit width, download, print where supported, close. Hide page navigation for single-page documents. Lock background via `NGIS_SCROLL_LOCK` owner `sr-viewer`, hide `#ngisChipDock` through `body.sr-viewer-active`, and restore scroll position on close.
6. **Global modal-helper conflict (root cause, must stay fixed)**: `layout.js` delegated close handler matches `button[title='Close']` / `button:has([data-ngis-icon='close'])` and adds a `hidden` **class** to any `[role=dialog]`. Page close buttons call `preventDefault()` + `stopPropagation()`, and `openViewer()` clears `hidden/show/open/active` classes plus inline `display` before showing. Reopening a viewer after closing must never leave `display:none`.
7. **Narrow phones (<= 360px)**: segmented buttons are pinned to `13px` / `10px` padding by `design-system.css` `:is()` selector; override with the higher-specificity `.ngis-segmented.sr-tabs > button[role=tab]` rule so all four labels **and** counts remain unclipped at 320px.
8. **Regression gate**: `tests/probe_student_reports.py` (176 checks) must stay green — 9 widths (`320, 375, 390, 430, 768, 1024, 1280, 1440, 1920`), filtering/search/counts, real PNG + PDF rendering, 2-page navigation fixture, download filename, scroll lock/restore, dock lifecycle, and source guards for retired markup.

---

## Design System (Global)
> Central tokens live in [`assets/css/design-tokens.css`](assets/css/design-tokens.css). Never duplicate or hardcode competing palettes.

- **Typography**: `Plus Jakarta Sans` 400/500/600/700/800 global UI font with the owner-approved weight hierarchy in `global-typography.css?v=2.0`; `Kantumruy Pro` per-glyph Khmer fallback; `Cinzel` strictly for institutional crest/branding. Do NOT introduce a new font from any reference HTML.
- **Primary Accent (NGIS School Green)**: `--color-primary: #176B45`, hover `--color-primary-hover: #125638`, pressed `--color-primary-pressed: #0D4029`, soft tint `--color-primary-soft: #E8F3ED` (`#ECFDF5` / `#E7F3ED` / `#D1FAE5` for active filter cues), focus ring `rgba(23, 107, 69, 0.12–0.14)`, active filter border `#A7F3D0`, active filter text `#065F46`.
- **Surfaces & Borders**: Pure white `#FFFFFF` cards/surfaces (`--color-surface`), subtle neutral canvas `#F7F9F7` (`--color-background`), charcoal text `#29352E` (`--color-text`), muted secondary `#64746A` (`--color-text-secondary`), subtle dividers `#E1E9E3` (`--color-border`).
- **Icons**: Material Symbols Outlined ligatures (`FILL 0`, `wght 400`, `opsz 24`, transparent surface) via `assets/js/action-icons.js`. Zero emoji UI icons.
- **Banned Everywhere**: Gradients, glassmorphism (`backdrop-filter` on UI chrome), decorative illustrations (except the Student Dashboard school building illustration in Rule 5), colored hover overlays, heavy shadows, "AI-generated dashboard" look, random multi-color badges.
- **Motion**: Reuse global animation utilities (`assets/css/interactions.css`, `assets/js/native-ui.js`). Always honor `prefers-reduced-motion: reduce`.

## Rule 1 — Dropdown & Select Trigger Boxes
- **STRICT UI RULE — Dropdown & Select Trigger Boxes:**
  - NEVER create custom ad-hoc rounded pill boxes or native `<select>` elements for filters or toolbars.
  - ALWAYS use `.ui-select-trigger` for filter/page controls and `.ui-select-trigger--ghost` for editor/dense toolbars.
  - NEVER allow filter labels to awkwardly truncate mid-word (`Modified (Ne...`).
- Implementation: [`assets/css/ngis-select.css`](assets/css/ngis-select.css) + [`assets/js/ngis-select.js`](assets/js/ngis-select.js) (v2.0).

## Rule 2 — Teacher Teaching Schedule
- File: [`pages/teacher/teacher-calendar.html`](pages/teacher/teacher-calendar.html).
- Minimal schedule-first structure: compact `Teaching Schedule` title + weekly timetable grid (never restore oversized headers, Export/Print buttons, segmented controls, teacher info card, Teaching Hours KPI, or large empty-state boxes).
- **ALWAYS render the full timetable structure** (time column, working days, periods, breaks, lunch break, empty cells) even when schedule data is empty, unpublished, or missing — leave unscheduled cells blank (never fill with `"Free"` / `"Available"`).
- **Container-aware responsive switch**: `.tp-workspace` owns `container-type: inline-size; container-name: ts-shell;`. Above `720px` content width renders the weekly grid; `<= 720px` content width switches automatically to the native day-focused schedule (44px day chips, smooth fade transition, `prefers-reduced-motion` safe).
- Never fabricate scheduled lessons to hide a missing teacher mapping.

## Rule 4 — Page Header Pattern (Icon + Title + Status)
- **ALL** page headers using `Icon + Title + Subtitle/Status` MUST use the shared `.ngis-page-banner` component ([`assets/css/design-system.css`](assets/css/design-system.css)) paired with `.ngis-ptr-freshness` ([`assets/css/mobile-refresh.css`](assets/css/mobile-refresh.css)):
  - `.ngis-page-banner-main`: `display: flex; align-items: center; gap: 14px;`.
  - `.ngis-page-banner-icon`: fixed `44×44px` (`40×40px` on `< 640px`), `flex-shrink: 0`, centered monochrome/emerald-tinted SVG (`stroke-width: 1.5`) — **ZERO raw emoji icons** (`📅`, etc.).
  - `.ngis-page-banner-text`: `flex-direction: column; justify-content: center; gap: 4px;`; `.ngis-page-banner-title` has `margin: 0; line-height: 1.2; font-weight: 500; 22px` desktop / `20px` mobile.
  - `.ngis-ptr-freshness`: `inline-flex; align-items: center; gap: 6px; line-height: 1;`; `7×7px` `#176B45` dot + status text + compact `24×24px` (`14px` SVG) refresh button with invisible `44×44px` touch hit area.
- Preserve all refresh click handlers and live timestamp updates. Do not build ad-hoc page headers.

## Rule 5 — Student Dashboard Welcome Section (No Card)
> The Student Dashboard welcome section must never be a rounded card. Do not reapply shared card classes, borders, shadows, or a differing background to it.
- Keep `.workspace-hero` and `.workspace-hero-body` (`pages/student/css/workspace.css`) completely flat and transparent (`border: none; border-radius: 0; box-shadow: none; background: transparent;`).
- Keep the rounded styling ONLY on the inner `Main Class` pill badge (`.ngis-sc-grade`) and the `Other Classes` trigger (`.ngis-oc-toggle`).
- Blend `.workspace-hero-art` seamlessly into the dashboard canvas (`mix-blend-mode: multiply` in light mode + fade mask); hide on mobile (`< 640px`).

## Rule 6 — Responsive Standards & Test Widths
- Mandatory test widths: `320, 375, 390, 430, 768, 1024, 1280, 1440, 1920 px`, tested with the global sidebar **expanded and collapsed**, and with touch & pointer input.
- Zero horizontal overflow, zero overlapping text, `>= 44px` mobile touch targets, `16px` anti-zoom mobile inputs, safe-area inset handling.

## Rule 7 — Regression Tests (must pass before any commit)
Before any commit touching HTML, CSS, or JS, run:
```bash
python tools/check_ui_rules.py
python tests/test_master_mvp_gates.py
python tests/test_ngis_select_regression.py
python tests/test_student_notebook_regression.py
python tests/test_native_mobile_architecture.py
python tools/check_statusbar.py
```
`tools/check_ui_rules.py` fails immediately if legacy pill selects, truncatable `Modified (Newest)` labels, emoji header icons, `.workspace-hero-body` card styling, or `backdrop-filter` glassmorphism reappear.

## Teacher Portal Stabilization — Permanent Rules (2026-12-20)
- **Data identity & navigation**: `teacher-roster.html` uses `?id=` (not `?studentId=`) for `teacher-student-profile.html`; list state is persisted in `sessionStorage['ngis:roster:state']` and restored on return. Search is by student **name only**; no school-facing Student ID may be generated, displayed or searched. Profile identity is resolved strictly from `?id=` — an unknown/missing id shows an explicit error and never falls back to another record.
- **Silent refresh** ([`assets/js/ngis-teacher-data.js`](assets/js/ngis-teacher-data.js)): all Teacher Portal JSON reads should use `NGIS_DATA.fetch()` and page loaders register through `NGIS_DATA.registerLoader()`. Initial load may show a skeleton; background refresh (`mode === 'background'`) must keep existing content, filters, tabs, pagination, selection and scroll position. Requests are deduplicated, abortable and response-ordered by page token; GET caches are keyed by authenticated user + academic scope and cleared on auth change. Background failure preserves the last valid authorized data and never produces a zero count or a fake success toast. "Updated just now" is only valid after a successful refresh — never synthesize a timestamp on page load.
- **Toast system**: the single surface is `#ngisToastContainer` via `window.NGISUI.toast` ([`assets/components/ngis-ui-kit.js`](assets/components/ngis-ui-kit.js)). Do not reintroduce the legacy `#toasts` fallback or page-local toast containers. Identical message+type fired within 900 ms is suppressed. Mobile toasts sit above the bottom dock (`--ngis-dock-clearance`).
- **Reports workflow**: attachment availability is independent of workflow status. `Replace File` only appears for a persisted attachment and never for published/locked reports. Opening another student resets staged files, errors, progress and panel state. Teachers have no direct publish path.
- **Calendar & exams**: `teacher-calendar.html` renders a live current-time indicator from real timetable cell times; the weekly grid uses flexible day tracks (`minmax(0,1fr)`) so narrow tablets never overflow the page. Shared exam calendar auto-scroll is opt-in — Teacher Portal always sets `autoScrollToday: false`.
- **Removed features**: the Digital Faculty ID Card is permanently removed from the Teacher Portal (page, modal, menu item, JS, API). Do not re-add it. Official teacher profile fields are read-only text rows loaded from `/api/teacher/me`; only account security actions remain editable.
- **Regression gates**: `tests/probe_teacher_roster_profile.py`, `tests/probe_teacher_silent_refresh.py`, `tests/probe_teacher_interactions.py`, `tests/probe_reports_workspace.py`, `tests/probe_teacher_reports_mvp.py`, `tests/probe_teacher_submissions_mvp.py`, `tests/test_roster_loading.cjs` and `tests/test_master_mvp_gates.py` must stay green.

## Teacher Portal Production Hardening — Permanent Rules (2026-12-19 verification pass)
- **Shared component lifecycle**: any shared factory that defines `init()`/`wireEvents()` MUST call it before returning its API ([`assets/js/ngis-exam-calendar.js`](assets/js/ngis-exam-calendar.js) shipped with `init()` defined but never called, so month arrows, pills, Today, filters and search were dead on both Teacher and Student exam pages). A shared `refresh()` coalesces in-flight loads instead of starting a second request. Bump the `?v=` of a shared script in every page that loads it when its behaviour changes.
- **Exam write identity**: `exam_management_api._get_current_actor` derives identity ONLY from a verified Bearer token. `X-Actor`, `X-Actor-Role`, `?actor=`, cookies and `?portal=` never grant or elevate identity; a header that disagrees with the token is ignored. Anonymous mutations are rejected with 401 (`_reject_anonymous_writes`). Published assessment identity/content and class scope remain locked for Teachers; only the future/no-results schedule-only correction in `Examination Calendar Drag & Drop Rescheduling` is permitted (unsafe published changes return 409; other roles follow existing role gates). Every client that mutates exams MUST send `Authorization: Bearer <token>` (`exams-simple.js`, `teacher-management.js`, `ngis-teacher-workspace.js`) — pages that relied on `?portal=` elevation fail closed.
- **Teacher scope**: `_teacher_scope(user)` in `server.py` is the single source of a teacher's class scope. Never fall back to demo slices such as `DB['classes'][:2]` / `DB['students'][:3]`; an empty class returns `students = []`. `/api/teacher/me` requires the teacher role (401 anonymous / 403 other roles) and returns the teacher's real classes.
- **Teacher management mutations** (`/api/teacher-mgmt/*` non-GET) require an administrative role (`admin`, `superadmin`, `principal`): 401 without a token, 403 for teachers/students.
- **Read-only official profile (teachers)**: enforced in the API, not only in the UI — `/api/account/profile` returns 403 for any supplied field and `/api/account/avatar` 403 for POST/DELETE when the caller is a teacher; the account payload advertises `editableFields: []`, `canChangePhoto: false` and a `readOnlyNotice`. `account-settings.js` renders Edit Profile / Change Photo ONLY when the payload allows it (students keep both). Change Password and notification preferences remain capability-gated; 2FA is not available unless a real backend workflow is implemented and advertised.
- **One toast surface**: the API is `NGISUI.toast.show(type, title, detail, options)` ([`assets/js/ui-states.js`](assets/js/ui-states.js)); `ngis-ui-kit.js` exposes the same signature and defers to it. The module load guard is `window.__NGIS_UI_STATES_LOADED` and the export merges so ui-states toast methods always win — never guard on `window.NGISUI` (it silently dropped the rich toast). Identical type+title+detail within 900 ms is collapsed; rows with an action (Undo/Retry) are never collapsed. Tests read `.ngis-toast-title`, not `textContent` (the row also contains the dismiss glyph).
- **Every teacher page loads `auth.js` + `protect.js` before `hero.js`**, and the hero `/api/auth/me` fallback sends the stored `ngis_token` (no request when there is none).
- **Reports upload panel (`teacher-reports.html`)**: opening another student resets staged file, error, progress and panel state. The collapse/restore timers of the dropzone and of the staged-file card are tracked and cancelled — a late animation callback must never hide the dropzone of a newly opened student. Only the NEWEST persisted transcript record decides the state: `Replace File` requires a real attachment and is hidden for published/approved/locked workflows, which also hide the dropzone and disable Submit/Draft.
- **Live current-time indicator (`teacher-calendar.html`)**: the school timezone comes from `/api/school-config/profile`, validated with `Intl.DateTimeFormat` (fallback `Asia/Phnom_Penh`); the line is positioned from real timetable cell times (lunch gaps snap to the next boundary), redrawn on every render/day switch and removed on page destroy.
- **Skeleton loading**: use the shared `NGISSkeleton` builders / `.ngis-sk-shimmer` ([`assets/js/skeleton-system.js`](assets/js/skeleton-system.js), auto-loaded by `layout.js`). Class names containing `card-` receive a forced white background from the global card reset in `ui-cleanup.css`, so never put the shimmer on an element whose class contains `card-` — use an inner element (`.ann-skeleton-media`) instead. Loading text such as "Loading…" in a large empty card is not acceptable where a skeleton can mirror the real layout (announcements feed).
- **Regression gates (live server required)**: `tests/test_teacher_api_authz_live.py`, `tests/probe_teacher_exam_drag_live.py`, `tests/probe_teacher_now_indicator.py`, `tests/probe_teacher_reports_states.py`.

## Student & Teacher Profile and Account Settings (Permanent)

- **Shared account UI**: Student and Teacher profile pages reuse `assets/css/account-settings.css` and `assets/js/account-settings.js`; do not fork role-specific controllers or replace the account API. The server response from `GET /api/account/me` is the source of truth for the visible profile fields and available actions.
- **Student section contract**: The Student profile contains exactly two sections: **Personal Information** and **Activity Logs**. At every viewport, including phones, keep both as two equal-width segmented tabs and retain the selected panel. Never show the Teacher/non-Student mobile Personal/Security/Notifications settings list on a Student profile. Support tab keyboard navigation and valid `?section=` restoration.
- **Authenticated identity is authoritative**: The global navbar hydrates the signed-in identity from `/api/auth/me`; for Students it also uses `/api/account/me` for canonical full name and saved photo, and rejects an identity whose API role does not match the active portal. Never display a hard-coded demo name/avatar or use `localStorage.ngis_user` as identity authority. While identity is unavailable or expired, do not expose an active account menu or stale user identity. On identity verification failure or any account API `401`, close the account menu, clear shared profile/activity data and any account editor/photo view, and keep account content/actions unavailable until fresh server identity verification succeeds; Retry must reverify identity before profile data reloads. The class context in the Student menu is a strict self-scoped `NGISStudentClasses` host.
- **Student profile contents**: Keep a compact identity header with authenticated full name/photo or initials, Main Class, department, campus, and enrollment status. Main Class and Other Classes come only from `student_classes.py` through `NGISStudentClasses`; mark the self host strict with `data-ngis-student-classes-strict="true"`. If authentication, the API or the `self` record is unavailable, show the component's unavailable state and never substitute `DEMO_SELF_STUDENT`, inferred enrollment or stale demo class values.
- **Role permissions are server-enforced**: Student self-service edits are limited to `phone`, `address`, `dob` and `gender`, and photo changes are shown only when `canChangePhoto` is true. School-managed name, email, campus, enrollment status, department and class remain read-only. Teacher official profile fields and photo remain school-managed and read-only; render Edit Profile / Change Photo only when the API allows them. Password controls are shown only when `security.changePasswordAvailable` is true. The unsupported two-factor workflow is not rendered while `twoFactorAvailable` is false; never imply that an unimplemented toggle is functional.
- **Activity privacy and lifecycle**: `/api/student/profile/activity-logs` requires an authenticated Student and derives self-scope only from that token; ignore caller-supplied student IDs and never use substring/entity-ID matching to reveal another student's events. Return only allowlisted Student-visible activity labels and timestamps; omit actor IDs, raw details/reasons and private payloads. Responses are `private, no-store`. Client rendering escapes every activity value and allowlists icon names. Load on first Activity tab visit and when a valid activity section is restored; refresh replaces the current page only after success, Load Older Activity appends unique records, and any failed refresh/pagination preserves already loaded records and offers a working retry.
- **Persistence and failure states**: Profile and avatar writes use their authenticated `/api/account/*` endpoints; notification preferences persist through `POST /api/account/preferences`. API authorization is mandatory regardless of client visibility. A failed preference update rolls back the switch; failed profile/password/photo requests preserve the user's entered values or current photo and show an actionable error. Photo saving uses an indeterminate state unless the endpoint exposes real progress; never simulate a percentage. Do not test password changes or photo uploads against a shared demo account when a disposable isolated fixture can be used instead.
- **Mobile account workflows**: Use the existing shared `NGIS_FULLVIEW`/`NGIS_SHEET` lifecycle. Preserve values when discard is declined, and pass the actual launch control as `trigger` so close restores focus to a connected control. Back, Escape, dirty guards, scroll-lock release, 100dvh geometry, safe-area clearance and 16px mobile form text must remain correct. Do not create a second overlay stack or expose the background page under the full-view.
- **Regression gates**: `py -3.14 -m unittest tests.test_account_settings_regression`, `py -3.14 tools/test_avatar_api.py`, `py -3.14 tests/probe_account_settings.py` (requires the app server at `NGIS_BASE_URL`, default `http://127.0.0.1:3000`), and `py -3.14 tests/test_student_classes_component.py` must pass. The browser probe includes Student/Teacher permissions, authoritative navbar identity, session-expiration `401` clearing + disabled account actions + re-verification recovery, the two-tab Student profile, timeline escaping/refresh/pagination/error recovery, failure-safe enrollment rendering, Back/Escape/focus, photo failure recovery and the responsive matrix. Physical iOS/Android safe-area and keyboard behavior remains a separate device check.

## Global Filled-Button Design System (2026-12-20 — Permanent Lock)
- **Full specification**: Read [`docs/design-system/buttons.md`](docs/design-system/buttons.md) before adding, restyling or normalizing any button, icon button, toolbar control, tab, dropdown trigger or action link across any portal. This is a global design-system rule, never an isolated CSS fix.
1. **Every button has a deliberate filled background in its normal state.** Transparent buttons that only become colored on hover, and buttons whose only visual surface is a hover overlay, are prohibited. Semantic filled variants (`.btn-primary`, `.tp-btn-primary`, `.btn-danger`, `.exed-*`, …) and the neutral filled secondary surface (`--button-secondary-bg`, `--button-secondary-border`, `--button-secondary-text`) are the only approved families.
2. **No colored circular hover overlays.** No circular/pill hover backgrounds behind icons, no `50%` / `9999px` radii on buttons, no expanding-circle/ripple/scale-in pseudo-elements, no ripple or glow animation on interaction states. Icon buttons use the compact rectangular radius `--button-radius-compact` (6px); standard controls use `--button-radius` (8px).
3. **Interaction is shade-only.** Normal = filled; hover = `--button-secondary-hover` (a subtle darker shade, no transform); active/pressed = `--button-secondary-active` with at most `scale(0.98)`; focus-visible = 2px `#176B45` outline at 2px offset. `html body … :hover` in `assets/css/ngis-buttons.css` neutralizes `transform`, `translate` and `scale` for all button controls, cancelling the legacy lift/scale in `interactions.css`; `:active` is excluded so the approved subtle press still works.
4. **No gradients, glows, oversized pills or excessive radius** on any button; `background-image: none` and `box-shadow: none` on normalized controls. Typography stays `--button-font-size: 13px` / weight `500` (never above the global 500 cap).
5. **One token source, one normalization layer.** `assets/css/design-tokens.css` owns all `--button-*` tokens (including dark-theme overrides); `assets/css/ngis-buttons.css` is the single normalization layer, imported by `design-system.css` and injected last by `layout.js` (`ngis-buttons.css?v=1.0`). Do not add per-page `background-color` patches to individual buttons; add the selector to the explicit list in the shared layer. New pages use the semantic tokens rather than raw hex values.
6. **Icon-only buttons are filled too**, with a defined background, 1px border, compact radius and `--button-height-icon` / `--button-height-icon-sm` sizing. Touch hit-area pseudo-elements may stay (transparent, no radius), but never a colored circular pseudo-element. Mobile touch targets are never reduced below the existing shell minimums.
7. **Disabled and loading states stay filled.** Disabled = `--button-disabled-bg` / `--button-disabled-text`, `pointer-events: none`, `cursor: not-allowed`, `opacity: 1`; loading (`[aria-busy="true"]` / `.is-loading`) keeps its filled surface, shows the shared spinner and blocks duplicate submits. Never return to transparent for a non-interactive state.
8. **Documented exceptions only**: native-style borderless Back chevrons, bottom dock / chip navigation (approved active pill), canonical numbered pagination (`AGENTS.md` Pagination Design Standard), full-width list/navigation rows, sidebar nav links and `.nav-subgroup-label`, and active sliding-pill tabs whose surface is the green slider. Adding an exception requires updating `docs/design-system/buttons.md` and the `exception()` allowlist in `tests/probe_filled_buttons.py`.
9. **Root-cause fixes, not cosmetic overrides.** The old defects came from transparent chrome/ghost controls in `ui-cleanup.css`, `app.css`, `hero.css`, `interactions.css`, `ngis-select.css` and page-local CSS, plus the global hover lift/scale in `interactions.css`. Ghost dropdown triggers (`.ui-select-trigger--ghost`, `.ngis-dd--ghost .ngis-dd-trigger`) must stay normalized. Content navigation that is NOT pagination (e.g. `.exam-month-switcher` calendar arrows) must never be retagged by `ngis-pagination.js` — `pagClassify()` excludes those containers, because injecting "Previous"/"Next Page" text into 36px icons overflows and overlaps the month/year label.
10. **Regression protection**: `py -3.14 tests/probe_filled_buttons.py` (optionally `--shots`) must stay green across all 12 representative pages and the viewport matrix 320/360/375/390/430/768/1024/1280/1440/1920px; it asserts filled backgrounds, no circular/gradient surfaces, shade-only hover, keyboard focus, disabled/loading states, working chrome/primary actions and zero browser errors. Keep `tests/probe_pagination.py`, `tests/probe_lost_found_marketplace.py`, `tests/probe_status_badges.py`, `tests/test_teacher_exams_panel_regression.py` and `tests/check_ux_copy.py` green too. Browser suites run sequentially: `auth_ip_limit` is 30 `/api/auth/*` requests per minute per IP.

## NGIS Global Anti-Box Rule (2026-12-22 — Permanent Lock)

**Before creating any new card, panel, bordered container, or rounded box, evaluate whether the element genuinely needs independent visual grouping.**

If the same information can be presented clearly through spacing, alignment, typography, or a simple divider, do not create another box.

Do not automatically wrap every section, statistic, field, filter, table, or content element in a card.

All future UI development must follow the approved minimal design system documented in [`docs/design-system/global-minimal-design.md`](docs/design-system/global-minimal-design.md).

- Not every section needs a card.
- Not every element needs a border.
- Not every group needs a background.
- Not every statistic needs a container.
- Not every heading needs a separator.
- Not every input needs a prominent outline.
- Not every page needs multiple layers of rounded rectangles.
- Not every content area needs a shadow.

Use whitespace, alignment, typography, subtle background differences, and visual hierarchy to organize the interface.

A section should only receive a card or container when there is a genuine functional reason (meaningful grouping, interaction target, accessibility boundary, or data clarity).

The interface must feel open, spacious, and organized rather than divided into hundreds of little boxes.

## Change Log
- **2026-12-20 — Global Filled-Button System**: Audited 293 buttons across every portal (150 unfilled, 13 circular, 93 hover deltas), traced the overlay/lift root cause, added `--button-*` tokens + `assets/css/ngis-buttons.css` normalization + late `layout.js` injection, normalized ghost select triggers and restored a real 30px hit area for "Mark all read"; `tests/probe_filled_buttons.py` 146/146 PASS (0 unfilled, 0 circular, 0 gradients, 0 hover shape changes/overlays, 0 page errors) with before/after evidence in `scratch/button-audit/`.
- **2026-12-19 — Section 1 (Permanent Memory System)**: Added mandatory header, `Design System (Global)`, Rules 1–7 structure, and `Change Log` to `AGENTS.md`; created `UI_GUIDELINES.md`, `CLAUDE.md`, and `.cursorrules`.
- **2026-12-19 — WP1 (Global Dropdown / Select Trigger Redesign)**: Removed remaining `exam-dept-pill-select` pill usage in `pages/student/student-exams.html`, deprecated `9999px` pill styling in `student-exams.css` and `exam-calendar.css`, aligned mobile sort labels in `notebook-drive.js` (`Sort: Newest`, `Sort: Oldest`, `Name (A–Z)`, `Largest First`, `File Type`), verified `NGISSelect` v2.0 `.ui-select-trigger` & `.ui-select-trigger--ghost` across all portals.
- **2026-12-19 — WP2 (School Academic Calendar Header + Global Header Pattern)**: Verified zero ad-hoc Icon+Title headers and zero emoji `<h1>` headings across all portals; documented permanent `.ngis-page-banner` + `.ngis-ptr-freshness` rule in `AGENTS.md` Rule 4 and `UI_GUIDELINES.md`.
- **2026-12-19 — WP3 (Teacher Timetable Minimal Redesign)**: Upgraded `pages/teacher/teacher-calendar.html` to container-aware `@container ts-shell` switching (`<= 720px` native daily view / `>= 721px` weekly grid); documented root cause of empty schedule (`Dr. Sarah Jenkins` unmatched in `/api/timetable/state`) and saved Rule 2 in `AGENTS.md` and `UI_GUIDELINES.md`.
- **2026-12-19 — WP4 (Student Notebook Full Redesign — Library + Editor)**: Added `aria-current="page"` state sync to notebook navigation (`student-notebook.html`, `notebook-drive.js`), confirmed single-row `.ui-select-trigger--ghost` editor toolbar (`49px`), zero-truncation `.ui-select-trigger` filter bar (`Sort: Newest`), and saved Rule 3 in `AGENTS.md` and `UI_GUIDELINES.md`.
- **2026-12-19 — WP5 (Student Dashboard Welcome Section — No Card)**: Removed rounded card container (`background`, `border`, `border-radius`, `box-shadow`, dark-mode card fill) from `.workspace-hero-body` in `pages/student/css/workspace.css`; blended building illustration seamlessly with `mix-blend-mode: multiply`; preserved rounded `Main Class` pill badge & `Other Classes` trigger; saved Rule 5 in `AGENTS.md` and `UI_GUIDELINES.md`.
- **2026-12-19 — WP6 (Permanent Protection, Automated Tests & Final Audit)**: Added `tools/check_ui_rules.py` (PASS) and `tests/test_master_mvp_gates.py` (41/41 PASS across `320–1920px`), completed Rule 7 and final Change Log in `AGENTS.md` and `UI_GUIDELINES.md`.
- **2026-12-20 — Student Academic Reports & Records Redesign (v2.0)**: Rebuilt `pages/student/student-grades.html`, `pages/student/css/student-reports.css`, `pages/student/js/student-reports.js` as a document library with on-demand desktop popup / mobile full-screen viewer; fixed stale `hidden` class conflict with `layout.js` global modal helper; fixed 320px tab clipping and 23/27/29px title typography against global `!important` rules; added `tests/probe_student_reports.py` (176/176 PASS) and permanent standard in `AGENTS.md`.
- **2026-12-20 — Teacher Portal Stabilization**: Fixed exams initial scroll, submissions default tab, report attachment state, roster/profile identity + state restoration, calendar live time indicator, read-only teacher profile and Faculty ID Card removal. Added shared `NGIS_DATA` request lifecycle (dedupe/cancel/ordering/cache), wired silent background refresh into roster/profile/submissions/reports, removed synthetic "Updated just now", bridged the canonical toast surface, fixed 768px calendar overflow and `colspan="[object Object]"` empty-state injection. Added `probe_teacher_roster_profile.py` (76/76), `probe_teacher_silent_refresh.py` (24/24), `probe_teacher_interactions.py` (167/167), repaired 12 stale port-8933 probes and saved permanent rules above.
- **2026-12-19 — Teacher Portal Production Hardening (verification pass)**: Fixed the shared exam calendar that never initialised (dead controls on Teacher and Student pages), closed spoofable exam-write identity (Bearer-only, anonymous 401, published 403), added teacher scope source + teacher-management role gate, made the teacher profile read-only at the API, repaired the toast merge/duplicate collapse, fixed the reports panel dropzone race, and replaced the announcements text loader with skeleton cards. Added live gates `test_teacher_api_authz_live.py` (15/15), `probe_teacher_exam_drag_live.py` (24/24), `probe_teacher_now_indicator.py` (11/11), `probe_teacher_reports_states.py` (10/10); `test_global_native_ui_regression.py` 175/175, `test_native_mobile_architecture.py` 99/99, `test_master_mvp_gates.py` 41/41. Full report: `docs/TEACHER-PORTAL-STABILIZATION-REPORT.md` §6.
- **2026-12-20 — Student & Teacher Account Settings MVP (verification continuation)**: Made the shared account full-view use explicit launcher focus restoration, added isolated profile/preferences/avatar persistence and disposable password credential checks, plus `tests/probe_account_settings.py` for role permissions, strict class-data failure handling, mobile Back/Escape/dirty guards, photo failure recovery and responsive geometry. Verified account API tests (10/10), isolated avatar tool (1/1), account browser probe (84/84) and shared class component probe (152/152); physical-device keyboard/safe-area behavior remains unverified.
- **2026-12-20 — Lost & Found Complete UI/UX Redesign (v2.0)**: Replaced the shared hero-heavy catalog with a compact photo-first marketplace across Student and Teacher portals. Removed duplicate report buttons, oversized controls, decorative photos, visual freshness chip and duplicate detail Close. Added one `Report Item` action using `NGIS_MENU`/`NGIS_SHEET`, compact category strip, All/Lost/Found segmented tabs, 1:1 cards, container-aware grid, category-icon placeholders, local cache of stored item photographs, compact desktop details and `NGIS_FULLVIEW` mobile details. Added `tests/probe_lost_found_marketplace.py` (296/296 PASS), `docs/design-system/lost-found.md` and the final implementation report; refreshed stale native-mobile gate expectations.
- **2026-12-22 — Global Anti-Box & Minimal UI Redesign**: Added AGENTS.md anti-box rule (Section: NGIS Global Anti-Box Rule); created `docs/design-system/global-minimal-design.md`, `docs/design-system/container-and-card-usage.md`, `docs/design-system/spacing-and-layout.md`, `docs/design-system/typography-and-colors.md`, and `docs/audit/global-anti-box-audit.md`; began shared CSS modifications to reduce cardification, borders, and nested containers across all portals; redesigned student/teacher/admin/principal dashboards toward an open, spacious, border-light layout.

## Global UI Standard (2026-12-22 — Permanent Lock)

> **PERMANENT RULE**: All future pages, components, redesigns, and new features MUST follow the approved NGIS global UI standard. Do not independently introduce outdated outlined controls, excessive nested borders, inconsistent spacing, or conflicting component styles. Reuse the established design system.

### 1. Page Header Pattern
All portals MUST use the shared .ngis-page-header component (ssets/css/design-system.css) for page headers:
- .ngis-page-header-row: flex row, lign-items: center, justify-content: space-between, gap: 16px, lex-wrap: wrap
- .ngis-page-header-main: flex, lign-items: center, gap: 12px
- .ngis-page-header-icon: 24×24px thin outlined SVG (data-ngis-icon), ill="none", stroke="currentColor", stroke-width: 1.5, transparent surface
- .ngis-page-header-title: margin 0, ont-weight: 500, 22px desktop / 20px mobile, line-height: 1.2
- .ngis-page-header-sub: 13px, weight 400, #64746A
- .ngis-page-header-actions: right-aligned actions, gap: 8px
- Bottom border: 1px solid #E1E9E3, padding-bottom: 16px

### 2. Prohibited Patterns (Remove When Found)
- **Tailwind CDN** with custom color palettes — conflicts with design tokens; use design-tokens.css only
- **Phosphor Icons** (@phosphor-icons/web) — replaced by NGIS data-ngis-icon SVG engine
- **Bold font weights** (600/700/800) in Google Fonts links — load only 400 and 500 per "NO BOLD FONTS" rule
- **Page-local inline <style> blocks** — consolidate into shared CSS files
- **.ov-* dashboard classes** — replaced by shared .ngis-dash-* components (backward-compatible aliases provided)
- **Nested bordered boxes** — cards inside cards without functional reason
- **Unnecessary outer borders** — use whitespace for grouping where possible

### 3. Shared Components (Single Source of Truth)
| Component | File | Class/JS |
|-----------|------|----------|
| Page Header | design-system.css | .ngis-page-header, .ngis-dash-* |
| Search | 
gis-search.css | .ngis-search |
| Select | 
gis-select.css + 
gis-select.js | NGISSelect, .ui-select-trigger |
| Table | compact-tables.css | Compact table standard |
| Status | status-badges.css + 
gis-status.js | NGIS_STATUS.render() |
| Buttons | 
gis-buttons.css | .btn-primary, .btn-secondary, .btn-danger |
| Modal | modal-foundation.css + modal-system.js | NGIS_MODAL.adopt() |
| Icons | ction-icons.css + ction-icons.js | data-ngis-icon / NGIS.icon() |
| Scroll Lock | layout.js | NGIS_SCROLL_LOCK.acquire() / 
elease() |

### 4. Regression Tests (must pass before any commit)
`ash
python tools/check_ui_rules.py
python tests/test_master_mvp_gates.py
python tests/test_ngis_select_regression.py
python tests/test_student_notebook_regression.py
python tests/test_native_mobile_architecture.py
python tools/check_statusbar.py
python tests/probe_filled_buttons.py
`

### 5. Portals Audited (5 + root)
Student Portal (17 pages), Teacher Portal (20 pages), Admin Portal (50+ pages), Principal Portal (27 pages), Shared Portal (20 pages), Root (2 pages). Total: ~160+ pages.

### 6. Pages Fixed (Global UI Redesign)
- pages/admin/admin.html — Removed Tailwind CDN, Phosphor icons, inline CSS (<style> block with .ov-* patterns), bold font weights; added .ngis-page-header; replaced material-symbols-outlined icons with data-ngis-icon
- pages/teacher/teacher-roster.html — Removed Tailwind CDN + config, Phosphor icons script, bold font weights from Google Fonts link

### 7. Design System Documentation
- docs/design-system/global-ui-standard.md — Core design principles
- docs/design-system/search-filter-standard.md — Search & filter standard
- docs/design-system/global-components.md — Component ownership
- docs/design-system/responsive-standard.md — Responsive standard
- docs/audit/global-ui-audit.md — Complete audit report
- docs/audit/global-ui-completion-checklist.md — Completion checklist

### 8. Shared CSS Changes
- ssets/css/design-system.css — Added .ngis-page-header unified component; added .ngis-dash-* shared dashboard components (card, row, pill, btn, dir-row, act-row, shortcut-grid, kpi); added backward-compatible .ov-* aliases

### 9. Global Table, Row, List & Pagination Standard + Page-Title Icon Removal (2026-12-22 — Permanent Lock)

> **PERMANENT RULE**: One consistent NGIS-wide standard for record tables, lists, data rows, pagination, search/filtering and page titles. Decorative icons beside main page titles are removed application-wide.

**1. Shared components (single source of truth)** — `assets/js/ngis-rows.js` (`window.NGIS_ROWS`), `assets/js/ngis-pagination.js` (`window.NGIS_PAGINATION`), `assets/css/compact-tables.css`, `assets/css/ngis-rows.css`, `assets/css/status-badges.css` + `assets/js/ngis-status.js`. All auto-loaded by `assets/js/layout.js`; `ngis-rows.css` injected last.

**2. Opting in** — Add `data-ngis-row-limit="10"` (+ optional `data-ngis-row-pager`, `data-ngis-row-search`, `data-ngis-row-filters`, `data-ngis-row-sort`, `data-ngis-row-sizes`, `data-ngis-row-label`) to the `<table>` or list container. Only the current page's rows attach to the DOM.

**3. Row limits** — Default 10 rows; size options 5 / 10 / 20 / 50. Never render unlimited records.

**4. Order of operations** — dataset → search → filters → sorting → filtered count → pagination → render. Search/filter/sort run against the full captured dataset; changing them resets to page 1 and clamps a later page.

**5. Pagination** — Canonical Previous | numbers | Next Page bar below the list with range summary (`Showing 1–10 of 48 records`). Previous disabled on first page, Next on last, current page highlighted, no full-page refresh.

**6. Row design** — Leading indicator | title + secondary metadata | subject/class/department/date | status + action. Consistent alignment, padding, typography (header 12px, title 13–14px, secondary 12px, weight 500 max), truncation, subtle `1px #EEF2EF` separators, ≥44px touch targets.

**7. Responsive** — Desktop full width; tablet reduced spacing; mobile horizontally-scrollable table or compact stacked rows; test 320/360/375/390/430/768/1024/1280/1440px.

**8. Loading / empty** — Skeleton rows matching final layout during load; `.ngis-rows-empty` when no results; skeletons removed once records render.

**9. Page-title icon removal** — Remove decorative icons beside the main page title across all portals (icons inside title wrappers, SVGs beside headings, icon components next to `<h1>`, title-icon classes, pseudo-element title icons). Keep functional icons (sidebar, action, search, calendar, file-type, status, buttons, dropdowns). Fix title alignment so no empty icon containers, blank spacing or misaligned headings remain. Fix the shared component (`.ngis-page-header` / `.ngis-page-banner`) rather than per-page overrides.

**10. Docs** — `docs/design-system/tables-and-pagination.md`, `docs/design-system/page-headers.md`.

**Regression gate** — `tests/probe_global_rows.py` (static + runtime title-icon scan, functional pagination, responsive matrix) plus the existing Global UI Standard gates.

**Pages opted in** — `pages/principal/principal-classes.html`, `pages/admin/admin-campus.html`, `pages/principal/principal-services.html`, `pages/principal/principal-activity.html`, `pages/admin/admin-logs.html`. JS-rendered lists (`student-assignments.html`, `admin-subjects.html`) retain their own controllers.

## Change Log — Table & Pagination Standard Completion (2026-12-23)

- Removed leftover temp file `pages/teacher/_tmp_inspect.html` (false-positive h1-inline-icon from HTML comment `<h1>)` mis-parsed by static scan regex).
- `tests/probe_global_rows.py`: **171/171 PASS, 0 failures** across 125 pages, 6 row-opted-in pages, 9 viewports (320–1440px).
- All portals (Student, Teacher, Admin, Principal, Super Admin, Shared) verified free of decorative page-title icons and unhandled JS errors.
- Functional sidebar/button icons preserved (>100 count).
- Canonical pagination + page-size + search verified on all 6 opted-in row pages (previous/next, direct page selection, last page, empty state, search restore).

## Global Page Clarity Standard (2026-12-23 — Permanent Lock)

> **PERMANENT RULE**: Every page must have a meaningful, accurate, easy-to-understand name. Every main page must explain its purpose with a short description. Use professional terminology where it improves accuracy, simple language where it helps understanding, and plain-language explanations whenever a feature may be unfamiliar. Never shorten a page name so much that users cannot understand what the page does.

### 1. Page Naming Principles
- **Use professional terms when they are meaningful**: "Examination Management", "Attendance Tracking", "Academic Records" are precise and familiar to school staff.
- **Use simple names for everyday functions**: "Home", "My Profile", "Messages", "My Classes", "My Results" are clear and direct.
- **Use descriptive names when a short name is unclear**: "Student Results & Reports" is better than "Results"; "School Announcements" is better than "Announcements".

### 2. Page Description Requirements
Every main page must include a short description that explains:
- What information users can find
- What actions they can perform
- Who should use this page

**Example:**
```
Page Title: Class Management
Description: Manage class structures, enroll students, and configure schedules for the current academic term.
```

### 3. Button Label Requirements
All buttons must follow the "Verb + Object" pattern:
- **Approved**: "Create Assignment", "Upload Report", "Approve Request", "Export Grades"
- **Prohibited**: "Submit", "Process", "Action", "Manage" (without context)

### 4. Status Badge Terminology
Status badges must use consistent terminology based on workflow meaning:
- **Green (#176B45)**: "Approved", "Graded", "Completed", "Published", "Active"
- **Red (#C62828)**: "Rejected", "Failed", "Overdue", "Late", "Cancelled"
- **Yellow (#967000)**: "Pending", "Awaiting Approval", "In Progress", "Draft"

### 5. English-Khmer Consistency
All interactive text must have approved Khmer translations using professional terminology:
- Use Ministry of Education approved terms where available
- Keep English terms accurate for international contexts
- Never translate literally word-for-word

### 6. Implementation Requirements
- **Page headers**: Use `window.HERO_CONFIG` with meaningful title and description
- **Sidebar labels**: Use approved terminology without vague words
- **Form labels**: Use natural language with helpful context
- **Table columns**: Use clear column headers without abbreviations
- **Status cells**: Use centralized `NGIS_STATUS.render()` system

### 7. Regression Gates
Run these tests before any commit:
```bash
python tools/check_ux_copy.py
python tests/test_page_title_descriptions.py
python tests/test_global_page_clarity.py
```

### 8. Documentation
- `docs/design-system/language-and-terminology.md` — Approved terminology guide
- `docs/audit/global-page-language-audit.md` — Complete page language audit
- `docs/audit/principal-portal-information-architecture.md` — Principal Portal IA audit

---

## Change Log
- **2026-12-23 — Global Page Clarity & Principal Navigation Redesign**: Completed Principal Portal information architecture audit and redesign; added 5 new workflow-based navigation sections; renamed navigation items for clarity (e.g., "Examination Oversight" → "Exams & Results"); created terminology guide across all portals; documented global page clarity standard in AGENTS.md.

---

## GLOBAL SPA NAVIGATION, SKELETON LOADING & SINGLE SHELL (PERMANENT — MASTER MVP)

> **CRITICAL RULE**: NGIS-SYSTEM uses client-side internal navigation via `assets/js/ngis-router.js`.
> These rules are permanent, approved by the owner, and apply to **every portal** (Student, Teacher,
> Admin, Principal, Super Admin) and **every future page**. Never weaken or bypass them.

### 1. Client-Side Internal Navigation
- All internal navigation must stay client-side (`history.pushState` / `replaceState` + `popstate`).
- Never use `window.location.href`, `window.location.assign()` or `window.location.reload()` for
  ordinary internal navigation — only for excluded/permission-gated routes, external links, and
  intentional downloads.
- Do not introduce React, TypeScript, JSX, or an unnecessary routing dependency.

### 2. One Canonical, Stable Application Shell
- The global shell is rendered **exactly once** and stays mounted across navigation:
  `#sidebar` (single brand + nav), `#ngisGlobalNavbar` (hamburger + global search + calendar/
  notifications/grid + profile chip), `#ngisChipDock`, mobile nav, `#toasts`.
- **Single brand invariant**: the school crest + "NGIS / New Gateway International School" appears
  **exactly once** in the intended shell at every width. The sidebar and topbar brands are mutually
  exclusive by shell state (docked sidebar → sidebar brand; drawer/collapsed → topbar brand).
  Never reintroduce a duplicate desktop brand, a sidebar "Find a page…" block, or a "K" collapse
  chevron. Do not fix duplication with CSS hiding — fix it at the DOM source.
- Never create a second header, sidebar, logo, or profile inside a destination page.
- Runtime shell panels injected by `hero.js` (`#htbDropdown`, `#htbNotifPanel`, `#htbSearchPanel`)
  must mount idempotently (remove existing by ID before append) and are protected in
  `SHELL_ROOT_IDS` so navigation never accumulates duplicates.

### 3. Immediate, Page-Type-Matched Skeleton Loading
- Every internal navigation shows an immediate skeleton synchronously at navigation start, before
  any fetch, inside the live `.main` container — never a spinner over a stale/broken page.
- `ngis-router.js classifySkeletonType()` maps the destination to `dashboard`, `table`, `form`,
  `profile`, `report`, or `calendar`; `assets/js/skeleton-system.js` provides the builders and
  `assets/css/skeleton-system.css` (loaded once as a shell stylesheet) styles them with flat neutral
  tokens, no gradients, and a restrained pulse.
- The skeleton is replaced atomically with completed content; `aria-busy` is cleared on completion.

### 4. Controlled Page Initialization & Cleanup
- Page-specific scripts execute once per active navigation inside the scoped runner; previous page
  listeners, timers, intervals, `AbortController`s, and disposers are torn down in
  `teardownCurrentPage()`.
- `routeGeneration` + `navId` + `AbortController` guarantee only the latest active navigation renders;
  stale requests can never overwrite newer destinations.
- `fetchScriptText()` caches static page-script text (bounded, keyed by full URL incl. `?v=`) to
  avoid repeated downloads; never cache permission-dependent data.

### 5. Navigation Error Handling & Back/Forward
- Failed navigations show a clean error state (`#ngisNavigationError`) with a Retry action inside
  the content area, keeping the shell functional and never leaking internal server errors.
- Browser Back/Forward, direct URL entry, deep links, and rapid navigation must all preserve the
  single shell and correct destination.

### 6. Regression Gate (Mandatory)
Run before any commit touching navigation, shell, or shared layouts:
```bash
py -3.14 tests/test_navigation_lifecycle.py
```
Every new page must follow this global navigation lifecycle and pass this gate.

### 7. Documentation
- `docs/architecture/navigation-lifecycle.md` — Full routing, lifecycle, skeleton, shell, cleanup,
  request-cancellation, caching, error-handling, and performance specification.
- `scratch/NAV-ROOT-CAUSE.md` — Root-cause analysis of the duplicated-branding reproduction.

## Student Information Management System (SIS) — Permanent (2026-12-24)

### Scope and Contract
- Backend: `backend/sis_service.py` + `backend/sis_store.py` + `backend/student_information_api.py` (`/api/sis` blueprint registered in `server.py`).
- Canonical store: `data/academic.sqlite3` (SIS tables created idempotently by `sis_store.py`).
- API: `GET /api/sis/context`, `GET|POST /api/sis/students`, `GET|PATCH|DELETE /api/sis/students/<id>`, plus guardian/emergency/transportation/medical/document/activity/change-request sub-resources.
- Authorization: Bearer-token actor; `mock-jwt-token-admin` = superadmin; scope enforced per student (teachers/principals/students see only in-scope records, else `403 STUDENT_OUT_OF_SCOPE`); unauthenticated = `401`.
- No school-facing student IDs are generated or displayed; internal opaque keys stay invisible; student full names are the primary visible identifier.

### UI Pages & Assets
- `pages/admin/admin-students.html` — unified Admin Student Management page (directory + profile), replaces `pages/admin/admin-student-profiles.html`.
- `assets/js/ngis-sis.js` — shared controller: directory, search/filter/sort/pagination/column visibility/bulk archive/restore/export, 4-step Add Student wizard; loads `/api/sis/context` before rendering.
- `assets/js/ngis-sis-profile.js` — shared `window.NGIS_SIS_PROFILE.load(id,{root})` module with capability-based tabs (profile/enrollments/guardians/emergency/transportation/medical/documents/activities/account/audit/change-requests), profile PATCH modal, enrollment CRUD, document upload/replace/download/delete.
- `assets/css/ngis-sis.css` — directory/table/pagination/wizard/modal/document/profile styles; toast stack; `sis-badge-neutral`.
- Sidebar/link repointed in `assets/js/layout.js` (`student-profiles` → `pages/admin/admin-students.html`) and `pages/admin/admin.html` KPI link.

### Rules
- Real DB-backed data only; no fake/hardcoded records or placeholder statistics.
- Backend-enforced field permissions; capability-driven UI visibility.
- Never re-introduce retired modules (Attendance, school-facing Student ID).
- Do not break existing portals; verify regression tests stay green.

### Regression Tests
- `tests/test_sis_api.py` — context, directory, teacher out-of-scope, student self-masking, patch-no-changes, unauthenticated rejection.

## Staff Information Management System — Permanent (2026-12-24)

### Scope and Contract
- Backend: `backend/staff_store.py` + `backend/staff_service.py` + `backend/staff_information_api.py` (`/api/staff` blueprint registered in `server.py`).
- Canonical store: `data/academic.sqlite3` (staff tables created idempotently by `staff_store.py`: staff_profiles, staff_employment_history, staff_academic_qualifications, staff_teaching_assignments, staff_administrative_responsibilities, staff_documents, staff_audit_log).
- API: `GET /api/staff/context`, `GET|POST /api/staff/staff`, `GET|PATCH|DELETE /api/staff/staff/<id>`, `/staff/<id>/archive`, `/staff/<id>/restore`, `/staff/<id>/audit`, plus sub-resources for employment-history, academic-qualifications, teaching-assignments, administrative-responsibilities, documents, plus `/self`, `/change-requests`, `/grants`.
- Authorization: Bearer-token actor; `mock-jwt-token-admin` = superadmin; scope enforced per staff member; Admin manages, Principal scoped view, Teacher own record; unauthenticated = `401`.
- No school-facing staff IDs are generated or displayed; internal opaque keys stay invisible; staff full names are the primary visible identifier.

### UI Pages & Assets
- `pages/admin/admin-staff.html` — unified Admin Staff Management page (directory + on-demand profile modal), hero titled "Staff Information Management".
- `assets/js/ngis-staff.js` — shared controller `window.NGIS_STAFF`: directory with search/filter/pagination, create/edit modals, archive/restore, profile modal with tabs, document upload/download/delete.
- `assets/js/ngis-staff-profile.js` — shared `window.NGIS_STAFF_PROFILE.load(id,{root})` standalone full-page profile renderer.
- `assets/css/ngis-staff.css` — staff-scoped design tokens, table, modal, tabs, toast styles.

### Rules
- Real DB-backed data only; no fake/hardcoded records or placeholder statistics.
- Backend-enforced field permissions; capability-driven UI visibility.
- Empty PATCH bodies rejected with `400 NO_CHANGES` (no-op updates not permitted).
- Never re-introduce retired modules (Attendance, school-facing Student ID).
- Do not break existing portals; verify regression tests stay green.

### Regression Tests
- `tests/test_staff_api.py` — context, directory, auth, create, duplicate email, profile, update, archive/restore, audit, export, role-based access.

### 8. Change Log
- **2026-12-24 — Master MVP SPA Navigation & Single Shell**: Fixed root cause of duplicated
  branding/header/profile across all portals at the DOM source (`navbar.js`, `layout.js`,
  `hero.js`, `navbar.css`); removed CSS-hiding band-aids; wired immediate page-type-matched
  skeletons into `ngis-router.js`; added script-text caching and expanded `SHELL_ROOT_IDS`;
  added `tests/test_navigation_lifecycle.py` (74 checks) and `docs/architecture/navigation-lifecycle.md`.
- **2026-12-24 — Student Information Management System (SIS)**: Built admin-controlled Student
  Information Management System with one canonical student record synchronized across Principal,
  Teacher, and Student portals. Implemented `/api/sis` blueprint (`sis_service.py`, `sis_store.py`,
  `student_information_api.py`) with Bearer-token scope enforcement, `403 STUDENT_OUT_OF_SCOPE`,
  and student self-masking of restricted data. Created `pages/admin/admin-students.html` (directory +
  on-demand profile), `assets/js/ngis-sis.js` (shared controller: directory, search/filter/sort/
  pagination/column visibility/bulk archive/restore/export, 4-step Add Student wizard), `assets/js/ngis-sis-profile.js`
  (capability-based profile tabs: profile/enrollments/guardians/emergency/transportation/medical/
  documents/activities/account/audit/change-requests), and `assets/css/ngis-sis.css`. Repointed
  `assets/js/layout.js` and `pages/admin/admin.html` links from `admin-student-profiles.html` to
  `admin-students.html`. Added `tests/test_sis_api.py` (6/6 PASS: context, directory, out-of-scope,
  self-masking, patch-no-changes, unauthenticated rejection). Verified page returns HTTP 200 and
  profile endpoint returns all 15 data tabs for `DMO-STD-0107`.
- **2026-12-24 — Staff Information Management System**: Built admin-controlled Staff Information
  Management System managing Teachers, Principals, Assistant Principals, Academic Coordinators,
  Department Heads, and other staff. Implemented `/api/staff` blueprint (`staff_store.py`,
  `staff_service.py`, `staff_information_api.py`) with Bearer-token scope enforcement, role-based
  access (Admin manage / Principal scoped view / Teacher own record), `400 NO_CHANGES` on empty
  PATCH bodies, employment history preservation, field-level access control, audit logs, and
  document upload/download/delete/replace. Created `pages/admin/admin-staff.html` (directory +
  on-demand profile modal), `assets/js/ngis-staff.js` (shared controller), `assets/js/ngis-staff-profile.js`
  (standalone profile renderer), and `assets/css/ngis-staff.css`. Registered blueprint in `server.py`.
  Added `tests/test_staff_api.py` (15/15 PASS: context, directory, auth, create, duplicate email,
  profile, update, archive/restore, audit, export, role-based access). Verified page returns HTTP 200
  and `/api/staff/context` returns admin scope.

## Global Font System, Typography & Responsive UI Standard (2026-12-24 — SUPERSEDED 2026-12-27)
> **SUPERSEDED** by the 2026-12-27 Global Typography & Icon Master Prompt at the
> top of this file: Plus Jakarta Sans 400–800 + Material Symbols Outlined +
> `global-typography.css?v=2.0` weight hierarchy. Kept below for historical
> context only; do not restore the Red Hat Text / Instrument Sans / SVG assignments.
> **PERMANENT AUTHORITY**: This section supersedes all earlier Plus Jakarta Sans / Inter-only
> font assignments and the `font-weight <= 500` typography cap. All other design rules
> (colors, icons, spacing, motion, navigation, single shell, mobile refresh) remain intact.

- **Single canonical font link**: injected once by `assets/js/layout.js` (`#ngisGoogleFonts`) and
  added to every standalone page that does not load `layout.js`:
  `Red Hat Text:600`, `Instrument Sans:400;500;600`, `Spline Sans Mono:500`,
  `Plus Jakarta Sans:400;500`, `Inter:400;500`, `Kantumruy Pro:400;500`,
  `Material Symbols Outlined:wght@100..700`. `layout.js` removes duplicate/conflicting
  per-page Google Fonts links (preserving a Cinzel-only link for the institutional crest).
- **Single centralized typography layer**: `assets/css/global-typography.css` (loaded LAST by
  `layout.js` `_orderTail()`), with tokens in `assets/css/design-tokens.css` and
  `assets/css/design-system.css`. Full spec: `docs/design-system/typography.md`.
- **Font assignments**: `Red Hat Text 600` for main page/section titles (h1/h2);
  `Instrument Sans 400` body/paragraphs/inputs/table content/helper text; `500` buttons/labels/
  nav/tabs/table headings/selected nav; `600` card titles/strong emphasis; `Spline Sans Mono 500`
  identifiers/codes/timestamps; `Kantumruy Pro 400/500` ALL Khmer text. `Plus Jakarta Sans` and
  `Inter` remain optional supporting/fallback families only.
- **Language-aware rendering**: `--font-body` / `--font-heading` / `--font-mono` include
  `"Kantumruy Pro"` as a per-glyph fallback so mixed Khmer+English sentences render correctly;
  `:lang(km)` / `[lang="km"]` / `.khmer` give pure Khmer blocks Kantumruy Pro first with
  `--line-height-khmer: 1.65` to prevent clipping/overlap.
- **Shared tokens**: `--text-page-title` (clamp 22→26px), `--text-section-title` (17→19px),
  `--text-card-title` (16px), `--text-body` (14px), `--text-label` (13px), `--text-helper` (12px),
  `--text-button` (14px); `--weight-regular/medium/semibold`; `--line-height-heading/body/compact`;
  `--space-1..8`, `--input-height: 42px`, `--button-height: 40px`, `--control-radius: 8px`.
- **Component normalization**: forms, labels, inputs, buttons, tables, nav, tabs, modals and
  bottom sheets inherit the global system; compact filter/table toolbars keep their approved
  compact heights via explicit exclusion. Never add page-local `font-family` or hardcoded
  font weights that break the hierarchy.
- **Regression gate**: `py -3.14 tests/test_typography_system.py` must stay green (fonts,
  hierarchy, Khmer, alignment, responsive overflow across all portals and viewports).

## Global Filter Bar Design Standard (2026-12-24 — Permanent Lock)
> **PERMANENT AUTHORITY**: All search/filter toolbars across every portal use the white
> container + borderless filled-pill pattern shown in the Stitch "Learning Materials" toolbar.
> Do not introduce boxed/bordered inner pills, tinted outer containers, or per-page filter-bar
> variants that break this standard.

- **Single centralized layer**: `assets/css/global-filter-bar.css` is the LAST managed stylesheet
  in `layout.js` `_orderTail()` (after `global-typography.css`), so the pattern wins the cascade
  globally. It uses `:not(#__filter_never__):not(#__stitch_never__):not(#__flat_never__)` guards
  to out-specify legacy flat/boxed/Stitch rules without editing page-level declarations.
- **Canonical tokens**: `--fb-container-bg: #FFFFFF`, `--fb-container-border: #E0E4DE`
  (1px), `--fb-container-radius: 8px`, `--fb-pill-bg: #F1F5EE` (borderless, 8px radius,
  36px tall), `--fb-text: #181D19`, `--fb-muted: #4F5951`, `--fb-gap: 10px`,
  `--fb-pad-x: 8px`, `--fb-pad-y: 6px`. Outer container sits on `#F7FAF4` canvas.
- **Target families**: `.tp-filter-bar`, `.roster-filter-bar`, `.sub-filter-bar`,
  `.reports-filter-bar`, `.exw-filter-bar`, `.filter-toolbar`, `.ngis-filter-bar`,
  `.sa-toolbar`, `.inc-toolbar`, `.nb-toolbar`, `.ld-toolbar`, `.news-search-bar`,
  `.sr-toolbar`, `.wktt-toolbar`. Search grows (`flex: 1 1 auto`); dropdowns and the
  transparent right-aligned refresh/reset button stay compact.
- **Responsive**: `<= 767px` wraps cleanly; nested control wrappers (`.lesson-filter-controls`,
  `.roster-desktop-filters`, `.nb-desktop-filters`) and grid-based filter bars collapse to a
  single column so option labels never clip; no horizontal overflow at 320–1440px.
- **Accessibility**: `:focus-visible` 2px `#176B45` outline preserved; `prefers-reduced-motion`
  honored; dark-theme tokens defined. Never alter handlers, ARIA roles, or data fetching.
- **Regression gate**: `py -3.14 tests/test_global_filter_bar.py` must stay green (last-sheet
  order, container/pill tokens across all 5 portals, responsive overflow + no clipped selects).

## Table Row Action Hover Labels (2026-12-25 — Permanent Lock)
> **PERMANENT AUTHORITY**: Icon-only action buttons inside table rows show a concise hover/focus
> text label. This is a scoped exception to the global "zero hover popups" rule — it applies ONLY
> to table-row action controls, never to nav, topbar, filter bars, or general UI.

- **Centralized engine**: `assets/js/action-hover-label.js` + `assets/css/action-hover-label.css`,
  auto-loaded by `layout.js` (CSS appended last in `_orderTail()`). Never build a per-page tooltip.
- **Text source**: `aria-label` (native `title` / `data-tooltip` are stripped globally by
  `ux-system.js`); strips the ` — <student name>` suffix on report rows so the label stays concise.
  Every `.action-icon-btn` MUST carry a meaningful `aria-label` — this is the single source of
  truth for both screen readers and the hover label.
- **Target selector**: icon-only buttons inside `td` / `.action-group` / `.table-actions` /
  `.tp-table tbody`. Delegated `pointerover`/`pointerout` + `focusin`/`focusout` events (no
  per-button listeners), so dynamic rows and SPA navigation work automatically.
- **Presentation**: one `#ngisActionHoverTip` fixed-position body-level element (escapes
  `overflow-x:auto` table scrollers), `#29352E` surface / `#FFFFFF` 12px/500 text, 6px radius,
  arrow caret, viewport-clamped with above/below flip, `pointer-events:none`, `aria-hidden="true"`.
  Dark theme inverts. `Escape`, click, scroll-away, and SPA navigation dismiss it.
- **Touch / reduced motion**: never shown on touch (`pointerType === 'touch'` and `@media
  (hover: none)`); transitions disabled under `prefers-reduced-motion`.
- **Regression gate**: `py -3.14 tests/test_action_hover_label.py` must stay green.

## Global Empty State System (2026-12-25 — Permanent Lock)
> **PERMANENT AUTHORITY**: No page may leave a blank table body, unexplained whitespace, a bare
> dash, or an API error presented as an empty dataset. Every empty situation must explain what is
> missing, why, and what the user can do next (if permitted). Applies to every portal and page.

- **Single centralized component**: `assets/js/ngis-empty-state.js` (v3.0, `window.NGIS_EMPTY`),
  auto-loaded by `layout.js`, with `assets/css/global-empty-states.css` as the LAST managed
  stylesheet in `_orderTail()` and `assets/js/ngis-empty-normalizer.js` auto-loaded. Never build a
  per-page empty-state design or reuse the retired 120px filing-cabinet illustration.
- **Visual standard**: small 20px thin outlined SVG icon (17px compact), 14px Red Hat Text 600
  heading, 12.5px Instrument Sans 400 description, filled 36px buttons (shade-only states, no
  hover lift/scale), no card wrapper, no gradients, no emojis, no oversized illustrations. Compact
  variant for dashboard widgets and profile sections; regular for tables/pages. Dark theme +
  `prefers-reduced-motion` supported.
- **Variants (distinct wording)**: `no-data` ("No <entity> yet" + permission-gated Create),
  `search` ("No <entity> found" + Clear Search), `filter` ("No records match these filters" +
  Clear Filters), `error` ("We couldn't load this information" + Try Again), `restricted`
  ("Access restricted", no action), `not-yet` ("Not available yet", no action), `widget`/`section`
  (compact). Preserve user's search/filter text until they choose to clear it.
- **Tables**: use `NGIS_EMPTY.buildTableRow(colspan, opts)` with `colspan` from the actual `thead`
  count; keep the header, center across full width, never insert a fake data row, hide pagination
  when empty (`.ngis-pag*` via `:has()`), and never confuse loading (skeleton/`aria-busy`) or API
  errors with empty datasets. Never print raw `error.message` to users — log to console and render
  the canonical `error` variant. Preserve numeric `0` via `cellValue()`.
- **Permissions & data**: all actions gated by `NGIS_EMPTY.userHasPermission()`; students never see
  administrative Add/Create/Upload controls. Use real API/database results only — no placeholder
  records or invented statistics.
- **Auto-normalizer**: `ngis-empty-normalizer.js` upgrades legacy plain-text empty rows into the
  canonical component (SPA-aware, debounced MutationObserver), inferring context from
  `data-page`/`data-id`/filename and classifying search/filter/error/restricted/not-yet/no-data.
  Never touches loading/skeleton rows, `aria-busy` containers, or rows with interactive elements.
- **Regression gate**: `py -3.14 tests/test_global_empty_states.py` must stay green (7 variants,
  small icon, colspan, permissions, secondary actions, cellValue(0), live search-empty, legacy-row
  normalization, raw-error suppression, pagination hiding, 320–1440px across all 5 portals).

## Mobile Sidebar Drawer Layout (2026-12-25 — Permanent Lock)
> **PERMANENT AUTHORITY**: The mobile navigation drawer (`<=1024px`) is a three-zone flex column,
> never a bottom-sheet form popup. Applies to every portal and every phone/tablet width.

- **Root cause locked out**: `assets/js/bottom-sheet-adapter.js` auto-adoption MUST exclude
  `#sidebar` / `.sidebar` / `[data-purpose="primary-sidebar"]` via `isPrimarySidebar()` (in
  `looksLikeOverlay`, `adopt`, and `scan` release). `layout.js` sets `role="dialog"` on the open
  drawer for focus trapping, which previously caused the adapter to tag `#sidebar` with
  `.ngis-auto-sheet` and `.side-nav` with `.ngis-auto-sheet-card` — `native-ui.css` then ripped
  `.side-nav` out of flow (`position:absolute; bottom:0`) and centered the header/footer mid-screen.
  Never remove this exclusion.
- **Canonical layout** (`assets/css/mobile-shell.css` §9, ID-anchored selectors that outrank
  class-only auto-sheet rules at any load order): `#sidebar` = exact `100dvh` border-box with
  `padding: var(--ngis-sa-top) 0 var(--ngis-sa-bottom)`, `flex-direction:column`,
  `justify-content:flex-start`, `align-items:stretch`; `.side-brand` = fixed top header with a
  `38–42px` close button; `.side-nav` = the ONLY vertical scroller (`flex:1 1 auto; min-height:0;
  overflow-y:auto; padding-bottom:24px; scroll-padding-bottom:24px`); `.side-foot` = pinned bottom
  actions (`Help & Support`, `Log out`, `flex:0 0 auto`). Never add `overflow-x:hidden` or
  `flex-shrink` to nested `.nav-group` / `.nav-subgroup` containers — that turns them into
  shrinkable flex items and squashes collapsible subgroup labels.
- **Scrim & overflow**: `#scrim.scrim.show` dims the main page (`rgba(20,35,27,.36)`, `z-index:990`,
  sidebar `1000`); floating bottom dock hidden while drawer open; no horizontal scrolling.
- **Responsive tokens**: `--ngis-sb-drawer-w`, `--ngis-sb-header-h`, `--ngis-sb-row-h`,
  `--ngis-sb-foot-row-h`, `--ngis-sb-tap`, `--ngis-sb-font`, `--ngis-sb-group-font` scale at
  `<=359px`, `360–430px`, `431–1024px`, and short landscape (`max-height:560px`). Preserve existing
  NGIS fonts, colors, outlined icons, and per-portal active-row styling.
- **Regression gate**: `py -3.14 tests/test_mobile_sidebar_responsive.py` must stay green
  (631 checks across 320/360/375/390/430/768/1024px + short landscape, all portals).

## Student Portal Stitch Redesign (2026-12-25 — Permanent Lock)
> **PERMANENT AUTHORITY**: The Student Portal uses the centralized Stitch layout/geometry layer
> `assets/css/student-stitch.css` (scoped strictly to `body[data-role="student"]` /
> `body[data-portal="student"]`) mapped onto the app's own fonts and color tokens — never the
> template palette. Applies to Student pages and student-accessed shared department pages.

- **Injection order**: `layout.js` manages `student-stitch.css` in `_orderTail()` /
  `_isManaged()` immediately before `global-typography.css`, so the app's unified font system
  remains the final typography layer. Never remove it from managed tail order.
- **Canvas & geometry**: centered `max-width:1168px` canvas, `24px` gutters, `24px` vertical
  rhythm, flat transparent page headers, white `12px`-radius `1px #E1E9E3` cards with no shadow,
  `#F1F5EE` filled controls, rounded-full status pills. Green hero strips and page-banner cards on
  student subpages are retired. Profile identity block (`.ac-profile-header`) is a white card;
  at `<=640px` the avatar sits beside the name with `.ac-change-photo` on its own full-width row.
- **Sliding-pill active tab contrast (locked fix)**: `[data-ngis-sliding-tabs]` with a green
  `.ngis-seg-indicator` (AGENTS.md global filled-button documented exception) MUST keep white
  (`#FFFFFF`) active labels — on the active button AND its label/count spans. `flat-surfaces.css`
  `--flat-active-color` and `global-filter-bar.css` `--fb-muted` previously overrode active text
  to green/grey, causing invisible green-on-green labels on Assignments / Profile / Grades.
  The canonical override lives in `global-filter-bar.css` §7 (loaded after both conflicting
  sheets, high specificity via `:not(#__filter_never__):not(#__stitch_never__):not(#__flat_never__):not(#__fb_active_never__)`).
  Never revert active sliding-pill labels to `--flat-active-color` or `--fb-muted`.
- **Calendar month nav**: `ngis-pagination.js pagClassify()` exempts `.cal-nav-btn, .cal-month-nav`
  (alongside `.exam-month-switcher, .calendar-nav`) so structural discovery never injects
  "Previous Page" / "Next Page" text into calendar month arrows.
- **Regression gate**: `py -3.14 tests/test_student_stitch_responsive.py` must stay green
  (501 checks: full viewport sweep 320–1440px + active-tab white-label contrast + calendar
  month-nav label injection checks).

## Global Layout, Alignment & Border System (2026-12-25 — Permanent Lock)
> **PERMANENT AUTHORITY**: All portals, pages, components and footers share one centered
> content canvas, one alignment primitive set, tabular numerals, truncation, and a canonical
> radius scale. Refactor shared tokens/classes first; do not patch pages one-by-one.

- **Tokens** (`assets/css/design-tokens.css` §9): `--ngis-layout-max: 1168px`,
  `--ngis-gutter-x: 24px` (16px <=1023px, 12px <=359px), `--ngis-header-gap: 12px`,
  `--ngis-action-col: 132px`, `--ngis-radius-card: 12px`,
  `--ngis-radius-card-compact: 10px`, `--ngis-radius-control: 8px`,
  `--ngis-radius-control-sm: 6px`, `--ngis-radius-pill: 9999px`, `--ngis-line`,
  `--ngis-tint-subtle`. No new colors introduced.
- **Managed layer**: `assets/css/global-layout-system.css` (`?v=1.6`), injected by
  `layout.js` `_orderTail()` / `_isManaged()` after `global-filter-bar.css` and before
  `action-hover-label.css` / `global-empty-states.css` (preserves the documented
  tail-sheet invariants). Wraps page headers, main content roots and page-level footers
  in the same centered container; aligns `.hero-body` inner content to the same column.
  Never touches the locked mobile sidebar drawer (`#sidebar`/`.side-*`), button fills,
  active sliding-pill white labels, or font families.
- **Alignment**: `.ngis-align-row`, `.ngis-align-grid`, `.ngis-meta-row`, `.ngis-actions`
  primitives; baseline alignment for icons, badges, chevrons and action columns;
  `font-variant-numeric: tabular-nums lining-nums` on times, dates, scores, prices,
  counters and numeric table cells; `.ngis-truncate`, `.ngis-clamp-1/2/3` and clamped
  card/row titles, meta text, and consistent action column widths.
- **Border/radius cleanup**: cards 10–12px, controls 6–8px, pills 9999px; remove
  redundant borders on nested cards and full-bleed bars (toolbars, filter bars,
  search bars, card headers/footers, list rows) in favor of a single structural
  divider, spacing, or subtle tint. Never reintroduce ad-hoc 4/5/7/9/14/16/999px
  radii on cards, controls, rows or bars.
- **Regression gate**: `py -3.14 tests/test_global_layout_system.py` must stay green
  (484 checks across all 5 portals + shared at 320/768/1024/1440px). Updated companion
  gates: `test_global_filter_bar.py` (single-divider container border),
  `test_typography_system.py` (managed tail allowlist).

### Student Stitch v2.0 — Full Template Replacement (2026-12-25)
> **PERMANENT AUTHORITY**: `assets/css/student-stitch.css` (`?v=2.3`) is now the complete
> Student Portal design layer reproducing all 24 Stitch template screens (12 desktop +
> 12 mobile), not just a geometry overlay. Replace page-specific boxy/legacy presentation
> through this single scoped layer first; never reintroduce the old green hero strips,
> white-on-white hero titles, or table-based assignment lists on the Student Portal.

- **Critical fix**: `hero.css` forces `.hero-title` white for green heroes; because Stitch
  flattens `.hero:has(.hero-body)`, `student-stitch.css` §2 restores `--st-on-surface` ink
  on all flattened student hero titles (fixes invisible white titles on departments,
  department hub, announcements, services and student-accessed shared pages).
- **Canvas**: `max-w-6xl` (1152px) centered, 24px gutters, 24px vertical rhythm, flat
  eyebrow + headline-lg header (app 26px/34px desktop; 20px/28px mobile), white 12px
  cards with 1px `#E1E9E3` border and no shadow, `#F1F5EE` filled controls, 8px control
  radius, rounded-full semantic status pills, green filled active tabs with white labels.
- **Template-faithful components**: 3-column department / module / material card grids;
  Academic Calendar 8/4 grid with Schedule Details; Lesson Details 8/4 viewer + details;
  Notebook / Notebook Editor 3/9 sidebar + main; Assignments Stitch task cards with due
  pills, subject chips, resource buttons, green Upload Submission and overdue alert bar;
  Profile green initials avatar + 2-column info cards; Exams month pills + grouped day rows;
  Reports rows with ViewCard actions.
- **Assignments renderer**: `assets/js/student-assignments-ui.js` (`?v=4.1`) renders
  `.sa-task-list` → `.sa-task-card` at every width; preserves all `data-action`, `data-id`,
  and `data-ngis-row-*` hooks (presentation-only change, no business logic/copy changes).
- **Mobile**: single-column grids `<=1023px`, full-width task card head `<=767px`,
  `12px` gutters `<=359px`; hamburger + mobile back-nav and bottom dock unchanged.
- **Gates**: `test_student_stitch_responsive.py` (501), `test_global_layout_system.py` (484),
  `test_typography_system.py` (212, app h1 26px preserved), `test_mobile_refresh_regression.py` (91).
- **v3.3 conflict resolution (2026-12-25)**: `student-stitch.css` (?v=3.3, injected by `layout.js`)
  removed `.ngis-page-banner` from the §3 white-card list so §2 flat headers actually win;
  §7 stacks `.ac-info-grid` on `<=767px` with `:not(#__stitch_never__)` so the desktop
  two-column rule cannot override it; §14 adds four `:not(#...)` guards on `.sa-tabs` and
  `.sa-tab-btn` to out-specify `global-filter-bar.css` §3 (icon-reset padding/min-width/
  margin-left/flex-shrink), `shared-components.css` `[role="tab"]` 16px padding, and
  `global-typography.css` button font-size so mobile tabs never clip; §21 aligns student-scoped
  Learning Materials `.oak-card` to the Stitch compact resource card; §22 flattens the
  Notifications `.card` wrapper so item cards are direct white Stitch cards. The duplicate
  "Student Services" title block inside the inner hub card was removed (hero.js owns h1);
  §18 dashboard `.workspace-hero-title` was aligned to canonical app h1 26px/34px desktop
  and 20px/28px mobile (fixes `test_typography_system.py`), and §23 fits the profile
  tab bar at `<=359px`; §24 keeps only low-opacity outer card borders on `student.html`
  (`--st-hairline: rgba(23, 107, 69, 0.09)`) and removes all nested divider lines
  (nav cards, row separators, calendar cells, avatars, toolbars).

### Student Stitch v5.1 — Exact Three-Zip Template Replacement (2026-12-26)
> **PERMANENT AUTHORITY**: `assets/css/student-stitch.css` (?v=5.4, injected by `layout.js`)
> plus `assets/js/student-stitch-ref.js`, `pages/student/js/dashboard-stitch.js` and the
> presentation renderers below reproduce the exact layouts of all 28 provided Stitch screens
> (zip 1: 12 student screens desktop+mobile; zip 2: Upload Lesson modal; zip 3: Student
> Dashboard desktop + easy-UX mobile), using NGIS fonts (Red Hat Text / Instrument Sans /
> Spline Sans Mono) and NGIS colors (#176B45 green, #F7F9F7 canvas, #F1F5EE controls).
- **No hero-body on Student/Admin**: `assets/js/hero.js` never renders `.hero-body` for
  `activeRole === 'student' | 'admin'`; `pages/student/js/hero.js` sets `shouldShowHeroBody=false`.
  Each Student/Admin page owns its own flat `<h1>` inside `<main>` (one h1 per page);
  `NGISBackNav` mounts the floating mobile Back button automatically.
- **Rebuilt presentation renderers (data/API/hooks/permissions untouched)**:
  - `student-timetable.html`: weekly 5-day matrix on desktop + 6-day session cards on mobile,
    All Days/Mon–Sat tabs, legend, Print Schedule; falls back to published `10A` preview when
    anonymous (public `/api/timetable/published/class/*` endpoint).
  - `student-exams.html` + `js/student-exams.js`: single search/filter card, 12-month grid +
    Today, flat date-row cards with room chip + status pill; opens at top (`autoScrollToday:false`);
    `assets/js/ngis-exam-calendar.js` scrolls month pills horizontally only (never page).
  - `student-grades.html` + `js/student-reports.js`: single report table with 4 columns
    (Grading Period & Term / Status / Note or Feedback from Teacher / Actions ViewCard).
  - `student-notebook.html` + `js/notebook-drive.js`: 3 subject notebook cards, unified
    toolbar card, file rows with right star/kebab; outlined NGIS icons.
  - `student-assignments.html` + `assets/js/student-assignments-ui.js`: "Active & Pending
    Tasks" caption, outlined subject icon, warning hint pill, clock meta, overdue alert icon.
  - `student.html` + `js/dashboard-stitch.js`: desktop stacked today classes + icon
    announcements; mobile easy-UX Now card + 3-link row + Due Soon + Announcements (reads
    live `workspace.js` data, reuses `NGISWorkspace` handlers).
  - `pages/shared/departments.html`, `department.html`, `announcements.html`, and
    `pages/student/student-services.html`: flat `.st-ref-head` headers; student-scoped
    outlined icons, Refresh button and department hub eyebrow via `student-stitch-ref.js`.
  - §35 styles `.sa-modal-panel` to the zip-2 Upload Lesson modal (centered dialog on
    desktop, bottom sheet with drag handle on mobile).
- **Important CSS specificity note**: legacy `ui-cleanup.css` has a `[class*="card"]` rule
  with 22 attribute guards (`border:none !important`); all Stitch reference card borders
  use two `:not(#id)` guards (§28+), and `global-filter-bar.css` selects are beaten with
  four `:not(#id)` guards. Do not remove these guards.
- **Gates**: `scratch/verify_student_all.py` (938 across 20 student-accessible pages ×
  320/390/768/1024/1440px) plus all existing `tests/*.py` gates.

### Student Stitch v5.4 — ZIP 4 Student Profile Replacement (2026-12-26 — Permanent Lock)
> **PERMANENT AUTHORITY**: `assets/css/student-stitch.css` (?v=5.4) §36 "STUDENT PROFILE v3 —
> ZIP 4" + `assets/js/account-settings.js` (?v=1.1.0) student branch + clean `.stp-page`
> shell in `pages/student/student-profile.html` reproduce `student_profile_desktop` and
> `student_profile_mobile` from `stitch_modern_responsive_ui_redesign (4).zip` using NGIS
> fonts (Red Hat Text / Instrument Sans / Spline Sans Mono) and NGIS colors.
- **Markup**: `student-profile.html` body = `#profileContent.stp-page` with flat
  `<h1 class="stp-title">My Profile</h1>` + `#accountSettingsRoot.stp-root` (no hero-body,
  no `.ac-tabs-wrap`). `account-settings.js` renders `stpIdentityCardHtml()` +
  `stpTabsHtml()` + `.stp-panel-wrap` (Personal Information / Activity Logs).
  Teacher path is untouched (`IS_STUDENT_PROFILE` branch only).
- **Layout invariants**:
  - `.subpage-container` is a flex child of `.main`; `#profileContent.stp-page` needs
    `flex: 0 0 auto !important; height: auto !important`, `.stp-root` `flex: 0 0 auto`, and
    `.stp-card` `flex-shrink: 0` — otherwise `overflow:hidden` cards collapse to one line.
  - `.stp-info-card` is `height:auto`; only `.stp-grid-2 > .stp-info-card` is `height:100%`
    (the wide Academic Information card must not inherit grid stretch).
  - `.stp-tab` requires `margin: 0 !important` (legacy `.ngis-segmented > button` adds 32px
    top margin and breaks the sliding indicator alignment).
  - Sliding indicator is the filled active tab: desktop underline `border-radius: 6px 6px 0 0`,
    mobile 2-col segmented card `border-radius: 6px`; active label stays white.
  - Class host `#pf2Grade` (strict student-classes) is styled inline as
    `Grade 10A · Khmer Studies Department` via `.ngis-sc-dept::before`; `.ngis-other-classes`
    is hidden (Other Classes disclosure shows the full list).
  - Mobile: long/short label pairs (`.stp-tab-long`/`.stp-tab-short`, `.stp-oc-long`/`.stp-oc-short`,
    `.stp-note-long`/`.stp-note-short`, `.stp-act-long`/`.stp-act-short`); "Personal Information"
    heading hidden; Main Class row stacks left-aligned (`.stp-row.stp-row--stack`).
  - Busy buttons: `shared-components.css` hides all children of `button[aria-busy="true"]`;
    §36.4 restores `visibility: visible` for `.stp-btn[aria-busy="true"] > *` so the spinner +
    "Refreshing…" label stay visible.
- **Guard pattern**: `:not(#__stp_a):not(#__stp_b):not(#__stp_c)` (chained, no whitespace).
- **Functionality preserved**: tab switching + `?section=` URL, keyboard tab roving,
  Other Classes disclosure, Edit Information sheet (`[data-action="edit-profile"]` →
  `.ngis-sheet-panel--account`), Change Photo picker + preview sheet
  (`#acPhotoInput` → `.ngis-sheet-panel--account-photo`), Activity Logs refresh /
  retry / load-more / empty / error / skeleton states, avatar error fallback, strict
  student-classes host, `NGISStudentClasses.refresh()`.
- **Gates**: `tests/test_student_stitch_responsive.py` 501, `test_global_layout_system.py`
  476, `test_typography_system.py` 211, `test_global_filter_bar.py` 70,
  `test_navigation_lifecycle.py` 74, `scratch/verify_student_all.py` 938,
  `scratch/profile-z4/probe_interactions.py` 15 (edit/photo/refresh flows),
  `scratch/profile-z4/verify.py` (ZIP 4 geometry at 1440/768/390/320).

### Student Classwork Portal — ZIP Single Source of Truth (2026-12-27 — Permanent Lock)
> **PERMANENT AUTHORITY**: `pages/student/student-assignments.html` +
> `assets/css/classwork-zip.css` + `assets/js/classwork-zip-ui.js` +
> `assets/js/student-assignments-store.js` reproduce the four screens of
> `stitch_nexus_classwork_portal.zip` (`classwork_feed`, `classwork_feed_mobile`,
> `assignment_details_desktop`, `assignment_details_mobile`) using NGIS fonts
> (`Red Hat Text` / `Instrument Sans` / `Spline Sans Mono`) and NGIS palette.
> This **replaces** the old `student-assignments.css` / `student-assignments-ui.js`
> design and the v3.0 section above for this page only. Do NOT restore old
> `.sa-*` cards/tables, old toolbar chrome, old 4-tab labels, or old radii here.
- **Build pipeline**: edit `scratch/classwork-portal-zip/classwork-zip.base.css`
  then regenerate `assets/css/classwork-zip.css` via
  `py -3.14 scratch/classwork-portal-zip/build_css.py`. The generator adds six
  chained `:not(#__cw_a__)...:not(#__cw_f__)` shields plus `!important` so the
  ZIP layout beats managed tail sheets injected late by `layout.js`.
- **Layout invariants**: single `<h1>Classwork</h1>` (mobile title is a styled
  `<span>`); `.cw-mob-only.cw-mob-only` is hidden at `>=768px` (beats component
  display rules); `[hidden][hidden][hidden]` beats component display rules;
  `.cw-detail-appbar` is `position:fixed; top:var(--cw-nav-h)` on mobile with
  `.cw-mobile-header-stack.cw-mob-only { display:block }`; mobile search row
  icon wrappers `[data-ngis-icon]` must be pinned to 18/16px (global filter-bar
  CSS otherwise inflates them to 36–52px and overflows 390px).
- **Typography**: no `font-weight >= 700` (global typography gate); ZIP weights
  are mapped to 600 while keeping ZIP sizes and spacing.
- **Functionality preserved**: store-backed tabs/search/subject/teacher/status/
  sort/pagination, `?dept=` and `?classId=` URL scope, checklist, accordions,
  upload simulation, preview/download, submit + success modal, SPA lifecycle,
  pull-to-refresh, and `window.NGIS_SA_UI` compatibility API.
- **Intentional gate exemptions**: `test_global_filter_bar.py` skips the old
  white/bordered container assertions for `student-assign` (ZIP toolbar is a flat
  transparent strip); `test_global_layout_system.py` allows `24px` radius on
  `student-assignments.html` (ZIP hero/card radius). All other global gates,
  including `test_typography_system.py`, `test_global_empty_states.py`,
  `test_mobile_refresh_regression.py`, and `test_navigation_lifecycle.py`,
  remain in force.
- **Verification**: `scratch/classwork-portal-zip/probe_visual.py`
  (1440/768/390/320), `scratch/classwork-portal-zip/probe_interactions.py`
  (28 checks), and the `tests/*.py` gates above.

### Student Academic Results — ZIP Single Source of Truth (2026-12-27 — Permanent Lock)
> **PERMANENT AUTHORITY**: `pages/student/student-grades.html` +
> `assets/css/grades-zip.css` + `pages/student/js/student-reports.js?v=5.0`
> reproduce the four screens of `stitch_nexus_classwork_portal (1).zip`
> (`my_results_reports_desktop_redesigned`, `my_results_reports_mobile`,
> `report_card_details_desktop`, `report_card_details_mobile`) using NGIS fonts
> (`Plus Jakarta Sans`) and NGIS palette (`#176B45`, `#F7F9F7`, `#F0F4F6`,
> `#E8F3ED`). This **replaces** the "Student Academic Reports & Records —
> Document Library (v2.0)" section above and the v5.1 `.sr-*` table/segmented
> presentation for this page only. Do NOT restore old report rows, sliding
> tabs, or old `student-reports.css` styles here.
- **Build pipeline**: edit `scratch/grades-zip/grades-zip.base.css` then
  regenerate `assets/css/grades-zip.css` via `py -3.14 scratch/grades-zip/build_css.py`.
  The generator adds eight chained `:not(#__gr_a__)...:not(#__gr_h__)` shields
  plus `!important` to beat `layout.js` managed tail and `global-typography.css`
  (which uses seven shields). Scope: `body[data-page="student-grades"]`.
- **Layout invariants**: desktop sticky 300px filter aside (Search / vertical
  Report Type tabs / Academic Year / Refresh + Download All) + 2-col report card
  grid (3/page) + ZIP pagination bar; mobile search + year/refresh/download row
  + horizontal pill tabs + single-column cards; details viewer = ZIP 8/4 desktop
  split (Report Header, Teacher's Note & Feedback, Uploaded Document) and mobile
  top app bar + stacked cards; fullscreen modal reparents `#srCanvasStage`.
  Native selects carry `data-ngis-select-skip="true"` (ZIP chevron); pager and
  grid carry `data-ngis-pag-skip`; `#srViewer > .ngis-auto-handle` is hidden so
  the bottom-sheet adapter never shrinks the full-screen details view.
- **Functionality preserved**: `/api/student/academic-reports` single fetch,
  client-side category/year/search filtering with synced desktop+mobile
  controls, `?dept=` URL scope, pagination, PDF.js canvas + real image blob
  rendering, zoom/page nav/fit-width, download/print, fullscreen modal, scroll
  lock (`NGIS_SCROLL_LOCK` owner `sr-viewer`), backdrop/Escape/Back dismiss,
  and reopen-after-close guard.
- **Intentional gate exemption**: `test_student_stitch_responsive.py` skips its
  legacy sliding-pill active-tab assertion for `student-grades.html` (ZIP uses
  vertical/pill filter tabs, not `[data-ngis-sliding-tabs]`).
- **Verification**: `scratch/grades-zip/probe_visual.py` (1440/768/390/320),
  `scratch/grades-zip/probe_interactions.py` (49 checks), and `tests/*.py` gates.

### Global UI Master MVP+ — Compact Shell, Pill Toolbar & Icon-Font Lock (2026-12-27 — Permanent Lock)
> **PERMANENT AUTHORITY**: two managed tail sheets standardise the whole system
> (Student, Teacher, Principal, Admin, Super Admin) without redesigning any
> page: `assets/css/global-ui-compact.css` and `assets/css/student-pill-ui.css`.
> Both are appended by `assets/js/layout.js` `_orderTail()` AFTER
> `global-layout-system.css` and BEFORE `global-empty-states.css`, and are listed
> in `_isManaged`. Never link them per-page and never re-order them ahead of
> `global-filter-bar.css`.
- **Build pipeline**: edit `scratch/ui-opt/global-ui-compact.base.css` /
  `scratch/ui-opt/student-pill-ui.base.css`, then regenerate with
  `py -3.14 scratch/ui-opt/build_css.py` (adds eight chained
  `:not(#__uo_a__)…:not(#__uo_h__)` / `:not(#__sp_a__)…:not(#__sp_h__)` shields
  plus `!important`). Bump the `?v=` query in `layout.js` after every rebuild.
- **Shell standards (desktop ≥1025px only — the mobile drawer keeps its locked
  responsive width/row scaling)**: sidebar `240px` (`#sidebar`, `--sidebar-w`
  stays 256px in `app.css` for the collapsed math), `.side-nav` padding
  `8px 8px 16px`, nav rows `min-height:36px` / `padding:6px 8px`, nested indent
  `8px/6px`, group label `26px`; `.shell > .main` offset `240px` +
  `calc(100% - 240px)`. `.nav-link-label` wraps (`white-space:normal;
  overflow-wrap:anywhere`) at every viewport so labels never clip mid-word
  ("Academic Departme…").
- **Topbar standards**: `.hero .htb-search-wrap { flex:1 1 240px; min-width:140px;
  max-width:420px }` (mobile `flex:1 1 160px; min-width:120px`), right controls
  and profile chip `flex-shrink:0`, `.htb-chip-text` max `160px`, `Ctrl K` hint
  hidden `<=1279px`. Search must always be able to shrink before any action
  icon or the profile chip collides.
- **Compact rhythm**: `.ngis-card` / `.workspace-card` padding `18px`,
  `.ngis-section` / `.workspace-section` margin-bottom `20px`, badges/pills
  never shrink or wrap, page-head rows `flex-wrap:wrap; gap:12px;
  align-items:flex-end`, and legacy `.main > .page.flex-col` shells are forced
  to `flex-direction:column` (gap `20px` for `.gap-6`) because the Tailwind
  utility layer is not present on every page.
- **Student pill language** (`html body[data-role="student"]`): white borderless
  `24px` toolbar surfaces with the low-opacity shadow; pill search fields and
  selects `42px` / `9999px` radius / `#F0F4F6`; pill tabs
  (`.cw-tab, .wktt-day-btn, .st-tt-mtab, .ngis-seg-tab, .workspace-tasks-tabs
  button, .cal-view-pills button, .category-filter-btn, .lf-tab, .sr-tab`)
  `38px` with `#F0F4F6` idle and solid `#176B45` + white text when active;
  classwork keeps its green sliding indicator (tab fill stays transparent);
  pager buttons `38px` pill. Card grids 3-up desktop / 2-up `<=1023px` / 1-up
  `<=767px`.
- **Icon-font invariant**: `.material-symbols-outlined` must ALWAYS compute
  `font-family: "Material Symbols Outlined"`. `global-typography.css`'s
  `button span`, `.btn span` and `[role="tab"] span` rules exclude
  `:not(.material-symbols-outlined)` — without that exclusion they out-specify
  the icon rule and the mobile chip dock renders raw ligature names
  (`content_paste`, `home`) as text.
- **Gate updates**: `test_typography_system.py` `gtLast` allows
  `global-ui-compact.css` and `student-pill-ui.css`;
  `test_global_filter_bar.py` checks the last **five** tail links (filter bar
  now sits before the compact/pill/empty-state sheets);
  `test_global_layout_system.py` adds `24px` to the canonical radius set (the
  approved ZIP surface radius used by classwork/department/compact toolbars).
- **Verification**: `scratch/ui-opt/probe_global_ui.py` (120 checks:
  1920/1440/1366/1024/768/390/375 across 12 pages, sidebar width, main offset,
  topbar collision, pill tabs, no horizontal overflow),
  `scratch/ui-opt/audit_site.py` (34 pages x 1440/390 typography/overflow/
  oversized audit), and the `tests/*.py` gates.

### Academic Departments Listing — ZIP Single Source of Truth (2026-12-27 — Permanent Lock)
> **PERMANENT AUTHORITY**: `pages/shared/departments.html` +
> `assets/css/departments-zip.css` reproduce the "Lumina Academy — Academic
> Departments" screen from `princple.zip` using NGIS fonts (Plus Jakarta Sans)
> and palette (#176B45, #F7F9F7, #F0F4F6, #29352E, #8A4D04). Do NOT restore the
> old `.st-ref-head` / `.dept-card` / student-stitch presentation, Tailwind
> hero overlap, or border+lift cards on this page.
- **Build pipeline**: edit `scratch/depts-zip/departments-zip.base.css`, then
  regenerate `assets/css/departments-zip.css` via
  `py -3.14 scratch/depts-zip/build_css.py`. The generator adds **nine** chained
  `:not(#__dp_a__)…:not(#__dp_i__)` shields + `!important` — nine, not eight,
  because the student pill sheet (`student-pill-ui.css`) reaches this page via
  layout.js's `data-role="student"` and its `:is(…, .ngis-search, …)` rule is
  (0,10,2); the extra shield keeps the ZIP search field (12px radius, 16px
  input) winning the cascade. Scope: `body[data-page="departments"]`.
- **Layout invariants**: 1280px canvas (20px gutters mobile / 40px ≥768px),
  header = date line + 32px/40px/-0.02em/700 h1 + white Refresh button (icon
  spins 500ms on click), white 16px search card wrapping a 12px `#F0F4F6`
  field (16px input, focus ring `rgba(23,107,69,.2)`), grid 1 col → 3 cols at
  ≥768px with 24px gap; cards = white 16px radius, 24px padding, 44px/12px
  icon tile (3 tints: green-soft / neutral / amber-soft), 12px/600 uppercase
  division label, 20px/600 title, 14px chair row, `mt-auto` `#F0F4F6` 12px
  footer box (green uppercase label + 16px/600 course + 14px meta). Hover =
  shadow lift + `scale(1.02)`, never border color changes.
- **student-stitch-ref.js injection suppressed**: it appends a legacy
  `#stDeptRefreshBtn` into page heads — `departments-zip.css` hides
  `.st-dept-refresh-btn` (the ZIP refresh button replaces it).
- **Functionality preserved**: live search filter over `.dp-card` (clear
  button, Escape clears, empty state + Reset Filters), `data-category` /
  `data-dept` hooks, card click/keyboard navigation to
  `department.html?id=<dept>&portal=<role>`, role resolution + teacher
  redirect, `HERO_CONFIG` with `showHeroBody: false`.
- **Gate updates**: `test_global_layout_system.py` allows a 1280px canvas and
  a 16px ad-hoc radius for `departments.html` (ZIP source of truth). All other
  gates unchanged and green.
- **Verification**: `scratch/depts-zip/probe_departments.py` — 135 checks
  (1440/1024/768/390/320: header, search card, grid columns, card anatomy,
  filter/clear/Escape/empty/reset, refresh spin, role navigation, overflow,
  page errors) + `tests/*.py` gates.
