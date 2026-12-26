/* ============================================================================
   NGIS-SYSTEM — Centralized Mobile Pull-to-Refresh & Reconciliation Engine
   Three Mandatory Reference-Video Rules:
     1. Respond at once  — immediate touch-tracking feedback with natural resistance
     2. Say when         — accurate per-page last-updated relative timestamp
     3. Slide the new in — stable-ID DOM reconciliation with smooth new-item entry
   Frontend-only DEMO architecture: NEVER calls location.reload(), NEVER issues
   unwanted backend calls, and protects #ngisChipDock, topbar, sidebar, and forms.
   ============================================================================ */
(function (window, document) {
  'use strict';

  if (window.NGIS_REFRESH && window.NGIS_REFRESH._initialized) return;

  var CONFIG = {
    detectPx: 10,
    thresholdPx: 72,
    maxPullPx: 112,
    mobileMaxWidth: 1024,
    tsTickMs: 30000
  };

  /* CSS custom properties in design-tokens.css are the single source of truth
     for gesture thresholds; JS fallbacks keep the engine safe before CSS loads. */
  function readTokenPx(name, fallback) {
    try {
      var cs = window.getComputedStyle(document.documentElement);
      var n = parseFloat(cs.getPropertyValue(name));
      return isFinite(n) && n > 0 ? n : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function syncConfigFromTokens() {
    CONFIG.detectPx = readTokenPx('--ngis-ptr-detect', 10);
    CONFIG.thresholdPx = readTokenPx('--ngis-ptr-threshold', 72);
    CONFIG.maxPullPx = readTokenPx('--ngis-ptr-max-pull', 112);
  }

  /* ── 1. Intelligent 3-Category Page Classifier ─────────────────────────── */
  /* Category C — auth, error, onboarding, previews, document viewers, modals,
     and full-page drag-and-drop builders that must never trigger a pull. */
  var PROTECTED_PATTERNS = [
    /(^|\/)(index|login|register|signup)\.html$/i,
    /admin-modal-/i,
    /(^|\/)(offline|404|error|access-denied|onboarding|transcript-viewer|motion-preview|design-system-preview|empty-states-demo|ux-demo|principal-timetable-builder)\.html$/i
  ];

  /* Category B — context-aware academic/configuration views where refresh is
     allowed only when no editing, unsaved change, or inner scroll is active. */
  var CONTEXT_AWARE_PATTERNS = [
    /profile/i,
    /timetable/i,
    /calendar/i,
    /grade/i,
    /exam/i,
    /lesson-details/i,
    /settings/i,
    /security/i,
    /assign/i,
    /verify/i,
    /school-information/i,
    /roles-permissions/i,
    /system-general-setting/i,
    /system-exam-config/i,
    /system-school-(week|year)/i,
    /system-schedule/i,
    /department-detail/i,
    /campus\.html$/i,
    /data-dictionary/i,
    /dashboard-content/i,
    /help-support/i
  ];

  function getPagePath() {
    return (window.location && window.location.pathname ? window.location.pathname : '/').toLowerCase();
  }

  function classifyPage(path) {
    var p = (path || getPagePath()).toLowerCase();
    if (document.body && document.body.getAttribute('data-ptr') === 'disabled') return 'C';
    if (document.body && document.body.getAttribute('data-ptr') === 'context') return 'B';
    for (var i = 0; i < PROTECTED_PATTERNS.length; i++) {
      if (PROTECTED_PATTERNS[i].test(p)) return 'C';
    }
    for (var j = 0; j < CONTEXT_AWARE_PATTERNS.length; j++) {
      if (CONTEXT_AWARE_PATTERNS[j].test(p)) return 'B';
    }
    return 'A';
  }

  function prefersReducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  /* ── 2. Centralized State Machine ──────────────────────────────────────── */
  var state = {
    status: 'idle', // idle | pulling | ready | refreshing | updated | no-changes | error | cancelled
    category: 'A',
    pullY: 0,
    runToken: 0,
    lastUpdatedAt: 0,
    registered: null,
    shellRegistered: null,
    listenersBound: false,
    tickTimer: 0,
    resetTimer: 0,
    indicatorEl: null,
    labelEl: null,
    arcEl: null,
    liveEl: null,
    freshnessEl: null,
    freshnessTextEl: null,
    freshnessBtnEl: null
  };

  var touch = {
    active: false,
    decided: false,
    pulling: false,
    startX: 0,
    startY: 0,
    targetEl: null
  };

  /* ── 3. Timestamp Storage & Relative Formatting (Rule 2 — Say When) ────── */
  function activeScope() {
    if (state.registered && state.registered.scope) return state.registered.scope;
    if (state.shellRegistered && state.shellRegistered.scope) return state.shellRegistered.scope;
    return '';
  }

  function tsStorageKey() {
    var scope = activeScope() ? ':' + activeScope() : '';
    return 'ngis_ptr_ts:' + getPagePath() + scope;
  }

  function readStoredTimestamp() {
    try {
      var raw = sessionStorage.getItem(tsStorageKey());
      var num = raw ? parseInt(raw, 10) : 0;
      if (num && isFinite(num)) return num;
    } catch (_) {}
    // Never manufacture a timestamp. "Updated just now" is only truthful
    // after a successful refresh has actually persisted a timestamp.
    return 0;
  }

  function writeStoredTimestamp(ms) {
    state.lastUpdatedAt = ms;
    try { sessionStorage.setItem(tsStorageKey(), String(ms)); } catch (_) {}
  }

  function formatRelativeTime(ms) {
    if (!ms || !isFinite(ms)) return 'Not refreshed yet';
    var diffSec = Math.max(0, Math.floor((Date.now() - ms) / 1000));
    if (diffSec < 45) return 'Updated just now';
    var mins = Math.floor(diffSec / 60);
    if (mins < 60) return 'Updated ' + mins + ' min ago';
    var hrs = Math.floor(mins / 60);
    if (hrs < 24) return 'Updated ' + hrs + (hrs === 1 ? ' hour ago' : ' hours ago');
    return 'Updated earlier';
  }

  function updateFreshnessLabel(overrideText, isError) {
    if (!state.freshnessEl || !state.freshnessTextEl) return;
    state.freshnessEl.classList.toggle('is-error', Boolean(isError));
    state.freshnessTextEl.textContent = overrideText || formatRelativeTime(state.lastUpdatedAt);
  }

  /* ── 4. Protected Overlay, Form, Upload & Scroll Safety Checks ─────────── */
  function isEffectivelyVisible(el) {
    if (!el || el.nodeType !== 1) return false;
    var cur = el;
    while (cur && cur !== document.documentElement) {
      var cs = window.getComputedStyle(cur);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) <= 0.05) {
        return false;
      }
      cur = cur.parentElement;
    }
    var rects = el.getClientRects();
    return Boolean(rects && rects.length && rects[0].width > 0 && rects[0].height > 0);
  }

  function isProtectedState() {
    if (state.category === 'C') return true;
    var b = document.body;
    if (!b) return true;
    if (
      b.classList.contains('ngis-sheet-open') ||
      b.classList.contains('ngis-modal-open') ||
      b.classList.contains('ngis-viewport-lock') ||
      b.classList.contains('exed-mobile-open') ||
      b.classList.contains('exres-modal-open') ||
      b.classList.contains('ngis-kb-open')
    ) return true;

    if (document.querySelector(
      '.scrim.show, .ngis-menu.is-open, .ngis-sheet-backdrop.is-open, ' +
      '#ngisUploadFeedbackOverlay.is-open, .uf-overlay.is-open, ' +
      '[data-ngis-uploading="true"], .exam-dragging, [data-dragging="true"]'
    )) return true;

    // Protect any genuinely visible modal dialog. Dormant sheets/menus are kept
    // in the DOM with opacity > 0 inside a display:none parent — check the full
    // ancestor chain and client rects so idle pages are never falsely blocked.
    var dialogs = document.querySelectorAll('[role="dialog"]:not(.hidden):not([hidden])');
    for (var i = 0; i < dialogs.length; i++) {
      if (isEffectivelyVisible(dialogs[i])) return true;
    }

    // Protect unsaved changes
    if (window.NGISBackNav && typeof window.NGISBackNav.isDirty === 'function' && window.NGISBackNav.isDirty()) {
      return true;
    }
    if (document.querySelector('[data-dirty="true"], form.is-dirty')) return true;

    // Context-aware Category B guard: never refresh while user is editing an input/textarea
    var ae = document.activeElement;
    if (ae && /^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName)) {
      if (state.category === 'B' || ae.closest('form')) return true;
    }
    if (ae && ae.isContentEditable) return true;

    var registrations = [state.registered, state.shellRegistered];
    for (var r = 0; r < registrations.length; r++) {
      if (registrations[r] && typeof registrations[r].canRefresh === 'function') {
        try { if (registrations[r].canRefresh() === false) return true; } catch (_) {}
      }
    }

    return false;
  }

  function hasScrolledAncestor(node) {
    var cur = node;
    while (cur && cur !== document.body && cur !== document.documentElement) {
      if (cur.nodeType === 1) {
        if (cur.scrollTop > 0) return true;
        if (cur.closest && cur.closest('.ngis-matrix-scroll, .ks-timetable-scroll, [data-ptr-ignore]')) {
          if (cur.scrollTop > 0) return true;
        }
      }
      cur = cur.parentNode;
    }
    return false;
  }

  function isAtTopBoundary() {
    var scrollY = window.pageYOffset || document.documentElement.scrollTop || (document.body ? document.body.scrollTop : 0) || 0;
    return scrollY <= 1;
  }

  function getContentTarget() {
    return (
      document.querySelector('main > .tp-workspace') ||
      document.querySelector('main > .subpage-container') ||
      document.querySelector('main > .page') ||
      document.querySelector('.main > .page') ||
      document.querySelector('main')
    );
  }

  /* ── 5. DOM Elements: Indicator, Live Region & Subtle Freshness Label ──── */
  var REFRESH_SVG =
    '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" ' +
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="23 4 23 10 17 10"></polyline>' +
    '<path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path></svg>';

  function ensureUI() {
    if (!state.indicatorEl || !state.indicatorEl.isConnected) {
      var ind = document.createElement('div');
      ind.id = 'ngisPtrIndicator';
      ind.className = 'ngis-ptr-indicator';
      ind.setAttribute('aria-hidden', 'true');
      ind.innerHTML =
        '<span class="ngis-ptr-spinner">' +
          '<svg viewBox="0 0 24 24"><circle class="ngis-ptr-arc" cx="12" cy="12" r="8"></circle></svg>' +
        '</span>' +
        '<span class="ngis-ptr-label">Pull to refresh</span>';
      document.body.appendChild(ind);
      state.indicatorEl = ind;
      state.labelEl = ind.querySelector('.ngis-ptr-label');
      state.arcEl = ind.querySelector('.ngis-ptr-arc');
    }

    if (!state.liveEl || !state.liveEl.isConnected) {
      var live = document.createElement('div');
      live.id = 'ngisPtrLive';
      live.className = 'ngis-ptr-sr-live';
      live.setAttribute('role', 'status');
      live.setAttribute('aria-live', 'polite');
      document.body.appendChild(live);
      state.liveEl = live;
    }

    mountFreshnessLabel();
  }

  function mountFreshnessLabel() {
    if (state.category === 'C') return;
    var existing = document.getElementById('ngisPtrFreshness');
    if (existing && existing.isConnected) {
      state.freshnessEl = existing;
      state.freshnessTextEl = existing.querySelector('.ngis-ptr-freshness-text');
      state.freshnessBtnEl = existing.querySelector('.ngis-ptr-freshness-btn');
      updateFreshnessLabel();
      return;
    }

    // Mount subtly inside the existing page heading without creating a second
    // header or enlarging the topbar. Supports banner, hero, compact and
    // workspace-dashboard header architectures across all portals.
    var pageH1 = document.querySelector('main h1');
    var host =
      document.querySelector('.ngis-page-banner-text') ||
      document.querySelector('.tp-page-heading') ||
      document.querySelector('.sa-title-block') ||
      document.querySelector('.ngis-compact-header-main') ||
      document.querySelector('.hero-text') ||
      document.querySelector('.workspace-hero-text') ||
      (pageH1 && pageH1.parentElement) ||
      document.querySelector('.lf-header');
    if (!host) return;
    // Never mount inside fixed topbar / legacy hero-topbar chrome or bottom dock.
    if (host.closest('.hero-topbar, .topbar, .htb-bar, #ngisGlobalNavbar, .ngis-navbar, #ngisChipDock, #htbDropdown')) return;

    var wrap = document.createElement('div');
    wrap.id = 'ngisPtrFreshness';
    wrap.className = 'ngis-ptr-freshness no-print';
    wrap.innerHTML =
      '<span class="ngis-ptr-freshness-dot" aria-hidden="true"></span>' +
      '<span class="ngis-ptr-freshness-text"></span>' +
      '<button type="button" class="ngis-ptr-freshness-btn" aria-label="Refresh content" title="Refresh content">' +
        REFRESH_SVG +
      '</button>';

    var btn = wrap.querySelector('.ngis-ptr-freshness-btn');
    btn.addEventListener('click', function () {
      triggerRefresh('button');
    });

    host.appendChild(wrap);
    state.freshnessEl = wrap;
    state.freshnessTextEl = wrap.querySelector('.ngis-ptr-freshness-text');
    state.freshnessBtnEl = btn;
    updateFreshnessLabel();
  }

  function announce(msg) {
    if (!state.liveEl) return;
    state.liveEl.textContent = '';
    requestAnimationFrame(function () {
      if (state.liveEl) state.liveEl.textContent = msg;
    });
  }

  /* ── 6. Visual Pull & Resistance Renderer (Rule 1 — Respond at Once) ───── */
  function applyPullVisual(pullPx, dragging) {
    var ind = state.indicatorEl;
    if (!ind) return;
    var clamped = Math.max(0, Math.min(CONFIG.maxPullPx, pullPx));
    var ratio = Math.min(1, clamped / CONFIG.thresholdPx);
    state.pullY = clamped;

    ind.classList.toggle('is-dragging', Boolean(dragging));
    ind.classList.toggle('is-visible', clamped > 2 || state.status === 'refreshing' || state.status === 'updated' || state.status === 'no-changes' || state.status === 'error');

    if (clamped > 0) {
      var y = Math.min(46, Math.round(clamped * 0.44));
      var sc = 0.88 + ratio * 0.12;
      ind.style.transform = 'translate3d(-50%,' + y + 'px,0) scale(' + sc.toFixed(3) + ')';
      ind.style.opacity = String(Math.min(1, 0.25 + ratio * 0.75));
      if (state.arcEl) {
        state.arcEl.style.strokeDashoffset = String(Math.round(48 - ratio * 36));
        state.arcEl.style.transform = 'rotate(' + Math.round(ratio * 240) + 'deg)';
      }
    } else if (state.status === 'idle' || state.status === 'cancelled') {
      ind.style.transform = 'translate3d(-50%,-24px,0) scale(0.86)';
      ind.style.opacity = '0';
    }

    // Displace ONLY the eligible page content container (never topbar, sidebar, or bottom dock)
    var content = getContentTarget();
    if (content && !prefersReducedMotion()) {
      content.classList.toggle('ngis-ptr-content-anim', !dragging);
      content.style.transform = clamped > 0 ? 'translate3d(0,' + Math.round(clamped * 0.48) + 'px,0)' : '';
    }
  }

  function resetToIdle(statusName) {
    state.status = statusName || 'idle';
    if (state.indicatorEl) {
      state.indicatorEl.classList.remove('is-refreshing', 'is-visible', 'is-error', 'is-dragging');
      state.indicatorEl.style.transform = 'translate3d(-50%,-24px,0) scale(0.86)';
      state.indicatorEl.style.opacity = '0';
    }
    if (state.freshnessBtnEl) state.freshnessBtnEl.classList.remove('is-spinning');
    var content = getContentTarget();
    if (content) {
      content.classList.add('ngis-ptr-content-anim');
      content.style.transform = '';
      setTimeout(function () {
        if (state.status === 'idle' || state.status === 'cancelled') {
          content.classList.remove('ngis-ptr-content-anim');
        }
      }, 260);
    }
    state.pullY = 0;
    if (state.status !== 'idle') {
      setTimeout(function () {
        if (state.status === statusName) state.status = 'idle';
      }, 260);
    }
  }

  /* ── 7. Refresh Execution (Never location.reload, Concurrency-Safe) ────── */
  function setStatus(next, label) {
    state.status = next;
    if (state.labelEl && label != null) state.labelEl.textContent = label;
    if (state.indicatorEl) {
      state.indicatorEl.classList.toggle('is-refreshing', next === 'refreshing');
      state.indicatorEl.classList.toggle('is-error', next === 'error');
    }
  }

  function triggerRefresh(source) {
    if (state.category === 'C' || state.status === 'refreshing') return Promise.resolve({ skipped: true });
    if (source === 'gesture' && isProtectedState()) {
      resetToIdle('cancelled');
      return Promise.resolve({ skipped: true });
    }

    ensureUI();
    clearTimeout(state.resetTimer);
    var token = ++state.runToken;
    var startPath = getPagePath();

    setStatus('refreshing', 'Refreshing…');
    if (state.indicatorEl) {
      state.indicatorEl.classList.remove('is-dragging');
      state.indicatorEl.classList.add('is-visible');
      state.indicatorEl.style.transform = 'translate3d(-50%, 14px, 0) scale(1)';
      state.indicatorEl.style.opacity = '1';
    }
    if (state.freshnessBtnEl) state.freshnessBtnEl.classList.add('is-spinning');
    var content = getContentTarget();
    if (content && source === 'gesture' && !prefersReducedMotion()) {
      content.classList.add('ngis-ptr-content-anim');
      content.style.transform = 'translate3d(0, 44px, 0)';
    }
    announce('Refreshing content');

    var run = function () {
      var ctx = { source: source || 'gesture', token: token };
      var handlers = [];
      if (state.registered && typeof state.registered.onRefresh === 'function') {
        handlers.push(state.registered.onRefresh);
      }
      if (state.shellRegistered && typeof state.shellRegistered.onRefresh === 'function') {
        handlers.push(state.shellRegistered.onRefresh);
      }
      // Safe frontend-only default refresh: notify page listeners, re-hydrate
      // icons, and preserve tabs/search/filters/sort/pagination and scroll.
      var defaultRefresh = function () {
        return new Promise(function (resolve) {
          setTimeout(function () {
            var totals = { added: 0, updated: 0, removed: 0 };
            try {
              var ev = new CustomEvent('ngis:refresh', {
                detail: {
                  source: source || 'gesture',
                  path: startPath,
                  report: function (delta) {
                    delta = delta || {};
                    totals.added += Number(delta.added) || 0;
                    totals.updated += Number(delta.updated) || 0;
                    totals.removed += Number(delta.removed) || 0;
                  }
                }
              });
              window.dispatchEvent(ev);
            } catch (_) {}
            if (window.NGIS && typeof window.NGIS.hydrate === 'function') {
              try { window.NGIS.hydrate(getContentTarget()); } catch (_) {}
            }
            resolve(totals);
          }, prefersReducedMotion() ? 40 : 260);
        });
      };
      var jobs = handlers.length
        ? handlers.map(function (fn) {
            return Promise.resolve().then(function () { return fn(ctx); });
          })
        : [defaultRefresh()];
      return Promise.all(jobs).then(function (results) {
        var totals = { added: 0, updated: 0, removed: 0 };
        results.forEach(function (r) {
          r = r || {};
          totals.added += Number(r.added) || 0;
          totals.updated += Number(r.updated) || 0;
          totals.removed += Number(r.removed) || 0;
        });
        return totals;
      });
    };

    return run().then(function (result) {
      if (token !== state.runToken || getPagePath() !== startPath) return { stale: true };
      result = result || {};
      var added = Number(result.added) || 0;
      var updated = Number(result.updated) || 0;
      var removed = Number(result.removed) || 0;
      var changed = added + updated + removed > 0;

      // Rule 2: update timestamp ONLY on genuine success
      writeStoredTimestamp(Date.now());
      updateFreshnessLabel(null, false);

      if (changed) {
        var msg = added > 0 ? (added === 1 ? '1 new item' : added + ' new items') : 'Updated';
        setStatus('updated', msg);
        announce('Content refreshed: ' + msg);
      } else {
        setStatus('no-changes', 'Up to date');
        announce('Content is up to date');
      }
      if (state.freshnessBtnEl) state.freshnessBtnEl.classList.remove('is-spinning');

      state.resetTimer = setTimeout(function () {
        if (token === state.runToken) resetToIdle('idle');
      }, prefersReducedMotion() ? 60 : 520);
      return result;
    }).catch(function (err) {
      if (token !== state.runToken || getPagePath() !== startPath) return { stale: true };
      // Preserve existing content AND preserve previous successful timestamp!
      setStatus('error', "Couldn't refresh");
      updateFreshnessLabel(null, true);
      announce("Couldn't refresh. Try again.");
      if (state.freshnessBtnEl) state.freshnessBtnEl.classList.remove('is-spinning');
      if (window.NGISUI && window.NGISUI.toast && typeof window.NGISUI.toast.error === 'function') {
        window.NGISUI.toast.error("Couldn't refresh. Try again.", '', {
          duration: 4000,
          actionText: 'Retry',
          onAction: function () { triggerRefresh('retry'); }
        });
      }
      state.resetTimer = setTimeout(function () {
        if (token === state.runToken) resetToIdle('idle');
      }, 900);
      return { error: err || true };
    });
  }

  /* ── 8. Rule 3: Intelligent Content Reconciliation (Slide the New In) ──── */
  function expireNewPill(el, ttlMs) {
    var pill = el.querySelector('.ngis-ptr-new-pill');
    if (!pill) return;
    if (el.__ngisPtrPillTimer) window.clearTimeout(el.__ngisPtrPillTimer);
    if (ttlMs <= 0) return;
    el.__ngisPtrPillTimer = window.setTimeout(function () {
      if (pill.parentNode) pill.parentNode.removeChild(pill);
      el.__ngisPtrPillTimer = 0;
    }, ttlMs);
  }

  function liveChildAt(container, index) {
    var cursor = -1;
    for (var i = 0; i < container.children.length; i++) {
      var child = container.children[i];
      if (child.hasAttribute('data-ptr-removing')) continue;
      cursor++;
      if (cursor === index) return child;
    }
    return null;
  }

  function reconcileList(container, nextItems, opts) {
    opts = opts || {};
    var zero = { added: 0, updated: 0, removed: 0, animated: 0 };
    if (!container || !Array.isArray(nextItems)) return zero;

    var idKey = opts.idKey || 'id';
    var renderItem = opts.renderItem;
    var showNewBadge = Boolean(opts.showNewBadge);
    var animateCap = Number(opts.animateCap) || 12;
    var newPillTtlMs = opts.newPillTtlMs == null ? 8000 : Number(opts.newPillTtlMs);
    if (typeof renderItem !== 'function') return zero;

    var wrapperTag = container.tagName === 'TBODY' ? 'tbody' : 'div';
    function renderNode(item, isNew) {
      var temp = document.createElement(wrapperTag);
      temp.innerHTML = String(renderItem(item, { isNew: Boolean(isNew) }) || '').trim();
      return temp.firstElementChild;
    }

    var existingMap = new Map();
    Array.prototype.forEach.call(container.children, function (child) {
      var id = child.getAttribute('data-record-id') || child.getAttribute('data-flip-id') || child.getAttribute('data-id');
      if (id) existingMap.set(String(id), child);
      // Clear expired temporary "New" pills and animations from previous cycle
      if (child.__ngisPtrPillTimer) window.clearTimeout(child.__ngisPtrPillTimer);
      child.__ngisPtrPillTimer = 0;
      var oldPill = child.querySelector('.ngis-ptr-new-pill');
      if (oldPill) oldPill.remove();
      child.classList.remove('ngis-ptr-item-enter', 'ngis-ptr-item-update');
    });

    var nextIds = new Set();
    nextItems.forEach(function (item) { nextIds.add(String(item[idKey])); });
    var reduced = prefersReducedMotion();
    var added = 0;
    var updated = 0;
    var removed = 0;
    var animated = 0;

    // Remove records no longer present (fade/collapse where motion is available)
    existingMap.forEach(function (el, id) {
      if (!nextIds.has(id)) {
        removed++;
        el.setAttribute('data-ptr-removing', 'true');
        if (window.NGIS_MOTION && typeof window.NGIS_MOTION.removeRecord === 'function' && !reduced) {
          window.NGIS_MOTION.removeRecord(el).then(function () { if (el.parentNode) el.parentNode.removeChild(el); });
        } else if (el.parentNode) {
          el.parentNode.removeChild(el);
        }
      }
    });

    // Build the desired ordered node list; unchanged records are never re-animated
    var desired = [];
    nextItems.forEach(function (item) {
      var id = String(item[idKey]);
      var sig = typeof opts.signature === 'function' ? String(opts.signature(item)) : JSON.stringify(item);
      var existingEl = existingMap.get(id);
      var node = null;

      if (!existingEl) {
        added++;
        node = renderNode(item, true);
        if (!node) return;
        node.setAttribute('data-record-id', id);
        node.setAttribute('data-ptr-sig', sig);
        if (showNewBadge && !node.querySelector('.ngis-ptr-new-pill')) {
          var badgeHost = node.querySelector('.ngis-ptr-badge-slot, .ngis-id-name, h3, h4') || node;
          var pill = document.createElement('span');
          pill.className = 'ngis-ptr-new-pill';
          pill.textContent = 'New';
          pill.style.marginLeft = '8px';
          badgeHost.appendChild(pill);
          expireNewPill(node, newPillTtlMs);
        }
        if (!reduced && animated < animateCap) {
          node.classList.add('ngis-ptr-item-enter');
          animated++;
        }
      } else {
        var prevSig = existingEl.getAttribute('data-ptr-sig');
        if (prevSig !== null && prevSig !== sig) {
          updated++;
          var upEl = renderNode(item, false);
          if (upEl) {
            upEl.setAttribute('data-record-id', id);
            upEl.setAttribute('data-ptr-sig', sig);
            if (existingEl.parentNode) existingEl.parentNode.replaceChild(upEl, existingEl);
            node = upEl;
            if (!reduced && animated < animateCap) {
              node.classList.add('ngis-ptr-item-update');
              animated++;
            }
          } else {
            node = existingEl;
            node.setAttribute('data-ptr-sig', sig);
          }
        } else {
          if (prevSig === null) existingEl.setAttribute('data-ptr-sig', sig);
          node = existingEl; // unchanged — stable, no re-animation
        }
      }
      if (node) desired.push(node);
    });

    // Position every node in its exact sorted/filtered slot with minimal moves
    for (var i = 0; i < desired.length; i++) {
      var target = liveChildAt(container, i);
      if (desired[i] !== target) {
        container.insertBefore(desired[i], target || null);
      }
    }

    if (window.NGIS && typeof window.NGIS.hydrate === 'function') {
      window.NGIS.hydrate(container);
    }
    return { added: added, updated: updated, removed: removed, animated: animated };
  }

  /* Dashboard statistics: tween only when the value genuinely changes, always
     from the previous value (never from zero) and never for reduced motion. */
  function updateStat(el, nextValue, opts) {
    opts = opts || {};
    if (!el) return false;
    var target = Number(nextValue);
    if (!isFinite(target)) return false;
    var prev = Number(String(el.getAttribute('data-ptr-stat') || el.textContent || '').replace(/[^0-9.-]/g, ''));
    if (!isFinite(prev)) prev = target;
    el.setAttribute('data-ptr-stat', String(target));
    if (prev === target || prefersReducedMotion()) {
      el.textContent = opts.format ? opts.format(target) : String(target);
      return false;
    }
    var dur = Number(opts.duration) || 320;
    var start = performance.now();
    var fmt = opts.format || function (v) { return String(Math.round(v)); };
    function frame(now) {
      var t = Math.min(1, (now - start) / dur);
      var eased = 1 - Math.pow(1 - t, 3);
      el.textContent = fmt(Math.round(prev + (target - prev) * eased));
      if (t < 1 && el.isConnected) requestAnimationFrame(frame);
      else el.textContent = fmt(target);
    }
    requestAnimationFrame(frame);
    return true;
  }

  /* ── 9. Touch Gesture Lifecycle (Scoped, Safe, Non-Blocking) ───────────── */
  function isEligibleViewport() {
    return window.innerWidth <= CONFIG.mobileMaxWidth;
  }

  function onTouchStart(e) {
    if (!isEligibleViewport() || state.status === 'refreshing') return;
    if (!e.touches || e.touches.length !== 1) {
      if (touch.pulling) cancelGesture();
      return;
    }
    if (!isAtTopBoundary() || isProtectedState() || hasScrolledAncestor(e.target)) return;

    touch.active = true;
    touch.decided = false;
    touch.pulling = false;
    touch.startX = e.touches[0].clientX;
    touch.startY = e.touches[0].clientY;
    touch.targetEl = e.target;
  }

  function onTouchMove(e) {
    if (!touch.active) return;
    if (!e.touches || e.touches.length !== 1) {
      cancelGesture();
      return;
    }
    var dx = e.touches[0].clientX - touch.startX;
    var dy = e.touches[0].clientY - touch.startY;

    if (!touch.decided) {
      if (Math.abs(dx) > CONFIG.detectPx && Math.abs(dx) >= Math.abs(dy)) {
        touch.active = false;
        return; // Horizontal swipe — never interfere
      }
      if (dy < -CONFIG.detectPx) {
        touch.active = false;
        return; // Normal upward scroll — never interfere
      }
      if (dy >= CONFIG.detectPx) {
        if (!isAtTopBoundary() || isProtectedState()) {
          touch.active = false;
          return;
        }
        touch.decided = true;
        touch.pulling = true;
        ensureUI();
      } else {
        return;
      }
    }

    if (touch.pulling) {
      if (dy <= 0) {
        applyPullVisual(0, true);
        setStatus('idle', 'Pull to refresh');
        return;
      }
      if (e.cancelable) e.preventDefault();
      // Natural logarithmic resistance curve
      var resisted = CONFIG.maxPullPx * (1 - Math.exp(-dy / 160));
      var isReady = resisted >= CONFIG.thresholdPx;
      setStatus(isReady ? 'ready' : 'pulling', isReady ? 'Release to refresh' : 'Pull to refresh');
      applyPullVisual(resisted, true);
    }
  }

  function cancelGesture() {
    touch.active = false;
    touch.decided = false;
    touch.pulling = false;
    if (state.status === 'pulling' || state.status === 'ready') {
      resetToIdle('cancelled');
    }
  }

  function onTouchEnd() {
    if (!touch.active) return;
    var wasPulling = touch.pulling;
    var ready = state.status === 'ready' || state.pullY >= CONFIG.thresholdPx;
    touch.active = false;
    touch.decided = false;
    touch.pulling = false;
    if (!wasPulling) return;

    if (ready) {
      triggerRefresh('gesture');
    } else {
      resetToIdle('cancelled');
    }
  }

  function bindGlobalListeners() {
    if (state.listenersBound) return;
    state.listenersBound = true;

    document.addEventListener('touchstart', onTouchStart, { passive: true });
    document.addEventListener('touchmove', onTouchMove, { passive: false });
    document.addEventListener('touchend', onTouchEnd, { passive: true });
    document.addEventListener('touchcancel', cancelGesture, { passive: true });

    window.addEventListener('orientationchange', function () {
      cancelGesture();
      if (state.status === 'refreshing') {
        state.runToken++;
        resetToIdle('cancelled');
      }
    });
    document.addEventListener('visibilitychange', function () {
      if (document.hidden && (state.status === 'pulling' || state.status === 'ready')) {
        cancelGesture();
      }
    });
    // Canonical SPA router lifecycle (ngis-router.js dispatches on document).
    // page-destroy fires before main replacement and destination script execution;
    // page-ready fires after both, so syncPage() sees any new page registration.
    document.addEventListener('ngis:page-destroy', function () {
      state.runToken++;
      state.registered = null;
      cancelGesture();
      clearTimeout(state.resetTimer);
      resetToIdle('idle');
    });
    document.addEventListener('ngis:page-ready', function () {
      syncPage();
    });
    document.addEventListener('ngis:navigated', function () {
      syncPage();
    });
  }

  function syncPage() {
    syncConfigFromTokens();
    var explicit = (state.registered && /^[ABC]$/.test(state.registered.category || ''))
      ? state.registered.category
      : null;
    state.category = explicit || classifyPage();
    document.documentElement.classList.toggle('ngis-ptr-eligible', state.category !== 'C');

    // The freshness label lived inside the previous <main>; re-mount it cleanly
    // so Rule 2 ("say when") stays intact after every SPA route change.
    var stale = document.getElementById('ngisPtrFreshness');
    if (stale && stale.parentNode) stale.parentNode.removeChild(stale);
    state.freshnessEl = null;
    state.freshnessTextEl = null;
    state.freshnessBtnEl = null;

    state.lastUpdatedAt = readStoredTimestamp();
    if (state.category !== 'C') {
      ensureUI();
      clearInterval(state.tickTimer);
      state.tickTimer = window.setInterval(function () {
        if (state.status !== 'error') updateFreshnessLabel();
      }, CONFIG.tsTickMs);
    } else {
      clearInterval(state.tickTimer);
      if (state.indicatorEl) {
        state.indicatorEl.classList.remove('is-visible', 'is-refreshing', 'is-error');
      }
    }
  }

  function initForCurrentPage() {
    syncPage();
  }

  /* ── 10. Public API ────────────────────────────────────────────────────── */
  var NGIS_REFRESH = {
    _initialized: true,
    config: CONFIG,
    classifyPage: classifyPage,
    getState: function () {
      return {
        status: state.status,
        category: state.category,
        pullY: Math.round(state.pullY),
        lastUpdatedAt: state.lastUpdatedAt,
        lastUpdatedLabel: formatRelativeTime(state.lastUpdatedAt),
        isBlocked: isProtectedState()
      };
    },
    getRegistered: function () {
      return state.registered || state.shellRegistered || null;
    },
    getPageRegistered: function () {
      return state.registered;
    },
    syncPage: function () {
      syncPage();
      return NGIS_REFRESH;
    },
    register: function (opts) {
      opts = opts || {};
      // Shell-level providers (e.g. NGIS_DATA) survive SPA routes; page-level
      // registrations are scoped to one active page instance and cleared on
      // ngis:page-destroy so stale handlers can never refresh the wrong page.
      if (opts.persistent) {
        state.shellRegistered = opts;
      } else {
        state.registered = opts;
      }
      if (opts.category === 'A' || opts.category === 'B' || opts.category === 'C') {
        state.category = opts.category;
        document.documentElement.classList.toggle('ngis-ptr-eligible', state.category !== 'C');
      }
      state.lastUpdatedAt = readStoredTimestamp();
      if (state.category !== 'C') ensureUI();
      return NGIS_REFRESH;
    },
    refresh: function (source) {
      return triggerRefresh(source || 'api');
    },
    reconcileList: reconcileList,
    updateStat: updateStat,
    /* Controlled gesture simulation helper for Playwright touch testing */
    simulatePull: function (rawDy, release) {
      if (!isEligibleViewport() || state.category === 'C' || isProtectedState() || !isAtTopBoundary()) {
        return { activated: false, blocked: true, status: state.status };
      }
      ensureUI();
      var resisted = CONFIG.maxPullPx * (1 - Math.exp(-Math.max(0, rawDy) / 160));
      var isReady = resisted >= CONFIG.thresholdPx;
      setStatus(isReady ? 'ready' : 'pulling', isReady ? 'Release to refresh' : 'Pull to refresh');
      applyPullVisual(resisted, !release);
      if (release) {
        if (isReady) {
          return { activated: true, promise: triggerRefresh('gesture'), resisted: resisted };
        }
        resetToIdle('cancelled');
        return { activated: false, cancelled: true, resisted: resisted };
      }
      return { activated: false, pulling: true, ready: isReady, resisted: resisted };
    },
    destroy: function () {
      state.runToken++;
      clearInterval(state.tickTimer);
      clearTimeout(state.resetTimer);
      resetToIdle('idle');
    }
  };

  window.NGIS_REFRESH = NGIS_REFRESH;
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.refresh = NGIS_REFRESH;

  function boot() {
    bindGlobalListeners();
    initForCurrentPage();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})(window, document);
