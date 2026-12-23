/* ==========================================================================
 * NGIS Centralized Main Class & Other Classes Display Component (v3.0)
 *
 * Academic Hierarchy Invariant:
 *   - Main Class is always primary; Additional Classes are always secondary.
 *   - Never promote an Additional Class into the Main Class slot.
 *   - Department-specific pages retain exact department enrollment via contextHtml().
 *
 * Context-Aware Responsive Presentation:
 *   - Desktop Table (>= 768px)  : Anchored body-mounted floating popover
 *                                 (never expands table rows, never clipped by overflow,
 *                                 auto-flips above trigger when near bottom viewport edge)
 *   - Profile / Popup / Summary : Smooth inline expandable Additional Classes section
 *   - Mobile Short List (1–3)   : Smooth inline expandable section with 44px touch target
 *   - Mobile Long List (4+)     : Shared native-style bottom sheet (window.NGIS_SHEET)
 *   - Class Selection Menus     : Shared selectable menu (openClassSelector) with checkmark
 * ========================================================================== */
(function (w, d) {
  'use strict';
  if (w.NGISStudentClasses && w.NGISStudentClasses.version === '3.0') return;

  var MISSING_LABEL = 'Main class not assigned';
  var UNAVAILABLE_LABEL = 'Class information unavailable';
  var DESKTOP_BP = 768;
  var MOBILE_SHEET_THRESHOLD = 4;

  var busy = false;
  var scheduled = false;
  var summaries = new Map();
  var uidSeq = 0;
  var activePopover = null;

  /* Centralized frontend-only DEMO self-student enrollment fallback */
  var DEMO_SELF_STUDENT = {
    id: 'self',
    studentKey: 'self',
    mainClassAcademicYearId: 'ay-2026-27',
    mainClassVersion: 1,
    canChangeMainClass: false,
    mainClass: {
      classId: 'cls-khm-10a',
      className: 'Grade 10A',
      department: 'Khmer Studies Department',
      label: 'Khmer Studies Department — Grade 10A'
    },
    mainClassLabel: 'Khmer Studies Department — Grade 10A',
    additionalClasses: [
      {
        classId: 'cls-10a',
        className: 'Grade 10A',
        department: 'English Department',
        label: 'English Department — Grade 10A'
      },
      {
        classId: 'cls-chn-10a',
        className: 'Grade 10A',
        department: 'Chinese Language Department',
        label: 'Chinese Language Department — Grade 10A'
      }
    ],
    classAssignments: [
      { classId: 'cls-khm-10a', className: 'Grade 10A', department: 'Khmer Studies Department', label: 'Khmer Studies Department — Grade 10A' },
      { classId: 'cls-10a', className: 'Grade 10A', department: 'English Department', label: 'English Department — Grade 10A' },
      { classId: 'cls-chn-10a', className: 'Grade 10A', department: 'Chinese Language Department', label: 'Chinese Language Department — Grade 10A' }
    ]
  };

  var CHEVRON_SVG =
    '<svg class="ngis-oc-chevron" viewBox="0 0 24 24" width="16" height="16" ' +
    'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" ' +
    'stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="6 9 12 15 18 9"></polyline></svg>';

  var ACADEMIC_ICON_SVG =
    '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" ' +
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M22 10v6M2 10l10-5 10 5-10 5z"></path>' +
    '<path d="M6 12v5c3 3 9 3 12 0v-5"></path></svg>';

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function nextId(prefix) {
    uidSeq += 1;
    return (prefix || 'ngis-oc') + '-' + uidSeq;
  }

  function reducedMotion() {
    return Boolean(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function headers() {
    var token = (w.NGISAuth && w.NGISAuth.getToken)
      ? w.NGISAuth.getToken()
      : w.localStorage.getItem('ngis_token');
    return { Authorization: 'Bearer ' + (token || ''), 'Content-Type': 'application/json' };
  }

  /**
   * Parse an enrollment object or formatted label ("Department — Grade 11B")
   * into structured { className, department, label, classId }.
   */
  function parseEnrollment(item) {
    if (!item) return null;
    if (typeof item === 'string') {
      var raw = item.trim();
      if (!raw || raw === MISSING_LABEL) return null;
      var parts = raw.split(/\s+[—–]\s+|\s+-\s+/);
      if (parts.length >= 2) {
        var right = parts[parts.length - 1].trim();
        var left = parts.slice(0, -1).join(' — ').trim();
        return { className: right, department: left, label: raw, classId: '' };
      }
      return { className: raw, department: '', label: raw, classId: '' };
    }
    var className = String(item.className || item.gradeClass || item.name || '').trim();
    var department = String(item.department || item.departmentName || '').trim();
    var rawLabel = String(item.label || '').trim();
    if ((!className || !department) && rawLabel) {
      var parsed = parseEnrollment(rawLabel);
      if (parsed) {
        if (!className) className = parsed.className;
        if (!department) department = parsed.department;
      }
    }
    if (!className && !department && !rawLabel) return null;
    var composed = rawLabel || (department && className ? (department + ' — ' + className) : (className || department));
    return {
      classId: item.classId || item.id || '',
      className: className || composed,
      department: department,
      label: composed
    };
  }

  function latestRecord(student) {
    if (!student) return null;
    var key = String(student.id || student.person_id || student.studentKey || '');
    var current = key ? summaries.get(key) : null;
    if (
      current &&
      (!student.mainClassAcademicYearId ||
        (current.mainClassAcademicYearId === student.mainClassAcademicYearId &&
          Number(current.mainClassVersion) >= Number(student.mainClassVersion || 0)))
    ) {
      return current;
    }
    return student;
  }

  function label(student) {
    var rec = latestRecord(student);
    return (rec && rec.mainClassLabel) || MISSING_LABEL;
  }

  function compactLabel(student) {
    var rec = latestRecord(student);
    var main = resolveMain(rec);
    if (main.missing) return MISSING_LABEL;
    return main.department ? (main.className + ' · ' + main.department) : main.className;
  }

  function resolveMain(student) {
    var rec = latestRecord(student);
    if (!rec) return { missing: true, className: MISSING_LABEL, department: '', label: MISSING_LABEL };
    var mainObj = rec.mainClass ? parseEnrollment(rec.mainClass) : null;
    if (!mainObj && rec.mainClassLabel && rec.mainClassLabel !== MISSING_LABEL) {
      mainObj = parseEnrollment(rec.mainClassLabel);
    }
    if (!mainObj) {
      return { missing: true, className: MISSING_LABEL, department: '', label: MISSING_LABEL };
    }
    return {
      missing: false,
      classId: mainObj.classId,
      className: mainObj.className,
      department: mainObj.department,
      label: mainObj.label
    };
  }

  function resolveOthers(student) {
    var rec = latestRecord(student);
    var raw = (rec && Array.isArray(rec.additionalClasses)) ? rec.additionalClasses : [];
    var out = [];
    for (var i = 0; i < raw.length; i++) {
      var parsed = parseEnrollment(raw[i]);
      if (parsed) out.push(parsed);
    }
    return out;
  }

  function contextEnrollment(student, classId) {
    var found = ((student && student.classAssignments) || []).filter(function (a) {
      return a.classId === classId;
    });
    return found.length === 1 ? parseEnrollment(found[0]) : null;
  }

  function contextLabel(student, classId) {
    var found = contextEnrollment(student, classId);
    return found ? found.label : 'Class enrollment unavailable';
  }

  /**
   * Render a department-specific single class enrollment (no Main Class prefix,
   * no Other Classes disclosure) using the exact same structured hierarchy.
   */
  function contextHtml(student, classId, opts) {
    var variant = (opts && opts.variant) || 'table';
    var found = contextEnrollment(student, classId);
    if (!found) {
      return '<div class="ngis-student-classes ngis-sc--' + esc(variant) + ' ngis-sc--context">' +
        '<div class="ngis-main-class-label"><span class="ngis-sc-missing">Class enrollment unavailable</span></div>' +
        '</div>';
    }
    return (
      '<div class="ngis-student-classes ngis-sc--' + esc(variant) + ' ngis-sc--context">' +
        '<div class="ngis-main-class-label">' +
          '<span class="ngis-sc-grade">' + esc(found.className) + '</span>' +
          (found.department ? '<span class="ngis-sc-dept">' + esc(found.department) + '</span>' : '') +
        '</div>' +
      '</div>'
    );
  }

  function normalizeOptions(editableOrOpts) {
    if (editableOrOpts && typeof editableOrOpts === 'object') {
      return {
        variant: editableOrOpts.variant || 'table',
        editable: Boolean(editableOrOpts.editable),
        live: editableOrOpts.live !== false,
        showMainLabel: editableOrOpts.showMainLabel,
        ocMode: editableOrOpts.ocMode || '',
        mobileMode: editableOrOpts.mobileMode || ''
      };
    }
    return {
      variant: 'table',
      editable: Boolean(editableOrOpts),
      live: true,
      showMainLabel: undefined,
      ocMode: '',
      mobileMode: ''
    };
  }

  function renderMainBlock(main, opts) {
    var showEyebrow = opts.showMainLabel !== undefined
      ? Boolean(opts.showMainLabel)
      : (opts.variant === 'popup' || opts.variant === 'profile');

    var eyebrow = showEyebrow
      ? '<span class="ngis-sc-eyebrow">Main Class</span>'
      : '';

    if (main.missing) {
      return (
        '<div class="ngis-main-class-label is-missing">' +
          eyebrow +
          '<span class="ngis-sc-missing">' + esc(MISSING_LABEL) + '</span>' +
        '</div>'
      );
    }

    return (
      '<div class="ngis-main-class-label">' +
        eyebrow +
        '<span class="ngis-sc-grade">' + esc(main.className) + '</span>' +
        (main.department ? '<span class="ngis-sc-dept">' + esc(main.department) + '</span>' : '') +
      '</div>'
    );
  }

  function renderClassListItems(others) {
    return others.map(function (item) {
      return (
        '<li class="ngis-oc-item">' +
          '<span class="ngis-oc-item-icon" aria-hidden="true">' + ACADEMIC_ICON_SVG + '</span>' +
          '<div class="ngis-oc-item-body">' +
            (item.department ? '<span class="ngis-oc-dept">' + esc(item.department) + '</span>' : '') +
            '<span class="ngis-oc-grade">' + esc(item.className) + '</span>' +
          '</div>' +
        '</li>'
      );
    }).join('');
  }

  function renderOtherClasses(others, expanded, opts, main) {
    if (!others || !others.length) return '';
    var panelId = nextId('ngis-oc-panel');
    var isOpen = Boolean(expanded);
    var variant = (opts && opts.variant) || 'table';
    var presentation = (opts && opts.ocMode) || (variant === 'table' ? 'popover' : 'inline');
    var mobileMode = (opts && opts.mobileMode) || (others.length >= MOBILE_SHEET_THRESHOLD ? 'sheet' : 'inline');
    var payload = esc(JSON.stringify(others.map(function (o) {
      return { className: o.className, department: o.department };
    })));
    var mainSummary = main && !main.missing
      ? esc(main.department ? (main.department + ' — ' + main.className) : main.className)
      : '';

    return (
      '<div class="ngis-other-classes" data-expanded="' + (isOpen ? 'true' : 'false') + '"' +
      ' data-oc-presentation="' + esc(presentation) + '"' +
      ' data-oc-mobile="' + esc(mobileMode) + '"' +
      ' data-oc-count="' + others.length + '"' +
      ' data-oc-items="' + payload + '"' +
      (mainSummary ? ' data-oc-main="' + mainSummary + '"' : '') + '>' +
        '<button type="button" class="ngis-oc-toggle"' +
        ' aria-expanded="' + (isOpen ? 'true' : 'false') + '"' +
        ' aria-controls="' + esc(panelId) + '"' +
        ' aria-label="Other Classes (' + others.length + ')">' +
          '<span class="ngis-oc-toggle-text">Other Classes</span>' +
          '<span class="ngis-oc-count-wrap"><span class="ngis-oc-count">' + others.length + '</span></span>' +
          CHEVRON_SVG +
        '</button>' +
        '<div class="ngis-oc-collapse" id="' + esc(panelId) + '" role="region" aria-label="Other Classes" aria-hidden="' + (isOpen ? 'false' : 'true') + '"' + (isOpen ? '' : ' inert') + '>' +
          '<div class="ngis-oc-collapse-inner">' +
            '<ul class="ngis-oc-list" role="list">' + renderClassListItems(others) + '</ul>' +
          '</div>' +
        '</div>' +
      '</div>'
    );
  }

  function renderMainEditor(student, open) {
    var assignments = (student && student.classAssignments) || [];
    var panelId = nextId('ngis-mce-panel');
    var isOpen = Boolean(open);
    var optionsHtml = assignments.map(function (a) {
      var parsed = parseEnrollment(a);
      var optText = parsed ? (parsed.department ? (parsed.className + ' — ' + parsed.department) : parsed.className) : (a.label || '');
      var selected = student.mainClass && student.mainClass.classId === a.classId ? ' selected' : '';
      return '<option value="' + esc(a.classId) + '"' + selected + '>' + esc(optText) + '</option>';
    }).join('');

    return (
      '<div class="ngis-main-class-editor" data-expanded="' + (isOpen ? 'true' : 'false') + '">' +
        '<button type="button" class="ngis-oc-toggle ngis-mce-toggle" aria-expanded="' + (isOpen ? 'true' : 'false') + '" aria-controls="' + esc(panelId) + '">' +
          '<span class="ngis-oc-toggle-text">Change Main Class</span>' +
          CHEVRON_SVG +
        '</button>' +
        '<div class="ngis-oc-collapse" id="' + esc(panelId) + '" aria-hidden="' + (isOpen ? 'false' : 'true') + '"' + (isOpen ? '' : ' inert') + '>' +
          '<div class="ngis-oc-collapse-inner">' +
            '<form>' +
              (!assignments.length
                ? '<p class="ngis-mce-empty">No active class enrollments for the current academic year. Add an enrollment before assigning a Main Class.</p>'
                : '') +
              '<label>Main Class<select name="classId"><option value="">' + esc(MISSING_LABEL) + '</option>' + optionsHtml + '</select></label>' +
              '<label>Change reason<textarea name="reason" required maxlength="1000" rows="2"></textarea></label>' +
              '<p role="status" aria-live="polite"></p>' +
              '<button type="submit" class="btn-primary">Save Main Class</button>' +
            '</form>' +
          '</div>' +
        '</div>' +
      '</div>'
    );
  }

  function content(student, editableOrOpts, state) {
    var opts = normalizeOptions(editableOrOpts);
    var rec = latestRecord(student) || {};
    var main = resolveMain(rec);
    var others = resolveOthers(rec);
    var out = renderMainBlock(main, opts);
    out += renderOtherClasses(others, state && state.otherExpanded, opts, main);
    if (opts.editable && rec.canChangeMainClass) {
      out += renderMainEditor(rec, state && state.editorExpanded);
    }
    return out;
  }

  function html(student, editableOrOpts) {
    var opts = normalizeOptions(editableOrOpts);
    var rec = student || {};
    var variantClass = 'ngis-sc--' + esc(opts.variant);
    var attrs = ' class="ngis-student-classes ' + variantClass + '"';
    attrs += ' data-main-variant="' + esc(opts.variant) + '"';
    if (opts.showMainLabel !== undefined) {
      attrs += ' data-main-show-label="' + (opts.showMainLabel ? 'true' : 'false') + '"';
    }
    if (opts.live) {
      attrs += ' data-ngis-student-classes="' + esc(rec.id || rec.person_id || '') + '"';
      attrs += ' data-main-version="' + esc(rec.mainClassVersion || 0) + '"';
      attrs += ' data-main-year="' + esc(rec.mainClassAcademicYearId || '') + '"';
    }
    if (opts.editable) attrs += ' data-main-edit';
    return '<div' + attrs + '>' + content(rec, opts) + '</div>';
  }

  function loadingHtml(variant) {
    return (
      '<div class="ngis-student-classes ngis-sc--' + esc(variant || 'table') + ' ngis-sc--loading" role="status" aria-label="Loading class information">' +
        '<span class="ngis-sc-skel ngis-sc-skel--grade"></span>' +
        '<span class="ngis-sc-skel ngis-sc-skel--dept"></span>' +
      '</div>'
    );
  }

  function unavailableHtml(message) {
    return (
      '<div class="ngis-student-classes ngis-sc--unavailable">' +
        '<span class="ngis-sc-missing">' + esc(message || UNAVAILABLE_LABEL) + '</span>' +
      '</div>'
    );
  }

  /* ══════════════════════════════════════════════════════════════════════════
     Desktop Anchored Floating Popover & Mobile Bottom Sheet Engine
     ══════════════════════════════════════════════════════════════════════════ */
  function readOthersFromWrap(wrap) {
    if (!wrap) return [];
    var raw = wrap.getAttribute('data-oc-items');
    if (raw) {
      try {
        var parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) return parsed;
      } catch (_) {}
    }
    var rows = wrap.querySelectorAll('.ngis-oc-item');
    var out = [];
    for (var i = 0; i < rows.length; i++) {
      out.push({
        className: (rows[i].querySelector('.ngis-oc-grade') || {}).textContent || '',
        department: (rows[i].querySelector('.ngis-oc-dept') || {}).textContent || ''
      });
    }
    return out;
  }

  function resolveEffectiveMode(wrap) {
    if (!wrap || wrap.classList.contains('ngis-main-class-editor')) return 'inline';
    var isDesktop = w.innerWidth >= DESKTOP_BP;
    var count = Number(wrap.getAttribute('data-oc-count') || 0);
    var desktopPref = wrap.getAttribute('data-oc-presentation') || 'inline';
    var mobilePref = wrap.getAttribute('data-oc-mobile') || (count >= MOBILE_SHEET_THRESHOLD ? 'sheet' : 'inline');
    if (isDesktop) {
      return desktopPref === 'popover' ? 'popover' : 'inline';
    }
    if (mobilePref === 'popover') {
      return 'popover';
    }
    if (mobilePref === 'sheet' && w.NGIS_SHEET && typeof w.NGIS_SHEET.open === 'function') {
      return 'sheet';
    }
    return 'inline';
  }

  function closePopover(returnFocus) {
    if (!activePopover) return false;
    var cur = activePopover;
    activePopover = null;

    d.removeEventListener('click', cur.onDocClick, true);
    d.removeEventListener('keydown', cur.onKeyDown, true);
    d.removeEventListener('scroll', cur.onScroll, true);
    w.removeEventListener('resize', cur.onResize);

    if (cur.wrap) cur.wrap.setAttribute('data-expanded', 'false');
    if (cur.trigger) {
      cur.trigger.setAttribute('aria-expanded', 'false');
      if (cur.origControls) cur.trigger.setAttribute('aria-controls', cur.origControls);
    }

    cur.el.classList.remove('is-open');
    var delay = reducedMotion() ? 0 : 175;
    w.setTimeout(function () {
      if (cur.el.parentNode) cur.el.parentNode.removeChild(cur.el);
    }, delay);

    if (returnFocus && cur.trigger && typeof cur.trigger.focus === 'function') {
      try { cur.trigger.focus({ preventScroll: true }); } catch (_) {}
    }
    return true;
  }

  function openPopover(trigger, wrap) {
    if (activePopover && activePopover.trigger === trigger) {
      closePopover(true);
      return false;
    }
    closePopover(false);
    if (w.NGIS_MENU && typeof w.NGIS_MENU.close === 'function') {
      w.NGIS_MENU.close(false);
    }
    if (w.NGISSelect && typeof w.NGISSelect.close === 'function') {
      w.NGISSelect.close(false);
    }

    var others = readOthersFromWrap(wrap);
    if (!others.length) return false;

    var popId = nextId('ngis-oc-popover');
    var origControls = trigger.getAttribute('aria-controls') || '';

    var pop = d.createElement('div');
    pop.id = popId;
    pop.className = 'ngis-oc-popover';
    pop.setAttribute('role', 'dialog');
    pop.setAttribute('aria-modal', 'false');
    pop.setAttribute('aria-label', 'Other Classes (' + others.length + ')');
    pop.innerHTML =
      '<div class="ngis-oc-popover-head">' +
        '<span class="ngis-oc-popover-title">Other Classes</span>' +
        '<span class="ngis-oc-popover-count">' + others.length + '</span>' +
      '</div>' +
      '<div class="ngis-oc-popover-body">' +
        '<ul class="ngis-oc-list" role="list">' + renderClassListItems(others) + '</ul>' +
      '</div>';

    d.body.appendChild(pop);

    function positionPopover() {
      if (!trigger.isConnected) { closePopover(false); return; }
      var allowMobilePopover = wrap && wrap.getAttribute('data-oc-mobile') === 'popover';
      if (w.innerWidth < DESKTOP_BP && !allowMobilePopover) { closePopover(false); return; }

      var rect = trigger.getBoundingClientRect();
      var vw = w.innerWidth;
      var vh = w.innerHeight;
      var pad = 12;
      var gap = 6;

      // Close cleanly if trigger has scrolled completely out of the visible viewport
      if (rect.bottom < 0 || rect.top > vh || rect.right < 0 || rect.left > vw) {
        closePopover(false);
        return;
      }

      var maxW = Math.max(200, Math.min(300, vw - pad * 2));
      pop.style.width = Math.max(220, Math.min(284, maxW)) + 'px';

      var spaceBelow = vh - rect.bottom - gap - pad;
      var spaceAbove = rect.top - gap - pad;

      // Measure natural height after width is set
      pop.style.maxHeight = '320px';
      var naturalH = Math.min(320, pop.scrollHeight || 160);

      var placeAbove = spaceBelow < naturalH && spaceAbove > spaceBelow;
      var availH = Math.max(110, Math.min(320, placeAbove ? spaceAbove : spaceBelow));
      pop.style.maxHeight = availH + 'px';

      var renderedH = Math.min(availH, pop.offsetHeight || naturalH);
      var pW = pop.offsetWidth || 284;

      var left = rect.left;
      if (left + pW > vw - pad) left = vw - pW - pad;
      if (left < pad) left = pad;

      var top = placeAbove
        ? Math.max(pad, rect.top - renderedH - gap)
        : Math.min(vh - renderedH - pad, rect.bottom + gap);

      pop.classList.toggle('is-above', placeAbove);
      pop.style.left = Math.round(left) + 'px';
      pop.style.top = Math.round(top) + 'px';
    }

    positionPopover();

    var onDocClick = function (e) {
      if (!pop.contains(e.target) && !trigger.contains(e.target)) {
        closePopover(false);
      }
    };
    var onKeyDown = function (e) {
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        closePopover(true);
      }
    };
    var onScroll = function (e) {
      // Allow scrolling inside the popover body itself without closing/repositioning
      if (e && e.target && pop.contains(e.target)) return;
      positionPopover();
    };
    var onResize = function () {
      positionPopover();
    };

    wrap.setAttribute('data-expanded', 'true');
    trigger.setAttribute('aria-expanded', 'true');
    trigger.setAttribute('aria-controls', popId);

    d.addEventListener('click', onDocClick, true);
    d.addEventListener('keydown', onKeyDown, true);
    d.addEventListener('scroll', onScroll, true);
    w.addEventListener('resize', onResize);

    activePopover = {
      el: pop,
      trigger: trigger,
      wrap: wrap,
      origControls: origControls,
      onDocClick: onDocClick,
      onKeyDown: onKeyDown,
      onScroll: onScroll,
      onResize: onResize
    };

    w.requestAnimationFrame(function () {
      if (activePopover && activePopover.el === pop) {
        pop.classList.add('is-open');
      }
    });
    return true;
  }

  function openMobileSheet(trigger, wrap) {
    if (!w.NGIS_SHEET || typeof w.NGIS_SHEET.open !== 'function') return false;
    var others = readOthersFromWrap(wrap);
    if (!others.length) return false;
    var mainSummary = wrap.getAttribute('data-oc-main') || '';

    wrap.setAttribute('data-expanded', 'true');
    trigger.setAttribute('aria-expanded', 'true');

    var sheetHtml =
      '<div class="ngis-oc-sheet-wrap">' +
        (mainSummary ? '<div class="ngis-oc-sheet-meta">Main Class: ' + esc(mainSummary) + '</div>' : '') +
        '<ul class="ngis-oc-list" role="list">' + renderClassListItems(others) + '</ul>' +
      '</div>';

    w.NGIS_SHEET.open({
      title: 'Other Classes',
      className: 'ngis-oc-sheet-panel',
      content: sheetHtml,
      onClose: function () {
        wrap.setAttribute('data-expanded', 'false');
        trigger.setAttribute('aria-expanded', 'false');
      }
    });
    return true;
  }

  function setDisclosureExpanded(wrap, expanded) {
    if (!wrap) return;
    var isOpen = Boolean(expanded);
    wrap.setAttribute('data-expanded', isOpen ? 'true' : 'false');
    var btn = wrap.querySelector(':scope > .ngis-oc-toggle');
    var panel = wrap.querySelector(':scope > .ngis-oc-collapse');
    if (btn) btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    if (panel) {
      panel.setAttribute('aria-hidden', isOpen ? 'false' : 'true');
      if (isOpen) panel.removeAttribute('inert');
      else panel.setAttribute('inert', '');
    }
  }

  function toggleDisclosure(triggerOrWrap, forceState) {
    if (!triggerOrWrap) return false;
    var wrap = triggerOrWrap.classList && (triggerOrWrap.classList.contains('ngis-other-classes') || triggerOrWrap.classList.contains('ngis-main-class-editor'))
      ? triggerOrWrap
      : triggerOrWrap.closest('.ngis-other-classes, .ngis-main-class-editor');
    if (!wrap) return false;
    var btn = wrap.querySelector(':scope > .ngis-oc-toggle');

    var mode = resolveEffectiveMode(wrap);
    if (mode === 'popover' && btn) {
      if (forceState === false) return !closePopover(false);
      if (forceState === true && activePopover && activePopover.trigger === btn) return true;
      return openPopover(btn, wrap);
    }
    if (mode === 'sheet' && btn) {
      if (forceState === false) {
        if (w.NGIS_SHEET && typeof w.NGIS_SHEET.close === 'function') w.NGIS_SHEET.close({ force: true });
        return false;
      }
      return openMobileSheet(btn, wrap);
    }

    // Inline expandable section
    closePopover(false);
    var currentlyOpen = wrap.getAttribute('data-expanded') === 'true';
    var nextOpen = typeof forceState === 'boolean' ? forceState : !currentlyOpen;
    setDisclosureExpanded(wrap, nextOpen);
    return nextOpen;
  }

  /**
   * Reusable Interactive Class Selector Menu (for contexts where users actually
   * select a class — distinct from read-only Other Classes disclosure).
   * Uses NGIS_MENU with checkmark on desktop, NGIS_SHEET bottom sheet on mobile.
   */
  function openClassSelector(opts) {
    opts = opts || {};
    var classes = (Array.isArray(opts.classes) ? opts.classes : []).map(parseEnrollment).filter(Boolean);
    if (!opts.trigger || !classes.length) return null;
    if (!w.NGIS_MENU || typeof w.NGIS_MENU.open !== 'function') return null;

    var items = classes.map(function (c) {
      return {
        value: c.classId || c.label,
        label: c.department ? (c.department + ' — ' + c.className) : c.className,
        icon: 'departments',
        raw: c
      };
    });

    return w.NGIS_MENU.open({
      trigger: opts.trigger,
      title: opts.title || 'Select Class',
      align: opts.align || 'left',
      mobileSheet: true,
      selectedValue: opts.selectedClassId,
      items: items,
      onSelect: function (item) {
        if (typeof opts.onSelect === 'function') opts.onSelect(item.raw, item);
      }
    });
  }

  function inferVariant(node) {
    if (node.dataset && node.dataset.mainVariant) return node.dataset.mainVariant;
    if (node.closest && node.closest('td, th')) return 'table';
    if (node.closest && node.closest('.modal, [role="dialog"]')) return 'popup';
    if (node.classList && node.classList.contains('pf2-grade')) return 'profile';
    return 'summary';
  }

  function apply(node, student) {
    if (
      node._mainClass &&
      node._mainClass.mainClassAcademicYearId === student.mainClassAcademicYearId &&
      Number(node._mainClass.mainClassVersion) > Number(student.mainClassVersion)
    ) return;

    var openEditor = node.querySelector('.ngis-main-class-editor[data-expanded="true"]');
    if (openEditor || node.contains(d.activeElement)) return;

    if (node.hasAttribute('data-main-compact')) {
      var compactText = compactLabel(student);
      if (node.textContent !== compactText) node.textContent = compactText;
      node._mainClass = student;
      node.dataset.studentKey = student.studentKey || node.dataset.ngisStudentClasses;
      return;
    }

    var other = node.querySelector('.ngis-other-classes');
    var otherExpanded = Boolean(other && other.getAttribute('data-expanded') === 'true' && resolveEffectiveMode(other) === 'inline');
    var variant = inferVariant(node);
    var showMainLabel = node.hasAttribute('data-main-show-label')
      ? node.getAttribute('data-main-show-label') === 'true'
      : undefined;

    if (!node.classList.contains('ngis-student-classes')) {
      node.classList.add('ngis-student-classes');
    }
    var variantClass = 'ngis-sc--' + variant;
    if (!node.classList.contains(variantClass)) {
      node.classList.add(variantClass);
    }

    var next = content(
      student,
      {
        variant: variant,
        editable: node.hasAttribute('data-main-edit'),
        showMainLabel: showMainLabel,
        ocMode: (node.dataset && node.dataset.mainOcMode) || '',
        mobileMode: (node.dataset && node.dataset.mainMobileMode) || ''
      },
      { otherExpanded: otherExpanded, editorExpanded: false }
    );
    if (node.innerHTML !== next) {
      node.innerHTML = next;
    }
    node._mainClass = student;
    node.dataset.studentKey = student.studentKey || node.dataset.ngisStudentClasses;
  }

  function isStrictNode(node) {
    return Boolean(node && node.dataset && node.dataset.ngisStudentClassesStrict === 'true');
  }

  function markUnavailable(node, message) {
    if (!node) return;
    delete node._mainClass;
    node.classList.add('ngis-student-classes', 'ngis-sc--' + inferVariant(node), 'ngis-sc--unavailable');
    node.innerHTML = '<span class="ngis-sc-missing">' + esc(message || UNAVAILABLE_LABEL) + '</span>';
  }

  function markStrictNodesUnavailable(nodes, message) {
    nodes.forEach(function (node) {
      if (isStrictNode(node)) markUnavailable(node, message);
    });
  }

  function applyDemoFallback(nodes) {
    nodes.forEach(function (node) {
      if (isStrictNode(node)) return;
      if (node.dataset.ngisStudentClasses === 'self' && !node._mainClass) {
        summaries.set('self', DEMO_SELF_STUDENT);
        apply(node, DEMO_SELF_STUDENT);
      }
    });
  }

  async function refresh() {
    if (busy || d.hidden) return;
    var nodes = Array.from(d.querySelectorAll('[data-ngis-student-classes]'));
    var ids = Array.from(new Set(nodes.map(function (n) { return n.dataset.ngisStudentClasses; }).filter(Boolean)));
    if (!ids.length) return;

    // Frontend demo surfaces may use the centralized DEMO enrollment, but
    // explicitly strict hosts (such as the signed-in account profile) must
    // never substitute fabricated enrollment data for an unavailable API.
    var token = (w.NGISAuth && w.NGISAuth.getToken) ? w.NGISAuth.getToken() : w.localStorage.getItem('ngis_token');
    if (!token) {
      markStrictNodesUnavailable(nodes);
      applyDemoFallback(nodes);
      return;
    }

    busy = true;
    try {
      for (var start = 0; start < ids.length; start += 100) {
        var batch = ids.slice(start, start + 100);
        var response = await w.fetch('/api/student-classes?ids=' + encodeURIComponent(batch.join(',')), {
          headers: headers(),
          cache: 'no-store'
        });
        if (!response.ok) {
          if (response.status === 401 || response.status === 403) {
            markStrictNodesUnavailable(nodes);
            applyDemoFallback(nodes);
            return;
          }
          throw new Error('Class information unavailable.');
        }
        var data = (await response.json()).data || {};
        Object.keys(data).forEach(function (key) {
          var id = String(data[key].studentKey || key);
          var prior = summaries.get(id);
          if (
            !prior ||
            prior.mainClassAcademicYearId !== data[key].mainClassAcademicYearId ||
            Number(data[key].mainClassVersion) >= Number(prior.mainClassVersion)
          ) {
            summaries.set(id, data[key]);
          }
        });
        nodes.forEach(function (node) {
          var value = data[node.dataset.ngisStudentClasses];
          if (value) {
            apply(node, value);
          } else if (node.dataset.ngisStudentClasses === 'self') {
            if (isStrictNode(node)) markUnavailable(node);
            else applyDemoFallback([node]);
          } else if (batch.includes(node.dataset.ngisStudentClasses)) {
            summaries.delete(String(node.dataset.studentKey || node.dataset.ngisStudentClasses));
            delete node._mainClass;
            node.textContent = UNAVAILABLE_LABEL;
          }
        });
      }
    } catch (_) {
      markStrictNodesUnavailable(nodes);
      applyDemoFallback(nodes);
    } finally {
      busy = false;
    }
  }

  function schedule() {
    if (scheduled) return;
    scheduled = true;
    w.setTimeout(function () { scheduled = false; refresh(); }, 60);
  }

  // Delegated capture-phase click handler
  d.addEventListener('click', function (event) {
    var btn = event.target && event.target.closest ? event.target.closest('.ngis-oc-toggle') : null;
    if (!btn) return;
    event.preventDefault();
    event.stopPropagation();
    toggleDisclosure(btn);
  }, true);

  // Close popovers cleanly on SPA navigation or history transitions
  function closeAllFloating() {
    closePopover(false);
  }
  w.addEventListener('popstate', closeAllFloating);
  w.addEventListener('hashchange', closeAllFloating);
  d.addEventListener('ngis:navigate', closeAllFloating);
  d.addEventListener('ngis:page-destroy', closeAllFloating);

  // Admin/Principal inline Main Class editor submit
  d.addEventListener('submit', async function (event) {
    var form = event.target && event.target.closest ? event.target.closest('.ngis-main-class-editor form') : null;
    if (!form) return;
    event.preventDefault();
    var node = form.closest('[data-ngis-student-classes]');
    var current = node && node._mainClass;
    if (!current && node && node.dataset.mainYear) {
      current = { mainClassVersion: Number(node.dataset.mainVersion), mainClassAcademicYearId: node.dataset.mainYear };
    }
    if (!current || form.dataset.saving) return;
    var status = form.querySelector('[role="status"]');
    var button = form.querySelector('button[type="submit"]');
    form.dataset.saving = 'true';
    if (button) button.disabled = true;
    form.setAttribute('aria-busy', 'true');
    try {
      var studentKey = node.dataset.studentKey || node.dataset.ngisStudentClasses;
      var response = await w.fetch('/api/students/' + encodeURIComponent(studentKey) + '/main-class', {
        method: 'PUT',
        headers: headers(),
        body: JSON.stringify({
          classId: form.elements.classId.value || null,
          reason: form.elements.reason.value,
          version: current.mainClassVersion,
          academicYearId: current.mainClassAcademicYearId
        })
      });
      var result = await response.json();
      if (!response.ok) {
        throw new Error((result.error && result.error.message) || 'Main Class could not be saved. Retry the change.');
      }
      summaries.set(String(studentKey), result.data);
      var editorWrap = node.querySelector('.ngis-main-class-editor');
      if (editorWrap) setDisclosureExpanded(editorWrap, false);
      if (button) button.blur();
      apply(node, Object.assign(result.data, { studentKey: studentKey }));
      w.dispatchEvent(new CustomEvent('ngis:main-class-changed'));
      try { w.localStorage.setItem('ngis_main_class_updated', String(Date.now())); } catch (_) {}
      if (w.toast) w.toast('Main Class saved', 'success');
    } catch (err) {
      if (status) status.textContent = err.message;
    } finally {
      delete form.dataset.saving;
      if (button) button.disabled = false;
      form.removeAttribute('aria-busy');
    }
  });

  w.NGISStudentClasses = {
    version: '3.0',
    label: label,
    compactLabel: compactLabel,
    parse: parseEnrollment,
    resolveMain: resolveMain,
    resolveOthers: resolveOthers,
    contextLabel: contextLabel,
    contextHtml: contextHtml,
    html: html,
    loadingHtml: loadingHtml,
    unavailableHtml: unavailableHtml,
    toggle: toggleDisclosure,
    closePopover: closePopover,
    openClassSelector: openClassSelector,
    refresh: schedule,
    escape: esc
  };

  w.addEventListener('focus', schedule);
  w.addEventListener('ngis:main-class-changed', schedule);
  w.addEventListener('storage', function (e) { if (e.key === 'ngis_main_class_updated') schedule(); });
  d.addEventListener('visibilitychange', schedule);

  var scriptSrc = d.currentScript && d.currentScript.src;
  function boot() {
    var cssHref = new URL('../css/student-classes.css?v=3.1', scriptSrc || new URL('/assets/js/student-classes.js', w.location.href)).href;
    var existingCss = d.querySelector('link[href*="student-classes.css"]');
    if (!existingCss) {
      var css = d.createElement('link');
      css.rel = 'stylesheet';
      css.href = cssHref;
      d.head.appendChild(css);
    } else if (existingCss.href.indexOf('v=3.1') === -1) {
      existingCss.href = cssHref;
    }
    if (d.body) {
      new MutationObserver(function (items) {
        if (items.some(function (m) {
          return Array.from(m.addedNodes).some(function (n) {
            return n.nodeType === 1 && (n.matches('[data-ngis-student-classes]') || n.querySelector('[data-ngis-student-classes]'));
          });
        })) schedule();
      }).observe(d.body, { childList: true, subtree: true });
    }
    schedule();
    w.setInterval(schedule, 15000);
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', boot);
  else boot();
})(window, document);
