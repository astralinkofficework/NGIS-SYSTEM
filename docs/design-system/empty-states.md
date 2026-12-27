# Global Empty State Design System

**Status:** Permanent lock (2026-12-25) · **Authority:** `AGENTS.md` "Global Empty State System"
**Implementation:** `assets/js/ngis-empty-state.js` (v3.0), `assets/css/global-empty-states.css`, `assets/js/ngis-empty-normalizer.js`
**Gate:** `py -3.14 tests/test_global_empty_states.py`
**Audit:** `docs/audit/global-empty-state-audit.md`

## Objective

No user ever sees a blank table body, unexplained whitespace, a dangling dash, or an API error
presented as an empty dataset. Every empty situation explains **what is missing**, **why**, and
**what to do next** (if anything and permitted).

## Shared component API (`window.NGIS_EMPTY`)

| Method | Use |
| --- | --- |
| `buildHtml(opts)` | Standalone HTML string |
| `buildTableRow(colspan, opts)` | `<tr class="ngis-empty-row"><td colspan="N">…</td></tr>` |
| `buildWidgetEmpty(opts)` | Compact dashboard widget state |
| `buildSectionEmpty(opts)` | Section-level state |
| `render(container, opts)` | Render into a table / tbody / container |
| `renderNoResults(container, opts)` | Search-empty preset (`Clear Search`) |
| `renderError(container, opts)` | Error preset (`Try Again`) |
| `renderRestricted(container, opts)` | Permission-restricted preset (no action) |
| `renderSkeleton(container, opts)` | Loading state (never an empty state) |
| `cellValue(val, type)` | Missing single-cell value; preserves numeric `0` |

Options: `variant`, `size` (`compact`|`regular`), `layout` (`table`|`widget`|`section`),
`key`/`type` (context alias), `entity`, `heading`, `description`, `icon`, `showIcon`,
`actionText`, `actionHref`, `actionEvent`, `actionPermission`, `actionClass`, `actionIcon`,
`secondaryAction`, `colspan`, `onAction` (also accepts legacy `onResetAction`), `data-action`.

## Variants & wording rules

| Variant | When | Title | Action |
| --- | --- | --- | --- |
| `no-data` | dataset genuinely empty | "No <entity> yet" | Create/Add (permission-gated) |
| `search` | search query returned 0 | "No <entity> found" | Clear Search |
| `filter` | filters returned 0 | "No records match these filters" | Clear Filters |
| `error` | API/load failure | "We couldn't load this information" | Try Again |
| `restricted` | no permission | "Access restricted" | none |
| `not-yet` | awaiting future event | "Not available yet" | none |
| `widget`/`section` | compact slot | short single line | optional compact action |

Legacy aliases (`no-results`, `search-empty`, `filter-empty`, `error`, `restricted`, `not-yet`,
`widget`) are normalized to the canonical variants so old callers get correct wording.

## Visual standard

- **Small 20px** Material Symbols Outlined icon (`FILL 0`, `wght 400`, `opsz 24`) inside a 36px soft circle
  (17px icon / 30px circle in compact mode). Never the retired 120px filing-cabinet illustration.
- **Heading** 14px Plus Jakarta Sans 700 (`--es-title` `#29352E`); **description** 12.5px Plus Jakarta Sans
  400 (`--es-desc` `#64746A`); compact mode 13px/12px.
- **Filled buttons** 36px (32px compact), 8px radius, `#176B45` primary / `#F1F5EE` secondary,
  shade-only hover/active states (no lift/scale), `:focus-visible` 2px `#176B45` outline.
- **No card wrapper**: white/transparent surface, no border, no shadow, no nested rounded rectangles.
- **Table row**: full-width centered cell, `colspan` from `thead` count, consistent layout, no fake
  data row, pagination hidden via CSS `:has()`.
- **[`<ngis-empty-state>`](web-component)** custom element and `NGISUI.render*` wrappers preserved.
- Dark theme tokens and `prefers-reduced-motion` supported.

## Auto-normalizer (`ngis-empty-normalizer.js`)

Auto-loaded by `layout.js`; SPA-aware (`ngis:page-ready`, `ngis:navigated`) with a debounced
`MutationObserver`. Upgrades legacy plain-text empty rows (`<td colspan>` with empty keywords and
no interactive children) into canonical `NGIS_EMPTY` rows with correct `colspan`, inferred context
(via `data-page`, `data-id`, or filename), and variant classification:
- `error` → canonical "We couldn't load this information" (**never** leaks raw `error.message`)
- `search` / `filter` / `no-data` / `restricted` / `not-yet` → matching presets
- **Loading / skeleton rows and `aria-busy` containers are never touched.**
- Rows with interactive elements (buttons/links/inputs) are never touched.

## Permissions & real data

All creation/upload actions are gated by `NGIS_EMPTY.userHasPermission()`. Students never see
administrative actions. Empty states never invent placeholder records or statistics, never treat
API errors as empty datasets, and never expose restricted records.

## Regression gate

`py -3.14 tests/test_global_empty_states.py` (69 checks) covers all 7 variants, icon sizing,
colspan, permission gating, secondary actions, `cellValue(0)`, live search-empty, legacy-row
normalization, raw-error suppression, pagination hiding, and 320–1440px responsive overflow
across all 5 portals.
