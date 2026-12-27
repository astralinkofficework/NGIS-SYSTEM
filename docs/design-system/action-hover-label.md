# Table Row Action Hover Labels

**Status:** Permanent lock (2026-12-25) · **Authority:** `AGENTS.md` "Table Row Action Hover Labels"
**Implementation:** `assets/js/action-hover-label.js` + `assets/css/action-hover-label.css`
**Gate:** `py -3.14 tests/test_action_hover_label.py`

## Purpose

Icon-only action buttons in table rows (Preview, Edit, Delete, Replace, Download, Print, etc.)
show a concise text label on hover and keyboard focus so users can identify the action without
guessing the icon.

## Scope (scoped exception to "zero hover popups")

Only icon-only buttons inside table rows qualify:
`td .action-icon-btn`, `td .action-group > button`, `td.table-actions button`,
`.tp-table tbody .action-icon-btn`, `tbody tr .action-icon-btn`.

Navigation, topbar, filter bars, sidebar, and other general UI never show hover popups.

## Text source

`ux-system.js` strips native `title` / `data-tooltip` globally. The canonical source is therefore
`aria-label`, which every `.action-icon-btn` carries. When a label contains ` — ` (used by report
rows as `"Preview report — Student Name"`), only the leading action phrase is displayed.

## Architecture

- **One floating element**: `#ngisActionHoverTip`, appended to `body` with `position: fixed` so
  it escapes `overflow-x: auto` table scroll containers and is viewport-clamped (above the button
  by default, flips below when needed, arrow tracks the button center).
- **Delegated events**: `pointerover`/`pointerout` + `focusin`/`focusout` on `document` — no
  per-button listeners, works for JS-rendered rows and SPA navigation.
- **Dismiss**: pointer leave, focus out, `pointerdown`, `Escape`, `resize`, `ngis:page-destroy`,
  `ngis:before-navigate`. Scrolling repositions a visible label but never cancels a pending show.
- **Styling**: `#29352E` surface, `#FFFFFF` 12px/600 Plus Jakarta Sans text, 6px radius, subtle
  shadow, 8px caret; dark theme inverts to `#E8F3ED` / `#18231D`. `pointer-events: none`,
  `aria-hidden="true"` (accessible name comes from `aria-label`).
- **Touch / reduced motion**: suppressed on touch pointers and `@media (hover: none)`;
  transitions disabled under `prefers-reduced-motion`.

## Regression gate

`py -3.14 tests/test_action_hover_label.py` (33 checks) verifies engine/CSS load, label text,
dark surface, viewport clamping, keyboard focus, Escape dismissal, non-table suppression, and
touch / mobile overflow behavior.
