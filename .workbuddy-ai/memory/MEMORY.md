# NGIS-SYSTEM — Project Memory (curated)

## Standards authority
- `AGENTS.md` at repo root is the permanent design/development standard (8 UI/UX principles, icon system, typography ≤500 weight, semantic colors: Success #176B45 / Warning #D97706 / Danger #DC2626 / Info #2563EB, attendance retired). Read it before any UI work.
- Automated gate: `tests/check_ux_copy.py` (9 tests, must stay green).
- Prior sessions: student portal QA audit (audit-evidence-2026-11-24/), global hover cleanup (11-25), notebook pagination/tabs (11-26).

## Key architecture facts
- 122 HTML pages under `pages/{student,teacher,admin,principal,shared}`; topbar/hero rendered by `assets/js/hero.js` via `window.HERO_CONFIG` (101 pages); `layout.js` owns sidebar/back-nav (`NGISBackNav`); icons via `assets/js/action-icons.js` (`data-ngis-icon` / `NGIS.icon()`), Material/Phosphor glyphs auto-normalized.
- Hero banner styling: `.hero:has(.hero-body)` → green #176B45 banner; topbar-only hero stays transparent (hero.css `:has` rules).
- Attendance module permanently retired — all endpoints return 410; do NOT re-add. `attendance_status` in exam marks and discipline "Attendance & Unauthorized Departure" category are shared academic features, not the retired module.
- `all_pages_data.js` is source of truth for the pages directory; `all_pages_data.json` is generated from it (51 pages).
- `navbar.js` is legacy (only student-exams.html loads it) — has hardcoded demo users; hero.js renders real topbar elsewhere.
- Playwright is available via Python (`pip install playwright`, browsers cached in ms-playwright); dev server on http://127.0.0.1:3000.
- Pagination: one canonical design (AGENTS.md "Pagination Design Standard"). `assets/js/ngis-pagination.js` = shared `NGIS_PAGINATION.create()` component + global auto-normalizer (auto-loaded by layout.js) that re-tags every hand-rolled bar; CSS in design-system.css `.ngis-pag-*`. Probe: `tests/probe_pagination.py`.

## Known limits / open items
- 2026-11-24 QA audit S1 items: topbar name mismatch and logout session-clearing were addressed by hero.js migration; login-session e2e (authenticated writes) still not covered.
- `data/students_overlay.json` has a dormant `attendance` seed field (inert; left for data safety).
- Static demo pagination bars with dead click handlers (pre-existing, design-only): principal-reports, admin-campus, admin-grade-release, admin-logs, principal-services. admin-lessons/assignments demo handler only toasts on Next/Prev (no active move).
