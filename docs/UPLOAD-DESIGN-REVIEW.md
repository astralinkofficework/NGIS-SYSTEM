# Upload design review — frontend demonstration

Date: 5 December 2026. The redesigned candidate is ready for design review.
Rendered browser approval remains pending; no actual uploads are required.

## What changed

- Replaced the old 900ms preview with seven complete scenarios: successful and
  failed single uploads, successful multiple uploads, partial failure, slow,
  unknown progress and retry recovery.
- Added a calmer design workspace, portal-context selector, static state tabs
  and a long-filename switch. Context selection is illustrative, not authorization.
- Built one responsive card renderer for both snapshots and modal demos. White
  400px card, forest green, outlined icons, a circular progress ring, 6px bar,
  filename/size/percentage, semantic result circles and a drawn success checkmark.
- Normal demos run for 6 seconds; slow runs for 11. State changes fade out and
  move upward before completely replacing the old content, then enter from below.
  Success holds for 1.8 seconds and closes automatically. Errors remain open with
  Cancel Upload and Try Again. Reduced-motion preferences are respected.
- Reused the shared icon registry and modal focus/scroll ownership. Cancellation,
  repeated starts and teardown remove scheduled work and overlay ownership.
- Built a self-contained HTML artifact with the same source renderer and shared
  dependencies inlined. It can be reviewed offline without external asset loads.

The candidate is loaded only by the development preview, not production portal
pages or layout/router scripts. The earlier live upload component is unchanged.
This deliberate temporary separation lets the user approve the candidate before
it replaces the existing presentation centrally.

## Verification

| Check | Result |
| --- | --- |
| Deterministic scenario/lifecycle checks | 28 passed |
| Source/isolation/asset checks | 5 passed |
| Candidate/controller JavaScript syntax | Passed |
| Patch whitespace validation | Passed |
| Protected backend/data files compared with start of this turn | 21 checked, 0 changed |
| Browser preflight | Blocked: driver timed out |
| Rendered pages tested | 0 |
| Desktop/mobile screenshots | Not produced |
| Physical iOS/PWA/Android | Not tested |

The 28 behavior checks execute the actual candidate in an isolated DOM/timer VM.
They cover timing, progress, all scenarios, success holding/closing, error
persistence, explicit retry, partial failures, long filenames, cancellation,
repeated starts, teardown, modal ownership and absence of network/storage hooks.
They are not computed-style or real browser tests.

A nine-width rendered probe is supplied at `tests/probe_upload_feedback.py` for
320, 375, 390, 430, 768, 1024, 1280, 1440 and 1920px. Browser preflight did not
complete here, so those dimensions and visual transitions are not certified.
The file viewer also could not open a review panel automatically; the standalone
artifact remains available directly. No security settings were changed.

No backend endpoints, database schemas, application file storage or real upload
business logic were changed in this turn. Tests do not call upload APIs or use
real File objects. Existing unrelated working-tree changes were preserved.

## Preview

- `docs/ui-previews/upload-feedback-standalone.html`: self-contained review artifact.
- `docs/ui-previews/upload-feedback.html`: maintainable source preview.

Use any Test button to run a demo. Inspect static states with Uploading / Success
/ Error. The portal selector shows reuse across contexts without changing real
roles or permissions. Standard demos last six seconds, then show the result;
errors require an explicit action. Retry runs another full demonstration.

## Future integration

The candidate accepts filename, file count, bytes, progress, state, result copy,
retry/cancel callbacks and completion callbacks through its card/open APIs. After
visual approval, migrate the existing lifecycle to this renderer and retire the
superseded presentation centrally. Production progress/results must come from real
operations; six/eleven-second simulation clocks never enter production handlers.

## Files created or updated in this turn

- `assets/js/upload-feedback-design.js`
- `assets/css/upload-feedback-design.css`
- `docs/ui-previews/upload-feedback.html`
- `docs/ui-previews/upload-preview.js`
- `docs/ui-previews/upload-preview.css`
- `docs/ui-previews/upload-feedback-standalone.html` (generated)
- `tools/build_upload_preview.py`
- `tests/test_upload_design_demo.cjs`
- `tests/test_upload_design_source.py`
- `tests/probe_upload_feedback.py`
- `docs/audit/upload-design-coverage.json`
- `docs/UPLOAD-FEEDBACK.md`
- `AGENTS.md`
- `docs/UPLOAD-DESIGN-REVIEW.md`

## Upload interface discovery

Automatic source discovery identified 30 upload-related files across the application. Counts below describe source occurrences, not independently certified production workflows. Local previews and legacy placeholders are included. Shared engines may serve Principal/Super Admin/Parent contexts without dedicated file inputs in their own directories; no new upload feature was added.

| Source | File inputs | Multipart construction | Local image reads | Encoded avatar |
| --- | ---: | ---: | ---: | ---: |
| `pages/admin/admin-assignments.html` | 1 | 0 | 0 | 0 |
| `pages/admin/admin-dashboard-content.html` | 1 | 0 | 0 | 0 |
| `pages/admin/admin-lessons.html` | 1 | 1 | 0 | 0 |
| `pages/admin/admin-lost-found.html` | 1 | 1 | 0 | 0 |
| `pages/admin/admin-news.html` | 1 | 0 | 1 | 0 |
| `pages/student/js/notebook-drive.js` | 0 | 1 | 0 | 0 |
| `pages/student/js/notebook-editor.js` | 0 | 2 | 0 | 0 |
| `pages/student/js/profile-v2.js` | 0 | 0 | 1 | 1 |
| `pages/student/js/student-lost-found.js` | 0 | 1 | 1 | 0 |
| `pages/student/js/workspace.js` | 1 | 0 | 0 | 0 |
| `pages/student/student-assignments.html` | 1 | 0 | 0 | 0 |
| `pages/student/student-lost-found.html` | 1 | 0 | 0 | 0 |
| `pages/student/student-notebook.html` | 4 | 0 | 0 | 0 |
| `pages/student/student-profile.html` | 1 | 0 | 0 | 0 |
| `pages/student/student-services.html` | 1 | 0 | 0 | 0 |
| `pages/teacher/js/teacher-lessons.js` | 0 | 1 | 0 | 0 |
| `pages/teacher/teacher-exams.html` | 1 | 0 | 0 | 0 |
| `pages/teacher/teacher-incident-reports.html` | 1 | 0 | 0 | 0 |
| `pages/teacher/teacher-lessons.html` | 2 | 0 | 0 | 0 |
| `pages/teacher/teacher-reports.html` | 5 | 1 | 0 | 0 |
| `pages/teacher/teacher-submissions.html` | 2 | 0 | 0 | 0 |
| `assets/js/admin-dashboard-cms.js` | 0 | 1 | 0 | 0 |
| `assets/js/app.js` | 2 | 0 | 1 | 0 |
| `assets/js/bulk-reports-wizard.js` | 0 | 2 | 0 | 0 |
| `assets/js/incident-reports.js` | 0 | 1 | 0 | 0 |
| `assets/js/ngis-profiles.js` | 1 | 1 | 0 | 0 |
| `assets/js/ngis-register.js` | 1 | 0 | 1 | 0 |
| `assets/js/ngis-users.js` | 1 | 0 | 0 | 0 |
| `assets/js/school-information.js` | 0 | 3 | 0 | 0 |
| `assets/js/teacher-exams-calendar.js` | 0 | 2 | 0 | 0 |
