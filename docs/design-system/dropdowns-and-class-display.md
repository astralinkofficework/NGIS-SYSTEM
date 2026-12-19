# NGIS Design System — Dropdowns & Student Class Display Architecture (v3.0)

> **Scope**: Student Portal, Teacher Portal, Admin Portal, Principal Portal, Super Admin Portal, and all Shared UI components.  
> **Single Source of Truth**: [`assets/js/student-classes.js`](../../assets/js/student-classes.js) (`window.NGISStudentClasses` v3.0), [`assets/css/student-classes.css`](../../assets/css/student-classes.css) (v3.0), [`assets/js/native-ui.js`](../../assets/js/native-ui.js) (`window.NGIS_MENU`, `window.NGIS_SHEET`), and [`assets/css/native-ui.css`](../../assets/css/native-ui.css).

---

## 1. Academic Class Display Rules (Non-Negotiable)

1. **Main Class Priority**: A student's **Main Class** is always displayed as the primary class across general identity views (rosters, profiles, directories, dashboards, headers, preview popups).
2. **Additional Classes Secondary**: **Other Classes** are always secondary and displayed via the centralized `NGISStudentClasses` disclosure/popover component.
3. **Never Promote Additional Classes**: When a student has no Main Class assigned, display `Main class not assigned` (never auto-promote an Additional Class into the Main Class slot).
4. **Department-Specific Contexts**: Inside department/class-filtered views (e.g., Teacher Roster filtered to English Grade 11B), render the student's actual enrollment for that department via `NGISStudentClasses.contextHtml(student, classId)` without an `Other Classes` toggle.
5. **Empty State**: When a student has `0` additional classes, hide the `Other Classes` trigger completely (never show `Other Classes (0)`).

---

## 2. Context-Aware Presentation Matrix

Never force one identical dropdown widget onto every layout. `NGISStudentClasses` automatically chooses the right presentation based on viewport and container context:

| Context | Viewport | Component Mode | Behavior |
| --- | --- | --- | --- |
| **Data Tables** (`variant: 'table'`) — Roster, Admin/Principal Student Directories, Dashboard Hero / Grade Info | Desktop (`>= 768px`) | **Body-mounted Anchored Popover** (`.ngis-oc-popover`) | Opens beneath trigger (`220–300px` wide, max-height `320px`); auto-flips above when near viewport bottom; zero row-height jump; zero clipping by `overflow-x: auto`. |
| **Student Profile / Preview Popup / Summary Cards** (`variant: 'profile'`, `'popup'`, `'summary'`) | Desktop & Mobile (`1–3` items) | **Smooth Inline Expandable Section** (`.ngis-oc-collapse`) | Expands directly beneath Main Class (`210–240ms` smooth height/opacity transition); structured rows with academic SVG icon + Department + Class. |
| **Mobile Short Lists** (`1–3` additional classes) | Mobile (`<= 767px`) | **Smooth Inline Expandable Section** | `44px` minimum touch target trigger; avoids full-screen popups for 1–3 items. |
| **Mobile Long Lists** (`4+` additional classes) or `mobileMode: 'sheet'` | Mobile (`<= 767px`) | **Native Bottom Sheet** (`window.NGIS_SHEET`) | White sheet, `22px` top corners, drag handle, title `Other Classes`, close button, scrollable rows, bottom safe area, hides `#ngisChipDock`, locks scroll. |
| **Interactive Class Selection** (`NGISStudentClasses.openClassSelector()`) | Desktop / Mobile | **Selection Menu / Sheet** (`NGIS_MENU` / `NGIS_SHEET`) | Displays `#176B45` checkmark beside selected class; keyboard Arrow/Home/End/Enter/Escape navigation. |
| **Compact Headers / Topbar Dropdowns / Subbars** (`data-main-compact`) | All | **Single-Line Compact Label** | Renders `Grade 10A · Khmer Studies Department` with no nested dropdown button. |

---

## 3. Visual & Dimensional Tokens

