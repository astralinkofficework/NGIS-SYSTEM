# NGIS Global Motion Design & Microinteraction System

> **Status**: Permanent Design Lock (2026-12-13)  
> **Single Source of Truth**: [`assets/js/motion.js`](../assets/js/motion.js) (`window.NGIS_MOTION`), [`assets/css/interactions.css`](../assets/css/interactions.css), [`assets/css/design-tokens.css`](../assets/css/design-tokens.css), [`assets/css/native-ui.css`](../assets/css/native-ui.css), [`assets/js/native-ui.js`](../assets/js/native-ui.js)

## 1. Design Philosophy
- **Alive on interaction, calm while reading or working.**
- Every motion must improve feedback, spatial continuity, readability, or reversibility.
- Pure white surfaces (`#FFFFFF`), neutral canvas (`#F7F9F7`), NGIS Forest Green (`#176B45`), regular (`400`) and medium (`500`) typography only — strictly **no bold weights**, **no colored hover overlays**, **no radial spotlight glows**, and **no decorative loops**.

## 2. Canonical Motion Tokens (`assets/css/design-tokens.css` & `assets/css/interactions.css`)
| Token | Value | Purpose |
|---|---|---|
| `--ngis-ease-native` / `--ngis-ease-out` | `cubic-bezier(0.22, 1, 0.36, 1)` | Primary deceleration curve |
| `--ngis-dur-press` | `100ms` | Physical button press (`scale: 0.97`) |
| `--ngis-dur-hover` | `150ms–175ms` | Subtle color/border transition |
| `--ngis-dur-menu-in` / `--ngis-dur-menu-out` | `190ms` / `150ms` | Contextual menus & popovers |
| `--ngis-dur-select` | `200ms–240ms` | Sliding tab indicators & icon morphing |
| `--ngis-dur-modal` | `250ms` in / `200ms` out | Centered dialogs & confirmations |
| `--ngis-dur-sidebar` | `270ms` | Interruptible sidebar & drawer slides |
| `--ngis-dur-sheet-in` / `--ngis-dur-sheet-out` | `320ms` / `240ms` | Mobile bottom sheets (`22px` upper radius) |
| FLIP Sorting (`NGIS_MOTION.flipSort`) | `260ms` (cap `<= 60` rows) | Table & list sort transitions |
| Number Counter (`NGIS_MOTION.animateCounter`) | `450ms` (`tabular-nums`) | Summary KPI transitions |
| Undo Toast (`NGISUndo` / `NGISUI.toast`) | `5000ms` | Genuine server-validated reversals only |

## 3. Complete 13-Microinteraction Applicability Matrix

