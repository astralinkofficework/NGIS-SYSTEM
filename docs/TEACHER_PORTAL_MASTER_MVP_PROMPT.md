# NGIS-SYSTEM — Teacher Portal Master MVP Prompt

Combined, expanded and analysis-first master prompt. Every requirement from the original prompts is preserved. New ideas are marked **\[Added\]**. Current focus: **Teacher Portal only.**

---

## PART 0 — Role, Scope and Execution Rules

### 0.1 Role

Act as a Senior UI/UX Designer, Frontend Architect, Backend Engineer, Database Engineer, Accessibility Specialist and Quality Assurance Engineer working on NGIS-SYSTEM.

### 0.2 Current Scope — Teacher Portal Only

- Analyze, implement, test and report on the **Teacher Portal** (every page, state, popup, dialog and workflow a teacher can reach).
- Shared files (global CSS, JS, layout, API, database) may be edited **only** when required for the central fix, and every shared change must be regression-tested on the Student, Admin, Principal and Super Admin portals.
- Do not modify the Student Dashboard itself. Do not break the Student, Admin, Principal or Super Admin portals.
- **\[Added\]** Fixes must be built as portal-agnostic shared components, scoped by role where behavior differs, so other portals can adopt them later with no rework.
- **\[Added\]** Do not start work on other portals until the Teacher Portal report is approved.

### 0.3 Execution Workflow (mandatory order)

**Analyze → Compare → Back up → Standardize → Implement → Migrate → Remove → Test → Fix → Retest → Document → Report.**

- No code is written before the analysis report is complete.
- Identify the actual root cause of every problem before changing anything.
- Fix the shared architecture, never individual pages with one-off patches.
- Do not claim success for anything that has not actually been tested. Report failures honestly.
- **\[Added\]** Work in small verifiable phases (see Part 12) and commit after each phase with a clear message so any phase can be rolled back.
- **\[Added\]** Never delete a file, class, function or column without first proving it is unused (search plus runtime check).

### 0.4 Technology Rules

- Use the existing HTML, CSS and vanilla JavaScript architecture.
- Do not introduce React, JSX, TypeScript or unnecessary dependencies.
- Reuse existing shared components and centralized design tokens. Do not create another independent design system.

### 0.5 Global Design Standards (apply to everything below)

- Existing approved font family, regular or medium weights only. No unnecessarily bold headings.
- Thin outlined SVG Repo icons, consistent stroke and size. No emojis, no abstract icons, no empty icon containers.
- Existing NGIS forest green primary accent. White component surfaces. Existing light neutral background. Dark neutral primary text. Muted secondary text.
- Semantic colors: green for success and completed work, golden-yellow for pending, red for errors and urgent problems. Approved solid rounded status badges with white text.
- No random colors, no unnecessary hover overlays, no glowing borders, no bouncing, no decorative clutter.
- Respect reduced-motion preferences everywhere.
- Simple, natural, professional English everywhere (see Module 9).

---

## PART 1 — Mandatory Teacher Portal Analysis (before any code)

Automatically discover every Teacher Portal page and state. Do not limit the investigation to one page.

### 1.1 Page and State Inventory

Build a table of every Teacher Portal page, route, popup, dialog, drawer, detail view, error state, empty state, loading state and upload workflow. Expected pages (confirm by discovery, do not assume): Dashboard, Student Roster, Assignments & Submissions, Academic Reports (individual and bulk upload), Learning Materials, Examinations & Notices, Academic Calendar, Incident Reports, Services Hub, Schedule, Announcements, Notifications, Profile, Search results.

### 1.2 Analysis Checklist per Topic

1. **Duplicate navigation:** Back buttons, error cards with contextual Back, Try Again buttons, wrong icons, leftover spacing.
2. **iOS status bar and safe area:** theme-color meta tags, PWA manifest background and theme colors, iOS status bar configuration, safe-area backgrounds, leftover modal or sidebar backdrop states, conflicting CSS backgrounds, viewport positioning, duplicate safe-area padding, navigation lifecycle issues.
3. **Topbar blur:** backdrop-filter, filter: blur(), translucent backgrounds, gradient overlays, pseudo-elements, z-index conflicts, leftover overlay effects.
4. **Popups and modals:** every popup, modal, dialog, form overlay, fullscreen editor and editing panel; position, overflow, fixed widths, flex or grid conflicts, native date and time input overflow, viewport calculations, touch scroll propagation, parent container restrictions.
5. **Student ID dependencies:** HTML, CSS, JS, backend routes and APIs, database schemas and relationships, student account creation, authentication and account management, search and filtering, academic reports and bulk uploads, assignments and submissions, student roster, student profiles, exported documents and reports, notifications and activity logs, demo data, automated tests.
6. **Search components:** global topbar search, sidebar search, student and teacher search, table search, academic report search, assignment and submission search, learning materials search, announcement search, searchable dropdowns, popup and modal search, dynamically generated search fields; conflicting CSS, duplicate icons, inconsistent padding, font sizes, alignment, missing clear buttons, responsive overflow.
7. **Language:** page titles and descriptions, sidebar navigation, table headings, dashboard cards, buttons, search placeholders, filters, dropdowns, form labels, popups, confirmations, status badges, notifications, error and success messages, empty and loading states, dynamically generated content.
8. **Dashboard:** Student and Teacher dashboard HTML, CSS, JS; shared components; hero; statistics cards; quick access; schedule components; announcements; topbar and sidebar; mobile bottom navigation; breakpoints; typography and spacing; loading states and animations; backend APIs and database relationships.
9. **Student Roster actions:** every row action, related JS, HTML, CSS, event handlers.
10. **\[Added\]** Accessibility audit: focus order, ARIA roles on modals and dropdowns, color contrast, touch target size, screen reader labels.
11. **\[Added\]** Performance audit: duplicate API requests, unnecessary re-renders, layout shift, bundle size, image weights.
12. **\[Added\]** Security audit: role-based access on every teacher endpoint, data exposure in API responses and the DOM, scope checks by campus, department and class.
13. **\[Added\]** Dead code audit: unused CSS selectors, JS functions and assets across the Teacher Portal.

