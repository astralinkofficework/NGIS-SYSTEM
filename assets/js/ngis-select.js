/* ==========================================================================
   NGIS Global Custom Dropdown Engine (NGISSelect v1.0)
   Collision-free DOM namespace (.ngis-dd*) — never collides with legacy
   design-system.css .ngis-select utility class.

   Progressively enhances EVERY single-select HTML <select> across all portals,
   modals, forms, and filter bars into one accessible, emerald-green custom
   combobox:
     - Desktop (>= 640px): body-mounted detached popover with smart viewport
       flip/clamping, smooth fade+scale, thin scrollbar, built-in search for
       8+ options, soft sage hover, emerald selected tint + checkmark (NO OS
       blue highlight).
     - Mobile (< 640px): native slide-up bottom sheet with drag handle, swipe
       dismiss, search (8+ options), >= 48px option rows, scroll lock, and
       safe-area bottom padding.
     - 100% two-way state sync: native .value / .selectedIndex / <option>
       mutations / form resets / change events stay permanently synchronized.
   ========================================================================== */
(function (window, document) {
  'use strict';

  if (window.NGISSelect && window.NGISSelect.__v === '2.0') return;

  var SEARCH_THRESHOLD = 8;
  var MOBILE_BREAKPOINT = 640;
  var idCounter = 0;

  var CHEVRON_SVG =
    '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" ' +
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="6 9 12 15 18 9"></polyline></svg>';

  var CHECK_SVG =
    '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" ' +
    'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="20 6 9 17 4 12"></polyline></svg>';

  var SEARCH_SVG =
    '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" ' +
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<circle cx="11" cy="11" r="7"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>';

  var CLOSE_SVG =
    '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" ' +
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>';

  var CLEAR_SVG =
    '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" ' +
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>';

  var instances = new WeakMap();
  var activeDropdown = null;
  var scanScheduled = false;

  function nextId(prefix) {
    idCounter += 1;
    return (prefix || 'ngis-dd') + '-' + idCounter;
  }

  function reducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function isMobileViewport() {
    return window.innerWidth < MOBILE_BREAKPOINT;
  }

  function visibleFocusables(root) {
    if (!root || !root.querySelectorAll) return [];
    return Array.prototype.filter.call(root.querySelectorAll(
      'a[href], area[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), ' +
      'select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    ), function (el) {
      if (el.closest('[hidden], [aria-hidden="true"]')) return false;
      var style = window.getComputedStyle(el);
      return style.display !== 'none' && style.visibility !== 'hidden' && el.getClientRects().length > 0;
    });
  }

  function esc(str) {
    return String(str == null ? '' : str).replace(/[&<>"']/g, function (ch) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
    });
  }

  /* Patch HTMLSelectElement.prototype.value & selectedIndex once so any
     programmatic JS update (`sel.value = 'all'`) instantly syncs the trigger */
  var nativeValueDesc = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value');
  var nativeIndexDesc = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'selectedIndex');

  if (!window.__NGIS_SELECT_PROTO_PATCHED && nativeValueDesc && nativeValueDesc.configurable) {
    window.__NGIS_SELECT_PROTO_PATCHED = true;
    Object.defineProperty(HTMLSelectElement.prototype, 'value', {
      configurable: true,
      enumerable: nativeValueDesc.enumerable,
      get: function () {
        return nativeValueDesc.get.call(this);
      },
      set: function (val) {
        nativeValueDesc.set.call(this, val);
        var inst = instances.get(this);
        if (inst) inst.sync();
      }
    });
    if (nativeIndexDesc && nativeIndexDesc.configurable) {
      Object.defineProperty(HTMLSelectElement.prototype, 'selectedIndex', {
        configurable: true,
        enumerable: nativeIndexDesc.enumerable,
        get: function () {
          return nativeIndexDesc.get.call(this);
        },
        set: function (val) {
          nativeIndexDesc.set.call(this, val);
          var inst = instances.get(this);
          if (inst) inst.sync();
        }
      });
    }
  }

  function shouldSkip(select) {
    if (!select || select.tagName !== 'SELECT') return true;
    if (select.dataset.ngisSelectEnhanced === '1') return true;
    if (select.dataset.ngisSelectSkip === 'true' || select.hasAttribute('data-ngis-select-skip')) return true;
    if (select.multiple) return true;
    if (select.size && Number(select.size) > 1) return true;
    if (select.closest('.ngis-dd')) return true;
    return false;
  }

  function resolveLabelText(select) {
    var aria = select.getAttribute('aria-label');
    if (aria && aria.trim()) return aria.trim();
    if (select.id) {
      try {
        var lbl = document.querySelector('label[for="' + CSS.escape(select.id) + '"]');
        if (lbl && lbl.textContent) {
          var t = lbl.textContent.replace(/\s+/g, ' ').replace(/\*/g, '').trim();
          if (t) return t;
        }
      } catch (e) {}
    }
    var parentLbl = select.closest('label');
    if (parentLbl) {
      var clone = parentLbl.cloneNode(true);
      var innerSels = clone.querySelectorAll('select');
      for (var i = 0; i < innerSels.length; i++) innerSels[i].remove();
      var txt = (clone.textContent || '').replace(/\s+/g, ' ').replace(/\*/g, '').trim();
      if (txt) return txt;
    }
    var prev = select.previousElementSibling;
    if (prev && (prev.tagName === 'LABEL' || /label/i.test(prev.className || ''))) {
      var pt = (prev.textContent || '').replace(/\s+/g, ' ').replace(/\*/g, '').trim();
      if (pt) return pt;
    }
    var title = select.getAttribute('title');
    if (title && title.trim()) return title.trim();
    return 'Select option';
  }

  function detectLayoutAndVariant(select) {
    var cls = String(select.className || '');
    var styleAttr = String(select.getAttribute('style') || '');
    var explicitVariant = (select.getAttribute('data-select-variant') || '').trim().toLowerCase();
    var inToolbar = Boolean(select.closest && select.closest('[role="toolbar"], .nb-ed-toolbar, .nb-tb-group'));

    var variant = 'default';
    if (
      explicitVariant === 'ghost' ||
      /\bui-select-trigger--ghost\b|\bexam-year-select\b|\bnb-tb-select\b|\bnb-fsize-select\b/.test(cls) ||
      inToolbar
    ) {
      variant = 'ghost';
    } else if (/\bsmx-pagesize\b|\brp-pagesize\b/.test(cls)) {
      variant = 'compact';
    } else if (/\bbg-surface-container-low\b/.test(cls)) {
      variant = 'subtle';
    }

    var isBlock = false;
    if (variant === 'ghost') {
      isBlock = false;
    } else if (/\bw-full\b|\bform-select\b|\bform-control\b|\bexed-input\b|\bexed-select\b|\bnrg-input\b/.test(cls)) {
      isBlock = true;
    } else if (/\bwidth\s*:\s*100%/i.test(styleAttr)) {
      isBlock = true;
    } else if (
      !/\bw-auto\b|\bexam-filter-select\b|\bexam-dept-pill-select\b|\bexam-year-select\b|\bnb-filter-select\b|\bnb-tb-select\b|\bnb-fsize-select\b|\btp-select\b|\bexw-select\b|\bdna-select\b|\bks-select\b/.test(cls)
    ) {
      var parent = select.parentElement;
      if (parent && parent.matches('.form-group, .form-field, .field, .exed-field, .input-group, .modal-field, .ngis-field')) {
        isBlock = true;
      } else {
        try {
          var cs = window.getComputedStyle(select);
          if (cs && cs.display === 'block' && parent) {
            var pRect = parent.getBoundingClientRect();
            var sRect = select.getBoundingClientRect();
            if (pRect.width > 0 && sRect.width >= pRect.width * 0.88) {
              isBlock = true;
            }
          }
        } catch (e) {}
      }
    }

    return { variant: variant, isBlock: isBlock };
  }

  function isFilterActive(select, variant, isBlock) {
    if (variant === 'ghost' || isBlock) return false;
    if (!select.options || select.options.length < 2) return false;
    if (select.closest && select.closest('form, .modal, [role="dialog"], .ngis-sheet-panel')) return false;
    var firstOpt = select.options[0];
    var selOpt = select.selectedIndex >= 0 ? select.options[select.selectedIndex] : firstOpt;
    if (!firstOpt || !selOpt || selOpt === firstOpt) return false;
    var firstVal = String(firstOpt.value || '').trim().toLowerCase();
    var firstLbl = String(firstOpt.textContent || firstOpt.label || '').trim().toLowerCase();
    return (
      firstVal === '' ||
      firstVal === 'all' ||
      firstVal === 'any' ||
      /^(all|any)\b/.test(firstLbl) ||
      /:\s*all\b/.test(firstLbl)
    );
  }

  function isSelectHidden(select) {
    if (select.hidden) return true;
    if (select.classList.contains('hidden') || select.classList.contains('is-hidden')) return true;
    if (select.style && select.style.display === 'none') return true;
    return false;
  }

  function readOptions(select) {
    var items = [];
    var idx = 0;
    function walk(node, groupLabel) {
      var children = node.children;
      for (var i = 0; i < children.length; i++) {
        var child = children[i];
        if (child.tagName === 'OPTGROUP') {
          walk(child, child.label || '');
        } else if (child.tagName === 'OPTION') {
          if (child.hidden) continue;
          items.push({
            index: idx,
            optionEl: child,
            value: child.value,
            label: (child.textContent || child.label || '').replace(/\s+/g, ' ').trim(),
            disabled: Boolean(child.disabled || (child.parentElement && child.parentElement.tagName === 'OPTGROUP' && child.parentElement.disabled)),
            selected: Boolean(child.selected),
            group: groupLabel || ''
          });
          idx += 1;
        }
      }
    }
    walk(select, '');
    return items;
  }

  function closeOtherOverlays() {
    if (window.NGIS_MENU && typeof window.NGIS_MENU.close === 'function') {
      try { window.NGIS_MENU.close(false); } catch (e) {}
    }
    if (window.NGISStudentClasses && typeof window.NGISStudentClasses.closePopover === 'function') {
      try { window.NGISStudentClasses.closePopover(false); } catch (e) {}
    }
  }

  /* ── Active Open Dropdown Management ─────────────────────────────────────── */
  function closeActive(returnFocus) {
    if (!activeDropdown) return;
    var cur = activeDropdown;
    activeDropdown = null;

    cur.inst.wrapper.classList.remove('is-open');
    cur.inst.trigger.setAttribute('aria-expanded', 'false');
    cur.inst.trigger.removeAttribute('aria-controls');
    cur.inst.trigger.removeAttribute('aria-activedescendant');

    document.removeEventListener('pointerdown', cur.onOutsidePointer, true);
    document.removeEventListener('keydown', cur.onKeyDown, true);
    document.removeEventListener('scroll', cur.onScroll, true);
    window.removeEventListener('resize', cur.onResize);

    if (cur.cleanupSwipe) cur.cleanupSwipe();

    if (cur.mode === 'sheet') {
      document.body.classList.remove('ngis-dd-sheet-open');
      cur.el.classList.remove('is-open');
      cur.el.setAttribute('aria-hidden', 'true');
      var sDelay = reducedMotion() ? 0 : 250;
      setTimeout(function () {
        if (cur.el.parentNode) cur.el.parentNode.removeChild(cur.el);
        if (window.NGIS_SCROLL_LOCK && cur.lockOwner) window.NGIS_SCROLL_LOCK.release(cur.lockOwner);
      }, sDelay);
    } else {
      cur.el.classList.remove('is-open');
      cur.el.classList.add('is-leaving');
      var pDelay = reducedMotion() ? 0 : 165;
      setTimeout(function () {
        if (cur.el.parentNode) cur.el.parentNode.removeChild(cur.el);
      }, pDelay);
    }

    if (returnFocus && cur.inst.trigger && cur.inst.trigger.isConnected) {
      try { cur.inst.trigger.focus({ preventScroll: true }); } catch (e) {}
    }
  }

  function attachSheetSwipe(sheetEl, listEl, handleEl) {
    var startY = 0;
    var deltaY = 0;
    var dragging = false;
    var onHandle = false;

    function onDown(e) {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      onHandle = Boolean(handleEl && handleEl.contains(e.target));
      if (!onHandle && listEl && listEl.contains(e.target) && listEl.scrollTop > 0) return;
      startY = e.clientY;
      deltaY = 0;
      dragging = true;
      sheetEl.classList.add('is-dragging');
    }

    function onMove(e) {
      if (!dragging) return;
      deltaY = e.clientY - startY;
      if (deltaY < 0) deltaY = 0;
      if (!onHandle && listEl && listEl.scrollTop > 0) {
        dragging = false;
        sheetEl.classList.remove('is-dragging');
        sheetEl.style.transform = '';
        return;
      }
      if (deltaY > 6) {
        if (e.cancelable) e.preventDefault();
        sheetEl.style.transform = 'translateY(' + deltaY + 'px)';
      }
    }

    function onUp() {
      if (!dragging) return;
      dragging = false;
      sheetEl.classList.remove('is-dragging');
      if (deltaY >= 84) {
        closeActive(true);
      } else {
        sheetEl.style.transform = '';
      }
    }

    sheetEl.addEventListener('pointerdown', onDown);
    window.addEventListener('pointermove', onMove, { passive: false });
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onUp);

    return function cleanup() {
      sheetEl.removeEventListener('pointerdown', onDown);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onUp);
    };
  }

  function openDropdown(inst) {
    if (!inst || !inst.select || inst.select.disabled) return;
    if (activeDropdown && activeDropdown.inst === inst) {
      closeActive(true);
      return;
    }

    closeActive(false);
    closeOtherOverlays();

    var items = readOptions(inst.select);
    var currentVal = inst.select.value;
    var showSearch = items.length >= SEARCH_THRESHOLD || inst.select.dataset.ngisSelectSearch === 'true';
    if (inst.select.dataset.ngisSelectSearch === 'false') showSearch = false;

    var listboxId = nextId('ngis-dd-listbox');
    var mobile = isMobileViewport();
    var labelText = resolveLabelText(inst.select);
    var sheetTitleId = mobile ? nextId('ngis-dd-title') : '';
    var sheetDialogId = mobile ? nextId('ngis-dd-dialog') : '';
    var lockOwner = mobile ? nextId('ngis-dd-lock') : '';

    var filtered = items.slice();
    var activeIdx = -1;
    for (var i = 0; i < filtered.length; i++) {
      if (filtered[i].value === currentVal && !filtered[i].disabled) {
        activeIdx = i;
        break;
      }
    }
    if (activeIdx === -1) {
      for (var j = 0; j < filtered.length; j++) {
        if (!filtered[j].disabled) { activeIdx = j; break; }
      }
    }

    var searchInput = null;
    var searchClear = null;
    var listEl = document.createElement('div');
    listEl.className = 'ngis-dd-list';
    listEl.id = listboxId;
    listEl.setAttribute('role', 'listbox');
    listEl.setAttribute('aria-label', labelText);

    function buildSearchWrap() {
      var wrap = document.createElement('div');
      wrap.className = 'ngis-dd-search-wrap';
      wrap.innerHTML =
        '<span class="ngis-dd-search-icon" aria-hidden="true">' + SEARCH_SVG + '</span>' +
        '<input type="text" class="ngis-dd-search" data-ngis-search-skip="true" placeholder="Search options…" aria-label="Search options" autocomplete="off" spellcheck="false">' +
        '<button type="button" class="ngis-dd-search-clear" aria-label="Clear search">' + CLEAR_SVG + '</button>';
      searchInput = wrap.querySelector('.ngis-dd-search');
      searchClear = wrap.querySelector('.ngis-dd-search-clear');

      searchInput.addEventListener('input', function () {
        var q = searchInput.value.trim().toLowerCase();
        searchClear.classList.toggle('is-visible', q.length > 0);
        filtered = q
          ? items.filter(function (it) {
              return it.label.toLowerCase().indexOf(q) !== -1 || (it.group && it.group.toLowerCase().indexOf(q) !== -1);
            })
          : items.slice();
        activeIdx = -1;
        for (var k = 0; k < filtered.length; k++) {
          if (!filtered[k].disabled) { activeIdx = k; break; }
        }
        renderList(false);
        if (!mobile) positionPopover();
      });

      searchClear.addEventListener('click', function (e) {
        e.stopPropagation();
        searchInput.value = '';
        searchClear.classList.remove('is-visible');
        filtered = items.slice();
        activeIdx = -1;
        for (var k = 0; k < filtered.length; k++) {
          if (filtered[k].value === currentVal && !filtered[k].disabled) { activeIdx = k; break; }
        }
        renderList(true);
        searchInput.focus();
      });

      return wrap;
    }

    function commitOption(item) {
      if (!item || item.disabled) return;
      var changed = inst.select.value !== item.value;
      if (nativeValueDesc && nativeValueDesc.set) {
        nativeValueDesc.set.call(inst.select, item.value);
      } else {
        inst.select.value = item.value;
      }
      inst.sync();
      closeActive(true);
      if (changed) {
        inst.select.dispatchEvent(new Event('input', { bubbles: true }));
        inst.select.dispatchEvent(new Event('change', { bubbles: true }));
      }
    }

    function renderList(scrollToSelected) {
      listEl.innerHTML = '';
      if (!filtered.length) {
        var empty = document.createElement('div');
        empty.className = 'ngis-dd-empty';
        empty.textContent = 'No matching options';
        listEl.appendChild(empty);
        return;
      }

      var lastGroup = '';
      var activeBtn = null;

      filtered.forEach(function (item, idx) {
        if (item.group && item.group !== lastGroup) {
          lastGroup = item.group;
          var gl = document.createElement('div');
          gl.className = 'ngis-dd-group-label';
          gl.textContent = item.group;
          listEl.appendChild(gl);
        }
        var isSel = item.value === currentVal;
        var isAct = idx === activeIdx;
        var optId = listboxId + '-opt-' + idx;

        var btn = document.createElement('button');
        btn.type = 'button';
        btn.id = optId;
        btn.className = 'ngis-dd-option' + (isSel ? ' is-selected' : '') + (isAct ? ' is-active' : '');
        btn.setAttribute('role', 'option');
        btn.setAttribute('aria-selected', isSel ? 'true' : 'false');
        if (item.disabled) {
          btn.setAttribute('aria-disabled', 'true');
          btn.disabled = true;
        }
        btn.dataset.optIdx = String(idx);
        btn.innerHTML =
          '<span class="ngis-dd-option-label">' + esc(item.label || '\u00A0') + '</span>' +
          (isSel ? '<span class="ngis-dd-check" aria-hidden="true">' + CHECK_SVG + '</span>' : '');

        btn.addEventListener('pointerenter', function () {
          if (item.disabled) return;
          setActiveIndex(idx, false);
        });
        btn.addEventListener('click', function (e) {
          e.preventDefault();
          e.stopPropagation();
          commitOption(item);
        });

        listEl.appendChild(btn);
        if (isAct || (scrollToSelected && isSel)) activeBtn = btn;
      });

      if (activeBtn) {
        if (activeIdx >= 0) {
          inst.trigger.setAttribute('aria-activedescendant', listboxId + '-opt-' + activeIdx);
        }
        if (scrollToSelected) {
          requestAnimationFrame(function () {
            try { activeBtn.scrollIntoView({ block: 'nearest' }); } catch (e) {}
          });
        }
      }
    }

    function setActiveIndex(next, shouldScroll) {
      if (next < 0 || next >= filtered.length) return;
      activeIdx = next;
      var btns = listEl.querySelectorAll('.ngis-dd-option');
      for (var k = 0; k < btns.length; k++) {
        var match = Number(btns[k].dataset.optIdx) === activeIdx;
        btns[k].classList.toggle('is-active', match);
        if (match) {
          inst.trigger.setAttribute('aria-activedescendant', btns[k].id);
          if (shouldScroll) {
            try { btns[k].scrollIntoView({ block: 'nearest' }); } catch (e) {}
          }
        }
      }
    }

    function moveActive(step) {
      if (!filtered.length) return;
      var len = filtered.length;
      var cur = activeIdx;
      for (var tries = 0; tries < len; tries++) {
        cur = (cur + step + len) % len;
        if (!filtered[cur].disabled) {
          setActiveIndex(cur, true);
          return;
        }
      }
    }

    function jumpActive(fromStart) {
      if (!filtered.length) return;
      var start = fromStart ? 0 : filtered.length - 1;
      var step = fromStart ? 1 : -1;
      for (var k = start; k >= 0 && k < filtered.length; k += step) {
        if (!filtered[k].disabled) {
          setActiveIndex(k, true);
          return;
        }
      }
    }

    var containerEl = null;
    var cleanupSwipe = null;
    var positionPopover = function () {};

    if (mobile) {
      var backdrop = document.createElement('div');
      backdrop.id = sheetDialogId;
      backdrop.className = 'ngis-dd-sheet-backdrop';
      backdrop.setAttribute('role', 'dialog');
      backdrop.setAttribute('aria-modal', 'true');
      backdrop.setAttribute('aria-labelledby', sheetTitleId);

      var sheet = document.createElement('div');
      sheet.className = 'ngis-dd-sheet';
      sheet.tabIndex = -1;

      var handleBar = document.createElement('div');
      handleBar.className = 'ngis-dd-sheet-handle-bar';
      handleBar.setAttribute('aria-hidden', 'true');
      handleBar.innerHTML = '<span class="ngis-dd-sheet-handle"></span>';

      var header = document.createElement('div');
      header.className = 'ngis-dd-sheet-header';
      header.innerHTML =
        '<h2 class="ngis-dd-sheet-title" id="' + sheetTitleId + '">' + esc(labelText) + '</h2>' +
        '<button type="button" class="ngis-dd-sheet-close" aria-label="Close">' + CLOSE_SVG + '</button>';

      sheet.appendChild(handleBar);
      sheet.appendChild(header);
      if (showSearch) sheet.appendChild(buildSearchWrap());
      sheet.appendChild(listEl);
      backdrop.appendChild(sheet);
      document.body.appendChild(backdrop);

      header.querySelector('.ngis-dd-sheet-close').addEventListener('click', function () {
        closeActive(true);
      });
      backdrop.addEventListener('click', function (e) {
        if (e.target === backdrop) closeActive(true);
      });

      cleanupSwipe = attachSheetSwipe(sheet, listEl, handleBar);
      containerEl = backdrop;
      document.body.classList.add('ngis-dd-sheet-open');
    } else {
      var popover = document.createElement('div');
      popover.className = 'ngis-dd-popover';
      if (showSearch) popover.appendChild(buildSearchWrap());
      popover.appendChild(listEl);
      document.body.appendChild(popover);
      containerEl = popover;

      positionPopover = function () {
        if (!inst.trigger.isConnected) {
          closeActive(false);
          return;
        }
        var rect = inst.trigger.getBoundingClientRect();
        if (rect.bottom < 0 || rect.top > window.innerHeight || rect.right < 0 || rect.left > window.innerWidth) {
          closeActive(false);
          return;
        }
        var pad = 12;
        var gap = 8;
        var maxAllowedW = Math.max(220, Math.min(360, window.innerWidth - pad * 2));
        var floorW = showSearch ? 260 : 200;
        var desiredMinW = Math.min(maxAllowedW, Math.max(rect.width, floorW));
        popover.style.minWidth = Math.round(desiredMinW) + 'px';
        popover.style.maxWidth = Math.round(maxAllowedW) + 'px';

        var spaceBelow = window.innerHeight - rect.bottom - gap - pad;
        var spaceAbove = rect.top - gap - pad;
        var maxPanelH = 340;

        popover.style.maxHeight = maxPanelH + 'px';
        var pRect = popover.getBoundingClientRect();
        var naturalH = Math.min(maxPanelH, pRect.height || 260);
        var placeAbove = spaceBelow < Math.min(naturalH, 200) && spaceAbove > spaceBelow;
        var availH = Math.max(0, Math.min(maxPanelH, placeAbove ? spaceAbove : spaceBelow));

        popover.classList.toggle('is-above', placeAbove);
        popover.style.maxHeight = Math.round(availH) + 'px';

        pRect = popover.getBoundingClientRect();
        var left = rect.left;
        if (left + pRect.width > window.innerWidth - pad) {
          left = Math.max(pad, rect.right - pRect.width);
        }
        left = Math.max(pad, Math.min(window.innerWidth - pRect.width - pad, left));

        var top = placeAbove
          ? Math.max(pad, rect.top - pRect.height - gap)
          : Math.min(window.innerHeight - pRect.height - pad, rect.bottom + gap);

        popover.style.left = Math.round(left) + 'px';
        popover.style.top = Math.round(top) + 'px';
      };
    }

    renderList(true);
    if (!mobile) positionPopover();

    var onOutsidePointer = function (e) {
      if (mobile) return;
      if (!containerEl.contains(e.target) && !inst.wrapper.contains(e.target)) {
        closeActive(false);
      }
    };

    var typeBuffer = '';
    var typeTimer = null;

    var onKeyDown = function (e) {
      var inSearch = Boolean(searchInput && document.activeElement === searchInput);

      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        closeActive(true);
        return;
      }
      if (e.key === 'Tab') {
        if (mobile) {
          var sheetFocusables = visibleFocusables(sheet);
          if (!sheetFocusables.length) {
            e.preventDefault();
            try { sheet.focus({ preventScroll: true }); } catch (err) {}
            return;
          }
          var firstSheetStop = sheetFocusables[0];
          var lastSheetStop = sheetFocusables[sheetFocusables.length - 1];
          if (!sheet.contains(document.activeElement)) {
            e.preventDefault();
            (e.shiftKey ? lastSheetStop : firstSheetStop).focus();
          } else if (e.shiftKey && document.activeElement === firstSheetStop) {
            e.preventDefault();
            lastSheetStop.focus();
          } else if (!e.shiftKey && document.activeElement === lastSheetStop) {
            e.preventDefault();
            firstSheetStop.focus();
          }
        } else {
          var pageStops = visibleFocusables(document.body).filter(function (el) {
            return !containerEl.contains(el) && (!inst.wrapper.contains(el) || el === inst.trigger);
          });
          var triggerIndex = pageStops.indexOf(inst.trigger);
          var targetIndex = triggerIndex + (e.shiftKey ? -1 : 1);
          e.preventDefault();
          closeActive(false);
          if (targetIndex < 0) targetIndex = pageStops.length - 1;
          if (targetIndex >= pageStops.length) targetIndex = 0;
          var target = pageStops[targetIndex];
          if (target && typeof target.focus === 'function') target.focus();
        }
        return;
      }
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        moveActive(1);
        return;
      }
      if (e.key === 'ArrowUp') {
        e.preventDefault();
        moveActive(-1);
        return;
      }
      if (e.key === 'Home' && !inSearch) {
        e.preventDefault();
        jumpActive(true);
        return;
      }
      if (e.key === 'End' && !inSearch) {
        e.preventDefault();
        jumpActive(false);
        return;
      }
      if (e.key === 'Enter') {
        if (activeIdx >= 0 && filtered[activeIdx] && !filtered[activeIdx].disabled) {
          e.preventDefault();
          commitOption(filtered[activeIdx]);
        }
        return;
      }
      if (e.key === ' ' && !inSearch) {
        if (activeIdx >= 0 && filtered[activeIdx] && !filtered[activeIdx].disabled) {
          e.preventDefault();
          commitOption(filtered[activeIdx]);
        }
        return;
      }
      if (!inSearch && !showSearch && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
        typeBuffer += e.key.toLowerCase();
        clearTimeout(typeTimer);
        typeTimer = setTimeout(function () { typeBuffer = ''; }, 550);
        for (var k = 0; k < filtered.length; k++) {
          if (!filtered[k].disabled && filtered[k].label.toLowerCase().indexOf(typeBuffer) === 0) {
            setActiveIndex(k, true);
            break;
          }
        }
      }
    };

    var onScroll = function (e) {
      if (mobile) return;
      if (e && e.target && containerEl.contains(e.target)) return;
      positionPopover();
    };

    var onResize = function () {
      if (mobile !== isMobileViewport()) {
        closeActive(false);
        return;
      }
      if (!mobile) positionPopover();
    };

    inst.wrapper.classList.add('is-open');
    inst.trigger.setAttribute('aria-expanded', 'true');
    inst.trigger.setAttribute('aria-controls', listboxId);

    document.addEventListener('pointerdown', onOutsidePointer, true);
    document.addEventListener('keydown', onKeyDown, true);
    document.addEventListener('scroll', onScroll, true);
    window.addEventListener('resize', onResize);

    activeDropdown = {
      inst: inst,
      mode: mobile ? 'sheet' : 'popover',
      el: containerEl,
      onOutsidePointer: onOutsidePointer,
      onKeyDown: onKeyDown,
      onScroll: onScroll,
      onResize: onResize,
      cleanupSwipe: cleanupSwipe,
      lockOwner: lockOwner
    };
    if (mobile && window.NGIS_SCROLL_LOCK && typeof window.NGIS_SCROLL_LOCK.acquire === 'function') {
      window.NGIS_SCROLL_LOCK.acquire(lockOwner);
    }

    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        if (!activeDropdown || activeDropdown.inst !== inst) return;
        containerEl.classList.add('is-open');
        if (searchInput && !mobile) {
          try { searchInput.focus({ preventScroll: true }); } catch (e) {}
        } else if (mobile) {
          var selectedOption = listEl.querySelector('.ngis-dd-option.is-active') || listEl.querySelector('.ngis-dd-option:not(:disabled)');
          if (selectedOption && typeof selectedOption.focus === 'function') {
            try { selectedOption.focus({ preventScroll: true }); } catch (e) {}
          } else {
            try { sheet.focus({ preventScroll: true }); } catch (e) {}
          }
        }
      });
    });
  }

  /* ── Enhance Individual <select> Element ─────────────────────────────────── */
  function enhanceSelect(select) {
    if (shouldSkip(select)) return instances.get(select) || null;
    if (!select.parentNode) return null;

    var info = detectLayoutAndVariant(select);

    var wrapper = document.createElement('div');
    wrapper.className = 'ngis-dd';
    if (info.isBlock) wrapper.classList.add('is-block');
    if (info.variant !== 'default') wrapper.classList.add('ngis-dd--' + info.variant);

    if (select.style.flex) wrapper.style.flex = select.style.flex;
    if (select.style.minWidth) wrapper.style.minWidth = select.style.minWidth;
    if (select.style.maxWidth) wrapper.style.maxWidth = select.style.maxWidth;
    if (select.style.width && select.style.width !== '100%') wrapper.style.width = select.style.width;
    if (select.classList.contains('flex-1')) wrapper.style.flex = '1 1 0%';

    var trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'ngis-dd-trigger ui-select-trigger' + (info.variant === 'ghost' ? ' ui-select-trigger--ghost' : '');
    trigger.setAttribute('role', 'combobox');
    trigger.setAttribute('aria-haspopup', 'listbox');
    trigger.setAttribute('aria-expanded', 'false');

    var valueSpan = document.createElement('span');
    valueSpan.className = 'ngis-dd-value';

    var countSpan = document.createElement('span');
    countSpan.className = 'ngis-dd-count';
    countSpan.style.display = 'none';

    var chevronSpan = document.createElement('span');
    chevronSpan.className = 'ngis-dd-chevron';
    chevronSpan.setAttribute('aria-hidden', 'true');
    chevronSpan.innerHTML = CHEVRON_SVG;

    trigger.appendChild(valueSpan);
    trigger.appendChild(countSpan);
    trigger.appendChild(chevronSpan);

    select.parentNode.insertBefore(wrapper, select);
    wrapper.appendChild(select);
    wrapper.appendChild(trigger);

    select.classList.add('ngis-dd-native');
    select.dataset.ngisSelectEnhanced = '1';
    select.setAttribute('tabindex', '-1');
    select.setAttribute('aria-hidden', 'true');

    var inst = {
      select: select,
      wrapper: wrapper,
      trigger: trigger,
      valueSpan: valueSpan,
      countSpan: countSpan,
      sync: function () {
        var selOpt = select.options && select.selectedIndex >= 0 ? select.options[select.selectedIndex] : null;
        if (!selOpt && select.options && select.options.length) selOpt = select.options[0];
        var label = selOpt ? (selOpt.textContent || selOpt.label || '').replace(/\s+/g, ' ').trim() : '';
        valueSpan.textContent = label || 'Select…';
        valueSpan.classList.toggle('is-placeholder', Boolean(selOpt && selOpt.value === '' && selOpt.disabled));

        var countAttr = select.getAttribute('data-count') || '';
        if (countAttr && countAttr !== '0') {
          countSpan.textContent = countAttr;
          countSpan.style.display = 'inline';
        } else {
          countSpan.style.display = 'none';
        }

        var disabled = Boolean(select.disabled);
        trigger.disabled = disabled;
        wrapper.classList.toggle('is-disabled', disabled);
        wrapper.classList.toggle('is-hidden', isSelectHidden(select));

        var filterOn = !disabled && isFilterActive(select, info.variant, info.isBlock);
        wrapper.classList.toggle('is-filter-active', filterOn);
        trigger.classList.toggle('is-active', filterOn);

        var ariaLabel = resolveLabelText(select);
        trigger.setAttribute('aria-label', ariaLabel + (label ? ': ' + label : '') + (countAttr ? ', ' + countAttr + ' items' : ''));
      },
      destroy: function () {
        if (activeDropdown && activeDropdown.inst === inst) closeActive(false);
        if (optObserver) optObserver.disconnect();
        instances.delete(select);
        select.classList.remove('ngis-dd-native');
        delete select.dataset.ngisSelectEnhanced;
        select.removeAttribute('tabindex');
        select.removeAttribute('aria-hidden');
        if (wrapper.parentNode) {
          wrapper.parentNode.insertBefore(select, wrapper);
          wrapper.parentNode.removeChild(wrapper);
        }
      }
    };

    instances.set(select, inst);
    inst.sync();

    trigger.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      openDropdown(inst);
    });

    trigger.addEventListener('keydown', function (e) {
      if (activeDropdown && activeDropdown.inst === inst) return;
      if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        openDropdown(inst);
      }
    });

    if (select.id) {
      try {
        var lblEl = document.querySelector('label[for="' + CSS.escape(select.id) + '"]');
        if (lblEl && !lblEl.dataset.ngisSelectLabelBound) {
          lblEl.dataset.ngisSelectLabelBound = '1';
          lblEl.addEventListener('click', function (e) {
            if (!select.isConnected || select.disabled) return;
            e.preventDefault();
            trigger.focus();
            openDropdown(inst);
          });
        }
      } catch (e) {}
    }

    select.addEventListener('change', function () { inst.sync(); });
    select.addEventListener('input', function () { inst.sync(); });

    var form = select.form;
    if (form && !form.dataset.ngisSelectResetBound) {
      form.dataset.ngisSelectResetBound = '1';
      form.addEventListener('reset', function () {
        requestAnimationFrame(function () {
          var selects = form.querySelectorAll('select[data-ngis-select-enhanced="1"]');
          for (var i = 0; i < selects.length; i++) {
            var sInst = instances.get(selects[i]);
            if (sInst) sInst.sync();
          }
        });
      });
    }

    var optObserver = new MutationObserver(function () {
      inst.sync();
    });
    optObserver.observe(select, {
      childList: true,
      subtree: true,
      characterData: true,
      attributes: true,
      attributeFilter: ['disabled', 'hidden', 'class', 'style', 'selected', 'label', 'aria-label']
    });

    return inst;
  }

  function enhanceAll(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var selects = scope.querySelectorAll('select');
    for (var i = 0; i < selects.length; i++) {
      enhanceSelect(selects[i]);
    }
  }

  function scheduleScan() {
    if (scanScheduled) return;
    scanScheduled = true;
    requestAnimationFrame(function () {
      scanScheduled = false;
      enhanceAll(document);
    });
  }

  function startObserver() {
    if (!document.body || window.__NGIS_SELECT_OBSERVER_STARTED) return;
    window.__NGIS_SELECT_OBSERVER_STARTED = true;

    var bodyObs = new MutationObserver(function (mutations) {
      for (var i = 0; i < mutations.length; i++) {
        var added = mutations[i].addedNodes;
        if (!added || !added.length) continue;
        for (var j = 0; j < added.length; j++) {
          var node = added[j];
          if (node.nodeType !== 1) continue;
          if (node.tagName === 'SELECT' || (node.querySelector && node.querySelector('select'))) {
            scheduleScan();
            return;
          }
        }
      }
    });
    bodyObs.observe(document.body, { childList: true, subtree: true });
  }

  function cleanupOnNavigate() {
    closeActive(false);
  }

  window.addEventListener('popstate', cleanupOnNavigate);
  window.addEventListener('hashchange', cleanupOnNavigate);
  document.addEventListener('ngis:navigate', cleanupOnNavigate);
  document.addEventListener('ngis:page-destroy', cleanupOnNavigate);
  document.addEventListener('ngis:page-enter', function () {
    closeActive(false);
    scheduleScan();
  });

  function boot() {
    enhanceAll(document);
    startObserver();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  window.NGISSelect = {
    __v: '2.0',
    enhance: enhanceSelect,
    enhanceAll: enhanceAll,
    sync: function (select) {
      var inst = instances.get(select);
      if (inst) inst.sync();
    },
    close: function (returnFocus) {
      closeActive(Boolean(returnFocus));
    },
    isOpen: function () {
      return Boolean(activeDropdown);
    }
  };
})(window, document);
