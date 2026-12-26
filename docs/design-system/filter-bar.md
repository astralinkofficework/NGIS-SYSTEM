# Global Filter Bar Design Standard

**Status:** Permanent lock (2026-12-24) · **Authority:** `AGENTS.md` "Global Filter Bar Design Standard"
**Implementation:** `assets/css/global-filter-bar.css` · **Gate:** `py -3.14 tests/test_global_filter_bar.py`

## Reference

The Stitch "Learning Materials" search/filter toolbar: a white rounded outer container on the
`#F7FAF4` page canvas, holding borderless `#F1F5EE` filled control pills (search field, dropdown
filters) and a transparent right-aligned refresh/reset icon button.

## Visual tokens

| Token | Value | Role |
| --- | --- | --- |
| `--fb-container-bg` | `#FFFFFF` | Outer toolbar container |
| `--fb-container-border` | `1px solid #E0E4DE` | Outer container hairline |
| `--fb-container-radius` | `8px` | Outer container corners |
| `--fb-pill-bg` | `#F1F5EE` | Borderless inner control fills |
| `--fb-pill-radius` | `8px` | Inner pill corners |
| `--fb-pill-height` | `36px` | Inner pill height (desktop) |
| `--fb-text` | `#181D19` | Selected values / typed text |
| `--fb-muted` | `#4F5951` | Icons, chevrons, placeholders |
| `--fb-gap` | `10px` | Spacing between pills |
| `--fb-pad-x` / `--fb-pad-y` | `8px` / `6px` | Outer container inner padding |

Dark theme overrides: container `#18231D` / border `#2D3A31`, pill `#223028`, text `#E8F3ED`,
muted `#9FB0A6`.

## Cascade discipline

`layout.js` `_orderTail()` appends managed sheets in fixed order:
`stitch-design.css` → `flat-surfaces.css` → `teacher-spacing.css` → `global-typography.css` →
`global-filter-bar.css` (last). A single `MutationObserver` reacts only to foreign `<link>`/`<style>`
additions so the managed links never ping-pong.

Rules use `:not(#__filter_never__):not(#__stitch_never__):not(#__flat_never__)` to out-specify legacy
`!important` chains and 2-ID flat/box selectors without touching page-level declarations.

## Target families

`.tp-filter-bar`, `.roster-filter-bar`, `.sub-filter-bar`, `.reports-filter-bar`,
`.exw-filter-bar`, `.filter-toolbar`, `.ngis-filter-bar`, `.sa-toolbar`, `.inc-toolbar`,
`.nb-toolbar`, `.ld-toolbar`, `.news-search-bar`, `.sr-toolbar`, `.wktt-toolbar`.

- Search wrapper owns the pill fill; its inner `<input>` is transparent so there is no white halo
  or double border.
- Search grows (`flex: 1 1 auto`); dropdowns and the transparent right-aligned refresh/reset
  button stay compact (`margin-left: auto`).
- `:focus-visible` keeps a 2px `#176B45` outline; `prefers-reduced-motion` removes transitions.

## Responsive behavior

At `<= 767px` the bar wraps with 8px gaps. Nested control wrappers
(`.lesson-filter-controls`, `.roster-desktop-filters`, `.nb-desktop-filters`) and grid-based
filter bars (e.g. the submissions 3-column Tailwind grid forced by `stitch-design.css`) collapse
to a single column so option labels are never clipped, and the refresh button right-aligns.
No horizontal overflow at 320 / 375 / 768 / 1440px.

## Regression gate

`py -3.14 tests/test_global_filter_bar.py` (70 checks) verifies last-sheet order, container and
pill tokens across all five portals, mobile overflow and clipped-select detection, and a width
sweep on the reference page.
