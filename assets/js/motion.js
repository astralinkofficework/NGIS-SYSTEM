/**
 * ============================================================================
 * NGIS-SYSTEM — GLOBAL MOTION DESIGN, ANIMATION & MICRO-INTERACTION ENGINE
 * Enterprise School Management System · 2026
 *
 * Integrates official GSAP (Core, Flip, Draggable, Inertia, CustomEase, ScrollTo)
 * with GPU-accelerated CSS fallbacks.
 *
 * Core Features:
 *  1. Physical press feedback (scale: 0.97 with spring recovery)
 *  2. Card hover interactions are intentionally inert (no lift, scale or shadow)
 *  3. Scale-from-0.97 entrances (modals, dropdowns, popovers, context menus)
 *  4. Directional slide animations (sidebars, mobile drawers, bottom sheets)
 *  5. Smooth automatic height transitions for collapsible groups
 *  6. Horizontal error shake (3-5px over 300ms) with message pairing
 *  7. Intelligent tooltip delays (350ms first, 0ms warm group, 100ms exit)
 *  8. Velocity-based springs and subtle rubber-banding
 *  9. Animated success feedback (crisp vector checkmark draw)
 * 10. Strict accessibility & prefers-reduced-motion compliance
 * ============================================================================
 */

(function (window, document) {
  "use strict";

  // Prevent duplicate initialization
  if (window.NGIS_MOTION && window.NGIS_MOTION._initialized) return;

  /* ── 1. MOTION DESIGN TOKENS (Mirrored from CSS Custom Properties) ── */
  var TOKENS = {
    duration: {
      immediate: 0.1,    // 100ms
      press: 0.1,        // 100ms
      hover: 0.175,      // 175ms
      leave: 0.22,       // 220ms
      selection: 0.2,    // 200ms
      tooltip: 0.12,     // 120ms
      dropdown: 0.175,   // 175ms
      modalEnter: 0.25,  // 250ms
      modalExit: 0.20,   // 200ms
      sidebar: 0.27,     // 270ms
      height: 0.22,      // 220ms
      shake: 0.3,        // 300ms
      success: 0.4       // 400ms
    },
    scale: {
      press: 0.97,
      cardPress: 0.975,
      entrance: 0.975,
      cardLift: 1.01
    },
    liftY: -3,
    cursorMaxPx: 2.5,
    cursorMaxYPx: 2.0,
    ease: {
      out: "power2.out",
      in: "power2.in",
      spring: "power2.out",
      sharp: "power3.out"
    }
  };

  /* ── 2. ACCESSIBILITY CHECK (Prefers-Reduced-Motion) ── */
  function prefersReducedMotion() {
    try {
      return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    } catch (e) {
      return false;
    }
  }

  /* ── 3. DYNAMIC GSAP LOADER & VENDOR REGISTRATION ── */
  var gsapReady = false;
  var gsapQueue = [];
  var gsapLoadStarted = false;

  function onGSAPReady(fn) {
    if (gsapReady && window.gsap) {
      fn(window.gsap);
    } else {
      gsapQueue.push(fn);
      ensureGSAP();
    }
  }

  /* Lazy GSAP: nothing on any page registers GSAP callbacks up-front, and
     every consumer of window.gsap is feature-guarded with a CSS fallback,
     so the 172KB core + 6 plugins are only fetched when something actually
     asks for them. Previously this fired eagerly on every page load. */
  function ensureGSAP() {
    if (gsapReady || gsapLoadStarted) return;
    gsapLoadStarted = true;
    initGSAP();
  }

  function flushGSAPQueue() {
    gsapReady = true;
    while (gsapQueue.length) {
      var fn = gsapQueue.shift();
      try { fn(window.gsap); } catch (err) { console.warn("[NGIS Motion] Queue error:", err); }
    }
  }

  function resolveScriptPath(relPath) {
    // Determine relative depth to assets/
    var scripts = document.querySelectorAll("script[src]");
    var prefix = "";
    for (var i = 0; i < scripts.length; i++) {
      var src = scripts[i].getAttribute("src") || "";
      if (src.indexOf("assets/") !== -1) {
        prefix = src.substring(0, src.indexOf("assets/"));
        break;
      }
    }
    return prefix + relPath;
  }

  function loadVendorScript(src, cb) {
    var s = document.createElement("script");
    s.src = resolveScriptPath(src);
    s.async = false;
    s.onload = function () { cb(null); };
    s.onerror = function (e) { cb(e); };
    document.head.appendChild(s);
  }

  function initGSAP() {
    if (window.gsap) {
      registerPlugins();
      flushGSAPQueue();
      return;
    }

    // Load GSAP Core
    loadVendorScript("assets/vendor/gsap/gsap.min.js", function (err) {
      if (err) {
        console.warn("[NGIS Motion] Local GSAP vendor failed to load; using native CSS transitions fallback.");
        return;
      }

      // Load plugins sequentially or in parallel
      var plugins = [
        "assets/vendor/gsap/Flip.min.js",
        "assets/vendor/gsap/CustomEase.min.js",
        "assets/vendor/gsap/ScrollToPlugin.min.js",
        "assets/vendor/gsap/Draggable.min.js",
        "assets/vendor/gsap/InertiaPlugin.min.js",
        "assets/vendor/gsap/Observer.min.js"
      ];

      var loaded = 0;
      plugins.forEach(function (path) {
        loadVendorScript(path, function () {
          loaded++;
          if (loaded === plugins.length) {
            registerPlugins();
            flushGSAPQueue();
          }
        });
      });
    });
  }

  function registerPlugins() {
    if (!window.gsap) return;
    try {
      var pluginsToRegister = [];
      if (window.Flip) pluginsToRegister.push(window.Flip);
      if (window.CustomEase) pluginsToRegister.push(window.CustomEase);
      if (window.ScrollToPlugin) pluginsToRegister.push(window.ScrollToPlugin);
      if (window.Draggable) pluginsToRegister.push(window.Draggable);
      if (window.InertiaPlugin) pluginsToRegister.push(window.InertiaPlugin);
      if (window.Observer) pluginsToRegister.push(window.Observer);

      if (pluginsToRegister.length) {
        window.gsap.registerPlugin.apply(window.gsap, pluginsToRegister);
      }

      // Create Custom Eases matching Apple / Linear motion standards
      if (window.CustomEase) {
        window.CustomEase.create("ngisDecel", "M0,0 C0.16,1 0.3,1 1,1");
        window.CustomEase.create("ngisSpring", "M0,0 C0.34,1.4 0.64,1 1,1");
        window.CustomEase.create("ngisAccel", "M0,0 C0.4,0 1,1 1,1");
        TOKENS.ease.out = "ngisDecel";
        TOKENS.ease.spring = "ngisSpring";
        TOKENS.ease.in = "ngisAccel";
      }
    } catch (e) {
      console.warn("[NGIS Motion] Plugin registration note:", e);
    }
  }

  /* ── 4. PHYSICAL BUTTON / CONTROL PRESS FEEDBACK ── */
  /* Coordinated with CSS interactions.css (--ngis-lift-s / :active / .ngis-is-pressed)
     so inline style.transform never overrides CSS hover lift or card transforms. */
  function pressFeedback(el) {
    if (!el || prefersReducedMotion() || el.matches(".no-motion, [data-motion='false']")) return;
    if (el.disabled || el.getAttribute("aria-disabled") === "true" || el.classList.contains("disabled") || el.classList.contains("is-disabled")) return;
    el.classList.add("ngis-is-pressed");
  }

  function releaseFeedback(el) {
    if (!el) return;
    el.classList.remove("ngis-is-pressed");
  }

  /* ── 5. INTERACTIVE CARD HOVER & SMOOTH LERP CURSOR MOVEMENT (2-3px) ── */
  function supportsFineHover() {
    try {
      return Boolean(window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches);
    } catch (e) {
      return false;
    }
  }

  function isDisabledEl(el) {
    return !el || el.disabled || el.getAttribute("aria-disabled") === "true" || el.classList.contains("disabled") || el.classList.contains("is-disabled");
  }

  var activeCursorMap = typeof Map !== "undefined" ? new Map() : null;
  var cursorLerpRaf = 0;

  function stepCursorLerp() {
    cursorLerpRaf = 0;
    if (!activeCursorMap || !activeCursorMap.size) return;
    var keepGoing = false;
    activeCursorMap.forEach(function (state, card) {
      if (!card || !card.isConnected) {
        activeCursorMap.delete(card);
        return;
      }
      state.curX += (state.tx - state.curX) * 0.26;
      state.curY += (state.ty - state.curY) * 0.26;
      if (Math.abs(state.tx - state.curX) < 0.03) state.curX = state.tx;
      if (Math.abs(state.ty - state.curY) < 0.03) state.curY = state.ty;
      card.style.setProperty("--ngis-mx", state.curX.toFixed(2) + "px");
      card.style.setProperty("--ngis-my", state.curY.toFixed(2) + "px");
      if (state.curX !== state.tx || state.curY !== state.ty) {
        keepGoing = true;
      } else if (!state.active && state.tx === 0 && state.ty === 0) {
        activeCursorMap.delete(card);
      }
    });
    if (keepGoing && activeCursorMap.size) {
      cursorLerpRaf = window.requestAnimationFrame(stepCursorLerp);
    }
  }

  function ensureCursorLoop() {
    if (!cursorLerpRaf && window.requestAnimationFrame) {
      cursorLerpRaf = window.requestAnimationFrame(stepCursorLerp);
    }
  }

  function cardHoverEnter(card) {
    if (!card || prefersReducedMotion() || !supportsFineHover() || isDisabledEl(card)) return;
    if (card.matches(".no-motion, [data-motion='false']")) return;
    card.classList.add("ngis-is-hovered");
    if (activeCursorMap && !activeCursorMap.has(card)) {
      activeCursorMap.set(card, { curX: 0, curY: 0, tx: 0, ty: 0, active: true });
    } else if (activeCursorMap && activeCursorMap.has(card)) {
      activeCursorMap.get(card).active = true;
    }
  }

  function cardHoverMove(card, clientX, clientY) {
    if (!card || prefersReducedMotion() || !supportsFineHover() || isDisabledEl(card)) return;
    if (card.matches(".no-motion, [data-motion='false']")) return;
    var rect = card.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    var nx = Math.max(-1, Math.min(1, ((clientX - rect.left) / rect.width - 0.5) * 2));
    var ny = Math.max(-1, Math.min(1, ((clientY - rect.top) / rect.height - 0.5) * 2));
    var tx = nx * TOKENS.cursorMaxPx;
    var ty = ny * TOKENS.cursorMaxYPx;
    if (activeCursorMap && window.requestAnimationFrame) {
      var st = activeCursorMap.get(card) || { curX: 0, curY: 0, tx: 0, ty: 0, active: true };
      st.tx = tx;
      st.ty = ty;
      st.active = true;
      activeCursorMap.set(card, st);
      ensureCursorLoop();
    } else {
      card.style.setProperty("--ngis-mx", tx.toFixed(2) + "px");
      card.style.setProperty("--ngis-my", ty.toFixed(2) + "px");
    }
  }

  function cardHoverLeave(card) {
    if (!card) return;
    card.classList.remove("ngis-is-hovered", "ngis-is-pressed");
    if (activeCursorMap && window.requestAnimationFrame && card.isConnected && !prefersReducedMotion()) {
      var st = activeCursorMap.get(card);
      if (st) {
        st.tx = 0;
        st.ty = 0;
        st.active = false;
        ensureCursorLoop();
        return;
      }
    }
    if (card.style) {
      card.style.setProperty("--ngis-mx", "0px");
      card.style.setProperty("--ngis-my", "0px");
    }
  }

  /* ── 6. ERROR SHAKE ANIMATION ── */
  function errorShake(el, options) {
    if (!el) return;
    options = options || {};
    var distance = options.distance || 4; // 3-5px
    var duration = options.duration || TOKENS.duration.shake;

    // Accessibility: Reduced motion replaces shake with subtle highlight pulse
    if (prefersReducedMotion()) {
      el.classList.add("ngis-error-static");
      setTimeout(function () { el.classList.remove("ngis-error-static"); }, 400);
      return;
    }

    if (window.gsap) {
      var tl = window.gsap.timeline({
        onComplete: function () {
          window.gsap.set(el, { clearProps: "x" });
          if (options.onComplete) options.onComplete();
        }
      });
      tl.to(el, { x: -distance, duration: duration * 0.2, ease: "power1.out" })
        .to(el, { x: distance, duration: duration * 0.2, ease: "power1.inOut" })
        .to(el, { x: -distance * 0.7, duration: duration * 0.2, ease: "power1.inOut" })
        .to(el, { x: distance * 0.7, duration: duration * 0.2, ease: "power1.inOut" })
        .to(el, { x: 0, duration: duration * 0.2, ease: "power1.in" });
    } else {
      el.classList.add("ngis-shake");
      setTimeout(function () {
        el.classList.remove("ngis-shake");
        if (options.onComplete) options.onComplete();
      }, 320);
    }
  }

  /* ── 7. SCALE FROM 0.97 ENTRANCE (Modals, Dropdowns, Popovers) ── */
  function scaleEntrance(el, options) {
    if (!el) return;
    options = options || {};
    var startScale = options.scale || TOKENS.scale.entrance;
    var duration = options.duration || TOKENS.duration.dropdown;
    var startY = options.y !== undefined ? options.y : 6;

    if (prefersReducedMotion()) {
      el.style.opacity = "1";
      el.style.transform = "none";
      if (options.onComplete) options.onComplete();
      return;
    }

    if (window.gsap) {
      window.gsap.fromTo(el,
        { scale: startScale, y: startY, opacity: 0 },
        {
          scale: 1.0,
          y: 0,
          opacity: 1,
          duration: duration,
          ease: TOKENS.ease.out,
          overwrite: "auto",
          clearProps: options.clearProps !== false ? "transform" : "",
          onComplete: options.onComplete
        }
      );
    } else {
      el.style.opacity = "0";
      el.style.transform = "scale(" + startScale + ") translateY(" + startY + "px)";
      void el.offsetWidth;
      el.style.transition = "opacity " + (duration * 1000) + "ms cubic-bezier(0.16, 1, 0.3, 1), transform " + (duration * 1000) + "ms cubic-bezier(0.16, 1, 0.3, 1)";
      el.style.opacity = "1";
      el.style.transform = "scale(1) translateY(0)";
      if (options.onComplete) setTimeout(options.onComplete, duration * 1000);
    }
  }

  function scaleExit(el, options) {
    if (!el) return;
    options = options || {};
    var endScale = options.scale || TOKENS.scale.entrance;
    var duration = options.duration || TOKENS.duration.modalExit;
    var endY = options.y !== undefined ? options.y : 6;

    if (prefersReducedMotion()) {
      el.style.opacity = "0";
      if (options.onComplete) options.onComplete();
      return;
    }

    if (window.gsap) {
      window.gsap.to(el, {
        scale: endScale,
        y: endY,
        opacity: 0,
        duration: duration,
        ease: TOKENS.ease.in,
        overwrite: "auto",
        onComplete: options.onComplete
      });
    } else {
      el.style.transition = "opacity " + (duration * 1000) + "ms cubic-bezier(0.4, 0, 1, 1), transform " + (duration * 1000) + "ms cubic-bezier(0.4, 0, 1, 1)";
      el.style.opacity = "0";
      el.style.transform = "scale(" + endScale + ") translateY(" + endY + "px)";
      if (options.onComplete) setTimeout(options.onComplete, duration * 1000);
    }
  }

  /* ── 8. MODAL COORDINATED TIMELINE (Backdrop + Box) ── */
  function modalEnter(backdropEl, boxEl, onComplete) {
    if (!backdropEl) return;
    boxEl = boxEl || backdropEl.querySelector(".smx-modal, .rp-modal, .ngis-modal, .ngis-modal-box, .modal-box, [role='dialog']");

    if (prefersReducedMotion()) {
      backdropEl.style.opacity = "1";
      if (boxEl) {
        boxEl.style.opacity = "1";
        boxEl.style.transform = "none";
      }
      if (onComplete) onComplete();
      return;
    }

    if (window.gsap) {
      var tl = window.gsap.timeline({ onComplete: onComplete });
      tl.fromTo(backdropEl,
        { opacity: 0 },
        { opacity: 1, duration: TOKENS.duration.modalEnter, ease: "power1.out" },
        0
      );
      if (boxEl) {
        tl.fromTo(boxEl,
          { scale: TOKENS.scale.entrance, y: 12, opacity: 0 },
          { scale: 1.0, y: 0, opacity: 1, duration: TOKENS.duration.modalEnter, ease: TOKENS.ease.out },
          0
        );
      }
    } else {
      scaleEntrance(boxEl, { duration: TOKENS.duration.modalEnter, onComplete: onComplete });
    }
  }

  function modalExit(backdropEl, boxEl, onComplete) {
    if (!backdropEl) return;
    boxEl = boxEl || backdropEl.querySelector(".smx-modal, .rp-modal, .ngis-modal, .ngis-modal-box, .modal-box, [role='dialog']");

    if (prefersReducedMotion()) {
      backdropEl.style.opacity = "0";
      if (onComplete) onComplete();
      return;
    }

    if (window.gsap) {
      var tl = window.gsap.timeline({ onComplete: onComplete });
      if (boxEl) {
        tl.to(boxEl, { scale: TOKENS.scale.entrance, y: 8, opacity: 0, duration: TOKENS.duration.modalExit, ease: TOKENS.ease.in }, 0);
      }
      tl.to(backdropEl, { opacity: 0, duration: TOKENS.duration.modalExit, ease: "power1.in" }, 0);
    } else {
      scaleExit(boxEl, { duration: TOKENS.duration.modalExit, onComplete: onComplete });
    }
  }

  /* ── 9. SMOOTH AUTOMATIC HEIGHT (Collapsible Groups / Accordions) ── */
  function expandHeight(el, isOpening, onComplete) {
    if (!el) return;
    if (prefersReducedMotion()) {
      el.style.height = isOpening ? "auto" : "0px";
      el.style.overflow = isOpening ? "visible" : "hidden";
      if (onComplete) onComplete();
      return;
    }

    if (isOpening) {
      el.style.display = "block";
      el.style.height = "auto";
      var targetH = el.scrollHeight;
      el.style.height = "0px";
      el.style.overflow = "hidden";

      if (window.gsap) {
        window.gsap.to(el, {
          height: targetH,
          duration: TOKENS.duration.height,
          ease: TOKENS.ease.out,
          overwrite: "auto",
          onComplete: function () {
            el.style.height = "auto";
            el.style.overflow = "";
            if (onComplete) onComplete();
          }
        });
      } else {
        void el.offsetWidth;
        el.style.transition = "height " + (TOKENS.duration.height * 1000) + "ms cubic-bezier(0.16, 1, 0.3, 1)";
        el.style.height = targetH + "px";
        setTimeout(function () {
          el.style.height = "auto";
          el.style.overflow = "";
          if (onComplete) onComplete();
        }, TOKENS.duration.height * 1000);
      }
    } else {
      var currentH = el.offsetHeight;
      el.style.height = currentH + "px";
      el.style.overflow = "hidden";

      if (window.gsap) {
        window.gsap.to(el, {
          height: 0,
          duration: TOKENS.duration.height * 0.85,
          ease: TOKENS.ease.in,
          overwrite: "auto",
          onComplete: function () {
            el.style.display = "none";
            if (onComplete) onComplete();
          }
        });
      } else {
        void el.offsetWidth;
        el.style.transition = "height " + (TOKENS.duration.height * 850) + "ms cubic-bezier(0.4, 0, 1, 1)";
        el.style.height = "0px";
        setTimeout(function () {
          el.style.display = "none";
          if (onComplete) onComplete();
        }, TOKENS.duration.height * 850);
      }
    }
  }

  /* ── 10. TOOLTIP DECOMMISSIONED (Zero Hover Popups) ── */
  function showTooltip() {}
  function hideTooltip() {}

  /* ── 11. ANIMATED SUCCESS CONFIRMATION ── */
  function showSuccessFeedback(container, message, onComplete) {
    if (!container) container = document.body;
    var el = document.createElement("div");
    el.className = "ngis-success-toast";
    el.innerHTML =
      '<div class="ngis-success-pill">' +
        '<svg class="ngis-success-checkmark" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">' +
          '<path class="ngis-check-path" d="M20 6L9 17L4 12"></path>' +
        '</svg>' +
        '<span class="ngis-success-text">' + (message || "Operation Completed Successfully") + '</span>' +
      '</div>';
    document.body.appendChild(el);

    scaleEntrance(el, { duration: 0.25, y: 8, scale: 0.96 });

    // Animate checkmark draw
    var path = el.querySelector(".ngis-check-path");
    if (path) {
      var len = path.getTotalLength ? path.getTotalLength() : 30;
      path.style.strokeDasharray = len;
      path.style.strokeDashoffset = len;
      path.getBoundingClientRect(); // reflow
      path.style.transition = "stroke-dashoffset 280ms cubic-bezier(0.16, 1, 0.3, 1) 120ms";
      path.style.strokeDashoffset = "0";
    }

    setTimeout(function () {
      scaleExit(el, {
        duration: 0.2,
        y: -4,
        onComplete: function () {
          if (el.parentNode) el.parentNode.removeChild(el);
          if (onComplete) onComplete();
        }
      });
    }, 2400);
  }

  /* ── 12. GLOBAL EVENT DELEGATION & REUSABLE BINDINGS ── */
  function initGlobalDelegates() {
    // A. Physical Press Feedback on interactive controls & cards
    var pressSelector = [
      "button:not([disabled]):not([class*='clear']):not([data-clear])",
      ".btn",
      ".btn-primary",
      ".btn-secondary",
      ".btn-danger",
      ".btn-ghost",
      ".ngis-btn-primary",
      ".ngis-btn-secondary",
      ".ngis-btn-ghost",
      ".ngis-btn-danger",
      ".smx-btn",
      ".rp-btn",
      ".rp-btn-compare",
      ".rp-tab",
      ".smx-tab",
      ".icon-btn",
      ".action-icon-btn",
      ".tab",
      ".tabs-tab",
      ".tab-btn",
      ".exw-tab",
      ".exw-roadmap-tab",
      ".ann-cat-tab",
      ".ann-ctrl-btn",
      ".ann-load-more",
      ".lf-tab-btn",
      ".lf-view-btn",
      ".lf-page-btn",
      ".nb-btn",
      ".nb-tool-btn",
      ".nb-icon-btn",
      ".nb-split-btn",
      ".nb-menu-item",
      ".nb-tab",
      ".nb-view-btn",
      ".nb-list-row",
      ".nb-notebook-card",
      ".nb-folder-card",
      ".nb-file-card",
      ".ql-item",
      ".cal-btn",
      ".cal-day-quick-add",
      ".cal-day-event-card",
      ".cal-mini-day",
      ".card-clickable",
      ".hub-card",
      ".portal-card",
      "a.module-card",
      "a.dept-card",
      ".dept-card[role='button']",
      ".dept-card[onclick]",
      "a.lesson-card",
      ".lesson-card[role='button']",
      ".teacher-lesson-card",
      ".interactive-card",
      ".ngis-interactive-card",
      ".ngis-file-card",
      ".ngis-clickable-box",
      ".card-hover",
      ".exw-roadmap-row",
      ".rp-list-item",
      ".ann-card",
      ".ann-lead-primary",
      ".ann-lead-secondary-item",
      ".ann-compact-card",
      ".art-rel-card",
      ".art-nav-card",
      ".art-attach",
      ".lf-card",
      ".file-card",
      ".rc-filecard",
      "a[class*='card']:not(.stat-card):not(.telemetry-card)",
      "article[role='button']",
      "[data-article-id]",
      "[data-item-id]",
      "[data-folder-id]",
      "[data-notebook-id]",
      "tbody tr[onclick]",
      "tbody tr.clickable",
      "[role='switch']",
      ".ngis-switch",
      ".switch",
      ".nav-link",
      ".nav-sub-link",
      ".nav-nested-link",
      ".bn-item",
      ".hamburger-btn",
      ".mobile-hamburger-btn",
      ".htb-ctrl-btn",
      ".htb-profile-chip",
      ".action-btn",
      "[data-action]:not([class*='clear'])",
      ".pill-btn"
    ].join(", ");

    var activePressedEl = null;
    function clearActivePressed() {
      if (activePressedEl) {
        releaseFeedback(activePressedEl);
        activePressedEl = null;
      }
    }

    document.addEventListener("pointerdown", function (e) {
      var target = e.target && e.target.closest ? e.target.closest(pressSelector) : null;
      if (!target || isDisabledEl(target)) return;
      clearActivePressed();
      activePressedEl = target;
      pressFeedback(target);
    }, { passive: true });

    window.addEventListener("pointerup", clearActivePressed, { passive: true });
    window.addEventListener("pointercancel", clearActivePressed, { passive: true });
    window.addEventListener("touchend", clearActivePressed, { passive: true });
    window.addEventListener("blur", clearActivePressed, { passive: true });

    // B. Card hover pointer-tracking intentionally disabled (AGENTS.md: clean white surfaces,
    // no magnetic cursor tracking or mouse spotlight listeners on cards).
    // C. Auto-init sliding segmented tab indicators & smooth image fade-ins.
    initAllSlidingTabs();
    initImageFade();

    // D. Dropdown / Menu 0.97 Entrance detection
    document.addEventListener("click", function (e) {
      var toggle = e.target.closest("[data-toggle='dropdown'], [data-dropdown-toggle], .dropdown-trigger, .hpd-ctrl-btn");
      if (toggle) {
        var menu = toggle.nextElementSibling || document.querySelector(toggle.getAttribute("data-target"));
        if (menu && menu.classList.contains("open")) {
          scaleEntrance(menu, { duration: TOKENS.duration.dropdown, y: -4 });
        }
      }
    }, { passive: true });
  }

  /* ── 12b. SLIDING TAB INDICATOR (Microinteraction 02 — Interruptible GPU Pill) ── */
  function syncSlidingTabs(container, immediate) {
    if (!container) return;
    if (!container.classList.contains("ngis-has-slider")) {
      container.classList.add("ngis-has-slider");
    }
    var indicator = container.querySelector(":scope > .ngis-seg-indicator");
    var active = container.querySelector(":scope > [aria-selected='true'], :scope > [aria-pressed='true'], :scope > .is-active, :scope > .active");
    if (!active) {
      if (indicator) indicator.style.opacity = "0";
      return;
    }
    if (!indicator) {
      indicator = document.createElement("span");
      indicator.className = "ngis-seg-indicator";
      indicator.setAttribute("aria-hidden", "true");
      container.insertBefore(indicator, container.firstChild);
    }
    var cRect = container.getBoundingClientRect();
    var aRect = active.getBoundingClientRect();
    if (!cRect.width || !aRect.width) return;
    var x = aRect.left - cRect.left - (container.clientLeft || 0) + container.scrollLeft;
    var y = aRect.top - cRect.top - (container.clientTop || 0);
    if (immediate || prefersReducedMotion()) {
      indicator.style.transition = "none";
    } else {
      indicator.style.transition = "";
    }
    indicator.style.width = aRect.width + "px";
    indicator.style.height = aRect.height + "px";
    indicator.style.transform = "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px,0)";
    indicator.style.opacity = "1";
    if (immediate && !prefersReducedMotion()) {
      void indicator.offsetWidth;
      indicator.style.transition = "";
    }
  }

  function initSlidingTabs(container) {
    if (!container || container._ngisSlidingBound) {
      if (container) syncSlidingTabs(container, false);
      return;
    }
    container._ngisSlidingBound = true;
    container.classList.add("ngis-has-slider");
    syncSlidingTabs(container, true);
    container.addEventListener("click", function () {
      requestAnimationFrame(function () { syncSlidingTabs(container, false); });
    });
    if (typeof MutationObserver !== "undefined") {
      new MutationObserver(function () {
        syncSlidingTabs(container, false);
      }).observe(container, { attributes: true, subtree: true, attributeFilter: ["class", "aria-selected", "aria-pressed"] });
    }
    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(function () { syncSlidingTabs(container, true); }).observe(container);
    }
  }

  function initAllSlidingTabs(root) {
    var scope = root || document;
    var lists = scope.querySelectorAll("[data-ngis-sliding-tabs]");
    for (var i = 0; i < lists.length; i++) initSlidingTabs(lists[i]);
  }
  document.addEventListener("ngis:page-enter", function () {
    initAllSlidingTabs(document);
    initImageFade(document);
  });

  /* ── 12c. SMOOTH IMAGE LOAD FADE-IN (Additional Improvement 27) ── */
  function initImageFade(root) {
    var scope = root || document;
    var imgs = scope.querySelectorAll("img.ngis-img-fade, .lf-card img, .ann-card img");
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      if (img.dataset.ngisFadeBound) continue;
      img.dataset.ngisFadeBound = "1";
      img.classList.add("ngis-img-fade");
      if (img.complete && img.naturalWidth > 0) {
        img.classList.add("is-loaded");
      } else {
        img.addEventListener("load", function () { this.classList.add("is-loaded"); }, { once: true });
        img.addEventListener("error", function () { this.classList.add("is-loaded"); }, { once: true });
      }
    }
  }

  /* ── 13. PUBLIC API EXPOSURE ── */
  var NGIS_MOTION = {
    _initialized: true,
    tokens: TOKENS,
    prefersReducedMotion: prefersReducedMotion,
    onReady: onGSAPReady,
    press: pressFeedback,
    release: releaseFeedback,
    cardLiftEnter: cardHoverEnter,
    cardLiftLeave: cardHoverLeave,
    shake: errorShake,
    scaleEntrance: scaleEntrance,
    scaleExit: scaleExit,
    modalEnter: modalEnter,
    modalExit: modalExit,
    removeRecord: async function (element) {
      if (!element || prefersReducedMotion() || !element.animate) return;
      await element.animate([{opacity: 1}, {opacity: 0}], {duration: 150, fill: 'forwards'}).finished;
      // Collapsing a table row requires releasing cell dimensions first.
      element.classList.add('row-removing');
      if (element.tagName === 'TR') {
        element.querySelectorAll('td').forEach(function (cell) { cell.style.height = '0'; cell.style.paddingTop = '0'; cell.style.paddingBottom = '0'; });
      }
      element.style.overflow = 'hidden';
      await element.animate([{height: element.getBoundingClientRect().height + 'px'}, {height: '0px'}], {duration: 100, fill: 'forwards'}).finished;
    },
    expandHeight: expandHeight,
    initSlidingTabs: initSlidingTabs,
    syncSlidingTabs: syncSlidingTabs,
    initImageFade: initImageFade,
    showTooltip: showTooltip,
    hideTooltip: hideTooltip,
    success: showSuccessFeedback,
    animateCounter: function (el, targetVal, opts) {
      if (!el) return;
      opts = opts || {};
      var target = Number(targetVal);
      if (!isFinite(target)) return;
      var decimals = typeof opts.decimals === "number" ? opts.decimals : 0;
      var suffix = opts.suffix || "";
      var prefix = opts.prefix || "";
      el.style.fontVariantNumeric = "tabular-nums";
      if (el._ngisCounterRaf) {
        cancelAnimationFrame(el._ngisCounterRaf);
        el._ngisCounterRaf = 0;
      }
      if (prefersReducedMotion()) {
        el.textContent = prefix + (decimals ? target.toFixed(decimals) : String(Math.round(target))) + suffix;
        return;
      }
      var curRaw = parseFloat(String(el.textContent || "").replace(/[^0-9.-]/g, ""));
      var start = isFinite(curRaw) ? curRaw : 0;
      if (start === target) {
        el.textContent = prefix + (decimals ? target.toFixed(decimals) : String(Math.round(target))) + suffix;
        return;
      }
      var dur = Math.max(150, Math.min(800, Number(opts.duration) || 450));
      var t0 = performance.now();
      function tick(now) {
        var p = Math.min(1, (now - t0) / dur);
        var eased = 1 - Math.pow(1 - p, 3);
        var val = start + (target - start) * eased;
        el.textContent = prefix + (decimals ? val.toFixed(decimals) : String(Math.round(val))) + suffix;
        if (p < 1) {
          el._ngisCounterRaf = requestAnimationFrame(tick);
        } else {
          el._ngisCounterRaf = 0;
          el.textContent = prefix + (decimals ? target.toFixed(decimals) : String(Math.round(target))) + suffix;
        }
      }
      el._ngisCounterRaf = requestAnimationFrame(tick);
    },
    flipSort: function (container, mutateFn, opts) {
      if (!container || typeof mutateFn !== "function") return;
      opts = opts || {};
      var itemSel = opts.itemSelector || ":scope > *";
      var keyOf = function (el) {
        return el.getAttribute("data-flip-id") || el.getAttribute("data-student-id") || el.getAttribute("data-id") || el;
      };
      var items = Array.prototype.slice.call(container.querySelectorAll(itemSel));
      if (prefersReducedMotion() || !items.length || items.length > 60 || !items[0].animate) {
        mutateFn();
        return;
      }
      var firstRects = new Map();
      items.forEach(function (el) {
        if (el._ngisFlipAnim) { try { el._ngisFlipAnim.cancel(); } catch (_) {} }
        firstRects.set(keyOf(el), el.getBoundingClientRect());
      });
      mutateFn();
      var dur = Number(opts.duration) || 260;
      var afterItems = Array.prototype.slice.call(container.querySelectorAll(itemSel));
      afterItems.forEach(function (el) {
        var first = firstRects.get(keyOf(el));
        if (!first) return;
        var last = el.getBoundingClientRect();
        var dx = first.left - last.left;
        var dy = first.top - last.top;
        if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) return;
        el._ngisFlipAnim = el.animate(
          [{ transform: "translate3d(" + dx + "px," + dy + "px,0)" }, { transform: "translate3d(0,0,0)" }],
          { duration: dur, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }
        );
      });
    },
    morphIcon: function (el, nextIconName) {
      if (!el || !nextIconName) return;
      if (el._ngisMorphAnim) {
        try { el._ngisMorphAnim.cancel(); } catch (_) {}
        el._ngisMorphAnim = null;
      }
      if (prefersReducedMotion() || !el.animate) {
        el.setAttribute("data-ngis-icon", nextIconName);
        if (window.NGIS && window.NGIS.hydrateIcons) window.NGIS.hydrateIcons(el.parentElement || el);
        else if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(el.parentElement || el);
        return;
      }
      var anim = el.animate(
        [{ opacity: 1, transform: "scale(1)" }, { opacity: 0, transform: "scale(0.82)" }],
        { duration: 105, easing: "ease-out" }
      );
      el._ngisMorphAnim = anim;
      anim.onfinish = function () {
        if (el._ngisMorphAnim !== anim) return;
        el.setAttribute("data-ngis-icon", nextIconName);
        if (window.NGIS && window.NGIS.hydrateIcons) window.NGIS.hydrateIcons(el.parentElement || el);
        else if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(el.parentElement || el);
        var inAnim = el.animate(
          [{ opacity: 0, transform: "scale(0.82)" }, { opacity: 1, transform: "scale(1)" }],
          { duration: 135, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }
        );
        el._ngisMorphAnim = inAnim;
        inAnim.onfinish = function () { if (el._ngisMorphAnim === inAnim) el._ngisMorphAnim = null; };
      };
    }
  };

  // Expose globally
  window.NGIS_MOTION = NGIS_MOTION;
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.motion = NGIS_MOTION;

  // Initialize global delegations when DOM is ready.
  // GSAP is lazy: see ensureGSAP() — it loads only when onGSAPReady()
  // is called by a real consumer (nothing does today).
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      initGlobalDelegates();
    });
  } else {
    initGlobalDelegates();
  }

})(window, document);
