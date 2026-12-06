# Live navigation and roster verification - December 6, 2026

Status: the focused functional checks passed. Complete application verification
remains **incomplete**, because external stylesheets and fonts are blocked in
this environment. This report supersedes the earlier localhost connection
blocker in the navigation investigation and follow-up reports.

## Steps completed

1. **Connection:** the existing application at `http://127.0.0.1:3000` responds
   successfully to its health endpoint and live read-only API requests. The
   existing development server was not stopped.
2. **Shared navigation:** checked the real Teacher roster, Student dashboard,
   Admin dashboard and Principal dashboard at six viewport sizes: 320x700,
   390x844, 768x1024, 1024x768, 844x390 and 1025x844. Checks cover the approved
   dock dimensions, item/icon geometry, horizontal clearance, overflow,
   content clearance, responsive visibility and topbar filters. The real lesson
   upload dialog also hides the dock and restores it on close; nothing was
   uploaded or saved.
3. **Roster data:** the live Teacher API successfully returns an empty current
   scope. Its active year is **2026-2027**. Earlier read-only database inspection
   found all 220 enrollments and 142 teacher assignments in **2025-2026**.
   Historical enrollments were not moved to manufacture a populated roster.
   Removed the misleading hardcoded 2024-2025 heading. The API now supplies the
   current year, and a missing or ambiguous active year returns a configuration
   error for Teachers while preserving administrator directory access.
4. **Recovery:** live fault injection exposed an additional mobile defect: the
   Retry action was inside a horizontally scrolling table and could sit offscreen.
   Recovery now occupies a shared state panel outside the scroller. Teacher
   workspace/table components explicitly own their column orientation, so this
   essential structure does not depend on an external utility stylesheet.
   Physically clicked Retry after server errors, forbidden access, unavailable
   year configuration, network failure and malformed responses. Loading and
   failures display unavailable statistics instead of misleading zero counts.

## Actual results

| Executed check | Result |
| --- | --- |
| Live route/navigation/popup/roster probe | 32 cases, 219 assertions; zero functional failures; overall partial due external dependencies |
| Isolated real Flask/SQLite Main Class and roster API tests | 30 passed |
| Roster controller loading and recovery checks | 39 passed |
| Shared navigation lifecycle/source checks | 86 passed |
| Verification integrity checks | 15 passed |
| Portal navigation checks | 71 passed |
| Responsive/modal lifecycle checks | 23 passed |
| Shared modal/cache checks | 16 passed |
| Upload feedback checks | 30 passed |
| Teacher design source checks | 8 passed |
| Responsive source checks | 5 passed |
| Changed-file whitespace check | Passed with submodules excluded; existing submodule work-tree error prevents the unqualified command |
| Full 112-page application gate | Incomplete; stopped at the first dependency-blocked route rather than certifying a partial run |

The earlier rendered component/style matrix passed 1,398 cases against local
styles from 112 shell pages. Those fixtures are separate evidence; they do not
certify all live page workflows or external resource delivery.

## Root causes and remaining issues

The original oversized navigation regression came from commit `e32e1da`: a
measured dock height was published back into the CSS variable sizing that same
dock. The approved fixed component bounds replace this feedback loop. A separate
global reduced-motion reset introduced in `92dcbbec` removed transform-based
horizontal centering; structural left/right anchoring now survives that reset.
Retained closed modal markup no longer suppresses the dock after modal release.
See the earlier investigation for attribution and evidence limits.

This environment denies requests to `cdn.tailwindcss.com`,
`fonts.googleapis.com` and `unpkg.com/@phosphor-icons/web`. Teacher routes also
report `tailwind is not defined` when the blocked script cannot initialize.
The successful focused checks do **not** mean the remaining utility styling,
fonts or every page's visual layout loaded correctly. No incompatible Tailwind
upgrade was substituted for the existing version. Complete cold-load/SPA page
verification must be rerun where these dependencies load, or after a separately
verified local asset build is available. Physical iOS/Android/PWA behavior has
not been tested; previous safe-area checks use a simulated inset.

The genuine empty current-year roster still needs the school's correct
current-year enrollment/assignment configuration. No student, enrollment,
transcript or uploaded-file records were edited by these checks.

## Changed files in this step

- `server.py`: authorized roster academic-year metadata and configuration errors.
- `pages/teacher/teacher-roster.html`: real year context and reachable state/retry panel.
- `assets/css/teacher-portal.css`: component-owned essential column structure.
- `assets/css/compact-tables.css`: shared table state layout and hidden-region behavior.
- `service-worker.js`, `tests/test_materials_shared.cjs`: public shell cache
  `ngis-static-v2.3.6`; private responses and uploads remain excluded.
- `tests/test_student_main_class.py`, `tests/test_roster_loading.cjs`,
  `tests/test_teacher_design_source.py`, `tests/probe_live_navigation_steps.py`:
  data-state, API and live browser regression coverage.
- `tests/probe_mobile_navigation.py`, `tools/verify_mobile_navigation.cjs`,
  `tests/test_mobile_navigation_runner.cjs`: dependency failures cannot become
  a complete pass; full-site checks stop on the first blocked route.
- `AGENTS.md` and navigation reports: mandatory recovery/context rules and
  current verification limits.

## Evidence and reproduction

Current live evidence: `scratch/live-navigation-steps-complete/results.json`.
Actual screenshots: `scratch/live-navigation-steps-complete/roster-state.png`
and `lesson-popup-restored.png`. They show this environment's degraded external
asset delivery, not a fully styled visual sign-off.

Full-gate evidence: `scratch/mobile-navigation-verification/summary.json`,
run `70448a25-ccd7-4359-a7a6-92181c6a7ab5` (status incomplete).

```powershell
$env:NGIS_QA_BROWSER='C:\Program Files\Google\Chrome\Application\chrome.exe'
$env:NGIS_QA_PYTHON='C:\Users\oudom\AppData\Local\Programs\Python\Python314\python.exe'
$env:PYTHONPATH='.'
& $env:NGIS_QA_PYTHON -m unittest discover -s tests -p test_student_main_class.py
& $env:NGIS_QA_PYTHON tests/probe_live_navigation_steps.py --output scratch/live-navigation-steps-complete
node tools/verify_mobile_navigation.cjs
```
