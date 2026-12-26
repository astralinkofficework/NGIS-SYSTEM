# Central Student Information Management — Repository Analysis and Implementation Plan

Date: 2026-12-24
Repository: `NGIS-SYSTEM`
Scope: Admin-controlled canonical student records with Principal, Teacher and Student portal integration.

## 1. What already exists

### Portal surfaces

| Portal | Existing surface | Current data source | Finding |
| --- | --- | --- | --- |
| Admin | `pages/admin/admin-student-profiles.html` + `assets/js/ngis-profiles.js` | `/api/principal/roster/students` (`data/students_overlay.json`) | Flat directory + modal. No complete registration workflow, no guardian/emergency/transport/health/documents/account tabs. |
| Admin | `admin-student-verify.html`, `admin-student-assign.html`, `admin-users-students.html` | Legacy JSON/overlay endpoints | Separate update approval, class assignment and account tools. They share some identifiers but not one transactional domain service. |
| Principal | `pages/principal/principal-student-profiles.html` + `assets/js/ngis-profiles.js` | `/api/principal/roster/students` | Directory returns all students without campus/department scoping. No restricted-field projection. |
| Teacher | `pages/teacher/teacher-roster.html`, `teacher-student-profile.html` | `pages/teacher/js/teacher-roster-demo-data.js` with `useBackend: false` | Profile is frontend demo data. Roster/profile can expose guardian fields and cannot be safely used as an authorization boundary. |
| Student | `pages/student/student-profile.html` + `assets/js/account-settings.js` | `/api/account/me`, `/api/student/profile` | Account/contact self-service only; no canonical academic/enrollment/documents/achievements view and no admin-reviewed correction request UI. |

### Persistence currently in use

- `data/students_overlay.json` (240 student rows) is loaded into `server.DB['students']` and written by `_persist_students()`.
- `.data/academic.sqlite3` is the authoritative academic store: 275 enrollments, `student_main_classes` (explicit Main Class decision), `teacher_assignments`, grades, assessments, report cards and `audit_events`.
- `data/user_accounts.json` has 302 login accounts, including 215 student accounts. Student-to-profile linkage is `account.person_id` -> student id. The `student@ngis.edu.kh` seed account still has `person_id = USR-004`, while a second student account (`ACC-0005`) is linked to `2026-STD-0142`; this is an existing identity-linkage inconsistency that must be handled explicitly, not by guesswork.
- Academic departments/classes/campuses are configuration/catalog data (department and class catalogs in `server.DB`; campuses in `data/system_configuration.json`).
- Current academic year is `ay-2026-27`; 54 enrollments are active for it. Many legacy/teacher assignments remain from `ay-2025-26`, so scope logic must distinguish active enrollment from historical/legacy assignment data.
- Existing protected storage patterns: `.data/incident_storage`, `.data/lesson_storage`, `.data/notebook_storage`; the static server explicitly blocks direct `.data`, upload and private file paths. There is no general student-document store yet.

### Existing student fields

Canonical roster rows currently carry: `id`, `name`, `gender`, `grade`, `class`, `gpa`, `attendance`, `status`, `parentName`, `parentEmail`, `parentPhone`, `advisor`, plus sparse `campus`, `academic_year`, `enrollments`, `phone`, `khmerName`, `dob`, `avatar`, `lastClassTransfer`.

Missing from the canonical student domain: structured legal/preferred names, identification, address parts, admission/school administration fields, scholarship/category, guardian rows, emergency contacts, transportation/driver details, medical details, document metadata, activities/awards/conduct, change requests, field-level grants, and complete audit history. There is also no transactional registration workflow or account creation coupled to a student record.

### Existing APIs and patterns we should extend, not duplicate

