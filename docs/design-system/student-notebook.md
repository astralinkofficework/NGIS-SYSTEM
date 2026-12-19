# NGIS Design System — Student Notebook Responsive Workspace (v2.0)

> **Target Page**: [`pages/student/student-notebook.html`](../../pages/student/student-notebook.html)  
> **Core Assets**: [`pages/student/css/notebook.css`](../../pages/student/css/notebook.css), [`pages/student/js/notebook-store.js`](../../pages/student/js/notebook-store.js), [`pages/student/js/notebook-drive.js`](../../pages/student/js/notebook-drive.js), [`pages/student/js/notebook-preview.js`](../../pages/student/js/notebook-preview.js), [`pages/student/js/notebook-editor.js`](../../pages/student/js/notebook-editor.js).

---

## 1. Architectural Principles

1. **Standard Application Page Header (No Hero Banner)**: Uses the shared compact page header (`.nb-page-head` with thin outlined `24px` notebook SVG icon, `<h1>Student Notebook</h1>`, subtle enrollment scope pill, and right-aligned desktop `+ New` action) directly on the neutral workspace canvas (`#F7F9F7`). Never re-introduce `#heroBanner`, `overlap.css`, decorative circles, or an oversized rounded outer wrapper frame.
2. **Adaptive Secondary Navigation**:
   - **Wide Desktop (`>= 1180px`)**: Compact `196px` sticky secondary rail (`.nb-rail`) with *Home*, *My Drive*, *Subject Notebooks*, *Recent*, *Starred*, *Trash* and compact local storage indicator. Displays numeric counts ONLY when `> 0` (never show zero counts).
   - **Compact Desktop, Tablet & Mobile (`< 1180px`)**: Secondary rail hides automatically; replaced by a compact workspace destination selector (`Home ⌄`, `.nb-ws-picker-btn`) that opens a `NGIS_MENU` (tablet) or native `NGIS_SHEET` bottom sheet (mobile `< 768px`) with active `#176B45` checkmark.
3. **New Action & Mobile FAB**:
   - **Desktop (`>= 768px`)**: Green `+ New` button in page header opening `window.NGIS_MENU` (*New Document*, *New Folder*, *New Notebook*, *Upload File*).
   - **Mobile (`< 768px`)**: Dedicated Floating Action Button (`.nb-mobile-fab`, `#176B45`, `54×54px`) positioned safely above `#ngisChipDock` (`bottom: calc(82px + env(safe-area-inset-bottom, 0px))`), opening a native `window.NGIS_SHEET` action sheet. Never add a second fixed bottom navigation bar.
4. **Compact Search & Responsive Toolbar**:
   - **Desktop (`>= 768px`)**: Single-row toolbar containing flexible search input (`data-ngis-search-skip="true"`), 4 `NGISSelect` custom dropdowns (*All Types*, *All Subjects*, *Any Time*, *Sort*), and Grid/List segmented switch.
   - **Mobile (`< 768px`)**: Row 1 full-width search (`44px`); Row 2 compact horizontal strip with `Home ⌄` workspace selector, `Filters` button (with active count badge opening `NGIS_SHEET.openFilters(...)`), and Grid/List toggle. Never stack 4 dropdowns vertically on mobile.
5. **Container-Aware Grids (`@container nb-canvas`)**:
   - `.nb-main` declares `container-type: inline-size; container-name: nb-canvas;` so grids adapt to actual canvas width regardless of whether the main app sidebar is open or collapsed.
   - **Subject Notebooks (`.nb-notebook-card`)**: Compact folder-style cards (`4` cols `>= 820px`, `3` cols `600–819px`, `2` cols `316–599px`, `1` col `< 316px`) with transparent `28–30px` Icons8 3D subject icon + top-right More button, full-width Subject Name (2-line clamp, clean word wrapping), Department, and item count. No redundant modification date. Entire card is clickable & keyboard-activatable (`Enter`/`Space`).
   - **File Grid Cards (`.nb-file-card`)**: `4` cols `>= 860px`, `3` cols `620–859px`, `2` cols `336–619px`, `1` col `< 336px`. Displays crisp paper-sheet excerpts for written documents, calm thin document icon for blank documents (no repetitive placeholder instructions), real lazy image thumbnails for uploaded images, and type-aware file stages for PDF/TXT/Office.
6. **File List View (Desktop 5-Rule Table + Mobile Grouped Rows)**:
   - **Desktop (`>= 768px`)**: Approved 5-rule compact table (`Name` combining icon + title + type sublabel, `Location`, `Last Modified`, right-aligned `Size`, `Actions`).
   - **Mobile (`< 768px`)**: Compact grouped file list (`.nb-list-mobile`) with icon, truncated filename, single metadata line, and touch-friendly More trigger — zero horizontal table scrolling.
7. **Folder Navigation & History Restoration**:
   - Desktop shows compact clickable breadcrumbs; Mobile shows native `< Back` + current folder title.
   - Navigating back restores prior workspace view, folder depth, view mode, and vertical scroll position.
8. **Responsive Document Editor, Previewer & Modals**:
   - **Editor**: Centered `816px` A4 canvas + outline panel on desktop; flush-below-topbar full-height fluid writing surface with single-row horizontal-scroll formatting toolbar on mobile (`<= 767px`), hiding `#ngisChipDock` and protecting `env(safe-area-inset-bottom)`.
   - **File Previewer**: Centered modal on desktop; full-screen viewer on mobile with `Escape`/Close scroll-lock restoration and local blob rendering (PDF.js, Image zoom/pan, UTF-8 text, honest Office download card).
   - **Modals**: Centered dialog on desktop; slide-up bottom sheet on mobile (`< 640px`) with stationary header/footer, scrollable body, and `body.nb-modal-open` scroll lock.
9. **Frontend-Only Local Persistence (`NGISNotebookStore`)**:
   - Zero backend or cloud API dependencies. Stores folders, documents, revisions, and preferences in `localStorage` (`ngis_student_notebook_v2`) and binary uploads in `IndexedDB` (`ngis_student_notebook_blobs_v1`), preserving user-created documents across sessions.
10. **Strict Typography & Animations**:
    - Regular (`400`) and Medium (`500`) weights only — **NO BOLD (`>= 600`)**.
    - Smooth interruptible fade-out (`110ms`) → swap → fade-in transitions on view/folder/layout switches, respecting `prefers-reduced-motion: reduce`.

---

## 2. Automated Regression Gate

Run `python tests/test_student_notebook_regression.py` to verify all 11 mandatory viewports (`320px–1920px` + mobile landscape), desktop/mobile navigation, folder breadcrumbs/back, Grid/List switching, search & filters, context menus, Star/Trash/Restore, document creation/editing, local file upload & preview, modal scroll-lock recovery, zero backend requests, and zero page errors.
