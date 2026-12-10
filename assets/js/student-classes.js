/* NGIS Centralized Main Class & Other Classes Display Component
 * General student identity prioritizes Main Class; department-specific academic
 * pages retain their exact enrollment context via contextHtml / contextLabel.
 */
(function (w, d) {
  'use strict';
  if (w.NGISStudentClasses) return;

  var MISSING_LABEL = 'Main class not assigned';
  var UNAVAILABLE_LABEL = 'Class information unavailable';
  var busy = false;
  var scheduled = false;
  var summaries = new Map();
  var uidSeq = 0;

  var CHEVRON_SVG =
    '<svg class="ngis-oc-chevron" viewBox="0 0 24 24" width="15" height="15" ' +
    'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" ' +
    'stroke-linejoin="round" aria-hidden="true">' +
    '<polyline points="6 9 12 15 18 9"></polyline></svg>';

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function nextId(prefix) {
    uidSeq += 1;
    return (prefix || 'ngis-oc') + '-' + uidSeq;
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
        showMainLabel: editableOrOpts.showMainLabel
      };
    }
    return {
      variant: 'table',
      editable: Boolean(editableOrOpts),
      live: true,
      showMainLabel: undefined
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

  function renderOtherClasses(others, expanded) {
    if (!others || !others.length) return '';
    var panelId = nextId('ngis-oc-panel');
    var isOpen = Boolean(expanded);
    var items = others.map(function (item) {
      return (
        '<li class="ngis-oc-item">' +
          '<span class="ngis-oc-grade">' + esc(item.className) + '</span>' +
          (item.department ? '<span class="ngis-oc-dept">' + esc(item.department) + '</span>' : '') +
        '</li>'
      );
    }).join('');

    return (
      '<div class="ngis-other-classes" data-expanded="' + (isOpen ? 'true' : 'false') + '">' +
        '<button type="button" class="ngis-oc-toggle" aria-expanded="' + (isOpen ? 'true' : 'false') + '" aria-controls="' + esc(panelId) + '">' +
          '<span class="ngis-oc-toggle-text">Other Classes (<span class="ngis-oc-count">' + others.length + '</span>)</span>' +
          CHEVRON_SVG +
        '</button>' +
        '<div class="ngis-oc-collapse" id="' + esc(panelId) + '" aria-hidden="' + (isOpen ? 'false' : 'true') + '"' + (isOpen ? '' : ' inert') + '>' +
          '<div class="ngis-oc-collapse-inner">' +
            '<ul class="ngis-oc-list" role="list">' + items + '</ul>' +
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
              '<p class="ngis-mce-hint">All fields are required unless marked optional.</p>' +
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
    out += renderOtherClasses(others, state && state.otherExpanded);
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
    var currentlyOpen = wrap.getAttribute('data-expanded') === 'true';
    var nextOpen = typeof forceState === 'boolean' ? forceState : !currentlyOpen;
    setDisclosureExpanded(wrap, nextOpen);
    return nextOpen;
  }

  function inferVariant(node) {
    if (node.dataset && node.dataset.mainVariant) return node.dataset.mainVariant;
    if (node.closest && node.closest('td, th')) return 'table';
    if (node.closest && node.closest('.modal, [role="dialog"]')) return 'popup';
    return 'summary';
  }

  function apply(node, student) {
    if (
      node._mainClass &&
      node._mainClass.mainClassAcademicYearId === student.mainClassAcademicYearId &&
      Number(node._mainClass.mainClassVersion) > Number(student.mainClassVersion)
    ) return;

    // A background refresh never destroys entered form changes or focused controls.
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
    var otherExpanded = Boolean(other && other.getAttribute('data-expanded') === 'true');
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
      { variant: variant, editable: node.hasAttribute('data-main-edit'), showMainLabel: showMainLabel },
      { otherExpanded: otherExpanded, editorExpanded: false }
    );
    if (node.innerHTML !== next) {
      node.innerHTML = next;
    }
    node._mainClass = student;
    node.dataset.studentKey = student.studentKey || node.dataset.ngisStudentClasses;
  }

  async function refresh() {
    if (busy || d.hidden) return;
    var nodes = Array.from(d.querySelectorAll('[data-ngis-student-classes]'));
    var ids = Array.from(new Set(nodes.map(function (n) { return n.dataset.ngisStudentClasses; }).filter(Boolean)));
    if (!ids.length) return;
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
            summaries.clear();
            nodes.forEach(function (node) {
              delete node._mainClass;
              node.textContent = 'Class information unavailable. Sign in again.';
            });
          }
          throw new Error('Class information unavailable. Sign in again or retry.');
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
          } else if (batch.includes(node.dataset.ngisStudentClasses)) {
            summaries.delete(String(node.dataset.studentKey || node.dataset.ngisStudentClasses));
            delete node._mainClass;
            node.textContent = UNAVAILABLE_LABEL;
          }
        });
      }
    } catch (err) {
      nodes.forEach(function (node) {
        if (!node._mainClass) node.textContent = err.message;
      });
    } finally {
      busy = false;
    }
  }

  function schedule() {
    if (scheduled) return;
    scheduled = true;
    w.setTimeout(function () { scheduled = false; refresh(); }, 60);
  }

  // Delegated capture-phase click handler: smooth, interruptible disclosure without rebuilding tables or triggering parent row click.
  d.addEventListener('click', function (event) {
    var btn = event.target && event.target.closest ? event.target.closest('.ngis-oc-toggle') : null;
    if (!btn) return;
    event.preventDefault();
    event.stopPropagation();
    toggleDisclosure(btn);
  }, true);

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
    refresh: schedule,
    escape: esc
  };

  w.addEventListener('focus', schedule);
  w.addEventListener('ngis:main-class-changed', schedule);
  w.addEventListener('storage', function (e) { if (e.key === 'ngis_main_class_updated') schedule(); });
  d.addEventListener('visibilitychange', schedule);

  var scriptSrc = d.currentScript && d.currentScript.src;
  function boot() {
    var cssHref = new URL('../css/student-classes.css?v=2.0', scriptSrc || new URL('/assets/js/student-classes.js', w.location.href)).href;
    if (!d.querySelector('link[href*="student-classes.css"]')) {
      var css = d.createElement('link');
      css.rel = 'stylesheet';
      css.href = cssHref;
      d.head.appendChild(css);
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
