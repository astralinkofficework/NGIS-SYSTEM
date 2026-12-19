# NGIS Teacher Portal Unified Design System (MASTER MVP)

Current responsive ownership is documented in
[RESPONSIVE-ARCHITECTURE.md](RESPONSIVE-ARCHITECTURE.md). It supersedes older
38px controls and page-owned panel scrolling described below.

This specification defines the authoritative visual and architectural standard for the **NGIS Teacher Portal** (`pages/teacher/*.html` and shared pages loaded with `?portal=teacher`).  
All styling rules in this guide are strictly scoped to `body[data-role="teacher"]` / `body[data-portal="teacher"]` via [`assets/css/teacher-portal.css`](../assets/css/teacher-portal.css) and [`assets/js/teacher-portal.js`](../assets/js/teacher-portal.js), leaving the Student, Admin, Principal, and Super Admin portals untouched.

---

## 1. Visual Tokens & Palette

| Token | Light Theme Value | Dark Theme Value | Purpose |
| :--- | :--- | :--- | :--- |
| `--tp-bg` | `#F7F9F7` | `#0F1713` | Workspace background canvas |
| `--tp-surface` | `#FFFFFF` | `#16201B` | Elevated card, table, and filter bar surface |
| `--tp-surface-subtle` | `#F7FAF8` | `#1B2821` | Selected filter card / secondary subtle surface |
| `--tp-border` | `#E1E9E3` | `rgba(225, 233, 227, 0.14)` | Card border, table frame, and header divider (`1px`) |
| `--tp-border-strong` | `#CBD5CE` | `rgba(225, 233, 227, 0.22)` | Input, select, and secondary button border |
| `--tp-ink` | `#1E2923` | `#ECF2EE` | Headings, KPI numerals, primary emphasis (`font-weight: 500`) |
| `--tp-ink-body` | `#29352E` | `#D6E1DA` | Table cells and body copy (`font-weight: 400`) |
| `--tp-ink-muted` | `#64746A` | `#93A59B` | Subtitles, metric descriptions, table secondary text |
| `--tp-primary` | `#176B45` | `#176B45` | Brand Forest Green primary action, active pagination, header icon |
| `--tp-primary-soft` | `#E8F3ED` | `rgba(23, 107, 69, 0.22)` | Unified table header background & selected row fill |
| `--tp-primary-header-text` | `#3D5245` | `#B8D4C4` | Table `<th>` uppercase header label text |

### Typography Rules
- **Font family**: Satoshi when available, with the existing shared font as fallback. No Satoshi assets are bundled, so no new remote font dependency is assumed.
- **No bold weights (`>= 700`)**: Headings, table headers, badges, KPI numbers, and buttons cap at `font-weight: 500`. Body text uses `400`.
- **Tabular numerals**: KPI values and table score/count columns use `font-variant-numeric: tabular-nums`.

---

## 2. Core Layout & Page Title Section (`.tp-page-header`)

Every Teacher page uses a fluid `.tp-workspace` boundary (or the approved shared-page boundary). Gutters are 12px on compact phones, 16px on phones, 20px on tablets, 24px on desktop and 32px on large desktop. Do not add a per-page max-width or padding cap.

### Required Title Header Structure
```html
<header class="tp-page-header">
  <div class="tp-page-heading">
    <div class="tp-title-row">
      <span class="tp-title-icon" data-ngis-icon="grades" aria-hidden="true"></span>
      <h1 class="tp-page-title">Official Academic Reports</h1>
    </div>
  </div>
  <div class="tp-page-actions">
    <button type="button" class="tp-btn-secondary">Secondary Action</button>
    <button type="button" class="tp-btn-primary">Primary Action</button>
  </div>
</header>
```

Rules:
- Background remains the neutral `#F7F9F7` page canvas (NO green `.hero-body` banner inside Teacher Portal).
- **Mandatory Flex Vertical Alignment (`align-items: center`)**:
  - `.tp-title-row` uses `display: flex; align-items: center; gap: 12px;` with `.tp-title-icon` (`24×24px`, `display: inline-flex; align-items: center; justify-content: center; margin: 0; padding: 0; transform: none;`) and `.tp-page-title` (`margin: 0 !important; padding: 0 !important; font-size: 26px` desktop/tablet, `22px` mobile `<= 640px`, `line-height: 1.25`, `font-weight: 500`). Never allow inherited `h1` bottom margins or vertical-align offsets inside `.tp-title-row`.
  - `.tp-page-header` / `.exw-head` uses `align-items: center` at `>= 768px` so `.tp-page-actions` vertically aligns with `.tp-page-heading`.
