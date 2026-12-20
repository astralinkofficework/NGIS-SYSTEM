# Teacher Portal Stabilization — Implementation & Root-Cause Report

Date: 2026-12-20
Scope: `pages/teacher/*`, shared shell (`assets/js/layout.js`, `assets/js/mobile-refresh.js`,
`assets/components/ngis-ui-kit.js`, `assets/js/ngis-empty-state.js`) and regression probes.

## 1. Summary

The Teacher Portal had a mix of genuine functional defects, stale expectations in old tests,
and two shared-component bugs that made correct page code look broken. All issues were traced
to a specific owner rather than patched at the symptom level. No new framework, no second
component system, and no database schema changes were introduced.

## 2. Root causes and fixes

| Reported issue | Root cause | Fix |
| --- | --- | --- |
| Examinations opened scrolled to the calendar | `ngis-exam-calendar.js` called `scrollIntoView()` on first render | Made auto-scroll opt-in; Teacher Portal sets `autoScrollToday: false`. Student portal behaviour unchanged. |
| Submissions opened on *To Review* | `statusFilter` initialised to `'pending'` | Default is `all`; `?tab=review|graded|all` deep links still work. |
| Report upload showed the previous student's filename / wrong actions | Hidden DOM retained stale state; attachment availability was conflated with workflow status | Added `getPanelAttachment()`, full panel reset on student switch, read-only state for published/locked, and hid `Replace File` when no persisted attachment exists. |
| Calendar had no live time indicator | No time position logic existed | Added timezone-aware red line/dot/label positioned from real `data-ttw-start/end` values, refreshed every 30 s and on resize/visibility. |
| Roster/profile round-trip lost filters and page | State was not persisted across detail navigation | `sessionStorage['ngis:roster:state']` stores search, class, status, sort and page; restored on return. Profile uses strict `?id=` lookup and never falls back to another student. |
| "Updated just now" appeared without any refresh | `mobile-refresh.js` synthesised a timestamp on first read; dashboard hardcoded the string | `readStoredTimestamp()` now returns `0` when nothing was persisted; label reads "Not refreshed yet". Dashboard only stamps after a real refresh. |
| Refresh could clear content or reset filters | Page loaders always ran the initial path | New `NGIS_DATA` lifecycle engine distinguishes initial vs background mode. Background refresh keeps DOM, filters, tabs, page, selection and scroll. |
| Duplicate/overlapping requests | No dedupe or request ordering | `NGIS_DATA.fetch()` deduplicates identical in-flight GETs, aborts on navigation, discards stale responses by page token, caches per authenticated user + academic scope, and clears cache on auth change. |
| Toasts were inconsistent | `NGISKit.Toast` existed but `window.toast` only looked for `NGISUI.toast`, which was never assigned — every page silently used a legacy `#toasts` renderer | Exposed `NGISUI.toast` as the single bridge with `info/success/error/warning/loading/operation`, suppressed duplicate message+type within 900 ms, and moved mobile toasts above the dock. |
| Hidden empty row had `colspan="[object Object]"` | `app.js` passed an options object to `NGIS_EMPTY.buildTableRow(colspan, ctx)` | `buildTableRow()` now accepts both signatures and clamps colspan to a positive integer. |
| 768px calendar caused page horizontal overflow | Inline grid `min-width` and 118px column floors exceeded the 728px container | Day tracks changed to `minmax(0,1fr)` with a smaller floor; wrapper scrolls as a safety net. |
| Digital Faculty ID Card still reachable | Modal HTML, dashboard quick action and inline JS were separate | All Teacher-specific markup and JS removed; shared CSS left intact because Principal Portal still uses related styles. |
| Official teacher profile fields were editable | Hardcoded inputs in `teacher-profile.html` | Rebuilt as read-only label/value rows from `/api/teacher/me`; only password change remains. |

## 3. Shared components changed

- `assets/js/ngis-teacher-data.js` (new) — request lifecycle and silent refresh engine.
- `assets/js/layout.js` — registers the shared module on all portals; module is inert outside Teacher Portal.
- `assets/js/mobile-refresh.js` — truthful freshness label; `getRegistered()` so the new engine can wrap an existing page registration.
- `assets/components/ngis-ui-kit.js` — canonical toast surface + dedupe + operation lifecycle.
- `assets/js/ngis-empty-state.js` — `buildTableRow()` signature normalization.
- `assets/css/ui-states.css` — mobile toast safe placement.
- `pages/teacher/teacher-calendar.html` — flexible weekly grid tracks.

## 4. Regression coverage

