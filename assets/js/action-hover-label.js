/* ============================================================================
   NGIS-SYSTEM — Table Row Action Hover Labels (v1.0)
   Centralized, single floating label for icon-only action buttons in table rows.
   - Source of text: aria-label (native title/data-tooltip stripped globally by
     ux-system.js); strips the " — <student name>" suffix used by report rows.
   - Scoped strictly to table-row action buttons so global "zero hover popups"
     stays intact for everything else.
   - Delegated pointer/focus events: works for dynamic rows & SPA navigation
     with zero per-button listeners.
   - position:fixed body-level tip escapes overflow-x:auto table scrollers.
   ============================================================================ */
(function () {
  "use strict";
  if (window.__NGIS_ACTION_HOVER_LABEL__) return;
  window.__NGIS_ACTION_HOVER_LABEL__ = true;

  var TIP_ID = "ngisActionHoverTip";
  var SHOW_DELAY = 110;
  var GAP = 8;
  var EDGE = 8;
  var tip = null;
  var showTimer = null;
  var activeTarget = null;

  /* Only icon-only action controls inside a table row qualify. */
  var ROW_ACTION_SELECTOR = [
    "td .action-icon-btn",
    "td .action-group > button",
    "td.table-actions button",
    ".tp-table tbody .action-icon-btn",
    "tbody tr .action-icon-btn"
  ].join(", ");

  function ensureTip() {
    if (tip && tip.parentNode) return tip;
    tip = document.getElementById(TIP_ID);
    if (!tip) {
      tip = document.createElement("div");
      tip.id = TIP_ID;
      tip.setAttribute("aria-hidden", "true");
      document.body.appendChild(tip);
    }
    return tip;
  }

  function labelFor(btn) {
    var raw = btn.getAttribute("data-hover-label")
      || btn.getAttribute("aria-label")
      || btn.getAttribute("title")
      || "";
    raw = raw.trim();
    if (!raw) return "";
    /* Teacher reports uses "Preview report — Student Name": show the concise action. */
    var parts = raw.split(/\s+[—–-]\s+/);
    if (parts.length > 1 && parts[0].trim().length >= 3) {
      return parts[0].trim();
    }
    return raw;
  }

  var ICON_NODE_SELECTOR = [
    ".material-symbols-outlined", ".ngis-ms-icon", ".material-icons", ".mi",
    "[data-ngis-icon]", ".ngis-icon-inline", ".ph", "svg", ".sr-only"
  ].join(", ");

  function isIconOnly(btn) {
    /* Material Symbols render ligature text ("edit", "visibility", ...);
       strip icon nodes before measuring whether a visible text label exists. */
    var clone = btn.cloneNode(true);
    var icons = clone.querySelectorAll(ICON_NODE_SELECTOR);
    for (var i = 0; i < icons.length; i++) icons[i].parentNode.removeChild(icons[i]);
    return (clone.textContent || "").trim().length === 0;
  }

  function qualify(target) {
    if (!target || target.nodeType !== 1) return null;
    /* Pointer events land on the inner icon span/svg — resolve the button. */
    var btn = target.closest ? target.closest(ROW_ACTION_SELECTOR) : null;
    if (!btn) return null;
    if (btn.disabled || btn.getAttribute("aria-disabled") === "true") return null;
    if (btn.closest("[hidden], [aria-hidden='true'], .modal, [role='dialog']")) return null;
    if (!isIconOnly(btn)) return null;
    if (!labelFor(btn)) return null;
    return btn;
  }

  function hide() {
    if (showTimer) { clearTimeout(showTimer); showTimer = null; }
    activeTarget = null;
    if (tip) tip.classList.remove("is-visible");
  }

  function position(btn) {
    var t = ensureTip();
    var r = btn.getBoundingClientRect();
    var tw = t.offsetWidth;
    var th = t.offsetHeight;
    if (!tw || !th) return;

    /* Center horizontally over the button, clamped to viewport. */
    var left = r.left + (r.width - tw) / 2;
    left = Math.max(EDGE, Math.min(left, window.innerWidth - tw - EDGE));

    /* Prefer above; flip below if insufficient room. */
    var above = r.top - GAP - th >= EDGE;
    var top = above ? (r.top - GAP - th) : (r.bottom + GAP);
    top = Math.max(EDGE, Math.min(top, window.innerHeight - th - EDGE));

    /* Arrow tracks the button center relative to the clamped label. */
    var arrowX = Math.max(10, Math.min(r.left + r.width / 2 - left, tw - 10));

    t.style.left = Math.round(left) + "px";
    t.style.top = Math.round(top) + "px";
    t.style.setProperty("--tip-arrow-x", Math.round(arrowX) + "px");
    t.classList.toggle("tip-above", above);
    t.classList.toggle("tip-below", !above);
  }

  function show(btn) {
    var t = ensureTip();
    t.textContent = labelFor(btn);
    t.classList.add("is-visible");
    position(btn);
    activeTarget = btn;
  }

  function schedule(btn) {
    if (showTimer) clearTimeout(showTimer);
    showTimer = setTimeout(function () {
      showTimer = null;
      show(btn);
    }, SHOW_DELAY);
  }

  function onPointerOver(e) {
    if (e.pointerType === "touch") return;
    var q = qualify(e.target);
    if (!q) return;
    if (activeTarget === q && tip && tip.classList.contains("is-visible")) return;
    schedule(q);
  }

  function onPointerOut(e) {
    var q = qualify(e.target);
    if (!q) return;
    var to = e.relatedTarget;
    if (to && q.contains(to)) return;
    hide();
  }

  function onFocusIn(e) {
    var q = qualify(e.target);
    if (q) show(q);
  }

  function onFocusOut(e) {
    var q = qualify(e.target);
    if (q) hide();
  }

  function onScroll() {
    /* Keep a visible label glued to its button; never cancel a pending show
       (a scroll-into-view arriving during the show delay would otherwise
       suppress the label entirely). */
    if (activeTarget && tip && tip.classList.contains("is-visible")) {
      position(activeTarget);
    }
  }

  function onKeyDown(e) {
    if (e.key === "Escape") hide();
  }

  function init() {
    document.addEventListener("pointerover", onPointerOver, true);
    document.addEventListener("pointerout", onPointerOut, true);
    document.addEventListener("focusin", onFocusIn, true);
    document.addEventListener("focusout", onFocusOut, true);
    document.addEventListener("pointerdown", hide, true);
    document.addEventListener("keydown", onKeyDown, true);
    window.addEventListener("scroll", onScroll, true);
    window.addEventListener("resize", hide, true);
    document.addEventListener("ngis:page-destroy", hide, true);
    document.addEventListener("ngis:before-navigate", hide, true);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }

  window.NGIS_ACTION_HOVER = {
    show: function (btn) { var q = qualify(btn); if (q) show(q); },
    hide: hide,
    labelFor: labelFor
  };
})();
