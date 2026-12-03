# Responsive implementation and verification

Date: 2026-12-03

Shared search controls, overlay ownership, and the teacher evaluation/report
editors were corrected. The source and API checks below pass. Rendered browser
and physical-device verification remain blocked; this is not a claim that every
page or the recurring native iOS status-bar problem has been visually verified.

## Problems and changes

| Finding | Implemented change |
| --- | --- |
| Search geometry was repeated in `ngis-search.css`, `ui-cleanup.css`, teacher CSS and an appended spec-lock block. Controls mixed 38px and 44px heights. | Consolidated the control rules in the shared search stylesheet, removed the duplicate cleanup implementation/spec block, and changed teacher controls to the shared 44px token. Retained global search dropdown/results styling. |
| The enhancer skipped existing teacher fields completely, missed bare SVG icons, and could treat a filter toolbar as one input. | Existing field shells inherit geometry while keeping page-owned handlers. Toolbars stay intact, existing search glyphs are adopted, duplicate glyphs are removed, and unrelated clear buttons are left in place. |
| Legacy modal code could unlock newer overlays. | `NGIS_MODAL_LOCK` now delegates to the same ownership manager as current modals and the sidebar. Final release restores the saved position and inline styles, including priorities. |
| Search could treat the results dropdown as a duplicate glyph; restored/recent queries did not always update clear visibility. | Restricted glyph detection, preserved dropdowns, and synchronized programmatic query changes without dispatching duplicate filtering requests. Regression cases reproduced both failures before correction. |
| Nested dialogs shared one focus-return target and resumed dialogs could lose scroll ownership. | Each dialog retains its own opener; closing a background dialog does not steal focus; visible retained dialogs reacquire ownership. Resizing an editor to desktop does not focus its former opener. |
| Three mobile tabs targeted missing files and several valid destinations did not select their own tab. | Teacher Schedule now opens teacher-timetable.html. Admin Classes/Grades open admin-classes.html/admin-grades.html. Corrected Teacher Roster/Schedule and Principal Classes/Students/Account tab selection. |
| Scroll cleanup accepted stale body classes as live overlays. | The watchdog checks rendered overlay elements. Stale panel/sidebar flags cannot prevent cleanup; visible dialogs are preserved. |
| Mobile editors were nested under page containers, the evaluation header scrolled with its form, the report action footer also scrolled, and Back/Close appeared together. | Added shared `NGIS_PANEL` lifecycle. Editors move to body through 1024px and return to their exact grid slot on desktop/close. Both pages now use sibling header/body/footer sections and responsive Back/Close controls. |
| Closing released state before the exit completed; repeated clicks could race panel changes. | Locks remain until the page finishes its close animation. Added close/busy guards, idempotent dialog adoption/release, resize handling and SPA teardown. |
| Mobile keyboards change the usable viewport. | Shared VisualViewport height/offset feed overlay CSS. Phone fields use 16px text, including tablet-width search controls through 1024px. Actual keyboard geometry still needs device testing. |
| Report-panel metadata displayed an internal student key. | Visible metadata uses class context. Internal keys remain in authorized API requests and database relationships. |
| Individual report uploads displayed timer-driven percentages and an unsupported encryption claim. | Show indeterminate pending work until the existing endpoint responds; show completion only after acceptance. |
| The shell cache version had not changed with the new behavior. | Advanced to `ngis-static-v2.2.1`; updated modal asset versions. Activation removes only earlier NGIS shell caches. Sessions and unrelated caches are preserved. |

Evaluation copy now uses Review Submission, Feedback, Final Score, Save Draft
and Publish Mark. Header status and late-penalty indicators use existing semantic
badges. Existing score/penalty calculations and endpoint contracts were retained.

## Files changed in this implementation

| Area | Files |
| --- | --- |
| Shared search | `assets/js/ngis-search.js`, `assets/js/global-search.js`, `assets/css/ngis-search.css`, `assets/css/ui-cleanup.css`, `assets/css/teacher-portal.css` |
| Shared overlay architecture | `assets/js/layout.js`, `assets/js/modal-system.js`, `assets/css/modal-foundation.css` |
| Editor adoption | `pages/teacher/teacher-submissions.html`, `pages/teacher/teacher-reports.html` |
| Cache | `service-worker.js` |
| Regression checks | `tests/test_search_shared.cjs`, `tests/test_responsive_shared.cjs`, `tests/test_responsive_source.py`, `tests/test_materials_shared.cjs`, `tests/test_portal_navigation.cjs`, `tests/portal-routing.test.py`, `tests/probe_global_shell_audit.py` |
| Permanent documentation | `AGENTS.md`, `docs/TEACHER-PORTAL-DESIGN-SYSTEM.md`, `docs/RESPONSIVE-ARCHITECTURE.md`, this report |

The workspace already contained changes to navigation, bottom-dock positioning,
teacher roster/student profile, lesson management and other files. They were
preserved. This file list distinguishes the additional work from that existing
work; the Git diff also contains those earlier changes.