| Probe | Result | Covers |
| --- | --- | --- |
| `tests/probe_teacher_roster_profile.py` | 76/76 | roster data, 8-row pagination, name-only search, Main/Other Classes, quick-view, SPA state restoration, profile identity isolation, 5 widths |
| `tests/probe_teacher_silent_refresh.py` | 24/24 | dedupe, cache, force, stale invalidation, background state preservation, failure safety, triggers, truthful freshness |
| `tests/probe_teacher_interactions.py` | 167/167 | toast semantics/dedupe/placement/reduced motion, 17 teacher pages × 5 widths, no overflow, hamburger, dead-control source guards |
| `tests/probe_reports_workspace.py` | 36/36 | current workspace contract: All default, sliding tabs, single selection, validation, failure-safe submit |
| `tests/probe_teacher_reports_mvp.py` | 29/29 | mocked backend workflow transitions, upload states, mobile panel |
| `tests/probe_teacher_submissions_mvp.py` | 31/31 | 65/35 split, full-screen mobile drawer, publish flow |
| `tests/test_roster_loading.cjs` | 39/39 | loading/error/unavailable states, no false zero counts |
| `tests/test_master_mvp_gates.py` | 41/41 | 320–1920 px cross-portal widths |
| `tests/probe_student_reports.py` | 176/176 | student report library unchanged |
| `tests/probe_status_badges.py` | 0 violations | 1164 badges across 122 pages |
| `tests/check_ux_copy.py` | 9/9 | UX copy rules |
| `tests/probe_pagination.py` | 0/20 issues | canonical pagination |
| `tests/test_teacher_portal_standards.py` | 4/4 | teacher portal standards |
| `tests/test_motion_system_regression.py` | PASS | approved motion system |

Twelve older probes that hardcoded `http://127.0.0.1:8933` were repointed to the active
dev server on port 3000. Stale expectations in the reports/submissions probes were updated
to the current canonical design (All default tab, sliding indicator, "Upload report" action
label, 6-column compact table).

## 5. Known limits

- The dev server serves the static app without a fully authenticated backend session; probes
  therefore mock write APIs or assert failure-safe UI behaviour rather than persisted records.
  `probe_teacher_reports_mvp.py` covers the backend workflow transitions with deterministic mocks.
- `pages/teacher/js/teacher-dashboard.js` still contains render code for `#twRefreshBtn` and
  `#twUpdatedText`, which are not present in the current `teacher.html` shell. That dead branch
  is harmless and now truthful if the elements return; removing it is a separate cleanup.
- Several feature specs received earlier rate-limit responses and are **not** part of this
  stabilization: student report-card redesign from the supplied visual reference, student
  profile popup responsiveness, global dropdown/menu standardization, Lost & Found redesign,
  and Create Incident Report popup responsiveness.

---

## 6. Verification pass on the real authenticated backend (2026-12-19)

Everything in this section was exercised against the live Flask server on
`http://127.0.0.1:3000` with a real teacher Bearer session (`mock-jwt-token-teacher`),
Chromium via Playwright, and the database checked before and after each write.

### 6.1 Root causes found and fixed

| # | Symptom | Root cause | Fix (at the source) |
|---|---------|-----------|---------------------|
| 1 | Exam month arrows, month pills, Today, filters and search did nothing (Teacher **and** Student exam pages) | `NGISExamCalendar.create()` defined `init()` / `wireEvents()` but never called it | `init()` now runs before the API is returned; `refresh()` coalesces in-flight loads; `?v=1.2` on both pages |
| 2 | Drag-and-drop reschedule was refused for a teacher's own exam; identity could be spoofed | `_get_current_actor()` trusted `X-Actor`, `X-Actor-Role`, `?actor=`, `?portal=`; a pure reschedule was validated as a new subject assignment | Identity comes only from the verified Bearer token; anonymous writes → 401; retained subject/class pairs allowed; published exams stay locked (403) |
| 3 | Admin/principal exam pages stopped loading after the identity fix | those pages relied on `?portal=` elevation and sent no token | `exams-simple.js`, `teacher-management.js`, `ngis-teacher-workspace.js` send `Authorization` |
| 4 | Teacher scope fell back to demo slices; `/api/teacher/me` returned fake classes | `DB['classes'][:2]` / `DB['students'][:3]` fallbacks | single `_teacher_scope()`; role-enforced endpoints; empty class → `[]` |
| 5 | Teachers could mutate teacher-management records | no role gate on `/api/teacher-mgmt/*` | `_teacher_mgmt_write_gate`: 401 without token, 403 unless admin/superadmin/principal |
| 6 | Teacher profile could be edited in the UI and through the API | enforcement existed only in markup | `editableFields: []`, `canChangePhoto: false`; `POST /api/account/profile` and `/api/account/avatar` → 403 for teachers; UI hides Edit Profile / Change Photo when not allowed |
| 7 | Rich toasts sometimes replaced by the plain fallback; `ToastAPI.show()` missing | `ui-states.js` returned early when any `window.NGISUI` existed; kit called a non-existent method | guard on `__NGIS_UI_STATES_LOADED`, merge with ui-states winning; `ToastAPI.show()` added; 900 ms duplicate collapse ported |
| 8 | Reports upload panel: dropzone disappeared after switching students quickly | late collapse/close animation callbacks hid the dropzone of the newly opened student | timers tracked and cancelled; callbacks re-check state |
| 9 | Announcements feed showed a text "Loading…" in a large empty card | no skeleton; a shimmer placed on `.ann-card-media` is forced white by the global `card-*` card reset | skeleton cards mirroring the real grid; shimmer on an inner `.ann-skeleton-media` |

