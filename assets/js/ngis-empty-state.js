/**
 * ============================================================================
 * NGIS ERP — Global Empty States & Data State System (v3.0)
 * Single source of truth for empty / search / filter / error / restricted /
 * not-yet / loading states across every portal.
 *
 * Design standard (AGENTS.md "Global Empty State System",
 * docs/design-system/empty-states.md):
 *   - Small 20px thin outlined SVG icons (never oversized illustrations)
 *   - Compact / regular sizes; table / widget / section layouts
 *   - Short contextual title + one brief sentence + optional permission-gated action
 *   - Filled buttons (shade-only states), no hover lift/scale
 *   - Preserves numeric 0; never mistakes loading/error for empty
 *
 * Backward-compatible with v2.x API (buildHtml, buildTableRow, render,
 * renderNoResults, renderError, renderRestricted, renderSkeleton, cellValue,
 * NGISEmptyState, NGISUI.renderEmptyState, <ngis-empty-state>).
 * ============================================================================
 */

(function (window, document) {
  "use strict";

  if (window.NGIS_EMPTY && window.NGIS_EMPTY.version === "3.0.0") return;

  function esc(str) {
    return String(str == null ? "" : str).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ── 1. ROLE / PERMISSION RESOLUTION ── */
  function getAuthRole() {
    try {
      if (window.PAGE && window.PAGE.role) return String(window.PAGE.role).toLowerCase();
      var raw = localStorage.getItem("ngis_user") || localStorage.getItem("auth_user");
      if (raw) {
        var u = JSON.parse(raw);
        if (u && (u.portal || u.role)) return String(u.portal || u.role).toLowerCase();
      }
      var bodyRole = document.body.getAttribute("data-role") || document.body.getAttribute("data-portal");
      if (bodyRole) return String(bodyRole).toLowerCase();
    } catch (e) {}
    return "student";
  }

  function userHasPermission(allowedRoles) {
    if (!allowedRoles || !allowedRoles.length) return true;
    var currentRole = getAuthRole();
    if (currentRole === "super_admin") currentRole = "superadmin";
    if (currentRole === "editor") currentRole = "admin";
    // Students must NEVER see administrative creation/upload controls.
    if (currentRole === "student" && allowedRoles.indexOf("student") === -1) return false;
    return allowedRoles.some(function (r) {
      var nr = String(r).toLowerCase();
      if (nr === "super_admin") nr = "superadmin";
      if (nr === "editor") nr = "admin";
      return nr === currentRole;
    });
  }

  /* ── 2. SMALL OUTLINED SVG ICONS (20px, stroke-width 1.5) ── */
  var ICON_PATHS = {
    "no-data": '<path d="M4 7h16v12a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7Z"/><path d="M3 7l1.6-3.2A1 1 0 0 1 5.5 3h13a1 1 0 0 1 .9.8L21 7"/><path d="M9 12h6"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/><path d="M8.5 11h5"/>',
    "filter": '<path d="M4 5h16l-6.2 7.4V18l-3.6 2v-5.6L4 5Z"/>',
    "error": '<circle cx="12" cy="12" r="9"/><path d="M12 8v5"/><path d="M12 16.2h.01"/>',
    "restricted": '<path d="M12 3l8 3.5v5c0 4.6-3.2 8.1-8 9.5-4.8-1.4-8-4.9-8-9.5v-5L12 3Z"/><rect x="9.5" y="11" width="5" height="4" rx="1"/><path d="M10.5 11V9.8a1.5 1.5 0 0 1 3 0V11"/>',
    "not-yet": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "widget": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 12h8"/>',
    "inbox": '<path d="M4 13h4l1.5 2.5h5L16 13h4"/><path d="M5.2 6h13.6l1.7 7v4a1 1 0 0 1-1 1H4.5a1 1 0 0 1-1-1v-4l1.7-7Z"/>'
  };

  function iconSvg(name, size) {
    var s = size || 20;
    var path = ICON_PATHS[name] || ICON_PATHS["no-data"];
    return '<svg class="ngis-empty-icon" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" ' +
      'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" ' +
      'stroke-linejoin="round" aria-hidden="true">' + path + "</svg>";
  }

  /* ── 3. CONTEXTUAL REGISTRY (context -> title/description/action) ── */
  var CONTEXTUAL_STATES = {
    students: { heading: "No students yet", description: "There are no students to display.", entity: "students", actionText: "Add Student", actionPermission: ["admin", "superadmin", "principal"], actionEvent: "add-student", actionHref: "admin-students.html?action=new" },
    teachers: { heading: "No teachers yet", description: "There are currently no teachers matching this selection.", entity: "teachers", actionText: "Add Teacher", actionPermission: ["admin", "superadmin", "principal"], actionEvent: "add-teacher", actionHref: "admin-teachers.html?action=new" },
    assignments: { heading: "No assignments yet", description: "Assignments will appear here when they are created.", entity: "assignments", actionText: "Create Assignment", actionPermission: ["teacher", "admin"], actionEvent: "create-assignment" },
    lessons: { heading: "No lessons available", description: "Learning materials will appear here when they are uploaded.", entity: "lessons", actionText: "Upload Lesson", actionPermission: ["teacher", "admin", "principal"], actionEvent: "upload-lesson" },
    exams: { heading: "No examination records", description: "Examination records will appear here when they are added.", entity: "examinations", actionText: "Create Exam", actionPermission: ["teacher", "principal", "admin"], actionEvent: "create-exam" },
    reports: { heading: "No academic reports", description: "Academic reports will appear here when they are available.", entity: "reports", actionText: null },
    announcements: { heading: "No announcements yet", description: "School notices and bulletins will appear here.", entity: "announcements", actionText: "Create Announcement", actionPermission: ["admin", "principal", "superadmin"], actionEvent: "create-announcement" },
    timetable: { heading: "No timetable available", description: "A timetable has not been assigned for this selection.", entity: "timetable", actionText: null },
    services: { heading: "No service requests", description: "There are no active service requests to display.", entity: "service requests", actionText: "Create Request", actionPermission: ["student", "teacher", "principal", "admin", "superadmin"], actionEvent: "create-request" },
    lost_found: { heading: "No items reported", description: "No lost or found items are currently registered.", entity: "items", actionText: "Report Item", actionPermission: ["student", "teacher", "principal", "admin", "superadmin"], actionEvent: "report-item" },
    notifications: { heading: "You're all caught up", description: "There are no new notifications.", entity: "notifications", actionText: null },
    security_events: { heading: "No security events recorded", description: "No security events were logged during this window.", entity: "security events", actionText: null },
    audit_logs: { heading: "No activity recorded", description: "No activity was logged during this window.", entity: "activity", actionText: null },
    classes: { heading: "No classes found", description: "There are no classes to display.", entity: "classes", actionText: "Create Class", actionPermission: ["admin", "principal", "superadmin"], actionEvent: "create-class" },
    departments: { heading: "No departments available", description: "Academic departments will appear here.", entity: "departments", actionText: "Add Department", actionPermission: ["admin", "principal", "superadmin"], actionEvent: "add-department" },
    documents: { heading: "No documents uploaded", description: "No documents have been uploaded for this record.", entity: "documents", actionText: null },
    generic: { heading: "No records available", description: "There are no items to display in this view.", entity: "records", actionText: null }
  };

  /* ── 4. VARIANT PRESETS ── */
  function variantDefaults(variant, entity) {
    var e = entity || "records";
    switch (variant) {
      case "search":
        return { heading: "No " + e + " found", description: "No " + e + " match your search.", icon: "search", actionText: "Clear Search", actionEvent: "clear-search", actionClass: "ngis-empty-btn-secondary", actionIcon: "close", actionPermission: ["student", "teacher", "principal", "admin", "superadmin"] };
      case "filter":
        return { heading: "No records match these filters", description: "Try clearing or adjusting the selected filters.", icon: "filter", actionText: "Clear Filters", actionEvent: "clear-filters", actionClass: "ngis-empty-btn-secondary", actionIcon: "close", actionPermission: ["student", "teacher", "principal", "admin", "superadmin"] };
      case "error":
        return { heading: "We couldn't load this information", description: "Please try again.", icon: "error", actionText: "Try Again", actionEvent: "retry", actionClass: "ngis-empty-btn-secondary", actionIcon: "refresh", actionPermission: ["student", "teacher", "principal", "admin", "superadmin"] };
      case "restricted":
        return { heading: "Access restricted", description: "You do not have permission to view this section.", icon: "restricted", actionText: null };
      case "not-yet":
        return { heading: "Not available yet", description: "This information will appear here once it is published.", icon: "not-yet", actionText: null };
      case "widget":
      case "section":
        return { heading: "Nothing to display", description: "", icon: "widget", actionText: null };
      default:
        return { heading: "No " + e + " yet", description: "There are no " + e + " to display.", icon: "no-data" };
    }
  }

  function iconFor(actionIcon) {
    if (actionIcon === "refresh" || actionIcon === "arrow-clockwise") return "refresh";
    if (actionIcon === "close" || actionIcon === "x-circle") return "close";
    return "add";
  }

  function glyph(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === "function") {
      try {
        var html = window.NGIS.icon(iconFor(name), size || 16);
        if (html) return html;
      } catch (e) {}
    }
    return "";
  }

  /* ── 5. CORE BUILDER ── */
  function buildEmptyHtml(options) {
    var opts = options || {};
    var variant = opts.variant || "no-data";
    var size = opts.size === "compact" ? "compact" : "regular";
    var layout = opts.layout || "section"; // section | table | widget
    if (layout === "widget" && size !== "compact") size = "compact";
    var entity = opts.entity || "";
    var defaults = variantDefaults(variant, entity);
    var ctx = typeof opts.key === "string" || typeof opts.type === "string"
      ? (CONTEXTUAL_STATES[opts.key || opts.type] || {})
      : {};

    var heading = opts.heading || ctx.heading || defaults.heading || "No records available";
    var description = opts.description != null ? opts.description : (ctx.description != null ? ctx.description : defaults.description);
    var iconName = opts.icon || defaults.icon || "no-data";
    var iconHtml = opts.showIcon === false ? "" : iconSvg(iconName, size === "compact" ? 17 : 20);
    var actionText = opts.actionText !== undefined ? opts.actionText : (ctx.actionText || defaults.actionText || "");
    var actionPermission = opts.actionPermission || ctx.actionPermission || defaults.actionPermission || null;
    var actionHref = opts.actionHref || ctx.actionHref || "";
    var actionEvent = opts.actionEvent || ctx.actionEvent || defaults.actionEvent || "";
    var actionClass = opts.actionClass || defaults.actionClass || "ngis-empty-btn-primary";
    var actionIcon = opts.actionIcon || defaults.actionIcon || "add";

    // Primary action — permission-gated (when a permission list exists).
    var showAction = Boolean(actionText);
    if (showAction && actionPermission && actionPermission.length) {
      showAction = userHasPermission(actionPermission);
    }
    var primaryHtml = "";
    if (showAction) {
      var g = glyph(actionIcon, 16);
      primaryHtml = actionHref
        ? '<a href="' + esc(actionHref) + '" class="ngis-empty-btn ' + esc(actionClass) + '" role="button">' + g + "<span>" + esc(actionText) + "</span></a>"
        : '<button type="button" class="ngis-empty-btn ' + esc(actionClass) + '"' + (actionEvent ? ' data-action="' + esc(actionEvent) + '"' : "") + ">" + g + "<span>" + esc(actionText) + "</span></button>";
    }

    // Optional secondary action (also permission-gated).
    var sec = opts.secondaryAction || null;
    var secondaryHtml = "";
    if (sec && sec.text) {
      var secAllowed = !sec.permission || !sec.permission.length || userHasPermission(sec.permission);
      if (secAllowed) {
        var sg = glyph(sec.icon || "close", 16);
        secondaryHtml = sec.href
          ? '<a href="' + esc(sec.href) + '" class="ngis-empty-btn ngis-empty-btn-secondary" role="button">' + sg + "<span>" + esc(sec.text) + "</span></a>"
          : '<button type="button" class="ngis-empty-btn ngis-empty-btn-secondary"' + (sec.event ? ' data-action="' + esc(sec.event) + '"' : "") + ">" + sg + "<span>" + esc(sec.text) + "</span></button>";
      }
    }

    var descHtml = description ? '<p class="ngis-empty-desc">' + esc(description) + "</p>" : "";
    var actionsHtml = (primaryHtml || secondaryHtml)
      ? '<div class="ngis-empty-actions">' + primaryHtml + secondaryHtml + "</div>" : "";

    return (
      '<div class="ngis-empty-state-wrap ngis-empty--' + variant + " ngis-empty--" + size +
        " ngis-empty--" + layout + '" role="status" aria-live="polite">' +
        (iconHtml ? '<div class="ngis-empty-icon-wrap">' + iconHtml + "</div>" : "") +
        '<div class="ngis-empty-copy">' +
          '<h3 class="ngis-empty-heading">' + esc(heading) + "</h3>" +
          descHtml +
        "</div>" +
        actionsHtml +
      "</div>"
    );
  }

  var VARIANT_ALIASES = {
    "no-results": "search", "search-empty": "search", "no-search": "search",
    "filter-empty": "filter", "no-filter": "filter",
    "error": "error", "failed": "error", "unavailable": "error",
    "restricted": "restricted", "no-permission": "restricted",
    "not-yet": "not-yet", "not-available": "not-yet",
    "widget": "widget", "compact": "widget"
  };

  function resolveOptions(input) {
    if (typeof input === "string") {
      var alias = VARIANT_ALIASES[input];
      if (alias) return { variant: alias };
      var entry = CONTEXTUAL_STATES[input] || CONTEXTUAL_STATES.generic;
      return Object.assign({ key: input }, entry);
    }
    if (input && typeof input === "object") {
      var key = input.key || input.type || "";
      var out = Object.assign({}, key && CONTEXTUAL_STATES[key] ? CONTEXTUAL_STATES[key] : {}, input);
      if (!input.variant && VARIANT_ALIASES[key]) out.variant = VARIANT_ALIASES[key];
      if (input.onResetAction && !input.onAction) out.onAction = input.onResetAction;
      return out;
    }
    return Object.assign({}, CONTEXTUAL_STATES.generic);
  }

  function getColspan(target) {
    if (!target) return 6;
    var table = target.tagName === "TABLE" ? target : target.closest("table");
    if (!table) return 6;
    var ths = table.querySelectorAll("thead tr th, thead tr td");
    if (ths.length > 0) return ths.length;
    var headerRow = table.querySelector("thead tr");
    if (headerRow && headerRow.children.length > 0) return headerRow.children.length;
    return 6;
  }

  function bindAction(root, onAction) {
    if (typeof onAction !== "function") return;
    var btn = root.querySelector(".ngis-empty-btn");
    if (btn) btn.addEventListener("click", onAction);
  }

  /* ── 6. PUBLIC API (backward-compatible) ── */
  var NGIS_EMPTY = {
    version: "3.0.0",
    contexts: CONTEXTUAL_STATES,
    svgs: {
      /* Legacy keys kept for callers passing illustration explicitly; now small outlined icons. */
      filingCabinet: iconSvg("no-data"),
      noSearch: iconSvg("search"),
      errorFailed: iconSvg("error"),
      restricted: iconSvg("restricted")
    },
    userHasPermission: userHasPermission,
    iconSvg: iconSvg,

    buildHtml: function (input) { return buildEmptyHtml(resolveOptions(input)); },

    buildTableRow: function (colspan, input) {
      var opts = input, cols = colspan;
      if (colspan && typeof colspan === "object") {
        opts = colspan;
        cols = colspan.colspan;
      }
      var numeric = parseInt(cols, 10);
      if (!isFinite(numeric) || numeric < 1) numeric = (opts && opts.colspan) || 6;
      numeric = parseInt(numeric, 10) || 6;
      var o = resolveOptions(opts);
      o.layout = "table";
      var html = buildEmptyHtml(o);
      return '<tr class="ngis-empty-row"><td colspan="' + numeric + '" class="ngis-empty-cell">' + html + "</td></tr>";
    },

    buildWidgetEmpty: function (input) {
      var o = resolveOptions(input);
      o.layout = "widget";
      o.size = "compact";
      return buildEmptyHtml(o);
    },

    buildSectionEmpty: function (input) {
      var o = resolveOptions(input);
      o.layout = "section";
      return buildEmptyHtml(o);
    },

    render: function (container, input) {
      var el = typeof container === "string" ? document.querySelector(container) : container;
      if (!el) return;
      var opts = resolveOptions(input);
      opts.layout = (el.tagName === "TABLE" || el.tagName === "TBODY") ? "table" : (opts.layout || "section");
      var html = buildEmptyHtml(opts);
      if (el.tagName === "TABLE" || el.tagName === "TBODY") {
        var tbody = el.tagName === "TABLE" ? (el.querySelector("tbody") || el) : el;
        var cols = opts.colspan || getColspan(el);
        tbody.innerHTML = '<tr class="ngis-empty-row"><td colspan="' + cols + '" class="ngis-empty-cell">' + html + "</td></tr>";
        bindAction(tbody, opts.onAction);
      } else {
        el.innerHTML = html;
        bindAction(el, opts.onAction);
      }
    },

    renderNoResults: function (container, options) {
      var o = options || {};
      NGIS_EMPTY.render(container, Object.assign({
        variant: o.variant || "search",
        icon: "search",
        actionText: o.actionText !== undefined ? o.actionText : "Clear Search",
        actionEvent: o.actionEvent || "clear-search",
        actionClass: "ngis-empty-btn-secondary",
        actionIcon: "close",
        actionPermission: ["student", "teacher", "principal", "admin", "superadmin"],
        colspan: o.colspan,
        onAction: o.onAction
      }, o));
    },

    renderError: function (container, options) {
      var o = options || {};
      NGIS_EMPTY.render(container, Object.assign({
        variant: "error",
        icon: "error",
        heading: o.heading || "We couldn't load this information",
        description: o.description || "Please try again.",
        actionText: o.actionText || "Try Again",
        actionEvent: o.actionEvent || "retry",
        actionClass: "ngis-empty-btn-secondary",
        actionIcon: "refresh",
        actionPermission: ["student", "teacher", "principal", "admin", "superadmin"],
        colspan: o.colspan,
        onAction: o.onAction
      }, o));
    },

    renderRestricted: function (container, options) {
      var o = options || {};
      NGIS_EMPTY.render(container, Object.assign({
        variant: "restricted",
        icon: "restricted",
        heading: o.heading || "Access restricted",
        description: o.description || "You do not have permission to view this section.",
        actionText: null,
        colspan: o.colspan
      }, o));
    },

    renderSkeleton: function (container, options) {
      var el = typeof container === "string" ? document.querySelector(container) : container;
      if (!el) return;
      var o = options || {};
      var cols = o.cols || getColspan(el);
      var rows = Math.max(3, Number(o.rows || 5));
      if (el.tagName === "TABLE" || el.tagName === "TBODY") {
        var tbody = el.tagName === "TABLE" ? (el.querySelector("tbody") || el) : el;
        var rowsHtml = "";
        for (var i = 0; i < rows; i++) {
          rowsHtml += '<tr class="ngis-skeleton-row animate-pulse">';
          for (var c = 0; c < cols; c++) {
            var width = c === 0 ? "70%" : c === cols - 1 ? "40%" : "60%";
            rowsHtml += '<td class="px-4 py-3.5"><span class="inline-block rounded h-3.5" style="width:' + width + ';"></span></td>';
          }
          rowsHtml += "</tr>";
        }
        tbody.innerHTML = rowsHtml;
      } else if (window.NGIS_SKELETON && typeof window.NGIS_SKELETON.table === "function") {
        el.innerHTML = window.NGIS_SKELETON.table({ rows: rows, cols: cols });
      }
    },

    cellValue: function (val, type) {
      if (val === 0 || val === "0") return "0";
      if (val != null && String(val).trim() !== "" && !Number.isNaN(val)) return esc(val);
      if (type === "assignment") return '<span class="ngis-missing-val" title="Not assigned">Not assigned</span>';
      if (type === "document") return '<span class="ngis-missing-val" title="Not uploaded">Not uploaded</span>';
      if (type === "personal") return '<span class="ngis-missing-val" title="Not provided">Not provided</span>';
      return '<span class="ngis-missing-dash text-slate-400 dark:text-slate-500" aria-label="Not available">&mdash;</span>';
    }
  };

  window.NGIS_EMPTY = NGIS_EMPTY;
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.empty = NGIS_EMPTY;
  window.NGIS.cellValue = NGIS_EMPTY.cellValue;

  window.NGISEmptyState = {
    render: function (container, options) {
      var o = options || {};
      NGIS_EMPTY.render(container, {
        heading: o.title || o.heading,
        description: o.description,
        actionText: o.actionText,
        actionHref: o.actionHref,
        onAction: o.onAction,
        colspan: o.colspan
      });
    }
  };

  if (!window.NGISUI) window.NGISUI = {};
  window.NGISUI.renderEmptyState = function (c, o) { NGIS_EMPTY.render(c, o); };
  window.NGISUI.renderNoResults = function (c, o) { NGIS_EMPTY.renderNoResults(c, o); };
  window.NGISUI.renderErrorState = function (c, o) { NGIS_EMPTY.renderError(c, o); };
  window.NGISUI.renderPermissionDenied = function (c, o) { NGIS_EMPTY.renderRestricted(c, o); };

  if (typeof customElements !== "undefined" && !customElements.get("ngis-empty-state")) {
    customElements.define("ngis-empty-state", class extends HTMLElement {
      connectedCallback() {
        var context = this.getAttribute("context") || this.getAttribute("type") || "generic";
        var heading = this.getAttribute("heading") || this.getAttribute("title");
        var description = this.getAttribute("description");
        var variant = this.getAttribute("variant") || "no-data";
        var size = this.getAttribute("size") || "regular";
        var opts = { variant: variant, size: size };
        if (heading) opts.heading = heading;
        if (description) opts.description = description;
        var actionText = this.getAttribute("action-text");
        if (actionText) opts.actionText = actionText;
        var actionHref = this.getAttribute("action-href");
        if (actionHref) opts.actionHref = actionHref;
        NGIS_EMPTY.render(this, Object.assign({}, NGIS_EMPTY.contexts[context] || {}, opts));
      }
    });
  }

})(window, document);
