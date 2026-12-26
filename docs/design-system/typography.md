# Global Font System, Typography & Responsive UI Standard

**Status:** Permanent global standard (`AGENTS.md` § *Global Font System, Typography &
Responsive UI Standard (2026-12-24 — Permanent Lock)*).
**Single source of truth:** `assets/css/global-typography.css`, with tokens in
`assets/css/design-tokens.css` and `assets/css/design-system.css`.
**Canonical font link:** injected once by `assets/js/layout.js` (`#ngisGoogleFonts`) and added
directly to standalone pages that do not load `layout.js`.

## 1. Canonical Google Fonts link

```html
<link id="ngisGoogleFonts" href="https://fonts.googleapis.com/css2?family=Red+Hat+Text:wght@600&family=Instrument+Sans:wght@400;500;600&family=Spline+Sans+Mono:wght@500&family=Plus+Jakarta+Sans:wght@400;500&family=Inter:wght@400;500&family=Kantumruy+Pro:wght@400;500&family=Material+Symbols+Outlined:wght@100..700&display=swap" rel="stylesheet">
```

`layout.js` removes duplicate/conflicting per-page Google Fonts links on boot, preserving a
Cinzel-only link for the institutional school crest (`--font-institutional`, non-interface
artwork).

## 2. Font assignments

| Family / Weight | Role |
|---|---|
| `Red Hat Text` 600 | Main page titles, dashboard titles, main section headings, modal titles |
| `Instrument Sans` 400 | General text, paragraphs, descriptions, input values, table content, helper text |
| `Instrument Sans` 500 | Buttons, form labels, navigation items, tabs, table headings, secondary headings |
| `Instrument Sans` 600 | Card titles, important labels, selected navigation, strong emphasis |
| `Spline Sans Mono` 500 | IDs, user IDs, reference/transaction numbers, technical codes, timestamps |
| `Kantumruy Pro` 400/500 | ALL Khmer text (headings, labels, buttons, tables, notifications, descriptions) |
| `Plus Jakarta Sans` / `Inter` | Optional supporting/fallback families only |
| `Material Symbols Outlined` | Existing icon system where appropriate (SVG `data-ngis-icon` engine remains canonical) |

## 3. Typography tokens

```css
--font-heading: "Red Hat Text", "Kantumruy Pro", sans-serif;
--font-body:    "Instrument Sans", "Kantumruy Pro", sans-serif;
--font-mono:    "Spline Sans Mono", "Kantumruy Pro", ui-monospace, monospace;
--font-khmer:   "Kantumruy Pro", "Noto Sans Khmer", sans-serif;

--text-page-title:    clamp(22px, 0.9vw + 18px, 26px);   /* 26px >=1440px */
--text-section-title: clamp(17px, 0.4vw + 15px, 19px);   /* 19px >=1440px */
--text-card-title:    16px;
--text-body:          14px;
--text-label:         13px;
--text-helper:        12px;
--text-button:        14px;

--weight-regular: 400;  --weight-medium: 500;  --weight-semibold: 600;
--line-height-heading: 1.3;  --line-height-body: 1.5;
--line-height-compact: 1.4;  --line-height-khmer: 1.65;

--space-1: 4px; --space-2: 8px; --space-3: 12px; --space-4: 16px;
--space-5: 20px; --space-6: 24px; --space-8: 32px;
--input-height: 42px; --button-height: 40px; --control-radius: 8px;
```

Legacy token names (`--font-primary`, `--font-data`, `--st-font-display`, `--st-font-body`,
`--st-font-mono`, `--font-size-h1..h4`, `--button-font-size`, `--button-height-md`) are pointed
at the unified scale so all existing token-driven CSS automatically inherits the new system.
`global-typography.css` is appended last by `layout.js` `_orderTail()` so legacy `!important`
font chains cannot override it.

## 4. Khmer & mixed-language handling

- English-first stacks include `"Kantumruy Pro"` as a per-glyph fallback: browsers use
  Instrument Sans / Red Hat Text for Latin characters and Kantumruy Pro for Khmer glyphs in the
  same sentence without misalignment.
- `:lang(km)`, `[lang="km"]`, `[data-lang="km"]`, `.khmer` give pure Khmer blocks Kantumruy Pro
  first and `--line-height-khmer: 1.65` so stacked subscripts never clip or overlap.
- Khmer headings use Kantumruy Pro at weight 500.

## 5. Component normalization

- **Headings:** h1/h2 Red Hat Text 600; h3–h6, card titles Instrument Sans 600.
- **Forms:** label 13px/500, input/select/textarea 14px/400, `--input-height: 42px`,
  `--control-radius: 8px`, consistent placeholder opacity and line-height. Compact filter/table
  toolbars are explicitly excluded to keep approved 36px compact controls.
- **Buttons:** Instrument Sans 14px/500, vertical centering with icons, `vertical-align: middle`.
- **Tables:** `thead th` 13px/600, `tbody td` 14px/400, `vertical-align: middle`, IDs/codes
  use `--font-mono`, `overflow-wrap: anywhere` on cells.
- **Navigation / tabs:** Instrument Sans 13px/500, active/selected 600.
- **Modals / bottom sheets:** Instrument Sans body, Red Hat Text 600 headings; mobile form
  popups retain the approved `NGIS_SHEET` bottom-sheet pattern (`native-ui.css`).
- **Icons:** Material Symbols Outlined and SVG `data-ngis-icon` are protected from inheritance.

## 6. Responsive behavior

Fluid `clamp()` sizing plus breakpoints at `<=767px` (`--text-page-title: 20–23px`,
`--text-section-title: 16–18px`, 44px mobile input touch targets) and `>=1440px`
(26px page title, 19px section title). Verified at 320/375/430/768/1024/1440px with zero
horizontal overflow across all portals.

## 7. Regression gate

```
py -3.14 tests/test_typography_system.py
```
Verifies canonical font link + last-stylesheet order, Google Font loading, unified computed
typography on body/h1/buttons/inputs/table headers/cells, Khmer mixed and `:lang(km)` handling,
absence of heavy weights >=700, alignment and dock dimensions, and no horizontal overflow at
320/375/430/768/1024/1440px across all five portals and standalone pages.
