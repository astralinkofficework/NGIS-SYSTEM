# Flat-Surface Audit Report — "Filled Rounded Border" Treatment

Target pattern: soft tinted background fill + rounded corners + thin perimeter border
on filter pills, search inputs, keyboard shortcut badges, icon buttons, and profile/user chips.
Goal: minimal, no round, no border, clean — like the plain "All News" text tab.

## Root cause (shared variant / token layer)
- `assets/css/design-tokens.css` — `--button-secondary-bg: #F0F4F1`, `--button-secondary-border: #D5E0D8`, `--button-radius: 8px`, `--button-secondary-hover/active`; `--ngis-search-*` tokens in `assets/css/ngis-search.css`.
- `assets/css/ngis-buttons.css` — "Global Filled-Button System" forces 40+ icon/chrome/tab/ghost classes into `--button-secondary-bg` + `1px solid --button-secondary-border` + `8px radius` (lines 48–113, 116–124, 129–149, 171–199, 240–358, 440–527).
- `assets/css/hero.css` — `.htb-search-wrap` (white + `1px #E1E9E3` + 8px), `.htb-search-kbd` (`rgba(0,0,0,.04)` + 1px border + 6px), `.htb-ctrl-btn` (1px border + 50%), `.htb-hamburger` (white + border + 10px), `.htb-profile-chip`.
- `assets/css/navbar.css` — `.ngis-nav-search-wrap` (`#F7F9F7` + 8px), `.ngis-nav-search-kbd`, `.ngis-nav-profile-chip`.
- `assets/css/stitch-design.css` — teacher `#F1F5EE` filled filter pills (§5, §12b), compact inline queue tabs `#F1F5EE` + `#146C43` slider (§12c), topbar search low-surface (§10), sidebar active sage pill (§9).

## 1. Filter / Tab Chips
| File | Component / selectors |
|---|---|
| `assets/css/announcements.css` | `.ann-cat-tab` (base clean; overridden by ngis-buttons), `.ann-select`, `.ann-ctrl-btn` |
| `assets/css/ngis-buttons.css` | `.ann-cat-tab`, `.exw-tab`, `.sa-tab-btn`, `.workspace-task-tab`, `.ngis-tab-btn`, `.lf-tab-btn`, `.tab-btn`, `.rp-tab`, `.smx-tab`, `.nb-tab`, `.overdue-tab`, `.ngis-segmented > button` (filled inactive) |
| `assets/css/design-system.css` | `.btn-utility`, `.smx-tab`, `.smx-term-pill`, `.ngis-sm .smx-input/.smx-select`, `.smx-filter-card`, `.smx-bulk-bar` |
| `assets/css/stitch-design.css` | `#submissionTabs`, `#reportTabs`, `.ngis-seg-slider`, `.tp-filter-bar` / `.roster-filter-bar` selects, `.roster-reset-btn` |
| `assets/css/teacher-portal.css` | `.tp-filter-bar`, `.tp-input`, `.tp-select`, `.tp-textarea` |
| `assets/css/student-assignments.css` | `.sa-tabs`, `.sa-tab-btn` |
| `assets/css/account-settings.css` | `.ngis-segmented.ac-tabs`, `.student-account-page .ngis-segmented.ac-tabs` |
| `assets/css/academic-calendar.css` | `.cal-view-pills`, `.cal-filter-pill`, `.cal-form-input/.cal-form-select/.cal-form-textarea` |
| `assets/css/admin-view.css` | `.sk-nav-tabs`, `.sk-filter-btn` |
| `assets/css/admin-dashboard-cms.css` | `.cms-select-group`, `.cms-input/.cms-textarea/.cms-form-select` |
| `assets/css/khmer-suite.css` | `.ks-chip`, `.ks-select`, `.ks-input`, `.ks-toolbar` |
| `assets/css/ngis-register.css` | `.nrg-segmented`, `.nrg-input`, `.nrg-select` |
| `assets/css/roles-access.css` | `.ngis-rp.rp-v3 .rp-btn`, `.rp-kpi-chip` |
| `assets/css/profiles.css` | `.pf-chip`, `.pf-input`, `.pf-select`, `.pf-textarea` |
| `assets/css/app.css` | `.timechip`, `.subj-chip`, `.chip-check span`, `.input,.select,.textarea` |
| `assets/css/mvp-redesign.css` | `.system-pill` |
| `pages/shared/css/lessons.css` | `.lib-sidebar-filter-btn`, `.lib-tab`, `.oak-subj-select-btn`, `.subj-search-wrap input` |
| `pages/student/css/student-lost-found.css` | `.lf-tabs`, `.lf-cat-chip`, `.lf-filter-btn`, `.ui-select-trigger`, `.lf-up-field input/select/textarea` |
| `pages/student/css/profile-v2.css` | `.pf2-tabs`, `.pf2-input` |
| `pages/student/css/service-hub.css` | `.sh-filter-btn`, `.sh-select`, `.form-control` |
| `pages/student/css/workspace.css` | `.workspace-cal-nav` |
| `pages/student/css/notebook.css` | `.nb-eq-chip` |
| `pages/admin/css/dashboard.css` | `.donezo-btn-pill-sm` |

