# Global Typography & UI Standardization — Architecture Audit

Scope: 118 HTML pages under `pages/{student,teacher,admin,principal,shared}`, `index.html`,
88 CSS files, `assets/js/layout.js` (runtime shell injector), `assets/css/design-tokens.css`,
`assets/css/design-system.css`, `assets/css/stitch-design.css`.

## 1. Baseline computed typography (1440px, live browser)

| Portal / Page | Body | H1 | Button | Input |
|---|---|---|---|---|
| student/student.html | Plus Jakarta Sans 14/400/21 | Plus Jakarta Sans 28/500/35 | Plus Jakarta Sans 12.5/500 | Plus Jakarta Sans 14/400 |
| teacher/teacher.html | **Instrument Sans 14/400/20** | **Red Hat Text 26/500/32.5** | Instrument Sans 14/500 | Plus Jakarta Sans 14/400 |
| admin/admin.html | Plus Jakarta Sans 14/400/21 | Plus Jakarta Sans 28/500/35 | Plus Jakarta Sans 12.5/500 | Plus Jakarta Sans 14/400 |
| principal/principal.html | Plus Jakarta Sans 14/400/21 | Plus Jakarta Sans 28/500/35 | Plus Jakarta Sans 12.5/500 | Plus Jakarta Sans 14/400 |
| teacher/teacher-roster.html | Instrument Sans 14/400/20 | Red Hat Text 26/500/32.5 | Instrument Sans 14/500 | Plus Jakarta Sans 14/400 |

**Root cause of split:** 17 pages (Teacher Portal) load the Stitch font link and
`stitch-design.css` (`--st-font-display: Red Hat Text`, `--st-font-body: Instrument Sans`,
`--st-font-mono: Spline Sans Mono`) with `!important`; the other 101 pages load the legacy
`Plus Jakarta Sans + Cinzel + Inter + Kantumruy Pro` link and `design-system.css`
(`--font-primary: Plus Jakarta Sans`, `h1` 28px/500 `!important`, buttons 12.5px).
Inputs are Plus Jakarta Sans everywhere because `design-system.css` forces the body font on
form controls.

## 2. Google Fonts link inventory (11 distinct URLs)

- 98 pages: legacy `Plus Jakarta Sans + Cinzel + Inter + Kantumruy Pro`
- 17 pages: Stitch `Red Hat Text + Instrument Sans + Spline Sans Mono`
- 7 pages: `Plus Jakarta Sans + Inter + Kantumruy Pro`
- 3 + 1 + 1 + 1 + 1 + 1 + 1 + 1: assorted one-off combinations incl. `Manrope`, `Merriweather`,
  `Material Symbols Outlined` variants
- `layout.js` injects no Google Fonts link — fonts are entirely per-`<head>`.

## 3. CSS declaration density

- 2,575 `font-size` declarations across 88 CSS files.
- 17 `font-weight: 700/800/bold` declarations.
- Most common `font-family` values: `inherit` (102), `var(--font-primary)` (36),
  `var(--st-font-body) !important` (31), `var(--font-primary) !important` (26),
  `var(--sans)` (15), `var(--font-body, var(--font-primary)) !important` (13),
  hardcoded `'Plus Jakarta Sans', ...` (≈20).

## 4. Shell / injection architecture

`assets/js/layout.js` injects shell stylesheets (native-ui, ngis-select, mobile-refresh,
upload-feedback, design-tokens, design-system, navbar, bottom-nav, teacher-spacing,
flat-surfaces, stitch-design, skeleton-system) and runs `_orderTail()` via a single
`MutationObserver` so `stitch-design.css → flat-surfaces.css → teacher-spacing.css` stay last.
A new `assets/css/global-typography.css` must be appended as the final managed tail link
so it wins over legacy `!important` font chains without editing 2,575 declarations.

14 HTML pages + `index.html` do **not** load `layout.js` and therefore need the canonical
font link and `global-typography.css` added directly to `<head>`.

## 5. Target unified system

- Canonical Google Fonts `<link>` (single URL, all 7 families + Material Symbols Outlined)
  injected once by `layout.js` and added to the 15 standalone pages.
- `design-tokens.css`: repoint `--font-primary` → Instrument Sans + Kantumruy Pro fallback,
  `--font-data` → Instrument Sans, `--font-heading` → Red Hat Text, `--font-mono` →
  Spline Sans Mono, `--font-khmer` → Kantumruy Pro; add `--text-*`, `--weight-*`,
  `--line-height-*`, `--input-height`, `--button-height`, `--control-radius` tokens with
  responsive `clamp()` values.
- `assets/css/global-typography.css` (last stylesheet): language-aware stacks (per-glyph
  Khmer fallback + `:lang(km)` line-height), heading/body/label/button/table/input/sheet
  typography normalization, spacing & dimension tokens, responsive breakpoints.
- `AGENTS.md`: new permanent section declaring the unified font system as the typography
  authority, superseding earlier Plus Jakarta Sans / weight ≤500 caps while preserving all
  other design rules (colors, icons, spacing, motion, navigation).

## 6. Conflicts to preserve / reconcile

- `stitch-design.css` and `teacher-spacing.css` control Teacher Portal color/spacing/layout —
  keep those intact; only unify typography.
- `design-system.css` forces `h1` 28px/500 `!important` — override to
  `var(--text-page-title)` / `var(--weight-semibold)` in the last stylesheet.
- Material Symbols Outlined icon font stays intact; `data-ngis-icon` SVG engine stays intact.
- Institutional crest font `Cinzel` (`--font-institutional`) is used for school seal/branding
  only — preserve as non-interface artwork per AGENTS.md.