### Trigger Button (`.ngis-oc-toggle`)
- **Surface**: `#FFFFFF`, border `1px solid #DDE5E0`, `border-radius: 8px`, zero box-shadow, zero negative margins (flush left with Main Class).
- **Hover**: Neutral `#F7F9F7` surface, `#C5D2CA` border (no green hover washes).
- **Expanded / Active**: `#176B45` crisp border; chevron rotates `180deg` (`180ms cubic-bezier(0.22, 1, 0.36, 1)`) and turns `#176B45`.
- **Dimensions**:
  - Standard (profile, popup, summary): `min-height: 36px`, `padding: 0 12px`, `font-size: 13px`.
  - Compact table cell (desktop): `min-height: 34px`, `padding: 0 10px`, `font-size: 12.5px`.
  - Mobile (`<= 767px`): `min-height: 44px`, `padding: 0 12px`, `font-size: 13.5px`.
- **Icon**: Thin `16×16` outlined SVG chevron (`stroke-width="1.5"`).
- **Typography**: Regular (`400`) and Medium (`500`) only — **never bold (`>= 600`)**.

### Class Rows (`.ngis-oc-item`)
- Small `16×16` thin outlined academic graduation-cap SVG icon (`stroke-width="1.5"`, `#64746A`, transparent surface).
- Compact 2-column horizontal alignment (`Department` left, `Grade` right) with `flex-wrap: wrap` and `min-width: 0` so long names wrap cleanly without overlapping.
- `min-height: 48px` (popover/inline) / `52px` (mobile sheet), separated by `1px solid #EEF2EF` horizontal dividers.
- Zero random department colors, zero oversized individual cards, zero decorative badges.

### Anchored Floating Popover (`.ngis-oc-popover`)
- Mounted on `document.body` (`position: fixed`, `z-index: var(--ngis-z-menu, 980)`).
- Width: `min-width: 220px`, preferred `284px`, `max-width: calc(100vw - 24px)`.
- Height: `max-height: 320px` (dynamically clamped to available space above or below trigger).
- Border radius: `12px`, border `1px solid #E1E9E3`, subtle elevation shadow.

---

## 4. Open / Close Lifecycle & Global Clipping Protection

Both `NGISStudentClasses` popovers and `NGIS_MENU` enforce:
1. **Single-Open Policy**: Opening any floating popover or contextual menu closes any other active popover/menu.
2. **Capture-Phase Scroll Tracking**: Listening to `document.addEventListener('scroll', ..., true)` keeps popovers anchored when inner tables (`.overflow-x-auto`) scroll and closes them automatically if the trigger leaves the viewport.
3. **Viewport Flip & Clamping**: Automatically flips above the trigger when insufficient space exists below; clamps `left` and `max-height` inside the viewport with `12px` edge padding.
4. **Navigation Cleanup**: Automatically closes all popovers, menus, and mobile sheets on `popstate`, `hashchange`, `ngis:navigate`, and `ngis:page-destroy` — zero stale overlays or leaked scroll locks (`body.ngis-sheet-open`).
5. **Keyboard & Focus**: `Escape` closes and restores focus to the trigger button; read-only rows use non-interactive `<li role="listitem">` elements so clicking inside read-only lists never mutates student enrollments.
6. **Reduced Motion**: `@media (prefers-reduced-motion: reduce)` disables all transitions instantaneously.

---

## 5. Usage Examples

```javascript
// 1. Standard desktop table cell (anchored popover on desktop, inline/sheet on mobile)
NGISStudentClasses.html(student, { variant: 'table', live: false });

// 2. Student Profile / Preview Popup (inline expandable beneath Main Class)
NGISStudentClasses.html(student, { variant: 'profile', live: false });
NGISStudentClasses.html(student, { variant: 'popup', live: false });

// 3. Department-specific filtered context (shows actual department enrollment only)
NGISStudentClasses.contextHtml(student, selectedClassId, { variant: 'table' });

// 4. Interactive Class Selection Menu (distinct from read-only Other Classes)
NGISStudentClasses.openClassSelector({
  trigger: buttonEl,
  classes: student.classAssignments,
  selectedClassId: currentClassId,
  title: 'Select Class',
  onSelect: function (cls) { /* handle selection */ }
});
```

```html
<!-- 5. Compact single-line student header / topbar / subbar -->
<span data-ngis-student-classes="self" data-main-compact>Main class not assigned</span>
```

---

## 6. Global Custom Select Dropdown System (`NGISSelect` v1.0)

