# Shared upload feedback

## Global rollout — 2026-12-05

The latest user directive authorizes applying the centered responsive live popup
to every upload page across portals. `layout.js` now loads the shared live CSS
and request observer; `ngis-router.js` retains that observer across navigation.
The separate frontend demonstration stays isolated from production.

The preview provides seven scenarios, six-second normal uploads, an eleven-second
slow case, a 1.8-second success hold, unknown progress, partial failure, retry and
long filenames. `tools/build_upload_preview.py` produces a self-contained offline
artifact using the same renderer and shared icons/modal engine. No real file is
needed. Portal context selection is illustrative and never changes permissions.

Demo timing and simulated results never run in ordinary portal workflows.

Tests: `tests/test_upload_design_demo.cjs` and
`tests/test_upload_design_source.py`. The updated rendered probe is
`tests/probe_upload_feedback.py`; it requires an available authorized browser and
the local application URL. A blocked browser remains an unverified visual gate.

## Existing live implementation

The visible upload lifecycle is **Uploading → Success** or **Uploading → Error**.
Security checks and internal processing continue until the server confirms the
result. Matching, manual review, Principal approval and Undo keep their existing
business rules.

## Ownership

`assets/js/upload-feedback.js` observes actual `fetch` and XHR file requests.
`assets/css/upload-feedback.css` styles only its named components. `layout.js`
loads both across portal routes; the router keeps the script in the shared shell.
`NGIS_MODAL.adopt()` owns focus and background locking, including nested dialogs.
The observer returns the original response and rejection to existing handlers.

Multipart bodies with files use automatic feedback. Encoded student avatars,
registration photos and announcement covers also use it when saved. File selection,
image cropping, local previews, CSV imports
and old file-input placeholders are not automatically described as uploads.
Those workflows still need actual persistence before they can report success.

Asynchronous work must use an explicit owner:

```js
const feedback = NGIS_UPLOAD.begin({files: selectedFiles, onReturn: restoreForm});
NGIS_UPLOAD.ignore(formData);
// Send through the existing authorized endpoint and poll its existing status.
// Once the final server result confirms completion:
feedback.success();
// On failure:
feedback.error(serverMessage);
```

Use `progress(percent)` only for a measured value. At 100% transfer, feedback
becomes indeterminate until confirmed. HTTP 202 is acceptance, not completion;
explicit owners handle it. Never replay a mutation automatically. Error recovery
returns to the preserved form; uncertain writes require checking the saved record
before resending. Offer an explicit retry callback only when that workflow can
retry safely. Offer cancellation only when a real abort/cancel operation exists.

Concurrent uploads share one popup. Pending requests stay visible until all settle;
errors remain actionable. SPA teardown releases feedback ownership. Known file,
size, permission and conflict errors receive actionable copy; arbitrary exception
details never appear in the dialog.

## Presentation

White card, 400px maximum width, 16px viewport clearance, 24px horizontal padding,
16px radius, regular/medium typography, forest green upload/success and semantic
red error icons. Progress is 5px tall. Long filenames wrap. Controls are at least
44px tall. Animations respect reduced motion. Short feedback stays compact on
mobile; it does not inherit full-screen long-form dimensions.

The backend upload request is never delayed for animation. A confirmed success
briefly displays before automatically releasing feedback. Errors retain a
Return to Form action and preserve the original operation's inputs.

## Bulk academic reports

The existing progress ring, four-stage checklist, elapsed timer and Review
workspace are preserved. Internal extraction/validation/matching keeps running.
The shared popup remains Uploading
until status is `ready`, then the existing Review workspace opens. Duplicate
resolution, manual assignment, authorized student scope, final submission and
server-backed Undo are preserved. Status polling avoids overlapping requests;
repeated connection failures surface Error instead of spinning indefinitely.

Cancellation waits for a successful backend response before claiming cleanup.
Late status responses cannot open Review during cancellation. Returning after an
error preserves file selection. The announcement editor likewise preserves its
draft after a failed save instead of inventing a locally saved record.

## Preview and validation

`docs/ui-previews/upload-feedback.html` demonstrates all three states without
server writes. Its simulated delay exists only on that preview page.

- `node tests/test_upload_feedback.cjs`: real observer behavior with isolated
  request/DOM doubles; not a rendered layout test.
- `node tests/test_upload_rollout.cjs`: shared loader/router and consumer discovery.
- `node tests/test_bulk_upload_feedback.cjs`: async readiness, manual review,
  submission/retry, status failure and cancellation races.
- `node tests/test_news_upload_recovery.cjs`: failed cover saves preserve drafts.
- `tests/probe_upload_feedback.py`: actual browser dimensions, long filenames,
  cancellation, error recovery, success dismissal and screenshots at nine widths.
- `tools/verify_teacher_design.py`: bounded combined source/behavior/browser gate.

Do not overwrite an approved screenshot baseline automatically. No baseline can
be approved from an unexecuted browser run. Physical iOS/PWA and Android checks
are separate from automated Chromium verification.
