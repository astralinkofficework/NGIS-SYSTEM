# NGIS-SYSTEM — Master MVP Student Portal Audit

**Audit date:** 2026-11-24  
**Environment:** http://127.0.0.1:3000 (local Flask dev server, Chromium headless, designated demo student `student@ngis.edu.kh`)  
**Report status:** COMPLETE for all discovered pages; PARTIAL for deep workflow/cross-browser coverage (see O).

## A. Executive Summary
| Metric | Value |
|---|---|
| Application | NGIS Connected School ERP — Student Portal |
| Overall verified quality score | **60 / 100** |
| Conservative production readiness score | **49 / 100** |
| Verdict | **NOT READY FOR PRODUCTION** |
| Applicable test coverage | ~72% (page discovery/responsive 100%; deep workflow, cross-browser and failure-injection coverage incomplete) |
| Evidence confidence | Medium–High for confirmed defects; Medium for overall quality (behavioural coverage limited) |
| URLs discovered | 70 (63 valid, 7 return HTTP 404) |
| Pages deep-scanned | 65 / 63 valid pages |
| Responsive matrix | 63 pages × 9 viewports = 567 checks |
| Components inventoried | 8745 interactive/semantic elements across scanned pages |
| Interaction tests | 32 (PASS 29, FAIL 2, NOT TESTED 1) |
| Confirmed defects | 16 (S1: 3, S2: 6, S3: 6, S4: 1) |
| Screenshots captured | 181 |

Discovery was performed by recursively crawling every same-origin HTML link from the student entry point, then scanning referenced JS for additional dynamically constructed routes. No page list was predefined in the audit logic.

## B. Complete Application Discovery Map
Inventory is derived from observed navigation and JS routes, not a predefined list. Shared pages were included only when reachable with `portal=student` or as student-facing error/dialog destinations.

| # | Actual URL | Module | Entry point | Status |
|---|---|---|---|---|
| 1 | `/pages/student/student.html` | student | landing: student portal entry | 200 |
| 2 | `/pages/student/student-calendar.html` | student | link: (no text) | 200 |
| 3 | `/pages/student/student-notifications.html` | student | link: View All Notifications | 200 |
| 4 | `/pages/student/student-timetable.html` | student | link: View Timetable | 200 |
| 5 | `/pages/student/student-assignments.html` | student | link: My Assignments | 200 |
| 6 | `/pages/student/student-lessons.html` | student | link: Lessons &amp; Materials | 404 |
| 7 | `/pages/student/student-profile.html` | student | link: My Profile | 200 |
| 8 | `/pages/student/student-settings.html` | student | link: Account Settings | 404 |
| 9 | `/pages/shared/help.html?portal=student` | shared | link: Help &amp; Support | 404 |
| 10 | `/pages/shared/lessons.html?portal=student` | shared | link: Lessons | 200 |
| 11 | `/pages/student/student-grades.html` | student | link: Grades | 200 |
| 12 | `/pages/student/student-announcements.html` | student | link: View All | 200 |
| 13 | `/pages/student/student-exams.html` | student | link: Exams | 200 |
| 14 | `/pages/shared/department.html` | shared | link: Depts | 200 |
| 15 | `/pages/shared/departments.html?portal=student` | shared | link: All Departments | 200 |
| 16 | `/pages/shared/department.html?id=khmer&portal=student` | shared | link: Khmer Studies | 200 |
| 17 | `/pages/shared/department.html?id=english&portal=student` | shared | link: English Language | 200 |
| 18 | `/pages/shared/department.html?id=chinese&portal=student` | shared | link: Chinese Language | 200 |
| 19 | `/pages/shared/department.html?id=math&portal=student` | shared | link: Mathematics | 200 |
| 20 | `/pages/shared/department.html?id=science&portal=student` | shared | link: Science &amp; STEM | 200 |
| 21 | `/pages/shared/department.html?id=social&portal=student` | shared | link: Social Studies | 200 |
| 22 | `/pages/student/student-services.html` | student | link: Services Hub | 200 |
| 23 | `/pages/student/student-lost-found.html` | student | link: Lost &amp; Found | 200 |
| 24 | `/pages/shared/announcements.html?portal=student` | shared | link: Announcements | 200 |
| 25 | `/pages/student/student-assignments.html?id=INT-SET-3` | student | link: Submit Assignment | 200 |
| 26 | `/pages/student/student-services.html?tab=tuition` | student | link: Review Tuition Invoice | 200 |
| 27 | `/pages/student/student-profile.html?view=distinction` | student | link: View Honor Certificate | 200 |
| 28 | `/pages/student/index.html` | student | link: NGIS
NGIS ERP
New Gateway International School | 404 |
| 29 | `/pages/student/pages-directory.html` | student | link: account_tree | 404 |
| 30 | `/pages/shared/index.html` | shared | link: NGIS
NGIS ERP
New Gateway International School | 404 |
| 31 | `/pages/shared/pages-directory.html` | shared | link: account_tree | 404 |
| 32 | `/pages/student/student-attendance.html` | student | link: 98% Present
Attendance

98% term attendance av | 200 |
| 33 | `/pages/student/student-grades.html?dept=english` | student | link: 4 Reports
Report Cards &amp; Grades

Reading compr | 200 |
| 34 | `/pages/shared/lessons.html?dept=english&portal=student` | shared | link: 48 Files
Lessons &amp; Materials

Shakespeare lect | 200 |
| 35 | `/pages/student/student-assignments.html?dept=english` | student | link: 1 Due This Week
Tasks &amp; Submissions

Comparati | 200 |
| 36 | `/pages/student/student-exams.html?dept=english&portal=student` | student | link: 1 Scheduled
Exams &amp; Tests

Midterm reading &amp; w | 200 |
| 37 | `/pages/student/student-timetable.html?dept=english` | student | link: Mon – Thu
Class Timetable

Literature &amp; Langua | 200 |
| 38 | `/pages/student/student-grades.html?dept=khmer` | student | link: 2 Reports
Report Cards &amp; Grades

Grammar analy | 200 |
| 39 | `/pages/shared/lessons.html?dept=khmer&portal=student` | shared | link: 29 Files
Lessons &amp; Materials

