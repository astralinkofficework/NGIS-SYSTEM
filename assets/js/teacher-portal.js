/**
 * ============================================================================
 * NGIS ERP — Teacher Portal Centralized UI Engine
 * Unifies page title headers, dividers, outline SVG icons, and shared
 * page rendering when active role/portal is "teacher".
 * ============================================================================
 */
(function (window, document) {
  "use strict";

  if (window.__NGIS_TEACHER_PORTAL_INIT__) return;
  window.__NGIS_TEACHER_PORTAL_INIT__ = true;

  var ICON_MAP_3D = {
    "timetable": "timetable",
    "calendar": "calendar",
    "alarm-clock": "clock",
    "pencil": "edit",
    "classroom": "classes",
    "megaphone": "message",
    "briefcase": "folder",
    "trophy": "star",
    "student-male": "user",
    "bar-chart": "grades",
    "open-book": "book",
    "bell": "bell",
    "school": "school",
    "training": "teachers",
    "documents": "documents",
    "empty-box": "archive",
    "inbox": "mail",
    "ok": "checkCircle",
    "diploma": "grades",
    "checklist": "checkCircle"
  };

  function isTeacherPortal() {
    var b = document.body;
    if (!b) return false;
    var r = (b.getAttribute("data-role") || b.getAttribute("data-portal") || "").toLowerCase();
    if (r === "teacher") return true;
    var p = (window.location.pathname || "").toLowerCase();
    return p.indexOf("/pages/teacher/") !== -1;
  }

  function map3dSrcToIconName(src, alt) {
    var clean = String(src || "").split("?")[0].split("/").pop().replace(/\.png$/i, "").toLowerCase();
    if (ICON_MAP_3D[clean]) return ICON_MAP_3D[clean];
    var a = String(alt || "").toLowerCase();
    if (a.indexOf("grade") !== -1 || a.indexOf("report") !== -1) return "grades";
    if (a.indexOf("calendar") !== -1) return "calendar";
    if (a.indexOf("class") !== -1) return "classes";
    if (a.indexOf("book") !== -1 || a.indexOf("lesson") !== -1) return "book";
    if (a.indexOf("task") !== -1 || a.indexOf("deadline") !== -1) return "clock";
    return "grid";
  }

  function replace3dIconsWithOutline(root) {
    if (!isTeacherPortal()) return;
    var scope = root || document;
    var imgs = scope.querySelectorAll ? scope.querySelectorAll('img.ngis-3d-icon, img[src*="icons-3d/"]') : [];
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      if (img.closest && img.closest(".brand-seal, .ngis-seal, [data-icon-preserve-fill='true']")) continue;
      var w = parseInt(img.getAttribute("width") || img.style.width || "22", 10) || 22;
      var size = Math.max(18, Math.min(28, w));
      var iconName = map3dSrcToIconName(img.getAttribute("src"), img.getAttribute("alt"));
      var span = document.createElement("span");
      span.className = "tp-outline-icon";
      span.setAttribute("data-ngis-icon", iconName);
      span.setAttribute("data-icon-size", String(size));
      span.setAttribute("aria-hidden", "true");
      if (img.style.marginRight) span.style.marginRight = img.style.marginRight;
      if (img.parentNode) img.parentNode.replaceChild(span, img);
    }
    var slots = scope.querySelectorAll ? scope.querySelectorAll('[data-ngis-3d]') : [];
    for (var j = 0; j < slots.length; j++) {
      var sl = slots[j];
      var key = sl.getAttribute("data-ngis-3d") || "";
      var sz = parseInt(sl.getAttribute("data-size") || "22", 10) || 22;
      sl.removeAttribute("data-ngis-3d");
      sl.className = (sl.className ? sl.className + " " : "") + "tp-outline-icon";
      sl.setAttribute("data-ngis-icon", ICON_MAP_3D[key] || "grid");
      sl.setAttribute("data-icon-size", String(Math.max(18, Math.min(28, sz))));
      sl.innerHTML = "";
    }
    if (window.NGIS && typeof window.NGIS.hydrate === "function") {
      window.NGIS.hydrate(scope);
    }
  }

  function resolveAutoHeaderMeta() {
    var c = window.HERO_CONFIG || {};
    var p = window.PAGE || {};
    var path = (window.location.pathname || "").toLowerCase();
    var title = c.title || "";
    var subtitle = c.greeting || "";
    var icon = "grid";

    if (!title) {
      if (path.indexOf("announcements") !== -1) {
        title = "Announcements & Notices";
        subtitle = "School-wide updates, academic bulletins, and department circulars.";
        icon = "message";
      } else if (path.indexOf("departments") !== -1) {
        title = "Academic Departments";
        subtitle = "Browse academic divisions, faculty leads, and curriculum teams.";
        icon = "school";
      } else if (path.indexOf("department.html") !== -1) {
        title = "Department Workspace";
        subtitle = "Faculty members, courses, and curriculum resources.";
        icon = "school";
      } else if (path.indexOf("lesson-details") !== -1) {
        title = "Lesson Material Details";
        subtitle = "Inspect curriculum syllabus, attachments, and student access.";
        icon = "book";
      } else {
        title = (document.title || "Teacher Portal").replace(/^NGIS\s*[—–-]\s*/i, "").replace(/\s*\|\s*Teacher Portal$/i, "").trim();
      }
    }
    var active = (c.active || p.active || "").toLowerCase();
    if (active === "announcements") icon = "message";
    else if (active === "departments") icon = "school";
    else if (active === "lessons") icon = "book";
    else if (active === "exams") icon = "documents";
    else if (active === "calendar") icon = "calendar";

    return { title: title, subtitle: subtitle, icon: icon };
  }

  function hasVisiblePageH1(main) {
    var h1s = main.querySelectorAll("h1");
    for (var i = 0; i < h1s.length; i++) {
      var h = h1s[i];
      if (h.closest && h.closest(".tp-page-header--auto, .tp-page-header--injected")) continue;
      if (h.closest && h.closest('#artReader, [hidden], [style*="display:none"], [style*="display: none"]')) continue;
      if (h.offsetParent !== null || (h.textContent && h.textContent.trim().length > 0)) return true;
    }
    return false;
  }

  function ensureTeacherPageHeader(root) {
    if (!isTeacherPortal()) return;
    var path = (window.location.pathname || "").toLowerCase();
    // Lesson details owns its compact .ld-header (which unhides once data loads)
    if (path.indexOf("lesson-details") !== -1) return;

    var main = root || document.querySelector(".shell > .main, .shell > main, main.main, main#main, main");
    if (!main) return;

    if (hasVisiblePageH1(main)) return;

    var oldAuto = main.querySelector(".tp-page-header--injected");
    if (oldAuto) oldAuto.remove();

    var annPortal = main.querySelector("#annPortal");
    var meta = resolveAutoHeaderMeta();
    var wrap = document.createElement("div");
    wrap.className = annPortal
      ? "tp-page-header tp-page-header--injected no-print"
      : "tp-page-header tp-page-header--auto tp-page-header--injected no-print";
    wrap.innerHTML =
      '<div class="tp-page-heading">' +
        '<div class="tp-title-row">' +
          '<span class="tp-title-icon" data-ngis-icon="' + meta.icon + '" data-icon-size="24" aria-hidden="true"></span>' +
          '<h1 class="tp-page-title"></h1>' +
        '</div>' +
        (meta.subtitle ? '<p class="tp-page-subtitle"></p>' : '') +
      '</div>';

    wrap.querySelector(".tp-page-title").textContent = meta.title;
    if (meta.subtitle) wrap.querySelector(".tp-page-subtitle").textContent = meta.subtitle;

    if (annPortal) {
      annPortal.prepend(wrap);
    } else {
      var hero = main.querySelector("#heroBanner, .hero");
      if (hero && hero.parentNode === main) {
        hero.insertAdjacentElement("afterend", wrap);
      } else {
        main.prepend(wrap);
      }
    }

    if (window.NGIS && typeof window.NGIS.hydrate === "function") {
      window.NGIS.hydrate(wrap);
    }
  }

  function syncTeacherPortal(root) {
    if (!isTeacherPortal()) return;
    var scope = root || document;
    replace3dIconsWithOutline(scope);
    ensureTeacherPageHeader(scope.nodeType === 1 && scope.matches && scope.matches("main, .main") ? scope : null);
  }

  window.NGISTeacherPortal = {
    sync: syncTeacherPortal,
    replaceIcons: replace3dIconsWithOutline
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { syncTeacherPortal(document); });
  } else {
    syncTeacherPortal(document);
  }

  document.addEventListener("ngis:page-ready", function (e) {
    var main = e && e.detail && e.detail.main ? e.detail.main : document;
    syncTeacherPortal(main);
  });

  // Watch asynchronous JS renders (like shared/departments.html) in Teacher Portal
  if (typeof MutationObserver !== "undefined") {
    var tpTimer = 0;
    var tpObs = new MutationObserver(function (mutations) {
      if (!isTeacherPortal()) return;
      var has3d = false;
      for (var i = 0; i < mutations.length && !has3d; i++) {
        var added = mutations[i].addedNodes;
        for (var j = 0; j < added.length; j++) {
          var n = added[j];
          if (n.nodeType === 1 && (
            (n.matches && n.matches('img.ngis-3d-icon, img[src*="icons-3d/"], [data-ngis-3d]')) ||
            (n.querySelector && n.querySelector('img.ngis-3d-icon, img[src*="icons-3d/"], [data-ngis-3d]'))
          )) {
            has3d = true;
            break;
          }
        }
      }
      if (!has3d) return;
      if (tpTimer) clearTimeout(tpTimer);
      tpTimer = setTimeout(function () {
        replace3dIconsWithOutline(document);
      }, 40);
    });
    if (document.body) {
      tpObs.observe(document.body, { childList: true, subtree: true });
    } else {
      document.addEventListener("DOMContentLoaded", function () {
        if (document.body) tpObs.observe(document.body, { childList: true, subtree: true });
      });
    }
  }
})(window, document);
