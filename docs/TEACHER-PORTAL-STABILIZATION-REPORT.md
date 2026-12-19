# Teacher Portal Stabilization — Implementation & Root-Cause Report

Date: 2026-12-20
Scope: `pages/teacher/*`, shared shell (`assets/js/layout.js`, `assets/js/mobile-refresh.js`,
`assets/components/ngis-ui-kit.js`, `assets/js/ngis-empty-state.js`) and regression probes.

## 1. Summary

The Teacher Portal had a mix of genuine functional defects, stale expectations in old tests,
and two shared-component bugs that made correct page code look broken. All issues were traced
to a specific owner rather than patched at the symptom level. No new framework, no second
component system, and no database schema changes were introduced.

## 2. Root causes and fixes

| Reported issue | Root cause | Fix |
| --- | --- | --- |
| Examinations opened scrolled to the calendar | `ngis-exam-calendar.js` called `scrollIntoView()` on first render | Made auto-scroll opt-in; Teacher Portal sets `autoScrollToday: false`. Student portal behaviour unchanged. |
| Submissions opened on *To Review* | `statusFilter` initialised to `'pending'` | Default is `all`; `?tab=review|graded|all` deep links still work. |
| Report upload showed the previous student's filename / wrong actions | Hidden DOM retained stale state; attachment availability was conflated with workflow status | Added `getPanelAttachment()`, full panel reset on student switch, read-only state for published/locked, and hid `Replace File` when no persisted attachment exists. |
| Calendar had no live time indicator | No time position logic existed | Added timezone-aware red line/dot/label positioned from real `data-ttw-start/end` values, refreshed every 30 s and on resize/visibility. |
| Roster/profile round-trip lost filters and page | State was not persisted across detail navigation | `sessionStorage['ngis:roster:state']` stores search, class, status, sort and page; restored on return. Profile uses strict `?id=` lookup and never falls back to another student. |
| "Updated just now" appeared without any refresh | `mobile-refresh.js` synthesised a timestamp on first read; dashboard hardcoded the string | `readStoredTimestamp()` now returns `0` when nothing was persisted; label reads "Not refreshed yet". Dashboard only stamps after a real refresh. |
| Refresh could clear content or reset filters | Page loaders always ran the initial path | New `NGIS_DATA` lifecycle engine distinguishes initial vs background mode. Background refresh keeps DOM, filters, tabs, page, selection and scroll. |
| Duplicate/overlapping requests | No dedupe or request ordering | `NGIS_DATA.fetch()` deduplicates identical in-flight GETs, aborts on navigation, discards stale responses by page token, caches per authenticated user + academic scope, and clears cache on auth change. |
| Toasts were inconsistent | `NGISKit.Toast` existed but `window.toast` only looked for `NGISUI.toast`, which was never assigned — every page silently used a legacy `#toasts` renderer | Exposed `NGISUI.toast` as the single bridge with `info/success/error/warning/loading/operation`, suppressed duplicate message+type within 900 ms, and moved mobile toasts above the dock. |
| Hidden empty row had `colspan="[object Object]"` | `app.js` passed an options object to `NGIS_EMPTY.buildTableRow(colspan, ctx)` | `buildTableRow()` now accepts both signatures and clamps colspan to a positive integer. |
| 768px calendar caused page horizontal overflow | Inline grid `min-width` and 118px column floors exceeded the 728px container | Day tracks changed to `minmax(0,1fr)` with a smaller floor; wrapper scrolls as a safety net. |
| Digital Faculty ID Card still reachable | Modal HTML, dashboard quick action and inline JS were separate | All Teacher-specific markup and JS removed; shared CSS left intact because Principal Portal still uses related styles. |
| Official teacher profile fields were editable | Hardcoded inputs in `teacher-profile.html` | Rebuilt as read-only label/value rows from `/api/teacher/me`; only password change remains. |

## 3. Shared components changed

- `assets/js/ngis-teacher-data.js` (new) — request lifecycle and silent refresh engine.
- `assets/js/layout.js` — registers the shared module on all portals; module is inert outside Teacher Portal.
- `assets/js/mobile-refresh.js` — truthful freshness label; `getRegistered()` so the new engine can wrap an existing page registration.
- `assets/components/ngis-ui-kit.js` — canonical toast surface + dedupe + operation lifecycle.
- `assets/js/ngis-empty-state.js` — `buildTableRow()` signature normalization.
- `assets/css/ui-states.css` — mobile toast safe placement.
- `pages/teacher/teacher-calendar.html` — flexible weekly grid tracks.

## 4. Regression coverage

| Probe | Result | Covers |
| --- | --- | --- |
| `tests/probe_teacher_roster_profile.py` | 76/76 | roster data, 8-row pagination, name-only search, Main/Other Classes, quick-view, SPA state restoration, profile identity isolation, 5 widths |
| `tests/probe_teacher_silent_refresh.py` | 24/24 | dedupe, cache, force, stale invalidation, background state preservation, failure safety, triggers, truthful freshness |
| `tests/probe_teacher_interactions.py` | 167/167 | toast semantics/dedupe/placement/reduced motion, 17 teacher pages × 5 widths, no overflow, hamburger, dead-control source guards |
| `tests/probe_reports_workspace.py` | 36/36 | current workspace contract: All default, sliding tabs, single selection, validation, failure-safe submit |
| `tests/probe_teacher_reports_mvp.py` | 29/29 | mocked backend workflow transitions, upload states, mobile panel |
| `tests/probe_teacher_submissions_mvp.py` | 31/31 | 65/35 split, full-screen mobile drawer, publish flow |
| `tests/test_roster_loading.cjs` | 39/39 | loading/error/unavailable states, no false zero counts |
| `tests/test_master_mvp_gates.py` | 41/41 | 320–1920 px cross-portal widths |
| `tests/probe_student_reports.py` | 176/176 | student report library unchanged |
| `tests/probe_status_badges.py` | 0 violations | 1164 badges across 122 pages |
| `tests/check_ux_copy.py` | 9/9 | UX copy rules |
| `tests/probe_pagination.py` | 0/20 issues | canonical pagination |
| `tests/test_teacher_portal_standards.py` | 4/4 | teacher portal standards |
| `tests/test_motion_system_regression.py` | PASS | approved motion system |

Twelve older probes that hardcoded `http://127.0.0.1:8933` were repointed to the active
dev server on port 3000. Stale expectations in the reports/submissions probes were updated
to the current canonical design (All default tab, sliding indicator, "Upload report" action
label, 6-column compact table).

## 5. Known limits

- The dev server serves the static app without a fully authenticated backend session; probes
  therefore mock write APIs or assert failure-safe UI behaviour rather than persisted records.
  `probe_teacher_reports_mvp.py` covers the backend workflow transitions with deterministic mocks.
- `pages/teacher/js/teacher-dashboard.js` still contains render code for `#twRefreshBtn` and
  `#twUpdatedText`, which are not present in the current `teacher.html` shell. That dead branch
  is harmless and now truthful if the elements return; removing it is a separate cleanup.
- Several feature specs received earlier rate-limit responses and are **not** part of this
  stabilization: student report-card redesign from the supplied visual reference, student
  profile popup responsiveness, global dropdown/menu standardization, Lost & Found redesign,
  and Create Incident Report popup responsiveness.
