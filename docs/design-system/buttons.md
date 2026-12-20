# NGIS Global Filled-Button Design System

**Status:** Permanent lock (2026-12-20). Applies to Student, Teacher, Admin, Principal, Super Admin and Shared portals.
**Authority:** [`AGENTS.md`](../../AGENTS.md) → "Global Filled-Button Design System (2026-12-20 — Permanent Lock)".
**Implementation:** [`assets/css/design-tokens.css`](../../assets/css/design-tokens.css), [`assets/css/ngis-buttons.css`](../../assets/css/ngis-buttons.css), [`assets/css/design-system.css`](../../assets/css/design-system.css), [`assets/js/layout.js`](../../assets/js/layout.js).
**Regression gate:** [`tests/probe_filled_buttons.py`](../../tests/probe_filled_buttons.py).

---

## 1. Objective

Every button in NGIS-SYSTEM has a deliberate, clearly defined visual background in its normal state. The application must look clean, modern, premium and professional. Buttons are not transparent chrome that becomes colored on hover, and icons never sit on a colored circular hover overlay. This is a centralized design system, not per-page CSS.

## 2. Audit & root cause

`scratch/audit_buttons.py` performed an empirical `getComputedStyle()` audit (including pseudo-elements and real `hover()` deltas) over representative pages of all portals at 1440×900.

| Metric | Before | After |
| --- | --- | --- |
| Buttons inspected | 293 | 334 (12 portals, expanded gate) |
| Unfilled (transparent normal state) | 150 | 0 (12 documented exceptions) |
| Circular / pill buttons or overlays | 13 | 0 |
| Gradient buttons | 0 | 0 |
| Hover background deltas | 93 | shade-only, no overlays |
| Hover shape changes (lift/scale) | present | 0 |
| Browser errors | 0 | 0 |

**Root causes identified**

1. Icon/chrome/ghost controls (`.ngis-nav-btn`, `.htb-ctrl-btn`, `.action-icon-btn`, `.exam-nav-arrow`, `.hpd-head-action`, tabs, `.ui-select-trigger--ghost`, …) were declared `background: transparent` / `background: none` in `ui-cleanup.css`, `app.css`, `hero.css`, `navbar.css`, `ngis-select.css` and numerous page-local stylesheets, and only gained a tinted (often circular) background in `:hover`.
2. `assets/css/interactions.css` applied a global hover lift/scale (`translate3d(0, -1.5px, 0) scale(1.01)`, `scale(1.06)` on icon-only controls) to the same button families.
3. `assets/js/hero.js` injects a late `<style>` with `padding: 0` on `.hpd-head-action`, leaving "Mark all read" with a 16px-high hit area.
4. `assets/js/ngis-pagination.js` structurally classified the exam calendar's icon-only prev/next month arrows as a pagination bar and injected `Previous` / `Next Page` text into 36px buttons, which overflowed and overlapped the month/year label on every viewport.
5. Legacy `!important` resets with high specificity (e.g. `html body #sidebar.sidebar …`) and load order meant a simple shared rule could not win the cascade.

**Fixes:** one token source + one normalization layer appended last, explicit selector lists, ID-specificity guards where needed, a global hover-shape invariant, restoration of the compact touch target, and a content-navigation exclusion in the pagination classifier.

## 3. Tokens (single source of truth)

All tokens live in `assets/css/design-tokens.css`. Dark-theme overrides are in the same file's `[data-theme="dark"]` block, so normalized controls stay correct in both themes.

| Token | Light | Purpose |
| --- | --- | --- |
| `--button-primary-bg` / `-hover` / `-active` / `-text` | `#176B45` / `#125638` / `#0D4029` / `#FFFFFF` | Semantic primary, derived from the approved Forest Green |
| `--button-secondary-bg` / `-hover` / `-active` | `#F0F4F1` / `#E4ECE6` / `#D4E0D7` | Neutral filled surface for chrome, icon, ghost, tab and toolbar controls |
| `--button-secondary-border` / `-text` | `#D5E0D8` / `var(--color-text)` | 1px border and readable label color |
| `--button-danger-bg` / `-hover` / `-active` / `-text` | `#DC2626` / `#B91C1C` / `#991B1B` / `#FFFFFF` | Destructive actions |
| `--button-disabled-bg` / `-text` | `#EBEFEA` / `#8FA095` | Disabled filled surface |
| `--button-radius` / `--button-radius-compact` | `8px` / `6px` | Standard / icon-only radius — never a pill |
| `--button-font-size` / `--button-font-weight` | `13px` / `500` | Global 500 weight cap |
| `--button-height-lg/md/sm/icon/icon-sm` | `44 / 40 / 32 / 36 / 30 px` | Sizing scale |
| `--button-state-duration` | `150ms` (`--ngis-dur-hover`) | Shade transition only |
| `--button-focus-ring` | `0 0 0 2px #FFFFFF, 0 0 0 4px #176B45` | Focus token; normalization uses a 2px outline |

No new accent colors were introduced. Green, neutral surfaces and semantic danger all come from the existing approved palette.

## 4. Semantic classes

- **Existing filled variants** stay untouched visually: `.btn-primary`, `.ngis-btn-primary`, `.tp-btn-primary`, `.btn-secondary`, `.btn-danger`, `.btn-success`, `.btn-warning`, `.btn-utility`, `.btn-soft`, `.btn-neutral`, `.btn-outline`, `.exed-btn-*`, `.ngis-pag-*`, `.tp-*`, `.status-badge`.
- **Normalized families** (explicit list in `ngis-buttons.css`): nav/topbar chrome, hamburger and icon buttons, ghost/transparent buttons, popover and dialog close buttons, sidebar collapse, calendar navigation, tabs, select/dropdown triggers, toolbar and page buttons, action links. They all use the filled secondary surface.
- **New utilities**: `.btn-compact` (32px height, 12px padding, compact radius) and `.btn-disabled` (filled disabled surface, `pointer-events: none`).
- **Adding a control**: use an existing semantic class. If a genuinely new transparent family appears, add its selector to the explicit lists in `ngis-buttons.css` — never patch a page stylesheet with `background-color`, never add a second button system.

