/**
 * ============================================================================
 * NGIS ERP — Master Global Expanding-Chip Floating Bottom Navigation Engine
 * New Gateway International School · Modern Expanding-Chip Navigation System
 *
 * Requirements & Features:
 * - Floating horizontal capsule container centered at bottom (max-width 480px, height 64px)
 * - Morphing Expanding-Chip: Inactive tabs are compact 48x48px circles with neutral icons;
 *   Active tab expands into a pill with Forest Green (#176B45) background, white icon,
 *   and smooth text label reveal (180-240ms transition)
 * - Strict AGENTS.md compliance: NO BOLD FONTS (font-weight <= 500), official Bootstrap SVGs
 * - Role-specific navigation for Student, Teacher, Principal, Admin, Super Admin, Staff
 * - Automatic active tab detection based on pathname, query, and context
 * - Smooth scroll-to-top when tapping the currently active tab
 * - Multilingual support (English, Khmer, Chinese) synced with navbar.js
 * - Collision avoidance with mobile sidebar drawer, modal dialogs, and virtual keyboard
 * - Tablet & Mobile (<= 1024px) display; Desktop (>= 1025px) suppressed
 * ============================================================================
 */

(function (window, document) {
  "use strict";

  // Prevent multiple instantiations
  if (window.__NGIS_CHIP_NAV_INITIALIZED__) return;
  window.__NGIS_CHIP_NAV_INITIALIZED__ = true;

  /**
   * Unified Thin Outlined SVGs (24x24, 1.5px stroke) for mobile bottom nav (24px)
   */
  const svgOut = (d) => '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>';
  const ICONS = {
    home: svgOut('<path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9.5z"/><polyline points="9 21 9 13 15 13 15 21"/>'),
    exams: svgOut('<path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/><rect x="9" y="3" width="6" height="4" rx="1"/><path d="M9 14l2 2 4-4"/>'),
    grades: svgOut('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M9 15l2 2 4-4"/>'),
    departments: svgOut('<path d="M22 10v6"/><path d="M2 10l10-5 10 5-10 5-10-5z"/><path d="M6 12v5c0 2 2.7 3 6 3s6-1 6-3v-5"/>'),
    person: svgOut('<circle cx="12" cy="8" r="4"/><path d="M5 20a7 7 0 0 1 14 0"/>'),
    classes: svgOut('<path d="M2 5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5z"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>'),
    students: svgOut('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M17.5 14a5.5 5.5 0 0 1 4 5.5"/>'),
    documents: svgOut('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/>'),
    reports: svgOut('<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>'),
    users: svgOut('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M17.5 14a5.5 5.5 0 0 1 4 5.5"/>'),
    settings: svgOut('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.09a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.09a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'),
    services: svgOut('<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/>'),
    lostFound: svgOut('<path d="M21 10V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l2-1.14"/><path d="M16.5 9.4L7.55 4.24"/><polyline points="3.29 7 12 12 20.71 7"/><line x1="12" y1="22" x2="12" y2="12"/><circle cx="18.5" cy="15.5" r="2.5"/><line x1="20.27" y1="17.27" x2="22" y2="19"/>')
  };

  /**
   * Multilingual translations
   */
  const TRANSLATIONS = {
    home: { en: "Home", km: "ទំព័រដើម", zh: "首页" },
    exams: { en: "Exams", km: "ការប្រឡង", zh: "考试" },
    grades: { en: "Grades", km: "ពិន្ទុ", zh: "成绩" },
    departments: { en: "Depts", km: "ដេប៉ាតឺម៉ង់", zh: "院系" },
    profile: { en: "Profile", km: "គណនី", zh: "个人" },
    classes: { en: "Classes", km: "ថ្នាក់រៀន", zh: "班级" },
    students: { en: "Students", km: "សិស្ស", zh: "学生" },
    work: { en: "Work", km: "កិច្ចការ", zh: "作业" },
    reports: { en: "Reports", km: "របាយការណ៍", zh: "报告" },
    users: { en: "Users", km: "អ្នកប្រើប្រាស់", zh: "用户" },
    cms: { en: "CMS", km: "មាតិកា", zh: "内容" },
    settings: { en: "Settings", km: "ការកំណត់", zh: "设置" },
    services: { en: "Services", km: "សេវាកម្ម", zh: "服务" },
    lostFound: { en: "Lost&Found", km: "បាត់បង់", zh: "失物" },
    campuses: { en: "Campuses", km: "សាខា", zh: "校区" }
  };

  /**
   * Safe URL Resolver
   */
  function resolveUrl(path) {
    if (window.location.protocol === "file:") {
      const isSub = window.location.pathname.includes("/pages/");
      return (isSub ? "../../" : "") + path;
    }
    return "/" + path.replace(/^\//, "");
  }

  /**
   * Role Configuration with 4-5 Primary Destinations
   */
  const PORTAL_TABS = {
    student: [
      { id: "home", labelKey: "home", icon: "home", href: "pages/student/student.html" },
      { id: "exams", labelKey: "exams", icon: "exams", href: "pages/student/student-exams.html" },
      { id: "grades", labelKey: "grades", icon: "grades", href: "pages/student/student-grades.html" },
      { id: "departments", labelKey: "departments", icon: "departments", href: "pages/shared/department.html" },
      { id: "profile", labelKey: "profile", icon: "person", href: "pages/student/student-profile.html" }
    ],
    teacher: [
      { id: "home", labelKey: "home", icon: "home", href: "pages/teacher/teacher.html" },
      { id: "roster", labelKey: "classes", icon: "classes", href: "pages/teacher/teacher-roster.html" },
      { id: "work", labelKey: "work", icon: "documents", href: "pages/teacher/teacher-submissions.html" },
      { id: "reports", labelKey: "reports", icon: "reports", href: "pages/teacher/teacher-reports.html" },
      { id: "profile", labelKey: "profile", icon: "person", href: "pages/teacher/teacher-profile.html" }
    ],
    principal: [
      { id: "home", labelKey: "home", icon: "home", href: "pages/principal/principal.html" },
      { id: "classes", labelKey: "classes", icon: "classes", href: "pages/principal/principal-classes.html" },
      { id: "students", labelKey: "students", icon: "students", href: "pages/principal/principal-student-profiles.html" },
      { id: "reports", labelKey: "reports", icon: "reports", href: "pages/principal/principal-reports.html" },
      { id: "profile", labelKey: "profile", icon: "person", href: "pages/principal/principal-profile.html" }
    ],
    admin: [
      { id: "home", labelKey: "home", icon: "home", href: "pages/admin/admin.html" },
      { id: "users", labelKey: "users", icon: "users", href: "pages/admin/admin-users-students.html" },
      { id: "classes", labelKey: "classes", icon: "classes", href: "pages/admin/admin-classes.html" },
      { id: "cms", labelKey: "cms", icon: "reports", href: "pages/admin/admin-dashboard-content.html" },
      { id: "settings", labelKey: "settings", icon: "settings", href: "pages/admin/admin-security.html" }
    ],
    superadmin: [
      { id: "home", labelKey: "home", icon: "home", href: "pages/admin/admin.html" },
      { id: "users", labelKey: "users", icon: "users", href: "pages/admin/admin-users-students.html" },
      { id: "classes", labelKey: "classes", icon: "classes", href: "pages/admin/admin-classes.html" },
      { id: "cms", labelKey: "cms", icon: "reports", href: "pages/admin/admin-dashboard-content.html" },
      { id: "settings", labelKey: "settings", icon: "settings", href: "pages/admin/admin-security.html" }
    ],
    staff: [
      { id: "services", labelKey: "services", icon: "services", href: "pages/admin/admin-services.html" },
      { id: "lostFound", labelKey: "lostFound", icon: "documents", href: "pages/principal/principal-lost-found.html" },
      { id: "campuses", labelKey: "campuses", icon: "departments", href: "pages/admin/admin-campuses.html" },
      { id: "settings", labelKey: "settings", icon: "settings", href: "pages/admin/admin-security.html" }
    ]
  };

  /**
   * Determine current role
   */
  function detectRole() {
    const bodyRole = document.body.getAttribute("data-role");
    if (bodyRole && PORTAL_TABS[bodyRole]) return bodyRole;

    const path = (window.location.pathname || "").toLowerCase();
    if (path.includes("/teacher/")) return "teacher";
    if (path.includes("/principal/")) return "principal";
    if (path.includes("/admin/")) return "admin";
    if (path.includes("/student/")) return "student";

    const userRaw = localStorage.getItem("ngis_user");
    if (userRaw) {
      try {
        const u = JSON.parse(userRaw);
        if (u.role && PORTAL_TABS[u.role.toLowerCase()]) return u.role.toLowerCase();
      } catch (e) {}
    }
    return "student";
  }

  /**
   * Determine active tab based on file and context
   */
  function detectActiveTab(role, tabs) {
    const path = (window.location.pathname || "").toLowerCase();
    const file = (path.split("/").pop() || "").toLowerCase();

    /* Detail pages inherit the tab of the module they belong to — never an
       unrelated tab just because the filename contains "profile". */
    const DETAIL_PARENT_TAB = {
      "teacher-student-profile.html": "roster"
    };
    if (DETAIL_PARENT_TAB[file]) return DETAIL_PARENT_TAB[file];

    // 1. Exact match on tab's href filename
    for (const tab of tabs) {
      const tabFile = (tab.href.split("/").pop() || "").toLowerCase();
      if (file === tabFile) return tab.id;
    }

    // 2. Contextual mappings per role
    if (role === "student") {
      if (file.includes("exam")) return "exams";
      if (file.includes("grade")) return "grades";
      if (file.includes("department")) return "departments";
      if (file.includes("profile")) return "profile";
      if (file.includes("assignment")) return "exams";
      if (file.includes("student.html") || file === "" || file === "index.html") return "home";
    }

    if (role === "teacher") {
      if (file.includes("roster") || file.includes("class") || file.includes("lesson")) return "roster";
      if (file.includes("report")) return "reports";
      if (file.includes("submission") || file.includes("gradebook") || file.includes("exam") || file.includes("document")) return "work";
      if (file.includes("profile")) return "profile";
      if (file.includes("teacher.html")) return "home";
    }

    if (role === "principal") {
      if (file.includes("class")) return "classes";
      if (file.includes("student") || file.includes("registration")) return "students";
      if (file.includes("report") || file.includes("activity") || file.includes("teacher")) return "reports";
      if (file.includes("profile")) return "profile";
      if (file.includes("principal.html")) return "home";
    }

    if (role === "admin" || role === "superadmin") {
      if (file.includes("user") || file.includes("student") || file.includes("teacher") || file.includes("employee")) return "users";
      if (file.includes("class") || file.includes("timetable")) return "classes";
      if (file.includes("report") || file.includes("dashboard-content") || file.includes("news")) return "cms";
      if (file.includes("setting") || file.includes("security") || file.includes("role") || file.includes("dictionary")) return "settings";
      if (file.includes("admin.html")) return "home";
    }

    return tabs[0].id;
  }

  /**
   * Get current language
   */
  function getLang() {
    return localStorage.getItem("ngis_lang") || "en";
  }

  /**
   * Build the Expanding-Chip Dock HTML
   */
  function renderDock(role) {
    const tabs = PORTAL_TABS[role] || PORTAL_TABS.student;
    const activeId = detectActiveTab(role, tabs);
    const lang = getLang();

    const itemsHtml = tabs.map((tab) => {
      const isActive = tab.id === activeId;
      const labelObj = TRANSLATIONS[tab.labelKey] || { en: tab.id };
      const labelText = labelObj[lang] || labelObj.en;
      const svgIcon = ICONS[tab.icon] || ICONS.home;
      const targetUrl = resolveUrl(tab.href);

      return (
        '<a href="' + targetUrl + '" ' +
          'class="ngis-chip-item' + (isActive ? ' is-active' : '') + '" ' +
          'data-id="' + tab.id + '" ' +
          'data-label-key="' + tab.labelKey + '" ' +
          'aria-label="' + labelText + '" ' +
          'title="' + labelText + '" ' +
          (isActive ? 'aria-current="page" ' : '') +
          'role="tab" ' +
          'aria-selected="' + (isActive ? 'true' : 'false') + '">' +
          '<span class="ngis-chip-icon" aria-hidden="true">' + svgIcon + '</span>' +
          '<span class="ngis-chip-label">' + labelText + '</span>' +
        '</a>'
      );
    }).join("");

    return (
      '<nav class="ngis-chip-dock" id="ngisChipDock" data-role="' + role + '" role="navigation" aria-label="Bottom Navigation">' +
        '<div class="ngis-chip-dock-track" role="tablist">' +
          itemsHtml +
        '</div>' +
      '</nav>'
    );
  }

  /**
   * Attach Interaction Listeners
   */
  function bindInteractions(dockEl) {
    if (!dockEl || dockEl.dataset.interactionsBound === "true") return;
    dockEl.dataset.interactionsBound = "true";

    const items = Array.from(dockEl.querySelectorAll(".ngis-chip-item"));

    items.forEach((item) => {
      item.addEventListener("click", function (e) {
        if (item.classList.contains("is-active")) {
          // If tapping already active chip, scroll smoothly to page top
          e.preventDefault();
          window.scrollTo({ top: 0, behavior: "smooth" });
          return;
        }

        // Instant visual feedback: collapse previous active, expand this chip
        items.forEach((it) => {
          it.classList.remove("is-active");
          it.removeAttribute("aria-current");
          it.setAttribute("aria-selected", "false");
        });

        item.classList.add("is-active");
        item.setAttribute("aria-current", "page");
        item.setAttribute("aria-selected", "true");
      });

      // Keyboard arrow navigation
      item.addEventListener("keydown", function (e) {
        let targetIndex = -1;
        const currentIndex = items.indexOf(item);

        if (e.key === "ArrowRight") {
          targetIndex = (currentIndex + 1) % items.length;
        } else if (e.key === "ArrowLeft") {
          targetIndex = (currentIndex - 1 + items.length) % items.length;
        }

        if (targetIndex !== -1) {
          e.preventDefault();
          items[targetIndex].focus();
        }
      });
    });

    if (!window.__NGIS_CHIP_NAV_WIN_BOUND__) {
      window.__NGIS_CHIP_NAV_WIN_BOUND__ = true;
      // Listen for language changes from navbar.js
      window.addEventListener("ngis:lang-changed", function (e) {
        const activeDock = document.getElementById("ngisChipDock");
        if (!activeDock) return;
        const newLang = e.detail && e.detail.lang ? e.detail.lang : getLang();
        updateLabels(activeDock, newLang);
      });

      // Handle virtual keyboard and drawer open states
      window.addEventListener("resize", function () {
        const activeDock = document.getElementById("ngisChipDock");
        if (!activeDock) return;
        if (window.innerHeight < 480) {
          activeDock.classList.add("is-hidden");
        } else {
          activeDock.classList.remove("is-hidden");
        }
      }, { passive: true });
    }
  }

  /**
   * Update text labels when language switches
   */
  function updateLabels(dockEl, lang) {
    if (!dockEl) return;
    const items = dockEl.querySelectorAll(".ngis-chip-item");
    items.forEach((item) => {
      const labelKey = item.getAttribute("data-label-key");
      const labelObj = TRANSLATIONS[labelKey];
      if (labelObj) {
        const text = labelObj[lang] || labelObj.en;
        const labelSpan = item.querySelector(".ngis-chip-label");
        if (labelSpan) labelSpan.textContent = text;
        item.setAttribute("aria-label", text);
        item.setAttribute("title", text);
      }
    });
  }

  /**
   * Purge obsolete bottom navigation elements from DOM
   */
  function purgeLegacyNav() {
    const oldIds = ["bottomnav", "mobBottomNav"];
    oldIds.forEach((id) => {
      const el = document.getElementById(id);
      if (el && el.id !== "ngisChipDock") {
        el.remove();
      }
    });

    const oldClasses = document.querySelectorAll(".bottomnav, .bottom-dock-nav, .mob-bottomnav:not(#ngisChipDock)");
    oldClasses.forEach((el) => el.remove());
  }

  /**
   * Master Initializer
   */
  let waitingForDockStyles = false;
  function init() {
    // Never mount an unstyled navigation tree during a cold/slow CSS load.
    let stylesheet = document.querySelector('link[href*="bottom-nav.css"]');
    if (!stylesheet) {
      stylesheet = document.createElement('link');
      stylesheet.rel = 'stylesheet';
      stylesheet.href = resolveUrl('assets/css/bottom-nav.css?v=2.1');
      stylesheet.setAttribute('data-ngis-shell', '');
      document.head.appendChild(stylesheet);
    }
    if (!stylesheet.sheet) {
      if (!waitingForDockStyles) {
        waitingForDockStyles = true;
        stylesheet.addEventListener('load', function () { waitingForDockStyles = false; init(); }, {once:true});
        stylesheet.addEventListener('error', function () { waitingForDockStyles = false; }, {once:true});
      }
      return;
    }
    // Suppress on desktop if page loaded at desktop resolution
    const role = detectRole();

    // Remove legacy bottom bars
    purgeLegacyNav();

    let dock = document.getElementById("ngisChipDock");
    if (!dock) {
      const container = document.createElement("div");
      container.innerHTML = renderDock(role);
      dock = container.firstElementChild;
      document.body.appendChild(dock);
    }

    bindInteractions(dock);
  }

  // Self-initialize on DOM ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  function syncRoute(targetUrl, pageCfg) {
    const dock = document.getElementById("ngisChipDock");
    if (!dock) return;
    const role = (pageCfg && pageCfg.role ? String(pageCfg.role).toLowerCase() : "") || detectRole();
    if (dock.getAttribute("data-role") !== role) {
      const tmp = document.createElement("div");
      tmp.innerHTML = renderDock(role);
      const nextNav = tmp.firstElementChild;
      if (nextNav) {
        dock.innerHTML = nextNav.innerHTML;
        dock.setAttribute("data-role", role);
        dock.dataset.interactionsBound = "false";
        bindInteractions(dock);
        return;
      }
    }
    const tabs = PORTAL_TABS[role] || PORTAL_TABS.student;
    const activeId = detectActiveTab(role, tabs);
    dock.querySelectorAll(".ngis-chip-item").forEach((item) => {
      const isMatch = item.getAttribute("data-id") === activeId;
      item.classList.toggle("is-active", isMatch);
      item.setAttribute("aria-selected", isMatch ? "true" : "false");
      if (isMatch) item.setAttribute("aria-current", "page");
      else item.removeAttribute("aria-current");
    });
    updateLabels(dock, getLang());
    if (window.innerHeight >= 480) dock.classList.remove("is-hidden");
  }

  // Export public API
  window.NGISChipNav = {
    init: init,
    syncRoute: syncRoute,
    purgeLegacyNav: purgeLegacyNav,
    getRole: detectRole
  };

})(window, document);
