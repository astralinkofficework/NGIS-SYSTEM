/* ==========================================================================
   NGIS Shared Search Enhancer
   Guarantees a unified, accessible layout, single visual boundary, and working
   clear action for all search inputs across NGIS-SYSTEM.
   Does NOT alter page-level search filtering logic, pagination, or query params.
   ========================================================================== */
(function (window, document) {
  'use strict';

  var READY = 'ngisSearchReady';
  var WRAPPER_SELECTOR = '.ngis-search, .ngis-nav-search-wrap, .htb-search-wrap, .search, .sb-search-box, ' +
    '.sb-search-wrap, .hpd-search-input-wrap, .ann-search-input-wrap, ' +
    '.dir-search-wrap, .dir-search-input-wrap, .smx-search, .search-input-with-icon, ' +
    '.tp-search-box, .tp-search-wrap, .search-container, .oak-filter-search-wrap';

  var CLEAR_SELECTOR = '.ngis-search-clear, [aria-label*="Clear"], [aria-label*="clear"], ' +
    '[title*="Clear"], [title*="clear"], #clearSearch, #clearDeptSearch, #clearSearchBtn, ' +
    '#lfClearSearchBtn, #campusSearchClear, #searchClearBtn, #mobileClearSearchBtn';

  var CONFLICTING_CLASSES = [
    'bg-white', 'bg-slate-50', 'bg-slate-100', 'bg-slate-800', 'bg-transparent',
    'border', 'border-slate-200', 'border-[#E1E9E3]', 'border-slate-300',
    'rounded-sm', 'rounded-md', 'rounded-lg', 'rounded-xl', 'rounded-2xl', 'rounded-full',
    'shadow-xs', 'shadow-2xs', 'shadow-sm', 'shadow-md', 'shadow-none',
    'min-h-[40px]', 'min-h-[38px]', 'min-h-[36px]', 'h-8', 'h-9', 'h-10', 'h-11', 'h-12',
    'pl-7', 'pl-8', 'pl-9', 'pl-10', 'pl-11', 'pl-12',
    'pr-2', 'pr-3', 'pr-4', 'pr-8', 'pr-9', 'pr-10', 'pr-11', 'pr-12',
    'py-1', 'py-1.5', 'py-2', 'py-2.5', 'py-3',
    'focus:ring-1', 'focus:ring-2', 'focus:ring-[#176B45]', 'focus:ring-[#0F5132]',
    'focus:border-[#176B45]', 'focus:border-[#0F5132]', 'focus:outline-none'
  ];

  var TRANSFER_WIDTH_CLASSES = [
    'w-full', 'sm:w-56', 'w-56', 'w-64', 'w-72', 'w-80', 'max-w-xs',
    'max-w-sm', 'max-w-md', 'max-w-lg', 'max-w-xl', 'max-w-2xl', 'flex-1'
  ];

  function classNameOf(node) {
    if (!node) return '';
    if (node.className && typeof node.className === 'object' && 'baseVal' in node.className) {
      return String(node.className.baseVal || '');
    }
    return String(node.className || '');
  }

  function isIcon(node) {
    if (!node || node.nodeType !== 1) return false;
    if (/^(INPUT|BUTTON|TEXTAREA|SELECT|LABEL|KBD)$/.test(node.tagName)) return false;
    if (node.hasAttribute && node.hasAttribute('data-ngis-search')) return false;

    var cls = classNameOf(node);
    var text = String(node.textContent || '').trim();
    if (node.hasAttribute('data-ngis-icon') && node.getAttribute('data-ngis-icon') !== 'search') return false;
    if (/ngis-search-(?:dropdown|results|content|empty|loading|footer|categories)/i.test(cls)) return false;
    if (node.getAttribute('data-ngis-icon') === 'search') return true;
    if (node.tagName.toUpperCase() === 'SVG') return true;
    // Only glyphs and their alignment wrappers count. Result panels also have
    // "search" in their class name and must never be removed as duplicate icons.
    if (/(?:^|\s)(?:(?:ngis(?:-nav|-mobile)?|htb|sb|tp|smx)-)?search-icon(?:\s|$)/i.test(cls)) return true;
    if (/^(I|SPAN)$/.test(node.tagName.toUpperCase()) &&
        (/magnifying|ph-search/i.test(cls) || text === 'search')) return true;
    if (node.querySelector('input, button, a, select, textarea, [role="listbox"], [role="dialog"]')) return false;

    var glyph = node.querySelector ? node.querySelector('i, svg, span') : null;
    if (!glyph) return false;
    var glyphCls = classNameOf(glyph);
    if (glyph.getAttribute('data-ngis-icon') === 'search' || /search-icon|magnifying/i.test(glyphCls)) return true;
    return !text && /^(I|SVG|SPAN)$/.test(glyph.tagName);
  }

  function syncValue(input) {
    var wrapper = input && input.closest('.ngis-search');
    if (wrapper) wrapper.classList.toggle('has-value', Boolean(String(input.value || '').length));
  }

  function findIcon(wrapper) {
    var direct = Array.prototype.slice.call(wrapper.children).filter(isIcon);
    return direct[0] || wrapper.querySelector('.ngis-search-icon');
  }

  function findKbd(wrapper) {
    return Array.prototype.slice.call(wrapper.children).filter(function (node) {
      return node && node.tagName === 'KBD';
    })[0] || null;
  }

  function makeIcon() {
    var icon = document.createElement('span');
    icon.className = 'ngis-search-icon';
    icon.setAttribute('data-ngis-icon', 'search');
    icon.setAttribute('aria-hidden', 'true');
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      icon.innerHTML = window.NGIS.icon('search', 18);
    } else {
      icon.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>';
    }
    return icon;
  }

  function makeClear(input) {
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'ngis-search-clear';
    button.setAttribute('aria-label', 'Clear search');
    button.title = 'Clear search';
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      button.innerHTML = window.NGIS.icon('close', 16);
    } else {
      button.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
    }
    button.addEventListener('click', function (e) {
      e.preventDefault();
      input.value = '';
      input.focus();
      input.dispatchEvent(new Event('input', { bubbles: true }));
      input.dispatchEvent(new Event('change', { bubbles: true }));
    });
    return button;
  }

  function enhance(input) {
    if (!input || input.type === 'hidden') return;
    if (input.dataset[READY]) { syncValue(input); return; }
    // Existing controls may own their event handlers. They still inherit the
    // shared geometry; skip prevents injecting icons or clear-button listeners.
    var managedByPage = input.getAttribute('data-ngis-search-skip') === 'true';

    // Do not touch searchable dropdown menus or select-menus
    if (input.classList.contains('select-search') ||
        input.classList.contains('ngis-combobox-search-input') ||
        (input.closest && (input.closest('.select-menu') || input.closest('.ngis-combobox')))) {
      input.dataset[READY] = 'true';
      return;
    }

    var parent = input.parentElement;
    if (!parent) {
      /* Mark as done even when skipped: leaving it un-marked would make
         needsWork() report work forever, re-triggering the MutationObserver
         scan on every mutation (perpetual main-thread churn). */
      input.dataset[READY] = 'true';
      return;
    }

    var wrapper;
    var parentIsSearchShell = parent.matches(WRAPPER_SELECTOR) &&
      parent.querySelectorAll('input').length === 1 && !parent.querySelector('select, textarea');
    var parentHasIcon = Array.prototype.slice.call(parent.children).some(isIcon);
    var compactSearchShell = parentHasIcon && parent.children.length <= 5 &&
      parent.querySelectorAll('input').length === 1 && !parent.querySelector('select, textarea');

    if (managedByPage && !parentIsSearchShell && !compactSearchShell) {
      input.dataset[READY] = 'true';
      return;
    }

    if (parentIsSearchShell || compactSearchShell) {
      wrapper = parent;
    } else {
      wrapper = document.createElement('div');
      wrapper.className = 'ngis-search';
      parent.insertBefore(wrapper, input);
      wrapper.appendChild(input);

      // Transfer inline width constraints so toolbars maintain exact sizing
      if (input.style.width) {
        wrapper.style.width = input.style.width;
        input.style.width = '100%';
      }
      if (input.style.maxWidth) {
        wrapper.style.maxWidth = input.style.maxWidth;
        input.style.maxWidth = '100%';
      }
      if (input.style.minWidth) {
        wrapper.style.minWidth = input.style.minWidth;
        input.style.minWidth = '0';
      }

      // Transfer layout utility classes to the wrapper
      TRANSFER_WIDTH_CLASSES.forEach(function (cls) {
        if (input.classList.contains(cls)) {
          wrapper.classList.add(cls);
          input.classList.remove(cls);
        }
      });
    }

    wrapper.classList.add('ngis-search');
    // Keep authored IDs, data attributes and handlers; remove duplicate search
    // glyphs only, without touching dropdown contents or clear buttons.
    var icons = Array.prototype.slice.call(wrapper.children).filter(isIcon);
    icons.slice(1).forEach(function (node) { node.remove(); });

    if (wrapper.classList.contains('htb-search-wrap') ||
        wrapper.classList.contains('search') ||
        wrapper.classList.contains('hpd-search-input-wrap')) {
      wrapper.classList.add('ngis-search--hero');
    }
    if (wrapper.classList.contains('sb-search-box') ||
        wrapper.classList.contains('sb-search-wrap')) {
      wrapper.classList.add('ngis-search--compact');
    }

    // Strip duplicate or conflicting inline Tailwind classes from input
    CONFLICTING_CLASSES.forEach(function (cls) {
      input.classList.remove(cls);
    });

    input.classList.add('ngis-search-input');
    input.setAttribute('data-ngis-search', 'true');

    if (managedByPage) {
      if (icons[0]) icons[0].classList.add('ngis-search-icon');
      input.addEventListener('input', sync);
      input.addEventListener('change', sync);
      sync();
      input.dataset[READY] = 'true';
      return;
    }

    if (!input.getAttribute('aria-label') && !(input.labels && input.labels.length)) {
      input.setAttribute('aria-label', String(input.placeholder || 'Search').trim());
    }

    var icon = findIcon(wrapper);
    if (!icon) {
      wrapper.insertBefore(makeIcon(), input);
    } else {
      icon.classList.add('ngis-search-icon');
      icon.setAttribute('aria-hidden', 'true');
    }

    // Ensure icon engine hydrates if present
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(wrapper);
    }

    /* Wire or adopt clear button */
    var existingClear = null;
    try {
      existingClear = Array.prototype.slice.call(wrapper.children).find(function (node) {
        return node.matches(CLEAR_SELECTOR);
      }) || null;
    } catch (_) {}

    if (existingClear) {
      existingClear.classList.add('ngis-search-clear');
      existingClear.classList.remove('hidden'); // Let .has-value manage visibility
      existingClear.addEventListener('click', function () {
        input.value = '';
        input.focus();
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        sync();
      });
    } else {
      var kbd = findKbd(wrapper);
      wrapper.insertBefore(makeClear(input), kbd);
    }

    function sync() {
      syncValue(input);
    }

    input.addEventListener('input', sync);
    input.addEventListener('change', sync);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' || e.keyCode === 27) {
        if (input.value) {
          e.preventDefault();
          input.value = '';
          input.dispatchEvent(new Event('input', { bubbles: true }));
          input.dispatchEvent(new Event('change', { bubbles: true }));
          sync();
        }
      }
    });
    sync();

    input.dataset[READY] = 'true';
  }

  function candidates() {
    var sel = 'input[type="search"],' +
      'input[placeholder*="Search"], input[placeholder*="search"],' +
      'input[id*="search"], input[id*="Search"],' +
      'input[class*="search"], .search input, .ngis-search input';
    try {
      return document.querySelectorAll(sel);
    } catch (_) {
      return document.getElementsByTagName('input');
    }
  }

  function needsWork() {
    var list = candidates();
    for (var i = 0; i < list.length; i += 1) {
      if (!list[i].dataset[READY] && list[i].type !== 'hidden') return true;
    }
    return false;
  }

  var scheduled = false;
  function schedule() {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(function () {
      scheduled = false;
      if (needsWork()) init();
    });
  }

  function init() {
    Array.prototype.forEach.call(candidates(), function (input) {
      try {
        enhance(input);
      } catch (_) {
        /* Never let one broken input keep needsWork() true forever. */
        try { input.dataset[READY] = 'true'; } catch (_e) {}
      }
    });
  }

  window.NGISSearch = {
    refresh: function () { init(); },
    sync: syncValue,
    setLoading: function (input, loading) {
      if (!input) return;
      var wrapper = input.closest('.ngis-search') || input.parentElement;
      if (wrapper) wrapper.classList.toggle('is-loading', Boolean(loading));
    },
    clear: function (input) {
      if (!input) return;
      input.value = '';
      input.dispatchEvent(new Event('input', { bubbles: true }));
      input.dispatchEvent(new Event('change', { bubbles: true }));
    }
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      init();
      if (window.MutationObserver) {
        var observer = new MutationObserver(schedule);
        observer.observe(document.body, { childList: true, subtree: true });
      }
    });
  } else {
    init();
    if (window.MutationObserver) {
      var observer = new MutationObserver(schedule);
      observer.observe(document.body, { childList: true, subtree: true });
    }
  }
})(window, document);
