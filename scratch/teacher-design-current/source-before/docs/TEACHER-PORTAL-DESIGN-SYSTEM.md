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
- **Font family**: `'Plus Jakarta Sans', system-ui, sans-serif`.
- **No bold weights (`>= 700`)**: Headings, table headers, badges, KPI numbers, and buttons cap at `font-weight: 500`. Body text uses `400`.
- **Tabular numerals**: KPI values and table score/ID columns use `font-variant-numeric: tabular-nums`.

---

## 2. Core Layout & Page Title Section (`.tp-page-header`)

Every Teacher Portal page renders inside `.tp-workspace` (or `.main > .page` / `.main #examsWorkspace > .exw` / `.main > #annPortal`, `max-width: 1600px`, responsive horizontal padding `32px` desktop / `20px` tablet / `16px` mobile).

### Required Title Header Structure
```html
<header class="tp-page-header">
  <div class="tp-page-heading">
    <div class="tp-title-row">
      <span class="tp-title-icon" data-ngis-icon="grades" aria-hidden="true"></span>
      <h1 class="tp-page-title">Official Academic Reports</h1>
    </div>
    <p class="tp-page-subtitle">Short actionable description (1 concise sentence).</p>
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
  - `.tp-title-row` uses `display: flex; align-items: center; gap: 10px;` with `.tp-title-icon` (`24×24px`, `display: inline-flex; align-items: center; justify-content: center; margin: 0; padding: 0; transform: none;`) and `.tp-page-title` (`margin: 0 !important; padding: 0 !important; font-size: 26px` desktop/tablet, `22px` mobile `<= 640px`, `line-height: 1.25`, `font-weight: 500`). Never allow inherited `h1` bottom margins or vertical-align offsets inside `.tp-title-row`.
  - `.tp-page-header` / `.exw-head` uses `align-items: center` at `>= 768px` so `.tp-page-actions` vertically aligns with `.tp-page-heading`.
- Exactly **one** `1px solid #E1E9E3` horizontal divider underneath the title section (`border-bottom` on `.tp-page-header`). Never add a second `<hr>` or double border.
- Detail subpages (e.g. `teacher-student-profile.html`) include `.tp-breadcrumb` above `.tp-title-row` and keep a single Back `.tp-btn-secondary` in `.tp-page-actions`.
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
- White `#FFFFFF` surface, `1px solid #E1E9E3`, `12px` radius, `22px 24px` padding, `min-height: 126px`, zero drop shadow.
- Icons sit directly on the card surface (`background: transparent !important`, NO colored circular/rounded square pills behind icons).
- Modifiers: `.tp-kpi-grid--2`, `.tp-kpi-grid--3`, `.tp-kpi-grid--4`, `.tp-kpi-card.is-clickable`, `.tp-kpi-icon.is-warn`, `.tp-kpi-icon.is-danger`.

---

## 4. Unified Data Table & Selection Rules (`.tp-table-card` / `.tp-table`)

- Wrap every table inside `<div class="tp-table-card"><div class="tp-table-scroll"><table class="tp-table">...</table></div></div>`.
- Header `<thead> tr`: `#E8F3ED` background, `1px solid #D5E5DC` bottom border, `11px` uppercase `500`-weight `#3D5245` text.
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
- **No Icons8 3D PNGs or colorful emojis** are permitted anywhere inside Teacher Portal views. `NGISTeacherPortal.replaceIcons()` automatically converts any legacy `img[src*="icons-3d/"]` or `[data-ngis-3d]` elements into matching outline SVGs.

---

## 7. Pre-Release Regression Checklist

Run the Playwright verification suite before approving Teacher Portal changes:
1. All 13 active Teacher HTML pages (`teacher.html`, `teacher-roster.html`, `teacher-student-profile.html`, `teacher-submissions.html`, `teacher-reports.html`, `teacher-lessons.html`, `teacher-exams.html`, `teacher-calendar.html`, `teacher-timetable.html`, `teacher-services.html`, `teacher-lost-found.html`, `teacher-notifications.html`, `teacher-profile.html`) and shared `announcements.html?portal=teacher` load cleanly (`HTTP 200`, `console.error === 0`).
2. Zero horizontal overflow (`scrollWidth <= innerWidth + 1`) across all 9 required viewports: `320`, `375`, `390`, `430`, `768`, `1024`, `1280`, `1440`, `1920`.
3. Every Teacher page has exactly 1 `.tp-page-header` (or `.exw-head` / `.ld-header`), zero `.hero-body`, zero `font-weight >= 700` headings, zero rendered `icons-3d/*.png`, and single search icon in search inputs.
4. `teacher-reports.html` and `teacher-submissions.html` pass single-row selection, no Select All, `NGIS_PAGINATION`, and `NGISUndo` checks.
5. Internal SPA link navigation via `NGISRouter` matches direct URL rendering without manual refresh, and non-teacher portals (Student, Admin, Principal) show zero visual changes.
