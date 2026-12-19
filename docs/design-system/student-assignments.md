# NGIS Design System — Student Assignments & Tasks Architecture (v3.0)

> **Scope**: Student Portal Assignments & Tasks (`pages/student/student-assignments.html`).  
> **Single Source of Truth**: [`pages/student/student-assignments.html`](../../pages/student/student-assignments.html), [`assets/css/student-assignments.css`](../../assets/css/student-assignments.css) (v3.0), [`assets/js/student-assignments-store.js`](../../assets/js/student-assignments-store.js) (v3.0), [`assets/js/student-assignments-ui.js`](../../assets/js/student-assignments-ui.js) (v3.0), and global sliding tabs in [`assets/js/motion.js`](../../assets/js/motion.js).

---

## 1. Four-Area Page Structure

1. **Compact Page Header (`.sa-head`)**: Thin outlined `documents` SVG icon + `Assignments & Tasks` H1 + optional neutral scope chip (`#saScopePill` when scoped to a department via `?dept=...`) + subtle inline pull-to-refresh timestamp (`#ngisPtrFreshness`).
2. **Unified Navigation & Search Toolbar (`.sa-toolbar`)**:
   - **Desktop (`>= 768px`)**: 4-tab segmented control on the left (`All (N)` | `To Do (N)` | `Submitted (N)` | `Graded (N)`) + clearable search field on the right.
   - **Mobile (`<= 767px`)**: Full-width 4-tab segmented control above full-width clearable search field (graceful horizontal scroll fallback at `<= 350px` so labels never clip).
3. **Assignment Content Stage (`#saContentHost`)**: `container-type: inline-size` host supporting directional tab transitions (`exit 125ms → swap → enter 210ms`) with rapid-click cancellation token.
4. **Contextual Popups (`#saModalBackdrop` / `#saModalPanel`)**: Programmatically mounted on `document.body` via `ensureModalShell()` so SPA navigation (`NGISRouter`) never strips the modal shell.

---

## 2. Four-Tab Navigation & Segmented Control Rules

- **Mandatory Tabs**: `All`, `To Do`, `Submitted`, `Graded` — **`All` is always the default initial tab** unless a valid `?tab=` URL parameter is supplied.
- **Scoped Live Counts**: Counts (`All (11)`, `To Do (5)`, `Submitted (2)`, `Graded (4)`) are dynamically computed within the active `?dept=` and `?classId=` scope — never hardcoded.
- **Self-Protected Sliding Indicator**:
  - `.sa-tabs` declares `position: relative !important; isolation: isolate;` and `.sa-tabs > .ngis-seg-indicator` declares `position: absolute !important;` so the indicator can NEVER participate as a static flex child or produce an empty first segment (even during SPA navigation before `.ngis-has-slider` attaches).
  - `motion.js` (`syncSlidingTabs`) always adds `.ngis-has-slider` before inserting `.ngis-seg-indicator` and re-runs `initAllSlidingTabs()` on `ngis:page-enter`.
  - Active tab uses solid `#176B45` green background with `#FFFFFF` text; inactive tabs use neutral `#EFF3F0` container with `#4E5D54` secondary text.

---

## 3. Contextual View Layouts & Table Standards

| Tab | Desktop (`>= 768px`) | Mobile (`<= 767px`) | Click Behavior |
| --- | --- | --- | --- |
| **All** | 5-rule compact table (`Assignment` [title + subject · weight], `Due date`, `Status`, `Score` [tabular right-aligned; `—` if ungraded], `Action` chevron) | Native grouped list (`.sa-mobile-list`) with subject icon, title, `Subject · Date`, score + status pill, chevron | Contextual via `openAssignment(id)` |
| **To Do** | Container-aware 2-col card grid (`@container sa-content (min-width: 680px)` — automatically adapts when sidebar toggles!) | 1-col compact card list | Entire card opens **Assignment Details**; single green **`Submit Assignment`** (or `Submit Late Work`) button opens **Submission Form** directly (never red button on overdue; no redundant `View Assignment` button) |
| **Submitted** | 4-col compact table (`Assignment` [title + subject], `Submitted on`, `Status`, `Action` chevron) | Native grouped list | Opens **Submission Details** → **`Submission`** tab |
| **Graded** | 5-col compact table (`Assignment` [title + subject], `Submitted on`, `Score` + `Grade` stacked right-aligned, `Status`, `Action` chevron) | Native grouped list | Opens **Submission Details** → **`Feedback`** tab |

