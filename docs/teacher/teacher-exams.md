# Teacher Examinations — Management and Data-Safety Rules

**Updated:** 2026-12-20  
**Scope:** Teacher examination calendar, post-publication schedule corrections, cancellation, archival, and drag-and-drop. The shared calendar engine remains read-only for Students.

## Architecture

- Teacher page: `pages/teacher/teacher-exams.html`
- Teacher calendar/editor controller: `assets/js/teacher-exams-calendar.js`
- Shared Student/Teacher calendar renderer: `assets/js/ngis-exam-calendar.js`
- Shared styles and responsive reschedule dialog: `assets/css/exam-calendar.css`
- Persistence, authorization, conflict checks, audit, cancellation, archive, and Undo: `exam_management_api.py`
- Primary management routes:
  - `GET /api/exams/simple?portal=teacher`
  - `POST /api/exams/simple`
  - `PUT /api/exams/simple/<exam_id>`
  - `POST /api/exams/simple/<exam_id>/cancel`
  - `POST /api/exams/simple/<exam_id>/undo-cancel`
  - `DELETE /api/exams/<exam_id>` (protected soft archive; not physical deletion)
  - `POST /api/exams/simple/<exam_id>/undo-delete` (restore an archive)

## Editing policy

| State | Teacher action |
|---|---|
| Draft, Changes Requested, Rejected | Full edit; may save as draft or submit for Principal review. |
| Submitted / Approved | Existing review and rescheduling behavior applies; an approved schedule move is returned for Principal review. |
| Published, future/current, no result activity | Owning Teacher may correct **date, start time, end time, room, and instructions only**. It stays published and retains the same exam record. |
| Published with a past date, started attendance/results, or a result workflow beyond `not_started` | Read-only for the Teacher; request Principal review. |
| Results Processing / Results Published / Completed | Read-only in the Teacher calendar management workflow. |

A published correction does not change the exam ID, title, subject, department, type, campus, class assignment, lifecycle status, academic approval status, result status, roster, or result rows. Attachments cannot be added or removed after publication. Assessment identity, assigned classes, and attachments require a separately authorized review; they are not silently rewritten by the schedule editor.

The UI reflects the API policy, but the API is authoritative. Teacher writes require a verified Bearer-token identity and exact exam ownership; `?portal=`, actor headers, cookies, or local storage do not grant authority. Published changes that violate the bounded policy return `409`; another Teacher's record returns `403`.

## Schedule validation and drag-and-drop

- Dragging uses the calendar's existing pointer-based engine and dedicated handle; the card remains an **unsaved preview** until the user confirms in `#examRescheduleModal`.
- The accessible card menu also provides **Move to Date…**. Mobile drag preserves ordinary vertical scrolling; the confirmation surface remains responsive.
- Weekends, invalid dates/times, same-date no-ops, and scheduling conflicts are rejected. Conflict checks cover overlapping assigned classes, subject/type, room, and Teacher. Server validation is required even when the browser's local check succeeds.
- A failed request restores the original card placement and keeps the stored schedule unchanged. Successful updates replace the existing calendar item in place; they never create a duplicate.
- Existing server-backed update Undo revalidates the original slot and refuses to overwrite a later change.
- `#examRescheduleModal` is reused, not recreated. `resetRescheduleBusyUI()` clears `disabled`, `aria-busy`, and the loading label on both open and close. Global `[aria-busy="true"]` styles set `pointer-events:none`, so leaving a stale busy flag after a successful save silently blocks all later Move to Date and drag confirmations in the same session. The published-management regression explicitly rechecks the Save button's hit target after an earlier successful reschedule.

## Cancellation and archival

### Cancel a published schedule

The owning Teacher may cancel a future/current published schedule only while `result_status` is `not_started` and no academic activity is recorded. Cancellation changes the schedule state rather than deleting the exam. The Student calendar query excludes `cancelled` records; the exam, roster/results rows, attachments, and audit history remain. Undo restores the previous state only if the record is still cancelled, academic activity has not started, and the original slot remains conflict-free.

### Archive an eligible record

The Teacher **Archive** action is available only for draft, returned, rejected, or already-cancelled records. The legacy `DELETE /api/exams/<id>` route now sets `status='deleted'` as a soft archive; it does not issue SQL `DELETE` statements against `exams` or `exam_student_results`. The exam identity, blank roster or recorded rows, attachments, and audit history remain attached. Records with marks, non-default attendance, feedback, correction history, result locks, or a result workflow beyond `not_started` cannot be archived by this workflow. Undo restores the previous status on the same database row.

Approved, submitted, and published records must be reviewed or cancelled rather than archived. Never implement Teacher-facing deletion by calling a path that physically deletes an exam or cascades its results.

## Student visibility and notifications

`GET /api/exams/student` derives visible schedules from the authenticated student's active class enrollments and the existing visible lifecycle statuses. A qualifying published schedule correction remains visible with its new stored date/time/room on the Student calendar's next successful load. Cancellation removes the record from that calendar query; restoring the cancellation makes it visible again if it is still published.

There is **no verified push or email delivery** in this workflow. Audit-log entries and a Student calendar refresh are not evidence that a notification was delivered. Do not show a “students notified” success claim unless a real delivery service is implemented and verified.

## Permanent constraints

1. Preserve exam identity, academic approval/result states, roster rows, results, attachments, and audit history during schedule correction, cancellation, archive, and Undo.
2. Keep post-publication Teacher edits limited to date/time/room/instructions under the eligibility checks above. Do not silently return a published exam to draft or resubmit it for approval.
3. Keep validation, ownership, status checks, data-activity checks, and conflict detection on the server. The interface is not an authorization boundary.
4. Treat Undo as a bounded, server-validated operation. Recheck the current record, actor, expiry, and conflicts before restoring.
5. Preserve Student read-only behavior and the shared calendar architecture; do not fork a separate Teacher calendar or create duplicate exam APIs/records.
6. Keep mobile/tablet panel behavior, keyboard access, touch targets, reduced-motion handling, and SPA navigation intact.

## Regression tests

Run from the repository root with Python 3.14:

```text
py -3.14 -m unittest tests.test_simplified_exams -v
py -3.14 tests/test_teacher_published_exam_management.py
py -3.14 tests/test_exam_drag_drop_reschedule.py
py -3.14 tests/test_teacher_exams_panel_regression.py --base http://127.0.0.1:3000
py -3.14 tests/test_teacher_api_authz_live.py
py -3.14 tests/probe_teacher_exam_drag_live.py
```

Run browser suites **sequentially**: the dev server limits `/api/auth/*` to 30 requests per minute per IP, so parallel viewport suites can produce HTTP 429 console noise that is infrastructure-only, not an application defect.

The API suite uses an isolated SQLite copy. The live browser/API tests use a temporary QA exam and clean it up by cancelling (when published) and soft-archiving it; they do not physically delete academic rows. The published-management test (24 checks) verifies the schedule-only editor, stable exam identity, Student visibility, explicit drag confirmation, persistent movement, preserved published status, the schedule-only editor across the 320–1920px viewport matrix, mobile Move to Date, mobile Cancel + Undo, reusable modal busy state, and zero unhandled browser errors.
