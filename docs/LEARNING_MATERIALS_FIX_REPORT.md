# Learning Materials and iOS Viewport Investigation

Date: 2 December 2026

Status: implementation and non-browser checks complete. Browser layout acceptance and physical iPhone acceptance remain outstanding. The recurring native iOS status-bar issue is **not certified fixed**.

## Confirmed causes in this checkout

| Finding | Source | Resulting problem |
| --- | --- | --- |
| Teacher materials were a page-local seeded array. File selection retained only name/size/type and discarded the File payload. Save/edit/delete mutated that array. | `pages/teacher/teacher-lessons.html` | Uploads were never stored, changes vanished on reload, and success messages did not reflect server operations. |
| Teacher popup used custom visibility classes, timers and scroll locks rather than the shared modal controller. Close controls also had duplicate click handlers. | Same page | Competing visibility rules, missing shared focus handling and inconsistent cleanup. |
| Mobile cards were implemented by restyling actual table cells, while the global compact-table stylesheet enforced desktop cell dimensions. Pagination also reserved bottom-dock space a second time. | Same page; `assets/css/compact-tables.css`; `assets/css/bottom-nav.css` | Tall or compressed mobile records and unnecessary bottom gaps. |
| Reset requested `reset`, which is a key-icon alias in the registry. | Same page; `assets/js/action-icons.js` | Wrong reset glyph. The workflow now requests `refresh` directly. |
| Lesson endpoints accepted metadata without uploaded bytes, permitted unrestricted record updates, and had no lesson ownership checks or durable lesson storage. | `server.py` legacy lesson routes | UI-only fixes could not provide a reliable upload/edit/delete workflow. |
| Admin Lessons used that same metadata-only endpoint and local edit/fallback success behavior. | `pages/admin/admin-lessons.html` | The caller needed an actual multipart submission to remain compatible with validated storage. |
| Modal/sidebar ancestor rules used `touch-action:none`. | `ui-cleanup.css`, `mobile-ux.css`, `mobile-shell.css` | Descendant touch scrolling could be disabled even when the form body had overflow scrolling. |
| Shared motion applied an animated backdrop filter to the whole overlay; the foundation and drawer scrim also applied blur. | `motion.js`, `modal-foundation.css`, `ngis-components.css` | Blurred surfaces could include the header/underlay. The new foundation path and drawer scrim no longer introduce that blur. |
| Modal ownership was removed before exit finished; repeated loads could replace the controller; restore cleanup could unlock visible dialogs. | `modal-system.js`, `layout.js`, `ngis-router.js` | Incorrect lock and overlay lifecycle behavior. |
| Theme/status metadata was normalized only once. The service worker used stale-while-revalidate for executable assets, cached navigations, and deleted caches outside its namespace. | `layout.js`, `service-worker.js` | Later head mutations could reintroduce conflicting tags; cached executable assets could temporarily lag behind markup. |

The reported repeated **85% reach** value is absent from this checkout. Remaining teacher “actual views” still came from a local demo array, however. Those values are removed. Imported legacy seed counts are marked unknown; new counts record authenticated student attachment opens, not unique reach.

## Implemented behavior

- Teacher desktop rows and mobile material cards expose only Edit Lesson and Delete Lesson. They use 18px outlined SVGs with labels/tooltips. Student viewing/downloading controls were not removed.
- The upload/edit form uses the existing global modal foundation/controller: centered desktop panel, full-screen mobile form, separate header/body/footer, safe-area padding, background locking and dock hiding. Native `hidden` owns closed visibility.
- Native radio state owns the equal-sized file-type grid. The selected option is forest green with white text/icon. Existing document/video formats remain; Image is supported for compatibility with Admin materials.
- Selected File objects survive until multipart submission. Multiple attachments are stored; editing restores the full attachment list. Replace/remove/add controls preserve list order and all retained files.
- The dropzone finishes its fade/collapse before file cards appear. Shared modal timing is 250ms entrance/200ms exit; selection is 150ms, file cards 200ms. Reduced motion is respected. Delete waits for server success before removal animation.
- Search uses the global component. Filters use actual classes and class-specific subjects; pagination reuses one canonical controller instead of accumulating listeners.
- `lesson_management_api.py` persists records in SQLite and attachments in private `.data/lesson_storage`. It checks session identity, exact academic class assignments, subject authorization, owner rights, campus restrictions, content signatures, file count, 50MB per-file and 100MB request limits. It rejects forged retained-attachment IDs and metadata-only “uploads”.
- Exact academic IDs remain internal relationship keys. Matching a class name alone cannot grant access to a same-named class in another department.
- Admin Lessons keeps its existing Edit/Assign/Delete controls and layout. Its save/edit caller now sends actual multipart data, preserves retained attachments, and displays failures instead of inventing local success.

