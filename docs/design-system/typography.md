# Global Typography & Icon System Standard

**Status:** Permanent global standard, superseding the 2026-12-24 font/icon lock by owner approval (2026-12-27 — *Global Typography & Font System — Master Prompt* in `AGENTS.md`).
**Single source of truth:** `assets/css/global-typography.css` (typography) + `assets/js/action-icons.js` & `assets/css/action-icons.css` (icons), with tokens in `assets/css/design-tokens.css` and `assets/css/design-system.css`.
**Canonical font link:** injected once by `assets/js/layout.js` (`#ngisGoogleFonts`) and added directly to standalone pages that do not load `layout.js`.
**No new Tailwind CDN script** is added by this typography system (owner decision); pre-existing per-page Tailwind CDN scripts remain untouched to avoid layout changes.

## 1. Canonical Google Fonts link

```html
<link id="ngisGoogleFonts" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Kantumruy+Pro:wght@400;500;600;700&family=Material+Symbols+Outlined:opsz,wght,FILL@20..48,100..700,0..1&display=swap" rel="stylesheet">
```

`layout.js` removes duplicate/conflicting per-page Google Fonts links on boot, preserving a Cinzel-only link for the institutional school crest (`--font-institutional`, non-interface artwork).

## 2. Font assignments

| Family / Weight | Role |
|---|---|
| `Plus Jakarta Sans` 700–800 | Main page titles (`h1` 700), important numbers/statistics (`600–800`, `strong` 800) |
| `Plus Jakarta Sans` 700 | Section headings (`h2`), table headers (`600–700`) |
| `Plus Jakarta Sans` 600–700 | Card titles (`h3`–`h6`) |
| `Plus Jakarta Sans` 600 | Subheadings, buttons, badges/status labels, navigation labels (`500–600`) |
| `Plus Jakarta Sans` 500–600 | Form labels |
| `Plus Jakarta Sans` 400 | Normal paragraphs, descriptions/helper text, secondary information, table content (`400–500`), input text (`400–500`), body default |
| `Kantumruy Pro` 400–700 | ALL Khmer text and per-glyph Khmer fallback inside mixed English+Khmer sentences |
| `Cinzel` | Institutional crest / branding artwork only (non-interface) |
| `Material Symbols Outlined` | **Single global application icon font** (`FILL 0`, `wght 400`, `opsz 24`) |

## 3. Typography tokens

```css
--font-heading: "Plus Jakarta Sans", "Kantumruy Pro", sans-serif;
--font-body:    "Plus Jakarta Sans", "Kantumruy Pro", sans-serif;
--font-mono:    "Plus Jakarta Sans", "Kantumruy Pro", ui-monospace, monospace;
--font-khmer:   "Kantumruy Pro", "Plus Jakarta Sans", sans-serif;
--font-icon:    "Material Symbols Outlined";

--weight-regular: 400;  --weight-medium: 500;  --weight-semibold: 600;
--weight-bold: 700;     --weight-extrabold: 800;
--line-height-heading: 1.3;  --line-height-body: 1.5;
--line-height-compact: 1.4;  --line-height-khmer: 1.65;
```

Legacy token names (`--font-primary`, `--font-data`, `--st-font-display`, `--st-font-body`, `--st-font-mono`, `--font-size-h1..h4`, `--button-font-size`, `--button-height-md`) point at the unified scale so token-driven CSS inherits the system automatically. `global-typography.css` is appended last by `layout.js` `_orderTail()`.

## 4. Khmer & mixed-language handling

- English-first stacks include `"Kantumruy Pro"` as a per-glyph fallback: browsers use Plus Jakarta Sans for Latin characters and Kantumruy Pro for Khmer glyphs in the same sentence without misalignment.
- `:lang(km)`, `[lang="km"]`, `[data-lang="km"]`, `.khmer` give pure Khmer blocks Kantumruy Pro first and `--line-height-khmer: 1.65` so stacked subscripts never clip or overlap.
- Global font guards explicitly exclude icon spans, `:lang(km)` elements, `[data-icon-preserve-fill]`, `.ngis-crest`, and SVG geometry.

## 5. Component normalization

- **Headings:** `h1`/`h2` Plus Jakarta Sans 700; `h3`–`h6`, card titles 600–700.
- **Forms:** label 13px/500–600, input/select/textarea 14px/400–500, `--input-height: 42px`, `--control-radius: 8px`. Compact filter/table toolbars are excluded to keep approved 36px compact controls.
- **Buttons:** Plus Jakarta Sans 14px/600, vertical centering with icons, `vertical-align: middle`.
- **Tables:** `thead th` 13px/700 (600–700 allowed), `tbody td` 14px/400, `vertical-align: middle`, `overflow-wrap: anywhere` on cells.
- **Navigation / tabs:** Plus Jakarta Sans 13px/500–600.
- **Modals / bottom sheets:** Plus Jakarta Sans body and 700 headings; mobile form popups retain the approved `NGIS_SHEET` bottom-sheet pattern (`native-ui.css`).
- **Icons:** `[data-ngis-icon]`, legacy font glyphs (`.ph`, `.mi`, `.material-icons`), and inline 24×24 interface SVGs are normalized centrally by `action-icons.js` (`NGIS.icon`, `NGIS.hydrate`, `NGIS.normalize`, `NGIS.normalizeInlineSvgs`) into Material Symbols Outlined ligatures. Non-interface artwork (illustrations, avatars, progress rings, animated check draws, school crests, `data-icon-preserve-fill`) is preserved.

## 6. Responsive behavior

Fluid `clamp()` sizing plus breakpoints at `<=767px` (`--text-page-title: 20–23px`, `--text-section-title: 16–18px`, 44px mobile input touch targets) and `>=1440px` (26px page title, 19px section title). Verified at 320/375/430/768/1024/1440px with zero horizontal overflow across all portals.

## 7. Regression gate

```
py -3.14 tests/test_typography_system.py
```
Verifies canonical font link + last-stylesheet order, Google Font loading, unified computed typography on body/h1/buttons/inputs/table headers/cells, Khmer mixed and `:lang(km)` handling, absence of weights > 800, alignment and dock dimensions, and no horizontal overflow at 320/375/430/768/1024/1440px across all five portals and standalone pages.
