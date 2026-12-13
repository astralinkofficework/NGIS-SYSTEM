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
- Incident report recipient verification is never bypassed.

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

## Lost & Found Photo-First Marketplace (2026-12-10)
- **Photo-first marketplace layout**: `assets/js/lost-found-view.js`, `pages/student/css/student-lost-found.css`, and `pages/student/js/student-lost-found.js` are shared between Student and Teacher portals (`teacher-lost-found.html` and `student-lost-found.html`). Never revert Teacher Lost & Found to an information-heavy statistics dashboard.
- **Minimal marketplace cards**: Main grid cards display only the 4:3 photograph (or neutral placeholder when no photo exists), upper-right solid semantic status pill (`Found`/`Returned` `#176B45`, `Lost` `#C62828`, `Pending Review` `#967000`), item title (max 2 lines), and `Location · Date`. Secondary descriptions and collection instructions live in the item detail modal.
- **Visual categories & responsive grid**: Horizontal visual category strip (`#lfCategoryStrip`) with consistent thumbnails and NGIS green active state; 4-column desktop (`>= 1200px`), 3-column (`900–1199px`), and 2-column mobile/tablet (`300–899px`) marketplace grid.
- **Independent from Services Hub**: Teacher Services Hub remains permanently removed; existing role-based backend permissions remain enforced.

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
- **Separate Read-Only vs. Editable views**: Published, submitted, approved, results-processing, results-published, completed, and cancelled examinations MUST render a clean read-only detail view (`#examDetailView`: title, single header status pill, Subject, Department, Examination Type, Date, Time, Room, neutral Assigned Class pills, Instructions, Attachments) — never disabled form inputs or duplicated `View Only` buttons. Only authorized editable states (`create`, `draft`, `needs_correction`, `rejected`) render `#examFormView`.
- **No duplicated instructions, controls, or overlapping elements**: Keep exactly one `"All fields are required unless marked optional."` note **inside** `<form id="examEditorForm">` (marked `data-ngis-required-note="true"`, hidden in read-only mode so `ux-system.js` never duplicates it), one status badge inside `.exed-header`, one Back action on mobile (`<= 1023px`, hiding desktop Close `×`), and scoped `.exed-field > label` rules so `.exed-class-chip` checkboxes never collide with class names.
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

## Examination Calendar Drag & Drop Rescheduling (2026-12-10 — Permanent Standard)
- **Authorized drag & drop only**: On `pages/teacher/teacher-exams.html` (`assets/js/teacher-exams-calendar.js` + `assets/js/ngis-exam-calendar.js` + `assets/css/exam-calendar.css`), only examinations authorized for the current actor (`canReschedule`: teacher-owned `draft`, `needs_correction`, `rejected`, `submitted`, or `approved`; Principal/Admin non-cancelled/non-results) carry `data-draggable="true"` and a dedicated grip handle `[data-exam-drag-handle]`. Published schedules (`status === 'published'`) MUST stay non-draggable for teachers with read-only detail behavior and Principal-approval notice preserved.
- **Identity & metadata preservation**: Dragging updates ONLY `exam_date` via the existing `PUT /api/exams/simple/<id>` endpoint; examination ID, title, subject, department, assigned classes, start/end time, room, exam type, instructions, and attachments stay intact and are never duplicated.
- **Proposed preview → explicit confirmation**: Dropping onto a valid weekday (`.exam-date-row[data-date]` with `data-weekend="false"`) creates an unsaved visual preview (`.is-reschedule-preview`) and opens `#examRescheduleModal` (**Reschedule Examination**) showing Previous date, New date, unchanged time/room, any Principal approval notice (for `approved` → `submitted` re-review), and scheduling conflict validation (class, subject+type, room, teacher). Dropping on the original date or an invalid weekend returns the card smoothly without opening a modal or sending an API call.
- **Real persistence, shared toast & server-backed Undo**: Clicking `Save Changes` locks duplicate submits, shows an inline spinner, persists to SQLite via `PUT /api/exams/simple/<id>`, updates the calendar in-place (preserving month/scroll without page reload), and displays the shared centralized white toast (`NGISUI.toast.success` in `assets/js/ui-states.js`, bottom-right on desktop and above `#ngisChipDock` on `<= 1024px`, with a subtle dismissal countdown bar and close icon). When `undoAvailable` is true, the toast exposes a 5-second `Undo` button backed by `POST /api/exams/simple/<id>/undo-update` (which revalidates conflicts in `exam_management_api.py` before restoring). Failed saves revert the unsaved preview to the confirmed schedule and show an actionable error toast.
- **Accessible & mobile alternatives**: Mobile touch uses the dedicated drag handle (`touch-action: none`) or controlled long-press so ordinary vertical scrolling is never blocked; the card's `•••` popover menu provides a keyboard- and mobile-accessible **Move to Date…** action opening `#examRescheduleModal` with `#exresDateInput`. Respects `prefers-reduced-motion: reduce`.
- **Regression gates**: `python tests/test_exam_drag_drop_reschedule.py` and `python tests/test_teacher_exams_panel_regression.py --base http://127.0.0.1:3000` must both pass.

