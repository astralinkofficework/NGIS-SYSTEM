/* ═══════════════════════════════════════════════════════════════════════
   NGIS Teacher Portal — Examination & Quiz Calendar Controller
   Uses the SHARED calendar engine (assets/js/ngis-exam-calendar.js) — the
   same architecture and visual design as the Student Exam Calendar, with
   Teacher-only management: on-demand create/edit panel, draft → Principal
   approval workflow, scheduling conflict validation, and server-validated
   Undo for reversible operations (AGENTS.md Teacher Portal Rules 9-11).
   ═══════════════════════════════════════════════════════════════════════ */
(function (window, document) {
  'use strict';

  var C = window.NGISExamCalendar;
  var esc = C.esc;

  var exams = [];          // /api/exams/simple records for this teacher
  var options = null;      // /api/exams/options catalogue (teacher-scoped)
  var actor = null;
  var editorMode = null;   // 'create' | 'edit' | null
  var editingExam = null;  // exam record in edit mode
  var editorBusy = false;
  var calendar = null;
  var lastSavedSnapshot = '';
  var stagedAttachments = [];
  var savedScrollY = 0;
  var closeTimer = null;
  var activeDrag = null;
  var pendingReschedule = null;
  var rescheduleBusy = false;
  var openPopoverEl = null;
  var DRAG_GRIP_SVG =
    '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">' +
      '<circle cx="9" cy="6" r="0.8" fill="currentColor"/><circle cx="15" cy="6" r="0.8" fill="currentColor"/>' +
      '<circle cx="9" cy="12" r="0.8" fill="currentColor"/><circle cx="15" cy="12" r="0.8" fill="currentColor"/>' +
      '<circle cx="9" cy="18" r="0.8" fill="currentColor"/><circle cx="15" cy="18" r="0.8" fill="currentColor"/>' +
    '</svg>';

  // Backend workflow status → semantic status (AGENTS.md three-color system)
  var STATUS_META = {
    draft:              { label: 'Draft',              semantic: 'Draft' },
    submitted:          { label: 'Pending Review',     semantic: 'Pending Review' },
    approved:           { label: 'Approved',           semantic: 'Approved' },
    published:          { label: 'Published',          semantic: 'Published' },
    needs_correction:   { label: 'Changes Requested',  semantic: 'Changes Requested' },
    rejected:           { label: 'Rejected',           semantic: 'Rejected' },
    cancelled:          { label: 'Cancelled',          semantic: 'Cancelled' },
    results_processing: { label: 'Results Processing', semantic: 'Results Processing' },
    results_published:  { label: 'Results Published',  semantic: 'Results Published' }
  };

  function statusBadge(exam) {
    if (exam.conflict) {
      return '<span class="status-badge status-error">Conflict</span>';
    }
    var meta = STATUS_META[exam.status] || { label: exam.status_label || exam.status, semantic: exam.status_label || 'Draft' };
    if (window.NGIS_STATUS && typeof window.NGIS_STATUS.render === 'function') {
      return window.NGIS_STATUS.render(meta.semantic);
    }
    return '<span class="status-badge status-pending">' + esc(meta.label) + '</span>';
  }

  function statusLabel(exam) {
    if (exam.conflict) return 'Conflict';
    return (STATUS_META[exam.status] || {}).label || exam.status_label || exam.status;
  }

  function isEditable(exam) {
    return exam && ['draft', 'needs_correction', 'rejected'].indexOf(exam.status) !== -1 && !exam.conflict;
  }

  function canDelete(exam) {
    return exam && ['draft', 'needs_correction', 'rejected', 'cancelled'].indexOf(exam.status) !== -1;
  }

  function isTodayOrFuture(dateStr) {
    return Boolean(dateStr && /^\d{4}-\d{2}-\d{2}$/.test(dateStr) && dateStr >= todayStr());
  }

  function canEditPublishedSchedule(exam) {
    return Boolean(exam && !exam.conflict && (actor && actor.role || 'teacher') === 'teacher' &&
      actor && actor.id && String(exam.teacher_id) === String(actor.id) &&
      exam.status === 'published' && (exam.result_status || 'not_started') === 'not_started' &&
      isTodayOrFuture(exam.exam_date));
  }

  function canEditExam(exam) {
    return isEditable(exam) || canEditPublishedSchedule(exam);
  }

  function canCancelPublishedSchedule(exam) {
    return canEditPublishedSchedule(exam);
  }

  function canReschedule(exam) {
    if (!exam || exam.conflict) return false;
    var role = (actor && actor.role) || 'teacher';
    if (role === 'teacher') {
      if (actor && actor.id && exam.teacher_id && String(exam.teacher_id) !== String(actor.id)) return false;
      return ['draft', 'needs_correction', 'rejected', 'submitted', 'approved'].indexOf(exam.status) !== -1 || canEditPublishedSchedule(exam);
    }
    if (['principal', 'admin', 'superadmin'].indexOf(role) !== -1) {
      return ['cancelled', 'results_processing', 'results_published'].indexOf(exam.status) === -1;
    }
    return false;
  }

  function requiresPrincipalReviewOnMove(exam) {
    var role = (actor && actor.role) || 'teacher';
    return role === 'teacher' && exam && (exam.status === 'approved' || exam.academic_status === 'approved' || exam.status === 'submitted');
  }

  function isValidDropDate(dateStr, isWeekend, exam) {
    if (!dateStr || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr) || isWeekend) return false;
    if (exam && exam.status === 'published' && dateStr < todayStr()) return false;
    return true;
  }

  function parseLocalDate(dateStr) {
    if (!dateStr || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return null;
    var parts = dateStr.split('-').map(Number);
    var d = new Date(parts[0], parts[1] - 1, parts[2]);
    return isNaN(d.getTime()) ? null : d;
  }

  function formatFullDate(dateStr) {
    var d = parseLocalDate(dateStr);
    if (!d) return dateStr || '—';
    return d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });
  }

  function formatShortMonthDay(dateStr) {
    var d = parseLocalDate(dateStr);
    if (!d) return dateStr || '';
    return d.toLocaleDateString('en-US', { month: 'long', day: 'numeric' });
  }

  function nextWeekdayFrom(dateStr) {
    var d = parseLocalDate(dateStr) || new Date();
    for (var i = 1; i <= 7; i++) {
      var cand = new Date(d.getFullYear(), d.getMonth(), d.getDate() + i);
      var dow = cand.getDay();
      if (dow !== 0 && dow !== 6) {
        return cand.getFullYear() + '-' + String(cand.getMonth() + 1).padStart(2, '0') + '-' + String(cand.getDate()).padStart(2, '0');
      }
    }
    return dateStr;
  }

  function resolveSubjectColor(exam) {
    var s = (String(exam.subject || '') + ' ' + String(exam.department_id || '')).toLowerCase();
    if (s.indexOf('math') !== -1 || s.indexOf('calc') !== -1) return 'lavender';
    if (s.indexOf('phys') !== -1) return 'yellow';
    if (s.indexOf('khmer') !== -1) return 'peach';
    if (s.indexOf('english') !== -1 || s.indexOf('lit') !== -1) return 'mint';
    if (s.indexOf('chem') !== -1) return 'blue';
    if (s.indexOf('bio') !== -1) return 'green';
    if (s.indexOf('chin') !== -1 || s.indexOf('mandarin') !== -1) return 'rose';
    if (s.indexOf('hist') !== -1 || s.indexOf('social') !== -1) return 'beige';
    return 'mint';
  }

  function resolveSubjectIconName(exam) {
    var s = (String(exam.subject || '') + ' ' + String(exam.department_id || '')).toLowerCase();
    if (s.indexOf('math') !== -1 || s.indexOf('calc') !== -1) return 'calendar';
    if (s.indexOf('phys') !== -1) return 'exams';
    if (s.indexOf('chem') !== -1 || s.indexOf('bio') !== -1) return 'info';
    if (s.indexOf('chin') !== -1 || s.indexOf('khmer') !== -1) return 'departments';
    return 'book';
  }

  function teacherCard(ex, h) {
    var color = resolveSubjectColor(ex);
    var iconName = resolveSubjectIconName(ex);
    var classText = (ex.classes && ex.classes.length) ? ex.classes[0] : 'Assigned';
    var deptText = h.shortDeptLabel(ex.department);
    var editable = canEditExam(ex);
    var scheduleOnly = canEditPublishedSchedule(ex);
    var deletable = canDelete(ex);
    var draggable = canReschedule(ex);

    return (
      '<article class="exam-card" data-exam-id="' + h.esc(ex.id) + '" data-exam-date="' + h.esc(ex.exam_date || '') + '" data-exam-status="' + h.esc(ex.status || '') + '" data-draggable="' + (draggable ? 'true' : 'false') + '" data-subject-color="' + h.esc(color) + '">' +
        '<div class="exam-card-head">' +
          '<span class="exam-card-room-square">' + h.esc(ex.room_badge || 'TBA') + '</span>' +
          '<div class="exam-card-head-meta">' +
            '<div class="exam-card-room-name">' + h.esc(h.shortRoomTitle(ex.room_name)) + '</div>' +
            '<div class="exam-card-time">' + h.esc(h.formatTimeRange(ex.start_time, ex.end_time)) + '</div>' +
          '</div>' +
          '<div class="exam-card-head-actions">' +
            '<span class="exam-card-head-status">' + statusBadge(ex) + '</span>' +
            (draggable
              ? '<button type="button" class="exam-card-drag-handle" data-exam-drag-handle="' + h.esc(ex.id) + '" aria-label="Drag to reschedule: ' + h.esc(ex.subject || ex.title) + '" title="Drag to reschedule">' + DRAG_GRIP_SVG + '</button>'
              : '') +
            '<button type="button" class="exam-card-menu" data-exam-menu="' + h.esc(ex.id) + '" aria-haspopup="menu" aria-expanded="false" aria-label="Manage examination: ' + h.esc(ex.title) + '">' +
              h.iconHtml('more', 16) +
            '</button>' +
          '</div>' +
        '</div>' +
        '<div class="exam-card-inner-white">' +
          '<span class="exam-card-subject-icon" aria-hidden="true">' + h.iconHtml(iconName, 18) + '</span>' +
          '<div class="exam-card-subject-text">' +
            '<h3 class="exam-card-subject-title">' + h.esc(ex.subject || ex.title) + '</h3>' +
            '<div class="exam-card-subject-sub">' + h.esc(classText + ' \u00B7 ' + deptText + ' \u00B7 ' + (ex.exam_type_label || '')) + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="exam-card-foot">' +
          (editable || deletable
            ? '<span class="exam-card-foot-actions">' +
                (editable ? '<button type="button" class="exam-card-action-btn" data-exam-edit="' + h.esc(ex.id) + '" aria-label="' + (scheduleOnly ? 'Edit schedule: ' : 'Edit examination: ') + h.esc(ex.title) + '">' + h.iconHtml('edit', 15) + '</button>' : '') +
                (deletable ? '<button type="button" class="exam-card-action-btn is-danger" data-exam-delete="' + h.esc(ex.id) + '" aria-label="Archive examination: ' + h.esc(ex.title) + '">' + h.iconHtml('archive', 15) + '</button>' : '') +
              '</span>'
            : '') +
        '</div>' +
      '</article>'
    );
  }

  // ── Data loading ──
  function getAuthHeaders() {
    var headers = { 'Accept': 'application/json' };
    try {
      var token = (window.NGISAuth && typeof window.NGISAuth.getToken === 'function')
        ? window.NGISAuth.getToken()
        : localStorage.getItem('ngis_token');
      if (token) headers['Authorization'] = 'Bearer ' + token;
    } catch (e) {}
    return headers;
  }

  async function api(path, opts) {
    opts = opts || {};
    var res = await fetch(path, Object.assign({
      headers: Object.assign({ 'Content-Type': 'application/json' }, getAuthHeaders())
    }, opts));
    var json = await res.json().catch(function () { return {}; });
    if (!res.ok || json.success === false) {
      var err = new Error(json.error || json.message || ('Request failed (HTTP ' + res.status + ')'));
      err.code = json.code;
      err.status = res.status;
      throw err;
    }
    return json;
  }

  async function loadTeacherData() {
    var results = await Promise.all([
      api('/api/exams/simple?portal=teacher'),
      api('/api/exams/options?portal=teacher').catch(function () { return null; })
    ]);
    var simple = results[0];
    options = results[1];
    actor = (simple && simple.actor) || (options && options.actor) || null;
    exams = Array.isArray(simple.data) ? simple.data : [];
    return {
      exams: exams,
      profile: {
        departments: (options && options.departments) || [],
        subjects: (options && options.subjects) || [],
        classes: (options && options.classes) || [],
        exam_types: (options && options.exam_types) || []
      }
    };
  }

  // ── On-demand detail & editor panel (AGENTS.md Teacher Portal Rule 9) ──
  function els(id) { return document.getElementById(id); }

  function isOverlayViewport() {
    return window.innerWidth < 1280;
  }

  function syncOverlayChrome(isOpen) {
    var backdrop = els('examPanelBackdrop');
    var overlay = isOverlayViewport();
    if (backdrop) {
      backdrop.classList.toggle('is-open', Boolean(isOpen && overlay));
      backdrop.setAttribute('aria-hidden', isOpen && overlay ? 'false' : 'true');
    }
    document.body.classList.toggle('exed-mobile-open', Boolean(isOpen && overlay));
  }

  function formatDetailDate(dateStr) {
    if (!dateStr || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return dateStr || '—';
    var parts = dateStr.split('-').map(Number);
    var d = new Date(parts[0], parts[1] - 1, parts[2]);
    if (isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
  }

  function renderDetailView(ex) {
    var titleEl = els('exdetTitle');
    var subEl = els('exdetSubtitle');
    if (titleEl) titleEl.textContent = ex.title || ((ex.subject || 'Examination') + (ex.exam_type_label ? ' — ' + ex.exam_type_label : ''));
    if (subEl) {
      var parts = [];
      if (ex.subject && ex.title && ex.title.toLowerCase().indexOf(ex.subject.toLowerCase()) === -1) parts.push(ex.subject);
      if (ex.exam_type_label) parts.push(ex.exam_type_label);
      subEl.textContent = parts.join(' \u00B7 ');
      subEl.classList.toggle('hidden', !parts.length);
    }

    if (els('exdetSubject')) els('exdetSubject').textContent = ex.subject || '—';
    if (els('exdetDepartment')) els('exdetDepartment').textContent = ex.department || '—';
    if (els('exdetType')) els('exdetType').textContent = ex.exam_type_label || ex.exam_type || '—';
    if (els('exdetRoom')) els('exdetRoom').textContent = ex.room_name || 'TBA';
    if (els('exdetDate')) els('exdetDate').textContent = formatDetailDate(ex.exam_date);
    if (els('exdetTime')) els('exdetTime').textContent = C.formatTimeRange(ex.start_time, ex.end_time) || '—';

    var classesWrap = els('exdetClasses');
    if (classesWrap) {
      var classNames = (Array.isArray(ex.classes) && ex.classes.length) ? ex.classes : [];
      if (!classNames.length && Array.isArray(ex.class_ids) && options && Array.isArray(options.classes)) {
        var map = {};
        options.classes.forEach(function (c) { map[c.id] = c.name; });
        classNames = ex.class_ids.map(function (cid) { return map[cid] || cid; });
      }
      classesWrap.innerHTML = classNames.length
        ? classNames.map(function (name) { return '<span class="exed-class-pill">' + esc(name) + '</span>'; }).join('')
        : '<span class="exed-detail-value">No classes assigned</span>';
    }

    var instSec = els('exdetInstructionsSection');
    var instEl = els('exdetInstructions');
    if (instSec && instEl) {
      var notes = (ex.instructions || '').trim();
      instEl.textContent = notes;
      instSec.classList.toggle('hidden', !notes);
    }

    var attSec = els('exdetAttachmentsSection');
    var attWrap = els('exdetAttachments');
    if (attSec && attWrap) {
      var atts = Array.isArray(ex.attachments) ? ex.attachments : [];
      if (atts.length) {
        attWrap.innerHTML = atts.map(function (att) {
          return '<div class="exed-att-item">' +
            '<a href="' + esc(att.view_url || '#') + '" target="_blank" rel="noopener" class="exed-att-link">' +
              C.iconHtml('documents', 16) + '<span>' + esc(att.name) + '</span>' +
            '</a>' +
          '</div>';
        }).join('');
        attSec.classList.remove('hidden');
        if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(attWrap);
      } else {
        attWrap.innerHTML = '';
        attSec.classList.add('hidden');
      }
    }
  }

  function showPanelImmediate() {
    if (closeTimer) {
      clearTimeout(closeTimer);
      closeTimer = null;
    }
    var panel = els('examEditorPanel');
    var alreadyOpen = panel.classList.contains('panel-open') && !panel.classList.contains('hidden');
    panel.classList.remove('hidden');
    panel.classList.add('panel-open');
    if (!alreadyOpen) {
      panel.classList.add('panel-hidden-init');
      requestAnimationFrame(function () {
        requestAnimationFrame(function () { panel.classList.remove('panel-hidden-init'); });
      });
    } else {
      panel.classList.remove('panel-hidden-init');
    }
    var layout = els('examsMainLayout');
    if (layout) layout.classList.add('panel-open-layout');
    syncOverlayChrome(true);
    var body = els('examEditorBody');
    if (body) body.scrollTop = 0;
    if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(panel);
  }

  window.openExamEditor = function (mode, exam, presetDate) {
    if (editorBusy) return;
    if (!guardUnsavedChanges()) return;
    if (!editorMode && isOverlayViewport()) {
      savedScrollY = window.scrollY || 0;
    }
    editorMode = mode;
    editingExam = (mode === 'edit' && exam) ? exam : null;
    stagedAttachments = [];

    var editable = (editorMode === 'create') || (editingExam && canEditExam(editingExam));
    if (editable) {
      populateEditorForm(presetDate);
    } else if (editingExam) {
      renderDetailView(editingExam);
      hideEditorError();
    }
    renderEditorChrome();
    showPanelImmediate();
    markSelectedCard();
  };

  window.closeExamEditor = function (force) {
    if (!force && !guardUnsavedChanges()) return;
    var wasOverlay = isOverlayViewport();
    var panel = els('examEditorPanel');
    if (closeTimer) {
      clearTimeout(closeTimer);
      closeTimer = null;
    }
    if (!panel || panel.classList.contains('hidden')) {
      editorMode = null;
      editingExam = null;
      stagedAttachments = [];
      syncOverlayChrome(false);
      return;
    }
    panel.classList.add('panel-hidden-init');
    syncOverlayChrome(false);
    closeTimer = setTimeout(function () {
      closeTimer = null;
      panel.classList.add('hidden');
      panel.classList.remove('panel-open', 'panel-hidden-init');
      if (wasOverlay && savedScrollY) {
        window.scrollTo(0, savedScrollY);
        savedScrollY = 0;
      }
    }, 220);
    editorMode = null;
    editingExam = null;
    stagedAttachments = [];
    var layout = els('examsMainLayout');
    if (layout) layout.classList.remove('panel-open-layout');
    markSelectedCard();
  };

  function guardUnsavedChanges() {
    if (editorBusy || !editorMode) return true;
    if (editorMode === 'edit' && editingExam && !canEditExam(editingExam)) return true;
    var snapshot = formSnapshot();
    if (snapshot !== lastSavedSnapshot) {
      var ok = window.confirm('You have unsaved changes in the examination editor. Discard them?');
      if (ok) lastSavedSnapshot = '';
      return ok;
    }
    return true;
  }

  function markSelectedCard() {
    document.querySelectorAll('#examScheduleContainer .exam-card').forEach(function (card) {
      card.classList.toggle('is-selected', Boolean(editingExam) && card.getAttribute('data-exam-id') === String(editingExam.id));
    });
  }

  function renderScheduleRefresh() {
    if (calendar) {
      // Re-render the current month so selected-state/footers stay in sync.
      calendar.selectMonth(calendar.getState().selectedMonthIndex, calendar.getState().selectedYear);
    }
  }

  // ── Editor form ──
  function assignmentsForSubject(subjectId) {
    if (!options || !Array.isArray(options.assignments)) return [];
    return options.assignments.filter(function (a) { return a.subject_id === subjectId; });
  }

  function populateEditorForm(presetDate) {
    var subjectSel = els('exedSubject');
    var deptSel = els('exedDepartment');
    var typeSel = els('exedType');

    // Subjects available to this teacher (from assignments catalogue).
    var subjectMap = {};
    if (options && Array.isArray(options.subjects)) {
      options.subjects.forEach(function (s) { subjectMap[s.id] = s.name; });
    }
    subjectSel.innerHTML = '<option value="">Select subject…</option>' +
      Object.keys(subjectMap).sort(function (a, b) {
        return String(subjectMap[a]).localeCompare(String(subjectMap[b]));
      }).map(function (id) {
        return '<option value="' + esc(id) + '">' + esc(subjectMap[id]) + '</option>';
      }).join('');

    deptSel.innerHTML = '<option value="">Select department…</option>' +
      ((options && options.departments) || []).map(function (d) {
        return '<option value="' + esc(d.id) + '">' + esc(d.name) + '</option>';
      }).join('');

    typeSel.innerHTML = '<option value="">Select type…</option>' +
      ((options && options.exam_types) || []).map(function (t) {
        return '<option value="' + esc(t.id) + '">' + esc(t.label) + '</option>';
      }).join('');

    // Rooms: known room names from existing exams + generic entries.
    var roomMap = {};
    exams.forEach(function (ex) { if (ex.room_name) roomMap[ex.room_name] = true; });
    els('exedRoomList').innerHTML = Object.keys(roomMap).sort().map(function (r) {
      return '<option value="' + esc(r) + '"></option>';
    }).join('');

    var ex = editingExam;
    if (ex) {
      if (els('exedTitle')) els('exedTitle').value = ex.title || '';
      subjectSel.value = ex.subject_id || '';
      typeSel.value = ex.exam_type || '';
      deptSel.value = ex.department_id || '';
      els('exedDate').value = ex.exam_date || '';
      els('exedStart').value = ex.start_time || '';
      els('exedEnd').value = ex.end_time || '';
      els('exedRoom').value = ex.room_name || '';
      els('exedInstructions').value = ex.instructions || '';
      renderClassChips(ex.class_ids || []);
      // Keep legacy subject / department visible if outside the current teacher catalogue.
      if (ex.subject_id && !subjectMap[ex.subject_id]) {
        var opt = document.createElement('option');
        opt.value = ex.subject_id;
        opt.textContent = ex.subject || ex.subject_id;
        subjectSel.appendChild(opt);
        subjectSel.value = ex.subject_id;
      }
      if (ex.department_id && deptSel.value !== ex.department_id) {
        var dOpt = document.createElement('option');
        dOpt.value = ex.department_id;
        dOpt.textContent = ex.department || ex.department_id;
        deptSel.appendChild(dOpt);
        deptSel.value = ex.department_id;
      }
    } else {
      if (els('exedTitle')) els('exedTitle').value = '';
      els('exedDate').value = presetDate || todayStr();
      els('exedStart').value = '';
      els('exedEnd').value = '';
      els('exedRoom').value = '';
      els('exedInstructions').value = '';
      renderClassChips([]);
      if (options && options.departments && options.departments.length === 1) {
        deptSel.value = options.departments[0].id;
      }
    }

    renderAttachmentsList();
    hideEditorError();
    lastSavedSnapshot = formSnapshot();
    updateFieldLocks();
  }

  function renderClassChips(selectedIds) {
    var wrap = els('exedClassList');
    var subjectId = els('exedSubject').value;
    var pairs = assignmentsForSubject(subjectId);
    var classMap = {};
    if (options && Array.isArray(options.classes)) {
      options.classes.forEach(function (c) { classMap[c.id] = c.name; });
    }
    var classIds = [];
    pairs.forEach(function (p) {
      if (classIds.indexOf(p.class_id) === -1) classIds.push(p.class_id);
    });
    // Keep classes already selected or on the record (e.g. duplicate or legacy record).
    (selectedIds || []).forEach(function (cid) {
      if (classIds.indexOf(cid) === -1 && classMap[cid]) classIds.push(cid);
    });
    if (editingExam) {
      (editingExam.class_ids || []).forEach(function (cid) {
        if (classIds.indexOf(cid) === -1 && classMap[cid]) classIds.push(cid);
      });
    }
    if (classIds.length === 0) {
      wrap.innerHTML = '<span class="exed-class-empty">Select a subject to see your assigned classes.</span>';
      return;
    }
    wrap.innerHTML = classIds.map(function (cid) {
      var checked = (selectedIds || []).indexOf(cid) !== -1;
      return '<label class="exed-class-chip' + (checked ? ' is-checked' : '') + '">' +
        '<input type="checkbox" value="' + esc(cid) + '"' + (checked ? ' checked' : '') + '>' +
        '<span>' + esc(classMap[cid] || cid) + '</span></label>';
    }).join('');
    Array.prototype.forEach.call(wrap.querySelectorAll('input[type=checkbox]'), function (cb) {
      cb.addEventListener('change', function () {
        cb.closest('.exed-class-chip').classList.toggle('is-checked', cb.checked);
      });
    });
  }

  function updateFieldLocks() {
    var ex = editingExam;
    var viewOnly = editorMode === 'edit' && ex && !canEditExam(ex);
    var scheduleOnly = editorMode === 'edit' && canEditPublishedSchedule(ex);
    var immutableFields = ['exedTitle', 'exedSubject', 'exedClassList', 'exedDepartment', 'exedType'];
    ['exedTitle', 'exedSubject', 'exedClassList', 'exedDepartment', 'exedType', 'exedDate',
     'exedStart', 'exedEnd', 'exedRoom', 'exedInstructions'].forEach(function (id) {
      var el = els(id);
      if (!el) return;
      var locked = viewOnly || (scheduleOnly && immutableFields.indexOf(id) !== -1);
      if (id === 'exedClassList') {
        el.querySelectorAll('input[type=checkbox]').forEach(function (cb) { cb.disabled = locked; });
      } else {
        el.disabled = locked;
      }
    });
    var attBtn = els('exedAttachmentBtn');
    if (attBtn) attBtn.disabled = viewOnly || scheduleOnly;
  }

  function formSnapshot() {
    return JSON.stringify(collectForm()) + '|atts:' + stagedAttachments.length;
  }

  function collectForm() {
    var classIds = [];
    document.querySelectorAll('#exedClassList input[type=checkbox]:checked').forEach(function (cb) {
      classIds.push(cb.value);
    });
    return {
      title: els('exedTitle') ? els('exedTitle').value.trim() : '',
      subject_id: els('exedSubject').value,
      class_ids: classIds,
      department_id: els('exedDepartment').value,
      exam_type: els('exedType').value,
      exam_date: els('exedDate').value,
      start_time: els('exedStart').value,
      end_time: els('exedEnd').value,
      room_name: els('exedRoom').value.trim(),
      instructions: els('exedInstructions').value.trim()
    };
  }

  function renderAttachmentsList() {
    var listEl = els('exedAttachmentList');
    if (!listEl) return;
    var existing = (editingExam && Array.isArray(editingExam.attachments)) ? editingExam.attachments : [];
    var editable = editorMode === 'create' || (editingExam && isEditable(editingExam));
    var html = '';
    existing.forEach(function (att) {
      html += '<div class="exed-att-item">' +
        '<a href="' + esc(att.view_url || '#') + '" target="_blank" rel="noopener" class="exed-att-link">' +
          C.iconHtml('documents', 16) + '<span>' + esc(att.name) + '</span>' +
        '</a>' +
        (editable ? '<button type="button" data-remove-att="' + esc(att.name) + '" class="exed-att-remove" aria-label="Remove attachment">' + C.iconHtml('close', 16) + '</button>' : '') +
      '</div>';
    });
    stagedAttachments.forEach(function (f, i) {
      html += '<div class="exed-att-item is-staged">' +
        '<span class="exed-att-link">' + C.iconHtml('documents', 16) + '<span>' + esc(f.name) + ' (ready)</span></span>' +
        '<button type="button" data-remove-staged-att="' + i + '" class="exed-att-remove" aria-label="Remove staged attachment">' + C.iconHtml('close', 16) + '</button>' +
      '</div>';
    });
    listEl.innerHTML = html;
    if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(listEl);
    Array.prototype.forEach.call(listEl.querySelectorAll('[data-remove-staged-att]'), function (btn) {
      btn.addEventListener('click', function () {
        var idx = parseInt(btn.getAttribute('data-remove-staged-att'), 10);
        stagedAttachments.splice(idx, 1);
        renderAttachmentsList();
      });
    });
    Array.prototype.forEach.call(listEl.querySelectorAll('[data-remove-att]'), function (btn) {
      btn.addEventListener('click', function () {
        if (!editingExam) return;
        var fname = btn.getAttribute('data-remove-att');
        api('/api/exams/simple/' + encodeURIComponent(editingExam.id) + '/attachments/' + encodeURIComponent(fname), { method: 'DELETE' })
          .then(function (json) {
            if (json && json.data) editingExam = json.data;
            renderAttachmentsList();
            if (calendar) calendar.refresh();
          })
          .catch(function (err) { showEditorError(err.message || 'Could not remove attachment.'); });
      });
    });
  }

  function showEditorError(msg) {
    var box = els('exedErrorAlert');
    els('exedErrorMessage').textContent = msg;
    box.classList.remove('hidden');
  }

  function hideEditorError() {
    els('exedErrorAlert').classList.add('hidden');
  }

  function renderEditorChrome() {
    var ex = editingExam;
    var title = els('examEditorTitle');
    var headerBadge = els('exedHeaderBadge');
    var feedbackBox = els('exedFeedbackBox');
    var detailView = els('examDetailView');
    var formView = els('examFormView');
    var submitBtn = els('exedSubmitBtn');
    var draftBtn = els('exedDraftBtn');
    var secondaryBtn = els('exedSecondaryBtn');
    var closeFooterBtn = els('exedCloseFooterBtn');
    var secondaryRow = els('exedSecondaryRow');
    var dangerBtn = els('exedDangerBtn');
    var cancelBtn = els('exedCancelBtn');
    var dangerRow = els('exedDangerRow');
    var submitText = els('exedSubmitText');
    var draftText = els('exedDraftText');

    // Reset dynamic button classes
    secondaryBtn.classList.remove('exed-btn-primary');
    secondaryBtn.classList.add('exed-btn-secondary');

    if (editorMode === 'create') {
      title.textContent = 'Create Examination';
      if (headerBadge) headerBadge.innerHTML = '';
      feedbackBox.classList.add('hidden');
      detailView.classList.add('hidden');
      formView.classList.remove('hidden');

      submitBtn.classList.remove('hidden');
      submitBtn.disabled = false;
      submitText.textContent = 'Submit for Approval';

      draftBtn.classList.remove('hidden');
      draftBtn.disabled = false;
      draftText.textContent = 'Save as Draft';

      secondaryBtn.classList.add('hidden');
      closeFooterBtn.classList.remove('hidden');
      closeFooterBtn.querySelector('span').textContent = 'Cancel';
      secondaryRow.classList.remove('hidden');

      dangerBtn.classList.add('hidden');
      cancelBtn.classList.add('hidden');
      dangerRow.classList.add('hidden');
    } else if (ex) {
      var editable = isEditable(ex);
      var scheduleOnly = canEditPublishedSchedule(ex);
      var canEdit = editable || scheduleOnly;
      title.textContent = scheduleOnly ? 'Edit Published Schedule' : (editable ? 'Edit Examination' : 'Examination Details');
      if (headerBadge) headerBadge.innerHTML = statusBadge(ex);

      var note = (ex.correction_notes || '').trim();
      if (note && (ex.status === 'needs_correction' || ex.status === 'rejected')) {
        feedbackBox.classList.remove('hidden');
        feedbackBox.textContent = 'Principal feedback: ' + note;
      } else {
        feedbackBox.classList.add('hidden');
      }

      var showDelete = canDelete(ex);
      var showCancel = (ex.status === 'submitted' || ex.status === 'draft' || ex.status === 'needs_correction' || ex.status === 'approved' || canCancelPublishedSchedule(ex));

      if (canEdit) {
        // Editable examination form, or the restricted post-publication schedule form.
        detailView.classList.add('hidden');
        formView.classList.remove('hidden');

        if (scheduleOnly) {
          submitBtn.classList.add('hidden');
          draftBtn.classList.remove('hidden');
          draftBtn.disabled = false;
          draftText.textContent = 'Save Schedule';
        } else {
          submitBtn.classList.remove('hidden');
          submitBtn.disabled = false;
          submitText.textContent = 'Submit for Approval';
          draftBtn.classList.remove('hidden');
          draftBtn.disabled = false;
          draftText.textContent = 'Save Changes';
        }

        secondaryBtn.classList.remove('hidden');
        secondaryBtn.disabled = false;
        els('exedSecondaryText').textContent = 'Duplicate';

        closeFooterBtn.classList.add('hidden');
        secondaryRow.classList.remove('hidden');
      } else {
        // Read-only detail view (Published / Submitted / Approved / Results / Cancelled)
        formView.classList.add('hidden');
        detailView.classList.remove('hidden');

        submitBtn.classList.add('hidden');
        draftBtn.classList.add('hidden');

        secondaryBtn.classList.remove('hidden', 'exed-btn-secondary');
        secondaryBtn.classList.add('exed-btn-primary');
        secondaryBtn.disabled = false;
        els('exedSecondaryText').textContent = 'Duplicate';

        closeFooterBtn.classList.remove('hidden');
        closeFooterBtn.querySelector('span').textContent = 'Close';
        secondaryRow.classList.remove('hidden');
      }

      if (showDelete) {
        dangerBtn.classList.remove('hidden');
        dangerBtn.disabled = false;
        els('exedDangerText').textContent = ex.status === 'draft' ? 'Archive Draft' : 'Archive Record';
      } else {
        dangerBtn.classList.add('hidden');
      }
      if (showCancel) {
        cancelBtn.classList.remove('hidden');
        cancelBtn.disabled = false;
      } else {
        cancelBtn.classList.add('hidden');
      }
      dangerRow.classList.toggle('hidden', !showDelete && !showCancel);
    }

    if (editorMode === 'create' || (ex && canEditExam(ex))) {
      lastSavedSnapshot = formSnapshot();
    } else {
      lastSavedSnapshot = '';
    }
  }

  // ── Contextual secondary / danger actions ──
  window.examSecondaryAction = function () {
    if (editorMode === 'edit' && editingExam) {
      // Duplicate: open a fresh create form prefilled from this record.
      var src = editingExam;
      editorMode = 'create';
      editingExam = null;
      stagedAttachments = [];
      populateEditorForm(src.exam_date);
      renderEditorChrome();
      showPanelImmediate();
      // Prefill duplicated values.
      if (els('exedTitle')) els('exedTitle').value = src.title ? (src.title + ' (Copy)') : '';
      var subjectSel = els('exedSubject');
      subjectSel.value = src.subject_id || '';
      if (src.subject_id && subjectSel.value !== src.subject_id) {
        var opt = document.createElement('option');
        opt.value = src.subject_id;
        opt.textContent = src.subject || src.subject_id;
        subjectSel.appendChild(opt);
        subjectSel.value = src.subject_id;
      }
      renderClassChips(src.class_ids || []);
      var deptSel = els('exedDepartment');
      deptSel.value = src.department_id || '';
      if (src.department_id && deptSel.value !== src.department_id) {
        var dOpt = document.createElement('option');
        dOpt.value = src.department_id;
        dOpt.textContent = src.department || src.department_id;
        deptSel.appendChild(dOpt);
        deptSel.value = src.department_id;
      }
      els('exedType').value = src.exam_type || '';
      els('exedDate').value = src.exam_date || '';
      els('exedStart').value = src.start_time || '';
      els('exedEnd').value = src.end_time || '';
      els('exedRoom').value = src.room_name || '';
      els('exedInstructions').value = src.instructions || '';
      lastSavedSnapshot = formSnapshot();
      updateFieldLocks();
      markSelectedCard();
      if (window.toast) window.toast('Duplicated from ' + (src.subject || 'examination') + ' — review and save.', 'info');
    }
  };

  window.examDangerAction = function () {
    if (!editingExam || editorBusy) return;
    var ex = editingExam;
    if (!window.confirm('Archive "' + (ex.title || 'this examination') + '" from active calendars? Academic records will be preserved, and you can undo within five seconds.')) return;
    editorBusy = true;
    setBusy(true, 'Archiving…');
    api('/api/exams/' + encodeURIComponent(ex.id), { method: 'DELETE' })
      .then(function () {
        editorBusy = false;
        setBusy(false);
        window.closeExamEditor(true);
        if (window.toast) window.toast('Examination archived. Academic records were preserved.', 'success');
        if (window.NGISUndo) {
          window.NGISUndo.begin({
            title: 'Examination archived',
            description: (ex.subject || 'Examination') + ' · Undo to restore',
            durationMs: 5000,
            onUndo: function () {
              return api('/api/exams/simple/' + encodeURIComponent(ex.id) + '/undo-delete', { method: 'POST' })
                .then(function () {
                  if (calendar) calendar.refresh();
                  if (window.toast) window.toast('Examination restored.', 'info');
                })
                .catch(function (err) {
                  if (window.toast) window.toast(err.message || 'Undo window expired.', 'warning');
                });
            }
          });
        }
        if (calendar) calendar.refresh();
      })
      .catch(function (err) {
        editorBusy = false;
        setBusy(false);
        showEditorError(err.message || 'Could not delete this examination.');
      });
  };

  window.cancelExam = function () {
    if (!editingExam || editorBusy) return;
    var ex = editingExam;
    if (!window.confirm('Cancel "' + (ex.title || 'this schedule') + '"? You can undo within five seconds.')) return;
    editorBusy = true;
    setBusy(true, 'Cancelling…');
    api('/api/exams/simple/' + encodeURIComponent(ex.id) + '/cancel', { method: 'POST', body: JSON.stringify({}) })
      .then(function () {
        editorBusy = false;
        setBusy(false);
        window.closeExamEditor(true);
        if (window.toast) window.toast('Examination schedule cancelled.', 'success');
        if (window.NGISUndo) {
          window.NGISUndo.begin({
            title: 'Examination cancelled',
            description: (ex.subject || 'Schedule') + ' · Undo to restore',
            durationMs: 5000,
            onUndo: function () {
              return api('/api/exams/simple/' + encodeURIComponent(ex.id) + '/undo-cancel', { method: 'POST' })
                .then(function () {
                  if (calendar) calendar.refresh();
                  if (window.toast) window.toast('Cancellation undone.', 'info');
                })
                .catch(function (err) {
                  if (window.toast) window.toast(err.message || 'Undo window expired.', 'warning');
                });
            }
          });
        }
        if (calendar) calendar.refresh();
      })
      .catch(function (err) {
        editorBusy = false;
        setBusy(false);
        showEditorError(err.message || 'Could not cancel this schedule.');
      });
  };

  // ── Save (draft) / Submit for approval ──
  function setBusy(busy, text) {
    editorBusy = busy;
    ['exedSubmitBtn', 'exedDraftBtn', 'exedSecondaryBtn', 'exedDangerBtn', 'exedCancelBtn'].forEach(function (id) {
      var b = els(id);
      if (b && !b.classList.contains('hidden')) b.disabled = busy || b.disabled;
    });
    if (!busy) renderEditorChrome();
  }

  function validateForm(data) {
    if (!data.subject_id) return 'Select the examination subject.';
    if (!data.class_ids.length) return 'Select at least one assigned class.';
    if (!data.department_id) return 'Select the department.';
    if (!data.exam_type) return 'Select the examination type.';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(data.exam_date)) return 'A valid examination date is required.';
    if (!/^\d{2}:\d{2}$/.test(data.start_time) || !/^\d{2}:\d{2}$/.test(data.end_time)) return 'Valid start and end times are required.';
    if (data.start_time >= data.end_time) return 'End time must be after the start time.';
    return null;
  }

  window.saveExam = async function (submitForReview) {
    if (editorBusy) return;
    hideEditorError();
    var data = collectForm();
    var validationError = validateForm(data);
    if (validationError) {
      showEditorError(validationError);
      return;
    }

    var isNew = editorMode === 'create' || !editingExam;
    var url = isNew
      ? '/api/exams/simple'
      : '/api/exams/simple/' + encodeURIComponent(editingExam.id);
    var method = isNew ? 'POST' : 'PUT';
    var payload = Object.assign({}, data, { submit_for_review: Boolean(submitForReview) });

    setBusy(true, submitForReview ? 'Submitting…' : 'Saving…');
    try {
      var json = await api(url, { method: method, body: JSON.stringify(payload) });
      var saved = (json.data && (json.data.exam || json.data)) || null;
      var savedId = saved && saved.id;
      if (savedId && stagedAttachments.length) {
        for (var ai = 0; ai < stagedAttachments.length; ai++) {
          var fd = new FormData();
          fd.append('file', stagedAttachments[ai]);
          var attRes = await fetch('/api/exams/simple/' + encodeURIComponent(savedId) + '/attachments', {
            method: 'POST',
            headers: getAuthHeaders(),
            body: fd
          });
          await attRes.json().catch(function () { return {}; });
        }
      }
      setBusy(false);
      var subjectName = (saved && saved.subject) || 'Examination';
      window.closeExamEditor(true);
      if (calendar) calendar.refresh();
      if (window.toast) {
        window.toast(
          submitForReview
            ? (isNew ? 'Examination submitted for Principal approval.' : 'Examination updated and submitted for approval.')
            : (isNew ? 'Examination created as draft.' : 'Examination updated.'),
          'success'
        );
      }
      if (!isNew && json.undoAvailable && savedId && window.NGISUndo) {
        window.NGISUndo.begin({
          title: 'Examination updated',
          description: subjectName + ' · Undo to restore previous details',
          durationMs: 5000,
          onUndo: function () {
            return api('/api/exams/simple/' + encodeURIComponent(savedId) + '/undo-update', { method: 'POST' })
              .then(function () {
                if (calendar) calendar.refresh();
                if (window.toast) window.toast('Previous examination details restored.', 'info');
              })
              .catch(function (err) {
                if (window.toast) window.toast(err.message || 'Undo window expired.', 'warning');
              });
          }
        });
      }
    } catch (err) {
      setBusy(false);
      showEditorError(err.message || 'Could not save this examination. Your entries are preserved.');
    }
  };

  // ── Shared Toast Notification Helper (reuses NGISUI.toast / window.toast) ──
  function showSharedToast(kind, title, detail, opts) {
    opts = opts || {};
    if (window.NGISUI && window.NGISUI.toast && typeof window.NGISUI.toast.show === 'function') {
      return window.NGISUI.toast.show(kind, title, detail || '', opts);
    }
    if (typeof window.toast === 'function') {
      return window.toast(detail ? (title + ' — ' + detail) : title, kind, detail, opts);
    }
    return null;
  }

  // ── Client-side scheduling conflict pre-check (mirrors backend _simple_conflict) ──
  function detectLocalConflict(exam, targetDate) {
    if (!exam || !targetDate || !exam.start_time || !exam.end_time) return null;
    var normRoom = String(exam.room_name || '').trim().toLowerCase();
    if (normRoom === 'tba' || normRoom === 'room tba') normRoom = '';
    var examClassSet = {};
    (exam.class_ids || []).forEach(function (c) { examClassSet[String(c)] = true; });
    for (var i = 0; i < exams.length; i++) {
      var other = exams[i];
      if (!other || String(other.id) === String(exam.id)) continue;
      if (other.exam_date !== targetDate) continue;
      if (['cancelled', 'rejected', 'deleted'].indexOf(other.status) !== -1) continue;
      if (!(exam.start_time < other.end_time && exam.end_time > other.start_time)) continue;
      var otherClasses = other.class_ids || [];
      for (var ci = 0; ci < otherClasses.length; ci++) {
        if (examClassSet[String(otherClasses[ci])]) {
          var classLabel = (other.classes && other.classes[ci]) || otherClasses[ci];
          return 'Class ' + classLabel + ' already has \'' + (other.title || other.subject) + '\' at ' + other.start_time + '\u2013' + other.end_time + '.';
        }
      }
      if (exam.subject_id && other.subject_id === exam.subject_id && other.exam_type === exam.exam_type) {
        return 'A ' + (exam.exam_type_label || 'matching examination') + ' for this subject is already scheduled on this date.';
      }
      var otherRoom = String(other.room_name || '').trim().toLowerCase();
      if (normRoom && otherRoom && otherRoom === normRoom) {
        return 'Classroom \'' + other.room_name + '\' is already booked for \'' + (other.title || other.subject) + '\' at ' + other.start_time + '\u2013' + other.end_time + '.';
      }
      if (exam.teacher_id && other.teacher_id && String(other.teacher_id) === String(exam.teacher_id)) {
        return 'You already have \'' + (other.title || other.subject) + '\' scheduled at ' + other.start_time + '\u2013' + other.end_time + ' on this date.';
      }
    }
    return null;
  }

  // ── Contextual Three-Dot Card Popover Menu ──
  function closeCardPopover() {
    if (!openPopoverEl) return;
    var trigger = openPopoverEl._trigger;
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
    if (openPopoverEl.parentNode) openPopoverEl.parentNode.removeChild(openPopoverEl);
    openPopoverEl = null;
  }

  function openCardPopover(triggerBtn, exam) {
    var wasSame = openPopoverEl && openPopoverEl._trigger === triggerBtn;
    closeCardPopover();
    if (wasSame) return;

    var pop = document.createElement('div');
    pop.className = 'exam-card-popover';
    pop.setAttribute('role', 'menu');
    pop.setAttribute('aria-label', 'Examination actions');
    pop._trigger = triggerBtn;

    var editable = canEditExam(exam);
    var scheduleOnly = canEditPublishedSchedule(exam);
    var movable = canReschedule(exam);
    var deletable = canDelete(exam);
    var itemsHtml = '';

    itemsHtml += '<button type="button" class="exam-card-popover-item" role="menuitem" data-pop-action="open">' +
      C.iconHtml(editable ? 'edit' : 'view', 16) +
      '<span>' + (scheduleOnly ? 'Edit Schedule' : (editable ? 'Edit Examination' : 'View Details')) + '</span>' +
    '</button>';

    if (movable) {
      itemsHtml += '<button type="button" class="exam-card-popover-item" role="menuitem" data-pop-action="move">' +
        C.iconHtml('calendar', 16) +
        '<span>Move to Date\u2026</span>' +
      '</button>';
    }

    itemsHtml += '<button type="button" class="exam-card-popover-item" role="menuitem" data-pop-action="duplicate">' +
      C.iconHtml('documents', 16) +
      '<span>Duplicate</span>' +
    '</button>';

    var cancellable = canCancelPublishedSchedule(exam) && !deletable;
    if (cancellable) {
      itemsHtml += '<div class="exam-card-popover-divider" role="separator"></div>';
      itemsHtml += '<button type="button" class="exam-card-popover-item is-danger" role="menuitem" data-pop-action="cancel">' +
        C.iconHtml('close', 16) +
        '<span>Cancel Schedule</span>' +
      '</button>';
    }
    if (deletable) {
      itemsHtml += '<div class="exam-card-popover-divider" role="separator"></div>';
      itemsHtml += '<button type="button" class="exam-card-popover-item is-danger" role="menuitem" data-pop-action="delete">' +
        C.iconHtml('archive', 16) +
        '<span>' + (exam.status === 'draft' ? 'Archive Draft' : 'Archive Record') + '</span>' +
      '</button>';
    } else if (!movable && exam.status === 'published') {
      itemsHtml += '<div class="exam-card-popover-divider" role="separator"></div>';
      itemsHtml += '<div class="exam-card-popover-note">This schedule is locked because the exam date has passed or academic results have started. Contact the Principal for review.</div>';
    }

    pop.innerHTML = itemsHtml;
    document.body.appendChild(pop);
    if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(pop);

    // Position cleanly within viewport bounds
    var rect = triggerBtn.getBoundingClientRect();
    var popRect = pop.getBoundingClientRect();
    var left = Math.min(window.innerWidth - popRect.width - 12, Math.max(12, rect.right - popRect.width));
    var top = rect.bottom + 6;
    if (top + popRect.height > window.innerHeight - 12) {
      top = Math.max(12, rect.top - popRect.height - 6);
    }
    pop.style.left = left + 'px';
    pop.style.top = top + 'px';

    triggerBtn.setAttribute('aria-expanded', 'true');
    openPopoverEl = pop;

    pop.addEventListener('click', function (e) {
      var item = e.target.closest('[data-pop-action]');
      if (!item) return;
      e.stopPropagation();
      var action = item.getAttribute('data-pop-action');
      closeCardPopover();
      if (action === 'open') {
        window.openExamEditor('edit', exam);
      } else if (action === 'move') {
        openRescheduleModal({
          exam: exam,
          sourceDate: exam.exam_date,
          targetDate: nextWeekdayFrom(exam.exam_date),
          mode: 'picker'
        });
      } else if (action === 'duplicate') {
        editingExam = exam;
        editorMode = 'edit';
        window.examSecondaryAction();
      } else if (action === 'cancel') {
        editingExam = exam;
        editorMode = 'edit';
        window.cancelExam();
      } else if (action === 'delete') {
        editingExam = exam;
        editorMode = 'edit';
        window.examDangerAction();
      }
    });

    var firstItem = pop.querySelector('.exam-card-popover-item');
    if (firstItem && typeof firstItem.focus === 'function') {
      try { firstItem.focus({ preventScroll: true }); } catch (e) { firstItem.focus(); }
    }
  }

  // ── Rescheduling Confirmation Modal & Preview Lifecycle ──
  function restoreDragPreview(ctx) {
    if (!ctx) return;
    if (ctx.card) {
      ctx.card.classList.remove('is-reschedule-preview', 'is-drag-origin-hidden');
      var badge = ctx.card.querySelector('.exam-preview-pill');
      if (badge) badge.remove();
      if (ctx.originParent && ctx.originParent.isConnected) {
        if (ctx.originNextSibling && ctx.originNextSibling.parentNode === ctx.originParent) {
          ctx.originParent.insertBefore(ctx.card, ctx.originNextSibling);
        } else {
          ctx.originParent.appendChild(ctx.card);
        }
      }
    }
    if (ctx.placeholder && ctx.placeholder.parentNode) {
      ctx.placeholder.parentNode.removeChild(ctx.placeholder);
    }
    if (ctx.createdDestGrid && ctx.createdDestGrid.parentNode && !ctx.createdDestGrid.querySelector('.exam-card')) {
      ctx.createdDestGrid.parentNode.removeChild(ctx.createdDestGrid);
    }
    if (ctx.hiddenCalmText) {
      ctx.hiddenCalmText.classList.remove('hidden');
    }
  }

  function updateRescheduleConflictBanner(exam, targetDate) {
    var alertEl = els('exresConflictAlert');
    var textEl = els('exresConflictText');
    var saveBtn = els('exresSaveBtn');
    if (!alertEl || !textEl) return null;

    var parsed = parseLocalDate(targetDate);
    var errMsg = null;
    if (!parsed) {
      errMsg = 'Select a valid target examination date.';
    } else if (parsed.getDay() === 0 || parsed.getDay() === 6) {
      errMsg = 'Weekends are non-instructional days. Choose a weekday (Monday\u2013Friday).';
    } else if (exam.status === 'published' && targetDate < todayStr()) {
      errMsg = 'A published schedule can only be moved to today or a future weekday.';
    } else if (targetDate === exam.exam_date) {
      errMsg = 'Choose a different date from the current examination date.';
    } else {
      errMsg = detectLocalConflict(exam, targetDate);
    }

    if (errMsg) {
      textEl.textContent = errMsg;
      alertEl.classList.remove('hidden');
      if (saveBtn) saveBtn.disabled = true;
    } else {
      textEl.textContent = '';
      alertEl.classList.add('hidden');
      if (saveBtn) saveBtn.disabled = false;
    }
    return errMsg;
  }

  // Global [aria-busy="true"] styles disable pointer events. A stale busy flag from
  // a previous save would silently block every later Move to Date / drag confirm,
  // so the modal's button state is reset both on open and on close.
  function resetRescheduleBusyUI() {
    var saveLabel = els('exresSaveLabel');
    if (saveLabel) saveLabel.textContent = 'Save Changes';
    var saveBtn = els('exresSaveBtn');
    if (saveBtn) {
      saveBtn.disabled = false;
      saveBtn.removeAttribute('aria-busy');
    }
    var cancelBtn = els('exresCancelBtn');
    if (cancelBtn) cancelBtn.disabled = false;
    return saveBtn;
  }

  function openRescheduleModal(ctx) {
    if (!ctx || !ctx.exam) return;
    if (!canReschedule(ctx.exam)) {
      restoreDragPreview(ctx);
      showSharedToast('error', 'Cannot reschedule examination',
        ctx.exam.status === 'published'
          ? 'The published schedule is locked because its date has passed or academic results have started.'
          : 'You are not authorized to change this examination schedule.');
      return;
    }
    if (pendingReschedule) restoreDragPreview(pendingReschedule);
    pendingReschedule = ctx;
    rescheduleBusy = false;

    var ex = ctx.exam;
    var modal = els('examRescheduleModal');
    if (!modal) return;

    els('exresExamName').textContent = ex.subject || ex.title || 'Examination';

    var classesWrap = els('exresExamClasses');
    if (classesWrap) {
      var classNames = Array.isArray(ex.classes) ? ex.classes : [];
      classesWrap.innerHTML = classNames.length
        ? classNames.map(function (c) { return '<span class="exed-class-pill">' + esc(c) + '</span>'; }).join('')
        : '<span class="exed-class-pill">Assigned Class</span>';
    }

    els('exresPrevDate').textContent = formatFullDate(ctx.sourceDate);
    els('exresNewDate').textContent = formatFullDate(ctx.targetDate);

    var dateInputWrap = els('exresDateInputWrap');
    var dateInput = els('exresDateInput');
    if (dateInputWrap && dateInput) {
      dateInput.value = ctx.targetDate || '';
      if (ctx.mode === 'picker') {
        dateInputWrap.classList.remove('hidden');
      } else {
        dateInputWrap.classList.add('hidden');
      }
    }

    var timeText = C.formatTimeRange(ex.start_time, ex.end_time) + ' \u2014 Time unchanged';
    if (ex.room_name) timeText += ' \u00B7 ' + C.shortRoomTitle(ex.room_name);
    els('exresTimeText').textContent = timeText;

    var approvalBox = els('exresApprovalNotice');
    var approvalText = els('exresApprovalText');
    if (approvalBox && approvalText) {
      if (requiresPrincipalReviewOnMove(ex)) {
        approvalText.textContent = 'Saving this date change will submit the examination for Principal review before it becomes official.';
        approvalBox.classList.remove('hidden');
      } else if (canEditPublishedSchedule(ex)) {
        approvalText.textContent = 'This correction is saved in place and remains published. Students see it on their next successful calendar load; no push or email notification is sent.';
        approvalBox.classList.remove('hidden');
      } else {
        approvalBox.classList.add('hidden');
      }
    }

    var saveBtn = resetRescheduleBusyUI();
    var cancelBtn = els('exresCancelBtn');
    updateRescheduleConflictBanner(ex, ctx.targetDate);

    modal.classList.remove('hidden');
    modal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('exres-modal-open');
    if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(modal);
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        modal.classList.add('is-open');
        var focusTarget = (ctx.mode === 'picker' && dateInput) ? dateInput : (saveBtn && !saveBtn.disabled ? saveBtn : cancelBtn);
        if (focusTarget) focusTarget.focus();
      });
    });
  }

  function closeRescheduleModal(restorePreview) {
    var modal = els('examRescheduleModal');
    var ctx = pendingReschedule;
    pendingReschedule = null;
    rescheduleBusy = false;
    resetRescheduleBusyUI();

    if (restorePreview && ctx) {
      restoreDragPreview(ctx);
    } else if (ctx && ctx.placeholder && ctx.placeholder.parentNode) {
      ctx.placeholder.parentNode.removeChild(ctx.placeholder);
    }

    if (!modal) return;
    modal.classList.remove('is-open');
    modal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('exres-modal-open');
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    setTimeout(function () {
      if (!modal.classList.contains('is-open')) modal.classList.add('hidden');
    }, reduced ? 0 : 210);
  }

  function syncLocalExam(saved) {
    if (!saved || !saved.id) return;
    var updated = false;
    exams = exams.map(function (item) {
      if (String(item.id) === String(saved.id)) {
        updated = true;
        return saved;
      }
      return item;
    });
    if (!updated) exams.push(saved);
    if (calendar && typeof calendar.updateExamLocal === 'function') {
      // If moved to a different month/year, navigate smoothly to that month
      var d = parseLocalDate(saved.exam_date);
      var st = calendar.getState ? calendar.getState() : null;
      if (d && st && (d.getMonth() !== st.selectedMonthIndex || d.getFullYear() !== st.selectedYear)) {
        calendar.updateExamLocal(saved);
        calendar.selectMonth(d.getMonth(), d.getFullYear());
      } else {
        calendar.updateExamLocal(saved);
      }
    } else if (calendar) {
      calendar.refresh();
    }
  }

  async function confirmRescheduleSave() {
    if (!pendingReschedule || rescheduleBusy) return;
    var ctx = pendingReschedule;
    var ex = ctx.exam;
    var targetDate = ctx.targetDate;
    var preErr = updateRescheduleConflictBanner(ex, targetDate);
    if (preErr) return;

    rescheduleBusy = true;
    var saveBtn = els('exresSaveBtn');
    var cancelBtn = els('exresCancelBtn');
    var saveLabel = els('exresSaveLabel');
    if (saveBtn) {
      saveBtn.disabled = true;
      saveBtn.setAttribute('aria-busy', 'true');
    }
    if (cancelBtn) cancelBtn.disabled = true;
    if (saveLabel) saveLabel.innerHTML = '<span class="exres-spinner" aria-hidden="true"></span><span>Saving\u2026</span>';

    var payload = {
      title: ex.title || '',
      subject_id: ex.subject_id,
      department_id: ex.department_id,
      class_ids: Array.isArray(ex.class_ids) ? ex.class_ids : [],
      exam_type: ex.exam_type,
      exam_date: targetDate,
      start_time: ex.start_time,
      end_time: ex.end_time,
      room_name: ex.room_name || '',
      instructions: ex.instructions || '',
      campus_id: ex.campus_id || '',
      campus_name: ex.campus_name || '',
      submit_for_review: false
    };

    try {
      var json = await api('/api/exams/simple/' + encodeURIComponent(ex.id) + '?portal=teacher', {
        method: 'PUT',
        body: JSON.stringify(payload)
      });
      var saved = (json.data && (json.data.exam || json.data)) || null;
      var prevDate = ctx.sourceDate;
      var prevStatus = ex.status;
      var undoAvailable = Boolean(json.undoAvailable);

      closeRescheduleModal(false);
      if (saved) syncLocalExam(saved);
      else if (calendar) calendar.refresh();

      var displayName = (saved && (saved.subject || saved.title)) || ex.subject || ex.title || 'Examination';
      var movedForReview = saved && saved.status === 'submitted' && prevStatus === 'approved';
      var correctedPublished = prevStatus === 'published' && saved && saved.status === 'published';
      var toastTitle = movedForReview ? 'Schedule change submitted for review'
        : (correctedPublished ? 'Published schedule updated' : 'Examination rescheduled');
      var toastDetail = movedForReview
        ? (displayName + ' proposed for ' + formatShortMonthDay(targetDate) + '.')
        : (displayName + ' moved to ' + formatShortMonthDay(targetDate) + (correctedPublished ? '. Students see the update on their next calendar load.' : '.'));

      var toastOpts = { duration: 5000, showCountdown: true };
      if (undoAvailable && saved && saved.id) {
        toastOpts.actionText = 'Undo';
        toastOpts.onAction = function () {
          api('/api/exams/simple/' + encodeURIComponent(saved.id) + '/undo-update?portal=teacher', { method: 'POST' })
            .then(function (uJson) {
              var restored = (uJson.data && (uJson.data.exam || uJson.data)) || null;
              if (restored) syncLocalExam(restored);
              else if (calendar) calendar.refresh();
              showSharedToast('success', 'Schedule restored', displayName + ' returned to ' + formatShortMonthDay(prevDate) + '.', { duration: 4000, showCountdown: true });
            })
            .catch(function (uErr) {
              if (calendar) calendar.refresh();
              showSharedToast('error', 'Could not undo reschedule', (uErr && uErr.message) || 'The undo window expired or the slot is no longer available.', { duration: 5500 });
            });
        };
      }
      showSharedToast('success', toastTitle, toastDetail, toastOpts);
    } catch (err) {
      rescheduleBusy = false;
      if (saveBtn) {
        saveBtn.disabled = false;
        saveBtn.removeAttribute('aria-busy');
      }
      if (cancelBtn) cancelBtn.disabled = false;
      if (saveLabel) saveLabel.textContent = 'Save Changes';

      var msg = (err && err.message) || 'Please try again.';
      // Restore the unsaved preview immediately so no card stays visually moved on failure
      restoreDragPreview(ctx);
      closeRescheduleModal(false);
      showSharedToast('error', 'Could not reschedule examination', msg, { duration: 6000 });
    }
  }

  // ── Pointer-based Drag-and-Drop Engine (Desktop Mouse + Controlled Mobile Touch) ──
  function clearDropHighlights(root) {
    if (!root) return;
    Array.prototype.forEach.call(root.querySelectorAll('.exam-date-row.is-drop-target, .exam-date-row.is-drop-invalid'), function (row) {
      row.classList.remove('is-drop-target', 'is-drop-invalid');
      var ind = row.querySelector('.exam-drop-indicator');
      if (ind) ind.remove();
    });
  }

  function initCardDrag(root, getExam) {
    Array.prototype.forEach.call(root.querySelectorAll('.exam-card[data-draggable="true"]'), function (card) {
      card.addEventListener('pointerdown', function (downEvt) {
        if (activeDrag || pendingReschedule) return;
        if (downEvt.pointerType === 'mouse' && downEvt.button !== 0) return;

        var isHandle = Boolean(downEvt.target.closest('[data-exam-drag-handle]'));
        // Never hijack buttons/menus/links except our drag handle
        if (!isHandle && downEvt.target.closest('button, a, input, select, textarea')) return;

        var examId = card.getAttribute('data-exam-id');
        var exam = getExam(examId);
        if (!exam || !canReschedule(exam)) return;

        var pointerId = downEvt.pointerId;
        var isTouch = downEvt.pointerType === 'touch';
        var startX = downEvt.clientX;
        var startY = downEvt.clientY;
        var lastX = startX;
        var lastY = startY;
        var started = false;
        var cancelled = false;
        var holdTimer = null;
        var scrollRaf = null;
        var ghost = null;
        var placeholder = null;
        var offsetX = 0;
        var offsetY = 0;
        var hoveredRow = null;
        var hoveredValid = false;

        function cleanupListeners() {
          if (holdTimer) { clearTimeout(holdTimer); holdTimer = null; }
          if (scrollRaf) { cancelAnimationFrame(scrollRaf); scrollRaf = null; }
          window.removeEventListener('pointermove', onMove, true);
          window.removeEventListener('pointerup', onUp, true);
          window.removeEventListener('pointercancel', onCancel, true);
          window.removeEventListener('keydown', onKeyDown, true);
        }

        function runAutoScroll() {
          if (!started || cancelled) return;
          var edge = 76;
          var vh = window.innerHeight || 800;
          var dy = 0;
          if (lastY < edge) {
            dy = -Math.ceil(((edge - lastY) / edge) * 14);
          } else if (lastY > vh - edge) {
            dy = Math.ceil(((lastY - (vh - edge)) / edge) * 14);
          }
          if (dy !== 0) {
            window.scrollBy(0, dy);
            updateDropTarget(lastX, lastY);
          }
          scrollRaf = requestAnimationFrame(runAutoScroll);
        }

        function updateDropTarget(cx, cy) {
          var hits = document.elementsFromPoint ? document.elementsFromPoint(cx, cy) : [];
          var row = null;
          for (var hi = 0; hi < hits.length; hi++) {
            var candidate = hits[hi].closest ? hits[hi].closest('.exam-date-row[data-date]') : null;
            if (candidate) { row = candidate; break; }
          }
          if (row === hoveredRow) return;
          clearDropHighlights(root);
          hoveredRow = row;
          hoveredValid = false;
          if (!row) return;

          var dStr = row.getAttribute('data-date');
          var isWknd = row.getAttribute('data-weekend') === 'true';
          if (dStr === exam.exam_date) {
            hoveredValid = false;
            return;
          }
          if (isValidDropDate(dStr, isWknd, exam)) {
            hoveredValid = true;
            row.classList.add('is-drop-target');
            var contentCol = row.querySelector('.exam-content-col');
            if (contentCol && !contentCol.querySelector('.exam-drop-indicator')) {
              var hint = document.createElement('div');
              hint.className = 'exam-drop-indicator';
              hint.textContent = 'Drop here \u00B7 ' + formatShortMonthDay(dStr);
              contentCol.appendChild(hint);
            }
          } else {
            row.classList.add('is-drop-invalid');
          }
        }

        function beginDrag() {
          if (started || cancelled) return;
          started = true;
          activeDrag = { examId: examId };
          closeCardPopover();

          var rect = card.getBoundingClientRect();
          offsetX = startX - rect.left;
          offsetY = startY - rect.top;

          placeholder = document.createElement('div');
          placeholder.className = 'exam-drag-placeholder';
          placeholder.style.width = rect.width + 'px';
          placeholder.style.height = rect.height + 'px';
          card.parentNode.insertBefore(placeholder, card);
          card.classList.add('is-drag-origin-hidden');

          ghost = card.cloneNode(true);
          ghost.classList.remove('is-drag-origin-hidden');
          ghost.classList.add('exam-drag-ghost');
          ghost.style.width = rect.width + 'px';
          ghost.style.height = rect.height + 'px';
          ghost.style.left = (lastX - offsetX) + 'px';
          ghost.style.top = (lastY - offsetY) + 'px';
          (els('examsWorkspace') || document.body).appendChild(ghost);
          document.body.classList.add('exam-dnd-active');

          if (isTouch && navigator.vibrate) {
            try { navigator.vibrate(15); } catch (e) {}
          }
          updateDropTarget(lastX, lastY);
          scrollRaf = requestAnimationFrame(runAutoScroll);
        }

        function finishReturnToOrigin() {
          clearDropHighlights(root);
          document.body.classList.remove('exam-dnd-active');
          activeDrag = null;
          if (!ghost || !placeholder) {
            card.classList.remove('is-drag-origin-hidden');
            return;
          }
          var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
          var targetRect = placeholder.getBoundingClientRect();
          if (reduced) {
            if (ghost.parentNode) ghost.parentNode.removeChild(ghost);
            if (placeholder.parentNode) placeholder.parentNode.removeChild(placeholder);
            card.classList.remove('is-drag-origin-hidden');
            return;
          }
          ghost.classList.add('is-returning');
          ghost.style.left = targetRect.left + 'px';
          ghost.style.top = targetRect.top + 'px';
          setTimeout(function () {
            if (ghost && ghost.parentNode) ghost.parentNode.removeChild(ghost);
            if (placeholder && placeholder.parentNode) placeholder.parentNode.removeChild(placeholder);
            card.classList.remove('is-drag-origin-hidden');
          }, 270);
        }

        function onMove(moveEvt) {
          if (moveEvt.pointerId !== pointerId || cancelled) return;
          lastX = moveEvt.clientX;
          lastY = moveEvt.clientY;
          var dist = Math.hypot(lastX - startX, lastY - startY);

          if (!started) {
            if (isTouch && !isHandle) {
              // Normal vertical scroll gesture on card body cancels long-press candidate
              if (dist > 8) {
                cancelled = true;
                cleanupListeners();
              }
              return;
            }
            if (dist >= 6) {
              if (holdTimer) { clearTimeout(holdTimer); holdTimer = null; }
              beginDrag();
            } else {
              return;
            }
          }

          if (moveEvt.cancelable) moveEvt.preventDefault();
          if (ghost) {
            ghost.style.left = (lastX - offsetX) + 'px';
            ghost.style.top = (lastY - offsetY) + 'px';
          }
          updateDropTarget(lastX, lastY);
        }

        function onUp(upEvt) {
          if (upEvt.pointerId !== pointerId) return;
          cleanupListeners();
          if (!started) return;

          card.dataset.justDragged = 'true';
          setTimeout(function () { delete card.dataset.justDragged; }, 280);

          var targetDate = hoveredRow ? hoveredRow.getAttribute('data-date') : null;
          if (hoveredRow && hoveredValid && targetDate && targetDate !== exam.exam_date) {
            // Place unsaved visual preview in destination date row and open Confirmation Modal
            clearDropHighlights(root);
            document.body.classList.remove('exam-dnd-active');
            activeDrag = null;
            if (ghost && ghost.parentNode) ghost.parentNode.removeChild(ghost);

            var originParent = card.parentNode;
            var originNextSibling = card.nextSibling;
            var destCol = hoveredRow.querySelector('.exam-content-col');
            var destGrid = destCol ? destCol.querySelector('.exam-cards-grid') : null;
            var createdDestGrid = null;
            var hiddenCalmText = null;
            if (!destGrid && destCol) {
              hiddenCalmText = destCol.querySelector('.exam-calm-text');
              if (hiddenCalmText) hiddenCalmText.classList.add('hidden');
              destGrid = document.createElement('div');
              destGrid.className = 'exam-cards-grid';
              destCol.insertBefore(destGrid, destCol.firstChild);
              createdDestGrid = destGrid;
            }

            card.classList.remove('is-drag-origin-hidden');
            card.classList.add('is-reschedule-preview');
            var foot = card.querySelector('.exam-card-foot');
            if (foot && !foot.querySelector('.exam-preview-pill')) {
              var pill = document.createElement('span');
              pill.className = 'exam-preview-pill';
              pill.textContent = 'Unsaved move';
              foot.appendChild(pill);
            }
            if (destGrid) destGrid.appendChild(card);

            openRescheduleModal({
              exam: exam,
              sourceDate: exam.exam_date,
              targetDate: targetDate,
              mode: 'drag',
              card: card,
              placeholder: placeholder,
              originParent: originParent,
              originNextSibling: originNextSibling,
              destRow: hoveredRow,
              createdDestGrid: createdDestGrid,
              hiddenCalmText: hiddenCalmText
            });
          } else {
            finishReturnToOrigin();
          }
        }

        function onCancel(cancelEvt) {
          if (cancelEvt.pointerId !== pointerId) return;
          cancelled = true;
          cleanupListeners();
          if (started) finishReturnToOrigin();
        }

        function onKeyDown(kEvt) {
          if (kEvt.key === 'Escape' && started) {
            cancelled = true;
            cleanupListeners();
            finishReturnToOrigin();
          }
        }

        if (isTouch) {
          holdTimer = setTimeout(beginDrag, isHandle ? 100 : 420);
        }
        window.addEventListener('pointermove', onMove, { capture: true, passive: false });
        window.addEventListener('pointerup', onUp, true);
        window.addEventListener('pointercancel', onCancel, true);
        window.addEventListener('keydown', onKeyDown, true);
      });
    });
  }

  // ── Card interactions ──
  function bindCardActions(root, getExam) {
    Array.prototype.forEach.call(root.querySelectorAll('[data-exam-edit]'), function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        closeCardPopover();
        var exam = getExam(btn.getAttribute('data-exam-edit'));
        if (exam) window.openExamEditor('edit', exam);
      });
    });
    Array.prototype.forEach.call(root.querySelectorAll('[data-exam-delete]'), function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        closeCardPopover();
        var exam = getExam(btn.getAttribute('data-exam-delete'));
        if (!exam) return;
        editingExam = exam;
        editorMode = 'edit';
        window.examDangerAction();
      });
    });
    Array.prototype.forEach.call(root.querySelectorAll('[data-exam-menu]'), function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        var exam = getExam(btn.getAttribute('data-exam-menu'));
        if (exam) openCardPopover(btn, exam);
      });
    });
    initCardDrag(root, getExam);
  }

  // ── Initialization ──
  document.addEventListener('DOMContentLoaded', function () {
    calendar = C.create({
      els: {
        filters: {
          dept: document.getElementById('examDeptFilter'),
          klass: document.getElementById('examClassFilter'),
          subject: document.getElementById('examSubjectFilter'),
          type: document.getElementById('examTypeFilter'),
          status: document.getElementById('examStatusFilter')
        },
        searchInput: document.getElementById('examSearchInput'),
        searchClearBtn: document.getElementById('examSearchClearBtn'),
        prevMonthBtn: document.getElementById('examPrevMonthBtn'),
        nextMonthBtn: document.getElementById('examNextMonthBtn'),
        activeMonthLabel: document.getElementById('examActiveMonthLabel'),
        yearSelect: document.getElementById('examYearSelect'),
        todayBtn: document.getElementById('examTodayBtn'),
        monthScroll: document.getElementById('examMonthScroll'),
        scheduleContainer: document.getElementById('examScheduleContainer')
      },
      load: loadTeacherData,
      renderCard: teacherCard,
      bindCardActions: bindCardActions,
      onCardClick: function (exam) {
        window.openExamEditor('edit', exam);
      },
      onDateAdd: function (dateStr) {
        window.openExamEditor('create', null, dateStr);
      },
      canAdd: function (dateStr, isWeekend) {
        if (isWeekend) return false;
        // No add button on past dates.
        var today = new Date();
        var d = new Date(dateStr + 'T00:00:00');
        d.setHours(0, 0, 0, 0);
        var t = new Date();
        t.setHours(0, 0, 0, 0);
        return d >= t;
      },
      statusOptions: [
        { value: 'draft', label: 'Draft' },
        { value: 'submitted', label: 'Pending Review' },
        { value: 'approved', label: 'Approved' },
        { value: 'published', label: 'Published' },
        { value: 'needs_correction', label: 'Changes Requested' },
        { value: 'rejected', label: 'Rejected' },
        { value: 'cancelled', label: 'Cancelled' },
        { value: 'results_processing', label: 'Results Processing' },
        { value: 'results_published', label: 'Results Published' }
      ],
      statusFilterFn: function (ex, value) {
        return String(ex.status || '') === value;
      },
      emptyText: 'No examinations scheduled',
      weekendText: 'Weekend',
      allDeptLabel: 'All Departments',
      alwaysShowFilters: true,
      // Teacher Examinations must open at the top; only the explicit Today
      // button may scroll the page to the current day's row.
      autoScrollToday: false
    });

    var subjEl = els('exedSubject');
    if (subjEl) {
      subjEl.addEventListener('change', function () {
        var checked = [];
        document.querySelectorAll('#exedClassList input[type=checkbox]:checked').forEach(function (cb) {
          checked.push(cb.value);
        });
        renderClassChips(checked);
      });
    }

    var attInput = els('exedAttachmentInput');
    if (attInput) {
      attInput.addEventListener('change', function () {
        var file = attInput.files && attInput.files[0];
        attInput.value = '';
        if (!file) return;
        var ext = (file.name.split('.').pop() || '').toLowerCase();
        if (['pdf', 'png', 'jpg', 'jpeg', 'webp'].indexOf(ext) === -1) {
          showEditorError('Unsupported attachment format. Please select a PDF or image file.');
          return;
        }
        if (file.size > 10 * 1024 * 1024) {
          showEditorError('Attachment exceeds the 10 MB limit.');
          return;
        }
        if (editorMode === 'edit' && editingExam && isEditable(editingExam)) {
          var fd = new FormData();
          fd.append('file', file);
          fetch('/api/exams/simple/' + encodeURIComponent(editingExam.id) + '/attachments', {
            method: 'POST',
            headers: getAuthHeaders(),
            body: fd
          })
            .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
            .then(function (res) {
              if (!res.ok || !res.j.success) throw new Error((res.j && res.j.error) || 'Upload failed.');
              editingExam = res.j.data;
              renderAttachmentsList();
              if (calendar) calendar.refresh();
              if (window.toast) window.toast('Attachment added.', 'success');
            })
            .catch(function (err) { showEditorError(err.message || 'Could not upload attachment.'); });
        } else {
          stagedAttachments.push(file);
          renderAttachmentsList();
        }
      });
    }

    // Wire Rescheduling Confirmation Modal & Popover dismissal
    var resModal = els('examRescheduleModal');
    var resCloseBtn = els('exresCloseBtn');
    var resCancelBtn = els('exresCancelBtn');
    var resSaveBtn = els('exresSaveBtn');
    var resDateInput = els('exresDateInput');
    if (resCloseBtn) resCloseBtn.addEventListener('click', function () { if (!rescheduleBusy) closeRescheduleModal(true); });
    if (resCancelBtn) resCancelBtn.addEventListener('click', function () { if (!rescheduleBusy) closeRescheduleModal(true); });
    if (resSaveBtn) resSaveBtn.addEventListener('click', confirmRescheduleSave);
    if (resModal) {
      resModal.addEventListener('click', function (e) {
        if (e.target === resModal && !rescheduleBusy) closeRescheduleModal(true);
      });
    }
    if (resDateInput) {
      resDateInput.addEventListener('change', function () {
        if (!pendingReschedule) return;
        pendingReschedule.targetDate = this.value;
        els('exresNewDate').textContent = formatFullDate(this.value);
        updateRescheduleConflictBanner(pendingReschedule.exam, this.value);
      });
    }
    document.addEventListener('click', function (e) {
      if (openPopoverEl && !openPopoverEl.contains(e.target) && !e.target.closest('[data-exam-menu]')) {
        closeCardPopover();
      }
    });
    window.addEventListener('scroll', closeCardPopover);

    // Keep overlay/backdrop synchronized across viewport resizes & Escape key
    window.addEventListener('resize', function () {
      closeCardPopover();
      if (editorMode) syncOverlayChrome(true);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        if (openPopoverEl) { closeCardPopover(); return; }
        if (pendingReschedule && !rescheduleBusy) { closeRescheduleModal(true); return; }
        if (editorMode && !editorBusy) window.closeExamEditor();
      }
    });

    calendar.refresh();
  });

  function todayStr() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

})(window, document);
