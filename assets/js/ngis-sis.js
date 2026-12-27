/* ==========================================================================
   NGIS Student Information Management — shared controller (Admin/Principal/Teacher/Student)
   Data contract: backend/student_information_api.py + sis_service.py
   ========================================================================== */
(function () {
  'use strict';

  var API = '/api/sis';
  var NS = window.NGIS_SIS || (window.NGIS_SIS = {});
  var VERSION = '1.0.0';

  var config = {
    portal: 'admin',
    root: '#sisRoot',
    studentId: '',
    readOnly: false
  };

  var ui = {
    toastContainer: null
  };

  /* ── Small utilities ─────────────────────────────────────────────────── */

  function esc(value) {
    return String(value === null || value === undefined ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function norm(value) {
    return String(value === null || value === undefined ? '' : value).trim();
  }

  function fmtDate(value) {
    if (!value) return '—';
    var text = String(value).slice(0, 10);
    var date = new Date(text + 'T00:00:00');
    if (isNaN(date.getTime())) return text;
    try {
      return new Intl.DateTimeFormat(undefined, { year: 'numeric', month: 'short', day: 'numeric' }).format(date);
    } catch (e) {
      return text;
    }
  }

  function fmtDateTime(value) {
    if (!value) return '—';
    var date = new Date(value);
    if (isNaN(date.getTime())) return String(value);
    try {
      return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(date);
    } catch (e) {
      return String(value);
    }
  }

  function fmtNumber(value, digits) {
    if (value === null || value === undefined || value === '') return '—';
    var number = Number(value);
    if (!isFinite(number)) return '—';
    return number.toLocaleString(undefined, { minimumFractionDigits: digits || 0, maximumFractionDigits: digits || 2 });
  }

  function initials(name) {
    var parts = String(name || '').trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return '?';
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function statusHtml(status) {
    if (window.NGIS_STATUS && typeof window.NGIS_STATUS.render === 'function') {
      return window.NGIS_STATUS.render(status);
    }
    var value = String(status || '').replace(/_/g, ' ').replace(/\b\w/g, function (c) { return c.toUpperCase(); });
    var cls = 'status-badge status-neutral';
    var raw = String(status || '').toLowerCase();
    if (/(active|graded|completed|approved|published|verified|resolved|paid|promoted)/.test(raw)) cls = 'status-badge status-success';
    else if (/(missing|rejected|failed|overdue|late|cancelled|expired|unsuccessful|transferred|withdrawn|graduated)/.test(raw)) cls = 'status-badge status-error';
    else if (/(pending|submitted|awaiting|review|approval|progress|draft|unpublished|needs|inactive|suspended)/.test(raw)) cls = 'status-badge status-pending';
    return '<span class="' + cls + '">' + esc(value) + '</span>';
  }

  function icon(name, className) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      var html = window.NGIS.icon(name);
      if (html) return className ? html.replace(/<svg /, '<svg class="' + className + '" ') : html;
    }
    return '';
  }

  function photoUrl(id) {
    return API + '/students/' + encodeURIComponent(id) + '/photo';
  }

  /* ── HTTP ─────────────────────────────────────────────────────────────── */

  function token() {
    if (window.Auth && typeof window.Auth.getToken === 'function') {
      var value = window.Auth.getToken();
      if (value) return value;
    }
    return localStorage.getItem('ngis_token') || '';
  }

  function passiveMode() {
    try { return localStorage.getItem('ngis_session_mode') === 'passive'; } catch (e) { return false; }
  }

  function demoToken(role) {
    if (!passiveMode()) return '';
    var user = null;
    try { user = JSON.parse(localStorage.getItem('ngis_user') || 'null'); } catch (e) { user = null; }
    var roleName = (user && (user.role || user.person_type)) ? String(user.role || user.person_type).toLowerCase() : role;
    if (roleName === 'superadmin') roleName = 'admin';
    return 'mock-jwt-token-' + roleName;
  }

  function request(method, path, body, options) {
    options = options || {};
    var headers = { 'Accept': 'application/json' };
    var auth = options.token || token() || demoToken(config.portal);
    if (auth) headers.Authorization = 'Bearer ' + auth;
    var isForm = typeof FormData !== 'undefined' && body instanceof FormData;
    if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
    var init = { method: method, headers: headers, credentials: 'same-origin' };
    if (isForm) init.body = body;
    else if (body !== undefined) init.body = JSON.stringify(body);

    return fetch(API + path, init).then(function (response) {
      if (response.status === 204) return null;
      return response.text().then(function (text) {
        var data = {};
        if (text) {
          try { data = JSON.parse(text); } catch (e) { data = { raw: text }; }
        }
        if (!response.ok) {
          var error = new Error((data.error && data.error.message) || 'The request could not be completed.');
          error.status = response.status;
          error.code = data.error && data.error.code;
          error.details = data.error && data.error.details;
          throw error;
        }
        return data.data !== undefined ? data.data : data;
      });
    });
  }

  function get(path, options) { return request('GET', path, undefined, options); }
  function post(path, body, options) { return request('POST', path, body, options); }
  function put(path, body, options) { return request('PUT', path, body, options); }
  function patch(path, body, options) { return request('PATCH', path, body, options); }

  /* ── Toasts ───────────────────────────────────────────────────────────── */

  function toastContainer() {
    if (ui.toastContainer && document.body.contains(ui.toastContainer)) return ui.toastContainer;
    var el = document.createElement('div');
    el.className = 'sis-toast-stack';
    el.setAttribute('role', 'status');
    el.setAttribute('aria-live', 'polite');
    document.body.appendChild(el);
    ui.toastContainer = el;
    return el;
  }

  function toast(message, kind) {
    var host = toastContainer();
    var el = document.createElement('div');
    el.className = 'sis-toast sis-toast--' + (kind || 'info');
    el.setAttribute('role', 'status');
    el.innerHTML = '<span class="sis-toast__dot" aria-hidden="true"></span>' +
      '<span class="sis-toast__message">' + esc(message) + '</span>';
    host.appendChild(el);
    requestAnimationFrame(function () { el.classList.add('is-visible'); });
    window.setTimeout(function () {
      el.classList.remove('is-visible');
      window.setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 220);
    }, 4200);
  }

  /* ── Modal (shared NGIS_MODAL when available) ─────────────────────────── */

  function modal(options) {
    options = options || {};
    var backdrop = document.createElement('div');
    backdrop.className = 'sis-modal-backdrop';
    backdrop.hidden = true;
    var wide = options.wide ? ' sis-modal--wide' : '';
    var full = options.full ? ' sis-modal--full' : '';
    backdrop.innerHTML =
      '<div class="sis-modal' + wide + full + ' ngis-modal-panel" role="dialog" aria-modal="true" ' +
      'aria-labelledby="sisModalTitle">' +
      '<div class="sis-modal__head">' +
      '<div><h2 id="sisModalTitle">' + esc(options.title || '') + '</h2>' +
      (options.description ? '<p>' + esc(options.description) + '</p>' : '') + '</div>' +
      '<button type="button" class="sis-btn sis-btn--icon sis-btn--ghost" data-sis-close aria-label="Close dialog">' +
      icon('close') + '</button>' +
      '</div>' +
      '<div class="sis-modal__body">' + (options.body || '') + '</div>' +
      (options.foot ? '<div class="sis-modal__foot">' + options.foot + '</div>' : '') +
      '</div>';

    var body = backdrop.querySelector('.sis-modal__body');
    var foot = backdrop.querySelector('.sis-modal__foot');
    if (typeof options.renderBody === 'function') body.innerHTML = options.renderBody();
    if (typeof options.renderFoot === 'function') foot.innerHTML = options.renderFoot();

    function close() {
      backdrop.hidden = true;
      if (window.NGIS_MODAL) {
        try { window.NGIS_MODAL.close(backdrop, true); } catch (e) { /* noop */ }
      }
      if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
    }

    backdrop.addEventListener('click', function (event) {
      if (event.target === backdrop || event.target.closest('[data-sis-close]')) close();
    });
    document.body.appendChild(backdrop);

    if (window.NGIS_MODAL) {
      backdrop.hidden = false;
      window.NGIS_MODAL.open(backdrop, {
        box: backdrop.querySelector('.sis-modal'),
        onEscape: options.onEscape || close,
        autoFocus: false,
        confirmUnsaved: false
      });
    } else {
      backdrop.hidden = false;
    }

    return {
      element: backdrop,
      body: body,
      foot: foot,
      close: close
    };
  }

  function confirm(options) {
    options = options || {};
    var resolved = false;
    var m = modal({
      title: options.title || 'Confirm action',
      description: options.description || '',
      body: options.message || '',
      foot: '<button type="button" class="sis-btn" data-sis-cancel>Cancel</button>' +
        '<button type="button" class="sis-btn ' + (options.danger ? 'sis-btn--danger' : 'sis-btn--primary') + '" data-sis-ok>' +
        esc(options.confirmLabel || 'Confirm') + '</button>'
    });
    m.body.querySelector('[data-sis-cancel]').addEventListener('click', function () { resolved = true; m.close(); });
    m.body.querySelector('[data-sis-ok]').addEventListener('click', function () {
      resolved = true;
      m.close();
      if (typeof options.onConfirm === 'function') options.onConfirm();
    });
    return new Promise(function (resolve) {
      if (options.autoClose === false) return;
      // Resolve on close via the button handlers above; this promise is a guard for callers.
      setTimeout(function () { if (!resolved) { resolved = true; resolve(false); } }, 0);
    });
  }

  /* ── Directory ─────────────────────────────────────────────────────────── */

  var directory = {
    filters: { q: '', campus: '', department: '', academic_year: '', grade: '', class_id: '', status: '', sort: 'name', order: 'asc', page: 1, per_page: 10 },
    result: null,
    selected: new Set(),
    columns: null,
    searchTimer: null
  };

  var COLUMN_DEFS = [
    { key: 'student', label: 'Student', numeric: false },
    { key: 'main_class', label: 'Main Class', numeric: false },
    { key: 'department', label: 'Department', numeric: false },
    { key: 'campus', label: 'Campus', numeric: false },
    { key: 'academic_year', label: 'Academic Year', numeric: false },
    { key: 'gpa', label: 'GPA', numeric: true },
    { key: 'status', label: 'Enrollment Status', numeric: false },
    { key: 'actions', label: '', numeric: false, actions: true }
  ];

  function storedColumns() {
    try {
      var raw = sessionStorage.getItem('ngis_sis_columns_' + config.portal);
      return raw ? JSON.parse(raw) : null;
    } catch (e) { return null; }
  }

  function saveColumns(columns) {
    try { sessionStorage.setItem('ngis_sis_columns_' + config.portal, JSON.stringify(columns)); } catch (e) { /* noop */ }
  }

  function visibleColumns() {
    if (directory.columns) return directory.columns;
    directory.columns = COLUMN_DEFS.map(function (def) { return def.key; });
    return directory.columns;
  }

  function options() {
    return (lastContext && lastContext.options) || {};
  }

  var lastContext = null;

  function contextOptions() {
    return {
      campuses: (options().campuses || []).map(String),
      departments: (options().departments || []).map(function (d) { return d.name || d.id; }),
      years: (options().academicYears || []).map(function (y) { return y.id; }),
      yearNames: (options().academicYears || []).map(function (y) { return y.name || y.id; }),
      classes: (options().classes || []),
      grades: (options().classes || []).map(function (c) { return c.grade; }).filter(Boolean)
    };
  }

  function gradeOptions(selected) {
    var seen = [];
    contextOptions().grades.forEach(function (grade) {
      if (seen.indexOf(grade) === -1) seen.push(grade);
    });
    if (selected && seen.indexOf(selected) === -1) seen.unshift(selected);
    return seen;
  }

  function classOptions() {
    var campus = directory.filters.campus;
    var department = directory.filters.department;
    var grade = directory.filters.grade;
    return contextOptions().classes.filter(function (item) {
      if (campus && item.campus !== campus) return false;
      if (department && item.department !== department) return false;
      if (grade && item.grade !== grade) return false;
      return true;
    });
  }

  function renderFilterSelect(id, label, value, list, placeholder) {
    var optionsHtml = '<option value="">' + esc(placeholder || 'All') + '</option>';
    list.forEach(function (item) {
      var key = typeof item === 'string' ? item : (item.id || item.name || '');
      var text = typeof item === 'string' ? item : (item.name || item.id || '');
      if (key === value) optionsHtml += '<option value="' + esc(key) + '" selected>' + esc(text) + '</option>';
      else optionsHtml += '<option value="' + esc(key) + '">' + esc(text) + '</option>';
    });
    return '<div class="sis-field"><label for="' + esc(id) + '">' + esc(label) + '</label>' +
      '<select class="sis-select" id="' + esc(id) + '" data-sis-filter="' + esc(id) + '">' + optionsHtml + '</select></div>';
  }

  function renderDirectory() {
    var root = document.querySelector(config.root);
    if (!root) return;
    var ctx = contextOptions();
    var selectedClass = directory.filters.class_id;
    var classList = classOptions();

    // When the host page already renders the unified NGIS page header
    // (.ngis-page-header with the single <h1> + primary action), only the
    // export action belongs here — never a second title/heading.
    var hostHasHeader = !!document.querySelector('.ngis-page-header');
    var headActions =
      '<div class="sis-page-head__actions">' +
      '<button type="button" class="sis-btn" data-sis-export>' + icon('download') + 'Export CSV</button>' +
      (config.portal === 'admin' && !hostHasHeader ? '<button type="button" class="sis-btn sis-btn--primary" data-sis-create>' + icon('add') + 'Add Student</button>' : '') +
      '</div>';
    var headHtml = hostHasHeader
      ? '<div class="sis-page-head sis-page-head--actions-only">' + headActions + '</div>'
      : '<div class="sis-page-head">' +
        '<div class="sis-page-head__title">' +
        '<span class="sis-page-head__icon">' + icon('school') + '</span>' +
        '<div class="sis-page-head__titles"><h1>Student Information Management</h1>' +
        '<p>Directory of student records, enrollment and account status. Search and filter within your authorized scope.</p></div>' +
        '</div>' +
        headActions +
        '</div>';

    root.innerHTML =
      headHtml +

      '<div class="sis-toolbar">' +
      '<div class="sis-search" data-sis-search-wrap>' +
      icon('search') +
      '<input type="search" placeholder="Search by name, email or phone" aria-label="Search students" data-sis-search>' +
      '<button type="button" aria-label="Clear search" data-sis-clear-search hidden>' + icon('x') + '</button>' +
      '</div>' +
      renderFilterSelect('sisCampus', 'Campus', directory.filters.campus, ctx.campuses, 'All campuses') +
      renderFilterSelect('sisDepartment', 'Department', directory.filters.department, ctx.departments, 'All departments') +
      renderFilterSelect('sisYear', 'Academic year', directory.filters.academic_year, ctx.yearNames, 'All years') +
      renderFilterSelect('sisGrade', 'Grade', directory.filters.grade, gradeOptions(directory.filters.grade), 'All grades') +
      renderFilterSelect('sisClass', 'Class', directory.filters.class_id, classList.map(function (c) { return { id: c.id, name: c.name }; }), 'All classes') +
      renderFilterSelect('sisStatus', 'Status', directory.filters.status, [
        { id: 'active', name: 'Active' }, { id: 'inactive', name: 'Inactive' },
        { id: 'graduated', name: 'Graduated' }, { id: 'transferred', name: 'Transferred' },
        { id: 'withdrawn', name: 'Withdrawn' }
      ], 'All statuses') +
      '<div class="sis-field"><label>Rows</label><select class="sis-select" data-sis-per-page>' +
      [10, 20, 50].map(function (n) {
        return '<option value="' + n + '"' + (n === directory.filters.per_page ? ' selected' : '') + '>' + n + '</option>';
      }).join('') +
      '</select></div>' +
      '</div>' +

      '<div class="sis-table-wrap">' +
      '<div class="sis-table-scroll"><table class="sis-table">' +
      '<thead data-sis-thead></thead>' +
      '<tbody data-sis-tbody><tr><td colspan="9"><div class="sis-state">Loading students…</div></td></tr></tbody>' +
      '</table></div>' +
      '<div class="sis-pagination" data-sis-pagination></div>' +
      '</div>' +

      '<div class="sis-toolbar" style="padding-top:0">' +
      '<label class="sis-small sis-muted" style="display:inline-flex;align-items:center;gap:6px">' +
      '<input type="checkbox" data-sis-columns-hidden style="width:16px;height:16px;accent-color:#176B45"> Columns' +
      '</label>' +
      '<div class="sis-segmented" data-sis-columns hidden></div>' +
      '<span class="sis-spacer"></span>' +
      '<span class="sis-small sis-muted" data-sis-selected hidden>0 selected</span>' +
      '<span data-sis-bulk-actions class="sis-toolbar__bulk" hidden></span>' +
      '</div>';

    renderColumnMenu();
    renderHead();
    renderSkeleton();

    root.querySelectorAll('[data-sis-search]').forEach(function (input) {
      input.addEventListener('input', function () {
        window.clearTimeout(directory.searchTimer);
        directory.searchTimer = window.setTimeout(function () {
          directory.filters.q = input.value;
          directory.filters.page = 1;
          loadDirectory();
        }, 260);
      });
    });
    root.querySelectorAll('[data-sis-clear-search]').forEach(function (button) {
      button.addEventListener('click', function () {
        var input = root.querySelector('[data-sis-search]');
        if (input) input.value = '';
        directory.filters.q = '';
        directory.filters.page = 1;
        loadDirectory();
      });
    });
    root.querySelectorAll('[data-sis-filter]').forEach(function (select) {
      select.addEventListener('change', function () {
        var key = select.getAttribute('data-sis-filter');
        if (key === 'sisGrade') directory.filters.grade = select.value;
        else if (key === 'sisCampus') directory.filters.campus = select.value;
        else if (key === 'sisDepartment') directory.filters.department = select.value;
        else if (key === 'sisYear') directory.filters.academic_year = select.value;
        else if (key === 'sisClass') directory.filters.class_id = select.value;
        else if (key === 'sisStatus') directory.filters.status = select.value;
        else if (key === 'sisPerPage') { directory.filters.per_page = Number(select.value); directory.filters.page = 1; }
        if (key === 'sisCampus' || key === 'sisDepartment' || key === 'sisGrade') {
          directory.filters.class_id = '';
        }
        directory.filters.page = 1;
        syncFilterInputs();
        loadDirectory();
      });
    });

    root.querySelector('[data-sis-export]').addEventListener('click', exportDirectory);
    var create = root.querySelector('[data-sis-create]');
    if (create) create.addEventListener('click', function () { openCreateWizard(); });
  }

  function syncFilterInputs() {
    var root = document.querySelector(config.root);
    if (!root) return;
    root.querySelectorAll('[data-sis-filter]').forEach(function (select) {
      var key = select.getAttribute('data-sis-filter');
      var map = {
        sisCampus: 'campus', sisDepartment: 'department', sisYear: 'academic_year',
        sisGrade: 'grade', sisClass: 'class_id', sisStatus: 'status'
      };
      if (map[key]) select.value = directory.filters[map[key]] || '';
    });
    var perPage = root.querySelector('[data-sis-per-page]');
    if (perPage) perPage.value = String(directory.filters.per_page);
    var search = root.querySelector('[data-sis-search]');
    if (search && document.activeElement !== search) search.value = directory.filters.q;
    var clear = root.querySelector('[data-sis-clear-search]');
    if (clear) clear.hidden = !directory.filters.q;
  }

  function renderHead() {
    var thead = document.querySelector('[data-sis-thead]');
    if (!thead) return;
    var cols = visibleColumns();
    var html = '<tr>';
    if (cols.indexOf('student') !== -1 || cols.indexOf('actions') !== -1) {
      html += '<th style="width:40px"><input type="checkbox" data-sis-select-page aria-label="Select visible rows"></th>';
    }
    cols.forEach(function (key) {
      if (key === 'actions') return;
      var def = COLUMN_DEFS.filter(function (item) { return item.key === key; })[0];
      if (!def) return;
      if (def.numeric) {
        html += '<th class="sis-col-num">' + esc(def.label) + '</th>';
      } else {
        html += '<th><button type="button" class="sis-sort" data-sis-sort="' + esc(key) + '">' +
          esc(def.label) + sortIndicator(key) + '</button></th>';
      }
    });
    html += '<th class="sis-col-actions"><span class="sis-sr-only">Actions</span></th>';
    html += '</tr>';
    thead.innerHTML = html;
    rootBindSort();
  }

  function sortIndicator(key) {
    if (directory.filters.sort !== key) return '';
    return directory.filters.order === 'asc' ? ' ↑' : ' ↓';
  }

  function rootBindSort() {
    var root = document.querySelector(config.root);
    if (!root) return;
    root.querySelectorAll('[data-sis-sort]').forEach(function (button) {
      button.addEventListener('click', function () {
        var key = button.getAttribute('data-sis-sort');
        if (directory.filters.sort === key) {
          directory.filters.order = directory.filters.order === 'asc' ? 'desc' : 'asc';
        } else {
          directory.filters.sort = key;
          directory.filters.order = 'asc';
        }
        directory.filters.page = 1;
        renderHead();
        loadDirectory();
      });
    });
  }

  function renderColumnMenu() {
    var host = document.querySelector('[data-sis-columns]');
    if (!host) return;
    host.innerHTML = COLUMN_DEFS.filter(function (d) { return d.key !== 'actions'; }).map(function (def) {
      var checked = visibleColumns().indexOf(def.key) !== -1;
      return '<label class="sis-small" style="display:inline-flex;align-items:center;gap:6px;white-space:nowrap">' +
        '<input type="checkbox" data-sis-column="' + esc(def.key) + '"' + (checked ? ' checked' : '') + '> ' +
        esc(def.label) + '</label>';
    }).join('') + '<button type="button" class="sis-btn sis-btn--sm" data-sis-columns-close>Done</button>';
    host.hidden = false;
    host.querySelectorAll('[data-sis-column]').forEach(function (input) {
      input.addEventListener('change', function () {
        var key = input.getAttribute('data-sis-column');
        var cols = visibleColumns();
        if (input.checked && cols.indexOf(key) === -1) cols.push(key);
        if (!input.checked) cols = cols.filter(function (item) { return item !== key; });
        directory.columns = cols;
        saveColumns(cols);
        renderHead();
      });
    });
    var close = host.querySelector('[data-sis-columns-close]');
    if (close) close.addEventListener('click', function () { host.hidden = true; });
  }

  function renderSkeleton() {
    var tbody = document.querySelector('[data-sis-tbody]');
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="9"><div class="sis-state">Loading students…</div></td></tr>';
  }

  function loadDirectory() {
    var root = document.querySelector(config.root);
    if (!root) return;
    var tbody = root.querySelector('[data-sis-tbody]');
    var pagination = root.querySelector('[data-sis-pagination]');
    if (tbody) tbody.innerHTML = '<tr><td colspan="9"><div class="sis-state">Loading students…</div></td></tr>';
    if (pagination) pagination.innerHTML = '';

    var query = new URLSearchParams();
    var f = directory.filters;
    if (f.q) query.set('q', f.q);
    if (f.campus) query.set('campus', f.campus);
    if (f.department) query.set('department', f.department);
    if (f.academic_year) query.set('academic_year', f.academic_year);
    if (f.grade) query.set('grade', f.grade);
    if (f.class_id) query.set('class_id', f.class_id);
    if (f.status) query.set('status', f.status);
    query.set('sort', f.sort);
    query.set('order', f.order);
    query.set('page', String(f.page));
    query.set('per_page', String(f.per_page));

    get('/students?' + query.toString()).then(function (result) {
      directory.result = result;
      directory.selected = new Set();
      renderRows(result.data || []);
      renderPagination(result.meta || {});
      syncBulkUI();
    }).catch(function (error) {
      if (tbody) tbody.innerHTML = '<tr><td colspan="9"><div class="sis-state sis-state--error">' +
        '<strong>Could not load students.</strong><span>' + esc(error.message) + '</span>' +
        '<br><button type="button" class="sis-btn sis-btn--sm" data-sis-retry>Retry</button></div></td></tr>';
      if (pagination) pagination.innerHTML = '';
    });
  }

  function renderRows(rows) {
    var tbody = document.querySelector('[data-sis-tbody]');
    if (!tbody) return;
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="9"><div class="sis-state">' +
        '<strong>No students match the current filters.</strong><span>Clear the search or filters to see the full directory.</span>' +
        '<br><button type="button" class="sis-btn sis-btn--sm" data-sis-reset>Clear filters</button></div></td></tr>';
      return;
    }
    tbody.innerHTML = rows.map(function (student) {
      var selected = directory.selected.has(student.id) ? ' checked' : '';
      var main = student.main_class || 'Main class not assigned';
      var additional = (student.additional_classes || []).length;
      var gpa = (student.gpa === null || student.gpa === undefined) ? '—' : fmtNumber(student.gpa, 2);
      var accountPending = student.account_status && String(student.account_status).toLowerCase() !== 'active';
      return '<tr data-student-id="' + esc(student.id) + '"' + (selected ? ' class="is-selected"' : '') + '>' +
        '<td><input type="checkbox" data-sis-select-row aria-label="Select ' + esc(student.name) + '"' + selected + '></td>' +
        '<td><div class="sis-cell-id">' +
        '<span class="sis-avatar" data-sis-avatar="' + esc(student.id) + '">' + esc(initials(student.name)) + '</span>' +
        '<span class="sis-cell-name"><strong>' + esc(student.name) + '</strong>' +
        '<span>' + esc(student.preferred_name || '') + (student.grade ? ' · ' + esc(student.grade) : '') + '</span>' +
        '</span></div></td>' +
        '<td><span class="sis-nowrap">' + esc(main) + (additional ? ' <span class="sis-small sis-muted">(+' + additional + ')</span>' : '') + '</span></td>' +
        '<td><span class="sis-nowrap">' + esc(student.department || '—') + '</span></td>' +
        '<td><span class="sis-nowrap">' + esc(student.campus || '—') + '</span></td>' +
        '<td><span class="sis-nowrap">' + esc(student.academic_year || '—') + '</span></td>' +
        '<td class="sis-col-num"><span class="sis-tabular">' + gpa + '</span></td>' +
        '<td><span class="sis-status">' + statusHtml(student.enrollment_status) + '</span>' +
        (accountPending ? '<br><span class="sis-small sis-muted">Account: ' + esc(student.account_status) + '</span>' : '') +
        '</td>' +
        '<td class="sis-col-actions"><button type="button" class="sis-btn sis-btn--sm" data-sis-view="' + esc(student.id) + '">View</button></td>' +
        '</tr>';
    }).join('');

    tbody.querySelectorAll('[data-sis-select-row]').forEach(function (checkbox) {
      checkbox.addEventListener('change', function () {
        var id = checkbox.closest('tr').getAttribute('data-student-id');
        if (checkbox.checked) directory.selected.add(id); else directory.selected.delete(id);
        checkbox.closest('tr').classList.toggle('is-selected', checkbox.checked);
        syncBulkUI();
      });
    });
    tbody.querySelectorAll('[data-sis-view]').forEach(function (button) {
      button.addEventListener('click', function () { openProfile(button.getAttribute('data-sis-view')); });
    });
    tbody.querySelectorAll('[data-sis-reset]').forEach(function (button) {
      button.addEventListener('click', resetFilters);
    });
    tbody.querySelectorAll('[data-sis-retry]').forEach(function (button) {
      button.addEventListener('click', loadDirectory);
    });
    tbody.querySelectorAll('[data-sis-avatar]').forEach(function (avatar) {
      loadAvatar(avatar);
    });
  }

  function loadAvatar(avatar) {
    var id = avatar.getAttribute('data-sis-avatar');
    var img = document.createElement('img');
    img.alt = '';
    img.addEventListener('error', function () {
      if (img.parentNode) img.parentNode.replaceChild(document.createTextNode(initials(id)), img);
    });
    fetch(photoUrl(id), { headers: { Authorization: 'Bearer ' + (token() || demoToken(config.portal)) }, credentials: 'same-origin' })
      .then(function (response) {
        if (!response.ok) throw new Error('no photo');
        return response.blob();
      })
      .then(function (blob) {
        img.src = URL.createObjectURL(blob);
        avatar.replaceChildren(img);
      })
      .catch(function () {
        avatar.textContent = initials(id);
      });
  }

  function renderPagination(meta) {
    var host = document.querySelector('[data-sis-pagination]');
    if (!host) return;
    var total = Number(meta.total || 0);
    var page = Number(meta.page || 1);
    var perPage = Number(meta.perPage || 10);
    var totalPages = Number(meta.totalPages || 1);
    if (!total) { host.innerHTML = ''; return; }
    var start = (page - 1) * perPage + 1;
    var end = Math.min(page * perPage, total);
    var pages = [];
    function add(value) { pages.push(value); }
    add(1);
    for (var i = 2; i <= totalPages; i++) {
      if (i === 2 || i === totalPages - 1 || Math.abs(i - page) <= 1) add(i);
      else if (pages[pages.length - 1] !== '…') add('…');
    }
    if (totalPages > 1 && pages[pages.length - 1] !== totalPages) add(totalPages);
    var buttons = pages.map(function (value) {
      if (value === '…') return '<span class="sis-page-btn" aria-hidden="true">…</span>';
      return '<button type="button" class="sis-page-btn' + (value === page ? ' is-active' : '') + '"' +
        ' data-sis-page="' + value + '"' + (value === page ? ' aria-current="page"' : '') + '>' + value + '</button>';
    }).join('');
    host.innerHTML = '<span class="sis-pagination__summary">Showing ' + start + '–' + end + ' of ' + total +
      ' student' + (total === 1 ? '' : 's') + '</span>' +
      '<div class="sis-pagination__controls">' +
      '<button type="button" class="sis-page-btn" data-sis-page="' + (page - 1) + '"' + (page === 1 ? ' disabled' : '') + '>Previous</button>' +
      buttons +
      '<button type="button" class="sis-page-btn" data-sis-page="' + (page + 1) + '"' + (page >= totalPages ? ' disabled' : '') + '>Next Page</button>' +
      '</div>';
    host.querySelectorAll('[data-sis-page]').forEach(function (button) {
      button.addEventListener('click', function () {
        var value = Number(button.getAttribute('data-sis-page'));
        if (!value || value === page || value < 1 || value > totalPages) return;
        directory.filters.page = value;
        loadDirectory();
      });
    });
  }

  function syncBulkUI() {
    var root = document.querySelector(config.root);
    if (!root) return;
    var selectedCount = directory.selected.size;
    var selectedLabel = root.querySelector('[data-sis-selected]');
    if (selectedLabel) {
      selectedLabel.textContent = selectedCount + ' selected';
      selectedLabel.hidden = selectedCount === 0;
    }
    var bulk = root.querySelector('[data-sis-bulk-actions]');
    if (bulk) {
      bulk.hidden = selectedCount === 0 || config.portal !== 'admin';
      bulk.innerHTML = selectedCount ? '<button type="button" class="sis-btn sis-btn--sm" data-sis-bulk-archive>Archive</button>' +
        '<button type="button" class="sis-btn sis-btn--sm" data-sis-bulk-restore>Restore</button>' : '';
    }
    var selectPage = root.querySelector('[data-sis-select-page]');
    if (selectPage) {
      var boxes = root.querySelectorAll('[data-sis-select-row]');
      selectPage.checked = boxes.length > 0 && boxes.length === directory.selected.size;
      selectPage.indeterminate = boxes.some(function (box) { return box.checked; }) && !selectPage.checked;
    }
  }

  function resetFilters() {
    directory.filters = { q: '', campus: '', department: '', academic_year: '', grade: '', class_id: '', status: '', sort: 'name', order: 'asc', page: 1, per_page: directory.filters.per_page };
    syncFilterInputs();
    renderHead();
    loadDirectory();
  }

  function exportDirectory() {
    var query = new URLSearchParams();
    var f = directory.filters;
    ['q', 'campus', 'department', 'academic_year', 'grade', 'class_id', 'status'].forEach(function (key) {
      if (f[key]) query.set(key === 'academic_year' ? 'academic_year' : key, f[key]);
    });
    query.set('sort', f.sort); query.set('order', f.order);
    var auth = token() || demoToken(config.portal);
    fetch(API + '/students/export?' + query.toString(), {
      headers: auth ? { Authorization: 'Bearer ' + auth } : {},
      credentials: 'same-origin'
    }).then(function (response) {
      if (!response.ok) throw new Error('Export failed.');
      return response.blob();
    }).then(function (blob) {
      var url = URL.createObjectURL(blob);
      var link = document.createElement('a');
      link.href = url;
      link.download = 'ngis-students.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      toast('Export completed.', 'success');
    }).catch(function (error) { toast(error.message, 'error'); });
  }

  function bulkArchive(ids) {
    return Promise.all(ids.map(function (id) {
      return post('/students/' + encodeURIComponent(id) + '/archive', { reason: 'Bulk archive from student directory' })
        .catch(function (error) { toast(error.message, 'error'); return null; });
    })).then(function (results) {
      var failed = results.filter(function (item) { return !item; }).length;
      if (!failed) toast(ids.length + ' student' + (ids.length === 1 ? '' : 's') + ' archived.', 'success');
      directory.selected = new Set();
      loadDirectory();
    });
  }

  function bulkRestore(ids) {
    return Promise.all(ids.map(function (id) {
      return post('/students/' + encodeURIComponent(id) + '/restore', { reason: 'Bulk restore from student directory' })
        .catch(function (error) { toast(error.message, 'error'); return null; });
    })).then(function (results) {
      var failed = results.filter(function (item) { return !item; }).length;
      if (!failed) toast(ids.length + ' student' + (ids.length === 1 ? '' : 's') + ' restored.', 'success');
      directory.selected = new Set();
      loadDirectory();
    });
  }

  /* ── Add Student wizard ───────────────────────────────────────────────── */

  var wizard = { step: 1, context: null, mode: 'create' };

  function field(label, name, options) {
    options = options || {};
    var value = options.value || '';
    var required = options.required ? ' required' : '';
    var readonly = options.readonly ? ' readonly' : '';
    var hint = options.hint ? '<span class="hint">' + esc(options.hint) + '</span>' : '';
    if (options.type === 'textarea') {
      return '<div class="sis-form__field"><label for="f_' + esc(name) + '">' + esc(label) + '</label>' +
        '<textarea class="sis-textarea" id="f_' + esc(name) + '" name="' + esc(name) + '"' + required + readonly + '>' +
        esc(value) + '</textarea>' + hint + '</div>';
    }
    if (options.type === 'select') {
      var html = '<select class="sis-select" id="f_' + esc(name) + '" name="' + esc(name) + '"' + required + readonly + '>';
      (options.choices || []).forEach(function (choice) {
        var key = typeof choice === 'string' ? choice : (choice.value !== undefined ? choice.value : choice.id);
        var text = typeof choice === 'string' ? choice : (choice.label || choice.name || choice.id);
        html += '<option value="' + esc(key) + '"' + (String(key) === String(value) ? ' selected' : '') + '>' + esc(text) + '</option>';
      });
      html += '</select>' + hint;
      return '<div class="sis-form__field"><label for="f_' + esc(name) + '">' + esc(label) + '</label>' + html + '</div>';
    }
    return '<div class="sis-form__field"><label for="f_' + esc(name) + '">' + esc(label) +
      (options.required ? ' <span class="required">*</span>' : '') + '</label>' +
      '<input class="sis-input" type="' + (options.type || 'text') + '" id="f_' + esc(name) + '" name="' + esc(name) + '"' +
      ' value="' + esc(value) + '"' + required + readonly + (options.placeholder ? ' placeholder="' + esc(options.placeholder) + '"' : '') + '>' +
      hint + '</div>';
  }

  function openCreateWizard() {
    if (config.portal !== 'admin') return;
    get('/context').then(function (ctx) {
      wizard.context = ctx;
      renderWizard();
    }).catch(function (error) { toast(error.message, 'error'); });
  }

  function wizardStepHtml(step) {
    var ctx = wizard.context;
    if (!ctx) return '';
    var options = ctx.options || {};
    var campuses = options.campuses || [];
    var departments = options.departments || [];
    var years = options.academicYears || [];
    var classes = options.classes || [];
    var currentYear = ctx.current_year_id || (years[0] && years[0].id) || '';

    if (step === 1) {
      var personalFields =
        field('Title', 'title', { type: 'select', value: '', choices: ['', 'Mr', 'Ms', 'Mrs', 'Other'], required: true }) +
        field('First name', 'first_name', { required: true }) +
        field('Middle name', 'middle_name') +
        field('Last name', 'last_name', { required: true }) +
        field('Preferred name', 'preferred_name', { hint: 'Used for greetings when provided.' }) +
        field('Latin name', 'latin_name') +
        field('Khmer name', 'khmer_name') +
        field('Gender', 'gender', { type: 'select', value: '', choices: ['', 'male', 'female', 'other', 'unspecified'], required: true }) +
        field('Date of birth', 'date_of_birth', { type: 'date' }) +
        field('Place of birth', 'place_of_birth') +
        field('Country of birth', 'country_of_birth') +
        field('Nationality', 'nationality') +
        field('Second nationality', 'second_nationality') +
        field('Primary phone', 'primary_phone', { required: true }) +
        field('Secondary phone', 'secondary_phone') +
        field('Student email', 'student_email', { type: 'email' }) +
        field('Personal email', 'personal_email', { type: 'email' }) +
        field('Telegram contact', 'telegram_contact') +
        field('Current address', 'current_address', { type: 'textarea' }) +
        field('Permanent address', 'permanent_address', { type: 'textarea' });

      var adminFields =
        field('Admission date', 'admission_date', { type: 'date' }) +
        field('Enrollment date', 'enrollment_date', { type: 'date' }) +
        field('Admission type', 'admission_type', { type: 'select', value: '', choices: ['', 'new', 'returning', 'transfer'] }) +
        field('Previous school', 'previous_school') +
        field('Previous school location', 'previous_school_location') +
        field('Previous student reference', 'previous_student_id') +
        field('Campus', 'campus', { type: 'select', value: '', choices: campuses.map(function (c) { return { value: c, label: c }; }), required: true }) +
        field('Department', 'department', { type: 'select', value: '', choices: departments.map(function (d) { return { value: d.id, label: d.name }; }) }) +
        field('Academic year', 'academic_year', { type: 'select', value: currentYear, choices: years.map(function (y) { return { value: y.id, label: y.name || y.id }; }) }) +
        field('Faculty', 'faculty') +
        field('Grade', 'grade', { type: 'select', value: '', choices: gradeOptions('').map(function (g) { return { value: g, label: g }; }) }) +
        field('Student category', 'student_category') +
        field('Scholarship status', 'scholarship_status', { type: 'select', value: '', choices: ['', 'none', 'pending', 'partial', 'full'] }) +
        field('Scholarship percentage', 'scholarship_percentage', { type: 'number', min: 0, max: 100 }) +
        field('Enrollment status', 'enrollment_status', { type: 'select', value: 'active', choices: ['active', 'pending', 'inactive', 'suspended', 'archived'] }) +
        field('Document verification status', 'document_verification_status', { type: 'select', value: '', choices: ['', 'pending', 'verified', 'needs_correction', 'rejected'] }) +
        field('Administrative remarks', 'admin_remarks', { type: 'textarea' });

      return '<div class="sis-wizard__panel is-active" data-step-panel="1">' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Personal identity</h3><p>Legal and preferred names, gender, dates and identification.</p></div></div>' +
        '<div class="sis-form__row sis-form__row--3">' + personalFields + '</div></div>' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Contact information</h3><p>Addresses and phone/email contacts.</p></div></div>' +
        '<div class="sis-form__row">' + adminFields.slice(0, 0).join('') +
        field('House / building number', 'house_number') + field('Street', 'street') + field('Village', 'village') +
        field('Commune / sangkat', 'commune') + field('District / khan', 'district') + field('Province / city', 'province') +
        field('Country', 'country') + field('Postcode', 'postcode') +
        '</div></div>' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>School administration</h3><p>Admission details and the current academic placement.</p></div></div>' +
        '<div class="sis-form__row sis-form__row--3">' + adminFields + '</div></div>' +
        '</div>';
    }

    if (step === 2) {
      var yearId = currentYear;
      var enrollmentRows = classes.slice(0, 40).map(function (item) {
        return '<tr data-additional-row>' +
          '<td><span class="sis-small sis-muted">Additional class</span></td>' +
          '<td><select class="sis-select" data-additional-class>' +
          '<option value="">Select a class</option>' +
          classes.filter(function (c) { return c.id !== ''; }).map(function (c) {
            return '<option value="' + esc(c.id) + '">' + esc(c.name + ' — ' + c.department + ' — ' + c.grade) + '</option>';
          }).join('') +
          '</select></td>' +
          '<td><button type="button" class="sis-btn sis-btn--sm sis-btn--ghost" data-remove-additional>' + icon('x') + 'Remove</button></td>' +
          '</tr>';
      }).join('');

      return '<div class="sis-wizard__panel is-active" data-step-panel="2">' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Academic enrollment</h3><p>The Main Class is the primary placement. Additional Classes stay secondary.</p></div></div>' +
        '<div class="sis-form__row">' +
        field('Academic year', 'enrollment_academic_year_id', { type: 'select', value: yearId, choices: years.map(function (y) { return { value: y.id, label: y.name || y.id }; }), required: true }) +
        field('Main class', 'main_class_id', { type: 'select', value: '', choices: classes.map(function (c) { return { value: c.id, label: c.name + ' — ' + c.department + ' — ' + c.grade }; }), required: true }) +
        field('Homeroom teacher', 'assigned_homeroom_teacher_id', { type: 'select', value: '', choices: (options.teachers || []).map(function (t) { return { value: t.id, label: t.name }; }) }) +
        field('Enrollment date', 'enrollment_date_2', { type: 'date' }) +
        field('Enrollment status', 'enrollment_status_2', { type: 'select', value: 'active', choices: ['active', 'pending', 'inactive'] }) +
        '</div></div>' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Additional classes</h3><p>Optional department-specific placements. The Main Class is never overwritten.</p></div>' +
        '<button type="button" class="sis-btn sis-btn--sm" data-add-additional>' + icon('add') + 'Add class</button></div>' +
        '<div class="sis-table-wrap" style="border:0;border-radius:0"><table class="sis-table" style="min-width:0">' +
        '<thead><tr><th>Type</th><th>Class</th><th style="width:120px">Actions</th></tr></thead>' +
        '<tbody data-additional-body>' + enrollmentRows + '</tbody></table></div>' +
        '</div></div>';
    }

    if (step === 3) {
      var guardian = field('Full name', 'guardian_full_name', { required: true }) +
        field('Relationship', 'guardian_relationship', { required: true }) +
        field('Primary phone', 'guardian_primary_phone', { required: true }) +
        field('Email', 'guardian_email', { type: 'email' }) +
        field('Occupation', 'guardian_occupation') +
        field('Is legal guardian', 'guardian_is_legal', { type: 'select', value: 'yes', choices: ['yes', 'no'] }) +
        field('Is primary contact', 'guardian_is_primary', { type: 'select', value: 'yes', choices: ['yes', 'no'] });

      var emergency = field('Contact name', 'emergency_full_name', { required: true }) +
        field('Relationship', 'emergency_relationship', { required: true }) +
        field('Primary phone', 'emergency_primary_phone', { required: true }) +
        field('Email', 'emergency_email', { type: 'email' }) +
        field('Authorized to pick up', 'emergency_pickup', { type: 'select', value: 'yes', choices: ['yes', 'no'] });

      var transport = field('Travel method', 'travel_method', { type: 'select', value: '', choices: ['school_bus', 'private_vehicle', 'parent_dropoff', 'walking', 'other'] }) +
        field('Transportation required', 'transportation_required', { type: 'select', value: 'no', choices: ['yes', 'no'] }) +
        field('Bus route', 'bus_route') +
        field('Pickup location', 'pickup_location') +
        field('Pickup time', 'pickup_time') +
        field('Drop-off location', 'dropoff_location') +
        field('Drop-off time', 'dropoff_time') +
        field('Special instructions', 'transport_special_instructions', { type: 'textarea' });

      var account = field('Login username', 'username', { hint: 'Leave empty to create the student without a login account.' }) +
        field('Login email', 'login_email', { type: 'email' }) +
        field('Temporary password', 'initial_password', { type: 'password', hint: 'Required only when creating a login account.' }) +
        field('Activation', 'activation', { type: 'select', value: 'token', choices: ['token', 'activated'] });

      return '<div class="sis-wizard__panel is-active" data-step-panel="3">' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Parents and guardians</h3><p>At least one guardian is required. Add more from the profile after registration.</p></div></div>' +
        '<div class="sis-form__row sis-form__row--3">' + guardian + '</div></div>' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Emergency contact</h3><p>Used for immediate safety and pickup authorization.</p></div></div>' +
        '<div class="sis-form__row sis-form__row--3">' + emergency + '</div></div>' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Transportation</h3><p>Optional. Can be updated independently from academic enrollment.</p></div></div>' +
        '<div class="sis-form__row sis-form__row--3">' + transport + '</div></div>' +
        '<div class="sis-card"><div class="sis-card__head"><div><h3>Student account</h3><p>Create a login account now, or register without one and activate later.</p></div></div>' +
        '<div class="sis-form__row sis-form__row--3">' + account + '</div></div>' +
        '</div>';
    }

    return '<div class="sis-wizard__panel is-active" data-step-panel="4">' +
      '<div class="sis-card"><div class="sis-card__head"><div><h3>Review</h3><p>Confirm the identity, enrollment, guardian, emergency contact, transportation and account request before submitting.</p></div></div>' +
      '<div data-wizard-review></div></div>' +
      '<div class="sis-card"><div class="sis-card__head"><div><h3>Submission behavior</h3><p>The record is created transactionally. If account creation fails, the whole registration is rolled back.</p></div></div>' +
      '<p class="sis-small sis-muted">No student record or orphaned login account is left behind. A duplicate check runs against the full name, date of birth, email and Main Class.</p></div>' +
      '</div>';
  }

  function renderWizard() {
    var root = document.querySelector(config.root);
    if (!root) return;
    var steps = ['Student information', 'Academic enrollment', 'Guardians and logistics', 'Review'];
    var html = '<div class="sis-page-head"><div class="sis-page-head__title">' +
      '<span class="sis-page-head__icon">' + icon('person-add') + '</span>' +
      '<div class="sis-page-head__titles"><h1>Add Student</h1><p>Complete registration in one transaction.</p></div></div>' +
      '<div class="sis-page-head__actions"><button type="button" class="sis-btn" data-wizard-cancel>Cancel</button></div></div>' +
      '<div class="sis-wizard">' +
      '<div class="sis-wizard__steps" role="tablist" aria-label="Registration steps">' +
      steps.map(function (label, index) {
        return '<button type="button" role="tab" aria-selected="' + (index === wizard.step - 1 ? 'true' : 'false') + '"' +
          ' data-wizard-step="' + (index + 1) + '"' + (index === wizard.step - 1 ? ' aria-current="step"' : '') + '>' +
          (index + 1) + '. ' + esc(label) + '</button>';
      }).join('') +
      '</div>' +
      '<form id="wizardForm" novalidate>' +
      wizardStepHtml(wizard.step) +
      '<div class="sis-wizard__actions">' +
      '<button type="button" class="sis-btn" data-wizard-back' + (wizard.step === 1 ? ' disabled' : '') + '>Back</button>' +
      '<span class="sis-spacer"></span>' +
      (wizard.step < 4 ? '<button type="button" class="sis-btn sis-btn--primary" data-wizard-next>Continue</button>' :
        '<button type="submit" class="sis-btn sis-btn--primary" data-wizard-submit>' + icon('check') + 'Register Student</button>') +
      '</div></form>' +
      '</div>';

    root.innerHTML = html;

    root.querySelectorAll('[data-wizard-step]').forEach(function (button) {
      button.addEventListener('click', function () {
        var step = Number(button.getAttribute('data-wizard-step'));
        if (step > wizard.step) return;
        wizard.step = step;
        renderWizard();
      });
    });
    var back = root.querySelector('[data-wizard-back]');
    if (back) back.addEventListener('click', function () {
      if (wizard.step === 1) return;
      wizard.step -= 1;
      renderWizard();
    });
    var next = root.querySelector('[data-wizard-next]');
    if (next) next.addEventListener('click', function () {
      if (!validateWizard()) return;
      wizard.step += 1;
      renderWizard();
      if (wizard.step === 4) renderReview();
    });
    var submit = root.querySelector('[data-wizard-submit]');
    if (submit) submit.addEventListener('click', function () {
      if (!validateWizard()) return;
      submitStudent();
    });
    var form = root.querySelector('#wizardForm');
    if (form) form.addEventListener('submit', function (event) {
      event.preventDefault();
      if (!validateWizard()) return;
      submitStudent();
    });
    var cancel = root.querySelector('[data-wizard-cancel]');
    if (cancel) cancel.addEventListener('click', function () {
      if (window.NGIS_SIS_PROFILE && window.NGIS_SIS_PROFILE.isDirty()) {
        // The wizard is a full page replacement; rely on the browser guard below.
      }
      renderDirectory();
    });
    var addAdditional = root.querySelector('[data-add-additional]');
    if (addAdditional) addAdditional.addEventListener('click', function () {
      var body = root.querySelector('[data-additional-body]');
      if (!body) return;
      var row = document.createElement('tr');
      row.setAttribute('data-additional-row', '');
      row.innerHTML = '<td><span class="sis-small sis-muted">Additional class</span></td>' +
        '<td><select class="sis-select" data-additional-class><option value="">Select a class</option>' +
        wizard.context.options.classes.map(function (c) {
          return '<option value="' + esc(c.id) + '">' + esc(c.name + ' — ' + c.department + ' — ' + c.grade) + '</option>';
        }).join('') + '</select></td>' +
        '<td><button type="button" class="sis-btn sis-btn--sm sis-btn--ghost" data-remove-additional>' + icon('x') + 'Remove</button></td>';
      body.appendChild(row);
      bindRemove(row);
    });
    root.querySelectorAll('[data-remove-additional]').forEach(bindRemove);
    renderReview();
  }

  function bindRemove(row) {
    var button = row.querySelector('[data-remove-additional]');
    if (!button) return;
    button.addEventListener('click', function () { row.remove(); });
  }

  function wizardValue(name) {
    var input = document.querySelector('#wizardForm [name="' + name + '"]');
    return input ? input.value : '';
  }

  function wizardChecked(name) {
    var input = document.querySelector('#wizardForm [name="' + name + '"]');
    return input ? input.checked : false;
  }

  function validateWizard() {
    var first = wizardValue('first_name').trim();
    var last = wizardValue('last_name').trim();
    var campus = wizardValue('campus').trim();
    var mainClass = wizardValue('main_class_id').trim();
    var guardian = wizardValue('guardian_full_name').trim();
    var emergency = wizardValue('emergency_full_name').trim();
    if (!first || !last) { toast('First and last name are required.', 'error'); return false; }
    if (!campus) { toast('A campus is required.', 'error'); return false; }
    if (!mainClass) { toast('The Main Class is required.', 'error'); return false; }
    if (!guardian) { toast('At least one guardian is required.', 'error'); return false; }
    if (!emergency) { toast('At least one emergency contact is required.', 'error'); return false; }
    var dob = wizardValue('date_of_birth');
    if (dob && !/^\d{4}-\d{2}-\d{2}$/.test(dob)) { toast('Date of birth must use YYYY-MM-DD.', 'error'); return false; }
    return true;
  }

  function renderReview() {
    var host = document.querySelector('[data-wizard-review]');
    if (!host) return;
    var year = wizard.context.options.academicYears.find(function (item) { return item.id === wizardValue('enrollment_academic_year_id'); });
    var main = wizard.context.options.classes.find(function (item) { return item.id === wizardValue('main_class_id'); });
    host.innerHTML =
      '<div class="sis-kv">' +
      '<div class="sis-kv__row"><dt>Name</dt><dd>' + esc(wizardValue('first_name') + ' ' + wizardValue('middle_name') + ' ' + wizardValue('last_name')) + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Date of birth</dt><dd>' + esc(fmtDate(wizardValue('date_of_birth'))) + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Campus</dt><dd>' + esc(wizardValue('campus')) + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Department</dt><dd>' + esc(departmentName(wizardValue('department'))) + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Academic year</dt><dd>' + esc(year ? (year.name || year.id) : '—') + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Main class</dt><dd>' + esc(main ? main.name : '—') + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Primary guardian</dt><dd>' + esc(wizardValue('guardian_full_name') + ' — ' + wizardValue('guardian_relationship')) + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Emergency contact</dt><dd>' + esc(wizardValue('emergency_full_name') + ' — ' + wizardValue('emergency_relationship')) + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Transportation</dt><dd>' + esc(transportLabel()) + '</dd></div>' +
      '<div class="sis-kv__row"><dt>Student account</dt><dd>' + accountLabel() + '</dd></div>' +
      '</div>';
  }

  function departmentName(id) {
    var dept = (wizard.context.options.departments || []).find(function (item) { return item.id === id; });
    return dept ? dept.name : '—';
  }

  function transportLabel() {
    var required = wizardValue('transportation_required') === 'yes';
    if (!required) return 'Not required';
    return wizardValue('travel_method') || 'Assigned';
  }

  function accountLabel() {
    var username = wizardValue('username').trim();
    if (!username) return 'No login account yet';
    return 'Account requested for ' + username;
  }

  function collectAdditionalClasses() {
    var rows = Array.prototype.slice.call(document.querySelectorAll('[data-additional-class]'));
    return rows.map(function (select) {
      if (!select.value) return null;
      return { class_id: select.value, status: 'active' };
    }).filter(Boolean);
  }

  function submitStudent() {
    var submit = document.querySelector('[data-wizard-submit]');
    if (submit) { submit.disabled = true; submit.textContent = 'Registering…'; }
    var yearId = wizardValue('enrollment_academic_year_id') ||
      (wizard.context.options.academicYears[0] || {}).id;
    var main = wizardValue('main_class_id');
    var profile = {
      title: wizardValue('title'),
      first_name: wizardValue('first_name').trim(),
      middle_name: wizardValue('middle_name').trim(),
      last_name: wizardValue('last_name').trim(),
      full_name: (wizardValue('first_name').trim() + ' ' + wizardValue('middle_name').trim() + ' ' + wizardValue('last_name').trim()).replace(/\s+/g, ' ').trim(),
      latin_name: wizardValue('latin_name').trim(),
      khmer_name: wizardValue('khmer_name').trim(),
      preferred_name: wizardValue('preferred_name').trim(),
      gender: wizardValue('gender'),
      date_of_birth: wizardValue('date_of_birth'),
      place_of_birth: wizardValue('place_of_birth').trim(),
      country_of_birth: wizardValue('country_of_birth').trim(),
      nationality: wizardValue('nationality').trim(),
      second_nationality: wizardValue('second_nationality').trim(),
      primary_phone: wizardValue('primary_phone').trim(),
      secondary_phone: wizardValue('secondary_phone').trim(),
      student_email: wizardValue('student_email').trim(),
      personal_email: wizardValue('personal_email').trim(),
      telegram_contact: wizardValue('telegram_contact').trim(),
      current_address: wizardValue('current_address').trim(),
      permanent_address: wizardValue('permanent_address').trim(),
      house_number: wizardValue('house_number').trim(),
      street: wizardValue('street').trim(),
      village: wizardValue('village').trim(),
      commune: wizardValue('commune').trim(),
      district: wizardValue('district').trim(),
      province: wizardValue('province').trim(),
      country: wizardValue('country').trim(),
      postcode: wizardValue('postcode').trim(),
      admission_date: wizardValue('admission_date'),
      enrollment_date: wizardValue('enrollment_date'),
      admission_type: wizardValue('admission_type'),
      previous_school: wizardValue('previous_school').trim(),
      previous_school_location: wizardValue('previous_school_location').trim(),
      previous_student_id: wizardValue('previous_student_id').trim(),
      campus: wizardValue('campus'),
      department: wizardValue('department'),
      academic_year: yearId,
      faculty: wizardValue('faculty').trim(),
      grade: main ? (wizard.context.options.classes.find(function (c) { return c.id === main; }) || {}).grade : '',
      assigned_homeroom_teacher_id: wizardValue('assigned_homeroom_teacher_id'),
      student_category: wizardValue('student_category').trim(),
      scholarship_status: wizardValue('scholarship_status'),
      scholarship_percentage: wizardValue('scholarship_percentage'),
      enrollment_status: wizardValue('enrollment_status'),
      document_verification_status: wizardValue('document_verification_status'),
      admin_remarks: wizardValue('admin_remarks').trim()
    };

    var enrollments = [{
      class_id: main,
      academic_year_id: yearId,
      status: 'active',
      is_main: true,
      enrolled_on: wizardValue('enrollment_date') || new Date().toISOString().slice(0, 10),
      homeroom_teacher_id: wizardValue('assigned_homeroom_teacher_id')
    }].concat(collectAdditionalClasses().map(function (item) {
      return { class_id: item.class_id, academic_year_id: yearId, status: 'active', is_main: false };
    }));

    var guardian = {
      kind: 'guardian',
      full_name: wizardValue('guardian_full_name').trim(),
      relationship: wizardValue('guardian_relationship').trim(),
      primary_phone: wizardValue('guardian_primary_phone').trim(),
      email: wizardValue('guardian_email').trim(),
      is_legal_guardian: wizardValue('guardian_is_legal') === 'yes' ? 1 : 0,
      is_primary_contact: wizardValue('guardian_is_primary') === 'yes' ? 1 : 0,
      status: 'active'
    };

    var emergency = {
      full_name: wizardValue('emergency_full_name').trim(),
      relationship: wizardValue('emergency_relationship').trim(),
      primary_phone: wizardValue('emergency_primary_phone').trim(),
      email: wizardValue('emergency_email').trim(),
      authorized_pickup: wizardValue('emergency_pickup') === 'yes' ? 1 : 0,
      status: 'active'
    };

    var transportation = {
      transportation_required: wizardValue('transportation_required') === 'yes' ? 1 : 0,
      travel_method: wizardValue('travel_method'),
      bus_route: wizardValue('bus_route').trim(),
      pickup_location: wizardValue('pickup_location').trim(),
      pickup_time: wizardValue('pickup_time').trim(),
      dropoff_location: wizardValue('dropoff_location').trim(),
      dropoff_time: wizardValue('dropoff_time').trim(),
      special_instructions: wizardValue('transport_special_instructions').trim(),
      status: 'active'
    };

    var accountRequest = {};
    if (wizardValue('username').trim() || wizardValue('initial_password')) {
      accountRequest = {
        create: true,
        username: wizardValue('username').trim(),
        email: wizardValue('login_email').trim(),
        initial_password: wizardValue('initial_password'),
        activation: wizardValue('activation') === 'activated' ? 'activated' : 'token'
      };
    }

    var payload = {
      profile: profile,
      enrollments: enrollments,
      guardians: [guardian],
      emergency_contacts: [emergency],
      transportation: transportation,
      account: accountRequest
    };

    post('/students', payload).then(function (result) {
      toast('Student registered successfully.', 'success');
      if (window.location) {
        var url = new URL(window.location.href);
        url.searchParams.set('id', result.id);
        window.history.replaceState(null, '', url.toString());
      }
      if (window.NGIS_SIS_PROFILE && typeof window.NGIS_SIS_PROFILE.load === 'function') {
        window.NGIS_SIS_PROFILE.load(result.id, { root: config.root });
      } else {
        directory.filters.page = 1;
        loadDirectory();
      }
    }).catch(function (error) {
      if (submit) { submit.disabled = false; submit.innerHTML = icon('check') + 'Register Student'; }
      toast(error.message, 'error');
    });
  }

  /* ── Boot ─────────────────────────────────────────────────────────────── */

  function openProfile(id) {
    if (window.NGIS_SIS_PROFILE && typeof window.NGIS_SIS_PROFILE.load === 'function') {
      window.NGIS_SIS_PROFILE.load(id, { root: config.root });
    }
  }

  function init(options) {
    config = Object.assign({ portal: 'admin', root: '#sisRoot', studentId: '', readOnly: false }, options || {});
    directory.columns = storedColumns();
    var root = document.querySelector(config.root);
    if (!root) return;

    var requestedId = config.studentId || (window.location.search.match(/[?&]id=([^&]+)/) || [])[1] || '';

    function bootDirectory() {
      renderDirectory();

      // Event delegation for bulk actions and pagination is attached per render.
      root.addEventListener('click', function (event) {
        var target = event.target.closest('[data-sis-bulk-archive],[data-sis-bulk-restore]');
        if (!target) return;
        var ids = Array.from(directory.selected);
        if (!ids.length) return;
        if (target.hasAttribute('data-sis-bulk-archive')) {
          confirm({ title: 'Archive selected students?', description: ids.length + ' student(s) will be archived. Historical records remain available.', confirmLabel: 'Archive selected', danger: true })
            .then(function (ok) { if (ok) bulkArchive(ids); });
        } else if (target.hasAttribute('data-sis-bulk-restore')) {
          confirm({ title: 'Restore selected students?', description: 'Archived records will become active again.', confirmLabel: 'Restore selected' })
            .then(function (ok) { if (ok) bulkRestore(ids); });
        }
      });

      root.addEventListener('change', function (event) {
        if (event.target.hasAttribute('data-sis-select-page')) {
          var checked = event.target.checked;
          root.querySelectorAll('[data-sis-select-row]').forEach(function (box) {
            box.checked = checked;
            var id = box.closest('tr').getAttribute('data-student-id');
            if (checked) directory.selected.add(id); else directory.selected.delete(id);
            box.closest('tr').classList.toggle('is-selected', checked);
          });
          syncBulkUI();
        }
      });
    }

    get('/context').then(function (ctx) {
      lastContext = ctx;
      if (requestedId && window.NGIS_SIS_PROFILE && typeof window.NGIS_SIS_PROFILE.load === 'function') {
        window.NGIS_SIS_PROFILE.load(requestedId, { root: config.root });
      } else {
        bootDirectory();
      }
    }).catch(function () {
      lastContext = { options: {} };
      bootDirectory();
    });
  }

  NS.VERSION = VERSION;
  NS.init = init;
  NS.api = { get: get, post: post, put: put, patch: patch, request: request };
  NS.esc = esc;
  NS.statusHtml = statusHtml;
  NS.openProfile = openProfile;
  NS.openCreateWizard = openCreateWizard;
  NS.renderDirectory = renderDirectory;
  NS.contextOptions = contextOptions;
  NS.isDirty = function () { return false; };
})();