- `backend/academic_store.py` + `backend/student_classes.py` already own enrollment, Main Class/Additional Classes and academic audit logic. Reuse `enrollments`, `student_main_classes`, `teacher_assignments`, grades and `audit_events`.
- `backend/user_management_api.py` owns login accounts, password hashing, one-account-per-person, activation tokens, account status and account audit. Reuse `_provision_one` / `_store` / `_save_store`; do not add a second authentication table.
- `server.py` owns academic session resolution (`_academic_user`), legacy roster projections and protected static serving.
- `NGISAuth`, `hero.js`, `layout.js`, `action-icons.js`, `ui-states.js`, `status-badges.css`, `compact-tables.css`, and `ngis-pagination.js` are the shared frontend infrastructure.

### Authorization findings

- Most older endpoints check roles only. `/api/principal/roster/students` currently returns the whole roster regardless of the principal's campus; `/api/student/profile` is self-service and does not cover the full record.
- `StudentClasses.can_read()` already enforces campus/department scope and own-profile/teacher-class rules, but it is not used by every legacy student endpoint.
- `_academic_user()` accepts seeded demo tokens in addition to provisioned `um-session-*` identities. This is a pre-existing demo-system limitation. New SIS APIs must not weaken it further: they will resolve the full stored account, enforce role scope on every request, and use strict session/identity checks for account-sensitive operations. Legacy tokens cannot be allowed to bypass scope checks just because the UI hides a button.

## 2. Permanent repository decisions that affect this feature

1. **No school-facing Student IDs.** `AGENTS.md` (Retired Modules) permanently retires generated/displayed Student IDs. New students receive an opaque internal key (`SID-<opaque>`) used for foreign keys, URL parameters and API responses; it is never rendered in tables, profiles, dialogs, exports or print. Student names are the visible primary identifier. The user's requested "Student ID" column/field is therefore represented by the existing opaque internal key only.
2. **Attendance module is retired.** `/api/attendance` returns `410 RESOURCE_RETIRED`. Do not reintroduce attendance tables/UI. Overview and profiles must show an honest unavailable state, not invented attendance percentages. Existing attendance fields on legacy rows are not exposed as authoritative SIS data.
3. **Parent Portal is not reintroduced.** Guardian records remain student-related administrative data. Existing accounts may be linked where the user-management store supports it; no new Parent Portal is built.
4. **No fake GPA/statistics.** GPA is derived only from published, graded academic records through `academic_store.calculate_gpa`; no scores/published grades means "Not available" (never a seeded 3.5 or computed placeholder).
5. **Teacher/Principal/Admin scope must be backend-enforced** for every SIS request, independent of the page URL or query parameters.

## 3. Target architecture

### Canonical entity and persistence

- Add one-to-one `student_profiles` in `.data/academic.sqlite3`, keyed by the existing student key. It holds the complete core identity/contact/administration fields.
- Keep the existing overlay JSON as a **derived compatibility projection** for legacy pages. Every Admin SIS write updates the canonical SQLite table and projects the compatible subset back into `server.DB['students']` and `data/students_overlay.json`. Existing legacy-created rows missing from the canonical table are imported once (never overwriting canonical rows).
- Extend the existing `enrollments` table with completion/promotion/result/transfer/remarks/date/teacher fields. Main vs Additional Class remains exclusively `student_main_classes`; SIS never writes a class type that could overwrite the main class.
- New normalized student-owned tables:
  - `student_guardians` (father/mother/guardian, priority/legal/notification flags, optional linked account id)
  - `student_emergency_contacts`
  - `student_transportation` (travel and driver/vehicle fields; no driver/vehicle catalog exists to duplicate)
  - `student_medical_records` (restricted one-to-one record)
  - `student_documents` (metadata + protected stored file; versioned replacement and soft delete)
  - `student_activities` (activities, awards, recognition, conduct/discipline categories)
  - `student_change_requests` (student requests + Admin review/application)
  - `student_field_grants` (explicit account field-group grants for sensitive categories)