## 5. Interaction-state matrix

| State | Background | Shape / decoration | Input behavior |
| --- | --- | --- | --- |
| Normal | Filled (`--button-secondary-bg` or semantic variant) | 8px radius (6px compact), 1px border, no shadow, no gradient | — |
| Hover | Subtle darker shade (`--button-secondary-hover`) | `transform: none`, `translate: none`, `scale: 1`; no pseudo overlay, no ripple, no glow | works normally |
| Active / pressed | `--button-secondary-active` | at most `scale(0.98)` | press feedback only |
| Focus-visible | unchanged filled surface | 2px `#176B45` outline, 2px offset, no box-shadow | keyboard reachable |
| Disabled | `--button-disabled-bg` / `-text` | no transform, `opacity: 1` | `pointer-events: none`, `cursor: not-allowed` |
| Loading (`[aria-busy="true"]`, `.is-loading`) | filled background preserved | compact radius, shared spinner aligned | duplicate submits blocked |
| Reduced motion | same surfaces | transitions disabled via `prefers-reduced-motion` | — |

`html body :is(button, [role="button"], a.btn, a.button, input[type="button"], input[type="submit"]):not(:active):not(:disabled):hover` neutralizes the legacy hover lift/scale globally; `:active` is excluded to keep the subtle press feedback.

## 6. Shape and dimensions

- Radius: 8px standard, 6px compact icon-only. `50%`, `9999px` and radius ≥ half the short side are forbidden for buttons.
- Heights: 44 / 40 / 32 / 36 / 30px from the token scale; mobile touch targets are never reduced (`.hpd-head-action` was raised from 16px to a real 30px compact hit area).
- Typography: 13px, weight 500, no oversized pill controls, no excessive letter spacing.

## 7. Portal coverage & documented exceptions

Verified portals: Student (dashboard, assignments, lost & found), Teacher (dashboard, exams, roster, reports), Admin (dashboard, users-students), Principal (dashboard, exams), Shared (announcements). The normalization layer is injected for every page through `layout.js`, so all 122 HTML pages inherit it; `design-system.css` also imports it directly.

**Only allowed exceptions** (allowlisted in `tests/probe_filled_buttons.py` `exception()`):

- native-style borderless Back chevrons (`AGENTS.md` native UI rule 2);
- bottom dock / chip navigation (approved active pill in `bottom-nav.css`);
- canonical numbered pagination (`AGENTS.md` Pagination Design Standard);
- full-width list/navigation rows, sidebar nav links, `.nav-subgroup-label` (repeated high-specificity transparent resets cause a white→transparent flicker if overridden);
- active sliding-pill tabs whose surface is the green slider behind them.

Adding an exception requires updating this document and the probe allowlist.

## 8. Responsive verification

`tests/probe_filled_buttons.py` checks horizontal overflow, clipped button text and touch-target geometry at **320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920px** on the Teacher Exams, Student dashboard and Admin dashboard pages, plus computed-style checks on 12 pages at 1440×900. Result: 146/146 checks passed, zero page errors.

Before/after evidence: `scratch/button-audit/before-*.png` vs `after-*.png` (desktop Student/Teacher/Admin) and `after-mobile-{student,teacher,admin}.png` (390×844). Desktop captures use the same 1440×900 viewport and auth context as `scratch/audit_buttons.py --shots`; the probe regenerates the "after-" set with `--shots`.

Visually confirmed: topbar chrome icons now show subtle filled neutral surfaces with 1px borders; inactive tabs are compact filled rectangles instead of transparent labels; calendar month arrows and the year selector are filled, compact and no longer overlap; primary green buttons, KPI cards, tables and bottom navigation are visually unchanged.

## 9. Regression gates

```bash
py -3.14 tests/probe_filled_buttons.py            # 146/146
py -3.14 tests/probe_filled_buttons.py --shots    # + before/after screenshots
py -3.14 tests/probe_pagination.py                # 0/20 pages with issues
py -3.14 tests/probe_lost_found_marketplace.py    # 296/296
py -3.14 tests/probe_status_badges.py             # 0 violations
py -3.14 tests/check_ux_copy.py                   # 9/9
py -3.14 tests/test_teacher_exams_panel_regression.py --base http://127.0.0.1:3000  # 219/219
py -3.14 tests/test_teacher_published_exam_management.py  # 24/24
py -3.14 tests/test_exam_drag_drop_reschedule.py          # 64/64
```

Browser suites must run **sequentially**: `security_api.py` applies `auth_ip_limit: 30` `/api/auth/*` requests per minute per IP, so concurrent/back-to-back suites can produce infrastructure-only HTTP 429 console noise.

## 10. Permanent "do not" list

- Do not add transparent buttons whose only color appears on hover.
- Do not add circular/pill backgrounds, colored circular hover overlays behind icons, ripples, expanding circles or glow effects.
- Do not add gradients, hover lift/scale, oversized pill controls or excessive radius.
- Do not patch individual pages with `background-color`; extend the shared explicit selector lists.
- Do not widen the exception list without documenting it and updating the probe.
- Do not let the pagination normalizer retag content navigation (calendar month arrows) as pagination.
- Do not claim the button system is verified without running the probe and visually reviewing the before/after screenshots.
