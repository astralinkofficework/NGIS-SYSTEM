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
    var editable = isEditable(ex);
    var deletable = canDelete(ex);

    return (
      '<article class="exam-card" data-exam-id="' + h.esc(ex.id) + '" data-subject-color="' + h.esc(color) + '">' +
        '<div class="exam-card-head">' +
          '<span class="exam-card-room-square">' + h.esc(ex.room_badge || 'TBA') + '</span>' +
          '<div class="exam-card-head-meta">' +
            '<div class="exam-card-room-name">' + h.esc(h.shortRoomTitle(ex.room_name)) + '</div>' +
            '<div class="exam-card-time">' + h.esc(h.formatTimeRange(ex.start_time, ex.end_time)) + '</div>' +
          '</div>' +
          '<button type="button" class="exam-card-menu" data-exam-menu="' + h.esc(ex.id) + '" aria-label="Manage examination: ' + h.esc(ex.title) + '">' +
            h.iconHtml('more', 16) +
          '</button>' +
        '</div>' +
        '<div class="exam-card-inner-white">' +
          '<span class="exam-card-subject-icon" aria-hidden="true">' + h.iconHtml(iconName, 18) + '</span>' +
          '<div class="exam-card-subject-text">' +
            '<h3 class="exam-card-subject-title">' + h.esc(ex.subject || ex.title) + '</h3>' +
            '<div class="exam-card-subject-sub">' + h.esc(classText + ' \u00B7 ' + deptText + ' \u00B7 ' + (ex.exam_type_label || '')) + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="exam-card-foot">' +
          statusBadge(ex) +
          '<span class="exam-card-foot-actions">' +
            (editable ? '<button type="button" class="exam-card-action-btn" data-exam-edit="' + h.esc(ex.id) + '" aria-label="Edit examination: ' + h.esc(ex.title) + '">' + h.iconHtml('edit', 15) + '</button>' : '') +
            (deletable ? '<button type="button" class="exam-card-action-btn is-danger" data-exam-delete="' + h.esc(ex.id) + '" aria-label="Delete examination: ' + h.esc(ex.title) + '">' + h.iconHtml('delete', 15) + '</button>' : '') +
          '</span>' +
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

  // ── On-demand editor panel (AGENTS.md Teacher Portal Rule 9) ──
  function els(id) { return document.getElementById(id); }

  window.openExamEditor = function (mode, exam, presetDate) {
    if (editorBusy) return;
    if (!guardUnsavedChanges()) return;
    if (!editorMode && window.innerWidth < 1024) {
      savedScrollY = window.scrollY || 0;
    }
    editorMode = mode;
    editingExam = (mode === 'edit' && exam) ? exam : null;
    stagedAttachments = [];

    populateEditorForm(presetDate);
    renderEditorChrome();

    var panel = els('examEditorPanel');
    panel.classList.remove('hidden');
    panel.classList.add('panel-open', 'panel-hidden-init', 'flex');
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { panel.classList.remove('panel-hidden-init'); });
    });
    var layout = els('examsMainLayout');
    if (layout) layout.classList.add('panel-open-layout');
    if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(panel);
    markSelectedCard();
    renderScheduleRefresh();
  };

  window.closeExamEditor = function (force) {
    if (!force && !guardUnsavedChanges()) return;
    var wasMobile = window.innerWidth < 1024;
    var panel = els('examEditorPanel');
    if (!panel || panel.classList.contains('hidden')) {
      editorMode = null;
      editingExam = null;
      stagedAttachments = [];
      return;
    }
    panel.classList.add('panel-hidden-init');
    setTimeout(function () {
      panel.classList.add('hidden');
      panel.classList.remove('panel-open', 'panel-hidden-init', 'flex');
      if (wasMobile && savedScrollY) {
        window.scrollTo(0, savedScrollY);
        savedScrollY = 0;
      }
    }, 200);
    editorMode = null;
    editingExam = null;
    stagedAttachments = [];
    var layout = els('examsMainLayout');
    if (layout) layout.classList.remove('panel-open-layout');
    markSelectedCard();
    renderScheduleRefresh();
  };

  function guardUnsavedChanges() {
    if (editorBusy || !editorMode) return true;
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
      // If the subject is outside the assignment list (e.g. legacy record), keep it visible.
      if (ex.subject_id && !subjectMap[ex.subject_id]) {
        var opt = document.createElement('option');
        opt.value = ex.subject_id;
        opt.textContent = ex.subject || ex.subject_id;
        subjectSel.appendChild(opt);
        subjectSel.value = ex.subject_id;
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
    // Keep legacy classes that are already on the record.
    if (editingExam) {
      (editingExam.class_ids || []).forEach(function (cid) {
        if (classIds.indexOf(cid) === -1 && classMap[cid]) classIds.push(cid);
      });
    }
    if (classIds.length === 0) {
      wrap.innerHTML = '<span class="text-[11px] text-slate-400">Select a subject to see your assigned classes.</span>';
      return;
    }
    wrap.innerHTML = classIds.map(function (cid) {
      var checked = (selectedIds || []).indexOf(cid) !== -1;
      return '<label class="exed-class-chip' + (checked ? ' is-checked' : '') + '">' +
        '<input type="checkbox" value="' + esc(cid) + '"' + (checked ? ' checked' : '') + '> ' +
        esc(classMap[cid] || cid) + '</label>';
    }).join('');
    Array.prototype.forEach.call(wrap.querySelectorAll('input[type=checkbox]'), function (cb) {
      cb.addEventListener('change', function () {
        cb.closest('.exed-class-chip').classList.toggle('is-checked', cb.checked);
      });
    });
  }

  function updateFieldLocks() {
    var ex = editingExam;
    var viewOnly = editorMode === 'edit' && ex && !isEditable(ex);
    ['exedTitle', 'exedSubject', 'exedClassList', 'exedDepartment', 'exedType', 'exedDate',
     'exedStart', 'exedEnd', 'exedRoom', 'exedInstructions'].forEach(function (id) {
      var el = els(id);
      if (!el) return;
      if (id === 'exedClassList') {
        el.querySelectorAll('input[type=checkbox]').forEach(function (cb) { cb.disabled = viewOnly; });
      } else {
        el.disabled = viewOnly;
      }
    });
    var attBtn = els('exedAttachmentBtn');
    if (attBtn) attBtn.disabled = viewOnly;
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
      html += '<div class="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg bg-[#F7F9F7] border border-[#DCE5DF] text-xs">' +
        '<a href="' + esc(att.view_url || '#') + '" target="_blank" class="truncate text-[#176B45] hover:underline flex items-center gap-1.5">' +
          C.iconHtml('documents', 13) + '<span>' + esc(att.name) + '</span>' +
        '</a>' +
        (editable ? '<button type="button" data-remove-att="' + esc(att.name) + '" class="text-slate-400 hover:text-[#C62828] p-0.5" aria-label="Remove attachment">' + C.iconHtml('close', 13) + '</button>' : '') +
      '</div>';
    });
    stagedAttachments.forEach(function (f, i) {
      html += '<div class="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg bg-[#E8F3ED] border border-[#BEE2CE] text-xs">' +
        '<span class="truncate text-[#176B45] flex items-center gap-1.5">' + C.iconHtml('documents', 13) + '<span>' + esc(f.name) + ' (ready)</span></span>' +
        '<button type="button" data-remove-staged-att="' + i + '" class="text-slate-500 hover:text-[#C62828] p-0.5" aria-label="Remove staged attachment">' + C.iconHtml('close', 13) + '</button>' +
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
    var statusBlock = els('exedStatusBlock');
    var feedbackBox = els('exedFeedbackBox');
    var secondary = els('exedSecondaryBtn');
    var danger = els('exedDangerBtn');
    var cancel = els('exedCancelBtn');
    var submitText = els('exedSubmitText');
    var draftText = els('exedDraftText');

    if (editorMode === 'create') {
      title.textContent = 'Create Examination';
      statusBlock.classList.add('hidden');
      secondary.classList.add('hidden');
      danger.classList.add('hidden');
      cancel.classList.add('hidden');
      submitText.textContent = 'Submit for Approval';
      draftText.textContent = 'Save as Draft';
    } else if (ex) {
      title.textContent = 'Edit Examination';
      statusBlock.classList.remove('hidden');
      els('exedStatusBadge').innerHTML = statusBadge(ex);
      var note = ex.correction_notes || '';
      if (note && (ex.status === 'needs_correction' || ex.status === 'rejected')) {
        feedbackBox.classList.remove('hidden');
        feedbackBox.textContent = 'Principal feedback: ' + note;
      } else {
        feedbackBox.classList.add('hidden');
      }
      secondary.classList.remove('hidden');
      els('exedSecondaryText').textContent = 'Duplicate';
      // Draft-like records can be deleted; submitted/published cannot.
      if (canDelete(ex)) {
        danger.classList.remove('hidden');
        danger.classList.remove('hidden');
        els('exedDangerText').textContent = ex.status === 'draft' ? 'Delete Draft' : 'Delete Record';
      } else {
        danger.classList.add('hidden');
      }
      if (ex.status === 'submitted' || ex.status === 'draft' || ex.status === 'needs_correction' || ex.status === 'approved') {
        cancel.classList.remove('hidden');
      } else {
        cancel.classList.add('hidden');
      }
      var editable = isEditable(ex);
      submitText.textContent = editable ? 'Submit for Approval' : 'View Only';
      draftText.textContent = editable ? 'Save Changes' : 'View Only';
      els('exedSubmitBtn').disabled = !editable;
      els('exedDraftBtn').disabled = !editable;
    }
    lastSavedSnapshot = formSnapshot();
  }

  // ── Contextual secondary / danger actions ──
  window.examSecondaryAction = function () {
    if (editorMode === 'edit' && editingExam) {
      // Duplicate: open a fresh create form prefilled from this record.
      var src = editingExam;
      window.closeExamEditor(true);
      editorMode = 'create';
      editingExam = null;
      populateEditorForm(src.exam_date);
      renderEditorChrome();
      var panel = els('examEditorPanel');
      panel.classList.remove('hidden');
      panel.classList.add('panel-open', 'panel-hidden-init', 'flex');
      requestAnimationFrame(function () {
        requestAnimationFrame(function () { panel.classList.remove('panel-hidden-init'); });
      });
      // Prefill duplicated values.
      if (els('exedTitle')) els('exedTitle').value = src.title ? (src.title + ' (Copy)') : '';
      els('exedSubject').value = src.subject_id || '';
      renderClassChips(src.class_ids || []);
      els('exedDepartment').value = src.department_id || '';
      els('exedType').value = src.exam_type || '';
      els('exedDate').value = src.exam_date || '';
      els('exedStart').value = src.start_time || '';
      els('exedEnd').value = src.end_time || '';
      els('exedRoom').value = src.room_name || '';
      els('exedInstructions').value = src.instructions || '';
      lastSavedSnapshot = formSnapshot();
      updateFieldLocks();
      if (window.toast) window.toast('Duplicated from ' + (src.subject || 'examination') + ' — review and save.', 'info');
    }
  };

  window.examDangerAction = function () {
    if (!editingExam || editorBusy) return;
    var ex = editingExam;
    if (!window.confirm('Delete "' + (ex.title || 'this examination') + '"? You can undo within five seconds.')) return;
    editorBusy = true;
    setBusy(true, 'Deleting…');
    api('/api/exams/' + encodeURIComponent(ex.id), { method: 'DELETE' })
      .then(function () {
        editorBusy = false;
        setBusy(false);
        window.closeExamEditor(true);
        if (window.toast) window.toast('Examination deleted.', 'success');
        if (window.NGISUndo) {
          window.NGISUndo.begin({
            title: 'Examination deleted',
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

  // ── Card interactions ──
  function bindCardActions(root, getExam) {
    Array.prototype.forEach.call(root.querySelectorAll('[data-exam-edit]'), function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        var exam = getExam(btn.getAttribute('data-exam-edit'));
        if (exam) window.openExamEditor('edit', exam);
      });
    });
    Array.prototype.forEach.call(root.querySelectorAll('[data-exam-delete]'), function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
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
        if (exam) window.openExamEditor('edit', exam);
      });
    });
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
      alwaysShowFilters: true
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

    calendar.refresh();
  });

  function todayStr() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

})(window, document);
