# NGIS navigation implementation report

Date: 2026-11-26 (Asia/Phnom Penh)

## Changes

- The shared router now prepares destination CSS and scripts before committing the URL, content and title. Prepared styles remain inactive while the previous page is visible, retain their destination order and are discarded when a navigation is canceled.
- Layout-owned styles stay mounted. The shared cleanup and interaction layers keep their intended position in the cascade. The full destination main element is imported with its accessibility and data attributes. Wrappers containing that main are excluded from the detached-content pass.
- Page scripts run in blocking/deferred order, followed by the existing ready callbacks. A script that throws executes once. The router preserves shared script exports that occur after a regular-expression literal and initializes the Student Calendar permission component in the destination context.
- The router exposes before-navigation, page-ready and page-destroy events and a cleanup registration hook. Older navigation requests are aborted, duplicate pending requests are ignored, and a failed preparation keeps the current page available with a Retry link. The top progress bar appears only after a slow request passes its display threshold.
- Four stale Teacher alert links now open the existing Submissions or Gradebook pages. The Parent-message alert shows that replies are unavailable because a Teacher Messages route is absent. The shared department card's initial URL now points to the Student Notebook, matching its Student destination after hydration.

## Root causes reproduced

| Symptom | Cause | Verification |
|---|---|---|
| The same page looked different after an internal link | Destination inline styles were staged with the same ownership marker as outgoing styles and deleted by teardown. A filename list also skipped destination stylesheets that had never loaded. | Before the fix, a fixture's direct heading was green at 27 px. Link navigation produced two black headings at 32 px. After the fix it retained one green heading at 27 px. |
| Duplicate or partial content | A detached-content pass copied a wrapper containing a main already mounted in the persistent shell. The previous mount also lost destination main attributes. | Fixture now contains a single main with its destination accessibility label while retaining the same sidebar node. |
| Inconsistent initialization | History and teardown ran before destination scripts were available. Protection was skipped for Calendar, and the script export scanner misread quotes inside regular-expression literals in the lesson dependency. | The Student Calendar and Shared Lessons both navigated successfully on retest. The lesson bookmark store was available immediately without a browser error in the fixture. |

## Coverage

- **130 HTML files discovered** across the Flask app's page folders and root. The Flask test client returned HTTP 200 for all 130 direct file URLs.
- **129 direct page responses recorded** in the initial 390 px Chromium sweep. A focused retest completed the Admin News timeout, bringing direct browser response coverage to **130**.
- **103 dynamic attempts** in the initial sweep. **102** succeeded and matched title, portal role, main count and sidebar identity. The remaining attempt hit the Admin Users redirect shim. The focused checks added successful Student-scoped Shared Departments, Lessons and Exams navigation and verified Calendar and Admin News after the fixes. Results are shell-level, with API fixtures and restricted external assets.
- The browser fixture verified styles, dependent script initialization, click handlers after Back and Forward, stale-request cancellation, failure recovery and responsive styles at **320, 375, 390, 430, 768, 1024, 1280, 1440 and 1920 px**.
- The initial 390 px sweep saw no missing hamburger in the measured portal shells. It recorded 170 px of overflow in the standalone audit HTML artifact. The sweep did not open and close every drawer or test every interactive control.
- In one intercepted Chromium fixture run, click-to-destination-title was **1,071 ms before** and **84 ms after**. These are single-run fixture measurements. They include Playwright click scheduling and do not represent production latency.

## Verification limits

- The broad browser sweep used mocked API responses and limited external assets. Its recorded Chart.js and CMS errors need retesting with the actual CDN and representative application data. The role-selected Admin Users redirect, full accessibility checks, physical-device behavior, nine-width parity for each actual page, authenticated data mutations and every form, upload and modal remain unverified.
- Public pages and redirect shims still use document navigation when they cannot reuse the mounted portal. Cross-portal transitions continue to preserve the existing authorization boundary. The standalone Next.js timetable app was outside this shared-router implementation.
- Navigation and responsive fixture assertions passed. App-wide 1–100 ratings for navigation, responsiveness, functionality, UI/UX, performance and production readiness are withheld because the coverage does not support those scores.

## Files

| File | Purpose |
|---|---|
| [assets/js/ngis-router.js](assets/js/ngis-router.js) | Resource preparation, content mounting, lifecycle, history and recovery |
| [assets/js/layout.js](assets/js/layout.js) | Marks shared CSS ownership and updates the router asset version |
| [pages/teacher/teacher-notifications.html](pages/teacher/teacher-notifications.html) | Routes alert actions to existing workspaces |
| [pages/shared/department.html](pages/shared/department.html) | Corrects the Student card destination before initialization |
| [tests/test_navigation_lifecycle_browser.cjs](tests/test_navigation_lifecycle_browser.cjs) | Chromium regression fixture |
| [NGIS-NAVIGATION-COVERAGE.json](NGIS-NAVIGATION-COVERAGE.json) | Per-page initial smoke measurements |
| [NGIS-NAVIGATION-RETEST.json](NGIS-NAVIGATION-RETEST.json) | Focused reruns and final lesson dependency check |
