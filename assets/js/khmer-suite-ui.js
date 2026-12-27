/* ============================================================================
   Khmer School Admin Suite — UI renderer
   Complete Timetable Management Replacement for Cambodian Schools
   Three-Step Workflow:
     STEP 1 — Data Entry & Academic Setup
     STEP 2 — Teacher–Class Assignment
     STEP 3 — Timetable Builder & Publishing
   ========================================================================== */
(function (global) {
  'use strict';

  var D = global.KSData, E = global.KSEngine;
  var MODULE = global.KS_MODULE || 'builder';
  var ROLE = (global.PAGE && global.PAGE.role) || 'principal';
  var root = null;
  var ctx = { state: null, stats: null, grid: {} };
  var ui = E.ui || {};

  var local = {
    selectedClass: ui.selectedClass || 'class_7A',
    selectedTeacherId: 't_K1',
    selectedChip: null,
    viewMode: 'class', // 'class' | 'teacher' | 'school'
    modeTab: ui.modeTab || 'start',
    preview: false,
    modal: null,
    quickEditKey: null,
    highlightSlotKey: null,
    selectedMobileDay: 'ច័ន្ទ',
    lastSavedAt: null,
    aiProposal: null,
    viewer: { week: ui.week || 21, day: ui.day || D.DAYS[0], period: ui.period || 'ព្រឹក|1', q: '' },
    // Step 1 Data Entry sub-tabs: 'teachers' | 'details' | 'grades' | 'subjects' | 'classes' | 'import' | 'unavail'
    dataTab: 'teachers',
    selectedGrade: 7,
    activeCell: { row: 0, col: 1 },
    teacherFilterSubject: 'all',
    teacherSearchQ: '',
    assignmentSubjectId: null,
    toastTimer: [],
    showAllTeachers: false,
    classSetupExpanded: false
  };

  var rafPending = false;

  var MODULES = [
    { id: 'wizard',   n: '1', label: 'Teacher Assignments', sub: 'Workload & Allocation', file: ROLE + '-teacher-class-assignment.html' },
    { id: 'builder',  n: '2', label: 'Timetable Builder',   sub: 'Schedule & Publish',    file: ROLE + '-timetable-builder.html' },
    { id: 'viewer',   n: '', label: 'Timetables Matrix',   sub: 'School Overview',       file: ROLE + '-timetables.html' },
    { id: 'subjects', n: '', label: 'Curriculum Subjects', sub: 'Catalog & Hours',      file: ROLE + '-subjects.html' }
  ].filter(function (m) {
    // Only link modules that actually exist for the current role.
    if (m.id === 'viewer' && ROLE === 'principal') return false;
    if (m.id === 'builder' && ROLE === 'admin') return false;
    if (m.id === 'subjects' && ROLE === 'principal') return false;
    return true;
  });

  function esc(v) {
    return String(v == null ? '' : v)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function confirmModal(opts, onYes) {
    if (global.NGISKit && typeof global.NGISKit.confirmAction === 'function') {
      global.NGISKit.confirmAction({
        title: opts.title,
        description: opts.description,
        consequence: opts.consequence || '',
        confirmLabel: opts.confirmLabel || 'Confirm',
        cancelLabel: opts.cancelLabel || 'Cancel',
        isDestructive: !!opts.isDestructive,
        onConfirm: onYes
      });
      return;
    }
    var bd = document.createElement('div');
    bd.className = 'ngis-modal-backdrop open';
    bd.setAttribute('role', 'dialog');
    bd.setAttribute('aria-modal', 'true');
    bd.innerHTML =
      '<div class="ngis-modal-box">' +
        '<h3 class="ngis-confirm-title">' + esc(opts.title || 'Confirm action') + '</h3>' +
        '<p class="ngis-confirm-desc">' + esc(opts.description || '') + (opts.consequence ? '<br>' + esc(opts.consequence) : '') + '</p>' +
        '<div class="ngis-confirm-actions">' +
          '<button type="button" class="ngis-btn ngis-btn-secondary" data-cm="cancel">' + esc(opts.cancelLabel || 'Cancel') + '</button>' +
          '<button type="button" class="ngis-btn ' + (opts.isDestructive ? 'ngis-btn-danger' : 'ngis-btn-primary') + '" data-cm="ok">' + esc(opts.confirmLabel || 'Confirm') + '</button>' +
        '</div>' +
      '</div>';
    document.body.appendChild(bd);
    function close() { if (bd.parentNode) bd.parentNode.removeChild(bd); }
    bd.querySelector('[data-cm="cancel"]').onclick = close;
    bd.querySelector('[data-cm="ok"]').onclick = function () { close(); if (typeof onYes === 'function') onYes(); };
    bd.onclick = function (ev) { if (ev.target === bd) close(); };
  }
  function kh(v) { return D.kh(v); }
  function clsMap(state) {
    var m = {}; (state.classes || []).forEach(function (c) { m[c.id] = c.display; }); return m;
  }
  function colorOf(state, subjectId) {
    var s = (E.index().subjects || {})[subjectId]; return s ? s.color : '#E5E7EB';
  }
  function persistUI() {
    E.setUI({
      selectedClass: local.selectedClass, modeTab: local.modeTab,
      week: local.viewer.week, day: local.viewer.day, period: local.viewer.period
    });
  }

  /* ── 1. Master 3-Step Horizontal Workflow Stepper ───────────────────────── */

  function workflowStepperHtml() {
    return '';
  }

  function headHtml() {
    var inst = ctx.state.institution || {};
    var schoolName = inst.name_en || 'New Generation International School';
    return '<div class="ks-head">' +
      '<div class="ks-head-left">' +
        '<div class="ks-mark">⌘</div>' +
        '<div class="ks-institution">' +
          '<span style="font-size:15px;font-weight:500;color:var(--ks-text,#1F2937)">' + esc(schoolName) + '</span>' +
          '<div class="ks-head-meta">' +
            '<span class="ks-tag">' + esc(inst.academic_year || 'Academic Year 2026-2027') + '</span>' +
            '<span class="ks-tag accent">' + esc(inst.package || 'Official Master Timetable') + '</span>' +
            '<span class="ks-tag">' + kh(ctx.state.classes.length) + ' Classes · ' + kh(ctx.state.subjects.length) + ' Subjects · ' + kh(ctx.state.teachers.length) + ' Teachers</span>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">' +
        '<a href="' + ROLE + '-timetables.html" class="ks-btn sm' + (MODULE === 'viewer' ? ' primary' : '') + '">View School Matrix</a>' +
        commonActionsHtml() +
      '</div>' +
    '</div>';
  }

  /* ── Executive page chrome ────────────────────────────────────────────────
     Restores the title / KPI / module-navigation sections that were dropped
     when the builder moved to the Tailwind grid.  Everything here is derived
     from live state and uses the NGIS master design tokens (khmer-suite.css).
     ------------------------------------------------------------------------- */
  var PAGE_META = {
    wizard:   { eyebrow: 'MODULE 01 · TEACHER ASSIGNMENTS',     title: 'Teacher Assignments',    kh: 'ទាត់ថ្នាក់' },
    builder:  { eyebrow: 'MODULE 02 · TIMETABLE MANAGEMENT',     title: 'Timetable Builder',      kh: 'ការវិភាគ' },
    viewer:   { eyebrow: 'MODULE 03 · SCHOOL-WIDE MATRIX',        title: 'Timetables Matrix',     kh: 'តារាងម៉ោង' },
    subjects: { eyebrow: 'MODULE 04 · CURRICULUM',                title: 'Curriculum Subjects',   kh: 'មុខវិជ្ជា' },
    records:  { eyebrow: 'MODULE 05 · STAFF & STUDENT RECORDS',   title: 'Staff & Student Records', kh: 'ព័ត៌មាន' }
  };

  /* The seed stores the academic year in Khmer; show the same "AY 2026-2027"
     style used by the other NGIS executive headers. */
  function academicYearLabel(inst) {
    var raw = String((inst && inst.academic_year) || '').replace(/[\u17E0-\u17E9]/g, function (c) {
      return String(c.charCodeAt(0) - 0x17E0);
    });
    var m = raw.match(/(20\d{2})\s*[-–]\s*(20\d{2})/);
    return m ? 'AY ' + m[1] + '–' + m[2] : 'AY 2026–2027';
  }

  // Sticky-bar save/publication status chip, driven by the engine's save state.
  function saveStatusChipHtml(saveStatus, lastSavedAt) {
    var savedTime = lastSavedAt;
    if (!savedTime && ctx && ctx.state && ctx.state.updated_at) {
      try {
        savedTime = new Date(ctx.state.updated_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      } catch (e) {}
    }
    var map = {
      saved:     { icon: 'check_circle', tone: 'text-emerald-700 bg-emerald-50 border-emerald-200/60', label: savedTime ? 'Saved ' + savedTime : 'Saved' },
      dirty:     { icon: 'edit_note',    tone: 'text-amber-700 bg-amber-50 border-amber-200',         label: 'Unsaved changes' },
      saving:    { icon: 'progress_activity', tone: 'text-sky-700 bg-sky-50 border-sky-200',      label: 'Saving…' },
      offline:   { icon: 'cloud_off',    tone: 'text-slate-600 bg-slate-100 border-slate-200',        label: 'Offline — saved locally' },
      conflict:  { icon: 'sync_problem', tone: 'text-red-700 bg-red-50 border-red-200',               label: 'Save conflict — reload' }
    };
    var cfg = map[saveStatus] || map.saved;
    return '<span id="saveStatusIndicator" class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-medium shrink-0 ' + cfg.tone + '">' +
      '<span class="material-symbols-outlined text-[14px]">' + cfg.icon + '</span>' +
      '<span>' + esc(cfg.label) + '</span></span>';
  }

  function executiveHeadHtml() {
    var meta = PAGE_META[MODULE] || PAGE_META.builder;
    var state = ctx.state || {};
    var st = ctx.stats || {};
    var inst = state.institution || {};
    var conflicts = st.conflicts || 0;
    var placed = st.placed || 0;
    var total = st.total_demand || 0;
    var classes = (state.classes || []).length;
    var subjects = (state.subjects || []).length;
    var teachers = (state.teachers || []).length;
    var ok = !conflicts;

    return '<section class="ks-exec-head ks-no-print">' +
      '<div class="ks-exec-main">' +
        '<div class="ks-eyebrow">' + esc(meta.eyebrow) + '</div>' +
        '<div class="ks-title-row">' +
          '<div class="ks-page-title" lang="en" title="' + esc(meta.kh) + '">' + esc(meta.title) + '</div>' +
          '<span class="ks-tag">' + esc(academicYearLabel(inst)) + '</span>' +
          '<span class="ks-badge ' + (ok ? 'ok' : 'bad') + '">' +
            '<i class="ks-dot"></i>' + (ok ? 'Zero conflicts' : conflicts + ' conflicts') +
          '</span>' +
        '</div>' +
        '<div class="ks-sub">' +
          esc(inst.name_en || 'New Gateway International School') +
          ' · ' + classes + ' classes · ' + subjects + ' subjects · ' + teachers + ' teachers' +
          ' · ' + placed + '/' + total + ' periods scheduled' +
        '</div>' +
      '</div>' +
      '<div class="ks-actions">' +
        '<button class="ks-btn sm" data-act="history" title="Revision history">' +
          '<span class="material-symbols-outlined">history</span><span>History</span></button>' +
        '<button class="ks-btn sm" data-act="export" data-type="all" title="Export Khmer Excel workbook">' +
          '<span class="material-symbols-outlined">file_download</span><span>Export Excel</span></button>' +
        '<button class="ks-btn sm" onclick="window.print()" title="Print this schedule">' +
          '<span class="material-symbols-outlined">print</span><span>Print</span></button>' +
        '<button class="ks-btn sm primary" data-act="save" title="Save changes">' +
          '<span class="material-symbols-outlined">save</span><span>Save</span></button>' +
      '</div>' +
    '</section>';
  }

  function pageHeadHtml() {
    return executiveHeadHtml();
  }

  function kpiTile(label, valueHtml, footHtml, icon, tone) {
    var t = tone ? ' ' + tone : '';
    return '<div class="ks-kpi">' +
      '<div class="ks-kpi-top">' +
        '<span class="ks-kpi-label">' + esc(label) + '</span>' +
        '<span class="ks-kpi-icon' + t + '"><span class="material-symbols-outlined">' + esc(icon) + '</span></span>' +
      '</div>' +
      '<div class="ks-kpi-value">' + valueHtml + '</div>' +
      '<div class="ks-kpi-foot"><i class="' + (tone || '') + '"></i>' + footHtml + '</div>' +
    '</div>';
  }

  function kpiHtml() {
    var st = ctx.stats || {};
    var total = st.total_demand || 0;
    var placed = st.placed || 0;
    var remaining = st.unassigned || 0;
    var conflicts = st.conflicts || 0;
    var pct = total ? Math.round((placed / total) * 100) : 0;
    var pendingClasses = (st.per_class || []).filter(function (p) { return p.remaining > 0; }).length;

    return '<div class="ks-kpi-strip ks-no-print">' +
      kpiTile('Assigned Periods', placed + '<small> / ' + total + '</small>',
        pct + '% of weekly curriculum placed', 'event_available', '') +
      kpiTile('Remaining to Place', String(remaining),
        pendingClasses + ' classes still have pending lessons', 'pending_actions', 'warn') +
      kpiTile('Hard Conflicts', String(conflicts),
        conflicts ? conflicts + ' collisions need resolving' : 'Zero conflicts · timetable is valid',
        'gpp_maybe', conflicts ? 'bad' : '') +
      kpiTile('Completion Rate', pct + '<small>%</small>',
        'Live · derived from the saved schedule', 'insights', '') +
    '</div>';
  }

  function moduleNavHtml() {
    return '<nav class="ks-modules ks-no-print" aria-label="School admin suite modules">' +
      MODULES.map(function (m) {
        var active = m.id === MODULE;
        return '<a class="ks-module' + (active ? ' active' : '') + '" href="' + esc(m.file) + '"' +
          (active ? ' aria-current="page"' : '') + '>' +
          (m.n ? '<span class="n">' + esc(m.n) + '</span>' : '') +
          '<span>' + esc(m.label) + '</span></a>';
      }).join('') +
    '</nav>';
  }

  /* Bottom analytics row — keeps the page complete on tall viewports. */
  function insightsHtml() {
    var state = ctx.state || {};
    var days = (state.settings && state.settings.days) || D.DAYS;
    var counts = {};
    days.forEach(function (d) { counts[d] = 0; });
    Object.keys(ctx.grid || {}).forEach(function (k) {
      var d = String(k).split('|')[0];
      if (counts[d] !== undefined) counts[d]++;
    });
    var max = 1;
    days.forEach(function (d) { if (counts[d] > max) max = counts[d]; });
    var dayRows = days.map(function (d) {
      var n = counts[d], w = Math.round((n / max) * 100);
      return '<div class="ks-insight-row">' +
        '<span class="ks-insight-day">' + esc(D.toEnDay(d)) + '</span>' +
        '<span class="ks-insight-track"><i style="width:' + w + '%"></i></span>' +
        '<span class="ks-insight-num">' + n + '</span></div>';
    }).join('');

    var legend = (state.subjects || []).slice(0, 14).map(function (s) {
      return '<span class="ks-legend-item"><i style="background:' + esc(s.color || '#E8F3ED') + '"></i>' +
        esc(s.code || s.name_en || s.name_kh || '') + '</span>';
    }).join('');

    var log = [];
    try { log = (E.changeLog ? E.changeLog() : []) || []; } catch (e) { log = []; }
    var changes = log.length
      ? log.slice(0, 5).map(function (c) {
          var t = c.at ? String(c.at).slice(11, 16) : '';
          return '<li><span>' + esc(c.label || 'Change') + '</span><time>' + esc(t) + '</time></li>';
        }).join('')
      : '<li><span>No changes recorded in this session yet</span></li>';

    return '<section class="ks-insights ks-no-print">' +
      '<article class="ks-insight-card">' +
        '<h3>Weekly Load by Day</h3>' +
        '<p class="ks-insight-note">Placed lessons across all cohorts</p>' + dayRows +
      '</article>' +
      '<article class="ks-insight-card">' +
        '<h3>Subject Legend</h3>' +
        '<p class="ks-insight-note">Colours come from the curriculum palette</p>' +
        '<div class="ks-legend">' + legend + '</div>' +
      '</article>' +
      '<article class="ks-insight-card">' +
        '<h3>Recent Changes</h3>' +
        '<p class="ks-insight-note">Latest edits · Ctrl+Z to undo</p>' +
        '<ul class="ks-change-list">' + changes + '</ul>' +
      '</article>' +
    '</section>';
  }

  function commonActionsHtml() {
    return '<button class="ks-icon" data-act="undo" title="Undo (Ctrl+Z)" ' + (ctx.undo ? '' : 'disabled') + '>↶</button>' +
      '<button class="ks-icon" data-act="redo" title="Redo (Ctrl+Y)" ' + (ctx.redo ? '' : 'disabled') + '>↷</button>' +
      '<button class="ks-icon" data-act="history" title="Revision History"></button>' +
      '<button class="ks-btn sm" data-act="export" data-type="all" title="Export All to Excel">Export Excel</button>' +
      '<button class="ks-btn sm primary" data-act="save">Save Changes</button>';
  }

  /* ==========================================================================
     STEP 1 — Data Entry & Academic Setup
     ========================================================================== */

  function renderDataTabs() {
    var tabs = [
      { id: 'teachers', label: 'Teachers (Excel)',          icon: 'group' },
      { id: 'details',  label: 'Teacher Details',           icon: 'badge' },
      { id: 'grades',   label: 'Grade Levels & Curriculum', icon: 'school' },
      { id: 'subjects', label: 'Subjects & Hours',          icon: 'menu_book' },
      { id: 'classes',  label: 'Classes & Rooms',           icon: 'meeting_room' },
      { id: 'import',   label: 'Assignment Import',         icon: 'content_paste' },
      { id: 'unavail',  label: 'Teacher Unavailability',    icon: 'event_busy' }
    ];
    return '<div class="ks-sheet-tabs flex items-center gap-1.5 overflow-x-auto no-scrollbar p-2 bg-surface-container-low border-b border-surface-container-high/60 max-w-full">' +
      tabs.map(function (t) {
        var active = local.dataTab === t.id;
        return '<button class="ks-sheet-tab whitespace-nowrap shrink-0 px-3.5 py-2 rounded-xl text-xs font-medium transition-all ' +
          (active ? 'bg-primary-container text-white shadow-xs' : 'text-on-surface-variant  ') + '" ' +
          'data-act="set-datatab" data-id="' + t.id + '">' +
          '<span class="flex items-center gap-1.5">' +
            '<span class="material-symbols-outlined text-[16px]">' + t.icon + '</span>' +
            '<span>' + esc(t.label) + '</span>' +
          '</span>' +
        '</button>';
      }).join('') +
    '</div>';
  }

  function recordsTeachersTabHtml() {
    var teachers = ctx.state.teachers || [];
    var cols = D.TEACHER_SPREADSHEET_COLUMNS;
    var validCount = 0, invalidCount = 0;

    teachers.forEach(function (t) {
      if ((t.name_kh || t.name_en) && t.code) validCount++; else invalidCount++;
    });

    var toolbar = '<div class="ks-sheet-toolbar">' +
      '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">' +
        '<span class="ks-badge ' + (invalidCount ? 'bad' : 'ok') + '">' +
          (invalidCount ? '' + kh(invalidCount) + ' rows with errors' : '' + kh(validCount) + ' valid teacher records') +
        '</span>' +
        '<span class="ks-sub">Click cell to edit · Direct copy/paste (Ctrl+V) from Excel or Google Sheets supported</span>' +
      '</div>' +
      '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">' +
        '<button class="ks-btn sm" data-act="add-teacher-row">＋ Add Teacher Row</button>' +
        '<button class="ks-btn sm" data-act="copy-teachers-clipboard">Copy All</button>' +
        '<button class="ks-btn sm" data-act="reset-teachers-data">↺ Reset Edits</button>' +
        '<button class="ks-btn sm" data-act="show-paste-help">Help</button>' +
        '<button class="ks-btn sm primary" data-act="save-teachers-spreadsheet">Save Spreadsheet</button>' +
      '</div>' +
    '</div>';

    var ths = cols.map(function (c) {
      return '<th style="min-width:' + (c.width || 80) + 'px">' + esc(c.en) + '</th>';
    }).join('');

    var trs = teachers.map(function (t, rIdx) {
      var isInvalid = (!t.name_kh && !t.name_en) || !t.code;
      var tds = cols.map(function (col, cIdx) {
        if (col.key === 'no') {
          return '<td class="row-num">' + kh(rIdx + 1) + '</td>';
        }
        var rawVal = t[col.key] != null ? t[col.key] : '';
        var displayVal = rawVal;
        if (col.key === 'name_kh') displayVal = t.name_en || D.toEnTeacher(rawVal) || rawVal;
        else if (col.key === 'gender') displayVal = D.toEnGender(rawVal);
        else if (col.key === 'position') displayVal = D.toEnPosition(rawVal);
        else if (col.key === 'category') displayVal = D.toEnCategory(rawVal);
        else if (col.key === 'rank') displayVal = D.toEnRank(rawVal);
        else if (col.key === 'specialization') displayVal = D.toEnSubject(rawVal) || rawVal;

        var active = (local.activeCell.row === rIdx && local.activeCell.col === cIdx);
        var cellCls = active ? 'cell-active' : '';
        if (col.required && !rawVal) cellCls += ' cell-invalid';
        return '<td class="' + cellCls + '" data-row="' + rIdx + '" data-col="' + cIdx + '" data-key="' + col.key + '">' +
          '<input class="ks-cell-input" value="' + esc(displayVal) + '" data-change="cell-edit" data-row="' + rIdx + '" data-col="' + cIdx + '" data-key="' + col.key + '">' +
        '</td>';
      }).join('');
      return '<tr class="' + (isInvalid ? 'invalid-row' : '') + '">' + tds + '</tr>';
    }).join('');

    return toolbar +
      '<div class="ks-grid-scroll" id="ks-spreadsheet-container">' +
        '<table class="ks-spreadsheet-table">' +
          '<thead><tr>' + ths + '</tr></thead>' +
          '<tbody>' + trs + '</tbody>' +
        '</table>' +
      '</div>';
  }

  function recordsDetailsTabHtml() {
    var teachers = ctx.state.teachers || [];
    var idx = E.index();
    var q = (local.teacherSearchQ || '').toLowerCase().trim();

    var filtered = teachers.filter(function (t) {
      var enName = t.name_en || D.toEnTeacher(t.name_kh) || '';
      return !q || ((t.name_kh || '') + ' ' + enName + ' ' + t.code + ' ' + (t.employee_id || '')).toLowerCase().indexOf(q) !== -1;
    });

    var searchBar = '<div class="ks-toolbar">' +
      '<input class="ks-input" placeholder="Search teacher by name, code, employee ID..." value="' + esc(local.teacherSearchQ) + '" data-change="teacher-search-details" style="min-width:280px">' +
      '<div class="spacer"></div>' +
      '<span class="ks-badge info">Total ' + kh(filtered.length) + ' Teachers</span>' +
    '</div>';

    var cards = filtered.map(function (t) {
      var sub = idx.subjects[t.subject_id] || {};
      var enName = t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh;
      var pos = D.toEnPosition(t.position);
      var spec = D.toEnSubject(sub.name_kh || sub.name_en) || t.specialization || 'General';
      var gender = D.toEnGender(t.gender);

      return '<div class="ks-card" style="padding:14px">' +
        '<div style="display:flex;align-items:center;gap:12px">' +
          '<div class="ks-mark" style="background:' + esc(sub.color || '#176B45') + '">' + esc(t.code) + '</div>' +
          '<div style="flex:1 1 auto">' +
            '<div style="font-size:14px;font-weight:500">' + esc(enName) + ' <small style="color:var(--ks-muted)">(' + esc(t.code) + ')</small></div>' +
            '<div class="ks-sub">' + esc(pos) + ' · ' + esc(spec) + '</div>' +
          '</div>' +
          '<span class="ks-badge">' + esc(gender) + '</span>' +
        '</div>' +
        '<div style="margin-top:10px;padding-top:10px;border-top:1px solid var(--ks-border-soft);display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:11.5px">' +
          '<div><span style="color:var(--ks-muted)">Employee ID:</span> ' + esc(t.employee_id || '-') + '</div>' +
          '<div><span style="color:var(--ks-muted)">Phone:</span> ' + esc(t.phone || '-') + '</div>' +
          '<div><span style="color:var(--ks-muted)">Target Hours:</span> ' + kh(t.target || 17) + ' hrs</div>' +
          '<div><span style="color:var(--ks-muted)">Max / Day:</span> ' + kh(t.max_daily || 5) + ' hrs</div>' +
        '</div>' +
      '</div>';
    }).join('');

    return searchBar + '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px;padding:12px">' + cards + '</div>';
  }

  function recordsGradesTabHtml() {
    var state = ctx.state;
    var grades = [7, 8, 9, 10, 11, 12];
    var selectedGrade = local.selectedGrade || 7;

    var gradeButtons = grades.map(function (g) {
      return '<button class="ks-class-item ' + (g === selectedGrade ? 'active' : '') + '" data-act="set-grade" data-id="' + g + '">' +
        '<div class="name">Grade ' + kh(g) + '</div>' +
        '<div class="meta">National Standard Curriculum</div>' +
      '</button>';
    }).join('');

    var subjects = state.subjects || [];
    var totalLessons = subjects.reduce(function (sum, s) { return sum + (s.lessons_per_week || 0); }, 0);

    var rows = subjects.map(function (s, i) {
      var subEn = s.name_en || D.toEnSubject(s.name_kh);
      return '<tr>' +
        '<td class="center">' + kh(i + 1) + '</td>' +
        '<td><span class="ks-subject-name" style="color:' + esc(s.color) + '">' +
          '<i class="swatch" style="background:' + esc(s.color) + '"></i>' + esc(subEn) +
          ' <small class="ks-muted-code">(' + esc(s.code) + ')</small></span></td>' +
        '<td>' + esc(s.department || 'General') + '</td>' +
        '<td class="center"><input type="number" min="0" max="15" value="' + (s.lessons_per_week || 2) + '" data-change="subject-grade-hours" data-id="' + esc(s.id) + '" style="width:55px;text-align:center"></td>' +
        '<td class="center"><select class="ks-select" data-change="subject-consec" data-id="' + esc(s.id) + '">' +
          '<option value="none" ' + (s.consecutive_preference === 'none' ? 'selected' : '') + '>None</option>' +
          '<option value="preferred" ' + (s.consecutive_preference === 'preferred' ? 'selected' : '') + '>Double Period (2 Consecutive)</option>' +
          '<option value="required" ' + (s.consecutive_preference === 'required' ? 'selected' : '') + '>Strictly Consecutive</option>' +
        '</select></td>' +
      '</tr>';
    }).join('');

    return '<div style="display:grid;grid-template-columns:220px 1fr;gap:16px;padding:14px">' +
      '<div class="ks-card"><div class="ks-card-head"><div class="ks-card-title">Grade Levels</div></div>' +
        '<div class="ks-class-list">' + gradeButtons + '</div></div>' +
      '<div class="ks-card"><div class="ks-card-head"><div class="ks-card-title">Grade ' + kh(selectedGrade) + ' Curriculum</div>' +
        '<span class="ks-badge ok">Total ' + kh(totalLessons) + ' Periods/Week</span></div>' +
        '<div class="ks-scroll"><table class="ks-table"><thead><tr>' +
          '<th class="center">No.</th><th>Subject</th><th>Department</th><th class="center">Periods/Week</th><th class="center">Consecutive Preference</th>' +
        '</tr></thead><tbody>' + rows + '</tbody>' +
        '<tfoot><tr class="ks-total-row"><td colspan="3">Total Weekly Academic Periods</td>' +
          '<td class="center">' + kh(totalLessons) + '</td><td>Maximum school capacity: 60 periods</td></tr></tfoot></table></div></div>' +
    '</div>';
  }

  function recordsClassesTabHtml() {
    var classes = ctx.state.classes || [];
    var cls = classes.filter(function (c) { return c.id === local.selectedClass; })[0] || classes[0];
    local.selectedClass = cls.id;

    var left = '<div class="ks-card" style="width:240px"><div class="ks-card-head"><div class="ks-card-title">Class Roster</div></div>' +
      '<div class="ks-class-list">' + classes.map(function (c) {
        var clName = D.toEnClass(c.display);
        var shName = D.toEnShift(c.shift);
        var rmName = D.toEnRoom(c.room || 'General Room');
        return '<button class="ks-class-item ' + (c.id === cls.id ? 'active' : '') + '" data-act="set-class-config" data-id="' + c.id + '">' +
          '<div class="name">Class ' + esc(clName) + '</div>' +
          '<div class="meta">Shift: ' + esc(shName) + ' · ' + esc(rmName) + '</div>' +
        '</button>';
      }).join('') + '</div></div>';

    var right = '<div class="ks-card" style="flex:1 1 auto"><div class="ks-card-head">' +
      '<div class="ks-card-title">Class Settings · Class ' + esc(D.toEnClass(cls.display)) + '</div>' +
      '<span class="ks-badge info">Grade ' + kh(cls.grade) + '</span></div>' +
      '<div class="ks-card-body">' +
        '<div class="ks-fields" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px">' +
          '<div class="ks-field"><label>Class Name (Display)</label><input class="ks-input" value="' + esc(cls.display) + '" data-change="class-edit-display" data-id="' + esc(cls.id) + '"></div>' +
          '<div class="ks-field"><label>Academic Shift</label><select class="ks-select" data-change="class-edit-shift" data-id="' + esc(cls.id) + '">' +
            D.SHIFTS.map(function (sh) { return '<option value="' + esc(sh) + '" ' + (cls.shift === sh ? 'selected' : '') + '>' + esc(D.toEnShift(sh)) + '</option>'; }).join('') +
          '</select></div>' +
          '<div class="ks-field"><label>Assigned Room</label><input class="ks-input" value="' + esc(D.toEnRoom(cls.room || '')) + '" data-change="class-edit-room" data-id="' + esc(cls.id) + '"></div>' +
          '<div class="ks-field"><label>Student Enrollment</label><input class="ks-input" type="number" value="' + (cls.student_count || 32) + '" data-change="class-edit-students" data-id="' + esc(cls.id) + '"></div>' +
          '<div class="ks-field"><label>Days per Week</label><input class="ks-input" type="number" min="1" max="6" value="' + (cls.days || 6) + '" data-change="class-edit-days" data-id="' + esc(cls.id) + '"></div>' +
          '<div class="ks-field"><label>Morning Periods (AM)</label><input class="ks-input" type="number" value="5" readonly style="background:#f5f5f5"></div>' +
          '<div class="ks-field"><label>Afternoon Periods (PM)</label><input class="ks-input" type="number" value="5" readonly style="background:#f5f5f5"></div>' +
        '</div>' +
        '<div style="margin-top:16px"><button class="ks-btn sm primary" data-act="save">Save Class Settings</button></div>' +
      '</div></div>';

    return '<div style="display:flex;gap:16px;padding:14px;flex-wrap:wrap">' + left + right + '</div>';
  }

  function recordsUnavailTabHtml() {
    var teachers = ctx.state.teachers || [];
    var days = D.DAYS;
    var shifts = D.SHIFTS;

    var headerDays = days.map(function (d) {
      return '<th colspan="2" style="border:1px solid var(--ks-border)">' + esc(D.toEnDay(d)) + '</th>';
    }).join('');
    var subHeader = days.map(function () {
      return '<th style="font-size:10px;padding:3px">Morning</th><th style="font-size:10px;padding:3px">Afternoon</th>';
    }).join('');

    var rows = teachers.map(function (t) {
      var unavail = t.unavailable_slots || [];
      var tName = t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh;
      var cells = days.map(function (d) {
        return shifts.map(function (sh) {
          var slotKey = d + '|' + sh;
          var isBlocked = unavail.some(function (u) { return u.indexOf(slotKey) !== -1; });
          var cls = isBlocked ? 'ks-unavail-toggle off' : 'ks-unavail-toggle on';
          var text = isBlocked ? 'Unavailable' : 'Free';
          return '<td><button class="' + cls + '" data-act="toggle-unavail" data-tid="' + esc(t.id) + '" data-slot="' + esc(slotKey) + '">' + text + '</button></td>';
        }).join('');
      }).join('');

      return '<tr>' +
        '<td style="text-align:left;padding:6px 10px;font-weight:500">' + esc(t.code) + ' — ' + esc(tName) + '</td>' +
        cells +
      '</tr>';
    }).join('');

    return '<div style="padding:14px">' +
      '<div class="ks-card-head">' +
        '<div class="ks-card-title">Teacher Unavailability Matrix</div>' +
        '<span class="ks-sub">Click any shift to toggle teacher availability for scheduling</span>' +
      '</div>' +
      '<div class="ks-scroll"><table class="ks-unavail-matrix">' +
        '<thead><tr><th rowspan="2" style="min-width:180px">Teacher</th>' + headerDays + '</tr><tr>' + subHeader + '</tr></thead>' +
        '<tbody>' + rows + '</tbody>' +
      '</table></div>' +
    '</div>';
  }

  function recordsImportTabHtml() {
    return '<div style="padding:20px;max-width:800px;margin:0 auto">' +
      '<div class="ks-card-title" style="margin-bottom:8px">Direct Excel / Google Sheets Assignment Import</div>' +
      '<p class="ks-sub" style="margin-bottom:14px">Copy assignment columns (Class, Subject, Teacher Code) from Excel and paste directly into the box below</p>' +
      '<textarea id="ks-import-paste-area" class="ks-input" style="width:100%;height:180px;font-family:monospace;font-size:12px;padding:10px" placeholder="Example:\n7A\tK\tK1\n7A\tM\tM2\n7B\tK\tK2"></textarea>' +
      '<div style="margin-top:12px;display:flex;gap:8px">' +
        '<button class="ks-btn primary" data-act="apply-assignment-paste">Import Assignments</button>' +
        '<button class="ks-btn" data-act="clear-assignment-paste">Clear</button>' +
      '</div>' +
    '</div>';
  }

  function recordsHtml() {
    var stepper = workflowStepperHtml();
    var teachersCount = (ctx.state.teachers || []).length;
    var subjectsCount = (ctx.state.subjects || []).length;
    var classesCount = (ctx.state.classes || []).length;
    var stats = ctx.stats || (E.statistics ? E.statistics() : { assigned: 0, total: 408 });
    var totalPeriods = stats.total || 408;

    var headerHtml =
      '<div class="p-4 sm:p-space-lg bg-surface-container-lowest shadow-sm mb-space-md rounded-2xl border border-slate-200/80">' +
        '<div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-space-md">' +
          '<div class="space-y-space-xs min-w-0">' +
            '<div class="flex items-center gap-space-sm flex-wrap">' +
              '<span class="font-label-sm text-label-sm bg-primary-fixed text-on-primary-fixed px-2.5 py-0.5 rounded-full font-medium uppercase tracking-wider">' +
                'Step 01 · Academic Setup &amp; Data Entry' +
              '</span>' +
              '<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-secondary-container/30 text-on-secondary-container font-label-sm text-label-sm font-medium">' +
                '<span class="w-1.5 h-1.5 rounded-full bg-secondary"></span>' +
                'AY 2026–2027 · Academic Term 1' +
              '</span>' +
            '</div>' +
            '<div class="font-headline-lg text-xl sm:text-2xl lg:text-3xl text-primary tracking-tight font-medium break-words">' +
              'Data Entry &amp; Academic Records' +
            '</div>' +
          '</div>' +
          '<div class="flex items-center gap-2 flex-wrap">' +
            '<a href="' + ROLE + '-teacher-class-assignment.html" class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-forest-800  text-white font-label-md text-label-md shadow-xs transition-all font-medium">' +
              '<span>Proceed to Step 2 (Teacher Assignment)</span>' +
              '<span class="material-symbols-outlined text-[16px]">arrow_forward</span>' +
            '</a>' +
          '</div>' +
        '</div>' +
      '</div>';

    var kpiCardsHtml =
      '<div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5 sm:gap-4 mb-space-md">' +
        '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
          '<div class="space-y-1 min-w-0 pr-1">' +
            '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Teachers</span>' +
            '<div class="flex items-baseline gap-2">' +
              '<span class="font-headline-lg text-xl sm:text-2xl text-primary font-medium">' + teachersCount + '</span>' +
              '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">Active</span>' +
            '</div>' +
          '</div>' +
          '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-primary-fixed/40 text-primary flex items-center justify-center shrink-0">' +
            '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">group</span>' +
          '</div>' +
        '</div>' +
        '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
          '<div class="space-y-1 min-w-0 pr-1">' +
            '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Curriculum</span>' +
            '<div class="flex items-baseline gap-2">' +
              '<span class="font-headline-lg text-xl sm:text-2xl text-on-surface font-medium">' + subjectsCount + '</span>' +
              '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">Subjects</span>' +
            '</div>' +
          '</div>' +
          '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-secondary-fixed/40 text-on-secondary-fixed-variant flex items-center justify-center shrink-0">' +
            '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">menu_book</span>' +
          '</div>' +
        '</div>' +
        '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
          '<div class="space-y-1 min-w-0 pr-1">' +
            '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Classes</span>' +
            '<div class="flex items-baseline gap-2">' +
              '<span class="font-headline-lg text-xl sm:text-2xl text-on-surface font-medium">' + classesCount + '</span>' +
              '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">Cohorts</span>' +
            '</div>' +
          '</div>' +
          '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-surface-container-high text-on-surface flex items-center justify-center shrink-0">' +
            '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">meeting_room</span>' +
          '</div>' +
        '</div>' +
        '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
          '<div class="space-y-1 min-w-0 pr-1">' +
            '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Periods</span>' +
            '<div class="flex items-baseline gap-2">' +
              '<span class="font-headline-lg text-xl sm:text-2xl text-secondary font-medium">' + totalPeriods + '</span>' +
              '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">Weekly</span>' +
            '</div>' +
          '</div>' +
          '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-secondary-container/40 text-on-secondary-container flex items-center justify-center shrink-0">' +
            '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">calendar_view_week</span>' +
          '</div>' +
        '</div>' +
      '</div>';

    var tabs = renderDataTabs();
    var content = '';
    if (local.dataTab === 'teachers') content = recordsTeachersTabHtml();
    else if (local.dataTab === 'details') content = recordsDetailsTabHtml();
    else if (local.dataTab === 'grades') content = recordsGradesTabHtml();
    else if (local.dataTab === 'subjects') content = subjectsHtml();
    else if (local.dataTab === 'classes') content = recordsClassesTabHtml();
    else if (local.dataTab === 'import') content = recordsImportTabHtml();
    else if (local.dataTab === 'unavail') content = recordsUnavailTabHtml();

    return '<div class="relative w-full overflow-hidden pb-space-xl">' +
      '<div class="max-w-[1600px] w-full mx-auto px-3 sm:px-space-md lg:px-space-lg space-y-3 sm:space-y-4 pt-2 sm:pt-4">' +
        stepper +
        headerHtml +
        kpiCardsHtml +
        '<div class="bg-surface-container-lowest rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">' +
          tabs +
          content +
        '</div>' +
      '</div>' +
    '</div>';
  }

  /* ==========================================================================
     STEP 2 — Teacher–Class Assignment
     ========================================================================== */

  /* ==========================================================================
     STEP 2 — Modern Teacher–Class Assignment Workspace
     ========================================================================== */

  function wizardHtml() {
    var state = ctx.state;
    var classes = state.classes || [];
    var subjects = state.subjects || [];
    var teachers = state.teachers || [];
    var assignments = state.assignments || [];

    // Active cohort class
    var curClass = classes.filter(function (c) { return c.id === local.selectedClass; })[0] || classes[0] || { id: 'class_7A', display: '7A', shift: 'ព្រឹក' };
    var classDisplay = D.toEnClass(curClass.display || curClass.id);
    var gradeNum = curClass.grade || parseInt(classDisplay.replace(/[^0-9]/g, ''), 10) || 7;
    var secLetter = curClass.section || classDisplay.replace(/[0-9]/g, '') || 'A';
    var isAfternoon = (curClass.shift === 'រសៀល' || classDisplay.slice(-1) === 'B');
    var shiftName = isAfternoon ? 'Afternoon Shift' : 'Morning Shift';
    var shiftShort = isAfternoon ? 'Afternoon' : 'Morning';
    var shiftIcon = isAfternoon ? 'wb_twilight' : 'wb_sunny';
    var cleanRoom = curClass.room ? D.toEnRoom(curClass.room).replace(/^Room\s+/i, '') : classDisplay;
    var roomLocation = 'Room ' + cleanRoom;
    var studentCapacity = (curClass.capacity || 34) + ' Students';
    var schoolDays = curClass.days || 6;
    var mobileTab = local.wizardMobileTab || 'matrix';

    // Assignments for this class
    var classAssignments = assignments.filter(function (a) { return a.class_id === curClass.id; });
    var assignedHours = 0;
    classAssignments.forEach(function (a) { assignedHours += (a.lessons || 2); });
    var targetHours = 30;
    var remainingHours = Math.max(0, targetHours - assignedHours);

    // Workload dictionary for all teachers
    var load = (E.teacherLoad ? E.teacherLoad() : {}) || {};

    function getSubjectTheme(code, name) {
      var c = (code || '').toUpperCase();
      var n = (name || '').toLowerCase();
      if (c.indexOf('K') === 0 || n.indexOf('khmer') !== -1 || n.indexOf('ខ្មែរ') !== -1) {
        return { dot: 'bg-amber-500', bg: 'bg-amber-600', text: 'text-amber-800', lightBg: 'bg-amber-100', border: 'border-amber-200', discipline: 'Khmer Literature' };
      }
      if (c.indexOf('M') === 0 || n.indexOf('math') !== -1 || n.indexOf('គណិត') !== -1) {
        return { dot: 'bg-blue-500', bg: 'bg-blue-600', text: 'text-blue-800', lightBg: 'bg-blue-100', border: 'border-blue-200', discipline: 'Mathematics' };
      }
      if (c.indexOf('B') === 0 || n.indexOf('bio') !== -1 || n.indexOf('ជីវ') !== -1) {
        return { dot: 'bg-emerald-500', bg: 'bg-emerald-600', text: 'text-emerald-800', lightBg: 'bg-emerald-100', border: 'border-emerald-200', discipline: 'Biology' };
      }
      if (c.indexOf('P') === 0 || n.indexOf('phys') !== -1 || n.indexOf('រូប') !== -1) {
        return { dot: 'bg-purple-500', bg: 'bg-purple-600', text: 'text-purple-800', lightBg: 'bg-purple-100', border: 'border-purple-200', discipline: 'Physics' };
      }
      if (c.indexOf('C') === 0 || n.indexOf('chem') !== -1 || n.indexOf('គីមី') !== -1) {
        return { dot: 'bg-rose-500', bg: 'bg-rose-600', text: 'text-rose-800', lightBg: 'bg-rose-100', border: 'border-rose-200', discipline: 'Chemistry' };
      }
      if (c.indexOf('IT') === 0 || n.indexOf('sport') !== -1 || n.indexOf('pe') !== -1 || n.indexOf('កីឡា') !== -1) {
        return { dot: 'bg-rose-600', bg: 'bg-rose-600', text: 'text-rose-800', lightBg: 'bg-rose-100', border: 'border-rose-200', discipline: 'Sports / PE' };
      }
      if (c.indexOf('ES') === 0 || c.indexOf('G') === 0 || n.indexOf('geo') !== -1 || n.indexOf('earth') !== -1 || n.indexOf('ភូមិ') !== -1) {
        return { dot: 'bg-amber-600', bg: 'bg-amber-700', text: 'text-amber-800', lightBg: 'bg-amber-100', border: 'border-amber-200', discipline: 'Geography' };
      }
      if (c.indexOf('EN') === 0 || n.indexOf('eng') !== -1 || n.indexOf('អង់') !== -1) {
        return { dot: 'bg-teal-500', bg: 'bg-teal-600', text: 'text-teal-800', lightBg: 'bg-teal-100', border: 'border-teal-200', discipline: 'English Language' };
      }
      if (c.indexOf('H') === 0 || n.indexOf('hist') !== -1 || n.indexOf('ប្រវត្តិ') !== -1) {
        return { dot: 'bg-amber-600', bg: 'bg-amber-600', text: 'text-amber-800', lightBg: 'bg-amber-100', border: 'border-amber-200', discipline: 'History' };
      }
      return { dot: 'bg-indigo-500', bg: 'bg-indigo-600', text: 'text-indigo-800', lightBg: 'bg-indigo-100', border: 'border-indigo-200', discipline: 'General' };
    }

    // Cohort Cards for Column 1
    var cohortCardsHtml = classes.map(function (cls) {
      var cDisp = D.toEnClass(cls.display || cls.id);
      var cIsAfternoon = (cls.shift === 'រសៀល' || cDisp.slice(-1) === 'B');
      var cShiftLabel = cIsAfternoon ? 'Afternoon Shift' : 'Morning Shift';
      var cAsgs = assignments.filter(function (a) { return a.class_id === cls.id; });
      var cHours = 0;
      cAsgs.forEach(function (a) { cHours += (a.lessons || 2); });
      var cPending = Math.max(0, 30 - cHours);
      var pendingBadge = (cPending === 0)
        ? '<span class="px-2 py-0.5 rounded-md bg-secondary-fixed/40 text-on-secondary-fixed-variant text-[11px] font-medium shrink-0">0 Pending</span>'
        : '<span class="px-2 py-0.5 rounded-md bg-amber-50 text-amber-800 border border-amber-200 text-[11px] font-medium shrink-0">' + cPending + 'h Open</span>';
      var isActive = (cls.id === curClass.id);
      var cardStyle = isActive
        ? 'border-emerald-500/40 bg-emerald-50/50 text-emerald-900 shadow-2xs'
        : 'border-slate-100 bg-white  ';

      return '<button type="button" class="w-full text-left p-3 rounded-xl border transition-all flex items-center justify-between group cursor-pointer cohort-item ' + cardStyle + '" data-act="select-wizard-class" data-cid="' + esc(cls.id) + '" data-search="' + esc(cDisp.toLowerCase() + ' ' + (cls.display || '').toLowerCase() + ' ' + (cIsAfternoon ? 'afternoon' : 'morning')) + '">' +
        '<div class="flex flex-col min-w-0 pr-2">' +
          '<div class="flex items-center gap-2">' +
            '<span class="font-medium text-[14px] ' + (isActive ? 'text-primary' : 'text-on-surface ') + '">' + esc(cDisp) + '</span>' +
            '<span class="px-1.5 py-0.5 rounded text-[10px] font-medium bg-surface-container text-on-surface-variant">' + esc(cShiftLabel) + '</span>' +
          '</div>' +
          '<span class="text-[11px] text-outline font-normal mt-0.5">' + (cls.days || 6) + ' Days · ' + cHours + '/30 hrs</span>' +
        '</div>' +
        pendingBadge +
      '</button>';
    }).join('');

    // Allocation Table Rows for Column 2 (Initial 6 rows with Show More/Less)
    var isClassSetupExp = Boolean(local.classSetupExpanded);
    var visibleAssignments = (isClassSetupExp || classAssignments.length <= 6) ? classAssignments : classAssignments.slice(0, 6);
    var tableRows = visibleAssignments.map(function (a, idx) {
      var sub = subjects.filter(function (s) { return s.id === a.subject_id; })[0] || { name_kh: a.subject_id, name_en: 'Subject', code: 'SUB' };
      var tchr = teachers.filter(function (t) { return t.id === a.teacher_id; })[0] || { code: 'TR', name_kh: 'គ្រូ', name_en: 'Teacher', target: 17 };
      var tAssigned = load[tchr.id] || 0;
      var tTarget = tchr.target || 17;
      var subNameEn = sub.name_en || D.toEnSubject(sub.name_kh);
      var subTheme = getSubjectTheme(sub.code || a.subject_id, subNameEn);
      var tName = tchr.name_en || D.toEnTeacher(tchr.name_kh) || tchr.name_kh;
      var shiftText = D.toEnShift(a.shift || curClass.shift);
      var rowNum = (idx + 1 < 10 ? '0' + (idx + 1) : '' + (idx + 1));

      var statusBadge = '';
      if (tAssigned <= 20) {
        statusBadge = '<span class="status-badge status-success">' + tAssigned + '/' + tTarget + 'h (Optimal)</span>';
      } else if (tAssigned <= 23) {
        statusBadge = '<span class="status-badge status-pending">' + tAssigned + '/' + tTarget + 'h (Near Max)</span>';
      } else {
        statusBadge = '<span class="status-badge status-error">' + tAssigned + '/' + tTarget + 'h (Overload)</span>';
      }

      return '<tr class=" transition-colors border-b border-slate-100 last:border-0">' +
        '<td class="py-3 px-3.5 text-center text-slate-400 font-medium text-xs">' + rowNum + '</td>' +
        '<td class="py-3 px-3.5">' +
          '<div class="flex items-center gap-2.5">' +

            '<div class="flex flex-col">' +
              '<span class="font-medium text-slate-900 text-[13px]">' + esc(subNameEn) + '</span>' +
              '<span class="text-[11px] text-slate-400 font-normal">' + esc(subTheme.discipline || 'Academic') + ' · Code: ' + esc(sub.code || sub.id) + '</span>' +
            '</div>' +
          '</div>' +
        '</td>' +
        '<td class="py-3 px-3.5">' +
          '<div class="flex items-center gap-2">' +
            '<span class="w-6 h-6 rounded-lg bg-emerald-50 text-emerald-800 border border-emerald-200/50 font-medium text-[10px] flex items-center justify-center shrink-0">' + esc(tchr.code) + '</span>' +
            '<span class="font-medium text-slate-900 text-[13px]">' + esc(tName) + '</span>' +
          '</div>' +
        '</td>' +
        '<td class="py-3 px-3 text-center">' +
          '<span class="inline-block px-2.5 py-0.5 rounded-md bg-slate-100 font-medium text-slate-700 text-xs">' + (a.lessons || 2) + ' hrs</span>' +
        '</td>' +
        '<td class="py-3 px-3 text-center text-on-surface-variant text-[12px] font-medium">' + esc(shiftText) + '</td>' +
        '<td class="py-3 px-3.5 text-center">' +
          statusBadge +
        '</td>' +
        '<td class="py-3 px-3 text-center">' +
          '<div class="flex items-center justify-center gap-1">' +
            '<button type="button" class="p-1.5 rounded-lg text-outline   transition-colors cursor-pointer" data-act="prompt-change-instructor" data-cid="' + esc(curClass.id) + '" data-sid="' + esc(a.subject_id) + '" data-tid="' + esc(a.teacher_id) + '" title="Change Educator">' +
              '<span class="material-symbols-outlined text-[16px]">sync_alt</span>' +
            '</button>' +
            '<button type="button" class="p-1.5 rounded-lg text-outline   transition-colors cursor-pointer" data-act="clear-assignment" data-cid="' + esc(curClass.id) + '" data-sid="' + esc(a.subject_id) + '" title="Remove Allocation">' +
              '<span class="material-symbols-outlined text-[16px]">delete</span>' +
            '</button>' +
          '</div>' +
        '</td>' +
      '</tr>';
    }).join('');

    // Faculty Capacity Cards for Column 3
    var facultyCardsHtml = teachers.map(function (tc) {
      var tAssigned = load[tc.id] || 0;
      var tTarget = tc.target || 17;
      var tRemaining = tTarget - tAssigned;
      var tPct = Math.min(100, Math.round((tAssigned / (tTarget || 1)) * 100));
      var tName = tc.name_en || D.toEnTeacher(tc.name_kh) || tc.name_kh;
      var theme = getSubjectTheme(tc.code, tc.specialization || tc.name_kh);

      var specEn = D.toEnSubject(tc.specialization) || theme.discipline || 'General';

      var barColor = 'bg-secondary';
      var remainText = '';
      if (tRemaining < 0) {
        barColor = 'bg-rose-500';
        remainText = '<span class="text-rose-600 font-medium">' + Math.abs(tRemaining) + 'h over</span>';
      } else if (tRemaining <= 2) {
        barColor = 'bg-amber-500';
        remainText = '<span class="text-amber-700 font-medium">Remaining: ' + tRemaining + 'h</span>';
      } else {
        barColor = 'bg-secondary';
        remainText = '<span class="text-secondary font-medium">Remaining: ' + tRemaining + 'h</span>';
      }

      return '<div class="faculty-card p-3.5 rounded-xl bg-white border border-slate-200/60   transition-all flex flex-col gap-2.5 shadow-2xs" data-name="' + esc((tName + ' ' + tc.name_kh + ' ' + tc.code + ' ' + (tc.specialization || '')).toLowerCase()) + '">' +
        '<div class="flex items-center justify-between">' +
          '<div class="flex items-center gap-2.5 min-w-0 pr-2">' +
            '<div class="w-7 h-7 rounded-lg ' + theme.lightBg + ' ' + theme.text + ' font-medium text-[11px] flex items-center justify-center shrink-0 border border-slate-200/50">' +
              esc(tc.code) +
            '</div>' +
            '<div class="flex flex-col min-w-0">' +
              '<span class="font-medium text-[13px] text-slate-900 leading-tight truncate">' + esc(tName) + '</span>' +
              '<span class="text-[11px] text-slate-400 font-normal truncate">' + esc(specEn) + '</span>' +
            '</div>' +
          '</div>' +
          '<span class="font-medium text-[12px] text-emerald-800 shrink-0">' + tAssigned + ' / ' + tTarget + ' hrs</span>' +
        '</div>' +
        '<div class="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden">' +
          '<div class="' + barColor + ' h-full rounded-full transition-all" style="width:' + tPct + '%"></div>' +
        '</div>' +
        '<div class="flex items-center justify-between text-[11px] text-slate-500 font-normal">' +
          '<span>Assigned: <span class="text-slate-800 font-medium">' + tAssigned + 'h</span></span>' +
          remainText +
        '</div>' +
      '</div>';
    }).join('');

    return '<div class="relative w-full space-y-6 pb-20 sm:pb-12">' +
      // Section 1: Workspace context strip & primary actions
      // (the page title + purpose line are rendered once by the shared page header)
      '<section class="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-2 border-b border-slate-200/70">' +
        '<div class="flex items-center gap-2 flex-wrap text-xs text-slate-600">' +
          '<span class="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 font-medium">AY 2026–2027</span>' +
          '<span class="px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200 font-medium">Faculty Allocation &amp; Workload</span>' +
          '<span class="text-slate-300">·</span>' +
          '<span class="text-slate-500">' + classes.length + ' Class Cohorts · ' + teachers.length + ' Faculty Members</span>' +
        '</div>' +
        '<div class="flex items-center flex-wrap gap-2.5 shrink-0">' +
          (ROLE !== 'principal' ? '<a href="' + ROLE + '-timetables.html" class="inline-flex items-center gap-1.5 px-3 py-2 bg-white  text-slate-700 border border-slate-200 rounded-lg text-xs font-medium transition-colors shadow-xs">' +
            '<span class="material-symbols-outlined text-[16px] text-slate-500">calendar_view_week</span>' +
            '<span>Timetables Matrix</span>' +
          '</a>' : '') +
          (ROLE === 'principal' ? '<a href="principal-timetable-builder.html" class="inline-flex items-center gap-1.5 px-3 py-2 bg-white  text-slate-700 border border-slate-200 rounded-lg text-xs font-medium transition-colors shadow-xs">' +
            '<span class="material-symbols-outlined text-[16px] text-slate-500">grid_view</span>' +
            '<span>Timetable Builder</span>' +
          '</a>' : '') +
          '<button type="button" class="inline-flex items-center gap-1.5 px-3 py-2 bg-white  text-slate-700 border border-slate-200 rounded-lg text-xs font-medium transition-colors shadow-xs cursor-pointer" data-act="wizard-print">' +
            '<span class="material-symbols-outlined text-[16px] text-slate-500">print</span>' +
            '<span>Print Sheet</span>' +
          '</button>' +
          '<button type="button" class="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#176B45]  text-white rounded-lg text-xs font-medium transition-all shadow-xs cursor-pointer" data-act="wizard-save">' +
            '<span class="material-symbols-outlined text-[16px]">save</span>' +
            '<span>Save Changes</span>' +
          '</button>' +
        '</div>' +
      '</section>' +

      // Mobile Tab Switcher (Visible on < xl)
      '<div class="flex xl:hidden bg-slate-100 p-1.5 rounded-xl border border-slate-200/80 mb-2">' +
        '<button type="button" class="flex-1 py-2.5 text-center text-xs font-medium rounded-lg transition-all ' + (mobileTab === 'cohorts' ? 'bg-white text-emerald-800 shadow-xs border border-slate-200/60' : 'text-slate-600 ') + '" data-act="wizard-mobile-tab" data-tab="cohorts">' +
          '<span class="flex items-center justify-center gap-1.5">' +
            '<span class="material-symbols-outlined text-[16px]">view_timeline</span>' +
            '<span>Cohorts (' + classes.length + ')</span>' +
          '</span>' +
        '</button>' +
        '<button type="button" class="flex-1 py-2.5 text-center text-xs font-medium rounded-lg transition-all ' + (mobileTab === 'matrix' ? 'bg-white text-emerald-800 shadow-xs border border-slate-200/60' : 'text-slate-600 ') + '" data-act="wizard-mobile-tab" data-tab="matrix">' +
          '<span class="flex items-center justify-center gap-1.5">' +
            '<span class="material-symbols-outlined text-[16px]">grid_view</span>' +
            '<span>' + esc(classDisplay) + ' (' + classAssignments.length + ')</span>' +
          '</span>' +
        '</button>' +
        '<button type="button" class="flex-1 py-2.5 text-center text-xs font-medium rounded-lg transition-all ' + (mobileTab === 'faculty' ? 'bg-white text-emerald-800 shadow-xs border border-slate-200/60' : 'text-slate-600 ') + '" data-act="wizard-mobile-tab" data-tab="faculty">' +
          '<span class="flex items-center justify-center gap-1.5">' +
            '<span class="material-symbols-outlined text-[16px]">badge</span>' +
            '<span>Faculty (' + teachers.length + ')</span>' +
          '</span>' +
        '</button>' +
      '</div>' +

      // 3-Column Rostering Canvas
      '<div class="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">' +
          // Column 1: Cohort Directory
          '<div class="xl:col-span-3 flex flex-col ' + (mobileTab !== 'cohorts' ? 'hidden xl:flex' : 'flex') + '">' +
            '<div class="bg-white rounded-2xl border border-slate-200/60 shadow-xs p-4 sm:p-5 flex flex-col gap-4">' +
              '<div class="flex items-center justify-between">' +
                '<div class="flex items-center gap-2">' +
                  '<span class="material-symbols-outlined text-emerald-800 text-[20px]">view_timeline</span>' +
                  '<span class="font-medium text-[15px] text-slate-900">Cohorts / Classes</span>' +
                '</div>' +
                '<span class="px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium text-[11px] border border-slate-200/50">' +
                  classes.length + ' Classes' +
                '</span>' +
              '</div>' +
              '<div class="relative w-full">' +
                '<span class="material-symbols-outlined absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400 text-[18px] pointer-events-none">search</span>' +
                '<input id="cohortSearchInput" class="w-full pl-10 pr-3.5 py-2.5 bg-slate-50/70  focus:bg-white border border-slate-200/70 focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 rounded-xl text-xs font-normal text-slate-800 placeholder:text-slate-400 transition-all outline-none" placeholder="Search class (e.g. 8A, 9B)..." type="text">' +
              '</div>' +
              '<div id="cohortCardsList" class="flex flex-col gap-2 max-h-[calc(100vh-325px)] min-h-[280px] overflow-y-auto pr-1">' +
                cohortCardsHtml +
              '</div>' +
              '<div class="pt-2 border-t border-slate-100">' +
                '<button type="button" class="w-full py-2.5 px-3 rounded-xl border border-dashed border-emerald-600/30  bg-emerald-50/30  text-emerald-800 font-medium text-[12px] flex items-center justify-center gap-2 transition-all cursor-pointer" data-act="open-assign-modal" data-cid="' + esc(curClass.id) + '">' +
                  '<span class="material-symbols-outlined text-[18px]">add_circle</span>' +
                  '<span>Add Subject Allocation</span>' +
                '</button>' +
              '</div>' +
            '</div>' +
          '</div>' +

          // Column 2: Active Class Assignment Matrix
          '<div class="xl:col-span-6 flex flex-col ' + (mobileTab !== 'matrix' ? 'hidden xl:flex' : 'flex') + '">' +
            '<div class="bg-white rounded-2xl border border-slate-200/60 shadow-xs p-4 sm:p-5 flex flex-col gap-5">' +
              // Header Bar of Active Cohort
              '<div class="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200/60">' +
                '<div class="flex items-center gap-3">' +
                  '<div class="w-11 h-11 rounded-2xl bg-emerald-50 border border-emerald-200/60 flex items-center justify-center text-emerald-800 shadow-2xs shrink-0">' +
                    '<span class="material-symbols-outlined text-[24px]">school</span>' +
                  '</div>' +
                  '<div class="flex flex-col">' +
                    '<div class="flex items-center gap-2.5 flex-wrap">' +
                      '<span class="font-medium text-[20px] text-slate-900 tracking-tight">Class Setup · Grade ' + esc(classDisplay) + '</span>' +
                      '<span class="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 font-medium text-[11px]">' +
                        'Grade ' + gradeNum + ' – Section ' + secLetter +
                      '</span>' +
                    '</div>' +
                    '<span class="text-[12px] text-slate-500 font-normal mt-0.5">Subject educator rosters &amp; weekly period capacity distribution</span>' +
                  '</div>' +
                '</div>' +
                '<div class="flex items-center gap-2">' +
                  '<span class="px-3 py-1 rounded-xl bg-slate-50 border border-slate-200/60 text-slate-700 font-medium text-[12px] flex items-center gap-1.5">' +
                    '<span class="material-symbols-outlined text-[16px] text-emerald-700">' + shiftIcon + '</span>' +
                    '<span>' + esc(shiftShort) + ' · ' + schoolDays + ' Days</span>' +
                  '</span>' +
                  '<button type="button" class="px-3.5 py-1.5 rounded-xl bg-[#176B45]  text-white text-xs font-medium flex items-center gap-1.5 shadow-xs transition-colors cursor-pointer" data-act="open-assign-modal" data-cid="' + esc(curClass.id) + '">' +
                    '<span class="material-symbols-outlined text-[16px]">add</span>' +
                    '<span>Assign</span>' +
                  '</button>' +
                '</div>' +
              '</div>' +

              // Parameter Bar: 5 Compact Stat Cards
              '<div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2.5 p-3.5 rounded-2xl bg-slate-50/70 border border-slate-200/60">' +
                '<div class="flex flex-col gap-1">' +
                  '<span class="text-[10.5px] font-medium text-slate-400 uppercase tracking-wider">Total Periods/Wk</span>' +
                  '<div class="bg-white border border-slate-200/70 rounded-xl px-3 py-2 flex items-baseline justify-between shadow-2xs">' +
                    '<span class="font-medium text-[15px] text-emerald-800">' + assignedHours + '</span>' +
                    '<span class="text-[11px] text-slate-400 font-normal">/ ' + targetHours + ' hrs</span>' +
                  '</div>' +
                '</div>' +
                '<div class="flex flex-col gap-1">' +
                  '<span class="text-[10.5px] font-medium text-slate-400 uppercase tracking-wider">Room Assignment</span>' +
                  '<div class="bg-white border border-slate-200/70 rounded-xl px-3 py-2 shadow-2xs">' +
                    '<span class="font-medium text-[13px] text-slate-800 truncate block" title="' + esc(roomLocation) + '">' + esc(roomLocation) + '</span>' +
                  '</div>' +
                '</div>' +
                '<div class="flex flex-col gap-1">' +
                  '<span class="text-[10.5px] font-medium text-slate-400 uppercase tracking-wider">School Days</span>' +
                  '<div class="bg-white border border-slate-200/70 rounded-xl px-3 py-2 flex items-baseline justify-between shadow-2xs">' +
                    '<span class="font-medium text-[14px] text-slate-800">' + schoolDays + '</span>' +
                    '<span class="text-[11px] text-slate-400 font-normal">days</span>' +
                  '</div>' +
                '</div>' +
                '<div class="flex flex-col gap-1">' +
                  '<span class="text-[10.5px] font-medium text-slate-400 uppercase tracking-wider">Daily Periods</span>' +
                  '<div class="bg-white border border-slate-200/70 rounded-xl px-3 py-2 flex items-baseline justify-between shadow-2xs">' +
                    '<span class="font-medium text-[14px] text-slate-800">5</span>' +
                    '<span class="text-[11px] text-slate-400 font-normal">periods</span>' +
                  '</div>' +
                '</div>' +
                '<div class="flex flex-col gap-1 col-span-2 sm:col-span-1 lg:col-span-1">' +
                  '<span class="text-[10.5px] font-medium text-slate-400 uppercase tracking-wider">Shift Schedule</span>' +
                  '<div class="bg-white border border-slate-200/70 rounded-xl px-2.5 py-2 flex items-center justify-between shadow-2xs">' +
                    '<span class="font-medium text-[12px] text-emerald-800 truncate">' + esc(shiftName) + '</span>' +
                    '<span class="material-symbols-outlined text-[16px] text-slate-400 shrink-0">' + shiftIcon + '</span>' +
                  '</div>' +
                '</div>' +
              '</div>' +

              // Straight-Line Allocation Table
              '<div class="overflow-x-auto border border-slate-200/60 rounded-xl shadow-2xs bg-white">' +
                '<table class="w-full text-left border-collapse min-w-[620px]">' +
                  '<thead>' +
                    '<tr class="bg-slate-50/80 text-slate-500 text-[11px] font-medium uppercase tracking-wider border-b border-slate-200/60">' +
                      '<th class="py-3 px-3.5 text-center w-10">#</th>' +
                      '<th class="py-3 px-3.5">SUBJECT</th>' +
                      '<th class="py-3 px-3.5">EDUCATOR</th>' +
                      '<th class="py-3 px-3 text-center">HRS/WK</th>' +
                      '<th class="py-3 px-3 text-center">SHIFT</th>' +
                      '<th class="py-3 px-3.5 text-center">STATUS / LOAD</th>' +
                      '<th class="py-3 px-3 text-center w-20">ACTIONS</th>' +
                    '</tr>' +
                  '</thead>' +
                  '<tbody class="divide-y divide-slate-100 text-[13px] bg-white font-normal">' +
                    (tableRows || '<tr><td colspan="7" class="py-8 text-center text-slate-400">No subjects assigned yet. Click "+ Add Subject Allocation" to begin.</td></tr>') +
                  '</tbody>' +
                '</table>' +
                (classAssignments.length > 6 ? (
                  '<div class="py-2.5 px-4 bg-slate-50/70 border-t border-slate-200/60 flex items-center justify-center">' +
                    '<button type="button" class="text-xs font-medium text-[#176B45]  flex items-center gap-1.5 transition-colors cursor-pointer py-1.5 px-3 rounded-lg " data-act="toggle-class-setup-rows">' +
                      '<span>' + (isClassSetupExp ? 'Show Less (Showing all ' + classAssignments.length + ' allocations)' : 'Show More (' + (classAssignments.length - 6) + ' more allocations)') + '</span>' +
                      '<span class="material-symbols-outlined text-[16px]">' + (isClassSetupExp ? 'expand_less' : 'expand_more') + '</span>' +
                    '</button>' +
                  '</div>'
                ) : '') +
              '</div>' +

              // Table Footer Toolbar
              '<div class="flex flex-wrap items-center justify-between gap-4 pt-1">' +
                '<button type="button" class="px-4 py-2 bg-[#176B45]  text-white font-medium text-[13px] rounded-xl flex items-center gap-2 shadow-xs transition-all cursor-pointer" data-act="open-assign-modal" data-cid="' + esc(curClass.id) + '">' +
                  '<span class="material-symbols-outlined text-[18px]">add_circle</span>' +
                  '<span>Add Subject Allocation</span>' +
                '</button>' +
                '<span class="text-xs text-slate-500 font-normal">' +
                  'Showing ' + classAssignments.length + ' allocations · ' + assignedHours + '/30 hrs scheduled' +
                  (remainingHours > 0 ? (' · <span class="text-amber-700 font-medium">' + remainingHours + ' hrs remaining</span>') : ' · <span class="text-emerald-700 font-medium">Complete</span>') +
                '</span>' +
              '</div>' +
            '</div>' +
          '</div>' +

          // Column 3: Faculty Capacity Ledger
          '<div class="xl:col-span-3 flex flex-col ' + (mobileTab !== 'faculty' ? 'hidden xl:flex' : 'flex') + '">' +
            '<div class="bg-white rounded-2xl border border-slate-200/60 shadow-xs p-4 sm:p-5 flex flex-col gap-4">' +
              '<div class="flex items-center justify-between">' +
                '<div class="flex items-center gap-2">' +
                  '<span class="material-symbols-outlined text-emerald-800 text-[20px]">badge</span>' +
                  '<span class="font-medium text-[15px] text-slate-900">Faculty Workload Ledger</span>' +
                '</div>' +
                '<span class="px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium text-[11px] border border-slate-200/50">' +
                  teachers.length + ' Educators' +
                '</span>' +
              '</div>' +
              '<div class="relative w-full">' +
                '<span class="material-symbols-outlined absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400 text-[18px] pointer-events-none">person_search</span>' +
                '<input id="facultySearchInput" class="w-full pl-10 pr-3.5 py-2.5 bg-slate-50/70  focus:bg-white border border-slate-200/70 focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 rounded-xl text-xs font-normal text-slate-800 placeholder:text-slate-400 transition-all outline-none" placeholder="Filter teacher by name or code..." type="text">' +
              '</div>' +
              '<div id="facultyCardsList" class="flex flex-col gap-2 max-h-[calc(100vh-325px)] min-h-[280px] overflow-y-auto pr-1">' +
                facultyCardsHtml +
              '</div>' +
            '</div>' +
          '</div>' +
        '</div>' +
      '</div>';
  }

  function attachWizardInteractions() {
    var searchInput = document.getElementById('facultySearchInput');
    var cardsList = document.getElementById('facultyCardsList');
    if (searchInput && cardsList) {
      searchInput.oninput = function (e) {
        var query = (e.target.value || '').trim().toLowerCase();
        cardsList.querySelectorAll('.faculty-card').forEach(function (card) {
          var name = card.dataset.name || '';
          if (!query || name.indexOf(query) !== -1) {
            card.style.display = '';
          } else {
            card.style.display = 'none';
          }
        });
      };
    }

    var cohortInput = document.getElementById('cohortSearchInput');
    var cohortList = document.getElementById('cohortCardsList');
    if (cohortInput && cohortList) {
      cohortInput.oninput = function (e) {
        var query = (e.target.value || '').trim().toLowerCase();
        cohortList.querySelectorAll('.cohort-item').forEach(function (item) {
          var s = item.dataset.search || '';
          if (!query || s.indexOf(query) !== -1) {
            item.style.display = '';
          } else {
            item.style.display = 'none';
          }
        });
      };
    }
  }

        /* ==========================================================================
     STEP 3 — Modern Visual Drag-and-Drop Timetable Builder
     ========================================================================== */

  function formatKhmerSubjectName(raw) {
    if (!raw) return 'Khmer';
    var lower = String(raw).toLowerCase().trim();
    if (lower === 'khmer' || lower === 'k' || lower === 'sub_k' || lower === 'ខ្មែរ' || lower.indexOf('ភាសាខ្មែរ') !== -1) return 'Khmer';
    if (lower === 'math' || lower === 'mathematics' || lower === 'm' || lower === 'sub_m' || lower === 'គណិត' || lower.indexOf('គណិតវិទ្យា') !== -1) return 'Mathematics';
    if (lower === 'english' || lower === 'en' || lower === 'sub_en' || lower.indexOf('អង់គ្លេស') !== -1) return 'English';
    if (lower === 'physics' || lower === 'p' || lower === 'sub_p' || lower.indexOf('រូប') !== -1) return 'Physics';
    if (lower === 'chemistry' || lower === 'c' || lower === 'sub_c' || lower.indexOf('គីមី') !== -1) return 'Chemistry';
    if (lower === 'biology' || lower === 'b' || lower === 'sub_b' || lower.indexOf('ជីវ') !== -1) return 'Biology';
    if (lower === 'history' || lower === 'h' || lower === 'sub_h' || lower.indexOf('ប្រវត្តិ') !== -1) return 'History';
    if (lower === 'geography' || lower === 'geo' || lower === 'sub_geo' || lower === 'sub_es' || lower === 'es' || lower.indexOf('ភូមិ') !== -1) return 'Geography';
    if (lower === 'sports' || lower === 'pe' || lower === 'sub_pe' || lower === 'sub_it' || lower === 'it' || lower.indexOf('កីឡា') !== -1) return 'Physical Education';
    if (lower === 'ict' || lower === 'computer' || lower === 'sub_g' || lower === 'g' || lower.indexOf('ព័ត៌មាន') !== -1 || lower.indexOf('កុំព្យូទ័រ') !== -1) return 'Computer / ICT';
    if (lower === 'morals' || lower === 'civics' || lower === 'sub_mor' || lower === 'sub_i' || lower === 'i' || lower.indexOf('សីលធម៌') !== -1 || lower.indexOf('ពលរដ្ឋ') !== -1) return 'Civics & Ethics';
    if (lower === 'earth' || lower === 'earth science' || lower.indexOf('ផែនដី') !== -1) return 'Earth Science';
    if (lower === 'economics' || lower === 'sub_eco' || lower === 'sub_ed' || lower === 'ed' || lower.indexOf('សេដ្ឋកិច្ច') !== -1) return 'Economics';
    if (lower.indexOf('អប់រំសីលធម៌') !== -1) return 'Moral Education';
    return D.toEnSubject(raw) || raw;
  }

  var SUBJECT_BOX_COLORS = {
    'K':    '#FED766', // Khmer (Warm Amber Yellow)
    'M':    '#93C5FD', // Mathematics (Soft Sky Blue)
    'EN':   '#99F6E4', // English (Mint Teal)
    'P':    '#DDD6FE', // Physics (Lavender Violet)
    'C':    '#FBCFE8', // Chemistry (Soft Rose Pink)
    'B':    '#A7F3D0', // Biology (Light Emerald Green)
    'ES':   '#FED7AA', // Earth Science / Geography (Warm Peach)
    'GEO':  '#FED7AA',
    'G':    '#BAE6FD', // Computer Studies / ICT (Ice Blue)
    'H':    '#FDE68A', // History (Warm Apricot)
    'I':    '#C7D2FE', // Civics / Moral (Periwinkle Indigo)
    'IT':   '#FECDD3', // Physical Education / Sports (Coral Pink)
    'PE':   '#FECDD3',
    'ED':   '#FEF3C7', // Moral Education / Economics (Creamy Sage)
    'ECO':  '#FEF3C7',
    'SH':   '#E9D5FF'  // Social Language (Soft Lilac Purple)
  };

  function getSubjectBoxColor(subjectId, subNameKh, rawColor) {
    if (D && typeof D.getSubjectColor === 'function') {
      return D.getSubjectColor(subjectId, subNameKh, rawColor);
    }
    var sId = String(subjectId || '').trim();
    var code = sId.replace(/^sub_/, '').toUpperCase();
    if (SUBJECT_BOX_COLORS[code]) return SUBJECT_BOX_COLORS[code];
    if (SUBJECT_BOX_COLORS[sId]) return SUBJECT_BOX_COLORS[sId];

    var s = (subNameKh || '').toLowerCase();
    if (s.indexOf('ខ្មែរ') !== -1 || s.indexOf('khmer') !== -1) return '#FED766';
    if (s.indexOf('គណិត') !== -1 || s.indexOf('math') !== -1) return '#93C5FD';
    if (s.indexOf('អង់គ្លេស') !== -1 || s.indexOf('english') !== -1 || s.indexOf('eng') !== -1) return '#99F6E4';
    if (s.indexOf('រូប') !== -1 || s.indexOf('physic') !== -1) return '#DDD6FE';
    if (s.indexOf('គីមី') !== -1 || s.indexOf('chem') !== -1) return '#FBCFE8';
    if (s.indexOf('ជីវ') !== -1 || s.indexOf('bio') !== -1) return '#A7F3D0';
    if (s.indexOf('ភូមិ') !== -1 || s.indexOf('geo') !== -1 || s.indexOf('earth') !== -1 || s.indexOf('ផែនដី') !== -1) return '#FED7AA';
    if (s.indexOf('កុំព្យូទ័រ') !== -1 || s.indexOf('ព័ត៌មាន') !== -1 || s.indexOf('ict') !== -1 || s.indexOf('computer') !== -1) return '#BAE6FD';
    if (s.indexOf('ប្រវត្តិ') !== -1 || s.indexOf('histor') !== -1) return '#FDE68A';
    if (s.indexOf('ពលរដ្ឋ') !== -1 || s.indexOf('សីលធម៌') !== -1 || s.indexOf('civic') !== -1 || s.indexOf('moral') !== -1) return '#C7D2FE';
    if (s.indexOf('កីឡា') !== -1 || s.indexOf('sport') !== -1 || s.indexOf('pe') !== -1 || s.indexOf('physical') !== -1) return '#FECDD3';
    if (s.indexOf('សេដ្ឋកិច្ច') !== -1 || s.indexOf('econ') !== -1) return '#FEF3C7';
    if (s.indexOf('ភាសា') !== -1 || s.indexOf('social') !== -1) return '#E9D5FF';

    if (rawColor && rawColor !== '#E5E7EB' && rawColor !== '#e5e7eb' && rawColor !== '#ffffff' && rawColor !== '#fff' && rawColor !== 'transparent') {
      return rawColor;
    }
    return '#FED766';
  }

  function builderHtml() {
    var state = ctx.state;
    var stats = ctx.stats || E.statistics();
    var curClass = state.classes.filter(function (c) { return c.id === local.selectedClass; })[0] || state.classes[0] || { id: 'class_7A', display: '7A', shift: 'ព្រឹក' };
    var curTeacher = state.teachers.filter(function (t) { return t.id === local.selectedTeacherId; })[0] || state.teachers[0] || { id: 't_K1', code: 'K1', name_en: 'Tr. Sok Dara' };
    var classDisplay = D.toEnClass(curClass.display || curClass.id);
    var teacherDisplay = curTeacher.name_en || D.toEnTeacher(curTeacher.name_kh) || curTeacher.name_kh;

    var homeroomTeacher = 'Tr. Bun Sophy';
    if (curClass.homeroom_teacher_id) {
      var ht = state.teachers.filter(function (t) { return t.id === curClass.homeroom_teacher_id; })[0];
      if (ht) homeroomTeacher = ht.name_en || D.toEnTeacher(ht.name_kh) || ht.name_kh;
    }
    var cleanRoom = curClass.room ? D.toEnRoom(curClass.room).replace(/^Room\s+/i, '') : '101';
    var roomInfo = 'Room ' + cleanRoom + ' (Academic Block A)';
    var pc = stats.per_class || [];
    var classStats = pc.filter(function (p) { return p.id === curClass.id; })[0] || {};
    var classPlaced = classStats.assigned || 0;
    var classCapacity = classStats.capacity || 34;

    var isTeacherView = local.viewMode === 'teacher';
    var isSchoolView = local.viewMode === 'school' || local.preview;

    // Chips for top lesson strip
    var stripChips = isTeacherView ? (E.chipsForTeacher ? E.chipsForTeacher(curTeacher.id) : []) : E.chips(curClass.id);
    var totalRemaining = 0;
    (stripChips || []).forEach(function (c) { totalRemaining += (c.count || 0); });

    var chipsHtml = '';
    if (stripChips && stripChips.length > 0) {
      chipsHtml = stripChips.map(function (c) {
        var isSel = (local.selectedChip === c.id);
        var subjName = formatKhmerSubjectName(c.short_name || D.toEnSubject(c.subject_name));
        var tchrCode = esc(c.teacher_code);
        var clDisplay = D.toEnClass(c.class_display || clsMap(state)[c.class_id] || c.class_id);
        var color = getSubjectBoxColor(c.subject_id, subjName, c.color);
        var chipLabel = clDisplay + ' · ' + (subjName === 'Khmer Literature' ? 'Khmer' : subjName) + ' · ' + tchrCode;

        return '<button class="ks-lesson-chip group px-3 py-1.5 rounded-lg flex items-center gap-1.5 cursor-grab active:cursor-grabbing transition-all select-none ' +
          (isSel ? 'ring-2 ring-emerald-600 shadow-sm is-selected' : '') + '" ' +
          'style="background:' + color + '; color:#111827;" ' +
          'data-act="chip" data-id="' + esc(c.id) + '" draggable="true" data-drag-chip="' + esc(c.id) + '" ' +
          'title="' + esc(chipLabel + ' · ' + c.count + ' periods remaining') + '">' +
          '<span class="text-xs sm:text-[13px] font-medium">' + esc(chipLabel) + '</span>' +
          '<span class="bg-slate-900 text-white px-1.5 py-0.5 rounded-full text-[10px] font-mono font-medium leading-none">x' + c.count + '</span>' +
        '</button>';
      }).join('');
    } else {
      chipsHtml = '<div class="flex items-center gap-1.5 text-emerald-700 font-label-md font-medium py-1">' +
        '<span class="material-symbols-outlined text-[18px]">check_circle</span>' +
        '<span>All lessons scheduled for ' + (isTeacherView ? ('Teacher ' + esc(curTeacher.code)) : ('Class ' + esc(classDisplay))) + ' · Zero conflicts</span>' +
      '</div>';
    }

    // Top Toolbar
    var undoDepth = E.undoDepth ? E.undoDepth() : 0;
    var redoDepth = E.redoDepth ? E.redoDepth() : 0;
    var conflictsCount = stats.conflicts || 0;
    var timetableName = isSchoolView
      ? 'Master Timetable'
      : (isTeacherView
          ? (curTeacher.name_en || D.toEnTeacher(curTeacher.name_kh) || curTeacher.code) + ' Schedule'
          : 'Class ' + D.toEnClass(curClass.display || curClass.id) + ' Timetable');
    var campusName = (curClass && curClass.campus) ||
                     (state.classes && state.classes[0] && state.classes[0].campus) ||
                     'Tuol Kork Campus';
    var isPublished = !!(state.published && state.published.version);

    var toolbarHtml =
      '<div class="ks-builder-toolbar bg-white rounded-2xl border border-slate-200/80 shadow-xs p-3.5 sm:p-4 mb-4">' +
        '<div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 sm:gap-4">' +
          '<!-- Left: View Mode Selector, Dropdowns, and Context -->' +
          '<div class="ks-builder-toolbar-left flex items-center gap-2.5 sm:gap-3 flex-wrap min-w-0">' +
            '<!-- View Selector Tabs -->' +
            '<div class="inline-flex items-center bg-slate-100 p-1 rounded-xl border border-slate-200/70 shrink-0">' +
              '<button class="px-3 py-1.5 rounded-lg text-xs font-medium transition-all ' +
                (!isTeacherView && !isSchoolView ? 'bg-white text-slate-900 shadow-xs border border-slate-200/80' : 'text-slate-600 ') + '" ' +
                'data-act="set-view-mode" data-id="class">' +
                'Class View' +
              '</button>' +
              '<button class="px-3 py-1.5 rounded-lg text-xs font-medium transition-all ' +
                (isTeacherView ? 'bg-white text-slate-900 shadow-xs border border-slate-200/80' : 'text-slate-600 ') + '" ' +
                'data-act="set-view-mode" data-id="teacher">' +
                'Teacher View' +
              '</button>' +
              '<button class="px-3 py-1.5 rounded-lg text-xs font-medium transition-all ' +
                (isSchoolView ? 'bg-white text-slate-900 shadow-xs border border-slate-200/80' : 'text-slate-600 ') + '" ' +
                'data-act="set-view-mode" data-id="school">' +
                'Overview' +
              '</button>' +
            '</div>' +

            '<!-- Entity Selector Dropdown -->' +
            (isTeacherView
              ? ('<div class="inline-flex items-center gap-1.5 bg-slate-100 px-2.5 py-1 rounded-xl border border-slate-200/70 shrink-0">' +
                  '<span class="text-xs text-slate-500 font-normal">Faculty:</span>' +
                  '<select class="bg-transparent text-xs font-medium text-slate-900 border-0 focus:ring-0 cursor-pointer py-0.5 pl-0.5 pr-6" data-change="builder-teacher-select">' +
                    state.teachers.map(function (tc) {
                      var tcName = tc.name_en || D.toEnTeacher(tc.name_kh) || tc.name_kh;
                      return '<option value="' + esc(tc.id) + '" ' + (tc.id === curTeacher.id ? 'selected' : '') + '>' + esc(tc.code + ' — ' + tcName) + '</option>';
                    }).join('') +
                  '</select>' +
                '</div>')
              : ('<div class="inline-flex items-center gap-1.5 bg-slate-100 px-2.5 py-1 rounded-xl border border-slate-200/70 shrink-0">' +
                  '<span class="text-xs text-slate-500 font-normal">Class:</span>' +
                  '<select class="bg-transparent text-xs font-medium text-slate-900 border-0 focus:ring-0 cursor-pointer py-0.5 pl-0.5 pr-6" data-change="builder-class-select">' +
                    state.classes.map(function (cls) {
                      return '<option value="' + esc(cls.id) + '" ' + (cls.id === curClass.id ? 'selected' : '') + '>Class ' + esc(D.toEnClass(cls.display || cls.id)) + '</option>';
                    }).join('') +
                  '</select>' +
                '</div>')
            ) +

            '<!-- Timetable Name & Academic Context -->' +
            '<div class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-slate-100 border border-slate-200/80 text-slate-800 text-xs font-medium shrink-0">' +
              '<span class="material-symbols-outlined text-[15px] text-[#176B45]">calendar_month</span>' +
              '<span>' + esc(timetableName) + '</span>' +
            '</div>' +

            '<div class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200/60 text-emerald-800 text-xs font-medium shrink-0">' +
              '<span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>' +
              '<span>' + esc(campusName) + ' · ' + esc(academicYearLabel(state.institution)) + '</span>' +
            '</div>' +

            '<!-- Draft / Published Status Badge -->' +
            (function () {
              var dMeta = state.draft_metadata || {};
              if (dMeta.status === 'submitted') {
                return '<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-800 border border-amber-300 shrink-0">' +
                  '<span class="w-2 h-2 rounded-full bg-amber-500 animate-pulse"></span>' +
                  '<span>Submitted for Admin Approval</span></span>';
              }
              if (dMeta.status === 'needs_revision') {
                return '<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-rose-50 text-rose-800 border border-rose-300 shrink-0">' +
                  '<span class="material-symbols-outlined text-[14px]">feedback</span>' +
                  '<span>Revision Requested</span></span>';
              }
              if (dMeta.status === 'approved') {
                return '<span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-800 border border-emerald-300 shrink-0">' +
                  '<span class="material-symbols-outlined text-[14px]">verified</span>' +
                  '<span>Approved by Admin</span></span>';
              }
              if (isPublished) {
                return '<span class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-50 text-[#176B45] border border-emerald-200/60 shrink-0">' +
                  '<span class="material-symbols-outlined text-[14px]">verified</span>' +
                  '<span>Published (v' + esc(state.published.version) + ')</span></span>';
              }
              return '<span class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-800 border border-amber-200/60 shrink-0">' +
                '<span class="material-symbols-outlined text-[14px]">edit_document</span>' +
                '<span>Draft</span></span>';
            })() +

            saveStatusChipHtml(ctx.saveStatus, local.lastSavedAt) +

            '<!-- Conflict Chip -->' +
            '<button type="button" class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium shrink-0 cursor-pointer ' +
              (conflictsCount ? 'bg-red-50 border border-red-200 text-red-700 ' : 'bg-emerald-50 border border-emerald-200/60 text-emerald-800') + '" ' +
              'data-act="conflicts" title="Review timetable conflicts">' +
              '<span class="material-symbols-outlined text-[14px]">' + (conflictsCount ? 'error' : 'check_circle') + '</span>' +
              '<span>' + (conflictsCount ? conflictsCount + ' conflicts' : 'Zero conflicts') + '</span>' +
            '</button>' +
          '</div>' +

          '<!-- Right: Actions Toolbar -->' +
          '<div class="ks-builder-toolbar-actions flex items-center gap-2 flex-wrap">' +
            '<!-- Undo & Redo -->' +
            '<div class="inline-flex items-center bg-slate-100 p-0.5 rounded-xl border border-slate-200/70">' +
              '<button class="p-1.5 sm:p-2 text-slate-600   rounded-lg transition-colors disabled:opacity-30 cursor-pointer" data-act="undo" ' + (undoDepth ? '' : 'disabled') + ' title="Undo (Ctrl+Z)">' +
                '<span class="material-symbols-outlined text-[18px]">undo</span>' +
              '</button>' +
              '<button class="p-1.5 sm:p-2 text-slate-600   rounded-lg transition-colors disabled:opacity-30 cursor-pointer" data-act="redo" ' + (redoDepth ? '' : 'disabled') + ' title="Redo (Ctrl+Y)">' +
                '<span class="material-symbols-outlined text-[18px]">redo</span>' +
              '</button>' +
            '</div>' +

            '<!-- Save Draft -->' +
            '<button class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 text-slate-700 bg-white  text-xs font-medium transition-colors shadow-xs cursor-pointer" data-act="save-draft" title="Save Draft (Persists to Server)">' +
              '<span class="material-symbols-outlined text-[16px] text-slate-500">save</span>' +
              '<span>Save Draft</span>' +
            '</button>' +

            '<!-- Preview -->' +
            '<button class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border text-xs font-medium transition-colors shadow-xs cursor-pointer ' +
              (local.preview ? 'bg-slate-900 border-slate-900 text-white' : 'border-slate-200 text-slate-700 bg-white ') + '" data-act="preview-toggle" title="' + (local.preview ? 'Exit read-only preview' : 'Preview the draft as read-only') + '">' +
              '<span class="material-symbols-outlined text-[16px] ' + (local.preview ? 'text-white' : 'text-slate-500') + '">visibility</span>' +
              '<span>' + (local.preview ? 'Exit Preview' : 'Preview') + '</span>' +
            '</button>' +

            '<!-- Compare Draft vs Published -->' +
            '<button class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 text-slate-700 bg-white  text-xs font-medium transition-colors shadow-xs cursor-pointer" data-act="compare-publication" title="Compare draft changes against the published version">' +
              '<span class="material-symbols-outlined text-[16px] text-slate-500">difference</span>' +
              '<span>Compare</span>' +
            '</button>' +

            '<!-- Publication History -->' +
            '<button class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 text-slate-700 bg-white  text-xs font-medium transition-colors shadow-xs cursor-pointer" data-act="publication-history" title="Publication history & restore">' +
              '<span class="material-symbols-outlined text-[16px] text-slate-500">history</span>' +
              '<span>History</span>' +
            '</button>' +

            '<!-- Action: Submit for Approval (Principal) vs Publish Timetable (Admin) -->' +
            (ROLE === 'principal'
              ? ('<button class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-[#176B45] text-white  text-xs font-medium transition-all shadow-xs cursor-pointer" data-act="open-submit-approval-modal" title="Submit completed timetable draft for Administration approval">' +
                  '<span class="material-symbols-outlined text-[16px]">send</span>' +
                  '<span>Submit for Approval</span>' +
                '</button>')
              : ('<button class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-[#176B45] text-white  text-xs font-medium transition-all shadow-xs cursor-pointer" data-act="open-publish-modal" title="Publish official schedule to teacher and student portals">' +
                  '<span class="material-symbols-outlined text-[16px]">rocket_launch</span>' +
                  '<span>Publish Timetable</span>' +
                '</button>')
            ) +
          '</div>' +
        '</div>' +

        '<!-- Cohort Filter Pills (Visible when in Class View) -->' +
        (!isTeacherView && !isSchoolView
          ? ('<div class="mt-3 pt-3 flex flex-wrap items-center gap-1.5 border-t border-slate-100 overflow-x-auto no-scrollbar">' +
              '<span class="text-xs text-slate-500 font-medium uppercase tracking-wider shrink-0 mr-1">Cohort:</span>' +
              state.classes.map(function (c) {
                var isSel = (c.id === curClass.id);
                return '<button class="px-3 py-1 rounded-full text-xs font-medium shrink-0 transition-colors cursor-pointer ' +
                  (isSel ? 'bg-[#176B45] text-white shadow-xs' : 'bg-slate-100 text-slate-700 ') + '" ' +
                  'data-act="set-class-cohort" data-id="' + esc(c.id) + '">' +
                  esc(D.toEnClass(c.display || c.id)) +
                '</button>';
              }).join('') +
            '</div>')
          : '') +
      '</div>';

    // Full-Width Lesson Strip (Directly below toolbar like screenshot)
    var lessonStripHtml =
      '<div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-3.5 sm:p-4 mb-4">' +
        '<div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2.5 pb-2.5 border-b border-slate-100">' +
          '<div class="flex items-center gap-2">' +
            '<span class="material-symbols-outlined text-[#176B45] text-[20px]">touch_app</span>' +
            '<span class="text-xs sm:text-sm font-medium text-slate-900">' +
              'Remaining Lessons (' + totalRemaining + '):' +
            '</span>' +
            '<span class="text-xs text-slate-500 font-normal hidden sm:inline">' +
              'Drag chips directly onto the weekly timetable grid' +
            '</span>' +
          '</div>' +
          '<div class="flex items-center gap-2">' +
            '<button class="px-3 py-1.5 rounded-lg bg-[#176B45]  text-white font-medium text-xs flex items-center gap-1.5 transition-colors shadow-xs cursor-pointer" ' +
              'data-act="auto-schedule-current" title="Auto-schedule unplaced lessons for this ' + (isTeacherView ? 'teacher' : 'class') + '">' +
              '<span class="material-symbols-outlined text-[15px]">auto_fix_high</span>' +
              '<span>' + (isTeacherView ? 'Auto-Schedule Teacher' : 'Auto-Schedule Class') + '</span>' +
            '</button>' +
          '</div>' +
        '</div>' +
        '<div class="flex flex-wrap items-center gap-2 pt-3">' +
          chipsHtml +
        '</div>' +
      '</div>';

    var innerView = '';
    if (isSchoolView) {
      innerView = previewModernHtml();
    } else if (isTeacherView) {
      innerView = teacherViewModernHtml();
    } else {
      innerView = classMasterModernHtml(curClass, classDisplay, homeroomTeacher, roomInfo, classPlaced, classCapacity);
    }

    var moveBarHtml = '';
    if (local.targetKey && ctx.grid[local.targetKey]) {
      var tCell = ctx.grid[local.targetKey];
      var p = D.parseGridKey(local.targetKey);
      var subNameKh = formatKhmerSubjectName(tCell.subject_name || tCell.short_name);
      var tchr = (ctx.state.teachers || []).filter(function (t) { return t.id === tCell.teacher_id; })[0];
      var tchrName = tchr ? (tchr.name_en || D.toEnTeacher(tchr.name_kh) || tchr.code) : (tCell.teacher_code || '');
      var clName = D.toEnClass(clsMap(ctx.state)[p.class_id] || p.class_id);

      moveBarHtml = '<div class="fixed bottom-44 md:bottom-6 left-1/2 -translate-x-1/2 bg-white rounded-2xl shadow-2xl border border-emerald-200 px-5 py-3.5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 sm:gap-6 z-50" style="max-width: 680px; width: 92%;">' +
        '<div class="min-w-0 flex-1">' +
          '<div class="text-xs font-medium text-blue-700 flex items-center gap-1.5">' +
            '<span class="w-2 h-2 rounded-full bg-blue-600 animate-pulse"></span>' +
            '<span>Move / Swap Active:</span>' +
          '</div>' +
          '<div class="text-sm font-medium text-slate-900 mt-0.5 truncate">' +
            'Class ' + esc(clName) + ' · ' + esc(subNameKh) + ' · ' + esc(tchrName) + ' (' + esc(D.toEnDay(p.day)) + ' Period ' + p.period + ')' +
          '</div>' +
          '<div class="text-[11px] text-slate-500 mt-0.5 truncate">' +
            'Tap an empty cell to move, tap an occupied cell to swap, or Esc to cancel' +
          '</div>' +
        '</div>' +
        '<div class="flex items-center gap-2 shrink-0 self-end sm:self-center">' +
          '<button class="px-3 py-1.5 rounded-lg border border-slate-200 text-slate-600  text-xs font-medium transition-colors cursor-pointer" data-act="cancel-move">' +
            'Cancel (Esc)' +
          '</button>' +
          '<button class="px-3 py-1.5 rounded-lg bg-rose-50 text-rose-700  border border-rose-200 text-xs font-medium transition-colors flex items-center gap-1 cursor-pointer" data-act="delete-placed-lesson" data-key="' + esc(local.targetKey) + '">' +
            '<span class="material-symbols-outlined text-[14px]">delete</span>' +
            '<span>Remove</span>' +
          '</button>' +
        '</div>' +
      '</div>';
    }

    var pageChromeHtml = '<div class="ks-exec-block">' +
      executiveHeadHtml() +
      kpiHtml() +
      moduleNavHtml() +
    '</div>';

    // Compact sticky bottom action bar (mobile only; CSS hides it elsewhere).
    var pub = ctx.state.published || null;
    var mobileActionHtml =
      '<div class="ks-mobile-actionbar ks-no-print">' +
        '<div class="ks-mobile-status">' +
          '<span class="lbl">' + esc(timetableName) + ' · ' + esc(campusName) + '</span>' +
          '<span class="val">' + (pub ? 'Published v' + pub.version : 'Draft') +
            (ctx.saveStatus === 'dirty' ? ' · Unsaved' : (local.lastSavedAt ? ' · ' + local.lastSavedAt : '')) +
            (conflictsCount ? ' · ' + conflictsCount + ' conflicts' : '') + '</span>' +
        '</div>' +
        '<button class="ks-btn" data-act="preview-toggle" title="Preview">' +
          '<span class="material-symbols-outlined text-[16px]">visibility</span><span>Preview</span></button>' +
        '<button class="ks-btn" data-act="save-draft" title="Save Draft">' +
          '<span class="material-symbols-outlined text-[16px]">save</span><span>Save</span></button>' +
        (ROLE === 'principal'
          ? ('<button class="ks-btn publish" data-act="open-submit-approval-modal" title="Submit Timetable for Approval">' +
              '<span class="material-symbols-outlined text-[16px]">send</span><span>Submit</span></button>')
          : ('<button class="ks-btn publish" data-act="open-publish-modal" title="Publish Timetable">' +
              '<span class="material-symbols-outlined text-[16px]">rocket_launch</span><span>Publish</span></button>')
        ) +
      '</div>';

    return '<div class="relative w-full pb-28 md:pb-12">' +
      '<div class="max-w-[1680px] w-full mx-auto px-3 sm:px-4 lg:px-6 space-y-4 pt-2 sm:pt-4">' +
        pageChromeHtml +
        toolbarHtml +
        lessonStripHtml +
        innerView +
        insightsHtml() +
      '</div>' +
      moveBarHtml +
      mobileActionHtml +
    '</div>';
  }


  function classMasterModernHtml(curClass, classDisplay, homeroomTeacher, roomInfo, classPlaced, classCapacity) {
    var state = ctx.state, days = state.settings.days;
    var periods = state.settings.periods;

    var conflictKeys = {};
    E.conflicts().forEach(function (c) { if (c.key) conflictKeys[c.key] = c.severity; });

    // Remaining assignments list for current class (for Right Rail)
    var assignments = (state.assignments || []).filter(function (a) { return a.class_id === curClass.id; });
    var remainingListHtml = '';
    var placedCounts = {};
    Object.keys(ctx.grid).forEach(function (k) {
      var c = ctx.grid[k];
      if (c && c.class_id === curClass.id) {
        var sk = c.class_id + '|' + c.subject_id;
        placedCounts[sk] = (placedCounts[sk] || 0) + 1;
      }
    });

    if (assignments.length > 0) {
      remainingListHtml = assignments.map(function (asg) {
        var sub = (state.subjects || []).filter(function (s) { return s.id === asg.subject_id; })[0] || {};
        var tchr = (state.teachers || []).filter(function (t) { return t.id === asg.teacher_id; })[0] || {};
        var subName = formatKhmerSubjectName(sub.name_en || sub.name_kh);
        var tName = tchr.name_en || D.toEnTeacher(tchr.name_kh) || tchr.name_kh || tchr.code || '';
        var quota = asg.lessons || sub.lessons_per_week || 2;
        var scheduled = placedCounts[asg.class_id + '|' + asg.subject_id] || 0;
        var rem = Math.max(0, quota - scheduled);
        var subColor = getSubjectBoxColor(asg.subject_id, subName, sub.color);
        var pct = Math.min(100, Math.round((scheduled / quota) * 100));
        var chipId = asg.class_id + '|' + asg.subject_id + '|' + asg.teacher_id;

        return '<div class="p-3 rounded-xl border border-slate-200/80 bg-white  transition-all space-y-2 select-none" ' +
          'draggable="true" data-drag-chip="' + esc(chipId) + '" title="Drag to schedule ' + esc(subName) + '">' +
          '<div class="flex items-start justify-between gap-2">' +
            '<div class="min-w-0 flex-1">' +
              '<div class="flex items-center gap-1.5 text-xs font-medium text-slate-900 truncate">' +
                '<span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:' + esc(subColor) + ';"></span>' +
                '<span class="truncate">' + esc(subName) + '</span>' +
              '</div>' +
              '<div class="text-[11px] text-slate-500 font-normal mt-0.5 truncate">' +
                esc(tchr.code + ' · ' + tName) +
              '</div>' +
            '</div>' +
            '<span class="px-2 py-0.5 rounded-full text-[11px] font-medium font-mono shrink-0 ' +
              (rem ? 'bg-amber-50 text-amber-700 border border-amber-200/60' : 'bg-emerald-50 text-emerald-700 border border-emerald-200/60') + '">' +
              (rem ? (rem + ' left') : 'Complete') +
            '</span>' +
          '</div>' +
          '<div class="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden">' +
            '<div class="h-full rounded-full transition-all ' + (rem ? 'bg-[#176B45]' : 'bg-emerald-500') + '" style="width:' + pct + '%;"></div>' +
          '</div>' +
          '<div class="flex items-center justify-between pt-1 text-[11px]">' +
            '<button class="px-2 py-1 rounded text-slate-700 bg-slate-100  transition-colors font-medium cursor-pointer" ' +
              'data-act="select-right-lesson" data-chip-id="' + esc(chipId) + '">' +
              'Select Lesson' +
            '</button>' +
            '<button class="px-2 py-1 rounded text-[#176B45]  transition-colors font-medium cursor-pointer" ' +
              'data-act="find-slot" data-chip-id="' + esc(chipId) + '">' +
              'Find Slot' +
            '</button>' +
          '</div>' +
        '</div>';
      }).join('');
    } else {
      remainingListHtml = '<div class="text-xs text-slate-400 py-3 text-center">No subjects assigned for this class yet</div>';
    }

    // Workload summary
    var classPct = Math.min(100, Math.round((classPlaced / (classCapacity || 34)) * 100));

    // Matrix Grid Rows (Morning 1-5, Lunch Break, Afternoon 1-5)
    var morningPeriods = periods.filter(function (p) { return p.shift === 'ព្រឹក'; });
    var afternoonPeriods = periods.filter(function (p) { return p.shift === 'រសៀល'; });
    if (!morningPeriods.length) morningPeriods = periods.slice(0, 5);
    if (!afternoonPeriods.length) afternoonPeriods = periods.slice(5, 10);

    var activeDays = days;
    var isMobile = false; // rendered with responsive table styles

    function renderClassRow(p, isLastMorning) {
      var shiftNameEn = D.toEnShift(p.shift);
      var borderBottomClass = isLastMorning ? 'border-b-2 border-b-slate-300' : 'border-b border-slate-200';
      var cellsHtml = activeDays.map(function (day) {
        var key = D.gridKey(day, p.shift, p.number, curClass.id);
        var cell = ctx.grid[key];
        var hasConflict = !!conflictKeys[key];
        var isTarget = (local.targetKey === key);
        var isHighlighted = (local.highlightSlotKey === key);

        if (cell) {
          var subNameKh = formatKhmerSubjectName(cell.subject_name || cell.short_name);
          var tchrCode = cell.teacher_code || '';
          var codeTag = classDisplay + (tchrCode ? (' · ' + tchrCode) : '');
          var cellBg = getSubjectBoxColor(cell.subject_id, subNameKh, cell.color);

          return '<td class="p-0 border border-slate-200 text-center align-middle h-14 min-h-[58px] relative bg-white ' + borderBottomClass + '" data-cell-drop="' + esc(key) + '">' +
            '<button class="ks-cell-btn w-full h-full min-h-[58px] px-1 py-1 flex flex-col items-center justify-center text-center cursor-grab active:cursor-grabbing select-none transition-all  group relative ' +
              (hasConflict ? 'ring-2 ring-rose-500 ring-inset bg-rose-100 text-rose-950' : (isTarget ? 'ring-2 ring-blue-600 ring-inset z-10' : (isHighlighted ? 'ks-slot-pulse ring-2 ring-blue-500 ring-inset' : ''))) + '" ' +
              'style="background:' + esc(cellBg) + ';" ' +
              'data-act="cell" data-key="' + esc(key) + '" draggable="true" data-drag-placed="' + esc(key) + '" ' +
              'title="' + esc(subNameKh + ' · ' + codeTag + ' · Click for Quick Editor') + '">' +
              '<span class="font-medium text-xs sm:text-[13px] text-slate-900 leading-tight block truncate max-w-full">' +
                esc(subNameKh) +
              '</span>' +
              '<span class="text-[10px] sm:text-[11px] font-normal text-slate-700/90 mt-0.5 leading-tight block truncate max-w-full font-sans">' +
                esc(codeTag) +
              '</span>' +
            '</button>' +
          '</td>';
        } else {
          return '<td class="p-0 border border-slate-200 text-center align-middle h-14 min-h-[58px] bg-white relative ' + borderBottomClass + '" data-cell-drop="' + esc(key) + '">' +
            '<button class="ks-cell-btn w-full h-full min-h-[58px] flex items-center justify-center  transition-colors group select-none ' +
              (isTarget ? 'ring-2 ring-blue-500 ring-inset bg-blue-50/20' : (isHighlighted ? 'ks-slot-pulse ring-2 ring-blue-500 ring-inset' : '')) + '" ' +
              'data-act="cell" data-key="' + esc(key) + '" title="Empty Slot · Tap or drag chip to place">' +
              '<span class="opacity-0  text-slate-400 text-sm material-symbols-outlined transition-opacity">add</span>' +
            '</button>' +
          '</td>';
        }
      }).join('');

      return '<tr class=" transition-colors">' +
        '<td class="ks-sticky-time time-col py-2 px-1 text-center bg-slate-50 border border-slate-200 w-20 sm:w-24 ' + borderBottomClass + '">' +
          '<div class="font-medium text-xs sm:text-[13px] text-slate-800 leading-snug">' + shiftNameEn + ' ' + p.number + '</div>' +
          '<div class="font-mono text-[10px] sm:text-[11px] text-slate-500 leading-snug mt-0.5">' + esc(p.start) + '–' + esc(p.end) + '</div>' +
        '</td>' +
        cellsHtml +
      '</tr>';
    }

    var tableRows = '';
    morningPeriods.forEach(function (p, idx) {
      tableRows += renderClassRow(p, idx === morningPeriods.length - 1);
    });

    // Midday Break separator row
    tableRows += '<tr class="bg-slate-100/70 border-y-2 border-slate-300 select-none">' +
      '<td colspan="' + (activeDays.length + 1) + '" class="py-1 px-4 text-center text-[11px] text-slate-600 font-medium tracking-wide">' +
        '<div class="flex items-center justify-center gap-2">' +
          '<span class="w-8 h-px bg-slate-300"></span>' +
          '<span>11:10–13:00 · Lunch &amp; Midday Break</span>' +
          '<span class="w-8 h-px bg-slate-300"></span>' +
        '</div>' +
      '</td>' +
    '</tr>';

    afternoonPeriods.forEach(function (p) {
      tableRows += renderClassRow(p, false);
    });

    return '<div class="grid grid-cols-1 xl:grid-cols-4 gap-4">' +
      '<!-- Left: Timetable Grid (~75%) -->' +
      '<div class="xl:col-span-3 space-y-4">' +
        '<!-- Timetable Matrix Grid -->' +
        '<div class="ks-timetable-container bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-x-auto">' +
          '<table class="ks-timetable-grid w-full text-center border-collapse min-w-[700px] bg-white table-fixed">' +
            '<thead>' +
              '<tr class="bg-slate-50 text-slate-800 text-[13px] font-medium border-b border-slate-200">' +
                '<th class="ks-sticky-corner py-2.5 px-1 w-20 sm:w-24 text-center font-medium border border-slate-200 bg-slate-50">Time</th>' +
                activeDays.map(function (d) {
                  return '<th class="ks-sticky-th py-2.5 px-1 text-center font-medium border border-slate-200 bg-slate-50">' + esc(D.toEnDay(d)) + '</th>';
                }).join('') +
              '</tr>' +
            '</thead>' +
            '<tbody class="divide-y-0 text-slate-900">' +
              tableRows +
            '</tbody>' +
          '</table>' +
        '</div>' +
      '</div>' +

      '<!-- Right: Remaining Lessons & Scheduling Information (~25%) -->' +
      '<div class="xl:col-span-1 space-y-4">' +
        '<!-- Class Workload Progress Card -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-2.5">' +
          '<div class="flex items-center justify-between text-xs font-medium text-slate-900">' +
            '<span>Class Workload</span>' +
            '<span class="font-mono text-slate-600">' + classPlaced + ' / ' + classCapacity + ' Periods</span>' +
          '</div>' +
          '<div class="w-full bg-slate-100 h-2 rounded-full overflow-hidden">' +
            '<div class="h-full bg-[#176B45] rounded-full transition-all" style="width:' + classPct + '%;"></div>' +
          '</div>' +
          '<div class="flex items-center justify-between text-[11px] text-slate-500">' +
            '<span>' + classPct + '% Scheduled</span>' +
            '<span>' + Math.max(0, classCapacity - classPlaced) + ' Periods Left</span>' +
          '</div>' +
        '</div>' +

        '<!-- Remaining Assignments Vertically Scrollable List -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-3">' +
          '<div class="flex items-center justify-between pb-2 border-b border-slate-100">' +
            '<div class="flex items-center gap-1.5">' +
              '<span class="material-symbols-outlined text-[18px] text-[#176B45]">list_alt</span>' +
              '<h4 class="text-xs sm:text-sm font-medium text-slate-900">Remaining Assignments</h4>' +
            '</div>' +
            '<span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-medium bg-slate-100 text-slate-700">' +
              assignments.length +
            '</span>' +
          '</div>' +
          '<div class="space-y-2 max-h-[440px] overflow-y-auto pr-1">' +
            remainingListHtml +
          '</div>' +
        '</div>' +

        '<!-- Conflict Audit Summary Card -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-2.5">' +
          '<div class="flex items-center justify-between">' +
            '<div class="flex items-center gap-1.5">' +
              '<span class="material-symbols-outlined text-[18px] ' + (E.conflicts().length ? 'text-rose-600' : 'text-emerald-600') + '">verified</span>' +
              '<h4 class="text-xs sm:text-sm font-medium text-slate-900">Conflict Audit</h4>' +
            '</div>' +
            '<button class="text-xs text-[#176B45]  font-medium cursor-pointer" data-act="conflicts">' +
              'View All' +
            '</button>' +
          '</div>' +
          (E.conflicts().length
            ? ('<div class="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs font-medium flex items-center gap-2">' +
                '<span class="material-symbols-outlined text-[18px] text-rose-600">error</span>' +
                '<span>' + E.conflicts().length + ' schedule collisions detected</span>' +
              '</div>')
            : ('<div class="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium flex items-center gap-2">' +
                '<span class="material-symbols-outlined text-[18px] text-emerald-600">check_circle</span>' +
                '<span>Zero conflicts · Timetable is valid</span>' +
              '</div>')
          ) +
        '</div>' +
      '</div>' +
    '</div>';
  }

  function teacherViewModernHtml() {
    var state = ctx.state, days = state.settings.days, periods = state.settings.periods;
    var t = state.teachers.filter(function (x) { return x.id === local.selectedTeacherId; })[0] || state.teachers[0];
    var tName = t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh;

    var teacherPlacedCount = 0;
    Object.keys(ctx.grid).forEach(function (k) {
      var c = ctx.grid[k];
      if (c && c.teacher_id === t.id) teacherPlacedCount++;
    });

    var targetHours = t.target || 17;
    var teacherPct = Math.min(100, Math.round((teacherPlacedCount / targetHours) * 100));

    // Teacher's remaining assignments across all classes
    var teacherAssignments = (state.assignments || []).filter(function (a) { return a.teacher_id === t.id; });
    var placedCounts = {};
    Object.keys(ctx.grid).forEach(function (k) {
      var c = ctx.grid[k];
      if (c && c.teacher_id === t.id) {
        var sk = c.class_id + '|' + c.subject_id;
        placedCounts[sk] = (placedCounts[sk] || 0) + 1;
      }
    });

    var remainingTeacherHtml = '';
    if (teacherAssignments.length > 0) {
      remainingTeacherHtml = teacherAssignments.map(function (asg) {
        var sub = (state.subjects || []).filter(function (s) { return s.id === asg.subject_id; })[0] || {};
        var cl = (state.classes || []).filter(function (c) { return c.id === asg.class_id; })[0] || {};
        var subName = formatKhmerSubjectName(sub.name_en || sub.name_kh);
        var clDisplay = D.toEnClass(cl.display || asg.class_id);
        var quota = asg.lessons || sub.lessons_per_week || 2;
        var scheduled = placedCounts[asg.class_id + '|' + asg.subject_id] || 0;
        var rem = Math.max(0, quota - scheduled);
        var subColor = getSubjectBoxColor(asg.subject_id, subName, sub.color);
        var pct = Math.min(100, Math.round((scheduled / quota) * 100));
        var chipId = asg.class_id + '|' + asg.subject_id + '|' + asg.teacher_id;

        return '<div class="p-3 rounded-xl border border-slate-200/80 bg-white  transition-all space-y-2 select-none" ' +
          'draggable="true" data-drag-chip="' + esc(chipId) + '" title="Drag to schedule Class ' + esc(clDisplay) + '">' +
          '<div class="flex items-start justify-between gap-2">' +
            '<div class="min-w-0 flex-1">' +
              '<div class="flex items-center gap-1.5 text-xs font-medium text-slate-900 truncate">' +
                '<span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:' + esc(subColor) + ';"></span>' +
                '<span class="truncate">Class ' + esc(clDisplay) + ' — ' + esc(subName) + '</span>' +
              '</div>' +
              '<div class="text-[11px] text-slate-500 font-normal mt-0.5 truncate">' +
                esc(t.code + ' · ' + tName) +
              '</div>' +
            '</div>' +
            '<span class="px-2 py-0.5 rounded-full text-[11px] font-medium font-mono shrink-0 ' +
              (rem ? 'bg-amber-50 text-amber-700 border border-amber-200/60' : 'bg-emerald-50 text-emerald-700 border border-emerald-200/60') + '">' +
              (rem ? (rem + ' left') : 'Complete') +
            '</span>' +
          '</div>' +
          '<div class="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden">' +
            '<div class="h-full rounded-full transition-all ' + (rem ? 'bg-[#176B45]' : 'bg-emerald-500') + '" style="width:' + pct + '%;"></div>' +
          '</div>' +
          '<div class="flex items-center justify-between pt-1 text-[11px]">' +
            '<button class="px-2 py-1 rounded text-slate-700 bg-slate-100  transition-colors font-medium cursor-pointer" ' +
              'data-act="select-right-lesson" data-chip-id="' + esc(chipId) + '">' +
              'Select Lesson' +
            '</button>' +
            '<button class="px-2 py-1 rounded text-[#176B45]  transition-colors font-medium cursor-pointer" ' +
              'data-act="find-slot" data-chip-id="' + esc(chipId) + '">' +
              'Find Slot' +
            '</button>' +
          '</div>' +
        '</div>';
      }).join('');
    } else {
      remainingTeacherHtml = '<div class="text-xs text-slate-400 py-3 text-center">No assignments configured for this faculty</div>';
    }

    var morningPeriods = periods.filter(function (p) { return p.shift === 'ព្រឹក'; });
    var afternoonPeriods = periods.filter(function (p) { return p.shift === 'រសៀល'; });
    if (!morningPeriods.length) morningPeriods = periods.slice(0, 5);
    if (!afternoonPeriods.length) afternoonPeriods = periods.slice(5, 10);

    function renderTeacherPeriodRow(p, isLastMorning) {
      var shiftNameEn = D.toEnShift(p.shift);
      var borderBottomClass = isLastMorning ? 'border-b-2 border-b-slate-300' : 'border-b border-slate-200';
      var cellsHtml = days.map(function (day) {
        var foundCell = null;
        var cellKey = null;
        Object.keys(ctx.grid).forEach(function (k) {
          var c = ctx.grid[k];
          if (c && c.teacher_id === t.id) {
            var pk = D.parseGridKey(k);
            if (pk.day === day && pk.shift === p.shift && pk.period === p.number) {
              foundCell = c;
              cellKey = k;
            }
          }
        });

        if (foundCell) {
          var subKh = formatKhmerSubjectName(foundCell.subject_name || foundCell.short_name);
          var clName = D.toEnClass(clsMap(state)[foundCell.class_id] || foundCell.class_id) || '7A';
          var codeTag = clName + ' · ' + (foundCell.teacher_code || t.code);
          var cellBg = getSubjectBoxColor(foundCell.subject_id, subKh, foundCell.color);

          return '<td class="p-0 border border-slate-200 text-center align-middle h-14 min-h-[58px] relative bg-white ' + borderBottomClass + '" data-cell-drop="' + esc(cellKey) + '">' +
            '<button class="ks-cell-btn w-full h-full min-h-[58px] px-1 py-1 flex flex-col items-center justify-center text-center cursor-grab active:cursor-grabbing select-none transition-all  group relative" ' +
              'style="background:' + esc(cellBg) + ';" ' +
              'data-act="cell" data-key="' + esc(cellKey) + '" draggable="true" data-drag-placed="' + esc(cellKey) + '" ' +
              'title="' + esc(subKh + ' · ' + codeTag + ' · Click for Quick Editor') + '">' +
              '<span class="font-medium text-xs sm:text-[13px] text-slate-900 leading-tight block truncate max-w-full">' +
                esc(subKh) +
              '</span>' +
              '<span class="text-[10px] sm:text-[11px] font-normal text-slate-700/90 mt-0.5 leading-tight block truncate max-w-full font-sans">' +
                esc(codeTag) +
              '</span>' +
            '</button>' +
          '</td>';
        } else {
          var emptyKey = D.gridKey(day, p.shift, p.number, 'class_7A');
          return '<td class="p-0 border border-slate-200 text-center align-middle h-14 min-h-[58px] bg-white relative ' + borderBottomClass + '" data-cell-drop="' + esc(emptyKey) + '">' +
            '<button class="ks-cell-btn w-full h-full min-h-[58px] flex items-center justify-center  transition-colors group select-none" ' +
              'data-act="cell" data-key="' + esc(emptyKey) + '" title="Available Slot · Drop or tap chip to schedule">' +
              '<span class="opacity-0  text-slate-400 text-sm material-symbols-outlined transition-opacity">add</span>' +
            '</button>' +
          '</td>';
        }
      }).join('');

      return '<tr class=" transition-colors">' +
        '<td class="ks-sticky-time time-col py-2 px-1 text-center bg-slate-50 border border-slate-200 w-20 sm:w-24 ' + borderBottomClass + '">' +
          '<div class="font-medium text-xs sm:text-[13px] text-slate-800 leading-snug">' + shiftNameEn + ' ' + p.number + '</div>' +
          '<div class="font-mono text-[10px] sm:text-[11px] text-slate-500 leading-snug mt-0.5">' + esc(p.start) + '–' + esc(p.end) + '</div>' +
        '</td>' +
        cellsHtml +
      '</tr>';
    }

    var tableRows = '';
    morningPeriods.forEach(function (p, idx) {
      tableRows += renderTeacherPeriodRow(p, idx === morningPeriods.length - 1);
    });

    tableRows += '<tr class="bg-slate-100/70 border-y-2 border-slate-300 select-none">' +
      '<td colspan="' + (days.length + 1) + '" class="py-1 px-4 text-center text-[11px] text-slate-600 font-medium tracking-wide">' +
        '<div class="flex items-center justify-center gap-2">' +
          '<span class="w-8 h-px bg-slate-300"></span>' +
          '<span>11:10–13:00 · Lunch &amp; Midday Break</span>' +
          '<span class="w-8 h-px bg-slate-300"></span>' +
        '</div>' +
      '</td>' +
    '</tr>';

    afternoonPeriods.forEach(function (p) {
      tableRows += renderTeacherPeriodRow(p, false);
    });

    return '<div class="grid grid-cols-1 xl:grid-cols-4 gap-4">' +
      '<!-- Left: Timetable Grid (~75%) -->' +
      '<div class="xl:col-span-3 space-y-4">' +
        '<!-- Timetable Matrix Grid -->' +
        '<div class="ks-timetable-container bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-x-auto">' +
          '<table class="ks-timetable-grid w-full text-center border-collapse min-w-[700px] bg-white table-fixed">' +
            '<thead>' +
              '<tr class="bg-slate-50 text-slate-800 text-[13px] font-medium border-b border-slate-200">' +
                '<th class="ks-sticky-corner py-2.5 px-1 w-20 sm:w-24 text-center font-medium border border-slate-200 bg-slate-50">Time</th>' +
                activeDays.map(function (d) {
                  return '<th class="ks-sticky-th py-2.5 px-1 text-center font-medium border border-slate-200 bg-slate-50">' + esc(D.toEnDay(d)) + '</th>';
                }).join('') +
              '</tr>' +
            '</thead>' +
            '<tbody class="divide-y-0 text-slate-900">' +
              tableRows +
            '</tbody>' +
          '</table>' +
        '</div>' +
      '</div>' +

      '<!-- Right: Remaining Lessons & Scheduling Information (~25%) -->' +
      '<div class="xl:col-span-1 space-y-4">' +
        '<!-- Class Workload Progress Card -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-2.5">' +
          '<div class="flex items-center justify-between text-xs font-medium text-slate-900">' +
            '<span>Class Workload</span>' +
            '<span class="font-mono text-slate-600">' + classPlaced + ' / ' + classCapacity + ' Periods</span>' +
          '</div>' +
          '<div class="w-full bg-slate-100 h-2 rounded-full overflow-hidden">' +
            '<div class="h-full bg-[#176B45] rounded-full transition-all" style="width:' + classPct + '%;"></div>' +
          '</div>' +
          '<div class="flex items-center justify-between text-[11px] text-slate-500">' +
            '<span>' + classPct + '% Scheduled</span>' +
            '<span>' + Math.max(0, classCapacity - classPlaced) + ' Periods Left</span>' +
          '</div>' +
        '</div>' +

        '<!-- Remaining Assignments Vertically Scrollable List -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-3">' +
          '<div class="flex items-center justify-between pb-2 border-b border-slate-100">' +
            '<div class="flex items-center gap-1.5">' +
              '<span class="material-symbols-outlined text-[18px] text-[#176B45]">list_alt</span>' +
              '<h4 class="text-xs sm:text-sm font-medium text-slate-900">Remaining Assignments</h4>' +
            '</div>' +
            '<span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-medium bg-slate-100 text-slate-700">' +
              assignments.length +
            '</span>' +
          '</div>' +
          '<div class="space-y-2 max-h-[440px] overflow-y-auto pr-1">' +
            remainingListHtml +
          '</div>' +
        '</div>' +

        '<!-- Conflict Audit Summary Card -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-2.5">' +
          '<div class="flex items-center justify-between">' +
            '<div class="flex items-center gap-1.5">' +
              '<span class="material-symbols-outlined text-[18px] ' + (E.conflicts().length ? 'text-rose-600' : 'text-emerald-600') + '">verified</span>' +
              '<h4 class="text-xs sm:text-sm font-medium text-slate-900">Conflict Audit</h4>' +
            '</div>' +
            '<button class="text-xs text-[#176B45]  font-medium cursor-pointer" data-act="conflicts">' +
              'View All' +
            '</button>' +
          '</div>' +
          (E.conflicts().length
            ? ('<div class="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs font-medium flex items-center gap-2">' +
                '<span class="material-symbols-outlined text-[18px] text-rose-600">error</span>' +
                '<span>' + E.conflicts().length + ' schedule collisions detected</span>' +
              '</div>')
            : ('<div class="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium flex items-center gap-2">' +
                '<span class="material-symbols-outlined text-[18px] text-emerald-600">check_circle</span>' +
                '<span>Zero conflicts · Timetable is valid</span>' +
              '</div>')
          ) +
        '</div>' +
      '</div>' +
    '</div>';
  }

  function teacherViewModernHtml() {
    var state = ctx.state, days = state.settings.days, periods = state.settings.periods;
    var t = state.teachers.filter(function (x) { return x.id === local.selectedTeacherId; })[0] || state.teachers[0];
    var tName = t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh;

    var teacherPlacedCount = 0;
    Object.keys(ctx.grid).forEach(function (k) {
      var c = ctx.grid[k];
      if (c && c.teacher_id === t.id) teacherPlacedCount++;
    });

    var targetHours = t.target || 17;
    var teacherPct = Math.min(100, Math.round((teacherPlacedCount / targetHours) * 100));

    // Teacher's remaining assignments across all classes
    var teacherAssignments = (state.assignments || []).filter(function (a) { return a.teacher_id === t.id; });
    var placedCounts = {};
    Object.keys(ctx.grid).forEach(function (k) {
      var c = ctx.grid[k];
      if (c && c.teacher_id === t.id) {
        var sk = c.class_id + '|' + c.subject_id;
        placedCounts[sk] = (placedCounts[sk] || 0) + 1;
      }
    });

    var remainingTeacherHtml = '';
    if (teacherAssignments.length > 0) {
      remainingTeacherHtml = teacherAssignments.map(function (asg) {
        var sub = (state.subjects || []).filter(function (s) { return s.id === asg.subject_id; })[0] || {};
        var cl = (state.classes || []).filter(function (c) { return c.id === asg.class_id; })[0] || {};
        var subName = formatKhmerSubjectName(sub.name_en || sub.name_kh);
        var clDisplay = D.toEnClass(cl.display || asg.class_id);
        var quota = asg.lessons || sub.lessons_per_week || 2;
        var scheduled = placedCounts[asg.class_id + '|' + asg.subject_id] || 0;
        var rem = Math.max(0, quota - scheduled);
        var subColor = getSubjectBoxColor(asg.subject_id, subName, sub.color);
        var pct = Math.min(100, Math.round((scheduled / quota) * 100));
        var chipId = asg.class_id + '|' + asg.subject_id + '|' + asg.teacher_id;

        return '<div class="p-3 rounded-xl border border-slate-200/80 bg-white  transition-all space-y-2 select-none" ' +
          'draggable="true" data-drag-chip="' + esc(chipId) + '" title="Drag to schedule Class ' + esc(clDisplay) + '">' +
          '<div class="flex items-start justify-between gap-2">' +
            '<div class="min-w-0 flex-1">' +
              '<div class="flex items-center gap-1.5 text-xs font-medium text-slate-900 truncate">' +
                '<span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:' + esc(subColor) + ';"></span>' +
                '<span class="truncate">Class ' + esc(clDisplay) + ' — ' + esc(subName) + '</span>' +
              '</div>' +
              '<div class="text-[11px] text-slate-500 font-normal mt-0.5 truncate">' +
                esc(t.code + ' · ' + tName) +
              '</div>' +
            '</div>' +
            '<span class="px-2 py-0.5 rounded-full text-[11px] font-medium font-mono shrink-0 ' +
              (rem ? 'bg-amber-50 text-amber-700 border border-amber-200/60' : 'bg-emerald-50 text-emerald-700 border border-emerald-200/60') + '">' +
              (rem ? (rem + ' left') : 'Complete') +
            '</span>' +
          '</div>' +
          '<div class="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden">' +
            '<div class="h-full rounded-full transition-all ' + (rem ? 'bg-[#176B45]' : 'bg-emerald-500') + '" style="width:' + pct + '%;"></div>' +
          '</div>' +
          '<div class="flex items-center justify-between pt-1 text-[11px]">' +
            '<button class="px-2 py-1 rounded text-slate-700 bg-slate-100  transition-colors font-medium cursor-pointer" ' +
              'data-act="select-right-lesson" data-chip-id="' + esc(chipId) + '">' +
              'Select Lesson' +
            '</button>' +
            '<button class="px-2 py-1 rounded text-[#176B45]  transition-colors font-medium cursor-pointer" ' +
              'data-act="find-slot" data-chip-id="' + esc(chipId) + '">' +
              'Find Slot' +
            '</button>' +
          '</div>' +
        '</div>';
      }).join('');
    } else {
      remainingTeacherHtml = '<div class="text-xs text-slate-400 py-3 text-center">No assignments configured for this faculty</div>';
    }

    var morningPeriods = periods.filter(function (p) { return p.shift === 'ព្រឹក'; });
    var afternoonPeriods = periods.filter(function (p) { return p.shift === 'រសៀល'; });
    if (!morningPeriods.length) morningPeriods = periods.slice(0, 5);
    if (!afternoonPeriods.length) afternoonPeriods = periods.slice(5, 10);

    function renderTeacherPeriodRow(p, isLastMorning) {
      var shiftNameEn = D.toEnShift(p.shift);
      var borderBottomClass = isLastMorning ? 'border-b-2 border-b-slate-300' : 'border-b border-slate-200';
      var cellsHtml = days.map(function (day) {
        var foundCell = null;
        var cellKey = null;
        Object.keys(ctx.grid).forEach(function (k) {
          var c = ctx.grid[k];
          if (c && c.teacher_id === t.id) {
            var pk = D.parseGridKey(k);
            if (pk.day === day && pk.shift === p.shift && pk.period === p.number) {
              foundCell = c;
              cellKey = k;
            }
          }
        });

        if (foundCell) {
          var subKh = formatKhmerSubjectName(foundCell.subject_name || foundCell.short_name);
          var clName = D.toEnClass(clsMap(state)[foundCell.class_id] || foundCell.class_id) || '7A';
          var codeTag = clName + ' · ' + (foundCell.teacher_code || t.code);
          var cellBg = getSubjectBoxColor(foundCell.subject_id, subKh, foundCell.color);

          return '<td class="p-0 border border-slate-200 text-center align-middle h-14 min-h-[58px] relative bg-white ' + borderBottomClass + '" data-cell-drop="' + esc(cellKey) + '">' +
            '<button class="ks-cell-btn w-full h-full min-h-[58px] px-1 py-1 flex flex-col items-center justify-center text-center cursor-grab active:cursor-grabbing select-none transition-all  group relative" ' +
              'style="background:' + esc(cellBg) + ';" ' +
              'data-act="cell" data-key="' + esc(cellKey) + '" draggable="true" data-drag-placed="' + esc(cellKey) + '" ' +
              'title="' + esc(subKh + ' · ' + codeTag + ' · Click for Quick Editor') + '">' +
              '<span class="font-medium text-xs sm:text-[13px] text-slate-900 leading-tight block truncate max-w-full">' +
                esc(subKh) +
              '</span>' +
              '<span class="text-[10px] sm:text-[11px] font-normal text-slate-700/90 mt-0.5 leading-tight block truncate max-w-full font-sans">' +
                esc(codeTag) +
              '</span>' +
            '</button>' +
          '</td>';
        } else {
          var emptyKey = D.gridKey(day, p.shift, p.number, 'class_7A');
          return '<td class="p-0 border border-slate-200 text-center align-middle h-14 min-h-[58px] bg-white relative ' + borderBottomClass + '" data-cell-drop="' + esc(emptyKey) + '">' +
            '<button class="ks-cell-btn w-full h-full min-h-[58px] flex items-center justify-center  transition-colors group select-none" ' +
              'data-act="cell" data-key="' + esc(emptyKey) + '" title="Available Slot · Drop or tap chip to schedule">' +
              '<span class="opacity-0  text-slate-400 text-sm material-symbols-outlined transition-opacity">add</span>' +
            '</button>' +
          '</td>';
        }
      }).join('');

      return '<tr class=" transition-colors">' +
        '<td class="ks-sticky-time time-col py-2 px-1 text-center bg-slate-50 border border-slate-200 w-20 sm:w-24 ' + borderBottomClass + '">' +
          '<div class="font-medium text-xs sm:text-[13px] text-slate-800 leading-snug">' + shiftNameEn + ' ' + p.number + '</div>' +
          '<div class="font-mono text-[10px] sm:text-[11px] text-slate-500 leading-snug mt-0.5">' + esc(p.start) + '–' + esc(p.end) + '</div>' +
        '</td>' +
        cellsHtml +
      '</tr>';
    }

    var tableRows = '';
    morningPeriods.forEach(function (p, idx) {
      tableRows += renderTeacherPeriodRow(p, idx === morningPeriods.length - 1);
    });

    tableRows += '<tr class="bg-slate-100/70 border-y-2 border-slate-300 select-none">' +
      '<td colspan="' + (days.length + 1) + '" class="py-1 px-4 text-center text-[11px] text-slate-600 font-medium tracking-wide">' +
        '<div class="flex items-center justify-center gap-2">' +
          '<span class="w-8 h-px bg-slate-300"></span>' +
          '<span>11:10–13:00 · Lunch &amp; Midday Break</span>' +
          '<span class="w-8 h-px bg-slate-300"></span>' +
        '</div>' +
      '</td>' +
    '</tr>';

    afternoonPeriods.forEach(function (p) {
      tableRows += renderTeacherPeriodRow(p, false);
    });

    return '<div class="grid grid-cols-1 xl:grid-cols-4 gap-4">' +
      '<!-- Left: Timetable Grid (~75%) -->' +
      '<div class="xl:col-span-3 space-y-4">' +
        '<!-- Teacher Header Banner -->' +
        '<div class="bg-white p-3.5 sm:p-4 rounded-2xl border border-slate-200/80 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">' +
          '<div class="flex items-center gap-3 min-w-0">' +
            '<div class="w-11 h-11 rounded-xl bg-[#176B45] text-white flex items-center justify-center font-medium text-base sm:text-lg shrink-0 shadow-xs">' +
              esc(t.code) +
            '</div>' +
            '<div class="min-w-0">' +
              '<div class="flex flex-wrap items-center gap-2">' +
                '<h3 class="text-sm sm:text-base md:text-lg text-slate-900 font-medium truncate">' +
                  esc(t.code + ' — ' + tName) +
                '</h3>' +
                '<span class="px-2 py-0.5 rounded text-[11px] bg-slate-100 text-slate-700 font-medium shrink-0">' +
                  'Target: ' + targetHours + ' hrs/wk' +
                '</span>' +
              '</div>' +
              '<p class="text-xs text-slate-500 truncate mt-0.5">' +
                'Department: ' + esc(t.department || 'General') + ' · Scheduled: ' + teacherPlacedCount + ' / ' + targetHours + ' hrs · ' +
                (teacherPlacedCount > targetHours ? '<span class="text-rose-600 font-medium">Overloaded</span>' : '<span class="text-emerald-700 font-medium">Within Target</span>') +
              '</p>' +
            '</div>' +
          '</div>' +
          '<div class="flex items-center gap-2 w-full sm:w-auto shrink-0 justify-end">' +
            '<button class="w-full sm:w-auto inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-slate-100  text-slate-800 text-xs font-medium transition-colors cursor-pointer" data-act="auto-schedule-current">' +
              '<span class="material-symbols-outlined text-[16px]">auto_fix_high</span>' +
              '<span>Auto-Schedule Faculty</span>' +
            '</button>' +
          '</div>' +
        '</div>' +

        '<!-- Timetable Matrix Grid -->' +
        '<div class="ks-timetable-container bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-x-auto">' +
          '<table class="ks-timetable-grid w-full text-center border-collapse min-w-[700px] bg-white table-fixed">' +
            '<thead>' +
              '<tr class="bg-slate-50 text-slate-800 text-[13px] font-medium border-b border-slate-200">' +
                '<th class="ks-sticky-corner py-2.5 px-1 w-20 sm:w-24 text-center font-medium border border-slate-200 bg-slate-50">Time</th>' +
                days.map(function (d) {
                  return '<th class="ks-sticky-th py-2.5 px-1 text-center font-medium border border-slate-200 bg-slate-50">' + esc(D.toEnDay(d)) + '</th>';
                }).join('') +
              '</tr>' +
            '</thead>' +
            '<tbody class="divide-y-0 text-slate-900">' +
              tableRows +
            '</tbody>' +
          '</table>' +
        '</div>' +
      '</div>' +

      '<!-- Right: Remaining Lessons & Scheduling Information (~25%) -->' +
      '<div class="xl:col-span-1 space-y-4">' +
        '<!-- Workload Progress Card -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-2.5">' +
          '<div class="flex items-center justify-between text-xs font-medium text-slate-900">' +
            '<span>Faculty Workload</span>' +
            '<span class="font-mono text-slate-600">' + teacherPlacedCount + ' / ' + targetHours + ' hrs</span>' +
          '</div>' +
          '<div class="w-full bg-slate-100 h-2 rounded-full overflow-hidden">' +
            '<div class="h-full bg-[#176B45] rounded-full transition-all" style="width:' + teacherPct + '%;"></div>' +
          '</div>' +
          '<div class="flex items-center justify-between text-[11px] text-slate-500">' +
            '<span>' + teacherPct + '% Scheduled</span>' +
            '<span>' + Math.max(0, targetHours - teacherPlacedCount) + ' hrs Remaining</span>' +
          '</div>' +
        '</div>' +

        '<!-- Remaining Assignments for Teacher Card -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-3">' +
          '<div class="flex items-center justify-between pb-2 border-b border-slate-100">' +
            '<div class="flex items-center gap-1.5">' +
              '<span class="material-symbols-outlined text-[18px] text-[#176B45]">list_alt</span>' +
              '<h4 class="text-xs sm:text-sm font-medium text-slate-900">Assigned Cohorts</h4>' +
            '</div>' +
            '<span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-medium bg-slate-100 text-slate-700">' +
              teacherAssignments.length +
            '</span>' +
          '</div>' +
          '<div class="space-y-2 max-h-[440px] overflow-y-auto pr-1">' +
            remainingTeacherHtml +
          '</div>' +
        '</div>' +

        '<!-- Conflict Audit Card -->' +
        '<div class="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-xs space-y-2.5">' +
          '<div class="flex items-center justify-between">' +
            '<div class="flex items-center gap-1.5">' +
              '<span class="material-symbols-outlined text-[18px] ' + (E.conflicts().length ? 'text-rose-600' : 'text-emerald-600') + '">verified</span>' +
              '<h4 class="text-xs sm:text-sm font-medium text-slate-900">Conflict Audit</h4>' +
            '</div>' +
            '<button class="text-xs text-[#176B45]  font-medium cursor-pointer" data-act="conflicts">' +
              'View All' +
            '</button>' +
          '</div>' +
          (E.conflicts().length
            ? ('<div class="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs font-medium flex items-center gap-2">' +
                '<span class="material-symbols-outlined text-[18px] text-rose-600">error</span>' +
                '<span>' + E.conflicts().length + ' schedule collisions detected</span>' +
              '</div>')
            : ('<div class="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium flex items-center gap-2">' +
                '<span class="material-symbols-outlined text-[18px] text-emerald-600">check_circle</span>' +
                '<span>Zero conflicts · Timetable is valid</span>' +
              '</div>')
          ) +
        '</div>' +
      '</div>' +
    '</div>';
  }

  function previewModernHtml() {
    var state = ctx.state, days = state.settings.days, periods = state.settings.periods;
    var shiftPeriods = periods.slice(0, 5);

    var header = '<tr>' +
      '<th class="py-3 px-4 text-left font-medium text-primary uppercase text-label-sm bg-surface-container-low border-b border-surface-container-high sticky left-0 z-10">Class</th>' +
      days.map(function (d) {
        return '<th colspan="' + shiftPeriods.length + '" class="py-3 px-2 text-center font-medium text-primary border-b border-surface-container-high bg-surface-container-low">' +
          esc(D.toEnDay(d)) +
        '</th>';
      }).join('') +
    '</tr>' +
    '<tr class="bg-surface-container-low/60 text-[11px] font-mono text-on-surface-variant">' +
      '<th class="py-1 px-4 text-left sticky left-0 bg-surface-container-low/60 z-10"></th>' +
      days.map(function () {
        return shiftPeriods.map(function (p) {
          return '<th class="py-1 px-1 text-center font-normal">P' + kh(p.number) + '</th>';
        }).join('');
      }).join('') +
    '</tr>';

    var rows = state.classes.map(function (c) {
      var cells = days.map(function (d) {
        return shiftPeriods.map(function (p) {
          var cell = ctx.grid[D.gridKey(d, p.shift, p.number, c.id)];
          if (cell) {
            var subKh = formatKhmerSubjectName(cell.short_name || cell.subject_name || '');
            var cellBg = getSubjectBoxColor(cell.subject_id, subKh, cell.color);
            return '<td class="p-1">' +
              '<div class="px-1.5 py-1 rounded text-center text-[11px] truncate font-medium" style="background:' + esc(cellBg) + ';color:#111827;" title="' + esc(subKh + ' · ' + cell.teacher_code) + '">' +
                esc(cell.teacher_code) +
              '</div>' +
            '</td>';
          } else {
            return '<td class="p-1"><div class="h-6 rounded bg-slate-100"></div></td>';
          }
        }).join('');
      }).join('');

      return '<tr class=" transition-colors border-b border-slate-200">' +
        '<td class="py-2 px-4 text-[13px] font-medium text-[#176B45] sticky left-0 bg-white z-10 whitespace-nowrap">' +
          'Class ' + esc(D.toEnClass(c.display || c.id)) +
        '</td>' +
        cells +
      '</tr>';
    }).join('');

    return '<div class="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-4 space-y-4">' +
      '<div class="flex items-center justify-between pb-3 border-b border-slate-100">' +
        '<div class="flex items-center gap-2">' +
          '<span class="material-symbols-outlined text-[22px] text-[#176B45]">table_chart</span>' +
          '<h3 class="text-base font-medium text-slate-900">School Master Preview Matrix</h3>' +
        '</div>' +
        '<button class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-[#176B45] text-white text-xs font-medium  transition-colors shadow-xs cursor-pointer" data-act="open-publish-modal">' +
          '<span class="material-symbols-outlined text-[16px]">rocket_launch</span>' +
          '<span>Publish to Teacher &amp; Student</span>' +
        '</button>' +
      '</div>' +
      '<div class="overflow-x-auto no-scrollbar">' +
        '<table class="w-full text-left border-collapse min-w-[900px]">' +
          '<thead>' + header + '</thead>' +
          '<tbody>' + rows + '</tbody>' +
        '</table>' +
      '</div>' +
    '</div>';
  }

  function previewHtml() {
    return previewModernHtml();
  }

  function moveOrSwapLesson(sourceKey, targetKey) {
    if (!sourceKey || !targetKey || sourceKey === targetKey) return false;
    var state = ctx.state;
    var sCell = state.grid[sourceKey];
    if (!sCell) return false;
    var tCell = state.grid[targetKey];
    var pSrc = D.parseGridKey(sourceKey);
    var pDst = D.parseGridKey(targetKey);

    if (tCell) {
      // SWAP lessons — Section 5 Interaction C
      // Validate both resulting placements
      var conf1 = E.validate(targetKey, sCell.subject_id, sCell.teacher_id, true);
      var err1 = conf1.filter(function (c) { return c.severity === 'error'; });
      var conf2 = E.validate(sourceKey, tCell.subject_id, tCell.teacher_id, true);
      var err2 = conf2.filter(function (c) { return c.severity === 'error'; });

      if (err1.length || err2.length) {
        var msg = (err1[0] && (err1[0].message_en || err1[0].message_kh)) ||
                  (err2[0] && (err2[0].message_en || err2[0].message_kh)) ||
                  'Cannot swap lessons: conflicting teacher or class schedule';
        toast(msg, 'error');
        return false;
      }

      var sClass = pSrc.class_id || sCell.class_id;
      var tClass = pDst.class_id || tCell.class_id;
      E.commit('Swap lessons ' + D.toEnDay(pSrc.day) + ' P' + pSrc.period + ' ↔ ' + D.toEnDay(pDst.day) + ' P' + pDst.period, function (s) {
        s.grid[targetKey] = {
          class_id: tClass, subject_id: sCell.subject_id, teacher_id: sCell.teacher_id,
          day: pDst.day, shift: pDst.shift, period: pDst.period, room: sCell.room, is_locked: sCell.is_locked
        };
        s.grid[sourceKey] = {
          class_id: sClass, subject_id: tCell.subject_id, teacher_id: tCell.teacher_id,
          day: pSrc.day, shift: pSrc.shift, period: pSrc.period, room: tCell.room, is_locked: tCell.is_locked
        };
      });
      toast('Swapped periods between ' + D.toEnDay(pSrc.day) + ' P' + pSrc.period + ' and ' + D.toEnDay(pDst.day) + ' P' + pDst.period, 'success');
    } else {
      // MOVE lesson — Section 5 Interaction B
      var confMove = E.validate(targetKey, sCell.subject_id, sCell.teacher_id, true);
      var errMove = confMove.filter(function (c) { return c.severity === 'error'; });
      if (errMove.length) {
        toast(errMove[0].message_en || errMove[0].message_kh || 'Cannot move lesson to this slot', 'error');
        return false;
      }

      var destClass = pDst.class_id || sCell.class_id;
      E.commit('Move lesson from ' + D.toEnDay(pSrc.day) + ' P' + pSrc.period + ' to ' + D.toEnDay(pDst.day) + ' P' + pDst.period, function (s) {
        s.grid[targetKey] = {
          class_id: destClass, subject_id: sCell.subject_id, teacher_id: sCell.teacher_id,
          day: pDst.day, shift: pDst.shift, period: pDst.period, room: sCell.room, is_locked: sCell.is_locked
        };
        delete s.grid[sourceKey];
      });
      toast('Moved period to ' + D.toEnDay(pDst.day) + ' Period ' + pDst.period, 'success');
    }
    local.targetKey = null;
    local.selectedChip = null;
    local.dragSourceKey = null;
    render();
    return true;
  }

  function handleDropOnKey(e, targetKey) {
    if (!targetKey) return;
    var payload = null;

    try {
      var jsonStr = e.dataTransfer.getData('application/json');
      if (jsonStr) payload = JSON.parse(jsonStr);
    } catch (err) {}

    if (!payload) {
      var raw = e.dataTransfer.getData('text/plain') || '';
      if (raw.indexOf('cell:') === 0) payload = { type: 'cell', sourceKey: raw.substring(5) };
      else if (raw.indexOf('chip:') === 0) payload = { type: 'chip', chipId: raw.substring(5) };
      else if (raw) payload = { type: 'chip', chipId: raw };
    }

    if (!payload && local.dragSourceKey) {
      payload = { type: 'cell', sourceKey: local.dragSourceKey };
    }

    if (!payload) return;

    if (payload.type === 'cell') {
      moveOrSwapLesson(payload.sourceKey, targetKey);
    } else if (payload.type === 'chip') {
      var allChips = E.chips().concat(E.chipsForTeacher ? E.chipsForTeacher(local.selectedTeacherId) : []);
      var chip = allChips.filter(function (c) { return c.id === payload.chipId; })[0];
      if (!chip) {
        (ctx.state.classes || []).forEach(function (cls) {
          if (chip) return;
          var cc = E.chips(cls.id).filter(function (c) { return c.id === payload.chipId; })[0];
          if (cc) chip = cc;
        });
      }
      if (!chip) return;

      var parts = D.parseGridKey(targetKey);
      var effectiveKey = D.gridKey(parts.day, parts.shift, parts.period, chip.class_id);

      var existing = ctx.grid[effectiveKey];
      if (existing) {
        // Attempt swap or reject
        toast('Slot is already occupied. Use drag to swap between scheduled periods.', 'warning');
        return;
      }

      var res = E.setCell(effectiveKey, { subject_id: chip.subject_id, teacher_id: chip.teacher_id }, { replace: false, label: 'Drag and drop place' });
      if (!res.ok) {
        var err = res.conflicts.filter(function (c) { return c.severity === 'error'; })[0];
        toast(err ? (err.message_en || err.message_kh) : 'Cannot place lesson here', 'error');
      } else {
        local.selectedChip = null;
        local.dragSourceKey = null;
        toast('Scheduled ' + formatKhmerSubjectName(chip.subject_name) + ' for Class ' + D.toEnClass(chip.class_id), 'success');
      }
    }
  }

  function attachBuilderInteractions() {
    var rootEl = document.getElementById('ks-root');
    if (!rootEl) return;

    var btnAuto = document.getElementById('btnAutoGenerate');
    if (btnAuto && !btnAuto.__bound) {
      btnAuto.__bound = true;
      btnAuto.addEventListener('click', function () {
        var icon = btnAuto.querySelector('.material-symbols-outlined');
        if (icon) icon.classList.add('animate-spin');
        setTimeout(function () {
          if (icon) icon.classList.remove('animate-spin');
        }, 800);
      });
    }

    // 1. Draggable unassigned chips from strip and right rail
    var chips = rootEl.querySelectorAll('[data-drag-chip]');
    chips.forEach(function (chip) {
      chip.setAttribute('draggable', 'true');
      chip.addEventListener('dragstart', function (e) {
        var chipId = chip.dataset.dragChip;
        e.dataTransfer.setData('application/json', JSON.stringify({ type: 'chip', chipId: chipId }));
        e.dataTransfer.setData('text/plain', 'chip:' + chipId);
        e.dataTransfer.effectAllowed = 'copyMove';
        chip.classList.add('is-dragging', 'opacity-50', 'scale-95');
        local.selectedChip = chipId;

        // Dynamic validation highlighting on drop cells
        var allChips = E.chips().concat(E.chipsForTeacher ? E.chipsForTeacher(local.selectedTeacherId) : []);
        var ch = allChips.filter(function (c) { return c.id === chipId; })[0];
        if (ch) {
          rootEl.querySelectorAll('td[data-cell-drop]').forEach(function (td) {
            var k = td.dataset.cellDrop;
            var p = D.parseGridKey(k);
            var effKey = D.gridKey(p.day, p.shift, p.period, ch.class_id);
            var conf = E.validate(effKey, ch.subject_id, ch.teacher_id, false);
            var errs = conf.filter(function (c) { return c.severity === 'error'; });
            if (errs.length) {
              td.classList.add('ks-drop-target-invalid');
            } else {
              td.classList.add('ks-drop-target-active');
            }
          });
        }
      });
      chip.addEventListener('dragend', function () {
        chip.classList.remove('is-dragging', 'opacity-50', 'scale-95');
        rootEl.querySelectorAll('.ks-drop-target-active, .ks-drop-target-invalid').forEach(function (el) {
          el.classList.remove('ks-drop-target-active', 'ks-drop-target-invalid');
        });
      });
    });

    // 2. Draggable placed lessons on the timetable grid
    var placedButtons = rootEl.querySelectorAll('[data-drag-placed]');
    placedButtons.forEach(function (btn) {
      btn.setAttribute('draggable', 'true');
      btn.addEventListener('dragstart', function (e) {
        var key = btn.dataset.dragPlaced;
        e.dataTransfer.setData('application/json', JSON.stringify({ type: 'cell', sourceKey: key }));
        e.dataTransfer.setData('text/plain', 'cell:' + key);
        e.dataTransfer.effectAllowed = 'move';
        btn.classList.add('opacity-40');
        local.dragSourceKey = key;
        local.targetKey = key;

        rootEl.querySelectorAll('td[data-cell-drop]').forEach(function (td) {
          if (td.dataset.cellDrop !== key) {
            td.classList.add('ks-drop-target-active');
          }
        });
      });
      btn.addEventListener('dragend', function () {
        btn.classList.remove('opacity-40');
        local.dragSourceKey = null;
        rootEl.querySelectorAll('.ks-drop-target-active, .ks-drop-target-invalid').forEach(function (el) {
          el.classList.remove('ks-drop-target-active', 'ks-drop-target-invalid');
        });
      });
    });

    // 3. Drop targets on all grid cells
    var dropTargets = rootEl.querySelectorAll('td[data-cell-drop]');
    dropTargets.forEach(function (el) {
      el.addEventListener('dragover', function (e) {
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
        var targetBtn = el.querySelector('[data-act="cell"]') || el;
        if (targetBtn) {
          targetBtn.classList.add('ring-2', 'ring-emerald-600', 'ring-inset', 'bg-emerald-50/40');
        }
      });
      el.addEventListener('dragleave', function (e) {
        if (!el.contains(e.relatedTarget)) {
          var targetBtn = el.querySelector('[data-act="cell"]') || el;
          if (targetBtn) {
            targetBtn.classList.remove('ring-2', 'ring-emerald-600', 'ring-inset', 'bg-emerald-50/40');
          }
        }
      });
      el.addEventListener('drop', function (e) {
        e.preventDefault();
        e.stopPropagation();
        var targetBtn = el.querySelector('[data-act="cell"]') || el;
        if (targetBtn) {
          targetBtn.classList.remove('ring-2', 'ring-emerald-600', 'ring-inset', 'bg-emerald-50/40');
        }
        var targetKey = el.dataset.cellDrop || el.dataset.key;
        if (targetKey) {
          handleDropOnKey(e, targetKey);
        }
      });
    });
  }


  /* ==========================================================================
     MODULE 4 & 5 — Subjects & Overview
     ========================================================================== */

  function subjectsHtml() {
    var state = ctx.state;
    var subjects = state.subjects || [];

    var rows = subjects.map(function (s, i) {
      return '<tr>' +
        '<td class="center">' + kh(i + 1) + '</td>' +
        '<td><span style="font-weight:500">' + esc(s.name_kh) + '</span></td>' +
        '<td>' + esc(s.name_en || D.toEnSubject(s.name_kh)) + '</td>' +
        '<td class="center"><span class="ks-tag">' + esc(s.code) + '</span></td>' +
        '<td class="center">' + esc(s.short_name || '') + '</td>' +
        '<td class="center"><span class="ks-color-dot" style="background:' + esc(s.color) + ';display:inline-block;width:16px;height:16px;border-radius:4px"></span> ' + esc(s.color) + '</td>' +
        '<td class="center">' + kh(s.lessons_per_week || 2) + ' hrs</td>' +
        '<td>' + esc(s.department || 'General') + '</td>' +
        '<td class="center"><button class="ks-btn sm" data-act="subject-lock" data-id="' + esc(s.id) + '">' +
          (s.is_locked ? 'Locked' : 'Unlocked') + '</button></td>' +
        '<td class="center"><button class="ks-icon" data-act="subject-delete" data-id="' + esc(s.id) + '" title="Delete"><span class="material-symbols-outlined text-[14px]">close</span></button></td>' +
      '</tr>';
    }).join('');

    return '<div style="padding:14px">' +
      '<div class="ks-card-head">' +
        '<div class="ks-card-title">Curriculum Subjects & Period Targets</div>' +
        '<button class="ks-btn sm primary" data-act="subject-add">＋ Add Subject</button>' +
      '</div>' +
      '<div class="ks-scroll"><table class="ks-table"><thead><tr>' +
        '<th class="center">No.</th><th>Khmer Name</th><th>English Name</th><th class="center">Code</th><th class="center">Abbr</th><th class="center">Color</th><th class="center">Periods/Week</th><th>Department</th><th class="center">Lock</th><th></th>' +
      '</tr></thead><tbody>' + rows + '</tbody></table></div>' +
    '</div>';
  }

  /* ==========================================================================
     MODULE 4 (ADMIN ONLY) — Curriculum & Subject Directory
     ========================================================================== */

  var ADMIN_SUBJECT_METADATA = {
    'K':  { idBadge: 'KHM-01', icon: 'auto_stories',   stream: 'languages',  enFullName: 'Khmer Literature' },
    'M':  { idBadge: 'MTH-02', icon: 'calculate',      stream: 'stem',       enFullName: 'Mathematics' },
    'EN': { idBadge: 'ENG-03', icon: 'translate',      stream: 'languages',  enFullName: 'English Advanced' },
    'P':  { idBadge: 'PHY-04', icon: 'all_inclusive',  stream: 'stem',       enFullName: 'Physics' },
    'C':  { idBadge: 'CHM-05', icon: 'science',        stream: 'stem',       enFullName: 'Chemistry' },
    'B':  { idBadge: 'BIO-06', icon: 'biotech',        stream: 'stem',       enFullName: 'Biology' },
    'H':  { idBadge: 'HIS-07', icon: 'history_edu',    stream: 'humanities', enFullName: 'History' },
    'ES': { idBadge: 'GEO-08', icon: 'public',         stream: 'humanities', enFullName: 'Geography' },
    'G':  { idBadge: 'EAR-09', icon: 'terrain',        stream: 'stem',       enFullName: 'Earth Science' },
    'I':  { idBadge: 'CIV-10', icon: 'gavel',          stream: 'humanities', enFullName: 'Civics & Ethics' },
    'IT': { idBadge: 'PED-11', icon: 'fitness_center', stream: 'physical',   enFullName: 'Physical Education' },
    'ED': { idBadge: 'ICT-12', icon: 'computer',       stream: 'stem',       enFullName: 'ICT & Applied Coding' },
    'SH': { idBadge: 'FRN-13', icon: 'language',       stream: 'languages',  enFullName: 'French Language' }
  };

  function getSubjectMeta(s, idx) {
    var code = s.code || '';
    if (ADMIN_SUBJECT_METADATA[code]) return ADMIN_SUBJECT_METADATA[code];
    for (var k in ADMIN_SUBJECT_METADATA) {
      if (ADMIN_SUBJECT_METADATA[k].idBadge === code) return ADMIN_SUBJECT_METADATA[k];
    }
    var num = idx + 1;
    var badge = 'SUB-' + (num < 10 ? '0' + num : num);
    return {
      idBadge: badge,
      icon: 'edit_note',
      stream: 'general',
      enFullName: s.name_en || 'Subject'
    };
  }

  function subjectsAdminHtml() {
    var state = ctx.state;
    var subjects = state.subjects || [];
    var teachers = state.teachers || [];
    var facultyCount = teachers.length || 24;

    var totalWeeklyHours = 0;
    subjects.forEach(function (s) {
      totalWeeklyHours += (parseInt(s.lessons_per_week, 10) || 0);
    });

    var rows = subjects.map(function (s, i) {
      var meta = getSubjectMeta(s, i);
      var displayName = s.name_kh || '';
      if (meta.enFullName && displayName.indexOf('(') === -1) {
        displayName += ' (' + meta.enFullName + ')';
      }
      var shortName = s.short_name || s.name_kh || '';
      var colorVal = (s.color || '#006C49').toUpperCase();
      var hoursVal = parseInt(s.lessons_per_week, 10) || 2;
      var allocatedHours = hoursVal * 12;
      var isLocked = !!s.is_locked;
      var assignedClasses = (state.assignments || []).filter(function (a) { return a.subject_id === s.id; }).length;

      return '<tr class=" transition-colors group" data-id="' + esc(s.id) + '" data-stream="' + esc(meta.stream) + '">' +
        '<td class="py-3.5 pl-5 pr-2 text-center font-label-md text-on-surface-variant">' +
          '<span class="w-6 h-6 rounded-full inline-flex items-center justify-center bg-surface-container text-[12px] font-mono">' + kh(i + 1) + '</span>' +
        '</td>' +
        '<td class="py-3.5 px-3">' +
          '<div class="flex items-center gap-2">' +
            '<span class="material-symbols-outlined text-[18px] text-on-surface-variant  transition-colors">' + esc(meta.icon) + '</span>' +
            '<input class="subject-name-input ngx-inline-edit w-full px-2.5 py-1.5 font-headline-sm text-headline-sm text-on-surface transition-all font-medium" data-id="' + esc(s.id) + '" type="text" value="' + esc(displayName) + '" aria-label="Subject name">' +
          '</div>' +
          '<div class="text-[11px] text-slate-400 mt-0.5 pl-7 truncate">' + esc(s.department || '—') +
            ' · ' + kh(assignedClasses) + (assignedClasses === 1 ? ' class' : ' classes') + '</div>' +
        '</td>' +
        '<td class="py-3.5 px-3">' +
          '<input class="subject-short-input ngx-inline-edit w-full px-2.5 py-1.5 font-body-md text-on-surface transition-all font-normal" data-id="' + esc(s.id) + '" type="text" value="' + esc(shortName) + '" aria-label="Short name">' +
        '</td>' +
        '<td class="py-3.5 px-3 text-center">' +
          '<span class="ngx-meta-text font-mono">' + esc(meta.idBadge) + '</span>' +
        '</td>' +
        '<td class="py-3.5 px-3">' +
          '<div class="flex items-center gap-2">' +
            '<input class="subject-color-input w-7 h-7 rounded-md cursor-pointer border-0 p-0 bg-transparent shadow-sm" data-id="' + esc(s.id) + '" type="color" value="' + esc(s.color || '#006C49') + '">' +
            '<span class="color-hex-label font-mono text-label-sm text-on-surface-variant font-medium">' + esc(colorVal) + '</span>' +
          '</div>' +
        '</td>' +
        '<td class="py-3.5 px-3 text-center">' +
          '<div class="inline-flex items-center bg-surface-container-low rounded-lg p-0.5">' +
            '<button class="step-minus-btn w-6 h-6 flex items-center justify-center text-on-surface-variant   rounded transition-colors text-sm" data-id="' + esc(s.id) + '" type="button">−</button>' +
            '<input class="subject-hours-input ngx-inline-edit w-9 text-center font-headline-sm text-headline-sm text-primary font-medium" data-id="' + esc(s.id) + '" type="text" value="' + hoursVal + '" aria-label="Periods per week">' +
            '<button class="step-plus-btn w-6 h-6 flex items-center justify-center text-on-surface-variant   rounded transition-colors text-sm" data-id="' + esc(s.id) + '" type="button">+</button>' +
          '</div>' +
        '</td>' +
        '<td class="py-3.5 px-3 text-center">' +
          '<button class="view-periods-btn inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-secondary-container/20 text-on-secondary-container  font-label-sm text-label-sm transition-colors font-medium" data-id="' + esc(s.id) + '" type="button">' +
            '<span class="material-symbols-outlined text-[15px]">event_note</span>' +
            '<span class="allocated-label">View ' + kh(allocatedHours) + 'h</span>' +
          '</button>' +
        '</td>' +
        '<td class="py-3.5 pl-3 pr-5 text-right">' +
          '<div class="flex items-center justify-end gap-1">' +
            '<button class="subject-edit-btn p-1.5 text-on-surface-variant  rounded-md  transition-colors" data-id="' + esc(s.id) + '" title="Edit details, department & assigned classes" type="button">' +
              '<span class="material-symbols-outlined text-[18px]">tune</span>' +
            '</button>' +
            '<button class="subject-lock-btn p-1.5 text-on-surface-variant  rounded-md  transition-colors ' + (isLocked ? 'text-primary' : '') + '" data-id="' + esc(s.id) + '" title="' + (isLocked ? 'Locked' : 'Unlocked') + '" type="button">' +
              '<span class="material-symbols-outlined text-[18px]">' + (isLocked ? 'lock' : 'lock_open') + '</span>' +
            '</button>' +
            '<button class="subject-delete-btn p-1.5 text-on-surface-variant  rounded-md  transition-colors" data-id="' + esc(s.id) + '" title="Delete" type="button">' +
              '<span class="material-symbols-outlined text-[18px]">delete</span>' +
            '</button>' +
          '</div>' +
        '</td>' +
      '</tr>';
    }).join('');

    return '<div class="relative w-full overflow-hidden pb-space-xl">' +
      '<div class="absolute -top-24 right-1/4 w-96 h-96 bg-primary-fixed/20 rounded-full blur-3xl pointer-events-none -z-10"></div>' +
      '<div class="absolute top-1/2 -left-20 w-80 h-80 bg-secondary-container/15 rounded-full blur-3xl pointer-events-none -z-10"></div>' +
      '<div class="max-w-[1600px] w-full mx-auto px-3 sm:px-space-md lg:px-space-lg space-y-3 sm:space-y-4 pt-2 sm:pt-4">' +
        '<!-- Header & Toolbar -->' +
        '<div class="p-4 sm:p-space-lg bg-surface-container-lowest shadow-sm rounded-2xl border border-slate-200/80">' +
          '<div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3 sm:gap-space-md">' +
            '<div class="flex flex-col gap-1 min-w-0">' +
              '<div class="font-headline-lg text-xl sm:text-2xl lg:text-3xl text-primary tracking-tight font-medium break-words">' +
                'Curriculum &amp; Subject Directory' +
              '</div>' +
              '<div class="flex items-center flex-wrap gap-1.5 sm:gap-2 font-body-sm text-xs sm:text-sm text-on-surface-variant">' +
                '<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-secondary-container/30 text-on-secondary-container font-label-sm text-[11px] font-medium">' +
                  '<span class="w-1.5 h-1.5 rounded-full bg-secondary"></span>' +
                  'AY 2026–2027 · Term 2 Active' +
                '</span>' +
              '</div>' +
            '</div>' +
            '<div class="flex items-center gap-1.5 sm:gap-2 flex-wrap w-full lg:w-auto">' +
              '<div class="flex items-center bg-surface-container-lowest rounded-lg p-0.5 shadow-sm border border-slate-200/60">' +
                '<button data-act="undo" class="p-2 rounded  text-on-surface-variant  transition-colors" title="Undo (Ctrl+Z)" type="button">' +
                  '<span class="material-symbols-outlined text-[18px]">undo</span>' +
                '</button>' +
                '<button data-act="redo" class="p-2 rounded  text-on-surface-variant  transition-colors" title="Redo (Ctrl+Y)" type="button">' +
                  '<span class="material-symbols-outlined text-[18px]">redo</span>' +
                '</button>' +
                '<button data-act="history" class="p-2 rounded  text-on-surface-variant  transition-colors" title="Audit History" type="button">' +
                  '<span class="material-symbols-outlined text-[18px]">history</span>' +
                '</button>' +
              '</div>' +
              '<button id="exportExcelBtn" data-act="export" data-type="all" class="flex items-center gap-1.5 px-3.5 py-2 bg-surface-container-lowest text-on-surface  rounded-xl font-label-md text-label-md shadow-xs border border-slate-200/60 transition-all font-medium" type="button">' +
                '<span class="material-symbols-outlined text-[18px] text-secondary">table_view</span>' +
                '<span>Export Excel</span>' +
              '</button>' +
              '<button id="saveBtn" data-act="save" class="flex items-center gap-1.5 px-4 py-2 bg-primary-container  text-on-primary rounded-xl font-label-md text-label-md shadow-xs transition-all font-medium" type="button">' +
                '<span class="material-symbols-outlined text-[18px]">save</span>' +
                '<span>Save Changes</span>' +
              '</button>' +
              '<button id="addNewSubjectBtn" data-act="subject-add" class="flex items-center gap-1.5 px-4 py-2 bg-primary text-on-primary  rounded-xl font-label-md text-label-md shadow-xs  transition-all font-medium" type="button">' +
                '<span class="material-symbols-outlined text-[18px]">add_circle</span>' +
                '<span>Add New Subject</span>' +
              '</button>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<!-- KPI Summary Metrics Strip -->' +
        '<div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5 sm:gap-4">' +
          '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
            '<div class="space-y-1 min-w-0 pr-1">' +
              '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Total Subjects</span>' +
              '<div class="flex items-baseline gap-2">' +
                '<span id="kpiTotalSubjects" class="font-headline-lg text-xl sm:text-2xl text-primary font-medium">' + subjects.length + '</span>' +
                '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">' + kh(subjects.length) + ' Subjects</span>' +
              '</div>' +
            '</div>' +
            '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-primary-fixed/40 text-primary flex items-center justify-center shrink-0">' +
              '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">menu_book</span>' +
            '</div>' +
          '</div>' +
          '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
            '<div class="space-y-1 min-w-0 pr-1">' +
              '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Weekly Hours</span>' +
              '<div class="flex items-baseline gap-2">' +
                '<span id="kpiWeeklyHours" class="font-headline-lg text-xl sm:text-2xl text-on-surface font-medium">' + totalWeeklyHours + '</span>' +
                '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">Hours / Week</span>' +
              '</div>' +
            '</div>' +
            '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-secondary-fixed/40 text-on-secondary-fixed-variant flex items-center justify-center shrink-0">' +
              '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">calendar_view_week</span>' +
            '</div>' +
          '</div>' +
          '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
            '<div class="space-y-1 min-w-0 pr-1">' +
              '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Faculty Allocated</span>' +
              '<div class="flex items-baseline gap-2">' +
                '<span class="font-headline-lg text-xl sm:text-2xl text-on-surface font-medium">' + facultyCount + '</span>' +
                '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">Educators</span>' +
              '</div>' +
            '</div>' +
            '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-surface-container-high text-on-surface flex items-center justify-center shrink-0">' +
              '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">badge</span>' +
            '</div>' +
          '</div>' +
          '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between border border-slate-200/70">' +
            '<div class="space-y-1 min-w-0 pr-1">' +
              '<span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider block font-medium truncate">Accreditation</span>' +
              '<div class="flex items-baseline gap-2">' +
                '<span class="font-headline-lg text-xl sm:text-2xl text-secondary font-medium">100%</span>' +
                '<span class="font-body-sm text-body-sm text-on-surface-variant hidden sm:inline">MoEYS &amp; CIE</span>' +
              '</div>' +
            '</div>' +
            '<div class="w-9 h-9 sm:w-11 sm:h-11 rounded-lg sm:rounded-xl bg-secondary-container/40 text-on-secondary-container flex items-center justify-center shrink-0">' +
              '<span class="material-symbols-outlined text-[20px] sm:text-[24px]">fact_check</span>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<!-- Stream Filters & Search -->' +
        '<div class="bg-surface-container-lowest rounded-xl p-3 sm:p-4 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-3 border border-slate-200/70">' +
          '<div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-1 md:pb-0 max-w-full" id="streamFilterGroup">' +
            '<button class="filter-chip px-3.5 py-1.5 rounded-full bg-primary-container text-on-primary font-label-md text-label-md flex items-center gap-1.5 shadow-sm whitespace-nowrap font-medium shrink-0" data-stream="all" type="button">' +
              '<span class="material-symbols-outlined text-[16px]">apps</span>' +
              '<span>All Subjects (' + subjects.length + ')</span>' +
            '</button>' +
            '<button class="filter-chip px-3.5 py-1.5 rounded-full bg-surface-container-low text-on-surface-variant   font-label-md text-label-md transition-colors whitespace-nowrap font-medium shrink-0" data-stream="stem" type="button">' +
              '<span>STEM</span>' +
              '<span class="ml-1 text-[11px] px-1.5 py-0.2 rounded-full bg-surface-container-highest">5</span>' +
            '</button>' +
            '<button class="filter-chip px-3.5 py-1.5 rounded-full bg-surface-container-low text-on-surface-variant   font-label-md text-label-md transition-colors whitespace-nowrap font-medium shrink-0" data-stream="humanities" type="button">' +
              '<span>Humanities</span>' +
              '<span class="ml-1 text-[11px] px-1.5 py-0.2 rounded-full bg-surface-container-highest">4</span>' +
            '</button>' +
            '<button class="filter-chip px-3.5 py-1.5 rounded-full bg-surface-container-low text-on-surface-variant   font-label-md text-label-md transition-colors whitespace-nowrap font-medium shrink-0" data-stream="languages" type="button">' +
              '<span>Languages &amp; Arts</span>' +
              '<span class="ml-1 text-[11px] px-1.5 py-0.2 rounded-full bg-surface-container-highest">3</span>' +
            '</button>' +
            '<button class="filter-chip px-3.5 py-1.5 rounded-full bg-surface-container-low text-on-surface-variant   font-label-md text-label-md transition-colors whitespace-nowrap font-medium shrink-0" data-stream="physical" type="button">' +
              '<span>Physical &amp; Life Skills</span>' +
              '<span class="ml-1 text-[11px] px-1.5 py-0.2 rounded-full bg-surface-container-highest">2</span>' +
            '</button>' +
          '</div>' +
          '<div class="flex items-center gap-space-sm w-full md:w-auto">' +
            '<div class="relative w-full md:w-72">' +
              '<span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant text-[18px]">search</span>' +
              '<input class="w-full pl-9 pr-3 py-1.5 bg-surface-container-low  text-on-surface placeholder:text-on-surface-variant font-body-sm text-body-sm rounded-lg border-0 focus:outline-none focus:ring-2 focus:ring-primary-container transition-all font-normal" id="subjectSearch" placeholder="Search by name or code..." type="text">' +
            '</div>' +
            '<button class="p-2 bg-surface-container-low  text-on-surface-variant rounded-lg transition-colors shrink-0" title="Advanced Filter" type="button">' +
              '<span class="material-symbols-outlined text-[18px]">tune</span>' +
            '</button>' +
          '</div>' +
        '</div>' +
        '<!-- Main Subject Matrix Table -->' +
        '<div class="bg-surface-container-lowest rounded-xl shadow-sm overflow-hidden border border-slate-200/70">' +
          '<div class="overflow-x-auto no-scrollbar">' +
            '<table class="w-full text-left font-body-md text-body-md min-w-[760px]" data-ngis-row-limit="10" data-ngis-row-pager="#subjectTableFooter" data-ngis-row-search="#subjectSearch" data-ngis-row-label="subjects">' +
              '<thead class="bg-surface-container-low text-on-surface-variant font-label-md text-label-md uppercase tracking-wider select-none font-medium">' +
                '<tr>' +
                  '<th class="py-3.5 pl-5 pr-2 w-12 text-center font-medium" scope="col">#</th>' +
                  '<th class="py-3.5 px-3 min-w-[240px] font-medium" scope="col">Subject Name</th>' +
                  '<th class="py-3.5 px-3 w-32 font-medium" scope="col">Short Name</th>' +
                  '<th class="py-3.5 px-3 w-28 text-center font-medium" scope="col">Subject Code</th>' +
                  '<th class="py-3.5 px-3 min-w-[140px] font-medium" scope="col">Palette Color</th>' +
                  '<th class="py-3.5 px-3 w-36 text-center font-medium" scope="col">Periods / Wk</th>' +
                  '<th class="py-3.5 px-3 min-w-[130px] text-center font-medium" scope="col">Schedule Status</th>' +
                  '<th class="py-3.5 pl-3 pr-5 w-24 text-right font-medium" scope="col">Actions</th>' +
                '</tr>' +
              '</thead>' +
              '<tbody class="divide-y divide-surface-container" id="subjectTableBody">' +
                rows +
              '</tbody>' +
            '</table>' +
          '</div>' +
          '<!-- Table Footer -->' +
          '<div class="bg-surface-container-low px-space-md py-3 flex flex-col sm:flex-row items-center justify-between gap-space-sm text-on-surface-variant font-label-sm text-label-sm" id="subjectTableFooter">' +
            '<div class="flex items-center gap-space-sm">' +
              '<span id="subjectCountFooter">Showing 1–' + subjects.length + ' of ' + subjects.length + ' subjects</span>' +
              '<div class="flex items-center gap-1">' +
                '<button class="p-1 rounded text-on-surface-variant/40 cursor-not-allowed" disabled="" type="button">' +
                  '<span class="material-symbols-outlined text-[18px]">chevron_left</span>' +
                '</button>' +
                '<span class="px-2 py-0.5 rounded bg-surface-container-lowest font-medium text-on-surface">1</span>' +
                '<button class="p-1 rounded text-on-surface-variant/40 cursor-not-allowed" disabled="" type="button">' +
                  '<span class="material-symbols-outlined text-[18px]">chevron_right</span>' +
                '</button>' +
              '</div>' +
            '</div>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<!-- Toast Notification DOM element -->' +
      '<div class="fixed bottom-6 right-6 bg-primary text-on-primary px-4 py-3 rounded-xl shadow-xl flex items-center gap-3 transform translate-y-20 opacity-0 transition-all duration-300 pointer-events-none z-50" id="toastNotification">' +
        '<span class="material-symbols-outlined text-[22px] text-secondary-container">check_circle</span>' +
        '<div class="text-left font-body-sm">' +
          '<div class="font-label-md text-label-md font-medium">Saved!</div>' +
          '<div class="text-on-primary/80">Subject directory configuration synchronized.</div>' +
        '</div>' +
      '</div>' +
    '</div>';
  }

  function attachAdminSubjectInteractions() {
    var saveBtn = document.getElementById('saveBtn');
    var toastEl = document.getElementById('toastNotification');
    var exportBtn = document.getElementById('exportExcelBtn');
    var addBtn = document.getElementById('addNewSubjectBtn');
    var searchInput = document.getElementById('subjectSearch');
    var tbody = document.getElementById('subjectTableBody');

    // 1. Toast & Save
    if (saveBtn) {
      saveBtn.onclick = function () {
        var rows = document.querySelectorAll('#subjectTableBody tr');
        var changed = [];
        rows.forEach(function (r) {
          var id = r.dataset.id;
          var sub = (ctx.state.subjects || []).find(function (x) { return x.id === id; });
          if (!sub) return;
          var nameInp = r.querySelector('.subject-name-input');
          var shortInp = r.querySelector('.subject-short-input');
          var hoursInp = r.querySelector('.subject-hours-input');
          var colorInp = r.querySelector('.subject-color-input');
          if (nameInp) sub.name_kh = nameInp.value;
          if (shortInp) sub.short_name = shortInp.value;
          if (hoursInp) sub.lessons_per_week = parseInt(hoursInp.value, 10) || 2;
          if (colorInp) sub.color = colorInp.value;
          changed.push(sub);
        });

        // Persist inline edits per-subject through the subject API (the
        // whole-state autosave is read-only for admins by design).
        var token = (window.NGISAuth && NGISAuth.getToken) ? NGISAuth.getToken() : '';
        var queue = changed.slice();
        var failures = 0;
        function nextSave() {
          if (!queue.length) {
            if (failures) {
              toast(failures + ' subject(s) could not be saved — check your connection', 'error');
            } else {
              if (toastEl) {
                toastEl.classList.remove('translate-y-20', 'opacity-0');
                toastEl.classList.add('translate-y-0', 'opacity-100');
                setTimeout(function () {
                  toastEl.classList.remove('translate-y-0', 'opacity-100');
                  toastEl.classList.add('translate-y-20', 'opacity-0');
                }, 3200);
              }
              toast('Subject directory saved to the school database', 'success');
            }
            E.reloadFromServer();
            return;
          }
          var s = queue.shift();
          fetch('/api/timetable/subjects/' + encodeURIComponent(s.id), {
            method: 'PUT',
            headers: Object.assign({ 'Content-Type': 'application/json' },
              token ? { 'Authorization': 'Bearer ' + token } : {}),
            body: JSON.stringify({ subject: {
              name_kh: s.name_kh, short_name: s.short_name,
              lessons_per_week: s.lessons_per_week, color: s.color
            } })
          }).then(function (r) {
            if (!r.ok) failures++;
            return r.json();
          }).then(function () { nextSave(); })
            .catch(function () { failures++; nextSave(); });
        }
        nextSave();
      };
    }

    // 2. Export Excel
    if (exportBtn) {
      exportBtn.onclick = function () {
        var subjects = ctx.state.subjects || [];
        var csvContent = '\uFEFF' + 'No,ID,Subject Name,Short Name,Color,Hours Per Week,Allocated Total,Locked\n';
        subjects.forEach(function (s, idx) {
          var meta = getSubjectMeta(s, idx);
          var row = [
            idx + 1,
            '"' + (meta.idBadge || s.code || '') + '"',
            '"' + (s.name_kh || '').replace(/"/g, '""') + '"',
            '"' + (s.short_name || '').replace(/"/g, '""') + '"',
            '"' + (s.color || '') + '"',
            s.lessons_per_week || 2,
            (s.lessons_per_week || 2) * 12,
            s.is_locked ? 'Yes' : 'No'
          ];
          csvContent += row.join(',') + '\n';
        });
        var blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        var url = URL.createObjectURL(blob);
        var link = document.createElement('a');
        link.setAttribute('href', url);
        link.setAttribute('download', 'NGIS_Curriculum_Subjects.csv');
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      };
    }

    // 3. Row-level behaviors: Steppers, Color, Lock, Delete, View
    function bindRow(r) {
      var id = r.dataset.id;
      var sub = (ctx.state.subjects || []).find(function (x) { return x.id === id; });

      var minusBtn = r.querySelector('.step-minus-btn');
      var plusBtn = r.querySelector('.step-plus-btn');
      var hoursInp = r.querySelector('.subject-hours-input');
      var allocLbl = r.querySelector('.allocated-label');
      var colorInp = r.querySelector('.subject-color-input');
      var colorLbl = r.querySelector('.color-hex-label');
      var lockBtn = r.querySelector('.subject-lock-btn');
      var delBtn = r.querySelector('.subject-delete-btn');
      var viewBtn = r.querySelector('.view-periods-btn');
      var nameInp = r.querySelector('.subject-name-input');
      var shortInp = r.querySelector('.subject-short-input');

      function updateHours(newH) {
        if (newH < 1) newH = 1;
        if (newH > 12) newH = 12;
        if (hoursInp) hoursInp.value = newH;
        if (sub) sub.lessons_per_week = newH;
        if (allocLbl) allocLbl.textContent = 'View ' + kh(newH * 12) + 'h';

        var total = 0;
        document.querySelectorAll('#subjectTableBody .subject-hours-input').forEach(function (inp) {
          total += parseInt(inp.value, 10) || 0;
        });
        var kpiHours = document.getElementById('kpiWeeklyHours');
        if (kpiHours) kpiHours.textContent = total;

        E.scheduleSave();
      }

      if (minusBtn && hoursInp) {
        minusBtn.onclick = function () {
          var val = parseInt(hoursInp.value, 10) || 2;
          updateHours(val - 1);
        };
      }
      if (plusBtn && hoursInp) {
        plusBtn.onclick = function () {
          var val = parseInt(hoursInp.value, 10) || 2;
          updateHours(val + 1);
        };
      }
      if (hoursInp) {
        hoursInp.onchange = function () {
          var val = parseInt(hoursInp.value, 10) || 2;
          updateHours(val);
        };
      }

      if (colorInp && colorLbl) {
        colorInp.oninput = function (e) {
          colorLbl.textContent = e.target.value.toUpperCase();
        };
        colorInp.onchange = function (e) {
          if (sub) sub.color = e.target.value;
          E.scheduleSave();
        };
      }

      if (nameInp) {
        nameInp.onchange = function (e) {
          if (sub) {
            sub.name_kh = e.target.value;
            sub.name_en = e.target.value;
          }
          E.scheduleSave();
        };
      }
      if (shortInp) {
        shortInp.onchange = function (e) {
          if (sub) sub.short_name = e.target.value;
          E.scheduleSave();
        };
      }

      var editBtn = r.querySelector('.subject-edit-btn');
      if (editBtn) {
        editBtn.onclick = function () { SubjectForm.open(id, editBtn); };
      }

      if (lockBtn) {
        lockBtn.onclick = function () {
          if (!sub) return;
          sub.is_locked = !sub.is_locked;
          var icon = lockBtn.querySelector('.material-symbols-outlined');
          if (sub.is_locked) {
            if (icon) icon.textContent = 'lock';
            lockBtn.classList.add('text-primary');
            lockBtn.title = 'Locked';
          } else {
            if (icon) icon.textContent = 'lock_open';
            lockBtn.classList.remove('text-primary');
            lockBtn.title = 'Unlocked';
          }
          E.scheduleSave();
          toast(sub.is_locked ? 'Subject locked against auto-replacement' : 'Subject unlocked');
        };
      }

      if (delBtn) {
        delBtn.onclick = function () {
          confirmModal({
            title: 'Delete subject?',
            description: 'Remove "' + (sub ? (sub.name_en || sub.name_kh || id) : id) + '" from this curriculum list.',
            consequence: 'Assigned lessons using this subject will also be cleared from the grid.',
            confirmLabel: 'Delete subject',
            isDestructive: true
          }, function () {
            // Persist through the subject API (whole-state autosave is
            // read-only for admins); mirror locally for instant feedback.
            r.remove();
            if (sub) {
              ctx.state.subjects = ctx.state.subjects.filter(function (x) { return x.id !== id; });
              ctx.state.assignments = (ctx.state.assignments || []).filter(function (a) { return a.subject_id !== id; });
              Object.keys(ctx.state.grid || {}).forEach(function (k) {
                if (ctx.state.grid[k] && ctx.state.grid[k].subject_id === id) delete ctx.state.grid[k];
              });
              var token = (window.NGISAuth && NGISAuth.getToken) ? NGISAuth.getToken() : '';
              fetch('/api/timetable/subjects/' + encodeURIComponent(id), {
                method: 'DELETE',
                headers: token ? { 'Authorization': 'Bearer ' + token } : {}
              }).then(function (r) { return r.json(); }).then(function (j) {
                if (j && j.success === false) {
                  toast(String(j.message || j.error || 'Delete failed on the server'), 'error');
                } else {
                  toast('Subject deleted — saved to the school database', 'success');
                }
                E.reloadFromServer();
              }).catch(function () {
                toast('Deleted locally — the server could not be reached', 'error');
              });
            }
            var count = ctx.state.subjects ? ctx.state.subjects.length : 0;
            var kpiTotal = document.getElementById('kpiTotalSubjects');
            if (kpiTotal) kpiTotal.textContent = count;
            var countFooter = document.getElementById('subjectCountFooter');
            if (countFooter) countFooter.textContent = count;
            toast('Subject deleted');
          });
        };
      }

      if (viewBtn) {
        viewBtn.onclick = function () {
          window.location.href = ROLE + '-timetables.html';
        };
      }
    }

    if (tbody) {
      tbody.querySelectorAll('tr').forEach(bindRow);
    }

    // 4. Add New Subject — opens the shared subject modal (root-cause fix:
    //    the button previously appended an unnamed placeholder row inline
    //    via TWO duplicate handlers, and could never persist server-side
    //    because PUT /api/timetable/state is read-only for admins).
    if (addBtn) {
      addBtn.onclick = function () { SubjectForm.open(null, addBtn); };
    }

    // 5. Search Filter
    if (searchInput && tbody) {
      searchInput.oninput = function (e) {
        var term = e.target.value.toLowerCase().trim();
        var rows = tbody.querySelectorAll('tr');
        rows.forEach(function (row) {
          var text = row.innerText.toLowerCase();
          row.querySelectorAll('input').forEach(function (inp) {
            text += ' ' + inp.value.toLowerCase();
          });
          if (!term || text.indexOf(term) !== -1) {
            row.style.display = '';
          } else {
            row.style.display = 'none';
          }
        });
      };
    }

    // 6. Stream Filter Chips
    var chips = document.querySelectorAll('#streamFilterGroup .filter-chip');
    chips.forEach(function (chip) {
      chip.onclick = function () {
        chips.forEach(function (c) {
          c.classList.remove('bg-primary-container', 'text-on-primary');
          c.classList.add('bg-surface-container-low', 'text-on-surface-variant');
        });
        chip.classList.add('bg-primary-container', 'text-on-primary');
        chip.classList.remove('bg-surface-container-low', 'text-on-surface-variant');

        var stream = chip.dataset.stream;
        var rows = tbody ? tbody.querySelectorAll('tr') : [];
        rows.forEach(function (row) {
          if (!stream || stream === 'all' || row.dataset.stream === stream) {
            row.style.display = '';
          } else {
            row.style.display = 'none';
          }
        });
      };
    });
  }

  /* ==========================================================================
     SUBJECT FORM MODAL — shared Add/Edit subject dialog (Admin & Principal)
     Root-cause repair for the broken "Add New Subject" flow: the button
     previously appended an unnamed placeholder row inline (twice — a direct
     handler AND a delegated handler) and could never persist server-side
     because /api/timetable/state is read-only for admins. This modal persists
     through /api/timetable/subjects (authoritative timetable_state.json).
     ========================================================================== */

  var SubjectForm = (function () {
    var el = null;            // modal root (appended to document.body)
    var cur = null;           // {mode, subjectId, opener, selected, origClasses, gridProtected}
    var lastFocus = null;

    function escLocal(v) { return esc(v); }

    function uniq(list) {
      var seen = {}, out = [];
      (list || []).forEach(function (x) {
        if (x && !seen[x]) { seen[x] = 1; out.push(x); }
      });
      return out;
    }

    function teacherLabel(t) {
      var name = t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh || '';
      return t.code + ' — ' + name;
    }

    function allTeachers() {
      return (ctx.state.teachers || []).slice().sort(function (a, b) {
        return String(a.code || '').localeCompare(String(b.code || ''));
      });
    }

    function subjectDepartments() {
      var deps = (ctx.state.subjects || []).map(function (s) { return s.department; })
        .filter(function (d) { return d && String(d).trim(); });
      var list = uniq(deps.map(function (d) { return String(d).trim(); }));
      if (list.indexOf('General') === -1) list.push('General');
      return list.sort(function (a, b) { return a.localeCompare(b); });
    }

    function campuses() {
      return uniq((ctx.state.classes || [])
        .map(function (c) { return c.campus; }).filter(Boolean)).sort();
    }

    function grades() {
      var set = {};
      (ctx.state.classes || []).forEach(function (c) { set[c.grade] = 1; });
      return Object.keys(set).map(Number).sort(function (a, b) { return a - b; });
    }

    /* classes a subject may be assigned to, per current filters */
    function eligibleClasses() {
      var grade = el.querySelector('#sfGradeFilter').value;
      var campus = el.querySelector('#sfCampusFilter').value;
      var q = el.querySelector('#sfClassSearch').value.toLowerCase().trim();
      return (ctx.state.classes || []).filter(function (c) {
        if (grade && String(c.grade) !== grade) return false;
        if (campus && c.campus !== campus) return false;
        if (q && String(c.display + ' ' + (c.campus || '') + ' ' + (c.department || ''))
              .toLowerCase().indexOf(q) === -1) return false;
        return true;
      });
    }

    function ensureStyles() {
      if (document.getElementById('subject-form-styles')) return;
      var st = document.createElement('style');
      st.id = 'subject-form-styles';
      st.textContent = [
        '#subjectModalRoot .sf-spin { width:16px; height:16px; border:2px solid rgba(255,255,255,.4);',
        '  border-top-color:#fff; border-radius:50%; animation:sfSpin .7s linear infinite; display:inline-block; }',
        '@keyframes sfSpin { to { transform: rotate(360deg); } }',
        '@media (prefers-reduced-motion: reduce) { #subjectModalRoot .sf-spin { animation:none; } }',
        '#subjectModalRoot input[type="checkbox"] { accent-color:#176B45; width:16px; height:16px; cursor:pointer; }',
        '#subjectModalRoot .sf-field-error { color:#ba1a1a; font-size:12px; margin-top:4px; display:none; }',
        '#subjectModalRoot .sf-invalid .sf-field-error { display:block; }',
        '#subjectModalRoot .sf-invalid input, #subjectModalRoot .sf-invalid select',
        '  { border-color:#ba1a1a !important; }'
      ].join('\n');
      document.head.appendChild(st);
    }

    function optionsHtml(list, selectedVal) {
      return list.map(function (o) {
        return '<option value="' + escLocal(o.v) + '"' + (o.v === selectedVal ? ' selected' : '') + '>' +
          escLocal(o.label) + '</option>';
      }).join('');
    }

    function fieldWrap(label, inputHtml, errId, required) {
      return '<div class="sf-field">' +
        '<label class="block text-xs font-medium text-slate-600 mb-1">' + escLocal(label) +
        (required ? ' <span class="text-error">*</span>' : '') + '</label>' +
        inputHtml +
        '<div class="sf-field-error" id="' + errId + '"></div></div>';
    }

    function buildModal(mode, sub) {
      var isEdit = mode === 'edit';
      var title = isEdit ? 'Edit Subject' : 'Add New Subject';
      var subtitle = isEdit
        ? 'Update the subject, its department and assigned classes.'
        : 'Create a subject and assign it to the appropriate department and classes.';
      var departments = subjectDepartments();
      var deptList = departments.map(function (d) { return { v: d, label: d }; });
      if (isEdit && sub.department && departments.indexOf(sub.department) === -1) {
        deptList.unshift({ v: sub.department, label: sub.department });
      }

      var classesCount = cur.selectedKeys().length;

      return '' +
        '<div class="fixed inset-0 z-[100] overflow-y-auto open is-open" id="sfBackdrop">' +
          '<div class="fixed inset-0 bg-slate-900/40" data-sf-close></div>' +
          '<div class="relative mx-auto my-4 sm:my-8 w-full max-w-3xl bg-surface-container-lowest rounded-2xl shadow-lg border border-slate-200/70 flex flex-col" style="max-height:calc(100vh - 4rem);">' +
            '<!-- Header -->' +
            '<div class="shrink-0 flex items-start justify-between gap-3 px-5 py-4 border-b border-slate-100 rounded-t-2xl bg-white rounded-t-2xl">' +
              '<div class="flex items-start gap-3 min-w-0">' +
                '<span class="w-9 h-9 rounded-xl bg-primary-fixed/40 text-primary flex items-center justify-center shrink-0">' +
                  '<span class="material-symbols-outlined text-[20px]">' + (isEdit ? 'edit_note' : 'add_circle') + '</span></span>' +
                '<div class="min-w-0">' +
                  '<h3 class="text-base sm:text-lg font-medium text-primary font-headline-md truncate">' + escLocal(title) + '</h3>' +
                  '<p class="text-xs text-slate-500 mt-0.5">' + escLocal(subtitle) + '</p>' +
                '</div>' +
              '</div>' +
              '<button type="button" data-sf-close aria-label="Close" class="p-1.5 rounded-lg text-slate-400   transition-colors shrink-0">' +
                '<span class="material-symbols-outlined text-[20px]">close</span></button>' +
            '</div>' +
            '<!-- Body -->' +
            '<div class="overflow-y-auto px-5 py-4 space-y-5">' +
              '<section>' +
                '<div class="flex items-center gap-2 mb-3">' +
                  '<span class="material-symbols-outlined text-[16px] text-secondary">menu_book</span>' +
                  '<h4 class="text-xs font-medium uppercase tracking-wider text-on-surface-variant">Subject Information</h4>' +
                '</div>' +
                '<div class="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-3">' +
                  fieldWrap('Subject Name (Khmer)',
                    '<input id="sfNameKh" type="text" value="' + escLocal(sub.name_kh || '') + '" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white" placeholder="គណិតវិទ្យា">', 'sfErrNameKh', false) +
                  fieldWrap('Subject Name (English)',
                    '<input id="sfNameEn" type="text" value="' + escLocal(sub.name_en || '') + '" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white" placeholder="Mathematics">', 'sfErrNameEn', true) +
                  fieldWrap('Short Name (grid label)',
                    '<input id="sfShort" type="text" value="' + escLocal(sub.short_name || '') + '" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white" placeholder="Math">', 'sfErrShort', false) +
                  fieldWrap('Subject Code',
                    '<input id="sfCode" type="text" value="' + escLocal(sub.code || '') + '" maxlength="10" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white font-mono uppercase" placeholder="MATH">', 'sfErrCode', true) +
                  fieldWrap('Academic Department',
                    '<select id="sfDept" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white">' +
                      '<option value="">Select department…</option>' + optionsHtml(deptList, sub.department || '') + '</select>', 'sfErrDept', true) +
                  fieldWrap('Lessons per Week',
                    '<input id="sfLessons" type="number" min="1" max="15" value="' + escLocal(sub.lessons_per_week || 2) + '" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white">', 'sfErrLessons', false) +
                  fieldWrap('Status',
                    '<label class="inline-flex items-center gap-2 px-3 py-2 bg-slate-50 rounded-xl border border-slate-200 w-full cursor-pointer">' +
                      '<input id="sfActive" type="checkbox" ' + (sub.active === false ? '' : 'checked') + '>' +
                      '<span id="sfActiveLabel" class="text-sm text-slate-900">' + (sub.active === false ? 'Inactive' : 'Active') + '</span></label>', 'sfErrActive', false) +
                  fieldWrap('Timetable Color',
                    '<div class="flex items-center gap-2 px-3 py-1.5 bg-slate-50 rounded-xl border border-slate-200">' +
                      '<input id="sfColor" type="color" value="' + escLocal(sub.color || '#FED766') + '" class="w-7 h-7 rounded-md cursor-pointer border-0 p-0 bg-transparent">' +
                      '<span id="sfColorHex" class="font-mono text-xs text-slate-500">' + escLocal(sub.color || '#FED766') + '</span>' +
                      '<span class="text-[11px] text-slate-400 ml-auto">auto from name</span></div>', 'sfErrColor', false) +
                '</div>' +
              '</section>' +
              '<section>' +
                '<div class="flex items-center justify-between gap-2 mb-3 flex-wrap">' +
                  '<div class="flex items-center gap-2">' +
                    '<span class="material-symbols-outlined text-[16px] text-secondary">school</span>' +
                    '<h4 class="text-xs font-medium uppercase tracking-wider text-on-surface-variant">Assigned Classes</h4>' +
                    '<span class="px-2 py-0.5 rounded-full bg-primary-fixed/40 text-primary text-[11px] font-medium" id="sfSelCount">' + kh(classesCount) + ' selected</span>' +
                  '</div>' +
                  '<div class="text-[11px] text-slate-400">A teacher is required for every class — the timetable engine needs one.</div>' +
                '</div>' +
                '<div class="grid grid-cols-1 sm:grid-cols-3 gap-2 mb-3">' +
                  '<select id="sfGradeFilter" class="px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary">' +
                    '<option value="">All grade levels</option>' +
                    grades().map(function (g) { return '<option value="' + g + '">Grade ' + g + '</option>'; }).join('') + '</select>' +
                  '<select id="sfCampusFilter" class="px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary">' +
                    '<option value="">All campuses</option>' +
                    campuses().map(function (c) { return '<option value="' + escLocal(c) + '">' + escLocal(c) + '</option>'; }).join('') + '</select>' +
                  '<input id="sfClassSearch" type="text" placeholder="Search classes…" class="px-3 py-2 bg-slate-50 rounded-xl text-sm text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary">' +
                '</div>' +
                '<div id="sfClassList" class="max-h-44 overflow-y-auto rounded-xl border border-slate-200 divide-y divide-slate-100"></div>' +
                '<div id="sfSelectedWrap" class="mt-3 space-y-2"></div>' +
                '<div id="sfErrClasses" class="sf-field-error"></div>' +
              '</section>' +
            '</div>' +
            '<!-- Footer -->' +
            '<div class="shrink-0 flex items-center justify-end gap-2 px-5 py-3.5 border-t border-slate-100 bg-white rounded-b-2xl">' +
              '<button type="button" data-sf-close class="px-4 py-2 rounded-xl border border-slate-200 text-slate-700 text-sm font-medium  transition-colors">Cancel</button>' +
              '<button type="button" id="sfSubmit" class="flex items-center gap-1.5 px-4 py-2 bg-primary text-on-primary  rounded-xl text-sm font-medium shadow-xs transition-all disabled:opacity-60 disabled:cursor-not-allowed">' +
                '<span class="material-symbols-outlined text-[18px]">check_circle</span>' +
                '<span id="sfSubmitLabel">' + (isEdit ? 'Save Changes' : 'Create Subject') + '</span></button>' +
            '</div>' +
          '</div>' +
        '</div>';
    }

    function renderClassList() {
      var list = eligibleClasses();
      var wrap = el.querySelector('#sfClassList');
      if (!list.length) {
        wrap.innerHTML = '<div class="py-6 text-center text-slate-400 text-sm">' +
          '<span class="material-symbols-outlined text-[26px] block mb-1 opacity-40">search_off</span>' +
          'No eligible classes for these filters</div>';
        return;
      }
      wrap.innerHTML = list.map(function (c) {
        var checked = !!cur.selected[c.id];
        return '<label class="flex items-center gap-3 px-3 py-2.5  cursor-pointer transition-colors">' +
          '<input type="checkbox" data-sf-class="' + escLocal(c.id) + '" ' + (checked ? 'checked' : '') + '>' +
          '<span class="text-sm font-medium text-slate-900">' + escLocal(c.display) + '</span>' +
          '<span class="text-[11px] px-1.5 py-0.5 rounded bg-surface-container text-on-surface-variant">Shift ' + escLocal(D.toEnShift(c.shift || '')) + '</span>' +
          (c.campus ? '<span class="text-[11px] text-slate-400 truncate">' + escLocal(c.campus) + '</span>' : '') +
          (c.department ? '<span class="text-[11px] text-slate-400 ml-auto hidden sm:inline truncate">' + escLocal(c.department) + '</span>' : '') +
          '</label>';
      }).join('');
    }

    function teacherOptionsHtml(selectedId) {
      var q = (el.querySelector('#sfTeacherSearch') ? el.querySelector('#sfTeacherSearch').value : '').toLowerCase().trim();
      var list = allTeachers().filter(function (t) {
        if (!q) return true;
        return (t.code + ' ' + teacherLabel(t)).toLowerCase().indexOf(q) !== -1;
      });
      return '<option value="">Select teacher…</option>' + list.map(function (t) {
        return '<option value="' + escLocal(t.id) + '"' + (t.id === selectedId ? ' selected' : '') + '>' +
          escLocal(teacherLabel(t)) + '</option>';
      }).join('');
    }

    function renderSelected() {
      var wrap = el.querySelector('#sfSelectedWrap');
      var keys = Object.keys(cur.selected);
      el.querySelector('#sfSelCount').textContent = kh(keys.length) + ' selected';
      if (!keys.length) {
        wrap.innerHTML = '<div class="rounded-xl border border-dashed border-slate-200 px-4 py-3 text-center text-slate-400 text-sm">' +
          'Select at least one class above, then assign a teacher to each</div>';
        return;
      }
      var classById = {};
      (ctx.state.classes || []).forEach(function (c) { classById[c.id] = c; });
      wrap.innerHTML = keys.map(function (cid) {
        var c = classById[cid] || { display: cid };
        var prot = cur.gridProtected[cid];
        return '<div class="flex flex-wrap items-center gap-2 px-3 py-2 rounded-xl bg-primary-fixed/20 border border-primary-fixed" data-sf-sel="' + escLocal(cid) + '">' +
          '<span class="text-sm font-medium text-primary">' + escLocal(c.display) + '</span>' +
          (c.campus ? '<span class="text-[11px] text-slate-500 truncate hidden sm:inline">' + escLocal(c.campus) + '</span>' : '') +
          (prot ? '<span class="material-symbols-outlined text-[14px] text-amber-600" title="This class already has scheduled lessons for the subject — the assignment is protected">lock</span>' : '') +
          '<select data-sf-teacher="' + escLocal(cid) + '" class="ml-auto px-2.5 py-1.5 bg-white rounded-lg text-xs text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary max-w-[240px]">' +
            teacherOptionsHtml(cur.selected[cid]) + '</select>' +
          '<button type="button" data-sf-remove="' + escLocal(cid) + '" class="p-1 rounded-md text-slate-400   transition-colors" title="Remove class">' +
            '<span class="material-symbols-outlined text-[16px]">close</span></button>' +
        '</div>';
      }).join('');
      if (!el.querySelector('#sfTeacherSearch')) {
        var searchRow = document.createElement('div');
        searchRow.className = 'flex items-center gap-2 px-1';
        searchRow.innerHTML = '<span class="material-symbols-outlined text-[15px] text-slate-400">search</span>' +
          '<input id="sfTeacherSearch" type="text" placeholder="Filter teachers…" class="flex-1 px-3 py-1.5 bg-slate-50 rounded-lg text-xs text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary">';
        wrap.parentNode.insertBefore(searchRow, wrap);
      }
    }

    function setFieldError(id, msg) {
      var field = el.querySelector('#' + id);
      if (!field) return;
      var wrapEl = field.closest('.sf-field') || field.closest('section');
      if (msg) {
        if (wrapEl) wrapEl.classList.add('sf-invalid');
        var err = wrapEl ? wrapEl.querySelector('.sf-field-error') : null;
        if (err) { err.textContent = msg; err.style.display = 'block'; }
      } else if (wrapEl) {
        wrapEl.classList.remove('sf-invalid');
        var err2 = wrapEl.querySelector('.sf-field-error');
        if (err2) { err2.textContent = ''; err2.style.display = 'none'; }
      }
    }

    function validate() {
      var ok = true, firstBad = null;
      function bad(inputId, errId, msg) {
        ok = false;
        setFieldError(errId, msg);
        if (!firstBad) firstBad = el.querySelector('#' + inputId) || el.querySelector('#' + errId);
      }
      var nameEn = el.querySelector('#sfNameEn').value.trim();
      var nameKh = el.querySelector('#sfNameKh').value.trim();
      var code = el.querySelector('#sfCode').value.trim().toUpperCase();
      var dept = el.querySelector('#sfDept').value;
      var lessons = el.querySelector('#sfLessons').value;
      ['sfErrNameEn', 'sfErrNameKh', 'sfErrShort', 'sfErrCode', 'sfErrDept', 'sfErrLessons', 'sfErrActive', 'sfErrColor']
        .forEach(function (id) { setFieldError(id.replace('sfErr', 'sf'), ''); });

      if (!nameEn && !nameKh) bad('sfNameEn', 'sfErrNameEn', 'Subject name is required');
      if (!code) bad('sfCode', 'sfErrCode', 'Subject code is required');
      else if (!/^[A-Z0-9][A-Z0-9_-]{0,9}$/.test(code)) bad('sfCode', 'sfErrCode', 'Use 1-10 letters, digits, dash or underscore');
      if (!dept) bad('sfDept', 'sfErrDept', 'Academic department is required');
      if (lessons === '' || parseInt(lessons, 10) < 1 || parseInt(lessons, 10) > 15) {
        bad('sfLessons', 'sfErrLessons', 'Lessons per week must be 1–15');
      }
      var keys = Object.keys(cur.selected);
      if (!keys.length) {
        ok = false;
        var errC = el.querySelector('#sfErrClasses');
        errC.textContent = 'Select at least one class';
        errC.style.display = 'block';
        if (!firstBad) firstBad = el.querySelector('#sfClassSearch');
      } else {
        var missing = keys.filter(function (cid) { return !cur.selected[cid]; });
        if (missing.length) {
          ok = false;
          var errC2 = el.querySelector('#sfErrClasses');
          errC2.textContent = 'Assign a teacher for every selected class';
          errC2.style.display = 'block';
        }
      }
      if (firstBad && firstBad.focus) firstBad.focus();
      return ok;
    }

    function submit() {
      if (!validate()) return;
      var btn = el.querySelector('#sfSubmit');
      if (btn.disabled) return;               // prevent duplicate submissions
      btn.disabled = true;
      el.querySelector('#sfSubmitLabel').textContent = 'Saving…';
      var spin = document.createElement('span');
      spin.className = 'sf-spin';
      btn.appendChild(spin);

      var subject = {
        name_kh: el.querySelector('#sfNameKh').value.trim(),
        name_en: el.querySelector('#sfNameEn').value.trim(),
        short_name: el.querySelector('#sfShort').value.trim(),
        code: el.querySelector('#sfCode').value.trim().toUpperCase(),
        department: el.querySelector('#sfDept').value,
        lessons_per_week: parseInt(el.querySelector('#sfLessons').value, 10) || 2,
        color: el.querySelector('#sfColor').value,
        active: el.querySelector('#sfActive').checked
      };
      var assignments = Object.keys(cur.selected).map(function (cid) {
        return { class_id: cid, teacher_id: cur.selected[cid] };
      });
      var isEdit = cur.mode === 'edit';
      var url = isEdit ? '/api/timetable/subjects/' + encodeURIComponent(cur.subjectId)
                       : '/api/timetable/subjects';
      var token = (window.NGISAuth && NGISAuth.getToken) ? NGISAuth.getToken() : '';

      fetch(url, {
        method: isEdit ? 'PUT' : 'POST',
        headers: Object.assign({ 'Content-Type': 'application/json' },
          token ? { 'Authorization': 'Bearer ' + token } : {}),
        body: JSON.stringify({ subject: subject, assignments: assignments })
      }).then(function (r) {
        return r.json().then(function (j) { return { ok: r.ok, data: j }; });
      }).then(function (res) {
        btn.disabled = false;
        spin.remove();
        el.querySelector('#sfSubmitLabel').textContent = isEdit ? 'Save Changes' : 'Create Subject';
        if (!res.ok) {
          var msg = (res.data && (res.data.message || res.data.error)) || 'Could not save the subject';
          toast(String(msg), 'error');
          if (/already (exists|used)/i.test(String(msg))) {
            setFieldError('sfCode', String(msg));
            el.querySelector('#sfCode').closest('.sf-field').classList.add('sf-invalid');
          }
          return;
        }
        var warnings = (res.data && res.data.warnings) || [];
        close(true);  // saved successfully — never prompt "discard changes"
        toast((isEdit ? 'Subject "' + (subject.name_en || subject.name_kh) + '" updated'
                      : 'Subject "' + (subject.name_en || subject.name_kh) + '" created') +
              ' — saved to the school database', 'success');
        warnings.forEach(function (w) { toast(String(w), 'warning'); });
        E.reloadFromServer().then(function (refreshed) {
          if (!refreshed) toast('Saved — refresh the page to see the latest directory', 'info');
        });
      }).catch(function (err) {
        btn.disabled = false;
        spin.remove();
        el.querySelector('#sfSubmitLabel').textContent = isEdit ? 'Save Changes' : 'Create Subject';
        toast('Network error while saving: ' + (err && err.message ? err.message : 'unknown'), 'error');
      });
    }

    function markDirty() { if (cur) cur.dirty = true; }

    function close(force) {
      if (!el) return;
      var doClose = function () {
        document.removeEventListener('keydown', onKey, true);
        if (el && el.parentNode) el.parentNode.removeChild(el);
        el = null; cur = null;
        if (lastFocus && lastFocus.focus) lastFocus.focus();
      };
      if (force || !cur || !cur.dirty) { doClose(); return; }
      confirmModal({
        title: 'Discard unsaved changes?',
        description: 'The subject form has unsaved changes.',
        confirmLabel: 'Discard',
        isDestructive: true
      }, doClose);
    }

    function onKey(e) {
      if (e.key === 'Escape' && el) { e.stopPropagation(); close(); }
    }

    function open(subjectId, opener) {
      if (el) return;                                   // no duplicate overlays
      var state = ctx.state || {};
      var subjects = state.subjects || [];
      var sub = subjectId ? (subjects.filter(function (s) { return s.id === subjectId; })[0] || {}) : {};
      var mode = subjectId ? 'edit' : 'add';
      cur = {
        mode: mode, subjectId: subjectId || null,
        opener: opener || null,
        selected: {}, gridProtected: {}, dirty: false,
        selectedKeys: function () { return Object.keys(cur.selected); }
      };
      if (mode === 'edit') {
        (state.assignments || []).forEach(function (a) {
          if (a.subject_id === subjectId) {
            cur.selected[a.class_id] = a.teacher_id || '';
            var hasCell = Object.keys(state.grid || {}).some(function (k) {
              var cell = state.grid[k];
              return cell && cell.subject_id === subjectId && cell.class_id === a.class_id;
            });
            if (hasCell) cur.gridProtected[a.class_id] = 1;
          }
        });
        if (!sub.color) sub.color = D.getSubjectColor ? D.getSubjectColor(sub.id, sub.name_en || sub.name_kh) : '#FED766';
      } else {
        var autoColor = D.getSubjectColor ? D.getSubjectColor('', sub.name_en || '') : '#FED766';
        sub = Object.assign({ color: autoColor, lessons_per_week: 2, active: true }, sub);
      }

      ensureStyles();
      lastFocus = opener || document.activeElement;
      el = document.createElement('div');
      el.id = 'subjectModalRoot';
      el.innerHTML = buildModal(mode, sub);
      document.body.appendChild(el);

      renderClassList();
      renderSelected();

      /* interactions */
      el.addEventListener('click', function (e) {
        var closeBtn = e.target.closest('[data-sf-close]');
        if (closeBtn) { close(); return; }
        var rm = e.target.closest('[data-sf-remove]');
        if (rm) {
          delete cur.selected[rm.getAttribute('data-sf-remove')];
          cur.dirty = true;
          renderClassList(); renderSelected();
          return;
        }
        var cb = e.target.closest('input[data-sf-class]');
        if (cb) {
          var cid = cb.getAttribute('data-sf-class');
          if (cb.checked) {
            cur.selected[cid] = cur.selected[cid] || '';   // teacher chosen next
          } else {
            delete cur.selected[cid];
          }
          cur.dirty = true;
          renderSelected();
        }
      });
      el.addEventListener('change', function (e) {
        var t = e.target;
        if (t.id === 'sfGradeFilter' || t.id === 'sfCampusFilter') { renderClassList(); return; }
        if (t.id === 'sfDept') { markDirty(); return; }
        if (t.id === 'sfActive') {
          el.querySelector('#sfActiveLabel').textContent = t.checked ? 'Active' : 'Inactive';
          markDirty(); return;
        }
        if (t.id === 'sfColor') {
          el.querySelector('#sfColorHex').textContent = t.value;
          markDirty(); return;
        }
        if (t.hasAttribute && t.hasAttribute('data-sf-teacher')) {
          cur.selected[t.getAttribute('data-sf-teacher')] = t.value;
          cur.dirty = true;
        }
      });
      el.addEventListener('input', function (e) {
        var t = e.target;
        if (t.id === 'sfClassSearch') { renderClassList(); return; }
        if (t.id === 'sfTeacherSearch') { renderSelected(); return; }
        if (t.id === 'sfNameEn' || t.id === 'sfNameKh') {
          // auto color suggestion until the user picks one manually
          var colorInp = el.querySelector('#sfColor');
          if (colorInp && !colorInp.dataset.touched && D.getSubjectColor) {
            var c = D.getSubjectColor('', t.value);
            colorInp.value = c;
            el.querySelector('#sfColorHex').textContent = c;
          }
          if (t.id === 'sfCode') markDirty();
          markDirty();
          return;
        }
        if (/^sf(Name|Short|Code|Lessons)/.test(t.id)) markDirty();
      });
      el.addEventListener('change', function (e) {
        if (e.target.id === 'sfColor') e.target.dataset.touched = '1';
      }, true);
      el.querySelector('#sfSubmit').addEventListener('click', submit);
      document.addEventListener('keydown', onKey, true);

      var first = el.querySelector('#sfNameKh');
      if (first) first.focus();
    }

    return { open: open, close: close, isOpen: function () { return !!el; } };
  })();

  /* ==========================================================================
     TIMETABLE VIEWER — Master Timetable & Teacher Distribution Matrix
     Cohort Live Snapshot Grid + Teacher Period Matrix
     ========================================================================== */

  function viewerHtml() {
    var state = ctx.state || {};
    var v = local.viewer || (local.viewer = {
      week: 21,
      day: 'ច័ន្ទ',
      period: 1,
      shift: 'ព្រឹក',
      activePeriodSlot: 1,
      q: '',
      page: 1,
      perPage: 10,
      showAllCohorts: true
    });

    if (v.week == null) v.week = 21;
    if (!v.day) v.day = 'ច័ន្ទ';
    var rawPeriod = String(v.period || 1);
    var pNum = parseInt(rawPeriod.replace(/[^0-9]/g, ''), 10) || 1;
    v.period = pNum;
    if (!v.shift) v.shift = 'ព្រឹក';
    if (v.activePeriodSlot == null) v.activePeriodSlot = (v.shift === 'រសៀល' ? (pNum + 5) : pNum);
    if (v.q == null) v.q = '';
    if (v.page == null) v.page = 1;
    if (v.perPage == null) v.perPage = 10;
    if (v.showAllCohorts == null) v.showAllCohorts = true;

    var PERIOD_MAP = [
      { slot: 1, label: 'P1', shift: 'ព្រឹក', pNum: 1, shiftEn: 'Morning', time: '07:00–07:50 AM', start: '07:00', end: '07:50' },
      { slot: 2, label: 'P2', shift: 'ព្រឹក', pNum: 2, shiftEn: 'Morning', time: '07:50–08:40 AM', start: '07:50', end: '08:40' },
      { slot: 3, label: 'P3', shift: 'ព្រឹក', pNum: 3, shiftEn: 'Morning', time: '08:40–09:30 AM', start: '08:40', end: '09:30' },
      { slot: 4, label: 'P4', shift: 'ព្រឹក', pNum: 4, shiftEn: 'Morning', time: '09:30–10:20 AM', start: '09:30', end: '10:20' },
      { slot: 5, label: 'P5', shift: 'ព្រឹក', pNum: 5, shiftEn: 'Morning', time: '10:20–11:10 AM', start: '10:20', end: '11:10' },
      { slot: 6, label: 'P6', shift: 'រសៀល', pNum: 1, shiftEn: 'Afternoon', time: '13:00–13:50 PM', start: '13:00', end: '13:50' },
      { slot: 7, label: 'P7', shift: 'រសៀល', pNum: 2, shiftEn: 'Afternoon', time: '13:50–14:40 PM', start: '13:50', end: '14:40' },
      { slot: 8, label: 'P8', shift: 'រសៀល', pNum: 3, shiftEn: 'Afternoon', time: '14:40–15:30 PM', start: '14:40', end: '15:30' },
      { slot: 9, label: 'P9', shift: 'រសៀល', pNum: 4, shiftEn: 'Afternoon', time: '15:30–16:20 PM', start: '15:30', end: '16:20' },
      { slot: 10, label: 'P10', shift: 'រសៀល', pNum: 5, shiftEn: 'Afternoon', time: '16:20–17:10 PM', start: '16:20', end: '17:10' }
    ];

    var DAYS_CONFIG = [
      { kh: 'ច័ន្ទ', en: 'Monday', short: 'Mon' },
      { kh: 'អង្គារ', en: 'Tuesday', short: 'Tue' },
      { kh: 'ពុធ', en: 'Wednesday', short: 'Wed' },
      { kh: 'ព្រហស្បតិ៍', en: 'Thursday', short: 'Thu' },
      { kh: 'សុក្រ', en: 'Friday', short: 'Fri' },
      { kh: 'សៅរ៍', en: 'Saturday', short: 'Sat' }
    ];

    var activeDayObj = DAYS_CONFIG.filter(function (d) { return d.kh === v.day; })[0] || DAYS_CONFIG[0];
    var activePeriodObj = PERIOD_MAP.filter(function (p) { return p.slot === v.activePeriodSlot; })[0] || PERIOD_MAP[0];

    function getSubjectTheme(code, name) {
      var c = (code || '').toUpperCase();
      var n = (name || '').toLowerCase();
      if (c.indexOf('K') === 0 || n.indexOf('khmer') !== -1 || n.indexOf('ខ្មែរ') !== -1) {
        return { bg: 'bg-amber-500', hoverBorder: '', text: 'text-amber-700', lightBg: 'bg-amber-50', border: 'border-amber-200/60', discipline: 'Khmer' };
      }
      if (c.indexOf('M') === 0 || n.indexOf('math') !== -1 || n.indexOf('គណិត') !== -1) {
        return { bg: 'bg-blue-600', hoverBorder: '', text: 'text-blue-700', lightBg: 'bg-blue-50', border: 'border-blue-200/60', discipline: 'Mathematics' };
      }
      if (c.indexOf('B') === 0 || n.indexOf('bio') !== -1 || n.indexOf('ជីវ') !== -1) {
        return { bg: 'bg-emerald-600', hoverBorder: '', text: 'text-emerald-700', lightBg: 'bg-emerald-50', border: 'border-emerald-200/60', discipline: 'Biology' };
      }
      if (c.indexOf('P') === 0 || n.indexOf('phys') !== -1 || n.indexOf('រូប') !== -1) {
        return { bg: 'bg-purple-600', hoverBorder: '', text: 'text-purple-700', lightBg: 'bg-purple-50', border: 'border-purple-200/60', discipline: 'Physics' };
      }
      if (c.indexOf('C') === 0 || n.indexOf('chem') !== -1 || n.indexOf('គីមី') !== -1) {
        return { bg: 'bg-pink-600', hoverBorder: '', text: 'text-pink-700', lightBg: 'bg-pink-50', border: 'border-pink-200/60', discipline: 'Chemistry' };
      }
      if (c.indexOf('IT') === 0 || n.indexOf('sport') !== -1 || n.indexOf('pe') !== -1 || n.indexOf('កីឡា') !== -1) {
        return { bg: 'bg-rose-600', hoverBorder: '', text: 'text-rose-700', lightBg: 'bg-rose-50', border: 'border-rose-200/60', discipline: 'Sports / PE' };
      }
      if (c.indexOf('ES') === 0 || n.indexOf('geo') !== -1 || n.indexOf('earth') !== -1 || n.indexOf('ភូមិ') !== -1) {
        return { bg: 'bg-amber-700', hoverBorder: '', text: 'text-amber-800', lightBg: 'bg-amber-50', border: 'border-amber-200/60', discipline: 'Geography' };
      }
      if (c.indexOf('EN') === 0 || n.indexOf('eng') !== -1 || n.indexOf('អង់') !== -1) {
        return { bg: 'bg-teal-600', hoverBorder: '', text: 'text-teal-700', lightBg: 'bg-teal-50', border: 'border-teal-200/60', discipline: 'English' };
      }
      if (c.indexOf('H') === 0 || n.indexOf('hist') !== -1 || n.indexOf('ប្រវត្តិ') !== -1) {
        return { bg: 'bg-amber-600', hoverBorder: '', text: 'text-amber-700', lightBg: 'bg-amber-50', border: 'border-amber-200/60', discipline: 'History' };
      }
      return { bg: 'bg-indigo-600', hoverBorder: '', text: 'text-indigo-700', lightBg: 'bg-indigo-50', border: 'border-indigo-200/60', discipline: 'General' };
    }

    var gv = ctx.grid || {};
    var workingGrid = gv;
    if (Object.keys(workingGrid).length === 0 && E.autoAssignResult && E.gridView) {
      try {
        var previewRes = E.autoAssignResult({});
        if (previewRes && previewRes.state && previewRes.state.grid && Object.keys(previewRes.state.grid).length > 0) {
          workingGrid = E.gridView(previewRes.state);
        }
      } catch (err) {
        console.warn('Auto-assign preview failed in viewer:', err);
      }
    }
    var hasRealGrid = Object.keys(workingGrid).length > 0;

    var teacherSlots = {};
    var classSlots = {};
    var teacherLoads = (E.teacherLoad ? E.teacherLoad() : {}) || {};

    if (hasRealGrid) {
      Object.keys(workingGrid).forEach(function (k) {
        var cell = workingGrid[k];
        if (!cell) return;
        var p = D.parseGridKey(k);
        if (cell.teacher_id) {
          teacherLoads[cell.teacher_id] = (teacherLoads[cell.teacher_id] || 0) + 1;
        }
        if (p.day === v.day) {
          if (cell.teacher_id) {
            teacherSlots[cell.teacher_id + '|' + p.shift + '|' + p.period] = {
              class_id: p.class_id,
              class_name: D.toEnClass(p.class_id),
              subject_id: cell.subject_id,
              subject_name: cell.subject_name || D.toEnSubject(cell.subject_id),
              subject_code: cell.subject_code || '',
              color: cell.color || '#2563eb'
            };
          }
          classSlots[p.class_id + '|' + p.shift + '|' + p.period] = cell;
        }
      });
    } else {
      // Demo dataset matching user prompt reference when grid is initial unassigned
      var demoPlacements = [
        { cid: 'class_7A', shift: 'ព្រឹក', p: 1, sub: 'Mathematics', code: 'M1', tname: 'Bun Sophy', tid: 't_M1', color: 'bg-blue-600', disc: 'Math' },
        { cid: 'class_7B', shift: 'រសៀល', p: 1, sub: 'Geography', code: 'ES2', tname: 'Long Chantha', tid: 't_ES2', color: 'bg-amber-700', disc: 'Geography' },
        // 8A is Free
        { cid: 'class_8B', shift: 'រសៀល', p: 1, sub: 'Physics', code: 'P1', tname: 'Touch Chan', tid: 't_P1', color: 'bg-purple-600', disc: 'Physics' },
        { cid: 'class_9A', shift: 'ព្រឹក', p: 1, sub: 'Sports / PE', code: 'IT1', tname: 'Pen Sreymom', tid: 't_IT1', color: 'bg-rose-600', disc: 'Sports / PE' },
        { cid: 'class_9B', shift: 'រសៀល', p: 1, sub: 'Khmer Language', code: 'K6', tname: 'Yun Sith', tid: 't_K6', color: 'bg-amber-500', disc: 'Khmer' },
        { cid: 'class_10A', shift: 'ព្រឹក', p: 1, sub: 'Khmer Language', code: 'K1', tname: 'Sok Phat', tid: 't_K1', color: 'bg-amber-500', disc: 'Khmer' },
        { cid: 'class_10B', shift: 'រសៀល', p: 1, sub: 'Chemistry', code: 'C2', tname: 'Khow Channa', tid: 't_C2', color: 'bg-pink-600', disc: 'Chemistry' },
        { cid: 'class_11A', shift: 'ព្រឹក', p: 1, sub: 'Mathematics', code: 'M3', tname: 'Ly Sopheap', tid: 't_M3', color: 'bg-blue-600', disc: 'Math' },
        { cid: 'class_11B', shift: 'រសៀល', p: 1, sub: 'Sports / PE', code: 'IT2', tname: 'Va Sokhan', tid: 't_IT2', color: 'bg-rose-600', disc: 'Sports / PE' },
        { cid: 'class_12A', shift: 'ព្រឹក', p: 1, sub: 'Biology', code: 'B1', tname: 'Chhim Sreyleak', tid: 't_B1', color: 'bg-emerald-600', disc: 'Biology' },
        { cid: 'class_12B', shift: 'រសៀល', p: 1, sub: 'Mathematics', code: 'ED2', tname: 'Sok Neak', tid: 't_ED2', color: 'bg-blue-600', disc: 'Math' }
      ];

      demoPlacements.forEach(function (dp) {
        classSlots[dp.cid + '|' + dp.shift + '|' + dp.p] = {
          subject_name: dp.sub,
          teacher_code: dp.code,
          teacher_name: dp.tname,
          colorClass: dp.color
        };
      });

      var demoTeacherMatrix = {
        't_K1':  { code: 'K1', name: 'Sok Phat', disc: 'Khmer', load: 18, status: 'Optimal', slots: { 1: '10A', 9: '7A' } },
        't_K2':  { code: 'K2', name: 'Kan Chinda', disc: 'Khmer', load: 16, status: 'Optimal', slots: { 3: '10B', 5: '7B' } },
        't_K3':  { code: 'K3', name: 'Heng Vy', disc: 'Khmer', load: 18, status: 'Optimal', slots: { 2: '11A', 8: '8A' } },
        't_K4':  { code: 'K4', name: 'Choeun Vanny', disc: 'Khmer', load: 17, status: 'Optimal', slots: { 2: '11B', 5: '8B' } },
        't_K5':  { code: 'K5', name: 'Nop Socheat', disc: 'Khmer', load: 19, status: 'Optimal', slots: { 4: '9A', 5: '12A' } },
        't_K6':  { code: 'K6', name: 'Yun Sith', disc: 'Khmer', load: 18, status: 'Optimal', slots: { 1: '9B', 3: '12B' } },
        't_M1':  { code: 'M1', name: 'Bun Sophy', disc: 'Math', load: 20, status: 'Optimal', slots: { 1: '7A', 8: '10A' } },
        't_M2':  { code: 'M2', name: 'Ouk Chantha', disc: 'Math', load: 19, status: 'Optimal', slots: { 5: '10B', 6: '7B' } },
        't_M3':  { code: 'M3', name: 'Ly Sopheap', disc: 'Math', load: 22, status: 'Near Max', slots: { 1: '11A', 9: '8A' } },
        't_M4':  { code: 'M4', name: 'Mao Thavy', disc: 'Math', load: 18, status: 'Optimal', slots: { 4: '8B', 6: '11B' } },
        't_P1':  { code: 'P1', name: 'Touch Chan', disc: 'Physics', load: 18, status: 'Optimal', slots: { 1: '8B', 7: '10A' } },
        't_C2':  { code: 'C2', name: 'Khow Channa', disc: 'Chemistry', load: 18, status: 'Optimal', slots: { 1: '10B', 8: '12A' } },
        't_B1':  { code: 'B1', name: 'Chhim Sreyleak', disc: 'Biology', load: 18, status: 'Optimal', slots: { 1: '12A', 7: '9A' } },
        't_ES2': { code: 'ES2', name: 'Long Chantha', disc: 'Geography', load: 17, status: 'Optimal', slots: { 1: '7B', 9: '9B' } },
        't_IT1': { code: 'IT1', name: 'Pen Sreymom', disc: 'Sports / PE', load: 18, status: 'Optimal', slots: { 1: '9A', 10: '11A' } },
        't_IT2': { code: 'IT2', name: 'Va Sokhan', disc: 'Sports / PE', load: 18, status: 'Optimal', slots: { 1: '11B', 10: '12B' } }
      };

      Object.keys(demoTeacherMatrix).forEach(function (tid) {
        var tm = demoTeacherMatrix[tid];
        teacherLoads[tid] = tm.load;
        Object.keys(tm.slots).forEach(function (pSlot) {
          var pInt = parseInt(pSlot, 10);
          var sShift = pInt <= 5 ? 'ព្រឹក' : 'រសៀល';
          var sPeriod = pInt <= 5 ? pInt : (pInt - 5);
          var cName = tm.slots[pSlot];
          var cid = 'class_' + cName;
          teacherSlots[tid + '|' + sShift + '|' + sPeriod] = {
            class_id: cid,
            class_name: cName,
            subject_name: tm.disc,
            subject_code: tm.code.replace(/[0-9]/g, ''),
            disc: tm.disc
          };
        });
      });
    }

    var cohortList = (state.classes && state.classes.length) ? state.classes : [
      { id: 'class_7A', display: '7A', shift: 'ព្រឹក' },
      { id: 'class_7B', display: '7B', shift: 'រសៀល' },
      { id: 'class_8A', display: '8A', shift: 'ព្រឹក' },
      { id: 'class_8B', display: '8B', shift: 'រសៀល' },
      { id: 'class_9A', display: '9A', shift: 'ព្រឹក' },
      { id: 'class_9B', display: '9B', shift: 'រសៀល' },
      { id: 'class_10A', display: '10A', shift: 'ព្រឹក' },
      { id: 'class_10B', display: '10B', shift: 'រសៀល' },
      { id: 'class_11A', display: '11A', shift: 'ព្រឹក' },
      { id: 'class_11B', display: '11B', shift: 'រសៀល' },
      { id: 'class_12A', display: '12A', shift: 'ព្រឹក' },
      { id: 'class_12B', display: '12B', shift: 'រសៀល' }
    ];

    var cohortCardsHtml = cohortList.map(function (cls) {
      var clsDisplay = D.toEnClass(cls.display || cls.id || '');
      var isAfternoon = (cls.shift === 'រសៀល' || clsDisplay.slice(-1) === 'B');
      var clsShift = isAfternoon ? 'រសៀល' : 'ព្រឹក';
      var clsShiftEn = isAfternoon ? 'Afternoon' : 'Morning';
      var dayShortEn = activeDayObj.short;

      var pNum = parseInt(String(v.period || 1).replace(/[^0-9]/g, ''), 10) || 1;
      var cell = classSlots[cls.id + '|' + clsShift + '|' + pNum];

      if (cell) {
        var subName = cell.subject_name || D.toEnSubject(cell.subject_id) || 'Subject';
        var tCode = cell.teacher_code || '';
        var tName = cell.teacher_name ? (D.toEnTeacher(cell.teacher_name) || cell.teacher_name) : '';
        var tTag = (tCode && tName) ? (tCode + ' • ' + tName) : (tCode || tName || 'Assigned');
        var theme = getSubjectTheme(cell.subject_code || cell.code, subName);
        var cardBg = cell.colorClass || theme.bg;
        var borderHover = theme.hoverBorder || '';

        return '<div class="p-3 rounded-lg border border-slate-200 bg-white ' + borderHover + '  transition">' +
          '<div class="flex items-center justify-between mb-2">' +
            '<span class="font-medium text-xs text-slate-900 font-display">' + esc(clsDisplay) + '</span>' +
            '<span class="text-[10px] font-medium text-slate-400">' + esc(clsShiftEn) + ' • ' + esc(dayShortEn) + '</span>' +
          '</div>' +
          '<div class="p-2 rounded ' + cardBg + ' text-white text-xs shadow-xs">' +
            '<p class="font-medium truncate">' + esc(subName) + '</p>' +
            '<p class="text-[10px] text-white/90 truncate mt-0.5">' + esc(tTag) + '</p>' +
          '</div>' +
        '</div>';
      }

      return '<div class="p-3 rounded-lg border border-slate-200 bg-white  transition">' +
        '<div class="flex items-center justify-between mb-2">' +
          '<span class="font-medium text-xs text-slate-900 font-display">' + esc(clsDisplay) + '</span>' +
          '<span class="text-[10px] font-medium text-slate-400">' + esc(clsShiftEn) + ' • ' + esc(dayShortEn) + '</span>' +
        '</div>' +
        '<div class="p-2 rounded bg-slate-50 text-slate-400 text-xs border border-dashed border-slate-200 flex items-center justify-center min-h-[46px]">' +
          '<span class="text-[11px] font-medium">Free • No Class</span>' +
        '</div>' +
      '</div>';
    }).join('');

    var teacherList = (state.teachers && state.teachers.length) ? state.teachers : [
      { id: 't_K1', code: 'K1', name_kh: 'សុខ ផាត់', name_en: 'Sok Phat', specialization: 'Khmer' },
      { id: 't_K2', code: 'K2', name_kh: 'កាន់ ចិន្តា', name_en: 'Kan Chinda', specialization: 'Khmer' },
      { id: 't_K3', code: 'K3', name_kh: 'ហេង វី', name_en: 'Heng Vy', specialization: 'Khmer' },
      { id: 't_K4', code: 'K4', name_kh: 'ជើន វ៉ាន់នី', name_en: 'Choeun Vanny', specialization: 'Khmer' },
      { id: 't_K5', code: 'K5', name_kh: 'ណុប សុជាតិ', name_en: 'Nop Socheat', specialization: 'Khmer' },
      { id: 't_K6', code: 'K6', name_kh: 'យុន សុីត', name_en: 'Yun Sith', specialization: 'Khmer' },
      { id: 't_M1', code: 'M1', name_kh: 'ប៊ុន សុភី', name_en: 'Bun Sophy', specialization: 'Mathematics' },
      { id: 't_M2', code: 'M2', name_kh: 'អ៊ុក ចាន់ថា', name_en: 'Ouk Chantha', specialization: 'Mathematics' },
      { id: 't_M3', code: 'M3', name_kh: 'លី សុភាព', name_en: 'Ly Sopheap', specialization: 'Mathematics' },
      { id: 't_M4', code: 'M4', name_kh: 'ម៉ៅ ថាវី', name_en: 'Mao Thavy', specialization: 'Mathematics' },
      { id: 't_P1', code: 'P1', name_kh: 'ទូច ចាន់', name_en: 'Touch Chan', specialization: 'Physics' },
      { id: 't_C2', code: 'C2', name_kh: 'ខូវ ចាន់ណា', name_en: 'Khow Channa', specialization: 'Chemistry' },
      { id: 't_B1', code: 'B1', name_kh: 'ឈឹម ស្រីល័ក្ខ', name_en: 'Chhim Sreyleak', specialization: 'Biology' },
      { id: 't_ES2', code: 'ES2', name_kh: 'ឡុង ចាន់ថា', name_en: 'Long Chantha', specialization: 'Geography' },
      { id: 't_IT1', code: 'IT1', name_kh: 'ប៉ែន ស្រីមុំ', name_en: 'Pen Sreymom', specialization: 'Sports / PE' },
      { id: 't_IT2', code: 'IT2', name_kh: 'វ៉ា សុខាន់', name_en: 'Va Sokhan', specialization: 'Sports / PE' }
    ];

    var qLower = (v.q || '').trim().toLowerCase();
    var filteredTeachers = teacherList.filter(function (t) {
      if (!qLower) return true;
      var en = (t.name_en || D.toEnTeacher(t.name_kh) || '').toLowerCase();
      var khName = (t.name_kh || '').toLowerCase();
      var code = (t.code || '').toLowerCase();
      var spec = (t.specialization || '').toLowerCase();
      var enSpec = (D.toEnSubject(t.specialization) || '').toLowerCase();
      var disc = (getSubjectTheme(t.code, t.specialization).discipline || '').toLowerCase();
      var matchesSlot = false;
      for (var p = 1; p <= 5; p++) {
        var sm = teacherSlots[t.id + '|ព្រឹក|' + p];
        var sa = teacherSlots[t.id + '|រសៀល|' + p];
        if (sm && (sm.class_name || D.toEnClass(sm.class_id)).toLowerCase().indexOf(qLower) !== -1) matchesSlot = true;
        if (sa && (sa.class_name || D.toEnClass(sa.class_id)).toLowerCase().indexOf(qLower) !== -1) matchesSlot = true;
      }
      return en.indexOf(qLower) !== -1 || khName.indexOf(qLower) !== -1 || code.indexOf(qLower) !== -1 || spec.indexOf(qLower) !== -1 || enSpec.indexOf(qLower) !== -1 || disc.indexOf(qLower) !== -1 || matchesSlot;
    });

    var totalFiltered = filteredTeachers.length;
    var perPage = v.perPage || 10;
    var totalPages = Math.max(1, Math.ceil(totalFiltered / perPage));
    var currentPage = Math.min(Math.max(1, v.page || 1), totalPages);
    var startIdx = (currentPage - 1) * perPage;
    var pageTeachers = filteredTeachers.slice(startIdx, startIdx + perPage);

    var teacherRowsHtml = pageTeachers.map(function (t) {
      var tName = t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh;
      var tCode = t.code || '';
      var spec = t.specialization || '';
      var theme = getSubjectTheme(tCode, spec);
      var load = teacherLoads[t.id] || t.target || 18;
      var statusBadge = '';
      if (load <= 20) {
        statusBadge = '<span class="status-badge status-success">Optimal</span>';
      } else if (load <= 23) {
        statusBadge = '<span class="status-badge status-pending">Near Max</span>';
      } else {
        statusBadge = '<span class="status-badge status-error">Overload</span>';
      }

      var morningCells = [1, 2, 3, 4, 5].map(function (p) {
        var slot = teacherSlots[t.id + '|ព្រឹក|' + p];
        var isP5 = (p === 5);
        var bgCol = isP5 ? 'bg-slate-50/40' : '';
        if (slot) {
          var cName = slot.class_name || D.toEnClass(slot.class_id);
          var st = getSubjectTheme(slot.subject_code || tCode, slot.subject_name || spec);
          return '<td class="p-1.5 text-center border-r border-slate-200 ' + bgCol + '">' +
            '<span class="inline-block px-2.5 py-1 font-medium rounded text-[11px] ' + st.bg + ' text-white shadow-xs cursor-pointer" title="' + esc(cName) + ' • ' + esc(slot.subject_name || '') + '">' + esc(cName) + '</span>' +
          '</td>';
        }
        return '<td class="p-1.5 text-center border-r border-slate-200 ' + bgCol + '"></td>';
      }).join('');

      var afternoonCells = [1, 2, 3, 4, 5].map(function (p) {
        var slot = teacherSlots[t.id + '|រសៀល|' + p];
        if (slot) {
          var cName = slot.class_name || D.toEnClass(slot.class_id);
          var st = getSubjectTheme(slot.subject_code || tCode, slot.subject_name || spec);
          return '<td class="p-1.5 text-center border-r border-slate-200">' +
            '<span class="inline-block px-2.5 py-1 font-medium rounded text-[11px] ' + st.bg + ' text-white shadow-xs cursor-pointer" title="' + esc(cName) + ' • ' + esc(slot.subject_name || '') + '">' + esc(cName) + '</span>' +
          '</td>';
        }
        return '<td class="p-1.5 text-center border-r border-slate-200"></td>';
      }).join('');

      return '<tr class=" transition-colors group">' +
        '<td class="py-2.5 px-4 font-medium text-slate-800 sticky left-0 bg-white  border-r border-slate-200">' +
          '<div class="flex items-center justify-between">' +
            '<span class="font-medium text-slate-900">' + esc(tCode ? (tCode + ' • ' + tName) : tName) + '</span>' +
          '</div>' +
        '</td>' +
        '<td class="p-2 text-center border-r border-slate-200">' +
          '<span class="text-[11px] font-medium ' + theme.text + ' ' + theme.lightBg + ' px-2 py-0.5 rounded border ' + theme.border + '">' + esc(theme.discipline) + '</span>' +
        '</td>' +
        morningCells +
        afternoonCells +
        '<td class="p-1.5 text-center border-r border-slate-200 font-medium text-slate-700">' + esc(load) + ' hrs/wk</td>' +
        '<td class="p-1.5 text-center">' + statusBadge + '</td>' +
      '</tr>';
    }).join('');

    var dayButtonsHtml = DAYS_CONFIG.map(function (d) {
      var isActive = (d.kh === v.day);
      var btnStyle = isActive
        ? 'bg-brand-600 text-white shadow-xs'
        : 'text-slate-600  ';
      return '<button type="button" class="px-3 py-1.5 text-xs font-medium rounded-lg transition ' + btnStyle + '" data-act="viewer-select-day" data-day="' + esc(d.kh) + '">' +
        esc(d.en) +
      '</button>';
    }).join('');

    var periodOptionsHtml = PERIOD_MAP.map(function (p) {
      var isSelected = (p.slot === (v.activePeriodSlot || 1));
      return '<option value="' + p.slot + '" ' + (isSelected ? 'selected' : '') + '>' +
        esc(p.label + ' • ' + p.time + ' (' + p.shiftEn + ')') +
      '</option>';
    }).join('');

    var paginationHtml = '';
    for (var i = 1; i <= totalPages; i++) {
      if (i === currentPage) {
        paginationHtml += '<span class="px-3 py-1 font-medium text-white bg-brand-600 border border-brand-600 rounded-md shadow-xs">' + i + '</span> ';
      } else {
        paginationHtml += '<button class="px-3 py-1 border border-slate-200 rounded-md bg-white text-slate-600   transition font-medium" data-act="viewer-page" data-page="' + i + '">' + i + '</button> ';
      }
    }

    var undoDisabled = ctx.undo === 0 ? 'disabled opacity-40 cursor-not-allowed' : '';
    var redoDisabled = ctx.redo === 0 ? 'disabled opacity-40 cursor-not-allowed' : '';

    return '<div class="bg-[#f8fafb] text-slate-800 font-sans antialiased min-h-screen flex flex-col w-full">' +
      workflowStepperHtml() +

      '<!-- Top Executive Header -->' +
      '<header class="bg-white border-b border-slate-200 px-4 sm:px-6 py-3.5 sm:py-4 flex flex-col md:flex-row md:items-center justify-between gap-3 sm:gap-4 sticky top-0 z-30 shadow-xs">' +
        '<div>' +
          '<div class="flex flex-wrap items-center gap-2 sm:gap-3">' +
            '<div class="text-base sm:text-lg md:text-xl font-medium font-display text-slate-900 tracking-tight break-words">Master Timetable & Teacher Distribution Matrix</div>' +
            '<span class="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200 shrink-0">AY 2026–2027</span>' +
            (!hasRealGrid ? '<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-amber-50 text-amber-700 border border-amber-200 shrink-0"><i class="fa-solid fa-sparkles text-[10px]"></i> Standard Matrix View</span>' : '') +
          '</div>' +
        '</div>' +
        '<!-- Action Utilities -->' +
        '<div class="flex flex-wrap items-center gap-2 sm:gap-2.5">' +
          '<div class="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 shadow-xs shrink-0">' +
            '<button class="px-2.5 py-1.5 text-slate-500   rounded text-xs transition flex items-center justify-center ' + undoDisabled + '" data-act="undo" title="Undo (Ctrl+Z)">' +
              '<span class="material-symbols-outlined text-[16px]">undo</span>' +
            '</button>' +
            '<button class="px-2.5 py-1.5 text-slate-500   rounded text-xs transition flex items-center justify-center ' + redoDisabled + '" data-act="redo" title="Redo (Ctrl+Y)">' +
              '<span class="material-symbols-outlined text-[16px]">redo</span>' +
            '</button>' +
            '<button class="px-2.5 py-1.5 text-slate-500   rounded text-xs transition flex items-center justify-center" data-act="history" title="Change History">' +
              '<span class="material-symbols-outlined text-[16px]">history</span>' +
            '</button>' +
          '</div>' +
          '<button class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200  rounded-lg text-xs font-medium text-slate-700  shadow-xs transition shrink-0" data-act="export" data-type="all" title="Export Excel">' +
            '<span class="material-symbols-outlined text-[16px] text-emerald-600">table_view</span>' +
            '<span class="hidden sm:inline">Export Excel</span>' +
            '<span class="sm:hidden">Excel</span>' +
          '</button>' +
          '<button class="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200  rounded-lg text-xs font-medium text-slate-700  shadow-xs transition shrink-0" onclick="window.print()" title="Print Schedule">' +
            '<span class="material-symbols-outlined text-[16px] text-slate-500">print</span>' +
            '<span>Print</span>' +
          '</button>' +
          '<button class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200  rounded-lg text-xs font-medium text-slate-700  shadow-xs transition shrink-0" data-act="auto-assign-viewer" title="Auto-Assign Timetable Grid">' +
            '<span class="material-symbols-outlined text-[16px] text-brand-600">bolt</span>' +
            '<span>Auto-Assign</span>' +
          '</button>' +
          '<button class="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-brand-600  text-white rounded-lg text-xs font-medium shadow-xs transition shrink-0" data-act="save">' +
            '<span class="material-symbols-outlined text-[16px]">save</span>' +
            '<span>Save</span>' +
          '</button>' +
        '</div>' +
      '</header>' +

      '<!-- Sub Navigation Tabs & Date Selector Strip -->' +
      '<div class="bg-white border-b border-slate-200 px-4 sm:px-6 py-2.5 flex flex-col xl:flex-row xl:items-center justify-between gap-3">' +
        '<!-- Day Selector Tabs -->' +
        '<nav aria-label="Days" class="flex items-center space-x-1 overflow-x-auto no-scrollbar pb-1 xl:pb-0 max-w-full shrink-0">' +
          dayButtonsHtml +
        '</nav>' +
        '<!-- Active Period Selector & Live Search Input -->' +
        '<div class="flex flex-col sm:flex-row sm:items-center gap-2.5 sm:gap-3 w-full xl:w-auto shrink-0">' +
          '<div class="relative flex items-center w-full sm:w-auto">' +
            '<span class="material-symbols-outlined absolute left-2.5 text-slate-400 text-[16px] pointer-events-none">search</span>' +
            '<input id="viewerSearchInput" class="pl-8 pr-3 py-1.5 text-xs border border-slate-200 rounded-md bg-slate-50 focus:bg-white focus:outline-none focus:ring-1 focus:ring-brand-600 focus:border-brand-600 w-full sm:w-48 md:w-56 font-normal" placeholder="Search class or teacher..." type="text" value="' + esc(v.q) + '">' +
          '</div>' +
          '<div class="flex items-center text-xs font-medium bg-slate-100 p-0.5 rounded-lg border border-slate-200 text-slate-700 overflow-x-auto no-scrollbar whitespace-nowrap">' +
            '<span class="px-2.5 py-1 bg-white font-medium rounded shadow-xs text-brand-600 border border-slate-200/50 shrink-0">Week ' + esc(v.week) + '</span>' +
            '<span class="px-2 py-1 font-medium text-slate-700 shrink-0">' + esc(activeDayObj.en) + '</span>' +
            '<span class="text-slate-300 shrink-0">•</span>' +
            '<div class="relative px-1 py-0.5 shrink-0">' +
              '<select id="viewerPeriodSelect" class="bg-transparent text-slate-700 text-[11px] font-medium border-0 focus:ring-0 cursor-pointer pr-5 py-0 max-w-full">' +
                periodOptionsHtml +
              '</select>' +
            '</div>' +
          '</div>' +
        '</div>' +
      '</div>' +

      '<!-- Content Workspace -->' +
      '<div class="p-3 sm:p-5 md:p-6 space-y-4 sm:space-y-6 flex-1">' +
        '<!-- BEGIN: SectionCohortSnapshot -->' +
        '<section class="bg-white rounded-xl border border-slate-200 shadow-xs p-4 sm:p-5" data-purpose="cohort-live-snapshot">' +
          '<div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 mb-3 sm:mb-4">' +
            '<div class="flex flex-wrap items-center gap-2">' +
              '<span class="w-2.5 h-2.5 rounded-full bg-emerald-500 ring-4 ring-emerald-50 animate-pulse shrink-0"></span>' +
              '<h2 class="font-medium text-xs sm:text-sm text-slate-800 font-display">All Classes • Week ' + esc(v.week) + ' • ' + esc(activeDayObj.en) + ' (' + esc(activePeriodObj.label) + ' ' + esc(activePeriodObj.shiftEn) + ')</h2>' +
              '<span class="text-[11px] sm:text-xs text-slate-400 font-mono">' + esc(activePeriodObj.start) + ' – ' + esc(activePeriodObj.end) + ' AM</span>' +
            '</div>' +
            '<button class="text-xs font-medium text-brand-600  bg-brand-50  px-3 py-1 rounded-md border border-brand-100 flex items-center justify-center gap-1.5 transition self-start sm:self-auto shrink-0" data-act="toggle-snapshot-all">' +
              '<span>Show All (' + cohortList.length + ')</span>' +
              '<span class="material-symbols-outlined text-[14px]">expand_more</span>' +
            '</button>' +
          '</div>' +
          '<!-- 12-Cohort Grid View -->' +
          '<div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-2 sm:gap-3">' +
            cohortCardsHtml +
          '</div>' +
        '</section>' +
        '<!-- END: SectionCohortSnapshot -->' +

        '<!-- BEGIN: SectionTeacherMatrix -->' +
        '<section class="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden" data-purpose="teacher-period-matrix">' +
          '<!-- Table Header Toolbar -->' +
          '<div class="p-3 sm:p-4 border-b border-slate-200 flex flex-col lg:flex-row lg:items-center justify-between gap-2.5 sm:gap-3 bg-slate-50/60">' +
            '<div class="flex flex-wrap items-center gap-2">' +
              '<span class="text-xs font-medium text-slate-700">Faculty Distribution Matrix for ' + esc(activeDayObj.en) + '</span>' +
              '<span class="text-slate-300 hidden sm:inline">•</span>' +
              '<span class="text-[11px] text-slate-500">Periods P1–P5 (Morning) & P6–P10 (Afternoon)</span>' +
            '</div>' +
            '<!-- Legend Tags -->' +
            '<div class="flex flex-wrap items-center gap-2 sm:gap-3 text-[11px]">' +
              '<span class="inline-flex items-center gap-1.5 text-slate-600">' +
                '<span class="w-2.5 h-2.5 rounded bg-amber-500"></span> Khmer' +
              '</span>' +
              '<span class="inline-flex items-center gap-1.5 text-slate-600">' +
                '<span class="w-2.5 h-2.5 rounded bg-blue-600"></span> Mathematics' +
              '</span>' +
              '<span class="inline-flex items-center gap-1.5 text-slate-600">' +
                '<span class="w-2.5 h-2.5 rounded bg-emerald-600"></span> Biology' +
              '</span>' +
              '<span class="inline-flex items-center gap-1.5 text-slate-600">' +
                '<span class="w-2.5 h-2.5 rounded bg-purple-600"></span> Physics' +
              '</span>' +
              '<span class="inline-flex items-center gap-1.5 text-slate-600">' +
                '<span class="w-2.5 h-2.5 rounded bg-pink-600"></span> Chemistry' +
              '</span>' +
              '<span class="inline-flex items-center gap-1.5 text-slate-600">' +
                '<span class="w-2.5 h-2.5 rounded bg-rose-600"></span> Sports / PE' +
              '</span>' +
              '<span class="inline-flex items-center gap-1.5 text-slate-600">' +
                '<span class="w-2.5 h-2.5 rounded bg-amber-700"></span> Geography' +
              '</span>' +
            '</div>' +
          '</div>' +
          '<!-- Matrix Table Container -->' +
          '<div class="overflow-x-auto no-scrollbar">' +
            '<table class="w-full text-left border-collapse min-w-[960px]">' +
              '<thead>' +
                '<tr class="bg-slate-100/80 border-b border-slate-200 text-[11px] text-slate-600 uppercase font-medium tracking-wider">' +
                  '<th class="py-3 px-4 w-48 sticky left-0 bg-slate-100 z-10 border-r border-slate-200">Teacher / Faculty</th>' +
                  '<th class="py-3 px-3 text-center border-r border-slate-200 w-24">Discipline</th>' +
                  '<!-- Morning Periods -->' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P1</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P2</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P3</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P4</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16 bg-slate-200/40">P5</th>' +
                  '<!-- Afternoon Periods -->' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P6</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P7</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P8</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P9</th>' +
                  '<th class="py-2.5 px-2 text-center border-r border-slate-200 w-16">P10</th>' +
                  '<th class="py-2.5 px-3 text-center border-r border-slate-200 w-24">Weekly Load</th>' +
                  '<th class="py-2.5 px-3 text-center w-24">Status</th>' +
                '</tr>' +
              '</thead>' +
              '<tbody class="divide-y divide-slate-200 text-xs">' +
                (teacherRowsHtml || '<tr><td colspan="14" class="p-6 text-center text-slate-400 font-medium">No matching faculty found</td></tr>') +
              '</tbody>' +
            '</table>' +
          '</div>' +
          '<!-- Table Footer Pagination / Quick Summary -->' +
          '<div class="p-3 sm:p-3.5 bg-slate-50 border-t border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-500">' +
            '<div class="flex flex-wrap items-center gap-2">' +
              '<span class="font-medium text-slate-700">Showing ' + pageTeachers.length + ' of ' + filteredTeachers.length + ' Faculty</span>' +
              '<span class="text-slate-300 hidden sm:inline">•</span>' +
              '<span class="text-slate-500 text-[11px] sm:text-xs">Morning: 07:00–11:15 AM | Afternoon: 13:00–17:15 PM</span>' +
            '</div>' +
            '<div class="flex items-center space-x-1 font-medium overflow-x-auto no-scrollbar">' +
              '<button class="px-2.5 py-1 border border-slate-200 rounded-md bg-white text-slate-500   disabled:opacity-50 transition" data-act="viewer-page" data-page="' + (currentPage - 1) + '" ' + (currentPage <= 1 ? 'disabled' : '') + '>Previous</button>' +
              paginationHtml +
              '<button class="px-2.5 py-1 border border-slate-200 rounded-md bg-white text-slate-600   disabled:opacity-50 transition" data-act="viewer-page" data-page="' + (currentPage + 1) + '" ' + (currentPage >= totalPages ? 'disabled' : '') + '>Next</button>' +
            '</div>' +
          '</div>' +
        '</section>' +
        '<!-- END: SectionTeacherMatrix -->' +
      '</div>' +
    '</div>';
  }

  function attachViewerInteractions() {
    if (!root) return;

    // Day Selector Buttons
    root.querySelectorAll('[data-act="viewer-select-day"]').forEach(function (btn) {
      btn.onclick = function (e) {
        e.preventDefault();
        local.viewer.day = this.dataset.day;
        render();
      };
    });

    // Period Select Dropdown
    var periodSelect = root.querySelector('#viewerPeriodSelect');
    if (periodSelect) {
      periodSelect.onchange = function () {
        var slot = parseInt(this.value, 10);
        local.viewer.activePeriodSlot = slot;
        local.viewer.shift = slot <= 5 ? 'ព្រឹក' : 'រសៀល';
        local.viewer.period = slot <= 5 ? slot : (slot - 5);
        render();
      };
    }

    // Live Search Filter Input
    var searchInput = root.querySelector('#viewerSearchInput');
    if (searchInput) {
      searchInput.oninput = function () {
        local.viewer.q = this.value;
        local.viewer.page = 1;
        render();
        var nextInput = document.getElementById('viewerSearchInput');
        if (nextInput) {
          nextInput.focus();
          nextInput.selectionStart = nextInput.selectionEnd = nextInput.value.length;
        }
      };
    }

    // Pagination
    root.querySelectorAll('[data-act="viewer-page"]').forEach(function (btn) {
      btn.onclick = function (e) {
        e.preventDefault();
        var p = parseInt(this.dataset.page, 10);
        if (!isNaN(p) && p >= 1) {
          local.viewer.page = p;
          render();
        }
      };
    });

    // Toggle snapshot show all
    root.querySelectorAll('[data-act="toggle-snapshot-all"]').forEach(function (btn) {
      btn.onclick = function (e) {
        e.preventDefault();
        local.viewer.showAllCohorts = !local.viewer.showAllCohorts;
        render();
      };
    });

    // Auto-assign from viewer
    root.querySelectorAll('[data-act="auto-assign-viewer"]').forEach(function (btn) {
      btn.onclick = function (e) {
        e.preventDefault();
        var r = E.autoAssign({});
        toast('Timetable auto-assigned (' + r.placed + ' lessons placed)', 'success');
        render();
      };
    });
  }

  /* ── Modals & Dialogs ─────────────────────────────────────────────────── */

  function zipTeacherCandidates(m) {
    var cands = E.candidates({ key: m.key, subjectId: m.subjectId, q: m.q });
    return (m.zipFilter === 'capacity' ? cands.filter(function (c) { return c.remaining >= 5 || c.assigned === 0; }) : cands);
  }

  function zipTeacherAvatar(name) {
    if (window.PEAvatar && typeof window.PEAvatar.img === 'function') {
      return window.PEAvatar.img(name, 'pe-avatar-img', 40, 'T');
    }
    return '<span class="pe-avatar-fallback" style="width:40px;height:40px">T</span>';
  }

  function candidateListHtml(m) {
    var cands = zipTeacherCandidates(m);
    if (!cands.length) return '<div class="pe-zip-modal-empty">No matching teachers</div>';
    return cands.map(function (c) {
      var cName = c.name_en || D.toEnTeacher(c.name_kh) || c.name_kh;
      var pct = Math.min(100, Math.round(((c.assigned || 0) / (c.target || 17)) * 100));
      var selected = m.selectedTeacherId === c.id;
      return '<button type="button" class="pe-zip-tchr-row' + (selected ? ' is-selected' : '') + '"' +
        ' data-act="zip-select-teacher" data-id="' + esc(c.id) + '"' + (c.available ? '' : ' disabled') +
        ' aria-pressed="' + (selected ? 'true' : 'false') + '">' +
        '<div class="pe-zip-tchr-left">' + zipTeacherAvatar(cName) +
          '<div class="pe-zip-tchr-info"><div class="pe-zip-tchr-name">' + esc(cName) + ' <span class="pe-zip-tchr-code">' + esc(c.code) + '</span></div>' +
          '<div class="pe-zip-tchr-load"><span class="pe-zip-load-bar"><span style="width:' + pct + '%"></span></span>' +
          '<span class="pe-zip-load-txt">' + kh(c.assigned) + '/' + kh(c.target) + ' hrs · ' + kh(c.remaining) + ' hrs left</span></div></div></div>' +
        '<div class="pe-zip-tchr-right"><span class="pe-status pe-status--' + (c.available ? 'success' : 'warning') + '">' + (c.available ? 'Available' : 'Busy') + '</span>' +
        '<span class="material-symbols-outlined ngis-ms-icon pe-zip-radio" aria-hidden="true">' + (selected ? 'check_circle' : 'radio_button_unchecked') + '</span></div>' +
      '</button>';
    }).join('');
  }

  function modalHtml() {
    if (!local.modal) return '';
    var m = local.modal;

    if (m.type === 'zip-wizard-view') {
      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:480px">' +
        '<div class="ks-modal-head"><div class="ks-modal-title">Subject Assignment Details</div>' +
        '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[16px]">close</span></button></div>' +
        '<div class="ks-modal-body">' +
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;font-size:12px">' +
            '<div class="ks-diff-stat"><div class="v" style="font-size:14px">' + esc(m.subject || 'Subject') + '</div><div class="l">Subject' + (m.kh ? ' (' + esc(m.kh) + ')' : '') + '</div></div>' +
            '<div class="ks-diff-stat"><div class="v" style="font-size:14px">' + esc((m.code ? m.code + ' — ' : '') + (m.teacher || 'Unassigned')) + '</div><div class="l">Assigned Teacher</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + esc(m.hours || 2) + ' hrs/wk</div><div class="l">Class Hours</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + esc((m.used || 0) + ' / ' + (m.target || 17) + 'h') + '</div><div class="l">Teacher Workload</div></div>' +
          '</div>' +
        '</div>' +
        '<div class="ks-modal-footer" style="display:flex;justify-content:flex-end;gap:8px;padding:14px 20px;border-top:1px solid #e2e8f0">' +
          '<button type="button" class="ks-btn" data-act="modal-close">Close</button>' +
          '<button type="button" class="ks-btn primary" data-act="prompt-change-instructor" data-cid="' + esc(m.cid) + '" data-sid="' + esc(m.sid) + '" data-tid="' + esc(m.tid) + '">Reassign</button>' +
        '</div>' +
      '</div></div>';
    }

    // Quick Lesson Editor Popover (Section 10)
    if (m.type === 'quick-editor') {
      var k = m.key;
      var cell = m.cell || ctx.grid[k];
      if (!cell) return '';
      var p = D.parseGridKey(k);
      var subName = formatKhmerSubjectName(cell.subject_name || cell.short_name);
      var clName = D.toEnClass(clsMap(ctx.state)[cell.class_id || p.class_id] || cell.class_id || p.class_id);
      var subColor = getSubjectBoxColor(cell.subject_id, subName, cell.color);
      var dayName = D.toEnDay(p.day);
      var shiftName = D.toEnShift(p.shift);
      var tchr = (ctx.state.teachers || []).filter(function (t) { return t.id === cell.teacher_id; })[0];
      var tchrName = tchr ? (tchr.name_en || D.toEnTeacher(tchr.name_kh) || tchr.name_kh) : (cell.teacher_code || '');

      var currentRoom = cell.room || 'Room 101';
      var roomsList = ['Room 101', 'Room 102', 'Room 103', 'Room 104', 'Room 201', 'Room 202', 'Computer Lab A', 'Computer Lab B', 'Science Lab 1', 'Science Lab 2', 'Sports Field', 'Library Hall'];

      var roomOptions = roomsList.map(function (rm) {
        return '<option value="' + esc(rm) + '" ' + (rm === currentRoom ? 'selected' : '') + '>' + esc(rm) + '</option>';
      }).join('');

      var qualifiedTeachers = (ctx.state.teachers || []).filter(function (t) {
        var sids = t.subject_ids || [t.subject_id];
        return sids.indexOf(cell.subject_id) !== -1 || t.specialization === cell.subject_name || t.subject_id === cell.subject_id;
      });
      if (!qualifiedTeachers.length) qualifiedTeachers = ctx.state.teachers.slice(0, 10);

      var teacherOptions = qualifiedTeachers.map(function (tc) {
        var tcName = tc.name_en || D.toEnTeacher(tc.name_kh) || tc.name_kh;
        return '<option value="' + esc(tc.id) + '" ' + (tc.id === cell.teacher_id ? 'selected' : '') + '>' + esc(tc.code + ' — ' + tcName) + '</option>';
      }).join('');

      return '<div class="ks-quick-editor-backdrop" data-act="modal-backdrop">' +
        '<div class="ks-quick-editor-card p-5 space-y-4">' +
          '<div class="flex items-center justify-between pb-3 border-b border-slate-100">' +
            '<div class="flex items-center gap-2.5">' +
              '<span class="w-3.5 h-3.5 rounded-full shrink-0" style="background:' + esc(subColor) + ';"></span>' +
              '<div>' +
                '<h4 class="text-sm sm:text-base font-medium text-slate-900 leading-snug">' + esc(subName) + '</h4>' +
                '<div class="text-xs text-slate-500 font-normal mt-0.5">Class ' + esc(clName) + ' · ' + esc(dayName) + ' ' + shiftName + ' Period ' + p.period + '</div>' +
              '</div>' +
            '</div>' +
            '<button class="p-1 rounded-lg text-slate-400   transition-colors cursor-pointer" data-act="modal-close">' +
              '<span class="material-symbols-outlined text-[18px]">close</span>' +
            '</button>' +
          '</div>' +
          '<div class="space-y-3">' +
            '<div>' +
              '<label class="block text-xs font-medium text-slate-600 mb-1">Room Assignment</label>' +
              '<select id="quickEditRoomSelect" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-xs font-normal text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white">' +
                roomOptions +
              '</select>' +
            '</div>' +
            '<div>' +
              '<label class="block text-xs font-medium text-slate-600 mb-1">Faculty Instructor</label>' +
              '<select id="quickEditTeacherSelect" class="w-full px-3 py-2 bg-slate-50 rounded-xl text-xs font-normal text-slate-900 border border-slate-200 focus:ring-1 focus:ring-primary focus:bg-white">' +
                teacherOptions +
              '</select>' +
            '</div>' +
            '<div class="flex items-center justify-between pt-1 text-xs text-slate-600 font-normal">' +
              '<span>Duration: 50 minutes</span>' +
              '<span>Status: ' + (cell.is_locked ? '<span class="text-amber-700 font-medium">Locked</span>' : '<span class="text-emerald-700 font-medium">Active</span>') + '</span>' +
            '</div>' +
          '</div>' +
          '<div class="pt-3 border-t border-slate-100 flex items-center justify-between gap-2 flex-wrap">' +
            '<div class="flex items-center gap-1.5">' +
              '<button class="px-3 py-1.5 rounded-lg border border-rose-200 bg-rose-50  text-rose-700 text-xs font-medium transition-colors flex items-center gap-1 cursor-pointer" ' +
                'data-act="quick-edit-remove" data-key="' + esc(k) + '" title="Remove lesson and return to unplaced pool">' +
                '<span class="material-symbols-outlined text-[15px]">delete</span>' +
                '<span>Remove</span>' +
              '</button>' +
              '<button class="px-3 py-1.5 rounded-lg border border-slate-200  text-slate-700 text-xs font-medium transition-colors flex items-center gap-1 cursor-pointer" ' +
                'data-act="quick-edit-lock" data-key="' + esc(k) + '" title="Lock slot against automated changes">' +
                '<span class="material-symbols-outlined text-[15px]">' + (cell.is_locked ? 'lock_open' : 'lock') + '</span>' +
                '<span>' + (cell.is_locked ? 'Unlock' : 'Lock') + '</span>' +
              '</button>' +
            '</div>' +
            '<div class="flex items-center gap-1.5">' +
              '<button class="px-3 py-1.5 rounded-lg border border-blue-200 bg-blue-50  text-blue-700 text-xs font-medium transition-colors flex items-center gap-1 cursor-pointer" ' +
                'data-act="quick-edit-move" data-key="' + esc(k) + '" title="Select destination to move or swap">' +
                '<span class="material-symbols-outlined text-[15px]">drag_indicator</span>' +
                '<span>Move</span>' +
              '</button>' +
              '<button class="px-4 py-1.5 rounded-lg bg-[#176B45]  text-white text-xs font-medium transition-colors shadow-xs cursor-pointer" ' +
                'data-act="quick-edit-save" data-key="' + esc(k) + '">' +
                'Save Changes' +
              '</button>' +
            '</div>' +
          '</div>' +
        '</div>' +
      '</div>';
    }

    // Change Instructor Modal for Step 2
    if (m.type === 'change-instructor') {
      var sub = (E.index().subjects || {})[m.subjectId] || {};
      var subName = sub.name_en || D.toEnSubject(sub.name_kh);
      var clName = D.toEnClass(clsMap(ctx.state)[m.classId]);
      var candidates = (ctx.state.teachers || []).filter(function (t) {
        var sids = t.subject_ids || [t.subject_id];
        return sids.indexOf(m.subjectId) !== -1 || t.specialization === sub.name_kh || t.subject_id === m.subjectId;
      });
      if (!candidates.length) candidates = ctx.state.teachers.slice(0, 8);

      var candidateRows = candidates.map(function (tc) {
        var tName = tc.name_en || D.toEnTeacher(tc.name_kh) || tc.name_kh;
        var isCurrent = tc.id === m.currentTeacherId;
        var load = (E.teacherLoad ? E.teacherLoad() : {})[tc.id] || 0;
        var target = tc.target || 17;
        return '<div class="flex items-center justify-between p-3 rounded-lg border ' +
          (isCurrent ? 'border-primary bg-primary-fixed/20' : 'border-surface-container ') +
          ' transition-colors">' +
          '<div class="flex items-center gap-3">' +
            '<div class="w-8 h-8 rounded-full bg-primary-container text-on-primary flex items-center justify-center font-headline-sm text-[12px] font-medium">' +
              esc(tc.code) +
            '</div>' +
            '<div>' +
              '<div class="font-headline-sm text-headline-sm text-on-surface font-medium">' + esc(tName) + ' (' + esc(tc.name_kh) + ')</div>' +
              '<div class="font-label-sm text-label-sm text-on-surface-variant font-normal">' + esc(tc.code) + ' • Workload: ' + kh(load) + '/' + kh(target) + ' hrs</div>' +
            '</div>' +
          '</div>' +
          (isCurrent
            ? '<span class="text-label-sm font-label-sm text-primary font-medium px-2 py-1 rounded bg-primary-container/20">Current Instructor</span>'
            : '<button class="px-3 py-1.5 rounded-lg bg-primary text-white font-label-md text-label-md  font-medium" data-act="execute-replace-teacher" data-cid="' + esc(m.classId) + '" data-sid="' + esc(m.subjectId) + '" data-newtid="' + esc(tc.id) + '" data-oldtid="' + esc(m.currentTeacherId) + '">Select</button>') +
        '</div>';
      }).join('');

      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:560px">' +
        '<div class="ks-modal-head">' +
          '<div><div class="ks-modal-title">Change Instructor · Class ' + esc(clName) + '</div>' +
          '<div class="ks-sub">Subject: ' + esc(subName) + ' (' + esc(sub.name_kh) + ')</div></div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body" style="padding:16px">' +
          '<div class="space-y-2 max-h-[380px] overflow-y-auto pr-1">' + candidateRows + '</div>' +
        '</div>' +
      '</div></div>';
    }

    // Assign Subject to Cohort Modal for Step 2
    if (m.type === 'assign-subject-cohort') {
      var clName = D.toEnClass(clsMap(ctx.state)[m.classId]);
      var assignedSubIds = (ctx.state.assignments || [])
        .filter(function (a) { return a.class_id === m.classId; })
        .map(function (a) { return a.subject_id; });
      var unassignedSubjects = (ctx.state.subjects || []).filter(function (s) {
        return assignedSubIds.indexOf(s.id) === -1;
      });
      if (!unassignedSubjects.length) unassignedSubjects = ctx.state.subjects || [];

      var subOptions = unassignedSubjects.map(function (s) {
        return '<option value="' + esc(s.id) + '">' + esc(s.name_en || D.toEnSubject(s.name_kh)) + ' (' + esc(s.name_kh) + ') — ' + kh(s.lessons_per_week || 2) + ' hrs/wk</option>';
      }).join('');

      var teacherOptions = (ctx.state.teachers || []).map(function (t) {
        var tName = t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh;
        return '<option value="' + esc(t.id) + '">' + esc(t.code + ' — ' + tName) + '</option>';
      }).join('');

      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:500px">' +
        '<div class="ks-modal-head">' +
          '<div><div class="ks-modal-title">Assign Subject to Cohort</div>' +
          '<div class="ks-sub">Class: Class ' + esc(clName) + '</div></div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body" style="padding:20px;display:flex;flex-direction:column;gap:14px">' +
          '<div>' +
            '<label class="font-label-sm text-label-sm text-on-surface-variant uppercase font-medium">Select Subject</label>' +
            '<select id="assignModalSubjectSelect" class="w-full mt-1 px-3 py-2 bg-surface-container rounded-lg font-body-md text-on-surface border-0 focus:ring-1 focus:ring-primary font-normal">' +
              subOptions +
            '</select>' +
          '</div>' +
          '<div>' +
            '<label class="font-label-sm text-label-sm text-on-surface-variant uppercase font-medium">Select Faculty Instructor</label>' +
            '<select id="assignModalTeacherSelect" class="w-full mt-1 px-3 py-2 bg-surface-container rounded-lg font-body-md text-on-surface border-0 focus:ring-1 focus:ring-primary font-normal">' +
              teacherOptions +
            '</select>' +
          '</div>' +
          '<div class="flex justify-end gap-2 mt-2">' +
            '<button class="px-4 py-2 rounded-lg bg-surface-container text-on-surface font-label-md font-medium" data-act="modal-close">Cancel</button>' +
            '<button class="px-4 py-2 rounded-lg bg-primary text-white font-label-md font-medium shadow-sm " data-act="execute-assign-subject" data-cid="' + esc(m.classId) + '">Confirm Assignment</button>' +
          '</div>' +
        '</div>' +
      '</div></div>';
    }

    // 1. Searchable Teacher Candidate Picker (ZIP v2 — Select Teacher modal)
    if (m.type === 'teacher') {
      var p = D.parseGridKey(m.key);
      var sub = (E.index().subjects || {})[m.subjectId] || {};
      var subName = sub.name_en || D.toEnSubject(sub.name_kh);
      var clName = D.toEnClass(clsMap(ctx.state)[p.class_id]);
      var tchrCount = zipTeacherCandidates(m).length;
      var tchrSelected = (ctx.state.teachers || []).filter(function (t) { return t.id === m.selectedTeacherId; })[0];
      var tchrSelName = tchrSelected ? (tchrSelected.name_en || D.toEnTeacher(tchrSelected.name_kh) || tchrSelected.name_kh) : '';
      return '<div class="pe-zip-modal" data-act="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="peZipTeacherTitle">' +
        '<div class="pe-zip-dialog pe-zip-dialog--teacher">' +
          '<header class="pe-zip-modal-head">' +
            '<div class="pe-zip-modal-head-copy">' +
              '<div class="pe-zip-modal-pills">' +
                '<span class="pe-tag pe-tag-muted"><span data-ngis-icon="schedule" aria-hidden="true"></span>' + esc(clName) + ' · ' + esc(D.toEnDay(p.day)) + ' · ' + esc(D.toEnShift(p.shift)) + ' Period ' + kh(p.period) + '</span>' +
                '<span class="pe-tag pe-tag-warn">' + esc(subName) + '</span>' +
              '</div>' +
              '<h2 id="peZipTeacherTitle" class="pe-zip-modal-title">Select Teacher</h2>' +
            '</div>' +
            '<button type="button" class="pe-zip-modal-close" data-act="modal-close" aria-label="Close teacher selector"><span data-ngis-icon="close" aria-hidden="true"></span></button>' +
          '</header>' +
          '<div class="pe-zip-conflict-banner" id="peZipConflictBanner">' +
            '<span data-ngis-icon="error" aria-hidden="true"></span>' +
            '<p>Teacher is already teaching another class this period. Choose an available teacher below.</p>' +
            '<button type="button" aria-label="Dismiss alert" onclick="var b=document.getElementById(\'peZipConflictBanner\'); if(b) b.hidden=true;"><span data-ngis-icon="close" aria-hidden="true"></span></button>' +
          '</div>' +
          '<div class="pe-zip-modal-filter pe-zip-modal-filter--stack">' +
            '<div class="pe-zip-modal-search">' +
              '<span data-ngis-icon="search" aria-hidden="true"></span>' +
              '<input id="ks-candidate-search" type="search" autocomplete="off" placeholder="Search teacher by name or code..." aria-label="Search teacher by name or code" value="' + esc(m.q || '') + '">' +
            '</div>' +
            '<div class="pe-zip-filter-row">' +
              '<div class="pe-zip-modal-pills">' +
                '<button type="button" class="pe-zip-pill' + (m.zipFilter !== 'capacity' ? ' is-active' : '') + '" data-act="zip-teacher-filter" data-filter="all">All Available (' + E.candidates({ key: m.key, subjectId: m.subjectId }).length + ')</button>' +
                '<button type="button" class="pe-zip-pill' + (m.zipFilter === 'capacity' ? ' is-active' : '') + '" data-act="zip-teacher-filter" data-filter="capacity">Most Capacity</button>' +
              '</div>' +
              '<span class="pe-zip-result-count" id="peZipTeacherCount">' + tchrCount + ' ' + (tchrCount === 1 ? 'teacher' : 'teachers') + '</span>' +
            '</div>' +
          '</div>' +
          '<div class="pe-zip-modal-list" id="ks-candidate-list">' + candidateListHtml(m) + '</div>' +
          '<footer class="pe-zip-modal-foot">' +
            '<span class="pe-zip-modal-summary" id="peZipTeacherSummary">' + (tchrSelected ? ('Selected: ' + esc(tchrSelName) + ' (' + esc(tchrSelected.code) + ')') : ('Select a teacher to assign to ' + esc(D.toEnShift(p.shift)) + ' Period ' + kh(p.period) + '.')) + '</span>' +
            '<div class="pe-zip-foot-btns">' +
              '<button type="button" class="pe-zip-modal-btn" data-act="modal-close">Cancel</button>' +
              '<button type="button" class="pe-zip-modal-btn pe-zip-modal-btn--primary" data-act="candidate-pick" data-id="' + esc(m.selectedTeacherId || '') + '"' + (m.selectedTeacherId ? '' : ' disabled') + '>Assign Teacher</button>' +
            '</div>' +
          '</footer>' +
        '</div></div>';
    }

    // 2. Section 8 Teacher Replacement Confirmation Modal
    if (m.type === 'replace-confirm') {
      var oldT = (E.index().teachers || {})[m.oldTeacherId] || {};
      var newT = (E.index().teachers || {})[m.newTeacherId] || {};
      var subR = (E.index().subjects || {})[m.subjectId] || {};
      var oldName = oldT.name_en || D.toEnTeacher(oldT.name_kh) || oldT.name_kh;
      var newName = newT.name_en || D.toEnTeacher(newT.name_kh) || newT.name_kh;
      var subNameR = subR.name_en || D.toEnSubject(subR.name_kh);
      var clNameR = D.toEnClass(clsMap(ctx.state)[m.classId] || m.classId);

      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal">' +
        '<div class="ks-modal-head">' +
          '<div class="ks-modal-title">Reassign Teacher for Class ' + esc(clNameR) + '</div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body">' +
          '<p style="font-size:13.5px;line-height:1.6;margin-bottom:14px">' +
            'Are you sure you want to reassign <span class="font-medium">' + esc(subNameR) + '</span> for Class ' + esc(clNameR) + ' from <span class="font-medium">' + esc(oldT.code + ' - ' + oldName) + '</span> to <span class="font-medium">' + esc(newT.code + ' - ' + newName) + '</span>?' +
          '</p>' +
          '<div class="ks-hint" style="background:#FFF9F2;border:1px solid #FCD9BD;border-radius:8px;padding:10px 12px;margin-bottom:14px">' +
            '<span class="font-medium">Section 8 Safety Rules:</span><br>' +
            '• Existing scheduled lessons where the new teacher is available are <span class="font-medium">PRESERVED</span> in-place.<br>' +
            '• Conflicting lessons (already teaching or unavailable) are automatically <span class="font-medium">DISPLACED to the unscheduled pool</span>.' +
          '</div>' +
          '<div style="display:flex;justify-content:flex-end;gap:8px">' +
            '<button class="ks-btn" data-act="modal-close">Cancel</button>' +
            '<button class="ks-btn primary" data-act="execute-replace-teacher">Confirm Reassignment</button>' +
          '</div>' +
        '</div></div></div>';
    }

    // 3. Section 18 Publish Timetable Modal
    if (m.type === 'publish-confirm') {
      var conflicts = E.conflicts().filter(function (c) { return c.severity === 'error'; });
      var canPublish = conflicts.length === 0;
      var st = E.stats();
      var inst = ctx.state.institution || {};
      var studentsAffected = (ctx.state.classes || []).reduce(function (sum, c) {
        return sum + (parseInt(c.student_count, 10) || 0);
      }, 0);
      var pub = m.pub || null;
      var diffInfo = pub ? pub.diff : null;
      var unassigned = st.unassigned || 0;
      var needsConfirm = unassigned > 0;
      var today = new Date().toISOString().slice(0, 10);

      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:560px">' +
        '<div class="ks-modal-head">' +
          '<div class="ks-modal-title">Publish Timetable</div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body">' +
          '<p style="font-size:13.5px;line-height:1.6;margin-bottom:14px">' +
            'This will make the selected timetable available to the assigned teachers and enrolled students.' +
          '</p>' +
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px;font-size:12px">' +
            '<div class="ks-diff-stat"><div class="v">' + esc((ctx.state.classes || []).length) + '</div><div class="l">Classes Affected</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + esc((ctx.state.teachers || []).length) + '</div><div class="l">Teachers Affected</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + kh(studentsAffected) + '</div><div class="l">Students Affected</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + kh(st.placed || 0) + '</div><div class="l">Placed Periods</div></div>' +
          '</div>' +
          '<div style="font-size:12px;color:var(--ks-muted);margin-bottom:12px">' +
            esc(inst.name_en || 'New Gateway International School') + ' · ' + esc(academicYearLabel(inst)) +
            (diffInfo && diffInfo.has_published
              ? ' · <span style="color:var(--ks-text)">' + kh(diffInfo.changed) + ' draft change' + (diffInfo.changed === 1 ? '' : 's') + ' since v' + kh(diffInfo.published_version) + '</span>'
              : (diffInfo ? ' · first publication' : '')) +
          '</div>' +
          '<div style="margin-bottom:12px">' +
            '<label for="ks-publish-date" style="display:block;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--ks-muted);margin-bottom:4px">Effective Date</label>' +
            '<input id="ks-publish-date" type="date" value="' + esc(m.effectiveFrom || today) + '" ' +
              'style="height:38px;border:1px solid var(--ks-border);border-radius:10px;padding:0 10px;font-size:13px;width:100%;background:var(--ks-surface);color:var(--ks-text)">' +
          '</div>' +
          '<div style="margin-bottom:12px">' +
            '<label for="ks-publish-note" style="display:block;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--ks-muted);margin-bottom:4px">Publication Note</label>' +
            '<input id="ks-publish-note" type="text" placeholder="e.g. Semester 1 official schedule" ' +
              'style="height:38px;border:1px solid var(--ks-border);border-radius:10px;padding:0 10px;font-size:13px;width:100%;background:var(--ks-surface);color:var(--ks-text)">' +
          '</div>' +
          (canPublish && !needsConfirm ?
            '<div class="ks-hint" style="background:#E8F3ED;border:1px solid #BEE1CE;border-radius:8px;padding:10px 12px;margin-bottom:14px;color:var(--ks-green)">' +
              'Zero timetable conflicts · All required lessons scheduled · Ready for publication' +
            '</div>' : '') +
          (canPublish && needsConfirm ?
            '<label class="ks-hint" style="display:flex;gap:10px;align-items:flex-start;background:#FFF9F2;border:1px solid #FCD9BD;border-radius:8px;padding:10px 12px;margin-bottom:14px;color:#A9570B;cursor:pointer">' +
              '<input type="checkbox" id="ks-publish-force" style="margin-top:2px;accent-color:#F28C28">' +
              '<span>The timetable is incomplete — ' + kh(unassigned) + ' required lesson' + (unassigned === 1 ? '' : 's') +
              ' still unscheduled. Confirm publishing this incomplete version to the portals anyway.</span></label>' : '') +
          (!canPublish ?
            '<div class="ks-hint" style="background:#FFECEB;border:1px solid #FFC9C6;border-radius:8px;padding:10px 12px;margin-bottom:14px;color:var(--ks-red)">' +
              'Cannot publish: ' + kh(conflicts.length) + ' hard conflict' + (conflicts.length === 1 ? '' : 's') + ' exist. Please resolve conflicts before publishing.' +
            '</div>' : '') +
          '<div style="display:flex;justify-content:flex-end;gap:8px">' +
            '<button class="ks-btn" data-act="modal-close">Cancel</button>' +
            '<button class="ks-btn primary" data-act="execute-publish" ' +
              ' style="background:#137A45;border-color:#137A45">Publish Now</button>' +
          '</div>' +
        '</div></div></div>';
    }

    // 3a. Submit Draft for Admin Approval Modal (Principal Workflow)
    if (m.type === 'submit-approval') {
      var conflicts = E.conflicts().filter(function (c) { return c.severity === 'error'; });
      var canSubmit = conflicts.length === 0;
      var st = E.stats();
      var inst = ctx.state.institution || {};
      var today = new Date().toISOString().slice(0, 10);
      var studentsAffected = (ctx.state.classes || []).reduce(function (sum, c) {
        return sum + (parseInt(c.student_count, 10) || 0);
      }, 0);

      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:540px">' +
        '<div class="ks-modal-head">' +
          '<div class="ks-modal-title flex items-center gap-2"><span class="material-symbols-outlined text-[#176B45] text-[20px]">assignment_turned_in</span> Submit Timetable Draft for Approval</div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[16px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body">' +
          '<p style="font-size:13px;line-height:1.5;color:var(--ks-muted);margin-bottom:14px">' +
            'Your draft schedule will be submitted to the School Administration for formal review and publishing. Once approved by the Admin, the schedule will go live for all faculty and students.' +
          '</p>' +
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px;font-size:12px">' +
            '<div class="ks-diff-stat"><div class="v">' + esc((ctx.state.classes || []).length) + '</div><div class="l">Classes Included</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + esc((ctx.state.teachers || []).length) + '</div><div class="l">Faculty Allocated</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + kh(st.placed || 0) + '</div><div class="l">Placed Periods</div></div>' +
            '<div class="ks-diff-stat"><div class="v">' + kh(st.unassigned || 0) + '</div><div class="l">Unassigned Periods</div></div>' +
          '</div>' +
          (canSubmit ?
            '<div class="ks-hint" style="background:#E8F3ED;border:1px solid #BEE1CE;border-radius:8px;padding:10px 12px;margin-bottom:14px;color:var(--ks-green)">' +
              '<span class="material-symbols-outlined text-[16px] inline-block align-middle mr-1">check_circle</span>' +
              '<span>Zero blocking conflicts detected. Draft is ready for administrative review.</span>' +
            '</div>' :
            '<div class="ks-hint" style="background:#FFECEB;border:1px solid #FFC9C6;border-radius:8px;padding:10px 12px;margin-bottom:14px;color:var(--ks-red)">' +
              '<span class="material-symbols-outlined text-[16px] inline-block align-middle mr-1">error</span>' +
              '<span>Cannot submit: ' + kh(conflicts.length) + ' schedule conflict' + (conflicts.length === 1 ? '' : 's') + ' must be resolved first.</span>' +
            '</div>') +
          '<div style="margin-bottom:12px">' +
            '<label for="ks-submit-note" style="display:block;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--ks-muted);margin-bottom:4px">Submission Note to Administration</label>' +
            '<textarea id="ks-submit-note" rows="2" placeholder="e.g. Completed Term 1 schedule with updated Science lab period allocations and optimized teacher workload." ' +
              'style="border:1px solid var(--ks-border);border-radius:10px;padding:8px 10px;font-size:12px;width:100%;background:var(--ks-surface);color:var(--ks-text);resize:none"></textarea>' +
          '</div>' +
          '<div style="display:flex;justify-content:flex-end;gap:8px">' +
            '<button class="ks-btn" data-act="modal-close">Cancel</button>' +
            '<button class="ks-btn primary" data-act="execute-submit-approval" ' +
              (canSubmit ? '' : 'disabled ') +
              ' style="background:#176B45;border-color:#176B45">' +
              '<span class="material-symbols-outlined text-[14px] mr-1">send</span> Submit for Approval</button>' +
          '</div>' +
        '</div></div></div>';
    }

    // 3b. Draft vs Published diff modal
    if (m.type === 'publication-diff') {
      var diff = m.diff || { has_published: false, changed: 0, changes: [] };
      var kindLabel = { added: 'Added', removed: 'Removed', modified: 'Changed' };
      var kindTone = { added: 'var(--ks-green)', removed: 'var(--ks-red)', modified: '#A9570B' };
      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:600px">' +
        '<div class="ks-modal-head">' +
          '<div class="ks-modal-title">Draft vs Published (v' + kh(diff.published_version || 1) + ')</div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body ks-scroll" style="max-height:60vh;font-size:12.5px">' +
          (!diff.has_published
            ? '<div class="ks-empty">Nothing published yet — the whole draft will become version 1.</div>'
            : (diff.changed === 0
              ? '<div class="ks-empty">The draft matches the published version exactly.</div>'
              : '<div style="margin-bottom:10px;color:var(--ks-muted)">' + kh(diff.changed) + ' change' + (diff.changed === 1 ? '' : 's') +
                ' · ' + kh(diff.added) + ' added · ' + kh(diff.modified) + ' changed · ' + kh(diff.removed) + ' removed</div>' +
                diff.changes.slice(0, 60).map(function (c) {
                  var parts = (c.key || '').split('|');
                  return '<div style="display:flex;gap:10px;align-items:center;padding:7px 0;border-bottom:1px solid var(--ks-border-soft)">' +
                    '<span style="color:' + kindTone[c.kind] + ';min-width:70px">' + (kindLabel[c.kind] || c.kind) + '</span>' +
                    '<span style="min-width:150px">' + esc(D.toEnDay(parts[0]) || parts[0]) + ' · ' + esc(D.toEnClass(parts[3] || '')) + ' · P' + esc(parts[2] || '') + '</span>' +
                    '<span style="color:var(--ks-muted)">' +
                      (c.kind === 'removed'
                        ? esc((c.published || {}).subject_id || '')
                        : esc((c.draft || {}).subject_id || '') + ' → ' + esc((c.draft || {}).teacher_id || '')) +
                    '</span></div>';
                }).join(''))) +
          '<div style="text-align:right;margin-top:14px"><button class="ks-btn" data-act="modal-close">Close</button></div>' +
        '</div></div></div>';
    }

    // 3c. Publication history & restore modal
    if (m.type === 'publication-history') {
      var hist = m.history || [];
      var currentV = (E.get().published || {}).version || 0;
      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:600px">' +
        '<div class="ks-modal-head">' +
          '<div class="ks-modal-title">Publication History</div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body ks-scroll" style="max-height:60vh;font-size:12.5px">' +
          (hist.length === 0
            ? '<div class="ks-empty">No publications yet. The published timetable will appear here with full audit history.</div>'
            : hist.map(function (h) {
                return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:9px 0;border-bottom:1px solid var(--ks-border-soft)">' +
                  '<span class="ks-tag">v' + kh(h.version) + '</span>' +
                  '<span>' + (h.action === 'rollback' ? 'Rollback' : 'Publish') +
                    (h.restored_from ? ' (from v' + kh(h.restored_from) + ')' : '') + '</span>' +
                  '<span style="color:var(--ks-muted)">' + esc(h.published_at || '') + ' · by ' + esc(h.published_by || '') +
                    (h.effective_from ? ' · effective ' + esc(h.effective_from) : '') + '</span>' +
                  '<span style="color:var(--ks-muted)">' + kh(h.placed || 0) + ' placed · ' + kh(h.unassigned || 0) + ' unscheduled</span>' +
                  (h.version === currentV
                    ? '<span class="ks-badge ok" style="margin-left:auto">Live version</span>'
                    : '<button class="ks-btn sm" style="margin-left:auto" data-act="restore-version" data-id="' + esc(h.version) + '">Restore</button>') +
                  '</div>';
              }).join('')) +
          '<div style="text-align:right;margin-top:14px"><button class="ks-btn" data-act="modal-close">Close</button></div>' +
        '</div></div></div>';
    }

    // 4. Conflicts List Modal
    if (m.type === 'conflicts') {
      var allConflicts = E.conflicts();
      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:560px">' +
        '<div class="ks-modal-head">' +
          '<div class="ks-modal-title">Timetable Conflicts (' + kh(allConflicts.length) + ')</div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body ks-scroll" style="max-height:60vh">' +
          (allConflicts.length ? allConflicts.map(function (c) {
            var msg = c.message_en || c.message_kh;
            return '<div class="ks-conflict-item">' +
              '<span class="ico ' + (c.severity === 'error' ? 'bad' : 'warn') + '">●</span>' +
              '<div><span style="font-weight:500">' + esc(msg) + '</span><br><small style="color:var(--ks-muted)">' + esc(c.key || '') + '</small></div>' +
            '</div>';
          }).join('') : '<div class="ks-empty">Zero timetable conflicts</div>') +
        '</div></div></div>';
    }

    // 5. Excel Copy/Paste Help Modal
    if (m.type === 'paste-help') {
      return '<div class="ks-backdrop" data-act="modal-backdrop"><div class="ks-modal" style="max-width:540px">' +
        '<div class="ks-modal-head">' +
          '<div class="ks-modal-title">How to Copy & Paste from Excel / Google Sheets</div>' +
          '<button class="ks-close" data-act="modal-close"><span class="material-symbols-outlined text-[14px]">close</span></button>' +
        '</div>' +
        '<div class="ks-modal-body" style="font-size:13px;line-height:1.6">' +
          '<p>1. Open your <span class="font-medium">Microsoft Excel</span> or <span class="font-medium">Google Sheets</span> document.</p>' +
          '<p>2. Select the teacher data rows and press <span class="font-medium">Ctrl+C</span> (Copy).</p>' +
          '<p>3. Return to this page, click the target cell in the spreadsheet, and press <span class="font-medium">Ctrl+V</span> (Paste).</p>' +
          '<p>4. The system automatically parses tab-separated columns and preserves Khmer Unicode names accurately.</p>' +
          '<div style="text-align:right;margin-top:14px"><button class="ks-btn primary" data-act="modal-close">Got It</button></div>' +
        '</div></div></div>';
    }

    return '';
  }

  function toast(__a, __b) {
  /* Shared NGIS operation-feedback engine (ui-states.js) — single
     implementation across all portals; no page-local toast UI anymore. */
  if (!(window.NGISUI && window.NGISUI.toast)) {
    if (window.console) console.warn('toast unavailable:', __a);
    return null;
  }
  var __k = __b;
  if (__b === true || __b === 'error' || __b === 'danger' || __b === 'fail' || __b === 'isError') __k = 'error';
  else if (__b === 'warning' || __b === 'warn') __k = 'warning';
  else if (__b === 'info') __k = 'info';
  else if (__b === 'loading') __k = 'loading';
  else if (__b === false || __b === undefined || __b === null || __b === 'success' || __b === 'ok' || __b === 'done') __k = 'success';
  else __k = 'info';
  return window.NGISUI.toast.show(__k, String(__a));
}

  /* ── Event delegation ─────────────────────────────────────────────────── */

  function onClick(e) {
    var target = e.target.closest('[data-act]');
    if (!target || !root.contains(target)) return;
    var act = target.dataset.act, id = target.dataset.id, key = target.dataset.key;
    if (act === 'modal-backdrop' && e.target !== target) return;

    switch (act) {
      /* Principal ZIP 4 renderer interactions */
      case 'zip-wizard-class':
        local.selectedClass = id;
        local.zipWizardPage = 1;
        persistUI();
        render();
        break;
      case 'zip-wizard-page':
        local.zipWizardPage = parseInt(id, 10) || 1;
        render();
        break;
      case 'zip-wizard-tab':
        local.zipWizardTab = id;
        render();
        break;
      case 'zip-teacher-filter':
        if (local.modal && local.modal.type === 'teacher') {
          local.modal.zipFilter = target.dataset.filter || 'all';
          render();
        }
        break;
      case 'zip-select-teacher':
        if (local.modal && local.modal.type === 'teacher') {
          local.modal.selectedTeacherId = id;
          render();
        }
        break;
      case 'zip-wizard-view': {
        var zSub = (ctx.state.subjects || []).filter(function (s) { return s.id === target.dataset.sid; })[0] || {};
        var zAsg = (ctx.state.assignments || []).filter(function (a) { return a.class_id === target.dataset.cid && a.subject_id === target.dataset.sid; })[0] || {};
        var zTchr = (ctx.state.teachers || []).filter(function (t) { return t.id === zAsg.teacher_id; })[0] || {};
        local.modal = { type: 'zip-wizard-view', cid: target.dataset.cid, sid: target.dataset.sid, tid: zAsg.teacher_id,
          subject: zSub.name_en || D.toEnSubject(zSub.name_kh), kh: zSub.name_kh || '',
          teacher: zipTeacherName(zTchr), code: zTchr.code || '',
          hours: zAsg.lessons || zSub.lessons_per_week || 2,
          used: ((E.teacherLoad ? E.teacherLoad() : {})[zTchr.id]) || 0,
          target: zTchr.target || 17 };
        render();
        break;
      }
      case 'zip-wizard-menu': {
        var mCid = target.dataset.cid, mSid = target.dataset.sid;
        var mA = (ctx.state.assignments || []).filter(function (a) { return a.class_id === mCid && a.subject_id === mSid; })[0] || {};
        if (global.NGIS_MENU && typeof global.NGIS_MENU.open === 'function') {
          global.NGIS_MENU.open({
            trigger: target,
            title: 'Subject Actions',
            items: [
              { value: 'view', label: 'View Details', icon: 'view', onClick: function () {
                  local.modal = { type: 'zip-wizard-view', cid: mCid, sid: mSid, tid: mA.teacher_id,
                    subject: ((ctx.state.subjects || []).filter(function (s) { return s.id === mSid; })[0] || {}).name_en || 'Subject',
                    kh: ((ctx.state.subjects || []).filter(function (s) { return s.id === mSid; })[0] || {}).name_kh || '',
                    teacher: zipTeacherName((ctx.state.teachers || []).filter(function (t) { return t.id === mA.teacher_id; })[0] || {}),
                    code: ((ctx.state.teachers || []).filter(function (t) { return t.id === mA.teacher_id; })[0] || {}).code || '',
                    hours: mA.lessons || 2,
                    used: ((E.teacherLoad ? E.teacherLoad() : {})[mA.teacher_id]) || 0,
                    target: ((ctx.state.teachers || []).filter(function (t) { return t.id === mA.teacher_id; })[0] || {}).target || 17 };
                  render();
                } },
              { value: 'reassign', label: 'Reassign Teacher', icon: 'swapHorizontal', onClick: function () {
                  local.modal = { type: 'change-instructor', classId: mCid, subjectId: mSid, currentTeacherId: mA.teacher_id };
                  render();
                } },
              { divider: true },
              { value: 'remove', label: 'Remove Subject', icon: 'delete', danger: true, onClick: function () { zipConfirmClear(mCid, mSid); } }
            ]
          });
        }
        break;
      }
      case 'zip-ov-filter':
        local.zipOvFilter = id;
        render();
        break;
      case 'zip-mob-filter':
        local.zipMobSlotFilter = id;
        render();
        break;
      case 'zip-cell-view': {
        var cvCell = ctx.grid[key];
        if (cvCell) {
          local.modal = { type: 'quick-editor', key: key, cell: cvCell };
          local.targetKey = key;
          render();
        } else {
          openTeacherModal(key, 'sub_K', null);
        }
        break;
      }
      case 'zip-cell-menu': {
        var cmCell = ctx.grid[key];
        var cmTitle = cmCell ? (formatKhmerSubjectName(cmCell.subject_name || cmCell.short_name) + ' Actions') : 'Open Slot Actions';
        if (global.NGIS_MENU && typeof global.NGIS_MENU.open === 'function') {
          global.NGIS_MENU.open({
            trigger: target,
            title: cmTitle,
            items: cmCell ? [
              { value: 'view', label: 'View / Edit Lesson', icon: 'view', onClick: function () {
                  local.modal = { type: 'quick-editor', key: key, cell: cmCell };
                  local.targetKey = key;
                  render();
                } },
              { divider: true },
              { value: 'remove', label: 'Remove Period', icon: 'delete', danger: true, onClick: function () {
                  E.clearCell(key);
                  toast('Removed period from timetable. (Ctrl+Z to undo)', 'info');
                } }
            ] : [
              { value: 'assign', label: 'Assign Lesson', icon: 'add', onClick: function () { openTeacherModal(key, 'sub_K', null); } }
            ]
          });
        }
        break;
      }
      case 'undo': E.undo(); toast('↶ Undone'); break;
      case 'redo': E.redo(); toast('↷ Redone'); break;
      case 'history': local.modal = { type: 'history' }; render(); break;
      case 'save': E.flushSave().then(function () { toast('Changes saved', 'success'); }); break;
      case 'modal-close': local.modal = null; render(); break;
      case 'modal-backdrop': local.modal = null; render(); break;
      case 'conflicts': local.modal = { type: 'conflicts' }; render(); break;
      case 'show-paste-help': local.modal = { type: 'paste-help' }; render(); break;
      case 'toggle-class-setup-rows': local.classSetupExpanded = !local.classSetupExpanded; render(); break;

      // Data Entry tabs
      case 'set-datatab': local.dataTab = id; render(); break;
      case 'set-grade': local.selectedGrade = parseInt(id, 10); render(); break;
      case 'set-class-config': local.selectedClass = id; render(); break;

      // Spreadsheet actions
      case 'add-teacher-row': {
        var state = ctx.state;
        var nextNum = state.teachers.length + 1;
        state.teachers.push({
          id: 't_new_' + Date.now(),
          code: 'T' + nextNum,
          name_kh: 'New Teacher ' + nextNum,
          name_en: 'New Teacher ' + nextNum,
          gender: 'Male',
          phone: '',
          position: 'Teacher',
          category: 'Civil Servant',
          rank: 'Senior Teacher',
          specialization: 'General',
          subject_id: 'sub_K',
          target: 17,
          max_daily: 5,
          employee_id: 'EMP-' + (2000 + nextNum),
          start_year: 2024,
          notes: '',
          shifts: ['ព្រឹក', 'រសៀល'],
          unavailable_slots: []
        });
        E.commit('Add teacher row', function () {});
        toast('＋ Added new teacher row', 'success');
        break;
      }
      case 'copy-teachers-clipboard': {
        var cols = D.TEACHER_SPREADSHEET_COLUMNS;
        var matrix = [cols.map(function (c) { return c.en; })];
        ctx.state.teachers.forEach(function (t, i) {
          matrix.push(cols.map(function (c) {
            return c.key === 'no' ? (i + 1) : (t[c.key] != null ? t[c.key] : '');
          }));
        });
        var tsv = D.formatClipboardTable(matrix);
        navigator.clipboard.writeText(tsv).then(function () {
          toast('Copied all teacher data as TSV/Excel', 'success');
        });
        break;
      }
      case 'reset-teachers-data':
        confirmModal({
          title: 'Reset teacher data?',
          description: 'Restore default faculty timetable data for this workspace.',
          consequence: 'Unsaved custom teacher edits in the active session will be lost.',
          confirmLabel: 'Reset data',
          isDestructive: true
        }, function () {
          E.reset();
          toast('Data reset', 'success');
        });
        break;
      case 'save-teachers-spreadsheet':
        E.flushSave().then(function () { toast('Saved teacher spreadsheet', 'success'); });
        break;

      // Teacher Unavailability Matrix Toggle
      case 'toggle-unavail': {
        var tid = target.dataset.tid, slot = target.dataset.slot;
        var tc = ctx.state.teachers.filter(function (x) { return x.id === tid; })[0];
        if (tc) {
          tc.unavailable_slots = tc.unavailable_slots || [];
          var idxU = tc.unavailable_slots.indexOf(slot);
          if (idxU !== -1) tc.unavailable_slots.splice(idxU, 1);
          else tc.unavailable_slots.push(slot);
          E.commit('Toggle unavailability for ' + tc.code, function () {});
          render();
        }
        break;
      }

      // Step 2 Teacher Assignment
      case 'select-assign-teacher':
        local.selectedTeacherId = id;
        local.assignmentSubjectId = null;
        render(); break;
      case 'set-assign-subject':
        local.assignmentSubjectId = id;
        render(); break;
      case 'toggle-chip-assignment': {
        var cid = target.dataset.cid, sid = target.dataset.sid, tid = target.dataset.tid;
        var asg = ctx.state.assignments.filter(function (a) { return a.class_id === cid && a.subject_id === sid; })[0];
        if (asg && asg.teacher_id === tid) {
          // Unassign
          E.commit('Unassign class ' + cid, function (s) {
            s.assignments = s.assignments.filter(function (a) { return !(a.class_id === cid && a.subject_id === sid); });
          });
          toast('Unassigned class ' + D.toEnClass(cid));
        } else {
          // Assign
          E.commit('Assign teacher for class ' + cid, function (s) {
            var sub = (E.index().subjects || {})[sid] || {};
            s.assignments = s.assignments.filter(function (a) { return !(a.class_id === cid && a.subject_id === sid); });
            s.assignments.push({
              id: 'asg_' + cid + '_' + sid + '_' + tid,
              class_id: cid, subject_id: sid, teacher_id: tid,
              lessons: sub.lessons_per_week || 2, shift: 'ព្រឹក'
            });
          });
          toast('Assigned teacher for class ' + D.toEnClass(cid), 'success');
        }
        break;
      }
      case 'prompt-replace-teacher': {
        local.modal = {
          type: 'replace-confirm',
          classId: target.dataset.cid,
          subjectId: target.dataset.sid,
          newTeacherId: target.dataset.newtid,
          oldTeacherId: target.dataset.oldtid
        };
        render();
        break;
      }
      case 'execute-replace-teacher': {
        var m = local.modal;
        var res = E.reassign(m.classId, m.subjectId, m.newTeacherId, m.oldTeacherId);
        local.modal = null;
        if (res.ok) {
          toast('Preserved ' + kh(res.preserved) + ' hrs · Displaced ' + kh(res.displaced) + ' hrs', 'success');
        } else {
          toast(res.error || 'Reassignment error', 'error');
        }
        render();
        break;
      }

      // Step 2 Modern Wizard Actions
      case 'select-wizard-class': {
        local.selectedClass = target.dataset.cid;
        local.wizardMobileTab = 'matrix';
        persistUI();
        render();
        break;
      }
      case 'wizard-mobile-tab': {
        local.wizardMobileTab = target.dataset.tab;
        persistUI();
        render();
        break;
      }
      case 'wizard-save': {
        E.flushSave().then(function () {
          toast('Changes saved', 'success');
        });
        break;
      }
      case 'wizard-print': {
        window.print();
        break;
      }
      case 'prompt-change-instructor': {
        local.modal = {
          type: 'change-instructor',
          classId: target.dataset.cid,
          subjectId: target.dataset.sid,
          currentTeacherId: target.dataset.tid
        };
        render();
        break;
      }
      case 'open-assign-modal': {
        local.modal = {
          type: 'assign-subject-cohort',
          classId: target.dataset.cid
        };
        render();
        break;
      }
      case 'clear-assignment': {
        var cid = target.dataset.cid, sid = target.dataset.sid;
        confirmModal({
          title: 'Clear subject assignment?',
          description: 'Remove this subject assignment from the class schedule.',
          consequence: 'Placed timetable periods for this subject in this class will also be removed.',
          confirmLabel: 'Clear assignment',
          isDestructive: true
        }, function () {
          E.commit('Clear assignment ' + cid + ' ' + sid, function (s) {
            s.assignments = s.assignments.filter(function (a) {
              return !(a.class_id === cid && a.subject_id === sid);
            });
            Object.keys(s.grid).forEach(function (k) {
              var cell = s.grid[k];
              if (cell && cell.class_id === cid && cell.subject_id === sid) {
                delete s.grid[k];
              }
            });
          });
          E.scheduleSave();
          toast('Subject assignment removed from cohort', 'info');
          render();
        });
        break;
      }
      case 'execute-assign-subject': {
        var cid = target.dataset.cid;
        var sid = document.getElementById('assignModalSubjectSelect') ? document.getElementById('assignModalSubjectSelect').value : null;
        var tid = document.getElementById('assignModalTeacherSelect') ? document.getElementById('assignModalTeacherSelect').value : null;
        if (!sid || !tid) {
          toast('Please select both subject and educator', 'error');
          break;
        }
        var sub = (ctx.state.subjects || []).filter(function (s) { return s.id === sid; })[0] || {};
        var hours = sub.lessons_per_week || 2;
        E.commit('Assign ' + sid + ' to ' + cid, function (s) {
          s.assignments = s.assignments.filter(function (a) { return !(a.class_id === cid && a.subject_id === sid); });
          s.assignments.push({
            id: 'asg_' + cid + '_' + sid + '_' + tid,
            class_id: cid,
            subject_id: sid,
            teacher_id: tid,
            lessons: hours,
            shift: 'ព្រឹក'
          });
        });
        E.scheduleSave();
        local.modal = null;
        toast('Assigned subject to cohort', 'success');
        render();
        break;
      }

      // Step 3 Timetable Builder
      case 'set-view-mode':
        local.viewMode = target.dataset.id || id;
        if (local.viewMode === 'school') { local.preview = true; }
        else { local.preview = false; }
        render();
        break;
      case 'set-class-cohort':
        local.selectedClass = id;
        local.viewMode = 'class';
        local.preview = false;
        persistUI();
        render();
        break;
      case 'set-mobile-day':
        local.selectedMobileDay = target.dataset.day || id;
        render();
        break;
      case 'save-draft':
        E.flushSave().then(function () {
          local.lastSavedAt = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
          render();
          toast('Draft saved to database', 'success');
        });
        break;
      case 'auto-schedule-current':
        if (local.viewMode === 'teacher') {
          var resT = E.autoAssign({ teacherId: local.selectedTeacherId });
          toast('Auto-scheduled ' + (resT.placed || 0) + ' periods for faculty', 'success');
        } else {
          var resC = E.autoAssign({ classId: local.selectedClass });
          toast('Auto-scheduled ' + (resC.placed || 0) + ' periods for Class ' + D.toEnClass(local.selectedClass), 'success');
        }
        break;
      case 'select-right-lesson':
        local.selectedChip = target.dataset.chipId || id;
        render();
        toast('Lesson selected. Tap any available slot in the timetable to place.', 'info');
        break;
      case 'find-slot': {
        var chipIdFind = target.dataset.chipId || id;
        var allChips = E.chips().concat(E.chipsForTeacher ? E.chipsForTeacher(local.selectedTeacherId) : []);
        var ch = allChips.filter(function (c) { return c.id === chipIdFind; })[0];
        if (!ch) {
          (ctx.state.classes || []).forEach(function (cls) {
            if (ch) return;
            var cc = E.chips(cls.id).filter(function (c) { return c.id === chipIdFind; })[0];
            if (cc) ch = cc;
          });
        }
        if (ch) {
          var days = ctx.state.settings.days;
          var periods = ctx.state.settings.periods;
          var foundKey = null;
          for (var d = 0; d < days.length && !foundKey; d++) {
            for (var p = 0; p < periods.length && !foundKey; p++) {
              var k = D.gridKey(days[d], periods[p].shift, periods[p].number, ch.class_id);
              if (!ctx.grid[k]) {
                var conf = E.validate(k, ch.subject_id, ch.teacher_id, false);
                var errs = conf.filter(function (c) { return c.severity === 'error'; });
                if (!errs.length) {
                  foundKey = k;
                }
              }
            }
          }
          if (foundKey) {
            local.highlightSlotKey = foundKey;
            local.selectedChip = ch.id;
            render();
            setTimeout(function () {
              var cellEl = document.querySelector('[data-key="' + foundKey + '"]');
              if (cellEl) cellEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }, 60);
            toast('Found available slot: ' + D.toEnDay(D.parseGridKey(foundKey).day) + ' Period ' + D.parseGridKey(foundKey).period, 'success');
          } else {
            toast('No conflict-free slots found for this assignment', 'warning');
          }
        }
        break;
      }
      case 'quick-edit-remove': {
        var kRem = target.dataset.key || (local.modal && local.modal.key);
        if (kRem) {
          E.clearCell(kRem);
          local.modal = null;
          local.targetKey = null;
          render();
          toast('Lesson removed and returned to remaining pool. (Ctrl+Z to undo)', 'info');
        }
        break;
      }
      case 'quick-edit-lock': {
        var kLock = target.dataset.key || (local.modal && local.modal.key);
        if (kLock && ctx.grid[kLock]) {
          E.commit('Toggle lock on slot', function (s) {
            if (s.grid[kLock]) s.grid[kLock].is_locked = !s.grid[kLock].is_locked;
          });
          local.modal = null;
          render();
          toast('Slot lock toggled', 'success');
        }
        break;
      }
      case 'quick-edit-move': {
        var kMove = target.dataset.key || (local.modal && local.modal.key);
        local.targetKey = kMove;
        local.isMoveMode = true;
        local.modal = null;
        render();
        toast('Move mode active. Tap any open slot or another lesson to swap.', 'info');
        break;
      }
      case 'quick-edit-save': {
        var kSave = target.dataset.key || (local.modal && local.modal.key);
        var roomSel = document.getElementById('quickEditRoomSelect');
        var tchrSel = document.getElementById('quickEditTeacherSelect');
        if (kSave && ctx.grid[kSave]) {
          var newRoom = roomSel ? roomSel.value : null;
          var newTchr = tchrSel ? tchrSel.value : null;
          E.commit('Update lesson room and faculty', function (s) {
            if (s.grid[kSave]) {
              if (newRoom) s.grid[kSave].room = newRoom;
              if (newTchr) s.grid[kSave].teacher_id = newTchr;
            }
          });
          local.modal = null;
          render();
          toast('Lesson details updated', 'success');
        }
        break;
      }
      case 'export':
        E.exportXlsx(target.dataset.type || 'all', local.selectedClass);
        toast('Timetable exported', 'success');
        break;
      case 'chip':
        local.selectedChip = local.selectedChip === id ? null : id;
        toast(local.selectedChip ? 'Lesson selected. Tap any timetable slot to place.' : 'Deselected');
        render();
        break;
      case 'cancel-move':
        local.targetKey = null;
        render();
        break;
      case 'delete-placed-lesson': {
        var delKey = id || key || local.targetKey;
        if (delKey) {
          E.clearCell(delKey);
          local.targetKey = null;
          toast('Removed period from timetable. (Ctrl+Z to undo)', 'info');
        }
        break;
      }
      case 'cell': {
        // 1. If a chip from unassigned strip or right rail is active: place it into this cell
        if (local.selectedChip) {
          var allChipsCell = E.chips().concat(E.chipsForTeacher ? E.chipsForTeacher(local.selectedTeacherId) : []);
          var chipToPlace = allChipsCell.filter(function (c) { return c.id === local.selectedChip; })[0];
          if (!chipToPlace) {
            (ctx.state.classes || []).forEach(function (cls) {
              if (chipToPlace) return;
              var cc = E.chips(cls.id).filter(function (c) { return c.id === local.selectedChip; })[0];
              if (cc) chipToPlace = cc;
            });
          }
          if (chipToPlace) {
            var partsP = D.parseGridKey(key);
            var effectiveKeyP = D.gridKey(partsP.day, partsP.shift, partsP.period, chipToPlace.class_id);
            var resP = E.setCell(effectiveKeyP, { subject_id: chipToPlace.subject_id, teacher_id: chipToPlace.teacher_id }, { replace: true, label: 'Place period in timetable' });
            if (!resP.ok) {
              var errP = resP.conflicts.filter(function (c) { return c.severity === 'error'; })[0];
              toast(errP ? (errP.message_en || errP.message_kh) : 'Cannot place lesson', 'error');
            } else {
              local.selectedChip = null;
              local.highlightSlotKey = null;
              toast('Scheduled lesson in timetable', 'success');
            }
            return;
          }
        }

        // 2. If move mode is explicitly active, move or swap!
        if (local.isMoveMode && local.targetKey && local.targetKey !== key && ctx.grid[local.targetKey]) {
          moveOrSwapLesson(local.targetKey, key);
          local.isMoveMode = false;
          return;
        }

        // 3. If this cell has a lesson: open Quick Lesson Editor popover!
        var existingCell = ctx.grid[key];
        if (existingCell) {
          local.modal = {
            type: 'quick-editor',
            key: key,
            cell: existingCell
          };
          local.targetKey = key;
          local.isMoveMode = false;
          render();
          return;
        }

        // 4. Empty cell clicked (and no chip selected): open candidate picker
        openTeacherModal(key, 'sub_K', null);
        break;
      }
      case 'candidate-pick': {
        var mPick = local.modal;
        var resPick = E.setCell(mPick.key, { subject_id: mPick.subjectId, teacher_id: id }, { replace: true, label: 'Pick teacher candidate' });
        if (!resPick.ok) {
          var errPick = resPick.conflicts.filter(function (c) { return c.severity === 'error'; })[0];
          toast(errPick ? (errPick.message_en || errPick.message_kh) : 'Placement error', 'error');
          return;
        }
        local.modal = null; local.targetKey = null; local.selectedChip = null;
        toast('Period scheduled', 'success');
        render();
        break;
      }
      case 'auto-assign': {
        var rAuto = E.autoAssign({});
        local.modal = null;
        toast('Placed ' + (rAuto.placed || 0) + ' / ' + (rAuto.requested || 0) + ' periods', 'success');
        break;
      }
      case 'fill-class': {
        var rf = E.autoAssign({ classId: id });
        toast('Placed ' + (rf.placed || 0) + ' periods for Class ' + D.toEnClass(clsMap(ctx.state)[id] || id), 'success');
        break;
      }
      case 'distribute-all': {
        var rDist = E.autoAssign({});
        toast('Distributed across all classes (' + (rDist.placed || 0) + ' placed)', 'success');
        break;
      }
      case 'preview-toggle':
        local.preview = !local.preview;
        render();
        break;
      case 'open-submit-approval-modal': {
        local.modal = { type: 'submit-approval' };
        render();
        break;
      }
      case 'open-publish-modal': {
        local.modal = { type: 'publish-confirm' };
        render();
        // Enrich the modal with live publication status (diff + history).
        E.publicationStatus().then(function (data) {
          if (local.modal && local.modal.type === 'publish-confirm') {
            local.modal.pub = { diff: data.diff, history: data.history };
            render();
          }
        }).catch(function () { /* modal still usable without enrichment */ });
        break;
      }
      case 'compare-publication': {
        local.modal = { type: 'publication-diff' };
        render();
        E.publicationDiff().then(function (diff) {
          if (local.modal && local.modal.type === 'publication-diff') {
            local.modal.diff = diff;
            render();
          }
        }).catch(function (err) { toast(err.message || 'Could not load diff', 'error'); });
        break;
      }
      case 'publication-history': {
        local.modal = { type: 'publication-history' };
        render();
        E.publicationStatus().then(function (data) {
          if (local.modal && local.modal.type === 'publication-history') {
            local.modal.history = data.history || [];
            render();
          }
        }).catch(function (err) { toast(err.message || 'Could not load history', 'error'); });
        break;
      }
      case 'restore-version': {
        var restoreV = parseInt(id, 10);
        if (!restoreV) return;
        confirmModal({
          title: 'Restore timetable v' + restoreV + '?',
          description: 'Switch live teacher and student portals back to timetable version ' + restoreV + '.',
          consequence: 'This creates a new rollback entry in the publication audit log.',
          confirmLabel: 'Restore v' + restoreV,
          isDestructive: true
        }, function () {
          E.rollback(restoreV, ROLE === 'principal' ? 'Principal' : 'Admin')
            .then(function (res) {
              local.modal = null;
              toast('Version ' + restoreV + ' restored as v' + res.published.version + ' — portals updated', 'success');
              render();
            })
            .catch(function (err) { toast(err.message || 'Rollback failed', 'error'); });
        });
        break;
      }
      case 'execute-publish': {
        var dateInput = document.getElementById('ks-publish-date');
        var noteInput = document.getElementById('ks-publish-note');
        var forceInput = document.getElementById('ks-publish-force');
        var unassignedNow = E.stats().unassigned || 0;
        if (unassignedNow > 0 && forceInput && !forceInput.checked) {
          toast('The timetable is incomplete — tick the confirmation box to publish anyway.', 'error');
          return;
        }
        E.publish(ROLE === 'principal' ? 'Principal' : 'Admin',
                  (noteInput && noteInput.value) || 'AY Official',
                  { effectiveFrom: (dateInput && dateInput.value) || null,
                    force: !!(forceInput && forceInput.checked) })
          .then(function (res) {
            local.modal = null;
            var aff = res.affected || {};
            toast('Timetable v' + (res.published.version || 1) + ' published — ' +
                  (aff.classes || 0) + ' classes, ' + (aff.teachers || 0) + ' teachers, ' +
                  (aff.students || 0) + ' students now see the live schedule', 'success');
            render();
          })
          .catch(function (err) {
            if (err && err.requiresConfirmation) {
              toast(err.message + ' (' + (err.unassigned || 0) + ' unscheduled) — tick the confirmation box', 'error');
            } else {
              toast(err.message || 'Publishing error', 'error');
            }
          });
        break;
      }
      case 'execute-submit-approval': {
        var subNoteInput = document.getElementById('ks-submit-note');
        var subNote = subNoteInput ? subNoteInput.value.trim() : '';
        E.submitForApproval(ROLE === 'principal' ? 'Dr. Ly Bunheng (Principal)' : 'Principal', subNote)
          .then(function (res) {
            local.modal = null;
            toast('Draft timetable successfully submitted for Admin approval!', 'success');
            render();
          })
          .catch(function (err) {
            toast(err.message || 'Submission failed', 'error');
          });
        break;
      }
      case 'subject-add': {
        SubjectForm.open(null, target);
        break;
      }
      case 'subject-lock':
        E.commit('Toggle lock', function (s) {
          s.subjects.forEach(function (x) { if (x.id === id) x.is_locked = !x.is_locked; });
        });
        break;
      case 'subject-delete':
        confirmModal({
          title: 'Delete subject?',
          description: 'Remove this subject and clear its assignments from the timetable.',
          consequence: 'All scheduled grid periods for this subject will be cleared.',
          confirmLabel: 'Delete subject',
          isDestructive: true
        }, function () {
          E.commit('Delete subject', function (s) {
            s.subjects = s.subjects.filter(function (x) { return x.id !== id; });
            s.assignments = s.assignments.filter(function (a) { return a.subject_id !== id; });
            Object.keys(s.grid).forEach(function (k) { if (s.grid[k].subject_id === id) delete s.grid[k]; });
          });
          toast('Subject deleted');
        });
        break;
    }
  }

  function onChange(e) {
    var target = e.target;
    var kind = target.dataset.change, id = target.dataset.id, key = target.dataset.key;
    var val = target.value;

    if (kind === 'class-select' || kind === 'wizard-class-select' || kind === 'builder-class-select') {
      local.selectedClass = val; persistUI(); render();
    } else if (kind === 'class-select-legacy') {
      local.selectedClass = val; persistUI(); render();
    } else if (kind === 'zip-wizard-pagesize') {
      local.zipWizardPageSize = parseInt(val, 10) || 5;
      local.zipWizardPage = 1;
      render();
    } else if (kind === 'builder-teacher-select') {
      local.selectedTeacherId = val; render();
    } else if (kind === 'assign-filter-sub') {
      local.teacherFilterSubject = val; render();
    } else if (kind === 'cell-edit') {
      var r = parseInt(target.dataset.row, 10);
      var c = target.dataset.key;
      var t = ctx.state.teachers[r];
      if (t) {
        t[c] = (c === 'target' || c === 'max_daily' || c === 'start_year') ? (parseInt(val, 10) || 0) : val;
        E.scheduleSave();
      }
    }
  }

  function onInput(e) {
    if (e.target.id === 'ks-candidate-search' && local.modal && local.modal.type === 'teacher') {
      local.modal.q = e.target.value;
      var list = document.getElementById('ks-candidate-list');
      if (list) list.innerHTML = candidateListHtml(local.modal);
      var cnt = document.getElementById('peZipTeacherCount');
      if (cnt) {
        var n = zipTeacherCandidates(local.modal).length;
        cnt.textContent = n + ' ' + (n === 1 ? 'teacher' : 'teachers');
      }
    } else if (e.target.dataset && e.target.dataset.change === 'assign-search-q') {
      local.teacherSearchQ = e.target.value;
      render();
    } else if (e.target.dataset && e.target.dataset.change === 'teacher-search-details') {
      local.teacherSearchQ = e.target.value;
      render();
    }
  }

  function openTeacherModal(key, subjectId, teacherId) {
    local.modal = { type: 'teacher', key: key, subjectId: subjectId, teacherId: teacherId, q: '', zipFilter: 'all', selectedTeacherId: null };
    local.targetKey = key;
    render();
    setTimeout(function () {
      var input = document.getElementById('ks-candidate-search');
      if (input) input.focus();
    }, 50);
  }

  function onPaste(e) {
    // Spreadsheet clipboard paste integration
    if (MODULE === 'records' && local.dataTab === 'teachers') {
      var text = (e.clipboardData || window.clipboardData).getData('text');
      if (!text) return;

      var matrix = D.parseClipboardTable(text);
      if (!matrix.length) return;

      e.preventDefault();
      var state = ctx.state;
      var teachers = state.teachers;
      var cols = D.TEACHER_SPREADSHEET_COLUMNS;
      var startRow = local.activeCell.row || 0;
      var startCol = local.activeCell.col || 1;

      // Expand rows if needed
      while (teachers.length < startRow + matrix.length) {
        var num = teachers.length + 1;
        teachers.push({
          id: 't_new_' + Date.now() + '_' + num,
          code: 'T' + num,
          name_kh: 'New Teacher ' + num,
          name_en: 'New Teacher ' + num,
          gender: 'Male',
          phone: '',
          position: 'Teacher',
          category: 'Civil Servant',
          rank: 'Senior Teacher',
          specialization: 'General',
          subject_id: 'sub_K',
          target: 17,
          max_daily: 5,
          employee_id: 'EMP-' + (2000 + num),
          start_year: 2024,
          notes: '',
          shifts: ['ព្រឹក', 'រសៀល'],
          unavailable_slots: []
        });
      }

      matrix.forEach(function (row, rOffset) {
        var tRow = teachers[startRow + rOffset];
        if (!tRow) return;

        row.forEach(function (val, cOffset) {
          var colIdx = startCol + cOffset;
          if (colIdx >= cols.length) return;
          var colDef = cols[colIdx];
          if (colDef.readOnly) return;

          if (colDef.type === 'number') {
            tRow[colDef.key] = parseInt(val, 10) || 0;
          } else {
            tRow[colDef.key] = val;
          }
        });
      });

      E.commit('Paste Excel rows into teachers table', function () {});
      toast('Imported ' + kh(matrix.length) + ' rows into spreadsheet', 'success');
      render();
    }
  }

  function onKeydown(e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !/INPUT|TEXTAREA/.test(e.target.tagName)) {
      e.preventDefault();
      if (e.shiftKey) E.redo(); else E.undo();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y' && !/INPUT|TEXTAREA/.test(e.target.tagName)) {
      e.preventDefault(); E.redo();
    } else if (e.key === 'Escape') {
      if (local.modal) {
        local.modal = null;
        render();
      } else if (local.targetKey || local.selectedChip) {
        local.targetKey = null;
        local.selectedChip = null;
        render();
      }
    } else if ((e.key === 'Delete' || e.key === 'Backspace') && !/INPUT|TEXTAREA/.test(e.target.tagName)) {
      if (local.targetKey && ctx.grid[local.targetKey]) {
        e.preventDefault();
        var delKey = local.targetKey;
        E.clearCell(delKey);
        local.targetKey = null;
        toast('Removed period from timetable', 'info');
      }
    }
  }

  /* ── Main Render Dispatcher ───────────────────────────────────────────── */

  /* ==========================================================================
     PRINCIPAL ZIP 4 — Teacher Assignments (Soft Split View)
     Exact ZIP structure with live khmer-suite state and engine data-act hooks.
     ========================================================================== */
  function zipEsc(s) { return esc(s); }
  function zipTint(code) {
    var c = String(code || '').toUpperCase();
    if (c.indexOf('K') === 0) return 'var(--pe-warning-container)';
    if (c.indexOf('M') === 0) return '#E8F1F8';
    if (c.indexOf('EN') === 0 || c.indexOf('E') === 0) return 'var(--pe-primary-soft)';
    if (c.indexOf('P') === 0 || c.indexOf('C') === 0) return '#F3EEF8';
    if (c.indexOf('B') === 0 || c.indexOf('S') === 0) return 'var(--pe-surface-low)';
    return 'var(--pe-primary-soft)';
  }
  function zipSubjectCode(sub) {
    return String((sub && (sub.code || sub.short_name)) || 'SUB').replace(/^sub_/i, '').toUpperCase().slice(0, 2);
  }
  function zipTeacherName(t) {
    return (t && (t.name_en || D.toEnTeacher(t.name_kh) || t.name_kh || t.code)) || 'Teacher';
  }

  function wizardZipHtml() {
    var state = ctx.state;
    var classes = state.classes || [];
    var subjects = state.subjects || [];
    var teachers = state.teachers || [];
    var assignments = state.assignments || [];
    var load = (E.teacherLoad ? E.teacherLoad() : {}) || {};
    var curClass = classes.filter(function (c) { return c.id === local.selectedClass; })[0] || classes[0] || { id: 'class_7A', display: '7A' };
    var classDisplay = D.toEnClass(curClass.display || curClass.id);
    var gradeLabel = /^grade/i.test(classDisplay) ? classDisplay : ('Grade ' + classDisplay);
    var isAfternoon = (curClass.shift === 'រសៀល' || String(classDisplay).slice(-1) === 'B');
    var shiftName = isAfternoon ? 'Afternoon Shift' : 'Morning Shift';
    var roomClean = curClass.room ? D.toEnRoom(curClass.room).replace(/^Room\s+/i, '') : classDisplay;
    var roomName = 'Room ' + roomClean;
    var schoolDays = curClass.days || 6;
    var periodsPerDay = (state.settings && state.settings.periods || []).filter(function (p) { return p.shift === 'ព្រឹក'; }).length || 5;
    var classAssignments = assignments.filter(function (a) { return a.class_id === curClass.id; });
    var assignedHours = 0;
    classAssignments.forEach(function (a) { assignedHours += (a.lessons || 2); });
    var targetHours = 30;
    var diffHours = assignedHours - targetHours;
    var pct = Math.min(100, Math.round((assignedHours / targetHours) * 100));
    var hoursText = assignedHours + ' / ' + targetHours + ' hrs';
    var diffBadge = diffHours > 0 ? ('+' + diffHours + ' hrs') : (diffHours < 0 ? (diffHours + ' hrs') : 'Balanced');
    var diffTone = diffHours > 0 ? 'pe-xs-pill--warn' : 'pe-xs-pill--ok';
    var visible = classAssignments;
    var mobTab = local.zipWizardTab === 'workload' ? 'workload' : 'subjects';

    // Class switcher tabs
    var classTabs = classes.map(function (cls) {
      var disp = D.toEnClass(cls.display || cls.id);
      var active = cls.id === curClass.id;
      return '<button type="button" class="pe-ks-tab' + (active ? ' is-active' : '') + '" data-act="zip-wizard-class" data-id="' + esc(cls.id) + '">' +
        esc(/^grade/i.test(disp) ? disp : ('Grade ' + disp)) + '</button>';
    }).join('');
    var mobClassTabs = classes.map(function (cls) {
      var disp = D.toEnClass(cls.display || cls.id);
      var active = cls.id === curClass.id;
      return '<button type="button" class="pe-ks-tab' + (active ? ' is-active' : '') + '" data-act="zip-wizard-class" data-id="' + esc(cls.id) + '">' +
        esc(disp) + '</button>';
    }).join('');

    function zipLoadPill(used, target) {
      var rem = Math.max(0, target - used);
      var tone = rem <= 0 ? 'pe-xs-pill--warn' : 'pe-xs-pill--ok';
      var label = rem <= 0 ? 'Full' : (used <= Math.round(target * 0.75) ? 'Optimal' : 'Near Max');
      return '<span class="pe-xs-pill ' + tone + '">' + used + '/' + target + 'h · ' + label + '</span>';
    }
    function zipSubjectInfo(a) {
      var sub = subjects.filter(function (s) { return s.id === a.subject_id; })[0] || { code: 'SUB', name_en: 'Subject', name_kh: '' };
      var tchr = teachers.filter(function (t) { return t.id === a.teacher_id; })[0] || { code: '—', target: 17 };
      var used = load[tchr.id] || 0;
      var target = tchr.target || 17;
      return {
        sub: sub,
        tchr: tchr,
        used: used,
        target: target,
        code: zipSubjectCode(sub),
        nameEn: sub.name_en || D.toEnSubject(sub.name_kh),
        nameKh: sub.name_kh || '',
        tName: zipTeacherName(tchr),
        hrs: a.lessons || sub.lessons_per_week || 2
      };
    }

    // Desktop subject rows
    var deskRows = visible.map(function (a) {
      var z = zipSubjectInfo(a);
      return '<div class="pe-ks-subrow">' +
        '<div class="pe-ks-subleft">' +
          '<div class="pe-ks-code">' + esc(z.code) + '</div>' +
          '<div class="min-w-0">' +
            '<div class="pe-ks-subtitle">' + esc(z.nameEn) + (z.nameKh ? '<span>(' + esc(z.nameKh) + ')</span>' : '') + '</div>' +
            '<div class="pe-ks-teacher pe-avatar-cell" style="gap:6px">' + zipTeacherAvatar(z.tName).replace('width="40" height="40"', 'width="16" height="16"').replace('pe-avatar-img', 'pe-avatar-img pe-avatar-img--xs') + '<span>Teacher ' + esc(z.tchr.code) + ' (' + esc(z.tName) + ')</span></div>' +
          '</div>' +
        '</div>' +
        '<div class="pe-ks-subright">' +
          '<span class="pe-ks-hrs">' + z.hrs + ' hrs / wk</span>' +
          zipLoadPill(z.used, z.target) +
          '<button type="button" class="pe-xs-btn" data-act="prompt-change-instructor" data-cid="' + esc(curClass.id) + '" data-sid="' + esc(a.subject_id) + '" data-tid="' + esc(a.teacher_id) + '">Reassign</button>' +
          '<button type="button" class="pe-xs-ico" data-act="clear-assignment" data-cid="' + esc(curClass.id) + '" data-sid="' + esc(a.subject_id) + '" title="Remove subject" aria-label="Remove ' + esc(z.nameEn) + '"><span data-ngis-icon="delete" aria-hidden="true"></span></button>' +
        '</div>' +
      '</div>';
    }).join('');

    // Mobile subject cards
    var mobRows = visible.map(function (a) {
      var z = zipSubjectInfo(a);
      return '<div class="pe-ks-mob-sub">' +
        '<div class="pe-ks-mob-sub-top">' +
          '<div class="pe-ks-subleft">' +
            '<div class="pe-ks-code">' + esc(z.code) + '</div>' +
            '<div class="min-w-0">' +
              '<div class="pe-ks-subtitle">' + esc(z.nameEn) + (z.nameKh ? '<span>(' + esc(z.nameKh) + ')</span>' : '') + '</div>' +
              '<div class="pe-ks-teacher pe-avatar-cell" style="gap:6px">' + zipTeacherAvatar(z.tName).replace('width="40" height="40"', 'width="16" height="16"').replace('pe-avatar-img', 'pe-avatar-img pe-avatar-img--xs') + '<span>Teacher ' + esc(z.tchr.code) + ' (' + esc(z.tName) + ')</span></div>' +
            '</div>' +
          '</div>' +
          '<span class="pe-xs-pill">' + z.hrs + ' hrs/wk</span>' +
        '</div>' +
        '<div class="pe-ks-mob-sub-foot">' + zipLoadPill(z.used, z.target) +
          '<div style="display:flex;align-items:center;gap:2px;">' +
            '<button type="button" class="pe-xs-ico" data-act="zip-wizard-view" data-cid="' + esc(curClass.id) + '" data-sid="' + esc(a.subject_id) + '" aria-label="View ' + esc(z.nameEn) + '"><span data-ngis-icon="view" aria-hidden="true"></span></button>' +
            '<button type="button" class="pe-xs-ico" data-act="zip-wizard-menu" data-cid="' + esc(curClass.id) + '" data-sid="' + esc(a.subject_id) + '" aria-label="Actions for ' + esc(z.nameEn) + '"><span data-ngis-icon="more" aria-hidden="true"></span></button>' +
          '</div>' +
        '</div>' +
      '</div>';
    }).join('');

    var pagerHtml = '';

    // Teacher workload list (desktop copy uses ZIP/faculty IDs so attachWizardInteractions works)
    function workloadRowsHtml(sfx) {
      return teachers.map(function (t) {
        var used = load[t.id] || 0;
        var target = t.target || 17;
        var rem = Math.max(0, target - used);
        var p = Math.min(100, Math.round((used / target) * 100));
        var nm = (t.code || 'TR') + ' — ' + zipTeacherName(t);
        return '<div class="pe-ks-loaditem faculty-card" data-name="' + esc((nm + ' ' + (t.code || '')).toLowerCase()) + '">' +
          '<div class="pe-ks-loadtop"><span class="pe-ks-loadname pe-avatar-cell" style="gap:8px">' + zipTeacherAvatar(zipTeacherName(t)).replace('width="40" height="40"', 'width="24" height="24"').replace('pe-avatar-img', 'pe-avatar-img pe-avatar-img--sm') + '<span>' + esc(nm) + '</span></span>' + zipLoadPill(used, target) + '</div>' +
          '<div class="pe-ks-loadmeta"><span>Assigned: ' + used + 'h · Remaining: ' + rem + 'h</span><span class="pe-mono">' + used + '/' + target + 'h</span></div>' +
          '<div class="pe-bar"><div class="pe-bar-fill" style="width:' + p + '%;background:' + (rem <= 0 ? 'var(--pe-on-warning-container)' : 'var(--pe-primary)') + ';"></div></div>' +
        '</div>';
      }).join('');
    }
    var workloadPanel = function (sfx, searchId, listId) {
      return '<div class="pe-ks-side">' +
        '<div class="pe-ks-side-head"><h3>Teacher Workload</h3><span>' + teachers.length + ' teachers</span></div>' +
        '<div class="pe-ks-search-wrap"><span data-ngis-icon="search" aria-hidden="true"></span>' +
        '<input id="' + searchId + '" type="search" placeholder="Search teacher or code..." aria-label="Search teacher workload"></div>' +
        '<div id="' + listId + '" class="pe-ks-loadlist">' + workloadRowsHtml(sfx) + '</div>' +
      '</div>';
    };

    // Available subjects
    var taken = {};
    classAssignments.forEach(function (a) { taken[a.subject_id] = true; });
    var available = subjects.filter(function (s) { return !taken[s.id]; });
    var availHtml = '<div class="pe-ks-side">' +
      '<div class="pe-ks-side-head"><h3>Available Subjects</h3><span class="pe-xs-pill">' + available.length + ' available</span></div>' +
      '<div class="pe-ks-chips">' + (available.length ? available.map(function (s) {
        return '<button type="button" class="pe-ks-chip" data-act="open-assign-modal" data-cid="' + esc(curClass.id) + '">+ ' + esc(s.name_en || D.toEnSubject(s.name_kh)) + '</button>';
      }).join('') : '<span style="font-size:12px;color:var(--pe-ink-variant)">All subjects assigned</span>') + '</div>' +
    '</div>';

    var actionProxies = '<button type="button" class="pe-hidden" data-act="wizard-save" aria-hidden="true" tabindex="-1"></button>';

    return actionProxies +
      /* Desktop segmented class switcher */
      '<div class="pe-dsk-only">' +
        '<div class="pe-ks-bar"><div class="pe-ks-tabs">' + classTabs + '</div>' +
          '<div class="pe-ks-bar-meta"><span>' + esc(roomName + ' · ' + shiftName + ' · ' + schoolDays + ' days') + '</span>' +
          '<span class="pe-meta-sep"></span><span class="pe-mono">' + esc(hoursText) + '</span></div>' +
        '</div>' +
        '<div class="pe-ks-split" style="margin-top:20px;">' +
          '<div class="pe-ks-col">' +
            '<div class="pe-ks-subhead"><h2>' + esc(gradeLabel + ' Subjects') + '</h2>' +
              '<button type="button" class="pe-xs-btn--soft" data-act="open-assign-modal" data-cid="' + esc(curClass.id) + '"><span data-ngis-icon="add" aria-hidden="true"></span>Assign Subject</button></div>' +
            (deskRows || '<div class="pe-ks-subrow" style="justify-content:center;color:var(--pe-ink-variant)">No subjects assigned yet.</div>') +
            pagerHtml +
          '</div>' +
          '<div class="pe-ks-col">' + workloadPanel('d', 'facultySearchInput', 'facultyCardsList') + availHtml + '</div>' +
        '</div>' +
      '</div>' +
      /* Mobile clean redesign */
      '<div class="pe-mob-only">' +
        '<div class="pe-ks-mob-strip">' + mobClassTabs + '</div>' +
        '<div class="pe-ks-mob-sum">' +
          '<div class="pe-ks-mob-sum-top"><div>' +
            '<div class="pe-ks-mob-sum-title">' + esc(gradeLabel + ' · ' + roomName) + '</div>' +
            '<div class="pe-ks-mob-sum-meta">' + esc(shiftName + ' · ' + schoolDays + ' days · ' + periodsPerDay + ' periods/day') + '</div>' +
          '</div><span class="pe-xs-pill ' + diffTone + '">' + esc(diffBadge) + '</span></div>' +
          '<div class="pe-bar"><div class="pe-bar-fill" style="width:' + pct + '%;"></div></div>' +
          '<div class="pe-ks-mob-sum-foot"><span>' + classAssignments.length + ' subjects · ' + classAssignments.length + ' teachers</span><span class="pe-mono">' + esc(hoursText) + '</span></div>' +
        '</div>' +
        '<div class="pe-ks-viewswitch">' +
          '<button type="button" class="' + (mobTab === 'subjects' ? 'is-active' : '') + '" data-act="zip-wizard-tab" data-id="subjects">Class Subjects</button>' +
          '<button type="button" class="' + (mobTab === 'workload' ? 'is-active' : '') + '" data-act="zip-wizard-tab" data-id="workload">Teacher Workload</button>' +
        '</div>' +
        '<div class="pe-ks-col' + (mobTab === 'workload' ? ' pe-hidden' : '') + '">' +
          '<div class="pe-ks-subhead"><h2>' + esc(gradeLabel + ' Subjects') + '</h2>' +
            '<button type="button" class="pe-xs-btn--soft" data-act="open-assign-modal" data-cid="' + esc(curClass.id) + '"><span data-ngis-icon="add" aria-hidden="true"></span>Assign Subject</button></div>' +
          (mobRows || '<div class="pe-ks-mob-sub" style="color:var(--pe-ink-variant)">No subjects assigned yet.</div>') +
          pagerHtml + availHtml +
        '</div>' +
        '<div class="pe-ks-col' + (mobTab === 'subjects' ? ' pe-hidden' : '') + '">' +
          workloadPanel('m', 'facultySearchInputMob', 'facultyCardsListMob') +
        '</div>' +
      '</div>';
  }

  /* ==========================================================================
     PRINCIPAL ZIP 4 — Timetable Builder (Clean Redesign)
     ========================================================================== */
  function builderZipHtml() {
    var state = ctx.state;
    var stats = ctx.stats || E.statistics();
    var days = (state.settings && state.settings.days) || D.DAYS.slice();
    var periods = (state.settings && state.settings.periods) || [];
    var morning = periods.filter(function (p) { return p.shift === 'ព្រឹក'; });
    var afternoon = periods.filter(function (p) { return p.shift === 'រសៀល'; });
    if (!morning.length) morning = periods.slice(0, 5);
    if (!afternoon.length) afternoon = periods.slice(5, 10);
    var curClass = state.classes.filter(function (c) { return c.id === local.selectedClass; })[0] || state.classes[0] || { id: 'class_7A', display: '7A' };
    var curTeacher = state.teachers.filter(function (t) { return t.id === local.selectedTeacherId; })[0] || state.teachers[0] || { id: 't_K1', code: 'K1' };
    var classDisplay = D.toEnClass(curClass.display || curClass.id);
    var teacherName = zipTeacherName(curTeacher);
    var isTeacherView = local.viewMode === 'teacher';
    var isSchoolView = local.viewMode === 'school' || local.preview;
    var conflicts = stats.conflicts || 0;
    var conflictNote = conflicts ? (conflicts + ' conflicts') : 'Zero conflicts';
    var stripChips = isTeacherView ? (E.chipsForTeacher ? E.chipsForTeacher(curTeacher.id) : []) : (E.chips ? E.chips(curClass.id) : []);
    var remainingTotal = 0;
    (stripChips || []).forEach(function (c) { remainingTotal += (c.count || 0); });
    var pubState = (state.published && state.published.version) ? ('Published · v' + state.published.version) : 'Draft';
    var lastSaved = local.lastSavedAt ? ('Saved ' + local.lastSavedAt) : '';

    function zipGridCell(day, p, cellKey, cell) {
      var key = cellKey || D.gridKey(day, p.shift, p.number, curClass.id);
      if (cell) {
        var subName = formatKhmerSubjectName(cell.subject_name || cell.short_name);
        var tchrCode = cell.teacher_code || '';
        var clDisp = D.toEnClass(cell.class_display || (state.classes.filter(function (c) { return c.id === cell.class_id; })[0] || {}).display || cell.class_id || classDisplay);
        var tint = zipTint(cell.subject_id || cell.teacher_code);
        return '<td class="pe-ks-drop" data-cell-drop="' + esc(key) + '">' +
          '<button type="button" class="pe-ks-cell" style="background:' + tint + '" data-act="cell" data-key="' + esc(key) + '" draggable="true" data-drag-placed="' + esc(key) + '" title="' + esc(subName + ' · Click for Quick Editor') + '">' +
          '<strong>' + esc(subName) + '</strong><span>' + esc(clDisp + ' · ' + tchrCode) + '</span></button></td>';
      }
      return '<td class="pe-ks-drop" data-cell-drop="' + esc(key) + '">' +
        '<button type="button" class="pe-ks-cell pe-ks-cell--empty" data-act="cell" data-key="' + esc(key) + '">+ Assign</button></td>';
    }

    // Teacher-view slot lookup across all class grids
    var teacherSlot = {};
    if (isTeacherView) {
      Object.keys(ctx.grid || {}).forEach(function (k) {
        var c = ctx.grid[k];
        if (c && c.teacher_id === curTeacher.id) {
          var parts = D.parseGridKey(k);
          teacherSlot[parts.day + '|' + parts.shift + '|' + parts.period] = { key: k, cell: c };
        }
      });
    }
    function zipLookup(day, p) {
      if (isTeacherView) return teacherSlot[day + '|' + p.shift + '|' + p.number] || null;
      var k = D.gridKey(day, p.shift, p.number, curClass.id);
      return { key: k, cell: ctx.grid[k] || null };
    }
    function zipRowsHtml(list, isLastMorning) {
      return list.map(function (p) {
        var shiftLabel = D.toEnShift(p.shift);
        var cells = days.map(function (day) {
          var found = zipLookup(day, p);
          return zipGridCell(day, p, found ? found.key : null, found ? found.cell : null);
        }).join('');
        return '<tr><td class="pe-ks-time"><strong>' + esc(shiftLabel + ' ' + p.number) + '</strong>' + esc(p.start + '–' + p.end) + '</td>' + cells + '</tr>';
      }).join('');
    }
    var gridTable = '<div class="pe-ks-gridpanel"><div class="pe-ks-gridscroll"><table class="pe-ks-grid"><thead><tr><th>Time</th>' +
      days.map(function (d) { return '<th>' + esc(D.toEnDay(d)) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      zipRowsHtml(morning, true) +
      '<tr class="pe-ks-break"><td colspan="' + (days.length + 1) + '">11:10–13:00 · Lunch &amp; Midday Break</td></tr>' +
      zipRowsHtml(afternoon, false) +
      '</tbody></table></div></div>';

    // Chips strip
    var chipsHtml = (stripChips && stripChips.length)
      ? stripChips.map(function (c) {
          var sel = local.selectedChip === c.id;
          var cl = D.toEnClass(c.class_display || (state.classes.filter(function (x) { return x.id === c.class_id; })[0] || {}).display || c.class_id || classDisplay);
          var sub = formatKhmerSubjectName(c.short_name || D.toEnSubject(c.subject_name));
          return '<button type="button" class="pe-ks-chip pe-ks-chip--warn' + (sel ? ' is-selected' : '') + '" data-act="chip" data-id="' + esc(c.id) + '" draggable="true" data-drag-chip="' + esc(c.id) + '">' +
            esc(cl + ' · ' + sub + ' · ' + (c.teacher_code || '')) + ' (' + (c.count || 0) + ')</button>';
        }).join('')
      : '<span style="font-size:12px;color:var(--pe-primary);font-weight:500;">All lessons scheduled · Zero conflicts</span>';

    // Overview (master matrix)
    var ovFilter = local.zipOvFilter || 'all';
    var ovRows = state.classes.map(function (cls) {
      var placed = 0;
      days.forEach(function (d) {
        morning.concat(afternoon).forEach(function (p) {
          var k = D.gridKey(d, p.shift, p.number, cls.id);
          if (ctx.grid[k]) placed++;
        });
      });
      return { cls: cls, disp: D.toEnClass(cls.display || cls.id), placed: placed };
    }).filter(function (r) {
      if (ovFilter === 'scheduled') return r.placed >= 20;
      if (ovFilter === 'partial') return r.placed > 0 && r.placed < 20;
      return true;
    });
    var overviewHtml = '<div class="pe-ks-rembox">' +
      '<div class="pe-ks-remhead"><strong>School Master Preview Matrix</strong>' +
      '<button type="button" class="pe-xs-btn--primary" data-act="open-submit-approval-modal">Publish to Teacher &amp; Student</button></div>' +
      '<div class="pe-ks-chips">' +
        ['all', 'scheduled', 'partial'].map(function (f) {
          var lbl = { all: 'All', scheduled: 'Scheduled', partial: 'In Progress' }[f];
          return '<button type="button" class="pe-ks-chip' + (ovFilter === f ? ' is-selected' : '') + '" data-act="zip-ov-filter" data-id="' + f + '">' + lbl + '</button>';
        }).join('') +
      '</div>' +
      '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:4px;">' + ovRows.slice(0, 24).map(function (r) {
        return '<span class="pe-xs-pill">' + esc(r.disp) + ' · ' + r.placed + ' placed</span>';
      }).join('') + '</div></div>';

    // Desktop mode bar
    var modebar = '<div class="pe-ks-modebar"><div class="pe-ks-modelist">' +
      '<button type="button" class="pe-ks-modebtn' + (!isTeacherView && !isSchoolView ? ' is-active' : '') + '" data-act="set-view-mode" data-id="class">Class View</button>' +
      '<button type="button" class="pe-ks-modebtn' + (isTeacherView ? ' is-active' : '') + '" data-act="set-view-mode" data-id="teacher">Teacher View</button>' +
      '<button type="button" class="pe-ks-modebtn' + (isSchoolView ? ' is-active' : '') + '" data-act="set-view-mode" data-id="school">Overview</button>' +
      '<span style="width:1px;height:18px;background:var(--pe-border);margin:0 4px;"></span>' +
      (isTeacherView
        ? '<label class="pe-ks-selectwrap">Faculty:<select data-change="builder-teacher-select" aria-label="Select Faculty">' +
            state.teachers.map(function (t) {
              return '<option value="' + esc(t.id) + '"' + (t.id === curTeacher.id ? ' selected' : '') + '>' + esc((t.code || '') + ' — ' + zipTeacherName(t)) + '</option>';
            }).join('') + '</select></label>'
        : '<label class="pe-ks-selectwrap">Class:<select data-change="builder-class-select" aria-label="Select Class">' +
            state.classes.map(function (c) {
              return '<option value="' + esc(c.id) + '"' + (c.id === curClass.id ? ' selected' : '') + '>Class ' + esc(D.toEnClass(c.display || c.id)) + '</option>';
            }).join('') + '</select></label>') +
      '</div><div style="display:flex;align-items:center;gap:12px;font-size:12px;color:var(--pe-ink-variant);">' +
      '<span class="pe-xs-pill ' + (conflicts ? 'pe-xs-pill--warn' : 'pe-xs-pill--ok') + '">' + esc(conflictNote) + '</span>' +
      '<span class="pe-mono">' + esc(pubState) + '</span>' + (lastSaved ? '<span>' + esc(lastSaved) + '</span>' : '') + '</div></div>';

    // Mobile slots for selected day
    var mobDay = local.selectedMobileDay || days[0];
    if (days.indexOf(mobDay) === -1) mobDay = days[0];
    var mobFilter = local.zipMobSlotFilter || 'all';
    var mobQuery = (local.zipMobSlotQuery || '').toLowerCase();
    var allSlots = morning.concat(afternoon).map(function (p) {
      var found = zipLookup(mobDay, p);
      return {
        key: found ? found.key : D.gridKey(mobDay, p.shift, p.number, curClass.id),
        cell: found ? found.cell : null,
        label: D.toEnShift(p.shift) + ' ' + p.number,
        time: p.start + '–' + p.end,
        period: p.number
      };
    });
    var filteredSlots = allSlots.filter(function (s) {
      if (mobFilter === 'assigned' && !s.cell) return false;
      if (mobFilter === 'open' && s.cell) return false;
      if (mobQuery) {
        var hay = (s.cell ? (s.cell.subject_name || '') + ' ' + (s.cell.teacher_code || '') : 'open slot').toLowerCase();
        if (hay.indexOf(mobQuery) === -1 && s.time.indexOf(mobQuery) === -1) return false;
      }
      return true;
    });
    var mobSlotCards = filteredSlots.map(function (s) {
      if (s.cell) {
        var subName = formatKhmerSubjectName(s.cell.subject_name || s.cell.short_name);
        var cl = D.toEnClass(s.cell.class_display || classDisplay);
        return '<div class="pe-ks-slot"><div class="min-w-0">' +
          '<div class="pe-ks-slot-time">' + esc(s.time + ' · ' + s.label) + '</div>' +
          '<div class="pe-ks-slot-title">' + esc(subName) + '</div>' +
          '<div class="pe-ks-slot-meta">' + esc(cl + ' · ' + (s.cell.teacher_code || '')) + '</div></div>' +
          '<div style="display:flex;align-items:center;gap:2px;flex-shrink:0;">' +
          '<button type="button" class="pe-xs-ico" data-act="zip-cell-view" data-key="' + esc(s.key) + '" aria-label="View ' + esc(subName) + '"><span data-ngis-icon="view" aria-hidden="true"></span></button>' +
          '<button type="button" class="pe-xs-ico" data-act="zip-cell-menu" data-key="' + esc(s.key) + '" aria-label="Actions for ' + esc(subName) + '"><span data-ngis-icon="more" aria-hidden="true"></span></button>' +
          '</div></div>';
      }
      return '<div class="pe-ks-slot pe-ks-slot--open"><div class="min-w-0">' +
        '<div class="pe-ks-slot-time">' + esc(s.time + ' · ' + s.label) + '</div>' +
        '<div class="pe-ks-slot-title" style="color:var(--pe-ink-variant)">Open Slot</div></div>' +
        '<button type="button" class="pe-xs-btn--soft" data-act="cell" data-key="' + esc(s.key) + '">+ Assign</button></div>';
    }).join('') || '<div class="pe-ks-slot"><span style="font-size:12px;color:var(--pe-ink-variant)">No timetable slots match your search or filter.</span></div>';

    var actionProxies = '<button type="button" class="pe-hidden" data-act="save-draft" aria-hidden="true" tabindex="-1"></button>' +
      '<button type="button" class="pe-hidden" data-act="open-submit-approval-modal" aria-hidden="true" tabindex="-1"></button>';

    return actionProxies + '<div class="pe-ks">' +
      /* Desktop */
      '<div class="pe-dsk-only">' + modebar +
        '<div class="pe-ks-rembox"><div class="pe-ks-remhead"><strong>Remaining Lessons (' + remainingTotal + ')</strong>' +
        '<span style="font-size:12px;color:var(--pe-primary);font-weight:500;">' + esc(conflictNote) + '</span></div>' +
        '<div class="pe-ks-chips">' + chipsHtml + '</div></div>' +
        (isSchoolView ? overviewHtml : gridTable) +
      '</div>' +
      /* Mobile */
      '<div class="pe-mob-only">' +
        '<div class="pe-ks-modes3">' +
          '<button type="button" class="' + (!isTeacherView && !isSchoolView ? 'is-active' : '') + '" data-act="set-view-mode" data-id="class">Class View</button>' +
          '<button type="button" class="' + (isTeacherView ? 'is-active' : '') + '" data-act="set-view-mode" data-id="teacher">Teacher View</button>' +
          '<button type="button" class="' + (isSchoolView ? 'is-active' : '') + '" data-act="set-view-mode" data-id="school">Overview</button>' +
        '</div>' +
        (!isSchoolView ? (
          '<div class="pe-ks-days5" style="grid-template-columns:repeat(' + days.length + ',minmax(0,1fr));">' +
            days.map(function (d) {
              return '<button type="button" class="' + (d === mobDay ? 'is-active' : '') + '" data-act="set-mobile-day" data-day="' + esc(d) + '">' + esc(D.toEnDay(d, true) || D.toEnDay(d).slice(0, 3)) + '</button>';
            }).join('') +
          '</div>' +
          '<div class="pe-ks-rembox"><div class="pe-ks-remhead"><strong>Remaining Lessons (Tap to Assign)</strong>' +
            '<span style="font-size:12px;color:var(--pe-primary);font-weight:500;">' + esc(conflictNote) + '</span></div>' +
            '<div class="pe-ks-chips">' + chipsHtml + '</div></div>' +
          '<div class="pe-ks-col" style="gap:8px;">' +
            '<div class="pe-ks-search-wrap"><span data-ngis-icon="search" aria-hidden="true"></span>' +
            '<input id="zipMobSlotSearch" type="search" placeholder="Search subject or teacher..." aria-label="Search timetable slots" value="' + esc(local.zipMobSlotRaw || '') + '">' +
            '</div>' +
            '<div class="pe-ks-chips">' +
              ['all', 'assigned', 'open'].map(function (f) {
                var lbl = { all: 'All Slots', assigned: 'Assigned', open: 'Open' }[f];
                return '<button type="button" class="pe-ks-chip' + (mobFilter === f ? ' is-selected' : '') + '" data-act="zip-mob-filter" data-id="' + f + '">' + lbl + '</button>';
              }).join('') +
            '</div>' +
          '</div>' +
          '<div class="pe-ks-col" style="gap:10px;">' + mobSlotCards + '</div>'
        ) : (overviewHtml +
          '<div class="pe-ks-col" style="gap:10px;">' + ovRows.slice(0, 12).map(function (r) {
            return '<div class="pe-ks-slot"><div><div class="pe-ks-slot-title">' + esc(r.disp) + '</div><div class="pe-ks-slot-meta">' + r.placed + ' lessons placed</div></div>' +
              '<span class="pe-xs-pill">' + esc(r.placed >= 20 ? 'Scheduled' : (r.placed ? 'In Progress' : 'Unscheduled')) + '</span></div>';
          }).join('') + '</div>')) +
      '</div>' +
    '</div>';
  }

  function attachZipWizardInputs() {
    var s = document.getElementById('facultySearchInputMob');
    var l = document.getElementById('facultyCardsListMob');
    if (s && l) {
      s.oninput = function (e) {
        var q = (e.target.value || '').trim().toLowerCase();
        l.querySelectorAll('.faculty-card').forEach(function (card) {
          card.style.display = (!q || (card.dataset.name || '').indexOf(q) !== -1) ? '' : 'none';
        });
      };
    }
  }
  function attachZipBuilderInputs() {
    var s = document.getElementById('zipMobSlotSearch');
    if (s) {
      s.oninput = function (e) {
        var val = e.target.value || '';
        local.zipMobSlotRaw = val;
        local.zipMobSlotQuery = val.trim().toLowerCase();
        render();
        var again = document.getElementById('zipMobSlotSearch');
        if (again) { again.focus(); try { again.setSelectionRange(val.length, val.length); } catch (err) {} }
      };
    }
  }
  function zipConfirmClear(cid, sid) {
    confirmModal({
      title: 'Clear subject assignment?',
      description: 'Remove this subject assignment from the class schedule.',
      consequence: 'Placed timetable periods for this subject in this class will also be removed.',
      confirmLabel: 'Clear assignment',
      isDestructive: true
    }, function () {
      E.commit('Clear assignment ' + cid + ' ' + sid, function (st) {
        st.assignments = st.assignments.filter(function (a) {
          return !(a.class_id === cid && a.subject_id === sid);
        });
        Object.keys(st.grid).forEach(function (k) {
          var cell = st.grid[k];
          if (cell && cell.class_id === cid && cell.subject_id === sid) delete st.grid[k];
        });
      });
      toast('Subject assignment cleared', 'success');
    });
  }

  function render() {
    if (!root) return;
    ctx.state = (E.get ? E.get() : (E.state ? E.state() : {})) || {};
    ctx.stats = (E.stats ? E.stats() : (E.statistics ? E.statistics() : {})) || {};
    ctx.grid = (E.grid ? E.grid() : (E.gridView ? E.gridView() : {})) || {};
    ctx.undo = E.undoDepth();
    ctx.redo = E.redoDepth();
    ctx.saveStatus = E.saveStatus();

    var html = '<div class="ks">' + pageHeadHtml() + kpiHtml();

    if (MODULE === 'records') {
      root.innerHTML = recordsHtml() + modalHtml();
      return;
    } else if (MODULE === 'wizard') {
      root.innerHTML = (ROLE === 'principal' ? wizardZipHtml() : wizardHtml()) + modalHtml();
      attachWizardInteractions();
      if (ROLE === 'principal') attachZipWizardInputs();
      return;
    } else if (MODULE === 'builder') {
      root.innerHTML = (ROLE === 'principal' ? builderZipHtml() : builderHtml()) + modalHtml();
      attachBuilderInteractions();
      if (ROLE === 'principal') attachZipBuilderInputs();
      return;
    } else if (MODULE === 'viewer') {
      root.innerHTML = viewerHtml() + modalHtml();
      attachViewerInteractions();
      return;
    } else if (MODULE === 'subjects') {
      if (ROLE === 'admin' || ROLE === 'principal') {
        root.innerHTML = subjectsAdminHtml() + modalHtml();
        attachAdminSubjectInteractions();
        return;
      }
      html += subjectsHtml();
    }

    html += modalHtml() + '</div>';
    root.innerHTML = html;
  }

  function scheduleRender() {
    if (rafPending) return;
    rafPending = true;
    requestAnimationFrame(function () {
      rafPending = false;
      render();
    });
  }

  function boot() {
    root = document.getElementById('ks-root');
    if (!root) return;

    if (!document.getElementById('ks-suite-custom-style')) {
      var st = document.createElement('style');
      st.id = 'ks-suite-custom-style';
      st.textContent = [
        ".ks-timetable-grid { table-layout: fixed !important; width: 100% !important; border-collapse: collapse !important; }",
        ".ks-timetable-grid th { padding: 8px 4px !important; vertical-align: middle !important; font-family: 'Noto Sans Khmer', 'Kantumruy Pro', 'Battambang', sans-serif !important; font-weight: 500 !important; }",
        ".ks-timetable-grid td { padding: 0 !important; vertical-align: middle !important; height: 58px !important; }",
        ".ks-timetable-grid td.time-col { padding: 6px 2px !important; vertical-align: middle !important; }",
        ".ks-timetable-grid .font-khmer, .font-khmer { font-family: 'Noto Sans Khmer', 'Kantumruy Pro', 'Battambang', 'Khmer OS Siemreap', 'Khmer OS System', sans-serif !important; }",
        ".ks-cell-btn { width: 100% !important; height: 100% !important; min-height: 58px !important; border-radius: 0 !important; }",
        "::-webkit-scrollbar { width: 6px; height: 6px; }",
        "::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 9999px; }",
        "::-webkit-scrollbar-track { background: transparent; }"
      ].join('\n');
      if (document.head) document.head.appendChild(st);
      else if (document.body) document.body.appendChild(st);
    }

    root.addEventListener('click', onClick);
    root.addEventListener('change', onChange);
    root.addEventListener('input', onInput);
    document.addEventListener('paste', onPaste);
    document.addEventListener('keydown', onKeydown);

    E.on(scheduleRender);
    E.init().then(function () {
      var requestedClass = new URLSearchParams(window.location.search).get('class');
      if (requestedClass) {
        var classKey = requestedClass.replace(/^Grade\s+/i, '').replace(/\s+/g, '').toLowerCase();
        var selected = E.state().classes.find(function (cls) {
          return cls.id === requestedClass || String(cls.display || '').replace(/\s+/g, '').toLowerCase() === classKey;
        });
        if (selected) local.selectedClass = selected.id;
      }
      local.targetKey = null;
      local.isMoveMode = false;
      scheduleRender();
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  global.KSSuite = { render: render, toast: toast, local: local };
})(window);