## 2. Inputs / Search Bars
| File | Component / selectors |
|---|---|
| `assets/css/hero.css` | `.htb-search-wrap`, `.htb-search-input` (`:focus-within` ring) |
| `assets/css/navbar.css` | `.ngis-nav-search-wrap`, `.ngis-mobile-search-input` |
| `assets/css/ngis-search.css` | `.ngis-search`, `.ngis-search kbd`, `.ngis-search-pill`, `.ngis-nav-search-kbd`, tokens `--ngis-search-bg/border/radius/kbd-bg` |
| `assets/css/shared-components.css` | `.search`, `.htb-search-wrap`, `.sb-search-box`, `.ngis-field-control > input/select/textarea` |
| `assets/css/app.css` | `.search`, `.sb-search-box`, `.input,.select,.textarea` |
| `assets/css/ui-cleanup.css` | global `select:not(...)`, global `input` form-field chain, `.ngis-nav-search-wrap` |
| `assets/css/design-system.css` | global `input:not(...)`, `.ngis-sm .smx-input/.smx-select` |
| `assets/css/ngis-components.css` | global `input:not(...)`, `.sb-search-input`, `.select-trigger` |
| `assets/css/ngis-select.css` | `.ngis-dd-search`, `.ngis-dd-trigger.ui-select-trigger` |
| `assets/css/stitch-design.css` | `#searchStudent`, `#searchReportInput`, `.roster-filter-bar` / `.tp-filter-bar` inputs & selects |
| `assets/css/incident-reports.css` | `.inc-search-input`, `.inc-search-wrap`, `.inc-filter-select`, `.inc-field input/select/textarea` |
| `assets/css/exam-calendar.css` | `.exam-search-input` |
| `assets/css/interactions.css` | global form-field input chain (`--input-bg`, `--input-radius`) |
| `pages/student/css/student-lost-found.css` | `.lf-search-input`, `.ui-select-trigger` |
| `pages/student/css/workspace.css` | `.workspace-search-wrap` |
| `pages/student/css/student-exams.css` | `.exam-search-input` |
| `pages/shared/css/lessons.css` | `.subj-search-wrap input`, `.lib-sidebar-search input` |

