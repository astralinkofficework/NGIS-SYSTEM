/* ============================================================

   NGIS Layout Engine v3.0 — New Gateway International School

   Reads window.PAGE = { role, active, user } and renders the

   shared sidebar, topbar, mobile bottom-nav and breadcrumbs,

   then wires interactions. No build step — runs as plain files.

   ============================================================ */

(function () {

  "use strict";

  /* ── Master Universal Typography Loader (idempotent) ──────────
     Single canonical Google Fonts configuration for 100% of NGIS-SYSTEM:
     - Plus Jakarta Sans 400/500/600/700/800 (all UI text & headings)
     - Kantumruy Pro (per-glyph Khmer fallback only)
     - Material Symbols Outlined (all application icons)
     - Cinzel (institutional crest only, Cinzel-only link preserved)
  ────────────────────────────────────────────────────────────── */
  try {
    if (!window.__NGIS_MASTER_TYPOGRAPHY_LOADED__) {
      window.__NGIS_MASTER_TYPOGRAPHY_LOADED__ = true;
      if (!document.querySelector('link[rel="preconnect"][href*="fonts.googleapis.com"]')) {
        const _p1 = document.createElement("link");
        _p1.rel = "preconnect";
        _p1.href = "https://fonts.googleapis.com";
        document.head.appendChild(_p1);
      }
      if (!document.querySelector('link[rel="preconnect"][href*="fonts.gstatic.com"]')) {
        const _p2 = document.createElement("link");
        _p2.rel = "preconnect";
        _p2.href = "https://fonts.gstatic.com";
        _p2.crossOrigin = "anonymous";
        document.head.appendChild(_p2);
      }
      /* Canonical global Google Fonts link (single source of truth across all
         portals). Remove duplicate/conflicting per-page Google Fonts links;
         preserve a Cinzel-only link for the institutional school crest. */
      const _canonicalFonts = "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Kantumruy+Pro:wght@400;500;600;700&family=Material+Symbols+Outlined:opsz,wght,FILL@20..48,100..700,0..1&display=swap";
      Array.prototype.forEach.call(
        document.querySelectorAll('link[rel="stylesheet"][href*="fonts.googleapis.com/css2"]'),
        function (l) {
          if (l.id === "ngisGoogleFonts") return;
          if (/Cinzel/.test(l.href) && !/Plus\+Jakarta|Inter|Red\+Hat|Instrument|Spline|Manrope|Merriweather/.test(l.href)) return;
          if (l.parentNode) l.parentNode.removeChild(l);
        }
      );
      if (!document.getElementById("ngisGoogleFonts")) {
        const _fLink = document.createElement("link");
        _fLink.id = "ngisGoogleFonts";
        _fLink.rel = "stylesheet";
        _fLink.setAttribute("data-ngis-shell", "");
        _fLink.href = _canonicalFonts;
        document.head.appendChild(_fLink);
      }
    }
  } catch (e) { /* fonts fall back gracefully */ }

  /* ── Shared Modal Scroll Lock (idempotent, single-owner) ─────
     Permanent standard for ALL NGIS modals / popups / drawers
     (AGENTS.md "Modal & Popup Standard"):
       NGIS_MODAL_LOCK.lock()   — freezes background page scroll while
         preserving the exact scroll position; touch/mouse/trackpad
         scrolling inside the modal content remains fully functional.
       NGIS_MODAL_LOCK.unlock() — restores the page and its scroll
         position exactly as before the modal opened.
     Root-cause replacement for per-page `document.body.style.overflow`
     toggles, which do not restore scroll position on iOS and do not
     prevent scroll chaining. ─────────────────────────────────── */
  var viewportScrollLock = {
    _saved: null,
    lock: function () {
      if (this._saved) return; /* already locked */
      var y = window.scrollY || 0;
      var x = window.scrollX || 0;
      var b = document.body;
      var styles = {};
      ['position', 'top', 'left', 'right', 'width', 'overflow'].forEach(function (name) {
        styles[name] = {value: b.style.getPropertyValue(name), priority: b.style.getPropertyPriority(name)};
      });
      this._saved = { x: x, y: y, styles: styles };
      b.style.position = "fixed";
      b.style.top = (-y) + "px";
      b.style.left = (-x) + "px";
      b.style.right = "0px";
      b.style.width = "100%";
      b.style.overflow = "hidden";
      b.classList.add("ngis-modal-open");
      document.documentElement.classList.add("ngis-modal-open");
    },
    unlock: function () {
      if (!this._saved) return;
      var s = this._saved;
      this._saved = null;
      var b = document.body;
      Object.keys(s.styles).forEach(function (name) {
        var prior = s.styles[name];
        if (prior.value) b.style.setProperty(name, prior.value, prior.priority);
        else b.style.removeProperty(name);
      });
      b.classList.remove("ngis-modal-open");
      document.documentElement.classList.remove("ngis-modal-open");
      window.scrollTo(s.x, s.y);
    },
    /* Guaranteed cleanup: removes every lingering overlay effect (scroll
       lock, modal-open classes, inline overflow styles) regardless of who
       opened it or whether its close handler ran. Used on session
       restoration / bfcache navigation so overlays can never leak. */
    forceCleanup: function () {
      if (this._saved) this.unlock();
      var b = document.body;
      var h = document.documentElement;
      b.style.position = "";
      b.style.top = "";
      b.style.left = "";
      b.style.right = "";
      b.style.width = "";
      b.style.overflow = "";
      h.style.overflow = "";
      [b, h].forEach(function (el) {
        el.classList.remove("ngis-modal-open", "modal-open", "overflow-hidden", "ngis-viewport-lock", "sidebar-open");
      });
      /* Close any open sidebars/scrim left behind */
      document.querySelectorAll(".scrim.show").forEach(function (el) { el.classList.remove("show"); });
      document.querySelectorAll("#sidebar.open").forEach(function (el) { el.classList.remove("open"); });
    }
  };

  /* ── NGIS_SCROLL_LOCK — the ONE scroll-lock owner ──────────────────
     Permanent standard (AGENTS.md "Scroll Lock Standard").
     Every overlay (modal, dialog, drawer, full-screen panel, wizard) must
     acquire/release through this manager instead of touching body styles or
     lock classes directly. Guarantees:
       • reference counting  — nested overlays cannot unlock each other;
       • single technique    — delegated to NGIS_MODAL_LOCK (position:fixed),
         so the page never jumps and the exact scroll position is restored;
       • self-healing        — a watchdog releases the lock as soon as no
         visible overlay remains, so a missed close handler can never leave
         the application permanently frozen;
       • navigation safety   — released on pagehide/pageshow/route change. */
  window.NGIS_SCROLL_LOCK = {
    _owners: new Set(),
    _timer: null,
    _applied: false,
    _overlaySelector: "[role='dialog'], [aria-modal='true'], dialog[open], .ngis-modal-backdrop-root:not([hidden]), .modal.show, .scrim.show, #sidebar.open, .ngis-workspace-panel.panel-open, .drawer.open, .mobile-drawer.open",
    acquire: function (owner) {
      this._owners.add(owner || "overlay");
      viewportScrollLock.lock();
      this._applied = true;
      document.documentElement.classList.add("ngis-scroll-locked");
      this._startWatch();
    },
    release: function (owner) {
      if (owner) this._owners.delete(owner); else this._owners.clear();
      this._sync();
    },
    releaseAll: function () {
      this._owners.clear();
      this._sync();
    },
    isLocked: function () { return this._owners.size > 0; },
    _sync: function () {
      if (this._owners.size > 0) return;
      document.documentElement.classList.remove("ngis-scroll-locked");
      /* Restore the viewport only after its final owner has released it. */
      if (this._applied) viewportScrollLock.unlock();
      this._applied = false;
      this._stopWatch();
    },
    _hasVisibleOverlay: function () {
      var list = document.querySelectorAll(this._overlaySelector);
      for (var i = 0; i < list.length; i++) {
        var el = list[i];
        if (!el.getClientRects().length) continue;
        var s = getComputedStyle(el);
        if (s.visibility === "hidden" || s.display === "none" || parseFloat(s.opacity) < 0.05) continue;
        var r = el.getBoundingClientRect();
        if (r.width > 0 && r.height > 0) return true;
      }
      return false;
    },
    _startWatch: function () {
      if (this._timer) return;
      var self = this;
      this._timer = setInterval(function () {
        if (!self._owners.size) { self._stopWatch(); return; }
        if (!self._hasVisibleOverlay()) {
          /* Owner forgot to release — the overlay is gone, so is the lock. */
          self._owners.clear();
          self._sync();
          document.body.classList.remove('tp-panel-open', 'sidebar-open', 'modal-open');
        }
      }, 500);
    },
    _stopWatch: function () {
      if (this._timer) { clearInterval(this._timer); this._timer = null; }
    }
  };

  // Legacy callers share ownership with current dialogs and sidebars. An old
  // unlock() must never unfreeze a different overlay that is still open.
  window.NGIS_MODAL_LOCK = {
    get _saved() { return viewportScrollLock._saved; },
    lock: function () { window.NGIS_SCROLL_LOCK.acquire('legacy-modal'); },
    unlock: function () { window.NGIS_SCROLL_LOCK.release('legacy-modal'); },
    forceCleanup: function () {
      if (window.NGIS_SCROLL_LOCK._hasVisibleOverlay()) return;
      var hadSavedPosition = !!viewportScrollLock._saved;
      window.NGIS_SCROLL_LOCK.releaseAll();
      if (!hadSavedPosition) viewportScrollLock.forceCleanup();
      document.body.classList.remove('tp-panel-open');
    }
  };

  /* Hard release on real navigation / PWA resume. */
  window.addEventListener("pagehide", function () {
    if (window.NGIS_SCROLL_LOCK) window.NGIS_SCROLL_LOCK.releaseAll();
  });
  window.addEventListener("pageshow", function () {
    var sidebar = document.querySelector('#sidebar.open');
    if (sidebar && window.innerWidth <= 1024 && sidebar.getClientRects().length &&
        getComputedStyle(sidebar).visibility !== 'hidden') {
      window.NGIS_SCROLL_LOCK.acquire('sidebar');
    }
    if (window.NGIS_SCROLL_LOCK && !window.NGIS_SCROLL_LOCK._hasVisibleOverlay()) {
      window.NGIS_SCROLL_LOCK.releaseAll();
    }
  });

  /* ── Mobile topbar guard (belt & braces) ──────────────────────────
     AGENTS.md "Mobile Topbar Standard": the topbar and the top safe area are
     always solid #FFFFFF with no blur/filter. CSS already enforces this with
     !important; this runtime pass catches a late stylesheet or inline style
     that still slips a backdrop-filter onto the mobile header. */
  (function () {
    function stripBlur() {
      if (window.innerWidth > 1024) return;
      var nodes = document.querySelectorAll("#ngisGlobalNavbar, .ngis-sticky-active, header, .ngis-mobile-header, .mobile-appbar, #mobileAppBar, .tp-mobile-header");
      for (var i = 0; i < nodes.length; i++) {
        var el = nodes[i];
        var r = el.getBoundingClientRect();
        var owned = el.matches('#ngisGlobalNavbar, .ngis-sticky-active');
        if (!owned && (r.top > 2 || r.height < 30 || r.width < window.innerWidth * 0.8)) continue;
        var cs = getComputedStyle(el);
        if (!owned && cs.position !== "fixed" && cs.position !== "sticky") continue;
        if (cs.backdropFilter && cs.backdropFilter !== "none") {
          el.style.setProperty("backdrop-filter", "none", "important");
          el.style.setProperty("-webkit-backdrop-filter", "none", "important");
        }
        if (cs.filter && cs.filter !== "none") el.style.setProperty("filter", "none", "important");
        if (cs.backgroundImage && cs.backgroundImage !== "none") el.style.setProperty("background-image", "none", "important");
        if (cs.backgroundColor !== "rgb(255, 255, 255)") {
          el.style.setProperty("background-color", "#FFFFFF", "important");
          el.style.setProperty("background-image", "none", "important");
        }
      }
    }
    var t = null;
    function schedule() { clearTimeout(t); t = setTimeout(stripBlur, 120); }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", schedule);
    else schedule();
    window.addEventListener("resize", schedule);
    window.addEventListener("orientationchange", schedule);
    window.addEventListener("pageshow", schedule);
    document.addEventListener("ngis:page-ready", schedule);
    document.addEventListener("load", schedule, true);
  })();

  /* Dock dimensions and safe-area clearance belong to bottom-nav.css.
     Clear legacy inline measurements; never feed rendered height into CSS. */
  ['--ngis-dock-height', '--ngis-dock-clearance', '--ngis-fab-bottom'].forEach(function (name) {
    document.documentElement.style.removeProperty(name);
  });


  /* Session restoration / bfcache: guarantee a clean surface whenever the
     page is re-shown (back/forward navigation, PWA resume). */
  function hasVisibleOverlay() {
      return window.NGIS_SCROLL_LOCK._hasVisibleOverlay();
  }
  window.addEventListener("pageshow", function (e) {
    if (e.persisted) {
      if (window.NGIS_MODAL) window.NGIS_MODAL.reconcile();
      if ((!window.NGIS_MODAL || !window.NGIS_MODAL.isOpen()) && !hasVisibleOverlay()) NGIS_MODAL_LOCK.forceCleanup();
    }
  });
  document.addEventListener("visibilitychange", function () {
    /* If the app was resumed and no modal is tracked as open, clear residue. */
    if (!document.hidden && !NGIS_MODAL_LOCK._saved) {
      var b = document.body;
      if ((b.classList.contains("ngis-modal-open") || b.classList.contains("modal-open")) &&
          !hasVisibleOverlay()) {
        NGIS_MODAL_LOCK.forceCleanup();
      }
    }
  });

  /* ── Shared Bootstrap-icon engine loader (idempotent) ──────────
     The sidebar renders icons as data-ngis-icon slots with their
     Material/Phosphor ligature as text fallback. This ensures the
     official icon engine (action-icons.js, Bootstrap Icons SVGs) is
     present to hydrate them — even on pages that forgot to include
     it — without duplicating script tags when it already is. */
  try {
    if (!window.__NGIS_ICON_ENGINE__) {
      window.__NGIS_ICON_ENGINE__ = true;
      if (!(window.NGIS && window.NGIS.icon) && !document.querySelector('script[src*="action-icons.js"]')) {
        const _root = (window.location.pathname || "").indexOf("/pages/") !== -1 ? "../../" : "";
        if (!document.querySelector('link[href*="action-icons.css"]')) {
          const _l = document.createElement("link");
          _l.rel = "stylesheet";
          _l.setAttribute("data-ngis-shell", "");
          _l.href = _root + "assets/css/action-icons.css?v=2.0";
          document.head.appendChild(_l);
        }
        const _s = document.createElement("script");
        _s.src = _root + "assets/js/action-icons.js?v=1.13.2";
        _s.defer = true;
        document.head.appendChild(_s);
      }
    }
  } catch (e) { /* icons fall back to ligature glyphs */ }

  /* ── Shared Universal UX & Interaction Engine loader (idempotent) ── */
  try {
    if (!window.__NGIS_UX_SYSTEM__) {
      window.__NGIS_UX_SYSTEM__ = true;
      const _root = (window.location.pathname || "").indexOf("/pages/") !== -1 ? "../../" : "";
      if (!window.NGIS_UX && !document.querySelector('script[src*="ux-system.js"]')) {
        const _uxScript = document.createElement("script");
        _uxScript.src = _root + "assets/js/ux-system.js?v=1.0";
        _uxScript.defer = true;
        document.head.appendChild(_uxScript);
      }
      if (!window.NGIS_STATUS && !document.querySelector('script[src*="ngis-status.js"]')) {
        const _stScript = document.createElement("script");
        _stScript.src = _root + "assets/js/ngis-status.js?v=1.0";
        _stScript.defer = true;
        document.head.appendChild(_stScript);
      }
      if (!window.__NGIS_ACTION_HOVER_LABEL__ && !document.querySelector('script[src*="action-hover-label.js"]')) {
        const _ahlScript = document.createElement("script");
        _ahlScript.src = _root + "assets/js/action-hover-label.js?v=1.1";
        _ahlScript.defer = true;
        document.head.appendChild(_ahlScript);
      }
      if (!window.__NGIS_EMPTY_NORMALIZER__ && !document.querySelector('script[src*="ngis-empty-normalizer.js"]')) {
        const _enScript = document.createElement("script");
        _enScript.src = _root + "assets/js/ngis-empty-normalizer.js?v=1.3";
        _enScript.defer = true;
        document.head.appendChild(_enScript);
      }
      if (!window.NGIS_PAGINATION && !document.querySelector('script[src*="ngis-pagination.js"]')) {
        const _pgScript = document.createElement("script");
        _pgScript.src = _root + "assets/js/ngis-pagination.js?v=1.0";
        _pgScript.defer = true;
        document.head.appendChild(_pgScript);
      }
      /* Global Record Row / List Pagination controller (frontend-first).
         Uses the canonical NGIS_PAGINATION component; opt-in via
         data-ngis-row-limit on the table/list container. */
      if (!window.NGIS_ROWS && !document.querySelector('script[src*="ngis-rows.js"]')) {
        const _rowScript = document.createElement("script");
        _rowScript.src = _root + "assets/js/ngis-rows.js?v=1.0";
        _rowScript.defer = true;
        document.head.appendChild(_rowScript);
      }
      if (!window.NGIS_EMPTY && !document.querySelector('script[src*="ngis-empty-state.js"]')) {
        const _esScript = document.createElement("script");
        _esScript.src = _root + "assets/js/ngis-empty-state.js?v=3.3";
        _esScript.defer = true;
        document.head.appendChild(_esScript);
      }
      if (!window.NGIS_MOBILE_UX && !document.querySelector('script[src*="mobile-ux.js"]')) {
        const _mScript = document.createElement("script");
        _mScript.src = _root + "assets/js/mobile-ux.js?v=1.0";
        _mScript.defer = true;
        document.head.appendChild(_mScript);
      }
      window.NGIS_MOBILE_HEADER = true;
      var _existingInt = document.querySelector('link[href*="interactions.css"]');
      if (_existingInt) {
        if (!_existingInt.getAttribute('href').includes('v=3.0')) {
          _existingInt.href = _root + "assets/css/interactions.css?v=3.0";
        }
        _existingInt.setAttribute("data-ngis-shell", "");
        document.head.appendChild(_existingInt);
      } else {
        const _intLink = document.createElement("link");
        _intLink.rel = "stylesheet";
        _intLink.setAttribute("data-ngis-shell", "");
        _intLink.href = _root + "assets/css/interactions.css?v=3.0";
        document.head.appendChild(_intLink);
      }
      /* Global Filled-Button System — appended last so its normalization layer
         wins the cascade over page-local and !important legacy button CSS. */
      if (!document.querySelector('link[href*="ngis-buttons.css"]')) {
        const _btnLink = document.createElement("link");
        _btnLink.rel = "stylesheet";
        _btnLink.setAttribute("data-ngis-shell", "");
        _btnLink.href = _root + "assets/css/ngis-buttons.css?v=1.0";
        document.head.appendChild(_btnLink);
      }
      /* Global Modal Foundation — shared responsive popup/form standard */
      if (!document.querySelector('link[href*="modal-foundation.css"]')) {
        const _mfLink = document.createElement("link");
        _mfLink.rel = "stylesheet";
        _mfLink.setAttribute("data-ngis-shell", "");
        _mfLink.href = _root + "assets/css/modal-foundation.css?v=1.6";
        document.head.appendChild(_mfLink);
      }
      if (!window.NGIS_MOTION && !document.querySelector('script[src*="motion.js"]')) {
        const _motionScript = document.createElement("script");
        _motionScript.src = _root + "assets/js/motion.js?v=3.2";
        _motionScript.defer = true;
        document.head.appendChild(_motionScript);
      }
      if (!window.__NGIS_ROUTER_INITIALIZED__ && !document.querySelector('script[src*="ngis-router.js"]')) {
        const _routerScript = document.createElement("script");
        _routerScript.src = _root + "assets/js/ngis-router.js?v=1.1";
        _routerScript.defer = true;
        document.head.appendChild(_routerScript);
      }
      if (!document.querySelector('link[href*="navbar.css"]')) {
        const _navbarLink = document.createElement("link");
        _navbarLink.rel = "stylesheet";
        _navbarLink.setAttribute("data-ngis-shell", "");
        _navbarLink.href = _root + "assets/css/navbar.css?v=2.1";
        document.head.appendChild(_navbarLink);
      }
      /* Global skeleton-system.css — loaded once as a shell stylesheet so the
         immediate route skeleton is styled on EVERY portal and every page,
         including cross-portal SPA transitions. */
      if (!document.querySelector('link[href*="skeleton-system.css"]')) {
        const _skLink = document.createElement("link");
        _skLink.rel = "stylesheet";
        _skLink.setAttribute("data-ngis-shell", "");
        _skLink.href = _root + "assets/css/skeleton-system.css?v=1.0";
        document.head.appendChild(_skLink);
      }
      if (!window.__NGIS_NAVBAR_INITIALIZED__ && !document.querySelector('script[src*="navbar.js"]')) {
        const _navbarScript = document.createElement("script");
        _navbarScript.src = _root + "assets/js/navbar.js?v=2.2";
        _navbarScript.defer = true;
        document.head.appendChild(_navbarScript);
      }
      if (!window.__NGIS_CHIP_NAV_INITIALIZED__ && !document.querySelector('script[src*="chip-nav.js"]')) {
        if (!document.querySelector('link[href*="bottom-nav.css"]')) {
          const dockCss = document.createElement("link");
          dockCss.rel = "stylesheet";
          dockCss.setAttribute("data-ngis-shell", "");
          dockCss.href = _root + "assets/css/bottom-nav.css?v=2.1";
          document.head.appendChild(dockCss);
        }
        const _chipScript = document.createElement("script");
        _chipScript.src = _root + "assets/js/chip-nav.js?v=2.1";
        _chipScript.defer = true;
        document.head.appendChild(_chipScript);
      }
      /* Teacher Portal Stitch redesign — kept as the LAST stylesheet in head
         so it wins the cascade over all runtime-injected shell sheets;
         scoped strictly to the Teacher Portal. */
      /* ── Tail-order coordinator (single observer, no ping-pong) ──
         Keeps the cascade-winning sheets as the LAST links in document.head,
         in fixed order: stitch-design.css (teacher only), flat-surfaces.css
         (global), then teacher-spacing.css (teacher-only shell & spacing).
         A single observer reacts only to FOREIGN link additions so the
         managed links never trigger each other into an infinite mutation loop. */
      const _tpStitch = (document.body.getAttribute("data-role") || "") === "teacher"
        || (document.body.getAttribute("data-portal") || "") === "teacher"
        || (window.location.pathname || "").indexOf("/pages/teacher/") !== -1
        || (window.location.search || "").indexOf("portal=teacher") !== -1;
      let _sdLink = null;
      let _tsLink = null;
      if (_tpStitch) {
        _sdLink = document.querySelector('link[href*="stitch-design.css"]');
        if (!_sdLink) {
          _sdLink = document.createElement("link");
          _sdLink.rel = "stylesheet";
          _sdLink.setAttribute("data-ngis-shell", "");
          _sdLink.href = _root + "assets/css/stitch-design.css?v=1.0";
        }
        _tsLink = document.querySelector('link[href*="teacher-spacing.css"]');
        if (!_tsLink) {
          _tsLink = document.createElement("link");
          _tsLink.rel = "stylesheet";
          _tsLink.setAttribute("data-ngis-shell", "");
          _tsLink.href = _root + "assets/css/teacher-spacing.css?v=1.0";
        }
      }
      let _flatLink = document.querySelector('link[href*="flat-surfaces.css"]');
      if (!_flatLink) {
        _flatLink = document.createElement("link");
        _flatLink.rel = "stylesheet";
        _flatLink.setAttribute("data-ngis-shell", "");
        _flatLink.href = _root + "assets/css/flat-surfaces.css?v=1.2";
      }
      /* Student Portal Stitch redesign — exact Stitch layout/geometry mapped
         to the app's own font & color tokens. Loaded before global-typography
         so the app's unified font system remains the final typography layer. */
      let _ssLink = document.querySelector('link[href*="student-stitch.css"]');
      if (!_ssLink) {
        _ssLink = document.createElement("link");
        _ssLink.rel = "stylesheet";
        _ssLink.setAttribute("data-ngis-shell", "");
        _ssLink.href = _root + "assets/css/student-stitch.css?v=5.4";
      }
      /* Student exact-reference DOM refinements (icon/header polish only). */
      if (!document.querySelector('script[src*="student-stitch-ref.js"]')) {
        const _refScript = document.createElement("script");
        _refScript.src = _root + "assets/js/student-stitch-ref.js?v=1.3";
        _refScript.setAttribute("data-ngis-shell", "");
        document.head.appendChild(_refScript);
      }
      /* Global typography is the final managed stylesheet so legacy font
         chains cannot override the unified font system. */
      let _gtLink = document.querySelector('link[href*="global-typography.css"]');
      if (!_gtLink) {
        _gtLink = document.createElement("link");
        _gtLink.rel = "stylesheet";
        _gtLink.setAttribute("data-ngis-shell", "");
        _gtLink.href = _root + "assets/css/global-typography.css?v=2.1";
      }
      /* Global filter-bar design standard is the LAST managed stylesheet so
         the white container + borderless #F1F5EE pill pattern wins globally. */
      let _fbLink = document.querySelector('link[href*="global-filter-bar.css"]');
      if (!_fbLink) {
        _fbLink = document.createElement("link");
        _fbLink.rel = "stylesheet";
        _fbLink.setAttribute("data-ngis-shell", "");
        _fbLink.href = _root + "assets/css/global-filter-bar.css?v=1.5";
      }
      /* Table row action hover labels (single floating tip, scoped to row actions). */
      let _ahlLink = document.querySelector('link[href*="action-hover-label.css"]');
      if (!_ahlLink) {
        _ahlLink = document.createElement("link");
        _ahlLink.rel = "stylesheet";
        _ahlLink.setAttribute("data-ngis-shell", "");
        _ahlLink.href = _root + "assets/css/action-hover-label.css?v=1.0";
      }
      /* Global empty-state design standard — LAST managed stylesheet so legacy
         oversized illustrations and hover-lift buttons are superseded. */
      let _esLink = document.querySelector('link[href*="global-empty-states.css"]');
      if (!_esLink) {
        _esLink = document.createElement("link");
        _esLink.rel = "stylesheet";
        _esLink.setAttribute("data-ngis-shell", "");
        _esLink.href = _root + "assets/css/global-empty-states.css?v=1.1";
      }
      /* Global layout / alignment / border system — managed tail after
         global-filter-bar.css (before action-hover-label & empty-state tail
         sheets) so the shared centered container, baseline alignment, tabular
         numerals, truncation and canonical radius scale win over filter-bar
         borders while preserving the documented tail-sheet invariants. */
      let _glLink = document.querySelector('link[href*="global-layout-system.css"]');
      if (!_glLink) {
        _glLink = document.createElement("link");
        _glLink.rel = "stylesheet";
        _glLink.setAttribute("data-ngis-shell", "");
        _glLink.href = _root + "assets/css/global-layout-system.css?v=2.0";
      }
      /* Global UI Master MVP+ — compact spacing / component sizing / sidebar
         width / topbar shrink standard. Wins the cascade after the layout
         system so every portal inherits the same rhythm. */
      let _ucLink = document.querySelector('link[href*="global-ui-compact.css"]');
      if (!_ucLink) {
        _ucLink = document.createElement("link");
        _ucLink.rel = "stylesheet";
        _ucLink.setAttribute("data-ngis-shell", "");
        _ucLink.href = _root + "assets/css/global-ui-compact.css?v=1.3";
      }
      /* Student portal pill toolbar + pill tab standard (single pill language
         for search fields, selects and tabs across all student pages). */
      let _spLink = document.querySelector('link[href*="student-pill-ui.css"]');
      if (!_spLink) {
        _spLink = document.createElement("link");
        _spLink.rel = "stylesheet";
        _spLink.setAttribute("data-ngis-shell", "");
        _spLink.href = _root + "assets/css/student-pill-ui.css?v=1.6";
      }
      const _orderTail = function () {
        if (_sdLink) { document.head.appendChild(_sdLink); }
        document.head.appendChild(_flatLink);
        if (_tsLink) { document.head.appendChild(_tsLink); }
        if (_ssLink) { document.head.appendChild(_ssLink); }
        document.head.appendChild(_gtLink);
        document.head.appendChild(_ahlLink);
        document.head.appendChild(_fbLink);
        document.head.appendChild(_glLink);
        document.head.appendChild(_ucLink);
        document.head.appendChild(_spLink);
        document.head.appendChild(_esLink);
      };
      const _isManaged = function (n) {
        return n === _sdLink || n === _flatLink || n === _tsLink || n === _ssLink
          || n === _gtLink || n === _fbLink || n === _ahlLink || n === _esLink
          || n === _glLink || n === _ucLink || n === _spLink;
      };
      _orderTail();
      if (!window.__NGIS_TAIL_ORDER__) {
        window.__NGIS_TAIL_ORDER__ = true;
        const _tailObserver = new MutationObserver(function (muts) {
          for (let i = 0; i < muts.length; i++) {
            const a = muts[i].addedNodes;
            for (let j = 0; j < a.length; j++) {
              if (a[j] && (a[j].tagName === "LINK" || a[j].tagName === "STYLE")
                  && !_isManaged(a[j]) && a[j].id !== "ngis-app-css") {
                _orderTail();
                break;
              }
            }
          }
        });
        window.__NGIS_TAIL_OBSERVER__ = _tailObserver;
        _tailObserver.observe(document.head, { childList: true });
        document.addEventListener("DOMContentLoaded", _orderTail, { once: true });
      } else {
        /* layout.js may run twice on some pages; hand the new links to the
           existing observer and re-order once. */
        if (window.__NGIS_TAIL_OBSERVER__) {
          window.__NGIS_TAIL_OBSERVER__.disconnect();
          window.__NGIS_TAIL_OBSERVER__.observe(document.head, { childList: true });
        }
        _orderTail();
      }
    }
  } catch (e) { /* graceful fallback */ }

  /* ── NGIS MOBILE SHELL — global PWA / safe-area / viewport bootstrap ──
     Permanent standard (AGENTS.md "Mobile Viewport & Safe-Area Standard").
     Idempotent: guarantees on EVERY page that loads layout.js —
       1. viewport meta includes viewport-fit=cover (notch edge-to-edge)
       2. mobile-shell.css is loaded (centralized safe-area architecture)
       3. PWA manifest + iOS apple-* metas + theme-color are present
       4. virtual keyboard state tracked (body.ngis-kb-open) so floating
          navigation and action footers never collide with the keyboard */
  try {
    if (!window.__NGIS_MOBILE_SHELL__) {
      window.__NGIS_MOBILE_SHELL__ = true;
      var _mRoot = (window.location.pathname || "").indexOf("/pages/") !== -1 ? "../../" : "";

      /* 1. viewport-fit=cover — upgrade the existing meta if needed. */
      var _vp = document.querySelector('meta[name="viewport"]');
      if (!_vp) {
        _vp = document.createElement("meta");
        _vp.name = "viewport";
        _vp.content = "width=device-width, initial-scale=1.0, viewport-fit=cover";
        document.head.appendChild(_vp);
      } else if (_vp.content.indexOf("viewport-fit=cover") === -1) {
        _vp.content = _vp.content.replace(/\s*\/?$/, "") + ", viewport-fit=cover";
      }

      /* 2. Centralized safe-area / overlay architecture. */
      if (!document.querySelector('link[href*="mobile-shell.css"]')) {
        var _shellLink = document.createElement("link");
        _shellLink.rel = "stylesheet";
        _shellLink.setAttribute("data-ngis-shell", "");
        _shellLink.href = _mRoot + "assets/css/mobile-shell.css?v=1.4";
        document.head.appendChild(_shellLink);
      }

      /* 2b. NGIS Bottom Sheet Adapter — shared responsive sheet styling + adapter. */
      if (!document.querySelector('link[href*="bottom-sheet-adapter.css"]')) {
        var _bsLink = document.createElement("link");
        _bsLink.rel = "stylesheet";
        _bsLink.setAttribute("data-ngis-shell", "");
        _bsLink.href = _mRoot + "assets/css/bottom-sheet-adapter.css?v=1.2";
        document.head.appendChild(_bsLink);
      }
      if (!window.NGIS_BOTTOM_SHEET && !document.querySelector('script[src*="bottom-sheet-adapter.js"]')) {
        var _bsScript = document.createElement("script");
        _bsScript.src = _mRoot + "assets/js/bottom-sheet-adapter.js?v=1.3";
        document.head.appendChild(_bsScript);
      }

      /* 3. PWA identity: manifest + iOS standalone metas + icons. */
      if (!document.querySelector('link[rel="manifest"]')) {
        var _manifest = document.createElement("link");
        _manifest.rel = "manifest";
        _manifest.href = _mRoot + "manifest.webmanifest";
        document.head.appendChild(_manifest);
      }
      if (!document.querySelector('link[rel="apple-touch-icon"]')) {
        var _ati = document.createElement("link");
        _ati.rel = "apple-touch-icon";
        _ati.href = _mRoot + "assets/icons/apple-touch-icon.png";
        document.head.appendChild(_ati);
      }
      if (!document.querySelector('meta[name="apple-mobile-web-app-capable"]')) {
        var _am = document.createElement("meta");
        _am.name = "apple-mobile-web-app-capable";
        _am.content = "yes";
        document.head.appendChild(_am);
        var _ami = document.createElement("meta");
        _ami.name = "mobile-web-app-capable";
        _ami.content = "yes";
        document.head.appendChild(_ami);
      }
      if (!document.querySelector('meta[name="apple-mobile-web-app-status-bar-style"]')) {
        var _asb = document.createElement("meta");
        _asb.name = "apple-mobile-web-app-status-bar-style";
        /* `default` = iOS renders the status bar itself: pure-white background,
           dark (black) system text/icons, OUTSIDE the web viewport. No page,
           hero, gradient or overlay can ever paint there. `black-translucent`
           was the root cause of the recurring grey-green bar + white icons. */
        _asb.content = "default";
        document.head.appendChild(_asb);
      }
      /* Centralized ownership: correct ANY page-level status-bar-style that
         is not `default` (e.g. legacy black-translucent / black). */
      document.querySelectorAll('meta[name="apple-mobile-web-app-status-bar-style"]').forEach(function (_m) {
        if (_m.content !== "default") _m.content = "default";
      });
      if (!document.querySelector('meta[name="apple-mobile-web-app-title"]')) {
        var _at = document.createElement("meta");
        _at.name = "apple-mobile-web-app-title";
        _at.content = "NGIS";
        document.head.appendChild(_at);
      }
      if (!document.querySelector('meta[name="theme-color"]')) {
        var _tc = document.createElement("meta");
        _tc.name = "theme-color";
        _tc.content = "#FFFFFF";
        document.head.appendChild(_tc);
      }
      /* One metadata owner, including SPA head changes and bfcache restores.
         iOS chooses system indicator styling; these are web hints, not native controls. */
      function normalizeViewport() {
        var approved = {"theme-color": "#FFFFFF", "apple-mobile-web-app-status-bar-style": "default", "viewport": "width=device-width, initial-scale=1.0, viewport-fit=cover"};
        Object.keys(approved).forEach(function (name) {
          var metas = Array.from(document.querySelectorAll('meta[name="' + name + '"]'));
          if (!metas.length) {
            var meta = document.createElement('meta'); meta.name = name;
            document.head.appendChild(meta); metas.push(meta);
          }
          metas.slice(1).forEach(function (duplicate) { duplicate.remove(); });
          var owner = metas[0];
          if (owner.content !== approved[name]) owner.content = approved[name];
          if (owner.hasAttribute('media')) owner.removeAttribute('media');
        });
      }
      window.NGIS_VIEWPORT = {normalize: normalizeViewport};
      normalizeViewport();
      new MutationObserver(normalizeViewport).observe(document.head, {
        subtree: true, childList: true, attributes: true, attributeFilter: ['content', 'name', 'media']
      });
      window.addEventListener('pageshow', normalizeViewport);

      /* Service worker: single centralized registration (v2 — network-first
         HTML so installed PWAs never run outdated markup; /api/ never cached
         so sessions and live data are untouched). */
      try {
        if ('serviceWorker' in navigator &&
            (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
          navigator.serviceWorker.register(_mRoot + "service-worker.js", {updateViaCache: "none"})
            .then(function (registration) {
              registration.update().catch(function () {});
              document.addEventListener('visibilitychange', function () {
                if (!document.hidden) registration.update().catch(function () {});
              });
            }).catch(function () {});
        }
      } catch (_swErr) { /* SW unsupported — app runs normally */ }

      /* 4. Virtual keyboard tracking (capability-based, not device-sniffing).
         `body.ngis-kb-open` lets CSS hide floating navigation and keep
         action footers reachable while the keyboard is up. */
      var _vv = window.visualViewport;
      if (_vv && !_vv.__ngisKbBound) {
        _vv.__ngisKbBound = true;
        var _kbSync = function () {
          var open = window.innerHeight - _vv.height > 120;
          document.body.classList.toggle("ngis-kb-open", open);
        };
        _vv.addEventListener("resize", _kbSync);
        _kbSync();
      }
    }
  } catch (e) { /* mobile shell falls back to page-level defaults */ }


  /* Remembers which sidebar link the user clicked so the sidebar stays anchored
     to that exact section after navigation (matters when one page is reachable
     from more than one nav group). */
  const CLICKED_NAV_KEY = "ngis-sidebar-active-id";



  /* ------------------------------------------------------------------

     Categorised navigation per role (desktop sidebar).

     Each role has ordered GROUPS; every group has a title + icon and a

     list of links. Dividers + section labels are rendered between groups.



     Student portal is DEPARTMENT-CENTRIC: the learning modules

     (Assignments, Report Cards, Exams, Timetable, Lessons) are

     intentionally NOT top-level items — they live inside each Department.

     Teacher & Admin keep their operator tools, grouped for clarity.

     ------------------------------------------------------------------ */

  const NAV = {

    admin: {

      brand: "Admin", meta: "Institutional Suite · 2025–26",

      groups: [

        { id:"overview", label:"Overview", icon:"dashboard", links:[

          { id:"dashboard", label:"Home", icon:"dashboard", href:"pages/admin/admin.html" },

        ]},

        { id:"users-grp", label:"USER & ACCESS MANAGEMENT", icon:"group", links:[

          {
            id: "users-directories-drop",
            label: "User Accounts",
            icon: "group",
            collapsible: true,
            children: [
              { id: "users-students", label: "Student Accounts", icon: "school", href: "pages/admin/admin-users-students.html" },
              { id: "users-teachers", label: "Teacher Accounts", icon: "teachers", href: "pages/admin/admin-users-teachers.html" },
              { id: "users-staff", label: "Staff Accounts", icon: "user", href: "pages/admin/admin-users-staff.html" },
              { id: "users-principals", label: "Principal Accounts", icon: "bank", href: "pages/admin/admin-users-principals.html" },
              { id: "users-admins", label: "Admin Accounts", icon: "shield", href: "pages/admin/admin-users-admins.html" },
            ]
          },

          { id: "roles-permissions", label: "Roles & Access Control", icon: "admin_panel_settings", href: "pages/admin/admin-roles-permissions.html" },

          {
            id: "teachers-mgmt-drop",
            label: "Teacher Management",
            icon: "co_present",
            collapsible: true,
            children: [
              { id: "teacher-profiles", label: "Teacher Profiles", icon: "teachers", href: "pages/admin/admin-teacher-profiles.html" },
              { id: "teacher-class-assignment", label: "Teacher Assignments", icon: "co_present", href: "pages/admin/admin-teacher-class-assignment.html" },
              { id: "verify-teacher", label: "Teacher Profile Updates", icon: "checkCircle", href: "pages/admin/admin-teacher-verify.html" },
            ]
          },

          {
            id: "student-mgmt-drop",
            label: "Student Management",
            icon: "school",
            collapsible: true,
            children: [
              { id: "student-profiles", label: "Student Information Management", icon: "school", href: "pages/admin/admin-students.html" },
              { id: "verify-student", label: "Student Profile Updates", icon: "checkCircle", href: "pages/admin/admin-student-verify.html" },
              { id: "student-assign", label: "Class Assignment", icon: "group_add", href: "pages/admin/admin-student-assign.html" },
            ]
          },

        ]},

        { id:"khmer-suite", label:"CURRICULUM", icon:"menu_book", links:[

          { id:"ks-subjects", label:"Curriculum Subjects", icon:"menu_book", href:"pages/admin/admin-subjects.html" }

        ]},

        { id:"academic", label:"ACADEMIC STRUCTURE", icon:"departments", links:[

          { id:"departments", label:"Academic Departments", icon:"departments",          href:"pages/admin/admin-departments.html" },

          { id:"campuses",    label:"Campuses",    icon:"location_city",      href:"pages/admin/admin-campuses.html" },

          { id:"classes",     label:"Classes",     icon:"school",             href:"pages/admin/admin-classes.html" },

          { id:"timetables",  label:"Timetable Monitoring",  icon:"timetable",          href:"pages/admin/admin-timetables.html" },

          { id:"calendar",    label:"Academic Calendar", icon:"calendar",      href:"pages/admin/admin-calendar.html" },

        ]},

        { id:"records", label:"INSTITUTIONAL RECORDS", icon:"folder_shared", links:[

          { id:"services", label:"Student Service Requests", icon:"grid", href:"pages/admin/admin-services.html" },

          { id:"lost-found", label:"Lost & Found", icon:"lostFound", href:"pages/admin/admin-lost-found.html" },

        ]},

        { id:"communication", label:"COMMUNICATION", icon:"megaphone", links:[

          { id:"dashboard-content", label:"Portal Content", icon:"dashboard_customize", href:"pages/admin/admin-dashboard-content.html" },

          { id:"announcements", label:"School Announcements", icon:"megaphone", href:"pages/shared/announcements.html?portal=admin" },

          { id:"news",          label:"News Management",             icon:"newspaper", href:"pages/admin/admin-news.html" },

        ]},

        { id:"system", label:"SYSTEM & SECURITY", icon:"admin_panel_settings", links:[

          {
            id: "system-mgmt-drop",
            label: "System",
            icon: "settings",
            collapsible: true,
            children: [
              { id: "school-information", label: "School Information", icon: "settings", href: "pages/admin/admin-school-information.html" },
              { id: "sys-schedule", label: "Daily Schedule", icon: "calendar", href: "pages/admin/admin-system-schedule.html" },
              { id: "sys-general-setting", label: "General Settings", icon: "tune", href: "pages/admin/admin-system-general-setting.html" },
            ]
          },

          {
            id: "sys-year-config-drop",
            label: "School Year Configuration",
            icon: "calendar_today",
            collapsible: true,
            children: [
              { id: "sys-school-year", label: "School Year", icon: "calendar", href: "pages/admin/admin-system-school-year.html" },
              { id: "sys-school-week", label: "School Week", icon: "calendarWeek", href: "pages/admin/admin-system-school-week.html" },
              { id: "sys-exam-config", label: "Exam Configuration", icon: "exams", href: "pages/admin/admin-system-exam-config.html" }
            ]
          },

          { id:"logs",     label:"Activity Logs",      icon:"history",  href:"pages/admin/admin-logs.html" },

          { id:"security", label:"Security Center", icon:"security", href:"pages/admin/admin-security.html" },

          { id:"settings", label:"System Settings", icon:"settings", href:"pages/admin/admin-settings.html" },

        ]},

      ],

    },

    teacher: {

      brand: "Teacher", meta: "Faculty Portal · 2025–26",

      groups: [

        { id:"main", label:"Main", icon:"dashboard", links:[

          { id:"dashboard",  label:"Home",                  icon:"home",           href:"pages/teacher/teacher.html", chevron:false },

        ]},

        { id:"academics", label:"ACADEMICS", icon:"school", links:[

          { id:"roster",     label:"Student Roster",             icon:"badge",          href:"pages/teacher/teacher-roster.html" },

          { id:"submissions", label:"Assignments & Submissions", icon:"documents",      href:"pages/teacher/teacher-submissions.html" },


          { id:"lessons",    label:"Learning Materials",         icon:"book",           href:"pages/teacher/teacher-lessons.html" },

          { id:"exams",      label:"Examinations & Notices",     icon:"exams",          href:"pages/teacher/teacher-exams.html" },

          { id:"calendar",   label:"Teaching Schedule",          icon:"calendar",       href:"pages/teacher/teacher-calendar.html" },

        ]},

        { id:"communication", label:"COMMUNICATION", icon:"megaphone", links:[

          /* Shared announcements page — one backend, one reader experience for
             every portal. The ?portal hint only selects the UI context; the
             authenticated session (and the backend) still own permissions. */
          { id:"announcements", label:"Announcements", icon:"megaphone", href:"pages/shared/announcements.html?portal=teacher" },

          { id:"incident-reports", label:"Incident Reports", icon:"shieldExclamation", href:"pages/teacher/teacher-incident-reports.html" },

        ]},

        { id:"account-grp", label:"ACCOUNT", icon:"user", links:[

          { id:"notifications", label:"Notifications",           icon:"bell",           href:"pages/teacher/teacher-notifications.html" },

          { id:"profile",       label:"My Profile",              icon:"user",           href:"pages/teacher/teacher-profile.html" },

        ]},

      ],

    },

    student: {

      brand: "Student", meta: "Student Portal · 2025–26",

      groups: [

        { id:"main", label:"Main", icon:"dashboard", links:[

          { id:"dashboard", label:"Home", icon:"dashboard", href:"pages/student/student.html" },

        ]},

        { id:"academics", label:"ACADEMICS", icon:"school", links:[

          { id:"calendar", label:"Academic Calendar", icon:"calendar", href:"pages/student/student-calendar.html" },

          { id:"timetable", label:"Class Timetable", icon:"timetable", href:"pages/student/student-timetable.html" },



          {
            id: "departments-drop",
            label: "Academic Departments",
            icon: "departments",
            collapsible: true,
            children: [
              { id: "departments", label: "All Departments", icon: "grid", href: "pages/shared/departments.html?portal=student" },
              { id: "dept-khmer", label: "Khmer Studies", icon: "translate", href: "pages/shared/department.html?id=khmer&portal=student" },
              { id: "dept-english", label: "English Language", icon: "menu_book", href: "pages/shared/department.html?id=english&portal=student" },
              { id: "dept-chinese", label: "Chinese Language", icon: "public", href: "pages/shared/department.html?id=chinese&portal=student" }
            ]
          },

        ]},

        { id:"campus-life", label:"CAMPUS LIFE", icon:"local_activity", links:[

          { id:"services",   label:"Student Services",       icon:"grid", href:"pages/student/student-services.html" },

          { id:"lost-found", label:"Lost & Found",       icon:"lostFound", href:"pages/student/student-lost-found.html" },

        ]},

        { id:"communication", label:"COMMUNICATION", icon:"megaphone", links:[

          /* Shared announcements page (see teacher note above): students read
             the same school-wide feed; publishing controls stay admin-only. */
          { id:"announcements", label:"Announcements", icon:"megaphone", href:"pages/shared/announcements.html?portal=student" },

        ]},

        { id:"account-grp", label:"ACCOUNT", icon:"user", links:[

          { id:"notifications", label:"Notifications", icon:"bell", href:"pages/student/student-notifications.html", badge:"5" },

          { id:"profile",       label:"My Profile",    icon:"user",        href:"pages/student/student-profile.html" },

          { id:"logout",        label:"Log out",       icon:"logout",        href:"index.html" },

        ]},

      ],

    },

        principal: {
      brand: "Principal", meta: "School Operations · 2025–26",
      groups: [
        { id: "overview", label: "Overview", icon: "dashboard", links: [
          { id: "dashboard", label: "Home", icon: "home", href: "pages/principal/principal.html" },
        ]},
        { id: "students", label: "Students", icon: "users", links: [
          { id: "student-profiles", label: "Student Records", icon: "user", href: "pages/principal/principal-student-profiles.html" },
          { id: "registration-approve", label: "Registration Approvals", icon: "personCheckFill", href: "pages/principal/principal-registration-approve.html" },
          { id: "classes", label: "Class Management", icon: "classes", href: "pages/principal/principal-classes.html" },
        ]},
        { id: "teacher-workflow", label: "Teachers", icon: "teachers", links: [
          { id: "teacher-profiles", label: "Teacher Profiles", icon: "teachers", href: "pages/principal/principal-teacher-profiles.html" },
          { id: "teacher-assignments", label: "Teacher Assignments", icon: "swapHorizontal", href: "pages/principal/principal-teacher-class-assignment.html" },
          { id: "timetable-builder", label: "Timetable Builder", icon: "timetable", href: "pages/principal/principal-timetable-builder.html" },
        ]},
        { id: "academic-workflow", label: "Academic Workflow", icon: "school", links: [
          { id: "academic-workspace", label: "Academic Workspace", icon: "dashboard", href: "pages/principal/principal-academic-workspace.html" },
          { id: "adjustment-requests", label: "Adjustment Requests", icon: "documents", href: "pages/principal/principal-requests.html" },
          { id: "departments", label: "Academic Departments", icon: "departments", href: "pages/principal/principal-departments.html" },
          { id: "academic-calendar", label: "Academic Calendar", icon: "calendar", href: "pages/principal/principal-calendar.html" },
          { id: "exams", label: "Exams & Results", icon: "exams", href: "pages/principal/principal-exams.html" },
          { id: "reports", label: "Report Approval", icon: "report", href: "pages/principal/principal-reports.html" },
        ]},
        { id: "school-operations", label: "School Operations", icon: "grid", links: [
          { id: "announcements", label: "School Announcements", icon: "megaphone", href: "pages/shared/announcements.html?portal=principal" },
          { id: "incident-reports", label: "Incident Reports", icon: "shieldExclamation", href: "pages/principal/principal-incident-reports.html" },
          { id: "service-requests", label: "Student Services", icon: "grid", href: "pages/principal/principal-services.html" },
          { id: "school-information", label: "School Information", icon: "bank", href: "pages/principal/principal-school-information.html" },
          { id: "lost-found", label: "Lost & Found", icon: "lostFound", href: "pages/principal/principal-lost-found.html" },
          { id: "activity", label: "Change History", icon: "clock", href: "pages/principal/principal-activity.html" },
        ]},
        { id: "account", label: "Account", icon: "user", links: [
          { id: "profile", label: "Settings & Profile", icon: "settings", href: "pages/principal/principal-profile.html" },
        ]},
      ],
    },

    superadmin: {
      brand: "Super Admin", meta: "Root System Suite · 2025–26",
      groups: [
        { id: "sa-overview-grp", label: "Overview", icon: "dashboard", links: [
          { id: "sa-dashboard", label: "System Overview", icon: "dashboard", href: "pages/admin/admin.html", locked: true }
        ]},
        { id: "sa-cms-grp", label: "CONTENT & NAVIGATION", icon: "tune", links: [
          { id: "sa-sidebar-mgr", label: "Global Sidebar Manager", icon: "menu_open", href: "pages/admin/admin-dashboard-content.html" },
          { id: "sa-hero-banners", label: "Hero & Banners", icon: "view_carousel", href: "pages/admin/admin-dashboard-content.html#tabHero" }
        ]},
        { id: "sa-users-grp", label: "IDENTITY & ACCESS", icon: "manage_accounts", links: [
          { id: "sa-users-reg", label: "Central Registry", icon: "dashboard", href: "pages/admin/admin-users-students.html" },
          { id: "sa-directories-drop", label: "User Directories", icon: "group", collapsible: true, children: [
            { id: "sa-students", label: "Student Accounts", icon: "school", href: "pages/admin/admin-users-students.html" },
            { id: "sa-teachers", label: "Teacher Accounts", icon: "teachers", href: "pages/admin/admin-users-teachers.html" },
            { id: "sa-staff", label: "Staff Accounts", icon: "user", href: "pages/admin/admin-users-staff.html" },
            { id: "sa-principals", label: "Principal Accounts", icon: "bank", href: "pages/admin/admin-users-principals.html" },
            { id: "sa-admins", label: "Admin Accounts", icon: "shield", href: "pages/admin/admin-users-admins.html" }
          ]}
        ]},
        { id: "sa-academics-grp", label: "ACADEMIC ARCHITECTURE", icon: "school", links: [
          { id: "sa-teacher-assign", label: "Teacher Assignments", icon: "co_present", href: "pages/admin/admin-teacher-class-assignment.html" }
        ]},
        { id: "sa-comm-grp", label: "COMMUNICATION", icon: "megaphone", links: [
          { id: "announcements", label: "School Announcements", icon: "megaphone", href: "pages/shared/announcements.html?portal=superadmin" }
        ]},
        { id: "sa-infra-grp", label: "INSTITUTIONAL SUITE", icon: "business", links: [
          { id: "sa-campuses", label: "Campuses", icon: "location_city", href: "pages/admin/admin-campuses.html" },
          { id: "sa-departments", label: "Academic Departments", icon: "departments", href: "pages/admin/admin-departments.html" },
          { id: "sa-dictionary", label: "Data Dictionary", icon: "menu_book", href: "pages/admin/admin-data-dictionary.html" },
          { id: "sa-school-info", label: "School Information", icon: "account_balance", href: "pages/admin/admin-school-information.html" }
        ]},
        { id: "sa-sec-grp", label: "GOVERNANCE & SECURITY", icon: "security", links: [
          { id: "sa-audit-logs", label: "Activity Logs", icon: "history", href: "pages/admin/admin-logs.html" },
          { id: "sa-security", label: "Security Center", icon: "security", href: "pages/admin/admin-security.html" },
          { id: "sa-settings", label: "General Settings", icon: "settings", href: "pages/admin/admin-system-general-setting.html" }
        ]},
        { id: "account-grp", label: "ACCOUNT", icon: "user", links: [
          { id: "sa-profile", label: "System Settings", icon: "user", href: "pages/admin/admin-settings.html" },
        ]}
      ]
    },

    staff: {
      brand: "Staff", meta: "Campus Operations Hub · 2025–26",
      groups: [
        { id: "staff-overview-grp", label: "Overview", icon: "dashboard", links: [
          { id: "staff-services", label: "Service Requests", icon: "grid", href: "pages/admin/admin-services.html", locked: true }
        ]},
        { id: "staff-ops-grp", label: "CAMPUS OPERATIONS", icon: "business_center", links: [
          { id: "staff-lost-found", label: "Lost & Found", icon: "lostFound", href: "pages/principal/principal-lost-found.html" },
          { id: "staff-campuses", label: "Campuses", icon: "location_city", href: "pages/admin/admin-campuses.html" },
          { id: "staff-school-info", label: "School Information", icon: "account_balance", href: "pages/admin/admin-school-information.html" }
        ]},
        { id: "staff-comm-grp", label: "COMMUNICATION", icon: "megaphone", links: [
          { id: "staff-announcements", label: "Announcements", icon: "megaphone", href: "pages/shared/announcements.html?portal=staff" },
          { id: "staff-news", label: "School News", icon: "newspaper", href: "pages/shared/news.html?portal=staff" }
        ]},
        { id: "account-grp", label: "ACCOUNT", icon: "person", links: [
          { id: "staff-profile", label: "Settings", icon: "settings", href: "pages/admin/admin-settings.html" },
        ]}
      ]
    },
  };



  /* ── Published navigation override (Global Sidebar Manager) ──

     The built-in NAV above is the safe default. When the backend has a
     published navigation configuration for a portal (managed from
     admin-dashboard-content.html → Sidebar Manager), it takes precedence.

     The backend JSON store is the single source of truth; sessionStorage is
     only a render-fast cache so the sidebar paints without a flash. */

  let NAV_OVERRIDE = null;

  const NAV_CACHE_KEY = 'ngis-nav-published-v10';

  function sanitizeNavTree(data) {
    if (!data || typeof data !== 'object') return data;
    const cleanGroups = (groups) => {
      if (!Array.isArray(groups)) return groups;
      return groups.map(g => {
        if (!g || !Array.isArray(g.links)) return g;
        const links = g.links.filter(l => {
          if (!l) return false;
          if (l.id === 'sys-account-mgmt-drop' || l.label === 'Account Management') return false;
          return true;
        }).map(l => {
          if (l && Array.isArray(l.children)) {
            l.children = l.children.filter(c =>
              c &&
              c.id !== 'sys-account-mgmt-drop' &&
              c.label !== 'Account Management' &&
              c.id !== 'sys-employee-group' &&
              c.id !== 'sys-employee-accounts' &&
              c.id !== 'sys-student-accounts' &&
              c.id !== 'sys-parent-accounts'
            );
          }
          return l;
        });
        return Object.assign({}, g, { links });
      });
    };

    if (Array.isArray(data.groups)) {
      return Object.assign({}, data, { groups: cleanGroups(data.groups) });
    }
    const res = {};
    for (const k of Object.keys(data)) {
      const portal = data[k];
      if (portal && Array.isArray(portal.groups)) {
        res[k] = Object.assign({}, portal, { groups: cleanGroups(portal.groups) });
      } else {
        res[k] = portal;
      }
    }
    return res;
  }

  try {
    sessionStorage.removeItem('ngis-nav-published');
    sessionStorage.removeItem('ngis-published-nav-cache');
    sessionStorage.removeItem('ngis-nav-published-v5');
    const cached = sessionStorage.getItem(NAV_CACHE_KEY);
    if (cached) NAV_OVERRIDE = sanitizeNavTree(JSON.parse(cached));
  } catch (e) { /* ignore malformed cache */ }

  const navReadyPromise = fetch('/api/nav/published')
    .then((r) => (r && r.ok ? r.json() : null))
    .then((res) => {
      if (res && res.success && res.data && typeof res.data === 'object') {
        NAV_OVERRIDE = sanitizeNavTree(res.data);
        try { sessionStorage.setItem(NAV_CACHE_KEY, JSON.stringify(NAV_OVERRIDE)); } catch (e) {}
      }
    })
    .catch(() => { /* keep cache / built-in NAV */ });



  function resolveNav(portalRole) {
    const source = NAV_OVERRIDE || NAV;
    let targetRole = portalRole;
    if (targetRole === 'super_admin') targetRole = 'superadmin';
    const cfg = source[targetRole] || source[portalRole];

    // Guard against an empty/partial published config for this portal.
    if (cfg && Array.isArray(cfg.groups) && cfg.groups.length) return targetRole === 'teacher' ? teacherNavigation(cfg) : cfg;

    return NAV[portalRole] || NAV[targetRole] || NAV.admin || NAV.student;
  }

  function teacherNavigation(cfg) {
    // Published/cached navigation can predate the removal. Never resurrect it.
    function keep(items) {
      return (items || []).filter(item => {
        const file = String(item.href || '').split(/[?#]/)[0].replace(/\\/g, '/').split('/').pop();
        return !/^(teacher|student|admin|principal)-services\.html$/i.test(file) &&
          !['services', 'services-hub'].includes(item.id) &&
          !/^(teacher )?services hub$|^all services$/i.test(String(item.label || '').trim());
      }).map(item => item.children ? Object.assign({}, item, {children: keep(item.children)}) : item)
        .filter(item => !item.children || item.children.length || item.href);
    }
    return Object.assign({}, cfg, {groups: cfg.groups.map(group => Object.assign({}, group, {links: keep(group.links)})).filter(group => group.links.length)});
  }

  /* Department sub-pages keep "Departments" highlighted in the sidebar,

     since these modules now live inside each department. */

  const DEPT_CHILD = ["assignments","grades","exams","timetable","lessons","department"];



  /* Mobile bottom-nav: primary destinations per role */

  const BOTTOM = {

    admin: [

      { id:"dashboard",  label:"Home",       icon:"home",      href:"pages/admin/admin.html" },

      { id:"users",      label:"Users",       icon:"group",     href:"pages/admin/admin-users-students.html" },

      { id:"reports",    label:"Reports",     icon:"assessment",href:"pages/admin/admin-reports.html" },

      { id:"settings",   label:"Settings",    icon:"settings",  href:"pages/admin/admin-settings.html" },

    ],

    teacher: [

      { id: "home", label: "Home", icon: "home", href: "pages/teacher/teacher.html" },

      { id: "roster", label: "Roster", icon: "badge", href: "pages/teacher/teacher-roster.html" },

      { id: "submissions", label: "Work", icon: "documents", href: "pages/teacher/teacher-submissions.html" },


      { id: "profile", label: "Profile", icon: "person", href: "pages/teacher/teacher-profile.html" },

    ],

    student: [

      { id:"dashboard",    label:"Home",        icon:"home",           href:"pages/student/student.html" },



      { id:"departments",  label:"Department",  icon:"apartment",      href:"pages/shared/departments.html" },

      { id:"profile",      label:"Profile",     icon:"person",         href:"pages/student/student-profile.html" },

    ],

    principal: [
      { id:"home",       label:"Home",       icon:"home",           href:"pages/principal/principal.html" },
      { id:"students",   label:"Students",   icon:"users",          href:"pages/principal/principal-student-profiles.html" },
      { id:"teachers",   label:"Teachers",   icon:"teachers",       href:"pages/principal/principal-teacher-profiles.html" },
      { id:"reports",    label:"Reports",    icon:"report",         href:"pages/principal/principal-reports.html" },
      { id:"profile",    label:"Account",    icon:"user",           href:"pages/principal/principal-profile.html" },
    ],

    superadmin: [

      { id:"dashboard",  label:"Home",       icon:"home",           href:"pages/admin/admin.html" },

      { id:"users",      label:"Users",      icon:"group",          href:"pages/admin/admin-users-students.html" },

      { id:"reports",    label:"CMS",        icon:"tune",           href:"pages/admin/admin-dashboard-content.html" },

      { id:"settings",   label:"Settings",   icon:"settings",       href:"pages/admin/admin-settings.html" },

    ],

    staff: [

      { id:"services",   label:"Services",   icon:"grid_view",      href:"pages/admin/admin-services.html" },

      { id:"lost-found", label:"Lost&Found", icon:"inventory_2",    href:"pages/principal/principal-lost-found.html" },

      { id:"campuses",   label:"Campuses",   icon:"location_city",  href:"pages/admin/admin-campuses.html" },

      { id:"settings",   label:"Account",    icon:"settings",       href:"pages/admin/admin-settings.html" },

    ],

  };



  



  const DEFAULT_USER = {

    admin:      { name:"Sok Panha Heng",  role:"School Administrator",    initials:"SH" },

    superadmin: { name:"Sok Panha Heng",  role:"Super Administrator",     initials:"SH" },

    staff:      { name:"Chanthou Meas",   role:"Campus Operations Staff", initials:"CM" },

    teacher:    { name:"Dr. Sarah Jenkins", role:"Head of Senior Faculty", initials:"SJ" },

    student:    { name:"Nrinphouneta Hok", role:"Student",    initials:"NH" },

    principal:  { name:"Dr. Ly Bunheng",  role:"Campus Principal",        initials:"LB" },

  };



  const PORTAL_HOME = {

    admin: "pages/admin/admin.html",

    superadmin: "pages/admin/admin.html?portal=superadmin",

    staff: "pages/admin/admin-services.html?portal=staff",

    teacher: "pages/teacher/teacher.html",

    student: "pages/student/student.html",

    principal: "pages/principal/principal.html"

  };



  /* Resolve the portal from the authenticated session and scoped URL. */

  const VALID_PORTALS = ["admin", "superadmin", "principal", "teacher", "student", "staff"];

  const STAFF_ALLOWED_FILES = [
    "admin-services.html",
    "admin-calendar.html",
    "admin-lost-found.html",
    "principal-lost-found.html",
    "admin-campuses.html",
    "admin-school-information.html",
    "admin-settings.html"
  ];

  const PRINCIPAL_ADMIN_SHARED_FILES = [
    "admin-school-information.html",
    "admin-dashboard-content.html",
    "admin-timetables.html",
    "admin-calendar.html",
    "principal-calendar.html"
  ];

  function readStoredUser(key) {

    try { return JSON.parse(localStorage.getItem(key) || "null"); } catch (e) { return null; }

  }

  function normalizeRole(role) {

    if (!role) return "student";

    role = String(role).trim().toLowerCase();

    if (role === "super_admin" || role === "superadmin") return "superadmin";

    if (role === "editor") return "admin";

    return role;

  }

  function hasExplicitAuthSession() {

    if (window.NGISAuth && typeof window.NGISAuth.hasExplicitSession === "function") {

      return window.NGISAuth.hasExplicitSession();

    }

    try {

      if (localStorage.getItem("ngis_session_mode") === "passive") return false;

      const u = readStoredUser("ngis_user");

      return Boolean(u && u.role);

    } catch (e) { return false; }

  }

  function getSessionRole() {

    const authRole = window.NGISAuth && typeof window.NGISAuth.getRole === "function" ? window.NGISAuth.getRole() : null;

    const user = readStoredUser("ngis_user");

    return normalizeRole(authRole || (user && (user.portal || user.role)));

  }

  function canPortalServeCurrentPath(candidatePortal, pathSeg, curFile) {

    if (!VALID_PORTALS.includes(candidatePortal)) return false;

    if (!pathSeg || pathSeg === "shared") return true;

    if (candidatePortal === "staff") return STAFF_ALLOWED_FILES.includes(curFile);

    if (candidatePortal === "superadmin" || candidatePortal === "admin") {

      return pathSeg === "admin" || pathSeg === "principal";

    }

    if (candidatePortal === "principal") {

      return pathSeg === "principal" || PRINCIPAL_ADMIN_SHARED_FILES.includes(curFile);

    }

    return pathSeg === candidatePortal;

  }

  /* Sidebar System v2 — portal identity guard.
     A portal that owns a directory (/pages/admin, /pages/principal,
     /pages/teacher, /pages/student) always keeps its own sidebar. Only the two
     preview roles, which have no directory of their own, may render on top of
     another portal's page, and only where their published nav actually links:
       superadmin -> /pages/admin/*
       staff      -> /pages/admin/<STAFF_ALLOWED_FILES> + principal-lost-found.html
     Shared pages have no owner and keep the existing query/session resolution.
     Without this guard, ?portal=admin or a sticky preference could show the
     Admin sidebar (49 links) on a Principal Portal page. */
  function directoryOwnedRole(pathSeg) {

    if (!pathSeg || pathSeg === "shared" || pathSeg === "parent") return "";

    const r = normalizeRole(pathSeg);

    return ["admin", "principal", "teacher", "student"].includes(r) ? r : "";

  }

  function canOverrideDirectoryRole(candidate, pathSeg, curFile, dirRole) {

    if (!candidate || !VALID_PORTALS.includes(candidate)) return false;

    if (!dirRole) return true;

    if (candidate === dirRole) return true;

    if (candidate === "superadmin") return pathSeg === "admin";

    if (candidate === "staff") {
      return (pathSeg === "admin" && STAFF_ALLOWED_FILES.includes(curFile)) ||
        curFile === "principal-lost-found.html";
    }

    return false;

  }

  function resolvePortalRole(pageRole) {

    const path = (window.location.pathname || "").replace(/\\/g, "/").toLowerCase();

    const match = path.match(/\/pages\/(admin|teacher|student|parent|principal|shared)\//);

    const pathSeg = match ? match[1] : null;

    const curFile = (path.split("/").pop() || "").toLowerCase();

    const dirRole = directoryOwnedRole(pathSeg);

    const params = new URLSearchParams(window.location.search || "");

    const rawQuery = params.get("portal") || params.get("role") || "";

    const queryRole = rawQuery ? normalizeRole(rawQuery) : "";

    const explicitSession = hasExplicitAuthSession();

    const sessionRole = explicitSession ? getSessionRole() : null;

    let storedPortal = "";

    try { storedPortal = localStorage.getItem("ngis_active_portal") || ""; } catch (e) {}

    if (storedPortal) storedPortal = normalizeRole(storedPortal);

    // Priority 1: Explicit authenticated session locks role cleanly (admins/superadmins may still preview compatible portals via ?portal=)

    if (explicitSession && sessionRole && VALID_PORTALS.includes(sessionRole)) {

      if (queryRole && VALID_PORTALS.includes(queryRole) && canPortalServeCurrentPath(queryRole, pathSeg, curFile) &&
          canOverrideDirectoryRole(queryRole, pathSeg, curFile, dirRole)) {

        if (queryRole === sessionRole || sessionRole === "superadmin" || (sessionRole === "admin" && queryRole !== "student")) {

          try { localStorage.setItem("ngis_active_portal", queryRole); } catch (e) {}

          return queryRole;

        }

      }

      if (canPortalServeCurrentPath(sessionRole, pathSeg, curFile) &&
          canOverrideDirectoryRole(sessionRole, pathSeg, curFile, dirRole)) {

        try { localStorage.setItem("ngis_active_portal", sessionRole); } catch (e) {}

        return sessionRole;

      }

    }

    // Priority 2: Explicit ?portal= or ?role= query param when structurally valid for this page

    if (queryRole && canPortalServeCurrentPath(queryRole, pathSeg, curFile) &&
        canOverrideDirectoryRole(queryRole, pathSeg, curFile, dirRole)) {

      try { localStorage.setItem("ngis_active_portal", queryRole); } catch (e) {}

      return queryRole;

    }

    // Priority 3: Sticky multi-portal contexts (staff / superadmin) across permitted admin/principal/shared pages

    if ((storedPortal === "staff" || storedPortal === "superadmin") && canPortalServeCurrentPath(storedPortal, pathSeg, curFile) &&
        canOverrideDirectoryRole(storedPortal, pathSeg, curFile, dirRole)) {

      return storedPortal;

    }

    // Priority 4: Role directory path (/pages/admin/, /pages/teacher/, /pages/student/, /pages/principal/)

    if (pathSeg && pathSeg !== "shared") {

      const normalizedPathRole = normalizeRole(pathSeg);

      if (VALID_PORTALS.includes(normalizedPathRole)) {

        try { localStorage.setItem("ngis_active_portal", normalizedPathRole); } catch (e) {}

        return normalizedPathRole;

      }

    }

    // Priority 5: Explicit pageRole configured on window.PAGE (on shared/root pages)

    if (pageRole) {

      const normalizedPageRole = normalizeRole(pageRole);

      if (canPortalServeCurrentPath(normalizedPageRole, pathSeg, curFile)) {

        try { localStorage.setItem("ngis_active_portal", normalizedPageRole); } catch (e) {}

        return normalizedPageRole;

      }

    }

    // Priority 6: Stored portal preference or passive session fallback

    if (storedPortal && canPortalServeCurrentPath(storedPortal, pathSeg, curFile) &&
        canOverrideDirectoryRole(storedPortal, pathSeg, curFile, dirRole)) {

      return storedPortal;

    }

    const fallbackSession = getSessionRole();

    if (fallbackSession && canPortalServeCurrentPath(fallbackSession, pathSeg, curFile) &&
        canOverrideDirectoryRole(fallbackSession, pathSeg, curFile, dirRole)) {

      return fallbackSession;

    }

    return "student";

  }

  function buildPortalHref(rawHref, portalRole) {

    if (!rawHref) return "#";

    const s = String(rawHref);

    if (s.startsWith("#") || s.startsWith("http://") || s.startsWith("https://") || s.startsWith("mailto:") || s.startsWith("tel:")) {

      return s;

    }

    const clean = s.split("?")[0].split("#")[0];

    if (clean === "index.html" || clean === "") return `${_P}${s}`;

    const hashIdx = s.indexOf("#");

    const hashPart = hashIdx !== -1 ? s.slice(hashIdx) : "";

    const withoutHash = hashIdx !== -1 ? s.slice(0, hashIdx) : s;

    const qIdx = withoutHash.indexOf("?");

    const pathPart = qIdx !== -1 ? withoutHash.slice(0, qIdx) : withoutHash;

    const queryPart = qIdx !== -1 ? withoutHash.slice(qIdx + 1) : "";

    const params = new URLSearchParams(queryPart);

    if (portalRole && (pathPart.startsWith("pages/shared/") || portalRole === "staff" || portalRole === "superadmin")) {

      params.set("portal", portalRole);

    }

    const qOut = params.toString();

    return `${_P}${pathPart}${qOut ? "?" + qOut : ""}${hashPart}`;

  }



  /* Path prefix — resolves root-relative hrefs from any depth.

     Pages under pages/<role>/ are 2 levels deep → prefix = ../../

     Root-level pages (index.html, project-map.html) → prefix = ''       */

  let _P = '';



  function el(html) {

    const t = document.createElement("template");

    t.innerHTML = html.trim();

    return t.content.firstChild;

  }

  function esc(s){ return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }



  const store = {

    get(k){ try { return localStorage.getItem(k); } catch(e){ return null; } },

    set(k,v){ try { localStorage.setItem(k,v); } catch(e){} },

  };



  function applyTheme(mode) {

    document.documentElement.setAttribute("data-theme", "light");

    if (document.body) document.body.setAttribute("data-theme", "light");

    const btn = document.getElementById("themeToggle");

    if (btn) btn.remove();

  }



  function buildSidebar(cfg, active, user, portalRole) {

    const role = portalRole || resolvePortalRole(window.PAGE && window.PAGE.role);

    const homeHref = buildPortalHref(PORTAL_HOME[role] || "index.html", role);

    const currentUser = user || (window.PAGE && window.PAGE.user) || DEFAULT_USER[role] || DEFAULT_USER.teacher;



    function isMatchingNavId(itemId, targetId) {

      if (!itemId || !targetId) return false;

      if (itemId === targetId) return true;

      if ((targetId === "teachers" || targetId === "teacher-profiles") && (itemId === "teachers" || itemId === "teacher-profiles" || itemId === "teachers-mgmt-drop")) return true;

      if ((targetId === "students" || targetId === "student-profiles") && (itemId === "students" || itemId === "student-profiles" || itemId === "student-mgmt-drop")) return true;

      return false;

    }

    function linkHasId(item, id) {

      if (!item) return false;

      if (isMatchingNavId(item.id, id)) return true;

      if (Array.isArray(item.children)) {

        return item.children.some(c => linkHasId(c, id));

      }

      return false;

    }



    const curFile = (window.location.pathname || '').replace(/\\/g, '/').split('/').pop().toLowerCase();

    const curSearch = (window.location.search || '');

    const curParams = new URLSearchParams(curSearch);

    const curHash = (window.location.hash || '').toLowerCase();



    function hrefMatchScore(rawHref) {

      if (!rawHref) return -1;

      const s = String(rawHref);

      if (s.startsWith('#') || s.startsWith('http://') || s.startsWith('https://')) return -1;

      const hashIdx = s.indexOf('#');

      const hashPart = hashIdx !== -1 ? s.slice(hashIdx).toLowerCase() : '';

      const withoutHash = hashIdx !== -1 ? s.slice(0, hashIdx) : s;

      const qIdx = withoutHash.indexOf('?');

      const pathPart = qIdx !== -1 ? withoutHash.slice(0, qIdx) : withoutHash;

      const queryPart = qIdx !== -1 ? withoutHash.slice(qIdx + 1) : '';

      const file = pathPart.replace(/\\/g, '/').split('/').pop().toLowerCase();

      if (!file || file !== curFile) return -1;



      if (hashPart) {

        if (curHash !== hashPart) return -1;

      }



      const linkParams = new URLSearchParams(queryPart);

      let score = 1;

      for (const [k, v] of linkParams.entries()) {

        const lk = k.toLowerCase();

        if (lk === 'portal' || lk === 'role') continue;

        const actual = curParams.get(k);

        if (actual === null || actual.toLowerCase() !== String(v).toLowerCase()) {

          return -1;

        }

        score += 10;

      }

      if (hashPart && curHash === hashPart) score += 20;

      else if (!hashPart && !curHash) score += 2;

      return score;

    }



    function collectLeaves(items, out) {

      if (!Array.isArray(items)) return;

      for (const item of items) {

        if (!item || item.visible === false) continue;

        if (Array.isArray(item.children) && item.children.length > 0) {

          collectLeaves(item.children, out);

        } else if (item.href) {

          out.push({ id: item.id, href: item.href, score: hrefMatchScore(item.href) });

        }

      }

    }



    function resolveEffectiveActive(activeCandidate) {

      const leaves = [];

      for (const g of cfg.groups) {

        if (g.visible === false) continue;

        if (g.href) leaves.push({ id: g.id, href: g.href, score: hrefMatchScore(g.href) });

        collectLeaves(g.links, leaves);

      }

      const matchingLeaves = leaves.filter(l => l.score > 0).sort((a, b) => b.score - a.score);

      const bestScore = matchingLeaves.length ? matchingLeaves[0].score : 0;



      // 1. Honor clicked sidebar link when its target file/query/hash still matches the URL

      try {

        const rawClicked = sessionStorage.getItem(CLICKED_NAV_KEY);

        if (rawClicked) {

          let clickedId = rawClicked;

          let clickedPortal = '';

          if (rawClicked.startsWith('{')) {

            const parsed = JSON.parse(rawClicked);

            clickedId = parsed.id || '';

            clickedPortal = parsed.portal || '';

          }

          if (clickedId && (!clickedPortal || clickedPortal === role)) {

            const clickedLeaf = leaves.find(l => l.id === clickedId);

            if (clickedLeaf && clickedLeaf.score >= Math.max(1, bestScore)) {

              return clickedId;

            }

          }

        }

      } catch (e) {}



      /* 1b. A declared PAGE.active that resolves to the current file with the
         best available score must win. Several nav entries can point at the
         same .html file; without this guard the first one alphabetically
         steals the active state from the page's own declared id. */
      if (activeCandidate) {
        const declaredLeaf = leaves.find(l => isMatchingNavId(l.id, activeCandidate));
        if (declaredLeaf && declaredLeaf.score > 0 && declaredLeaf.score >= bestScore) {
          return declaredLeaf.id;
        }
      }



      // 2. Specific query or hash parameter match wins (e.g., ?view=verify, ?tab=homeroom, #tabHero)

      if (bestScore > 1 && matchingLeaves.length) {

        return matchingLeaves[0].id;

      }



      // 3. Declared PAGE.active only if it points to the current file OR the current file is an unlisted subpage (e.g., department detail)

      if (activeCandidate) {

        const declaredLeaf = leaves.find(l => isMatchingNavId(l.id, activeCandidate));

        if (declaredLeaf && declaredLeaf.score > 0) {

          return declaredLeaf.id;

        }

        if (matchingLeaves.length === 0 && cfg.groups.some(g => g.id === activeCandidate || (g.links && g.links.some(l => linkHasId(l, activeCandidate))))) {

          return activeCandidate;

        }

      }



      // 4. First matching leaf for the current file

      if (matchingLeaves.length) {

        return matchingLeaves[0].id;

      }



      return activeCandidate;

    }



    let effectiveActive = resolveEffectiveActive(active);



    function renderNavIcon(icon, className) {
      const isGroup = className && className.includes("group");
      const effectiveIcon = (icon && String(icon).trim() !== "") ? icon : (isGroup ? "dashboard" : "circle");
      const trimmed = String(effectiveIcon).trim();
      const iconSize = isGroup ? 16 : 20;
      if (trimmed.startsWith("<svg")) {
        return `<span class="nav-icon ${className} nav-icon-svg" aria-hidden="true">${trimmed}</span>`;
      }
      let slotName = trimmed;
      if (trimmed.startsWith("ph ") || trimmed.startsWith("ph-")) {
        slotName = trimmed.replace(/\bph-(bold|fill|light|thin|duotone)\b/g, "").replace(/\bph\b/g, "").trim().replace(/^ph-/, "");
      }
      const rendered = (window.NGIS && typeof window.NGIS.icon === "function") ? window.NGIS.icon(slotName, iconSize) : "";
      return `<span class="${className} nav-icon" data-ngis-icon="${esc(slotName)}" data-icon-size="${iconSize}" aria-hidden="true">${rendered}</span>`;
    }

    const groups = cfg.groups.map((g, gi) => {

      if (g.visible === false) return '';

      const links = g.links.map(l => {

        if (l.visible === false || l.id === 'logout') return '';

        if (l.children && l.children.length > 0) {

          const isSubActive = l.children.some(sub => linkHasId(sub, effectiveActive));

          const sublinks = l.children.map(sub => {
            if (sub.visible === false) return '';
            if (sub.children && sub.children.length > 0) {
              const isNestedActive = sub.children.some(n => linkHasId(n, effectiveActive));
              const nestedLinks = sub.children.map(n => {
                if (n.visible === false) return '';
                const isNActive = isMatchingNavId(n.id, effectiveActive);
                const nHref = buildPortalHref(n.href, role);
                return `<a class="nav-link nav-nested-link ${isNActive ? "active" : ""}" href="${nHref}" data-raw-href="${esc(n.href || '')}"${isNActive ? ' aria-current="page"' : ''} aria-label="${esc(n.subtitle || n.label)}" data-id="${n.id}">
                  <span class="nav-link-label">${esc(n.label)}</span>
                  ${n.badge ? `<span class="pill">${n.badge}</span>` : ""}
                </a>`;
              }).join("");

              return `
                <div class="nav-nested-group${sub.collapsible ? ' collapsible' : ''}${isNestedActive ? ' expanded' : ''}" data-nested-id="${sub.id}">
                  <button type="button" class="nav-nested-label" aria-expanded="${isNestedActive ? 'true' : 'false'}" aria-label="${esc(sub.label)}">
                    <span class="nav-link-label">${esc(sub.label)}</span>
                    <span class="ngl-nestedchevron" data-ngis-icon="chevronDown" data-icon-size="14" aria-hidden="true"></span>
                  </button>
                  <div class="nav-nested-links">
                    <div>${nestedLinks}</div>
                  </div>
                </div>`;
            }

            const isItemActive = isMatchingNavId(sub.id, effectiveActive);
            const chevronHtml = sub.hasChevron ? `<span class="ngl-subchevron-static" data-ngis-icon="chevronDown" data-icon-size="14" aria-hidden="true"></span>` : "";
            const subHref = buildPortalHref(sub.href, role);
            return `<a class="nav-link nav-sub-link ${isItemActive ? "active" : ""}" href="${subHref}" data-raw-href="${esc(sub.href || '')}"${isItemActive ? ' aria-current="page"' : ''} aria-label="${esc(sub.subtitle || sub.label)}" data-id="${sub.id}">
               ${renderNavIcon(sub.icon, "nav-link-icon")}
               <span class="nav-link-label">${esc(sub.label)}</span>
               ${sub.badge ? `<span class="pill">${sub.badge}</span>` : ""}
               ${chevronHtml}
             </a>`;
          }).join("");

          return `

            <div class="nav-subgroup${l.collapsible ? ' collapsible' : ''}${isSubActive ? ' expanded' : ''}" data-subgroup-id="${l.id}">

              <button type="button" class="nav-subgroup-label" aria-expanded="${isSubActive ? 'true' : 'false'}" aria-label="${esc(l.label)}">

                ${renderNavIcon(l.icon, "nav-link-icon")}

                <span class="nav-link-label">${esc(l.label)}</span>

                <span class="ngl-subchevron" data-ngis-icon="chevronDown" data-icon-size="14" aria-hidden="true"></span>

              </button>

              <div class="nav-subgroup-links">

                <div>${sublinks}</div>

              </div>

            </div>`;

        }

        const isTopActive = isMatchingNavId(l.id, effectiveActive);
        const topHref = buildPortalHref(l.href, role);
        return `<a class="nav-link ${l.icon ? '' : 'no-icon'} ${isTopActive ? "active" : ""}" href="${topHref}" data-raw-href="${esc(l.href || '')}"${isTopActive?' aria-current="page"':''} aria-label="${esc(l.subtitle || l.label)}" data-id="${l.id}">

           ${renderNavIcon(l.icon, "nav-link-icon")}

           <span class="nav-link-label">${esc(l.label)}</span>

           ${l.badge ? `<span class="pill">${l.badge}</span>` : ""}

         </a>`;

      }).join("");

      const groupActive = isMatchingNavId(g.id, effectiveActive) || g.links.some(l => linkHasId(l, effectiveActive));

      const labelInner = `

        ${renderNavIcon(g.icon, "nav-group-icon")}

        <span class="nav-group-label-text">${esc(g.label || "")}</span>

        <span class="nav-group-label-rule"></span>`;



      let label = "", linksHtml;

      if (g.collapsible) {

        label = `<button type="button" class="nav-group-label" aria-expanded="${groupActive ? "true" : "false"}" aria-label="${esc(g.label)}">${labelInner}</button>`;

        linksHtml = `<div class="nav-group-links"><div>${links}</div></div>`;

      } else if (g.href) {

        label = `<a class="nav-group-label nav-group-label-link${groupActive ? " active" : ""}" href="${buildPortalHref(g.href, role)}" data-raw-href="${esc(g.href)}" data-id="${esc(g.id || '')}">${labelInner}</a>`;

        linksHtml = links;

      } else if (g.label) {

        label = `<div class="nav-group-label">${labelInner}</div>`;

        linksHtml = links;

      } else {

        label = "";

        linksHtml = links;

      }

      return `

        <div class="nav-group${g.collapsible ? " collapsible" : ""}"${g.id ? ` data-group-id="${g.id}"` : ""}>

          ${label}

          ${linksHtml}

        </div>`;

    }).join("");



    const helpRaw = 'pages/shared/help-support.html';

    let isPreCollapsed = false;
    try {
      const v = typeof localStorage !== 'undefined' ? (localStorage.getItem('ngis-' + (role || 'user') + '-sidebar-collapsed') || localStorage.getItem('ngis-sidebar-collapsed')) : null;
      isPreCollapsed = (v === '1' || v === 'true') && (typeof window !== 'undefined' && window.innerWidth > 1024);
    } catch (e) {}
    if (isPreCollapsed && typeof document !== 'undefined') {
      document.body.classList.add('sidebar-collapsed');
    }

    return el(`

      <aside class="sidebar custom-scrollbar ${isPreCollapsed ? 'collapsed' : ''}" id="sidebar" role="navigation" aria-label="Main navigation" data-purpose="primary-sidebar" data-portal-role="${esc(role)}">

        <div class="side-brand">

          <a class="side-brand-info" href="${homeHref}" aria-label="New Gateway International School">

            <img class="side-brand-crest" src="${_P}assets/images/ngis-seal.svg" alt="NGIS Crest" onerror="this.onerror=null;this.src='${_P}pages/student/LOGO%20NGIS%20(2).png'">

            <div class="side-brand-titles">

              <span class="side-brand-name">NGIS</span>

              <span class="side-brand-school">New Gateway International School</span>

            </div>

          </a>

          <button class="sidebar-close-btn" id="sidebarCloseBtn" aria-label="Close navigation" type="button">

            <span data-ngis-icon="close" data-icon-size="18" aria-hidden="true"></span>

          </button>

        </div>

        <!-- Single global search lives in the topbar (#ngisGlobalNavbar); the
             sidebar filter block and the "K"-looking collapse chevron were
             duplicate shell chrome and are removed at their DOM source. -->

        <nav class="side-nav custom-scrollbar" aria-label="Main Navigation">

          ${groups}

        </nav>



        <footer class="side-foot">

          ${helpRaw ? `<a class="nav-link side-foot-help" href="${buildPortalHref(helpRaw, role)}">

            <span class="nav-link-icon nav-icon" data-ngis-icon="help" data-icon-size="20" aria-hidden="true"></span>

            <span class="nav-link-label">Help &amp; Support</span>

          </a>` : ''}

          <a class="nav-link nav-link-danger side-foot-signout" href="${_P}index.html" data-purpose="sign-out-button">

            <span class="nav-link-icon nav-icon" data-ngis-icon="logout" data-icon-size="20" aria-hidden="true"></span>

            <span class="nav-link-label">Log out</span>

          </a>

        </footer>

      </aside>`);

  }



  function buildTopbar(user) {

    return el(`

      <header class="topbar" role="banner">

        <button class="icon-btn menu-btn hamburger-btn mobile-hamburger-btn" id="menuBtn" data-action="toggle-sidebar" aria-label="Open menu" aria-controls="sidebar" aria-expanded="false">

          <span data-ngis-icon="menu" data-icon-size="22" aria-hidden="true"></span>

        </button>

        <div class="search" role="search">

          <span data-ngis-icon="search" data-icon-size="18" aria-hidden="true"></span>

          <input type="search" placeholder="Search students, classes, documents…" aria-label="Search"/>

          <kbd>⌘K</kbd>

        </div>

        <div class="top-right">

          <button class="lang-btn" id="langBtn" aria-label="Switch language">

            <span data-ngis-icon="globe" data-icon-size="18" aria-hidden="true"></span>

            <span>EN</span>

          </button>



          <a class="icon-btn" href="${_P}${PORTAL_HOME[document.body.dataset.role]||'index.html'}" aria-label="Notifications">

            <span data-ngis-icon="bell" data-icon-size="22" aria-hidden="true"></span>

            <span class="dot"></span>

          </a>

          <div class="top-divider"></div>

          <button class="user-chip" aria-label="Account menu">

            <span class="avatar-fallback">${esc(user.initials)}</span>

            <span><span class="nm">${esc(user.name)}</span><br><span class="rl" ${document.body.dataset.role === 'student' ? 'data-ngis-student-classes="self" data-main-compact' : ''}>${document.body.dataset.role === 'student' ? 'Main class not assigned' : esc(user.role)}</span></span>

            <span data-ngis-icon="chevronDown" data-icon-size="14" style="color:var(--faint)" aria-hidden="true"></span>

          </button>

        </div>

      </header>`);

  }



  const MOB_NAV_TABS = {

    student: [

      { id: "home", label: "Home", icon: "home", href: "pages/student/student.html" },

      { id: "grades", label: "Reports", icon: "documents", href: "pages/student/student-grades.html" },



      { id: "timetable", label: "Schedule", icon: "timetable", href: "pages/student/student-timetable.html" },

      { id: "profile", label: "Account", icon: "user", href: "pages/student/student-profile.html" },

    ],

    teacher: [

      { id: "home", label: "Home", icon: "home", href: "pages/teacher/teacher.html" },

      { id: "classes", label: "Classes", icon: "teachers", href: "pages/teacher/teacher-roster.html" },

      { id: "submissions", label: "Work", icon: "documents", href: "pages/teacher/teacher-submissions.html" },

      { id: "calendar", label: "Schedule", icon: "timetable", href: "pages/teacher/teacher-calendar.html" },

      { id: "profile", label: "Account", icon: "user", href: "pages/teacher/teacher-profile.html" },

    ],

    admin: [

      { id: "home", label: "Home", icon: "home", href: "pages/admin/admin.html" },

      { id: "users", label: "Users", icon: "users", href: "pages/admin/admin-users-students.html" },

      { id: "classes", label: "Classes", icon: "classes", href: "pages/admin/admin-classes.html" },

      { id: "grades", label: "Grades", icon: "grades", href: "pages/admin/admin-grades.html" },

      { id: "settings", label: "Settings", icon: "settings", href: "pages/admin/admin-settings.html" },

    ],

    superadmin: [

      { id: "home", label: "Home", icon: "home", href: "pages/admin/admin.html" },

      { id: "users", label: "Users", icon: "users", href: "pages/admin/admin-users-students.html" },

      { id: "reports", label: "CMS", icon: "settings", href: "pages/admin/admin-dashboard-content.html" },

      { id: "settings", label: "Settings", icon: "settings", href: "pages/admin/admin-settings.html" },

    ],

    staff: [

      { id: "services", label: "Services", icon: "grid", href: "pages/admin/admin-services.html" },

      { id: "lost-found", label: "Lost & Found", icon: "lostFound", href: "pages/principal/principal-lost-found.html" },

      { id: "campuses", label: "Campuses", icon: "building", href: "pages/admin/admin-campuses.html" },

      { id: "settings", label: "Account", icon: "settings", href: "pages/admin/admin-settings.html" },

    ],

    principal: [

      { id: "home", label: "Home", icon: "home", href: "pages/principal/principal.html" },

      { id: "classes", label: "Classes", icon: "classes", href: "pages/principal/principal-classes.html" },

      { id: "students", label: "Students", icon: "users", href: "pages/principal/principal-student-profiles.html" },

      { id: "reports", label: "Results", icon: "report", href: "pages/principal/principal-reports.html" },

      { id: "profile", label: "Account", icon: "user", href: "pages/principal/principal-profile.html" },

    ],

  };



  function getRoleActiveTab(role, active) {

    const path = (window.location.pathname || '').toLowerCase();

    const file = (path.split('/').pop() || '').toLowerCase();

    /* Detail pages inherit the tab of the module they belong to — they must
       never light up an unrelated tab (e.g. the account Profile tab) just
       because their filename contains "profile". AGENTS.md
       "Detail Page Navigation Inheritance". */
    const DETAIL_PARENT_TAB = {
      'teacher-student-profile.html': 'classes'
    };
    if (DETAIL_PARENT_TAB[file]) return DETAIL_PARENT_TAB[file];

    if (file === `${role}.html` || (active === 'dashboard' && file.indexOf(`${role}-`) === -1)) return 'home';

    

    if (file.indexOf('notification') !== -1 || file.indexOf('announcement') !== -1 || file.indexOf('log') !== -1 || active === 'notifications' || active === 'announcements' || active === 'alerts' || active === 'logs') return 'alerts';

    if (file === `${role}-profile.html` || file.indexOf('setting') !== -1 || active === 'profile' || active === 'settings' || active === 'preferences') {

      return (role === 'admin' || role === 'superadmin' || role === 'staff') ? 'settings' : 'profile';

    }

    if (role === 'teacher') {

      if (file === 'teacher.html' || active === 'dashboard') return 'home';

      if (file.indexOf('class') !== -1 || file.indexOf('roster') !== -1 || active === 'classes' || active === 'roster') return 'classes';

      if (file.indexOf('timetable') !== -1 || file.indexOf('calendar') !== -1 || active === 'calendar' || active === 'timetable') return 'calendar';

      if (file.indexOf('submission') !== -1 || file.indexOf('assignment') !== -1 || active === 'submissions' || active === 'assignments') return 'submissions';

      if (file.indexOf('gradebook') !== -1 || file.indexOf('grade') !== -1 || active === 'gradebook') return 'gradebook';

      if (file.indexOf('profile') !== -1 || active === 'profile') return 'profile';

      return 'home';

    }

    if (role === 'admin' || role === 'superadmin') {

      if (role === 'admin' && (file.indexOf('class') !== -1 || active === 'classes')) return 'classes';

      if (role === 'admin' && (file.indexOf('grade') !== -1 || active === 'grades')) return 'grades';

      if (file.indexOf('user') !== -1 || active === 'users' || active === 'admins' || active === 'teachers' || active === 'students' || active === 'parents') return 'users';

      if (file.indexOf('report') !== -1 || file.indexOf('dashboard-content') !== -1 || active === 'reports' || active === 'dashboard-content') return 'reports';

      if (file.indexOf('setting') !== -1 || active === 'settings') return 'settings';

    }

    if (role === 'staff') {

      if (file.indexOf('lost-found') !== -1 || active === 'lost-found' || active === 'staff-lost-found') return 'lost-found';

      if (file.indexOf('campus') !== -1 || active === 'campuses' || active === 'staff-campuses') return 'campuses';

      if (file.indexOf('setting') !== -1 || active === 'settings' || active === 'staff-profile') return 'settings';

      return 'services';

    }

    if (role === 'principal') {

      if (file === 'principal.html' || active === 'dashboard') return 'home';

      if (file.indexOf('class') !== -1 || active === 'classes') return 'classes';

      if (file.indexOf('student-profile') !== -1 || file.indexOf('registration') !== -1 ||
          active === 'students' || active === 'student-profiles' || active === 'registration-approve') return 'students';

      if (file.indexOf('report') !== -1 || file.indexOf('exam') !== -1 ||
          active === 'reports' || active === 'exams') return 'reports';

      if (file === 'principal-profile.html' || active === 'profile') return 'profile';

      return 'home';

    }

    if (role === 'student') {

      if (file === 'student.html' || active === 'dashboard' || active === 'home') return 'home';

      if (file.indexOf('grade') !== -1 || file.indexOf('report') !== -1 || active === 'grades' || active === 'reports') return 'grades';

      if (file.indexOf('notebook') !== -1 || active === 'notebook') return 'notebook';

      if (file.indexOf('calendar') !== -1 || file.indexOf('timetable') !== -1 || file.indexOf('exam') !== -1 || active === 'schedule' || active === 'timetable' || active === 'calendar') return 'timetable';

      if (file.indexOf('profile') !== -1 || active === 'profile') return 'profile';

      return 'home';

    }

    return 'home';

  }



  function buildBottomNav(role, active) {

    const tabs = MOB_NAV_TABS[role] || MOB_NAV_TABS.student;

    const curTab = getRoleActiveTab(role, active);

    const itemsHtml = tabs.map(tab => {

      const isActive = tab.id === curTab;



      const tabIcon = String(tab.icon || "circle").replace(/\bph-(bold|fill|light|thin|duotone)\b/g, "").replace(/\bph\b/g, "").trim().replace(/^ph-/, "");
      const tabSvg = (window.NGIS && typeof window.NGIS.icon === "function") ? window.NGIS.icon(tabIcon, 24) : "";

      if (tab.isMore) {

        return `

          <button type="button" class="mob-bn-item" data-tab="more" data-action="toggle-more-sheet" aria-label="More teacher pages">

            <span class="mob-bn-icon-row">

              <span class="mob-bn-icon-wrap">

                <span class="mob-bn-svg" data-ngis-icon="${esc(tabIcon)}" data-icon-size="24" aria-hidden="true">${tabSvg}</span>

              </span>

            </span>

            <span class="mob-bn-label">${esc(tab.label)}</span>

          </button>`;

      }

      return `

        <a href="${buildPortalHref(tab.href, role)}" class="mob-bn-item ${isActive ? 'is-active' : ''}" data-tab="${tab.id}" aria-label="${esc(tab.label)}"${isActive ? ' aria-current="page"' : ''}>

          <span class="mob-bn-icon-row">

            <span class="mob-bn-icon-wrap">

              <span class="mob-bn-svg" data-ngis-icon="${esc(tabIcon)}" data-icon-size="24" aria-hidden="true">${tabSvg}</span>

              ${tab.hasDot ? `<span class="mob-bn-dot"></span>` : ''}

            </span>

          </span>

          <span class="mob-bn-label">${esc(tab.label)}</span>

        </a>`;

    }).join("");



    return el(`

      <nav class="mob-bottomnav" id="mobBottomNav" role="navigation" aria-label="Mobile Navigation" data-purpose="bottom-navigation-bar">

        <div class="mob-bn-glow" aria-hidden="true"></div>

        <div class="mob-bn-shell">

          <div class="mob-bn-track">

            <div class="mob-bn-slider" id="mobBnSlider" aria-hidden="true"></div>

            <div class="mob-bn-inner">

              ${itemsHtml}

            </div>

          </div>

        </div>

      </nav>

    `);

  }



  function initBottomNav(navEl) {

    if (!navEl) return;



    // Student Floating Pill Dock

    if (navEl.classList.contains("mob-bottomnav") || navEl.id === "mobBottomNav") {

      const slider = navEl.querySelector("#mobBnSlider");

      const inner = navEl.querySelector(".mob-bn-inner");

      const items = Array.from(navEl.querySelectorAll(".mob-bn-item"));

      if (!slider || !inner || !items.length) return;



      function updateMobSlider(animate = true) {

        const activeItem = navEl.querySelector(".mob-bn-item.is-active");

        if (!activeItem || window.innerWidth > 768) {

          slider.style.opacity = "0";

          return;

        }

        const innerRect = inner.getBoundingClientRect();

        const itemRect = activeItem.getBoundingClientRect();

        if (itemRect.width === 0) return;

        const left = itemRect.left - innerRect.left;

        const width = itemRect.width;



        if (!animate) {

          slider.style.transition = "none";

        } else {

          slider.style.transition = "transform 0.45s cubic-bezier(0.34, 1.45, 0.64, 1), width 0.38s cubic-bezier(0.34, 1.45, 0.64, 1), opacity 0.25s ease";

        }

        slider.style.width = Math.round(width) + "px";

        slider.style.transform = "translateX(" + Math.round(left) + "px)";

        slider.style.opacity = "1";

        if (!animate) {

          void slider.offsetWidth;

          slider.style.transition = "";

        }

      }



      window.__updateBottomNavSlider = updateMobSlider;



      function schedule() {

        requestAnimationFrame(() => updateMobSlider(false));

      }



      schedule();

      setTimeout(() => updateMobSlider(false), 30);

      setTimeout(() => updateMobSlider(true), 160);

      setTimeout(() => updateMobSlider(true), 400);



      window.addEventListener("load", schedule, { passive: true });

      window.addEventListener("resize", schedule, { passive: true });

      window.addEventListener("orientationchange", () => setTimeout(schedule, 80), { passive: true });



      items.forEach(item => {

        item.addEventListener("click", function () {

          items.forEach(it => {

            it.classList.remove("is-active");

            it.removeAttribute("aria-current");

          });

          item.classList.add("is-active");

          item.setAttribute("aria-current", "page");

          updateMobSlider(true);

        });

      });

      return;

    }



    // Default Melt/Liquid Dock (Admin, Teacher)

    const slider = navEl.querySelector("#bnMeltSlider");

    const inner = navEl.querySelector(".bottomnav-inner");

    const items = Array.from(navEl.querySelectorAll(".bn-item"));

    if (!slider || !inner || !items.length) return;



    function updateSlider(animate = true) {

      const activeItem = navEl.querySelector(".bn-item.active");

      if (!activeItem || window.innerWidth > 768) {

        slider.style.opacity = "0";

        return;

      }



      const innerRect = inner.getBoundingClientRect();

      const itemRect = activeItem.getBoundingClientRect();

      const left = itemRect.left - innerRect.left;

      const width = itemRect.width;



      if (!animate) {

        slider.style.transition = "none";

      } else {

        slider.style.transition = "transform 0.45s cubic-bezier(0.34, 1.45, 0.64, 1), width 0.38s cubic-bezier(0.34, 1.45, 0.64, 1), opacity 0.25s ease";

      }

      slider.style.width = Math.round(width) + "px";

      slider.style.transform = "translateX(" + Math.round(left) + "px)";

      slider.style.opacity = "1";

    }



    window.__updateBottomNavSlider = updateSlider;



    setTimeout(() => updateSlider(false), 30);

    setTimeout(() => updateSlider(true), 160);

    setTimeout(() => updateSlider(true), 400);



    window.addEventListener("resize", () => updateSlider(false), { passive: true });

    window.addEventListener("orientationchange", () => setTimeout(() => updateSlider(false), 80), { passive: true });



    items.forEach(item => {

      item.addEventListener("click", function() {

        items.forEach(it => {

          it.classList.remove("active");

          it.removeAttribute("aria-current");

        });

        item.classList.add("active");

        item.setAttribute("aria-current", "page");

        updateSlider(true);



        const bubble = item.querySelector(".bn-icon-bubble");

        if (bubble) {

          bubble.classList.remove("bn-pop");

          void bubble.offsetWidth;

          bubble.classList.add("bn-pop");

        }

      });

    });

  }



  function buildBreadcrumb(cfg, role, active) {

    return null; // Breadcrumb removed per user request

  }



  function mount() {

    const PAGE = window.PAGE || { role:"student", active:"dashboard" };

    _P = (window.location.pathname || '').indexOf('/pages/') !== -1 ? '../../' : '';

    const portalRole = resolvePortalRole(PAGE.role);

    PAGE.role = portalRole;

    window.PAGE = PAGE;

    const cfg  = resolveNav(portalRole);

    const user = PAGE.user || DEFAULT_USER[portalRole] || DEFAULT_USER.student;



    // Department-centric portals: keep "Departments" lit on its sub-pages.

    let active = PAGE.active;

    /* Legacy/renamed page ids mapped onto their current nav entry so the
       sidebar still highlights correctly after navigation. Ids that don't
       exist in the current portal's nav are harmless no-ops. */
    const ALIAS_MAP = {
      "ks-wizard": "teacher-assignments",
      "teacher-class-assignment": "teacher-assignments",
      "ks-builder": "timetable-builder",
      "dict-school": portalRole === "principal" ? "data-dictionary" : "sa-dictionary",
      "dict-students": portalRole === "principal" ? "data-dictionary" : "sa-dictionary",
      "dict-teachers": portalRole === "principal" ? "data-dictionary" : "sa-dictionary",
      "dict-timetable": portalRole === "principal" ? "data-dictionary" : "sa-dictionary",
      "dict-additional": portalRole === "principal" ? "data-dictionary" : "sa-dictionary",
      "principal-school-information": "school-information",
      "registration-approve": "registration-approve",
      "academic-workspace": "academic-workspace",
      "calendar": "academic-calendar",
      "services": "service-requests",
      "gradebook": "assessment",
    };

    if (ALIAS_MAP[active]) active = ALIAS_MAP[active];

    if (portalRole === "student" && DEPT_CHILD.includes(active)) {

      active = "departments";

    }



    document.body.setAttribute("data-role", portalRole);

    document.body.setAttribute("data-portal", portalRole);



    const main = document.querySelector(".main");

    if (!main) return;   // standalone pages (landing) have no app shell



    const shell = el(`<div class="shell"></div>`);

    main.parentNode.insertBefore(shell, main);



    const sidebar = buildSidebar(cfg, active, user, portalRole);

    const scrim   = el(`<div class="scrim" id="scrim"></div>`);

    /* Sidebar is position:fixed — mount it on <body> so the mobile drawer stays

       reachable on pages that hide their desktop view (e.g. student dashboard). */

    document.body.appendChild(sidebar);

    shell.appendChild(main);

    document.body.appendChild(scrim);

    /* Tells the master sidebar CSS layer (app.css) that the engine owns the

       drawer; without it the static fallback keeps #sidebar visible. */

    document.body.classList.add("ngis-layout-ready");



    /* ── Persistent multi-level sidebar expansion helpers ── */

    function readOpenIds(storageKey) {

      try {

        const raw = store.get(storageKey);

        if (!raw) return [];

        if (raw.startsWith('[')) {

          const arr = JSON.parse(raw);

          return Array.isArray(arr) ? arr.filter(Boolean) : [];

        }

        return [raw];

      } catch (e) { return []; }

    }

    function saveOpenIds(storageKey, elements, attrName) {

      const ids = elements.filter(node => node.classList.contains('expanded')).map(node => node.getAttribute(attrName)).filter(Boolean);

      try { store.set(storageKey, JSON.stringify(ids)); } catch (e) {}

    }

    const OPEN_GROUPS_KEY = `ngis-${portalRole}-open-groups`;

    const OPEN_SUBGROUPS_KEY = `ngis-${portalRole}-open-subgroups`;

    const OPEN_NESTED_KEY = `ngis-${portalRole}-open-nested`;



    /* ── Sidebar collapsible groups ── */

    const collapsibleGroups = Array.from(sidebar.querySelectorAll('.nav-group.collapsible'));

    const setGroupExpanded = (groupEl, expanded) => {

      groupEl.classList.toggle('expanded', expanded);

      const btn = groupEl.querySelector('.nav-group-label');

      if (btn && btn.tagName === 'BUTTON') btn.setAttribute('aria-expanded', String(expanded));

    };

    if (collapsibleGroups.length) {

      const savedGroups = readOpenIds(OPEN_GROUPS_KEY);

      const legacySingle = store.get(`ngis-${portalRole}-open-group`);

      if (legacySingle && !savedGroups.includes(legacySingle)) savedGroups.push(legacySingle);

      const hasSavedGroups = store.get(OPEN_GROUPS_KEY) !== null;



      collapsibleGroups.forEach(g => {

        const gid = g.dataset.groupId || '';

        const hasActive = Boolean(g.querySelector('.nav-link.active'));

        // Dropdowns collapsed by default on load, only active page's group open
        const shouldOpen = hasActive;

        setGroupExpanded(g, shouldOpen);

      });

      saveOpenIds(OPEN_GROUPS_KEY, collapsibleGroups, 'data-group-id');



      collapsibleGroups.forEach(g => {

        const btn = g.querySelector('.nav-group-label');

        if (!btn || btn.tagName !== 'BUTTON') return;

        btn.addEventListener('click', () => {

          if (sidebar.classList.contains('collapsed')) {

            setSidebarCollapsed(false);

            setGroupExpanded(g, true);

            saveOpenIds(OPEN_GROUPS_KEY, collapsibleGroups, 'data-group-id');

            return;

          }

          const willOpen = !g.classList.contains('expanded');

          setGroupExpanded(g, willOpen);

          saveOpenIds(OPEN_GROUPS_KEY, collapsibleGroups, 'data-group-id');

          if (willOpen) {

            setTimeout(() => {

              const activeElInGroup = g.querySelector('.nav-link.active');

              if (activeElInGroup) {

                scrollActiveItemIntoView(true);

              } else if (sideNav) {

                const groupRect = g.getBoundingClientRect();

                const navRect = sideNav.getBoundingClientRect();

                if (groupRect.bottom > navRect.bottom - 20) {

                  const needed = (groupRect.bottom - navRect.bottom) + 30;

                  const maxScroll = Math.max(0, sideNav.scrollHeight - sideNav.clientHeight);

                  const target = Math.min(maxScroll, sideNav.scrollTop + needed);

                  sideNav.scrollTo({ top: target, behavior: 'smooth' });

                }

              }

            }, 220);

          }

        });

      });

    }



    /* ── Sidebar sub-accordion (1st-level collapsible sub-groups) ── */

    const collapsibleSubgroups = Array.from(sidebar.querySelectorAll('.nav-subgroup.collapsible'));

    const setSubgroupExpanded = (sg, expanded) => {

      sg.classList.toggle('expanded', expanded);

      const btn = sg.querySelector('.nav-subgroup-label');

      if (btn) btn.setAttribute('aria-expanded', String(expanded));

    };

    if (collapsibleSubgroups.length) {

      const savedSubs = readOpenIds(OPEN_SUBGROUPS_KEY);

      collapsibleSubgroups.forEach(sg => {

        const sgId = sg.dataset.subgroupId || '';

        const hasActiveSub = Boolean(sg.querySelector('.nav-link.active'));

        // Dropdowns collapsed by default on load, only active page's immediate group open
        const shouldOpen = hasActiveSub;

        setSubgroupExpanded(sg, shouldOpen);

      });

      saveOpenIds(OPEN_SUBGROUPS_KEY, collapsibleSubgroups, 'data-subgroup-id');



      collapsibleSubgroups.forEach(sg => {

        const btn = sg.querySelector('.nav-subgroup-label');

        if (!btn) return;

        btn.addEventListener('click', (e) => {

          e.preventDefault();

          e.stopPropagation();

          if (sidebar.classList.contains('collapsed')) {

            setSidebarCollapsed(false);

            setSubgroupExpanded(sg, true);

            saveOpenIds(OPEN_SUBGROUPS_KEY, collapsibleSubgroups, 'data-subgroup-id');

            return;

          }

          const willOpen = !sg.classList.contains('expanded');

          setSubgroupExpanded(sg, willOpen);

          saveOpenIds(OPEN_SUBGROUPS_KEY, collapsibleSubgroups, 'data-subgroup-id');

        });

      });

    }



    /* ── Sidebar 2nd-level nested sub-accordion (e.g. Data Dictionary / Academic Result) ── */

    const collapsibleNested = Array.from(sidebar.querySelectorAll('.nav-nested-group.collapsible'));

    const setNestedExpanded = (ng, expanded) => {

      ng.classList.toggle('expanded', expanded);

      const btn = ng.querySelector('.nav-nested-label');

      if (btn) btn.setAttribute('aria-expanded', String(expanded));

    };

    if (collapsibleNested.length) {

      const savedNested = readOpenIds(OPEN_NESTED_KEY);

      collapsibleNested.forEach(ng => {

        const ngId = ng.dataset.nestedId || '';

        const hasActiveNested = Boolean(ng.querySelector('.nav-link.active'));

        const shouldOpen = hasActiveNested;

        setNestedExpanded(ng, shouldOpen);

        if (shouldOpen) {

          const parentSub = ng.closest('.nav-subgroup.collapsible');

          if (parentSub) setSubgroupExpanded(parentSub, true);

        }

      });

      saveOpenIds(OPEN_NESTED_KEY, collapsibleNested, 'data-nested-id');

      if (collapsibleSubgroups.length) saveOpenIds(OPEN_SUBGROUPS_KEY, collapsibleSubgroups, 'data-subgroup-id');



      collapsibleNested.forEach(ng => {

        const btn = ng.querySelector('.nav-nested-label');

        if (!btn) return;

        btn.addEventListener('click', (e) => {

          e.preventDefault();

          e.stopPropagation();

          const willOpen = !ng.classList.contains('expanded');

          setNestedExpanded(ng, willOpen);

          saveOpenIds(OPEN_NESTED_KEY, collapsibleNested, 'data-nested-id');

        });

      });

    }



    /* ── Sidebar Scroll Position Preservation & Targeted Auto-Scroll ── */

    const sideNav = sidebar.querySelector('.side-nav') || sidebar;

    const SCROLL_KEY = `ngis-${portalRole}-sidebar-scroll`;

    const GLOBAL_SCROLL_KEY = 'ngis-sidebar-scroll';

    const NAV_FLAG_KEY = 'ngis-sidebar-clicked-nav';



    const scrollActiveItemIntoView = (forceEnsure = false) => {

      if (!sideNav) return;

      const activeEl = sidebar.querySelector('.nav-link.active') || sidebar.querySelector('.nav-group-label-link.active');

      if (!activeEl) return;



      const sideNavRect = sideNav.getBoundingClientRect();

      const activeRect = activeEl.getBoundingClientRect();

      if (sideNavRect.height === 0 || activeRect.height === 0) return;



      const activeTop = (activeRect.top - sideNavRect.top) + sideNav.scrollTop;

      const activeBottom = activeTop + activeRect.height;

      const clientH = sideNav.clientHeight;

      const scrollH = sideNav.scrollHeight;

      const maxScroll = Math.max(0, scrollH - clientH);

      if (maxScroll <= 0) return;



      const pad = 28;

      const isTopCut = activeTop < sideNav.scrollTop + pad;

      const isBottomCut = activeBottom > sideNav.scrollTop + clientH - pad;



      if (forceEnsure || isTopCut || isBottomCut) {

        const group = activeEl.closest('.nav-group');

        const groupLabel = group ? group.querySelector('.nav-group-label') : null;

        let groupTop = activeTop;

        if (groupLabel) {

          const glRect = groupLabel.getBoundingClientRect();

          groupTop = (glRect.top - sideNavRect.top) + sideNav.scrollTop;

        }



        const spanFromGroup = activeBottom - groupTop;

        let target;

        if (spanFromGroup + pad * 2 <= clientH) {

          // Both group header and active item fit comfortably in view

          target = groupTop - 12;

        } else {

          // Center the active element in the sidebar viewport

          target = activeTop - (clientH / 2) + (activeRect.height / 2);

        }



        target = Math.min(Math.max(0, Math.round(target)), maxScroll);

        sideNav.scrollTop = target;

        try {

          sessionStorage.setItem(SCROLL_KEY, String(target));

          sessionStorage.setItem(GLOBAL_SCROLL_KEY, String(target));

        } catch (e) {}

      }

    };



    const restoreSidebarScroll = () => {

      if (!sideNav) return;

      let wasNavigating = false;

      try {

        wasNavigating = sessionStorage.getItem(NAV_FLAG_KEY) === '1';

        if (wasNavigating) sessionStorage.removeItem(NAV_FLAG_KEY);

      } catch (e) {}



      const saved = sessionStorage.getItem(SCROLL_KEY) || sessionStorage.getItem(GLOBAL_SCROLL_KEY);

      if (saved !== null && !isNaN(Number(saved))) {

        const parsed = Number(saved);

        const maxScroll = Math.max(0, sideNav.scrollHeight - sideNav.clientHeight);

        sideNav.scrollTop = Math.min(Math.max(0, parsed), maxScroll);

      }



      scrollActiveItemIntoView(wasNavigating);

    };



    // Restore immediately and queue on subsequent animation frames / timer ticks

    restoreSidebarScroll();

    requestAnimationFrame(() => restoreSidebarScroll());

    setTimeout(restoreSidebarScroll, 50);

    setTimeout(restoreSidebarScroll, 160);

    setTimeout(restoreSidebarScroll, 260);



    window.addEventListener("load", () => setTimeout(restoreSidebarScroll, 80), { passive: true });

    window.addEventListener("pageshow", () => setTimeout(restoreSidebarScroll, 50), { passive: true });



    // Track scroll events on sideNav

    let sideNavScrollRaf = null;

    sideNav.addEventListener("scroll", () => {

      if (sideNavScrollRaf) cancelAnimationFrame(sideNavScrollRaf);

      sideNavScrollRaf = requestAnimationFrame(() => {

        try {

          sessionStorage.setItem(SCROLL_KEY, String(sideNav.scrollTop));

          sessionStorage.setItem(GLOBAL_SCROLL_KEY, String(sideNav.scrollTop));

        } catch (e) {}

      });

    }, { passive: true });



  /* ═══════════════════════════════════════════════════════════
     Global Logout Confirmation & Modal Helpers
     ═══════════════════════════════════════════════════════════ */
  function closeModalElement(modal) {
    if (!modal) return;
    if (modal.id === "mobileNewRequestModal" && typeof window.closeNewRequestModal === "function") {
      window.closeNewRequestModal();
      return;
    }
    if (modal.id === "requestDetailsModal" && typeof window.closeRequestDetailsModal === "function") {
      window.closeRequestDetailsModal();
      return;
    }
    if (modal.id === "reportModal" && typeof window.closeReportModal === "function") {
      window.closeReportModal(false);
      return;
    }
    if (modal.id === "detailModal" && typeof window.closeDetailModal === "function") {
      window.closeDetailModal();
      return;
    }
    if (modal.id === "claimModal" && typeof window.closeClaimModal === "function") {
      window.closeClaimModal();
      return;
    }
    if (modal.id === "foundModal" && typeof window.closeFoundModal === "function") {
      window.closeFoundModal();
      return;
    }
    if (modal.id === "matchesModal" && typeof window.closeMatchesModal === "function") {
      window.closeMatchesModal();
      return;
    }
    if (modal.id === "handoverModal" && typeof window.closeHandoverModal === "function") {
      window.closeHandoverModal();
      return;
    }
    try {
      if (window.NGIS_MODAL && typeof window.NGIS_MODAL.close === "function" && modal.classList.contains("ngis-modal-backdrop-root")) {
        window.NGIS_MODAL.close(modal, true);
      }
    } catch (_) {}
    modal.classList.remove("show", "open", "active", "flex");
    modal.classList.add("hidden");
    if (modal.style && modal.style.display && modal.style.display !== "none") {
      modal.style.display = "none";
    }
    setTimeout(() => {
      const remainingOpen = document.querySelector(".modal-overlay.show, .modal-overlay.open, .lf-modal-overlay.show, .lf-modal-overlay.open, .ngis-modal-active");
      if (!remainingOpen) {
        document.body.classList.remove("overflow-hidden", "modal-open", "ngis-modal-open");
        document.documentElement.classList.remove("overflow-hidden", "modal-open", "ngis-modal-open");
        document.body.style.overflow = "";
        document.body.style.paddingRight = "";
      }
    }, 50);
  }
  window.NGIS_closeModal = closeModalElement;

  function showLogoutConfirmationModal(destUrl) {
    if (window.NGIS_UX && typeof window.NGIS_UX.logout === "function") {
      window.NGIS_UX.logout({ destUrl: destUrl });
      return;
    }

    let existing = document.getElementById("ngisLogoutModal");
    if (existing) {
      existing.remove();
    }

    const modalHtml = `
      <div id="ngisLogoutModal" class="ngis-dialog-backdrop is-visible" role="dialog" aria-modal="true" aria-labelledby="ngisLogoutTitle" style="z-index: 100000;">
        <div class="fixed inset-0 cursor-pointer" data-close-modal="true"></div>
        <div class="ngis-dialog-card ngis-dialog-card--destructive z-10" style="opacity: 1; transform: scale(1);">
          <div class="ngis-dialog-header">
            <div class="ngis-dialog-title-group">
              <div class="ngis-dialog-icon-badge is-danger">
                <span class="material-symbols-outlined text-xl" aria-hidden="true">logout</span>
              </div>
              <div class="min-w-0 flex-1">
                <h2 id="ngisLogoutTitle" class="ngis-dialog-title">Log out of NGIS?</h2>
                <span class="ngis-dialog-badge is-recoverable">Session closes safely</span>
              </div>
            </div>
            <button type="button" class="ngis-dialog-close-btn" aria-label="Close dialog" data-close-modal="true">
              &times;
            </button>
          </div>
          <div class="ngis-dialog-body">
            <p class="ngis-dialog-desc">You will need to sign in again to access your account.</p>
            <div class="ngis-dialog-consequence">
              <div class="ngis-dialog-consequence-title">What happens next:</div>
              <div class="ngis-dialog-consequence-body">Your session on this device will be ended. Unsaved drafts were saved to your browser cache.</div>
            </div>
          </div>
          <div class="ngis-dialog-footer">
            <button type="button" id="ngisLogoutCancelBtn" class="ngis-btn ngis-btn-ghost ngis-dialog-cancel-btn">
              Stay Signed In
            </button>
            <button type="button" id="ngisLogoutConfirmBtn" class="ngis-btn ngis-btn-danger ngis-dialog-confirm-btn">
              Log Out
            </button>
          </div>
        </div>
      </div>
    `;

    document.body.insertAdjacentHTML("beforeend", modalHtml);
    const modalEl = document.getElementById("ngisLogoutModal");
    document.body.classList.add("modal-open");

    const cancelBtn = document.getElementById("ngisLogoutCancelBtn");
    const confirmBtn = document.getElementById("ngisLogoutConfirmBtn");

    const dismiss = () => {
      modalEl.remove();
      document.body.classList.remove("modal-open");
      document.body.style.overflow = "";
    };

    if (cancelBtn) cancelBtn.addEventListener("click", dismiss);
    const backdropClose = modalEl.querySelectorAll("[data-close-modal='true']");
    backdropClose.forEach(b => b.addEventListener("click", dismiss));

    if (confirmBtn) {
      confirmBtn.addEventListener("click", () => {
        try {
          if (window.NGISAuth && typeof window.NGISAuth.clearSession === "function") {
            window.NGISAuth.clearSession();
          } else {
            localStorage.removeItem("ngis_token");
            sessionStorage.removeItem("ngis_global_search_recent");
            localStorage.removeItem("ngis_user");
            localStorage.removeItem("ngis_active_portal");
            localStorage.removeItem("ngis_session_mode");
          }
          sessionStorage.removeItem(CLICKED_NAV_KEY);
        } catch (err) {}
        window.location.href = destUrl || "../../index.html";
      });
    }
  }
  window.NGIS_showLogoutModal = showLogoutConfirmationModal;

  function showOperationSuccessModal(options) {
    options = options || {};
    const message = options.message || options.title || "Changes saved successfully.";
    if (window.NGIS_UX && typeof window.NGIS_UX.success === "function") {
      window.NGIS_UX.success(message, options);
      return { dismiss: function () {} };
    }

    let existing = document.getElementById("ngisOperationSuccessModal");
    if (existing) existing.remove();

    const title = options.title || "Changes Saved";
    const duration = typeof options.duration === "number" ? options.duration : 2800;

    const modalHtml = `
      <div id="ngisOperationSuccessModal" role="dialog" aria-modal="true" class="fixed inset-0 z-[10001] flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs transition-opacity" style="z-index: 10001;">
        <div class="fixed inset-0 cursor-pointer" data-close-op-modal="true"></div>
        <div class="relative w-full max-w-sm bg-white dark:bg-slate-900 rounded-2xl shadow-xl border border-slate-200 dark:border-slate-800 p-6 text-center transform transition-all animate-scale-in">
          <div class="w-14 h-14 text-[#0F5132] dark:text-emerald-400 mx-auto flex items-center justify-center mb-3">
            <svg class="w-7 h-7 stroke-current" fill="none" viewBox="0 0 24 24" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
          </div>
          <h3 class="text-sm font-medium text-slate-900 dark:text-slate-100 mb-1">${title}</h3>
          <p class="text-xs text-slate-500 dark:text-slate-400 leading-relaxed mb-4">${message}</p>
          <button type="button" class="w-full py-2 px-4 rounded-xl bg-[#0F5132]  text-white text-xs font-normal transition cursor-pointer" data-close-op-modal="true">
            Dismiss
          </button>
        </div>
      </div>
    `;

    document.body.insertAdjacentHTML("beforeend", modalHtml);
    const modalEl = document.getElementById("ngisOperationSuccessModal");

    let timer = null;
    const dismiss = () => {
      if (timer) clearTimeout(timer);
      if (modalEl && modalEl.parentNode) modalEl.remove();
      if (typeof options.onDismiss === "function") options.onDismiss();
    };

    if (modalEl) {
      modalEl.querySelectorAll("[data-close-op-modal='true']").forEach(btn => btn.addEventListener("click", dismiss));
      if (duration > 0) {
        timer = setTimeout(dismiss, duration);
      }
    }

    return { dismiss };
  }
  window.NGIS_showOperationSuccess = showOperationSuccessModal;
  window.showSuccessFeedback = showOperationSuccessModal;

  // Global Escape key handler for open modals
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (document.getElementById("ngisUniversalDialogBackdrop")) {
        // Universal dialog handles its own Escape dismissal; do not close underlying page modals
        return;
      }
      const logoutM = document.getElementById("ngisLogoutModal");
      if (logoutM) {
        logoutM.remove();
        document.body.classList.remove("modal-open");
        document.body.style.overflow = "";
        return;
      }
      const visibleModal = document.querySelector(
        ".modal-overlay.show, .modal-overlay.open, .lf-modal-overlay.show, .lf-modal-overlay.open, " +
        ".fixed.inset-0:not(.hidden):not([style*='display: none']):not([style*='display:none'])"
      );
      if (visibleModal) {
        if (visibleModal.id === "mobileNewRequestModal" && typeof window.closeNewRequestModal === "function") {
          window.closeNewRequestModal();
          return;
        }
        closeModalElement(visibleModal);
      }
    }
  });

    // Click handler on sidebar links to capture scroll position, clicked item, and sign-out state

    sidebar.addEventListener("click", (e) => {

      const link = e.target.closest("a");

      if (!link) return;

      const isLogout = link.classList.contains("side-foot-signout") || 
                       (link.dataset && link.dataset.id === "logout") ||
                       (link.getAttribute("data-purpose") === "sign-out-button");

      if (isLogout) {
        e.preventDefault();
        e.stopPropagation();
        var targetHref = link.getAttribute("href") || (typeof _P !== "undefined" ? _P + "index.html" : "../../index.html");
        showLogoutConfirmationModal(targetHref);
        return;
      }

      try {

        sessionStorage.setItem(SCROLL_KEY, String(sideNav.scrollTop));

        sessionStorage.setItem(GLOBAL_SCROLL_KEY, String(sideNav.scrollTop));

        sessionStorage.setItem(NAV_FLAG_KEY, "1");

        if (link.dataset && link.dataset.id) {

          sessionStorage.setItem(CLICKED_NAV_KEY, JSON.stringify({ id: link.dataset.id, portal: portalRole }));

        }

      } catch (err) {}

    }, { capture: true });

    // Update active state when navigating to same-page hash targets (e.g. #tabHero)

    window.addEventListener("hashchange", () => {

      const curHashNow = (window.location.hash || "").toLowerCase();

      const curFileNow = (window.location.pathname || "").replace(/\\/g, "/").split("/").pop().toLowerCase();

      const linksNow = Array.from(sidebar.querySelectorAll("a.nav-link[data-id]"));

      let bestMatch = null;

      linksNow.forEach(a => {

        const raw = a.getAttribute("data-raw-href") || a.getAttribute("href") || "";

        const hIdx = raw.indexOf("#");

        const hPart = hIdx !== -1 ? raw.slice(hIdx).toLowerCase() : "";

        const clean = raw.split("#")[0].split("?")[0].split("/").pop().toLowerCase();

        if (clean === curFileNow && hPart && hPart === curHashNow) bestMatch = a;

      });

      if (!bestMatch && !curHashNow) {

        bestMatch = linksNow.find(a => {

          const raw = a.getAttribute("data-raw-href") || "";

          return !raw.includes("#") && raw.split("?")[0].split("/").pop().toLowerCase() === curFileNow;

        }) || null;

      }

      if (bestMatch) {

        linksNow.forEach(a => {

          const act = a === bestMatch;

          a.classList.toggle("active", act);

          if (act) a.setAttribute("aria-current", "page");

          else a.removeAttribute("aria-current");

        });

      }

    });



    window.addEventListener("beforeunload", () => {

      try {

        sessionStorage.setItem(SCROLL_KEY, String(sideNav.scrollTop));

        sessionStorage.setItem(GLOBAL_SCROLL_KEY, String(sideNav.scrollTop));

      } catch (e) {}

    });



    /* ── Sidebar collapse / expand (desktop) ──
       The single functional toggle is the topbar hamburger
       (#navSidebarCollapseBtn / [data-action="toggle-sidebar"]) plus the docked
       boundary expand button (#sidebarExpandBtn). The old in-brand collapse
       chevron (which read as a stray "K") is intentionally not re-created. */
    let collapseBtn = sidebar.querySelector('#sidebarCollapseBtn');

    // Docked Open/Collapse Toggle Button directly on sidebar boundary

    let expandBtn = sidebar.querySelector('#sidebarExpandBtn') || document.getElementById('sidebarExpandBtn');

    if (!expandBtn) {

      expandBtn = el(`

        <button class="sidebar-expand-btn" id="sidebarExpandBtn" aria-label="Open menu" data-action="toggle-sidebar" type="button">

          <svg class="side-expand-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">

            <polyline points="9 18 15 12 9 6"></polyline>

          </svg>

        </button>`);

      sidebar.appendChild(expandBtn);

    } else if (expandBtn && expandBtn.parentElement !== sidebar) {

      sidebar.appendChild(expandBtn);

    }



    const COLLAPSED_KEY = 'ngis-' + (portalRole || PAGE.role || 'user') + '-sidebar-collapsed';

    /* Keep every toggle control's aria-expanded honest with what the user sees:

       on <=1024px the drawer state rules, on desktop the rail expanded state. */

    function isDrawerMode() { return window.innerWidth <= 1024; }

    function syncToggleAria() {

      const visible = isDrawerMode() ? sidebar.classList.contains('open') : !sidebar.classList.contains('collapsed');

      document.querySelectorAll("#menuBtn, #navSidebarCollapseBtn, #htbHamburger, .htb-hamburger, .menu-btn, .hamburger-btn, [data-action='toggle-sidebar']").forEach(btn => {

        if (btn.id === 'sidebarCollapseBtn' || btn.id === 'sidebarExpandBtn') return;

        btn.setAttribute("aria-expanded", String(visible));
        btn.setAttribute("title", visible ? "Close navigation" : "Open navigation");
        btn.setAttribute("aria-label", visible ? "Close navigation" : "Open navigation");

      });

    }

    /* Single source of truth for the desktop rail state. Never toggles the

       mobile drawer — open/close of the drawer is owned by openNav/closeNav. */

    function setSidebarCollapsed(collapsed) {

      if (isDrawerMode()) collapsed = false;

      const brandLogo = sidebar.querySelector('.side-brand-crest') || sidebar.querySelector('.side-brand-logo-img');

      const activeMain = document.querySelector('.shell > .main, .shell > main') || main;
      if (collapsed) {

        sidebar.classList.add('collapsed');

        if (activeMain) activeMain.classList.add('sidebar-collapsed');

        document.body.classList.add('sidebar-collapsed');

        if (collapseBtn) {
          collapseBtn.removeAttribute('title');
          collapseBtn.setAttribute('aria-label', 'Expand navigation');
          collapseBtn.setAttribute('aria-expanded', 'false');
        }

        if (expandBtn) {
          expandBtn.removeAttribute('title');
          expandBtn.setAttribute('aria-label', 'Expand navigation');
        }

        if (brandLogo && brandLogo.classList.contains('side-brand-logo-img')) {

          if (!brandLogo.dataset.origSrc) brandLogo.dataset.origSrc = brandLogo.src;

          brandLogo.src = _P + 'assets/images/moeys-sis-logo.png';

        }

        store.set(COLLAPSED_KEY, '1');
        store.set('ngis-sidebar-collapsed', '1');
        try {
          localStorage.setItem('ngis-sidebar-collapsed', '1');
          localStorage.setItem(COLLAPSED_KEY, '1');
        } catch (e) {}

      } else {

        sidebar.classList.remove('collapsed');

        if (activeMain) activeMain.classList.remove('sidebar-collapsed');

        document.body.classList.remove('sidebar-collapsed');

        if (collapseBtn) {
          collapseBtn.removeAttribute('title');
          collapseBtn.setAttribute('aria-label', 'Collapse sidebar');
          collapseBtn.setAttribute('aria-expanded', 'true');
        }

        if (expandBtn) {
          expandBtn.removeAttribute('title');
          expandBtn.setAttribute('aria-label', 'Collapse sidebar');
        }

        if (brandLogo && brandLogo.classList.contains('side-brand-logo-img') && brandLogo.dataset.origSrc) {

          brandLogo.src = brandLogo.dataset.origSrc;

        }

        store.set(COLLAPSED_KEY, '0');
        store.set('ngis-sidebar-collapsed', '0');
        try {
          localStorage.setItem('ngis-sidebar-collapsed', '0');
          localStorage.setItem(COLLAPSED_KEY, '0');
        } catch (e) {}

        setTimeout(() => scrollActiveItemIntoView(false), 160);

      }

      syncToggleAria();
      window.dispatchEvent(new Event('resize'));

    }

    window.setSidebarCollapsed = setSidebarCollapsed;

    let savedCollapsed = store.get(COLLAPSED_KEY);
    if (savedCollapsed === null || savedCollapsed === undefined) {
      savedCollapsed = store.get('ngis-sidebar-collapsed');
    }
    try {
      if (!savedCollapsed) {
        const raw = localStorage.getItem('ngis-sidebar-collapsed') || localStorage.getItem(COLLAPSED_KEY);
        if (raw === '1' || raw === 'true') savedCollapsed = '1';
        else if (raw === '0' || raw === 'false') savedCollapsed = '0';
      }
    } catch (e) {}

    if ((savedCollapsed === '1' || savedCollapsed === 'true') && !isDrawerMode()) {

      setSidebarCollapsed(true);

    } else if (!isDrawerMode()) {

      setSidebarCollapsed(false);

    }



    const sideBrand = sidebar.querySelector('.side-brand');

    if (sideBrand) {

      sideBrand.addEventListener('click', (e) => {

        if (sidebar.classList.contains('collapsed')) {

          e.preventDefault();

          e.stopPropagation();

          setSidebarCollapsed(false);

        }

      });

    }



    if (collapseBtn) {

      collapseBtn.addEventListener('click', (e) => {

        e.stopPropagation();

        setSidebarCollapsed(!sidebar.classList.contains('collapsed'));

      });

    }

    if (expandBtn) {

      expandBtn.addEventListener('click', (e) => {

        e.stopPropagation();

        const isCurrentlyCollapsed = sidebar.classList.contains('collapsed');

        setSidebarCollapsed(!isCurrentlyCollapsed);

      });

    }

    const searchInput = sidebar.querySelector('#sidebarSearchInput');
    if (searchInput) {
      searchInput.addEventListener('input', () => {
        const q = searchInput.value.trim().toLowerCase();
        if (!q) {
          sidebar.querySelectorAll('.nav-group, .nav-subgroup, .nav-nested-group, .nav-link').forEach(elNode => {
            elNode.style.display = '';
          });
          const savedGroups = readOpenIds(OPEN_GROUPS_KEY);
          const savedSubs = readOpenIds(OPEN_SUBGROUPS_KEY);
          const savedNested = readOpenIds(OPEN_NESTED_KEY);
          collapsibleGroups.forEach(g => setGroupExpanded(g, Boolean(g.querySelector('.nav-link.active')) || savedGroups.includes(g.dataset.groupId || '')));
          collapsibleSubgroups.forEach(sg => setSubgroupExpanded(sg, Boolean(sg.querySelector('.nav-link.active')) || savedSubs.includes(sg.dataset.subgroupId || '')));
          collapsibleNested.forEach(ng => setNestedExpanded(ng, Boolean(ng.querySelector('.nav-link.active')) || savedNested.includes(ng.dataset.nestedId || '')));
          return;
        }
        sidebar.querySelectorAll('.nav-group').forEach(grp => {
          let groupVisibleCount = 0;
          grp.querySelectorAll('.nav-subgroup').forEach(sub => {
            const subTitle = (sub.querySelector('.nav-subgroup-label')?.textContent || '').toLowerCase();
            const subMatch = subTitle.indexOf(q) !== -1;
            let childMatches = 0;
            sub.querySelectorAll('.nav-nested-group').forEach(nested => {
              const nTitle = (nested.querySelector('.nav-nested-label')?.textContent || '').toLowerCase();
              const nTitleMatch = subMatch || nTitle.indexOf(q) !== -1;
              let nestedCount = 0;
              nested.querySelectorAll('.nav-nested-link').forEach(nl => {
                const nTxt = (nl.textContent || '').toLowerCase();
                const nShow = nTitleMatch || nTxt.indexOf(q) !== -1;
                nl.style.display = nShow ? '' : 'none';
                if (nShow) nestedCount++;
              });
              const showNested = nestedCount > 0;
              nested.style.display = showNested ? '' : 'none';
              if (showNested) {
                nested.classList.add('expanded');
                childMatches += nestedCount;
              }
            });
            sub.querySelectorAll(':scope > .nav-subgroup-links > div > .nav-sub-link').forEach(link => {
              const txt = (link.textContent || '').toLowerCase();
              const show = subMatch || txt.indexOf(q) !== -1;
              link.style.display = show ? '' : 'none';
              if (show) childMatches++;
            });
            const showSub = subMatch || childMatches > 0;
            sub.style.display = showSub ? '' : 'none';
            if (showSub) sub.classList.add('expanded');
            if (showSub) groupVisibleCount++;
          });
          grp.querySelectorAll(':scope > .nav-link, :scope > .nav-group-links > div > .nav-link').forEach(link => {
            const txt = (link.textContent || '').toLowerCase();
            const show = txt.indexOf(q) !== -1;
            link.style.display = show ? '' : 'none';
            if (show) groupVisibleCount++;
          });
          grp.style.display = groupVisibleCount > 0 ? '' : 'none';
          if (groupVisibleCount > 0 && grp.classList.contains('collapsible')) {
            setGroupExpanded(grp, true);
          }
        });
      });
    }

    /* Desktop view: keep collapse/expand controls available (>=1025px),
       and hide them in mobile/tablet drawer mode (<=1024px). */

    function syncRailLockUI() {

      const inDrawer = isDrawerMode();

      if (collapseBtn) {
        if (inDrawer) collapseBtn.style.setProperty('display', 'none', 'important');
        else collapseBtn.style.removeProperty('display');
      }

      if (expandBtn) {
        if (inDrawer) expandBtn.style.setProperty('display', 'none', 'important');
        else expandBtn.style.removeProperty('display');
      }

      if (inDrawer && sidebar.classList.contains('collapsed')) {
        sidebar.classList.remove('collapsed');
        const activeMain = document.querySelector('.shell > .main, .shell > main') || main;
        if (activeMain) activeMain.classList.remove('sidebar-collapsed');
        document.body.classList.remove('sidebar-collapsed');
      }

    }

    syncRailLockUI();

    window.addEventListener('resize', syncRailLockUI);



    // Modern Expanding-Chip Bottom Navigation initialization
    const legacyMobNav = document.getElementById("mobBottomNav");
    if (legacyMobNav) legacyMobNav.remove();
    const legacyNav = document.getElementById("bottomnav");
    if (legacyNav) legacyNav.remove();
    if (window.NGISChipNav && typeof window.NGISChipNav.init === "function") {
      window.NGISChipNav.init();
    }



    // Ensure Phosphor icons are available for mobile navigation across all portals

    if (!document.querySelector('script[src*="@phosphor-icons/web"]')) {

      const ph = document.createElement("script");

      ph.src = "https://unpkg.com/@phosphor-icons/web";

      ph.async = true;

      document.head.appendChild(ph);

    }



    // Auto-breadcrumb removed per user request

    // const page = document.querySelector(".page");

    // const crumb = buildBreadcrumb(cfg, PAGE.role, active);

    // if (page && crumb) page.insertBefore(crumb, page.firstChild);



    if (!document.querySelector(".toast-wrap")) {

      document.body.appendChild(el(`<div class="toast-wrap" id="toasts" role="region" aria-live="polite"></div>`));

    }



    /* Theme: enforce light mode */

    store.set("ngis-theme", "light");

    applyTheme("light");



    /* Language toggle */

    const langBtn = document.getElementById("langBtn");

    if (langBtn) {

      let lang = "EN";

      langBtn.addEventListener("click", () => {

        lang = lang === "EN" ? "KH" : "EN";

        langBtn.querySelector("span:last-child").textContent = lang;

        window.toast(lang === "KH" ? "ភាសាខ្មែរ​ត្រូវបានជ្រើស" : "English selected", "info");

      });

    }



    /* Mobile/tablet drawer with smooth bottomnav disappearance.

       The rail (desktop) state and the drawer state are kept in sync through

       setSidebarCollapsed so nothing desyncs when the viewport crosses 1024px. */

    const openNav = () => {

      if (!isDrawerMode()) return;

      if (sidebar.classList.contains("collapsed")) {

        // Expand the rail too, so desktop layout/storage stay truthful.
        setSidebarCollapsed(false);

      }

      sidebar.classList.add("open");

      scrim.classList.add("show");

      document.body.classList.add("sidebar-open");

      window.NGIS_SCROLL_LOCK.acquire('sidebar');

      const bNavEl = document.getElementById("mobBottomNav") || document.getElementById("bottomnav");

      if (bNavEl) bNavEl.classList.add("hidden-by-sidebar");

      syncToggleAria();

      setTimeout(() => scrollActiveItemIntoView(true), 160);

    };



    const closeNav = () => {

      sidebar.classList.remove("open");

      scrim.classList.remove("show");

      document.body.classList.remove("sidebar-open");

      window.NGIS_SCROLL_LOCK.release('sidebar');

      const bNavEl = document.getElementById("mobBottomNav") || document.getElementById("bottomnav");

      if (bNavEl) {

        bNavEl.classList.remove("hidden-by-sidebar");

        setTimeout(() => {

          if (typeof window.__updateBottomNavSlider === "function") {

            window.__updateBottomNavSlider(true);

          }

        }, 120);

      }

      // In drawer widths the rail class is inert; restore the persisted

      // desktop preference so widening the window lands back in the right state.

      if (isDrawerMode() && store.get(COLLAPSED_KEY) === '1') {

        sidebar.classList.add('collapsed');

      }

      syncToggleAria();

    };



    const toggleNav = () => {

      if (isDrawerMode()) {

        if (sidebar.classList.contains("open")) closeNav();

        else openNav();

      } else {

        if (sidebar.classList.contains("open")) closeNav();

        const isCollapsed = sidebar.classList.contains("collapsed");

        setSidebarCollapsed(!isCollapsed);

      }

      syncToggleAria();

    };



    // Crossing the drawer/desktop boundary must never leave stale states behind.

    const drawerMQ = window.matchMedia("(max-width: 1024px)");

    const onBreakpointCross = () => {

      window.NGIS_SCROLL_LOCK.release('sidebar');

      // Drop any drawer state first, then restore the desktop rail preference.

      sidebar.classList.remove("open");

      scrim.classList.remove("show");

      document.body.classList.remove("sidebar-open");

      const bNavEl = document.getElementById("mobBottomNav") || document.getElementById("bottomnav");

      if (bNavEl) bNavEl.classList.remove("hidden-by-sidebar");

      if (!isDrawerMode()) {

        setSidebarCollapsed(store.get(COLLAPSED_KEY) === '1');

      }

      syncRailLockUI();

      syncToggleAria();

    };

    if (typeof drawerMQ.addEventListener === "function") drawerMQ.addEventListener("change", onBreakpointCross);

    else if (typeof drawerMQ.addListener === "function") drawerMQ.addListener(onBreakpointCross);



    window.openSidebar = openNav;

    window.closeSidebar = closeNav;

    window.toggleSidebar = toggleNav;



    const wireButtons = () => {

      let existing = document.querySelector("#menuBtn, #htbHamburger, .htb-hamburger, .menu-btn, .hamburger-btn, [data-action='toggle-sidebar']");

      const target = document.querySelector(".htb-left, .hero-topbar, .topbar, .header, header, .lh-inner, .dir-header-inner");

      if (!existing && target) {

        const hb = el(`

          <button type="button" class="htb-hamburger hamburger-btn mobile-hamburger-btn icon-btn" id="htbHamburger" data-action="toggle-sidebar" aria-label="Open menu" aria-expanded="false">

            <i class="ph ph-list text-xl"></i>

            <span class="material-symbols-outlined" style="display:none">menu</span>

          </button>

        `);

        if (target.classList.contains("htb-left")) {

          target.insertBefore(hb, target.firstChild);

        } else {

          target.prepend(hb);

        }

        existing = hb;

      }

      document.querySelectorAll("#menuBtn, #htbHamburger, .htb-hamburger, .menu-btn, .hamburger-btn, [data-action='toggle-sidebar']").forEach(btn => {

        if (btn.id === 'sidebarCollapseBtn' || btn.id === 'sidebarExpandBtn' || btn.id === 'ngisMobileMenuBtn' || btn.closest('#ngisMobileHeader')) return;

        // Always ensure hamburger button is placed to the far left of its parent container

        if (btn.parentElement && btn.parentElement.firstElementChild !== btn) {

          btn.parentElement.insertBefore(btn, btn.parentElement.firstElementChild);

        }

        if (btn.id === 'sidebarCollapseBtn' || btn.id === 'sidebarExpandBtn') return;

        if (btn.dataset.sidebarBound) return;

        btn.dataset.sidebarBound = "true";

        btn.addEventListener("click", (e) => {

          if (e.__sidebarHandled) return;

          e.__sidebarHandled = true;

          e.preventDefault();

          e.stopPropagation();

          e.stopImmediatePropagation();

          toggleNav();

        });

      });

    };

    wireButtons();

    setTimeout(wireButtons, 150);



    // Attach to menuBtn and hamburger buttons reliably (delegated fallback)

    document.addEventListener("click", (e) => {

      const btn = e.target.closest("#menuBtn, #htbHamburger, .htb-hamburger, .menu-btn, .hamburger-btn, [data-action='toggle-sidebar']");

      if (!btn) return;

      if (btn.id === 'sidebarCollapseBtn' || btn.id === 'sidebarExpandBtn') return;

      if (e.__sidebarHandled) return;

      e.__sidebarHandled = true;

      e.preventDefault();

      e.stopPropagation();

      e.stopImmediatePropagation();

      toggleNav();

    });



    const closeBtn = sidebar.querySelector('#sidebarCloseBtn');

    if (closeBtn) {

      closeBtn.addEventListener('click', (e) => {

        e.stopPropagation();

        closeNav();

      });

    }



    // Touch swipe left to close drawer

    let touchStartX = 0;

    sidebar.addEventListener('touchstart', (e) => {

      touchStartX = e.touches[0].clientX;

    }, { passive: true });

    sidebar.addEventListener('touchend', (e) => {

      const touchEndX = e.changedTouches[0].clientX;

      if (touchStartX - touchEndX > 50) {

        closeNav();

      }

    }, { passive: true });



    scrim.addEventListener("click", closeNav);

    sidebar.querySelectorAll(".nav-link").forEach(a => a.addEventListener("click", closeNav));

    document.addEventListener("keydown", e => { if (e.key === "Escape") closeNav(); });



    // Universal Drawer & Modal delegation

    document.addEventListener("click", (e) => {

      const openDrawer = e.target.closest("[data-open-drawer]");
      if (openDrawer) {
        e.preventDefault();
        const rawId = openDrawer.getAttribute("data-open-drawer");
        if (!rawId || !rawId.trim()) return;
        const id = rawId.trim().replace(/^#/, "");
        if (!id) return;
        let drawer = null;
        try {
          drawer = document.querySelector(`.drawer-overlay[data-drawer="${id}"], .drawer-overlay#${id}, #${id}.drawer-overlay, #${id}`);
        } catch (_) {
          drawer = document.getElementById(id);
        }
        if (drawer) {
          drawer.classList.add("show");
          drawer.classList.add("open");
          const inner = drawer.querySelector(".drawer");
          if (inner) {
            inner.classList.add("show");
            inner.classList.add("open");
          }
        }
        return;
      }

      const closeDrawer = e.target.closest("[data-close-drawer]");
      if (closeDrawer) {
        e.preventDefault();
        const drawer = closeDrawer.closest(".drawer-overlay, aside.drawer");
        if (drawer) {
          drawer.classList.remove("show");
          drawer.classList.remove("open");
          if (drawer.parentElement && drawer.parentElement.classList.contains("drawer-overlay")) {
            drawer.parentElement.classList.remove("show");
            drawer.parentElement.classList.remove("open");
          }
        }
        return;
      }

      const openModal = e.target.closest("[data-open-modal]");
      if (openModal) {
        e.preventDefault();
        const rawId = openModal.getAttribute("data-open-modal");
        if (!rawId || !rawId.trim()) return;
        const id = rawId.trim().replace(/^#/, "");
        if (!id) return;
        let modal = null;
        try {
          modal = document.querySelector(`.modal-overlay[data-modal="${id}"], .modal-overlay#${id}, #${id}.modal-overlay, #${id}`);
        } catch (_) {
          modal = document.getElementById(id);
        }
        if (modal) {
          modal.classList.add("show");
          modal.classList.add("open");
        }
        return;
      }

      // Universal Modal Close button delegation
      const closeModal = e.target.closest(
        "[data-close-modal], [data-dismiss='modal'], [data-dismiss], .modal-close, " +
        "button[aria-label='Close'], button[title='Close'], button.btn-close, " +
        ".btn-close-modal, [data-action='close-modal'], button:has([data-ngis-icon='close']), " +
        "button:has(.ph-x), button:has(.ph-x-bold)"
      );

      if (closeModal) {
        if (closeModal.hasAttribute("onclick") || typeof closeModal.onclick === "function") {
          return;
        }
        e.preventDefault();
        e.stopPropagation();
        const modal = closeModal.closest(
          ".modal-overlay, .modal, .lf-modal-overlay, .ngis-modal-backdrop-root, " +
          ".fixed.inset-0, [role='dialog'], [data-modal]"
        );
        if (modal) closeModalElement(modal);
        return;
      }

      // Universal backdrop click delegation:
      const backdropEl = e.target.closest(".modal-overlay, .lf-modal-overlay, .ngis-modal-backdrop-root, .fixed.inset-0");
      if (backdropEl && (e.target === backdropEl || e.target.getAttribute("data-modal-backdrop") === "true" || e.target.classList.contains("modal-backdrop") || e.target.classList.contains("ngis-modal-backdrop"))) {
        if (!e.target.closest("button, a, input, select, textarea, .modal, .lf-modal, .ngis-modal-box, .um-panel, .card, [role='document'], [role='dialog']")) {
          e.preventDefault();
          closeModalElement(backdropEl);
          return;
        }
      }

    });



    // Edge swipe gestures

    let tx = 0;

    document.addEventListener("touchstart", e => { tx = e.touches[0].clientX; }, { passive: true });

    document.addEventListener("touchend", e => {

      const dx = e.changedTouches[0].clientX - tx;

      if (tx < 28 && dx > 60) openNav();

      else if (dx < -60 && sidebar.classList.contains("open")) closeNav();

    }, { passive: true });



    /* ⌘K / Ctrl+K focuses search */

    document.addEventListener("keydown", (e) => {

      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {

        e.preventDefault();

        const i = document.querySelector(".search input");

        if (i) i.focus();

      }

    });



    // MutationObserver fallback: if any external code directly alters sidebar classes

    const sidebarObserver = new MutationObserver(() => {

      const isOpen = sidebar.classList.contains("open");

      document.body.classList.toggle("sidebar-open", isOpen);

      if (isOpen && isDrawerMode()) window.NGIS_SCROLL_LOCK.acquire('sidebar');
      else window.NGIS_SCROLL_LOCK.release('sidebar');

      // Keep the layout companions truthful if the rail class is changed externally.

      const isCollapsed = sidebar.classList.contains("collapsed");

      const curMain = document.querySelector(".shell > .main, .shell > main") || main;
      if (curMain) curMain.classList.toggle("sidebar-collapsed", isCollapsed);

      document.body.classList.toggle("sidebar-collapsed", isCollapsed);

      const bNavEl = document.getElementById("mobBottomNav") || document.getElementById("bottomnav");

      if (bNavEl) bNavEl.classList.toggle("hidden-by-sidebar", isOpen);

    });

    sidebarObserver.observe(sidebar, { attributes: true, attributeFilter: ["class"] });

    window.NGISLayout = {
      getPortalRole: function () { return portalRole; },
      openNav: openNav,
      closeNav: closeNav,
      canStayInMountedPortal: function (destPathname, destRoleHint) {
        const p = String(destPathname || "").toLowerCase();
        const segM = p.match(/\/pages\/([^/]+)\//);
        const seg = segM ? segM[1] : "";
        const file = p.split("/").pop() || "";
        if (!seg) return false;
        if (seg === "shared") return true;
        if (canPortalServeCurrentPath(portalRole, seg, file)) return true;
        return normalizeRole(destRoleHint || "") === portalRole;
      },
      syncRoute: function (targetUrl, destPageCfg) {
        const parsed = new URL(targetUrl || window.location.href, window.location.href);
        const curFileNow = (parsed.pathname || "").replace(/\\/g, "/").split("/").pop().toLowerCase();
        const curHashNow = (parsed.hash || "").toLowerCase();
        const curParamsNow = new URLSearchParams(parsed.search || "");

        let nextActive = (destPageCfg && destPageCfg.active) ? String(destPageCfg.active) : "";
        if (ALIAS_MAP[nextActive]) nextActive = ALIAS_MAP[nextActive];
        if (portalRole === "student" && DEPT_CHILD.includes(nextActive)) nextActive = "departments";

        function scoreHref(rawHref) {
          if (!rawHref) return -1;
          const s = String(rawHref);
          if (s.startsWith("#") || s.startsWith("http://") || s.startsWith("https://")) return -1;
          const hIdx = s.indexOf("#");
          const hPart = hIdx !== -1 ? s.slice(hIdx).toLowerCase() : "";
          const noHash = hIdx !== -1 ? s.slice(0, hIdx) : s;
          const qIdx = noHash.indexOf("?");
          const pPart = qIdx !== -1 ? noHash.slice(0, qIdx) : noHash;
          const qPart = qIdx !== -1 ? noHash.slice(qIdx + 1) : "";
          const file = pPart.replace(/\\/g, "/").split("/").pop().toLowerCase();
          if (!file || file !== curFileNow) return -1;
          if (hPart && curHashNow !== hPart) return -1;
          const linkParams = new URLSearchParams(qPart);
          let score = 1;
          for (const [k, v] of linkParams.entries()) {
            const lk = k.toLowerCase();
            if (lk === "portal" || lk === "role") continue;
            const actual = curParamsNow.get(k);
            if (actual === null || actual.toLowerCase() !== String(v).toLowerCase()) return -1;
            score += 10;
          }
          if (hPart && curHashNow === hPart) score += 20;
          else if (!hPart && !curHashNow) score += 2;
          return score;
        }

        const allLinks = Array.from(sidebar.querySelectorAll("a.nav-link, a.nav-sub-link, a.nav-nested-link, a.nav-group-label-link"));
        let bestLink = null;
        let bestScore = 0;

        try {
          const rawClicked = sessionStorage.getItem(CLICKED_NAV_KEY);
          if (rawClicked) {
            const parsedClick = rawClicked.startsWith("{") ? JSON.parse(rawClicked) : { id: rawClicked, portal: portalRole };
            if (parsedClick.id && (!parsedClick.portal || parsedClick.portal === portalRole)) {
              const found = allLinks.find(a => a.dataset.id === parsedClick.id);
              const sc = found ? scoreHref(found.getAttribute("data-raw-href") || found.getAttribute("href")) : -1;
              if (sc > 0) {
                bestLink = found;
                bestScore = sc + 100;
              }
            }
          }
        } catch (_) {}

        allLinks.forEach(a => {
          const raw = a.getAttribute("data-raw-href") || a.getAttribute("href") || "";
          const sc = scoreHref(raw);
          const idMatch = nextActive && a.dataset.id === nextActive;
          const total = sc > 0 ? sc + (idMatch ? 50 : 0) : (idMatch && !curFileNow ? 1 : -1);
          if (total > bestScore) {
            bestScore = total;
            bestLink = a;
          }
        });

        if (!bestLink && nextActive) {
          bestLink = allLinks.find(a => a.dataset.id === nextActive) || null;
        }

        sidebar.querySelectorAll(".nav-link.active, .nav-sub-link.active, .nav-nested-link.active, .nav-group-label-link.active").forEach(el => {
          el.classList.remove("active");
          el.removeAttribute("aria-current");
        });

        if (bestLink) {
          bestLink.classList.add("active");
          bestLink.setAttribute("aria-current", "page");
          const parentSub = bestLink.closest(".nav-subgroup.collapsible");
          if (parentSub) setSubgroupExpanded(parentSub, true);
          const parentNested = bestLink.closest(".nav-nested-group.collapsible");
          if (parentNested) setNestedExpanded(parentNested, true);
          const parentGroup = bestLink.closest(".nav-group.collapsible");
          if (parentGroup) setGroupExpanded(parentGroup, true);
        }

        if (window.NGIS && typeof window.NGIS.hydrate === "function") {
          window.NGIS.hydrate(sidebar);
        }
        syncToggleAria();
        setTimeout(() => scrollActiveItemIntoView(false), 60);
      }
    };

    const pageEl = document.querySelector(".page");

    if (pageEl) pageEl.classList.add("anim-fade");



    /* Interactive layer */

    const s = document.createElement("script");

    s.src = _P + "assets/js/app.js";

    document.body.appendChild(s);



    /* UI States & Master Components Engine (Rules 1-5 Reusable Standards) */
    if (!document.querySelector('link[href*="ui-states.css"]')) {
      const lu = document.createElement("link");
      lu.rel = "stylesheet";
      lu.setAttribute("data-ngis-shell", "");
      lu.href = _P + "assets/css/ui-states.css";
      document.head.appendChild(lu);
    }

    /* UI Cleanup & Zero-Border Zero-Shadow Master System */
    let cleanupLink = document.querySelector('link[href*="ui-cleanup.css"]');
    if (!cleanupLink) {
      cleanupLink = document.createElement("link");
      cleanupLink.rel = "stylesheet";
      cleanupLink.href = _P + "assets/css/ui-cleanup.css";
    }
    cleanupLink.setAttribute("data-ngis-shell", "");
    document.head.appendChild(cleanupLink);

    /* Shared search system must load AFTER ui-cleanup/shared-components so the
       single .ngis-search pattern wins by source order, not page-level hacks. */
    if (!document.querySelector('link[href*="ngis-search.css"]')) {
      const searchCss = document.createElement("link");
      searchCss.rel = "stylesheet";
      searchCss.setAttribute("data-ngis-shell", "");
      searchCss.href = _P + "assets/css/ngis-search.css";
      document.head.appendChild(searchCss);
    }

    /* Semantic urgency-state system (global status-aware colors) */
    if (!document.querySelector('link[href*="semantic-states.css"]')) {
      const lss = document.createElement("link");
      lss.rel = "stylesheet";
      lss.setAttribute("data-ngis-shell", "");
      lss.href = _P + "assets/css/semantic-states.css";
      document.head.appendChild(lss);
    }

    /* Measured sticky application header — must load after the cleanup layers
       so its opaque surface and calculated offsets win the cascade. */
    if (!document.querySelector('link[href*="sticky-layout.css"]')) {
      const stickyCss = document.createElement("link");
      stickyCss.rel = "stylesheet";
      stickyCss.setAttribute("data-ngis-shell", "");
      stickyCss.href = _P + "assets/css/sticky-layout.css";
      document.head.appendChild(stickyCss);
    }

    /* Teacher Portal Master Design System (strictly scoped to [data-role="teacher"]) */
    if (!document.querySelector('link[href*="teacher-portal.css"]')) {
      const tpCss = document.createElement("link");
      tpCss.rel = "stylesheet";
      tpCss.setAttribute("data-ngis-shell", "");
      tpCss.href = _P + "assets/css/teacher-portal.css?v=1.2";
      document.head.appendChild(tpCss);
    }

    /* Unified Interaction & Motion System loads LAST in <head> so shared
       hover/press/lerp/dropdown/modal transitions always win cascade order. */
    let intCss = document.querySelector('link[href*="interactions.css"]');
    if (!intCss) {
      intCss = document.createElement("link");
      intCss.rel = "stylesheet";
      intCss.href = _P + "assets/css/interactions.css?v=3.0";
    } else if (!(intCss.getAttribute("href") || "").includes("v=3.0")) {
      intCss.href = _P + "assets/css/interactions.css?v=3.0";
    }
    intCss.setAttribute("data-ngis-shell", "");
    document.head.appendChild(intCss);

    /* Global Solid Pill Status Badge System loads last to win all cascades */
    if (!document.querySelector('link[href*="status-badges.css"]')) {
      const sbCss = document.createElement("link");
      sbCss.rel = "stylesheet";
      sbCss.setAttribute("data-ngis-shell", "");
      sbCss.href = _P + "assets/css/status-badges.css?v=1.1";
      document.head.appendChild(sbCss);
    }

    /* Global Compact Table Standard loads last to win all cascades */
    if (!document.querySelector('link[href*="compact-tables.css"]')) {
      const ctCss = document.createElement("link");
      ctCss.rel = "stylesheet";
      ctCss.setAttribute("data-ngis-shell", "");
      ctCss.href = _P + "assets/css/compact-tables.css?v=2.0";
      document.head.appendChild(ctCss);
    }

    /* Global Record Row & List Standard — shared row tokens/classes and
       reusable row presentation; appended after compact-tables.css. */
    if (!document.querySelector('link[href*="ngis-rows.css"]')) {
      const rowCss = document.createElement("link");
      rowCss.rel = "stylesheet";
      rowCss.setAttribute("data-ngis-shell", "");
      rowCss.href = _P + "assets/css/ngis-rows.css?v=1.0";
      document.head.appendChild(rowCss);
    }

    /* Global Native-Style UI System (Back chevron, Bottom Sheets, Context Menus, Grouped Lists) */
    let nativeCss = document.querySelector('link[href*="native-ui.css"]');
    if (!nativeCss) {
      nativeCss = document.createElement("link");
      nativeCss.rel = "stylesheet";
      nativeCss.setAttribute("data-ngis-shell", "");
      document.head.appendChild(nativeCss);
    }
    if (nativeCss.href.indexOf("v=2.5") === -1) {
      nativeCss.href = _P + "assets/css/native-ui.css?v=2.5";
    }

    /* Global Custom Select Dropdown System (Eliminates OS-native <select> popups) */
    if (!document.querySelector('link[href*="ngis-select.css"]')) {
      const selCss = document.createElement("link");
      selCss.rel = "stylesheet";
      selCss.setAttribute("data-ngis-shell", "");
      selCss.href = _P + "assets/css/ngis-select.css?v=2.0";
      document.head.appendChild(selCss);
    }

    /* Global Mobile Pull-to-Refresh & Content Reconciliation (v1.0) */
    if (!document.querySelector('link[href*="mobile-refresh.css"]')) {
      const ptrCss = document.createElement("link");
      ptrCss.rel = "stylesheet";
      ptrCss.setAttribute("data-ngis-shell", "");
      ptrCss.href = _P + "assets/css/mobile-refresh.css?v=1.3";
      document.head.appendChild(ptrCss);
    }

    // All portals share one upload feedback surface and request observer.
    if (!document.querySelector('link[href*="upload-feedback.css"]')) {
      const uploadCss = document.createElement("link");
      uploadCss.rel = "stylesheet";
      uploadCss.setAttribute("data-ngis-shell", "");
      uploadCss.href = _P + "assets/css/upload-feedback.css?v=1.1";
      document.head.appendChild(uploadCss);
    }

    const sharedComponents = [
      "assets/js/upload-feedback.js",
      "assets/js/native-ui.js?v=2.1",
      "assets/js/ngis-select.js?v=2.0",
      "assets/js/mobile-refresh.js?v=1.4",
      "assets/js/ngis-teacher-data.js?v=1.1",
      "assets/js/student-classes.js?v=3.0",
      "assets/js/ngis-copy.js",
      "assets/js/error-messages.js",
      "assets/js/error-boundary.js",
      "assets/components/skeleton.js",
      "assets/components/error-state.js",
      "assets/components/empty-state.js",
      "assets/components/primary-button.js",
      "assets/components/cancel-dialog.js",
      "assets/components/onboarding-layout.js",
      "assets/components/ngis-ui-kit.js",
      "assets/js/ui-states.js",
      "assets/js/action-icons.js?v=1.13.2",
      "assets/js/semantic-states.js",
      "assets/js/ngis-search.js",
      "assets/js/global-search.js",
      "assets/js/sticky-layout.js",
      "assets/js/teacher-portal.js"
    ];

    sharedComponents.forEach(scriptPath => {
      if (document.querySelector('script[src*="' + scriptPath + '"]')) return;
      const scriptTag = document.createElement("script");
      scriptTag.src = _P + scriptPath;
      scriptTag.defer = true;
      document.body.appendChild(scriptTag);
    });
  }

  window.toast = function(msg, kind, detail, options) {

    kind = kind || "info";

    if (window.NGISUI && window.NGISUI.toast) {

      /* Full async lifecycle: window.toast('Saving…', 'loading', '', { promise }) */
      if (kind === "loading" && options && options.promise) {
        const p = window.NGISUI.toast.operation(msg, options.promise, options);
        p.catch(() => { /* state already rendered by the feedback row */ });
        return p;
      }
      if (kind === "loading") {
        return window.NGISUI.toast.loading(msg, detail || "");
      }

      const fn = window.NGISUI.toast[kind] || window.NGISUI.toast.info;

      return fn.call(window.NGISUI.toast, msg, detail || "", options || {});

    }

    const wrap = document.getElementById("toasts");

    if (!wrap) return;

    const icons = { success:"check_circle", error:"error", warning:"warning", info:"info" };

    const color = { success:"success", error:"danger", warning:"warning", info:"primary" }[kind] || "primary";

    const t = el(`

      <div class="toast" role="alert" style="border-left-color:var(--${color})">

        <span class="material-symbols-outlined" style="color:var(--${color})">${icons[kind]||icons.info}</span>

        ${esc(msg)}

      </div>`);

    wrap.appendChild(t);

    setTimeout(() => { t.style.opacity="0"; t.style.transition="opacity var(--t-base)"; setTimeout(()=>t.remove(),220); }, 2800);

  };



  /* Boot: wait briefly for the published navigation so the sidebar paints
     from the managed configuration when one exists. If the request is slow
     or unavailable we mount immediately with the cached / built-in NAV. */
  function boot() {
    Promise.race([
      navReadyPromise,
      new Promise((resolve) => setTimeout(resolve, 1200)),
    ]).then(mount);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);

  else boot();

})();


/* =========================================================================
   NGIS SIDEBAR SYSTEM v2 — shared enhancement layer
   -------------------------------------------------------------------------
   Runs once per document, after the legacy shell mounts. No framework, no
   extra network call per interaction, no duplicate listeners, no re-render:

     - removes duplicate sidebars / scrims / hamburger ids
     - keeps the current portal's identity (never renders two global navs)
     - enriches rows with accessible tooltips, aria-current, aria-expanded
     - gives the mobile drawer dialog semantics, a focus trap and focus restore
     - filters navigation by the SERVER-evaluated access document
     - gates the current direct URL through the same server resolver

   Shared by all portals: portal-specific navigation content still comes from
   /api/nav/published; only the shell behaviour lives here.
   ========================================================================= */
(function (window, document) {
  'use strict';
  if (window.__NGIS_SIDEBAR_V2__) return;
  window.__NGIS_SIDEBAR_V2__ = true;

  var ACCESS_CACHE_KEY = 'ngis-nav-access-v2';
  var sidebar = null;
  var stateObserver = null;
  var bodyObserver = null;
  var access = { hidden_pages: [], denied_pages: [], hidden_files: [],
                 hidden_keys: [], denied_keys: [] };

  /* Portal directory from the URL. Nav ids such as "dashboard" repeat in every
     portal, so access keys must always be qualified with the owning portal. */
  function portalDir() {
    var m = (window.location.pathname || '').toLowerCase().match(/\/pages\/([^/]+)\//);
    return m ? m[1] : '';
  }

  function navPortals() {
    var list = [];
    if (sidebar) {
      var role = (sidebar.getAttribute('data-portal-role') || '').toLowerCase();
      var pp = (sidebar.getAttribute('data-portal-path') || '').toLowerCase();
      if (role) list.push(role);
      if (pp && list.indexOf(pp) === -1) list.push(pp);
    }
    var dir = portalDir();
    if (dir && list.indexOf(dir) === -1) list.push(dir);
    return list;
  }
  var opener = null;
  var focusBeforeOpen = null;
  var drawerOpen = false;
  var attached = false;

  /* Keep the first-party identity cookie aligned with the client gate. HTML
     document requests cannot send X-Actor, so the server-side direct-URL gate
     reads this cookie instead. Passive demo sessions stay cookie-free. */
  function writeActorCookie(actor) {
    try {
      document.cookie = actor
        ? 'ngis_actor=' + encodeURIComponent(actor) + '; path=/; max-age=604800; SameSite=Lax'
        : 'ngis_actor=; path=/; max-age=0; SameSite=Lax';
    } catch (e) {}
  }

  /* localStorage is origin-wide, so this works on every page regardless of
     whether auth.js was loaded. That avoids one page erasing the identity
     cookie that another page established. */
  function actorHeader() {
    var value = '';
    try {
      var ls = window.localStorage;
      var passive = ls.getItem('ngis_session_mode') === 'passive';
      var u = null;
      try { u = JSON.parse(ls.getItem('ngis_user') || 'null'); } catch (e) { u = null; }
      if (!u) {
        try { u = JSON.parse(ls.getItem('auth_user') || 'null'); } catch (e) { u = null; }
      }
      var raw = u && (u.email || u.username);
      if (!passive && raw) value = String(raw).trim().toLowerCase();
    } catch (e) { value = ''; }
    writeActorCookie(value);
    return value;
  }

  function authHeaders() {
    var actor = actorHeader();
    return actor ? { 'X-Actor': actor } : {};
  }

  function dedupeShell() {
    ['#sidebar', '#scrim', '#htbHamburger'].forEach(function (selector) {
      var nodes = document.querySelectorAll(selector);
      for (var i = 1; i < nodes.length; i++) {
        if (nodes[i].parentNode) nodes[i].parentNode.removeChild(nodes[i]);
      }
    });
  }

  function labelOf(node) {
    var label = node.querySelector('.nav-link-label, .nav-group-label-text');
    return String((label ? label.textContent : node.textContent) || '').replace(/\s+/g, ' ').trim();
  }

  /* Accessibility: semantic states for active rows and expandable groups;
     strips unnecessary hover tooltips and title popups. Idempotent — safe after a re-render. */
  function decorate() {
    if (!sidebar) return;
    var rows = sidebar.querySelectorAll('.nav-link, .nav-subgroup-label, .nav-nested-label, .nav-group-label');
    Array.prototype.forEach.call(rows, function (row) {
      var text = labelOf(row);
      if (!text) return;
      row.removeAttribute('title');
      row.removeAttribute('data-tooltip');
      row.removeAttribute('data-title');
      if (/^(A|BUTTON)$/.test(row.tagName) && !row.getAttribute('aria-label')) {
        row.setAttribute('aria-label', text);
      }
      if (/^(A|BUTTON)$/.test(row.tagName) && row.tagName === 'BUTTON' && !row.hasAttribute('type')) {
        row.setAttribute('type', 'button');
      }
    });
    var active = sidebar.querySelector('.nav-link.active');
    if (active) active.setAttribute('aria-current', 'page');
    var toggles = sidebar.querySelectorAll('.nav-group.collapsible > .nav-group-label,' +
      '.nav-subgroup.collapsible > .nav-subgroup-label,' +
      '.nav-nested-group.collapsible > .nav-nested-label');
    Array.prototype.forEach.call(toggles, function (btn) {
      if (btn.tagName === 'BUTTON' && !btn.hasAttribute('aria-expanded')) {
        btn.setAttribute('aria-expanded', btn.parentNode.classList.contains('expanded') ? 'true' : 'false');
      }
    });
  }

  /* Permission-aware visibility. The list is computed by the server; the
     sidebar only reflects it. Direct-URL enforcement is independent. */
  function applyAccess() {
    if (!sidebar || !access) return;
    var ports = navPortals();
    var hasKeys = !!(access.hidden_keys || access.denied_keys);
    var blocked = {};
    /* Qualified keys (portal:id) are the source of truth. Raw ids are only a
       fallback for a legacy cached document, and are portal-scoped by the API. */
    (access.hidden_keys || []).concat(access.denied_keys || []).forEach(function (key) {
      blocked[String(key).toLowerCase()] = true;
    });
    var rawIds = {};
    if (!hasKeys) {
      (access.hidden_pages || []).concat(access.denied_pages || []).forEach(function (id) {
        rawIds[String(id).toLowerCase()] = true;
      });
    }
    var hiddenFiles = {};
    (access.hidden_files || []).forEach(function (f) { hiddenFiles[String(f).toLowerCase()] = true; });

    function isBlocked(id, file) {
      if (id && hasKeys) {
        for (var i = 0; i < ports.length; i++) {
          if (blocked[ports[i] + ':' + id]) return true;
        }
      }
      return (id && rawIds[id]) || (file && hiddenFiles[file]);
    }

    var nodes = sidebar.querySelectorAll('[data-id], [data-subgroup-id], [data-nested-id], [data-group-id]');
    Array.prototype.forEach.call(nodes, function (node) {
      var id = (node.getAttribute('data-id') || node.getAttribute('data-subgroup-id') ||
        node.getAttribute('data-nested-id') || node.getAttribute('data-group-id') || '').toLowerCase();
      var raw = node.getAttribute('data-raw-href') || '';
      var file = raw.split('?')[0].split('#')[0].split('/').pop().toLowerCase();
      if (isBlocked(id, file)) node.setAttribute('data-access-hidden', '1');
      else node.removeAttribute('data-access-hidden');
    });

    /* Collapse containers whose every leaf was removed. */
    var groups = sidebar.querySelectorAll('.nav-group, .nav-subgroup, .nav-nested-group');
    Array.prototype.forEach.call(groups, function (group) {
      var links = group.querySelectorAll('.nav-link');
      if (!links.length) return;
      var visible = 0;
      Array.prototype.forEach.call(links, function (link) {
        if (!link.closest('[data-access-hidden]')) visible++;
      });
      var gid = (group.getAttribute('data-group-id') || group.getAttribute('data-subgroup-id') || '').toLowerCase();
      if (!visible) group.setAttribute('data-access-hidden', '1');
      else if (!isBlocked(gid, '')) group.removeAttribute('data-access-hidden');
    });
  }

  function loadAccess(force) {
    try {
      if (!force) {
        var cached = window.sessionStorage.getItem(ACCESS_CACHE_KEY);
        if (cached) { access = JSON.parse(cached); applyAccess(); return; }
      }
    } catch (e) {}
    if (typeof window.fetch !== 'function') return;
    var query = portalDir() ? '?portal=' + encodeURIComponent(portalDir()) : '';
    window.fetch('/api/roles-mgmt/access' + query, { headers: authHeaders() })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data || !data.success) return;
        access = {
          enforced: !!data.enforced,
          hidden_pages: data.hidden_pages || [],
          denied_pages: data.denied_pages || [],
          hidden_keys: data.hidden_keys || [],
          denied_keys: data.denied_keys || [],
          hidden_files: data.hidden_files || [],
        };
        try { window.sessionStorage.setItem(ACCESS_CACHE_KEY, JSON.stringify(access)); } catch (e) {}
        applyAccess();
      })
      .catch(function () { /* nav stays available if the API is offline */ });
  }

  function gateCurrentPage() {
    if (typeof window.fetch !== 'function') return;
    var PAGE = window.PAGE || {};
    var file = (window.location.pathname || '').split('/').pop();
    /* Filename + portal is unambiguous. PAGE.active alone is not: nav ids such
       as "dashboard" exist in every portal and would resolve to the wrong one. */
    var page = file || PAGE.active || '';
    if (!page) return;
    var query = '?page=' + encodeURIComponent(page) +
      '&portal=' + encodeURIComponent(portalDir()) +
      '&active=' + encodeURIComponent(PAGE.active || '');
    window.fetch('/api/roles-mgmt/my-access' + query, { headers: authHeaders() })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data || !data.enforced || data.allowed !== false) return;
        var prefix = (window.location.pathname || '').indexOf('/pages/') !== -1 ? '../../' : '';
        window.location.href = prefix + 'pages/shared/access-denied.html?attempted=' +
          encodeURIComponent(window.location.pathname + window.location.search) +
          '&reason=access_denied';
      })
      .catch(function () {});
  }

  /* Drawer semantics + focus management. Only active in drawer widths. */
  function focusable() {
    if (!sidebar) return [];
    return Array.prototype.filter.call(
      sidebar.querySelectorAll('a[href], button:not([disabled]), input, [tabindex]:not([tabindex="-1"])'),
      function (el) { return el.offsetParent !== null; }
    );
  }

  function onDrawerOpen() {
    if (!sidebar) return;
    sidebar.setAttribute('role', 'dialog');
    sidebar.setAttribute('aria-modal', 'true');
    sidebar.setAttribute('aria-label', 'Navigation menu');
    focusBeforeOpen = opener || document.activeElement;
    window.setTimeout(function () {
      var items = focusable();
      if (items.length && document.activeElement && !sidebar.contains(document.activeElement)) {
        items[0].focus();
      }
    }, 60);
  }

  function onDrawerClose() {
    if (!sidebar) return;
    sidebar.setAttribute('role', 'navigation');
    sidebar.removeAttribute('aria-modal');
    if (focusBeforeOpen && document.contains(focusBeforeOpen) && focusBeforeOpen.focus) {
      try { focusBeforeOpen.focus(); } catch (e) {}
    }
    focusBeforeOpen = null;
  }

  function watchDrawer() {
    if (stateObserver || !sidebar) return;
    drawerOpen = sidebar.classList.contains('open');
    stateObserver = new MutationObserver(function () {
      var isOpen = sidebar.classList.contains('open');
      if (isOpen === drawerOpen) return;
      drawerOpen = isOpen;
      if (isOpen) onDrawerOpen(); else onDrawerClose();
    });
    stateObserver.observe(sidebar, { attributes: true, attributeFilter: ['class'] });
  }

  function attach() {
    if (attached) return;
    var found = document.getElementById('sidebar');
    if (!found) return;
    attached = true;
    dedupeShell();
    sidebar = document.getElementById('sidebar') || found;

    /* Portal identity: record the owning directory without overriding the
       resolved role (superadmin/staff previews remain intact). Dedupe above
       guarantees exactly one global navigation is rendered. */
    var pathMatch = (window.location.pathname || '').toLowerCase().match(/\/pages\/(admin|principal|teacher|student|shared)\//);
    if (pathMatch) sidebar.setAttribute('data-portal-path', pathMatch[1]);
    document.body.setAttribute('data-sidebar-system', 'v2');

    decorate();
    watchDrawer();
    loadAccess(false);
    gateCurrentPage();

    /* Re-apply cheap decorations after any nav re-render, without observing
       attribute churn (which would loop when we write attributes ourselves). */
    if (window.MutationObserver) {
      var navObserver = new MutationObserver(function (mutations) {
        var needsDecorate = false;
        for (var i = 0; i < mutations.length; i++) {
          if (mutations[i].addedNodes.length) { needsDecorate = true; break; }
        }
        if (needsDecorate) { decorate(); applyAccess(); }
      });
      var nav = sidebar.querySelector('.side-nav');
      if (nav) navObserver.observe(nav, { childList: true, subtree: true });
    }
  }

  /* One delegated opener tracker + one focus-trap listener for the whole app. */
  document.addEventListener('click', function (e) {
    var btn = e.target && e.target.closest ? e.target.closest(
      '#menuBtn, #htbHamburger, .htb-hamburger, .menu-btn, .hamburger-btn, [data-action="toggle-sidebar"]') : null;
    if (btn) opener = btn;
  }, true);

  document.addEventListener('keydown', function (e) {
    /* Escape / scrim / nav-click closing is already owned by layout.js; the
       class observer above performs the focus restore exactly once. */
    if (e.key !== 'Tab' || !sidebar || !sidebar.classList.contains('open')) return;
    var items = focusable();
    if (!items.length) return;
    var first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }, true);

  function start() {
    attach();
    if (attached) return;
    if (window.MutationObserver) {
      bodyObserver = new MutationObserver(function () {
        if (document.getElementById('sidebar')) { attach(); if (bodyObserver) bodyObserver.disconnect(); }
      });
      bodyObserver.observe(document.body, { childList: true, subtree: false });
    }
    /* layout.js waits up to 1200ms for the published nav; cover that window. */
    window.setTimeout(attach, 1400);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();

  /* Public, minimal API for the access-control workspace to invalidate the
     cached visibility document after a Save & Apply. */
  window.NGIS_SIDEBAR = {
    refreshAccess: function () { loadAccess(true); },
    element: function () { return sidebar; },
    apply: function () { decorate(); applyAccess(); },
    gateCurrentPage: gateCurrentPage
  };

  /* Global Modal & Popup Controller bridge */
  if (!window.NGIS_MODAL && !document.querySelector('script[src*="modal-system.js"]')) {
    var modalScript = document.createElement('script');
    modalScript.src = (function() {
      var currentScript = document.currentScript;
      if (currentScript && currentScript.src) {
        return currentScript.src.replace(/layout\.js.*$/, 'modal-system.js?v=2.2');
      }
      return '../../assets/js/modal-system.js?v=2.2';
    })();
    modalScript.defer = true;
    document.head.appendChild(modalScript);
  }

  /* Global Smart Content Display & Progressive Disclosure System bridge */
  if (!window.SmartDisclosure) {
    var disclosureScript = document.createElement('script');
    disclosureScript.src = (function() {
      var currentScript = document.currentScript;
      if (currentScript && currentScript.src) {
        return currentScript.src.replace(/layout\.js.*$/, 'smart-disclosure.js');
      }
      return '../../assets/js/smart-disclosure.js';
    })();
    disclosureScript.defer = true;
    document.head.appendChild(disclosureScript);
  }

  /* Global UX Copy & UI Kit System bridge (Rules 1-12) */
  if (!window.NGIS_COPY) {
    var copyScript = document.createElement('script');
    copyScript.src = (function() {
      var currentScript = document.currentScript;
      if (currentScript && currentScript.src) {
        return currentScript.src.replace(/layout\.js.*$/, 'ngis-copy.js');
      }
      return '../../assets/js/ngis-copy.js';
    })();
    copyScript.defer = true;
    document.head.appendChild(copyScript);
  }

  if (!window.NGISKit) {
    var kitScript = document.createElement('script');
    kitScript.src = (function() {
      var currentScript = document.currentScript;
      if (currentScript && currentScript.src) {
        return currentScript.src.replace(/js\/layout\.js.*$/, 'components/ngis-ui-kit.js');
      }
      return '../../assets/components/ngis-ui-kit.js';
    })();
    kitScript.defer = true;
    document.head.appendChild(kitScript);
  }

/* Global Motion Design, Animation & GSAP Micro-Interaction System bridge */
  if (!window.NGIS_MOTION) {
    var motionScript = document.createElement('script');
    motionScript.src = (function() {
      var currentScript = document.currentScript;
      if (currentScript && currentScript.src) {
        return currentScript.src.replace(/layout\.js.*$/, 'motion.js');
      }
      return '../../assets/js/motion.js';
    })();
    motionScript.defer = true;
    document.head.appendChild(motionScript);
  }

    /* Global Skeleton Loading System bridge */
  if (!window.NGIS_SKELETON) {
    var skScript = document.createElement('script');
    skScript.src = (function() {
      var currentScript = document.currentScript;
      if (currentScript && currentScript.src) {
        return currentScript.src.replace(/layout\.js.*$/, 'skeleton-system.js');
      }
      return '../../assets/js/skeleton-system.js';
    })();
    skScript.defer = true;
    document.head.appendChild(skScript);
  }

  /* Global Runtime UX Writing & State Normalizer (Rules 1–12) */
  function normalizeUXWritingAndStates() {
    try {
      // 1. Sanitize Toast Messages (Rule 12: eliminate filler words)
      if (typeof window.toast === 'function' && !window.toast.__ngisSanitized) {
        var origToast = window.toast;
        window.toast = function(msg, type) {
          if (typeof msg === 'string') {
            msg = msg.replace(/\b(successfully|has been successfully|was successfully)\b/gi, '')
                     .replace(/\bhas been\s+/gi, '')
                     .replace(/\bhave been\s+/gi, '')
                     .replace(/\bplease note that\s+/gi, '')
                     .replace(/\s{2,}/g, ' ')
                     .trim();
          }
          /* Forward every argument — detail and options (incl. {promise})
             must reach the underlying feedback engine untouched. */
          return origToast.apply(this, arguments);
        };
        window.toast.__ngisSanitized = true;
      }

      // 2. Normalize bare buttons (Rule 8: verb + noun, no bare 'Submit', 'OK', 'Yes', 'Next')
      document.querySelectorAll('button, a.btn, .btn').forEach(function(btn) {
        if (btn.hasAttribute('data-ngis-label-keep')) return;
        var txt = btn.textContent.trim();
        if (txt === 'Submit') {
          var isSearch = btn.closest('form') && (btn.closest('form').id.indexOf('search') !== -1 || btn.closest('form').id.indexOf('filter') !== -1);
          btn.textContent = isSearch ? 'Search Records' : 'Save Changes';
        } else if (txt === 'Next') {
          btn.textContent = 'Next Page';
        } else if (txt === 'OK' || txt === 'Ok') {
          btn.textContent = 'Confirm';
        } else if (txt === 'Yes') {
          btn.textContent = 'Confirm';
        } else if (txt === 'Learn More' || txt === 'Learn more') {
          btn.textContent = 'View Details';
        }
      });

      // 3. Normalize semantic status badges via centralized NGIS_STATUS engine
      if (window.NGIS_STATUS && typeof window.NGIS_STATUS.normalizeDom === 'function') {
        window.NGIS_STATUS.normalizeDom(document);
      }
    } catch(err) {
      // safe fallback
    }
  }

  /* Global Mobile Back Navigation Engine (Mobile/Tablet <= 1024px) */
  var NGISBackNav = (function () {
    var STACK_KEY = 'ngis_nav_stack_v1';
    var ROOT_DASHBOARDS = {
      '': true,
      'index.html': true,
      'student.html': true,
      'teacher.html': true,
      'admin.html': true,
      'principal.html': true
    };
    var PARENT_MAP = {
      'teacher-student-profile.html': 'teacher-roster.html',
      'department.html': 'departments.html',
      'admin-student-assign.html': 'admin-users-students.html',
      'admin-grade-release.html': 'admin-grades.html',
      'admin-security-log.html': 'admin-security.html',
      'admin-system-logs.html': 'admin-logs.html'
    };

    function getPortalScope(pathname, search) {
      var p = String(pathname || '').replace(/\\/g, '/').toLowerCase();
      var qPortal = '';
      try {
        qPortal = (new URLSearchParams(search || '').get('portal') || '').toLowerCase();
      } catch (_) {}
      var m = p.match(/\/pages\/(admin|teacher|student|principal|shared)\//);
      if (m) {
        if (m[1] === 'shared' && qPortal) return qPortal;
        return m[1];
      }
      return qPortal || (document.body && (document.body.getAttribute('data-portal') || document.body.getAttribute('data-role') || '')).toLowerCase() || 'student';
    }

    function currentFilename(pathname) {
      var p = String(pathname || window.location.pathname || '').replace(/\\/g, '/').toLowerCase();
      return p.split('/').pop() || '';
    }

    function isRootDashboard() {
      var fn = currentFilename();
      if (ROOT_DASHBOARDS[fn]) return true;
      var hc = window.HERO_CONFIG || {};
      if (hc.isDashboard === true || hc.showBack === false) return true;
      var activeScope = getPortalScope(window.location.pathname, window.location.search);
      if (activeScope === 'staff' && fn === 'admin-services.html') return true;
      return false;
    }

    function readStack() {
      try {
        var raw = sessionStorage.getItem(STACK_KEY);
        var arr = raw ? JSON.parse(raw) : [];
        return Array.isArray(arr) ? arr : [];
      } catch (_) {
        return [];
      }
    }

    function writeStack(arr) {
      try {
        sessionStorage.setItem(STACK_KEY, JSON.stringify(arr.slice(-20)));
      } catch (_) {}
    }

    function recordCurrentUrl() {
      var href = window.location.href;
      var stack = readStack();
      if (stack[stack.length - 1] !== href) {
        stack.push(href);
        writeStack(stack);
      }
    }

    function getFallbackHomeUrl() {
      var scope = getPortalScope(window.location.pathname, window.location.search);
      if (scope === 'shared') {
        scope = ((document.body && (document.body.getAttribute('data-portal') || document.body.getAttribute('data-role'))) || localStorage.getItem('ngis_active_portal') || 'student').toLowerCase();
      }
      if (scope === 'superadmin') scope = 'admin';
      if (scope === 'staff') return _P + 'pages/admin/admin-services.html?portal=staff';
      var valid = scope === 'teacher' || scope === 'admin' || scope === 'principal' ? scope : 'student';
      return _P + 'pages/' + valid + '/' + valid + '.html';
    }

    function resolveTargetUrl() {
      var curPath = window.location.pathname;
      var curFn = currentFilename(curPath);
      var curScope = getPortalScope(curPath, window.location.search);
      if (curScope === 'shared') {
        curScope = ((document.body && (document.body.getAttribute('data-portal') || document.body.getAttribute('data-role'))) || 'student').toLowerCase();
      }

      // 1. In-portal session history stack (most recent different page in same portal)
      var stack = readStack();
      for (var i = stack.length - 2; i >= 0; i--) {
        try {
          var u = new URL(stack[i], window.location.origin);
          if (u.origin !== window.location.origin) continue;
          if (u.pathname === curPath && u.search === window.location.search) continue;
          var uScope = getPortalScope(u.pathname, u.search);
          if (uScope === curScope || uScope === 'shared') {
            return { url: u.href, stackIdx: i };
          }
        } catch (_) {}
      }

      // 2. Explicit HERO_CONFIG backLink or first breadcrumb link
      var hc = window.HERO_CONFIG || {};
      var hint = hc.backLink || (Array.isArray(hc.breadcrumbs) && hc.breadcrumbs[0] && hc.breadcrumbs[0].href);
      if (hint && hint !== '#') {
        try {
          var hu = new URL(hint, window.location.href);
          if (hu.pathname !== curPath) return { url: hu.href, stackIdx: -1 };
        } catch (_) {}
      }

      // 3. Semantic parent route map -> Portal Dashboard Home
      if (PARENT_MAP[curFn]) {
        try {
          return { url: new URL(PARENT_MAP[curFn], window.location.href).href, stackIdx: -1 };
        } catch (_) {}
      }

      return { url: getFallbackHomeUrl(), stackIdx: -1 };
    }

    async function goBack() {
      var hasUnsaved = (window.NGIS_UX && window.NGIS_UX.dirty && window.NGIS_UX.dirty.isDirty()) ||
        (window.NGISRouter && typeof window.NGISRouter.hasUnsavedChanges === 'function' && window.NGISRouter.hasUnsavedChanges());

      if (hasUnsaved) {
        var proceed = true;
        if (window.NGIS_UX && typeof window.NGIS_UX.confirmDiscardChanges === 'function') {
          proceed = await window.NGIS_UX.confirmDiscardChanges();
        } else {
          proceed = window.confirm('Discard unsaved changes?');
        }
        if (!proceed) return;
        if (window.NGIS_UX && window.NGIS_UX.dirty) window.NGIS_UX.dirty.clear();
      }

      var target = resolveTargetUrl();
      if (target.stackIdx >= 0) {
        var st = readStack().slice(0, target.stackIdx + 1);
        writeStack(st);
      }

      if (window.NGISRouter && typeof window.NGISRouter.navigate === 'function') {
        window.NGISRouter.navigate(target.url, { bypassUnsaved: true });
      } else {
        window.location.href = target.url;
      }
    }

    function createBackWrapHtml(variantClass) {
      return '<div class="ngis-mobile-back-wrap ' + (variantClass || '') + '" data-ngis-mobile-back="auto">' +
        '<button type="button" class="ngis-mobile-back-btn" data-action="ngis-back" aria-label="Go back">' +
          '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
            '<polyline points="15 18 9 12 15 6"/>' +
          '</svg>' +
          '<span>Back</span>' +
        '</button>' +
      '</div>';
    }

    function mount() {
      recordCurrentUrl();
      var existing = document.querySelectorAll('[data-ngis-mobile-back]');
      if (isRootDashboard()) {
        existing.forEach(function (el) { el.remove(); });
        return;
      }

      // Check for a visible hero-body (works regardless of which hero.js rendered it)
      var heroBody = document.querySelector('.hero-body');
      var heroBodyVisible = heroBody && window.getComputedStyle(heroBody).display !== 'none';
      if (heroBodyVisible) {
        document.querySelectorAll('[data-ngis-mobile-back="auto"]').forEach(function (el) { el.remove(); });
        if (!heroBody.querySelector('[data-ngis-mobile-back="hero"]')) {
          var heroTarget = heroBody.querySelector('.hero-text') || heroBody;
          var heroWrap = createBackWrapHtml('in-hero').replace('data-ngis-mobile-back="auto"', 'data-ngis-mobile-back="hero"');
          var beforeEl = heroTarget.querySelector('.hero-date, .hero-title');
          if (beforeEl) beforeEl.insertAdjacentHTML('beforebegin', heroWrap);
          else heroTarget.insertAdjacentHTML('afterbegin', heroWrap);
        }
        return;
      }

      document.querySelectorAll('[data-ngis-mobile-back="hero"]').forEach(function (el) { el.remove(); });

      // Never show two Back buttons with the same purpose: if the page ships
      // its own contextual back control (Back to Library / Back to Home /
      // Back to News), keep it and remove the generic auto Back entirely.
      // mount() is idempotent and safe to re-call after dynamic view switches
      // (e.g. an error card revealed after load).
      var contextual = document.querySelector('[data-ngis-back-contextual]');
      if (contextual && window.getComputedStyle(contextual).display !== 'none' &&
          contextual.offsetParent !== null) {
        document.querySelectorAll('[data-ngis-mobile-back="auto"]').forEach(function (el) { el.remove(); });
        return;
      }

      if (document.querySelector('[data-ngis-mobile-back="auto"]')) return;

      var compactHead = document.querySelector('.ngis-compact-header');
      if (compactHead) {
        compactHead.insertAdjacentHTML('afterbegin', createBackWrapHtml(''));
        return;
      }

      var mainEl = document.querySelector('main.main, .main, main');
      if (!mainEl) return;

      var pageContainer = mainEl.querySelector('.page, .subpage-container, .workspace-container, .page-container');
      if (pageContainer) {
        pageContainer.insertAdjacentHTML('afterbegin', createBackWrapHtml(''));
      } else {
        var heroEl = mainEl.querySelector('#heroBanner, header.hero');
        if (heroEl && heroEl.nextElementSibling) {
          heroEl.insertAdjacentHTML('afterend', createBackWrapHtml('is-floating-top'));
        } else {
          mainEl.insertAdjacentHTML('afterbegin', createBackWrapHtml('is-floating-top'));
        }
      }
    }

    if (!document.__ngisBackNavBound) {
      document.__ngisBackNavBound = true;
      document.addEventListener('click', function (e) {
        var btn = e.target && e.target.closest ? e.target.closest('[data-action="ngis-back"]') : null;
        if (!btn) return;
        e.preventDefault();
        goBack();
      });
    }

    return { mount: mount, goBack: goBack, resolveTargetUrl: resolveTargetUrl, isRootDashboard: isRootDashboard };
  })();

  window.NGISBackNav = NGISBackNav;

  function onLayoutReadyAndNav() {
    normalizeUXWritingAndStates();
    NGISBackNav.mount();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', onLayoutReadyAndNav);
  } else {
    onLayoutReadyAndNav();
  }
  document.addEventListener('ngis:page-ready', onLayoutReadyAndNav);
  document.addEventListener('ngis:navigated', function () {
    window.setTimeout(onLayoutReadyAndNav, 40);
  });
  window.setTimeout(onLayoutReadyAndNav, 500);

  /* ── Cinematic detail-page transition (shared, one implementation) ──────
     Exit: current content fades out and slides 16px left (200ms).
     Enter: new content fades in from 16px right (280ms).
     Old and new content never overlap: the router swaps <main> only after
     the exit class has been applied, and the enter animation starts on
     `ngis:page-ready` (fired immediately after the swap).
     Respects prefers-reduced-motion. */
  (function () {
    var reduce = function () {
      try { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; }
    };
    var mainOf = function (el) { return el || document.querySelector('.shell > .main, .main, main'); };

    document.addEventListener('ngis:before-navigate', function () {
      if (reduce()) return;
      var main = mainOf();
      if (main) main.classList.add('ngis-page-exit');
    });

    document.addEventListener('ngis:page-ready', function (e) {
      var main = mainOf(e && e.detail && e.detail.main);
      if (!main) return;
      main.classList.remove('ngis-page-exit');
      if (reduce()) return;
      main.classList.remove('ngis-page-enter');
      void main.offsetWidth;
      main.classList.add('ngis-page-enter');
      window.setTimeout(function () { main.classList.remove('ngis-page-enter'); }, 340);
    });

    /* A cancelled navigation must not leave the page faded out. */
    window.addEventListener('popstate', function () {
      var main = mainOf();
      if (main) main.classList.remove('ngis-page-exit');
    });
  })();
})(window, document);