## Source discovery and related navigation

The metadata/source gate inspected 130 HTML files: 52 Admin, 26 Principal,
16 Shared, 12 Student, 18 Teacher and 6 root pages. It found no conflicting
status-bar/theme metadata or failures in its shared safe-area source contracts.
This gate does not render the pages.

Additional files inspected include `ngis-router.js`, `global-search.js`,
`bottom-nav.css`, `mobile-shell.css`, `mobile-ux.css`, the teacher roster and
student profile, lesson management sources/tests, and the existing probe logs.
The roster/profile already contained SPA navigation, parent-module selection
and saved-list-state changes. Their end-to-end behavior was not re-certified
because the browser run could not start.

Detail candidates discovered include the Admin department detail, student and
teacher profile directories, Principal profile/directories, Shared lesson detail
and transcript viewer, Student profile, and Teacher profile/student profile.
They remain on the existing router. No second router was introduced.

## Actual checks

| Check | Result |
| --- | --- |
| `test_learning_materials_api.py` | 16 tests passed; temporary fixtures cover actual API/storage behavior |
| `test_search_shared.cjs` | 16 checks passed; actual enhancer executed in a DOM test harness |
| `test_responsive_shared.cjs` | 23 checks passed; actual lock/modal/panel code exercised without a browser |
| `test_materials_shared.cjs` | 16 checks passed; modal lifecycle and service-worker behavior |
| `test_responsive_source.py` | 5 tests passed; editor anatomy, navigation controls, progress and identity contracts |
| `test_portal_navigation.cjs` | 71 checks passed; real navigation objects, target existence, portal scopes and tab selection |
| `test_teacher_portal_standards.py` | 4 tests passed |
| `check_ux_copy.py` | 9 tests passed |
| `test_no_attendance_and_ui_standards.py` | 8 tests passed; retired-module and core API guards |
| `tools/check_statusbar.py` | Passed against all 130 HTML files; source verification only |
| JavaScript syntax | Shared changed scripts and 8 inline script blocks in the two editor pages parsed |
| `git diff --check` for implementation files | Passed |

Total: 168 passing application tests/checks in the nine counted suites, plus the metadata and
syntax gates. The portal-routing integration gate also passed; its old requirements for an unused root layout copy, consolidated Department navigation and retired Digital ID/dashboard markup were replaced with canonical route, scope, shared-engine and retained-file-removal checks. Some existing server tests emitted resource/deprecation warnings;
the test assertions passed.

## Browser and device limitations

The final combined command is now available:

```powershell
py -3.14 tools/verify_responsive.py
```

It was executed in this session. All 12 source/API/runner gate groups passed,
including the 168 application checks and 5 new tests ensuring incomplete or
failed verification can never be reported as passed: 173 counted checks in total.
The run then correctly stopped as BLOCKED because local connections are denied.
Current evidence is in `scratch/verification-20261203T143800Z-30168e/summary.json`
and its per-step logs. No rendered-page results were generated.

Additional verification files: `tools/verify_responsive.py`,
`tests/browser_support.py`, `tests/test_verification_runner.py`; the browser
probes now share executable selection and can save real failure screenshots.
The command can run in a normal terminal outside this restricted execution
session. It manages its own test server and records browser failures explicitly.
`--browser-executable` optionally selects an installed Chromium/Chrome/Edge.
No package installation or security-setting changes are performed automatically.

The global runtime audit discovered 115 eligible portal pages after its existing
standalone/demo exclusions. It was configured for widths 320, 375, 390, 430, 768,
1024, 1280, 1440 and 1920, with heights 844 and 560. It stopped at preflight:

`WinError 10013: An attempt was made to access a socket in a way forbidden by its access permissions.`

Follow-up browser attempts also failed: the default bundled browser was unavailable to the active runtime, and explicitly selected installed Edge/Chromium processes closed before rendering. No page rendered in these attempts.

Actual rendered pages tested in this run: **0**. The audit records a blocked
result and exits nonzero; it does not report passing layouts. Browser probes
were stopped after they could not proceed. No new before/after screenshots were
produced, and earlier screenshots were not presented as current evidence.

Still required: rendered checks for all pages and overlay workflows; roster
Back/Forward/filter restoration; real wheel/touch/trackpad scrolling; screenshot
comparisons; Safari/Android; native iPhone status-bar color; installed PWA
launch/resume/cache delivery; and actual mobile keyboard interactions. These
cannot be certified by source or Node tests. The expanded browser audit and
existing workflow probes remain available for that verification.

UI consistency and responsiveness scores are **unscored pending rendered
validation**. Assigning an out-of-100 score here would imply evidence this run
does not have.

Backend authentication, authorization, campus/department scope, internal keys,
academic workflows and approval endpoints were not weakened. No schema migration
or account deletion was performed. Full production workflow coverage is not
claimed by the selected API tests above.