- Exactly **one** `1px solid #E1E9E3` horizontal divider underneath the title section (`border-bottom` on `.tp-page-header`). Never add a second `<hr>` or double border.
- Detail subpages (e.g. `teacher-student-profile.html`) include `.tp-breadcrumb` above `.tp-title-row` and use the centrally owned contextual Back action without duplicating a breadcrumb/mobile Back.
- Shared pages accessed with `portal=teacher` that lack `.tp-page-header` automatically receive normalization or `.tp-page-header--injected` via `window.NGISTeacherPortal.sync()`.

---

## 3. Unified Statistics & Summary Cards (`.tp-kpi-grid` / `.tp-kpi-card`)

```html
<div class="tp-kpi-grid tp-kpi-grid--4">
  <div class="tp-kpi-card">
    <div class="tp-kpi-label">TOTAL SUBMISSIONS</div>
    <div class="tp-kpi-mid">
      <div class="tp-kpi-num-wrap">
        <span class="tp-kpi-value" id="statTotal">0</span>
        <span class="tp-kpi-unit">items</span>
      </div>
      <span class="tp-kpi-icon" data-ngis-icon="documents" aria-hidden="true"></span>
    </div>
    <div class="tp-kpi-desc">Supporting concise context</div>
  </div>
</div>
```

Rules:
- White `#FFFFFF` surface, `1px solid #E1E9E3`, `12px` radius, `14px 20px` padding, `min-height: 80px`, zero drop shadow.
- Icons sit directly on the card surface (`background: transparent !important`, NO colored circular/rounded square pills behind icons).
- Modifiers: `.tp-kpi-grid--2`, `.tp-kpi-grid--3`, `.tp-kpi-grid--4`, `.tp-kpi-card.is-clickable`, `.tp-kpi-icon.is-warn`, `.tp-kpi-icon.is-danger`.

---

## 4. Unified Data Table & Selection Rules (`.tp-table-card` / `.tp-table`)

- Wrap every table inside `<div class="tp-table-card"><div class="tp-table-scroll"><table class="tp-table">...</table></div></div>`.
- Header `<thead> tr`: `#E8F3ED` background, `1px solid #D5E5DC` bottom border, `12px` uppercase `500`-weight `#3D5245` text.
- Body rows: `#FFFFFF` background, `#EEF2EF` bottom border, `#F9FBFA` subtle hover, `selected-row` `#E8F3ED` tint with `3px` left `#176B45` accent bar.
- Row actions use thin outlined `.action-icon-btn` buttons (`view`, `edit`, `download`, `delete` via `NGIS.icon(...)`).
- **Individual Academic Evaluation Workflows** (`teacher-reports.html`, `teacher-submissions.html`):
  - **Strict single-row manual selection**: initial rows start unchecked; clicking a checkbox selects only that student and clears any previous check.
  - **No Select All**: `#selectAll*` header checkboxes are forbidden on evaluation tables.
  - **Server-backed Undo (`NGISUndo`)**: Preserve the 5-second dark charcoal Undo toast and `pending`/`undo`/`finalize` endpoints without altering grading APIs.

---

## 5. Filters, Search, Buttons & Pagination

- **Filter Bar (`.tp-filter-bar`)**: White `12px`-radius bordered container (`14px 16px` padding).
- **Search Input (`.tp-search-box` + `.tp-input`)**: Must include `data-ngis-search-skip="true"` so `assets/js/ngis-search.js` does not add duplicate magnifying glasses or squished flex wrappers.
- **Select Inputs (`.tp-select`)**: Standardized `44px` height, `8px` radius, `1px solid #CBD5CE`.
- **Buttons**:
  - `.tp-btn-primary`: `#176B45` background, `#FFFFFF` text and icons (`Verb + Object` copy).
  - `.tp-btn-secondary`: `#FFFFFF` background, `1px solid #CBD5CE`, `#29352E` text.
- **Pagination**: Always use `NGIS_PAGINATION.create(...)` (`Previous | 1 | 2 | ... | Next Page` with `#176B45` active page pill).

---

## 6. Icon Standard (Thin Outlined 24×24 SVG Only)

- Teacher Portal uses `stroke-width="1.5"` `fill="none"` 24×24 SVGs from `assets/js/action-icons.js` exclusively.
- Existing approved Quick Access 3D illustrations are preserved. Utility controls, tables and navigation stay thin outlined SVGs; no emoji icons. The normalizer excludes approved Quick Access containers.

---

## 7. Pre-Release Regression Checklist