### 1.3 Analysis Deliverable

Produce, before implementation: the page inventory, root cause per issue, list of reusable components found, list of conflicts, dependency map for Student ID removal, risk list with mitigations, and the planned file-change list.

---

## MODULE 1 — Teacher Dashboard Redesign and Daily Academic Workspace

### 01. Objective

Completely analyze and improve the existing Teacher Portal main dashboard. Create a modern, professional, responsive daily academic workspace that helps teachers immediately understand their schedule, responsibilities, pending work and important school updates. Use the existing Student Dashboard and supplied Teacher Dashboard mockups as design references. Do not copy the Student Dashboard exactly; take inspiration from its successful design patterns and adapt them to the actual responsibilities of teachers.

### 02. Analysis Before Implementation

Before writing code, discover and inspect the real Student and Teacher Dashboard implementations. Analyze dashboard HTML, CSS and JavaScript; shared components; greeting and hero sections; statistics card designs; quick-access navigation; class schedule components; announcement sections; topbar and sidebar architecture; mobile bottom navigation; responsive breakpoints; typography and spacing; loading states and animations; backend APIs and database relationships. Compare both dashboards and identify which Student Dashboard components can be reused, improved or adapted. Do not modify the Student Dashboard. Do not blindly copy its layout or introduce student-specific functionality into the Teacher Portal.

### 03. Design Direction

The dashboard must feel like a daily teaching workspace, not a database management page. Prioritize today’s teaching schedule, pending academic responsibilities, assignment evaluation, academic report preparation, upcoming examinations, Principal responses and updates, school announcements, and quick access to frequently used modules. Avoid unnecessary statistics, charts, repetitive cards, tables and decorative sections. Every component must serve a meaningful purpose.

### 04. Greeting and Hero Section

Take inspiration from the Student Dashboard hero. Create a Teacher-specific greeting displaying the current date, Good morning / Good afternoon / Good evening, the authenticated teacher’s name, the current academic year and semester, and relevant teaching context. Example: “Good morning, Teacher Sarah — Here’s your teaching schedule and pending academic work for today.”

- Retrieve the actual authenticated teacher’s information. Never hardcode teacher names.
- Use the existing NGIS visual identity. Keep the hero compact. Ensure proper text contrast.
- Use subtle existing decorative shapes where appropriate. Use actual approved school imagery only if available.
- Maintain the approved overlapping statistics card layout where appropriate.
- No random stock school photographs, unnecessary gradients or oversized decorative banners.
- **\[Added\]** Greeting must follow the device’s local time and update without a page reload when the period changes.

### 05. Compact Statistics Overview

Four meaningful cards: **Assigned Classes, Pending Evaluations, Reports to Upload, Upcoming Examinations.** Each card has a recognizable thin outline SVG icon, a short metric label, an actual numerical value, and optional concise supporting information.

- Use the existing approved statistics card design. Equal card heights, white backgrounds, consistent internal padding, regular or medium typography, consistent icon sizing, minimal shadows, responsive grid, real backend counts.
- Each card navigates to the relevant page with the appropriate filters applied. Example: Pending Evaluations opens Assignments & Submissions with the To Review tab selected intentionally through that navigation action.
- No fake statistics.
- **\[Added\]** If a count request fails, show a small error indicator on that card instead of a misleading zero.

### 06. Today’s Classes

A dedicated daily schedule section showing actual assigned classes in chronological order. Each entry: subject, class name, start and end time, classroom when available, current schedule status. Example: “08:00 – 08:50 AM · English Literature · Grade 10A · Room 305”.

- Automatically distinguish completed, ongoing and upcoming classes using subtle semantic indicators, not heavy colored backgrounds.
- Provide a **View Schedule** action linking to the existing authorized schedule interface.
- If no classes are scheduled, show a compact, meaningful empty state.
- Do not introduce or restore attendance functionality.
- **\[Added\]** Status recalculates automatically as time passes (for example every minute) without a full reload.

### 07. Pending Actions — Priority Workspace

A dedicated work queue showing only actual tasks requiring teacher action: review student submissions, complete academic reports, correct reports returned by the Principal, update examination notices, complete requested academic revisions, review Principal feedback.

- Each item: recognizable outline icon, clear action title, relevant pending count, contextual navigation arrow.
- Clicking an action opens the corresponding module with the appropriate record or filter.
- Pending tasks update automatically after successful completion.
- Do not show tasks with zero outstanding items unless needed for navigation.
- Do not assign Principal-only approval responsibilities to teachers.

### 08. Quick Access

A compact shortcut section inspired by the Student Dashboard. Include only existing, authorized Teacher Portal modules: **Student Roster, Assignments & Submissions, Academic Reports, Learning Materials, Examinations & Notices, Academic Calendar, Incident Reports, Services Hub.**

- Each shortcut: thin recognizable outline SVG icon, short understandable name, consistent dimensions, subtle click animation, white or neutral background.
- No duplicate shortcuts for modules serving the same purpose.
- Do not introduce Attendance, Group Chat or other previously removed modules. No broken links to pages that do not exist.

### 09. Upcoming Examinations

A compact section showing exam subject, exam type, assigned class, scheduled date and time, room when available, and publication or approval status. Use existing examination calendar records. Provide **View Calendar** redirecting to the Teacher Examination Calendar. Show only relevant upcoming exams within the authenticated teacher’s academic scope. Do not show old completed exams as upcoming work.

### 10. Academic Report Progress

A compact section helping teachers track report preparation: reports requiring upload, reports awaiting Principal approval, reports requiring correction, published reports. Provide contextual navigation to the existing Academic Reports page. Preserve individual and bulk transcript upload workflows. No GPA calculations, manual transcript grading or unnecessary performance charts. Do not display school-facing Student IDs or internal database identifiers.