## 3. Icon / Action Buttons
| File | Component / selectors |
|---|---|
| `assets/css/ngis-buttons.css` | `.htb-ctrl-btn`, `.htb-hamburger`, `.hamburger-btn`, `.mobile-hamburger-btn`, `.action-icon-btn`, `.icon-btn`, `.btn-icon`, `.icon-only-btn`, `.btn-ghost`, `.ngis-nav-btn`, `.ngis-nav-notif-btn`, `.ngis-nav-quick-btn`, `.sidebar-collapse-btn`, `.ann-ic-btn`, `.ann-ctrl-btn`, `.nb-tool-btn`, `.nb-icon-btn`, `.sr-tool-btn`, `.cal-btn`, `.lf-view-btn`, `.exam-nav-arrow` |
| `assets/css/hero.css` | `.htb-ctrl-btn`, `.htb-hamburger`, `#htbHamburger` (1px border variants) |
| `assets/css/action-icons.css` | `.action-btn-pill` |
| `assets/css/design-system.css` | `.smx-icon-btn`, `.smx-more-trigger` |
| `assets/css/shared-components.css` | `.icon-btn`, `.btn-icon`, `.htb-home-btn` |
| `assets/css/portal-dashboard.css` | `.mobile-hamburger-btn` |
| `assets/css/announcements.css` | `.ann-ctrl-btn`, `.art-action-btn` |
| `pages/shared/css/lesson-details.css` | `.ld-icon-btn` |
| `pages/shared/css/lessons.css` | `.lib-file-row-actions .icon-btn` |
| `pages/student/css/workspace.css` | `.workspace-ctrl-btn`, `.workspace-hamburger-btn` |
| `pages/student/css/modal.css` | `.id-action-btn` |

## 4. Badges / Kbd Pills
| File | Component / selectors |
|---|---|
| `assets/css/hero.css` | `.htb-search-kbd` (`rgba(0,0,0,.04)` + 1px border + 6px) |
| `pages/student/css/hero.css` | `.htb-search-kbd` |
| `assets/css/navbar.css` | `.ngis-nav-search-kbd` |
| `assets/css/ngis-search.css` | `.ngis-search kbd`, `.ngis-search-kbd`, `.ngis-nav-search-kbd`, `.ngis-search-kbd-hint kbd`, `.ngis-search-pill` |
| `pages/student/css/workspace.css` | `.workspace-search-kbd` |
| `assets/css/design-system.css` | `.telemetry-pill`, `.smx-bulk-badge` |
| `assets/css/account-settings.css` | `.ac-avatar` (avatar circle — excluded from flattening) |
| `assets/css/roles-access.css` | `.rp-vs-badge` |

## 5. Profile / Menu Triggers
| File | Component / selectors |
|---|---|
| `assets/css/hero.css` | `.htb-profile-chip` (already transparent, 999px radius), `.htb-chip-initials` |
| `assets/css/navbar.css` | `.ngis-nav-profile-chip` |
| `assets/css/ngis-buttons.css` | `.ngis-nav-profile-chip` (filled), `.ov-pill--outline` |
| `assets/css/app.css` | `.user-chip`, `.side-user-card` |
| `assets/css/shared-components.css` | `.side-user-card`, `.icon-btn` |
| `assets/css/portal-dashboard.css` | `.ov-profile-badge`, `.ov-profile` |
| `assets/css/design-system.css` | `.smx-role-pill`, `.smx-readonly-chip`, `.smx-profile-banner` |
| `pages/student/css/workspace.css` | `.workspace-avatar-pill` |
| `pages/student/css/overlap.css` | `.ov-profile-badge` |

## Explicitly EXCLUDED (must keep border / fill for usability & AGENTS.md rules)
- Cards, modals, dialogs, popovers, dropdown menus, tables (`.tp-table-card`, `.tp-kpi-card`, `.card`, `.modal-*`, `.dropdown-menu`, `.tp-table`, etc.)
- Semantic status badges (`.status-badge`, `.ngis-status-badge`, `.status-*`, `.ann-cat-pill` success/warning/error tints)
- Notification count dots (`.htb-ctrl-badge`, `.htb-badge`, `.ngis-chip-dot`, `.ql-badge`)
- Primary / semantic filled action buttons (`.btn-primary`, `.btn-danger`, `.btn-success`, `.tp-primary-btn`, `.grading-queue`)
- Canonical numbered pagination (`.ngis-pag-*`, `.exam-month-switcher`, `.calendar-nav`)
- Bottom dock / chip navigation (`.bottom-nav`, `.ngis-chip-nav`)
- Avatars / initials circles (`.htb-chip-initials`, `.ac-avatar`, `.smx-avatar-wrap`, `.profile-avatar`)
- Sidebar navigation active state (`#sidebar .nav-link.active`)
