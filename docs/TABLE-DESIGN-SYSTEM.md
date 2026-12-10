# NGIS Intelligent Table Design System (Permanent Specification)

**Scope**: Teacher Portal, Principal Portal, and Admin Portal  
**Single Source of Truth**: [`assets/css/compact-tables.css`](../assets/css/compact-tables.css) (injected last by `assets/js/layout.js`)  
**Regression Gates**:
- `python tests/test_intelligent_tables_regression.py --base http://127.0.0.1:3000`
- `python tests/probe_tables.py --base http://127.0.0.1:3000`

---

## 1. Functional Table Classification

Every table in NGIS-SYSTEM belongs to one of five functional categories:

| Category | Examples | Design Priority | Mobile Strategy |
|---|---|---|---|
| **Directory** | Student Roster, Student/Teacher Profiles, Admin User Accounts (5 modules), Classes, Departments | Identity cell (Avatar + Name + single supporting line), Main Class / Department context, meaningful status, minimal actions | Compact grouped mobile record rows (`.ngis-mobile-records`) |
| **Operational** | Assignment Submissions, Academic Reports, Learning Materials, Timetable Monitoring | Record / Student identity, completion/file info, dates, contextual primary action | Compact grouped mobile record rows (`.ngis-mobile-records`) |
| **Review & Approval** | Principal Reports Clearance, Uploaded Document Certification, Requests, Verification Queues | Submitted record, responsible person, review status, next authorized decision action | Compact grouped mobile record rows (`.ngis-mobile-records`) |
| **Academic Matrix** *(Specialized Exception)* | Gradebooks, Examination Mark Matrices, Weekly Timetables (`.ks-timetable-grid`), Timetable Builders | Independent comparable academic columns, subject colors, numeric alignment | Preserved 2D table with sticky first column + contained internal horizontal scroll (`.ngis-matrix-scroll`) |
| **Historical & Audit** | Principal Activity Log, Approval History, Modification Logs | Chronological timestamp, actor, action, target record, reason/details (never strip accountability) | Compact readable rows or contained scroll preserving full audit trail |

---

## 2. Core Design Rules (Permanent Lock)

1. **Combine Related Information**:
   - **Identity Cell (`.ngis-id-cell`)**: `36px` circular avatar + Primary Full Name (`14px`, weight `500`) + single supporting line (`12px`, `#64746A`, e.g., email, username, or Teacher ID · Role). Never split Profile Photo, First Name, Last Name, and Email/Username into separate columns unless independent sorting/editing requires it. Never display retired school-facing Student IDs.
   - **Document Cell (`.ngis-doc-cell`)**: `18px` thin outlined SVG icon + readable title/filename (`14px`, weight `500`, full title tooltip) + `Format · Filename / Size` secondary line (`12px`, `#64746A`).
   - **Paired Metadata**: Consolidate closely related audit/location pairs (`Last Edited By` + `Last Edited`, `Published By` + `Published At`, `Department` + `Campus`) into 2-line cells where horizontal space is constrained.
2. **Remove Redundant Presentation Fields**:
   - Eliminate standalone `#` row-number columns, standalone `Student photo` columns, standalone `Email` / `Username` columns when combined into Identity cells, duplicate `Teacher ID` columns, and repeated role columns in role-scoped directories.
   - Never delete underlying database fields or CSV export fields.
3. **Baseline Dimensions & Typography**:
   - Header height: `44px` (`#E8F3ED` background, `#3D5245` text, `12px`, weight `500`).
   - Standard row height: `52px` min (two-line identity rows naturally expand to `60–64px`; never clip text).
   - Cell padding: `8–12px` vertical, `16px` horizontal; `14px` primary body text (`weight 400/500`, max `500` — zero bold fonts); `12px` secondary text.
   - Checkboxes & action icons: `18px`; solid rounded semantic status pills: `24px` (`assets/css/status-badges.css`); container radius: `12px`.
   - Alignment: text left-aligned; comparable numbers right-aligned (`.ngis-col-num` with `font-variant-numeric: tabular-nums`); actions compact and right-aligned (`.ngis-col-actions`).
   - Clean white rows (`#FFFFFF`) with subtle `1px solid #EEF2EF` horizontal dividers — no heavy vertical cell grids, no zebra striping, no colored hover overlays.
4. **Contextual Status & Actions**:
   - Use only the 3-color solid semantic badge system (`status-success` `#176B45`, `status-error` `#C62828`, `status-pending` `#967000`).
   - Display only state-appropriate actions per row (Roster: approved `View` eye icon; Learning Materials: approved `Edit` & `Delete` icons only; Reports: `Upload` for unuploaded vs `swapHorizontal` `Replace` / `Preview` / `Download` / `Print` when uploaded; Submissions: `Review` / `View` / `Bell Alert`; User Directories: `View`, `Edit`, `More` overflow menu).
5. **Responsive Mobile Record List (`<= 767px`)**:
   - Ordinary tables opt into `table.ngis-mobile-records` (+ `has-row-check` when selectable) with `data-mobile-role="check|primary|actions"` and `data-label="..."`.
   - Below `768px`, desktop `<thead>` hides and each `<tr>` renders as a compact grouped row showing Checkbox + Primary Identity + `40–44px` Touch Action on line 1, with labeled secondary metadata underneath — zero horizontal page overflow, zero clipped names, zero hidden actions.
   - Specialized Academic Matrices keep 2D grid scrolling inside `.ngis-matrix-scroll` without ever overflowing the document.
6. **Motion, Pagination & Feedback States**:
   - Use canonical `NGIS_PAGINATION.create()` (`Previous | 1 2 3 | Next Page`), `NGIS_MOTION.flipSort` for visible client-side sorts, skeleton rows during loading, and concise states (`"No records found."`, `"No matching records."`, `"Could not load records. Try again."`).
7. **Main Class & Other Classes Table Cells**:
   - All student directory tables use `NGISStudentClasses.html(student, { variant: 'table' })` (`assets/js/student-classes.js` + `assets/css/student-classes.css`) — structured two-line hierarchy (`Grade` 14px weight 500 + `Department` 12.5px muted) with an accessible chevron-driven `Other Classes (N)` disclosure below (omitted when count is 0, zero default `<details>` triangles, smooth interruptible grid-row animation that never rebuilds the table or triggers row-click modals).
   - Department-specific rosters use `NGISStudentClasses.contextHtml(student, classId, { variant: 'table' })` to show that department's actual enrollment.
   - Mobile compact rows (`<= 767px`) stack the `CLASS` / `MAIN CLASS` micro-label cleanly above left-aligned full-width `.ngis-student-classes`.
   - Regression gate: `python tests/test_student_classes_component.py`.
