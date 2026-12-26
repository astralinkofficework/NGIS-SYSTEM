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
      disposers: []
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

  function isSharedShellScript(src) {
    if (!src) return false;
    var low = String(src).toLowerCase().split("?")[0];
    return (
      low.indexOf("assets/js/layout.js") !== -1 ||
      low.indexOf("assets/js/navbar.js") !== -1 ||
      low.indexOf("assets/js/chip-nav.js") !== -1 ||
      low.indexOf("assets/js/auth.js") !== -1 ||
      low.indexOf("_auth-bootstrap.js") !== -1 ||
      low.indexOf("assets/js/motion.js") !== -1 ||
      low.indexOf("assets/js/modal-system.js") !== -1 ||
      low.indexOf("assets/js/upload-feedback.js") !== -1 ||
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
      low.indexOf("assets/js/teacher-portal.js") !== -1 ||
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
    ngisLogoutModalBackdrop: true,
    /* Shell-owned runtime panels injected by hero.js / navbar.js / mobile-ux.
       These must never be treated as page-owned "detached" nodes or removed by
       teardownCurrentPage — hero.js already remounts them idempotently. */
    htbDropdown: true,
    htbNotifPanel: true,
    htbSearchPanel: true,
    htbBackdrop: true,
    smartPopoverBackdrop: true,
    ngisOfflineBanner: true,
    ngisPtrIndicator: true,
    ngisPtrLive: true,
    ngisToast: true,
    ngisNavigationError: true,
    ngisRouteSkeleton: true
  };

  var initialArtifactsMarked = false;
  function markInitialPageOwnedArtifacts() {
    if (initialArtifactsMarked) return;
    initialArtifactsMarked = true;
    // Mark non-shared stylesheets/styles & detached body modals present on first load
    Array.prototype.forEach.call(document.head.querySelectorAll('link[rel="stylesheet"], style'), function (node) {
      if (node.hasAttribute("data-ngis-shell")) return;
      if (node.tagName === "LINK" && node.href && (
        node.href.indexOf("family=Material+Symbols") !== -1 ||
        node.href.indexOf("family=Plus+Jakarta+Sans") !== -1
      )) {
        node.setAttribute("data-ngis-shell", "");
        return;
      }
      if (node.tagName === "STYLE" && node.id === "ngis-app-css") {
        node.setAttribute("data-ngis-shell", "");
        return;
      }
      if (node.tagName === "STYLE" && !node.id && node.textContent && node.textContent.indexOf("--tw-border-spacing-x") !== -1) {
        node.setAttribute("data-ngis-tw-style", "1");
        cachedTwStyleEl = node;
        return;
      }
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

  function teardownCurrentPage() {
    markInitialPageOwnedArtifacts();
    routeGeneration++;
    unsavedGuards = [];
    if (currentScope) {
      currentScope.disposers.forEach(function (dispose) {
        try { dispose(); } catch (err) { console.error("[NGISRouter] Page cleanup failed:", err); }
      });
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

    function regexEnd(start) {
      var previous = start - 1;
      while (previous >= 0 && /\s/.test(code[previous])) previous--;
      var prefix = code.slice(Math.max(0, previous - 12), previous + 1);
      if (previous >= 0 && !/[=(:,;!?&|{}\[+*%^~<>-]$/.test(prefix) &&
        !/\b(?:return|throw|case|yield|typeof|void)$/.test(prefix)) return start;

      var inClass = false;
      for (var cursor = start + 1; cursor < n; cursor++) {
        var char = code[cursor];
        if (char === "\n" || char === "\r") break;
        if (char === "\\") { cursor++; continue; }
        if (char === "[") inClass = true;
        if (char === "]") inClass = false;
        if (char === "/" && !inClass) {
          cursor++;
          while (cursor < n && /[a-z]/i.test(code[cursor])) cursor++;
          return cursor;
        }
      }
      return start;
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
      if (ch === "/") {
        var end = regexEnd(i);
        if (end > i) { i = end; continue; }
      }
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
            paren++;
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
    var run;
    try {
      run = new Function(wrapped);
    } catch (parseError) {
      console.error("[NGISRouter] Could not compile page script:", sourceLabel, parseError);
      return;
    }
    try {
      run.call(window);
    } catch (executionError) {
      console.error("[NGISRouter] Page script failed:", sourceLabel, executionError);
    }
  }

  /* Bounded session cache for static page-script text (keyed by full URL
     including ?v= version). Avoids re-downloading the same shared JS on every
     navigation while never serving stale data across version bumps. */
  var scriptTextCache = new Map();
  var SCRIPT_CACHE_MAX = 64;
  function fetchScriptText(url, signal) {
    var cached = scriptTextCache.get(url);
    if (typeof cached === "string") return Promise.resolve(cached);
    return origFetch(url, { credentials: "same-origin", signal: signal }).then(function (response) {
      if (!response.ok) throw new Error("Failed loading script: " + url + " (" + response.status + ")");
      return response.text();
    }).then(function (text) {
      if (scriptTextCache.size >= SCRIPT_CACHE_MAX) {
        var first = scriptTextCache.keys().next().value;
        scriptTextCache.delete(first);
      }
      scriptTextCache.set(url, text);
      return text;
    });
  }

  var pendingVendors = new Map();
  function loadExternalTagOnce(src, alreadyAvailable) {
    if (alreadyAvailable && alreadyAvailable()) return Promise.resolve();
    if (pendingVendors.has(src)) return pendingVendors.get(src);
    var script = Array.from(document.scripts).find(function (node) { return node.src === src; });
    var created = !script;
    if (!created && document.readyState === "complete") return Promise.resolve();
    if (created) {
      script = document.createElement("script");
      script.src = src;
      script.async = false;
    }
    var loading = new Promise(function (resolve) {
      function finish() {
        origClearTimeout(timeout);
        script.removeEventListener("load", finish);
        script.removeEventListener("error", finish);
        resolve();
      }
      var timeout = origSetTimeout(finish, 8000);
      script.addEventListener("load", finish);
      script.addEventListener("error", finish);
      if (created) document.head.appendChild(script);
    });
    pendingVendors.set(src, loading);
    return loading;
  }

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
    if (window.srvIsDirty === true || (window.NGIS_UX && window.NGIS_UX.dirty && window.NGIS_UX.dirty.isDirty()) || document.querySelector("[data-ngis-dirty='true'], form[data-dirty='true']")) {
      return "Your unsaved changes will be lost.";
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
        title: "Discard unsaved changes?",
        description: message || "Your unsaved changes will be lost.",
        confirmLabel: "Discard changes",
        cancelLabel: "Keep editing",
        type: "destructive",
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
  var pendingUrl = null;
  var viewStateMemory = new Map();
  var VIEW_STATE_STORAGE_KEY = "ngis_spa_view_state_v1";
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  var currentHistoryKey = "init-" + Date.now();

  try {
    if (!history.state || !history.state.ngisSpa) {
      history.replaceState({ ngisSpa: true, key: currentHistoryKey, scrollY: window.scrollY || 0 }, document.title, window.location.href);
    } else if (history.state.key) {
      currentHistoryKey = history.state.key;
    }
  } catch (_) {}

  function readPersistedStates() {
    try {
      var raw = sessionStorage.getItem(VIEW_STATE_STORAGE_KEY);
      return raw ? (JSON.parse(raw) || {}) : {};
    } catch (_) {
      return {};
    }
  }

  function writePersistedState(key, snapshot) {
    if (!key || !snapshot) return;
    try {
      var store = readPersistedStates();
      store[key] = snapshot;
      var keys = Object.keys(store);
      if (keys.length > 25) {
        keys.sort(function (a, b) { return (store[a].ts || 0) - (store[b].ts || 0); });
        keys.slice(0, keys.length - 25).forEach(function (k) { delete store[k]; });
      }
      sessionStorage.setItem(VIEW_STATE_STORAGE_KEY, JSON.stringify(store));
    } catch (_) {}
  }

  function captureViewState() {
    var mainEl = document.querySelector("main, .main");
    var tabs = [];
    var filters = {};
    if (mainEl) {
      var tablists = mainEl.querySelectorAll('[role="tablist"], .ngis-segmented, .segmented-control');
      Array.prototype.forEach.call(tablists, function (list, listIdx) {
        var active = list.querySelector('[role="tab"][aria-selected="true"], button.active, button.is-active, a.active');
        if (!active) return;
        var items = Array.prototype.slice.call(list.querySelectorAll('[role="tab"], button, a'));
        tabs.push({
          listId: list.id || "",
          listIdx: listIdx,
          tabId: active.id || "",
          tabIndex: items.indexOf(active),
          tabAttr: active.getAttribute("data-tab") || active.getAttribute("data-sa-tab") || active.getAttribute("data-task-tab") || active.getAttribute("data-status") || active.getAttribute("data-view") || ""
        });
      });

      var controls = mainEl.querySelectorAll('input[type="search"][id], input[data-ngis-search][id], select[id]');
      Array.prototype.forEach.call(controls, function (el) {
        if (el.disabled || el.closest(".modal, [role='dialog'], .ngis-sheet-backdrop")) return;
        filters[el.id] = el.value;
      });
    }
    return {
      url: window.location.pathname + window.location.search,
      scrollY: window.scrollY || window.pageYOffset || 0,
      tabs: tabs,
      filters: filters,
      ts: Date.now()
    };
  }

  function restoreViewState(historyKey) {
    var snapshot = (historyKey && viewStateMemory.get(historyKey)) || null;
    if (!snapshot && historyKey) {
      var persisted = readPersistedStates();
      snapshot = persisted[historyKey] || null;
    }
    if (!snapshot) return null;

    function applyControls() {
      var mainEl = document.querySelector("main, .main");
      if (!mainEl) return;
      if (snapshot.filters && typeof snapshot.filters === "object") {
        Object.keys(snapshot.filters).forEach(function (id) {
          var el = document.getElementById(id);
          if (!el || !mainEl.contains(el)) return;
          var nextVal = snapshot.filters[id];
          if (String(el.value) !== String(nextVal)) {
            el.value = nextVal;
            try {
              el.dispatchEvent(new Event(el.tagName === "SELECT" ? "change" : "input", { bubbles: true }));
              if (el.tagName === "SELECT" && window.NGISSelect && typeof window.NGISSelect.sync === "function") {
                window.NGISSelect.sync(el);
              }
            } catch (_) {}
          }
        });
      }
      if (Array.isArray(snapshot.tabs) && snapshot.tabs.length) {
        var tablists = mainEl.querySelectorAll('[role="tablist"], .ngis-segmented, .segmented-control');
        snapshot.tabs.forEach(function (t) {
          var list = (t.listId && document.getElementById(t.listId)) || tablists[t.listIdx];
          if (!list) return;
          var target = (t.tabId && document.getElementById(t.tabId)) || null;
          if (!target && t.tabAttr) {
            target = list.querySelector('[data-tab="' + t.tabAttr + '"], [data-sa-tab="' + t.tabAttr + '"], [data-task-tab="' + t.tabAttr + '"], [data-status="' + t.tabAttr + '"], [data-view="' + t.tabAttr + '"]');
          }
          if (!target && t.tabIndex >= 0) {
            var items = list.querySelectorAll('[role="tab"], button, a');
            target = items[t.tabIndex] || null;
          }
          if (target && target.getAttribute("aria-selected") !== "true" && !target.classList.contains("active") && !target.classList.contains("is-active")) {
            try { target.click(); } catch (_) {}
          }
        });
      }
    }

    applyControls();
    origSetTimeout(applyControls, 90);
    return snapshot;
  }

  function saveCurrentScroll() {
    try {
      var snap = captureViewState();
      var y = snap.scrollY;
      if (scrollMemory) scrollMemory.set(currentHistoryKey, y);
      viewStateMemory.set(currentHistoryKey, snap);
      writePersistedState(currentHistoryKey, snap);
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
    return origFetch(targetUrl, {
      method: "GET",
      credentials: "same-origin",
      headers: buildAuthHeaders(),
      signal: signal
    }).then(function (resp) {
      var finalUrl = resp.url || targetUrl;
      var parsedFinal = new URL(finalUrl, window.location.href);
      if (resp.status >= 500 || resp.status === 429) throw new Error("Page request failed: HTTP " + resp.status);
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

  var cachedTwStyleEl = null;
  function findTailwindStyleEl() {
    if (cachedTwStyleEl && cachedTwStyleEl.isConnected) return cachedTwStyleEl;
    var styles = document.head.querySelectorAll("style");
    for (var i = 0; i < styles.length; i++) {
      var st = styles[i];
      if (st.hasAttribute("data-ngis-tw-style")) {
        cachedTwStyleEl = st;
        return st;
      }
      if (!st.id && !st.hasAttribute("data-ngis-page-style") && !st.hasAttribute("data-ngis-shell") &&
        st.getAttribute("type") !== "text/tailwindcss" &&
        st.textContent && st.textContent.indexOf("--tw-border-spacing-x") !== -1) {
        st.setAttribute("data-ngis-tw-style", "1");
        cachedTwStyleEl = st;
        return st;
      }
    }
    return null;
  }

  function setTailwindStyleEnabled(enabled) {
    var st = findTailwindStyleEl();
    if (!st) return st;
    if (enabled) {
      st.disabled = false;
      st.removeAttribute("media");
      st.removeAttribute("data-ngis-tw-disabled");
    } else {
      st.media = "not all";
      st.disabled = true;
      st.setAttribute("data-ngis-tw-disabled", "1");
    }
    return st;
  }

  function positionTailwindBeforeShell(twNode) {
    if (!twNode || !twNode.isConnected) return;
    var shellNodes = document.head.querySelectorAll('link[rel="stylesheet"][data-ngis-shell], style[data-ngis-shell], style#ngis-app-css');
    var firstShell = null;
    for (var i = 0; i < shellNodes.length; i++) {
      if (shellNodes[i].getAttribute("media") !== "not all") {
        firstShell = shellNodes[i];
        break;
      }
    }
    if (firstShell && firstShell.parentNode === document.head) {
      document.head.insertBefore(twNode, firstShell);
    }
  }

  function syncAndCompileTailwind(hasDestTailwind, signal) {
    if (!hasDestTailwind || typeof window.tailwind === "undefined") {
      if (!hasDestTailwind) setTailwindStyleEnabled(false);
      return Promise.resolve(null);
    }
    var styleEl = setTailwindStyleEnabled(true);
    return new Promise(function (resolve) {
      if (signal && signal.aborted) { resolve(styleEl); return; }
      // Let all synchronous DOM/hydrate/syncRoute MutationObserver callbacks
      // flush BEFORE triggering a clean pf(true) compilation of the final DOM.
      origSetTimeout(function () {
        if (signal && signal.aborted) { resolve(styleEl); return; }
        var targetEl = findTailwindStyleEl() || styleEl;
        var done = false;
        var obs = null;
        var timer = 0;
        function finish() {
          if (done) return;
          done = true;
          if (obs) { try { obs.disconnect(); } catch (_) {} }
          if (timer) origClearTimeout(timer);
          if (signal) signal.removeEventListener("abort", finish);
          var finalNode = findTailwindStyleEl() || targetEl;
          positionTailwindBeforeShell(finalNode);
          resolve(finalNode);
        }
        if (signal) signal.addEventListener("abort", finish, { once: true });
        if (targetEl) {
          obs = new MutationObserver(finish);
          obs.observe(targetEl, { childList: true, characterData: true, subtree: true });
        } else {
          obs = new MutationObserver(function () {
            var found = findTailwindStyleEl();
            if (found && found.textContent && found.textContent.indexOf("--tw-border-spacing-x") !== -1) {
              finish();
            }
          });
          obs.observe(document.head, { childList: true, subtree: true, characterData: true });
        }
        timer = origSetTimeout(finish, 400);
        try {
          var cfg = window.tailwind.config;
          window.tailwind.config = (cfg && typeof cfg === "object")
            ? Object.assign({}, cfg)
            : {};
        } catch (_) {
          finish();
        }
      }, 0);
    });
  }

  function preparePageStyles(doc, finalUrl, signal) {
    var pending = [];
    var styles = [];
    var shellStyles = Array.from(document.head.querySelectorAll('link[rel="stylesheet"][data-ngis-shell], style[data-ngis-shell], style#ngis-app-css'));
    var fixedShell = /\/(?:ui-cleanup|interactions)\.css$/;
    var declaredPaths = new Set();
    function stylesheetKey(url) {
      var parsed = new URL(url);
      if (parsed.origin !== location.origin) return parsed.origin + parsed.pathname + parsed.search;
      return parsed.origin + parsed.pathname;
    }
    shellStyles.forEach(function (node) {
      if (node.tagName === "LINK" && !node.hasAttribute("data-ngis-shell-media")) {
        node.setAttribute("data-ngis-shell-media", node.getAttribute("media") || "");
      }
    });
    // Content-local styles move with their owning nodes. Stage document-level
    // styles in destination order without changing the current page's cascade.
    var declarations = doc.querySelectorAll('head link[rel="stylesheet"], head style, body > link[rel="stylesheet"], body > style');
    declarations.forEach(function (source) {
      if (source.tagName === "LINK") {
        var path = stylesheetKey(new URL(source.getAttribute("href"), finalUrl).href);
        if (fixedShell.test(path) && shellStyles.some(function (link) { return link.href && stylesheetKey(link.href) === path; })) return;
        declaredPaths.add(path);
      }
      var node = document.importNode(source, true);
      var media = node.getAttribute("media");
      styles.push({ node: node, media: media });
      if (node.tagName === "STYLE") {
        // Keep media="not all" (not active) until mount, unless text/tailwindcss
        if (node.getAttribute("type") === "text/tailwindcss") {
          node.setAttribute("data-ngis-page-style", "1");
        } else {
          node.setAttribute("media", "not all");
        }
        document.head.appendChild(node);
        return;
      }
      node.setAttribute("media", "not all");
      node.href = new URL(source.getAttribute("href"), finalUrl).href;
      node.removeAttribute("title");
      pending.push(new Promise(function (resolve, reject) {
        function finish(error) {
          origClearTimeout(timeout);
          node.onload = node.onerror = null;
          if (signal) signal.removeEventListener("abort", abort);
          if (error) reject(error);
          else resolve();
        }
        function abort() { finish(new DOMException("Navigation cancelled", "AbortError")); }
        var timeout = origSetTimeout(function () {
          finish(new Error("Stylesheet timed out: " + node.href));
        }, 8000);
        node.onload = function () { finish(); };
        node.onerror = function () {
          // External fonts and legacy icon fonts are optional enhancements.
          finish(new URL(node.href).origin === location.origin
            ? new Error("Stylesheet failed: " + node.href) : null);
        };
        if (signal && signal.aborted) return abort();
        if (signal) signal.addEventListener("abort", abort, { once: true });
        document.head.appendChild(node);
      }));
    });

    return {
      ready: Promise.all(pending),
      discard: function () { styles.forEach(function (style) { style.node.remove(); }); },
      mount: function () {
        var nonFixed = [];
        var fixed = [];
        shellStyles.forEach(function (node) {
          if (node.tagName === "STYLE") {
            nonFixed.push(node);
            return;
          }
          var key = stylesheetKey(node.href);
          if (!fixedShell.test(key) && declaredPaths.has(key)) {
            node.media = "not all";
          } else {
            var origMedia = node.getAttribute("data-ngis-shell-media");
            if (origMedia) node.setAttribute("media", origMedia);
            else node.removeAttribute("media");
            if (fixedShell.test(key)) fixed.push(node);
            else nonFixed.push(node);
          }
        });
        styles.forEach(function (style) {
          style.node.setAttribute("data-ngis-page-style", "1");
          if (style.media === null) style.node.removeAttribute("media");
          else style.node.setAttribute("media", style.media);
        });
        // Re-append shell override styles after page declarations in direct-startup order.
        nonFixed.forEach(function (node) { document.head.appendChild(node); });
        fixed.forEach(function (node) { document.head.appendChild(node); });
      }
    };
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
    var deferred = [];
    Array.prototype.forEach.call(doc.querySelectorAll("script"), function (sc) {
      var type = (sc.getAttribute("type") || "").trim().toLowerCase();
      if (type && type !== "text/javascript" && type !== "application/javascript") return;
      var rawSrc = sc.getAttribute("src");
      if (rawSrc) {
        var absSrc;
        try { absSrc = new URL(rawSrc, finalUrl).href; } catch (_) { return; }
        if (isSharedShellScript(absSrc)) return;
        (sc.hasAttribute("defer") ? deferred : list).push({ kind: "external", src: absSrc });
      } else {
        var code = sc.textContent || "";
        if (!code.trim()) return;
        // Skip trivial theme init snippet that enforces data-theme on initial load
        if (code.indexOf("ngis-theme") !== -1 && code.length < 180 && code.indexOf("window.PAGE") === -1) return;
        list.push({ kind: "inline", code: code, id: sc.id || "" });
      }
    });
    return list.concat(deferred);
  }

  function importPageContent(source) {
    var content = document.importNode(source, true);
    // Scripts are initialized in document order by the lifecycle, never by insertion.
    content.querySelectorAll("script").forEach(function (script) {
      var type = script.getAttribute("type");
      if (!type || /^(?:text|application)\/javascript$|^module$/i.test(type.trim())) script.remove();
    });
    return content;
  }

  function syncShellHtmlState(destHtmlEl) {
    var htmlEl = document.documentElement;
    if (!htmlEl) return;
    var wasStickyReady = htmlEl.classList.contains("ngis-sticky-ready");
    var currentTheme = htmlEl.getAttribute("data-theme") || "light";
    var destClasses = (destHtmlEl && destHtmlEl.className) ? String(destHtmlEl.className).trim() : "";

    htmlEl.className = destClasses;
    if (wasStickyReady) htmlEl.classList.add("ngis-sticky-ready");
    if (currentTheme === "dark") {
      htmlEl.classList.remove("light");
      htmlEl.classList.add("dark");
    } else {
      htmlEl.classList.remove("dark");
    }
    if (destHtmlEl && destHtmlEl.hasAttribute("lang")) {
      htmlEl.setAttribute("lang", destHtmlEl.getAttribute("lang"));
    }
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

  function resetScrollToTop() {
    window.scrollTo(0, 0);
    if (document.documentElement) document.documentElement.scrollTop = 0;
    if (document.body) document.body.scrollTop = 0;
    var mainEl = document.querySelector(".main, main");
    if (mainEl && typeof mainEl.scrollTop === "number") mainEl.scrollTop = 0;
  }

  function restoreScrollPosition(urlObj, options) {
    if (options && typeof options.restoreScrollY === "number") {
      var targetY = Math.max(0, options.restoreScrollY);
      var cancelled = false;
      function cancelRestore() { cancelled = true; cleanupListeners(); }
      function cleanupListeners() {
        window.removeEventListener("wheel", cancelRestore, { passive: true });
        window.removeEventListener("touchstart", cancelRestore, { passive: true });
        window.removeEventListener("keydown", cancelRestore);
      }
      window.addEventListener("wheel", cancelRestore, { passive: true });
      window.addEventListener("touchstart", cancelRestore, { passive: true });
      window.addEventListener("keydown", cancelRestore);

      function applyY() {
        if (cancelled) return;
        window.scrollTo(0, targetY);
      }
      applyY();
      if (typeof window.requestAnimationFrame === "function") {
        window.requestAnimationFrame(applyY);
      }
      origSetTimeout(applyY, 120);
      origSetTimeout(function () {
        applyY();
        cleanupListeners();
      }, 260);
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
    resetScrollToTop();
    if (typeof window.requestAnimationFrame === "function") {
      window.requestAnimationFrame(resetScrollToTop);
    }
  }

  /* ── 6b. IMMEDIATE PAGE-TYPE-MATCHED ROUTE SKELETON ──────────────────────
     Shown synchronously at navigation start (before any network request) so
     the user never sees a half-rendered destination or a stale page. The global
     shell (brand, sidebar, topbar, search, profile) stays mounted throughout. */

  function classifySkeletonType(url) {
    var path = "";
    try { path = new URL(url, window.location.href).pathname.toLowerCase(); } catch (_) {}
    var file = path.split("/").pop() || "";
    var stem = file.replace(/\.html?$/, "");
    if (/^(?:teacher|student|admin|principal)\.html$/.test(stem) || /(?:dashboard|overview|home)/.test(stem)) return "dashboard";
    if (/(?:calendar|timetable|schedule)/.test(stem)) return "calendar";
    if (/(?:profile|account|student-detail|teacher-detail|profiles)/.test(stem)) return "profile";
    if (/(?:report|transcript|gradebook|grades|analytics|exam-results)/.test(stem)) return "report";
    if (/(?:form|settings|create|new|edit|register|apply|compose|upload|incident|message)/.test(stem)) return "form";
    return "table";
  }

  function fallbackSkeletonHtml(type) {
    var bar = function (w, h) {
      return '<span class="ngis-sk-text ngis-sk-shimmer" style="display:block;width:' + w + '%;height:' + h + 'px;"></span>';
    };
    var head = '<div class="ngis-sk-head">' + bar(34, 24) + bar(24, 36) + '</div>';
    var card = '<div class="ngis-sk-card" style="min-height:120px;">' + bar(45, 14) + bar(75, 12) + bar(60, 12) + '</div>';
    var rows = "";
    for (var i = 0; i < 5; i++) {
      rows += '<div class="ngis-sk-row"><span class="ngis-sk-avatar ngis-sk-shimmer"></span>' + bar(45 + (i % 3) * 12, 13) + bar(22, 11) + '</div>';
    }
    return '<div class="ngis-sk-wrap">' + head + card + '<div class="ngis-sk-table-container">' + rows + '</div></div>';
  }

  function buildRouteSkeletonMarkup(type) {
    var api = window.NGIS_SKELETON;
    var builder = api && typeof api[type] === "function" ? api[type] : (api && typeof api.table === "function" ? api.table : null);
    var inner;
    try {
      inner = builder ? builder({}) : fallbackSkeletonHtml(type);
    } catch (_) {
      inner = fallbackSkeletonHtml(type);
    }
    return '<div id="ngisRouteSkeleton" data-ngis-page-node="1" data-skeleton-type="' + type + '" ' +
      'aria-busy="true" aria-label="Loading page" style="width:100%;max-width:100%;box-sizing:border-box;padding:var(--page-py,24px) var(--page-px,28px);">' +
      inner + '</div>';
  }

  function showRouteSkeleton(url, navId) {
    var liveMain = document.querySelector(".shell > .main, .shell > main") || document.querySelector(".main, main#main, main");
    if (!liveMain) return;
    var type = classifySkeletonType(url);
    // Replace the previous page's content with the destination skeleton so the
    // user never sees a stale or half-rendered page beneath the loader, while
    // the global shell (brand, sidebar, topbar, profile) stays mounted.
    liveMain.innerHTML = buildRouteSkeletonMarkup(type);
    liveMain.setAttribute("aria-busy", "true");
    document.dispatchEvent(new CustomEvent("ngis:skeleton", { detail: { url: url, type: type, navId: navId } }));
  }

  function clearRouteSkeleton() {
    var skeleton = document.getElementById("ngisRouteSkeleton");
    if (skeleton && skeleton.parentNode) skeleton.parentNode.removeChild(skeleton);
    var liveMain = document.querySelector(".shell > .main, .shell > main") || document.querySelector(".main, main#main, main");
    if (liveMain) liveMain.removeAttribute("aria-busy");
  }

  function showNavigationError(url) {
    clearRouteSkeleton();
    var status = document.getElementById("ngisNavigationError");
    if (status) status.remove();
    status = document.createElement("div");
    status.id = "ngisNavigationError";
    status.setAttribute("data-ngis-page-node", "1");
    status.setAttribute("role", "alert");
    status.className = "ngis-nav-error";
    status.style.cssText = "margin:24px 28px;padding:28px;background:var(--color-surface,#FFF);border:1px solid var(--color-border,#E1E9E3);border-radius:12px;max-width:560px;";
    var title = document.createElement("h3");
    title.textContent = "Could not load this page";
    title.style.cssText = "font-size:16px;margin:0 0 8px;";
    var desc = document.createElement("p");
    desc.textContent = "Something went wrong while opening this page. Your data is safe.";
    desc.style.cssText = "font-size:13px;opacity:.75;margin:0 0 16px;";
    var retry = document.createElement("button");
    retry.type = "button";
    retry.textContent = "Retry";
    retry.className = "btn btn-primary";
    retry.addEventListener("click", function () {
      navigate(url);
    });
    status.appendChild(title);
    status.appendChild(desc);
    status.appendChild(retry);
    var content = document.querySelector(".shell > .main, .shell > main, main, .main");
    if (content) content.prepend(status);
    else document.body.prepend(status);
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

    if (!options.isPopState && activeAbort && pendingUrl === resolvedUrl) return Promise.resolve(false);

    // Cancel any previous outdated navigation fetch immediately
    if (activeAbort) {
      try { activeAbort.abort(); } catch (_) {}
      activeAbort = null;
    }

    var navId = ++navCounter;
    var controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    activeAbort = controller;
    pendingUrl = resolvedUrl;
    if (progressState.visible) progressReset();
    var stagedStyles;
    var timedOut = false;
    var requestTimeout = controller && origSetTimeout(function () {
      timedOut = true;
      controller.abort();
    }, 15000);
    document.dispatchEvent(new CustomEvent("ngis:before-navigate", { detail: { url: resolvedUrl } }));
    var committed = false;

    // Capture the outgoing page's scroll / tab / filter state BEFORE the
    // skeleton replaces its DOM, so Back/Forward can restore it accurately.
    if (!options.isPopState) saveCurrentScroll();

    // Immediately show a page-type-matched skeleton and start the progress bar
    // synchronously on navigation start (no delay, no spinner over a broken page).
    progressStart(navId);
    showRouteSkeleton(resolvedUrl, navId);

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

        var liveMain = document.querySelector(".shell > .main, .shell > main") || document.querySelector(".main, main#main, main");
        var destMain = doc.querySelector(".main, main#main, main");
        if (!liveMain || !destMain) {
          progressReset(navId);
          window.location.assign(finalUrl);
          return false;
        }

        markInitialPageOwnedArtifacts();
        var signal = controller ? controller.signal : undefined;
        stagedStyles = preparePageStyles(doc, finalUrl, signal);
        var pageScripts = collectPageScripts(doc, finalUrl);
        var scriptsReady = Promise.all(pageScripts.map(function (item) {
          if (item.kind === "external") {
            return fetchScriptText(item.src, signal).then(function (code) {
              return { code: code, label: item.src };
            });
          }
          return { code: item.code, label: item.id || (parsedFinal.pathname + "#inline") };
        }));

        return Promise.all([stagedStyles.ready, ensureDestinationVendors(doc, finalUrl), scriptsReady])
          .then(function (prepared) {
          if (navId !== navCounter) return false;
          var resolvedScripts = prepared[2];
          var importedMain = importPageContent(destMain);
          var detached = Array.from(doc.body.children).filter(function (child) {
            if (child === destMain || child.contains(destMain)) return false;
            if (child.matches('script, style, link[rel="stylesheet"], .toast-wrap')) return false;
            return !SHELL_ROOT_IDS[child.id];
          }).map(importPageContent);

          // Scroll/view state was already captured at navigation start, before
          // the skeleton replaced the previous page's DOM.

          // Tear down previous page listeners, timers, detached modals, and unneeded page styles
          document.dispatchEvent(new CustomEvent("ngis:page-destroy", { detail: { nextUrl: finalUrl } }));

          // Update URL via History API before script execution so relative paths resolve cleanly
          var newTitle = (doc.title || "").trim() || document.title;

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

          var hasDestTailwind = Array.prototype.some.call(doc.querySelectorAll("script[src]"), function (s) {
            return (s.getAttribute("src") || "").indexOf("cdn.tailwindcss.com") !== -1;
          });

          teardownCurrentPage();
          if (!hasDestTailwind) setTailwindStyleEnabled(false);
          else setTailwindStyleEnabled(true);
          stagedStyles.mount();
          committed = true;
          document.title = newTitle;

          // Update <html> & <body> classes / attributes cleanly
          syncShellHtmlState(doc.documentElement);
          var activePortal = (window.NGISLayout && window.NGISLayout.getPortalRole)
            ? window.NGISLayout.getPortalRole()
            : (document.body.getAttribute("data-role") || "student");
          syncShellBodyState(doc.body, activePortal);

          // Import the full main element so page-specific ARIA and data
          // attributes survive navigation along with its children.
          var sidebarEl = document.getElementById("sidebar");
          if (sidebarEl && sidebarEl.classList.contains("collapsed") && window.innerWidth > 1024) {
            importedMain.classList.add("sidebar-collapsed");
          }
          // Hold visual reveal cleanly until async Tailwind compilation (if used) finishes
          // so users never see a brief unstyled layout jump.
          if (hasDestTailwind && typeof window.tailwind !== "undefined") {
            importedMain.style.visibility = "hidden";
          }
          // Skeleton lived inside liveMain, so replaceWith removes it atomically
          // with the completed destination content (no flash of empty space).
          liveMain.replaceWith(importedMain);
          liveMain = importedMain;
          if (document.getElementById("ngisRouteSkeleton")) clearRouteSkeleton();

          // Mount destination detached modals/drawers placed outside </main>
          detached.forEach(function (child) {
            child.setAttribute("data-ngis-page-node", "1");
            document.body.appendChild(child);
          });

          // Reset prior Tailwind theme config cleanly before executing destination scripts
          if (hasDestTailwind && typeof window.tailwind !== "undefined") {
            try { window.tailwind.config = {}; } catch (_) {}
          }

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

          // Re-wire shared interactive layers & detached nodes without duplicating shell listeners
          try {
            if (typeof window.NGISAppInit === "function") window.NGISAppInit();
            if (window.NGIS && typeof window.NGIS.hydrate === "function") {
              window.NGIS.hydrate(liveMain);
              detached.forEach(function (child) { window.NGIS.hydrate(child); });
              if (typeof window.NGIS.normalize === "function") {
                window.NGIS.normalize(liveMain);
                detached.forEach(function (child) { window.NGIS.normalize(child); });
              }
            }
            if (window.NGIS3D && typeof window.NGIS3D.hydrate === "function") {
              window.NGIS3D.hydrate(liveMain);
              detached.forEach(function (child) { window.NGIS3D.hydrate(child); });
            }
            if (window.NGISTeacherPortal && typeof window.NGISTeacherPortal.sync === "function") {
              window.NGISTeacherPortal.sync(liveMain);
              detached.forEach(function (child) { window.NGISTeacherPortal.replaceIcons(child); });
            }
            if (window.SmartDisclosure && typeof window.SmartDisclosure.init === "function") {
              window.SmartDisclosure.init(liveMain);
            }
            if (window.NGISLayout && typeof window.NGISLayout.syncRoute === "function") window.NGISLayout.syncRoute(finalUrl, window.PAGE);
            if (window.NGISChipNav && typeof window.NGISChipNav.syncRoute === "function") window.NGISChipNav.syncRoute(finalUrl, window.PAGE);
            if (window.NGIS_NAVBAR && typeof window.NGIS_NAVBAR.syncRoute === "function") window.NGIS_NAVBAR.syncRoute(finalUrl, window.PAGE);
            if (window.NGIS_SIDEBAR && typeof window.NGIS_SIDEBAR.gateCurrentPage === "function") window.NGIS_SIDEBAR.gateCurrentPage();
          } catch (syncErr) {
            console.warn("[NGISRouter] Shell sync warning:", syncErr);
          }

          return syncAndCompileTailwind(hasDestTailwind, signal).then(function () {
            if (navId !== navCounter) return false;
            liveMain.style.visibility = "";
            try {
              if (window.NGISSticky && typeof window.NGISSticky.retarget === "function") window.NGISSticky.retarget();
            } catch (_) {}
            try {
              if (window.Chart && window.Chart.instances) {
                Object.keys(window.Chart.instances).forEach(function (k) {
                  try { window.Chart.instances[k].resize(); } catch (_) {}
                });
              }
            } catch (_) {}

            document.dispatchEvent(new CustomEvent("ngis:page-ready", { detail: { url: finalUrl, main: liveMain } }));
            if (options && options.isPopState) {
              restoreViewState(options.popHistoryKey || currentHistoryKey);
            }
            restoreScrollPosition(parsedFinal, options);
            if (progressState.activeToken === navId) progressComplete(navId);

            try {
              document.dispatchEvent(new CustomEvent("ngis:navigated", { detail: { url: finalUrl, title: newTitle } }));
            } catch (_) {}
            return true;
          });
        });
      })
      .catch(function (err) {
        if (err && err.name === "AbortError" && !timedOut) {
          // Newer navigation already took over progress bar
          return false;
        }
        if (navId === navCounter) {
          progressReset(navId);
          console.error("[NGISRouter] Navigation failed:", err);
          if (committed || options.isPopState) {
            window.location.assign(resolvedUrl);
          } else {
            showNavigationError(resolvedUrl);
          }
        }
        return false;
      })
      .finally(function () {
        if (requestTimeout) origClearTimeout(requestTimeout);
        if (stagedStyles && !committed) stagedStyles.discard();
        if (activeAbort === controller) {
          activeAbort = null;
          pendingUrl = null;
        }
      });
  }

  /* ── 7. CLICK DELEGATION & HISTORY POPSTATE ──────────────────────────── */
  function attachRouterEvents() {
    ensureProgressDom();

    function announceInitialPage() {
      if (navCounter) return;
      var main = document.querySelector(".shell > .main, .shell > main, .main, main");
      if (main) document.dispatchEvent(new CustomEvent("ngis:page-ready", {
        detail: { url: window.location.href, main: main }
      }));
    }
    if (document.readyState === "complete") announceInitialPage();
    else origWinAdd("load", announceInitialPage, { once: true });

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
      saveCurrentScroll();
      var savedY = scrollMemory && st.key && scrollMemory.has(st.key)
        ? scrollMemory.get(st.key)
        : (typeof st.scrollY === "number" ? st.scrollY : 0);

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
    origWinAdd("pagehide", saveCurrentScroll);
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
    registerCleanup: function (dispose) {
      if (typeof dispose !== "function") return;
      if (!currentScope) currentScope = createEmptyScope();
      currentScope.disposers.push(dispose);
    },
    hasUnsavedChanges: function () { return Boolean(checkUnsavedChanges()); },
    saveViewState: saveCurrentScroll,
    getViewState: function (key) { return viewStateMemory.get(key || currentHistoryKey) || null; },
    getProgress: function () { return window.NGISProgress; }
  };
  window.NGISNav = window.NGISRouter;
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.router = window.NGISRouter;
  window.NGIS.nav = window.NGISNav;
  window.NGIS.progress = window.NGISProgress;

})(window, document);