| # | Microinteraction | Decision | Shared Implementation | Applicable Components (All 5 Portals) | Desktop vs Mobile | Accessibility & Restrictions |
|---|---|---|---|---|---|---|
| **01** | **Button Press** | **Implemented** | `motion.js` global pointer delegate + `interactions.css` (`scale: 0.97`, `100ms`) | Primary/secondary/ghost/danger buttons, icon actions, nav items, segmented buttons | Identical tactile scale (`0.97`), zero layout shift | Disabled controls, static boxes, and text inputs excluded. |
| **02** | **Animated Tab Indicator** | **Implemented** | `NGIS_MOTION.initSlidingTabs` (`[data-ngis-sliding-tabs]` `.ngis-seg-indicator`, `240ms`) + protected `64px` `#ngisChipDock` | Weekly/Monthly Calendar tabs, Academic Reports queues, Assignment/Lost & Found filters, segmented controls | Smooth GPU `translate3d` + width slide | Never changes `#ngisChipDock` `64px` height or `48px` active pill. |
| **03** | **Animated Number Counter** | **Implemented** | `NGIS_MOTION.animateCounter(el, target, opts)` (`tabular-nums`, `450ms`, interruptible `rAF`) | Dashboard KPIs, student/class totals, pending/completed counts, notification totals | Continues from current value; never resets to 0 on revisit | Never used on Student IDs, dates, phone numbers, editable marks, or failed loads. Snaps under reduced motion. |
| **04** | **Expanding Cards** | **Implemented** | `student-classes.css` CSS grid-row collapse (`0fr -> 1fr`, `280ms`/`220ms`) + `NGIS_MOTION.expandHeight` | Main Class / Other Classes disclosures, FAQ/accordions, expandable details | Natural height expansion without clipping or leftover gap | Uses `<button aria-expanded aria-controls>` + `inert`; no default `<details>` triangles. |
| **05** | **Magnetic Buttons** | **Intentionally Excluded Globally** | Removed legacy global card `pointermove` lerp in `motion.js` | Excluded from academic actions, tables, nav, destructive buttons, and forms | N/A | Excluded to protect stable layouts, avoid continuous `pointermove` overhead, and keep touch/desktop calm. |
| **06** | **Mouse Spotlight** | **Intentionally Excluded** | Prohibited by `AGENTS.md` | None — strictly prohibited | N/A | Conflicts with NGIS pure-white surface & no-colored-hover-overlay design lock. |
| **07** | **Icon Morphing** | **Implemented** | `NGIS_MOTION.morphIcon` (interruptible WAAPI) + SVG chevron `rotate(180deg)` (`200ms`) | Expand/collapse chevrons, upload-to-checkmark (`upload-feedback.js`), password visibility, menu/close toggles | Identical thin 1.5-stroke SVG transitions | Always updates `aria-label`/`aria-expanded`; never distorts unrelated SVG paths. |
| **08** | **Expanding Buttons** | **Implemented (Opt-in)** | `.ngis-expand-btn` + `.ngis-expand-btn-label` (`220ms`) in `interactions.css` | Isolated desktop quick-create/utility buttons outside dense tables | Expands on hover/focus on `@media (hover: hover) and (pointer: fine)`; always labeled on touch | Never used inside dense table action cells where expansion shifts neighbors. |
| **09** | **Directional Slide Navigation** | **Implemented** | `NGISRouter` + `.ngis-page-exit` / `.ngis-page-enter` / `.ngis-page-exit-back` / `.ngis-page-enter-back` (`16px`, `200–280ms`) | Roster → Student Profile detail, multi-step upload wizard, onboarding, review workflows | Shell stays mounted; no white flash or overlapping views | Preserves browser Back/Forward, direct URLs, filters, and scroll position. |
| **10** | **Animated Sorting (FLIP)** | **Implemented** | `NGIS_MOTION.flipSort(container, mutateFn)` keyed by `data-flip-id` / `data-student-id` (`260ms`, cap `<= 60` rows) | Student Roster, User Management, Teacher directories, Reports, Assignments, Lessons | Smooth First-Last-Invert-Play even across `innerHTML` re-renders | Preserves checkboxes, pagination, focus, and true sort order. Skips `> 60` rows. |
| **11** | **Drag-and-Drop Feedback** | **Implemented** | `teacher-exams-calendar.js` pointer DnD + Timetable Builder + file dropzones | Examination Calendar rescheduling, Admin/Principal Timetable Builder, Bulk Report dropzones | Desktop mouse drag + mobile dedicated grip handle / `Move to Date…` alternative | Enforces backend permissions (Published exams locked); failed saves restore original state. |
| **12** | **Interruptible Animations** | **Mandatory Global** | Cancels prior WAAPI/rAF/timers in `motion.js`, `native-ui.js`, `teacher-exams-calendar.js`, `student-classes.js` | Sidebar, bottom sheets, contextual menus, modals, disclosures, tabs, counters, FLIP sort | Reverses smoothly from current visual state on rapid clicks | Source of truth is always application state, never a temporary animation timer. |
| **13** | **Animated Undo** | **Implemented (Real Backend Only)** | `NGIS_MOTION.removeRecord` + `NGISUndo` (`undo-toast.js`) + `NGISUI.toast` (`showCountdown: true`, `5000ms`) | Reversible Exam reschedule/delete/cancel, reversible grade/submission edits with server ledger | Pure white toast bottom-right (desktop) / above `#ngisChipDock` (mobile) | Strictly prohibited for irreversible operations without real backend reversal & conflict checks. |

## 4. Additional Motion & UX Enhancements
- **Skeleton Loaders**: Match final dimensions to prevent CLS (`assets/components/skeleton.js`).
- **Smooth Image Loading** (`NGIS_MOTION.initImageFade` / `.ngis-img-fade`): `220ms` fade-in once loaded; zero CLS; instant when cached.
- **Reduced Motion (`@media (prefers-reduced-motion: reduce)`)**: Snaps counters, disables slides/scales/shimmers, preserves full functional state and accessible feedback.

## 5. Protected Application Shell
Never apply CSS `transform` permanently to ancestors of `position: fixed` topbars, sidebars, bottom navigation (`#ngisChipDock`), or overlays. Bottom navigation stays locked at `64px` height (`48px` active pill, `24px` icons) and hidden on desktop (`>= 1025px`).

## 6. Permanent Future Development Checklist (12 Steps)
1. Read `AGENTS.md`.
2. Read `docs/MOTION-DESIGN-SYSTEM.md` and `docs/TABLE-DESIGN-SYSTEM.md`.
3. Identify the shared component being modified (`motion.js`, `native-ui.js`, `student-classes.js`, `compact-tables.css`).
4. Verify applicable microinteractions against Section 3 above.
5. Reuse centralized tokens from `assets/css/design-tokens.css`.
6. Preserve protected layout dimensions (`64px` dock, `44px` controls, `52px` rows).
7. Preserve existing backend permissions and academic workflows.
8. Test desktop (`1280–1920px`) and mobile (`320–430px`, portrait + landscape).
9. Test interrupted / rapid repeated interactions.
10. Test `prefers-reduced-motion: reduce`.
11. Run regression gates (`test_motion_system_regression.py`, `test_global_native_ui_regression.py`, `tools/check_statusbar.py`).
12. Update documentation only when legitimately required.