Run the Playwright verification suite before approving Teacher Portal changes:
1. Discover every current Teacher HTML page automatically, including redirect stubs. The main pages (`teacher.html`, `teacher-roster.html`, `teacher-student-profile.html`, `teacher-submissions.html`, `teacher-reports.html`, `teacher-lessons.html`, `teacher-exams.html`, `teacher-calendar.html`, `teacher-timetable.html`, `teacher-services.html`, `teacher-lost-found.html`, `teacher-notifications.html`, `teacher-profile.html`) and shared `announcements.html?portal=teacher` load cleanly (`HTTP 200`, `console.error === 0`).
2. Zero horizontal overflow (`scrollWidth <= innerWidth + 1`) across all 9 required viewports: `320`, `375`, `390`, `430`, `768`, `1024`, `1280`, `1440`, `1920`.
3. Every Teacher page has exactly 1 `.tp-page-header` (or `.exw-head` / `.ld-header`), zero `.hero-body`, zero `font-weight >= 700` headings, no unapproved 3D utility icons, and single search icon in search inputs.
4. `teacher-reports.html` and `teacher-submissions.html` pass single-row selection, no Select All, `NGIS_PAGINATION`, and `NGISUndo` checks.
5. Internal SPA link navigation via `NGISRouter` matches direct URL rendering without manual refresh, and non-teacher portals (Student, Admin, Principal) show zero visual changes.


## 8. Current ownership and regression contract (5 December 2026)

The current page boundary is fluid. `--tp-page-gutter` is 12px through 374px,
16px through 640px, 20px through 1024px, 24px through 1439px and 32px above.
Spacing tokens are 4/8/12/16/20/24/32/40px; approved dense-record stacks retain
14px spacing and compact KPI padding remains 14px 20px.

| Concern | Owner |
| --- | --- |
| Teacher boundaries, spacing, form variants, headings, KPI cards | `teacher-portal.css` |
| Search geometry and search/clear interaction | `ngis-search.css` + `ngis-search.js` |
| Table dimensions, padding, typography | `compact-tables.css` only |
| Status pills / pagination | `status-badges.css` + `ngis-status.js` / `ngis-pagination.js` |
| Long editors, focus, viewport and scroll ownership | `modal-foundation.css` + `modal-system.js` |
| Record quick-view popup (`.sdp-*`, e.g. roster student profile) | Page-local `@media (min-width: 641px)` geometry + `native-ui.css` bottom sheet at `<= 640px` |
| Shell navigation and dock clearance | Existing layout/navigation; dock space belongs to body only |

Generic legacy page padding excludes Teacher context using zero-specificity
role guards; other portal padding declarations retain their original specificity.
Teacher page boundaries must not carry arbitrary max-width or padding utilities.
Dashboard hero/content share the same gutter and do not reserve the dock twice.

The Teacher record quick-view popup (`.sdp-*`, reference: the roster Student
Profile) is a centered modal on `>= 641px` (`600–640px` wide, `max-height: 85dvh`,
`16px` radius, fixed header + one scrollable body + fixed footer, flat white
sections separated by a single `#E1E9E3` hairline) and adopts the global native
bottom sheet at `<= 640px` via `.ngis-mobile-sheet-backdrop` /
`.ngis-mobile-sheet-card`. Desktop geometry is scoped inside
`@media (min-width: 641px)`; the page rules never redeclare the mobile sheet's
`width`, `max-height`, `margin`, `border-radius`, `padding-bottom` or `animation`.
It adopts `NGIS_MODAL` for scroll lock, scroll restore, focus trap and Escape, and
writes no inline `document.body.style.overflow`.

`NGISTeacherPortal.normalizeControls(root)` adopts existing Teacher-owned text,
select and textarea fields without changing values, required/disabled states or
handlers. Search, shell controls, files, checkboxes, radio controls, comboboxes,
inline bulk selectors and explicit `data-tp-control-skip` elements keep their
existing owners. New dynamically rendered controls use the same normalization.
Single-line controls are 44px; textareas grow naturally. Phone/tablet control
text is 16px. Explicit non-Teacher roles never normalize, even during stale routes.

Header normalization preserves existing heading/wrapper IDs and real academic
context nodes. Generic explanatory paragraphs are omitted. Dashboard greeting
hooks, existing actions and approved Quick Access illustrations remain intact.

The bulk upload wizard and its real matching checklist are preserved in this
Teacher-only layout task. No upload services, database structures, API permissions,
matching rules, approval workflows or stored files are changed.

Behavior checks: `node tests/test_teacher_controls.cjs`. Source contracts:
`python -m unittest discover -s tests -p test_teacher_design_source.py` and the
existing Teacher/search/responsive/material/navigation gates. The source inventory
includes dependency candidates, not proof every shared asset executes on each page.

The nine-width browser matrix and before/after captures require a functioning
browser driver. Do not approve screenshots, UI scores or responsive dimensions
from source checks. Never overwrite approved visual baselines automatically.
Physical iOS Safari/PWA and Android remain separate verification requirements.