- Do **not** add a second account table, academic grades table, attendance table, class-catalog table, or duplicate parent/user entity. Login accounts stay in `data/user_accounts.json`, linked by `person_id`; enrollments/grades/Main Class stay in existing academic tables.
- Use existing `audit_events` for immutable student history. Each entry stores changed field, previous/new value, actor, role, scope, reason, source portal and related request id in `details_json`.

### Field-level access baseline

| Information | Admin | Principal | Teacher | Student |
| --- | --- | --- | --- | --- |
| Basic profile | Manage in scope | View in campus scope | View assigned-class students only | Own profile |
| Official identity | Manage | View basic; sensitive ID fields require grant | Limited (name/photo/class context) | Own permitted fields; official changes via request |
| Academic enrollment / results | Manage in scope | View in scope | Assigned students only | Own |
| Parents / guardians | Manage | Authorized contact view | Restricted / no full record | Permitted summary |
| Emergency contacts | Manage | Authorized view | Only explicit grant | Permitted view |
| Transportation | Manage | Authorized view | Explicit grant only | Own permitted details |
| Medical | Manage in scope | Explicit grant only | No full access; emergency instructions only when explicitly granted | No sensitive medical data by default |
| Documents | Manage in scope | Authorized non-sensitive docs only | No access | Own student-visible docs |
| Activities/awards | Manage | View in scope | View assigned students | Own |
| Account | Manage | Limited view in scope | No access | Own account settings |
| Audit log | View/manage in scope | Sanitized view for scope | No access | No access |

Explicit grants are checked in the service layer per field group and per account. Grants never override campus/class/own-record scope. Principal can view guardian contact but not guardian identity documents by default. Admin sensitive-field actions remain audited.

### Scope rules

