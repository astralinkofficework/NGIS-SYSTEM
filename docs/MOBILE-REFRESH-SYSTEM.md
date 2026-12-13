# NGIS-SYSTEM — Global Mobile Pull-to-Refresh & Content Reconciliation Standard (Permanent Lock)

> **Status**: Permanently Locked · Applies across all 5 portals (**Student**, **Teacher**, **Principal**, **Admin**, **Super Admin**) + **Shared** views.
> **Single Source of Truth**: [`assets/js/mobile-refresh.js`](../assets/js/mobile-refresh.js) + [`assets/css/mobile-refresh.css`](../assets/css/mobile-refresh.css) (auto-loaded globally via `assets/js/layout.js`) + tokens in [`assets/css/design-tokens.css`](../assets/css/design-tokens.css).
> **Regression Gate**: `python tests/test_mobile_refresh_regression.py`

---

## 1. Three Mandatory Reference-Video Rules

1. **Respond at Once**: Touch pulling downward from the top scroll boundary (`scrollY <= 1`, `<= 1024px`) triggers immediate visual feedback after `10px` (`--ngis-ptr-detect`) with a logarithmic resistance curve (`--ngis-ptr-threshold: 72px`, `--ngis-ptr-max-pull: 112px`), thin NGIS Forest Green (`#176B45`) circular SVG progress arc, and subtle content-only displacement. Releases below threshold snap back smoothly without refreshing.
2. **Say When**: Displays a subtle, live relative last-updated label (`.ngis-ptr-freshness`: `Updated just now`, `Updated 1 min ago`, `Updated 5 min ago`, `Updated 1 hour ago`) paired with a compact accessible refresh trigger (`44px` coarse hit area via `::after`). Stored per pathname+scope in `sessionStorage` and updated **only** on genuine refresh success — never on pull start, cancellation, or error.
3. **Slide the New In (`NGIS_REFRESH.reconcileList`)**: Compares previous vs refreshed record IDs (`data-record-id` / `data-flip-id` / `data-id`):
   - **New records**: inserted in their exact filtered/sorted position with a smooth `260ms` slide-and-fade entrance (`.ngis-ptr-item-enter`, capped at 12 visible items) and optional `.ngis-ptr-new-pill` (`New`, auto-cleared on subsequent refresh).
   - **Updated records**: updated in-place without flashing unrelated rows.
   - **Removed records**: smoothly collapsed via `NGIS_MOTION.removeRecord`.
   - **Unchanged records**: zero re-animation, zero flash, zero layout shift.

---

## 2. Intelligent 3-Category Page Classification (125 Pages)

| Category | Count | Behavior | Examples |
|---|---|---|---|
| **Category A — Fully Supported** | 81 | Full mobile pull-to-refresh + live timestamp + accessible refresh trigger | Dashboards, Announcements, Lost & Found, Student Roster, Assignments, Learning Materials, Academic Reports, Review Queues, Notifications, Class/User/Department Directories |
| **Category B — Context-Aware** | 38 | Enabled only when no unsaved edits, active input focus, or drag interaction is active; preserves timetable colors, week/month view, and local horizontal scroll | Profiles, Timetables, Calendars, Gradebooks, Examinations, Settings, Security, Lesson Details |
| **Category C — Protected (Disabled)** | 6 (+ dynamic overlays) | Pull-to-refresh permanently disabled to prevent accidental data loss or gesture conflicts | Login/Register, `admin-modal-add-subject.html`, `transcript-viewer.html`, `offline.html`, dev sandboxes (`motion-preview.html`, `design-system-preview.html`, `empty-states-demo.html`), plus ANY page while a modal, bottom sheet, contextual menu, upload dialog, drag gesture, or dirty form is active |

---

## 3. Centralized 8-State Machine & Concurrency Protection
States: `idle` → `pulling` → `ready` → `refreshing` → (`updated` | `no-changes` | `error`) → `idle` (+ `cancelled`).
- Concurrent pulls while `refreshing` are ignored.
- Every refresh run captures a monotonic `runToken` and `pathname`; SPA navigation (`ngis:spa-navigated`), orientation changes, or visibility changes immediately cancel in-flight visuals and ignore stale promises.
- **Never calls `location.reload()`**: topbar, sidebar, `#ngisChipDock` (`64px`), current route, search, active filters, sort, and pagination remain intact.

---

## 4. Usage Example (Page Registration)
```js
window.NGIS_REFRESH.register({
  category: 'A',
  scope: 'teacher-roster',
  canRefresh: () => !document.querySelector('[data-dirty="true"]'),
  onRefresh: async () => {
    const prevPage = currentPage;
    await loadRoster();
    currentPage = Math.min(prevPage, totalPages);
    renderTable();
    return { added: newCount, updated: 0, removed: 0 };
  }
});
```

---

## 5. Protected Shell, Accessibility & Design Tokens
- **Protected navigation**: `#ngisChipDock` (`64px`), topbar, and sidebar NEVER move or resize during pulling (`overscroll-behavior-y: contain` is scoped strictly to `html.ngis-ptr-eligible` at `<= 1024px`).
- **Accessibility**: Screen-reader `aria-live="polite"` announcements (`"Refreshing content"`, `"Content refreshed"`, `"Content is up to date"`, `"Couldn't refresh. Try again."`), keyboard-focusable refresh icon button beside the timestamp, and full `@media (prefers-reduced-motion: reduce)` support.
- **Tokens (`assets/css/design-tokens.css`)**: `--ngis-ptr-detect: 10px`, `--ngis-ptr-threshold: 72px`, `--ngis-ptr-max-pull: 112px`, `--ngis-ptr-indicator-size: 26px`, `--ngis-ptr-area-height: 52px`, `--ngis-ptr-dur-enter: 160ms`, `--ngis-ptr-dur-snap: 240ms`, `--ngis-ptr-dur-new: 260ms`, `--ngis-ptr-ease: cubic-bezier(0.22, 1, 0.36, 1)`.