> **PERMANENT RULE**: Never render unstyled OS-native HTML `<select>` popups anywhere in NGIS-SYSTEM. Every single-select `<select>` across all portals, modals, drawers, and filter bars is automatically upgraded by [`assets/js/ngis-select.js`](../../assets/js/ngis-select.js) + [`assets/css/ngis-select.css`](../../assets/css/ngis-select.css) (auto-loaded via `assets/js/layout.js` and included directly on standalone pages without `layout.js`).

### Architecture & Namespace Isolation
- **Collision-Free Namespace**: Uses `.ngis-dd*` (`.ngis-dd`, `.ngis-dd-trigger`, `.ngis-dd-popover`, `.ngis-dd-sheet`, `.ngis-dd-option`, `.ngis-dd-search`) so it never collides with legacy `.ngis-select` native-select utility rules in `assets/css/design-system.css`.
- **Two-Way Native Sync**: Preserves the underlying `<select>` inside `.ngis-dd` (`.ngis-dd-native`, `opacity: 0; pointer-events: none; tabindex="-1"; aria-hidden="true"`) so native `<form>` submission, `FormData`, `change`/`input` listeners, programmatic `select.value = ...` / `selectedIndex` updates, form `reset`, and async `<option>` mutations (`MutationObserver`) remain 100% synchronized.
- **Trigger Variants**: Automatically mirrors pill (`.ngis-dd--pill`), subtle filter (`.ngis-dd--subtle`), compact toolbar (`.ngis-dd--compact`), and borderless year/header (`.ngis-dd--ghost`) selects, plus full-width form fields (`.is-block`) and dynamic hidden/disabled states.
- **Visual Spec**:
  - Trigger: `#FFFFFF` surface, `1px solid #DCE5DF`, `10px` radius (`9999px` pill), `40px` desktop / `>= 44px` mobile touch height, thin `16×16` outlined SVG chevron (`stroke-width="1.5"`) rotating `180deg`, soft `#176B45` focus ring.
  - Desktop Popover (`>= 640px`): body-mounted (`position: fixed`, `z-index: var(--ngis-z-menu, 980)`), `6px` detached gap, `12px` radius, soft elevation shadow, fade + scale transition, smart viewport collision flip (`.is-above`), thin `5px` custom scrollbar, max-height `340px`.
  - Options: `>= 40px` desktop / `>= 48px` mobile rows, soft sage hover (`#F2F7F4`), selected emerald tint (`#E8F3ED`) with `#176B45` medium text (`font-weight: 500` — strictly NO bold) + thin outlined SVG checkmark (`✓`). **Zero OS-default blue highlight.**
  - **Built-in Search (`8+` options)**: Automatically displayed whenever a select has 8 or more options (e.g., Subjects, Categories, Fonts/Sizes), marked `data-ngis-search-skip="true"` to avoid duplicate clear controls.
  - **Mobile Native Bottom Sheet (`< 640px`)**: Slide-up white sheet (`22px` top corners), drag handle with swipe-down dismissal, derived field title, close button, optional search (`8+` items), `env(safe-area-inset-bottom)` clearance, scroll lock & `#ngisChipDock` hiding via `body.ngis-dd-sheet-open`.
  - **Overlay Coordination**: Single-open lifecycle synchronized with `NGIS_MENU`, `NGIS_SHEET`, and `NGISStudentClasses`; closes cleanly on `Escape`, outside click, `popstate`, `hashchange`, `ngis:navigate`, and `ngis:page-destroy`.

---

## 7. Verification & Regression Gates

- Run `python tests/test_ngis_select_regression.py` (verifies global `<select>` replacement across Student, Teacher, Admin, Principal, and standalone modal pages; desktop popover + 8+ search + keyboard nav + bottom-edge flip + programmatic sync + mobile bottom sheet + zero overflow across 10 viewports `320px–1920px`).
- Run `python tests/test_student_classes_component.py` (covers 10 viewports `320px–1920px`, desktop anchored popover flip/clamping, zero table row-height shift, mobile inline + `4+` bottom sheet, read-only immutability, single-open, Escape focus restore, long department names, SPA navigation cleanup, keyboard navigation, and zero horizontal overflow).
- Run `python tests/test_global_native_ui_regression.py` and `python tools/check_statusbar.py`.
