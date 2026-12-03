/**
 * ============================================================
 * NGIS Global Modal & Popup UI System (Enterprise 2026)
 * - Shared opaque white panels with a separate dimming scrim
 * - Viewport-wide dimming covering sidebar, topbar, and main content
 * - Background scroll lock with scrollbar jump compensation
 * - Shared entrance (250ms) and exit (200ms) animations
 * - Keyboard accessibility: focus trap, Escape key, focus restoration
 * - Protection of unsaved form data
 * - Strictly NO BOLD FONTS (maximum font-weight: 500)
 * ============================================================
 */

(function (window, document) {
  "use strict";
  if (window.NGIS_MODAL) return;

  var activeModals = [];
  var scrollbarWidth = null;
  var savedScrollY = 0;

  function restoreFocus(entry, wasTop) {
    if (!wasTop || !entry.returnFocus || entry.returnFocus.isConnected === false) return;
    if (typeof entry.returnFocus.focus !== 'function') return;
    try { entry.returnFocus.focus({preventScroll: true}); }
    catch (_) { try { entry.returnFocus.focus(); } catch (_ignored) {} }
  }

  function getScrollbarWidth() {
    if (scrollbarWidth !== null) return scrollbarWidth;
    var outer = document.createElement("div");
    outer.style.visibility = "hidden";
    outer.style.overflow = "scroll";
    outer.style.msOverflowStyle = "scrollbar";
    document.body.appendChild(outer);
    var inner = document.createElement("div");
    outer.appendChild(inner);
    scrollbarWidth = outer.offsetWidth - inner.offsetWidth;
    outer.parentNode.removeChild(outer);
    return scrollbarWidth;
  }

  function lockScroll() {
    if (activeModals.length > 0) return; // acquired before adding the entry
    savedScrollY = window.scrollY || window.pageYOffset || 0;
    var sbWidth = getScrollbarWidth();
    var hasScrollbar = window.innerWidth > document.documentElement.clientWidth;

    document.documentElement.classList.add("ngis-modal-open");
    document.body.classList.add("ngis-modal-open");
    if (window.NGIS_SCROLL_LOCK) window.NGIS_SCROLL_LOCK.acquire("modal-system");
    else if (window.NGIS_MODAL_LOCK) window.NGIS_MODAL_LOCK.lock();
    if (hasScrollbar && sbWidth > 0) {
      document.body.style.paddingRight = sbWidth + "px";
    }
  }

  function unlockScroll() {
    if (activeModals.length > 0) return; // other modals still open
    document.documentElement.classList.remove("ngis-modal-open");
    document.body.classList.remove("ngis-modal-open");
    document.body.style.paddingRight = "";
    if (window.NGIS_SCROLL_LOCK) window.NGIS_SCROLL_LOCK.release("modal-system");
    else if (window.NGIS_MODAL_LOCK) window.NGIS_MODAL_LOCK.unlock();
    if (typeof savedScrollY === "number" && savedScrollY > 0) {
      window.scrollTo(0, savedScrollY);
    }
  }

  function getFocusableElements(container) {
    if (!container) return [];
    var selectors = [
      'a[href]',
      'button:not([disabled])',
      'input:not([disabled]):not([type="hidden"])',
      'select:not([disabled])',
      'textarea:not([disabled])',
      '[tabindex]:not([tabindex="-1"])'
    ];
    var nodes = Array.prototype.slice.call(container.querySelectorAll(selectors.join(',')));
    return nodes.filter(function (el) {
      return el.offsetWidth > 0 || el.offsetHeight > 0 || el === document.activeElement;
    });
  }

  function handleTabKey(e, modalBox) {
    var focusables = getFocusableElements(modalBox);
    if (!focusables.length) {
      e.preventDefault();
      return;
    }
    var first = focusables[0];
    var last = focusables[focusables.length - 1];

    if (e.shiftKey) {
      if (document.activeElement === first || !modalBox.contains(document.activeElement)) {
        e.preventDefault();
        last.focus();
      }
    } else {
      if (document.activeElement === last || !modalBox.contains(document.activeElement)) {
        e.preventDefault();
        first.focus();
      }
    }
  }

  function snapshotForm(modalBox) {
    if (!modalBox) return;
    var inputs = modalBox.querySelectorAll('input:not([type="hidden"]):not([type="button"]):not([type="submit"]), textarea, select');
    for (var i = 0; i < inputs.length; i++) {
      var inp = inputs[i];
      if (inp.type === 'checkbox' || inp.type === 'radio') {
        inp.setAttribute('data-initial-checked', inp.checked ? '1' : '0');
      } else {
        inp.setAttribute('data-initial-val', inp.value || '');
      }
    }
  }

  function isFormDirty(modalBox) {
    if (!modalBox) return false;
    var inputs = modalBox.querySelectorAll('input:not([type="hidden"]):not([type="button"]):not([type="submit"]), textarea, select');
    for (var i = 0; i < inputs.length; i++) {
      var inp = inputs[i];
      if (inp.type === 'checkbox' || inp.type === 'radio') {
        var initChecked = inp.getAttribute('data-initial-checked');
        if (initChecked !== null) {
          if ((inp.checked ? '1' : '0') !== initChecked) return true;
        } else if (inp.checked !== inp.defaultChecked) {
          return true;
        }
      } else {
        var initVal = inp.getAttribute('data-initial-val');
        if (initVal !== null) {
          if (inp.value !== initVal) return true;
        } else if (inp.tagName === 'SELECT') {
          // select without snapshot is not dirty by default
          continue;
        } else {
          var def = inp.defaultValue || '';
          if (inp.value !== def && inp.value.trim() !== '') return true;
        }
      }
    }
    return false;
  }

  var NGISModalSystem = {
    /**
     * Mounts and animates an existing or newly created modal backdrop
     */
    open: function (backdropEl, options) {
      if (!backdropEl) return;
      if (activeModals.some(function (entry) { return entry.backdrop === backdropEl; })) return;
      options = options || {};

      var returnFocus = document.activeElement;

      // Ensure backdrop is direct child of body so it is never trapped
      if (backdropEl.parentNode !== document.body) {
        document.body.appendChild(backdropEl);
      }

      backdropEl.classList.add("ngis-modal-backdrop-root");
      if (backdropEl.hidden) {
        options._wasHidden = true;
        backdropEl.hidden = false;
      }
      var modalBox = options.box ||
        backdropEl.querySelector('.ngis-modal-panel, .smx-modal, .rp-modal, .ngis-modal, .ngis-modal-box, .id-modal-container, .modal, .inc-modal-card, [role="dialog"]:not(.ngis-modal-backdrop-root)');
      if (modalBox) {
        modalBox.classList.add("ngis-modal-box-root");
        snapshotForm(modalBox);
      }

      lockScroll();
      activeModals.push({ backdrop: backdropEl, box: modalBox, options: options, returnFocus: returnFocus });

      // Trigger smooth entrance animation with NGIS_MOTION or CSS fallback
      backdropEl.classList.remove("ngis-modal-exit");
      backdropEl.classList.add("ngis-modal-enter");

      if (window.NGIS_MOTION && typeof window.NGIS_MOTION.modalEnter === 'function') {
        window.NGIS_MOTION.modalEnter(backdropEl, modalBox, function () {
          backdropEl.classList.add("ngis-modal-active");
          backdropEl.classList.remove("ngis-modal-enter");
        });
      } else {
        void backdropEl.offsetWidth;
        requestAnimationFrame(function () {
          backdropEl.classList.add("ngis-modal-active");
          backdropEl.classList.remove("ngis-modal-enter");
        });
      }

      // Focus policy: NEVER auto-focus inputs on touch/mobile devices —
      // it needlessly pops the on-screen keyboard over the just-opened form.
      if (modalBox) {
        var isTouch = window.matchMedia &&
          window.matchMedia("(pointer: coarse)").matches;
        var focusables = getFocusableElements(modalBox);
        var firstInput = modalBox.querySelector('input:not([type="hidden"]), select, textarea');
        if (options.autoFocus === false) {
          // explicit opt-out: focus nothing (caller manages focus)
        } else if (firstInput && !options.noAutoFocus && !isTouch) {
          firstInput.focus();
        } else if (focusables.length && !isTouch) {
          focusables[0].focus();
        }
      }
    },

    /**
     * Gracefully closes and animates out the modal
     */
    close: function (backdropEl, force) {
      if (!backdropEl && activeModals.length > 0) {
        backdropEl = activeModals[activeModals.length - 1].backdrop;
      }
      if (!backdropEl) return;

      var entryIdx = -1;
      for (var i = 0; i < activeModals.length; i++) {
        if (activeModals[i].backdrop === backdropEl) {
          entryIdx = i;
          break;
        }
      }
      var entry = entryIdx !== -1 ? activeModals[entryIdx] : null;
      if (!entry || entry.closing) return;
      if (entry.options.canClose && !entry.options.canClose()) return;

      // Check for unsaved dirty changes if not forced
      if (!force && entry && entry.options && entry.options.confirmUnsaved && entry.box && isFormDirty(entry.box)) {
        if (window.NGIS_UX && typeof window.NGIS_UX.confirm === "function") {
          window.NGIS_UX.confirm({
            title: "Discard Unsaved Changes?",
            description: "You have unsaved edits in this form. Closing will discard your pending modifications.",
            consequence: "Unsaved form data will be permanently discarded.",
            confirmLabel: "Discard Changes",
            cancelLabel: "Keep Editing",
            isDestructive: true,
            isRecoverable: false,
            icon: "exclamation-triangle"
          }).then(function (confirmed) {
            if (confirmed) {
              NGISModalSystem.close(backdropEl, true);
            }
          });
          return;
        } else {
          var leave = window.confirm("You have unsaved changes in this form. Discard changes and close?");
          if (!leave) return;
        }
      }

      entry.closing = true; // Keep the lock until the exit animation completes.

      backdropEl.classList.remove("ngis-modal-active");
      backdropEl.classList.add("ngis-modal-exit");

      var cleanup = function () {
        var currentIdx = activeModals.indexOf(entry);
        var wasTop = currentIdx !== -1 && currentIdx === activeModals.length - 1;
        if (currentIdx !== -1) activeModals.splice(currentIdx, 1);
        if (backdropEl && backdropEl.parentNode && !(entry && entry.options && entry.options.persist)) {
          backdropEl.parentNode.removeChild(backdropEl);
        } else if (entry && entry.options && entry.options.persist) {
          // Declarative static modals stay in the DOM — caller hides them
          backdropEl.classList.remove("ngis-modal-exit");
          backdropEl.classList.remove("ngis-modal-active");
          if (entry.options._wasHidden) backdropEl.hidden = true;
          if (typeof entry.options.onPersistClosed === "function") {
            entry.options.onPersistClosed(backdropEl);
          }
        }
        unlockScroll();

        // Restore focus
        restoreFocus(entry, wasTop);
      };

      if (window.NGIS_MOTION && typeof window.NGIS_MOTION.modalExit === 'function') {
        window.NGIS_MOTION.modalExit(backdropEl, entry ? entry.box : null, cleanup);
      } else {
        var prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        var duration = prefersReducedMotion ? 0 : 200;
        setTimeout(cleanup, duration);
      }
    },

  /**
   * Helper to check if any modal is currently open
   */
  isOpen: function () {
    return activeModals.length > 0;
  },

  /**
   * adopt() — register a page-managed animated overlay with the shared
   * system WITHOUT surrendering animation control. The page keeps its own
   * open/close classes; NGIS_MODAL supplies scroll lock, focus trap,
   * Escape handling and focus restoration.
   * Returns an adapter; call adapter.release() when the overlay closes.
   */
  adopt: function (backdropEl, options) {
    if (!backdropEl) return null;
    var existing = activeModals.find(function (entry) { return entry.backdrop === backdropEl; });
    if (existing && existing.adapter) return existing.adapter;
    options = options || {};
    var returnFocus = document.activeElement;
    var modalBox = options.box ||
      backdropEl.querySelector('.ngis-modal-panel, .smx-modal, .rp-modal, .ngis-modal, .ngis-modal-box, .id-modal-container, .modal, .inc-modal-card, [role="dialog"]:not(.ngis-modal-backdrop-root)');
    if (modalBox) snapshotForm(modalBox);
    lockScroll();
    var entry = { backdrop: backdropEl, box: modalBox, options: options, adopted: true, returnFocus: returnFocus };
    activeModals.push(entry);
    var released = false;
    entry.adapter = {
      entry: entry,
      release: function (releaseOptions) {
        if (released) return;
        released = true;
        var idx = activeModals.indexOf(entry);
        var wasTop = idx !== -1 && idx === activeModals.length - 1;
        if (idx !== -1) activeModals.splice(idx, 1);
        unlockScroll();
        if (!releaseOptions || releaseOptions.restoreFocus !== false) restoreFocus(entry, wasTop);
      },
      box: modalBox
    };
    return entry.adapter;
  },

  /** Preserve live dialogs on resume; release only disconnected/hidden entries. */
  reconcile: function () {
    var previousCount = activeModals.length;
    activeModals = activeModals.filter(function (entry) {
      var style = window.getComputedStyle(entry.backdrop);
      return entry.backdrop.isConnected && !entry.backdrop.hidden &&
        style.display !== 'none' && style.visibility !== 'hidden';
    });
    if (previousCount && !activeModals.length) unlockScroll();
    else if (activeModals.length && window.NGIS_SCROLL_LOCK) {
      // pagehide releases the viewport before bfcache suspension. The retained
      // dialog stack must own it again when the page is restored.
      window.NGIS_SCROLL_LOCK.acquire('modal-system');
    }
  },

    /**
     * Top-most modal backdrop element
     */
    current: function () {
      return activeModals.length ? activeModals[activeModals.length - 1].backdrop : null;
    }
  };

  // Global keydown handler: Tab trapping & Escape to close
  document.addEventListener("keydown", function (e) {
    if (!activeModals.length) return;
    var current = activeModals[activeModals.length - 1];

    if (e.key === "Tab") {
      handleTabKey(e, current.box || current.backdrop);
    } else if (e.key === "Escape") {
      // Don't close if disabled in options
      if (current.options && current.options.disableEsc) return;
      e.preventDefault();
      if (current.adopted) {
        // Page-managed overlay: delegate to its own close routine
        if (typeof current.options.onEscape === "function") {
          current.options.onEscape(current.backdrop);
        } else {
          var closerBtn = (current.box || current.backdrop).querySelector("[data-modal-close]");
          if (closerBtn) closerBtn.click();
        }
      } else {
        NGISModalSystem.close(current.backdrop, false);
      }
    }
  });

  /* ── Global auto-discovery (declarative modals) ─────────────────────────
     Every page can wire popups without custom JS:
       <button data-modal-open="#id-of-overlay">…</button>
       <div id="id-of-overlay" class="ngis-modal-backdrop-root" hidden>
         … <button data-modal-close>…</button> …
       </div>
     Static overlays are adopted with persist:true (never removed from DOM),
     scrolled-lock and focus-trap included. */
  function bindDocument() {
    if (bindDocument._done) return;
    bindDocument._done = true;

    document.addEventListener("click", function (e) {
      var opener = e.target.closest ? e.target.closest("[data-modal-open]") : null;
      if (opener) {
        var sel = opener.getAttribute("data-modal-open");
        var target = sel && document.querySelector(sel);
        if (target) {
          e.preventDefault();
          NGISModalSystem.open(target, {
            persist: true,
            noAutoFocus: true,
            confirmUnsaved: target.hasAttribute("data-modal-unsaved")
          });
          return;
        }
      }
      var closer = e.target.closest ? e.target.closest("[data-modal-close]") : null;
      if (closer) {
        var overlay = closer.closest(".ngis-modal-backdrop-root");
        if (overlay && NGISModalSystem.isOpen()) {
          e.preventDefault();
          NGISModalSystem.close(overlay);
        }
      }
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindDocument);
  } else {
    bindDocument();
  }

  window.NGIS_MODAL = NGISModalSystem;

  // A desktop workspace panel becomes a dialog only at mobile/tablet widths.
  // Move it outside transformed/overflow ancestors while it covers the viewport,
  // and return it to its exact grid slot on close or when resizing to desktop.
  var panels = new Map();
  function syncPanel(state) {
    var panel = state.panel;
    var mobile = window.innerWidth <= 1024;
    if (mobile && !state.adapter) {
      state.marker = document.createComment('ngis-panel-position');
      panel.parentNode.insertBefore(state.marker, panel);
      document.body.appendChild(panel);
      panel.setAttribute('role', 'dialog');
      panel.setAttribute('aria-modal', 'true');
      state.adapter = NGISModalSystem.adopt(panel, {box: panel, onEscape: state.onEscape});
    } else if (!mobile && state.adapter) {
      restorePanel(state, false);
    }
    document.body.classList.toggle('tp-panel-open', Array.from(panels.values()).some(function (item) { return !!item.adapter; }));
  }
  function restorePanel(state, restoreOpenerFocus) {
    if (state.marker && state.marker.parentNode) {
      state.marker.parentNode.insertBefore(state.panel, state.marker);
      state.marker.remove();
    }
    state.marker = null;
    if (state.role === null) state.panel.removeAttribute('role');
    else state.panel.setAttribute('role', state.role);
    if (state.ariaModal === null) state.panel.removeAttribute('aria-modal');
    else state.panel.setAttribute('aria-modal', state.ariaModal);
    if (state.adapter) state.adapter.release({restoreFocus: restoreOpenerFocus !== false});
    state.adapter = null;
  }
  window.NGIS_PANEL = {
    open: function (panel, options) {
      if (!panel || panels.has(panel)) return;
      var state = {panel: panel, role: panel.getAttribute('role'), ariaModal: panel.getAttribute('aria-modal'), onEscape: options && options.onEscape};
      panels.set(panel, state);
      syncPanel(state);
    },
    close: function (panel) {
      var state = panels.get(panel);
      if (!state) return;
      panels.delete(panel);
      restorePanel(state);
      document.body.classList.toggle('tp-panel-open', Array.from(panels.values()).some(function (item) { return !!item.adapter; }));
    }
  };
  window.addEventListener('resize', function () { panels.forEach(syncPanel); });
  window.addEventListener('pageshow', function () { NGISModalSystem.reconcile(); });
  document.addEventListener('ngis:page-destroy', function () {
    Array.from(panels.keys()).forEach(function (panel) { window.NGIS_PANEL.close(panel); });
    NGISModalSystem.reconcile();
  });
  if (window.visualViewport) {
    var syncViewport = function () {
      document.documentElement.style.setProperty('--ngis-overlay-height', window.visualViewport.height + 'px');
      document.documentElement.style.setProperty('--ngis-overlay-top', window.visualViewport.offsetTop + 'px');
    };
    window.visualViewport.addEventListener('resize', syncViewport);
    window.visualViewport.addEventListener('scroll', syncViewport);
    syncViewport();
  }

})(window, document);
