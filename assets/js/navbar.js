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

  var PROFILES = {
    student: {
      name: "Seila Chan",
      role: "Student",
      roleMeta: "Grade 12 · Campus A",
      id: "2026-STD-0142",
      email: "seila.chan@ngis.edu.kh",
      avatar: "https://images.pexels.com/photos/3785079/pexels-photo-3785079.jpeg?auto=compress&cs=tinysrgb&w=80",
      profileUrl: rootPrefix + "pages/student/student-profile.html",
      settingsUrl: rootPrefix + "pages/student/student-settings.html",
      notifUrl: rootPrefix + "pages/student/student-notifications.html",
      calUrl: rootPrefix + "pages/student/student-calendar.html"
    },
    teacher: {
      name: "Dr. Sarah Jenkins",
      role: "Teacher",
      roleMeta: "Mathematics Lead · Campus A",
      id: "TCH-2024-042",
      email: "sarah.jenkins@ngis.edu.kh",
      avatar: "https://images.pexels.com/photos/1181686/pexels-photo-1181686.jpeg?auto=compress&cs=tinysrgb&w=80",
      profileUrl: rootPrefix + "pages/teacher/teacher-profile.html",
      settingsUrl: rootPrefix + "pages/teacher/teacher-profile.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=teacher",
      calUrl: rootPrefix + "pages/teacher/teacher-calendar.html"
    },
    principal: {
      name: "Dr. Ly Bunheng",
      role: "Principal",
      roleMeta: "Executive Principal · Campus A",
      id: "PRN-2024-002",
      email: "ly.bunheng@ngis.edu.kh",
      avatar: "https://images.pexels.com/photos/2182970/pexels-photo-2182970.jpeg?auto=compress&cs=tinysrgb&w=80",
      profileUrl: rootPrefix + "pages/principal/principal-profile.html",
      settingsUrl: rootPrefix + "pages/principal/principal-profile.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=principal",
      calUrl: rootPrefix + "pages/principal/principal-calendar.html"
    },
    admin: {
      name: "Sok Panha Heng",
      role: "Admin",
      roleMeta: "School Administrator · Campus A",
      id: "ADM-2024-001",
      email: "admin@ngis.edu.kh",
      avatar: "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=80&fit=crop&crop=face",
      profileUrl: rootPrefix + "pages/admin/admin-security.html",
      settingsUrl: rootPrefix + "pages/admin/admin-system-general-setting.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=admin",
      calUrl: rootPrefix + "pages/admin/admin-calendar.html"
    },
    superadmin: {
      name: "Sok Panha Heng",
      role: "Super Admin",
      roleMeta: "Super Administrator · Campus A",
      id: "SUP-2024-001",
      email: "superadmin@ngis.edu.kh",
      avatar: "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=80&fit=crop&crop=face",
      profileUrl: rootPrefix + "pages/admin/admin-security.html",
      settingsUrl: rootPrefix + "pages/admin/admin-system-general-setting.html",
      notifUrl: rootPrefix + "pages/shared/announcements.html?portal=superadmin",
      calUrl: rootPrefix + "pages/admin/admin-calendar.html"
    }
  };

  // State
  var state = {
    role: "student",
    user: PROFILES.student,
    notifications: [],
    unreadCount: 0,
    isNotifOpen: false,
    isQuickOpen: false,
    isAccountOpen: false,
    lang: localStorage.getItem("ngis-lang") || "en",
    theme: localStorage.getItem("ngis-theme") || "light"
  };

  /**
   * Detect current role
   */
  function detectRole() {
    var r = (document.body && (document.body.getAttribute("data-role") || document.body.getAttribute("data-portal"))) ||
            (window.PAGE && window.PAGE.role) || "student";
    state.role = String(r).toLowerCase();
    if (state.role === "editor") state.role = "admin";
    if (state.role === "staff") state.role = "admin";
    state.user = PROFILES[state.role] || PROFILES.student;
    return state.role;
  }

  /**
   * Render Official Bootstrap SVGs
   */
  function iconSvg(name) {
    if (name === "search") {
      return '<svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" class="bi"><path d="M11.742 10.344a6.5 6.5 0 1 0-1.397 1.398h-.001q.044.06.098.115l3.85 3.85a1 1 0 0 0 1.415-1.414l-3.85-3.85a1 1 0 0 0-.115-.1zM12 6.5a5.5 5.5 0 1 1-11 0 5.5 5.5 0 0 1 11 0"/></svg>';
    }
    if (name === "bell") {
      return '<svg width="20" height="20" viewBox="0 0 16 16" fill="currentColor" class="bi"><path d="M8 16a2 2 0 0 0 2-2H6a2 2 0 0 0 2 2M8 1.918l-.797.161A4 4 0 0 0 4 6c0 .628-.134 2.197-.459 3.742-.16.767-.376 1.566-.663 2.258h10.244c-.287-.692-.502-1.49-.663-2.258C12.134 8.197 12 6.628 12 6a4 4 0 0 0-3.203-3.92zM14.22 12c.223.447.481.801.78 1H1c.299-.199.557-.553.78-1C2.68 10.2 3 6.88 3 6c0-2.42 1.72-4.44 4.005-4.901a1 1 0 1 1 1.99 0A5 5 0 0 1 13 6c0 .88.32 4.2 1.22 6"/></svg>';
    }
    if (name === "calendar") {
      return '<svg width="19" height="19" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><rect x="1.5" y="2.5" width="13" height="12" rx="2.5"/><path d="M5 1v3M11 1v3M1.5 6.5h13"/></svg>';
    }
    if (name === "grid") {
      return '<svg width="18" height="18" viewBox="0 0 16 16" fill="currentColor" class="bi"><circle cx="2.5" cy="2.5" r="1.5"/><circle cx="8" cy="2.5" r="1.5"/><circle cx="13.5" cy="2.5" r="1.5"/><circle cx="2.5" cy="8" r="1.5"/><circle cx="8" cy="8" r="1.5"/><circle cx="13.5" cy="8" r="1.5"/><circle cx="2.5" cy="13.5" r="1.5"/><circle cx="8" cy="13.5" r="1.5"/><circle cx="13.5" cy="13.5" r="1.5"/></svg>';
    }
    if (name === "menu") {
      return '<svg width="20" height="20" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" class="bi"><line x1="2" y1="4" x2="14" y2="4"/><line x1="2" y1="8" x2="14" y2="8"/><line x1="2" y1="12" x2="14" y2="12"/></svg>';
    }
    if (name === "close") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" class="bi"><path d="M2.146 2.854a.5.5 0 1 1 .708-.708L8 7.293l5.146-5.147a.5.5 0 0 1 .708.708L8.707 8l5.147 5.146a.5.5 0 0 1-.708.708L8 8.707l-5.146 5.147a.5.5 0 0 1-.708-.708L7.293 8z"/></svg>';
    }
    if (name === "chevron-down") {
      return '<svg width="12" height="12" viewBox="0 0 16 16" fill="currentColor" class="bi"><path fill-rule="evenodd" d="M1.646 4.646a.5.5 0 0 1 .708 0L8 10.293l5.646-5.647a.5.5 0 0 1 .708.708l-6 6a.5.5 0 0 1-.708 0l-6-6a.5.5 0 0 1 0-.708"/></svg>';
    }
    if (name === "chevron-right") {
      return '<svg width="12" height="12" viewBox="0 0 16 16" fill="currentColor" class="bi"><path fill-rule="evenodd" d="M4.646 1.646a.5.5 0 0 1 .708 0l6 6a.5.5 0 0 1 0 .708l-6 6a.5.5 0 0 1-.708-.708L10.293 8 4.646 2.354a.5.5 0 0 1 0-.708"/></svg>';
    }
    if (name === "user") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><circle cx="8" cy="5" r="3"/><path d="M2.5 14a5.5 5.5 0 0 1 11 0"/></svg>';
    }
    if (name === "settings") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><circle cx="8" cy="8" r="2.5"/><path d="M13.5 8a5.5 5.5 0 0 0-.1-.9l1.1-.9-1.2-2.1-1.4.5a5.7 5.7 0 0 0-1.5-.9L10.2 2H7.8l-.2 1.7a5.7 5.7 0 0 0-1.5.9l-1.4-.5-1.2 2.1 1.1.9A5.5 5.5 0 0 0 4.5 8c0 .3 0 .6.1.9l-1.1.9 1.2 2.1 1.4-.5c.4.4.9.7 1.5.9l.2 1.7h2.4l.2-1.7c.6-.2 1.1-.5 1.5-.9l1.4.5 1.2-2.1-1.1-.9c.1-.3.1-.6.1-.9z"/></svg>';
    }
    if (name === "help") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><circle cx="8" cy="8" r="6.5"/><path d="M6.5 6.5a1.5 1.5 0 0 1 2.8.7c0 .9-1.3 1.3-1.3 2.3"/><circle cx="8" cy="11.5" r=".5" fill="currentColor"/></svg>';
    }
    if (name === "logout") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><path d="M6 14H3a1.5 1.5 0 0 1-1.5-1.5v-9A1.5 1.5 0 0 1 3 2h3"/><path d="M10.5 11.5L14 8l-3.5-3.5"/><path d="M14 8H5.5"/></svg>';
    }
    if (name === "clipboard") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><path d="M5.5 2.5H4a1.5 1.5 0 0 0-1.5 1.5v9.5A1.5 1.5 0 0 0 4 15h8a1.5 1.5 0 0 0 1.5-1.5V4a1.5 1.5 0 0 0-1.5-1.5h-1.5"/><rect x="5.5" y="1" width="5" height="3" rx="1"/><path d="M5.5 7h5M5.5 10h3"/></svg>';
    }
    if (name === "book") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><path d="M2 3.5A1.5 1.5 0 0 1 3.5 2H8v12H3.5A1.5 1.5 0 0 0 2 15.5V3.5z"/><path d="M14 3.5A1.5 1.5 0 0 0 12.5 2H8v12h4.5a1.5 1.5 0 0 1 1.5 1.5V3.5z"/></svg>';
    }
    if (name === "announcement") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><path d="M2 6.5h2l4.5-3.5v10L4 9.5H2a1 1 0 0 1-1-1v-1a1 1 0 0 1 1-1z"/><path d="M11 5.5a4 4 0 0 1 0 5M12.5 3.5a7 7 0 0 1 0 9"/></svg>';
    }
    if (name === "users") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" class="bi"><path d="M7 14s-1 0-1-1 1-4 5-4 5 3 5 4-1 1-1 1zm4-6a3 3 0 1 0 0-6 3 3 0 0 0 0 6m-5.784 6A2.24 2.24 0 0 1 5 13c0-1.355.68-2.75 1.936-3.72A6.3 6.3 0 0 0 5 9c-4 0-5 3-5 4s1 1 1 1zM4.5 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5"/></svg>';
    }
    if (name === "chart") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" class="bi"><path d="M4 11H2v3h2zm5-4H7v7h2zm5-5h-2v12h2z"/><path d="M0 14.5a.5.5 0 0 0 .5.5h15a.5.5 0 0 0 0-1H.5a.5.5 0 0 0-.5.5"/></svg>';
    }
    if (name === "departments") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" class="bi"><path d="M14.763.075A.5.5 0 0 1 15 .5v15a.5.5 0 0 1-.5.5h-3a.5.5 0 0 1-.5-.5V14h-1v1.5a.5.5 0 0 1-.5.5h-9a.5.5 0 0 1-.5-.5V10a.5.5 0 0 1 .342-.474L6 7.64V4.5a.5.5 0 0 1 .276-.447l8-4a.5.5 0 0 1 .487.022M6 8.694 1 10.36V15h5zM7 15h2v-1.5a.5.5 0 0 1 .5-.5h2a.5.5 0 0 1 .5.5V15h2V1.309l-7 3.5z"/></svg>';
    }
    if (name === "shield") {
      return '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" class="bi"><path d="M8 1.5l6 2.5v4.5c0 4.2-2.8 7.3-6 8.5C4.8 15.8 2 12.7 2 8.5V4l6-2.5z"/><path d="M5.5 8l2 2 3.5-3.5"/></svg>';
    }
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
        // Left: Crest + NGIS School Name (desktop clean, tablet has drawer toggle)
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
          '<div class="ngis-nav-brand-divider" aria-hidden="true"></div>' +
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
          '<button type="button" class="ngis-nav-profile-chip" id="ngisNavProfileChip" aria-label="Account menu" aria-expanded="false">' +
            '<div class="ngis-profile-avatar-wrap">' +
              '<img src="' + user.avatar + '" alt="' + user.name + '" class="ngis-profile-avatar">' +
            '</div>' +
            '<div class="ngis-profile-meta">' +
              '<span class="ngis-profile-name">' + user.name + '</span>' +
              '<span class="ngis-profile-role">' + user.role + '</span>' +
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
          '<button type="button" class="ngis-mobile-avatar-btn" id="ngisMobileProfileBtn" aria-label="Account menu" aria-expanded="false">' +
            '<img src="' + user.avatar + '" alt="' + user.name + '" class="ngis-mobile-avatar-img">' +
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
      '<div class="ngis-nav-panel ngis-account-panel" id="ngisNavAccountPanel" aria-hidden="true" style="display:none;">' +
        '<div class="ngis-account-profile-header">' +
          '<img src="' + user.avatar + '" alt="' + user.name + '" class="ngis-account-header-avatar">' +
          '<div class="ngis-account-header-info">' +
            '<div class="ngis-account-header-name">' + user.name + '</div>' +
            '<span class="ngis-account-header-role-badge">' + user.role + '</span>' +
            '<div class="ngis-account-header-meta">' + user.roleMeta + '</div>' +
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
          '<a href="' + rootPrefix + 'pages/shared/help.html?portal=' + role + '" class="ngis-account-link">' +
            '<span class="ngis-account-link-icon">' + iconSvg("help") + '</span>' +
            '<span>Help & Support</span>' +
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
  function closeAllPanels() {
    state.isNotifOpen = false;
    state.isQuickOpen = false;
    state.isAccountOpen = false;

    var notifPanel = document.getElementById("ngisNavNotifPanel");
    var quickPanel = document.getElementById("ngisNavQuickPanel");
    var accountPanel = document.getElementById("ngisNavAccountPanel");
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
    fetch("/api/notifications")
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
      cssLink.href = rootPrefix + "assets/css/navbar.css?v=2.0";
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
        closeAllPanels();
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

    window.NGIS_NAVBAR = {
      syncRoute: function () {
        closeAllPanels();
        detectRole();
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
