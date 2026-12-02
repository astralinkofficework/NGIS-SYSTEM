# Teacher Portal — Analysis Report (Pre-Implementation)

Generated: 2026-12-02 · Scope: Teacher Portal only · Prompt: TEACHER_PORTAL_MASTER_MVP_PROMPT.md

## 1. Page Inventory (Teacher Portal, pages/teacher/)

| Page | Route | Notes |
| --- | --- | --- |
| Dashboard | teacher.html | Hero, promo slideshow, subject grid, calendar, mobile view, quick actions, teaching schedule, recent tasks, Faculty ID modal |
| Student Roster | teacher-roster.html | Table + filters + export CSV + student modal |
| Assignments & Submissions | teacher-submissions.html | KPIs, queues, scoring drawer, CSV export |
| Academic Reports | teacher-reports.html | Individual + bulk upload wizard (bulk-reports-wizard.js) |
| Learning Materials | teacher-lessons.html | Materials table, filters, upload modal, CSV export |
| Examinations | teacher-exams.html | Exam calendar integration |
| Academic Calendar | teacher-calendar.html | Shared calendar engine |
| Incident Reports | teacher-incident-reports.html | incident-reports.js workspace + create modal with recipient verification |
| Services Hub | teacher-services.html | Service requests |
| Lost & Found | teacher-lost-found.html | Item reports |
| Schedule | teacher-timetable.html | Timetable view |
| Announcements | teacher-announcements.html | Redirect page |
| Notifications | teacher-notifications.html | Message center |
| Profile | teacher-profile.html / teacher-student-profile.html | Self profile / student detail |
| Redirect stubs | teacher-departments.html, teacher-documents.html, teacher-gradebook.html | 33-line shells |

## 2. Already Implemented (verified — do not redo)

- **Modal architecture (Module 5)**: `assets/css/modal-foundation.css` + `assets/js/modal-system.js` v2 (adopt/release, declarative open, preventScroll restore), committed previously. Incident popup reworked with context state machine, recipient verification (never bypassed), retry, Undo.
- **Incident backend**: `incident_reports_api.py` — `/api/incidents/context` resolves actor + assigned principal with campus matching and safe fallbacks; recipient verification errors surface a plain-language message with Retry.
- **Topbar blur (Module 4)**: `navbar.css` explicitly forces `backdrop-filter: none !important` on topbar surfaces. Remaining `backdrop-filter` uses are bottom-nav shells and modal backdrops (allowed while overlay open).
- **Terminology registry (Module 9)**: `assets/js/ngis-copy.js` exists as centralized UX copy registry; `error-messages.js` maps errors to plain language.
- **Shared search (Module 7)**: `ngis-search.css` + `ngis-search.js` + `global-search.js` exist.
- **Error/empty states (Module 2)**: `assets/components/error-state.js`, `empty-state.js`, `ngis-empty-state.js`.
- **Student ID retirement (Module 6, mostly done)**: roster uses opaque internal keys only ("school-facing Student IDs are retired"), bulk report wizard matches by normalized names.

## 3. Root Causes & Gaps Found (this pass)

| # | Gap | Root cause | Files |
| --- | --- | --- | --- |
| G1 | 12 teacher pages + all shared pages lack `<meta name="theme-color" content="#FFFFFF">` → iOS status-bar strip can go grey-green (Module 3) | Meta was added only to 6 teacher pages | pages/teacher/*.html (12), pages/shared/*.html (17) |
| G2 | Roster Actions column shows 3 icons (view, gradebook, mail) — Module 8 requires eye-only | Older action set never pruned | teacher-roster.html |
| G3 | Terminology violations in teacher pages: "Cohort" (table headers, KPI labels), "Institutional Email", "Cohort Enrolled", "Awaiting Evaluation", "Faculty members", "Class Cohort" | Pages predate the copy registry; dynamic strings still inline | teacher-roster/lessons/reports/submissions.html |
| G4 | Submissions CSV export still includes a **Student ID** column (Module 6 violation) | Export code missed in earlier scrub | teacher-submissions.html |
| G5 | Search placeholders expose "IDs": services "Search requests, rooms, IDs…", lost-found "Search items, tags, rooms, ref IDs…" | Legacy placeholders | teacher-services.html, teacher-lost-found.html |
| G6 | Dashboard hero hardcodes teacher name "Dr. Sarah Jenkins" + static greeting "Welcome back, Dr. Sarah!" (Module 1 §04: never hardcode; time-based greeting) | Static HERO_CONFIG; hero.js prefers config name and doesn't hydrate from `/api/auth/me` | teacher.html, hero.js |
| G7 | Roster CSV headers use "Cohort", "Institutional Email", "Standing Status" | Same as G3 | teacher-roster.html |
| G8 | Roster modal label "Enrolled Cohort" | Same as G3 | teacher-roster.html |

## 4. Risks & Mitigations

- Shared hero.js edit affects all portals → keep behavior identical when `/api/auth/me` is unavailable (fallback to existing defaults).
- CSV format change (removing Student ID column) → header + column removed together; no downstream consumer parses this demo export.
- Roster action removal → view behavior preserved via existing `openStudentModal`; no layout regression because buttons are siblings in one flex group.

## 5. Untested / Not In Scope This Pass

- Full Teacher Dashboard redesign (Module 1 full scope) — dashboard already implements stats, schedule, quick access, tasks; this pass fixes naming/greeting correctness only.
- Real-device iOS PWA testing — verified via code/static analysis only; flagged as untested in final report.
