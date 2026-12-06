# Teacher Portal layout implementation report

5 December 2026. Shared Teacher layout changes are implemented. Source and
behavior gates passed; rendered browser verification is blocked.

## Scope and discovery

Automatically discovered **18 Teacher HTML files**: 14 active pages and 4 redirect stubs. The dependency inventory includes **124 local code assets** and existing shared Teacher-context candidates. A dependency candidate is not proof that an asset executes on every page.

This task changes Teacher presentation only. Shared cleanup changes exclude
Teacher context with zero-specificity guards, preserving other portals' existing
selector specificity. The stylesheet loader points to the updated Teacher CSS.
The public shell cache version was advanced without changing its network-first,
private-data exclusion or unrelated-cache policies.

No backend endpoint, academic rule, database structure, upload service, storage,
Principal approval permission or internal record relationship was changed.
Existing unrelated working-tree files and uploads were preserved.

## Findings and corrections

| Finding | Change |
| --- | --- |
| 7 Teacher boundaries carried competing max-width/padding utilities | Removed boundary utilities; the post-change source audit reports 0 conflicts |
| Teacher content and dashboard used different 1360/1400/1600/1720px caps | Fluid workspace boundaries; hero and content share responsive gutter tokens |
| Generic important page padding overrode Teacher spacing | Excluded Teacher context in the existing owner without raising other-portal specificity |
| Dashboard added a second mobile dock reservation | Removed nested reservation; body remains the dock-clearance owner |
| Teacher CSS duplicated table dimensions and narrow-width cell rules | Removed those rules; canonical compact tables own geometry and typography |
| Existing form controls used different classes and dimensions | Central Teacher-only normalization adopts text/select/textarea variants while preserving values, validation and handlers |
| Some normalization could act on a stale Teacher pathname after a role change | An explicit non-Teacher role now prevents normalization |
| Header normalization discarded live heading IDs and generic context | Preserved H1/wrapper IDs, existing actions and real academic context nodes; omitted generic filler |
| Approved Quick Access artwork was converted by the utility-icon normalizer | Approved Quick Access containers are excluded from conversion |
| Profile labels lacked explicit associations | Added 10 stable label/control associations without changing field data |
| Docs still specified capped widths and 126px KPI cards | Reconciled the design guide and permanent project rules |

## Centralized design contract

| Concern | Owner / value |
| --- | --- |
| Spacing | Teacher tokens: 4/8/12/16/20/24/32/40px |
| Horizontal gutters | 12px below 375; 16px through 640; 20px through 1024; 24px through 1439; 32px at 1440+ |
| Page width | Fluid available width; no per-page cap |
| Dense section stacks | Preserve approved 12–16px / 14px record spacing |
| KPI cards | 80px minimum; natural growth; 14px × 20px compact padding |
| Single-line inputs/selects | 44px, 8px radius, 14px desktop / 16px phone and tablet text |
| Textareas | Natural height, 96px minimum, responsive text |
| Tables | Existing compact-tables.css, 44px header / 52px minimum rows |
| Search | Existing ngis-search owner; no duplicate icon or filtering handler |
| Status/pagination | Existing centralized components |
| Dialogs/editors/scroll locks | Existing modal system and shared ownership |
| Header | One visible H1, outline icon, necessary actions, straight divider; preserve academic context |
| Dashboard surfaces | NGIS neutral/forest tokens, 12px content cards, white surfaces |

Special controls retain their owners: search, files, checkboxes, radios, ranges,
color pickers, shell navigation, comboboxes and the bulk student selector. A
purpose-specific field can opt out through `data-tp-control-skip`. The normalizer
handles dynamically inserted fields and never rewrites values, required states,
disabled states or event handlers.

Existing dashboard sections, record management, subject-colored timetable,
marketplace, editorial announcements, chronological incident reports and on-demand
editors keep their distinct purposes. The existing bulk wizard, real matching
checklist, manual Review and backend approval flow were deliberately preserved.

## Actual verification

**12 focused check groups passed.**

| Executed group | Result |
| --- | --- |
| `teacher-controls` | passed |
| `teacher-tokens` | passed |
| `teacher-standards` | passed |
| `responsive-source` | passed |
| `test_search_shared` | passed |
| `test_responsive_shared` | passed |
| `test_materials_shared` | passed |
| `test_portal_navigation` | passed |
| `test_student_classes` | passed |
| `statusbar` | passed |
| `ux-copy` | passed |
| `portal-routing` | passed |

The new Teacher control/header behavior suite contains **11 passing checks**:
shared control adoption, retained module classes, protected controls, preserved
values/validation/disabled state, dynamic subtree insertion, role isolation,
live heading IDs, original context nodes/listeners, wrapper IDs, retained actions
and omission of invented header descriptions.