### 11. Principal Updates

A dedicated section for important Principal feedback and academic updates: academic report approved, examination notice approved, correction requested, incident report acknowledged, incident report resolved, important administrative instructions.

- Each update: recognizable semantic icon, concise title, relevant context, date and time, read or unread indicator where supported.
- Clicking an update opens the appropriate existing record.
- Sensitive incident reports must not expose confidential descriptions on the dashboard.
- Show only information authorized for the authenticated teacher.

### 12. School Announcements

Reuse the existing announcement system and take inspiration from the Student Dashboard announcement design. Show a limited number of relevant recent announcements with title, publication date, short description where useful, actual thumbnail when available, and a **View All** action. No oversized news cards. Do not duplicate the full Announcements page.

### 13. Desktop Layout

Balanced, responsive layout. Recommended structure:

- **First section:** teacher greeting and hero; four compact statistics cards.
- **Second section:** Quick Access shortcuts in a compact horizontal grid.
- **Third section:** Today’s Classes, Pending Actions, Principal Updates.
- **Fourth section:** Upcoming Examinations, Academic Report Progress, Recent Announcements.
- Adapt the grid to the actual content width. Do not force identical heights when content differs. Avoid excessive blank space under shorter sections. Use responsive grids, not rigid fixed-width components. Important daily information should be visible without excessive scrolling.

### 14. Mobile Dashboard Design

A mobile-first adaptation, not a compressed desktop layout: compact greeting, two-column statistics grid, responsive quick-access shortcuts, single-column class schedule, compact pending action list, vertically stacked updates, readable upcoming exam entries, existing mobile bottom navigation.

- Do not place four oversized statistics cards side by side on narrow phones. No horizontal scrolling for essential content.
- All buttons and navigation actions have accessible touch targets. Proper safe-area spacing without unnecessary gaps.

### 15. Topbar and Sidebar Requirements

Reuse the existing centralized Teacher Portal navigation architecture. Preserve the school logo, sidebar menu, search, calendar access, notifications, authenticated profile and mobile bottom navigation.

- No blur on the normal topbar. No frosted-glass effects. Logo and icons remain sharp.
- Solid white topbar with matching top safe-area background. No grey strips above the navigation.
- No duplicate headers. No duplicate Back buttons. No unnecessary bottom gaps.
- Sidebar and popup backgrounds cover the appropriate viewport areas. Preserve correct role-specific navigation.
- Do not redesign global navigation simply to match the mockup.

### 16. Typography, Icons and Color System

Follow all NGIS requirements in Part 0.5. Consistent numerical typography; clear information hierarchy; consistent stroke thickness and icon sizing; no missing icon containers.

### 17. Spacing and Component Dimensions

Reuse the existing centralized design tokens. Recommended: desktop content padding 24px; mobile content padding 16px; section spacing 16–24px; statistics card height about 90–110px; quick-access card height about 72–90px; standard list entry 52px; two-line list entry 60px minimum; action button height 40–44px; card radius 12px; outline icons 18–24px. Adjust according to the approved shared design system and actual content. No oversized cards, excessive padding or empty containers.

### 18. Animations and Interactions

Reuse the centralized animation architecture. Support subtle dashboard entrance animations, smooth card loading transitions, real skeleton loading, mouse hover, press, leave, keyboard focus, selected states and accessible touch interactions. Use about 150–250ms transitions. Avoid hover color overlays, bouncing, glowing borders, excessive scaling and decorative effects. Respect reduced-motion preferences.

### 19. Real Backend Integration

Every component uses actual application data, retrieved according to authenticated teacher, assigned campus, department, classes, current academic year, current semester and existing academic permissions. Reuse existing records and API endpoints. Avoid duplicate database requests. Prevent incorrect counts, stale information and unauthorized access. Do not create a separate database for dashboard statistics. No hardcoded teacher names, classes, announcements, examinations or pending tasks.

- **\[Added\]** Prefer one aggregated, permission-scoped dashboard endpoint (or a small parallel set) with short-lived caching and explicit invalidation after completed actions.

### 20. Loading, Empty and Error States

- **Loading:** compact skeletons, preserved layout, no unnecessary full-screen overlay.
- **Empty:** concise, meaningful, not oversized; hide nonessential sections when no relevant data exists.
- **Error:** clear actionable message; Try Again only when meaningful; preserve successfully loaded sections if another fails; never show misleading zero counts when a request failed.

### 21. Preserve Existing Academic Workflows

Ensure correct integration with Student Roster, assignment evaluation, individual transcript uploads, bulk report uploads, Principal approval workflows, examination creation and scheduling, incident reporting, Learning Materials, Academic Calendar, notifications and announcements. Preserve all previously implemented animations, permissions, upload states and Undo functionality. Do not restore removed Attendance, Chat, Student ID or unnecessary GPA functionality.

### 22. Student Dashboard Reference

The Student Dashboard is a visual and architectural reference, not a template. Reuse shared layout components, typography, statistics card design, hero styling, responsive grid behavior, quick-access styling, navigation, loading states and animation system. Adapt content, daily schedule presentation, priority actions, academic workflow information, Principal updates and teacher-specific navigation. Both dashboards must clearly belong to the same NGIS application while serving different users.

### 23. Centralized Architecture

Centralize reusable dashboard cards, schedule entries, quick-access components, statistics components, empty states, skeleton loading, responsive grids and semantic status indicators. Scope Teacher-specific changes appropriately. Do not break Student, Admin, Principal or Super Admin portals.

### 24. Dashboard Documentation

Document in AGENTS.md the approved layout structure, teacher-specific functionality, responsive behavior, component dimensions, typography, icon standards, color system, animation requirements, backend data requirements and removed features that must never be reintroduced. Future dashboard updates follow these standards. Never create another inconsistent dashboard or blindly duplicate another portal’s design.

