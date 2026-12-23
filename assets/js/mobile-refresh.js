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

  /* ── 1. Intelligent 3-Category Page Classifier ─────────────────────────── */
  var PROTECTED_PATTERNS = [
    /(^|\/)(index|login|register|signup)\.html$/i,
    /admin-modal-/i,
    /offline\.html$/i,
    /transcript-viewer\.html$/i,
    /motion-preview\.html$/i,
    /design-system-preview\.html$/i,
    /empty-states-demo\.html$/i
  ];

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
    /builder/i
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
  function tsStorageKey() {
    var scope = (state.registered && state.registered.scope) ? ':' + state.registered.scope : '';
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

    // Protect any visible modal dialog
    var dialogs = document.querySelectorAll('[role="dialog"]:not(.hidden):not([hidden])');
    for (var i = 0; i < dialogs.length; i++) {
      var cs = window.getComputedStyle(dialogs[i]);
      if (cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05) {
        return true;
      }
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

    if (state.registered && typeof state.registered.canRefresh === 'function') {
      try { if (state.registered.canRefresh() === false) return true; } catch (_) {}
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

    // Mount subtly inside existing page heading without creating a second header or enlarging topbar
    var host =
      document.querySelector('.ngis-page-banner-text') ||
      document.querySelector('.tp-page-heading') ||
      document.querySelector('.sa-title-block') ||
      document.querySelector('.ngis-compact-header-main') ||
      (document.querySelector('main h1') && document.querySelector('main h1').parentElement);
    if (!host) return;
    // Never mount inside fixed topbar or hero banner chrome
    if (host.closest('#heroBanner, .hero, .hero-main, .hero-body, .hero-text, .topbar, .htb-bar, #ngisChipDock')) return;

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
      if (state.registered && typeof state.registered.onRefresh === 'function') {
        return Promise.resolve().then(function () {
          return state.registered.onRefresh({ source: source || 'gesture', token: token });
        });
      }
      // Safe frontend-only default refresh: re-hydrate icons, notify custom listeners, preserve all context
      return new Promise(function (resolve) {
        setTimeout(function () {
          try {
            var ev = new CustomEvent('ngis:refresh', { detail: { source: source || 'gesture', path: startPath } });
            window.dispatchEvent(ev);
          } catch (_) {}
          resolve({ added: 0, updated: 0, removed: 0 });
        }, prefersReducedMotion() ? 40 : 260);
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
  function reconcileList(container, nextItems, opts) {
    opts = opts || {};
    if (!container || !Array.isArray(nextItems)) return { added: 0, updated: 0, removed: 0 };

    var idKey = opts.idKey || 'id';
    var renderItem = opts.renderItem;
    var showNewBadge = Boolean(opts.showNewBadge);
    var animateCap = Number(opts.animateCap) || 12;
    if (typeof renderItem !== 'function') return { added: 0, updated: 0, removed: 0 };

    var existingMap = new Map();
    Array.prototype.forEach.call(container.children, function (child) {
      var id = child.getAttribute('data-record-id') || child.getAttribute('data-flip-id') || child.getAttribute('data-id');
      if (id) existingMap.set(String(id), child);
      // Clear expired temporary "New" pills from previous refresh cycle
      var oldPill = child.querySelector('.ngis-ptr-new-pill');
      if (oldPill) oldPill.remove();
      child.classList.remove('ngis-ptr-item-enter');
    });

    var nextIds = new Set();
    var added = 0;
    var updated = 0;
    var removed = 0;
    var animatedCount = 0;

    // Remove records no longer present
    nextItems.forEach(function (item) { nextIds.add(String(item[idKey])); });
    existingMap.forEach(function (el, id) {
      if (!nextIds.has(id)) {
        removed++;
        if (window.NGIS_MOTION && typeof window.NGIS_MOTION.removeRecord === 'function' && !prefersReducedMotion()) {
          window.NGIS_MOTION.removeRecord(el).then(function () { if (el.parentNode) el.parentNode.removeChild(el); });
        } else if (el.parentNode) {
          el.parentNode.removeChild(el);
        }
      }
    });

    // Insert new records in their exact sorted/filtered position; update changed records in-place
    nextItems.forEach(function (item, idx) {
      var id = String(item[idKey]);
      var sig = typeof opts.signature === 'function' ? String(opts.signature(item)) : JSON.stringify(item);
      var existingEl = existingMap.get(id);
      var refNode = container.children[idx] || null;

      if (!existingEl) {
        added++;
        var temp = document.createElement(container.tagName === 'TBODY' ? 'tbody' : 'div');
        temp.innerHTML = String(renderItem(item, { isNew: true }) || '').trim();
        var newEl = temp.firstElementChild;
        if (!newEl) return;
        newEl.setAttribute('data-record-id', id);
        newEl.setAttribute('data-ptr-sig', sig);
        if (showNewBadge && !newEl.querySelector('.ngis-ptr-new-pill')) {
          var badgeHost = newEl.querySelector('.ngis-ptr-badge-slot, .ngis-id-name, h3, h4') || newEl;
          var pill = document.createElement('span');
          pill.className = 'ngis-ptr-new-pill';
          pill.textContent = 'New';
          pill.style.marginLeft = '8px';
          badgeHost.appendChild(pill);
        }
        if (!prefersReducedMotion() && animatedCount < animateCap) {
          newEl.classList.add('ngis-ptr-item-enter');
          animatedCount++;
        }
        container.insertBefore(newEl, refNode);
      } else {
        var prevSig = existingEl.getAttribute('data-ptr-sig');
        if (prevSig !== null && prevSig !== sig) {
          updated++;
          var tempUp = document.createElement(container.tagName === 'TBODY' ? 'tbody' : 'div');
          tempUp.innerHTML = String(renderItem(item, { isNew: false }) || '').trim();
          var upEl = tempUp.firstElementChild;
          if (upEl) {
            upEl.setAttribute('data-record-id', id);
            upEl.setAttribute('data-ptr-sig', sig);
            container.replaceChild(upEl, existingEl);
            existingEl = upEl;
            refNode = container.children[idx] || null;
          }
        } else if (prevSig === null) {
          existingEl.setAttribute('data-ptr-sig', sig);
        }
        if (refNode && refNode.parentNode === container && existingEl !== refNode) {
          container.insertBefore(existingEl, refNode);
        }
      }
    });

    if (window.NGIS && typeof window.NGIS.hydrate === 'function') {
      window.NGIS.hydrate(container);
    }
    return { added: added, updated: updated, removed: removed };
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
    // SPA route cleanup: cancel stale refresh runs & re-classify new page
    window.addEventListener('ngis:spa-navigated', function () {
      state.runToken++;
      state.registered = null;
      clearTimeout(state.resetTimer);
      resetToIdle('idle');
      initForCurrentPage();
    });
  }

  function initForCurrentPage() {
    state.category = classifyPage();
    document.documentElement.classList.toggle('ngis-ptr-eligible', state.category !== 'C');
    state.lastUpdatedAt = readStoredTimestamp();
    if (state.category !== 'C') {
      ensureUI();
      clearInterval(state.tickTimer);
      state.tickTimer = window.setInterval(function () {
        if (state.status !== 'error') updateFreshnessLabel();
      }, CONFIG.tsTickMs);
    } else {
      clearInterval(state.tickTimer);
    }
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
      return state.registered;
    },
    register: function (opts) {
      opts = opts || {};
      state.registered = opts;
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
