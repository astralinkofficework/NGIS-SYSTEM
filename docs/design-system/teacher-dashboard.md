# NGIS Design System — Teacher Dashboard Responsive Architecture (v2.0)

> **Target Page**: [`pages/teacher/teacher.html`](../../pages/teacher/teacher.html)  
> **Core Assets**: [`pages/teacher/css/teacher-workspace.css`](../../pages/teacher/css/teacher-workspace.css), [`pages/teacher/js/teacher-dashboard.js`](../../pages/teacher/js/teacher-dashboard.js), [`pages/teacher/js/teacher-inline.js`](../../pages/teacher/js/teacher-inline.js).

---

## 1. Core Overview Philosophy

The Teacher Dashboard is a scannable **daily teaching overview**, never a full-record replacement for dedicated modules:
- **Concise previews only**: Never render full announcement articles, lengthy principal paragraphs, entire weekly timetables, or verbose stat subtitles inside dashboard cards.
- **Zero Services Hub**: Teacher Portal Quick Access contains the 8 approved shortcuts (*Student Roster*, *Assignments & Submissions*, *Academic Reports*, *Learning Materials*, *Examinations & Notices*, *Academic Calendar*, *Incident Reports*, *Lost & Found*) — never re-introduce Services Hub.
- **Single-source local DEMO dataset**: Today's Classes, Pending Actions, Principal Updates, Upcoming Examinations, Academic Report Progress, and School Announcements are derived from one unified local dataset with zero `/api/teacher/*` backend dependency.
- **No overview KPI stat strip**: The legacy `#twStats` overview statistics strip has been permanently removed so Quick Access and Today's Classes sit immediately beneath the welcome header.

---

## 2. Layout & Container-Aware Grid Architecture

`.tw-shell` owns `container-type: inline-size; container-name: tw-shell;` so every section adapts cleanly to the actual available canvas width (whether the desktop sidebar is open, collapsed, or zoomed):

1. **Compact Welcome Header (`.tw-welcome`)**:
   - Left: Current date, time-aware teacher greeting (`Good morning/afternoon/evening, <Teacher Name>`), and single centralized freshness indicator via `mobile-refresh.js`.
   - Right: Single primary action (`Grading Queue` → `teacher-submissions.html`) + compact contextual `More` trigger (`#twHeaderMoreBtn`) opening `window.NGIS_MENU` (desktop) / `window.NGIS_SHEET` (mobile) with *Lesson Plans*, *Digital Faculty ID*, and *Full Timetable*. Never render 3 large stacked buttons on mobile.
2. **Compact Quick Access (`.tw-quick`)**:
   - Wide desktop (`>= 1040px` container): **8 columns in one compact row**.
   - Standard desktop & tablet (`400–1039px`): **4 columns × 2 rows**.
   - Narrow mobile (`360–399px`): **3 columns**; ultra-narrow (`< 360px`): **2 columns × 4 rows** with clean 2-line centered labels and `>= 44px` touch targets.
   - Official Icons8 3D Fluency icons (`28×28`, transparent surface) with discreet footer attribution.
3. **Two Independently Stacked Workspace Columns (`.tw-workspace-grid`, `60% / 40%`)**:
   - **Wide / Desktop (`>= 880px` container)**: `grid-template-columns: minmax(0, 3fr) minmax(0, 2fr)` with two independent vertical flex stacks (`.tw-col--main`: *Today's Classes*, *Pending Actions*, *Upcoming Examinations*; `.tw-col--side`: *Principal Updates*, *Academic Reports*, *School Announcements*). Never force 6 cards into a rigid 3-column grid that leaves blank vertical voids.
   - **Tablet Portrait & Mobile (`< 880px` container)**: Flattens into one prioritized column via `display: contents` + explicit `order`: *Today's Classes (1) → Pending Actions (2) → Principal Updates (3) → Upcoming Examinations (4) → Academic Reports (5) → School Announcements (6)*.

---

## 3. Section & Overflow Protection Rules

- **Shared Section Header (`.tw-sec-head`)**: Thin `18px` SVG icon + natural-wrapping title with inline `(N)` count (never isolated `·` / counts on a separate line) + right-aligned compact action link.
- **Block-Level Row Stacking**: Every `.tw-row-info` is a flex column with `min-width: 0`; `.tw-row-heading` and `.tw-row-sub` are block-level elements (`display: block`) so titles and metadata never concatenate on one line and never bleed past card borders or overlap status pills/chevrons.
- **Today's Classes**: 3-zone grid row (`58px` start time | `minmax(0, 1fr)` stacked Subject + `Class · Room` | status pill + chevron), max 5 prioritized classes (current → upcoming → completed), compact `"No classes today."` empty state.
- **Pending Actions**: Max 4 actionable items (grading queues, draft exams, principal corrections, report revisions), clicking routes directly to the owning Teacher module.
- **Principal Updates**: Max 4 compact notifications; semantic red `#C62828` reserved strictly for correction/action titles; clicking opens a responsive detail modal/sheet with full feedback and a direct link.
- **Upcoming Examinations**: Max 3 future examinations (`exam_date >= todayISO`, never past exams), compact `"No upcoming examinations."` empty state.
- **Academic Reports**: Single green overall progress bar (`X of Y published`, `Z% complete`, guarding `total === 0`) + 4 compact status count rows (`Published`, `Awaiting approval`, `Needs revision`, `Draft`).
- **School Announcements**: Max 3 titles with `Category · Date` (no multi-line body paragraphs); clicking opens full article modal with link to `../shared/announcements.html?portal=teacher`.
- **Typography**: Regular (`400`) and Medium (`500`) weights only — **NO BOLD (`>= 600`)**.

---

## 4. Automated Regression Gate

Run `python tests/test_teacher_dashboard_regression.py` to verify all 12 mandatory viewports (`320px–2560px`) + mobile landscape, sidebar toggle responsiveness, zero text overlap, zero horizontal overflow, long-text stress tests, empty states, interactive modals & contextual menus, zero backend requests, and zero JS runtime errors.
