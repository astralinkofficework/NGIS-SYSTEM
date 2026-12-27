/* ============================================================
   NGIS ERP — Global Action Icon & Dropdown Engine
   Single source of truth for every action icon in the product.\n   Icons: OFFICIAL BOOTSTRAP ICONS (bootstrap-icons v1.13.2, SVG baked in).

   Public API
   ----------
   NGIS.icon(name)             -> SVG markup string (for JS templates)
   <span data-ngis-icon="x">   -> auto-hydrated into the SVG on load
                                     and on every dynamic insertion
   NGIS.hydrate(root)          -> hydrate a subtree on demand
   NGIS.ActionDropdown.open/close/toggle/closeAll

   Legacy aliases kept for existing callers:
   window.NGIS_ICONS, window.ActionDropdown

   Vanilla JS only — no build step, no dependencies.
   ============================================================ */

(function () {
  'use strict';
  /* Single-instance guard: two copies of this file must never fight over
     hydration (last writer would downgrade freshly hydrated icons). */
  if (window.__NGIS_ACTION_ICONS_ACTIVE__) return;
  window.__NGIS_ACTION_ICONS_ACTIVE__ = true;

  /* ── 1. Icon catalogue — UNIFIED THIN OUTLINED SVGs (Feather/Tabler MIT) ──
     24x24 viewBox, fill="none", stroke="currentColor", stroke-width="1.5",
     stroke-linecap="round", stroke-linejoin="round". Sizes/colors come
     from action-icons.css and design-system.css context rules. */
  var PATHS = {
    circle: '<circle cx="12" cy="12" r="9"/>',
    menu: '<line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="20" y2="18"/>',
    home: '<path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9.5z"/><polyline points="9 21 9 13 15 13 15 21"/>',
    dashboard: '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    grades: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M9 15l2 2 4-4"/>',
    timetable: '<path d="M11.795 21H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/><circle cx="18" cy="18" r="4"/><path d="M18 16.5v1.5l1 1"/><path d="M15 3v4"/><path d="M7 3v4"/><path d="M3 11h16"/>',
    notebook: '<rect x="5" y="3" width="15" height="18" rx="2"/><line x1="9" y1="3" x2="9" y2="21"/><line x1="3" y1="7" x2="6" y2="7"/><line x1="3" y1="12" x2="6" y2="12"/><line x1="3" y1="17" x2="6" y2="17"/><line x1="12" y1="8" x2="17" y2="8"/><line x1="12" y1="12" x2="17" y2="12"/>',
    classes: '<path d="M2 5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5z"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>',
    documents: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/>',
    message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    view: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z"/>',
    delete: '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
    more: '<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
    upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
    add: '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    minus: '<line x1="5" y1="12" x2="19" y2="12"/>',
    search: '<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    filter: '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
    sort: '<polyline points="7 8 12 3 17 8"/><polyline points="7 16 12 21 17 16"/>',
    refresh: '<polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>',
    check: '<polyline points="20 6 9 17 4 12"/>',
    checkCircle: '<circle cx="12" cy="12" r="9"/><polyline points="8.5 12.5 11 15 15.5 9.5"/>',
    close: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    print: '<polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    open: '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>',
    play: '<polygon points="6 4 20 12 6 20 6 4"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.09a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.09a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    back: '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>',
    arrowRight: '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>',
    chevronDown: '<polyline points="6 9 12 15 18 9"/>',
    chevronUp: '<polyline points="18 15 12 9 6 15"/>',
    chevronLeft: '<polyline points="15 18 9 12 15 6"/>',
    chevronRight: '<polyline points="9 18 15 12 9 6"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M5 20a7 7 0 0 1 14 0"/>',
    users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M17.5 14a5.5 5.5 0 0 1 4 5.5"/>',
    lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    unlock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.6-1.5"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M11 12l9-9"/><path d="M17 6l3 3"/>',
    block: '<circle cx="12" cy="12" r="9"/><line x1="5.6" y1="5.6" x2="18.4" y2="18.4"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><polyline points="3 7 12 13 21 7"/>',
    bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>',
    calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    clock: '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/>',
    folder: '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>',
    file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
    book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    school: '<path d="M22 10v6"/><path d="M2 10l10-5 10 5-10 5-10-5z"/><path d="M6 12v5c0 2 2.7 3 6 3s6-1 6-3v-5"/>',
    archive: '<polyline points="21 8 21 21 3 21 3 8"/><rect x="1" y="3" width="22" height="5" rx="1"/><line x1="10" y1="12" x2="14" y2="12"/>',
    restore: '<polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/>',
    star: '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    bookmark: '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>',
    bookmarkAdded: '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/><polyline points="9 10 11 12 15 8"/>',
    flag: '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/>',
    link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
    send: '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
    share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>',
    tag: '<path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><circle cx="7" cy="7" r="1"/>',
    info: '<circle cx="12" cy="12" r="9"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    warning: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    eyeOff: '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/>',
    grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>',
    list: '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    phone: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.86 19.86 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.86 19.86 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.58 2.81.7A2 2 0 0 1 22 16.92z"/>',
    mapPin: '<path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    power: '<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/><line x1="12" y1="2" x2="12" y2="12"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
    save: '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>',
    award: '<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/>',
    report: '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
    comment: '<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>',
    zoomIn: '<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/>',
    fullscreen: '<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/>',
    qr: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><line x1="14" y1="14" x2="21" y2="14"/><line x1="14" y1="18" x2="17" y2="18"/><line x1="21" y1="18" x2="21" y2="21"/><line x1="17" y1="21" x2="21" y2="21"/>',
    teachers: '<rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/><circle cx="12" cy="9" r="2"/><path d="M9 14a3 3 0 0 1 6 0"/>',
    departments: '<path d="M22 10v6"/><path d="M2 10l10-5 10 5-10 5-10-5z"/><path d="M6 12v5c0 2 2.7 3 6 3s6-1 6-3v-5"/>',
    lostFound: '<path d="M21 10V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l2-1.14"/><path d="M16.5 9.4L7.55 4.24"/><polyline points="3.29 7 12 12 20.71 7"/><line x1="12" y1="22" x2="12" y2="12"/><circle cx="18.5" cy="15.5" r="2.5"/><line x1="20.27" y1="17.27" x2="22" y2="19"/>',
    megaphone: '<path d="M18 8a3 3 0 0 1 0 6"/><path d="M10 8v11a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-5"/><path d="M12 8l4.524-3.77A.9.9 0 0 1 18 4.922v12.156a.9.9 0 0 1-1.476.692L12 14H4a1 1 0 0 1-1-1v-2a1 1 0 0 1 1-1h8"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    sidebarToggle: '<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="9" y1="3" x2="9" y2="21"/>',
    carousel: '<rect x="6" y="4" width="12" height="16" rx="2"/><path d="M2 7v10"/><path d="M22 7v10"/>',
    uiChecks: '<rect x="3" y="4" width="18" height="16" rx="2"/><polyline points="7 10 9 12 13 8"/><line x1="7" y1="16" x2="17" y2="16"/>',
    exams: '<path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/><rect x="9" y="3" width="6" height="4" rx="1"/><path d="M9 14l2 2 4-4"/>',
    building: '<rect x="4" y="3" width="16" height="18" rx="1"/><line x1="9" y1="21" x2="9" y2="16"/><line x1="15" y1="21" x2="15" y2="16"/><line x1="8" y1="7" x2="10" y2="7"/><line x1="14" y1="7" x2="16" y2="7"/><line x1="8" y1="11" x2="10" y2="11"/><line x1="14" y1="11" x2="16" y2="11"/>',
    activity: '<polyline points="22 12 18 12 15 20 9 4 6 12 2 12"/>',
    inventory: '<path d="M21 8l-9-5-9 5v8l9 5 9-5V8z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
    personCheckFill: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><polyline points="16 11 18 13 22 9"/>',
    swap: '<polyline points="17 2 21 6 17 10"/><line x1="3" y1="6" x2="21" y2="6"/><polyline points="7 22 3 18 7 14"/><line x1="21" y1="18" x2="3" y2="18"/>',
    newspaper: '<path d="M4 4h14v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4z"/><path d="M18 8h2a1 1 0 0 1 1 1v9a2 2 0 0 1-2 2h-1"/><line x1="8" y1="8" x2="14" y2="8"/><line x1="8" y1="12" x2="14" y2="12"/><line x1="8" y1="16" x2="12" y2="16"/>',
    dashboardCustom: '<rect x="3" y="3" width="7" height="18" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    calendarWeek: '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/><rect x="7" y="13" width="3" height="3"/><rect x="14" y="13" width="3" height="3"/>',
    bank: '<polygon points="12 2 2 7 22 7 12 2"/><line x1="4" y1="10" x2="4" y2="18"/><line x1="9" y1="10" x2="9" y2="18"/><line x1="15" y1="10" x2="15" y2="18"/><line x1="20" y1="10" x2="20" y2="18"/><line x1="2" y1="21" x2="22" y2="21"/>',
    translate: '<path d="M5 8l6 6"/><path d="M4 14l6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="M22 22l-5-10-5 10"/><path d="M14 18h6"/>',
    globe: '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><line x1="3" y1="12" x2="21" y2="12"/>',
    microscope2: '<circle cx="7" cy="12" r="3"/><circle cx="17" cy="12" r="3"/><line x1="10" y1="12" x2="14" y2="12"/><path d="M4 19h16"/>',
    lightbulb: '<path d="M9 18h6"/><path d="M10 21h4"/><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14"/>',
    richtext: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="16" y2="17"/>',
    health: '<rect x="3" y="4" width="18" height="16" rx="2"/><polyline points="6 12 9 12 11 8 13 16 15 12 18 12"/>',
    food: '<path d="M18 8h1a4 4 0 0 1 0 8h-1"/><path d="M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8z"/><line x1="6" y1="2" x2="6" y2="4"/><line x1="10" y1="2" x2="10" y2="4"/><line x1="14" y1="2" x2="14" y2="4"/>',
    sports: '<path d="M6 9H4a2 2 0 0 1-2-2V5h4"/><path d="M18 9h2a2 2 0 0 0 2-2V5h-4"/><path d="M6 3h12v7a6 6 0 0 1-12 0V3z"/><line x1="12" y1="16" x2="12" y2="21"/><line x1="8" y1="21" x2="16" y2="21"/>',
    music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    palette: '<circle cx="13.5" cy="6.5" r=".75"/><circle cx="17.5" cy="10.5" r=".75"/><circle cx="8.5" cy="7.5" r=".75"/><circle cx="6.5" cy="12.5" r=".75"/><path d="M12 2a10 10 0 0 0 0 20 2 2 0 0 0 2-2v-.5a2 2 0 0 1 2-2h1.5a4.5 4.5 0 0 0 4.5-4.5A9.97 9.97 0 0 0 12 2z"/>',
    computer: '<rect x="2" y="4" width="20" height="13" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>',
    code: '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    calculator: '<rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="11" x2="8.01" y2="11"/><line x1="12" y1="11" x2="12.01" y2="11"/><line x1="16" y1="11" x2="16.01" y2="11"/><line x1="8" y1="15" x2="8.01" y2="15"/><line x1="12" y1="15" x2="12.01" y2="15"/><line x1="16" y1="15" x2="16.01" y2="15"/>',
    arrowUp: '<line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/>',
    stars: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"/><path d="M19 3l.7 1.8L21.5 5.5 19.7 6.2 19 8l-.7-1.8L16.5 5.5l1.8-.7L19 3z"/>',
    shieldExclamation: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
    wifiOff: '<line x1="1" y1="1" x2="23" y2="23"/><path d="M16.72 11.06A10.94 10.94 0 0 1 19 12.55"/><path d="M5 12.55a10.94 10.94 0 0 1 5.17-2.39"/><path d="M10.71 5.05A16 16 0 0 1 22.58 9"/><path d="M1.42 9a15.91 15.91 0 0 1 4.7-2.88"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/>',
    zoomOut: '<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="8" y1="11" x2="14" y2="11"/>',
    database: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3"/>',
    sliders: '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
    bolt: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    cloudOff: '<path d="M22.61 16.95A5 5 0 0 0 18 10h-1.26a8 8 0 0 0-7.05-6M5 5a8 8 0 0 0 4 15h9a5 5 0 0 0 1.7-.3"/><line x1="1" y1="1" x2="23" y2="23"/>',
    pause: '<circle cx="12" cy="12" r="9"/><line x1="10" y1="15" x2="10" y2="9"/><line x1="14" y1="15" x2="14" y2="9"/>',
    headphones: '<path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/>',
    camera: '<path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/>',
    video: '<polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/>',
    smartphone: '<rect x="5" y="2" width="14" height="20" rx="2"/><line x1="12" y1="18" x2="12.01" y2="18"/>',
    tablet: '<rect x="4" y="2" width="16" height="20" rx="2"/><line x1="12" y1="18" x2="12.01" y2="18"/>',
    grip: '<circle cx="9" cy="6" r="1"/><circle cx="9" cy="12" r="1"/><circle cx="9" cy="18" r="1"/><circle cx="15" cy="6" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="15" cy="18" r="1"/>',
    heart: '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>',
    alertOctagon: '<polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
    alertCircle: '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
    swapHorizontal: '<path d="M8 3 4 7l4 4"/><path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/>',
    wrench: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    briefcase: '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
    paperclip: '<path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
    incident: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>'
  };

  /* Friendly aliases → canonical key */
  var ALIASES = {
    /* Navigation & Sidebar Aliases */
    'co_present': 'teachers',
    'assignment_ind': 'user',
    'verified_user': 'shield',
    'group_add': 'users',
    'support_agent': 'user',
    'account_balance': 'bank',
    'bar_chart': 'report',
    'menu_book': 'book',
    'location_city': 'building',
    'calendar_view_week': 'calendarWeek',
    'calendar_month': 'calendar',
    'date_range': 'calendar',
    'view_week': 'calendarWeek',
    'inventory_2': 'lostFound',
    'dashboard_customize': 'dashboardCustom',
    'view_quilt': 'grid',
    'grid_view': 'grid',
    'grid-four': 'grid',
    'services': 'grid',
    'local_activity': 'activity',
    'business_center': 'building',
    'how_to_reg': 'personCheckFill',
    'circle': 'circle',
    'help_outline': 'help',
    'help-outline': 'help',
    'help-circle': 'help',
    'question': 'help',
    'support': 'help',
    'menu_open': 'sidebarToggle',
    'menu-open': 'sidebarToggle',
    'view_carousel': 'carousel',
    'view-carousel': 'carousel',
    'megaphone': 'megaphone',
    'announcements': 'megaphone',
    'announcement': 'megaphone',
    'lost-found': 'lostFound',
    'lostfound': 'lostFound',
    'package': 'lostFound',
    'package-search': 'lostFound',
    'notebook': 'notebook',
    'book-open': 'notebook',
    'chalkboard-teacher': 'teachers',
    'chalkboard': 'classes',
    'chart-bar': 'report',
    'books': 'book',
    'buildings': 'building',
    'calendar-blank': 'calendar',
    /* Master action mapping aliases */
    'wifi-slash': 'wifiOff', 'arrows-clockwise': 'refresh', 'arrow-clockwise': 'refresh',
    'arrow-counter-clockwise': 'restore', 'warning-circle': 'warning',
    'shield-warning': 'shieldExclamation', 'lock-key': 'lock',
    'clock-countdown': 'clock', 'sign-out': 'logout', 'arrow-right': 'arrowRight',
    'caret-right': 'chevronRight', 'caret-left': 'chevronLeft', 'caret-down': 'chevronDown',
    'caret-up': 'chevronUp', 'user-plus': 'user', 'chalkboard-simple': 'classes',
    'users-three': 'users', 'check-circle': 'checkCircle', 'calendar-check': 'calendar',
    house: 'home', 'home-page': 'home', main: 'home',
    overview: 'dashboard', board: 'dashboard',
    gradebook: 'grades', scoring: 'grades',
    schedule: 'timetable', routine: 'timetable',
    roster: 'users', enrolled: 'users',
    student: 'user', teacher: 'user', principal: 'user', admin: 'shield',
    eye: 'view', 'eye-line': 'view', preview: 'view',
    pencil: 'edit', 'edit-2': 'edit', 'edit-3': 'edit', create: 'edit', write: 'edit',
    trash: 'delete', 'trash-2': 'delete', remove: 'delete', bin: 'delete', 'delete-forever': 'delete',
    ellipsis: 'more', 'more-vertical': 'more', 'more-horizontal': 'more', options: 'more', menu: 'more',
    'external-link': 'open', 'open-in-new': 'open', external: 'open', launch: 'open', linkExternal: 'open',
    'play-circle': 'play', 'play-circle-outline': 'play', 'play-circle-fill': 'play', enter: 'play', start: 'play',
    gear: 'settings', cog: 'settings', config: 'settings', sliders: 'settings',
    plus: 'add', 'plus-circle': 'add', new: 'add',
    magnifier: 'search', 'magnifying-glass': 'search', find: 'search',
    funnel: 'filter', funnelX: 'filter', 'filter-list': 'filter', filterList: 'filter',
    'sort-arrows': 'sort', arrowsSort: 'sort', swap: 'sort',
    reload: 'refresh', sync: 'refresh', 'rotate-cw': 'refresh',
    approve: 'check', ok: 'check', tick: 'check', done: 'check', accept: 'check', confirm: 'check',
    reject: 'close', x: 'close', cancel: 'close', 'x-circle': 'close', deny: 'close',
    printer: 'print', 'content-copy': 'copy', duplicate: 'copy', clone: 'copy',
    'arrow-back': 'back', 'arrow-left': 'back', previous: 'back',
    expand: 'chevronDown', 'expand-more': 'chevronDown', collapse: 'chevronUp', 'expand-less': 'chevronUp',
    'chevron-down': 'chevronDown', 'chevron-up': 'chevronUp', 'chevron-left': 'chevronLeft', 'chevron-right': 'chevronRight',
    person: 'user', profile: 'user', account: 'user', 'account-circle': 'user',
    group: 'users', people: 'users', teams: 'users',
    password: 'key', credential: 'key', credentials: 'key', 'lock-reset': 'key', reset: 'key',
    ban: 'block', suspend: 'block', forbidden: 'block', disabled: 'block',
    security: 'shield', privacy: 'shield', verified: 'shield',
    email: 'mail', message: 'mail', envelope: 'mail',
    notification: 'bell', alarm: 'bell', 'notifications': 'bell', campaign: 'megaphone',
    date: 'calendar',
    time: 'clock', history: 'clock', recent: 'clock',
    directory: 'folder', collections: 'folder', 'folder-open': 'folder',
    document: 'file', docs: 'file', 'file-text': 'documents', transcript: 'file', assignment: 'file',
    lesson: 'book', curriculum: 'book', course: 'book', 'menu-book': 'book', subject: 'book', subjects: 'book',
    'class': 'school', classes: 'school', 'graduation-cap': 'departments', grade: 'school',
    archiveBox: 'archive', 'move-to-archive': 'archive', box: 'archive',
    undo: 'restore', 'restore-page': 'restore', recover: 'restore',
    favorite: 'star', favourite: 'star', featured: 'star', 'workspace-premium': 'star', premium: 'star',
    'bookmark-border': 'bookmark', 'bookmark-added': 'bookmarkAdded', bookmarked: 'bookmarkAdded', 'save-to-library': 'bookmark',
    reportFlag: 'flag', 'report-problem': 'flag', priority: 'flag',
    url: 'link', attach: 'link', 'insert-link': 'link',
    submit: 'send', paperPlane: 'send', publish: 'send', 'send': 'send',
    'share-2': 'share', 'ios-share': 'share', export: 'share',
    label: 'tag', tags: 'tag', category: 'tag', 'sell': 'tag',
    'info-circle': 'info', about: 'info',
    alert: 'warning', 'alert-triangle': 'warning', attention: 'warning',
    'circle-alert': 'alertCircle', 'alert-circle': 'alertCircle', 'circle_alert': 'alertCircle',
    'alert-octagon': 'alertOctagon', 'octagon-alert': 'alertOctagon',
    'swap-horizontal': 'swapHorizontal', 'swap_horizontal': 'swapHorizontal', swap: 'swapHorizontal',
    replace: 'swapHorizontal', 'replace-arrows': 'swapHorizontal',
    'arrow-left-right': 'swapHorizontal', 'arrows-left-right': 'swapHorizontal',
    'eye-off': 'eyeOff', hide: 'eyeOff', 'visibility-off': 'eyeOff',
    'dashboard-view': 'dashboard', 'view-module': 'grid', cards: 'grid',
    'list-view': 'list', rows: 'list', table: 'list', 'table-rows': 'list',
    telephone: 'phone', call: 'phone', contact: 'phone',
    location: 'mapPin', address: 'mapPin', place: 'mapPin', campus: 'mapPin', 'location-city': 'mapPin',
    shutdown: 'power', offline: 'power', deactivate: 'power',
    signout: 'logout', exit: 'logout', 'log-out': 'logout',
    disk: 'save', download2: 'download', picture: 'image', photo: 'image', avatar: 'image',
    certificate: 'award', medal: 'award', badge: 'award', 'workspace-premium-2': 'award', 'emoji_events': 'award', trophy: 'sports', quiz: 'uiChecks', 'quiz-2': 'uiChecks', assignment: 'uiChecks', fact_check: 'uiChecks', 'task_alt': 'checkCircle',
    analytics: 'report', 'assessment': 'report', 'bar-chart': 'report', stats: 'report', reports: 'report',

    /* ── Material Symbols names that appear in NAV configs & pages ── */
    apartment: 'building', domain: 'building', business: 'building',
    'local-activity': 'activity', 'inventory-2': 'inventory',
    'how-to-reg': 'personCheckFill', grading: 'grades', 'folder-shared': 'folder',
    'swap-horiz': 'swap', newspaper: 'newspaper',
    'dashboard-customize': 'dashboardCustom', 'calendar-view-week': 'calendarWeek',
    'account-balance': 'bank', translate: 'translate', language: 'globe',
    science: 'lightbulb', biotech: 'health', psychology: 'lightbulb',
    draw: 'edit', 'history-edu': 'richtext', public: 'globe', 'pin-drop': 'mapPin',
    'medical-services': 'health', restaurant: 'food', 'sports-soccer': 'sports',
    'music-note': 'music', palette: 'palette', computer: 'computer',
    code: 'code', markdown: 'code', functions: 'calculator',
    'signpost-split': 'departments', 'person-vcard': 'user',
    /* ── Legacy Material Symbols action names ─────────────────
       (underscores are normalised to hyphens by resolve(), so
        material `more_vert` reaches us as `more-vert`)         */
    visibility: 'view',
    'more-vert': 'more', 'more-horiz': 'more', 'more-vert-fill': 'more',
    'file-download': 'download', 'file-upload': 'upload', 'upload-file': 'upload',
    'download-for-offline': 'download', 'download-done': 'download',
    'edit-note': 'edit', 'edit-document': 'edit', 'edit-square': 'edit', 'edit-fill': 'edit',
    'delete-outline': 'delete', 'delete-forever-fill': 'delete',
    'filter-alt': 'filter', 'filter-alt-off': 'filter', 'filter-list-alt': 'filter',
    'swap-vert': 'sort', 'sort-by-alpha': 'sort', 'swap-vert-fill': 'sort',
    'arrow-forward': 'chevronRight', 'arrow-forward-ios': 'chevronRight',
    'arrow-back-ios': 'chevronLeft',
    'calendar-month': 'calendar', calendar_today: 'calendar',
    'power-settings-new': 'power', 'grid-view': 'grid', 'list-alt': 'list',
    'location-on': 'mapPin', 'place-fill': 'mapPin',
    description: 'file', drafts: 'file', 'article': 'file', 'task': 'file',
    unarchive: 'restore', 'settings-backup-restore': 'restore',
    remove: 'minus', 'add-circle': 'add', 'add-box': 'add', 'add-circle-outline': 'add',
    'check-circle': 'checkCircle', 'task-alt': 'checkCircle', 'done-all': 'checkCircle', 'rule': 'checkCircle',
    'person-workspace': 'teachers', 'diagram-3': 'departments', 'clipboard-check': 'exams', 'journal-check': 'grades',
    'mark-email-read': 'mail', 'forward-to-inbox': 'send', 'outbox': 'send',
    'person-add': 'user', 'manage-accounts': 'user', 'person-outline': 'user',
    groups: 'users', 'co-present': 'users', 'diversity-3': 'users',
    'admin-panel-settings': 'shield', 'gpp-good': 'shield', 'verified-user': 'shield',
    'gpp-maybe': 'shield', 'gpp_maybe': 'shield', 'gpp-bad': 'shieldExclamation', 'gpp_bad': 'shieldExclamation',
    'verified': 'checkCircle', 'verified_user': 'shield', 'security': 'shield',
    'assignment': 'documents', 'assignment-turned-in': 'documents',
    'arrow-up': 'arrowUp', 'arrow_up': 'arrowUp', 'north': 'arrowUp',
    'sparkle': 'stars', 'sparkles': 'stars', 'magic': 'stars', 'gemini': 'stars', 'auto-awesome': 'stars', 'auto_awesome': 'stars',
    'menu-book': 'book', 'menu_book': 'book',
    'auto-stories': 'book', 'auto_stories': 'book',
    'terrain': 'globe', 'all-inclusive': 'grid', 'all_inclusive': 'grid',
    'videocam': 'view',
    'lock-open': 'unlock', 'no-accounts': 'block', 'push-pin': 'flag',
    'local-offer': 'tag', tune: 'settings', insights: 'report', 'trending-up': 'report',
    pending: 'clock', 'hourglass-empty': 'clock', 'schedule-send': 'send',
    'toggle-on': 'check', 'toggle-off': 'close', 'launch-fill': 'open',
    'open-in-new-off': 'open', 'system-update-alt': 'refresh', 'autorenew': 'refresh',
    'view-list': 'list', 'view-module-fill': 'grid', 'table-chart': 'report',
    'school-fill': 'school', 'folder-fill': 'folder', 'badge-fill': 'award',
    'notifications-active': 'bell', 'notifications': 'bell', 'grid-on': 'grid',
    'account-tree': 'folder', 'zoom-in': 'zoomIn', 'qr-code': 'qr', 'qr-2': 'qr',
    calculate: 'book', 'function': 'book', 'comment': 'comment', 'chat-bubble': 'comment',
    'chat': 'comment', 'fullscreen': 'fullscreen', 'open-in-full': 'fullscreen',
    'unfolds-more': 'fullscreen', 'add-to-photos': 'fullscreen', 'key-vertical': 'key',
    /* Comprehensive page/module aliases */
    'add-location-alt': 'mapPin', 'location-off': 'mapPin', 'room': 'mapPin', 'travel-explore': 'mapPin',
    'add-task': 'checkCircle', 'apps': 'grid', 'space-dashboard': 'dashboard',
    'arrow-down-left': 'arrowRight', 'arrow-downward': 'download',
    'arrow-square-out': 'open', 'arrows-left-right': 'swap', 'sync-alt': 'swap', 'swipe': 'swap',
    'assignment-late': 'warning', 'assignment-return': 'restore', 'pending-actions': 'clock',
    'attachment': 'link', 'auto-fix-high': 'stars', 'avg-pace': 'activity',
    'bolt': 'bolt', 'cast-connected': 'computer', 'circle-dashed': 'circle', 'circle-notch': 'refresh',
    'cloud-off': 'cloudOff', 'cloud-sync': 'refresh', 'cloud-upload': 'upload', 'sync-saved-locally': 'checkCircle',
    'content-paste': 'copy', 'database': 'database', 'storage': 'database',
    'desktop-windows': 'computer', 'laptop-code': 'computer', 'display-settings': 'sliders',
    'phone-iphone': 'smartphone', 'tablet-mac': 'tablet',
    'difference': 'copy', 'download-simple': 'download', 'drag-indicator': 'grip',
    'event': 'calendar', 'event-available': 'checkCircle', 'event-busy': 'calendar',
    'event-note': 'notebook', 'event-upcoming': 'calendarWeek', 'view-timeline': 'calendarWeek',
    'featured-play-list': 'list', 'feedback': 'comment', 'forum': 'comment', 'rate-review': 'comment',
    'floppy-disk': 'save', 'format-quote': 'richtext', 'formula': 'calculator',
    'gauge': 'activity', 'speed': 'activity', 'monitoring': 'activity', 'monitor-heart': 'health',
    'gavel': 'shield', 'handshake': 'checkCircle', 'headphones': 'headphones',
    'home-repair-service': 'settings', 'hourglass': 'clock', 'hourglass-high': 'clock', 'hourglass-top': 'clock', 'timer': 'clock',
    'identification-badge': 'user', 'identification-card': 'user', 'students': 'users', 'supervisor-account': 'users',
    'inbox': 'mail', 'left-panel-close': 'sidebarToggle', 'local-shipping': 'lostFound',
    'login': 'logout', 'meeting-room': 'building', 'stairs': 'building', 'room-service': 'bell',
    'military-tech': 'award', 'notification-important': 'bell', 'notifications-off': 'bell',
    'pause-circle': 'pause', 'pencil-simple': 'edit', 'pencil-simple-line': 'edit',
    'perm-media': 'image', 'photo-camera': 'camera', 'picture-as-pdf': 'documents',
    'pin': 'flag', 'post-add': 'add', 'qr-code-2': 'qr', 'radar': 'search', 'search-off': 'search',
    'receipt': 'documents', 'receipt-long': 'documents', 'redo': 'refresh',
    'rocket-launch': 'send', 'rss-feed': 'megaphone', 'smart-display': 'video',
    'table-view': 'grid', 'touch-app': 'play', 'tree-structure': 'departments',
    'unfold-more': 'chevronDown', 'wifi-off': 'wifiOff', 'zoom-out': 'zoomOut', 'zoomout': 'zoomOut',
    /* Dialog & legacy names that previously rendered EMPTY (root-cause fix:
       these were used by ux-system presets, teacher-management, modal-system,
       admin pages and global-search but never existed in the registry). */
    'trash3': 'delete', 'trash2': 'delete', 'trash-alt': 'delete', 'trash': 'delete',
    'send-check': 'send', 'send-check-circle': 'send', 'box-arrow-right': 'logout',
    'shield-exclamation': 'shieldExclamation', 'person-x': 'user',
    'exclamation-triangle': 'warning', 'exclamation-triangle-fill': 'warning',
    'exclamation-octagon': 'alertOctagon', 'exclamation-circle': 'alertCircle',
    'clipboard': 'notebook', 'clipboard2': 'notebook', 'alarm-clock': 'clock', 'alarmclock': 'clock'
  };

  /* ── 1b. Material Symbols Outlined ligature catalogue ──────────
     Single semantic mapping from NGIS canonical icon keys to the
     Material Symbols Outlined font (FILL 0, outlined appearance).
     All interface icons across every portal render through this map. */
  var MS_NAMES = {
    circle: 'circle', menu: 'menu', home: 'home', dashboard: 'dashboard',
    grades: 'grade', timetable: 'calendar_clock', notebook: 'book',
    classes: 'meeting_room', documents: 'description', message: 'chat_bubble_outline',
    view: 'visibility', edit: 'edit', delete: 'delete', more: 'more_vert',
    download: 'download', upload: 'upload', add: 'add', minus: 'remove',
    search: 'search', filter: 'filter_list', sort: 'swap_vert', refresh: 'refresh',
    check: 'check', checkCircle: 'check_circle', close: 'close', print: 'print',
    copy: 'content_copy', open: 'open_in_new', play: 'play_arrow', settings: 'settings',
    back: 'arrow_back', arrowRight: 'arrow_forward', chevronDown: 'expand_more',
    chevronUp: 'expand_less', chevronLeft: 'chevron_left', chevronRight: 'chevron_right',
    user: 'person', users: 'group', lock: 'lock', unlock: 'lock_open', key: 'key',
    block: 'block', shield: 'shield', mail: 'mail', bell: 'notifications',
    calendar: 'calendar_month', clock: 'schedule', folder: 'folder', file: 'article',
    book: 'menu_book', school: 'school', archive: 'archive', restore: 'restore',
    star: 'star', bookmark: 'bookmark_border', bookmarkAdded: 'bookmark', flag: 'flag',
    link: 'link', send: 'send', share: 'share', tag: 'sell', info: 'info',
    warning: 'warning', eyeOff: 'visibility_off', grid: 'grid_view', list: 'list',
    phone: 'phone', mapPin: 'location_on', power: 'power_settings_new', logout: 'logout',
    save: 'save', image: 'image', award: 'workspace_premium', report: 'report',
    comment: 'comment', zoomIn: 'zoom_in', fullscreen: 'fullscreen', qr: 'qr_code',
    teachers: 'school', departments: 'apartment', lostFound: 'inventory_2',
    megaphone: 'campaign', help: 'help', sidebarToggle: 'menu',
    carousel: 'view_carousel', uiChecks: 'fact_check', exams: 'assignment',
    building: 'apartment', activity: 'monitoring', inventory: 'inventory_2',
    personCheckFill: 'person_check', swap: 'swap_horiz', newspaper: 'newspaper',
    dashboardCustom: 'dashboard_customize', calendarWeek: 'calendar_view_week',
    bank: 'account_balance', translate: 'translate', globe: 'language',
    microscope2: 'biotech', lightbulb: 'lightbulb', richtext: 'format_text',
    health: 'health_and_safety', food: 'restaurant', sports: 'sports_soccer',
    music: 'music_note', palette: 'palette', computer: 'computer', code: 'code',
    calculator: 'calculate', arrowUp: 'arrow_upward', stars: 'auto_awesome',
    shieldExclamation: 'gpp_maybe', wifiOff: 'wifi_off', zoomOut: 'zoom_out',
    database: 'database', sliders: 'tune', bolt: 'bolt', cloudOff: 'cloud_off',
    pause: 'pause', headphones: 'headphones', camera: 'photo_camera', video: 'videocam',
    smartphone: 'smartphone', tablet: 'tablet', grip: 'drag_indicator',
    heart: 'favorite_border', alertOctagon: 'error', alertCircle: 'error_outline',
    swapHorizontal: 'swap_horiz', wrench: 'build', briefcase: 'work',
    paperclip: 'attach_file', incident: 'report_problem'
  };

  function resolve(name) {
    if (!name) return null;
    var k = String(name).trim();
    if (PATHS[k]) return k;
    if (ALIASES[k] && PATHS[ALIASES[k]]) return ALIASES[k];
    var lower = k.toLowerCase();
    if (PATHS[lower]) return lower;
    if (ALIASES[lower] && PATHS[ALIASES[lower]]) return ALIASES[lower];
    /* camelCase → kebab fallbacks */
    var kebab = lower.replace(/[_\s]+/g, '-');
    if (PATHS[kebab]) return kebab;
    if (ALIASES[kebab] && PATHS[ALIASES[kebab]]) return ALIASES[kebab];
    var compact = kebab.replace(/-/g, '');
    if (PATHS[compact]) return compact;
    return null;
  }

  function msLigature(name) {
    if (!name) return null;
    var key = resolve(name);
    if (key && MS_NAMES[key]) return MS_NAMES[key];
    var raw = String(name).trim();
    if (/^[a-z][a-z0-9_]*$/.test(raw)) return raw; /* native Material Symbols ligature */
    return null;
  }

  function msMarkup(name, size) {
    var lig = msLigature(name);
    if (!lig) return '';
    size = size || 18;
    /* Material Symbols Outlined, FILL 0 (outlined), consistent 24px optical grid. */
    return '<span class="material-symbols-outlined ngis-ms-icon" style="font-size:' + size +
      'px;" aria-hidden="true" focusable="false" data-ngis-ms="' + lig + '">' + lig + '</span>';
  }

  /* ── 2. Hydration ─────────────────────────────────────────── */
  /* Idempotent: an element already hydrated with the same icon+size is
     skipped, so a full-document refresh() never rewrites the DOM. This
     breaks the MutationObserver → refresh → innerHTML → MutationObserver
     feedback loop that previously kept the main thread busy forever. */
  function hydrate(root) {
    root = root || document;
    var nodes = root.querySelectorAll ? root.querySelectorAll('[data-ngis-icon]') : [];
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      var name = el.getAttribute('data-ngis-icon');
      if (name === 'self') continue;
      var size = el.getAttribute('data-icon-size') || 18;
      var lig = msLigature(name);
      if (!lig) continue;
      var stamp = 'ms:' + lig + ':' + size;
      if (el.__ngisIconStamp === stamp) continue;
      el.innerHTML = msMarkup(lig, size);
      el.__ngisIconStamp = stamp;
    }
  }

  /* ── 2b. Legacy glyph normaliser → Material Symbols Outlined ──
     Converts leftover Phosphor / bare Material Symbols font glyphs into
     consistent Material Symbols Outlined ligatures so every interface
     icon uses one font. Non-interface artwork is never touched. */
  var GLYPH_SEL = 'span.material-symbols-outlined, span.material-symbols, i.ph, i.ph-bold, i.ph-fill, i.ph-light, i.ph-thin, i.ph-duotone';
  var EXCLUDE_CLOSEST = '.ngis-3d-icon, .brand-logo, [data-icon-preserve-fill]';
  var EXCLUDE_SELF = '[data-icon-preserve-fill], .ngis-3d-icon';

  function normalizeIconFonts(root) {
    root = root || document;
    if (!root.querySelectorAll) return;
    var glyphs = root.querySelectorAll(GLYPH_SEL);
    for (var i = 0; i < glyphs.length; i++) {
      var g = glyphs[i];
      if (g.hasAttribute('data-ngis-icon')) continue;          /* hydrated slot */
      if (g.getAttribute('data-ngis-converted')) continue;     /* already done  */
      if (g.matches && g.matches(EXCLUDE_SELF)) continue;
      if (g.closest && g.closest(EXCLUDE_CLOSEST)) continue;
      var name = (g.textContent || '').trim();
      if (!name && g.className) {
        var pm = String(g.className).match(/\bph-(?!bold\b|fill\b|duotone\b|light\b|thin\b)([a-z0-9-]+)\b/i);
        if (pm) name = pm[1];
      }
      if (!name) continue;
      var lig = msLigature(name);
      if (!lig) {
        if (/shield|security|lock|protect|gpp/i.test(name)) lig = 'shield';
        else if (/check|verif|ok/i.test(name)) lig = 'check_circle';
        else if (/warn|alert|error/i.test(name)) lig = 'warning';
        else if (/star|fav/i.test(name)) lig = 'star';
        else if (/user|person|profile/i.test(name)) lig = 'person';
        else if (/file|doc|page/i.test(name)) lig = 'description';
        else if (/folder|dir/i.test(name)) lig = 'folder';
        else if (/arrow.?up|north/i.test(name)) lig = 'arrow_upward';
        else if (/spark|magic|gemini/i.test(name)) lig = 'auto_awesome';
      }
      if (!lig) continue;
      g.setAttribute('data-ngis-converted', lig);
      g.classList.remove('ph', 'ph-bold', 'ph-fill', 'ph-light', 'ph-thin', 'ph-duotone', 'material-symbols');
      g.classList.add('material-symbols-outlined', 'ngis-ms-icon');
      g.setAttribute('aria-hidden', 'true');
      g.textContent = lig;
    }
  }

  /* ── 2c. Legacy inline interface SVG → Material Symbols Outlined ──
     Shared JS modules still emit hardcoded 24×24 stroke-current SVGs.
     This centralized normalizer converts those interface glyphs on hydration
     so 100% of application icons use the single Material Symbols Outlined font.
     Non-interface artwork (160×120 illustrations, 80×80 avatars, animated
     progress rings / checkmark draws, data-icon-preserve-fill) is never touched. */
  var SVG_RULES = [
    [/<circle cx="12" cy="12" r="10" \/>|<path d="M12 6v6m4 6v-6/, 'dashboard'],
    [/x1="18" y1="6" x2="6" y2="18"|M6 18L18 6M6 6l12 12/, 'close'],
    [/cx="11" cy="11" r="[78]"|M21 21l-6-6/, 'search'],
    [/M18 8a6 6 0 0 0-12 0/, 'notifications'],
    [/M19 9l-7 7-7-7|points="6 9 12 15 18 9"/, 'expand_more'],
    [/x2="12\.01" y2="8"/, 'info'],
    [/M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4.*(?:points="7 10 12 15 17 10"|M7 10l5 5 5-5M12 15V3)/, 'download'],
    [/M4 16v1a3 3 0|M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5/, 'upload'],
    [/M4 4v5h\.582|points="23 4 23 10 17 10"|M3 12a9 9 0 1 0 3-6\.7L3 8/, 'refresh'],
    [/cx="12" cy="5" r="1"/, 'more_vert'],
    [/cx="5" cy="12" r="1"/, 'more_horiz'],
    [/M20 6L9 17l-5-5|M5 13l4 4L19 7|points="20 6 9 17 4 12"|uf-design-check/, 'check'],
    [/M22 11\.08V12a10 10 0 1 1-5\.93-9\.14/, 'check_circle'],
    [/x1="4" y1="6" x2="20" y2="6".*x1="4" y1="18" x2="20" y2="18"/, 'menu'],
    [/x1="12" y1="5" x2="12" y2="19"|M12 5v14M5 12h14/, 'add'],
    [/rect x="3" y="4" width="18" height="18"|cx="9" cy="6" r="0\.8"/, 'calendar_month'],
    [/rect x="3" y="5" width="18" height="14"/, 'mail'],
    [/cx="12" cy="8" r="4"/, 'person'],
    [/M9 21H5a2 2 0/, 'logout'],
    [/cx="12" cy="12" r="9" \/><polyline points="12 7 12 12 15 14"/, 'schedule'],
    [/cx="12" cy="12" r="9" \/><ellipse/, 'language'],
    [/points="3 6 5 6 21 6"/, 'delete'],
    [/points="9 18 15 12 9 6"|M9 18l6-6-6-6/, 'chevron_right'],
    [/M15 18l-6-6 6-6|points="15 18 9 12 15 6"/, 'chevron_left'],
    [/M1 12s4-8 11-8|M2 12s3\.5-7/, 'visibility'],
    [/M11 4H4a2 2 0 0 0-2 2v14/, 'edit'],
    [/polygon points="22 3 2 3 10 12\.46/, 'filter_list'],
    [/rect x="9" y="9" width="13" height="13"/, 'content_copy'],
    [/M4 21v-7M4 10V3M12 21v-9/, 'tune'],
    [/M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z/, 'shield'],
    [/M18 13v6a2 2 0 0 1-2 2H5/, 'open_in_new'],
    [/(?:M22 10v6M2 10l10-5 10 5-10 5z|M22 10v6.*M2 10l10-5)/, 'school'],
    [/M3 9\.5L12 3l9 6\.5V20/, 'home'],
    [/cx="9" cy="8" r="3\.5"/, 'group'],
    [/M2 5a2 2 0 0 1 2-2h16/, 'desktop_windows'],
    [/x1="18" y1="20" x2="18" y2="10"/, 'bar_chart'],
    [/M19\.4 15a1\.65 1\.65 0/, 'settings'],
    [/M9 5H7a2 2 0 0 0-2 2v12/, 'content_paste'],
    [/M14 2H6a2 2 0 0 0-2 2v16/, 'description']
  ];
  var SVG_EXCLUDE = /animate-spin|ngis-ptr-arc|ngis-check-path|ngis-check-mark|ngis-check-ring|ngis-undo-ring|uf-design-ring|nrg-check-mark|nrg-check-circle/;

  function normalizeInlineSvgs(root) {
    root = root || document;
    if (!root.querySelectorAll) return;
    var svgs = root.querySelectorAll('svg');
    for (var i = 0; i < svgs.length; i++) {
      var s = svgs[i];
      if (s.getAttribute('data-ngis-converted')) continue;
      if (s.hasAttribute('data-icon-preserve-fill')) continue;
      if (s.closest && s.closest('[data-icon-preserve-fill], .brand-logo, .ngis-3d-icon')) continue;
      var vb = s.getAttribute('viewBox') || '';
      if (vb && vb !== '0 0 24 24') continue;
      var inner = (s.innerHTML || '')
        .replace(/<\/(?:path|polyline|line|circle|rect|polygon|ellipse)>/gi, ' />')
        .replace(/\s*\/>/g, ' />')
        .replace(/\s+/g, ' ')
        .trim();
      if (!inner || inner.indexOf('+') >= 0) continue;
      var cls = String(s.getAttribute('class') || '');
      if (SVG_EXCLUDE.test(cls + ' ' + inner)) continue;
      var rawW = s.getAttribute('width') || '';
      var w = parseFloat(rawW);
      if (!isFinite(w) || w <= 0) {
        try { w = parseFloat(getComputedStyle(s).width); } catch (e) { w = 0; }
      }
      if (!isFinite(w) || w <= 0 || w > 28) continue;
      var lig = null;
      for (var r = 0; r < SVG_RULES.length; r++) {
        if (SVG_RULES[r][0].test(inner)) { lig = SVG_RULES[r][1]; break; }
      }
      if (!lig) continue;
      var span = document.createElement('span');
      span.className = (cls.replace(/\bngis-svg-icon\b/g, '').trim() +
        ' material-symbols-outlined ngis-ms-icon').trim();
      span.style.fontSize = Math.round(w) + 'px';
      span.setAttribute('aria-hidden', 'true');
      span.setAttribute('focusable', 'false');
      span.setAttribute('data-ngis-converted', lig);
      span.textContent = lig;
      s.parentNode.replaceChild(span, s);
    }
  }

  /* ── 3. Action dropdown engine ────────────────────────────── */
  var openMenuEl = null;
  var openTriggerEl = null;

  function isVisible(el) {
    return !!(el && el.offsetParent !== null);
  }

  function hasClippingAncestor(el) {
    var p = el.parentElement;
    while (p && p !== document.body && p.nodeType === 1) {
      var st = window.getComputedStyle(p);
      if (st.overflow !== 'visible' || st.overflowX !== 'visible' || st.overflowY !== 'visible') {
        return true;
      }
      p = p.parentElement;
    }
    return false;
  }

  function placeMenu(menu, trigger) {
    var tr = trigger.getBoundingClientRect();
    var rect = menu.getBoundingClientRect();
    var vw = window.innerWidth || document.documentElement.clientWidth;
    var vh = window.innerHeight || document.documentElement.clientHeight;
    var margin = 8;

    var left = tr.right - rect.width;
    if (left < margin) left = margin;
    if (left + rect.width > vw - margin) left = vw - margin - rect.width;

    var top = tr.bottom + 6;
    if (top + rect.height > vh - margin) {
      top = tr.top - rect.height - 6;
      if (top < margin) top = Math.max(margin, vh - margin - rect.height);
    }

    menu.style.left = Math.round(left) + 'px';
    menu.style.top = Math.round(top) + 'px';
  }

  function closeAll() {
    var menus = document.querySelectorAll('.action-dropdown-menu.show');
    for (var i = 0; i < menus.length; i++) {
      menus[i].classList.remove('show', 'is-floating');
      menus[i].style.left = '';
      menus[i].style.top = '';
      var t = menus[i].__ngisTrigger;
      if (t) t.setAttribute('aria-expanded', 'false');
    }
    openMenuEl = null;
    openTriggerEl = null;
  }

  function dropMenuEl(el) {
    if (!el) return null;
    var direct = el.querySelector ? el.querySelector('.action-dropdown-menu') : null;
    if (direct) return direct;
    var dd = el.closest && el.closest('.action-dropdown');
    return dd ? dd.querySelector('.action-dropdown-menu') : null;
  }

  /* ── 4. Standalone-upgradable icon buttons ────────────────── */
  function openMenu(menu, trigger) {
    if (!menu) return;
    var isOpen = menu.classList.contains('show') && openMenuEl === menu;
    closeAll();
    if (isOpen) return;

    menu.classList.add('show');
    menu.__ngisTrigger = trigger || null;
    if (trigger) trigger.setAttribute('aria-expanded', 'true');

    if (hasClippingAncestor(menu)) {
      menu.classList.add('is-floating');
      placeMenu(menu, trigger || menu);
    }
    openMenuEl = menu;
    openTriggerEl = trigger || null;
  }

  function toggle(target, trigger) {
    var menu = dropMenuEl(target);
    if (!menu) return;
    if (menu.classList.contains('show') && openMenuEl === menu) closeAll();
    else openMenu(menu, trigger || target);
  }

  function items(menu) {
    return Array.prototype.filter.call(
      menu.querySelectorAll('.action-dropdown-item'),
      function (it) { return !it.disabled && it.getAttribute('aria-disabled') !== 'true'; }
    );
  }

  function focusItem(menu, index) {
    var list = items(menu);
    if (!list.length) return;
    if (index < 0) index = list.length - 1;
    if (index >= list.length) index = 0;
    list[index].focus();
  }

  /* ── 5. Global listeners (delegated, single instance) ─────── */
  function bind() {
    if (bind._done) return;
    bind._done = true;

    document.addEventListener('click', function (e) {
      var item = e.target.closest && e.target.closest('.action-dropdown-item');
      if (item) {
        /* Choosing an action always closes the menu it belongs to */
        closeAll();
        return;
      }
      var trigger = e.target.closest && e.target.closest('[data-dropdown-toggle], .action-dropdown > [data-ngis-icon="more"], .action-dropdown-toggle');
      if (trigger) {
        e.preventDefault();
        e.stopPropagation();
        toggle(trigger, trigger);
        return;
      }
      if (!e.target.closest || !e.target.closest('.action-dropdown-menu')) {
        closeAll();
      }
    }, true);

    document.addEventListener('keydown', function (e) {
      var menu = openMenuEl;
      if (!menu) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        closeAll();
        if (openTriggerEl && openTriggerEl.focus) openTriggerEl.focus();
        return;
      }
      if (e.key === 'Tab') { closeAll(); return; }
      var active = document.activeElement;
      var insideMenu = menu.contains(active);
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        if (!insideMenu) focusItem(menu, 0);
        else {
          var list = items(menu);
          focusItem(menu, list.indexOf(active) + 1);
        }
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        if (!insideMenu) focusItem(menu, -1);
        else {
          var l2 = items(menu);
          focusItem(menu, l2.indexOf(active) - 1);
        }
      } else if (e.key === 'Home') {
        e.preventDefault(); focusItem(menu, 0);
      } else if (e.key === 'End') {
        e.preventDefault(); focusItem(menu, -1);
      }
    });

    /* Trigger keyboard: Enter/Space/ArrowDown opens */
    document.addEventListener('keydown', function (e) {
      var trigger = e.target.closest && e.target.closest('[data-dropdown-toggle], .action-dropdown-toggle');
      if (!trigger) return;
      if (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ') {
        var menu = dropMenuEl(trigger);
        if (!menu) return;
        e.preventDefault();
        openMenu(menu, trigger);
        focusItem(menu, 0);
      }
    });

    var reposition = function () {
      if (openMenuEl && openMenuEl.classList.contains('is-floating') && openMenuEl.__ngisTrigger) {
        placeMenu(openMenuEl, openMenuEl.__ngisTrigger);
      } else if (openMenuEl) {
        closeAll();
      }
    };
    window.addEventListener('resize', reposition, { passive: true });
    window.addEventListener('scroll', reposition, { passive: true, capture: true });
  }

  /* ── 6. Mutation observer: hydrate dynamically added rows ─── */
  function refresh(root) { hydrate(root); normalizeIconFonts(root); normalizeInlineSvgs(root); }

  function observe() {
    if (!window.MutationObserver || observe._done) return;
    observe._done = true;
    var pending = false;
    var observer = new MutationObserver(function () {
      if (pending) return;
      pending = true;
      window.requestAnimationFrame(function () {
        pending = false;
        /* Refresh the whole document: late mutation batches that arrived
           while `pending` was true would otherwise be dropped, leaving
           asynchronously rendered nav/slots (e.g. published-nav sidebars)
           permanently un-hydrated. */
        refresh(document);
        /* Keep any open menu anchored to its trigger */
        if (openMenuEl && openMenuEl.classList.contains('is-floating') && openMenuEl.__ngisTrigger) {
          placeMenu(openMenuEl, openMenuEl.__ngisTrigger);
        }
      });
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
  }

  /* ── 7. Boot ──────────────────────────────────────────────── */
  function boot() {
    refresh(document);
    bind();
    observe();
  }

  /* ── 8. Public API ────────────────────────────────────────── */
  var api = {
    icon: msMarkup,
    iconNames: Object.keys(PATHS),
    materialNames: MS_NAMES,
    hydrate: hydrate,
    hydrateAll: function () { refresh(document); },
    normalize: normalizeIconFonts,
    normalizeInlineSvgs: normalizeInlineSvgs,
    /* ActionDropdown */
    ActionDropdown: {
      open: function (target, trigger) { var m = dropMenuEl(target); if (m) openMenu(m, trigger || target); },
      close: closeAll,
      closeAll: closeAll,
      toggle: toggle
    }
  };

  window.NGIS = window.NGIS || {};
  window.NGIS.icon = msMarkup;
  window.NGIS.materialNames = MS_NAMES;
  window.NGIS.hydrate = hydrate;
  window.NGIS.normalizeInlineSvgs = normalizeInlineSvgs;
  /* Canonical alias — 7+ shared modules (ux-system dialogs, pagination,
     exam calendars, search, academic calendar) call NGIS.hydrateIcons.
     It never existed, so every dynamically injected icon silently
     failed to render. Keep BOTH names forever. */
  window.NGIS.hydrateIcons = hydrate;
  window.NGIS.icons = PATHS;
  window.NGIS_ICONS = PATHS;
  window.ActionDropdown = api.ActionDropdown;
  window.NGISActionIcons = api.ActionDropdown;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  /* Hydrate immediately as well (icon slots may exist before DOMContentLoaded) */
  if (document.readyState === 'interactive' || document.readyState === 'complete') {
    refresh(document);
  }
})();
