/* ==========================================================================
   NGIS Student Information Management — profile module (shared Admin/Principal/Teacher/Student)
   Data contract: backend/student_information_api.py + sis_service.py
   ========================================================================== */
(function () {
  'use strict';

  var API = '/api/sis';
  var NS = window.NGIS_SIS_PROFILE || (window.NGIS_SIS_PROFILE = {});
  var VERSION = '1.0.0';

  var Profile = {
    id: null,
    data: null,
    root: null,
    portal: 'admin',
    readOnly: false,
    ctx: null,
    dirty: false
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

  function blank(value) {
    return norm(value) === '' ? '—' : norm(value);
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

  function initials(name) {
    var parts = String(name || '').trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return '?';
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function icon(name, className) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      var html = window.NGIS.icon(name);
      if (html) return className ? html.replace(/<svg /, '<svg class="' + className + '" ') : html;
    }
    return '';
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

  function photoUrl(id) {
    return API + '/students/' + encodeURIComponent(id) + '/photo';
  }

  function loadAvatar(el, id) {
    if (!el || !id) return;
    el.textContent = initials(id);
    var img = document.createElement('img');
    img.alt = '';
    img.addEventListener('error', function () {
      if (img.parentNode) img.parentNode.replaceChild(document.createTextNode(initials(id)), img);
    });
    fetch(photoUrl(id), {
      headers: { Authorization: 'Bearer ' + authToken() },
      credentials: 'same-origin'
    }).then(function (response) {
      if (!response.ok) throw new Error('no photo');
      return response.blob();
    }).then(function (blob) {
      img.src = URL.createObjectURL(blob);
      el.replaceChildren(img);
    }).catch(function () {
      el.textContent = initials(id);
    });
  }

  /* ── HTTP ─────────────────────────────────────────────────────────────── */

  function authToken() {
    if (window.Auth && typeof window.Auth.getToken === 'function') {
      var value = window.Auth.getToken();
      if (value) return value;
    }
    return localStorage.getItem('ngis_token') || '';
  }

  function demoToken() {
    try {
      var user = JSON.parse(localStorage.getItem('ngis_user') || 'null');
      var role = (user && (user.role || user.person_type)) ? String(user.role || user.person_type).toLowerCase() : Profile.portal;
      if (role === 'superadmin') role = 'admin';
      return 'mock-jwt-token-' + role;
    } catch (e) { return 'mock-jwt-token-' + Profile.portal; }
  }

  function sisRequest(method, path, body, options) {
    options = options || {};
    var headers = { 'Accept': 'application/json' };
    var auth = options.token || authToken() || demoToken();
    if (auth) headers.Authorization = 'Bearer ' + auth;
    var isForm = typeof FormData !== 'undefined' && body instanceof FormData;
    var init = { method: method, headers: headers, credentials: 'same-origin' };
    if (isForm) init.body = body;
    else if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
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

  function get(path, options) { return sisRequest('GET', path, undefined, options); }
  function post(path, body, options) { return sisRequest('POST', path, body, options); }
  function put(path, body, options) { return sisRequest('PUT', path, body, options); }
  function patch(path, body, options) { return sisRequest('PATCH', path, body, options); }
  function del(path, options) { return sisRequest('DELETE', path, undefined, options); }

  /* ── Context / options ───────────────────────────────────────────────── */

  function contextOptions() {
    var options = (Profile.ctx && Profile.ctx.options) || {};
    return {
      campuses: (options.campuses || []).map(String),
      departments: (options.departments || []).map(function (d) { return { id: d.id, name: d.name || d.id }; }),
      years: (options.academicYears || []).map(function (y) { return { id: y.id, name: y.name || y.id }; }),
      classes: (options.classes || []),
      teachers: (options.teachers || []),
      activityCategories: (options.activityCategories || []),
      admissionTypes: (options.admissionTypes || [])
    };
  }

  function optionSelect(id, name, value, list, placeholder, required) {
    var html = '<option value="">' + esc(placeholder || 'Select') + '</option>';
    list.forEach(function (item) {
      var key = typeof item === 'string' ? item : (item.id !== undefined ? item.id : item);
      var text = typeof item === 'string' ? item : (item.name || item.label || item.id || key);
      html += '<option value="' + esc(key) + '"' + (String(key) === String(value) ? ' selected' : '') + '>' + esc(text) + '</option>';
    });
    return '<select class="sis-select" id="' + esc(id) + '" name="' + esc(name) + '"' + (required ? ' required' : '') + '>' + html + '</select>';
  }

  function inputField(id, name, type, value, placeholder, required) {
    return '<input class="sis-input" type="' + esc(type) + '" id="' + esc(id) + '" name="' + esc(name) + '"' +
      ' value="' + esc(value) + '"' + (required ? ' required' : '') + (placeholder ? ' placeholder="' + esc(placeholder) + '"' : '') + '>';
  }

  /* ── Modal ───────────────────────────────────────────────────────────── */

  function modal(options) {
    options = options || {};
    var backdrop = document.createElement('div');
    backdrop.className = 'sis-modal-backdrop';
    backdrop.hidden = true;
    var wide = options.wide ? ' sis-modal--wide' : '';
    var full = options.full ? ' sis-modal--full' : '';
    backdrop.innerHTML =
      '<div class="sis-modal' + wide + full + ' ngis-modal-panel" role="dialog" aria-modal="true" aria-labelledby="sisProfileModalTitle">' +
      '<div class="sis-modal__head">' +
      '<div><h2 id="sisProfileModalTitle">' + esc(options.title || '') + '</h2>' +
      (options.description ? '<p>' + esc(options.description) + '</p>' : '') + '</div>' +
      '<button type="button" class="sis-btn sis-btn--icon sis-btn--ghost" data-sis-close aria-label="Close dialog">' +
      icon('close') + '</button>' +
      '</div>' +
      '<div class="sis-modal__body">' + (options.body || '') + '</div>' +
      (options.foot ? '<div class="sis-modal__foot">' + options.foot + '</div>' : '') +
      '</div>';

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

    return { element: backdrop, body: backdrop.querySelector('.sis-modal__body'), foot: backdrop.querySelector('.sis-modal__foot'), close: close };
  }

  function confirmUnsaved() {
    if (!Profile.dirty) return true;
    return new Promise(function (resolve) {
      var m = modal({
        title: 'Unsaved changes',
        description: 'You have unsaved changes on this student record.',
        body: 'Leave without saving?',
        foot: '<button type="button" class="sis-btn" data-sis-cancel>Stay</button>' +
          '<button type="button" class="sis-btn sis-btn--primary" data-sis-ok>Leave anyway</button>'
      });
      m.body.querySelector('[data-sis-cancel]').addEventListener('click', function () { m.close(); resolve(false); });
      m.body.querySelector('[data-sis-ok]').addEventListener('click', function () { Profile.dirty = false; m.close(); resolve(true); });
    });
  }

  function markDirty() { Profile.dirty = true; }

  /* ── Load / render ───────────────────────────────────────────────────── */

  function load(id, options) {
    options = options || {};
    Profile.id = id;
    Profile.root = options.root ? document.querySelector(options.root) : document.querySelector('#sisRoot');
    Profile.dirty = false;
    if (!Profile.root) return;
    Profile.root.innerHTML =
      '<div data-ngis-sis class="sis-profile">' +
      '<div class="sis-state"><div class="sis-skeleton" style="width:40px;height:40px;border-radius:50%"></div>' +
      '<div class="sis-skeleton" style="width:44%;height:20px;margin-top:12px"></div>' +
      '<div class="sis-skeleton" style="width:30%;height:16px;margin-top:8px"></div>' +
      '<p class="sis-small sis-muted" style="margin-top:12px">Loading student record…</p></div>' +
      '</div>';

    Promise.all([getProfile(id), getContext()]).then(function (results) {
      Profile.data = results[0];
      Profile.ctx = results[1];
      renderProfile();
    }).catch(function (error) {
      if (Profile.root) Profile.root.innerHTML =
        '<div data-ngis-sis class="sis-profile"><div class="sis-state sis-state--error">' +
        '<strong>Could not load student record.</strong><span>' + esc(error.message) + '</span>' +
        '<br><button type="button" class="sis-btn sis-btn--sm" data-sis-retry>Retry</button></div></div>';
      Profile.root.querySelectorAll('[data-sis-retry]').forEach(function (button) {
        button.addEventListener('click', function () { load(id, options); });
      });
    });
  }

  function getProfile(id) {
    return get('/students/' + encodeURIComponent(id)).then(function (data) {
      Profile.data = data;
      return data;
    });
  }

  function getContext() {
    return get('/context').then(function (data) {
      Profile.ctx = data;
      return data;
    });
  }

  function renderProfile() {
    if (!Profile.root || !Profile.data) return;
    var data = Profile.data;
    var student = data.student || {};
    var caps = data.permissions || data.student && data.student.capabilities || {};
    var account = data.account || {};
    var personal = data.personal || {};
    var role = caps.role || Profile.portal;
    var canEdit = caps.canEditStudent || caps.canManage;
    var canManage = caps.canManage;
    var canManageAccount = caps.canManageAccount;
    var canManageDocs = caps.canManageDocuments;
    var canViewAudit = caps.canViewAudit;
    var canViewGuardian = caps.canViewGuardianContact;
    var canViewEmergency = caps.canViewEmergencyContacts;
    var canViewTransport = caps.canViewTransportation;
    var canViewMedical = caps.canViewMedical || caps.canViewEmergencyMedical;
    var canViewDocs = caps.canManageDocuments || caps.canViewSensitiveDocuments;
    var canViewActivities = caps.canViewLearningSupport;

    var tabs = [
      { id: 'profile', label: 'Profile' },
      { id: 'enrollments', label: 'Enrollments' }
    ];
    if (canViewGuardian) tabs.push({ id: 'guardians', label: 'Guardians' });
    if (canViewEmergency) tabs.push({ id: 'emergency', label: 'Emergency Contacts' });
    if (canViewTransport) tabs.push({ id: 'transportation', label: 'Transportation' });
    if (canViewMedical) tabs.push({ id: 'medical', label: 'Health' });
    if (canViewDocs) tabs.push({ id: 'documents', label: 'Documents' });
    if (canViewActivities) tabs.push({ id: 'activities', label: 'Activities' });
    if (canManageAccount) tabs.push({ id: 'account', label: 'Account' });
    if (canViewAudit) tabs.push({ id: 'audit', label: 'Audit History' });
    if (canManage || caps.canRequestChange) tabs.push({ id: 'change-requests', label: 'Change Requests' });

    var tabHtml = tabs.map(function (t) {
      return '<button type="button" class="sis-tab-btn" data-sis-tab="' + esc(t.id) + '"' +
        (t.id === 'profile' ? ' aria-selected="true"' : '') + '>' + esc(t.label) + '</button>';
    }).join('');

    var panelHtml = tabs.map(function (t) {
      return '<div class="sis-panel" data-sis-tab-panel="' + esc(t.id) + '">' + renderPanel(t.id) + '</div>';
    }).join('');

    var actions = [];
    if (canEdit) actions.push('<button type="button" class="sis-btn" data-sis-edit-profile>' + icon('edit') + ' Edit profile</button>');
    if (canManage) {
      if (student.enrollment_status === 'archived') actions.push('<button type="button" class="sis-btn sis-btn--primary" data-sis-restore>' + icon('undo') + ' Restore student</button>');
      else actions.push('<button type="button" class="sis-btn sis-btn--danger" data-sis-archive>' + icon('archive') + ' Archive student</button>');
    }
    if (canManageDocs) actions.push('<button type="button" class="sis-btn" data-sis-upload-doc>' + icon('upload') + ' Upload document</button>');

    Profile.root.innerHTML =
      '<div data-ngis-sis class="sis-profile" id="sisProfileRoot">' +
      '<div class="sis-profile-head">' +
      '<div class="sis-profile-head__identity">' +
      '<div class="sis-profile-head__avatar" data-sis-avatar="' + esc(student.id || '') + '">' + esc(initials(student.name)) + '</div>' +
      '<div>' +
      '<div class="sis-profile-head__name">' + esc(student.name || 'Unnamed student') + '</div>' +
      '<div class="sis-profile-head__meta">' +
      blank(student.enrollment_status) + ' · ' + blank(student.grade) + ' · ' +
      (account.status ? esc(account.status) : '—') +
      '</div>' +
      '</div>' +
      '</div>' +
      '<div class="sis-profile-head__actions">' +
      '<button type="button" class="sis-btn" data-sis-back-to-directory>' + icon('arrow-left') + ' Back to directory</button>' +
      actions.join('') +
      '</div>' +
      '</div>' +
      '<div class="sis-tabs" role="tablist" aria-label="Student record sections">' + tabHtml + '</div>' +
      panelHtml +
      '</div>';

    var root = Profile.root.querySelector('#sisProfileRoot');
    root.querySelectorAll('[data-sis-tab]').forEach(function (button) {
      button.addEventListener('click', function () {
        var id = button.getAttribute('data-sis-tab');
        if (!Profile.dirty) { showTab(id); return; }
        confirmUnsaved().then(function (ok) { if (ok) showTab(id); });
      });
    });
    var back = root.querySelector('[data-sis-back-to-directory]');
    if (back) back.addEventListener('click', function () {
      if (Profile.dirty && !confirmUnsaved()) return;
      if (window.NGIS_SIS && typeof window.NGIS_SIS.renderDirectory === 'function') window.NGIS_SIS.renderDirectory();
    });
    var editBtn = root.querySelector('[data-sis-edit-profile]');
    if (editBtn) editBtn.addEventListener('click', openProfileEditModal);
    var archiveBtn = root.querySelector('[data-sis-archive]');
    if (archiveBtn) archiveBtn.addEventListener('click', archiveStudent);
    var restoreBtn = root.querySelector('[data-sis-restore]');
    if (restoreBtn) restoreBtn.addEventListener('click', restoreStudent);
    var uploadDoc = root.querySelector('[data-sis-upload-doc]');
    if (uploadDoc) uploadDoc.addEventListener('click', openDocumentUploadModal);
    showTab('profile');
  }

  function showTab(id) {
    var root = Profile.root.querySelector('#sisProfileRoot');
    if (!root) return;
    root.querySelectorAll('[data-sis-tab]').forEach(function (button) {
      button.setAttribute('aria-selected', button.getAttribute('data-sis-tab') === id ? 'true' : 'false');
    });
    root.querySelectorAll('[data-sis-tab-panel]').forEach(function (panel) {
      panel.classList.toggle('is-active', panel.getAttribute('data-sis-tab-panel') === id);
    });
    Profile.dirty = false;
  }

  function renderPanel(id) {
    var data = Profile.data;
    var student = data.student || {};
    var personal = data.personal || {};
    var account = data.account || {};
    switch (id) {
      case 'profile': return renderProfilePanel();
      case 'enrollments': return renderEnrollmentsPanel();
      case 'guardians': return renderGuardiansPanel();
      case 'emergency': return renderEmergencyPanel();
      case 'transportation': return renderTransportationPanel();
      case 'medical': return renderMedicalPanel();
      case 'documents': return renderDocumentsPanel();
      case 'activities': return renderActivitiesPanel();
      case 'account': return renderAccountPanel();
      case 'audit': return renderAuditPanel();
      case 'change-requests': return renderChangeRequestsPanel();
      default: return '<div class="sis-state">No content available for this section.</div>';
    }
  }

  /* ── Profile panel ───────────────────────────────────────────────────── */

  function kv(label, value) {
    return '<div class="sis-kv__row"><dt>' + esc(label) + '</dt><dd>' + esc(value) + '</dd></div>';
  }

  function renderProfilePanel() {
    var personal = Profile.data.personal || {};
    var student = Profile.data.student || {};
    var account = Profile.data.account || {};
    var main = personal.main_class ? esc(personal.main_class) : 'Main class not assigned';
    var html =
      '<div class="sis-kv">' +
      kv('Full name', student.name || '—') +
      kv('Preferred name', blank(personal.preferred_name)) +
      kv('Title', blank(personal.title)) +
      kv('Gender', blank(personal.gender)) +
      kv('Date of birth', fmtDate(personal.date_of_birth)) +
      kv('Place of birth', blank(personal.place_of_birth)) +
      kv('Country of birth', blank(personal.country_of_birth)) +
      kv('Nationality', blank(personal.nationality)) +
      kv('Second nationality', blank(personal.second_nationality)) +
      kv('Khmer name', blank(personal.khmer_name)) +
      kv('Latin name', blank(personal.latin_name)) +
      kv('Primary phone', blank(personal.primary_phone)) +
      kv('Secondary phone', blank(personal.secondary_phone)) +
      kv('Student email', blank(personal.student_email)) +
      kv('Personal email', blank(personal.personal_email)) +
      kv('Telegram', blank(personal.telegram_contact)) +
      kv('Current address', blank(personal.current_address)) +
      kv('Permanent address', blank(personal.permanent_address)) +
      kv('House / building', blank(personal.house_number)) +
      kv('Street', blank(personal.street)) +
      kv('Village / commune', blank(personal.village || '') + (personal.commune ? ' · ' + esc(personal.commune) : '') || '—') +
      kv('District', blank(personal.district)) +
      kv('Province', blank(personal.province)) +
      kv('Country', blank(personal.country)) +
      kv('Postcode', blank(personal.postcode)) +
      kv('Campus', blank(personal.campus)) +
      kv('Department', blank(personal.department)) +
      kv('Academic year', blank(personal.academic_year)) +
      kv('Grade', blank(personal.grade)) +
      kv('Main class', main) +
      kv('Enrollment status', statusHtml(student.enrollment_status)) +
      kv('Homeroom teacher', blank(personal.assigned_homeroom_teacher_id || personal.assigned_academic_advisor_id)) +
      kv('Admission date', fmtDate(personal.admission_date)) +
      kv('Enrollment date', fmtDate(personal.enrollment_date)) +
      kv('Admission type', blank(personal.admission_type)) +
      kv('Previous school', blank(personal.previous_school)) +
      kv('Student category', blank(personal.student_category)) +
      kv('Scholarship', blank(personal.scholarship_status) + (personal.scholarship_percentage ? ' · ' + esc(personal.scholarship_percentage) + '%' : '')) +
      kv('Document verification', blank(personal.document_verification_status)) +
      kv('Admin remarks', blank(personal.admin_remarks)) +
      '</div>';
    var accountHtml = account && account.status ?
      '<div class="sis-card"><div class="sis-card__head"><div><h3>Student account</h3><p>Login account linked to this record.</p></div></div>' +
      '<div class="sis-kv">' +
      kv('Username', blank(account.username)) +
      kv('Email', blank(account.email)) +
      kv('Role', blank(account.role)) +
      kv('Status', statusHtml(account.status)) +
      kv('Activation', blank(account.activation_status)) +
      kv('Created', fmtDateTime(account.created_at)) +
      kv('Last login', fmtDateTime(account.last_login)) +
      '</div></div>' : '';
    return html + accountHtml;
  }

  /* ── Enrollments panel ───────────────────────────────────────────────── */

  function yearName(id) {
    var y = (contextOptions().years || []).find(function (item) { return item.id === id; });
    return y ? y.name : (id || '—');
  }

  function classLabel(id) {
    var c = (contextOptions().classes || []).find(function (item) { return item.id === id; });
    return c ? (c.name + ' — ' + c.department + ' — ' + c.grade) : (id || '—');
  }

  function renderEnrollmentsPanel() {
    var data = Profile.data;
    var enrollments = Array.isArray(data.academic && data.academic.enrollments) ? data.academic.enrollments : [];
    var caps = Profile.data.permissions || {};
    var canEdit = caps.canEditStudent || caps.canManage;
    var rows = enrollments.map(function (e) {
      var isMain = e.is_main ? ' <span class="sis-small sis-muted">Main</span>' : '';
      var actions = '';
      if (canEdit) {
        actions += '<button type="button" class="sis-btn sis-btn--sm" data-sis-enrollment-set-main="' + esc(e.class_id) + '"' +
          ' data-sis-enrollment-year="' + esc(e.academic_year_id) + '"' + (e.is_main ? ' disabled' : '') + '>' + icon('target') + ' Set main</button> ';
        actions += '<button type="button" class="sis-btn sis-btn--sm sis-btn--ghost" data-sis-enrollment-edit="' + esc(e.class_id) + '"' +
          ' data-sis-enrollment-year="' + esc(e.academic_year_id) + '">' + icon('edit') + '</button> ';
        if (!e.is_main) {
          actions += '<button type="button" class="sis-btn sis-btn--sm sis-btn--danger" data-sis-enrollment-withdraw="' + esc(e.class_id) + '"' +
            ' data-sis-enrollment-year="' + esc(e.academic_year_id) + '">' + icon('trash') + '</button>';
        }
      }
      return '<tr data-enrollment-row>' +
        '<td>' + esc(yearName(e.academic_year_id)) + '</td>' +
        '<td>' + esc(classLabel(e.class_id)) + '</td>' +
        '<td>' + esc(e.department || '—') + '</td>' +
        '<td>' + esc(e.grade || '—') + '</td>' +
        '<td>' + statusHtml(e.status) + '</td>' +
        '<td class="sis-col-num">' + esc(isMain) + '</td>' +
        '<td>' + esc(e.homeroom_teacher_id || '—') + '</td>' +
        '<td>' + fmtDate(e.enrolled_on) + '</td>' +
        '<td class="sis-col-actions">' + actions + '</td>' +
        '</tr>';
    }).join('');

    var addButton = canEdit ?
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-enrollment-add>' + icon('add') + ' Add enrollment</button>' : '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Academic enrollments</h3><p>Main Class is the primary placement; Additional Classes are secondary and never overwrite it.</p></div>' +
      addButton + '</div>' +
      '<div class="sis-table-wrap"><table class="sis-table">' +
      '<thead><tr><th>Academic year</th><th>Class</th><th>Department</th><th>Grade</th><th>Status</th><th>Main</th><th>Homeroom teacher</th><th>Enrolled on</th><th style="width:220px">Actions</th></tr></thead>' +
      '<tbody data-sis-enrollment-body>' + (rows || '<tr><td colspan="9"><div class="sis-state" style="padding:20px">No enrollments.</div></td></tr>') + '</tbody>' +
      '</table></div></div>';
  }

  function bindEnrollmentActions(root) {
    var caps = Profile.data.permissions || {};
    var canEdit = caps.canEditStudent || caps.canManage;
    if (!canEdit) return;
    root.querySelectorAll('[data-sis-enrollment-add]').forEach(function (button) {
      button.addEventListener('click', openEnrollmentAddModal);
    });
    root.querySelectorAll('[data-sis-enrollment-set-main]').forEach(function (button) {
      if (button.disabled) return;
      button.addEventListener('click', function () {
        var classId = button.getAttribute('data-sis-enrollment-class') || button.getAttribute('data-sis-enrollment-set-main');
        var yearId = button.getAttribute('data-sis-enrollment-year');
        setMainClass(classId, yearId);
      });
    });
    root.querySelectorAll('[data-sis-enrollment-edit]').forEach(function (button) {
      button.addEventListener('click', function () {
        openEnrollmentEditModal(button.getAttribute('data-sis-enrollment-edit'), button.getAttribute('data-sis-enrollment-year'));
      });
    });
    root.querySelectorAll('[data-sis-enrollment-withdraw]').forEach(function (button) {
      button.addEventListener('click', function () {
        var classId = button.getAttribute('data-sis-enrollment-withdraw');
        var yearId = button.getAttribute('data-sis-enrollment-year');
        var reason = prompt('Enter a reason for withdrawing this Additional Class.');
        if (!reason) return;
        del('/students/' + encodeURIComponent(Profile.id) + '/enrollments/' + encodeURIComponent(yearId) + '/' + encodeURIComponent(classId), { token: authToken() }).then(function () {
          toast('Enrollment withdrawn.', 'success');
          reloadProfile();
        }).catch(function (error) { toast(error.message, 'error'); });
      });
    });
  }

  function setMainClass(classId, yearId) {
    var reason = prompt('Enter a reason for changing the Main Class.');
    if (!reason) return;
    post('/students/' + encodeURIComponent(Profile.id) + '/enrollments/main', {
      class_id: classId,
      academic_year_id: yearId,
      reason: reason
    }).then(function () {
      toast('Main Class updated.', 'success');
      reloadProfile();
    }).catch(function (error) { toast(error.message, 'error'); });
  }

  function openEnrollmentAddModal() {
    var opts = contextOptions();
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('enr-class-name', 'class_name', 'text', '', 'Class name') +
      optionSelect('enr-class-id', 'class_id', '', opts.classes, 'Select class', true) +
      optionSelect('enr-year-id', 'academic_year_id', (opts.years[0] || {}).id || '', opts.years, 'Academic year', true) +
      '</div>' +
      '<div class="sis-form__row sis-form__row--3">' +
      optionSelect('enr-status', 'status', 'active', ['active', 'pending', 'inactive'], 'Status', true) +
      '<input type="text" class="sis-input" id="enr-enrolled-on" name="enrolled_on" placeholder="Enrolled on (YYYY-MM-DD)">' +
      '<label style="display:inline-flex;align-items:center;gap:6px;margin:0"><input type="checkbox" id="enr-is-main" name="is_main" style="width:16px;height:16px"> Make this the Main Class</label>' +
      '</div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-enrollment-save>Add enrollment</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: 'Add academic enrollment', body: body });
    m.body.querySelector('[data-sis-enrollment-save]').addEventListener('click', function () {
      var classId = m.body.querySelector('#enr-class-id').value;
      var yearId = m.body.querySelector('#enr-year-id').value;
      if (!classId || !yearId) { toast('Class and academic year are required.', 'error'); return; }
      var payload = {
        class_id: classId,
        academic_year_id: yearId,
        status: m.body.querySelector('#enr-status').value || 'active',
        enrolled_on: m.body.querySelector('#enr-enrolled-on').value,
        is_main: m.body.querySelector('#enr-is-main').checked,
        reason: 'Enrollment added'
      };
      post('/students/' + encodeURIComponent(Profile.id) + '/enrollments', payload).then(function () {
        toast('Enrollment added.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  function openEnrollmentEditModal(classId, yearId) {
    var current = nextEnrollment(classId, yearId);
    if (!current) return;
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' +
      '<div class="sis-form__field"><label>Class</label><div class="sis-small sis-muted">' + esc(classLabel(current.class_id)) + '</div></div>' +
      '<div class="sis-form__field"><label>Academic year</label><div class="sis-small sis-muted">' + esc(yearName(current.academic_year_id)) + '</div></div>' +
      optionSelect('enr-edit-status', 'status', current.status || 'active', ['active', 'pending', 'inactive', 'withdrawn'], 'Status', true) +
      '</div>' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('enr-edit-enrolled-on', 'enrolled_on', 'text', current.enrolled_on || '', 'Enrolled on') +
      inputField('enr-edit-completion', 'completion_date', 'text', current.completion_date || '', 'Completion date') +
      inputField('enr-edit-homeroom', 'homeroom_teacher_id', 'text', current.homeroom_teacher_id || '', 'Homeroom teacher') +
      '</div>' +
      '<div class="sis-form__row">' +
      inputField('enr-edit-remarks', 'remarks', 'text', current.remarks || '', 'Remarks') +
      '</div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-enrollment-update>Save changes</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: 'Edit enrollment', body: body });
    m.body.querySelector('[data-sis-enrollment-update]').addEventListener('click', function () {
      var payload = {
        class_id: classId,
        academic_year_id: yearId,
        status: m.body.querySelector('#enr-edit-status').value || 'active',
        enrolled_on: m.body.querySelector('#enr-edit-enrolled-on').value,
        completion_date: m.body.querySelector('#enr-edit-completion').value,
        homeroom_teacher_id: m.body.querySelector('#enr-edit-homeroom').value,
        remarks: m.body.querySelector('#enr-edit-remarks').value,
        reason: 'Enrollment details updated'
      };
      put('/students/' + encodeURIComponent(Profile.id) + '/enrollments', payload).then(function () {
        toast('Enrollment updated.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  function nextEnrollment(classId, yearId) {
    var enrollments = Array.isArray(Profile.data.academic && Profile.data.academic.enrollments) ? Profile.data.academic.enrollments : [];
    return enrollments.find(function (e) { return e.class_id === classId && e.academic_year_id === yearId; });
  }

  /* ── Guardians panel ─────────────────────────────────────────────────── */

  function renderGuardiansPanel() {
    var guardians = Array.isArray(Profile.data.guardians) ? Profile.data.guardians : [];
    var caps = Profile.data.permissions || {};
    var canEdit = caps.canEditStudent || caps.canManage;
    var items = guardians.map(function (g) {
      var actions = canEdit ?
        '<button type="button" class="sis-btn sis-btn--sm sis-btn--ghost" data-sis-guardian-edit="' + esc(g.id) + '">' + icon('edit') + '</button> ' +
        '<button type="button" class="sis-btn sis-btn--sm sis-btn--danger" data-sis-guardian-delete="' + esc(g.id) + '">' + icon('trash') + '</button>' : '';
      return '<div class="sis-list__item" data-guardian-id="' + esc(g.id) + '">' +
        '<div class="sis-list__item__body">' +
        '<strong>' + esc(g.full_name) + '</strong>' +
        '<span>' + esc(g.relationship || '—') + ' · ' + esc(g.primary_phone || '—') + (g.email ? ' · ' + esc(g.email) : '') + '</span>' +
        '<span style="margin-left:auto">' + statusHtml(g.status) + '</span>' +
        '</div>' +
        '<div class="sis-list__item__actions">' + actions + '</div>' +
        '</div>';
    }).join('');
    var addButton = canEdit ?
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-guardian-add>' + icon('add') + ' Add guardian</button>' : '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Guardians</h3><p>Legal and emergency guardians for this student.</p></div>' +
      addButton + '</div>' +
      '<div class="sis-list">' + (items || '<div class="sis-state" style="padding:20px">No guardians recorded.</div>') + '</div>' +
      '</div>';
  }

  function bindGuardianActions(root) {
    var canEdit = (Profile.data.permissions || {}).canEditStudent || (Profile.data.permissions || {}).canManage;
    if (!canEdit) return;
    root.querySelectorAll('[data-sis-guardian-add]').forEach(function (button) {
      button.addEventListener('click', openGuardianModal);
    });
    root.querySelectorAll('[data-sis-guardian-edit]').forEach(function (button) {
      button.addEventListener('click', function () { openGuardianModal(button.getAttribute('data-sis-guardian-edit')); });
    });
    root.querySelectorAll('[data-sis-guardian-delete]').forEach(function (button) {
      button.addEventListener('click', function () {
        var id = button.getAttribute('data-sis-guardian-delete');
        if (!confirm('Delete this guardian?')) return;
        del('/students/' + encodeURIComponent(Profile.id) + '/guardians/' + encodeURIComponent(id)).then(function () {
          toast('Guardian removed.', 'success');
          reloadProfile();
        }).catch(function (error) { toast(error.message, 'error'); });
      });
    });
  }

  function openGuardianModal(id) {
    var existing = findGuardian(id);
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('gd-full-name', 'full_name', 'text', existing ? existing.full_name : '', 'Full name', true) +
      inputField('gd-relationship', 'relationship', 'text', existing ? existing.relationship : '', 'Relationship', true) +
      inputField('gd-primary-phone', 'primary_phone', 'tel', existing ? existing.primary_phone : '', 'Primary phone', true) +
      '</div>' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('gd-email', 'email', 'email', existing ? existing.email : '', 'Email') +
      inputField('gd-occupation', 'occupation', 'text', existing ? existing.occupation : '', 'Occupation') +
      '<div class="sis-form__field"><label>Legal guardian</label>' +
      optionSelect('gd-is-legal', 'is_legal_guardian', existing ? (existing.is_legal_guardian ? 'yes' : 'no') : 'yes', [{ id: 'yes', name: 'Yes' }, { id: 'no', name: 'No' }], '', true) +
      '</div>' +
      '<div class="sis-form__field"><label>Primary contact</label>' +
      optionSelect('gd-is-primary', 'is_primary_contact', existing ? (existing.is_primary_contact ? 'yes' : 'no') : 'no', [{ id: 'yes', name: 'Yes' }, { id: 'no', name: 'No' }], '', true) +
      '</div>' +
      '<div class="sis-form__field"><label>Status</label>' +
      optionSelect('gd-status', 'status', existing ? existing.status : 'active', [{ id: 'active', name: 'Active' }, { id: 'inactive', name: 'Inactive' }], '', true) +
      '</div>' +
      '</div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-guardian-save>' + (existing ? 'Save guardian' : 'Add guardian') + '</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: existing ? 'Edit guardian' : 'Add guardian', body: body });
    m.body.querySelector('[data-sis-guardian-save]').addEventListener('click', function () {
      var payload = {
        kind: 'guardian',
        full_name: m.body.querySelector('#gd-full-name').value,
        relationship: m.body.querySelector('#gd-relationship').value,
        primary_phone: m.body.querySelector('#gd-primary-phone').value,
        email: m.body.querySelector('#gd-email').value,
        occupation: m.body.querySelector('#gd-occupation').value,
        is_legal_guardian: m.body.querySelector('#gd-is-legal').value === 'yes',
        is_primary_contact: m.body.querySelector('#gd-is-primary').value === 'yes',
        status: m.body.querySelector('#gd-status').value || 'active',
        reason: existing ? 'Guardian updated' : 'Guardian added'
      };
      if (!payload.full_name || !payload.relationship || !payload.primary_phone) { toast('Name, relationship and primary phone are required.', 'error'); return; }
      var req = id ?
        put('/students/' + encodeURIComponent(Profile.id) + '/guardians/' + encodeURIComponent(id), payload) :
        post('/students/' + encodeURIComponent(Profile.id) + '/guardians', payload);
      req.then(function () {
        toast(existing ? 'Guardian updated.' : 'Guardian added.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  function findGuardian(id) {
    return Array.isArray(Profile.data.guardians) ? Profile.data.guardians.find(function (g) { return g.id === id; }) : null;
  }

  /* ── Emergency contacts panel ────────────────────────────────────────── */

  function renderEmergencyPanel() {
    var contacts = Array.isArray(Profile.data.emergency_contacts) ? Profile.data.emergency_contacts : [];
    var caps = Profile.data.permissions || {};
    var canEdit = caps.canEditStudent || caps.canManage;
    var items = contacts.map(function (c) {
      var actions = canEdit ?
        '<button type="button" class="sis-btn sis-btn--sm sis-btn--ghost" data-sis-contact-edit="' + esc(c.id) + '">' + icon('edit') + '</button> ' +
        '<button type="button" class="sis-btn sis-btn--sm sis-btn--danger" data-sis-contact-delete="' + esc(c.id) + '">' + icon('trash') + '</button>' : '';
      return '<div class="sis-list__item" data-contact-id="' + esc(c.id) + '">' +
        '<div class="sis-list__item__body">' +
        '<strong>' + esc(c.full_name) + '</strong>' +
        '<span>' + esc(c.relationship || '—') + ' · ' + esc(c.primary_phone || '—') + (c.secondary_phone ? ' / ' + esc(c.secondary_phone) : '') + (c.email ? ' · ' + esc(c.email) : '') + '</span>' +
        '<span style="margin-left:auto">' + statusHtml(c.status) + '</span>' +
        '</div>' +
        '<div class="sis-list__item__actions">' + actions + '</div>' +
        '</div>';
    }).join('');
    var addButton = canEdit ?
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-contact-add>' + icon('add') + ' Add emergency contact</button>' : '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Emergency contacts</h3><p>Authorized people for immediate safety and pickup.</p></div>' +
      addButton + '</div>' +
      '<div class="sis-list">' + (items || '<div class="sis-state" style="padding:20px">No emergency contacts recorded.</div>') + '</div>' +
      '</div>';
  }

  function bindEmergencyActions(root) {
    var canEdit = (Profile.data.permissions || {}).canEditStudent || (Profile.data.permissions || {}).canManage;
    if (!canEdit) return;
    root.querySelectorAll('[data-sis-contact-add]').forEach(function (button) { button.addEventListener('click', openContactModal); });
    root.querySelectorAll('[data-sis-contact-edit]').forEach(function (button) { button.addEventListener('click', function () { openContactModal(button.getAttribute('data-sis-contact-edit')); }); });
    root.querySelectorAll('[data-sis-contact-delete]').forEach(function (button) {
      button.addEventListener('click', function () {
        var id = button.getAttribute('data-sis-contact-delete');
        if (!confirm('Delete this emergency contact?')) return;
        del('/students/' + encodeURIComponent(Profile.id) + '/emergency-contacts/' + encodeURIComponent(id)).then(function () {
          toast('Emergency contact removed.', 'success');
          reloadProfile();
        }).catch(function (error) { toast(error.message, 'error'); });
      });
    });
  }

  function openContactModal(id) {
    var existing = findContact(id);
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('emg-full-name', 'full_name', 'text', existing ? existing.full_name : '', 'Full name', true) +
      inputField('emg-relationship', 'relationship', 'text', existing ? existing.relationship : '', 'Relationship', true) +
      inputField('emg-primary-phone', 'primary_phone', 'tel', existing ? existing.primary_phone : '', 'Primary phone', true) +
      '</div>' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('emg-secondary-phone', 'secondary_phone', 'tel', existing ? existing.secondary_phone : '', 'Secondary phone') +
      inputField('emg-email', 'email', 'email', existing ? existing.email : '', 'Email') +
      inputField('emg-priority', 'priority', 'number', existing ? existing.priority : '', 'Priority') +
      '</div>' +
      '<div class="sis-form__row sis-form__row--3">' +
      '<div class="sis-form__field"><label>Authorized pickup</label>' +
      optionSelect('emg-pickup', 'authorized_pickup', existing ? (existing.authorized_pickup ? 'yes' : 'no') : 'yes', [{ id: 'yes', name: 'Yes' }, { id: 'no', name: 'No' }], '', true) +
      '</div>' +
      '<div class="sis-form__field"><label>Status</label>' +
      optionSelect('emg-status', 'status', existing ? existing.status : 'active', [{ id: 'active', name: 'Active' }, { id: 'inactive', name: 'Inactive' }], '', true) +
      '</div>' +
      '</div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-contact-save>' + (existing ? 'Save contact' : 'Add contact') + '</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: existing ? 'Edit emergency contact' : 'Add emergency contact', body: body });
    m.body.querySelector('[data-sis-contact-save]').addEventListener('click', function () {
      var payload = {
        full_name: m.body.querySelector('#emg-full-name').value,
        relationship: m.body.querySelector('#emg-relationship').value,
        primary_phone: m.body.querySelector('#emg-primary-phone').value,
        secondary_phone: m.body.querySelector('#emg-secondary-phone').value,
        email: m.body.querySelector('#emg-email').value,
        priority: Number(m.body.querySelector('#emg-priority').value) || 0,
        authorized_pickup: m.body.querySelector('#emg-pickup').value === 'yes',
        status: m.body.querySelector('#emg-status').value || 'active',
        reason: existing ? 'Emergency contact updated' : 'Emergency contact added'
      };
      if (!payload.full_name || !payload.relationship || !payload.primary_phone) { toast('Name, relationship and primary phone are required.', 'error'); return; }
      var req = id ?
        put('/students/' + encodeURIComponent(Profile.id) + '/emergency-contacts/' + encodeURIComponent(id), payload) :
        post('/students/' + encodeURIComponent(Profile.id) + '/emergency-contacts', payload);
      req.then(function () {
        toast(existing ? 'Emergency contact updated.' : 'Emergency contact added.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  function findContact(id) {
    return Array.isArray(Profile.data.emergency_contacts) ? Profile.data.emergency_contacts.find(function (c) { return c.id === id; }) : null;
  }

  /* ── Transportation panel ────────────────────────────────────────────── */

  function renderTransportationPanel() {
    var data = Profile.data;
    var transport = data.transportation || {};
    var caps = data.permissions || {};
    var canEdit = caps.canEditStudent || caps.canManage;
    var hasRecord = transport && Object.keys(transport).some(function (k) { return transport[k] !== null && transport[k] !== undefined && transport[k] !== ''; });
    if (!hasRecord) {
      var addButton = canEdit ?
        '<button type="button" class="sis-btn sis-btn--primary" data-sis-transport-add>' + icon('add') + ' Add transportation</button>' : '';
      return '<div class="sis-card"><div class="sis-card__head"><div><h3>Transportation</h3><p>Bus route, pickup/drop-off and vehicle details.</p></div>' +
        addButton + '</div>' +
        '<div class="sis-state" style="padding:20px">No transportation record.</div></div>';
    }
    var fields = [
      ['Transportation required', transport.transportation_required ? 'Yes' : 'No'],
      ['Travel method', blank(transport.travel_method)],
      ['Service type', blank(transport.service_type)],
      ['Bus route', blank(transport.bus_route)],
      ['Assigned route', blank(transport.assigned_route)],
      ['Assigned bus', blank(transport.assigned_bus)],
      ['Bus stop', blank(transport.assigned_bus_stop)],
      ['Pickup location', blank(transport.pickup_location)],
      ['Pickup time', blank(transport.pickup_time)],
      ['Drop-off location', blank(transport.dropoff_location)],
      ['Drop-off time', blank(transport.dropoff_time)],
      ['Vehicle type', blank(transport.vehicle_type)],
      ['Vehicle plate', blank(transport.vehicle_plate_number)],
      ['Vehicle registration', blank(transport.vehicle_registration_number)],
      ['Driver name', blank(transport.driver_full_name)],
      ['Driver license', blank(transport.driver_license_number)],
      ['Driver phone', blank(transport.driver_primary_phone)],
      ['Special instructions', blank(transport.special_instructions)]
    ];
    var kvHtml = fields.map(function (f) { return kv(f[0], f[1]); }).join('');
    var editButton = canEdit ?
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-transport-edit>' + icon('edit') + ' Edit transportation</button>' : '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Transportation</h3><p>Bus route, pickup/drop-off and vehicle details.</p></div>' +
      editButton + '</div>' +
      '<div class="sis-kv">' + kvHtml + '</div></div>';
  }

  function bindTransportActions(root) {
    var canEdit = (Profile.data.permissions || {}).canEditStudent || (Profile.data.permissions || {}).canManage;
    if (!canEdit) return;
    root.querySelectorAll('[data-sis-transport-add]').forEach(function (button) { button.addEventListener('click', openTransportModal); });
    root.querySelectorAll('[data-sis-transport-edit]').forEach(function (button) { button.addEventListener('click', openTransportModal); });
  }

  function openTransportModal() {
    var transport = Profile.data.transportation || {};
    var fields = [
      ['transportation_required', 'Transportation required', 'select', [['yes','Yes'],['no','No']], transport.transportation_required ? 'yes' : 'no'],
      ['travel_method', 'Travel method', 'select', [['school_bus','School bus'],['private_vehicle','Private vehicle'],['parent_dropoff','Parent drop-off'],['walking','Walking'],['other','Other']], transport.travel_method],
      ['service_type', 'Service type', 'text', '', transport.service_type],
      ['bus_route', 'Bus route', 'text', '', transport.bus_route],
      ['assigned_route', 'Assigned route', 'text', '', transport.assigned_route],
      ['assigned_bus', 'Assigned bus', 'text', '', transport.assigned_bus],
      ['assigned_bus_stop', 'Bus stop', 'text', '', transport.assigned_bus_stop],
      ['pickup_location', 'Pickup location', 'text', '', transport.pickup_location],
      ['pickup_time', 'Pickup time', 'text', '', transport.pickup_time],
      ['dropoff_location', 'Drop-off location', 'text', '', transport.dropoff_location],
      ['dropoff_time', 'Drop-off time', 'text', '', transport.dropoff_time],
      ['vehicle_type', 'Vehicle type', 'text', '', transport.vehicle_type],
      ['vehicle_plate_number', 'Vehicle plate', 'text', '', transport.vehicle_plate_number],
      ['vehicle_registration_number', 'Vehicle registration', 'text', '', transport.vehicle_registration_number],
      ['driver_full_name', 'Driver name', 'text', '', transport.driver_full_name],
      ['driver_license_number', 'Driver license', 'text', '', transport.driver_license_number],
      ['driver_primary_phone', 'Driver phone', 'tel', '', transport.driver_primary_phone],
      ['special_instructions', 'Special instructions', 'textarea', '', transport.special_instructions]
    ];
    var rows = fields.map(function (f) {
      var id = f[0], label = f[1], type = f[2], choices = f[3], value = f[4];
      if (type === 'select') {
        var opts = choices.map(function (c) { return '<option value="' + esc(c[0]) + '"' + (String(c[0]) === String(value) ? ' selected' : '') + '>' + esc(c[1]) + '</option>'; }).join('');
        return '<div class="sis-form__field"><label for="tr-' + id + '">' + esc(label) + '</label><select class="sis-select" id="tr-' + id + '" name="' + esc(id) + '">' + opts + '</select></div>';
      }
      if (type === 'textarea') {
        return '<div class="sis-form__field"><label for="tr-' + id + '">' + esc(label) + '</label><textarea class="sis-textarea" id="tr-' + id + '" name="' + esc(id) + '">' + esc(value) + '</textarea></div>';
      }
      return '<div class="sis-form__field"><label for="tr-' + id + '">' + esc(label) + '</label><input class="sis-input" id="tr-' + id + '" name="' + esc(id) + '" type="text" value="' + esc(value) + '"></div>';
    }).join('');
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(0, 6).join('') + '</div>' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(6, 12).join('') + '</div>' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(12).join('') + '</div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-transport-save>Save transportation</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: 'Edit transportation', wide: true, body: body });
    m.body.querySelector('[data-sis-transport-save]').addEventListener('click', function () {
      var payload = {};
      fields.forEach(function (f) {
        var el = m.body.querySelector('#tr-' + f[0]);
        if (!el) return;
        if (f[2] === 'select') payload[f[0]] = el.value;
        else if (f[2] === 'textarea') payload[f[0]] = el.value;
        else payload[f[0]] = el.value;
      });
      payload.transportation_required = payload.transportation_required === 'yes' ? 1 : 0;
      payload.reason = 'Transportation updated';
      put('/students/' + encodeURIComponent(Profile.id) + '/transportation', payload).then(function () {
        toast('Transportation saved.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  /* ── Medical panel ───────────────────────────────────────────────────── */

  function renderMedicalPanel() {
    var data = Profile.data;
    var medical = data.medical || {};
    var caps = data.permissions || {};
    var canEdit = caps.canEditStudent || caps.canManage;
    var hasRecord = medical && Object.keys(medical).some(function (k) { return medical[k] !== null && medical[k] !== undefined && medical[k] !== ''; });
    if (!hasRecord) {
      if (medical && medical.restricted) {
        return '<div class="sis-card"><div class="sis-card__head"><div><h3>Health</h3><p>Emergency medical instructions are visible for safety.</p></div></div>' +
          '<div class="sis-kv">' + kv('Emergency instructions', blank(medical.emergency_medical_instructions)) + '</div></div>';
      }
      var addButton = canEdit ?
        '<button type="button" class="sis-btn sis-btn--primary" data-sis-medical-add>' + icon('add') + ' Add health record</button>' : '';
      return '<div class="sis-card"><div class="sis-card__head"><div><h3>Health</h3><p>Medical conditions, allergies, medications and provider details.</p></div>' +
        addButton + '</div>' +
        '<div class="sis-state" style="padding:20px">No health record.</div></div>';
    }
    var fields = [
      ['Blood group', blank(medical.blood_group)],
      ['Known allergies', blank(medical.known_allergies)],
      ['Medication allergies', blank(medical.medication_allergies)],
      ['Food allergies', blank(medical.food_allergies)],
      ['Medical conditions', blank(medical.medical_conditions)],
      ['Medical history', blank(medical.medical_history)],
      ['Current medication', blank(medical.current_medication)],
      ['Medication instructions', blank(medical.medication_instructions)],
      ['Dietary requirements', blank(medical.dietary_requirements)],
      ['Physical restrictions', blank(medical.physical_restrictions)],
      ['Doctor', blank(medical.doctor_name)],
      ['Doctor phone', blank(medical.doctor_phone)],
      ['Hospital / clinic', blank(medical.hospital_clinic)],
      ['Insurance provider', blank(medical.insurance_provider)],
      ['Insurance policy', blank(medical.insurance_policy_number)],
      ['Emergency instructions', blank(medical.emergency_medical_instructions)]
    ];
    var kvHtml = fields.map(function (f) { return kv(f[0], f[1]); }).join('');
    var editButton = canEdit ?
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-medical-edit>' + icon('edit') + ' Edit health record</button>' : '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Health</h3><p>Medical conditions, allergies, medications and provider details.</p></div>' +
      editButton + '</div>' +
      '<div class="sis-kv">' + kvHtml + '</div></div>';
  }

  function bindMedicalActions(root) {
    var canEdit = (Profile.data.permissions || {}).canEditStudent || (Profile.data.permissions || {}).canManage;
    if (!canEdit) return;
    root.querySelectorAll('[data-sis-medical-add]').forEach(function (button) { button.addEventListener('click', openMedicalModal); });
    root.querySelectorAll('[data-sis-medical-edit]').forEach(function (button) { button.addEventListener('click', openMedicalModal); });
  }

  function openMedicalModal() {
    var medical = Profile.data.medical || {};
    var fields = [
      ['blood_group', 'Blood group'],
      ['known_allergies', 'Known allergies'],
      ['medication_allergies', 'Medication allergies'],
      ['food_allergies', 'Food allergies'],
      ['medical_conditions', 'Medical conditions'],
      ['medical_history', 'Medical history'],
      ['current_medication', 'Current medication'],
      ['medication_instructions', 'Medication instructions'],
      ['dietary_requirements', 'Dietary requirements'],
      ['physical_restrictions', 'Physical restrictions'],
      ['doctor_name', 'Doctor name'],
      ['doctor_phone', 'Doctor phone'],
      ['hospital_clinic', 'Hospital / clinic'],
      ['insurance_provider', 'Insurance provider'],
      ['insurance_policy_number', 'Insurance policy number'],
      ['emergency_medical_instructions', 'Emergency instructions']
    ];
    var rows = fields.map(function (f) {
      var id = f[0], label = f[1], value = medical[id] || '';
      return '<div class="sis-form__field"><label for="md-' + id + '">' + esc(label) + '</label>' +
        (id === 'emergency_medical_instructions' || id === 'medical_history' || id === 'medical_conditions' ?
          '<textarea class="sis-textarea" id="md-' + id + '" name="' + esc(id) + '">' + esc(value) + '</textarea>' :
          '<input class="sis-input" id="md-' + id + '" name="' + esc(id) + '" type="text" value="' + esc(value) + '">') +
        '</div>';
    }).join('');
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(0, 6).join('') + '</div>' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(6, 12).join('') + '</div>' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(12).join('') + '</div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-medical-save>Save health record</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: 'Edit health record', wide: true, body: body });
    m.body.querySelector('[data-sis-medical-save]').addEventListener('click', function () {
      var payload = {};
      fields.forEach(function (f) {
        var el = m.body.querySelector('#md-' + f[0]);
        if (el) payload[f[0]] = el.value;
      });
      payload.reason = 'Health record updated';
      put('/students/' + encodeURIComponent(Profile.id) + '/medical', payload).then(function () {
        toast('Health record saved.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  /* ── Documents panel ─────────────────────────────────────────────────── */

  function renderDocumentsPanel() {
    var docs = Array.isArray(Profile.data.documents) ? Profile.data.documents : [];
    var caps = Profile.data.permissions || {};
    var canManage = caps.canManageDocuments;
    var items = docs.map(function (d) {
      var size = d.size_bytes ? (Number(d.size_bytes) / 1024).toFixed(1) + ' KB' : '—';
      var actions = '<a class="sis-btn sis-btn--sm" data-sis-doc-download="' + esc(d.id) + '" href="#">' + icon('download') + ' Download</a> ';
      if (canManage) {
        actions += '<button type="button" class="sis-btn sis-btn--sm sis-btn--ghost" data-sis-doc-replace="' + esc(d.id) + '">' + icon('swapHorizontal') + ' Replace</button> ';
        actions += '<button type="button" class="sis-btn sis-btn--sm sis-btn--danger" data-sis-doc-delete="' + esc(d.id) + '">' + icon('trash') + '</button>';
      }
      return '<div class="sis-doc" data-doc-id="' + esc(d.id) + '">' +
        '<div class="sis-doc__icon">' + icon('file-text') + '</div>' +
        '<div class="sis-doc__body">' +
        '<strong>' + esc(d.file_name || 'Document') + '</strong>' +
        '<span>' + esc(d.document_type || '—') + ' · ' + esc(d.mime_type || '—') + ' · ' + size + ' · ' + fmtDateTime(d.uploaded_at) + '</span>' +
        '</div>' +
        '<div class="sis-doc__actions">' + actions + '</div>' +
        '</div>';
    }).join('');
    var addButton = canManage ?
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-doc-add>' + icon('upload') + ' Upload document</button>' : '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Documents</h3><p>Uploaded student records and evidence files.</p></div>' +
      addButton + '</div>' +
      '<div class="sis-list">' + (items || '<div class="sis-state" style="padding:20px">No documents uploaded.</div>') + '</div>' +
      '</div>';
  }

  function bindDocumentActions(root) {
    var canManage = (Profile.data.permissions || {}).canManageDocuments;
    if (!canManage) return;
    root.querySelectorAll('[data-sis-doc-add]').forEach(function (button) { button.addEventListener('click', openDocumentUploadModal); });
    root.querySelectorAll('[data-sis-doc-replace]').forEach(function (button) {
      button.addEventListener('click', function () { openDocumentUploadModal(button.getAttribute('data-sis-doc-replace')); });
    });
    root.querySelectorAll('[data-sis-doc-delete]').forEach(function (button) {
      button.addEventListener('click', function () {
        var id = button.getAttribute('data-sis-doc-delete');
        if (!confirm('Delete this document?')) return;
        del('/students/' + encodeURIComponent(Profile.id) + '/documents/' + encodeURIComponent(id), { reason: 'Document deleted' }).then(function () {
          toast('Document removed.', 'success');
          reloadProfile();
        }).catch(function (error) { toast(error.message, 'error'); });
      });
    });
    root.querySelectorAll('[data-sis-doc-download]').forEach(function (button) {
      button.addEventListener('click', function (event) {
        event.preventDefault();
        var docId = button.getAttribute('data-sis-doc-download');
        downloadDocument(docId);
      });
    });
  }

  function downloadDocument(docId) {
    fetch(API + '/students/' + encodeURIComponent(Profile.id) + '/documents/' + encodeURIComponent(docId) + '/download', {
      headers: { Authorization: 'Bearer ' + authToken() },
      credentials: 'same-origin'
    }).then(function (response) {
      if (!response.ok) throw new Error('Download failed.');
      return response.blob();
    }).then(function (blob) {
      var url = URL.createObjectURL(blob);
      var link = document.createElement('a');
      link.href = url;
      link.download = 'document';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    }).catch(function (error) { toast(error.message, 'error'); });
  }

  function openDocumentUploadModal(docId) {
    var existing = findDocument(docId);
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__field"><label>Document file</label>' +
      '<input class="sis-input" id="doc-file" type="file" required>' +
      '<span class="hint">PDF, PNG, JPG, WebP or Word (max 10 MB).</span></div>' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('doc-type', 'document_type', 'text', existing ? existing.document_type : '', 'Document type') +
      inputField('doc-file-name', 'file_name', 'text', existing ? existing.file_name : '', 'File name') +
      optionSelect('doc-verification', 'verification_status', existing ? existing.verification_status : 'pending', [{ id: 'pending', name: 'Pending' }, { id: 'verified', name: 'Verified' }, { id: 'needs_correction', name: 'Needs correction' }, { id: 'rejected', name: 'Rejected' }], 'Verification') +
      '</div>' +
      '<div class="sis-form__field"><label>Remarks</label>' +
      '<textarea class="sis-textarea" id="doc-remarks" name="remarks">' + esc(existing ? existing.remarks : '') + '</textarea></div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-doc-save>' + (existing ? 'Replace document' : 'Upload document') + '</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: existing ? 'Replace document' : 'Upload document', body: body });
    m.body.querySelector('[data-sis-doc-save]').addEventListener('click', function () {
      var file = m.body.querySelector('#doc-file').files[0];
      if (!file) { toast('Choose a file.', 'error'); return; }
      var form = new FormData();
      form.append('file', file);
      form.append('document_type', m.body.querySelector('#doc-type').value);
      form.append('file_name', m.body.querySelector('#doc-file-name').value);
      form.append('verification_status', m.body.querySelector('#doc-verification').value);
      form.append('remarks', m.body.querySelector('#doc-remarks').value);
      var req = docId ?
        post('/students/' + encodeURIComponent(Profile.id) + '/documents/' + encodeURIComponent(docId) + '/replace', form) :
        post('/students/' + encodeURIComponent(Profile.id) + '/documents', form);
      req.then(function () {
        toast(existing ? 'Document replaced.' : 'Document uploaded.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  function findDocument(id) {
    return Array.isArray(Profile.data.documents) ? Profile.data.documents.find(function (d) { return d.id === id; }) : null;
  }

  /* ── Activities panel ────────────────────────────────────────────────── */

  function renderActivitiesPanel() {
    var activities = Array.isArray(Profile.data.activities) ? Profile.data.activities : [];
    var caps = Profile.data.permissions || {};
    var canEdit = caps.canEditStudent || caps.canManage;
    var items = activities.map(function (a) {
      var actions = canEdit ?
        '<button type="button" class="sis-btn sis-btn--sm sis-btn--ghost" data-sis-activity-edit="' + esc(a.id) + '">' + icon('edit') + '</button> ' +
        '<button type="button" class="sis-btn sis-btn--sm sis-btn--danger" data-sis-activity-delete="' + esc(a.id) + '">' + icon('trash') + '</button>' : '';
      return '<div class="sis-list__item" data-activity-id="' + esc(a.id) + '">' +
        '<div class="sis-list__item__body">' +
        '<strong>' + esc(a.title || a.activity_type || 'Activity') + '</strong>' +
        '<span>' + esc(a.activity_type || '—') + ' · ' + fmtDate(a.start_date) + ' · ' + blank(a.description) + '</span>' +
        '</div>' +
        '<div class="sis-list__item__actions">' + actions + '</div>' +
        '</div>';
    }).join('');
    var addButton = canEdit ?
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-activity-add>' + icon('add') + ' Add activity</button>' : '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Activities</h3><p>Co-curricular, leadership and achievement records.</p></div>' +
      addButton + '</div>' +
      '<div class="sis-list">' + (items || '<div class="sis-state" style="padding:20px">No activities recorded.</div>') + '</div>' +
      '</div>';
  }

  function bindActivityActions(root) {
    var canEdit = (Profile.data.permissions || {}).canEditStudent || (Profile.data.permissions || {}).canManage;
    if (!canEdit) return;
    root.querySelectorAll('[data-sis-activity-add]').forEach(function (button) { button.addEventListener('click', openActivityModal); });
    root.querySelectorAll('[data-sis-activity-edit]').forEach(function (button) { button.addEventListener('click', function () { openActivityModal(button.getAttribute('data-sis-activity-edit')); }); });
    root.querySelectorAll('[data-sis-activity-delete]').forEach(function (button) {
      button.addEventListener('click', function () {
        var id = button.getAttribute('data-sis-activity-delete');
        if (!confirm('Delete this activity?')) return;
        del('/students/' + encodeURIComponent(Profile.id) + '/activities/' + encodeURIComponent(id)).then(function () {
          toast('Activity removed.', 'success');
          reloadProfile();
        }).catch(function (error) { toast(error.message, 'error'); });
      });
    });
  }

  function openActivityModal(id) {
    var existing = findActivity(id);
    var cats = contextOptions().activityCategories;
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' +
      inputField('act-title', 'title', 'text', existing ? existing.title : '', 'Title', true) +
      optionSelect('act-category', 'activity_type', existing ? existing.activity_type : '', cats, 'Category') +
      inputField('act-start', 'start_date', 'date', existing ? existing.start_date : '', 'Start date') +
      '</div>' +
      '<div class="sis-form__field"><label>Description</label>' +
      '<textarea class="sis-textarea" id="act-desc" name="description">' + esc(existing ? existing.description : '') + '</textarea></div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-activity-save>' + (existing ? 'Save activity' : 'Add activity') + '</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: existing ? 'Edit activity' : 'Add activity', body: body });
    m.body.querySelector('[data-sis-activity-save]').addEventListener('click', function () {
      var payload = {
        activity_type: m.body.querySelector('#act-category').value,
        title: m.body.querySelector('#act-title').value,
        description: m.body.querySelector('#act-desc').value,
        start_date: m.body.querySelector('#act-start').value,
        reason: existing ? 'Activity updated' : 'Activity added'
      };
      if (!payload.title) { toast('Title is required.', 'error'); return; }
      var req = id ?
        put('/students/' + encodeURIComponent(Profile.id) + '/activities/' + encodeURIComponent(id), payload) :
        post('/students/' + encodeURIComponent(Profile.id) + '/activities', payload);
      req.then(function () {
        toast(existing ? 'Activity updated.' : 'Activity added.', 'success');
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  function findActivity(id) {
    return Array.isArray(Profile.data.activities) ? Profile.data.activities.find(function (a) { return a.id === id; }) : null;
  }

  /* ── Account panel ───────────────────────────────────────────────────── */

  function renderAccountPanel() {
    var account = Profile.data.account || {};
    var caps = Profile.data.permissions || {};
    var canManage = caps.canManageAccount;
    if (!account || !account.status) {
      var addButton = canManage ?
        '<button type="button" class="sis-btn sis-btn--primary" data-sis-account-add>' + icon('add') + ' Create login account</button>' : '';
      return '<div class="sis-card"><div class="sis-card__head"><div><h3>Student account</h3><p>No login account is linked to this record.</p></div>' +
        addButton + '</div>' +
        '<div class="sis-state" style="padding:20px">No account record.</div></div>';
    }
    var addButton = '';
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Student account</h3><p>Login account linked to this record.</p></div>' +
      addButton + '</div>' +
      '<div class="sis-kv">' +
      kv('Username', blank(account.username)) +
      kv('Email', blank(account.email)) +
      kv('Role', blank(account.role)) +
      kv('Status', statusHtml(account.status)) +
      kv('Activation', blank(account.activation_status)) +
      kv('Created', fmtDateTime(account.created_at)) +
      kv('Last login', fmtDateTime(account.last_login)) +
      '</div></div>';
  }

  /* ── Audit panel ─────────────────────────────────────────────────────── */

  function renderAuditPanel() {
    var logs = Array.isArray(Profile.data.audit_logs) ? Profile.data.audit_logs : [];
    var rows = logs.map(function (log) {
      return '<tr>' +
        '<td>' + fmtDateTime(log.created_at || log.updated_at) + '</td>' +
        '<td>' + esc(log.actor_name || log.actor || '—') + '</td>' +
        '<td>' + esc(log.action || '—') + '</td>' +
        '<td>' + esc(log.reason || '—') + '</td>' +
        '<td>' + (log.changes ? esc(JSON.stringify(log.changes)).slice(0, 120) : '—') + '</td>' +
        '</tr>';
    }).join('');
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Audit history</h3><p>Recorded changes to this student record.</p></div></div>' +
      '<div class="sis-table-wrap"><table class="sis-table">' +
      '<thead><tr><th>Date</th><th>Actor</th><th>Action</th><th>Reason</th><th>Changes</th></tr></thead>' +
      '<tbody>' + (rows || '<tr><td colspan="5"><div class="sis-state" style="padding:20px">No audit events.</div></td></tr>') + '</tbody>' +
      '</table></div></div>';
  }

  /* ── Change requests panel ───────────────────────────────────────────── */

  function renderChangeRequestsPanel() {
    var requests = Array.isArray(Profile.data.change_requests) ? Profile.data.change_requests : [];
    var caps = Profile.data.permissions || {};
    var canReview = caps.canManage;
    var rows = requests.map(function (r) {
      var actions = canReview && r.status === 'pending' ?
        '<button type="button" class="sis-btn sis-btn--sm" data-sis-request-approve="' + esc(r.id) + '">' + icon('check') + ' Approve</button> ' +
        '<button type="button" class="sis-btn sis-btn--sm sis-btn--danger" data-sis-request-reject="' + esc(r.id) + '">' + icon('trash') + ' Reject</button>' : '';
      return '<tr>' +
        '<td>' + fmtDateTime(r.submitted_at || r.created_at) + '</td>' +
        '<td>' + esc(r.requested_by_name || r.requested_by || '—') + '</td>' +
        '<td>' + esc(r.field || 'profile') + '</td>' +
        '<td>' + statusHtml(r.status) + '</td>' +
        '<td>' + esc(r.reason || '—') + '</td>' +
        '<td class="sis-col-actions">' + actions + '</td>' +
        '</tr>';
    }).join('');
    return '<div class="sis-card"><div class="sis-card__head"><div><h3>Change requests</h3><p>Correction requests submitted for this student.</p></div></div>' +
      '<div class="sis-table-wrap"><table class="sis-table">' +
      '<thead><tr><th>Submitted</th><th>Requested by</th><th>Field</th><th>Status</th><th>Reason</th><th style="width:180px">Review</th></tr></thead>' +
      '<tbody>' + (rows || '<tr><td colspan="6"><div class="sis-state" style="padding:20px">No change requests.</div></td></tr>') + '</tbody>' +
      '</table></div></div>';
  }

  function bindChangeRequestActions(root) {
    var canReview = (Profile.data.permissions || {}).canManage;
    if (!canReview) return;
    root.querySelectorAll('[data-sis-request-approve]').forEach(function (button) {
      button.addEventListener('click', function () { reviewChangeRequest(button.getAttribute('data-sis-request-approve'), 'approve'); });
    });
    root.querySelectorAll('[data-sis-request-reject]').forEach(function (button) {
      button.addEventListener('click', function () { reviewChangeRequest(button.getAttribute('data-sis-request-reject'), 'reject'); });
    });
  }

  function reviewChangeRequest(id, action) {
    var note = '';
    if (action === 'reject') {
      note = prompt('Add a reason for rejecting this request.');
      if (!note) return;
    }
    post('/change-requests/' + encodeURIComponent(id) + '/review', { action: action, note: note }).then(function () {
      toast('Change request ' + action + 'd.', 'success');
      reloadProfile();
    }).catch(function (error) { toast(error.message, 'error'); });
  }

  /* ── Profile edit modal ──────────────────────────────────────────────── */

  function openProfileEditModal() {
    var data = Profile.data;
    var personal = data.personal || {};
    var opts = contextOptions();
    var fields = [
      ['title', 'Title', 'select', [['',''],['Mr','Mr'],['Ms','Ms'],['Mrs','Mrs'],['Other','Other']], personal.title],
      ['first_name', 'First name', 'text', '', personal.first_name],
      ['middle_name', 'Middle name', 'text', '', personal.middle_name],
      ['last_name', 'Last name', 'text', '', personal.last_name],
      ['preferred_name', 'Preferred name', 'text', '', personal.preferred_name],
      ['gender', 'Gender', 'select', [['male','Male'],['female','Female'],['other','Other'],['unspecified','Unspecified']], personal.gender],
      ['date_of_birth', 'Date of birth', 'date', '', personal.date_of_birth],
      ['place_of_birth', 'Place of birth', 'text', '', personal.place_of_birth],
      ['country_of_birth', 'Country of birth', 'text', '', personal.country_of_birth],
      ['nationality', 'Nationality', 'text', '', personal.nationality],
      ['second_nationality', 'Second nationality', 'text', '', personal.second_nationality],
      ['primary_phone', 'Primary phone', 'tel', '', personal.primary_phone],
      ['secondary_phone', 'Secondary phone', 'tel', '', personal.secondary_phone],
      ['student_email', 'Student email', 'email', '', personal.student_email],
      ['personal_email', 'Personal email', 'email', '', personal.personal_email],
      ['telegram_contact', 'Telegram', 'text', '', personal.telegram_contact],
      ['current_address', 'Current address', 'textarea', '', personal.current_address],
      ['permanent_address', 'Permanent address', 'textarea', '', personal.permanent_address],
      ['house_number', 'House / building', 'text', '', personal.house_number],
      ['street', 'Street', 'text', '', personal.street],
      ['village', 'Village', 'text', '', personal.village],
      ['commune', 'Commune', 'text', '', personal.commune],
      ['district', 'District', 'text', '', personal.district],
      ['province', 'Province', 'text', '', personal.province],
      ['country', 'Country', 'text', '', personal.country],
      ['postcode', 'Postcode', 'text', '', personal.postcode],
      ['campus', 'Campus', 'select', opts.campuses.map(function (c) { return [c, c]; }), personal.campus],
      ['department', 'Department', 'select', opts.departments.map(function (d) { return [d.id, d.name]; }), personal.department],
      ['academic_year', 'Academic year', 'select', opts.years.map(function (y) { return [y.id, y.name]; }), personal.academic_year],
      ['faculty', 'Faculty', 'text', '', personal.faculty],
      ['grade', 'Grade', 'select', opts.classes.map(function (c) { return [c.grade, c.grade]; }).filter(function (v, i, arr) { return arr.indexOf(v) === i; }), personal.grade],
      ['student_category', 'Student category', 'text', '', personal.student_category],
      ['scholarship_status', 'Scholarship status', 'select', [['none','None'],['pending','Pending'],['partial','Partial'],['full','Full']], personal.scholarship_status],
      ['scholarship_percentage', 'Scholarship %', 'number', '', personal.scholarship_percentage],
      ['enrollment_status', 'Enrollment status', 'select', [['active','Active'],['pending','Pending'],['inactive','Inactive'],['suspended','Suspended']], personal.enrollment_status],
      ['document_verification_status', 'Document verification', 'select', [['pending','Pending'],['verified','Verified'],['needs_correction','Needs correction'],['rejected','Rejected']], personal.document_verification_status],
      ['admission_date', 'Admission date', 'date', '', personal.admission_date],
      ['enrollment_date', 'Enrollment date', 'date', '', personal.enrollment_date],
      ['admission_type', 'Admission type', 'select', opts.admissionTypes.map(function (t) { return [t, t]; }), personal.admission_type],
      ['previous_school', 'Previous school', 'text', '', personal.previous_school],
      ['previous_school_location', 'Previous school location', 'text', '', personal.previous_school_location],
      ['previous_student_id', 'Previous student reference', 'text', '', personal.previous_student_id],
      ['assigned_homeroom_teacher_id', 'Homeroom teacher', 'select', opts.teachers.map(function (t) { return [t.id, t.name]; }), personal.assigned_homeroom_teacher_id],
      ['assigned_academic_advisor_id', 'Academic advisor', 'text', '', personal.assigned_academic_advisor_id],
      ['admin_remarks', 'Admin remarks', 'textarea', '', personal.admin_remarks]
    ];
    var rows = fields.map(function (f) {
      var id = f[0], label = f[1], type = f[2], choices = f[3], value = f[4];
      if (type === 'select') {
        var optsHtml = choices.map(function (c) { return '<option value="' + esc(c[0]) + '"' + (String(c[0]) === String(value) ? ' selected' : '') + '>' + esc(c[1]) + '</option>'; }).join('');
        return '<div class="sis-form__field"><label for="pf-' + id + '">' + esc(label) + '</label><select class="sis-select" id="pf-' + id + '" name="' + esc(id) + '">' + optsHtml + '</select></div>';
      }
      if (type === 'textarea') {
        return '<div class="sis-form__field"><label for="pf-' + id + '">' + esc(label) + '</label><textarea class="sis-textarea" id="pf-' + id + '" name="' + esc(id) + '">' + esc(value) + '</textarea></div>';
      }
      return '<div class="sis-form__field"><label for="pf-' + id + '">' + esc(label) + '</label><input class="sis-input" id="pf-' + id + '" name="' + esc(id) + '" type="text" value="' + esc(value) + '"></div>';
    }).join('');
    var body =
      '<div class="sis-form">' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(0, 12).join('') + '</div>' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(12, 24).join('') + '</div>' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(24, 36).join('') + '</div>' +
      '<div class="sis-form__row sis-form__row--3">' + rows.slice(36).join('') + '</div>' +
      '<div class="sis-form__actions">' +
      '<button type="button" class="sis-btn" data-sis-modal-close>Cancel</button>' +
      '<button type="button" class="sis-btn sis-btn--primary" data-sis-profile-save>Save changes</button>' +
      '</div>' +
      '</div>';
    var m = modal({ title: 'Edit student profile', wide: true, body: body });
    m.body.querySelectorAll('input,select,textarea').forEach(function (el) {
      el.addEventListener('input', markDirty);
      el.addEventListener('change', markDirty);
    });
    m.body.querySelector('[data-sis-profile-save]').addEventListener('click', function () {
      var changes = {};
      fields.forEach(function (f) {
        var el = m.body.querySelector('#pf-' + f[0]);
        if (!el) return;
        changes[f[0]] = el.type === 'checkbox' ? el.checked : el.value;
      });
      var reason = prompt('Enter a reason for this profile change.') || 'Profile updated';
      var payload = { changes: changes, reason: reason, version: typeof data.version === 'number' ? data.version : 0 };
      patch('/students/' + encodeURIComponent(Profile.id), payload).then(function () {
        toast('Profile saved.', 'success');
        Profile.dirty = false;
        m.close();
        reloadProfile();
      }).catch(function (error) { toast(error.message, 'error'); });
    });
  }

  /* ── Archive / restore ───────────────────────────────────────────────── */

  function archiveStudent() {
    var reason = prompt('Enter a reason for archiving this student record.');
    if (!reason) return;
    post('/students/' + encodeURIComponent(Profile.id) + '/archive', { reason: reason }).then(function () {
      toast('Student archived.', 'success');
      reloadProfile();
    }).catch(function (error) { toast(error.message, 'error'); });
  }

  function restoreStudent() {
    var reason = prompt('Enter a reason for restoring this student record.');
    if (!reason) return;
    post('/students/' + encodeURIComponent(Profile.id) + '/restore', { reason: reason }).then(function () {
      toast('Student restored.', 'success');
      reloadProfile();
    }).catch(function (error) { toast(error.message, 'error'); });
  }

  /* ── Helpers ─────────────────────────────────────────────────────────── */

  function reloadProfile() {
    if (Profile.id) load(Profile.id, { root: Profile.root ? '#sisRoot' : '#sisRoot' });
  }

  function toast(message, kind) {
    if (window.NGIS_SIS && typeof window.NGIS_SIS.toast === 'function') {
      window.NGIS_SIS.toast(message, kind);
      return;
    }
    var host = document.querySelector('.sis-toast-stack') || document.body;
    var el = document.createElement('div');
    el.className = 'sis-toast sis-toast--' + (kind || 'info');
    el.textContent = esc(message);
    host.appendChild(el);
    window.setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 4000);
  }

  NS.VERSION = VERSION;
  NS.load = load;
  NS.reload = reloadProfile;
  NS.isDirty = function () { return Profile.dirty; };
})();
