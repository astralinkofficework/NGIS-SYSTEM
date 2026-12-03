# Main Class display and priority — implementation report

Implemented December 3, 2026.

General student information now uses an explicit Main Class assignment from the
academic database. Additional Classes appear in a secondary disclosure. No Main
Class is inferred from enrollment order, legacy class text or department.

## Storage and authorization

`student_classes.py` owns the resolver, authorization and shared API read model.
The additive `student_main_classes` table stores an explicit class enrollment,
academic year, revision and actor. Its first installation backs up the database.

Only verified Admin/Super Admin sessions within campus/department scope can
change Main Class. Changes require an active current-year enrollment, matching
revision and reason; audit and assignment commit together. Stale changes return
409. Database failures return a recovery message without exposing SQL details.
Principal, teacher, student and parent sessions cannot change the assignment.

Existing and new students remain unassigned until an administrator explicitly
chooses a Main Class. Missing, inactive, removed or previous-year assignments
show `Main class not assigned`. Removing an enrollment preserves the revision
ledger and clears the affected assignment.

## Integrated consumers

| Consumer | General display | Academic context retained |
| --- | --- | --- |
| Student dashboard and profile | Main Class first; Other Classes expandable | Department chooser uses actual enrollment records |
| Shared sidebar/topbar, hero and account menu | Authenticated student's Main Class | Department page content remains scoped to its enrollment |
| Admin/Principal student directories and profiles | Shared Main Class component; administrator editor | Enrollment table retains department records |
| Student account directory and account details | Main Class summary and admin editor | Provisioning still creates a new person and login |
| Teacher roster and student profile | Main Class in general identity | Class-specific rosters show the actual requested class; task totals use authorized class enrollments |
| Student management/class assignment and campus cards | Main Class summary from real identities | Transfers and academic record relationships remain separate |
| Global teacher/principal/admin search | Main Class in student result metadata | Student name search; no visible internal IDs |
| Shared student API responses | Same resolver metadata for actual internal identities | Legacy class fields and enrollment keys are not globally overwritten |

The audit also inspected assignment/submission displays, report/transcript
workspaces, examinations, lesson materials, timetables, department tables,
student-management incident/certificate records and the student correction
workspace. Their class fields describe academic or historical record context;
they are not replaced by Main Class. The class-roster endpoint projects its
explicit `contextClass` into response copies without mutating student records.

Shared components refresh after saving, on focus/visibility, across browser tabs
and every 15 seconds while visible. Revision checks prevent a late response from
replacing a newer assignment; academic-year rollover invalidates the old year.
Open edits are preserved. Successful refreshes omit identities outside scope,
and expired sessions clear previously displayed class information.

## Academic year synchronization fix

School configuration selected 2026–2027 while SQLite had no current year. The
previous update-only synchronization used incompatible `SY-*` and `ay-*` keys.
`academic_store.sync_current_academic_year` now resolves equivalent year labels,
preserves existing identities or inserts the missing year, then activates it in
one transaction. It creates a backup before changing the catalog. Startup honors
the explicitly selected school year; new-account forms default to that year.

Historical enrollments are not moved into the new year. Students without an
active enrollment for the current year need enrollment through the academic
workflow before an administrator can assign their Main Class. The editor explains
this condition.

## Verification

- **26 Flask/SQLite tests passed:** explicit assignment, ordering, persistence,
  missing/inactive/historical enrollment, roles and scopes, forged actor headers,
  real general/profile/class-roster handlers, real global search, conflict
  handling, audit rollback, enrollment removal and configured year synchronization.
- **11 JavaScript behavioral checks passed:** main/secondary hierarchy, escaped
  markup, administrator controls, exact academic context, authenticated reads,
  cross-tab refresh, stale responses, year rollover and honest save/error states.
- **14 combined verification groups passed** with
  `py -3.14 tools/verify_responsive.py --source-only`. Evidence:
  `scratch/verification-20261203T153649Z-f4a2fc/summary.json`.
- **Full application smoke test passed** using an isolated academic database
  copy: application startup, configured year synchronization, authenticated
  assignment/read, preserved academic class, principal mutation denial,
  new-account current year and unauthenticated denial.
- **57 shared/inline JavaScript sources passed syntax checks**; the updated
  registration script and Python backend modules were checked separately.

Rendered browser geometry, the browser-based table/student-ID probes, and physical
iPhone/PWA/Android behavior remain unverified in this environment. The source-only
runner intentionally reports its overall status as blocked; passing automated
groups do not certify those browser/device gates.

The permanent Main Class rule and regression commands are documented in
`AGENTS.md`. No deployment or production data backfill was performed.