### 25. Dashboard Testing

Test at 320, 375, 390, 430, 768, 1024, 1280, 1440 and 1920px. Verify actual authenticated teacher information, accurate statistics, correct daily class schedules, functional quick-access shortcuts, correct pending tasks, working Principal updates, actual examination records, responsive card layouts, correct role-based navigation, mobile safe-area handling, zero unwanted topbar blur, no horizontal overflow, no unnecessary footer gaps, no console errors, no broken links, no unauthorized information exposure, and no regressions in the Student Dashboard.

### 26. Dashboard Report

Provide: Student and Teacher Dashboard comparison; design inconsistencies discovered; existing components reused; new or improved components; removed redundant elements; files modified; before-and-after desktop and mobile screenshots; verified functional tests; remaining issues and blockers; UI/UX consistency score out of 100; responsiveness score out of 100. Do not claim functionality that was not tested.

**Dashboard directive:** Analyze → Compare → Redesign → Implement → Test → Fix → Retest → Document → Report. Maintain the same NGIS visual identity with a distinct Teacher experience. Prioritize actual daily responsibilities over decoration. Preserve all established design standards, removed-feature requirements, backend integrations and role-based permissions.

---

## MODULE 2 — Global Duplicate Navigation Button Fix

Analyze and fix duplicate navigation buttons across the entire Teacher Portal. Do not limit the investigation to the learning materials page. Automatically discover all pages, error states, empty states, detail views, dialogs and upload workflows.

### Requirements

- Never display two Back buttons serving the same navigation purpose within one view.
- When an error card contains a contextual Back button, remove the redundant page-level Back button.
- Use contextual labels such as Back to Library, Back to Reports or Back to Assignments.
- Preserve distinct navigation actions only when they serve genuinely different purposes.
- Replace incorrect icons (for example the eye icon on Try Again) with the appropriate refresh SVG icon.
- Only display Try Again when retrying the request is meaningful.
- Remove unnecessary spacing left behind by deleted buttons.
- Standardize button sizes, alignment, typography, icons and spacing.
- Ensure responsive layouts on desktop, tablet and mobile.
- Preserve correct role-specific navigation and access permissions.
- Reuse shared navigation and error-state components instead of individual page patches.
- Audit all affected pages, identify the actual root cause, implement the global fix, and test every affected navigation workflow.
- Report affected pages, modified files, resolved issues and any remaining problems.
- **\[Added\]** Create one shared page-header and error-state component with a single slot for the Back control, so duplicates become structurally impossible.
- **\[Added\]** Back labels come from the terminology dictionary (Module 9) and the browser Back button must behave consistently with in-page Back.

---

## MODULE 3 — Global iOS Status Bar and Top Safe-Area Background Fix

