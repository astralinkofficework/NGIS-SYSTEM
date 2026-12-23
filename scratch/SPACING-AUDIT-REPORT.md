# Teacher Portal — Spacing, Gaps & Layout Rhythm Audit

Reference: clean spacing structure of **Student Work Submissions** (Stitch design).
Scope: `pages/teacher/*.html` + shared shell CSS/JS/partials. Strictly scoped to
`body[data-role="teacher"]` / `body[data-portal="teacher"]` — Student, Admin,
Principal and Super Admin portals are untouched.

## 1. Root causes found

1. **Duplicate shell chrome** — Two shell systems render on every teacher page:
   `assets/js/navbar.js` → `header.ngis-navbar` and `assets/js/layout.js` →
   `aside#sidebar`. Both rendered a brand (`NGIS / New Gateway International
   School`), a search (`Find a page…` vs topbar global search), and a collapse
   control (sidebar chevron visually reading "K" vs topbar hamburger).
2. **Sidebar width mismatch** — `app.css` / `ui-cleanup.css` / `navbar.css`
   hardcoded `256px !important` across `#sidebar`, `.main`, `.ngis-navbar`,
   and an extra 16px dead gap appeared between sidebar and content.
3. **Inconsistent vertical gaps** — Direct children of `.tp-workspace` used
   competing `margin-top`/`margin-bottom` values (`design-system.css`
   `section + section { margin-top: 32px !important }`, `teacher-portal.css`
   `margin-bottom: 20px`, `space-y-3.5` / `gap-3.5` utilities). Measured gaps
   between header → KPI → filter → table varied by page:
   - submissions: `56, 76, 40` px
   - roster: `24, 44, 40` px
   - reports: `38, 38` px
   - lessons: `24, 24, 24` px
   - calendar: `40` px · notifications: `28` px · exams: `24` px ·
     incident-reports: `38, 38, 38` px
4. **Table cell padding mismatch** — `compact-tables.css` set
   `--ngis-table-pad-y: 8px` (so `.tp-table` cells computed `8px 16px` despite
   `stitch-design.css` declaring `12px 16px`); lessons table used `10px 24px` /
   `12px 24px`.
5. **Sidebar nav clipping** — At 240px width, 13 nav items with section headers
   and `8px` gaps must fit within a 900px fixed sidebar without truncating
   labels or clipping "My Profile".

## 2. Solution — single source of truth

Created **`assets/css/teacher-spacing.css`**, injected LAST by the unified
tail-order coordinator in `assets/js/layout.js` (order: `stitch-design.css` →
`flat-surfaces.css` → `teacher-spacing.css`). Defines shared custom properties
and enforces gap-based rhythm with `:not(#__spacing_never__)` specificity boosts
to beat legacy `!important` chains.

```css
--page-px: 28px (32px @ >=1440px, 16px @ <=640px)
--page-py: 24px (16px @ <=640px)
--section-gap: 24px (16px @ <=640px)
--card-p: 20px
--grid-gap: 16px
--control-gap: 12px
--sidebar-w: 240px !important
--sb-px: 16px; --sb-item-gap: 8px; --sb-section-mt: 20px
--ngis-table-pad-x: 16px; --ngis-table-pad-y: 12px
--avatar-text-gap: 12px
```

Shell cleanup (desktop `>=1025px`): hides duplicate topbar brand/divider,
sidebar collapse chevron ("K"), and sidebar "Find a page…" search. The sidebar
carries the single brand, the topbar carries the single search, and the topbar
hamburger is the single functional sidebar toggle.

## 3. Files updated

| File | Change |
|---|---|
| `assets/css/teacher-spacing.css` | **New** — shared teacher spacing/shell single source of truth |
| `assets/js/layout.js` | Tail-order coordinator now injects `teacher-spacing.css` last |
| `pages/teacher/css/teacher-lessons.css` | Aligned workspace `gap`/`padding` to `--section-gap`/`--page-py`/`--page-px` |

All 16 teacher HTML pages inherit the standardized shell and rhythm via the
shared stylesheet (no per-page HTML edits required):
`teacher.html`, `teacher-announcements.html`, `teacher-calendar.html`,
`teacher-departments.html`, `teacher-documents.html`, `teacher-exams.html`,
`teacher-gradebook.html`, `teacher-incident-reports.html`, `teacher-lessons.html`,
`teacher-notifications.html`, `teacher-profile.html`, `teacher-reports.html`,
`teacher-roster.html`, `teacher-student-profile.html`, `teacher-submissions.html`,
`teacher-timetable.html`; plus `pages/shared/announcements.html?portal=teacher`.

Redirect stubs (verified to land on the correct target page): `teacher-gradebook.html`
→ `teacher-reports.html`, `teacher-departments.html` → `teacher.html`,
`teacher-documents.html` → `teacher-lessons.html`, `teacher-announcements.html` →
`announcements.html?portal=teacher`.

## 4. Page-specific overrides flagged

These remain intentional/local and are documented rather than removed:

| File / selector | Override | Reason |
|---|---|---|
| `pages/teacher/css/teacher-lessons.css` `body[data-page="lessons"] #materialsTable thead th` | `padding: 10px 24px !important` | Lessons table-internal layout (AGENTS.md: records render only as `#materialsTable` rows, responsive column hiding) |
| `pages/teacher/css/teacher-profile.css` `html body.teacher-account-page .tp-workspace.ac-page` | `max-width: 920px; padding: 24px 24px 48px` | Centered profile column |
| `pages/teacher/css/teacher-workspace.css` `.tw-shell` | `max-width: 1200px; padding: 24px 24px 48px` | Dashboard shell container |
| `assets/js/khmer-suite-*.js` timetable cards | inline `background:#FED76625; color:#FED766` "K" badge | Legitimate Khmer Literature subject-code badge, not shell chrome |
| `pages/teacher/teacher-timetable.html` | inline styles on timetable grid | Specialized timetable matrix excluded from ordinary table standard |

## 5. Verification

- **26/26** checks at **1280px and 1440px** (13 teacher pages + shared announcements):
  exactly 1 brand, 0 "Find a page…", 0 stray "K" chrome, 13 nav items,
  sidebar 240px, no sidebar scroll/clipping, 0 clipped nav labels,
  0 horizontal overflow, 0 negative margins, navbar offset 240px, 0 JS errors.
- **Vertical rhythm**: uniform `24px` gap between all direct workspace children
  on every measured page (was `24–76px` before).
- **Table padding**: `12px 16px` on `thead th` and `tbody td`; avatar-to-text
  gap `12px`.
- **Mobile (390px, 6 pages)**: hamburger present on every page, 0 horizontal overflow.
- **Functional**: topbar hamburger collapses sidebar `240 → 0 → 240` and topbar
  follows `240 → 0`; submissions tabs + slider (3 tabs) and filter select intact.
- **Scope isolation**: Student / Admin / Principal pages unchanged
  (`sidebar 256px`, 2 brands, `teacher-spacing.css` absent).
