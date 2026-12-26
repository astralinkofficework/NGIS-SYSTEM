/**
 * ============================================================================
 * NGIS ERP — Master Global Responsive Navigation Controller v2.0
 * New Gateway International School — Centralized Responsive Enterprise Navbar
 * Transparent Background & Unified Master Topbar System Across All Portals
 * Conforms to Reference Design (media_1795361187575_616ce27b.jpg) & AGENTS.md
 * ============================================================================
 */
(function (window, document) {
  'use strict';

  if (window.__NGIS_NAVBAR_INITIALIZED__) return;
  window.__NGIS_NAVBAR_INITIALIZED__ = true;

  // Path resolution helpers
  var pathname = window.location.pathname || '';
  var isPages = pathname.indexOf('/pages/') !== -1;
  var rootPrefix = isPages ? '../../' : '';

  var DASHBOARDS = {
    student: rootPrefix + "pages/student/student.html",
    teacher: rootPrefix + "pages/teacher/teacher.html",
    principal: rootPrefix + "pages/principal/principal.html",
    admin: rootPrefix + "pages/admin/admin.html",
    superadmin: rootPrefix + "pages/admin/admin.html"
  };

  var CALENDARS = {
    student: rootPrefix + "pages/student/student-calendar.html",
    teacher: rootPrefix + "pages/teacher/teacher-calendar.html",
    principal: rootPrefix + "pages/principal/principal-calendar.html",
    admin: rootPrefix + "pages/admin/admin-calendar.html",
    superadmin: rootPrefix + "pages/admin/admin-calendar.html"
  };

  var DEFAULT_AVATAR = 'data:image/svg+xml;charset=UTF-8,' + encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80"><rect width="80" height="80" rx="40" fill="#F2F6F3"/><circle cx="40" cy="29" r="13" fill="none" stroke="#64746A" stroke-width="3"/><path d="M16 69c2-14 11-22 24-22s22 8 24 22" fill="none" stroke="#64746A" stroke-width="3" stroke-linecap="round"/></svg>'
  );

  var PROFILES = {
    student: {
      role: "Student",
      profileUrl: rootPrefix + "pages/student/student-profile.html",
      settingsUrl: rootPrefix + "pages/student/student-profile.html",
      notifUrl: rootPrefix + "pages/student/student-notifications.html",
      calUrl: rootPrefix + "pages/student/student-calendar.html"
    },
    teacher: {
      role: "Teacher",
      profileUrl: rootPrefix + "pages/teacher/teacher-profile.html",
      settingsUrl: rootPrefix + "pages/teacher/teacher-profile.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=teacher",
      calUrl: rootPrefix + "pages/teacher/teacher-calendar.html"
    },
    principal: {
      role: "Principal",
      profileUrl: rootPrefix + "pages/principal/principal-profile.html",
      settingsUrl: rootPrefix + "pages/principal/principal-profile.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=principal",
      calUrl: rootPrefix + "pages/principal/principal-calendar.html"
    },
    admin: {
      role: "Admin",
      profileUrl: rootPrefix + "pages/admin/admin-security.html",
      settingsUrl: rootPrefix + "pages/admin/admin-system-general-setting.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=admin",
      calUrl: rootPrefix + "pages/admin/admin-calendar.html"
    },
    superadmin: {
      role: "Super Admin",
      profileUrl: rootPrefix + "pages/admin/admin-security.html",
      settingsUrl: rootPrefix + "pages/admin/admin-system-general-setting.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=superadmin",
      calUrl: rootPrefix + "pages/admin/admin-calendar.html"
    }
  };

  // State
  var identityRequestId = 0;
  var state = {
    role: "student",
    user: Object.assign({}, PROFILES.student),
    authenticated: false,
    identityRole: "",
    identityStatus: "loading",
    notifications: [],
    unreadCount: 0,
    isNotifOpen: false,
    isQuickOpen: false,
    isAccountOpen: false,
    lang: localStorage.getItem("ngis-lang") || "en",
    theme: localStorage.getItem("ngis-theme") || "light"
  };

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (character) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character];
    });
  }

  function normalizeRole(value) {
    var role = String(value || "").toLowerCase().replace(/[\s-]+/g, "_");
    if (role === "editor" || role === "staff") return "admin";
    if (role === "super_admin" || role === "superadministrator") return "superadmin";
    return role;
  }

  function roleLabel(role) {
    return (PROFILES[role] && PROFILES[role].role) || "Account";
  }

  function roleFromIdentity(user) {
    return normalizeRole(user && (user.portal || user.role));
  }

  function displayName(user) {
    var whole = String(user && (user.name || user.fullName) || "").trim();
    if (whole) return whole;
    var first = String(user && user.firstName || "").trim();
    var last = String(user && user.lastName || "").trim();
    return [first, last].filter(Boolean).join(" ");
  }

  function accountField(account, key) {
    var fields = account && Array.isArray(account.fields) ? account.fields : [];
    for (var i = 0; i < fields.length; i++) {
      if (fields[i] && fields[i].key === key) return fields[i].value;
    }
    return "";
  }

  function tokenForIdentity() {
    try {
      if (window.NGISAuth && typeof window.NGISAuth.getToken === "function") {
        return window.NGISAuth.getToken() || "";
      }
      return localStorage.getItem("ngis_token") || "";
    } catch (e) { return ""; }
  }

  async function fetchIdentityPayload(path, token) {
    var headers = token ? { Authorization: "Bearer " + token } : {};
    var response = await window.fetch(path, { method: "GET", cache: "no-store", credentials: "same-origin", headers: headers });
    var payload = null;
    try { payload = await response.json(); } catch (e) {}
    if (!response.ok || !payload || !payload.data) throw new Error("Authenticated identity is unavailable.");
    return payload.data;
  }

  function safeAvatarUrl(value) {
    var raw = String(value || "").trim();
    if (!raw) return DEFAULT_AVATAR;
    if (raw === DEFAULT_AVATAR) return raw;
    if (raw.charAt(0) === "/" && raw.charAt(1) !== "/") return raw;
    try {
      var parsed = new URL(raw, window.location.href);
      if (parsed.protocol === "https:" || (parsed.origin === window.location.origin && parsed.protocol === "http:")) {
        return parsed.href;
      }
    } catch (e) {}
    return DEFAULT_AVATAR;
  }

  function setAvatar(img, url, name) {
    if (!img) return;
    img.alt = name || "Account profile photo";
    img.onerror = function () {
      img.onerror = null;
      img.src = DEFAULT_AVATAR;
    };
    img.src = safeAvatarUrl(url);
  }

  function applyNavbarIdentity(user) {
    state.user = user;
    state.authenticated = true;
    state.identityRole = state.role;
    state.identityStatus = "ready";
    var name = user.name || "Account";
    var nameNodes = document.querySelectorAll(".ngis-profile-name, .ngis-account-header-name");
    Array.prototype.forEach.call(nameNodes, function (node) { node.textContent = name; });
    Array.prototype.forEach.call(document.querySelectorAll(".ngis-profile-role, .ngis-account-header-role-badge"), function (node) {
      node.textContent = user.role || roleLabel(state.role);
    });
    Array.prototype.forEach.call(document.querySelectorAll(".ngis-account-header-meta"), function (node) {
      if (state.role !== "student") node.textContent = user.roleMeta || "";
      else {
        node.setAttribute("data-ngis-student-classes", "self");
        node.setAttribute("data-ngis-student-classes-strict", "true");
      }
    });
    Array.prototype.forEach.call(document.querySelectorAll(".ngis-profile-avatar, .ngis-mobile-avatar-img, .ngis-account-header-avatar"), function (img) {
      setAvatar(img, user.avatar, name);
    });
    Array.prototype.forEach.call(document.querySelectorAll("#ngisNavProfileChip, #ngisMobileProfileBtn"), function (button) {
      button.disabled = false;
      button.removeAttribute("aria-disabled");
      button.setAttribute("aria-label", "Account menu for " + name);
    });
    if (state.role === "student" && window.NGISStudentClasses && typeof window.NGISStudentClasses.refresh === "function") {
      window.NGISStudentClasses.refresh();
    }
    window.dispatchEvent(new CustomEvent("ngis:navbar-identity-ready", { detail: { role: state.role, name: name } }));
  }

  function setNavbarIdentityUnavailable() {
    identityRequestId += 1;
    closeAllPanels();
    state.authenticated = false;
    state.identityRole = "";
    state.identityStatus = "unavailable";
    state.user = Object.assign({}, PROFILES[state.role] || PROFILES.student, {
      name: "Account unavailable",
      roleMeta: "",
      avatar: DEFAULT_AVATAR
    });
    Array.prototype.forEach.call(document.querySelectorAll(".ngis-profile-name, .ngis-account-header-name"), function (node) {
      node.textContent = "Account unavailable";
    });
    Array.prototype.forEach.call(document.querySelectorAll(".ngis-profile-avatar, .ngis-mobile-avatar-img, .ngis-account-header-avatar"), function (img) {
      setAvatar(img, DEFAULT_AVATAR, "Account unavailable");
    });
    Array.prototype.forEach.call(document.querySelectorAll("#ngisNavProfileChip, #ngisMobileProfileBtn"), function (button) {
      button.disabled = true;
      button.setAttribute("aria-disabled", "true");
      button.setAttribute("aria-label", "Account unavailable");
    });
    window.dispatchEvent(new CustomEvent("ngis:navbar-identity-unavailable", { detail: { role: state.role } }));
  }

  async function hydrateNavbarIdentity() {
    var requestId = ++identityRequestId;
    var requestedRole = state.role;
    var token = tokenForIdentity();
    try {
      var identity = await fetchIdentityPayload("/api/auth/me", token);
      var identityRole = roleFromIdentity(identity);
      if (!identityRole || identityRole !== requestedRole) throw new Error("Authenticated portal does not match this page.");
      var account = null;
      if (requestedRole === "student") {
        account = await fetchIdentityPayload("/api/account/me", token);
        if (roleFromIdentity(account) !== requestedRole) throw new Error("Student profile identity is unavailable.");
      }
      var name = account ? String(accountField(account, "fullName") || "").trim() : "";
      if (!name) name = displayName(identity);
      if (!name) throw new Error("Authenticated name is unavailable.");
      if (requestId !== identityRequestId || requestedRole !== state.role) return;
      applyNavbarIdentity(Object.assign({}, PROFILES[requestedRole] || PROFILES.student, {
        name: name,
        role: roleLabel(requestedRole),
        roleMeta: "",
        email: account ? accountField(account, "email") : identity.email || "",
        avatar: account ? account.avatarUrl : (identity.avatar || "")
      }));
    } catch (error) {
      if (requestId === identityRequestId && requestedRole === state.role) setNavbarIdentityUnavailable();
    }
  }

  /**
   * Detect current portal role without treating stored profile data as authority.
   */
  function detectRole() {
    var r = (document.body && (document.body.getAttribute("data-role") || document.body.getAttribute("data-portal"))) ||
            (window.PAGE && window.PAGE.role) || "student";
    var nextRole = normalizeRole(r) || "student";
    if (nextRole !== state.role) {
      state.role = nextRole;
      state.user = Object.assign({}, PROFILES[state.role] || PROFILES.student);
      state.authenticated = false;
      state.identityRole = "";
      state.identityStatus = "loading";
    }
    return state.role;
  }

  /**
   * Render unified thin outlined SVGs (24x24, 1.5px stroke)
   */
  function iconSvg(name) {
    var map = {
      "search": "search", "bell": "bell", "calendar": "calendar",
      "grid": "grid", "menu": "menu", "close": "close",
      "chevron-down": "chevronDown", "chevron-right": "chevronRight",
      "user": "user", "settings": "settings", "help": "help",
      "logout": "logout", "clipboard": "documents", "book": "book",
      "announcement": "megaphone", "users": "users", "chart": "report",
      "departments": "departments", "shield": "shield"
    };
    var size = (name === "bell" || name === "calendar" || name === "grid" || name === "menu") ? 22 : (name === "chevron-down" || name === "chevron-right" ? 14 : 18);
    if (window.NGIS && typeof window.NGIS.icon === "function") {
      return window.NGIS.icon(map[name] || name, size);
    }
    var o = function (inner) {
      return '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" class="bi ngis-svg-icon" aria-hidden="true">' + inner + '</svg>';
    };
    if (name === "search") return o('<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>');
    if (name === "bell") return o('<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>');
    if (name === "calendar") return o('<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>');
    if (name === "grid") return o('<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/>');
    if (name === "menu") return o('<line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="20" y2="18"/>');
    if (name === "close") return o('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>');
    if (name === "chevron-down") return o('<polyline points="6 9 12 15 18 9"/>');
    if (name === "chevron-right") return o('<polyline points="9 18 15 12 9 6"/>');
    if (name === "user") return o('<circle cx="12" cy="8" r="4"/><path d="M5 20a7 7 0 0 1 14 0"/>');
    if (name === "settings") return o('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.09a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.09a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>');
    if (name === "help") return o('<circle cx="12" cy="12" r="9"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>');
    if (name === "logout") return o('<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>');
    if (name === "clipboard") return o('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/>');
    if (name === "book") return o('<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>');
    if (name === "announcement") return o('<path d="M18 8a3 3 0 0 1 0 6"/><path d="M10 8v11a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-5"/><path d="M12 8l4.524-3.77A.9.9 0 0 1 18 4.922v12.156a.9.9 0 0 1-1.476.692L12 14H4a1 1 0 0 1-1-1v-2a1 1 0 0 1 1-1h8"/>');
    if (name === "users") return o('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M17.5 14a5.5 5.5 0 0 1 4 5.5"/>');
    if (name === "chart") return o('<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>');
    if (name === "departments") return o('<path d="M22 10v6"/><path d="M2 10l10-5 10 5-10 5-10-5z"/><path d="M6 12v5c0 2 2.7 3 6 3s6-1 6-3v-5"/>');
    if (name === "shield") return o('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>');
    return '';
  }

  /**
   * Relative time formatter
   */
  function formatRelativeTime(dateStr, timeStr) {
    if (!dateStr) return 'Recently';
    try {
      var fullStr = dateStr + (timeStr ? 'T' + timeStr : '');
      var date = new Date(fullStr);
      var now = new Date();
      var diffSec = Math.floor((now - date) / 1000);
      if (isNaN(diffSec)) return dateStr;
      if (diffSec < 60) return 'Just now';
      var diffMin = Math.floor(diffSec / 60);
      if (diffMin < 60) return diffMin + ' min ago';
      var diffHr = Math.floor(diffMin / 60);
      if (diffHr < 24) return diffHr + (diffHr === 1 ? ' hr ago' : ' hrs ago');
      var diffDays = Math.floor(diffHr / 24);
      if (diffDays === 1) return 'Yesterday';
      if (diffDays < 7) return diffDays + ' days ago';
      return dateStr;
    } catch (e) {
      return dateStr;
    }
  }

  /**
   * Build the Master Navbar element
   */
  function buildNavbarElement() {
    var role = detectRole();
    var user = state.user;
    var dashUrl = DASHBOARDS[role] || DASHBOARDS.student;
    var calUrl = CALENDARS[role] || CALENDARS.student;
    var logoUrl = rootPrefix + "assets/images/ngis-seal.svg";
    var fallbackLogo = rootPrefix + "assets/images/logo.png";
    var searchPlaceholder = role === "student" ? "Search classes, lessons, assignments..." :
      (role === "teacher" ? "Search classes, students, assignments..." :
      (role === "principal" ? "Search departments, teachers, classes..." : "Search users, classes, campuses..."));

    var header = document.createElement("header");
    header.className = "ngis-navbar";
    header.id = "ngisGlobalNavbar";
    header.setAttribute("role", "banner");

    header.innerHTML =
      // ── DESKTOP & TABLET ROW (Height 72px) ──────────────────────────────────
      '<div class="ngis-nav-row ngis-nav-desktop-row">' +
        // Left: Single sidebar toggle + the topbar brand shown ONLY when the
        // sidebar is off-canvas (drawer / collapsed). When the sidebar is docked,
        // the sidebar's .side-brand-info is the single brand — the two are
        // mutually exclusive by shell state, never duplicated.
        '<div class="ngis-nav-left">' +
          '<button type="button" class="ngis-nav-btn ngis-nav-collapse-btn hamburger-btn" id="navSidebarCollapseBtn" data-action="toggle-sidebar" aria-label="Toggle navigation" title="Toggle navigation">' +
            iconSvg("menu") +
          '</button>' +
          '<a href="' + dashUrl + '" class="ngis-nav-brand-wrap" aria-label="NGIS Dashboard">' +
            '<img src="' + logoUrl + '" alt="NGIS Crest" class="ngis-nav-brand-crest" width="38" height="38" onerror="this.onerror=null;this.src=\'' + fallbackLogo + '\';">' +
            '<div class="ngis-nav-brand-text">' +
              '<span class="ngis-nav-brand-title">NGIS</span>' +
              '<span class="ngis-nav-brand-sub">New Gateway International School</span>' +
            '</div>' +
          '</a>' +
        '</div>' +

        // Center: Global Search Bar with Ctrl K
        '<div class="ngis-nav-search-wrap" role="search" id="ngisDesktopSearchWrap">' +
          '<span class="ngis-nav-search-icon" aria-hidden="true">' + iconSvg("search") + '</span>' +
          '<input type="search" class="ngis-nav-search-input" id="ngisGlobalSearchInput" placeholder="' + searchPlaceholder + '" data-ngis-search-skip="true" aria-label="Global Search" autocomplete="off" spellcheck="false">' +
          '<button type="button" class="ngis-nav-search-clear" id="ngisDesktopSearchClear" style="display:none;" aria-label="Clear search" title="Clear query">' +
            iconSvg("close") +
          '</button>' +
          '<kbd class="ngis-nav-search-kbd" id="ngisDesktopSearchKbd">Ctrl K</kbd>' +
        '</div>' +

        // Right Controls: Calendar, Bell (with unread dot), 9-dot Grid, Profile Chip
        '<div class="ngis-nav-right">' +
          // 1. Calendar
          '<a href="' + calUrl + '" class="ngis-nav-btn ngis-nav-cal-btn" id="ngisDesktopCalBtn" aria-label="Academic Calendar" title="Academic Calendar">' +
            iconSvg("calendar") +
          '</a>' +

          // 2. Notifications Center
          '<button type="button" class="ngis-nav-btn ngis-nav-notif-btn" id="ngisDesktopNotifBtn" aria-label="Notifications" aria-expanded="false" title="Notifications">' +
            iconSvg("bell") +
            '<span class="ngis-nav-notif-dot" id="ngisDesktopNotifDot" style="display:none;"></span>' +
          '</button>' +

          // 3. Quick Actions 9-Dot Grid
          '<button type="button" class="ngis-nav-btn ngis-nav-quick-btn" id="ngisDesktopQuickBtn" aria-label="Quick Actions" aria-expanded="false" title="Quick Actions">' +
            iconSvg("grid") +
          '</button>' +

          // 4. User Profile Chip
          '<button type="button" class="ngis-nav-profile-chip" id="ngisNavProfileChip" aria-label="Account profile loading" aria-disabled="true" disabled aria-expanded="false" aria-controls="ngisNavAccountPanel">' +
            '<div class="ngis-profile-avatar-wrap">' +
              '<img src="' + escapeHtml(DEFAULT_AVATAR) + '" alt="" class="ngis-profile-avatar">' +
            '</div>' +
            '<div class="ngis-profile-meta">' +
              '<span class="ngis-profile-name">Loading profile…</span>' +
              '<span class="ngis-profile-role">' + escapeHtml(user.role || roleLabel(role)) + '</span>' +
            '</div>' +
            '<span class="ngis-profile-caret">' + iconSvg("chevron-down") + '</span>' +
          '</button>' +
        '</div>' +
      '</div>' +

      // ── MOBILE ROW (Height 60px for <= 767px) ───────────────────────────────
      '<div class="ngis-nav-row ngis-nav-mobile-row">' +
        // Left: Hamburger + Crest + NGIS text
        '<div class="ngis-nav-mobile-left">' +
          '<button type="button" class="ngis-nav-btn ngis-mobile-menu-btn hamburger-btn mobile-hamburger-btn" id="ngisMobileMenuBtn" data-action="toggle-sidebar" aria-label="Open menu" aria-expanded="false" title="Open navigation">' +
            iconSvg("menu") +
          '</button>' +
          '<a href="' + dashUrl + '" class="ngis-nav-brand-wrap" aria-label="NGIS Dashboard">' +
            '<img src="' + logoUrl + '" alt="NGIS Crest" class="ngis-nav-brand-crest" width="34" height="34" onerror="this.onerror=null;this.src=\'' + fallbackLogo + '\';">' +
            '<span class="ngis-nav-brand-title">NGIS</span>' +
          '</a>' +
        '</div>' +

        // Right: Search Trigger + Calendar + Notifications Bell + Profile Avatar
        '<div class="ngis-nav-mobile-right">' +
          '<button type="button" class="ngis-nav-btn ngis-mobile-search-btn" id="ngisMobileSearchBtn" aria-label="Search" aria-expanded="false" title="Search">' +
            iconSvg("search") +
          '</button>' +
          '<a href="' + calUrl + '" class="ngis-nav-btn ngis-mobile-cal-btn" id="ngisMobileCalBtn" aria-label="Calendar">' +
            iconSvg("calendar") +
          '</a>' +
          '<button type="button" class="ngis-nav-btn ngis-mobile-notif-btn" id="ngisMobileNotifBtn" aria-label="Notifications" aria-expanded="false">' +
            iconSvg("bell") +
            '<span class="ngis-nav-notif-dot" id="ngisMobileNotifDot" style="display:none;"></span>' +
          '</button>' +
          '<button type="button" class="ngis-mobile-avatar-btn" id="ngisMobileProfileBtn" aria-label="Account profile loading" aria-disabled="true" disabled aria-expanded="false" aria-controls="ngisNavAccountPanel">' +
            '<img src="' + escapeHtml(DEFAULT_AVATAR) + '" alt="" class="ngis-mobile-avatar-img">' +
          '</button>' +
        '</div>' +
      '</div>' +

      // ── MOBILE SEARCH PANEL ────────────────────────────────────────────────
      '<div class="ngis-nav-mobile-search-panel" id="ngisMobileSearchPanel" aria-hidden="true" style="display:none;">' +
        '<div class="ngis-mobile-search-bar">' +
          '<span class="ngis-mobile-search-icon" aria-hidden="true">' + iconSvg("search") + '</span>' +
          '<input type="search" class="ngis-mobile-search-input" id="ngisMobileSearchInput" placeholder="Search..." data-ngis-search-skip="true" aria-label="Mobile Search" autocomplete="off" spellcheck="false">' +
          '<button type="button" class="ngis-mobile-search-clear" id="ngisMobileSearchClear" style="display:none;" aria-label="Clear search" title="Clear query">' +
            iconSvg("close") +
          '</button>' +
          '<button type="button" class="ngis-mobile-search-cancel" id="ngisMobileSearchCancel">Cancel</button>' +
        '</div>' +
        '<div class="ngis-mobile-search-content" id="ngisMobileSearchContent"></div>' +
      '</div>' +

      // ── FLOATING PANEL 1: NOTIFICATIONS CENTER ───────────────────────────────
      '<div class="ngis-nav-panel ngis-notif-panel" id="ngisNavNotifPanel" aria-hidden="true" style="display:none;">' +
        '<div class="ngis-notif-head">' +
          '<div class="ngis-notif-head-title-wrap">' +
            '<h3 class="ngis-notif-head-title">Notifications</h3>' +
            '<span class="ngis-notif-unread-badge" id="ngisNotifBadge">0</span>' +
          '</div>' +
          '<button type="button" class="ngis-notif-mark-btn" id="ngisNotifMarkAllBtn">Mark all as read</button>' +
        '</div>' +
        '<div class="ngis-notif-body" id="ngisNotifBody">' +
          '<div class="ngis-notif-empty"><p class="ngis-notif-empty-text">Loading notifications...</p></div>' +
        '</div>' +
        '<div class="ngis-notif-foot">' +
          '<a href="' + user.notifUrl + '" class="ngis-notif-foot-link" id="ngisNotifAllLink">' +
            'View All Notifications ' + iconSvg("chevron-right") +
          '</a>' +
        '</div>' +
      '</div>' +

      // ── FLOATING PANEL 2: QUICK ACTIONS ─────────────────────────────────────
      '<div class="ngis-nav-panel ngis-quick-panel" id="ngisNavQuickPanel" aria-hidden="true" style="display:none;">' +
        '<div class="ngis-quick-head">' +
          '<h3 class="ngis-quick-head-title">Quick Actions</h3>' +
        '</div>' +
        '<div class="ngis-quick-body" id="ngisQuickBody">' +
          getQuickActionsHtml(role, rootPrefix) +
        '</div>' +
      '</div>' +

      // ── FLOATING PANEL 3: USER PROFILE MENU ─────────────────────────────────
      '<div class="ngis-nav-panel ngis-account-panel" id="ngisNavAccountPanel" role="region" aria-label="Account menu" aria-hidden="true" style="display:none;">' +
        '<div class="ngis-account-profile-header">' +
          '<img src="' + escapeHtml(DEFAULT_AVATAR) + '" alt="" class="ngis-account-header-avatar">' +
          '<div class="ngis-account-header-info">' +
            '<div class="ngis-account-header-name">Loading profile…</div>' +
            '<span class="ngis-account-header-role-badge">' + escapeHtml(user.role || roleLabel(role)) + '</span>' +
            '<div class="ngis-account-header-meta"' + (role === 'student' ? ' data-ngis-student-classes="self" data-ngis-student-classes-strict="true" data-main-compact' : '') + '>' + (role === 'student' ? 'Main class not assigned' : escapeHtml(user.roleMeta || '')) + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="ngis-account-menu-body">' +
          '<a href="' + user.profileUrl + '" class="ngis-account-link">' +
            '<span class="ngis-account-link-icon">' + iconSvg("user") + '</span>' +
            '<span>My Profile</span>' +
          '</a>' +
          '<a href="' + user.settingsUrl + '" class="ngis-account-link">' +
            '<span class="ngis-account-link-icon">' + iconSvg("settings") + '</span>' +
            '<span>Account Settings</span>' +
          '</a>' +
          '<a href="' + user.notifUrl + '" class="ngis-account-link">' +
            '<span class="ngis-account-link-icon">' + iconSvg("bell") + '</span>' +
            '<span>Notifications</span>' +
          '</a>' +
          '<div class="ngis-account-divider" aria-hidden="true"></div>' +
          '<a href="' + rootPrefix + 'index.html" class="ngis-account-link ngis-account-logout-btn" id="ngisNavLogoutBtn">' +
            '<span class="ngis-account-link-icon text-red-600">' + iconSvg("logout") + '</span>' +
            '<span class="text-red-600">Log Out</span>' +
          '</a>' +
        '</div>' +
      '</div>';

    return header;
  }

  /**
   * Return Quick Actions links markup by role
   */
  function getQuickActionsHtml(role, prefix) {
    if (role === "student") {
      return '' +
        '<a href="' + prefix + 'pages/student/student-timetable.html" data-dept-target="timetable" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("calendar") + '</span>' +
          '<span>View Timetable</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/student/student-assignments.html" data-dept-target="assignments" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("clipboard") + '</span>' +
          '<span>My Assignments</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/shared/lessons.html?portal=student" data-dept-target="elearning" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("book") + '</span>' +
          '<span>Lessons & Materials</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/student/student-calendar.html" data-dept-target="calendar" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("calendar") + '</span>' +
          '<span>Academic Calendar</span>' +
        '</a>';
    }
    if (role === "teacher") {
      return '' +
        '<a href="' + prefix + 'pages/teacher/teacher.html" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("users") + '</span>' +
          '<span>My Classes</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/teacher/teacher-assignments.html" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("clipboard") + '</span>' +
          '<span>Assignments</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/teacher/teacher-lessons.html" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("book") + '</span>' +
          '<span>Lessons & Materials</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/teacher/teacher-calendar.html" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("calendar") + '</span>' +
          '<span>Academic Calendar</span>' +
        '</a>';
    }
    if (role === "principal") {
      return '' +
        '<a href="' + prefix + 'pages/principal/principal.html" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("chart") + '</span>' +
          '<span>Academic Overview</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/shared/department.html?portal=principal" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("departments") + '</span>' +
          '<span>Departments</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/principal/principal-teachers.html" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("users") + '</span>' +
          '<span>Teacher Directory</span>' +
        '</a>' +
        '<a href="' + prefix + 'pages/principal/principal-calendar.html" class="ngis-quick-link">' +
          '<span class="ngis-quick-link-icon">' + iconSvg("calendar") + '</span>' +
          '<span>Academic Calendar</span>' +
        '</a>';
    }
    // Admin & Super Admin default
    return '' +
      '<a href="' + prefix + 'pages/admin/admin-users.html" class="ngis-quick-link">' +
        '<span class="ngis-quick-link-icon">' + iconSvg("users") + '</span>' +
        '<span>User Management</span>' +
      '</a>' +
      '<a href="' + prefix + 'pages/admin/admin-calendar.html" class="ngis-quick-link">' +
        '<span class="ngis-quick-link-icon">' + iconSvg("calendar") + '</span>' +
        '<span>Academic Calendar</span>' +
      '</a>' +
      '<a href="' + prefix + 'pages/admin/admin-system-general-setting.html" class="ngis-quick-link">' +
        '<span class="ngis-quick-link-icon">' + iconSvg("settings") + '</span>' +
        '<span>System Settings</span>' +
      '</a>' +
      '<a href="' + prefix + 'pages/admin/admin-audit-logs.html" class="ngis-quick-link">' +
        '<span class="ngis-quick-link-icon">' + iconSvg("shield") + '</span>' +
        '<span>Audit Logs</span>' +
      '</a>';
  }

  /**
   * Close all floating panels
   */
  function closeAllPanels(restoreFocus) {
    var accountPanel = document.getElementById("ngisNavAccountPanel");
    var returnTarget = null;
    if (restoreFocus && accountPanel && accountPanel.classList.contains("is-open")) {
      var profileTriggers = document.querySelectorAll("#ngisNavProfileChip, #ngisMobileProfileBtn");
      for (var i = 0; i < profileTriggers.length; i++) {
        var candidate = profileTriggers[i];
        if (candidate.getAttribute("aria-controls") === accountPanel.id && candidate.getAttribute("aria-expanded") === "true") {
          returnTarget = candidate;
          break;
        }
      }
      if (returnTarget && !accountPanel.contains(document.activeElement) && document.activeElement !== returnTarget) {
        returnTarget = null;
      }
    }

    state.isNotifOpen = false;
    state.isQuickOpen = false;
    state.isAccountOpen = false;

    var notifPanel = document.getElementById("ngisNavNotifPanel");
    var quickPanel = document.getElementById("ngisNavQuickPanel");
    var mobileSearchPanel = document.getElementById("ngisMobileSearchPanel");

    [notifPanel, quickPanel, accountPanel].forEach(function (panel) {
      if (panel) {
        panel.style.display = "none";
        panel.classList.remove("is-open");
        panel.setAttribute("aria-hidden", "true");
      }
    });

    if (mobileSearchPanel) {
      mobileSearchPanel.style.display = "none";
      mobileSearchPanel.classList.remove("is-open");
      mobileSearchPanel.setAttribute("aria-hidden", "true");
    }

    var notifBtns = document.querySelectorAll("#ngisDesktopNotifBtn, #ngisMobileNotifBtn");
    notifBtns.forEach(function (btn) { btn.setAttribute("aria-expanded", "false"); });
    var quickBtn = document.getElementById("ngisDesktopQuickBtn");
    if (quickBtn) quickBtn.setAttribute("aria-expanded", "false");
    var profileChips = document.querySelectorAll("#ngisNavProfileChip, #ngisMobileProfileBtn");
    profileChips.forEach(function (btn) { btn.setAttribute("aria-expanded", "false"); });
    var mSearchBtn = document.getElementById("ngisMobileSearchBtn");
    if (mSearchBtn) mSearchBtn.setAttribute("aria-expanded", "false");

    if (window.NGISGlobalSearch) {
      if (typeof window.NGISGlobalSearch.close === "function") window.NGISGlobalSearch.close();
      if (typeof window.NGISGlobalSearch.closeMobile === "function") window.NGISGlobalSearch.closeMobile();
    }

    if (returnTarget && returnTarget.isConnected && typeof returnTarget.focus === "function") {
      try { returnTarget.focus({ preventScroll: true }); } catch (e) { returnTarget.focus(); }
    }
  }

  /**
   * Dynamically position panel under anchor button & align upward caret
   */
  function positionDropdownPanel(panel, anchorBtn) {
    if (!panel || !anchorBtn) return;
    var nav = document.getElementById("ngisGlobalNavbar");
    if (!nav) return;

    var navRect = nav.getBoundingClientRect();
    var btnRect = anchorBtn.getBoundingClientRect();
    var panelW = panel.offsetWidth || (panel.id === "ngisNavNotifPanel" ? 380 : (panel.id === "ngisNavAccountPanel" ? 280 : 250));

    if (panel.id === "ngisNavAccountPanel") {
      var availableHeight = Math.max(0, window.innerHeight - navRect.bottom - 20);
      panel.style.setProperty("max-height", availableHeight + "px", "important");
      panel.style.setProperty("overflow-y", "auto", "important");
      panel.style.setProperty("overscroll-behavior", "contain", "important");
      panel.style.setProperty("-webkit-overflow-scrolling", "touch", "important");
    }

    // Align panel cleanly inside navbar width
    var btnCenterFromRight = navRect.right - (btnRect.left + btnRect.width / 2);
    var targetRight = Math.max(12, Math.min(btnCenterFromRight - panelW / 2, navRect.width - panelW - 12));
    panel.style.setProperty("right", targetRight + "px", "important");

    // Align upward triangle caret with center of button
    var caretRight = Math.max(16, Math.min(panelW - 20, btnCenterFromRight - targetRight - 5));
    panel.style.setProperty("--caret-offset-x", caretRight + "px");
  }

  /**
   * Shared fallback department selector popup for student quick actions on pages
   * other than student.html (which defines window.openDeptSelectionModal).
   */
  function openFallbackDeptModal(targetKey) {
    var existing = document.getElementById("ngisQuickDeptModal");
    if (existing && existing.parentNode) existing.parentNode.removeChild(existing);

    var titles = {
      assignments: "Select Department for Assignments",
      timetable: "Select Department for Timetable",
      elearning: "Select Department for Lessons & Materials",
      calendar: "Select Department for Academic Calendar"
    };

    function targetHref(deptKey) {
      var isAll = !deptKey || deptKey === "all";
      var param = isAll ? "" : "?dept=" + encodeURIComponent(deptKey);
      if (targetKey === "timetable") return rootPrefix + "pages/student/student-timetable.html" + param;
      if (targetKey === "calendar") return rootPrefix + "pages/student/student-calendar.html" + param;
      if (targetKey === "elearning") {
        var lessonDept = deptKey === "science" ? "physics" : (deptKey === "social" ? "history" : deptKey);
        return rootPrefix + "pages/shared/lessons.html" + (isAll ? "?portal=student" : "?dept=" + encodeURIComponent(lessonDept) + "&portal=student");
      }
      return rootPrefix + "pages/student/student-assignments.html" + param;
    }

    var depts = [
      { id: "all", name: "All Enrolled Departments", sub: "View across all subjects" },
      { id: "math", name: "Mathematics Department", sub: "Advanced Mathematics (Calculus)" },
      { id: "english", name: "English Department", sub: "English Literature & Composition" },
      { id: "science", name: "Science & STEM Department", sub: "Physics, Chemistry & Biology Labs" },
      { id: "khmer", name: "Khmer Studies Department", sub: "Classical Khmer Literature" },
      { id: "chinese", name: "Chinese Language Department", sub: "Chinese Language (HSK 3)" },
      { id: "social", name: "Social Studies & History", sub: "World History & Civilizations" },
      { id: "cs", name: "Computer Science & ICT", sub: "Data Structures & Python" }
    ];

    var rowsHtml = depts.map(function (d) {
      return '<a href="' + targetHref(d.id) + '" class="ngis-dept-row" data-dept-id="' + d.id + '">' +
        '<div class="ngis-dept-row-left">' +
          '<div class="ngis-dept-row-info">' +
            '<div class="ngis-dept-row-title">' + d.name + '</div>' +
            '<div class="ngis-dept-row-sub">' + d.sub + '</div>' +
          '</div>' +
        '</div>' +
      '</a>';
    }).join("");

    var backdrop = document.createElement("div");
    backdrop.id = "ngisQuickDeptModal";
    backdrop.className = "ngis-dept-modal-backdrop is-open";
    backdrop.setAttribute("role", "dialog");
    backdrop.setAttribute("aria-modal", "true");
    backdrop.innerHTML =
      '<div class="fixed inset-0" style="position:fixed;inset:0;" aria-hidden="true"></div>' +
      '<div class="ngis-dept-modal-dialog">' +
        '<div class="ngis-dept-modal-header">' +
          '<div><h3 class="ngis-dept-modal-title">' + (titles[targetKey] || "Select Department") + '</h3></div>' +
          '<button type="button" class="ngis-dept-modal-close" aria-label="Close dialog">&times;</button>' +
        '</div>' +
        '<div class="ngis-dept-modal-body">' + rowsHtml + '</div>' +
      '</div>';

    function closeFallback() {
      if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
      document.removeEventListener("keydown", onEsc);
    }
    function onEsc(ev) {
      if (ev.key === "Escape") closeFallback();
    }
    backdrop.addEventListener("click", function (ev) {
      if (ev.target === backdrop || ev.target.classList.contains("fixed")) closeFallback();
    });
    var closeBtn = backdrop.querySelector(".ngis-dept-modal-close");
    if (closeBtn) closeBtn.addEventListener("click", closeFallback);
    document.addEventListener("keydown", onEsc);
    document.body.appendChild(backdrop);
  }

  /**
   * Toggle Notifications Panel
   */
  function toggleNotifPanel(anchorBtn) {
    var panel = document.getElementById("ngisNavNotifPanel");
    if (!panel) return;
    if (state.isNotifOpen) {
      closeAllPanels();
    } else {
      closeAllPanels();
      panel.style.display = "flex";
      panel.classList.add("is-open");
      panel.setAttribute("aria-hidden", "false");
      state.isNotifOpen = true;
      if (anchorBtn) {
        anchorBtn.setAttribute("aria-expanded", "true");
        positionDropdownPanel(panel, anchorBtn);
      }
      fetchNotifications();
    }
  }

  /**
   * Toggle Quick Actions Dropdown
   */
  function toggleQuickPanel(anchorBtn) {
    var panel = document.getElementById("ngisNavQuickPanel");
    if (!panel) return;
    if (state.isQuickOpen) {
      closeAllPanels();
    } else {
      closeAllPanels();
      panel.style.display = "flex";
      panel.classList.add("is-open");
      panel.setAttribute("aria-hidden", "false");
      state.isQuickOpen = true;
      if (anchorBtn) {
        anchorBtn.setAttribute("aria-expanded", "true");
        positionDropdownPanel(panel, anchorBtn);
      }
    }
  }

  /**
   * Toggle Account Dropdown
   */
  function toggleAccountPanel(anchorBtn) {
    if (!state.authenticated) return;
    var panel = document.getElementById("ngisNavAccountPanel");
    if (!panel) return;
    if (state.isAccountOpen) {
      closeAllPanels();
    } else {
      closeAllPanels();
      panel.style.display = "flex";
      panel.classList.add("is-open");
      panel.setAttribute("aria-hidden", "false");
      state.isAccountOpen = true;
      if (anchorBtn) {
        anchorBtn.setAttribute("aria-expanded", "true");
        positionDropdownPanel(panel, anchorBtn);
      }
    }
  }

  /**
   * Fallback mock notifications matching the reference design Card 2
   */
  function getFallbackNotifications(role) {
    return [
      {
        id: 1,
        title: "New Assignment Posted",
        message: "Mathematics: Problem Set 3 is now available.",
        date: "10 min ago",
        read: false,
        type: "assignment"
      },
      {
        id: 2,
        title: "Exam Schedule Update",
        message: "The Semester 2 exam schedule has been published.",
        date: "1 hr ago",
        read: false,
        type: "exam"
      },
      {
        id: 3,
        title: "School Announcement",
        message: "Founders' Day event will be held on Feb 5, 2026.",
        date: "Yesterday",
        read: false,
        type: "announcement"
      }
    ];
  }

  /**
   * Fetch Live Notifications
   */
  function fetchNotifications() {
    var hdrs = {};
    try {
      var tok = (window.NGISAuth && window.NGISAuth.getToken && window.NGISAuth.getToken()) || localStorage.getItem("ngis_token");
      if (tok) hdrs["Authorization"] = "Bearer " + tok;
    } catch (e) {}
    fetch("/api/notifications", { headers: hdrs })
      .then(function (res) { return res.json(); })
      .then(function (json) {
        var items = json.data || json.notifications || [];
        if (!items || items.length === 0) {
          items = getFallbackNotifications(state.role);
        }
        state.notifications = items;
        renderNotifications();
      })
      .catch(function () {
        state.notifications = getFallbackNotifications(state.role);
        renderNotifications();
      });
  }

  /**
   * Render notifications list matching Card 2 in reference image
   */
  function renderNotifications() {
    var items = state.notifications || [];
    var unreadItems = items.filter(function (it) { return it.unread || it.read === false; });
    state.unreadCount = unreadItems.length;

    // Badges & Dots
    var dDot = document.getElementById("ngisDesktopNotifDot");
    var mDot = document.getElementById("ngisMobileNotifDot");
    var badge = document.getElementById("ngisNotifBadge");

    var showDot = state.unreadCount > 0;
    if (dDot) dDot.style.display = showDot ? "block" : "none";
    if (mDot) mDot.style.display = showDot ? "block" : "none";
    if (badge) badge.textContent = String(state.unreadCount);

    var body = document.getElementById("ngisNotifBody");
    if (!body) return;

    if (items.length === 0) {
      body.innerHTML = '<div class="ngis-notif-empty"><p class="ngis-notif-empty-text">No notifications to display.</p></div>';
      return;
    }

    var html = '';
    for (var i = 0; i < items.length; i++) {
      var n = items[i];
      var isUnread = n.unread || n.read === false;
      var icon = n.type === 'assignment' ? 'clipboard' : (n.type === 'exam' ? 'calendar' : 'announcement');
      var timeDisplay = n.date && n.date.indexOf('ago') !== -1 ? n.date : formatRelativeTime(n.date, n.time);

      html +=
        '<div class="ngis-notif-item ' + (isUnread ? 'unread' : '') + '" data-id="' + n.id + '" role="button" tabindex="0">' +
          '<div class="ngis-notif-item-left">' +
            (isUnread ? '<span class="ngis-notif-unread-dot" aria-label="Unread"></span>' : '<span class="ngis-notif-dot-spacer"></span>') +
            '<div class="ngis-notif-item-icon">' + iconSvg(icon) + '</div>' +
          '</div>' +
          '<div class="ngis-notif-item-content">' +
            '<div class="ngis-notif-item-title">' + (n.title || 'Notification') + '</div>' +
            '<div class="ngis-notif-item-msg">' + (n.message || n.summary || '') + '</div>' +
            '<div class="ngis-notif-item-date">' + timeDisplay + '</div>' +
          '</div>' +
        '</div>';
    }
    body.innerHTML = html;

    // Click on item to mark as read
    var rows = body.querySelectorAll('.ngis-notif-item');
    for (var j = 0; j < rows.length; j++) {
      rows[j].addEventListener('click', function () {
        var id = this.getAttribute('data-id');
        markSingleRead(id);
      });
    }
  }

  function markSingleRead(id) {
    fetch('/api/notifications/' + id + '/read', { method: 'POST' }).catch(function () {});
    for (var i = 0; i < state.notifications.length; i++) {
      if (String(state.notifications[i].id) === String(id)) {
        state.notifications[i].read = true;
        state.notifications[i].unread = false;
      }
    }
    renderNotifications();
  }

  function markAllRead() {
    fetch('/api/notifications/read-all', { method: 'POST' }).catch(function () {});
    for (var i = 0; i < state.notifications.length; i++) {
      state.notifications[i].read = true;
      state.notifications[i].unread = false;
    }
    renderNotifications();
  }

  /**
   * Toggle Sidebar Collapse (Desktop) or Mobile Drawer (< 1025px)
   */
  function handleSidebarToggle() {
    if (window.innerWidth < 1025) {
      if (typeof window.toggleSidebar === "function") {
        window.toggleSidebar();
      } else {
        toggleMobileDrawer();
      }
    } else {
      toggleSidebarCollapse();
    }
  }

  function toggleSidebarCollapse() {
    var sidebar = document.getElementById("sidebar");
    var isCollapsed = sidebar ? sidebar.classList.contains("collapsed") : document.body.classList.contains("sidebar-collapsed");
    if (typeof window.setSidebarCollapsed === "function") {
      window.setSidebarCollapsed(!isCollapsed);
      return;
    }
    var main = document.querySelector(".main");
    if (!sidebar) return;

    var next = !isCollapsed;

    if (next) {
      sidebar.classList.add("collapsed");
      if (main) main.classList.add("sidebar-collapsed");
      document.body.classList.add("sidebar-collapsed");
    } else {
      sidebar.classList.remove("collapsed");
      if (main) main.classList.remove("sidebar-collapsed");
      document.body.classList.remove("sidebar-collapsed");
    }

    try {
      localStorage.setItem("ngis-sidebar-collapsed", next ? "1" : "0");
    } catch (e) {}
    window.dispatchEvent(new Event("resize"));
  }

  function toggleMobileDrawer() {
    closeAllPanels();
    if (typeof window.toggleSidebar === "function") {
      window.toggleSidebar();
    } else if (typeof window.openNav === "function") {
      var isSidebarOpen = document.body.classList.contains("sidebar-open");
      if (isSidebarOpen) {
        if (typeof window.closeNav === "function") window.closeNav();
      } else {
        window.openNav();
      }
    }
  }

  /**
   * Mobile search panel toggle / close
   */
  function toggleMobileSearch() {
    var panel = document.getElementById("ngisMobileSearchPanel");
    var btn = document.getElementById("ngisMobileSearchBtn");
    if (!panel) return;
    var isOpen = panel.classList.contains("is-open");
    if (isOpen) {
      closeMobileSearch();
    } else {
      closeAllPanels();
      panel.style.display = "flex";
      panel.classList.add("is-open");
      panel.setAttribute("aria-hidden", "false");
      if (btn) btn.setAttribute("aria-expanded", "true");
      var inp = document.getElementById("ngisMobileSearchInput");
      if (inp) {
        setTimeout(function () { inp.focus(); }, 50);
      }
      if (window.NGISGlobalSearch && typeof window.NGISGlobalSearch.openMobile === "function") {
        window.NGISGlobalSearch.openMobile();
      }
    }
  }

  function closeMobileSearch() {
    var panel = document.getElementById("ngisMobileSearchPanel");
    var btn = document.getElementById("ngisMobileSearchBtn");
    if (!panel) return;
    panel.classList.remove("is-open");
    panel.setAttribute("aria-hidden", "true");
    panel.style.display = "none";
    if (btn) btn.setAttribute("aria-expanded", "false");
    if (window.NGISGlobalSearch && typeof window.NGISGlobalSearch.closeMobile === "function") {
      window.NGISGlobalSearch.closeMobile();
    }
  }

  /**
   * Trigger Global Search modal or input focus
   */
  function triggerGlobalSearch() {
    if (window.innerWidth <= 768) {
      toggleMobileSearch();
    } else {
      var inp = document.getElementById("ngisGlobalSearchInput");
      if (inp) {
        inp.focus();
      }
      if (window.NGISGlobalSearch && typeof window.NGISGlobalSearch.open === "function") {
        window.NGISGlobalSearch.open();
      }
    }
  }

  /**
   * Mount Navbar into DOM
   */
  function mountNavbar() {
    if (document.getElementById("ngisGlobalNavbar")) return;

    if (!document.querySelector('link[href*="navbar.css"]')) {
      var cssLink = document.createElement("link");
      cssLink.rel = "stylesheet";
        cssLink.href = rootPrefix + "assets/css/navbar.css?v=2.1";
      cssLink.setAttribute("data-ngis-shell", "");
      document.head.appendChild(cssLink);
    }

    var oldMobile = document.getElementById("ngisMobileHeader");
    if (oldMobile && oldMobile.parentNode) oldMobile.parentNode.removeChild(oldMobile);

    var navbar = buildNavbarElement();

    // Insert at the top level of document.body before shell or main
    var shell = document.querySelector(".shell");
    if (shell && shell.parentNode === document.body) {
      document.body.insertBefore(navbar, shell);
    } else if (document.body.firstChild) {
      document.body.insertBefore(navbar, document.body.firstChild);
    } else {
      document.body.appendChild(navbar);
    }

    // ── Bind Desktop Controls ──
    var dCollapseBtn = document.getElementById("navSidebarCollapseBtn");
    if (dCollapseBtn) {
      dCollapseBtn.addEventListener("click", function (e) {
        if (typeof window.toggleSidebar === "function") return; // Handled by layout.js to prevent double-toggle
        e.stopPropagation();
        handleSidebarToggle();
      });
    }

    var dSearchWrap = document.getElementById("ngisDesktopSearchWrap");
    if (dSearchWrap) {
      dSearchWrap.addEventListener("click", function (e) {
        if (e.target.closest("#ngisDesktopSearchClear") || e.target.closest("#ngisSearchDropdown")) return;
        var inp = document.getElementById("ngisGlobalSearchInput");
        if (inp && document.activeElement !== inp) inp.focus();
        triggerGlobalSearch();
      });
    }
    var dSearchInp = document.getElementById("ngisGlobalSearchInput");
    if (dSearchInp) {
      dSearchInp.addEventListener("focus", function (e) {
        triggerGlobalSearch();
      });
    }

    var dNotifBtn = document.getElementById("ngisDesktopNotifBtn");
    if (dNotifBtn) {
      dNotifBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        toggleNotifPanel(this);
      });
    }

    var dQuickBtn = document.getElementById("ngisDesktopQuickBtn");
    if (dQuickBtn) {
      dQuickBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        toggleQuickPanel(this);
      });
    }

    var dQuickPanel = document.getElementById("ngisNavQuickPanel");
    if (dQuickPanel) {
      dQuickPanel.addEventListener("click", function (e) {
        var qLink = e.target.closest("a.ngis-quick-link[data-dept-target]");
        if (!qLink) return;
        e.preventDefault();
        e.stopPropagation();
        var targetKey = qLink.getAttribute("data-dept-target") || "assignments";
        closeAllPanels();
        if (typeof window.openDeptSelectionModal === "function") {
          window.openDeptSelectionModal(targetKey, qLink);
        } else {
          openFallbackDeptModal(targetKey);
        }
      });
    }

    var dProfileChip = document.getElementById("ngisNavProfileChip");
    if (dProfileChip) {
      dProfileChip.addEventListener("click", function (e) {
        e.stopPropagation();
        toggleAccountPanel(this);
      });
    }

    // ── Bind Mobile Controls ──
    var mMenuBtn = document.getElementById("ngisMobileMenuBtn");
    if (mMenuBtn) {
      mMenuBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        e.preventDefault();
        toggleMobileDrawer();
      });
    }

    var mSearchBtn = document.getElementById("ngisMobileSearchBtn");
    if (mSearchBtn) {
      mSearchBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        triggerGlobalSearch();
      });
    }

    var mCancelBtn = document.getElementById("ngisMobileSearchCancel");
    if (mCancelBtn) {
      mCancelBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        closeMobileSearch();
      });
    }

    var mNotifBtn = document.getElementById("ngisMobileNotifBtn");
    if (mNotifBtn) {
      mNotifBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        toggleNotifPanel(this);
      });
    }

    var mProfileBtn = document.getElementById("ngisMobileProfileBtn");
    if (mProfileBtn) {
      mProfileBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        toggleAccountPanel(this);
      });
    }

    // ── Bind Notification Action: Mark All Read ──
    var markAllBtn = document.getElementById("ngisNotifMarkAllBtn");
    if (markAllBtn) {
      markAllBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        markAllRead();
      });
    }

    // ── Outside Click & Escape Key Dismissal ──
    document.addEventListener("click", function (e) {
      if (!e.target.closest("#ngisGlobalNavbar")) {
        closeAllPanels();
      }
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        closeAllPanels(true);
      }
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        triggerGlobalSearch();
      }
    });

    // Initial background notifications fetch
    fetchNotifications();

    // Responsive Search Placeholder (Full on Desktop, "Search..." on Tablet)
    function updateNavbarHeroSurface() {
      var navbar = document.getElementById("ngisGlobalNavbar");
      if (!navbar) return;
      var hero = document.querySelector(".hero, #heroBanner");
      var isGreen = false;
      if (hero && hero.offsetHeight > 50) {
        var cs = window.getComputedStyle(hero);
        var bg = cs.backgroundColor || "";
        isGreen = bg.indexOf("23, 107, 69") !== -1 || bg.indexOf("15, 81, 50") !== -1 || bg.indexOf("176b45") !== -1;
      }
      if (isGreen) {
        navbar.classList.add("ngis-navbar-on-hero");
      } else {
        navbar.classList.remove("ngis-navbar-on-hero");
      }
    }
    updateNavbarHeroSurface();
    setTimeout(updateNavbarHeroSurface, 80);
    setTimeout(updateNavbarHeroSurface, 300);
    setTimeout(updateNavbarHeroSurface, 1000);

    function updateSearchPlaceholder() {
      var inp = document.getElementById("ngisGlobalSearchInput");
      if (!inp) return;
      var role = detectRole();
      var defaultPlaceholder = role === "student" ? "Search classes, lessons, assignments..." :
        (role === "teacher" ? "Search classes, students, assignments..." :
        (role === "principal" ? "Search departments, classes, teachers..." : "Search users, classes, campuses..."));
      if (window.innerWidth <= 1024) {
        inp.placeholder = "Search...";
      } else {
        inp.placeholder = defaultPlaceholder;
      }
    }
    updateSearchPlaceholder();
    window.addEventListener("resize", updateSearchPlaceholder);
    window.addEventListener("ngis:session-expired", function (event) {
      var expiredRole = event && event.detail ? normalizeRole(event.detail.role) : "";
      if (expiredRole && expiredRole !== state.role) return;
      setNavbarIdentityUnavailable();
    });
    hydrateNavbarIdentity();
    window.addEventListener("storage", function (event) {
      if (!event.key || event.key === "ngis_token" || event.key === "ngis_user") hydrateNavbarIdentity();
    });
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) hydrateNavbarIdentity();
    });

    window.NGIS_NAVBAR = {
      syncRoute: function () {
        closeAllPanels();
        detectRole();
        hydrateNavbarIdentity();
        updateNavbarHeroSurface();
        updateSearchPlaceholder();
        setTimeout(updateNavbarHeroSurface, 60);
        setTimeout(updateNavbarHeroSurface, 260);
      }
    };
  }

  // Auto-mount on DOM ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountNavbar);
  } else {
    mountNavbar();
  }

})(window, document);
