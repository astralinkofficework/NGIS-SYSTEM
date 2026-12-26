/* ==========================================================================
   NGIS Bottom Sheet Adapter (global)
   -----------------------------------------------------------------------
   Adapts an existing page-managed dialog/overlay into the shared responsive
   Bottom Sheet system WITHOUT changing markup, form logic or endpoints.

     <= 640px  (mobile)   true bottom sheet: full width, 22px top radius,
                          slides up, drag handle, backdrop, scroll lock,
                          focus trap, Escape/backdrop close, scroll restore.
     >  640px   (desktop) centered modal with the shared 620px form width.

   Declarative:
     <button data-ngis-bs-open="#myDialog">Add</button>
     <div id="myDialog" role="dialog" aria-modal="true"> ... </div>

   Imperative:
     const sheet = window.NGIS_BOTTOM_SHEET.open('#myDialog');
     ...
     sheet.close();

   The adapter only adds sheet scaffolding, swaps alignment/radius at
   <= 640px, and wires close routes. It never submits or validates.
   ========================================================================== */
(function (window, document) {
  "use strict";

  if (window.NGIS_BOTTOM_SHEET) return;

  var BREAKPOINT = 640; // must match native-ui.css / modal-foundation.css
  var instances = new Map();

  function q(sel) {
    return sel && document.querySelector(sel);
  }

  function isMobile() {
    return window.innerWidth <= BREAKPOINT;
  }

  function lockScroll() {
    if (window.NGIS_SCROLL_LOCK && typeof window.NGIS_SCROLL_LOCK.acquire === "function") {
      window.NGIS_SCROLL_LOCK.acquire("ngis-bottom-sheet");
      return;
    }
    if (window.NGIS_MODAL_LOCK && typeof window.NGIS_MODAL_LOCK.lock === "function") {
      window.NGIS_MODAL_LOCK.lock();
      return;
    }
    document.body.style.overflow = "hidden";
  }

  function unlockScroll() {
    if (window.NGIS_SCROLL_LOCK && typeof window.NGIS_SCROLL_LOCK.release === "function") {
      window.NGIS_SCROLL_LOCK.release("ngis-bottom-sheet");
      return;
    }
    if (window.NGIS_MODAL_LOCK && typeof window.NGIS_MODAL_LOCK.unlock === "function") {
      window.NGIS_MODAL_LOCK.unlock();
      return;
    }
    document.body.style.overflow = "";
  }

  function ensureHandle(overlay) {
    if (overlay.querySelector(".ngis-bs-handle")) return;
    var bar = document.createElement("div");
    bar.className = "ngis-bs-handle";
    bar.setAttribute("aria-hidden", "true");
    overlay.insertBefore(bar, overlay.firstChild);
  }

  function overlayFor(dialog) {
    if (dialog.classList.contains("fixed") && dialog.classList.contains("inset-0")) return dialog;
    var el = dialog;
    while (el && el !== document.body) {
      var cs = window.getComputedStyle(el);
      if (cs.position === "fixed") {
        var r = el.getBoundingClientRect();
        if (r.width >= window.innerWidth - 1 && r.height >= window.innerHeight - 1) return el;
      }
      el = el.parentElement;
    }
    return dialog;
  }

  function cardFor(overlay, dialog) {
    if (overlay === dialog) return dialog;
    var direct = dialog.querySelector(":scope > *");
    if (direct) {
      var r = direct.getBoundingClientRect();
      if (r.width <= window.innerWidth + 1 && r.height <= window.innerHeight + 1) return direct;
    }
    return dialog;
  }

  function isVisible(el) {
    if (!el) return false;
    if (el.hasAttribute("hidden")) return false;
    var cs = window.getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden") return false;
    var r = el.getBoundingClientRect();
    return r.width > 0 || r.height > 0;
  }

  function visibleFocusables(root) {
    return Array.prototype.filter.call(
      root.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'),
      function (el) {
        if (el.closest("[hidden], [aria-hidden='true']")) return false;
        var cs = window.getComputedStyle(el);
        return cs.display !== "none" && cs.visibility !== "hidden" && el.getClientRects().length > 0;
      }
    );
  }

  function open(selectorOrEl, options) {
    options = options || {};
    var dialog = typeof selectorOrEl === "string" ? q(selectorOrEl) : selectorOrEl;
    if (!dialog) return null;

    if (instances.has(dialog)) {
      var existing = instances.get(dialog);
      if (!existing.isOpen) existing.open();
      return existing;
    }

    var overlay = overlayFor(dialog);
    var card = cardFor(overlay, dialog);
    var trigger = options.trigger || document.activeElement;
    var savedScrollY = window.scrollY || window.pageYOffset || 0;

    dialog.setAttribute("data-ngis-bs-dialog", "true");
    card.setAttribute("data-ngis-bs-card", "true");
    ensureHandle(overlay);
    if (!overlay.hasAttribute("data-ngis-bs-overlay")) {
      overlay.setAttribute("data-ngis-bs-overlay", "true");
    }

    var onKeyDown = function (e) {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        close(dialog);
        return;
      }
      if (e.key !== "Tab") return;
      var focusables = visibleFocusables(card);
      if (!focusables.length) {
        e.preventDefault();
        return;
      }
      var first = focusables[0];
      var last = focusables[focusables.length - 1];
      if (!card.contains(document.activeElement)) {
        e.preventDefault();
        (e.shiftKey ? last : first).focus();
      } else if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    };

    var onOverlayClick = function (e) {
      if (e.target === overlay) close(dialog);
    };

    overlay.addEventListener("click", onOverlayClick);
    document.addEventListener("keydown", onKeyDown, true);

    var inst = {
      el: dialog,
      overlay: overlay,
      card: card,
      trigger: trigger,
      savedScrollY: savedScrollY,
      isOpen: false,
      onKeyDown: onKeyDown,
      onOverlayClick: onOverlayClick,
      open: function () {
        if (inst.isOpen) return inst;
        inst.isOpen = true;
        document.body.classList.add("ngis-bs-sheet-open");
        if (!isVisible(overlay)) {
          overlay.classList.add("is-open", "ngis-bs-open");
          if (dialog.hasAttribute("hidden")) dialog.hidden = false;
          if (getComputedStyle(dialog).display === "none") dialog.style.display = "flex";
        }
        lockScroll();
        document.addEventListener("keydown", onKeyDown, true);
        requestAnimationFrame(function () {
          if (!inst.isOpen) return;
          if (isMobile()) {
            var firstField = card.querySelector("input:not([type='hidden']), select, textarea");
            (firstField || card).focus && (firstField || card).focus({ preventScroll: true });
          } else {
            var first = visibleFocusables(card)[0];
            if (first && typeof first.focus === "function" && !window.matchMedia("(pointer: coarse)").matches) {
              try { first.focus({ preventScroll: true }); } catch (err) {}
            }
          }
        });
        return inst;
      },
      close: function () {
        return close(dialog);
      }
    };

    instances.set(dialog, inst);
    return inst.open();
  }

  function close(dialog) {
    var inst = instances.get(dialog);
    if (!inst) return false;

    if (typeof inst.onBeforeClose === "function" && inst.onBeforeClose() === false) return false;
    if (!inst.isOpen) return false;

    inst.isOpen = false;
    document.body.classList.remove("ngis-bs-sheet-open");
    unlockScroll();
    document.removeEventListener("keydown", inst.onKeyDown, true);
    inst.overlay.removeEventListener("click", inst.onOverlayClick);

    var saved = inst.savedScrollY;
    var delay = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 250;

    window.setTimeout(function () {
      if (inst.overlay.parentNode) inst.overlay.parentNode.removeChild(inst.overlay);
      inst.el.removeAttribute("data-ngis-bs-dialog");
      inst.card.removeAttribute("data-ngis-bs-card");
      var handle = inst.card.querySelector(".ngis-bs-handle");
      if (handle) handle.remove();
      inst.overlay.removeAttribute("data-ngis-bs-overlay");
      if (!instances.size) window.scrollTo(0, saved);
      instances.delete(dialog);
      if (inst.trigger && inst.trigger.isConnected && typeof inst.trigger.focus === "function") {
        try { inst.trigger.focus({ preventScroll: true }); } catch (err) {}
      }
    }, delay);

    instances.delete(dialog);
    return true;
  }

  function closeAll() {
    Array.from(instances.keys()).forEach(function (dialog) { close(dialog); });
  }

  function isOpen(selectorOrEl) {
    var dialog = typeof selectorOrEl === "string" ? q(selectorOrEl) : selectorOrEl;
    return Boolean(dialog && instances.has(dialog) && instances.get(dialog).isOpen);
  }

  /* ────────────────────────────────────────────────────────────────────
     GLOBAL AUTO-ADOPTION
     --------------------------------------------------------------------
     Every page already owns its dialog markup + open/close logic. Instead
     of rewriting 30+ page-specific popup systems, the shared adapter
     watches the document and, on mobile, tags ANY visible full-viewport
     popup that hosts a form with `.ngis-auto-sheet` (+ a card + drag
     handle). The central stylesheet then renders it as a bottom sheet;
     on desktop the same popup keeps its centered dialog layout untouched.

     This never changes markup contracts, field names, endpoints,
     validation or permissions — it only adds presentational classes.
     ──────────────────────────────────────────────────────────────────── */
  var AUTO = {
    overlay: "ngis-auto-sheet",
    card: "ngis-auto-sheet-card",
    solo: "ngis-auto-sheet--solo",
    handle: "ngis-auto-handle",
    tagged: [],
    timer: 0
  };

  /* The primary navigation drawer is a fixed-header / scrollable-nav /
     fixed-footer shell, NOT a bottom-sheet form popup. layout.js gives it
     role="dialog" while open for focus trapping, which would otherwise make
     it look like a dialog overlay to auto-adoption. Excluding it at the DOM
     source keeps the drawer's flex layout intact at every phone width. */
  function isPrimarySidebar(el) {
    return !!(el && el.closest &&
      el.closest('#sidebar, .sidebar, [data-purpose="primary-sidebar"]'));
  }

  function isShownEl(el) {
    if (!el || el.nodeType !== 1) return false;
    if (el.hasAttribute("hidden") || el.classList.contains("hidden")) return false;
    var cs = window.getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden") return false;
    var r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }

  function hasFormControls(el) {
    return !!el.querySelector(
      'form, input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]), select, textarea'
    );
  }

  function classHint(el) {
    var cls = el.className;
    if (typeof cls !== "string") cls = el.getAttribute("class") || "";
    return /overlay|backdrop|modal|dialog|drawer|sheet|popup|scrim/i.test(cls);
  }

  /* A visible element is treated as a dialog overlay when it is positioned
     on top of the page (fixed/absolute) AND is either an explicit dialog
     (role=dialog/alertdialog), a class-named overlay/backdrop/modal that
     covers the viewport, or a full-viewport layer that hosts form controls.
     Non-form informational popups are intentionally out of scope. */
  function looksLikeOverlay(el) {
    if (!isShownEl(el)) return false;
    if (isPrimarySidebar(el)) return false;
    if (el.classList.contains(AUTO.overlay)) return false;
    if (el.hasAttribute("data-ngis-bs-overlay")) return false;
    if (el.classList.contains("ngis-workspace-panel")) return false;
    if (el.classList.contains("ngis-sheet-backdrop")) return false;
    if (el.closest && el.closest(".ngis-workspace-panel")) return false;
    var cs = window.getComputedStyle(el);
    if (cs.position !== "fixed" && cs.position !== "absolute") return false;
    if (cs.pointerEvents === "none") return false;
    var role = (el.getAttribute("role") || "").toLowerCase();
    if (role === "dialog" || role === "alertdialog") return true;
    var r = el.getBoundingClientRect();
    var coversW = r.width >= window.innerWidth * 0.9;
    var coversH = r.height >= window.innerHeight * 0.9;
    if (classHint(el) && (coversW || coversH)) return true;
    return coversW && coversH && hasFormControls(el);
  }

  function insideTagged(el) {
    var p = el.parentElement;
    while (p && p !== document.body) {
      if (AUTO.tagged.indexOf(p) !== -1) return true;
      p = p.parentElement;
    }
    return false;
  }

  function pickCard(overlay) {
    var kids = Array.prototype.filter.call(overlay.children, function (c) {
      if (c.classList.contains(AUTO.handle)) return false;
      var cs = window.getComputedStyle(c);
      if (cs.display === "none" || cs.visibility === "hidden") return false;
      var r = c.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) return false;
      /* Skip the dimming scrim: it spans the whole overlay and holds no fields. */
      var scrim = r.width >= overlay.clientWidth - 2 && r.height >= overlay.clientHeight - 2;
      if (scrim && !hasFormControls(c)) return false;
      return true;
    });
    if (!kids.length) return null;
    var withField = kids.filter(hasFormControls);
    var pool = withField.length ? withField : kids;
    var best = null, bestArea = -1;
    pool.forEach(function (c) {
      var r = c.getBoundingClientRect();
      var area = r.width * r.height;
      if (area > bestArea) { bestArea = area; best = c; }
    });
    return best;
  }

  function adopt(overlay) {
    if (isPrimarySidebar(overlay)) return;
    if (AUTO.tagged.indexOf(overlay) !== -1) return;
    overlay.classList.add(AUTO.overlay);
    var card = pickCard(overlay);
    if (!card || card === overlay) {
      /* The overlay itself is the sheet panel (no separate card child). */
      overlay.classList.add(AUTO.card, AUTO.solo);
      card = overlay;
    } else {
      card.classList.add(AUTO.card);
    }
    if (!card.querySelector(":scope > ." + AUTO.handle)) {
      var h = document.createElement("div");
      h.className = AUTO.handle;
      h.setAttribute("aria-hidden", "true");
      card.insertBefore(h, card.firstChild);
    }
    AUTO.tagged.push(overlay);
    document.body.classList.add("ngis-auto-sheet-open");
  }

  function release(overlay) {
    overlay.classList.remove(AUTO.overlay, AUTO.card, AUTO.solo);
    Array.prototype.forEach.call(overlay.querySelectorAll("." + AUTO.card), function (c) {
      c.classList.remove(AUTO.card, AUTO.solo);
    });
    Array.prototype.forEach.call(overlay.querySelectorAll("." + AUTO.handle), function (h) {
      if (h.parentNode) h.parentNode.removeChild(h);
    });
    var i = AUTO.tagged.indexOf(overlay);
    if (i !== -1) AUTO.tagged.splice(i, 1);
    if (!AUTO.tagged.length) document.body.classList.remove("ngis-auto-sheet-open");
  }

  function scan() {
    if (!isMobile()) {
      AUTO.tagged.slice().forEach(release);
      document.body.classList.remove("ngis-auto-sheet-open");
      return;
    }
    AUTO.tagged.slice().forEach(function (el) {
      if (!el.isConnected || !isShownEl(el) || isPrimarySidebar(el)) release(el);
    });
    if (!document.body) return;
    var roots = document.body.querySelectorAll(
      '[class*="modal"],[class*="Modal"],[class*="overlay"],[class*="Overlay"],' +
      '[class*="backdrop"],[class*="Backdrop"],[class~="fixed"],[class*="sheet"],' +
      '[class*="dialog"],[role="dialog"],[role="alertdialog"]'
    );
    Array.prototype.forEach.call(roots, function (el) {
      if (AUTO.tagged.indexOf(el) !== -1) return;
      if (insideTagged(el)) return;
      if (!looksLikeOverlay(el)) return;
      adopt(el);
    });
    if (AUTO.tagged.length) document.body.classList.add("ngis-auto-sheet-open");
    else document.body.classList.remove("ngis-auto-sheet-open");
  }

  function scheduleScan() {
    if (AUTO.timer) return;
    AUTO.timer = window.setTimeout(function () {
      AUTO.timer = 0;
      try { scan(); } catch (err) { /* never break the host page */ }
    }, 40);
  }

  function startAutoAdoption() {
    if (window.__NGIS_BS_AUTO__) return;
    window.__NGIS_BS_AUTO__ = true;
    scheduleScan();
    document.addEventListener("click", scheduleScan, true);
    document.addEventListener("ngis:modal-open", scheduleScan, true);
    window.addEventListener("resize", scheduleScan);
    window.addEventListener("orientationchange", scheduleScan);
    if (window.MutationObserver && document.body) {
      new MutationObserver(scheduleScan).observe(document.documentElement, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ["class", "style", "hidden"]
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", startAutoAdoption);
  } else {
    startAutoAdoption();
  }

  window.NGIS_BOTTOM_SHEET = {
    open: open,
    close: close,
    closeAll: closeAll,
    isOpen: isOpen,
    scan: scheduleScan,
    breakpoint: BREAKPOINT
  };

  document.addEventListener("click", function (e) {
    var opener = e.target.closest ? e.target.closest("[data-ngis-bs-open]") : null;
    if (opener) {
      e.preventDefault();
      var dialog = q(opener.getAttribute("data-ngis-bs-open"));
      if (dialog) open(dialog, { trigger: opener });
      return;
    }
    var closer = e.target.closest ? e.target.closest("[data-ngis-bs-close]") : null;
    if (closer) {
      e.preventDefault();
      var scope = closer.closest("[data-ngis-bs-overlay]") || closer.closest('[role="dialog"]');
      var target = scope ? (scope.querySelector('[data-ngis-bs-dialog]') || scope) : closer;
      close(target);
    }
  });

  ["popstate", "hashchange", "ngis:navigate", "ngis:page-destroy"].forEach(function (evt) {
    document.addEventListener(evt, closeAll);
  });
  window.addEventListener("pagehide", closeAll);
})(window, document);