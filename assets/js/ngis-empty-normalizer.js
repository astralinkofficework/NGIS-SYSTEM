/* ============================================================================
   NGIS-SYSTEM — Global Empty State Normalizer (v1.0)
   Upgrades legacy plain-text empty table rows into the shared NGIS_EMPTY
   component with correct colspan, inferred context/variant, permission-gated
   action, and pagination hiding. Never touches loading/skeleton states,
   aria-busy containers, or rows containing interactive elements.

   Auto-loaded by layout.js; SPA-aware (ngis:page-ready / ngis:navigated).
   ============================================================================ */
(function (window, document) {
  "use strict";
  if (window.__NGIS_EMPTY_NORMALIZER__) return;
  window.__NGIS_EMPTY_NORMALIZER__ = true;

  var PAGE_CONTEXT = {
    "roster": "students", "students": "students", "student-management": "students",
    "teachers": "teachers", "teacher-management": "teachers", "staff": "teachers",
    "assignments": "assignments", "lessons": "lessons", "learning-materials": "lessons",
    "exams": "exams", "examinations": "exams", "reports": "reports",
    "announcements": "announcements", "news": "announcements",
    "timetable": "timetable", "calendar": "timetable",
    "services": "services", "lost-found": "lost_found", "lost-and-found": "lost_found",
    "notifications": "notifications", "logs": "audit_logs", "security": "security_events",
    "classes": "classes", "departments": "departments", "documents": "documents"
  };

  var EMPTY_RE = /\b(no\s+\w+|nothing\s+to\s+display|empty|not\s+found|no\s+matching|no\s+records|no\s+data|you'?re\s+all\s+caught\s+up|0\s+results)\b/i;
  var LOADING_RE = /\b(loading|fetching|please\s+wait|retrieving)\b/i;
  var ERROR_RE = /\b(could\s+not\s+load|failed\s+(to\s+)?load(ing)?|loading\s+failed|error|unable\s+to\s+load|try\s+again|refresh\s+the\s+page|network)\b/i;
  var SEARCH_RE = /\b(search|matching\s+your\s+search|search\s+term|no\s+\w+\s+found|no\s+matching)\b/i;
  var FILTER_RE = /\b(filter|criteria|selection|selected|matching)\b/i;
  var NOTYET_RE = /\b(not\s+available\s+yet|will\s+appear|once\s+it\s+is\s+published|after\s+they\s+are\s+published)\b/i;
  var RESTRICT_RE = /\b(permission|restricted|access\s+denied|not\s+authorized)\b/i;

  function inferContext() {
    var page = document.body.getAttribute("data-page") || "";
    var id = document.body.getAttribute("data-id") || "";
    if (PAGE_CONTEXT[page]) return PAGE_CONTEXT[page];
    if (PAGE_CONTEXT[id]) return PAGE_CONTEXT[id];
    // Fallback: derive from the page filename (e.g. admin-classes.html -> classes).
    var file = (window.location.pathname || "").split("/").pop().replace(/\.html?$/i, "");
    var tokens = file.split(/[-_]/);
    for (var i = tokens.length - 1; i >= 0; i--) {
      if (PAGE_CONTEXT[tokens[i]]) return PAGE_CONTEXT[tokens[i]];
    }
    return "generic";
  }

  function hasActiveSearch() {
    var inputs = document.querySelectorAll("input[type='search'], input[placeholder*='Search'], input[id*='Search']");
    for (var i = 0; i < inputs.length; i++) {
      var v = (inputs[i].value || "").trim();
      if (v && v.length >= 2) return true;
    }
    return false;
  }

  function hasActiveFilter() {
    var sels = document.querySelectorAll("select");
    for (var i = 0; i < sels.length; i++) {
      var s = sels[i];
      if (s.value && s.value !== "all" && s.value !== "" && s.selectedIndex > 0) return true;
    }
    return false;
  }

  function classify(text) {
    if (ERROR_RE.test(text)) return "error";
    if (RESTRICT_RE.test(text)) return "restricted";
    if (NOTYET_RE.test(text)) return "not-yet";
    if (SEARCH_RE.test(text) && hasActiveSearch()) return "search";
    if (FILTER_RE.test(text) && (hasActiveFilter() || /\b(filter|criteria|selection|selected)\b/i.test(text))) return "filter";
    return "no-data";
  }

  function isLoadingAncestor(el) {
    var cur = el;
    while (cur && cur !== document.body) {
      if (cur.getAttribute && cur.getAttribute("aria-busy") === "true") return true;
      if (cur.classList && (cur.classList.contains("ngis-skeleton-row") || cur.classList.contains("is-loading"))) return true;
      cur = cur.parentElement;
    }
    return false;
  }

  function isPlainEmptyRow(tr) {
    if (tr.classList.contains("ngis-empty-row") || tr.classList.contains("ngis-skeleton-row")
        || tr.classList.contains("shift-divider")) return false;
    var cells = tr.querySelectorAll(":scope > td");
    if (cells.length !== 1) return false;
    var cell = cells[0];
    if (!cell.hasAttribute("colspan")) return false;
    if (cell.querySelector("button, a, input, select, svg, [role='button'], .ngis-empty-state-wrap")) return false;
    var text = (cell.textContent || "").trim();
    if (!text || text.length > 220) return false;
    // Error phrasing may contain the word "loading" ("Failed loading grades");
    // check error/restricted/not-yet BEFORE the loading guard.
    if (ERROR_RE.test(text) || RESTRICT_RE.test(text) || NOTYET_RE.test(text)) return text;
    if (LOADING_RE.test(text)) return false; // genuine loading state, never empty
    if (!EMPTY_RE.test(text)) return false;
    return text;
  }

  function normalizeRow(tr, text) {
    if (!window.NGIS_EMPTY || isLoadingAncestor(tr)) return false;
    var table = tr.closest("table");
    var ths = table ? table.querySelectorAll("thead tr th, thead tr td") : [];
    var colspan = ths.length || parseInt(tr.querySelector("td").getAttribute("colspan"), 10) || 6;
    var variant = classify(text);
    var context = inferContext();
    var opts = {
      variant: variant,
      colspan: colspan,
      layout: "table"
    };
    if (variant === "error") {
      // Never surface raw error.message text from legacy rows — use canonical wording.
      opts.heading = "We couldn't load this information";
      opts.description = "Please try again.";
    } else if (variant === "search" || variant === "filter") {
      // Keep concise original wording when helpful, otherwise canonical preset.
      if (text.length >= 12 && text.length <= 85 && !ERROR_RE.test(text)) opts.description = text;
    } else if (variant === "no-data") {
      opts.key = context;
    }
    // restricted / not-yet use canonical presets directly.
    var rowHtml = window.NGIS_EMPTY.buildTableRow(colspan, opts);
    var tmp = document.createElement("tbody");
    tmp.innerHTML = rowHtml;
    var newRow = tmp.firstElementChild;
    if (!newRow) return false;
    tr.replaceWith(newRow);
    return true;
  }

  function normalizeTable(table) {
    if (!table || !window.NGIS_EMPTY) return;
    var tbody = table.querySelector("tbody");
    if (!tbody || tbody.getAttribute("aria-busy") === "true") return;
    var rows = tbody.querySelectorAll("tr");
    // Only rewrite a single plain-text empty row (never a mixed dataset).
    if (rows.length === 1) {
      var text = isPlainEmptyRow(rows[0]);
      if (text) normalizeRow(rows[0], text);
    }
  }

  function normalizeAll(root) {
    if (!window.NGIS_EMPTY) return;
    var scope = root || document;
    var tables = scope.querySelectorAll ? scope.querySelectorAll("table") : [];
    for (var i = 0; i < tables.length; i++) normalizeTable(tables[i]);
  }

  var timer = null;
  function schedule() {
    if (timer) clearTimeout(timer);
    timer = setTimeout(function () { timer = null; normalizeAll(document); }, 120);
  }

  function init() {
    normalizeAll(document);
    if (typeof MutationObserver !== "undefined") {
      var obs = new MutationObserver(function (muts) {
        for (var i = 0; i < muts.length; i++) {
          var added = muts[i].addedNodes;
          for (var j = 0; j < added.length; j++) {
            var n = added[j];
            if (n && n.nodeType === 1) {
              if (n.tagName === "TABLE") normalizeTable(n);
              else if (n.querySelector && n.querySelector("table")) { schedule(); break; }
              else if (n.tagName === "TR" || n.tagName === "TBODY") { schedule(); break; }
            }
          }
        }
      });
      obs.observe(document.body, { childList: true, subtree: true });
    }
    document.addEventListener("ngis:page-ready", function (e) {
      normalizeAll((e && e.detail && e.detail.main) || document);
    }, true);
    document.addEventListener("ngis:navigated", schedule, true);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }

  window.NGIS_EMPTY_NORMALIZE = { run: normalizeAll, table: normalizeTable, classify: classify };
})(window, document);