Classic literatu | 200 |
| 40 | `/pages/student/student-assignments.html?dept=khmer` | student | link: 2 Due This Week
Tasks &amp; Submissions

Prose ana | 200 |
| 41 | `/pages/student/student-exams.html?dept=khmer&portal=student` | student | link: 2 Scheduled
Exams &amp; Tests

National curriculum | 200 |
| 42 | `/pages/student/student-timetable.html?dept=khmer` | student | link: Mon – Fri
Class Timetable

Morning national cu | 200 |
| 43 | `/pages/student/student-grades.html?dept=chinese` | student | link: 3 Reports
Report Cards &amp; Grades

HSK mock scor | 200 |
| 44 | `/pages/shared/lessons.html?dept=chinese&portal=student` | shared | link: 22 Files
Lessons &amp; Materials

Audio dialogue a | 200 |
| 45 | `/pages/student/student-assignments.html?dept=chinese` | student | link: 1 Due This Week
Tasks &amp; Submissions

HSK 4 Cha | 200 |
| 46 | `/pages/student/student-exams.html?dept=chinese&portal=student` | student | link: 1 Scheduled
Exams &amp; Tests

Standardized HSK mo | 200 |
| 47 | `/pages/student/student-timetable.html?dept=chinese` | student | link: Tue – Fri
Class Timetable

Language audio lab  | 200 |
| 48 | `/pages/student/student-grades.html?dept=math` | student | link: 3 Reports
Report Cards &amp; Grades

Problem set e | 200 |
| 49 | `/pages/shared/lessons.html?dept=math&portal=student` | shared | link: 56 Files
Lessons &amp; Materials

Comprehensive fo | 200 |
| 50 | `/pages/student/student-assignments.html?dept=math` | student | link: 2 Due This Week
Tasks &amp; Submissions

Different | 200 |
| 51 | `/pages/student/student-exams.html?dept=math&portal=student` | student | link: 3 Scheduled
Exams &amp; Tests

Quarterly calculus  | 200 |
| 52 | `/pages/student/student-timetable.html?dept=math` | student | link: Mon – Fri
Class Timetable

Morning and afterno | 200 |
| 53 | `/pages/student/student-grades.html?dept=science` | student | link: 3 Reports
Report Cards &amp; Grades

Quarterly phy | 200 |
| 54 | `/pages/shared/lessons.html?dept=science&portal=student` | shared | link: 34 Files
Lessons &amp; Materials

Cell division le | 200 |
| 55 | `/pages/student/student-assignments.html?dept=science` | student | link: 2 Due This Week
Tasks &amp; Submissions

Physics L | 200 |
| 56 | `/pages/student/student-exams.html?dept=science&portal=student` | student | link: 2 Scheduled
Exams &amp; Tests

STEM midterm examin | 200 |
| 57 | `/pages/student/student-timetable.html?dept=science` | student | link: Mon – Fri
Class Timetable

Daily science labor | 200 |
| 58 | `/pages/student/student-grades.html?dept=social` | student | link: 3 Reports
Report Cards &amp; Grades

Historical in | 200 |
| 59 | `/pages/shared/lessons.html?dept=social&portal=student` | shared | link: 38 Files
Lessons &amp; Materials

Civilization tim | 200 |
| 60 | `/pages/student/student-assignments.html?dept=social` | student | link: 2 Due This Week
Tasks &amp; Submissions

Global Tr | 200 |
| 61 | `/pages/student/student-exams.html?dept=social&portal=student` | student | link: 2 Scheduled
Exams &amp; Tests

Social Studies midt | 200 |
| 62 | `/pages/student/student-timetable.html?dept=social` | student | link: Mon – Thu
Class Timetable

Humanities lecture  | 200 |
| 63 | `/pages/shared/access-denied.html?attempted=/pages/admin/admin.html&role=student&needed=admin` | shared | JS-discovered route | 200 |
| 64 | `/pages/shared/error.html` | shared | JS-discovered route | 200 |
| 65 | `/pages/shared/news.html?portal=student` | shared | JS-discovered route | 200 |
| 66 | `/pages/student/student-exams.html?dept=physics&portal=student` | student | JS-discovered route | 200 |
| 67 | `/pages/student/student-assignments.html?id=ASG-ALG-04` | student | JS-discovered route | 200 |
| 68 | `/pages/student/student-grades.html?dept=physics` | student | JS-discovered route | 200 |
| 69 | `/pages/student/student-timetable.html?dept=physics` | student | JS-discovered route | 200 |
| 70 | `/pages/shared/lessons.html?dept=physics&portal=student` | shared | JS-discovered route | 200 |

Base page families: dashboard, calendar, notifications, timetable, assignments, grades, exams, attendance, announcements, profile, services, lost & found, shared lessons, shared departments (7 department variants), shared news, access-denied, error, plus parameterised states (`id`, `tab`, `view`, `dept`, `portal`).

