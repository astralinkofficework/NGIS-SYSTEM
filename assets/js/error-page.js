/**
 * ============================================================================
 * NGIS ERP — Global Error Page Engine (canonical, reusable)
 * ----------------------------------------------------------------------------
 * Single source of truth for all standalone error / system notice pages:
 * 404, 403 (Access Restricted), 429, 500, 503, offline.
 * Paired with assets/css/error-pages.css (.ngis-err-* component).
 *
 * Provides:
 *   - NGISErrorPage.dashboardUrl()   role-aware dashboard resolver
 *   - NGISErrorPage.goBack()         valid previous page with safe fallback
 *   - NGISErrorPage.bindActions()    wires #btnDashboard / #btnGoBack
 *   - NGISErrorPage.art              thin outlined SVG illustration presets
 *   - NGISErrorPage.renderHeader()   shared slim brand header markup
 *   - NGISErrorPage.applyCode(code)  badge/illustration/copy per error code
 *
 * Standards (AGENTS.md "Error & System Notice Pages"): centered layout, 44px
 * equal-height buttons (side-by-side desktop, stacked equal-width mobile),
 * NGIS green primary / neutral secondary, thin outlined SVG icons only.
 * ============================================================================
 */
(function (window, document) {
  "use strict";

  /* ── Role-aware dashboard resolver ── */
  function dashboardUrl() {
    var role = "";
    try {
      role = localStorage.getItem("ngis_active_portal") ||
             localStorage.getItem("ngis_role") || "";
      if (!role) {
        var userRaw = localStorage.getItem("ngis_user");
        if (userRaw) {
          var u = JSON.parse(userRaw);
          role = u.role || "";
        }
      }
    } catch (e) { /* unauthenticated guest */ }

    role = String(role || "").toLowerCase();
    if (role === "student") return abs("pages/student/student.html");
    if (role === "teacher") return abs("pages/teacher/teacher.html");
    if (role === "principal") return abs("pages/principal/principal.html");
    if (role === "admin") return abs("pages/admin/admin.html");
    if (role === "staff") return abs("pages/admin/admin-services.html?portal=staff");
    if (role === "superadmin") return abs("pages/admin/admin.html?portal=superadmin");
    return abs("index.html"); // Guests safely return to the login portal
  }

  /* Resolve a root-relative path against this page's location (works from
     site root 404.html and from pages/shared/*.html alike). */
  function abs(path) {
    try {
      return new URL("/" + path, window.location.origin + "/").pathname.replace(/\/{2,}/g, "/");
    } catch (e) {
      return "/" + path;
    }
  }

  /* ── Go Back: valid previous page with safe fallback ── */
  function hasValidHistory() {
    if (window.history.length <= 1) return false;
    // A same-origin referrer means a real in-app previous page exists.
    try {
      if (document.referrer && new URL(document.referrer).origin === window.location.origin) {
        return true;
      }
    } catch (e) { /* opaque referrer */ }
    // No referrer (direct entry / new tab): history may still hold entries,
    // but navigating back could leave the site — prefer the dashboard.
    return false;
  }

  function goBack() {
    if (hasValidHistory()) {
      window.history.back();
    } else {
      window.location.href = dashboardUrl();
    }
  }

  /* ── Bind the standard action pair ── */
  function bindActions(opts) {
    opts = opts || {};
    var dash = document.getElementById("btnDashboard");
    if (dash) {
      dash.href = dashboardUrl();
      if (opts.dashboardText) {
        var t = document.getElementById("btnDashboardText") || dash.querySelector("span:last-child");
        if (t) t.textContent = opts.dashboardText;
      }
    }
    var back = document.getElementById("btnGoBack");
    if (back) back.addEventListener("click", goBack);
  }

  /* ── Shared slim brand header ── */
  function renderHeader() {
    var root = abs("index.html");
    return '' +
      '<header class="ngis-err-header">' +
        '<a class="ngis-err-brand" href="' + root + '">' +
          '<span class="ngis-err-brand-mark">NGIS</span>' +
          '<span>' +
            '<span class="ngis-err-brand-name" style="display:block">NGIS ERP</span>' +
            '<span class="ngis-err-brand-sub" style="display:block">New Gateway International School</span>' +
          '</span>' +
        '</a>' +
        '<a class="ngis-err-home" href="' + root + '">' +
          '<span data-ngis-icon="home" data-icon-size="15" aria-hidden="true"></span>' +
          '<span class="ngis-err-home-label">Portal Home</span>' +
        '</a>' +
      '</header>';
  }

  /* ── Thin outlined SVG illustration presets (160x120, stroke-based) ── */
  var art = {
    disconnected_plug:
      '<svg viewBox="0 0 160 120" width="160" height="120" fill="none" xmlns="http://www.w3.org/2000/svg">' +
        '<rect x="24" y="44" width="38" height="32" rx="8" fill="#e2f4ea" stroke="#0f5132" stroke-width="2"/>' +
        '<line x1="36" y1="54" x2="36" y2="66" stroke="#0f5132" stroke-width="2.5" stroke-linecap="round"/>' +
        '<line x1="48" y1="54" x2="48" y2="66" stroke="#0f5132" stroke-width="2.5" stroke-linecap="round"/>' +
        '<path d="M4 60H24" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round"/>' +
        '<path d="M70 52L76 56L72 62L80 68" stroke="#f59e0b" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<rect x="94" y="44" width="38" height="32" rx="8" fill="#ffffff" stroke="#0f5132" stroke-width="2"/>' +
        '<line x1="84" y1="54" x2="94" y2="54" stroke="#0f5132" stroke-width="2.5" stroke-linecap="round"/>' +
        '<line x1="84" y1="66" x2="94" y2="66" stroke="#0f5132" stroke-width="2.5" stroke-linecap="round"/>' +
        '<path d="M132 60H156" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round"/>' +
        '<ellipse cx="80" cy="98" rx="48" ry="4" fill="#e2e8f0"/>' +
      '</svg>',

    access_denied:
      '<svg viewBox="0 0 160 120" width="160" height="120" fill="none" xmlns="http://www.w3.org/2000/svg">' +
        '<path d="M80 20L116 34V64C116 86 80 102 80 102C80 102 44 86 44 64V34L80 20Z" fill="#fef2f2" stroke="#dc2626" stroke-width="2" stroke-linejoin="round"/>' +
        '<rect x="70" y="52" width="20" height="16" rx="3" fill="#dc2626"/>' +
        '<path d="M74 52V46C74 42.7 76.7 40 80 40C83.3 40 86 42.7 86 46V52" stroke="#dc2626" stroke-width="2"/>' +
        '<circle cx="80" cy="60" r="2" fill="#ffffff"/>' +
        '<ellipse cx="80" cy="112" rx="40" ry="3.5" fill="#e2e8f0"/>' +
      '</svg>',

    rate_limited:
      '<svg viewBox="0 0 160 120" width="160" height="120" fill="none" xmlns="http://www.w3.org/2000/svg">' +
        '<circle cx="80" cy="58" r="38" fill="#fffbeb" stroke="#d97706" stroke-width="2"/>' +
        '<path d="M80 34V58L96 68" stroke="#d97706" stroke-width="2.5" stroke-linecap="round"/>' +
        '<circle cx="80" cy="58" r="4" fill="#d97706"/>' +
        '<ellipse cx="80" cy="108" rx="40" ry="3.5" fill="#e2e8f0"/>' +
      '</svg>',

    server_error:
      '<svg viewBox="0 0 160 120" width="160" height="120" fill="none" xmlns="http://www.w3.org/2000/svg">' +
        '<rect x="40" y="28" width="80" height="24" rx="6" fill="#f1f5f9" stroke="#64748b" stroke-width="2"/>' +
        '<rect x="40" y="64" width="80" height="24" rx="6" fill="#f1f5f9" stroke="#64748b" stroke-width="2"/>' +
        '<circle cx="52" cy="40" r="3" fill="#176B45"/>' +
        '<circle cx="62" cy="40" r="3" fill="#cbd5e1"/>' +
        '<circle cx="52" cy="76" r="3" fill="#dc2626"/>' +
        '<circle cx="62" cy="76" r="3" fill="#cbd5e1"/>' +
        '<path d="M100 40H108M100 76H108" stroke="#94a3b8" stroke-width="2" stroke-linecap="round"/>' +
        '<ellipse cx="80" cy="104" rx="44" ry="3.5" fill="#e2e8f0"/>' +
      '</svg>',

    maintenance:
      '<svg viewBox="0 0 160 120" width="160" height="120" fill="none" xmlns="http://www.w3.org/2000/svg">' +
        '<circle cx="80" cy="58" r="36" fill="#eff6ff" stroke="#2563eb" stroke-width="2"/>' +
        '<path d="M68 58L76 66L92 50" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>' +
        '<path d="M80 28V36M80 80V88M50 58H58M102 58H110" stroke="#93c5fd" stroke-width="2" stroke-linecap="round"/>' +
        '<ellipse cx="80" cy="108" rx="40" ry="3.5" fill="#e2e8f0"/>' +
      '</svg>',

    offline:
      '<svg viewBox="0 0 160 120" width="160" height="120" fill="none" xmlns="http://www.w3.org/2000/svg">' +
        '<path d="M40 46C64 30 96 30 120 46" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round"/>' +
        '<path d="M54 60C70 50 90 50 106 60" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round"/>' +
        '<path d="M68 74C75 69 85 69 92 74" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round"/>' +
        '<circle cx="80" cy="88" r="3" fill="#dc2626"/>' +
        '<line x1="36" y1="34" x2="124" y2="94" stroke="#dc2626" stroke-width="2.5" stroke-linecap="round"/>' +
      '</svg>'
  };

  /* ── Canonical per-code configuration ── */
  var CODE_CONFIG = {
    "403": {
      badge: "Security Notice 403", badgeKind: "is-danger", art: "access_denied",
      title: "Access Restricted",
      desc: "You do not have permission to access this resource with your current role. Return to your designated portal or contact your school administrator."
    },
    "429": {
      badge: "Rate Limit Exceeded (429)", badgeKind: "is-warning", art: "rate_limited",
      title: "Too Many Requests"
    },
    "500": {
      badge: "Server Error 500", badgeKind: "is-danger", art: "server_error",
      title: "Something Went Wrong",
      desc: "An unexpected error occurred while processing your request. Academic records remain intact. Please try again shortly."
    },
    "503": {
      badge: "Maintenance Window 503", badgeKind: "is-info", art: "maintenance",
      title: "Scheduled System Maintenance"
    },
    "offline": {
      badge: "Connectivity Lost", badgeKind: "is-warning", art: "offline",
      title: "No Internet Connection"
    },
    "404": {
      badge: "Error 404", badgeKind: "", art: "disconnected_plug",
      title: "Page not found",
      desc: "The page you're looking for may have been moved, removed or is no longer available."
    }
  };

  function applyCode(code, overrides) {
    var cfg = Object.assign({}, CODE_CONFIG[(code || "404").toLowerCase()] || CODE_CONFIG["404"], overrides || {});
    var badge = document.getElementById("errorCodeBadge");
    var badgeText = document.getElementById("errorCodeText");
    var artEl = document.getElementById("errorIllustration");
    var title = document.getElementById("errorTitle");
    var desc = document.getElementById("errorDesc");
    if (badge) badge.className = "ngis-err-badge" + (cfg.badgeKind ? " " + cfg.badgeKind : "");
    if (badgeText) badgeText.textContent = cfg.badge;
    if (artEl) artEl.innerHTML = art[cfg.art] || art.disconnected_plug;
    if (title) title.textContent = cfg.title;
    if (desc && cfg.desc) desc.textContent = cfg.desc;
    return cfg;
  }

  /* ── Export ── */
  window.NGISErrorPage = {
    dashboardUrl: dashboardUrl,
    goBack: goBack,
    bindActions: bindActions,
    renderHeader: renderHeader,
    applyCode: applyCode,
    art: art
  };
})(window, document);
