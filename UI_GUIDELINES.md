# NGIS Portal — UI Guidelines (Permanent Source of Truth)

> All UI rules live in [`AGENTS.md`](AGENTS.md) and this file. Read both before editing any HTML, CSS, or JS in this repository.

## Global Design System
- **Typography**: Existing approved fonts (`Plus Jakarta Sans`, `Inter`, `Kantumruy Pro` for Khmer, `Cinzel` strictly for crest/branding). Weights `400` and `500` ONLY — never bold (`600+`).
- **Accent**: NGIS Forest Green (`#176B45` primary, `#125638` hover, `#0D4029` pressed, `#E8F3ED` / `#ECFDF5` soft tint, `#A7F3D0` active filter border, `#065F46` active filter text).
- **Surfaces**: White `#FFFFFF` cards, neutral canvas `#F7F9F7`, dark neutral text `#29352E`, muted `#64746A`, subtle borders `#E1E9E3`.
- **Icons**: Thin outlined 24×24 SVG icons (`stroke-width: 1.5`, `fill="none"`, transparent background). Zero emoji icons in UI chrome.
- **Banned**: Gradients, glassmorphism (`backdrop-filter`), decorative illustrations (except the Student Dashboard school building illustration), colored hover overlays, heavy shadows, random colors.
- **Motion**: Honor `prefers-reduced-motion: reduce`.

## Rule 1 — Dropdown & Select Trigger Boxes
- NEVER create custom ad-hoc rounded pill boxes or native `<select>` elements for filters or toolbars.
- ALWAYS use `.ui-select-trigger` for filter/page controls (`8px` radius, white `#FFFFFF`, `1px solid #E5E7EB`, `36px` desktop / `44px` mobile, soft emerald `.is-active` `#ECFDF5` / `#A7F3D0` / `#065F46`).
- ALWAYS use `.ui-select-trigger--ghost` (`data-select-variant="ghost"`) for editor and dense toolbars (borderless `30px`, `6px` radius, `#F3F4F6` hover, `#ECFDF5` open tint, `1px × 18px` `#E5E7EB` group dividers).
- NEVER allow filter labels to awkwardly truncate mid-word (`Modified (Ne...`).

## Rules 2–7
Updated sequentially as each Work Package completes in `AGENTS.md`:
- Rule 2 — Teacher Teaching Schedule (`pages/teacher/teacher-calendar.html`): Minimal schedule-first UI (`Teaching Schedule` + grid). Always render full structure (time column, days, periods, breaks, lunch, empty cells) even when empty/unassigned. Switch to native daily view at `@container ts-shell (max-width: 720px)`.
- Rule 3 — Student Notebook (`pages/student/student-notebook.html`): Library + Editor with `aria-current="page"` rail/drawer nav, live local storage bar, `.ui-select-trigger` filters (no truncation), single-row `.ui-select-trigger--ghost` editor toolbar with `1px × 18px` dividers, slide-in Outline drawer on mobile.
- Rule 4 — Page Header Pattern (Icon + Title + Status): Use shared `.ngis-page-banner` (`44×44px` desktop / `40×40px` mobile SVG icon box, `flex items-center gap-[14px]`, zero `h1` bottom margin, tight `4px` gap to `.ngis-ptr-freshness`, `7px` dot + `14px` refresh SVG icon aligned on same centerline). Zero emoji icons in headers.
- Rule 5 — Student Dashboard Welcome Section (No Card): The Student Dashboard welcome section must never be a rounded card. Do not reapply shared card classes, borders, shadows, or a differing background to it. Keep rounded pill styling on the `Main Class` badge and `Other Classes` dropdown only.
- Rule 6 — Responsive Standards & Test Widths (`320, 375, 390, 430, 768, 1024, 1280, 1440, 1920 px`)
- Rule 7 — Regression Tests & Guard Script: Run `python tools/check_ui_rules.py`, `python tests/test_master_mvp_gates.py`, `python tests/test_ngis_select_regression.py`, `python tests/test_student_notebook_regression.py`, `python tests/test_native_mobile_architecture.py`, and `python tools/check_statusbar.py` before any commit touching UI.