- **Super Admin**: global.
- **Admin**: campus scope from the stored account (all campuses only when explicitly configured); optional academic department restriction only when it names an actual academic department. Central-administration job labels do not silently exclude every academic record.
- **Principal**: every campus named on the stored account (e.g. `Sensok & TK` means those two, never global unless explicitly all); department restriction when configured; no automatic global access by role alone.
- **Teacher**: a student is readable only when the student has an active enrollment in a class the teacher is actively assigned to (`teacher_assignments`, plus the repository's existing class/homeroom assignment fields), and the teacher's campus/department scope permits it. This logic is centralized in the SIS service and reused for profile, document, activity and self endpoints.
- **Student**: only `account.person_id == student_id` (or the verified legacy seed mapping); direct URL id changes return 403.
- Campus is resolved from the student's current Main Class/enrollment campus with profile fallback. Department is resolved from enrollment/department catalog.

### API contract (`/api/sis`)

New module: `backend/student_information_api.py`. It reuses `ACADEMIC`, `user_management_api`, and `server.DB` through injected callbacks.

- `GET /api/sis/context` — current actor, usable scopes, options catalog (campuses, departments, classes, academic years, teachers).
- `GET /api/sis/students` — paginated, searchable, filtered, sortable directory. Returns only role-projected fields plus `capabilities`.
- `POST /api/sis/students` — complete transactional registration (profile, enrollments, guardians, contacts, transport, medical, accounts optional, initial docs handled separately). `Idempotency-Key` supported.
- `GET /api/sis/students/<id>` — role-projected full profile: overview, personal, academic, guardians, emergency, transportation, health, documents, activities, account, audit.
- `PATCH /api/sis/students/<id>` — Admin patch with optimistic `version`, reason, server validation, audit and projection.
- `POST /api/sis/students/<id>/archive`, `/restore` — status archive/restore (never hard delete).
- `POST|PUT|DELETE /api/sis/students/<id>/enrollments...` — add/edit/transfer/main/additional/promote/completion/history; all writes through the shared enrollment/main-class logic with audit.
- `POST|PUT|DELETE /api/sis/students/<id>/guardians...` — multiple guardian records.
- `POST|PUT|DELETE /api/sis/students/<id>/emergency-contacts...` and reorder endpoint.
- `PUT /api/sis/students/<id>/transportation` — independent of academic enrollment.
- `PUT /api/sis/students/<id>/medical` — health fields, restricted; reads for Admin and explicit grants only.
- `POST /api/sis/students/<id>/documents` (multipart), `GET .../documents/<doc>/download`, `PUT .../documents/<doc>` (verify/replace/visibility), `DELETE .../documents/<doc>` (soft delete, Admin only).
- `POST|PUT|DELETE /api/sis/students/<id>/activities...`.
- `POST /api/sis/students/<id>/account` — create linked login with existing hashed-account provisioning; safe compensation on failure; optional invite; link existing account route; status updates via existing user-management contract and SIS wrapper.
- `POST /api/sis/students/<id>/change-requests` — permitted staff/student correction requests; `GET /api/sis/change-requests`, `POST /api/sis/change-requests/<id>/review` — Admin approval/rejection.
- `PATCH /api/sis/students/<id>/self` — student permitted self-service fields only; official fields are rejected and must use change requests.
- `GET /api/sis/students/<id>/audit` — Admin full/sanitized Principal, denied others.
- `GET /api/sis/students/export` — authorized CSV, role-projected, no hidden internal identifiers in visible columns (compatible with repository ID retirement rule).
- `POST /api/sis/students/import` — authorized CSV import, validated, no bypass of scope/duplicate detection.

### Frontend plan

- Add `assets/js/ngis-sis.js` and `assets/css/ngis-sis.css`: one role-aware SIS controller used by all four portals.
  - Admin: directory, filters, column visibility, sort/page, bulk actions, Add Student multi-section wizard, profile with 11 tabs, edit forms, dynamic rows, document upload, archive/restore, account activation/invitation, change-request review.
  - Principal: directory + read-only profile tabs with restricted fields (no edit official records; correction request if enabled).
  - Teacher: directory/assigned student profile with permitted fields only, opened from roster/profile link.
  - Student: own profile with academic history/performance, permitted contact, authorized documents and self-service/correction request forms.
- Keep existing filenames to avoid breaking navigation/access gates:
  - Replace the student-profiles pages' `ngis-profiles.js` consumer with the new role-aware controller (Admin/Principal).
  - Replace `teacher-student-profile.html` with the SIS teacher profile view; keep roster page and point it to the new controller for student opens.
  - Add a Student “My Student Record” section/page integration using the existing `student-profile.html` shell; do not expose medical/private data in the general profile.
- Use shared status badges, icon engine, table tokens, pagination and responsive layout rules. No gradients, emojis, bold weights, fake data or oversized cards.

## 4. Migration and rollout steps

1. Add idempotent migration (`migrations/20261224_student_information_management.py`) that backs up `.data/academic.sqlite3`, adds enrollment columns, creates SIS tables/indexes, seeds `student_profiles` from existing roster rows, and repairs only provable account links. Re-running is a no-op.
2. Implement/register `student_information_api.py` with centralized actor resolution, scope, field projection, validation, transactions, audit and projection helpers.
3. Build shared UI controller and portal shells.
4. Add tests under `tests/`:
   - pure service / Flask test-client tests for schema, creation with account, failed-account compensation, enrollment main/additional invariants, duplicate detection, cross-portal projection, role/field restrictions, student self-edit and change-request workflow, documents access, archive/restore, audit.
   - regression/static gates for existing attendance retirement, student-ID display retirement, portal page routing and frontend contract.
5. Run Python compile checks, migration, unit/API tests, targeted existing route smoke tests, and browser checks at 320/375/390/430/768/1024/1280/1440/1920 where the local Playwright/browser tooling is actually available; record only executed evidence.
6. Update `AGENTS.md` with permanent SIS rules and add technical documentation (`docs/student-information-system.md`).
7. Run final diff review and report exact verified scope and any residual limitations honestly.

## 5. Guardrails

- Never hard-delete a student or historical enrollment/document row; archive/soft-delete and audit.
- Server validates every field, catalog relationship, uniqueness, duplicate candidate, scope, reason and optimistic version.
- Student creation/account creation is compensated on failure; no orphan account or partial student row.
- Restricted fields are removed server-side before JSON serialization, not hidden only in CSS.
- Never trust a class/campus/department id supplied by the client; resolve and validate it against the catalog and actor scope.
- Keep direct `.data`/protected document paths blocked by the static server.
- Do not claim unexecuted tests passed.

## 6. Implementation Status (2026-12-24)

### Completed
- Backend `/api/sis` blueprint implemented and registered in `server.py`:
  `backend/sis_service.py`, `backend/sis_store.py`, `backend/student_information_api.py`.
- `sis_store.py` creates all SIS tables idempotently (`student_profiles`, `student_guardians`,
  `student_emergency_contacts`, `student_transportation`, `student_medical_records`,
  `student_documents`, `student_activities`, `student_change_requests`, `student_field_grants`);
  no separate migration file is required — re-running is a no-op.
- Bearer-token actor resolution, per-student scope enforcement (`403 STUDENT_OUT_OF_SCOPE`),
  field projection, validation, optimistic versioning, audit and compensated account creation.
- Student creation compensated on failure; no orphan account or partial student row.
- Restricted fields removed server-side before JSON serialization.
- Admin Student Management page: `pages/admin/admin-students.html` (directory + on-demand profile),
  replacing `pages/admin/admin-student-profiles.html`.
- Shared controller `assets/js/ngis-sis.js` + `assets/js/ngis-sis-profile.js` + styles
  `assets/css/ngis-sis.css`.
- Sidebar/dashboard links repointed in `assets/js/layout.js` and `pages/admin/admin.html`.
- API regression tests: `tests/test_sis_api.py` (6/6 PASS: context, directory, out-of-scope,
  self-masking, patch-no-changes, unauthenticated rejection).
- `AGENTS.md` updated with permanent SIS rules and Change Log entry.

### Verified scope
- `GET /api/sis/context` → 200 with catalog options for admin.
- `GET /api/sis/students?per_page=1` → 200, returns legacy student `DMO-STD-0107`.
- `GET /api/sis/students/DMO-STD-0107` with teacher token → `403 STUDENT_OUT_OF_SCOPE`.
- `GET /api/sis/students/2026-STD-0142` with student token → 200, medical masked `null`,
  guardians `[]` (server-side projection correct).
- `PATCH /api/sis/students/DMO-STD-0107` with empty changes → `400 NO_CHANGES`.
- `GET /api/sis/students/DMO-STD-0107` unauthenticated → `401`.
- `pages/admin/admin-students.html` → HTTP 200.

### Not yet completed (out of scope for this pass)
- Principal portal SIS page shell (`pages/principal/principal-students.html`).
- Teacher portal SIS integration (point `teacher-roster.html` / `teacher-student-profile.html` at new controller).
- Student portal "My Student Record" integration into `pages/student/student-profile.html`.
- Multi-section Add Student wizard fully wired to `/api/sis/students` POST (wizard UI exists; submit path implemented in controller).
- Document storage under protected `.data` paths and authorized download endpoints.
- Browser/Playwright checks at 320/375/390/430/768/1024/1280/1440/1920 (local Playwright tooling availability to be confirmed).
- `docs/student-information-system.md` technical documentation (referenced in migration step 6).

### Guardrails (unchanged)
- Never hard-delete a student or historical enrollment/document row; archive/soft-delete and audit.
- Server validates every field, catalog relationship, uniqueness, duplicate candidate, scope, reason and optimistic version.
- Student creation/account creation is compensated on failure; no orphan account or partial student row.
- Restricted fields are removed server-side before JSON serialization, not hidden only in CSS.
- Never trust a class/campus/department id supplied by the client; resolve and validate it against the catalog and actor scope.
- Keep direct `.data`/protected document paths blocked by the static server.

