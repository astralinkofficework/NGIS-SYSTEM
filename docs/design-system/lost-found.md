# NGIS Design System — Lost & Found Marketplace (v2.0)

> **Scope**: `pages/student/student-lost-found.html` and `pages/teacher/teacher-lost-found.html`.
> **Canonical assets**: [`assets/js/lost-found-view.js`](../../assets/js/lost-found-view.js), [`pages/student/css/student-lost-found.css`](../../pages/student/css/student-lost-found.css), [`pages/student/js/student-lost-found.js`](../../pages/student/js/student-lost-found.js).
> **Related standards**: [`AGENTS.md`](../../AGENTS.md) “Lost & Found Photo-First Marketplace (v2.0 — Permanent Lock)”, [`native-mobile.md`](native-mobile.md), [`dropdowns-and-class-display.md`](dropdowns-and-class-display.md).

## 1. Information architecture

The page is a compact application view, not an administrative dashboard. Its only blocks are:

1. `Lost & Found` icon + title and one primary **Report Item** button.
2. One compact toolbar: search, campus, sort, grid/list switch; mobile replaces secondary selects with a filter button.
3. Horizontally scrollable icon category strip.
4. `All Items | Lost | Found` segmented control and one result count.
5. Photo-first item grid.
6. Existing pagination.

Never reintroduce a promotional hero, subtitle, decorative photo collage, statistics cards, oversized filter card, repeated counts, visual freshness chip, or duplicate reporting buttons.

## 2. Header and reporting

- Header height is compact (`~52px`) on a white/neutral surface, with the thin outlined `lostFound` SVG icon and 26px desktop / 23px mobile title at weight 500.
- A **single** primary button opens a chooser:
  - Desktop: `NGIS_MENU.open()` with `Report Lost Item` and `Report Found Item`.
  - Mobile/tablet (`<= 1024px`): `NGIS_SHEET` native bottom sheet with the same two options.
- Both options call the existing `/api/lost-found` and `/api/lost-found/upload` workflows. No permission or data path is bypassed.

## 3. Toolbar and categories

- Desktop uses approved `NGISSelect` filters (`All Campuses`, `Newest First`, `Oldest First`, `Name (A–Z)`).
- Mobile keeps a full-width 16px search field and a filter icon button; campus and sort move into `NGIS_SHEET.openFilters()`.
- The category strip is `40px` tall, icon-led, compact, and horizontally scrollable **only within the strip**. Page-level horizontal overflow is always zero.
- The active category uses NGIS green (`#176B45`) with soft green fill; hover never applies a colored overlay.

## 4. Cards and images

- Card media is `1:1` with a `10–12px` radius, subtle border, no shadow, and equal grid alignment.
- Card content is limited to status pill, title (max two lines), and `Location · Date`.
- Lost `#C62828`, Found/Returned `#176B45`, Pending Review `#967000`.
- The whole card is the click target with keyboard support.
- Stored Unsplash URLs are resolved to cached local copies in `assets/images/lostfound/`; the data record is not modified.
- A genuinely missing or failed image shows a category-relevant thin SVG icon and a small `No photo` label. The eye icon is prohibited. Real reports never receive invented photographs.

## 5. Container-aware grid

`.lf-shell` declares `container-type: inline-size; container-name: lf-shell`. The grid responds to available content width, so opening/closing the desktop sidebar reflows it:

| Content width | Columns |
|---|---:|
| extremely narrow (`<= 288px`) | 1 |
| phone | 2 |
| `>= 620px` | 3 |
| `>= 980px` | 4 |
| `>= 1380px` | 5 |

## 6. Details and forms

- Desktop detail: centered, `<= 880px`, content-height with `90dvh` cap, photo left / information right, one Close control. Items without a photo switch to a single-column `<= 560px` layout with no empty image panel.
- Mobile detail: `NGIS_FULLVIEW`, native Back header, photo on top when available, natural vertical scroll, safe-area padding, bottom dock hidden, and prior filters/scroll preserved.
- Information order: status → title → location → campus → reported date/time → reference → description → return/collection instructions.
- Report form: 44px inputs, fixed header/footer where necessary, existing preview/replace/remove/validation, `Uploading… → success/error` states. Mobile uses full-screen native sheet with keyboard and safe-area handling.

## 7. Motion and states

- Use shared motion tokens: 100–150ms press, 150ms hover/filter, 190ms modal/sheet, 240ms segmented slider; all interruptible and disabled under `prefers-reduced-motion`.
- Skeletons match the real card geometry. Empty, no-results, data-error and image-error states are compact and truthful; no false empty state while loading and no fabricated success.

## 8. Regression gate

Run `python tests/probe_lost_found_marketplace.py`. It verifies both portals at `320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920px`, stable IDs, filters, report menu/sheet, detail views, image fallbacks, pagination and source guards for retired markup.
