/**
 * ============================================================================
 * NGIS-SYSTEM — Centralized Seamless SPA Router & Global Top Progress Bar
 * ============================================================================
 * Enables smooth partial-page navigation across portals while keeping the
 * sidebar, global topbar, mobile chip-nav, notifications, search, and session
 * persistently mounted. Preserves backend direct-URL gating, Back/Forward
 * scroll restoration, unsaved-changes protection, and scoped script/listener
 * lifecycle cleanup.
 */
(function (window, document) {
  "use strict";

  if (window.__NGIS_ROUTER_INITIALIZED__) return;
  window.__NGIS_ROUTER_INITIALIZED__ = true;

  /* ── 1. GLOBAL TOP LOADING PROGRESS BAR (ManageBac / NProgress style) ── */
  var progressState = {
    el: null,
    bar: null,
    activeToken: 0,
    value: 0,
    trickleTimer: null,
    hideTimer: null,
    visible: false
  };

  function ensureProgressDom() {
    if (progressState.el && progressState.el.isConnected) return progressState.el;
    var root = document.getElementById("ngisProgress");
    if (!root) {
      root = document.createElement("div");
      root.id = "ngisProgress";
      root.className = "ngis-spa-progress";
      root.setAttribute("role", "progressbar");
      root.setAttribute("aria-label", "Page loading progress");
      root.setAttribute("aria-valuemin", "0");
      root.setAttribute("aria-valuemax", "100");
      root.setAttribute("aria-hidden", "true");
      root.innerHTML = '<div class="ngis-spa-progress-bar"></div>';
      (document.body || document.documentElement).appendChild(root);
    }
    progressState.el = root;
    progressState.bar = root.querySelector(".ngis-spa-progress-bar");
    return root;
  }

  function applyProgressScale(val) {
    progressState.value = Math.max(0, Math.min(1, val));
    if (progressState.bar) {
      progressState.bar.style.transform = "scaleX(" + progressState.value.toFixed(4) + ")";
    }
    if (progressState.el) {
      progressState.el.setAttribute("aria-valuenow", String(Math.round(progressState.value * 100)));
    }
  }

  function clearProgressTimers() {
    if (progressState.trickleTimer) {
      clearInterval(progressState.trickleTimer);
      progressState.trickleTimer = null;
    }
    if (progressState.hideTimer) {
      clearTimeout(progressState.hideTimer);
      progressState.hideTimer = null;
    }
  }

  function progressStart(token) {
    ensureProgressDom();
    clearProgressTimers();
    progressState.activeToken = token || Date.now();
    progressState.visible = true;

    // Immediate clean reset without transition, then glide into indeterminate crawl
    if (progressState.bar) {
      progressState.bar.style.transition = "none";
      applyProgressScale(0.08);
      void progressState.bar.offsetWidth;
      progressState.bar.style.transition = "";
    }
    if (progressState.el) {
      progressState.el.classList.remove("is-completing", "is-indeterminate");
      progressState.el.classList.add("is-active");
      progressState.el.setAttribute("aria-hidden", "false");
    }

    requestAnimationFrame(function () {
      if (!progressState.visible) return;
      applyProgressScale(0.32);
    });

    // Smooth asymptotic indeterminate progression (never claims fake 100%)
    progressState.trickleTimer = setInterval(function () {
      if (!progressState.visible) return;
      var cur = progressState.value;
      if (cur >= 0.84) {
        if (progressState.el) progressState.el.classList.add("is-indeterminate");
        return;
      }
      var step = cur < 0.45 ? 0.08 : (cur < 0.7 ? 0.04 : 0.015);
      applyProgressScale(Math.min(0.84, cur + step));
    }, 180);

    return progressState.activeToken;
  }

  function progressComplete(token) {
    if (token && progressState.activeToken && token !== progressState.activeToken) return;
    clearProgressTimers();
    if (!progressState.el) return;
    progressState.el.classList.remove("is-indeterminate");
    progressState.el.classList.add("is-completing");
    applyProgressScale(1);

    progressState.hideTimer = setTimeout(function () {
      if (progressState.el) {
        progressState.el.classList.remove("is-active", "is-completing");
        progressState.el.setAttribute("aria-hidden", "true");
      }
      progressState.visible = false;
      progressState.hideTimer = setTimeout(function () {
        if (!progressState.visible && progressState.bar) {
          progressState.bar.style.transition = "none";
          applyProgressScale(0);
          void progressState.bar.offsetWidth;
          progressState.bar.style.transition = "";
        }
      }, 200);
    }, 150);
  }

  function progressReset(token) {
    if (token && progressState.activeToken && token !== progressState.activeToken) return;
    clearProgressTimers();
    progressState.visible = false;
    if (progressState.el) {
      progressState.el.classList.remove("is-active", "is-completing", "is-indeterminate");
      progressState.el.setAttribute("aria-hidden", "true");
    }
    if (progressState.bar) {
      progressState.bar.style.transition = "none";
      applyProgressScale(0);
      void progressState.bar.offsetWidth;
      progressState.bar.style.transition = "";
    }
  }

  window.NGISProgress = {
    start: progressStart,
    complete: progressComplete,
    cancel: progressReset,
    reset: progressReset,
    isActive: function () { return progressState.visible; }
  };

  /* ── 2. PAGE LIFECYCLE SCOPING (Listeners, Timers, DOM Nodes, Styles) ── */
  var origDocAdd = document.addEventListener.bind(document);
  var origDocRemove = document.removeEventListener.bind(document);
  var origWinAdd = window.addEventListener.bind(window);
  var origWinRemove = window.removeEventListener.bind(window);
  var origSetTimeout = window.setTimeout.bind(window);
  var origClearTimeout = window.clearTimeout.bind(window);
  var origSetInterval = window.setInterval.bind(window);
  var origClearInterval = window.clearInterval.bind(window);
  var origFetch = typeof window.fetch === "function" ? window.fetch.bind(window) : null;

  var currentScope = null;
  var capturingScope = false;
  var routeGeneration = 0;
  var unsavedGuards = [];
  var scriptTextCache = typeof Map !== "undefined" ? new Map() : null;
  var scrollMemory = typeof Map !== "undefined" ? new Map() : null;

  function createEmptyScope() {
    return {
      gen: ++routeGeneration,
      docListeners: [],
      winListeners: [],
      beforeUnloadHandlers: [],
      readyCallbacks: [],
      loadCallbacks: [],
      intervals: [],
      timeouts: [],
      abortControllers: [],
      pageNodes: [],
      pageStyles: []
    };
  }

  document.addEventListener = function (type, listener, options) {
    if (capturingScope && currentScope && typeof listener === "function") {
      if (type === "DOMContentLoaded") {
        currentScope.readyCallbacks.push(listener);
        return;
      }
      currentScope.docListeners.push({ type: type, listener: listener, options: options });
    }
    return origDocAdd(type, listener, options);
  };

  window.addEventListener = function (type, listener, options) {
    if (capturingScope && currentScope && typeof listener === "function") {
      if (type === "load") {
        currentScope.loadCallbacks.push(listener);
        return;
      }
      if (type === "beforeunload") {
        currentScope.beforeUnloadHandlers.push(listener);
      }
      currentScope.winListeners.push({ type: type, listener: listener, options: options });
    }
    return origWinAdd(type, listener, options);
  };

  window.setInterval = function () {
    var id = origSetInterval.apply(window, arguments);
    if (capturingScope && currentScope) currentScope.intervals.push(id);
    return id;
  };

  window.setTimeout = function () {
    var id = origSetTimeout.apply(window, arguments);
    if (capturingScope && currentScope) currentScope.timeouts.push(id);
    return id;
  };

  if (origFetch) {
    window.fetch = function (resource, init) {
      if (!capturingScope || !currentScope || (init && init.keepalive)) {
        return origFetch(resource, init);
      }
      var scopeRef = currentScope;
      var fetchInit = init ? Object.assign({}, init) : {};
      var ctrl = (!fetchInit.signal && typeof AbortController !== "undefined") ? new AbortController() : null;
      if (ctrl) {
        fetchInit.signal = ctrl.signal;
        scopeRef.abortControllers.push(ctrl);
      }
      return origFetch(resource, fetchInit).then(
        function (res) {
          if (scopeRef.gen !== routeGeneration) return new Promise(function () {});
          return res;
        },
        function (err) {
          if (scopeRef.gen !== routeGeneration) return new Promise(function () {});
          throw err;
        }
      );
    };
  }

  function isSharedShellStyle(hrefOrNode) {
    if (!hrefOrNode) return false;
    var raw = typeof hrefOrNode === "string"
      ? hrefOrNode
      : (hrefOrNode.getAttribute && (hrefOrNode.getAttribute("href") || "")) || "";
    var low = raw.toLowerCase();
    return (
      low.indexOf("fonts.googleapis.com") !== -1 ||
      low.indexOf("@phosphor-icons/web") !== -1 ||
      low.indexOf("assets/css/app.css") !== -1 ||
      low.indexOf("assets/css/mvp-redesign.css") !== -1 ||
      low.indexOf("assets/css/design-tokens.css") !== -1 ||
      low.indexOf("assets/css/design-system.css") !== -1 ||
      low.indexOf("assets/css/shared-components.css") !== -1 ||
      low.indexOf("assets/css/navbar.css") !== -1 ||
      low.indexOf("assets/css/hero.css") !== -1 ||
      low.indexOf("assets/css/ui-states.css") !== -1 ||
      low.indexOf("assets/css/ui-cleanup.css") !== -1 ||
      low.indexOf("assets/css/ngis-search.css") !== -1 ||
      low.indexOf("assets/css/semantic-states.css") !== -1 ||
      low.indexOf("assets/css/sticky-layout.css") !== -1 ||
      low.indexOf("assets/css/smart-disclosure.css") !== -1 ||
      low.indexOf("assets/css/action-icons.css") !== -1 ||
      low.indexOf("assets/css/interactions.css") !== -1
    );
  }

  function isSharedShellScript(src) {
    if (!src) return false;
    var low = String(src).toLowerCase().split("?")[0];
    return (
      low.indexOf("assets/js/layout.js") !== -1 ||
      low.indexOf("assets/js/navbar.js") !== -1 ||
      low.indexOf("assets/js/chip-nav.js") !== -1 ||
      low.indexOf("assets/js/auth.js") !== -1 ||
      low.indexOf("assets/js/protect.js") !== -1 ||
      low.indexOf("_auth-bootstrap.js") !== -1 ||
      low.indexOf("assets/js/motion.js") !== -1 ||
      low.indexOf("assets/js/ngis-router.js") !== -1 ||
      low.indexOf("assets/js/ux-system.js") !== -1 ||
      low.indexOf("assets/js/action-icons.js") !== -1 ||
      low.indexOf("assets/js/ngis-status.js") !== -1 ||
      low.indexOf("assets/js/ngis-pagination.js") !== -1 ||
      low.indexOf("assets/js/ngis-empty-state.js") !== -1 ||
      low.indexOf("assets/js/mobile-ux.js") !== -1 ||
      low.indexOf("assets/js/ngis-copy.js") !== -1 ||
      low.indexOf("assets/js/error-messages.js") !== -1 ||
      low.indexOf("assets/js/error-boundary.js") !== -1 ||
      low.indexOf("assets/js/ui-states.js") !== -1 ||
      low.indexOf("assets/js/semantic-states.js") !== -1 ||
      low.indexOf("assets/js/ngis-search.js") !== -1 ||
      low.indexOf("assets/js/global-search.js") !== -1 ||
      low.indexOf("assets/js/sticky-layout.js") !== -1 ||
      low.indexOf("assets/js/app.js") !== -1 ||
      low.indexOf("assets/components/") !== -1 ||
      low.indexOf("cdn.tailwindcss.com") !== -1 ||
      low.indexOf("@phosphor-icons/web") !== -1 ||
      low.indexOf("cdn.jsdelivr.net/npm/chart.js") !== -1
    );
  }

  var SHELL_ROOT_IDS = {
    sidebar: true,
    scrim: true,
    ngisGlobalNavbar: true,
    ngisNavbarHeader: true,
    ngisChipDock: true,
    mobBottomNav: true,
    bottomnav: true,
    toasts: true,
    ngisProgress: true,
    ngisQuickDeptModal: true,
    ngisUniversalDialogBackdrop: true,
    ngisLogoutModalBackdrop: true
  };

  var initialArtifactsMarked = false;
  function markInitialPageOwnedArtifacts() {
    if (initialArtifactsMarked) return;
    initialArtifactsMarked = true;
    // Mark non-shared stylesheets/styles & detached body modals present on first load
    Array.prototype.forEach.call(document.head.querySelectorAll('link[rel="stylesheet"], style'), function (node) {
      if (node.tagName === "STYLE" && (node.id === "ngis-app-css" || node.getAttribute("data-ngis-shell"))) return;
      if (node.tagName === "LINK" && isSharedShellStyle(node)) return;
      if (!node.hasAttribute("data-ngis-page-style")) {
        node.setAttribute("data-ngis-page-style", "1");
        if (node.tagName === "LINK" && node.href) {
          node.setAttribute("data-ngis-href", node.href);
        }
      }
    });

    Array.prototype.forEach.call(document.body.children, function (child) {
      if (!child || child.nodeType !== 1) return;
      if (
        child.tagName === "SCRIPT" ||
        child.tagName === "MAIN" ||
        child.classList.contains("main") ||
        child.classList.contains("shell") ||
        child.classList.contains("topbar") ||
        child.classList.contains("toast-wrap")
      ) return;
      if (SHELL_ROOT_IDS[child.id]) return;
      if (child.tagName === "STYLE") {
        child.setAttribute("data-ngis-page-style", "1");
        return;
      }
      child.setAttribute("data-ngis-page-node", "1");
    });
  }

  function teardownCurrentPage(nextKeptHrefs) {
    markInitialPageOwnedArtifacts();
    routeGeneration++;
    unsavedGuards = [];
    if (currentScope) {
      currentScope.abortControllers.forEach(function (ctrl) {
        try { ctrl.abort(); } catch (_) {}
      });
      currentScope.docListeners.forEach(function (item) {
        try { origDocRemove(item.type, item.listener, item.options); } catch (_) {}
      });
      currentScope.winListeners.forEach(function (item) {
        try { origWinRemove(item.type, item.listener, item.options); } catch (_) {}
      });
      currentScope.intervals.forEach(function (id) {
        try { origClearInterval(id); } catch (_) {}
      });
      currentScope.timeouts.forEach(function (id) {
        try { origClearTimeout(id); } catch (_) {}
      });
    }

    // Remove detached modals/drawers/overlays left by the previous page
    Array.prototype.forEach.call(document.querySelectorAll("[data-ngis-page-node='1']"), function (el) {
      if (el && el.parentNode) el.parentNode.removeChild(el);
    });

    // Remove non-shared <style> and unshared <link> stylesheets not needed by destination
    Array.prototype.forEach.call(document.querySelectorAll("[data-ngis-page-style='1']"), function (node) {
      if (node.tagName === "LINK" && nextKeptHrefs && nextKeptHrefs[node.getAttribute("data-ngis-href") || node.href]) {
        return;
      }
      if (node.parentNode) node.parentNode.removeChild(node);
    });

    // Dismiss floating UI overlays owned by shell or previous page
    document.body.classList.remove("modal-open", "overflow-hidden");
    try {
      if (window.NGISGlobalSearch && typeof window.NGISGlobalSearch.close === "function") window.NGISGlobalSearch.close();
    } catch (_) {}

    currentScope = null;
  }

  /* ── 3. SCOPE-SAFE PAGE SCRIPT RUNNER (Prevents const/let/class collisions) ── */
  function extractTopLevelDecls(code) {
    var names = [];
    var seen = {};
    var i = 0;
    var n = code.length;
    var brace = 0;
    var paren = 0;
    var bracket = 0;
    var mode = "code"; // code | sq | dq | line | block | tpl
    var tplExprDepths = [];

    function pushName(id) {
      if (id && !seen[id] && /^[A-Za-z_$][\w$]*$/.test(id)) {
        seen[id] = true;
        names.push(id);
      }
    }

    while (i < n) {
      var ch = code[i];
      var next = code[i + 1];

      if (mode === "line") {
        if (ch === "\n") mode = "code";
        i++;
        continue;
      }
      if (mode === "block") {
        if (ch === "*" && next === "/") { mode = "code"; i += 2; continue; }
        i++;
        continue;
      }
      if (mode === "sq") {
        if (ch === "\\") { i += 2; continue; }
        if (ch === "'") mode = "code";
        i++;
        continue;
      }
      if (mode === "dq") {
        if (ch === "\\") { i += 2; continue; }
        if (ch === '"') mode = "code";
        i++;
        continue;
      }
      if (mode === "tpl") {
        if (ch === "\\") { i += 2; continue; }
        if (ch === "`") { mode = "code"; i++; continue; }
        if (ch === "$" && next === "{") {
          tplExprDepths.push(brace);
          brace++;
          mode = "code";
          i += 2;
          continue;
        }
        i++;
        continue;
      }

      // mode === "code"
      if (ch === "/" && next === "/") { mode = "line"; i += 2; continue; }
      if (ch === "/" && next === "*") { mode = "block"; i += 2; continue; }
      if (ch === "'") { mode = "sq"; i++; continue; }
      if (ch === '"') { mode = "dq"; i++; continue; }
      if (ch === "`") { mode = "tpl"; i++; continue; }

      if (ch === "{") { brace++; i++; continue; }
      if (ch === "}") {
        brace = Math.max(0, brace - 1);
        if (tplExprDepths.length && brace === tplExprDepths[tplExprDepths.length - 1]) {
          tplExprDepths.pop();
          mode = "tpl";
        }
        i++;
        continue;
      }
      if (ch === "(") { paren++; i++; continue; }
      if (ch === ")") { paren = Math.max(0, paren - 1); i++; continue; }
      if (ch === "[") { bracket++; i++; continue; }
      if (ch === "]") { bracket = Math.max(0, bracket - 1); i++; continue; }

      if (brace === 0 && paren === 0 && bracket === 0) {
        var prev = i === 0 ? "\n" : code[i - 1];
        if (!/[\w$.]/.test(prev)) {
          var slice = code.slice(i);
          var fnM = slice.match(/^(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(/);
          if (fnM) {
            pushName(fnM[1]);
            i += fnM[0].length;
            continue;
          }
          var declM = slice.match(/^(?:const|let|var|class)\s+([A-Za-z_$][\w$]*|\{[^}]+\}|\[[^\]]+\])/);
          if (declM) {
            var rawDecl = declM[1].trim();
            if (rawDecl[0] === "{" || rawDecl[0] === "[") {
              var innerIds = rawDecl.replace(/[:=][^,}]+/g, "").match(/[A-Za-z_$][\w$]*/g) || [];
              innerIds.forEach(pushName);
            } else {
              pushName(rawDecl);
            }
            i += declM[0].length;
            continue;
          }
        }
      }
      i++;
    }
    return names;
  }

  function executeScopedCode(code, sourceLabel) {
    if (!code || !code.trim()) return;
    var clean = code.replace(/^\s*<!--/, "//<!--");
    var names = extractTopLevelDecls(clean);
    var exportLines = names.map(function (id) {
      return "try { if (typeof " + id + " !== 'undefined') window." + id + " = " + id + "; } catch (_e) {}";
    }).join("\n");
    var wrapped = clean + "\n;" + exportLines + "\n//# sourceURL=" + (sourceLabel || "ngis-spa-inline.js");
    try {
      var fn = new Function(wrapped);
      fn.call(window);
    } catch (err) {
      // Fallback: try global indirect eval if script relies on non-function grammar edge case
      console.warn("[NGISRouter] Scoped exec fallback for", sourceLabel, err);
      try {
        (0, eval)(clean + "\n//# sourceURL=" + (sourceLabel || "ngis-spa-eval.js"));
      } catch (err2) {
        console.error("[NGISRouter] Page script error in", sourceLabel, err2);
      }
    }
  }

  function fetchScriptText(url) {
    if (scriptTextCache && scriptTextCache.has(url)) {
      return Promise.resolve(scriptTextCache.get(url));
    }
    return fetch(url, { credentials: "same-origin" }).then(function (r) {
      if (!r.ok) throw new Error("Failed loading script: " + url + " (" + r.status + ")");
      return r.text();
    }).then(function (txt) {
      if (scriptTextCache) scriptTextCache.set(url, txt);
      return txt;
    });
  }

  function loadExternalTagOnce(src, globalCheckFn) {
    if (globalCheckFn && globalCheckFn()) return Promise.resolve();
    if (document.querySelector('script[src="' + src + '"]')) return Promise.resolve();
    return new Promise(function (resolve) {
      var s = document.createElement("script");
      s.src = src;
      s.async = false;
      s.onload = function () { resolve(); };
      s.onerror = function () { resolve(); };
      document.head.appendChild(s);
    });
  }

  /* ── 4. UNSAVED CHANGES GUARD ────────────────────────────────────────── */
  function checkUnsavedChanges() {
    // 1. Registered custom guards
    for (var i = 0; i < unsavedGuards.length; i++) {
      try {
        var res = unsavedGuards[i]();
        if (res) return typeof res === "string" ? res : "You have unsaved changes. Leave this page without saving?";
      } catch (_) {}
    }
    // 2. Active Student Notebook editor dirty state
    try {
      if (window.NGISNotebookEditor && typeof window.NGISNotebookEditor.isDirty === "function" && window.NGISNotebookEditor.isDirty()) {
        return "Your notebook document still has unsaved changes. Leave without finishing the save?";
      }
    } catch (_) {}
    // 3. Generic dirty flags on forms/elements
    if (window.srvIsDirty === true || document.querySelector("[data-ngis-dirty='true'], form[data-dirty='true']")) {
      return "You have unsaved form changes that will be lost if you leave this page.";
    }
    // 4. Tracked beforeunload handlers check (non-notebook pages that registered beforeunload)
    if (currentScope && currentScope.beforeUnloadHandlers.length) {
      for (var j = 0; j < currentScope.beforeUnloadHandlers.length; j++) {
        try {
          var handler = currentScope.beforeUnloadHandlers[j];
          var blocked = false;
          var fakeEvent = {
            type: "beforeunload",
            defaultPrevented: false,
            returnValue: undefined,
            preventDefault: function () { blocked = true; this.defaultPrevented = true; }
          };
          var ret = handler.call(window, fakeEvent);
          if (blocked || typeof ret === "string" || (typeof fakeEvent.returnValue === "string" && fakeEvent.returnValue !== "")) {
            return typeof ret === "string" && ret ? ret : "You have unsaved changes. Leave this page?";
          }
        } catch (_) {}
      }
    }
    return null;
  }

  function confirmUnsavedLeave(message) {
    if (window.NGIS_UX && typeof window.NGIS_UX.confirm === "function") {
      return window.NGIS_UX.confirm({
        title: "Unsaved changes",
        description: message,
        confirmLabel: "Leave Page",
        cancelLabel: "Stay Here",
        isDestructive: true,
        isRecoverable: false
      });
    }
    return Promise.resolve(window.confirm(message));
  }

  /* ── 5. ROUTE ELIGIBILITY & SECURITY HELPERS ─────────────────────────── */
  var EXCLUDED_FILES = {
    "index.html": true,
    "pages-directory.html": true,
    "404.html": true,
    "access-denied.html": true,
    "error.html": true,
    "onboarding.html": true,
    "transcript-viewer.html": true,
    "admin-users.html": true,
    "admin-modal-add-subject.html": true
  };

  function isExcludedPath(urlObj) {
    var path = (urlObj.pathname || "").toLowerCase();
    if (path.indexOf("/api/") === 0 || path.indexOf("/assets/") === 0 || path.indexOf("/data/") === 0) return true;
    var file = path.split("/").pop() || "index.html";
    if (EXCLUDED_FILES[file]) return true;
    if (!/\.(html|htm)$/i.test(file) && file !== "") return true;
    return false;
  }

  function isSameDocumentHashChange(urlObj) {
    var cur = new URL(window.location.href);
    return (
      cur.origin === urlObj.origin &&
      cur.pathname === urlObj.pathname &&
      cur.search === urlObj.search &&
      urlObj.hash !== ""
    );
  }

  function canInterceptAnchor(a, ev) {
    if (!a || ev.defaultPrevented) return false;
    if (ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return false;
    if (a.hasAttribute("download") || a.getAttribute("data-no-spa") === "true" || a.hasAttribute("data-full-reload")) return false;
    var target = (a.getAttribute("target") || "").toLowerCase();
    if (target && target !== "_self") return false;
    if (a.classList.contains("side-foot-signout") || a.getAttribute("data-id") === "logout" || a.getAttribute("data-purpose") === "sign-out-button") return false;
    var rawHref = a.getAttribute("href");
    if (!rawHref || rawHref === "#" || /^(mailto:|tel:|javascript:|blob:|data:)/i.test(rawHref)) return false;

    var urlObj;
    try {
      urlObj = new URL(a.href, window.location.href);
    } catch (_) {
      return false;
    }
    if (urlObj.origin !== window.location.origin) return false;
    if (isSameDocumentHashChange(urlObj)) return false;
    if (isExcludedPath(urlObj)) return false;
    return true;
  }

  function buildAuthHeaders() {
    var headers = { "X-NGIS-SPA": "1" };
    try {
      var passive = localStorage.getItem("ngis_session_mode") === "passive";
      var raw = localStorage.getItem("ngis_user") || localStorage.getItem("auth_user");
      if (!passive && raw) {
        var u = JSON.parse(raw);
        var actor = u && (u.email || u.username);
        if (actor) headers["X-Actor"] = String(actor).trim().toLowerCase();
      }
    } catch (_) {}
    return headers;
  }

  /* ── 6. NAVIGATION ENGINE ────────────────────────────────────────────── */
  var navCounter = 0;
  var activeAbort = null;
  var currentHistoryKey = "init-" + Date.now();

  try {
    if (!history.state || !history.state.ngisSpa) {
      history.replaceState({ ngisSpa: true, key: currentHistoryKey, scrollY: window.scrollY || 0 }, document.title, window.location.href);
    } else if (history.state.key) {
      currentHistoryKey = history.state.key;
    }
  } catch (_) {}

  function saveCurrentScroll() {
    try {
      var y = window.scrollY || window.pageYOffset || 0;
      if (scrollMemory) scrollMemory.set(currentHistoryKey, y);
      var st = Object.assign({}, history.state || {}, { ngisSpa: true, key: currentHistoryKey, scrollY: y });
      history.replaceState(st, document.title, window.location.href);
    } catch (_) {}
  }

  function resolveRedirectStub(doc, htmlText, baseUrl) {
    var meta = doc.querySelector('meta[http-equiv="refresh" i]');
    if (meta) {
      var content = meta.getAttribute("content") || "";
      var m = content.match(/url\s*=\s*['"]?([^'";\s]+)/i);
      if (m && m[1]) return new URL(m[1], baseUrl).href;
    }
    var locM = htmlText.match(/window\.location\.(?:replace|assign)\(\s*['"]([^'"]+)['"]\s*\)/);
    if (locM && locM[1] && !doc.querySelector("main, .main")) {
      return new URL(locM[1], baseUrl).href;
    }
    return null;
  }

  function fetchDestinationHtml(targetUrl, signal, hopCount) {
    hopCount = hopCount || 0;
    return fetch(targetUrl, {
      method: "GET",
      credentials: "same-origin",
      headers: buildAuthHeaders(),
      signal: signal
    }).then(function (resp) {
      var finalUrl = resp.url || targetUrl;
      var parsedFinal = new URL(finalUrl, window.location.href);
      if (!resp.ok || isExcludedPath(parsedFinal)) {
        return { fallbackUrl: finalUrl };
      }
      var ct = (resp.headers.get("Content-Type") || "").toLowerCase();
      if (ct && ct.indexOf("text/html") === -1) {
        return { fallbackUrl: finalUrl };
      }
      return resp.text().then(function (html) {
        var parser = new DOMParser();
        var doc = parser.parseFromString(html, "text/html");
        var stubTarget = resolveRedirectStub(doc, html, finalUrl);
        if (stubTarget && hopCount < 3) {
          return fetchDestinationHtml(stubTarget, signal, hopCount + 1);
        }
        var destMain = doc.querySelector(".main, main#main, main");
        var hasLayout = html.indexOf("layout.js") !== -1;
        if (!destMain || !hasLayout) {
          return { fallbackUrl: finalUrl };
        }
        return { finalUrl: finalUrl, doc: doc, html: html };
      });
    });
  }

  function preloadPageStyles(doc, finalUrl) {
    var keptHrefs = {};
    var promises = [];
    var newStyleNodes = [];
    var existingLinks = {};

    Array.prototype.forEach.call(document.head.querySelectorAll('link[rel="stylesheet"]'), function (l) {
      if (l.href) existingLinks[l.href] = l;
    });

    // Collect <link rel="stylesheet"> & <style> from destination <head> and <body>
    var styleEls = doc.querySelectorAll('head link[rel="stylesheet"], head style, body style');
    Array.prototype.forEach.call(styleEls, function (node) {
      if (node.tagName === "LINK") {
        var rawHref = node.getAttribute("href");
        if (!rawHref) return;
        var absHref;
        try { absHref = new URL(rawHref, finalUrl).href; } catch (_) { return; }
        if (isSharedShellStyle(absHref)) return;
        keptHrefs[absHref] = true;
        if (existingLinks[absHref]) {
          // Keep existing stylesheet mounted to prevent FOUC
          existingLinks[absHref].setAttribute("data-ngis-page-style", "1");
          existingLinks[absHref].setAttribute("data-ngis-href", absHref);
          return;
        }
        var link = document.createElement("link");
        link.rel = "stylesheet";
        link.href = absHref;
        link.setAttribute("data-ngis-page-style", "1");
        link.setAttribute("data-ngis-href", absHref);
        newStyleNodes.push(link);
        promises.push(new Promise(function (resolve) {
          var settled = false;
          var done = function () { if (!settled) { settled = true; resolve(); } };
          link.onload = done;
          link.onerror = done;
          origSetTimeout(done, 1200);
        }));
        var anchorLink = document.head.querySelector('link[href*="interactions.css"]');
        if (anchorLink && anchorLink.parentNode === document.head) {
          document.head.insertBefore(link, anchorLink);
        } else {
          document.head.appendChild(link);
        }
      } else if (node.tagName === "STYLE") {
        var txt = node.textContent || "";
        if (!txt.trim()) return;
        var st = document.createElement("style");
        st.textContent = txt;
        st.setAttribute("data-ngis-page-style", "1");
        newStyleNodes.push(st);
        var anchor = document.head.querySelector('link[href*="interactions.css"]');
        if (anchor && anchor.parentNode === document.head) {
          document.head.insertBefore(st, anchor);
        } else {
          document.head.appendChild(st);
        }
      }
    });

    // Never detach/re-attach interactions.css (re-appending forces browser CSS re-parse)
    var cssWait = promises.length ? Promise.all(promises) : Promise.resolve();
    return cssWait.then(function () {
      return { keptHrefs: keptHrefs, newStyleNodes: newStyleNodes };
    });
  }

  function ensureDestinationVendors(doc, finalUrl) {
    var waits = [];
    Array.prototype.forEach.call(doc.querySelectorAll("script[src]"), function (sc) {
      var raw = sc.getAttribute("src") || "";
      if (!raw) return;
      var abs;
      try { abs = new URL(raw, finalUrl).href; } catch (_) { return; }
      if (raw.indexOf("cdn.tailwindcss.com") !== -1) {
        waits.push(loadExternalTagOnce(abs, function () { return typeof window.tailwind !== "undefined"; }));
      } else if (raw.indexOf("chart.umd.min.js") !== -1) {
        waits.push(loadExternalTagOnce(abs, function () { return typeof window.Chart !== "undefined"; }));
      } else if (raw.indexOf("auth.js") !== -1) {
        waits.push(loadExternalTagOnce(abs, function () { return typeof window.NGISAuth !== "undefined"; }));
      } else if (raw.indexOf("icons-3d.js") !== -1) {
        waits.push(loadExternalTagOnce(abs, function () { return typeof window.NGIS3D !== "undefined"; }));
      } else if (raw.indexOf("modal-system.js") !== -1) {
        waits.push(loadExternalTagOnce(abs, function () { return typeof window.NGIS_MODAL !== "undefined"; }));
      }
    });
    return waits.length ? Promise.all(waits) : Promise.resolve();
  }

  function collectPageScripts(doc, finalUrl) {
    var list = [];
    Array.prototype.forEach.call(doc.querySelectorAll("script"), function (sc) {
      var type = (sc.getAttribute("type") || "").trim().toLowerCase();
      if (type && type !== "text/javascript" && type !== "application/javascript") return;
      var rawSrc = sc.getAttribute("src");
      if (rawSrc) {
        var absSrc;
        try { absSrc = new URL(rawSrc, finalUrl).href; } catch (_) { return; }
        if (isSharedShellScript(absSrc)) return;
        list.push({ kind: "external", src: absSrc });
      } else {
        var code = sc.textContent || "";
        if (!code.trim()) return;
        // Skip trivial theme init snippet that enforces data-theme on initial load
        if (code.indexOf("ngis-theme") !== -1 && code.length < 180 && code.indexOf("window.PAGE") === -1) return;
        list.push({ kind: "inline", code: code, id: sc.id || "" });
      }
    });
    return list;
  }

  function applyEntranceTransition(mainEl) {
    if (!mainEl) return;
    mainEl.classList.remove("ngis-spa-enter");
    void mainEl.offsetWidth;
    mainEl.classList.add("ngis-spa-enter");
  }

  function syncShellBodyState(destBody, resolvedPortal) {
    var wasLayoutReady = document.body.classList.contains("ngis-layout-ready");
    var wasSidebarCollapsed = document.body.classList.contains("sidebar-collapsed");
    var destClasses = (destBody && destBody.className) ? String(destBody.className).trim() : "";

    document.body.className = destClasses;
    if (wasLayoutReady) document.body.classList.add("ngis-layout-ready");
    if (wasSidebarCollapsed) document.body.classList.add("sidebar-collapsed");
    document.body.classList.remove("sidebar-open");

    if (destBody && destBody.hasAttribute("data-page")) {
      document.body.setAttribute("data-page", destBody.getAttribute("data-page"));
    } else {
      document.body.removeAttribute("data-page");
    }
    document.body.setAttribute("data-role", resolvedPortal);
    document.body.setAttribute("data-portal", resolvedPortal);
  }

  function restoreScrollPosition(urlObj, options) {
    if (options && typeof options.restoreScrollY === "number") {
      window.scrollTo(0, options.restoreScrollY);
      return;
    }
    if (urlObj && urlObj.hash) {
      var id = urlObj.hash.slice(1);
      var target = id ? (document.getElementById(id) || document.querySelector('[name="' + id + '"]')) : null;
      if (target && typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ behavior: "auto", block: "start" });
        return;
      }
    }
    window.scrollTo(0, 0);
  }

  function navigate(targetUrl, options) {
    options = options || {};
    var resolvedUrl;
    try {
      resolvedUrl = new URL(targetUrl, window.location.href).href;
    } catch (_) {
      window.location.assign(targetUrl);
      return Promise.resolve(false);
    }

    var parsedTarget = new URL(resolvedUrl);
    if (parsedTarget.origin !== window.location.origin || isExcludedPath(parsedTarget)) {
      window.location.assign(resolvedUrl);
      return Promise.resolve(false);
    }

    // Unsaved-changes protection (can cancel cleanly without disturbing UI)
    if (!options.bypassUnsaved) {
      var unsavedMsg = checkUnsavedChanges();
      if (unsavedMsg) {
        return confirmUnsavedLeave(unsavedMsg).then(function (ok) {
          if (!ok) {
            if (options.isPopState && options.previousUrl) {
              try { history.pushState({ ngisSpa: true, key: currentHistoryKey, scrollY: window.scrollY || 0 }, document.title, options.previousUrl); } catch (_) {}
            }
            return false;
          }
          return navigate(resolvedUrl, Object.assign({}, options, { bypassUnsaved: true }));
        });
      }
    }

    // Cancel any previous outdated navigation fetch immediately
    if (activeAbort) {
      try { activeAbort.abort(); } catch (_) {}
      activeAbort = null;
    }

    var navId = ++navCounter;
    var controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    activeAbort = controller;

    progressStart(navId);

    // Close mobile sidebar drawer & open panels right on navigation start
    try {
      if (window.NGISLayout && typeof window.NGISLayout.closeNav === "function") window.NGISLayout.closeNav();
      if (window.NGISGlobalSearch && typeof window.NGISGlobalSearch.close === "function") window.NGISGlobalSearch.close();
    } catch (_) {}

    return fetchDestinationHtml(resolvedUrl, controller ? controller.signal : undefined, 0)
      .then(function (result) {
        if (navId !== navCounter) return false;
        if (result.fallbackUrl) {
          progressReset(navId);
          if (result.fallbackUrl !== window.location.href || options.isPopState) {
            window.location.assign(result.fallbackUrl);
          }
          return false;
        }

        var doc = result.doc;
        var finalUrl = result.finalUrl;
        var parsedFinal = new URL(finalUrl);

        // Pre-check PAGE.role from destination inline config for portal isolation
        var destRoleHint = "";
        var inlineScripts = doc.querySelectorAll("script:not([src])");
        for (var i = 0; i < inlineScripts.length; i++) {
          var m = (inlineScripts[i].textContent || "").match(/window\.PAGE\s*=\s*\{[^}]*role\s*:\s*['"]([^'"]+)['"]/);
          if (m && m[1]) { destRoleHint = m[1]; break; }
        }
        if (!destRoleHint && doc.body) {
          destRoleHint = doc.body.getAttribute("data-role") || doc.body.getAttribute("data-portal") || "";
        }

        if (window.NGISLayout && typeof window.NGISLayout.canStayInMountedPortal === "function") {
          if (!window.NGISLayout.canStayInMountedPortal(parsedFinal.pathname, destRoleHint)) {
            progressReset(navId);
            window.location.assign(finalUrl);
            return false;
          }
        }

        // Load destination CSS + CDN dependencies BEFORE swapping DOM (zero white flash / FOUC)
        return Promise.all([
          preloadPageStyles(doc, finalUrl),
          ensureDestinationVendors(doc, finalUrl)
        ]).then(function (preloaded) {
          if (navId !== navCounter) return false;
          var styleInfo = preloaded[0] || { keptHrefs: {} };

          var liveMain = document.querySelector(".shell > .main, .shell > main, .shell > :first-child") || document.querySelector(".main, main#main, main");
          var destMain = doc.querySelector(".main, main#main, main");
          if (!liveMain || !destMain) {
            progressReset(navId);
            window.location.assign(finalUrl);
            return false;
          }

          // Save current scroll position into previous history entry
          if (!options.isPopState) {
            saveCurrentScroll();
          }

          // Tear down previous page listeners, timers, detached modals, and unneeded page styles
          teardownCurrentPage(styleInfo.keptHrefs);

          // Update URL via History API before script execution so relative paths resolve cleanly
          var newTitle = (doc.title || "").trim() || document.title;
          document.title = newTitle;

          if (!options.isPopState) {
            currentHistoryKey = "ngis-" + navId + "-" + Date.now();
            try {
              history.pushState({ ngisSpa: true, key: currentHistoryKey, scrollY: 0 }, newTitle, finalUrl);
            } catch (_) {
              window.location.assign(finalUrl);
              return false;
            }
          } else {
            currentHistoryKey = options.popHistoryKey || currentHistoryKey;
          }

          // Prepare destination scripts cleanly BEFORE resetting transient globals
          var pageScripts = collectPageScripts(doc, finalUrl);
          return Promise.all(pageScripts.map(function (item) {
            if (item.kind === "external") {
              return fetchScriptText(item.src).then(function (txt) {
                return { kind: "inline", code: txt, label: item.src };
              });
            }
            return Promise.resolve({ kind: "inline", code: item.code, label: item.id || (parsedFinal.pathname + "#inline") });
          })).then(function (resolvedScripts) {
            if (navId !== navCounter) return false;

            // Update <body> classes / attributes cleanly
            var activePortal = (window.NGISLayout && window.NGISLayout.getPortalRole)
              ? window.NGISLayout.getPortalRole()
              : (document.body.getAttribute("data-role") || "student");
            syncShellBodyState(doc.body, activePortal);

            // Swap .shell content container cleanly (preserves exact tagName <main> or <div>)
            var destMainClass = (destMain.className || "main").trim();
            var sidebarEl = document.getElementById("sidebar");
            var isRailCollapsed = Boolean(sidebarEl && sidebarEl.classList.contains("collapsed") && window.innerWidth > 1024);
            if (liveMain.tagName !== destMain.tagName && liveMain.parentNode) {
              var replacedMain = document.createElement(destMain.tagName.toLowerCase());
              replacedMain.className = destMainClass;
              if (destMain.id) replacedMain.id = destMain.id;
              if (isRailCollapsed) replacedMain.classList.add("sidebar-collapsed");
              replacedMain.innerHTML = destMain.innerHTML;
              liveMain.parentNode.replaceChild(replacedMain, liveMain);
              liveMain = replacedMain;
            } else {
              liveMain.className = destMainClass;
              if (isRailCollapsed) liveMain.classList.add("sidebar-collapsed");
              if (destMain.id) liveMain.id = destMain.id;
              else liveMain.removeAttribute("id");
              liveMain.innerHTML = destMain.innerHTML;
            }

            // Mount destination detached modals/drawers placed outside </main>
            Array.prototype.forEach.call(doc.body.children, function (child) {
              if (!child || child.nodeType !== 1) return;
              if (child === destMain || child.tagName === "SCRIPT" || child.tagName === "STYLE") return;
              if (child.classList.contains("toast-wrap") || SHELL_ROOT_IDS[child.id]) return;
              var imported = document.importNode(child, true);
              imported.setAttribute("data-ngis-page-node", "1");
              document.body.appendChild(imported);
            });

            applyEntranceTransition(liveMain);

            // Execute destination page scripts inside lifecycle scope
            window.PAGE = undefined;
            window.HERO_CONFIG = undefined;
            currentScope = createEmptyScope();
            capturingScope = true;

            try {
              resolvedScripts.forEach(function (sc) {
                executeScopedCode(sc.code, sc.label);
              });

              // Flush page DOMContentLoaded & load callbacks cleanly inside scope
              var readyList = currentScope.readyCallbacks.slice();
              currentScope.readyCallbacks = [];
              readyList.forEach(function (fn) {
                try { fn.call(document, new Event("DOMContentLoaded")); } catch (err) { console.error("[NGISRouter] DOMContentLoaded hook error:", err); }
              });

              var loadList = currentScope.loadCallbacks.slice();
              currentScope.loadCallbacks = [];
              loadList.forEach(function (fn) {
                try { fn.call(window, new Event("load")); } catch (err) { console.error("[NGISRouter] Load hook error:", err); }
              });
            } finally {
              capturingScope = false;
            }

            // Re-wire shared interactive layers without duplicating shell listeners
            try {
              if (typeof window.NGISAppInit === "function") window.NGISAppInit();
              if (window.NGIS && typeof window.NGIS.hydrate === "function") window.NGIS.hydrate(liveMain);
              if (window.NGIS3D && typeof window.NGIS3D.hydrate === "function") window.NGIS3D.hydrate(liveMain);
              if (window.NGISLayout && typeof window.NGISLayout.syncRoute === "function") window.NGISLayout.syncRoute(finalUrl, window.PAGE);
              if (window.NGISChipNav && typeof window.NGISChipNav.syncRoute === "function") window.NGISChipNav.syncRoute(finalUrl, window.PAGE);
              if (window.NGIS_NAVBAR && typeof window.NGIS_NAVBAR.syncRoute === "function") window.NGIS_NAVBAR.syncRoute(finalUrl, window.PAGE);
              if (window.NGIS_SIDEBAR && typeof window.NGIS_SIDEBAR.gateCurrentPage === "function") window.NGIS_SIDEBAR.gateCurrentPage();
            } catch (syncErr) {
              console.warn("[NGISRouter] Shell sync warning:", syncErr);
            }

            restoreScrollPosition(parsedFinal, options);
            progressComplete(navId);

            try {
              document.dispatchEvent(new CustomEvent("ngis:navigated", { detail: { url: finalUrl, title: newTitle } }));
            } catch (_) {}
            return true;
          });
        });
      })
      .catch(function (err) {
        if (err && err.name === "AbortError") {
          // Newer navigation already took over progress bar
          return false;
        }
        if (navId === navCounter) {
          progressReset(navId);
          window.location.assign(resolvedUrl);
        }
        return false;
      })
      .finally(function () {
        if (activeAbort === controller) activeAbort = null;
      });
  }

  /* ── 7. CLICK DELEGATION & HISTORY POPSTATE ──────────────────────────── */
  function attachRouterEvents() {
    ensureProgressDom();

    origDocAdd("click", function (e) {
      var anchor = e.target && e.target.closest ? e.target.closest("a[href]") : null;
      if (!canInterceptAnchor(anchor, e)) return;
      e.preventDefault();
      navigate(anchor.href, { sourceEl: anchor });
    }, false);

    var lastHref = window.location.href;
    origWinAdd("popstate", function (e) {
      var nextHref = window.location.href;
      var curNoHash = lastHref.split("#")[0];
      var nextNoHash = nextHref.split("#")[0];
      var prevUrl = lastHref;
      lastHref = nextHref;

      // Let same-document hash changes scroll natively
      if (curNoHash === nextNoHash) return;

      var st = e.state || {};
      var savedY = typeof st.scrollY === "number"
        ? st.scrollY
        : (scrollMemory && st.key && scrollMemory.has(st.key) ? scrollMemory.get(st.key) : 0);

      navigate(nextHref, {
        isPopState: true,
        popHistoryKey: st.key || ("pop-" + Date.now()),
        restoreScrollY: savedY,
        previousUrl: prevUrl
      });
    });

    origDocAdd("ngis:navigated", function () {
      lastHref = window.location.href;
    });
  }

  if (document.readyState === "loading") {
    origDocAdd("DOMContentLoaded", attachRouterEvents);
  } else {
    attachRouterEvents();
  }

  window.NGISRouter = {
    navigate: navigate,
    canIntercept: canInterceptAnchor,
    registerUnsavedGuard: function (fn) {
      if (typeof fn === "function" && unsavedGuards.indexOf(fn) === -1) unsavedGuards.push(fn);
    },
    hasUnsavedChanges: function () { return Boolean(checkUnsavedChanges()); },
    getProgress: function () { return window.NGISProgress; }
  };
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.router = window.NGISRouter;
  window.NGIS.progress = window.NGISProgress;

})(window, document);
