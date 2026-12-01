/**
 * ============================================================================
 * NGIS ERP — Centralized Status Badge & Semantic Color System (MASTER MVP)
 * Single source of truth across all portals (Student, Teacher, Admin, Principal, Shared).
 *
 * Permanent 3-Color Semantic System (Solid Fully Rounded Pills, White Text #FFFFFF):
 * - Green  (status-success, #176B45): Active, Graded, Completed, Approved, Published, Successful, Verified, Resolved, Paid
 * - Red    (status-error,   #C62828): Missing, Rejected, Failed, Overdue, Late, Cancelled, Expired, Unsuccessful
 * - Yellow (status-pending, #967000): Pending, Submitted — awaiting review, Awaiting Evaluation, Awaiting Approval, Pending Approval, Under Review, In Progress, Needs Correction, Unpublished — awaiting action
 * - Neutral (status-neutral): Genuinely informational non-state metadata only
 * ============================================================================
 */

(function (window, document) {
  "use strict";

  function esc(str) {
    return String(str == null ? "" : str).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  var SEMANTIC_META = {
    success: {
      semantic: "success",
      badgeClass: "status-badge status-success",
      color: "green",
      colorCode: "#176B45",
      icon: "checkCircle"
    },
    error: {
      semantic: "error",
      badgeClass: "status-badge status-error",
      color: "red",
      colorCode: "#C62828",
      icon: "warning"
    },
    pending: {
      semantic: "pending",
      badgeClass: "status-badge status-pending",
      color: "yellow",
      colorCode: "#967000",
      icon: "clock"
    },
    neutral: {
      semantic: "neutral",
      badgeClass: "status-badge status-neutral",
      color: "gray",
      colorCode: "#334155",
      icon: "info"
    }
  };

  /* ── 1. CANONICAL STATUS REGISTRY (Meaning-Mapped) ── */
  var EXACT_SEMANTIC_MAP = {
    // ── GREEN: Success ──
    active: "success",
    graded: "success",
    completed: "success",
    complete: "success",
    approved: "success",
    approved_and_synced: "success",
    published: "success",
    published_live: "success",
    successful: "success",
    success: "success",
    verified: "success",
    resolved: "success",
    paid: "success",
    cleared: "success",
    cleared_and_released: "success",
    enrolled: "success",
    present: "success",
    returned: "success",
    released: "success",
    accepted: "success",
    done: "success",
    available: "success",
    unlocked: "success",
    results_published: "success",
    on_time: "success",
    pass: "success",
    passed: "success",
    enabled: "success",
    online: "success",
    nominal: "success",
    ok: "success",
    algorithm_active: "success",
    dispatched: "success",
    completed_and_published: "success",
    matched: "success",
    ready: "success",
    confirmed: "success",

    // ── RED: Error or Failure ──
    missing: "error",
    rejected: "error",
    failed: "error",
    fail: "error",
    overdue: "error",
    cancelled: "error",
    canceled: "error",
    expired: "error",
    unsuccessful: "error",
    declined: "error",
    denied: "error",
    absent: "error",
    restricted: "error",
    suspended: "error",
    blocked: "error",
    revoked: "error",
    conflict: "error",
    error: "error",
    danger: "error",
    critical: "error",
    unpaid: "error",
    truant: "error",
    unapproved: "error",
    dismissed: "error",
    missed: "error",
    invalid_file: "error",
    invalid: "error",

    // ── YELLOW: Pending or Attention Required ──
    pending: "pending",
    submitted: "pending",
    submitted_awaiting_review: "pending",
    awaiting_evaluation: "pending",
    awaiting_approval: "pending",
    awaiting_review: "pending",
    awaiting_submission: "pending",
    awaiting: "pending",
    pending_approval: "pending",
    pending_review: "pending",
    pending_decision: "pending",
    pending_update: "pending",
    pending_dispatch: "pending",
    pending_verification: "pending",
    pending_activation: "pending",
    under_review: "pending",
    in_review: "pending",
    review: "pending",
    reviewing: "pending",
    in_progress: "pending",
    inprogress: "pending",
    ongoing: "pending",
    needs_correction: "pending",
    needs_clarification: "pending",
    needs_revision: "pending",
    needs_action: "pending",
    needs_review: "pending",
    duplicate: "pending",
    correction: "pending",
    revision: "pending",
    late: "error",
    late_awaiting_evaluation: "error",
    unpublished: "pending",
    unpublished_awaiting_action: "pending",
    draft: "pending",
    drafting: "pending",
    not_started: "pending",
    not_published: "pending",
    not_submitted: "pending",
    unsubmitted: "pending",
    due_soon: "pending",
    duesoon: "pending",
    approaching: "pending",
    queued: "pending",
    waiting: "pending",
    waiting_decision: "pending",
    processing: "pending",
    results_processing: "pending",
    syncing: "pending",
    updating: "pending",
    upcoming: "pending",
    scheduled: "pending",
    claim_pending: "pending",
    probation: "pending",
    open: "pending",
    on_hold: "pending",
    on_leave: "pending",
    locked: "pending",
    warning: "pending",
    warn: "pending",
    info: "pending",

    // ── NEUTRAL: Informational Non-State Metadata ──
    archived: "neutral",
    closed: "neutral",
    graduated: "neutral",
    inactive: "neutral",
    disabled: "neutral",
    not_assigned: "neutral",
    unassigned: "neutral",
    normal: "neutral",
    default: "neutral",
    neutral: "neutral"
  };

  var LABEL_OVERRIDES = {
    submitted_awaiting_review: "Submitted — awaiting review",
    awaiting_evaluation: "Awaiting Evaluation",
    pending_approval: "Pending Approval",
    pending_review: "Pending Review",
    under_review: "Under Review",
    in_progress: "In Progress",
    needs_correction: "Needs Correction",
    late_awaiting_evaluation: "Late — awaiting evaluation",
    unpublished_awaiting_action: "Unpublished — awaiting action",
    not_started: "Not Started",
    not_assigned: "Not Assigned",
    claim_pending: "Claim Pending"
  };

  function normalizeKey(raw) {
    return String(raw || "")
      .trim()
      .toLowerCase()
      .replace(/&amp;/g, "and")
      .replace(/&/g, "and")
      .replace(/[—–-]/g, " ")
      .replace(/[()[\]{}.,:!?•·]/g, " ")
      .replace(/\s+/g, "_")
      .replace(/^_+|_+$/g, "");
  }

  function classifySemanticStatus(raw) {
    if (!raw) return "neutral";
    var str = String(raw).trim();
    var cleanLower = str.toLowerCase();
    var key = normalizeKey(str);

    if (EXACT_SEMANTIC_MAP[key]) {
      return EXACT_SEMANTIC_MAP[key];
    }

    // Strip common trailing parentheticals like "Published (Live)" or version prefixes like "v2 Published"
    var strippedParen = normalizeKey(str.replace(/\([^)]*\)/g, " "));
    if (strippedParen && EXACT_SEMANTIC_MAP[strippedParen]) {
      return EXACT_SEMANTIC_MAP[strippedParen];
    }

    // Meaningful multi-word / prefixed workflow patterns
    if (/^conflict\b/.test(cleanLower) || /\b(overdue|rejected|failed|cancelled|canceled|expired|unsuccessful|missing|declined|suspended)\b/.test(cleanLower)) {
      return "error";
    }
    if (/\b(pending|awaiting|under review|in review|in progress|needs correction|needs revision|needs clarification|changes requested|requested changes|unpublished|draft|waiting decision|claim pending|not started|not published|results processing)\b/.test(cleanLower)) {
      return "pending";
    }
    if (/\b(graded|completed|approved|published|successful|verified|resolved|paid|cleared & released|approved & synced|algorithm active|active|returned)\b/.test(cleanLower)) {
      if (/\b(unpublished|not published|inactive|non-active)\b/.test(cleanLower)) {
        return /\binactive\b/.test(cleanLower) ? "neutral" : "pending";
      }
      return "success";
    }

    return "neutral";
  }

  function resolveStatus(raw) {
    var text = raw == null ? "" : String(raw).trim();
    var key = normalizeKey(text) || "neutral";
    var semantic = classifySemanticStatus(text);
    var meta = SEMANTIC_META[semantic] || SEMANTIC_META.neutral;
    var label = text
      ? (LABEL_OVERRIDES[key] || (text.indexOf("_") !== -1 ? text.replace(/_/g, " ").replace(/\b\w/g, function (m) { return m.toUpperCase(); }) : text))
      : "Unknown";

    return {
      key: key,
      label: label,
      variant: semantic,
      semantic: semantic,
      badgeClass: meta.badgeClass,
      icon: meta.icon,
      color: meta.color,
      colorCode: meta.colorCode,
      textColor: semantic === "neutral" ? "#334155" : "#FFFFFF"
    };
  }

  /**
   * Primary centralized status badge renderer.
   * Always returns a fully rounded solid-fill pill badge.
   */
  function renderStatusHtml(status, options) {
    options = options || {};
    var def = resolveStatus(status);
    var label = options.customLabel || def.label;
    var extraClass = options.extraClass ? " " + esc(options.extraClass) : "";
    var iconHtml = options.showIcon
      ? '<span class="ngis-status-icon" aria-hidden="true" data-ngis-icon="' + esc(def.icon) + '"></span>'
      : "";

    return (
      '<span class="status-badge status-' + def.semantic + extraClass + '" ' +
            'data-status="' + esc(def.key) + '" data-semantic-variant="' + esc(def.semantic) + '">' +
        iconHtml +
        '<span class="ngis-status-label">' + esc(label) + '</span>' +
      '</span>'
    );
  }

  function transitionStatus(element, newStatus, options) {
    if (!element) return;
    options = options || {};
    var def = resolveStatus(newStatus);
    var label = options.customLabel || def.label;
    var html = renderStatusHtml(newStatus, {
      customLabel: label,
      extraClass: options.extraClass,
      showIcon: options.showIcon
    });
    element.outerHTML = html;
  }

  /* ── 2. GLOBAL AUTO-NORMALIZER FOR LEGACY / INLINE BADGES ── */
  var STATUS_PHRASE_RE = /^(active|graded|completed|approved|published|published \(live\)|successful|verified|resolved|paid|cleared|cleared & released|approved & synced|returned|dispatched|algorithm active|missing|rejected|failed|overdue|cancelled|canceled|expired|unsuccessful|declined|denied|absent|restricted|suspended|blocked|pending|submitted|submitted — awaiting review|submitted \(awaiting review\)|awaiting evaluation|pending approval|pending review|pending decision|pending update|pending dispatch|waiting decision|under review|in review|in progress|needs correction|needs clarification|needs revision|changes requested|late|late — awaiting evaluation|unpublished|unpublished — awaiting action|draft|not started|not published|claim pending|queued|open|on hold|processing|results processing|upcoming|scheduled|completed & published|conflict — .*)$/i;

  function cleanLegacyBadgeClasses(el) {
    var toRemove = [];
    for (var i = 0; i < el.classList.length; i++) {
      var c = el.classList[i];
      if (
        /^(bg-|text-|border|rounded|px-|py-|font-|ngis-status--|status-|badge-|smx-badge|si-badge|cms-status-|cms-pill-|exw-status$)/.test(c) ||
        c === "ok" || c === "warn" || c === "bad" || c === "green" || c === "red" || c === "amber" || c === "yellow" || c === "blue" || c === "purple" || c === "gray"
      ) {
        if (c !== "badge" && c !== "status-badge" && c !== "exw-status" && c !== "cms-status-pill") {
          toRemove.push(c);
        }
      }
    }
    for (var j = 0; j < toRemove.length; j++) {
      el.classList.remove(toRemove[j]);
    }
  }

  function stripInlineColorAndDots(el) {
    if (el.style) {
      el.style.removeProperty("background");
      el.style.removeProperty("background-color");
      el.style.removeProperty("background-image");
      el.style.removeProperty("color");
      el.style.removeProperty("border");
      el.style.removeProperty("border-color");
      el.style.removeProperty("border-radius");
      el.style.removeProperty("box-shadow");
    }
    var dots = el.querySelectorAll(".dot, .ngis-status-dot-glyph, span[class*='w-1.5'], span[class*='w-2']");
    for (var i = 0; i < dots.length; i++) {
      if (!dots[i].textContent.trim()) {
        dots[i].remove();
      }
    }
  }

  function isExcludedElement(el) {
    if (!el || el.nodeType !== 1) return true;
    if (el.matches("button, a, input, select, textarea, option")) return true;
    if (el.hasAttribute("data-neutral-badge") || el.hasAttribute("data-status-skip")) return true;
    if (el.closest("button, a.btn, .sidebar, #sidebar, nav, .hero-topbar, #ngisGlobalNavbar, thead, .ngis-pagination-wrapper, .hero-chips, .pf2-status-pill")) return true;
    return false;
  }

  function extractCleanLabel(el) {
    var clone = el.cloneNode(true);
    var icons = clone.querySelectorAll(".material-symbols-outlined, i.ph, i.ph-fill, i.ph-bold, svg, [data-ngis-icon]");
    for (var i = 0; i < icons.length; i++) icons[i].remove();
    return (clone.textContent || "").replace(/\s+/g, " ").trim();
  }

  function normalizeDom(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var candidates = scope.querySelectorAll(
      ".status-badge, .status-pill, .ngis-status-badge, .ngis-status-indicator, .ngis-state-chip, " +
      ".smx-badge, .si-badge, .cms-status-pill, .cms-pill, .exw-status, [id*='StatusBadge'], " +
      ".badge, [class*='badge-'], td span[class*='rounded'], td div[class*='rounded'], " +
      "td span.inline-flex, .req-card span[class*='rounded'], .item-card span[class*='rounded']"
    );

    for (var i = 0; i < candidates.length; i++) {
      var el = candidates[i];
      if (isExcludedElement(el)) continue;

      var rawText = extractCleanLabel(el);
      if (!rawText || rawText === "—" || rawText.length > 52) continue;

      var isSemanticTarget =
        el.matches(".status-badge, .ngis-status-badge, .ngis-status-indicator, .smx-badge, .si-badge, .cms-status-pill, .exw-status[class*='is-'], [data-status], [id*='StatusBadge']") ||
        STATUS_PHRASE_RE.test(rawText);

      if (!isSemanticTarget) {
        // Explicit neutral badges in tables (e.g. class cohorts, counts) stay neutral pill
        if (el.matches(".badge.blue, .badge-neutral, .badge-gray") && !STATUS_PHRASE_RE.test(rawText)) {
          el.classList.remove("blue", "badge-info");
          el.classList.add("badge-neutral");
        }
        continue;
      }

      var semantic = classifySemanticStatus(rawText);
      if (semantic === "neutral" && !el.matches(".status-badge, .smx-badge, .si-badge")) continue;

      cleanLegacyBadgeClasses(el);
      stripInlineColorAndDots(el);
      el.classList.add("status-badge", "status-" + semantic);
      el.setAttribute("data-status", normalizeKey(rawText));
      el.setAttribute("data-semantic-variant", semantic);
    }
  }

  function autoHydrate() {
    var targets = document.querySelectorAll("[data-ngis-status]");
    for (var i = 0; i < targets.length; i++) {
      var el = targets[i];
      var statusKey = el.getAttribute("data-ngis-status");
      var customLabel = el.getAttribute("data-status-label") || el.textContent.trim();
      var rendered = renderStatusHtml(statusKey, { customLabel: customLabel || undefined });
      var temp = document.createElement("div");
      temp.innerHTML = rendered;
      var newEl = temp.firstElementChild;
      if (newEl && el.parentNode) {
        el.parentNode.replaceChild(newEl, el);
      }
    }
    normalizeDom(document);
  }

  /* ── 3. EXPORTS ── */
  var NGIS_STATUS = {
    version: "3.0.0",
    colors: {
      success: "#176B45",
      error: "#C62828",
      pending: "#967000",
      text: "#FFFFFF"
    },
    classify: classifySemanticStatus,
    resolve: resolveStatus,
    render: renderStatusHtml,
    badge: renderStatusHtml,
    transition: transitionStatus,
    normalizeDom: normalizeDom
  };

  window.NGIS_STATUS = NGIS_STATUS;
  window.NGISStatus = NGIS_STATUS;
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.status = NGIS_STATUS;
  window.NGIS.statusBadge = renderStatusHtml;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", autoHydrate);
  } else {
    autoHydrate();
  }

  document.addEventListener("ngis:page-ready", function (e) {
    var scope = (e && e.detail && e.detail.main) ? e.detail.main : document;
    normalizeDom(scope);
  });

  if (typeof MutationObserver !== "undefined") {
    var normTimer = 0;
    var obs = new MutationObserver(function (mutations) {
      var relevant = false;
      for (var i = 0; i < mutations.length; i++) {
        if (mutations[i].addedNodes && mutations[i].addedNodes.length) {
          relevant = true;
          break;
        }
      }
      if (!relevant) return;
      if (normTimer) clearTimeout(normTimer);
      normTimer = setTimeout(function () {
        normalizeDom(document);
      }, 60);
    });
    var startObs = function () {
      if (document.body) obs.observe(document.body, { childList: true, subtree: true });
    };
    if (document.body) startObs();
    else document.addEventListener("DOMContentLoaded", startObs);
  }
})(window, document);