Analyze and fix the inconsistent status bar background across the Teacher Portal. Currently the area behind the iPhone time, Wi-Fi, signal and battery indicators shows an unwanted grey-green background that does not match the white topbar. Always use **pure white (#FFFFFF)** for the top safe-area background.

### 3.1 Mandatory Global Analysis

Inspect all pages and shared components for: incorrect theme-color meta tags; PWA manifest background and theme colors; iOS status bar configuration; incorrect safe-area background colors; leftover modal or sidebar backdrop states; conflicting CSS background properties; incorrect viewport positioning; duplicate safe-area padding; navigation lifecycle issues. Identify the actual root cause before changing anything. Check iOS PWA status bar configuration, theme-color, safe-area CSS and overlay z-index.

### 3.2 Required Appearance

- The top safe area seamlessly matches the white topbar. Remove the grey or green strip.
- One continuous white background from the top of the screen through the navigation header.
- System status indicators (time, Wi-Fi, signal, battery) remain sharp and readable.
- Page content must not appear behind the status bar.
- No unnecessary top spacing. Remove duplicate safe-area spacing.
- Remove translucent backgrounds, gradients and unwanted overlay effects from this area.

### 3.3 Dynamic Overlay Behavior

When a sidebar, popup, navigation drawer or full-screen editor opens, its background and backdrop cover the appropriate safe areas correctly, **but must not dim or blur the top safe area, which stays white.** When it closes:

- Immediately restore the original status bar background.
- Remove all remaining backdrop effects.
- Restore correct viewport and scrolling behavior.
- Never leave the status bar dimmed after closing an overlay.

### 3.4 Global Implementation

Apply the fix across every portal page and shared layout used by the Teacher Portal. Use centralized viewport, theme-color, safe-area and overlay management. Do not hardcode separate page fixes. Preserve the current topbar, sidebar, bottom navigation, typography, colors and functionality. Do not redesign anything else.

### 3.5 Testing

Test on actual iOS Safari and installed PWA mode, including page navigation, sidebar opening and closing, and popup transitions.

- **\[Added\]** Verify theme-color stays #FFFFFF through all route changes and after returning from background.
- **\[Added\]** Verify behavior in portrait and landscape and on devices with and without a notch or Dynamic Island.

---

## MODULE 4 — Global Mobile Topbar Blur Removal

Analyze and remove all unwanted blur from the mobile topbar and iOS status-bar safe area.

- Remove unnecessary backdrop-filter: blur(), filter: blur(), translucent backgrounds and gradient overlays affecting the topbar.
- School logo, text, SVG icons, notification indicator and profile picture remain completely sharp.
- Use a solid white background extending through the top safe area.
- Remove frosted-glass effects from the normal navigation layout.
- Investigate pseudo-elements, z-index conflicts and leftover overlay effects.
- The topbar stays clear while scrolling and navigating between pages.
- Prevent leftover blur after closing sidebars, popups or dialogs.
- Preserve intentional background blur **only** while an actual modal or sidebar is open.
- Maintain the existing navigation layout, dimensions, typography and functionality.
- Analyze every page. Fix the shared CSS architecture rather than page overrides.
- Test on iOS Safari, installed PWA, Android and desktop. Report the actual root cause and verified fixes.
- **\[Added\]** Add an automated check (script or lint rule) that fails if backdrop-filter or filter: blur appears on topbar selectors outside the overlay layer.

---

## MODULE 5 — Global Responsive Popup, Form and Fixed-Position Architecture

Analyze and fix all responsive popups, modals, dialogs, fullscreen popups, forms, form overlays and editing panels across the Teacher Portal, starting with the **Create Incident Report** popup. Automatically discover every popup and modal. Do not fix only one popup.

### 5.1 Responsive Modal Architecture

- Desktop: centered modal with appropriate maximum width and height.
- Mobile: long form dialogs open as full-screen modals.
- Small confirmation dialogs stay compact and centered.
- Automatically adapt dimensions to content and available viewport space.
- Remove unnecessary gaps, oversized headers, excessive padding and unused containers.

### 5.2 Standard Modal Structure (three separate sections)

**Header:** white background; vertically aligned title, outline SVG icon and Close button; thin horizontal divider underneath; compact consistent typography; one Back or Close control where appropriate, without duplication.

**Body:** independently scrollable; consistent 16px mobile padding; consistent spacing between fields; no clipped inputs, descriptions, dropdowns or attachments.

**Footer:** Cancel and Submit buttons always accessible; equal heights of 44–48px; consistent alignment and spacing; respect mobile bottom safe areas; never overlap or hide form content.

### 5.3 Fixed Position and Scroll Behavior

- Keep the entire popup fixed within the viewport.
- Header permanently at the top; action footer permanently at the bottom.
- Only the form body scrolls vertically.
- Prevent horizontal movement, swiping and overflow.
- Lock background page scrolling and interaction.
- The popup must not shift when interacting with inputs or dropdowns.
- All form fields stay within the available screen width.
- Respect mobile safe areas and keyboard visibility.
- Top safe-area background stays pure white without blur.
- Use a centralized modal architecture: fixed viewport container, non-scrolling header and footer, independently scrollable body.
- Investigate and correct: incorrect position and overflow properties; fixed-width form elements; flexbox and grid sizing conflicts; native date and time input overflow; incorrect viewport calculations; touch scrolling and scroll propagation; parent container restrictions.

### 5.4 Backdrop and Scrolling

- Cover the entire available viewport with the blurred backdrop (blur allowed only while the overlay is open; top safe-area rule from Module 3 still applies).
- Hide the underlying topbar and bottom navigation behind the overlay.
- Lock background scroll and interaction. Prevent scroll chaining.
- Restore the original page scroll position on close.
- Correctly handle iOS safe areas and the mobile keyboard.

### 5.5 Form Controls

- Inputs and dropdowns are 44px high with 16px mobile typography to prevent iOS zoom.
- Labels readable and correctly aligned.
- Dropdowns never overflow outside the modal.
- Fix empty dropdowns and missing placeholders.
- Remove duplicate icons and unnecessary focus shadows while preserving accessible keyboard focus.
- Avoid automatic input focus on mobile when it needlessly opens the keyboard.

### 5.6 Loading, Error and Recipient Verification (Create Incident Report)

- Investigate why the popup shows “Identifying authenticated faculty & Principal…”.
- Investigate the **HTTP 404 recipient verification error** separately. **Do not bypass recipient verification.**
- Investigate the **empty Category dropdown** separately.
- Retrieve actual authenticated teacher and assigned Principal information.
- Show a compact loading indicator while retrieving; replace it immediately on completion.
- On failure show an actionable error with a Try Again option (see Module 2 rules).
- Prevent submission until required recipient information is verified.
- Never leave the interface stuck in a loading state.
- **\[Added\]** Add a request timeout so loading always ends; show a plain-language error (no raw HTTP codes) per Module 9.
- **\[Added\]** Verify the route, permissions and teacher-to-Principal assignment data to find whether the 404 is a wrong URL, a missing record or an authorization problem.

### 5.7 Animations

Desktop open: subtle fade and scale, 200ms. Mobile full-screen open: smooth slide, 250ms. Close: smooth fade or slide, 200ms. No bouncing, flashing or layout shifts. Respect reduced-motion preferences.

### 5.8 Design Consistency

Preserve existing NGIS font family and regular weights, white surfaces, primary green accent, thin SVG Repo outline icons, consistent button dimensions. No random colors, hover overlays, oversized headers or decorative elements.

### 5.9 Permanent Fix and Testing

Fix the shared CSS and JavaScript architecture. Document in AGENTS.md. Test all popups on desktop, tablet, iOS Safari, installed PWA and Android.

- **\[Added\]** Accessibility: focus trap, Escape to close, return focus to the opener, role=dialog and aria-modal, labelled titles.
- **\[Added\]** Use dynamic viewport units and visualViewport handling so the keyboard never hides the footer or active field.

---

## MODULE 6 — Global Student ID Removal

### 6.1 Objective

Completely remove the school-facing Student ID system from NGIS-SYSTEM, including frontend, backend, database fields, validation and related functionality. Apply globally across all portals, existing pages, shared components and future pages. **\[Added\]** Teacher Portal screens are verified first; because backend and database are shared, every change is regression-tested on the other portals.

### 6.2 Mandatory System-Wide Analysis

Before changes, identify every Student ID dependency: HTML, CSS, JavaScript; backend routes and APIs; database schemas and relationships; student account creation; authentication and account management; search and filtering; academic reports and bulk uploads; assignments and submissions; student roster; student profiles; exported documents and reports; notifications and activity logs; demo data and automated tests. Do not limit removal to visible frontend elements.

### 6.3 Frontend Removal

Remove all school-facing Student ID information from table columns, student information cards, profile pages, registration forms, account creation forms, search placeholders, dropdown selectors, academic reports, upload and evaluation panels, confirmation dialogs, export and print templates. Use student full names as the primary visible identifier. Remove unnecessary spacing and realign affected layouts.

### 6.4 Backend Removal

Remove Student ID generation, formatting, validation, uniqueness rules, search parameters, generation utilities, obsolete API fields, unused functions and dependencies. Stop generating identifiers such as 2026-STD-0142 or DMO-STD-0019.

### 6.5 Database Migration and Data Integrity

- Analyze all database dependencies before removing any field.
- Remove the school-facing Student ID column through a safe migration.
- Preserve internal primary keys, UUIDs, foreign keys and authentication identifiers required for: account authentication; student-to-class relationships; academic report ownership; assignment submissions; file storage; role-based permissions; audit history; distinguishing students with identical names.
- These internal identifiers remain invisible to ordinary users.
- Never replace unique database relationships with student names.
- **Create a database backup before migration and provide a rollback procedure.**
- Do not delete existing student accounts or academic records.
- **\[Added\]** Run the migration first on a staging copy, verify row counts and foreign-key integrity before and after, and keep the column in a reversible state (rename or archive) until all tests pass.

### 6.6 Bulk Academic Report Upload

Matching uses: exact student full names; normalized student names; authorized class and department information; manual student selection. Remove school-facing Student ID matching and visible ID-based search. When multiple students have identical or similar names, require manual confirmation using authorized contextual information. **Never assign reports to students based on uncertain matches.**

- **\[Added\]** Show a review screen listing every unmatched or ambiguous file before anything is saved, and include Undo for completed bulk assignments.

### 6.7 Search and Filtering

Replace every placeholder such as “Search by student name or ID…” with “Search by student name…”. Ensure all student search works after removal.

### 6.8 UI/UX Cleanup

Eliminate unnecessary table columns; remove empty containers and unused spacing; maintain compact **52px table rows**; improve student name visibility; keep consistent typography and alignment; preserve responsive desktop, tablet and mobile layouts. No unrelated design changes.

### 6.9 Testing and Report

Test all affected workflows after migration: account creation, authentication, student search, academic reports, bulk uploads, assignments, permissions, database relationships. Perform a final audit for remaining obsolete Student ID references. Report: files modified; database fields removed; obsolete functions removed; frontend components updated; backend dependencies migrated; tests passed and failed; remaining technical dependencies; migration and rollback procedures. Do not claim successful removal until all affected functionality is tested.

**Order:** Analyze → Back up → Migrate → Remove → Test → Fix → Retest → Document → Report.

---

## MODULE 7 — Global Search Component Standardization

Analyze, redesign and standardize every search input across the Teacher Portal using the attached screenshot as the official visual reference. Every search field inherits one centralized design system.

### 7.1 Mandatory Global Analysis

Discover and inspect all search components: global topbar search, sidebar navigation search, student and teacher search, table search, academic report search, assignment and submission search, learning materials search, announcement search, searchable dropdowns, popup and modal search, dynamically generated search fields. Investigate conflicting CSS, duplicate icons, inconsistent padding, font sizes, incorrect alignment, missing clear buttons and responsive overflow. Do not hardcode individual fixes.

### 7.2 Official Design

Every standard search field has: thin outlined search SVG icon on the left; clear contextual placeholder; editable text input; clear X icon on the right when text is entered; white background; subtle neutral border; rounded rectangular corners. All elements vertically centered on the same axis.

### 7.3 Dimensions (shared tokens)

Standard height 44px; compact height 40px; search icon 18px; clear icon 18px; desktop font 14px; mobile input font 16px; border radius 8px; border 1px; horizontal padding 12–14px; icon-to-text spacing 10px. Existing approved font family, regular or medium weight. No bold typography, oversized fields or inconsistent pill shapes.

### 7.4 Functionality

- Show relevant results while typing where appropriate.
- About 250ms debounce for backend searches; prevent duplicate API requests; prevent stale requests replacing newer results.
- Clear the query immediately when X is clicked and restore unfiltered results; preserve active filters; reset pagination when criteria change.
- Meaningful loading, empty and error states. Use actual backend records.
- Never display school-facing Student IDs or reintroduce ID search.
- **\[Added\]** Use AbortController to cancel superseded requests; trim whitespace and normalize Khmer and Latin text for matching; announce result counts to screen readers.

### 7.5 Interaction and Animation

- Default: white background, neutral border, muted icon and placeholder.
- Hover: subtle feedback, no colored overlay.
- Focused: subtle NGIS green border, accessible keyboard focus, smooth transition.
- Typing: readable text; clear icon appears smoothly.
- Clear: query removed smoothly, results refreshed, focus returns to the input.
- Loading: small animated indicator; no duplicate loading and search icons.
- 150–200ms transitions. No glow, heavy shadows, bouncing or decoration. Respect reduced motion.

### 7.6 Results and Dropdowns

Anchor directly under the field; match input width where practical; left-aligned results; white background with subtle border; auto-adjust position to available space; prevent clipping inside tables, popups and scroll containers; keyboard navigation; close on outside click or Escape; internal vertical scrolling when needed; never overflow the parent modal or viewport.

### 7.7 Mobile

Adapt to container width; never compress icons or clear buttons; placeholder never overlaps icons; no horizontal overflow; accessible touch targets; 16px input text to avoid iOS zoom; toolbars with search and filters wrap naturally; field stays accessible when the keyboard opens; no unwanted page movement. Preserve the existing mobile topbar search interaction rather than forcing desktop-sized inputs into narrow navigation.

### 7.8 Centralized Architecture and Cleanup

One reusable search component centralizing dimensions, typography, radius, SVG icons, placeholder styling, clear behavior, focus states, loading states, animations, dropdown positioning and responsive behavior. Remove obsolete and conflicting styles only after confirming they are unused. No new independent search design.

### 7.9 Testing

Test every search component at 320, 375, 390, 430, 768, 1024, 1440 and 1920px. Verify results, clear buttons, animations, keyboard navigation, loading states, dropdown positioning, mobile responsiveness and permissions. Report affected pages, root causes, modified files, shared components, verified fixes, failed tests and remaining issues.

---

## MODULE 8 — Student Roster: Eye-Only Actions Column

Analyze the Student Roster page and update the Actions column so it shows **only the eye/view icon** for every row. **Only change the Student Roster page. Do not change actions on other pages.**

- Remove all other row actions: message/mail, report/document, edit, download, extra or duplicate buttons.
- Keep one eye icon as the single action; it opens the existing student detail/view page or preview behavior. Preserve that functionality.
- Do not break table layout, pagination, filters or responsive behavior.
- Re-align the Actions column so no awkward empty space remains.
- On mobile and desktop the eye icon stays centered vertically and horizontally in the cell.
- Clean, minimal, consistent with NGIS style; use the existing SVG icon system and consistent icon size.
- Remove unused JS, HTML and CSS related to the deleted row actions.
- Applies to all states: default list, filtered list, searched list, paginated pages, mobile responsive layout.
- **Final check:** confirm only the eye icon remains in every row; confirm no spacing bug in the Actions column; confirm responsive layout on mobile and desktop; report modified files.
- **\[Added\]** Give the eye button an accessible label (for example “View student”) and a minimum 44px touch target without changing the 52px row height.

---

## MODULE 9 — Global UI Language Simplification and UX Improvement

### 9.1 Objective

Analyze the Teacher Portal and simplify all complicated, unnecessary, technical and overly formal UI terminology. Make the application easy to understand for students, teachers, principals and administrators. Use simple, natural, professional English throughout.

### 9.2 Global Language Audit

Automatically discover and analyze every page, including: page titles and descriptions; sidebar navigation; table column headings; dashboard cards; buttons and action labels; search placeholders; filters and dropdowns; form labels; popups and confirmation dialogs; status badges; notifications; error and success messages; empty and loading states; dynamically generated content. Do not limit changes to the Student Roster page.

### 9.3 Terminology Replacements (apply according to actual meaning and context)

| Old | New |
| --- | --- |
| Cohort | Class |
| Institutional Email | Email |
| Cohort Enrolled | Total Students |
| Academic Standing | Student Status |
| Awaiting Evaluation | To Review |
| Faculty Member | Teacher |
| Learner | Student |
| Academic Resources | Learning Materials |
| Repository | Library |
| Authentication Failed | Unable to Sign In |
| Resource Not Found | File Not Found (when referring to a file) |
| Publication Status | Report Status |
| Assessment Score | Score |
| Chronological Activity | Activity History |
| Initiate Upload | Upload File |
| Execute Submission | Submit |
| Revoke Submission | Withdraw |
| Modify Record | Edit |
| Rectification Required | Needs Correction |

Do not simplify words in a way that changes their intended academic or workflow meaning.

- **\[Added\]** Where the Principal-facing wording must stay exact (for example approval status names), keep the status value and simplify only the surrounding sentence.
- **\[Added\]** Also scan for other jargon: Faculty, Enrollment, Evaluate, Rectify, Authorize, Retrieve, Initiate, Execute, Credentials, Artifact, Payload, Endpoint.

### 9.4 Button and Action Labels

Short, recognizable, action-oriented labels, for example: Upload Report, View Report, Save Draft, Submit Report, Replace File, Delete File, Try Again, Go Back, Search Students. Avoid complicated instructions, technical expressions and long labels. Every button must clearly communicate what happens when clicked.

### 9.5 Simplify Messages

Use concise natural messages. Instead of “Your academic document has been successfully processed and submitted to the relevant authority.” use “Report submitted for approval.” Instead of “Unable to retrieve the requested academic resource.” use “Could not load the file. Try again.”

- Error messages explain the problem and what the user can do to fix it.
- Do not expose raw HTTP errors, technical logs, database errors or internal system terminology to ordinary users.
- **\[Added\]** Map every error code (404, 500, timeout, permission) to a plain message in one shared error-message map; log technical details to the console or server only.

### 9.6 Consistency

Use the same term whenever an element has the same meaning. If one page says Class, no page says Cohort. If one page says Email, no page says Institutional Email. Create a **centralized UI terminology dictionary** that all existing and future pages follow.

- **\[Added\]** Implement it as one shared JS/JSON file and use it for dynamically generated text, so labels cannot drift.

### 9.7 Responsive Language

Simplified labels should improve responsive layout: less wrapping, no overflowing button labels, short table headings, understandable dropdown options, consistent typography, normal font weights, preserved SVG icons and semantic colors, maintained desktop, tablet and mobile responsiveness. No confusing abbreviations.

### 9.8 Preserve Functionality

Only simplify user-facing terminology. Do not rename database columns, internal variables, API fields, permissions or routes. Preserve all backend functionality and academic workflows.

### 9.9 Final Verification

Audit every Teacher Portal page and verify all user-facing text is clear, consistent, professional and easy to understand. Report pages analyzed, terminology replaced, components updated, responsive issues resolved and verified test results.

**Order:** Analyze → Simplify → Standardize → Implement → Test → Document → Report.

---

## PART 10 — Permanent Project Rules (write into AGENTS.md or the existing instruction file)

Update the existing permanent instruction file. These rules apply automatically to every existing and future page. **The user must never have to repeat these instructions.**

### 10.1 Status Bar and Safe Area

- Always use pure white (#FFFFFF) for the top safe-area background.
- Never allow inconsistent status bar backgrounds, grey, tinted or blurred status bar backgrounds, leftover blur effects, exposed safe-area strips or duplicate top spacing.
- Overlay backdrops never dim or blur the top safe area; closing an overlay restores everything immediately.
- Test on real iOS Safari and installed PWA, including navigation, sidebar and popup transitions.

### 10.2 Topbar

- Never reintroduce unwanted topbar blur, frosted glass, translucent topbar backgrounds or gradients. Blur only while a real modal or sidebar is open.

### 10.3 Popups and Modals

- All popups use the centralized architecture: fixed viewport container, fixed header, fixed footer, scrollable body, no horizontal overflow, locked background, 44px controls, 16px mobile input text, safe-area and keyboard handling, animation timings, reduced-motion support.
- Recipient verification is never bypassed.

### 10.4 Navigation

- Never show two Back buttons with the same purpose. Contextual labels only. Try Again only when meaningful, with the refresh icon. Shared header and error-state components only.

### 10.5 Student IDs

- Never generate school-facing Student IDs again. Never display internal database identifiers in the UI. Never add Student ID fields to forms, tables or profiles. Use student names as the primary visible identifier. Preserve secure internal identifiers for backend relationships. Never reintroduce removed Student ID functionality.

### 10.6 Search

- Every search input inherits the centralized search design. Search icon on the left, clear icon on the right when needed, vertically aligned, no duplicate icons, no random colors or dimensions, no broken dropdown positioning, no unnecessary hover overlays, no horizontal overflow, no incorrect mobile zoom. All search uses actual authorized records.

### 10.7 Language

- Always use simple English. Prioritize user understanding over complicated terminology. Use the shortest clear label possible. Use consistent words across all portals. Avoid technical jargon, unnecessary formal language and filler words. Never introduce confusing terminology into future pages. Follow the central terminology dictionary.

### 10.8 Student Roster

- Row actions contain only the eye/view icon unless the user approves a change.

### 10.9 Teacher Dashboard

- Approved layout structure, teacher-specific functionality, responsive behavior, component dimensions, typography, icon standards, color system, animation requirements and backend data requirements from Module 1 are the standard. Removed features (Attendance, Group Chat, Student ID, unnecessary GPA functionality) are never reintroduced. Never create another inconsistent dashboard or blindly duplicate another portal’s design.

### 10.10 General

- Fix shared architecture, never page patches. Analyze before coding. Test before claiming success. Reuse existing components. No new frameworks.
- **\[Added\]** Add a short pre-merge checklist to AGENTS.md covering all rules above.

---

## PART 11 — Unified Testing Matrix

### 11.1 Devices and Browsers

- Real iOS Safari and installed iOS PWA; Android Chrome; desktop Chrome, Edge, Safari and Firefox; tablet.
- **\[Added\]** Include one notch or Dynamic Island iPhone and one older iPhone with home button.

### 11.2 Viewport Widths

320, 375, 390, 430, 768, 1024, 1280, 1440 and 1920px (portrait and landscape where relevant).

### 11.3 Test Areas

Authenticated teacher information; dashboard statistics and counts; daily schedule status; quick-access links; pending actions; Principal updates; exam records; role-based navigation and permissions; duplicate Back buttons and Try Again states; status bar color through navigation, sidebar and popups; topbar sharpness while scrolling; every popup (fixed header and footer, body-only scroll, no horizontal overflow, keyboard handling, scroll restore); Create Incident Report recipient verification and Category dropdown; Student ID absence everywhere including exports; account creation, authentication, student search, academic reports, bulk uploads, assignments, database relationships; every search field (clear, debounce, stale responses, keyboard navigation, dropdown positioning); Student Roster eye-only actions in every state; terminology consistency; reduced-motion behavior; console errors; broken links; unauthorized data exposure; regressions in Student, Admin, Principal and Super Admin portals.

- **\[Added\]** Run an automated scan for horizontal overflow, console errors and broken links across all Teacher Portal routes at every width.
- **\[Added\]** Run an accessibility scan (contrast, labels, focus) on every page.
- **\[Added\]** Include negative tests: another teacher’s class IDs, expired session, offline, slow network, empty data, very long names, Khmer text.

### 11.4 Rule

Analyze, implement, test, fix, **retest**. Report only actual results. Mark anything untested as untested.

---

## PART 12 — \[Added\] Recommended Phase Order

1. Full analysis and inventory (Part 1). Back up code and database.
2. Shared foundations: safe-area and theme-color, topbar blur removal, modal architecture, shared header and error-state component, shared search component, terminology dictionary.
3. Student ID removal (staging first, then migration, then cleanup).
4. Teacher Portal page updates: Student Roster, Assignments & Submissions, Academic Reports, Learning Materials, Examinations, Calendar, Incident Reports, Services Hub.
5. Teacher Dashboard redesign.
6. Language pass on every page using the dictionary.
7. Update AGENTS.md. Full testing matrix. Fix and retest.
8. Final report.

---

## PART 13 — Final Report Format

1. Analysis summary: page inventory, root causes, risks.
2. Teacher Portal pages affected (list).
3. Files modified (list, grouped by shared and page-specific).
4. Shared components created or improved.
5. Existing components reused.
6. Redundant or obsolete code removed (Student ID functions, duplicate search styles, row actions, duplicate navigation, blur rules).
7. Database changes: fields removed, preserved internal identifiers, backup location, migration and rollback procedures.
8. Dashboard: Student vs Teacher comparison, inconsistencies found, before-and-after desktop and mobile screenshots, UI/UX consistency score out of 100, responsiveness score out of 100.
9. Terminology replaced (table) and dictionary location.
10. Verified tests (passed), failed tests, untested items, with device and width.
11. Resolved issues, remaining issues and blockers, remaining technical dependencies.
12. Confirmation that AGENTS.md was updated, with the added rules.

**Definition of done:** every module’s requirements met and tested on real devices, no console errors, no horizontal overflow, no regressions in other portals, AGENTS.md updated, honest report delivered.

---

## FINAL EXECUTION DIRECTIVE

Focus on the **Teacher Portal only**. Analyze everything first, find the actual root causes, fix the shared architecture, preserve all established standards and permissions, never reintroduce removed features, test on real devices, and report only what was actually verified.

**Analyze → Compare → Back up → Standardize → Implement → Migrate → Remove → Test → Fix → Retest → Document → Report.**