### 6.2 Verified behaviour (live)

- **Exams**: opens at the top; published card not draggable; drag → highlight → confirm dialog → nothing persisted before Save → exactly one success toast after persistence → DB updated, identity preserved; simulated server failure restores the card and shows an error toast (24/24).
- **Calendar**: live time line at the correct timetable position (0.90 of the 09:30 cell at 10:15), lunch-gap handling, hidden outside the schedule, redrawn on mobile day switch, school timezone from `/api/school-config/profile` (11/11).
- **Reports**: Replace File only for a persisted attachment, read-only workflows hide the dropzone, switching students resets every panel state (10/10).
- **Authorization**: anonymous/spoofed exam writes rejected, teacher cannot move published exams, `/api/teacher/me` and `/api/teacher/classes` enforce the role, teacher-management mutations gated, teacher official profile read-only at the API (15/15).
- **Profile page**: no Edit Profile / Change Photo for teachers, one lock notice, Change Password sheet, three preferences that persist, mobile grouped list, no overflow, no page errors (11/11 at 1440 and 390).

### 6.3 Regression results

| Gate | Result |
|------|--------|
| `tests/test_teacher_api_authz_live.py` (new) | 15/15 |
| `tests/probe_teacher_exam_drag_live.py` (new) | 24/24 |
| `tests/probe_teacher_now_indicator.py` (new) | 11/11 |
| `tests/probe_teacher_reports_states.py` (new) | 10/10 |
| `tests/test_exam_drag_drop_reschedule.py` | 64/64 |
| `tests/test_simplified_exams.py` (needs `PYTHONPATH=.`) | 12/12 |
| `tests/probe_teacher_interactions.py` | 167/167 |
| `tests/probe_teacher_roster_profile.py` | 76/76 |
| `tests/probe_teacher_submissions_mvp.py` | 31/31 |
| `tests/probe_teacher_silent_refresh.py` | 24/24 |
| `tests/probe_reports_workspace.py` | 36/36 |
| `tests/probe_teacher_reports_mvp.py` | 29/29 |
| `tests/probe_teacher_schedule.py` | 0 failures |
| `tests/probe_statusbar_theme_mvp.py` | 33/33 |
| `tests/test_master_mvp_gates.py` | 41/41 |
| `tests/test_global_native_ui_regression.py` | 175/175 (two stale profile assertions updated to the shared account-settings markup) |
| `tests/test_native_mobile_architecture.py` | 99/99 |
| `tests/check_ux_copy.py`, `test_teacher_portal_standards.py`, `test_no_attendance_and_ui_standards.py`, `test_teacher_design_source.py` | pass |
| Responsive audit at 320/375/390 on 17 teacher pages | 0 horizontal overflow, hamburger present on every page |

### 6.4 Disclosures and open items

- **Self-inflicted data change, reverted**: an early "anonymous write" probe hit the exam
  submit endpoint and moved draft `EXM-2026-CHM-07` to `submitted`. The row was restored
  exactly from `backups/pre-teacher-stabilization-verify-20261219/` (status, academic
  status, updated_at). Three audit-log rows created by testing remain in the database.
- **Roster is frontend-demo data**: `teacher-roster.html` and
  `teacher-student-profile.html` ship with `useBackend: false`
  (`pages/teacher/js/teacher-roster-demo-data.js`). The 27 students shown are static seed
  data; the backend path exists and works. In addition `/api/students` returns every
  school student to a teacher instead of only their classes. Switching the roster to live
  data is a one-line change but needs that endpoint scoped first — left for an owner decision.
- **Shared demo endpoints answer anonymous callers**: `/api/notifications`,
  `/api/assignments` (names and scores), `/api/timetable/state`, `/api/lost-found`,
  `/api/news` return 200 without a token.
- **Not dead**: the `.id-card-*` CSS is used by the principal, admin and student pages;
  the teacher portal no longer references it. `pages/teacher/js/hero.js` (contains a
  "Faculty ID" label) is legacy and loaded by no teacher page.
- **Pre-existing, unrelated**: `tests/test_ui_states_mvp.py` crashes on a stale selector
  (file unchanged since 2026-11-17).
- **Not tested**: physical iOS/Android devices and non-Chromium browsers. All mobile
  results are Chromium viewport emulation.