---

## 4. Contextual Opening & Modal / Bottom Sheet Workflows

One centralized function `openAssignment(id)` handles every row, card, chevron, and keyboard activation (`Enter` / `Space`):
- **`todo` / `overdue`** → **Assignment Details** (instructions, requirements, due date, weight, teacher, rubric, previewable/downloadable resources, `Submit Assignment` button).
- **`submitted`** → **Submission Details** defaulting to **`Submission`** tab (uploaded files with local Preview & Download, submission date, submission time, status pill, on-time/late timing, student comments, awaiting-review message, conditional `Resubmit`).
- **`graded`** → **Submission Details** defaulting to **`Feedback`** tab (published Score, Max Score, Letter Grade, Graded Date, Teacher Feedback, Graded By; student can switch freely to `Submission` and `Instructions` tabs).

### Responsive Presentation
- **Desktop**: Centered modal (`max-width: 680px`, `450px` for `Assignment Submitted!` confirmation, `max-height: 88dvh`, `16px` radius, fixed header/tabs/footer, scrollable body).
- **Mobile (`<= 640px`)**: Native bottom sheet (`22px` top corners, drag handle, `max-height: 92dvh`, fixed header/tabs/footer, full-width footer buttons, `env(safe-area-inset-bottom)`, hides `#ngisChipDock`, locks scroll, pauses pull-to-refresh).

### Submission Workflow (Frontend-Only DEMO)
1. **Dropzone → Compact File Rows**: Selecting a file collapses the dropzone into compact file rows with `Replace`, `Remove`, and `Add Another File` (up to `maxFiles`). `Submit Assignment` stays disabled until at least 1 file is attached.
2. **Uploading → Success / Error**: Double-submit locked simulated progress bar (`0% → 100%`). Failure preserves attached files & comments and displays an actionable alert.
3. **Assignment Submitted! Confirmation**: Animated green SVG checkmark, filename, size, timestamp, `Done` (moves to `Submitted` tab), and `View Submission` (closes confirmation completely before opening Submission Details — zero stacked modals).
4. **Status Transitions**: Submitting removes the record from `To Do`, adds it to `Submitted`, keeps it in `All`, updates all 4 tab counts, and persists in `localStorage` (`ngis_demo_student_assignments_v3`). Calling `NGIS_STUDENT_ASSIGNMENTS.publishGrade(id, ...)` moves the record from `Submitted` to `Graded` and keeps it in `All`.

---

## 5. SPA Lifecycle, Pull-to-Refresh & Accessibility

- Single guarded global listener registration (`window.__NGIS_SA_LISTENER_BOUND`) prevents duplicate event listeners across repeated `NGISRouter` SPA navigations.
- `ngis:page-destroy` closes any open modal, removes `#saModalBackdrop`, and releases `body.ngis-sheet-open` scroll locks.
- `ngis:page-enter` and `popstate` re-mount scope (`?dept=`, `?classId=`, `?tab=`), refresh counts, and sync the sliding tab indicator.
- Registered with `NGIS_REFRESH` (`category: 'A'`, pauses while modal is open, preserves tab, search, and academic scope).
- Respects `prefers-reduced-motion: reduce`, zero bold font weights (`<= 500`), zero backend calls.

---

## 6. Verification & Regression Gate

Run `python tests/test_student_assignments_regression.py` (11 viewports `320px–1920px` + mobile landscape + desktop sidebar toggle + SPA navigation from `student.html` + complete End-to-End submission & grade-publication workflow on desktop & mobile).