## Global Native-Style UI/UX Design System (2026-12-13 — Permanent Lock)
- **Single centralized architecture**: `assets/css/native-ui.css?v=1.2` + `assets/js/native-ui.js?v=1.1` (auto-loaded across ALL portals by `assets/js/layout.js`), documented in `docs/NATIVE-UI-DESIGN-SYSTEM.md`, plus canonical spacing/motion/padding tokens in `assets/css/design-tokens.css` (`--ngis-space-1..10`, `--ngis-page-pad-xl..xs`, `--ngis-control-h: 44px`, `--ngis-row-h: 52px`, `--ngis-row-h-tall: 64px`, `--ngis-radius-sheet: 22px`, `--ngis-ease-native: cubic-bezier(0.22, 1, 0.36, 1)`).
- **6 Permanent Native Design Rules**:
  1. **Native-style tab bar**: Protect `#ngisChipDock` (`assets/css/bottom-nav.css`) at `64px` height, `48px` active pill locked to official NGIS Forest Green `#176B45` across all 5 portals (never overridden by portal `--color-primary`), `24px` icons, `8px` padding, `16px` margin, strictly hidden `>= 1025px`. Never let page card styles stretch or obscure it.
  2. **Native-style Back button**: `.ngis-mobile-back-btn` (`NGISBackNav`) and contextual back controls (`.ngis-native-back`, `.ngis-panel-back`, `.art-back-btn`, `.ld-back-btn`, `.sr-mobile-back-btn`, `.bw-back-btn`, `.exed-back-btn`) MUST render as clean, borderless leading chevrons (`#176B45` on light surfaces, `#FFFFFF` on dark hero headers), `>= 44×44px` mobile touch target, zero outlined pill border, zero duplicate Back/Close buttons.
  3. **Native-style mobile bottom sheets (`window.NGIS_SHEET`, `NGIS_SHEET.openFilters` & `.ngis-mobile-sheet-backdrop/.ngis-mobile-sheet-card`)**: Pure white bottom sheets (`22px` rounded upper corners, subtle grab handle, circular soft-gray `×` close button, `320ms` slide-up / `240ms` slide-down, safe-area padding, swipe-down dismissal that never fights inner scroll and respects `onBeforeClose()` for unsaved changes) on mobile (`<= 640px`) for short item details, grouped filter sheets (`Apply Filters` CTA), and compact confirmations (`#studentDetailModal`, `#examRescheduleModal`). Keep long forms full-screen (`ngis-modal-panel--form`) and destructive alerts centered (`ngis-modal-panel--compact`).
  4. **Native-style contextual menus & compact mobile filter bar (`window.NGIS_MENU` + `.ngis-mob-filter-bar`)**: Pure white floating menu (`12px` radius, hairline border, `40–44px` items, green trailing checkmark on selected item, viewport-edge clamping, keyboard `ArrowUp`/`ArrowDown`/`Home`/`End`/`Escape`, focus return). On dense mobile filter pages (`teacher-roster.html`), replace stacked `<select>` walls with a 2-button `.ngis-mob-filter-bar` (`Filters` → `NGIS_SHEET.openFilters`, `Sort` → `NGIS_MENU.open`). Overlapping `select + .material-symbols-outlined.pointer-events-none` duplicate chevrons are globally suppressed.
  5. **Grouped list architecture (`.ngis-grouped-section > .ngis-grouped-list > .ngis-grouped-row`)**: Consolidate related settings/profile/account rows (`admin-settings.html`, `teacher-profile.html`, `student-profile.html`, `principal-profile.html`) into one clean white `12px`-radius container (`52px` min single-line / `64px` two-line, `16px` horizontal padding, `20px` leading icon on transparent surface, `12px` icon-to-text gap, `#EEF2EF` inset dividers, trailing `16px` chevron ONLY on navigable rows `.ngis-grouped-row--nav`). Preserve photo-first marketplace grids (Lost & Found), editorial news layouts, Icons8 3D Quick Access, and subject-colored timetables.
  6. **Unified SVG icon system**: Functional UI icons exclusively use thin outlined 24×24 SVG icons (`action-icons.js`, `stroke-width: 1.5`, clean transparent icon surfaces). Zero raw UI emoji characters across `pages/` and `assets/js/`.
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

## Student Assignments & Submission Details Standard (2026-12-13 — Permanent Lock)
- **Single source of truth**: `pages/student/student-assignments.html` + `assets/css/student-assignments.css` + `assets/js/student-assignments-store.js` + `assets/js/student-assignments-ui.js`, documented in `docs/STUDENT-ASSIGNMENTS-DESIGN-SYSTEM.md`.
- **Mandatory Permanent Rules**:
  - Student assignments MUST use the three-tab segmented control (`To Do`, `Submitted`, `Graded`) with live counts calculated from `NGIS_STUDENT_ASSIGNMENTS` (zero hardcoded counts, zero duplicate assignments across tabs).
  - Submitted and Graded rows MUST be fully clickable (native grouped list on mobile `<= 767px`, 5-rule compact table on desktop `>= 768px` with right-aligned tabular `Score`). Clicking any Submitted or Graded row MUST open the complete **Submission Details** popup (never reopen the upload form or show only a toast).
  - Students MUST always be able to reopen and preview their submitted files, original instructions, and published teacher feedback.
  - Successful submissions MUST save to the local demo store first, move the record from `To Do` to `Submitted`, update tab counts, and display the compact **Assignment Submitted!** confirmation (`View Submission` + `Done`) with sequential non-stacked transition to Submission Details.
  - Submission Details MUST contain three internal tabs (`Submission`, `Instructions`, `Feedback`), rendered as a native bottom sheet on mobile (`<= 640px`, `24px` top radius, fixed `Close` footer, hiding `#ngisChipDock`) and a centered modal on desktop (`>= 641px`) using one shared component.
  - Ungraded submitted assignments MUST NEVER display fake grades (`0/100`) or fake teacher feedback — show the awaiting-review notice on `Submission` and `Awaiting Feedback` on `Feedback`.
  - Never restore oversized mobile To Do cards with full inline instructions or broken horizontal coursework tables on mobile, and never introduce backend dependencies into the frontend-only DEMO.
  - **Regression gate**: `python tests/test_student_assignments_regression.py` must stay green.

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
