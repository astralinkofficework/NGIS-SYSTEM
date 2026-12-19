/* ==========================================================================
   NGIS Global Native-Style UI Engine (v1.0)
   Provides centralized, accessible, responsive implementations for:
     - window.NGIS_SHEET : Mobile Bottom Sheet (with swipe-down dismissal &
                           unsaved-change protection) / Desktop compact modal
     - window.NGIS_MENU  : Native-style Contextual Menu (with selected check,
                           keyboard nav, viewport clamping & mobile sheet option)
   Reuses existing NGIS icons (stroke-width 1.5), typography, and tokens.
   ========================================================================== */
(function (window, document) {
  'use strict';

  var CHECK_SVG =
    '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" ' +
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="20 6 9 17 4 12"></polyline></svg>';

  var CLOSE_SVG =
    '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" ' +
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>';

  var BACK_SVG =
    '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" ' +
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="15 18 9 12 15 6"></polyline></svg>';

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function reducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function iconMarkup(name, size) {
    if (!name) return '';
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      return window.NGIS.icon(name, size || 16);
    }
    return '<span data-ngis-icon="' + esc(name) + '" data-icon-size="' + (size || 16) + '" aria-hidden="true"></span>';
  }

  function hydrate(el) {
    if (!el || !window.NGIS) return;
    if (typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(el);
    else if (typeof window.NGIS.hydrateIcons === 'function') window.NGIS.hydrateIcons(el);
  }

  /* ════════════════════════════════════════════════════════════════════════
     1. NATIVE MOBILE BOTTOM SHEET (window.NGIS_SHEET)
     ════════════════════════════════════════════════════════════════════════ */
  var activeSheet = null;

  function closeSheet(opts) {
    if (!activeSheet) {
      document.body.classList.remove('ngis-sheet-open');
      return false;
    }
    opts = opts || {};
    var current = activeSheet;
    if (!opts.force && typeof current.onBeforeClose === 'function') {
      if (current.onBeforeClose() === false) return false;
    }
    activeSheet = null;
    current.backdrop.classList.remove('is-open');
    current.backdrop.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('ngis-sheet-open');

    if (current.onKeyDown) document.removeEventListener('keydown', current.onKeyDown);

    var delay = reducedMotion() ? 0 : 250;
    setTimeout(function () {
      if (current.backdrop.parentNode) current.backdrop.parentNode.removeChild(current.backdrop);
      if (typeof current.onClose === 'function') current.onClose();
      if (typeof current.savedScrollY === 'number' && Math.abs((window.scrollY || 0) - current.savedScrollY) > 4) {
        window.scrollTo(0, current.savedScrollY);
      }
      if (current.prevFocus && typeof current.prevFocus.focus === 'function') {
        try { current.prevFocus.focus({ preventScroll: true }); } catch (e) {}
      }
    }, delay);
    return true;
  }

  function attachSwipeDismiss(panel, bodyEl, handleBar, canSwipe) {
    if (!canSwipe) return;
    var startY = 0;
    var deltaY = 0;
    var dragging = false;
    var startedOnHandle = false;

    function onDown(e) {
      if (window.innerWidth > 640) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      startedOnHandle = Boolean(handleBar && handleBar.contains(e.target));
      if (!startedOnHandle && bodyEl && bodyEl.contains(e.target) && bodyEl.scrollTop > 0) return;
      startY = e.clientY;
      deltaY = 0;
      dragging = true;
      panel.classList.add('is-dragging');
    }

    function onMove(e) {
      if (!dragging) return;
      deltaY = e.clientY - startY;
      if (deltaY < 0) deltaY = 0;
      if (!startedOnHandle && bodyEl && bodyEl.scrollTop > 0) {
        dragging = false;
        panel.classList.remove('is-dragging');
        panel.style.transform = '';
        return;
      }
      if (deltaY > 6) {
        if (e.cancelable) e.preventDefault();
        panel.style.transform = 'translateY(' + deltaY + 'px)';
      }
    }

    function onUp() {
      if (!dragging) return;
      dragging = false;
      panel.classList.remove('is-dragging');
      if (deltaY >= 92) {
        var didClose = closeSheet();
        if (!didClose) panel.style.transform = '';
      } else {
        panel.style.transform = '';
      }
    }

    panel.addEventListener('pointerdown', onDown);
    window.addEventListener('pointermove', onMove, { passive: false });
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onUp);

    return function cleanup() {
      panel.removeEventListener('pointerdown', onDown);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onUp);
    };
  }

  function openSheet(opts) {
    opts = opts || {};
    if (activeSheet) closeSheet({ force: true });
    if (window.NGISSelect && typeof window.NGISSelect.close === 'function') {
      window.NGISSelect.close(false);
    }

    var prevFocus = document.activeElement;
    var savedScrollY = window.scrollY || window.pageYOffset || 0;
    var isFullScreen = Boolean(opts.fullScreen);
    var swipeable = isFullScreen ? false : (opts.swipeToDismiss !== false);

    var backdrop = document.createElement('div');
    backdrop.className = 'ngis-sheet-backdrop' + (isFullScreen ? ' ngis-sheet-backdrop--fullscreen' : '');
    backdrop.setAttribute('role', 'dialog');
    backdrop.setAttribute('aria-modal', 'true');
    backdrop.setAttribute('aria-label', opts.title || 'Options');

    var panel = document.createElement('div');
    panel.className = 'ngis-sheet-panel' + (isFullScreen ? ' ngis-sheet-panel--fullscreen' : '') + (opts.className ? ' ' + opts.className : '');

    var handleHtml = swipeable
      ? '<div class="ngis-sheet-handle-bar" aria-hidden="true"><span class="ngis-sheet-handle"></span></div>'
      : '';
    var backLabel = esc(opts.backLabel || 'Back');
    var headerHtml = opts.hideHeader ? '' : (
      '<div class="ngis-sheet-header">' +
        (isFullScreen
          ? '<button type="button" class="ngis-sheet-back" aria-label="' + backLabel + '">' + BACK_SVG + '<span>' + backLabel + '</span></button>'
          : '') +
        '<h2 class="ngis-sheet-title">' + esc(opts.title || '') + '</h2>' +
        '<button type="button" class="ngis-sheet-close" aria-label="Close">' + CLOSE_SVG + '</button>' +
      '</div>'
    );
    var footerHtml = opts.footerHtml
      ? '<div class="ngis-sheet-footer">' + opts.footerHtml + '</div>'
      : '';

    panel.innerHTML = handleHtml + headerHtml + '<div class="ngis-sheet-body"></div>' + footerHtml;
    var bodyEl = panel.querySelector('.ngis-sheet-body');
    if (typeof opts.content === 'string') bodyEl.innerHTML = opts.content;
    else if (opts.content instanceof Node) bodyEl.appendChild(opts.content);

    backdrop.appendChild(panel);
    document.body.appendChild(backdrop);
    hydrate(panel);

    var closeBtn = panel.querySelector('.ngis-sheet-close');
    var backBtn = panel.querySelector('.ngis-sheet-back');
    if (closeBtn) closeBtn.addEventListener('click', function () { closeSheet(); });
    if (backBtn) backBtn.addEventListener('click', function () { closeSheet(); });
    backdrop.addEventListener('click', function (e) {
      if (e.target === backdrop) closeSheet();
    });

    var cleanupSwipe = attachSwipeDismiss(panel, bodyEl, panel.querySelector('.ngis-sheet-handle-bar'), swipeable);

    var onKeyDown = function (e) {
      if (e.key === 'Escape') closeSheet();
    };
    document.addEventListener('keydown', onKeyDown);

    activeSheet = {
      backdrop: backdrop,
      panel: panel,
      bodyEl: bodyEl,
      prevFocus: prevFocus,
      savedScrollY: savedScrollY,
      fullScreen: isFullScreen,
      onBeforeClose: opts.onBeforeClose,
      onClose: function () {
        if (cleanupSwipe) cleanupSwipe();
        if (typeof opts.onClose === 'function') opts.onClose();
      },
      onKeyDown: onKeyDown
    };

    document.body.classList.add('ngis-sheet-open');
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        backdrop.classList.add('is-open');
        var firstFocusable = panel.querySelector('button:not(.ngis-sheet-close), input, select, [tabindex="0"]') || closeBtn;
        if (firstFocusable && typeof firstFocusable.focus === 'function') {
          try { firstFocusable.focus({ preventScroll: true }); } catch (e) {}
        }
      });
    });

    return {
      panel: panel,
      body: bodyEl,
      close: closeSheet
    };
  }

  /* ════════════════════════════════════════════════════════════════════════
     2. NATIVE-STYLE CONTEXTUAL MENU (window.NGIS_MENU)
     ════════════════════════════════════════════════════════════════════════ */
  var activeMenu = null;

  function closeMenu(returnFocus) {
    if (!activeMenu) return;
    var cur = activeMenu;
    activeMenu = null;
    if (cur.trigger) cur.trigger.setAttribute('aria-expanded', 'false');
    document.removeEventListener('click', cur.onDocClick, true);
    document.removeEventListener('keydown', cur.onKeyDown, true);
    document.removeEventListener('scroll', cur.onScroll, true);
    window.removeEventListener('resize', cur.onReposition);

    cur.menu.classList.remove('is-open');
    cur.menu.classList.add('is-leaving');
    var delay = reducedMotion() ? 0 : 155;
    setTimeout(function () {
      if (cur.menu.parentNode) cur.menu.parentNode.removeChild(cur.menu);
    }, delay);
    if (returnFocus && cur.trigger && typeof cur.trigger.focus === 'function') {
      try { cur.trigger.focus({ preventScroll: true }); } catch (e) {}
    }
  }

  function openMenu(opts) {
    opts = opts || {};
    var trigger = opts.trigger;
    var items = Array.isArray(opts.items) ? opts.items : [];
    if (!trigger || !items.length) return null;

    if (activeMenu && activeMenu.trigger === trigger) {
      closeMenu(true);
      return null;
    }
    closeMenu(false);
    if (window.NGISStudentClasses && typeof window.NGISStudentClasses.closePopover === 'function') {
      window.NGISStudentClasses.closePopover(false);
    }
    if (window.NGISSelect && typeof window.NGISSelect.close === 'function') {
      window.NGISSelect.close(false);
    }

    // Promote longer menus into a mobile bottom sheet when requested
    if (opts.mobileSheet && window.innerWidth <= 640) {
      var listEl = document.createElement('div');
      listEl.className = 'ngis-grouped-list';
      items.forEach(function (item) {
        if (item.divider) return;
        var isSel = opts.selectedValue !== undefined && String(item.value) === String(opts.selectedValue);
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'ngis-grouped-row ngis-grouped-row--nav' + (isSel ? ' is-active' : '');
        btn.innerHTML =
          (item.icon ? '<span class="ngis-grouped-icon">' + iconMarkup(item.icon, 18) + '</span>' : '') +
          '<span class="ngis-grouped-body"><span class="ngis-grouped-title">' + esc(item.label) + '</span></span>' +
          (isSel ? '<span class="ngis-grouped-trailing"><span class="ngis-menu-check">' + CHECK_SVG + '</span></span>' : '');
        btn.addEventListener('click', function () {
          closeSheet({ force: true });
          if (typeof opts.onSelect === 'function') opts.onSelect(item);
          else if (typeof item.onClick === 'function') item.onClick(item);
        });
        listEl.appendChild(btn);
      });
      return openSheet({ title: opts.title || 'Choose Option', content: listEl });
    }

    var menu = document.createElement('div');
    menu.className = 'ngis-menu';
    menu.setAttribute('role', 'menu');
    menu.setAttribute('aria-label', opts.title || 'Actions');

    if (opts.sectionLabel) {
      var lbl = document.createElement('div');
      lbl.className = 'ngis-menu-section-label';
      lbl.textContent = opts.sectionLabel;
      menu.appendChild(lbl);
    }

    items.forEach(function (item) {
      if (item.divider) {
        var div = document.createElement('div');
        div.className = 'ngis-menu-divider';
        div.setAttribute('role', 'separator');
        menu.appendChild(div);
        return;
      }
      var isSel = opts.selectedValue !== undefined && String(item.value) === String(opts.selectedValue);
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ngis-menu-item' + (isSel ? ' is-selected' : '') + (item.danger ? ' is-danger' : '');
      btn.setAttribute('role', opts.selectedValue !== undefined ? 'menuitemradio' : 'menuitem');
      if (opts.selectedValue !== undefined) btn.setAttribute('aria-checked', isSel ? 'true' : 'false');
      if (item.disabled) btn.disabled = true;
      btn.innerHTML =
        (item.icon ? '<span class="ngis-menu-icon">' + iconMarkup(item.icon, 16) + '</span>' : '') +
        '<span class="ngis-menu-label">' + esc(item.label) + '</span>' +
        (isSel ? '<span class="ngis-menu-check">' + CHECK_SVG + '</span>' : '');
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        closeMenu(true);
        if (typeof opts.onSelect === 'function') opts.onSelect(item);
        else if (typeof item.onClick === 'function') item.onClick(item);
      });
      menu.appendChild(btn);
    });

    document.body.appendChild(menu);
    hydrate(menu);

    function positionMenu() {
      if (!trigger.isConnected) { closeMenu(false); return; }
      var rect = trigger.getBoundingClientRect();
      var pad = 12;
      var gap = 6;
      if (rect.bottom < 0 || rect.top > window.innerHeight || rect.right < 0 || rect.left > window.innerWidth) {
        closeMenu(false);
        return;
      }
      menu.style.maxWidth = Math.max(180, window.innerWidth - pad * 2) + 'px';
      var spaceBelow = window.innerHeight - rect.bottom - gap - pad;
      var spaceAbove = rect.top - gap - pad;
      menu.style.maxHeight = '320px';
      menu.style.overflowY = 'auto';
      var mRect = menu.getBoundingClientRect();
      var placeAbove = spaceBelow < mRect.height && spaceAbove > spaceBelow;
      var availH = Math.max(120, Math.min(320, placeAbove ? spaceAbove : spaceBelow));
      menu.style.maxHeight = availH + 'px';
      mRect = menu.getBoundingClientRect();

      var left = opts.align === 'left' ? rect.left : (rect.right - mRect.width);
      left = Math.max(pad, Math.min(window.innerWidth - mRect.width - pad, left));
      var top = placeAbove
        ? Math.max(pad, rect.top - mRect.height - gap)
        : Math.min(window.innerHeight - mRect.height - pad, rect.bottom + gap);
      menu.style.left = Math.round(left) + 'px';
      menu.style.top = Math.round(top) + 'px';
    }
    positionMenu();

    var onDocClick = function (e) {
      if (!menu.contains(e.target) && !trigger.contains(e.target)) closeMenu(false);
    };
    var onKeyDown = function (e) {
      var focusables = Array.prototype.slice.call(menu.querySelectorAll('.ngis-menu-item:not(:disabled)'));
      if (!focusables.length) return;
      var idx = focusables.indexOf(document.activeElement);
      if (e.key === 'Escape') {
        e.preventDefault();
        closeMenu(true);
      } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        focusables[(idx + 1) % focusables.length].focus();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        focusables[(idx - 1 + focusables.length) % focusables.length].focus();
      } else if (e.key === 'Home') {
        e.preventDefault();
        focusables[0].focus();
      } else if (e.key === 'End') {
        e.preventDefault();
        focusables[focusables.length - 1].focus();
      }
    };
    var onReposition = function () { positionMenu(); };
    var onScroll = function (e) {
      if (e && e.target && menu.contains(e.target)) return;
      positionMenu();
    };

    trigger.setAttribute('aria-haspopup', 'menu');
    trigger.setAttribute('aria-expanded', 'true');
    document.addEventListener('click', onDocClick, true);
    document.addEventListener('keydown', onKeyDown, true);
    document.addEventListener('scroll', onScroll, true);
    window.addEventListener('resize', onReposition);

    activeMenu = {
      trigger: trigger,
      menu: menu,
      onDocClick: onDocClick,
      onKeyDown: onKeyDown,
      onScroll: onScroll,
      onReposition: onReposition
    };

    requestAnimationFrame(function () {
      menu.classList.add('is-open');
      var target = menu.querySelector('.ngis-menu-item.is-selected') || menu.querySelector('.ngis-menu-item:not(:disabled)');
      if (target && typeof target.focus === 'function') {
        try { target.focus({ preventScroll: true }); } catch (e) {}
      }
    });

    return { close: closeMenu, menu: menu };
  }

  /* Helper: Native Filter Bottom Sheet (grouped option rows + Apply Filters CTA) */
  function openFilterSheet(opts) {
    opts = opts || {};
    var groups = Array.isArray(opts.groups) ? opts.groups : [];
    var draft = {};
    groups.forEach(function (g) { draft[g.key] = String(g.value != null ? g.value : ''); });

    var wrap = document.createElement('div');
    function renderBody() {
      wrap.innerHTML = '';
      groups.forEach(function (g) {
        if (g.label) {
          var lbl = document.createElement('div');
          lbl.className = 'ngis-sheet-group-label';
          lbl.textContent = g.label;
          wrap.appendChild(lbl);
        }
        var list = document.createElement('div');
        list.className = 'ngis-sheet-options';
        (g.options || []).forEach(function (opt) {
          var val = String(opt.value);
          var isSel = draft[g.key] === val;
          var btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'ngis-sheet-option' + (isSel ? ' is-selected' : '');
          btn.setAttribute('aria-pressed', isSel ? 'true' : 'false');
          btn.innerHTML =
            '<span>' + esc(opt.label) + '</span>' +
            (isSel ? '<span class="ngis-menu-check">' + CHECK_SVG + '</span>' : '');
          btn.addEventListener('click', function () {
            draft[g.key] = val;
            renderBody();
          });
          list.appendChild(btn);
        });
        wrap.appendChild(list);
      });
    }
    renderBody();

    var applyText = esc(opts.applyLabel || 'Apply Filters');
    var resetHtml = opts.onReset
      ? '<button type="button" class="btn-secondary ngis-sheet-reset-btn" style="flex:0 0 auto;min-width:92px;min-height:46px;border-radius:10px;">Reset</button>'
      : '';
    var footerHtml = resetHtml + '<button type="button" class="ngis-sheet-apply-btn">' + applyText + '</button>';

    var api = openSheet({
      title: opts.title || 'Filters',
      className: 'ngis-sheet-panel--filter',
      content: wrap,
      footerHtml: footerHtml
    });
    var applyBtn = api.panel.querySelector('.ngis-sheet-apply-btn');
    if (applyBtn) {
      applyBtn.addEventListener('click', function () {
        closeSheet({ force: true });
        if (typeof opts.onApply === 'function') opts.onApply(Object.assign({}, draft));
      });
    }
    var resetBtn = api.panel.querySelector('.ngis-sheet-reset-btn');
    if (resetBtn && typeof opts.onReset === 'function') {
      resetBtn.addEventListener('click', function () {
        closeSheet({ force: true });
        opts.onReset();
      });
    }
    return api;
  }

  function openFullScreen(opts) {
    return openSheet(Object.assign({}, opts || {}, { fullScreen: true, swipeToDismiss: false }));
  }

  /* ════════════════════════════════════════════════════════════════════════
     3. VIRTUAL KEYBOARD, NATIVE FORMS & SLIDING SEGMENTED TABS (v2.0)
     ════════════════════════════════════════════════════════════════════════ */
  function initViewportKeyboardGuard() {
    var root = document.documentElement;
    function syncViewport() {
      var vv = window.visualViewport;
      if (!vv) {
        root.style.setProperty('--ngis-kb-inset', '0px');
        root.style.setProperty('--ngis-vvh', window.innerHeight + 'px');
        document.body.classList.remove('ngis-kb-open');
        return;
      }
      var kbInset = Math.max(0, Math.round(window.innerHeight - vv.height - vv.offsetTop));
      root.style.setProperty('--ngis-kb-inset', kbInset + 'px');
      root.style.setProperty('--ngis-vvh', Math.round(vv.height) + 'px');
      var isMobile = window.innerWidth <= 1024;
      document.body.classList.toggle('ngis-kb-open', isMobile && kbInset > 120);
    }
    syncViewport();
    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', syncViewport);
      window.visualViewport.addEventListener('scroll', syncViewport);
    }
    window.addEventListener('orientationchange', function () {
      setTimeout(syncViewport, 120);
    });
    document.addEventListener('focusin', function (e) {
      if (window.innerWidth > 1024) return;
      var el = e.target;
      if (!el || !el.matches || !el.matches('input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]), textarea, select')) return;
      setTimeout(function () {
        if (document.activeElement === el && typeof el.scrollIntoView === 'function') {
          try { el.scrollIntoView({ block: 'nearest', behavior: reducedMotion() ? 'auto' : 'smooth' }); } catch (_) {}
        }
      }, 220);
    });
  }

  function enhanceMobileForms(scope) {
    var root = scope || document;
    if (!root || !root.querySelectorAll) return;
    var inputs = root.querySelectorAll('input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]):not([type="file"])');
    Array.prototype.forEach.call(inputs, function (el) {
      var type = (el.getAttribute('type') || 'text').toLowerCase();
      var hint = ((el.id || '') + ' ' + (el.name || '') + ' ' + (el.placeholder || '')).toLowerCase();
      if (!el.hasAttribute('inputmode')) {
        if (type === 'search' || el.hasAttribute('data-ngis-search') || /search/.test(hint)) {
          el.setAttribute('inputmode', 'search');
          if (!el.hasAttribute('enterkeyhint')) el.setAttribute('enterkeyhint', 'search');
        } else if (type === 'email' || /email/.test(hint)) {
          el.setAttribute('inputmode', 'email');
        } else if (type === 'tel' || /phone|mobile/.test(hint)) {
          el.setAttribute('inputmode', 'tel');
        } else if (type === 'number') {
          el.setAttribute('inputmode', 'decimal');
        }
      }
      if (!el.hasAttribute('autocomplete')) {
        if (type === 'email') el.setAttribute('autocomplete', 'email');
        else if (type === 'tel') el.setAttribute('autocomplete', 'tel');
      }
    });
  }

  function syncSegmentedSlider(container) {
    if (!container || !container.isConnected) return;
    var active = container.querySelector(':scope > .active, :scope > .is-active, :scope > [aria-selected="true"]');
    var slider = container.querySelector(':scope > .ngis-seg-slider');
    if (!active) {
      if (slider) slider.style.opacity = '0';
      return;
    }
    if (!slider) {
      slider = document.createElement('span');
      slider.className = 'ngis-seg-slider';
      slider.setAttribute('aria-hidden', 'true');
      container.insertBefore(slider, container.firstChild);
    }
    container.classList.add('ngis-has-slider');
    var cRect = container.getBoundingClientRect();
    var aRect = active.getBoundingClientRect();
    if (!aRect.width || !cRect.width) return;
    slider.style.opacity = '1';
    slider.style.width = Math.round(aRect.width) + 'px';
    slider.style.height = Math.round(aRect.height) + 'px';
    slider.style.transform = 'translate3d(' + Math.round(aRect.left - cRect.left) + 'px, ' + Math.round(aRect.top - cRect.top) + 'px, 0)';
  }

  function initSegmentedControls(scope) {
    var root = scope || document;
    if (!root || !root.querySelectorAll) return;
    var lists = root.querySelectorAll('.ngis-segmented, .segmented-control, [role="tablist"].segmented');
    Array.prototype.forEach.call(lists, function (list) {
      if (list.dataset.ngisSegBound === '1') {
        syncSegmentedSlider(list);
        return;
      }
      list.dataset.ngisSegBound = '1';
      list.addEventListener('click', function () {
        requestAnimationFrame(function () { syncSegmentedSlider(list); });
      });
      if (typeof MutationObserver === 'function') {
        var obs = new MutationObserver(function () {
          requestAnimationFrame(function () { syncSegmentedSlider(list); });
        });
        obs.observe(list, { subtree: true, attributes: true, attributeFilter: ['class', 'aria-selected'] });
      }
      requestAnimationFrame(function () { syncSegmentedSlider(list); });
    });
  }

  function bootNativeEnhancements() {
    initViewportKeyboardGuard();
    enhanceMobileForms(document);
    initSegmentedControls(document);
    window.addEventListener('resize', function () {
      document.querySelectorAll('.ngis-has-slider').forEach(syncSegmentedSlider);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootNativeEnhancements);
  } else {
    bootNativeEnhancements();
  }

  document.addEventListener('ngis:page-ready', function (e) {
    var scope = (e && e.detail && e.detail.main) || document;
    enhanceMobileForms(scope);
    initSegmentedControls(scope);
  });

  function cleanupOnNavigate() {
    closeMenu(false);
    closeSheet({ force: true });
    document.body.classList.remove('ngis-sheet-open', 'ngis-kb-open');
  }
  window.addEventListener('popstate', cleanupOnNavigate);
  window.addEventListener('hashchange', cleanupOnNavigate);
  document.addEventListener('ngis:navigate', cleanupOnNavigate);
  document.addEventListener('ngis:page-destroy', cleanupOnNavigate);

  window.NGIS_SHEET = {
    open: openSheet,
    openFullScreen: openFullScreen,
    openFilters: openFilterSheet,
    close: closeSheet,
    isOpen: function () { return Boolean(activeSheet); }
  };
  window.NGIS_FULLVIEW = {
    open: openFullScreen,
    close: closeSheet,
    isOpen: function () { return Boolean(activeSheet && activeSheet.fullScreen); }
  };
  window.NGIS_MENU = { open: openMenu, close: closeMenu, isOpen: function () { return Boolean(activeMenu); } };
  window.NGIS_NATIVE = {
    version: '2.0',
    enhanceForms: enhanceMobileForms,
    syncSegmented: initSegmentedControls
  };
})(window, document);
