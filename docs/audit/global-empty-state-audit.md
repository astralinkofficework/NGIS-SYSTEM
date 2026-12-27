# Global Empty State Audit — NGIS-SYSTEM

**Date:** 2026-12-25 · **Scope:** All 120 HTML pages + 5 portals (Student, Teacher, Admin, Principal, Shared) + shared JS/CSS
**Baseline captured:** `scratch/empty-state-baseline.png`
**2026-12-27 update:** Implemented in `ngis-empty-state.js` v3.3 / `global-empty-states.css` v1.1 with **20px Material Symbols Outlined** icons (17px compact), superseding the outlined-SVG recommendation below under the owner-approved global typography & icon master prompt.

## 1. Discovery

Portals and page counts:

| Portal | HTML pages |
| --- | --- |
| Student | 12 |
| Teacher | 16 |
| Admin | 54 |
| Principal | 19 |
| Shared | 19 |
| Super Admin | 0 (served via Admin portal) |
| **Total** | **120** |

Existing empty-state infrastructure:

- `assets/js/ngis-empty-state.js` (v2.0.0) — loaded globally by `layout.js`. Exposes `window.NGIS_EMPTY` with `buildHtml`, `buildTableRow`, `render`, `renderNoResults`, `renderError`, `renderRestricted`, `renderSkeleton`, `cellValue`, contextual registry (16 contexts), permission checks, `<ngis-empty-state>` web component, `NGISUI` wrappers.
- `assets/css/interactions.css` § — `.ngis-empty-*` rules (loaded mid-cascade).
- `assets/components/empty-state.js` — older legacy `NGISEmptyState` component using Phosphor/Material icon fonts (not loaded by `layout.js`).
- `assets/js/ngis-pagination.js` — built-in empty label "No {itemLabel} found".

## 2. Findings (inconsistencies)

### A. Oversized illustrations & excessive whitespace
`ngis-empty-state.js` uses 120×120px SVG "filing cabinet / search / error / restricted" illustrations and `.ngis-empty-state-wrap` has `min-height: 240px; padding: 44px 20px`. A filtered table produces a 311px-tall empty block (see `scratch/empty-state-baseline.png`). This conflicts with the master standard: small outlined SVG icons, compact states, no large illustrations, no excessive vertical whitespace.

### B. Button hover lift/scale
`.ngis-empty-btn-primary:hover` applies `transform: translateY(-1.5px) scale(1.01)` — violates the global filled-button system (shade-only states, no hover lift/scale).

### C. Generic one-size-fits-all wording
`CONTEXTUAL_STATES` is only consulted when callers pass a context key. Most callers use `NGIS_EMPTY.renderNoResults` or `buildTableRow({...})` without a context, producing the generic `"No records available / There are no items to display."` even for a **search** with no matches (observed on `teacher-lessons.html`).

### D. 25 tables with `<tbody>` use no shared component
Static audit found 25 pages with `<tbody>` and zero `NGIS_EMPTY` / `ngis-empty` usage. Many render ad-hoc plain-text rows:
- `admin-campus.html` (5 tbodies, `No students found matching your criteria.` etc.)
- `admin-classes.html`, `admin-department-detail.html` (4 tbodies), `admin-grades.html`, `admin-lessons.html`, `admin-news.html`, `admin-timetables.html`
- `principal-classes.html`, `principal-departments.html`, `principal-reports.html`, `principal-services.html`
- `teacher-reports.html`, `teacher-submissions.html`, `teacher-timetable.html`, `teacher-lessons.js`
- `data-dictionary.js`, `khmer-suite-ui.js`, `teacher-management.js`, `school-information.js`, `ngis-roles.js`, `ngis-profiles.js`, `ngis-staff-profile.js`

### E. Missing state differentiation
Most ad-hoc rows collapse **no data / search no matches / filter no matches / API error / loading** into one plain text line (`text-slate-400`, `py-8 text-center`), with no icon, no contextual action, no permission check, and no pagination hiding.

### F. Pagination not hidden on empty
Canonical pagination bars (`.ngis-pag-*`, `ngis-pagination.js`) remain visible below empty tables in several pages.

### G. Exposed raw errors
`admin-grades.html:236` prints `Failed loading grades: <error.message>` and `admin-campus.html:1207` prints raw `error.message` in a table cell — violates "do not expose internal server errors to normal users" and "do not confuse API errors with empty datasets".

## 3. Wording / state taxonomy (target)

| Variant | When | Title | Action |
| --- | --- | --- | --- |
| `no-data` | dataset genuinely empty | "No <entity> yet" | Create/Add (permission-gated) |
| `search` | search query returned 0 | "No <entity> found" | Clear Search |
| `filter` | filters returned 0 | "No records match these filters" | Clear Filters |
| `not-yet` | awaiting future event (publishing) | "Results not available yet" | none |
| `restricted` | no permission | "Access restricted" | none |
| `error` | API/load failure | "We couldn't load this information" | Try Again |
| `loading` | in-flight request | skeleton row (never empty state) | none |
| `widget` / `section` | compact dashboard/profile slot | short single line | optional compact action |

## 4. Implementation plan

1. **Upgrade `assets/js/ngis-empty-state.js` to v3.0** (in place, backward-compatible API):
   - Replace 120px illustrations with small 20px thin outlined SVG icons via `NGIS.icon` where available.
   - Add `size` (`compact` | `regular`), `variant` (`no-data` | `search` | `filter` | `not-yet` | `restricted` | `error`), and `secondaryAction` support.
   - Add `buildWidgetEmpty()`, `buildSectionEmpty()`, `normalizeTable()` helpers.
   - Keep all existing methods/signatures; preserve numeric `0` in `cellValue`.
2. **Create `assets/css/global-empty-states.css`** as the last managed stylesheet via `layout.js` `_orderTail()`:
   - Canonical compact/regular tokens, small outlined icon sizing, shade-only filled button states, dark theme, responsive, `:focus-visible`.
   - Normalize legacy plain-text empty rows to the shared visual language (typography, spacing, no oversized icons).
   - Hide pagination when a table shows an empty state (`:has()`).
3. **Create `assets/js/ngis-empty-normalizer.js`**, auto-loaded by `layout.js`:
   - Delegated + SPA-aware (`ngis:page-ready`, `ngis:navigated`) + debounced MutationObserver.
   - Upgrades plain-text empty rows (no interactive children, empty keywords) into canonical `NGIS_EMPTY` rows with correct `colspan`, inferred context, and appropriate variant (search / filter / error / no-data).
   - Never touches loading/skeleton states, `aria-busy` containers, or rows with interactive elements.
   - Hides/disables pagination when empty.
4. **Lock with permanent `AGENTS.md` rules, `docs/design-system/empty-states.md`, and `tests/test_global_empty_states.py`** verifying all 7 states, context wording, colspan correctness, permission gating, pagination hiding, and responsive layout 320–1440px across all portals.

## 5. Non-goals / safety

- No database schema or API contract changes.
- No placeholder/fake records or invented statistics.
- No changes to data fetching, routing, ARIA roles, or event handlers on data rows.
- Attendance module remains retired (410); its mentions in the master prompt are treated as shared academic concepts only where applicable.
- All actions rendered in empty states are permission-gated via `NGIS_EMPTY.userHasPermission`.