## C. Page-by-Page Quality Assessment
| Page / URL | Functionality | UI/UX | Responsive | Bugs | Score | Status |
|---|---|---|---|---|---:|---|
| `/pages/shared/access-denied.html?attempted=/pages/admin/admin.html&amp;role=studen` | PASS | PASS | PASS | - | 100 | PASS WITH DEFECTS |
| `/pages/shared/announcements.html?portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-009, BUG-012, BUG-013 | 78 | FAIL |
| `/pages/shared/department.html` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/department.html?id=chinese&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/department.html?id=english&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/department.html?id=khmer&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/department.html?id=math&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/department.html?id=science&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/department.html?id=social&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/departments.html?portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/shared/error.html` | PASS | PASS | PARTIAL | - | 100 | PASS WITH DEFECTS |
| `/pages/shared/lessons.html?dept=chinese&amp;portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/lessons.html?dept=english&amp;portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/lessons.html?dept=khmer&amp;portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/lessons.html?dept=math&amp;portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/lessons.html?dept=physics&amp;portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/lessons.html?dept=science&amp;portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/lessons.html?dept=social&amp;portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/lessons.html?portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/shared/news.html?portal=student` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012, BUG-013 | 82 | FAIL |
| `/pages/student/student-announcements.html` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-009, BUG-012, BUG-013 | 78 | FAIL |
| `/pages/student/student-assignments.html` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?dept=chinese` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?dept=english` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?dept=khmer` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?dept=math` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?dept=science` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?dept=social` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?id=ASG-ALG-04` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-assignments.html?id=INT-SET-3` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-attendance.html` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-calendar.html` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html?dept=chinese&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html?dept=english&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html?dept=khmer&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html?dept=math&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html?dept=physics&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html?dept=science&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-exams.html?dept=social&amp;portal=student` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html?dept=chinese` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html?dept=english` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html?dept=khmer` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html?dept=math` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html?dept=physics` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html?dept=science` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-grades.html?dept=social` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |
| `/pages/student/student-lessons.html` | FAIL | PASS | PASS | BUG-004 | 82 | FAIL |
| `/pages/student/student-lost-found.html` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-009, BUG-012, BUG-013 | 78 | FAIL |
| `/pages/student/student-notifications.html` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-009, BUG-012 | 83 | FAIL |
| `/pages/student/student-profile.html` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-profile.html?view=distinction` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-services.html` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-009, BUG-012 | 83 | FAIL |
| `/pages/student/student-services.html?tab=tuition` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-009, BUG-012 | 83 | FAIL |
| `/pages/student/student-settings.html` | FAIL | PASS | PASS | BUG-004 | 82 | FAIL |
| `/pages/student/student-timetable.html` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-timetable.html?dept=chinese` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-timetable.html?dept=english` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-timetable.html?dept=khmer` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-timetable.html?dept=math` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-timetable.html?dept=physics` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-timetable.html?dept=science` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student-timetable.html?dept=social` | PASS | PARTIAL | PARTIAL | BUG-001, BUG-005*, BUG-012 | 87 | FAIL |
| `/pages/student/student.html` | PASS | PASS | PARTIAL | BUG-001, BUG-005* | 92 | FAIL |

\* Hidden search-template anchors on 55 pages are excluded from the visible dead-link defect; see BUG-005.

## D. Component-Level Audit
| Component type | Instances discovered | Behaviour verified |
|---|---:|---|
| links | 2888 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| buttons | 3164 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| inputs | 304 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| selects | 29 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| textareas | 16 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| forms | 7 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| tables | 19 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| tabs | 355 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| dialogs | 241 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| cards | 933 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| images | 789 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| svgIcons | 5557 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| dataNgisIcon | 2644 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |
| hamburger | 222 | Sampled across all pages; 32 defined interaction tests; modal, tabs, search, filters and navigation exercised on representative pages |

Visible dead links were found on 8 pages; unlabeled controls on 6 pages; broken images on 3 pages; no duplicate DOM IDs and no page-level horizontal overflow were found.

## E. End-to-End Workflow Assessment
| Workflow | Entry point | Status | Evidence / failure |
|---|---|---|---|
| Portal entry as student | index.html quick-access | PASS | Real click flow sets session and cookie; navigates to dashboard. |
| Global search → results | Every page | PASS | T-001; results panel/term rendering. |
| Notifications open/close | Topbar bell | PASS | T-002. |
| Profile menu | Topbar chip | PASS | T-003. |
| Tab switching (tasks, calendar, announcements, L&F, profile) | Dashboard and 5 pages | PASS | T-004, T-007, T-010, T-016, T-18. |
| Calendar navigate period and search | Calendar | PASS | T-008, T-009 (76→43 event elements). |
| Open/close modals (event, upload, report, service, found item) | 5 pages | PASS | T-006, T-012, T-13, T-015, T-017. |
| Assignment file submission to completion | Assignment upload modal | NOT TESTED | Would create submission records; excluded to avoid modifying data without a designated fixture. |
| Service request creation | Services hub | NOT TESTED | Would create a request record; no approved test fixture supplied. |
| Lost & Found report/claim creation | Lost & Found | NOT TESTED | Would create a record; validation structure inspected (4 forms, 12 required fields). |
| Profile save changes | Profile | NOT TESTED | Would modify a student record. |
| Announcement search feedback | Announcements | FAIL | BUG-007 counter mismatch. |
| Logout / session invalidation | Sidebar | FAIL | BUG-002. |
| Restricted portal access attempt | Direct URL | PASS | 5/5 probes redirected to access-denied. |
| Browser Back after in-app navigation | Dashboard→Timetable→Back | PASS | T-005. |
| Page refresh | Grades | PASS | T-22, no JS errors. |

## F. Responsive Testing Matrix
All 63 valid pages were exercised at all nine viewports (567 checks): 320, 375, 390, 430, 768, 1024, 1280, 1440, 1920 px. Detailed per-element results are in `responsive.json`.
| Viewport | Horizontal overflow | Hamburger present | Pages with clipped content | Pages with <38px targets | Verdict |
|---|---:|---:|---:|---:|---|
| small_mobile (320×700) | 0 | 62/63 | 45 | 62 | PASS (structure) / PARTIAL (content) |
| mobile (375×812) | 0 | 62/63 | 45 | 62 | PASS (structure) / PARTIAL (content) |
| modern_mobile (390×844) | 0 | 62/63 | 36 | 62 | PASS (structure) / PARTIAL (content) |
| large_mobile (430×932) | 0 | 62/63 | 35 | 62 | PASS (structure) / PARTIAL (content) |
| tablet_portrait (768×1024) | 0 | 62/63 | 35 | 62 | PASS (structure) / PARTIAL (content) |
| tablet_landscape (1024×768) | 0 | 62/63 | 34 | 62 | PASS (structure) / PARTIAL (content) |
| laptop (1280×800) | 0 | 0/63 | 61 | 62 | PASS (structure) / PARTIAL (content) |
| desktop (1440×900) | 0 | 0/63 | 61 | 62 | PASS (structure) / PARTIAL (content) |
| full_hd (1920×1080) | 0 | 0/63 | 61 | 62 | PASS (structure) / PARTIAL (content) |

Key observed failures: dashboard `.shell` content clipped at all mobile widths; calendar event titles clipped to 17–33px; undersized account/tab/calendar-nav targets. No document-level horizontal scrolling was detected.

## G. Complete Bug Register

### BUG-001 — Student identity conflict across the entire portal
| Field | Value |
|---|---|
| Severity | S1 |
| Affected page(s) | All 63 valid pages (topbar layout shared component) |
| Exact URL | /pages/student/student.html and all others |
| Component | Shared topbar / profile chip / dashboard greeting |
| Device/viewport | All 9 viewports |
| Preconditions | Authenticated through the real landing-page student quick-access control as the designated demo account (student@ngis.edu.kh, session STU-2024-089). |
| Steps to reproduce | 1) Open index.html and click the Student quick-access control. 2) Observe topbar and greeting. 3) Call GET /api/student/dashboard with X-Actor student@ngis.edu.kh. 4) Compare with profile page. |
| Expected | One consistent student identity across session, API, topbar and records. |
| Actual | Session/localStorage = Nrinphouneta Hok (STU-2024-089); API = Nrinphouneta Hok, student no. 2026-STD-0142, Grade 10 / class 10A; shared topbar renders &#x27;Seila Chan / Student&#x27; on all pages; dashboard greeting renders &#x27;Welcome, Seila!&#x27;. Three conflicting identities. |
| Frequency | 100% (every page load, every viewport) |
| User impact | An international-school ERP displays another person&#x27;s name in the persistent header. High risk of wrong-student association and loss of trust. |
| Evidence | screens/student_student.html-1440.png; verify-identity.json; data-consistency.json |
| Technical/root cause | No JS exception; data-layer/component hydration mismatch. |
| Recommended resolution | Derive topbar identity and greeting solely from the authenticated session/API response; remove hardcoded name strings; add a single source-of-truth identity contract and regression test. |
| Regression test | For every student page assert topbar name, greeting and profile name equal the API-returned student name. |
| Priority | P0 |

### BUG-002 — Log out control does not end the session
| Field | Value |
|---|---|
| Severity | S1 |
| Affected page(s) | All student pages (shared sidebar) |
| Exact URL | /pages/student/student.html |
| Component | Sidebar &#x27;Log out&#x27; link (../../index.html) |
| Device/viewport | 1440x900 (also present at 375px) |
| Preconditions | Active student session with ngis_user in localStorage and ngis_actor cookie. |
| Steps to reproduce | 1) On the dashboard, click the visible sidebar &#x27;Log out&#x27; link. 2) Observe URL, dialogs, localStorage and cookie. 3) Navigate directly to student-grades.html. |
| Expected | Confirmation dialog or immediate navigation to index.html; ngis_user, ngis_active_portal and ngis_actor cleared; direct URL no longer shows student data. |
| Actual | No navigation (URL remained /pages/student/student.html), no confirmation dialog appeared, localStorage and ngis_actor cookie unchanged, and direct access to grades still rendered student data. |
| Frequency | 100% on repeated physical and programmatic clicks |
| User impact | Session cannot be terminated from the UI; shared-device use leaves the academic record exposed. |
| Evidence | verify-round2.json; verify-round3.json |
| Technical/root cause | No page error; click handler suppresses default navigation without completing the logout flow. |
| Recommended resolution | Wire the control to NGISAuth.clearSession() followed by an explicit redirect; show the existing ngisLogoutModal confirmation consistently; add a session-invalidated regression test. |
| Regression test | Click Log out, assert URL=index.html, storage/cookie empty, and a protected page returns access-denied. |
| Priority | P0 |

### BUG-003 — Academic data conflicts across related views
| Field | Value |
|---|---|
| Severity | S1 |
| Affected page(s) | student.html, student-grades.html, student-attendance.html, student-profile.html, student-exams.html, student-services.html |
| Exact URL | /pages/student/student.html |
| Component | Academic identity, grade/class and attendance widgets |
| Device/viewport | All viewports |
| Preconditions | Same authenticated demo student; no user actions modify data. |
| Steps to reproduce | 1) Read grade, student number and attendance on dashboard, grades, attendance, profile, exams and services. 2) Compare with GET /api/student/dashboard. |
| Expected | One grade/class, one student number and one attendance value everywhere. |
| Actual | Grade shown as Grade 12 (dashboard), Grade 10/10A (API, grades, attendance, services), Grade 11 (profile) and Grade 8 task context (dashboard assignments). Attendance shown as 88% on several pages, 0%/75% on others, 96.2% in the API. Student number 2026-STD-0142 in UI vs STU-2024-089 in session. |
| Frequency | 100% |
| User impact | Published grade and attendance figures disagree with the authoritative record; unacceptable for official academic reporting. |
| Evidence | data-consistency.json; page_scan.json (textSample per page) |
| Technical/root cause | Static/placeholder fixtures mixed with live API hydration. |
| Recommended resolution | Eliminate hardcoded academic figures, hydrate all views from the authoritative API, and add cross-view data contract tests. |
| Regression test | Assert grade, class, student number and attendance match the API on all six views. |
| Priority | P0 |

### BUG-004 — Three primary navigation targets return HTTP 404
| Field | Value |
|---|---|
| Severity | S2 |
| Affected page(s) | student.html (global nav and profile menu) |
| Exact URL | /pages/student/student-lessons.html; /pages/student/student-settings.html; /pages/shared/help.html?portal=student |
| Component | Sidebar &#x27;Lessons &amp; Materials&#x27;, profile &#x27;Account Settings&#x27;, sidebar &#x27;Help &amp; Support&#x27; |
| Device/viewport | All viewports |
| Preconditions | Student session active. |
| Steps to reproduce | 1) Click each of the three links. 2) Observe HTTP status and destination. |
| Expected | Each link resolves to a working page. |
| Actual | All three return HTTP 404 and render the generic 404 page; console records a 404 resource error on each. A working alternative exists at /pages/shared/lessons.html?portal=student but is not the link target. |
| Frequency | 100% |
| User impact | Three advertised features (lessons, account settings, help) are unreachable from the UI. |
| Evidence | discover.log; inventory.json; page_scan.json (HTTP errors) |
| Technical/root cause | Broken href targets; assets/js/navbar.js also references student-lessons.html and student-settings.html. |
| Recommended resolution | Repoint the links to existing pages or implement the missing pages; run a link-integrity check in CI. |
| Regression test | Crawl all student navigation links and assert no 4xx response. |
| Priority | P1 |

### BUG-005 — Visible dead links with no action
| Field | Value |
|---|---|
| Severity | S2 |
| Affected page(s) | student.html, student-exams.html, student-calendar.html, shared/departments.html, student-services.html |
| Exact URL | /pages/student/student.html and 4 others |
| Component | View All, exam resource links, attachment link, Advisory FAQ, Chat |
| Device/viewport | 1440x900 |
| Preconditions | Student session active. |
| Steps to reproduce | 1) Locate visible anchors with href=&#x27;#&#x27; or javascript:void(0). 2) Click each and observe URL/state. |
| Expected | Each control opens a document, panel or navigates. |
| Actual | Dashboard &#x27;View All&#x27; (href=&#x27;#&#x27;) is visible; exams expose five visible resource links (Formulae, Texts, Rubric, Overview, Guide) all href=&#x27;#&#x27; with no navigation; calendar PDF attachment href=&#x27;#&#x27;; departments &#x27;Advisory FAQ&#x27; javascript:void(0); services &#x27;Chat&#x27; javascript:void(0). 8 pages affected. Note: two hidden &#x27;View all results&#x27; anchors exist in a search template on 55 pages but are not visible and are excluded from this defect. |
| Frequency | 100% |
| User impact | Students cannot open referenced study resources or attachments. |
| Evidence | responsive.json (visibleDeadLinks per page); interactions.json T-014 |
| Technical/root cause | Unimplemented anchor targets. |
| Recommended resolution | Replace with real routes/download handlers or disable the controls explicitly. |
| Regression test | Assert no visible anchor uses &#x27;#&#x27; or void(0) on student pages. |
| Priority | P1 |

### BUG-006 — Mobile content clipped inside fixed-width containers
| Field | Value |
|---|---|
| Severity | S2 |
| Affected page(s) | 61 of 63 pages (dashboard and calendar worst) |
| Exact URL | /pages/student/student.html; /pages/student/student-calendar.html |
| Component | .shell container, .workspace-week-grid, .cal-chip-title |
| Device/viewport | 320/375/390/430px (worst at 320px) |
| Preconditions | Student session; viewport set to 375px. |
| Steps to reproduce | 1) Open dashboard and calendar at each mobile width. 2) Inspect elements whose scrollWidth exceeds clientWidth while overflow is hidden. |
| Expected | Content reflows without truncation; event titles remain readable. |
| Actual | Dashboard .shell scrollWidth 462px vs clientWidth 320/375/390/430px, hiding overflow; calendar event titles have 248px of text inside 17–33px clipped cells, making event names unreadable. Document-level horizontal scroll is 0 because overflow is hidden, so the loss is not detectable by a scrollbar. |
| Frequency | 100% at mobile widths; 61/63 pages show some clipped element |
| User impact | Students using phones cannot read calendar event names or access parts of the dashboard content. |
| Evidence | responsive.json (clipped arrays); screens/student_student.html-mobile.png; screens/student_student-calendar.html-mobile.png |
| Technical/root cause | Fixed min-widths and overflow:hidden instead of responsive wrapping/truncation with accessible labels. |
| Recommended resolution | Make .shell width fluid, replace clipped calendar chips with accessible truncation plus full title in detail panel/tooltip, and verify at 320px. |
| Regression test | At 320/375/390/430px, assert no content-bearing element has scrollWidth &gt; clientWidth+4. |
| Priority | P1 |

### BUG-007 — Announcement search counter disagrees with rendered results
| Field | Value |
|---|---|
| Severity | S2 |
| Affected page(s) | student-announcements.html, shared/announcements.html |
| Exact URL | /pages/student/student-announcements.html |
| Component | Search input #annSearch and dispatch counter |
| Device/viewport | 1440x900 |
| Preconditions | Student session active. |
| Steps to reproduce | 1) Load announcements. 2) Type &#x27;Library&#x27; into #annSearch. 3) Compare the &#x27;N dispatches&#x27; counter with rendered items. |
| Expected | Counter equals the number of matching dispatches displayed. |
| Actual | After searching &#x27;Library&#x27;, a matching dispatch (&#x27;New Library Resources Available&#x27;) remains visible while the counter reads &#x27;0 dispatches&#x27; with &#x27;No matching dispatches&#x27;; initial counter reads &#x27;2 dispatches&#x27; while more items are visible in another section. |
| Frequency | 100% for matching queries |
| User impact | Conflicting feedback makes students doubt whether search worked. |
| Evidence | verify-round3.json |
| Technical/root cause | Two independent announcement lists; only one is filtered/counted. |
| Recommended resolution | Apply one shared filtered dataset to all announcement sections and derive the counter from it. |
| Regression test | For a known query assert rendered count equals counter text. |
| Priority | P1 |

### BUG-008 — Modal opens without moving keyboard focus into the dialog
| Field | Value |
|---|---|
| Severity | S2 |
| Affected page(s) | All modal-bearing pages (dashboard Add Personal Event, Assignment Upload, Lost &amp; Found, Services, Report Card) |
| Exact URL | /pages/student/student.html |
| Component | Dialog focus management |
| Device/viewport | 1440x900 |
| Preconditions | Student session active. |
| Steps to reproduce | 1) Press Tab six times and observe focus order/indicators. 2) Open Add Personal Event. 3) Check document.activeElement and body overflow. 4) Press Escape. |
| Expected | Focus moves into the dialog, is trapped, and returns to the trigger on close. |
| Actual | Body scroll is correctly locked/unlocked (clip hidden -&gt; clip visible), but document.activeElement is outside the dialog after opening (activeInDialog=false); no skip link exists; several focusable elements compute outline-style &#x27;none&#x27;. |
| Frequency | 100% |
| User impact | Keyboard and screen-reader users lose their place when modals open. |
| Evidence | a11y.json |
| Technical/root cause | Missing focus trap and initial focus assignment. |
| Recommended resolution | On open, focus the first dialog control; trap Tab within the dialog; restore focus to trigger on close; provide a skip link. |
| Regression test | Automated keyboard test asserting focus containment and restoration. |
| Priority | P1 |

### BUG-009 — Form controls without accessible names
| Field | Value |
|---|---|
| Severity | S2 |
| Affected page(s) | student-notifications.html, student-announcements.html, student-services.html, student-lost-found.html, shared/announcements.html |
| Exact URL | /pages/student/student-lost-found.html |
| Component | Selects, file inputs and filter fields |
| Device/viewport | All viewports |
| Preconditions | Student session active. |
| Steps to reproduce | 1) Inspect input/select/textarea elements for label, aria-label, title or placeholder. |
| Expected | Every non-search control has a programmatic label. |
| Actual | 6 pages contain unlabeled controls: notifFilterSelect; fCat/fDept/fGrade/fImp; desktopStatusSelect and srvFileInput; 10 Lost &amp; Found fields including lfCampusSelect, lfStatusSelect, formCategory, formCampus, formDate, formFileInput. |
| Frequency | 100% |
| User impact | Assistive technology cannot announce the purpose of these fields. |
| Evidence | page_scan.json (missingLabels per page) |
| Technical/root cause | No &lt;label for&gt;, aria-label or title on controls. |
| Recommended resolution | Add explicit labels or aria-labelledby to every control. |
| Regression test | Automated axe-style check for zero unlabeled form controls. |
| Priority | P1 |

### BUG-010 — Touch targets below 38x38 px across the portal
| Field | Value |
|---|---|
| Severity | S3 |
| Affected page(s) | 62 of 63 pages |
| Exact URL | /pages/student/student.html |
| Component | Icon buttons, tabs, calendar navigation, inline links |
| Device/viewport | 320–430px (also several at 768px+) |
| Preconditions | Mobile viewport. |
| Steps to reproduce | 1) At each viewport measure bounding boxes of visible interactive elements. |
| Expected | Minimum 38–44px target as required by the project standard. |
| Actual | Mobile profile button 30x36/36x36px; task tabs 36px high; calendar Previous/Next 30x28px; desktop search clear 20x20px; inline &#x27;View Timetable&#x27; link 19px high. 62 of 63 pages contain at least one undersized target. |
| Frequency | 100% |
| User impact | Frequent mis-taps on phones, especially for calendar and account controls. |
| Evidence | responsive.json (smallTargets arrays) |
| Technical/root cause | Icon-only controls sized for desktop density. |
| Recommended resolution | Apply a 44px minimum hit area via padding or ::before while preserving visual size. |
| Regression test | At 320/375px assert every visible control is at least 38x38px. |
| Priority | P2 |

### BUG-011 — Dashboard date is hardcoded and stale
| Field | Value |
|---|---|
| Severity | S3 |
| Affected page(s) | student.html |
| Exact URL | /pages/student/student.html |
| Component | Dashboard date line |
| Device/viewport | All viewports |
| Preconditions | Current date 2026-11-24. |
| Steps to reproduce | 1) Load dashboard. 2) Compare displayed date with current date and with other pages. |
| Expected | Current date, consistent with grades/exams/services pages. |
| Actual | Dashboard shows &#x27;Saturday, November 21, 2026&#x27; while other pages render &#x27;Tuesday, November 24, 2026&#x27;. |
| Frequency | 100% |
| User impact | Stale date undermines credibility of &#x27;today&#x27;s classes&#x27; and deadlines. |
| Evidence | verify-identity.json; data-consistency.json |
| Technical/root cause | Static literal in dashboard markup/JS. |
| Recommended resolution | Format the current date at render time from a single clock source. |
| Regression test | Assert displayed date equals system date on dashboard. |
| Priority | P2 |

### BUG-012 — Inconsistent H1 heading structure
| Field | Value |
|---|---|
| Severity | S3 |
| Affected page(s) | 30 pages |
| Exact URL | /pages/student/student-notifications.html |
| Component | Heading hierarchy |
| Device/viewport | All viewports |
| Preconditions | Student session. |
| Steps to reproduce | 1) Count h1 elements per page. |
| Expected | Exactly one h1 per page. |
| Actual | 30 of 63 pages have 0 or multiple h1 elements: notifications, timetable, assignments, profile, lessons (0); announcements and services and lost-found (2–3, including empty headings). |
| Frequency | 100% |
| User impact | Degraded screen-reader navigation and document outline. |
| Evidence | page_scan.json (h1Count/h1s) |
| Technical/root cause | Page-level heading conventions not applied uniformly. |
| Recommended resolution | Give each page one descriptive h1 and demote promotional headings. |
| Regression test | Assert exactly one non-empty h1 on every student page. |
| Priority | P2 |

### BUG-013 — Broken image placeholders with empty src
| Field | Value |
|---|---|
| Severity | S3 |
| Affected page(s) | student-announcements.html, student-lost-found.html, shared/announcements.html |
| Exact URL | /pages/student/student-lost-found.html |
| Component | Announcement avatar and Lost &amp; Found previews |
| Device/viewport | All viewports |
| Preconditions | Student session. |
| Steps to reproduce | 1) Inspect images with complete=true and naturalWidth=0. |
| Expected | No broken image elements or a deliberate placeholder. |
| Actual | 3 broken images: one empty-src image on announcements (both variants) and two on Lost &amp; Found (&#x27;Preview&#x27;, &#x27;Item photo&#x27;). |
| Frequency | 100% |
| User impact | Visual gaps in item listings. |
| Evidence | page_scan.json (brokenImgs) |
| Technical/root cause | Empty src attributes from missing data. |
| Recommended resolution | Render a neutral placeholder or hide the element when no image exists. |
| Regression test | Assert zero images with naturalWidth=0. |
| Priority | P2 |

### BUG-014 — No skip link and inconsistent focus indicators
| Field | Value |
|---|---|
| Severity | S3 |
| Affected page(s) | All pages (shared layout) |
| Exact URL | /pages/student/student.html |
| Component | Keyboard navigation |
| Device/viewport | Keyboard users |
| Preconditions | Student session. |
| Steps to reproduce | 1) Tab through the first six focusable elements and inspect outline styles. |
| Expected | A skip link and a clearly visible focus ring on every focusable element. |
| Actual | 0 skip links; first link and several search-result buttons compute outline-style &#x27;none&#x27;; only some controls show a 2px solid outline. |
| Frequency | 100% |
| User impact | Keyboard users must tab through the full header on every page. |
| Evidence | a11y.json (skipLinks, tab_order) |
| Technical/root cause | Focus styling applied selectively. |
| Recommended resolution | Add a skip-to-content link and a global :focus-visible rule. |
| Regression test | Keyboard-only test from page load to main content. |
| Priority | P2 |

### BUG-015 — Production CDN warning and heavy dashboard payload
| Field | Value |
|---|---|
| Severity | S4 |
| Affected page(s) | All pages; dashboard worst |
| Exact URL | /pages/student/student.html |
| Component | Tailwind CDN script and dashboard resources |
| Device/viewport | 1440x900 |
| Preconditions | Student session. |
| Steps to reproduce | 1) Inspect console warnings. 2) Measure navigation timing and resource count. |
| Expected | No production-only warnings; lean initial payload. |
| Actual | Console warning: &#x27;cdn.tailwindcss.com should not be used in production&#x27;. Dashboard loads 98 resources / ~2.38 MB with loadEventEnd 2906ms, versus 365–1453ms and 614–1085 KB on other measured pages. No single resource exceeded 500ms and no JS exceptions occurred on valid pages. |
| Frequency | 100% |
| User impact | Avoidable runtime CSS compilation and slower first paint at scale. |
| Evidence | page_scan.json (console warnings); performance.json |
| Technical/root cause | CDN Tailwind, large inline dashboard. |
| Recommended resolution | Build Tailwind as a local PostCSS asset; code-split the dashboard. |
| Regression test | Assert no production console warnings and dashboard load under 1.5s on the test host. |
| Priority | P3 |

### BUG-016 — Access-denied page lacks mobile hamburger control
| Field | Value |
|---|---|
| Severity | S3 |
| Affected page(s) | shared/access-denied.html |
| Exact URL | /pages/shared/access-denied.html?attempted=... |
| Component | Mobile navigation |
| Device/viewport | 320–768px |
| Preconditions | Student identity, restricted route attempt. |
| Steps to reproduce | 1) Navigate to the access-denied page at 375px and inspect hamburger controls. |
| Expected | Project standard hamburger available on every mobile view. |
| Actual | 0 hamburger controls visible on this page at 320/375/390/430/768px (the only page among 63 failing this check); a &#x27;Return to Student Portal&#x27; link is present. |
| Frequency | 100% |
| User impact | Minor: inconsistent navigation on an error page. |
| Evidence | responsive.json (hamburgerVisible) |
| Technical/root cause | Error page built outside the shared layout engine. |
| Recommended resolution | Include the shared mobile navigation shell on the access-denied page. |
| Regression test | Assert hamburger presence on all mobile views including error pages. |
| Priority | P2 |

## H. Design System Assessment
- Consistent forest-green accent, neutral surfaces and icon engine (Bootstrap SVG via `data-ngis-icon`) observed across pages; mobile hamburger present on 62/63 pages.
- Transparent topbar and persistent desktop sidebar behave consistently; the apparent sidebar 'overlap' on 4 pages was verified as intentional persistent navigation, not a defect.
- Deviations: global identity string hardcoded in the shared topbar (BUG-001); H1 structure inconsistent on 30 pages (BUG-012); 3 empty-src images (BUG-013); Tailwind CDN in production (BUG-015); access-denied page outside shared mobile shell (BUG-016).
- No nested search bars, excessive blur or rainbow badges were observed on the audited pages.

## I. Security & Permissions Assessment
| Check | Result |
|---|---|
| 5 restricted-URL probes (admin, principal, teacher, admin-grades, principal-exams) with student actor cookie | **PASS** — all redirected to `/pages/shared/access-denied.html` with 403-style content |
| Shared pages reached with `portal=student` | PASS — no restricted staff content rendered |
| Lost & Found 'Staff Moderation' control | PASS — `display:none` for student role; not reachable by click |
| API probes `/api/student/dashboard`, `/api/notifications` | PASS — HTTP 200, student-scoped data |
| API probes `/api/users`, `/api/admin/overview` | PASS — HTTP 404, no admin data exposed |
| Logout invalidation | **FAIL — BUG-002** |
| Backend enforcement beyond direct-URL gate and GET probes | NOT TESTED — no authorised mutation fixtures provided |

## J. Performance Assessment
| Page | TTFB | DOMContentLoaded | loadEventEnd | Resources | Payload |
|---|---:|---:|---:|---:|---:|
| `/pages/student/student.html` | 102ms | 700ms | 2906ms | 98 | 2381 KB |
| `/pages/student/student-calendar.html` | 12ms | 508ms | 1026ms | 75 | 1062 KB |
| `/pages/student/student-grades.html` | 11ms | 445ms | 858ms | 86 | 614 KB |
| `/pages/student/student-attendance.html` | 10ms | 121ms | 549ms | 86 | 799 KB |
| `/pages/student/student-exams.html` | 9ms | 175ms | 365ms | 75 | 1016 KB |
| `/pages/student/student-lost-found.html` | 19ms | 687ms | 1453ms | 90 | 1037 KB |
| `/pages/student/student-services.html` | 11ms | 384ms | 565ms | 80 | 755 KB |
| `/pages/shared/lessons.html?portal=student` | 14ms | 211ms | 580ms | 76 | 1085 KB |

No individual resource exceeded 500ms and no JavaScript exceptions were recorded on valid pages. Dashboard is the outlier (2.9s, 98 resources, ~2.38MB). CLS was not measured (requires field/layout-shift instrumentation) and is reported as NOT TESTED.

## K. Accessibility Assessment
- `lang="en"` present; page titles set; images have `alt` attributes.
- 0 skip links (BUG-014); focus indicators inconsistent; modal focus not moved into dialog (BUG-008).
- Unlabeled controls on 6 pages (BUG-009); H1 structure issues on 30 pages (BUG-012); sub-38px targets on 62 pages (BUG-010).
- Modal background scroll lock works and is correctly restored.
- Formal WCAG 2.2 AA conformance is **not claimed**; Khmer-language text rendering and screen-reader behaviour were NOT TESTED.

## L. Quality Score Breakdown
| Category | Score | Max | Deduction evidence |
|---|---:|---:|---|
| Core functionality | 13 | 20 | BUG-001 identity conflict, BUG-002 logout, BUG-003 data conflicts, BUG-004 404 navigation; core pages render and most controls respond. |
| End-to-end workflow reliability | 10 | 15 | 29/32 interaction tests PASS; logout workflow fails; submission/creation workflows intentionally not executed; cross-view data inconsistent. |
| Responsive design | 9 | 15 | 0 horizontal overflow and hamburger on 62/63 pages; 61 pages with clipped content, 62 with sub-38px targets; mobile calendar unreadable. |
| UI/UX and design consistency | 6 | 10 | Unified visual language, but global identity mismatch, 30 pages with bad H1 structure, 3 broken images. |
| Data accuracy and integrity | 3 | 10 | Conflicting identity, grade/class, attendance, student number and stale date; authoritative API disagrees with UI. |
| Security and permissions | 7 | 10 | 5/5 restricted-portal direct-URL probes correctly redirected to access-denied; API probes clean; logout fails to invalidate session. |
| Performance and stability | 6 | 8 | No JS exceptions on valid pages; measured loads 365–2906ms; dashboard 98 requests / 2.38MB. |
| Navigation and search | 3 | 5 | Search, tabs, calendar navigation and browser Back work; 3 broken nav links and 8 pages with visible dead links. |
| Accessibility | 2 | 5 | lang set, most controls labelled; no skip link, inconsistent focus, modal focus not moved, unlabeled fields, small targets. |
| Error handling and recovery | 1 | 2 | 404 and access-denied pages work; broken navigation and inconsistent search counter reduce credit. |
| **Verified total** | **60** | **100** | Evidence-based score from completed tests. |

**Verified quality score = 60/100.**
**Conservative production readiness score = 49/100.**
Method: category weights applied only to applicable tests; failed, blocked and untested cases receive no passing credit. The conservative score further discounts unresolved high-severity defects and the 28%% incomplete coverage (deep submission workflows, cross-browser, zoom, slow network, screen reader). No deduction was offset by visual attractiveness.

## M. Production Blockers
- BUG-001 — identity conflict (S1)
- BUG-002 — logout/session failure (S1)
- BUG-003 — academic data integrity failure (S1)
- BUG-004 — three 404 navigation targets (S2)
- Workflow coverage below 95% (submissions, profile save, file upload)
- Confirmed components still failing: 8 pages with visible dead links, 6 with unlabeled controls, 61 with clipped mobile content

## N. Prioritized Fix Roadmap
| Priority | Fix | Affected pages | Bug IDs | Expected impact | Dependencies | Regression tests |
|---|---|---|---|---|---|---|
| **P0** | Single source of truth for identity, grade and attendance | All pages + `/api/student/dashboard` | BUG-001, BUG-003 | Removes wrong-student and wrong-grade exposure | Authoritative student record contract | Cross-view data equality assertions |
| **P0** | Repair logout and session invalidation | Shared sidebar | BUG-002 | Shared-device safety; authentication requirement | Auth service clearSession | Logout E2E with storage/cookie checks |
| **P1** | Repair broken navigation and dead links | Dashboard, exams, calendar, services, departments | BUG-004, BUG-005 | Restores advertised features | Real routes/handlers | Link-integrity crawl |
| **P1** | Fix mobile clipping and touch targets | Dashboard, calendar, 61 pages | BUG-006, BUG-010 | Readable on phones | Responsive CSS token pass | 320/375px element measurement |
| **P1** | Search counter and modal focus | Announcements, all modal pages | BUG-007, BUG-008 | Correct feedback and keyboard access | Shared filter/modal components | Keyboard + counter assertions |
| **P2** | Labels, H1 structure, broken images, skip link, stale date | 30+ pages | BUG-009, BUG-011, BUG-012, BUG-013, BUG-014 | Accessibility and polish | Shared layout templates | Automated a11y scan |
| **P3** | Remove Tailwind CDN, trim dashboard payload, error-page hamburger | All, dashboard, access-denied | BUG-015, BUG-016 | Production hygiene/performance | Build pipeline | Console warning + load budget checks |

## O. Untested Areas & Audit Limitations
- Submission, upload, service-request, claim and profile-save workflows that would create or mutate records: NOT TESTED (no designated mutation fixture supplied).
- Cross-browser testing (Firefox/WebKit/Safari/Edge), browser zoom levels, landscape orientation on physical devices: NOT TESTED (headless Chromium only).
- Slow-network throttling, offline recovery, session expiration under real token expiry, and repeated-button double-submit: NOT TESTED.
- Screen-reader (NVDA/VoiceOver) behaviour, Khmer text rendering with real Khmer content, and formal WCAG conformance: NOT TESTED.
- CLS/layout stability and long-task profiling: NOT TESTED (no field instrumentation).
- Backend enforcement of write operations: NOT TESTED (read-only GET probes only).
- Four 404 URLs derived from the error-page template (`/pages/student/index.html`, `/pages/student/pages-directory.html`, `/pages/shared/index.html`, `/pages/shared/pages-directory.html`) were discovered but not deep-scanned because they are not student workflow destinations; their parent 404 pages were scanned.
- No real student data was modified; all actions used the designated demo identity `student@ngis.edu.kh`.

## P. Final Professional Verdict

**1. Ready for production?** **No.** NOT READY FOR PRODUCTION.

**2. Verified quality score** 60 / 100

**3. Conservative production readiness score** 49 / 100

**4. How complete was the audit?** All 70 discovered URLs inventoried; 63 valid pages deep-scanned; 567 viewport checks; ~72% applicable coverage. Deep workflows and cross-browser remain open.

**5. Strongest page** `student-calendar.html` — working period navigation, view toggles, search filtering (76→43 elements), detail panel and coherent desktop layout.

**6. Weakest page** `student.html` (dashboard) — identity mismatch, stale hardcoded date, dead 'View All' link, clipped mobile shell, heaviest payload (2.9s / 98 requests).

**7. Most serious confirmed defects** BUG-001 wrong identity, BUG-002 logout failure, BUG-003 conflicting academic data (all S1).

**8. Most important design inconsistencies** Hardcoded topbar identity, 30 pages with invalid H1 structure, mobile clipping/touch targets, inconsistent focus treatment.

**9. Essential production blockers** S1 defects, broken navigation, sub-95% coverage, unverified write workflows.

**10. What must be fixed first?** P0 items in section N: identity/data source of truth and logout/session invalidation.

**11. What remains unverified?** Write workflows, cross-browser/zoom, screen reader, Khmer rendering, slow network, backend write enforcement.

**12. What must be retested before deployment?** Full regression after P0/P1 fixes: RBAC, logout, identity/data equality, link integrity, 9-viewport layout, modals and all submission workflows with an approved fixture.