The source audit covers all 18 Teacher files and reports **7 → 0** conflicting
boundary utility cases. Source tests protect central table ownership, viewport
spacing tokens, dock ownership, academic context, heading hooks and preservation
of the existing bulk workflow. Shared search, modal/scroll ownership, material
cache, routing, Main Class, Teacher standards, copy and status-bar gates passed.

JavaScript syntax, Python compilation and `git diff --check` also passed.

Protected API/data/bulk-engine comparison: **22 files checked, 0 changed** against the start of this turn. No material-write tests or live upload operations were run.

## Rendered verification remains blocked

The fresh async Playwright preflight timed out before rendering a page. Neither
local application health endpoint was reachable during the check. Therefore:

- Teacher pages measured in a browser: **0**.
- Fresh before/after desktop or mobile screenshots: **not available**.
- Approved visual baselines: **not created or replaced**.
- Sidebar resize, orientation, nested popup geometry, keyboard viewport behavior,
  real authenticated workflows and physical iOS/PWA/Android: **not certified**.
- UI/UX, responsive and visual-consistency scores out of 100: **unavailable**.
  Source pass rates do not justify a visual quality score.

`tests/probe_teacher_layout.py` supplies a rendered matrix at the nine requested
widths plus landscape, including existing shared Teacher routes. It checks real
role/context availability, gutters, controls, KPI minima, H1 count, hamburger,
heading weights, horizontal overflow and residual locks, and captures actual
screenshots. Unauthorized or unavailable contexts remain blocked rather than
passing. Output folders cannot overwrite prior screenshot runs automatically.

`tools/verify_teacher_design.py` runs the scoped source/behavior gates and bounded
browser preflight, then the rendered probe when available. It does not start
material-write workflows. Physical-device verification remains separate.

## Remaining limits

Satoshi is preferred when available; the repository contains no bundled Satoshi
assets, so the existing approved font remains the fallback. No remote font
service or new frontend dependency was introduced.

Legacy sample content and backend data accuracy were not converted into new
features. Existing data, permissions and workflow behavior remain their owners'
responsibility. This report does not claim every rendered Teacher page is fixed
or visually approved without the blocked browser/device checks.

## Files changed or added in this task

- `AGENTS.md`
- `assets/css/teacher-portal.css`
- `assets/css/ui-cleanup.css`
- `assets/js/layout.js`
- `assets/js/teacher-portal.js`
- `docs/TEACHER-LAYOUT-IMPLEMENTATION-REPORT.md`
- `docs/TEACHER-PORTAL-DESIGN-SYSTEM.md`
- `pages/teacher/css/teacher-workspace.css`
- `pages/teacher/teacher-calendar.html`
- `pages/teacher/teacher-exams.html`
- `pages/teacher/teacher-incident-reports.html`
- `pages/teacher/teacher-lessons.html`
- `pages/teacher/teacher-lost-found.html`
- `pages/teacher/teacher-notifications.html`
- `pages/teacher/teacher-profile.html`
- `pages/teacher/teacher-reports.html`
- `pages/teacher/teacher-roster.html`
- `pages/teacher/teacher-services.html`
- `pages/teacher/teacher-student-profile.html`
- `pages/teacher/teacher-submissions.html`
- `pages/teacher/teacher-timetable.html`
- `service-worker.js`
- `tests/probe_teacher_layout.py`
- `tests/test_materials_shared.cjs`
- `tests/test_teacher_controls.cjs`
- `tests/test_teacher_design_source.py`
- `tools/audit_teacher_design.py`
- `tools/verify_teacher_design.py`

## Discovered Teacher pages

- `pages/teacher/teacher-announcements.html` — redirect stub
- `pages/teacher/teacher-calendar.html`
- `pages/teacher/teacher-departments.html` — redirect stub
- `pages/teacher/teacher-documents.html` — redirect stub
- `pages/teacher/teacher-exams.html`
- `pages/teacher/teacher-gradebook.html` — redirect stub
- `pages/teacher/teacher-incident-reports.html`
- `pages/teacher/teacher-lessons.html`
- `pages/teacher/teacher-lost-found.html`
- `pages/teacher/teacher-notifications.html`
- `pages/teacher/teacher-profile.html`
- `pages/teacher/teacher-reports.html`
- `pages/teacher/teacher-roster.html`
- `pages/teacher/teacher-services.html`
- `pages/teacher/teacher-student-profile.html`
- `pages/teacher/teacher-submissions.html`
- `pages/teacher/teacher-timetable.html`
- `pages/teacher/teacher.html`

Full dependency and source evidence: `scratch/teacher-design-current/inventory-after.json`, `source-results.json`, `protected-after.json` and the captured `source-before/` files. No older screenshots were reused.
