# NGIS-SYSTEM — Student Assignments & Submission Details Design System (Permanent Lock)

> **Status**: Permanently Locked · Student Portal (`pages/student/student-assignments.html`)
> **Shared Assets**: [`assets/css/student-assignments.css`](../assets/css/student-assignments.css), [`assets/js/student-assignments-store.js`](../assets/js/student-assignments-store.js), [`assets/js/student-assignments-ui.js`](../assets/js/student-assignments-ui.js)
> **Regression Gate**: `python tests/test_student_assignments_regression.py`

---

## 1. Three-Tab Coursework Architecture
- **Page Title**: `Assignments & Tasks` (thin outline `documents` SVG icon + compact search input).
- **Segmented Control** (`[data-ngis-sliding-tabs]`, `42px` track, solid `#176B45` sliding pill, white selected text, equal-width segments on mobile):
  - **To Do `(N)`**: Pending & permitted overdue assignments as compact cards (Icons8 3D subject icon, title, subject · weight, due date + remaining/overdue status, `View Assignment` + `Submit`). Detailed instructions & files live inside Assignment Details.
  - **Submitted `(N)`**: Clickable records awaiting teacher review/grading — native grouped list on mobile (`<= 767px`), full-width 5-rule table on desktop (`>= 768px`: `Assignment`, `Subject`, `Submitted on`, `Status`, `Action`).
  - **Graded `(N)`**: Published grades & teacher feedback — native grouped list on mobile (`95/100` tabular + `Graded` pill + chevron), full-width 5-rule table on desktop (`>= 768px` with right-aligned `.ngis-col-num` `Score`).
- **Unified Status Resolver (`NGIS_STUDENT_ASSIGNMENTS.resolveStatus`)**: Guarantees each assignment appears in exactly one tab (zero duplication) and keeps `Submitted` and `Graded` distinct academic states.

---

## 2. Unified Responsive Modal / Mobile Bottom Sheet (`#saModalBackdrop`)
One shared component serves both desktop and mobile without duplicating business logic:
- **Mobile (`<= 640px`)**: Native bottom sheet (`border-radius: 24px 24px 0 0`, `max-height: 92dvh`, grab handle, fixed header + tabs, scrollable body, fixed full-width `Close` footer with safe-area padding, hides `#ngisChipDock`, locks background scroll & pull-to-refresh).
- **Desktop (`>= 641px`)**: Centered modal (`660px` wide / `450px` compact for submission confirmation, `16px` radius, `88dvh` max height, Escape dismissal, focus return to originating row).
- **Sequential Transitions**: Navigating from `Assignment Submitted!` (`View Submission`) to `Submission Details` always closes the first modal cleanly before opening the next — zero stacked modals or double backdrops.

### Five Unified Views
1. **Assignment Details (Before Submission)**: Header, instructions, due date/weight/instructor grouped list, compact resource file rows (Preview/Download), rubric, and `Submit Assignment` primary CTA.
2. **Submission Form**: Dropzone collapses into compact selected-file row(s) with `Replace` (`swapHorizontal`) & `Remove`; optional comments; disabled submit when required files are missing; simulated `Uploading → Success` or `Uploading → Error` (preserving files & comments + Retry); saves real local record before displaying confirmation.
3. **Assignment Submitted Confirmation**: Animated green circular SVG checkmark, `"Assignment Submitted!"`, submitted filename/size/timestamp summary, primary `View Submission` + secondary `Done`. Never shown again when reopening an existing submission.
4. **Submission Details (Reopenable Anytime)**:
   - Internal 3-tab segmented control: **`Submission`** | **`Instructions`** | **`Feedback`**.
   - **`Submission`**: `"Your Submission"` file rows with Preview + Download, grouped metadata (`Submitted on`, `Status`, `Submission timing`), optional student comments (hidden if empty), subtle green `"Your work has been submitted. Please wait for your teacher's review and grade."` callout when ungraded (zero fake `0/100`), conditional `Resubmit` ONLY when `allowResubmit === true`.
   - **`Instructions`**: Full original assignment instructions, requirements, resources, and rubric.
   - **`Feedback`**: Clean `"Awaiting Feedback"` empty state when ungraded OR published Score (`95/100`), Letter Grade, Graded Date, Teacher Name, and Teacher Feedback when graded.
5. **Local File Preview**: In-modal document preview with local download and `Back to Details` returning to the exact active tab.

---

## 3. Frontend-Only DEMO Data Integration
- Backed by `localStorage` (`ngis_demo_student_assignments_v2`) via `window.NGIS_STUDENT_ASSIGNMENTS`:
  - `getAll()`, `getById(id)`, `getCounts()`, `resolveStatus(item)`, `saveSubmission(id, files, comments)`, `publishGrade(id, gradeObj)`, `resetDemo()`.
- Zero backend servers, zero external storage requests, full persistence across browser refreshes and pull-to-refresh (`NGIS_REFRESH.register({ category: 'A', scope: 'student-assignments' })`).
