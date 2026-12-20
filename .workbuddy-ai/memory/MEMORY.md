# NGIS-SYSTEM — Project Memory (curated)

## Standards authority
- `AGENTS.md` at repo root is the permanent design/development standard (8 UI/UX principles, icon system, typography ≤500 weight, semantic colors: Success #176B45 / Warning #D97706 / Danger #DC2626 / Info #2563EB, attendance retired). Read it before any UI work.
- Automated gate: `tests/check_ux_copy.py` (9 tests, must stay green). Also `tests/test_no_attendance_and_ui_standards.py` (8) and `tests/test_teacher_portal_standards.py` (4).
- Prior sessions: student portal QA audit (audit-evidence-2026-11-24/), global hover cleanup (11-25), notebook pagination/tabs (11-26), status badge system (11-30), teacher roster UI consistency (11-30).

## Key architecture facts
- 122 HTML pages under `pages/{student,teacher,admin,principal,shared}`; topbar/hero rendered by `assets/js/hero.js` via `window.HERO_CONFIG` (101 pages); `layout.js` owns sidebar/back-nav (`NGISBackNav`); icons via `assets/js/action-icons.js` (`data-ngis-icon` / `NGIS.icon()`), Material/Phosphor glyphs auto-normalized.
- Hero banner styling: `.hero:has(.hero-body)` → green #176B45 banner; topbar-only hero stays transparent (hero.css `:has` rules).
- Attendance module permanently retired — all endpoints return 410; do NOT re-add. `attendance_status` in exam marks and discipline "Attendance & Unauthorized Departure" category are shared academic features, not the retired module.
- `all_pages_data.js` is source of truth for the pages directory; `all_pages_data.json` is generated from it (51 pages).
- `navbar.js` is legacy (only student-exams.html loads it) — has hardcoded demo users; hero.js renders real topbar elsewhere.
- Playwright is available via Python (`pip install playwright`, browsers cached in ms-playwright); dev server on http://127.0.0.1:3000.
- Pagination: one canonical design (AGENTS.md "Pagination Design Standard"). `assets/js/ngis-pagination.js` = shared `NGIS_PAGINATION.create()` component + global auto-normalizer (auto-loaded by layout.js) that re-tags every hand-rolled bar; CSS in design-system.css `.ngis-pag-*`. Probe: `tests/probe_pagination.py`.
- Status badges: centralized `assets/css/status-badges.css` (v1.1) + `assets/js/ngis-status.js` via layout.js; semantic mapping green #176B45 / red #C62828 / yellow #967000; JS-generated rows must use `NGIS_STATUS.render()`. Probe: `tests/probe_status_badges.py` (0 violations across 122 pages).
- Teacher portal: shared `.tp-*` system in teacher-portal.css (title 26px/500 + 1px #E1E9E3 divider, tp-table header #E8F3ED, tp-kpi cards). Mobile app bars use `<span>` not `<h1>`; one h1 per page. Server needs flask/flask-cors/pillow.
- Academic Reports workspace (teacher-reports.html): on-demand `#transcriptPanel` upload workspace (AGENTS.md Teacher Portal rules 9-10). Tabs All/To Upload/Submitted (To Upload default); legacy preview + upload modals removed — print routes to transcript-viewer.html. Backend: transcript upload supports `saveDraft=1` (workflow 'draft'), `POST /api/academic/transcripts/<id>/submit` promotes drafts, `/undo-submit` reverts (12s window, `TRANSCRIPT_SUBMIT_LEDGER`). Teachers have NO direct publish path (removed publishSingle). Probe: `tests/probe_reports_workspace.py` (40 checks; cleans up its own test records via DELETE).
- Teacher Learning Materials (teacher-lessons.html, sidebar label "Learning Materials"): records render ONLY as `#materialsTable` rows at every width — no card fallback. Responsive = hide `col-subject`/`col-views` ≤1023px, plus `col-type`/`col-date` ≤767px where the date moves inline into `.lesson-file-meta` (`.lesson-meta-date`). Do not reintroduce `.material-card` markup.
- Roster quick-view modal (`#studentDetailModal`, teacher-roster.html): Personal (Full Name, Class) + Contact (School Email, Parent/Guardian) only, footer = Message + View Full Profile. GPA / advisor rows and the Open Gradebook button were deliberately removed — don't re-add. Use `formatCohort()` for "Grade 10-A" formatting.

## Global Filled-Button System (2026-12-20)
- `assets/css/design-tokens.css` owns `--button-*` tokens (dark overrides included); `assets/css/ngis-buttons.css` is the single normalization layer, imported by `design-system.css` and injected last by `layout.js` (`?v=1.0`). Permanent rules: `AGENTS.md` "Global Filled-Button Design System"; spec: `docs/design-system/buttons.md`.
- Every button is filled in normal state; no circular/pill hover overlays, gradients, glows, ripples or hover lift/scale. States = shade-only (secondary normal/hover/active), 2px focus outline, filled disabled/loading. Icon-only uses 6px compact radius; standard 8px.
- Legacy transparent families are normalized via explicit selector lists (chrome/icon/ghost/tab/toolbar/dropdown triggers). Documented exceptions: native Back chevrons, bottom dock/chip nav, canonical numbered pagination, full-width nav rows/sidebar labels, active sliding-pill tabs.
- `ngis-pagination.js pagClassify()` excludes `.exam-month-switcher` / `.calendar-nav`: calendar month arrows are content navigation, never retagged with "Previous"/"Next Page" text (was overflowing 36px icons).
- Gate: `tests/probe_filled_buttons.py` (146/146; `--shots` writes before/after evidence to `scratch/button-audit/`), covers 12 pages and 320–1920px. Browser suites must run sequentially (`auth_ip_limit` 30/min).

## Lost & Found v2.0 (2026-12-20)
- `assets/js/lost-found-view.js`, `pages/student/css/student-lost-found.css`, `pages/student/js/student-lost-found.js` are the canonical shared renderer/styles/controller for both Student and Teacher Lost & Found; do not fork a second catalog. Hero banners, duplicate Report buttons, category thumbnails, visual freshness chip and duplicate detail Close are permanently retired.
- One Report Item action uses `NGIS_MENU` desktop / `NGIS_SHEET` mobile. Mobile detail is `NGIS_FULLVIEW`; mobile form is a full-screen sheet. Grid is container-driven from `.lf-shell` (1/2/3/4/5 columns).
- Stored Unsplash images resolve to exact local copies in `assets/images/lostfound/`; data unchanged. Genuinely missing images use category SVG + `No photo`, never an eye icon. Repeated TI-84 records 9007–9010 are distinct reports and must stay distinct by stable ID.
- Gate: `tests/probe_lost_found_marketplace.py` (296/296). Docs: `docs/design-system/lost-found.md`, `docs/LOST-FOUND-REDESIGN-REPORT.md`; AGENTS.md has permanent v2.0 lock.

## Known limits / open items
- 2026-11-24 QA audit S1 items: topbar name mismatch and logout session-clearing were addressed by hero.js migration; login-session e2e (authenticated writes) still not covered.
- `data/students_overlay.json` has a dormant `attendance` seed field (inert; left for data safety).
- Static demo pagination bars with dead click handlers (pre-existing, design-only): principal-reports, admin-campus, admin-grade-release, admin-logs, principal-services. admin-lessons/assignments demo handler only toasts on Next/Prev (no active move).

## Teacher Portal hardening (2026-12-19 verification pass)
- Shared exam calendar now self-inits; exam identity is Bearer-only (anonymous 401, published 403); teacher scope = `_teacher_scope()`; teacher-mgmt mutations admin-only; teacher official profile read-only at API; toast = `NGISUI.toast.show()` with 900 ms dedupe; reports panel timers tracked (no stuck dropzone); skeleton shimmer must not sit on `card-*` classes.
- Live gates (server on :3000): `tests/test_teacher_api_authz_live.py`, `probe_teacher_exam_drag_live.py`, `probe_teacher_now_indicator.py`, `probe_teacher_reports_states.py`. `test_simplified_exams.py` needs `PYTHONPATH=.`.
- Owner decision pending: teacher roster is frontend-demo (`teacher-roster-demo-data.js` `useBackend:false`); `/api/students` is not teacher-scoped. Shared demo GET endpoints answer anonymous callers.