## iOS findings and cache changes

Git history identifies the historical `black-translucent` configuration and its replacement in commit `3ebc638`. The current source already contains `default` Apple status-bar tags and white theme/manifest colors. Therefore, the historical configuration cannot be claimed as a newly reproduced cause of the current installed-iPhone symptom.

Confirmed remaining source conflicts are the overlay lifecycle, blur and caching issues listed above. Whether the reported iPhone is using an older deployed worker, older installed launch metadata, or different iOS chrome behavior cannot be determined without the device/deployment.

`NGIS_VIEWPORT` now owns and deduplicates viewport, theme-color and Apple status metadata through initial load, head mutations and pageshow. The manifest already used white colors and was left unchanged. No new high-z-index safe-area cover or page-specific status-bar CSS patch was introduced.

Worker version is now `ngis-static-v2.1.0`. Scripts, styles and the manifest are fetched/revalidated before using the versioned fallback cache. Navigations and API/private-upload requests are never cached. Offline navigation displays a reconnect screen instead of another account's cached document. Activation removes only old `ngis-static-*` caches. Cookies, sessions, localStorage, IndexedDB and unrelated caches are retained. Registration bypasses the HTTP worker cache and checks for updates on app resume; it does not force-reload unsaved forms.

Native status indicators remain controlled by iOS. Apple documents the different web-content geometry of default versus translucent status bars. WebKit also documents theme-color support, so the previous blanket claim that iOS always ignores theme-color was corrected.

References: [Apple web-app configuration](https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/SafariWebContent/ConfiguringWebApplications/ConfiguringWebApplications.html), [WebKit Safari 15 features](https://webkit.org/blog/11989/new-webkit-features-in-safari-15/).

## Actual verification

| Check | Result |
| --- | --- |
| `py -3.14 tests/test_learning_materials_api.py` | **16 passed**. Real multipart bytes, multiple files, retained/replaced attachments, persistence across app recreation, deletion/storage cleanup, authenticated student file access, verified opens, ownership, class/subject/campus restrictions, invalid/forged attachments, filters, Admin image uploads. Temporary isolated storage only. |
| `node tests/test_materials_shared.cjs` | **16 passed**. Modal idempotency, nested locks, lock lifetime through exit, busy-submit dismissal prevention, visible/hidden restore handling, duplicate script loading, cache namespace ownership, private-traffic bypass, fresh navigation/scripts and offline behavior. These are lifecycle/cache tests, not visual browser tests. |
| `py -3.14 tools/check_statusbar.py` | **130 unique pages passed**. Static/dynamic metadata declarations, duplicates, manifest colors, central viewport ownership, root safe-area contract and conflicting touch/blur source rules. |
| Read-only query against the existing academic SQLite assignments, with temporary lesson storage | **Passed**. The demo teacher resolves exact `cls-10a`/`cls-11b` assignments and class-specific subjects. Existing academic data was not changed. |
| JavaScript syntax, teacher/admin inline-script syntax, Python compilation | **Passed**. |
| `git diff --check --ignore-submodules` | **Passed**. Existing unrelated work was preserved. |
| `tests/probe_learning_materials.py` | **Blocked**: Playwright driver/browser did not initialize within 20 seconds. No browser result or screenshot is claimed. The probe uses temporary Flask storage and covers creation/editing/multiple uploads/search/filters/delete, 320/390/768/1440px layouts, footer access, dock hiding and lock cleanup. |
| Physical iPhone / installed PWA | **Not available or tested**. No claim of fixed native status-bar appearance. |

Before iOS acceptance: verify fresh launch, login/logout, sidebar open/close, upload popup open/close, portal/page navigation, scrolling, refresh and installed-PWA close/reopen on the affected iPhone. Check the active worker version and displayed system indicators after each interaction. Browser emulation does not certify native chrome or installed launch behavior.

## Changed files

- Workflow: `pages/teacher/teacher-lessons.html`, `pages/teacher/js/teacher-lessons.js`, `pages/teacher/css/teacher-lessons.css`, `pages/admin/admin-lessons.html`.
- API/storage: `lesson_management_api.py`, `server.py`.
- Shared architecture: `assets/js/layout.js`, `assets/js/modal-system.js`, `assets/js/motion.js`, `assets/js/ngis-router.js`, `assets/css/modal-foundation.css`, `assets/css/mobile-shell.css`, `assets/css/mobile-ux.css`, `assets/css/ui-cleanup.css`, `assets/css/ngis-components.css`.
- Cache: `service-worker.js`.
- Prevention/evidence: `AGENTS.md`, `tools/check_statusbar.py`, `tests/test_learning_materials_api.py`, `tests/test_materials_shared.cjs`, `tests/probe_learning_materials.py`, this report.
