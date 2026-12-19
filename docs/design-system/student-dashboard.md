# NGIS Design System — Student Dashboard Responsive Architecture (v3.0)

> **Scope**: Student Portal Dashboard (`pages/student/student.html`).  
> **Single Source of Truth**: [`pages/student/student.html`](../../pages/student/student.html), [`pages/student/css/workspace.css`](../../pages/student/css/workspace.css), [`pages/student/css/upcoming.css`](../../pages/student/css/upcoming.css), [`pages/student/js/workspace.js`](../../pages/student/js/workspace.js), [`assets/js/student-classes.js`](../../assets/js/student-classes.js), and [`assets/js/student-assignments-store.js`](../../assets/js/student-assignments-store.js).

---

## 1. Welcome Hero & Class Display Alignment

- **Exact Left Alignment**: `.workspace-hero-body` shares the same `max-width: 1360px` container and horizontal padding (`32px` desktop, `24px` tablet, `16px` mobile) as `.workspace-shell` — zero extra left offset on `.workspace-hero-text`.
- **Compact Desktop Height**: `min-height: 172px` (`~172–210px` rendered on desktop); natural content height on mobile (`<= 767px`).
- **Inline Main Class Hierarchy**: `.workspace-hero-sub.ngis-student-classes` formats Main Class inline as `Grade 10A · Khmer Studies Department` with an explicit `·` separator (`::before`), followed by the shared bordered `Other Classes (N) ⌄` trigger (`#FFFFFF` background, `1px solid #DDE5E0`, `8px` radius, `34px` desktop / `44px` mobile touch target).
- **Other Classes Presentation**: Uses `data-main-variant="table"` so **Desktop (`>= 768px`)** opens the shared body-mounted anchored floating popover (zero hero height jump!) and **Mobile (`<= 767px`)** opens a clean inline expandable list (or native `NGIS_SHEET` bottom sheet for `4+` classes).
- **School Illustration (`.workspace-hero-art`)**: Flex sibling (`flex: 0 1 320px; max-width: min(340px, 38%); height: 122px; object-fit: contain;`) on wide screens (`>= 860px`) so it never overlaps welcome text; hidden automatically at `<= 859px`.

---

## 2. Container-Aware Responsive Grids (`.workspace-shell`)

`.workspace-shell` declares `container-type: inline-size; container-name: ws-shell;` so both Quick Access and the Dashboard Deck respond to the **actual available content width** (including when the desktop sidebar opens or closes!):

| Section | Narrow (`< 540px` / `< 680px`) | Medium (`540–819px` / `680–1019px`) | Wide (`>= 820px` / `>= 1020px`) |
| --- | --- | --- | --- |
| **Quick Access** (`.workspace-quick-nav`) | **2 columns** (`repeat(2, minmax(0, 1fr))`) — zero horizontal scrollbar or clipped cards | **3 columns** (`repeat(3, minmax(0, 1fr))`) | **5 equal columns** (`repeat(5, minmax(0, 1fr))`) |
| **Dashboard Deck** (`.workspace-deck-3col`) | **1 column** (`minmax(0, 1fr)`) | **2 columns** (`repeat(2, minmax(0, 1fr))`), 3rd card (`Announcements`) spanning `1 / -1` cleanly below | **3 columns** (`repeat(3, minmax(0, 1fr))`) |

Mobile bottom clearance (`padding-bottom: 96px` at `<= 1024px`) guarantees zero content is ever obscured behind `#ngisChipDock`.

---

## 3. Section Standards

- **Today's Classes**: Time column (`86px` desktop / `78px` compact mobile), natural multi-line subject wrapping (`white-space: normal`), `Grade 10A · Room` aligned with the student's actual demo enrollment, and non-overlapping `Now` indicator.
- **Tasks & Deadlines**: Powered directly by centralized `window.NGIS_STUDENT_ASSIGNMENTS` (`Upcoming`, `Past`, `Overdue` live counts — zero hardcoded stale tasks). Tab switching fades out (`130ms`) before swapping and fading in new items (rapid-click safe, reduced-motion compliant). Clicking any task card or action button opens the shared Assignment Details / Submission Details / Submission Form via `window.NGIS_SA_UI`, and live submissions update dashboard counts via `ngis:student-assignments-changed`. Natural height on mobile (`max-height: none; overflow: visible;`).
- **Announcements**: Photo-first layout with locked thumbnail dimensions (`flex: 0 0 76px; width: 76px; height: 56px; aspect-ratio: 4/3;`), 2-line title clamp, `Category · Date` meta, 2-line excerpt, and right chevron.
- **Department Selection Modal**: Uses centralized `NGISStudentClasses` demo enrollments as fallback when unauthenticated (zero backend errors in frontend-only DEMO mode).

---

## 4. Verification & Regression Gate

Run `python tests/test_student_dashboard_regression.py` (10 viewports `320px–1920px` + mobile landscape + desktop sidebar toggle + Other Classes popover/inline + Quick Access zero-clipping + Tasks & Deadlines live tab switching & shared modal integration + zero horizontal overflow + zero bold weights).
