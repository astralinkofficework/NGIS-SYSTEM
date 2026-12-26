/* ==========================================================================
   NGIS Staff Information Management — shared controller
   Scoped to [data-ngis-staff]. Handles directory, CRUD, profile, and docs.
   ========================================================================== */
(function () {
  "use strict";

  const STAFF_API = '/api/staff';

  // ── helpers ────────────────────────────────────────────────────────────

  function $el(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }

  function getToken() {
    try {
      return localStorage.getItem('ngis_token') || '';
    } catch (e) { return ''; }
  }

  async function api(path, { method = 'GET', body, form, headers = {} } = {}) {
    const opts = { method, headers: { Authorization: `Bearer ${getToken()}`, ...headers } };
    if (form) {
      opts.body = form;
    } else if (body) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(STAFF_API + path, opts);
    if (!res.ok) {
      let err = { code: 'REQUEST_FAILED', message: `HTTP ${res.status}` };
      try { err = await res.json(); } catch (e) {}
      throw new Error(err.message || err.code || `HTTP ${res.status}`);
    }
    if (res.status === 204) return null;
    return res.json();
  }

  function esc(html) {
    return String(html ?? '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function initials(name) {
    return String(name ?? '').split(/\s+/)
      .map(p => p[0]).filter(Boolean).join('').toUpperCase().slice(0, 2) || 'ST';
  }

  function statusBadge(status) {
    const s = String(status ?? '').toLowerCase();
    let cls = 'staff-badge-neutral';
    if (s === 'active') cls = 'staff-badge-success';
    else if (s === 'probation' || s === 'on_leave') cls = 'staff-badge-warning';
    else if (s === 'resigned' || s === 'terminated' || s === 'retired' || s === 'archived') cls = 'staff-badge-danger';
    return `<span class="staff-badge ${cls}">${esc(status || '—')}</span>`;
  }

  function fmtDate(v) {
    if (!v) return '—';
    return String(v).slice(0, 10);
  }

  function cloneObj(o) { return JSON.parse(JSON.stringify(o ?? {})); }

  // ── controller ─────────────────────────────────────────────────────────

  window.NGIS_STAFF = {
    root: null,
    actor: null,
    filters: { q: '', campus: '', department: '', position: '', employment_status: '', sort: 'full_name', order: 'asc', page: 1, per_page: 20 },
    data: null,

    init(opts = {}) {
      this.root = document.querySelector(opts.root || '[data-ngis-staff]') || document.body;
      if (!this.root) return;
      this.root.setAttribute('data-ngis-staff', '');
      this._bindShell();
      this._loadContext().then(() => this._renderDirectory());
    },

    _bindShell() {
      // Add staff button if not present
      const existing = $el('.staff-page-actions [data-action="add-staff"]', this.root);
      if (!existing) {
        const act = $el('.staff-page-actions', this.root);
        if (act) {
          const btn = document.createElement('a');
          btn.href = '#'; btn.className = 'btn btn-primary staff-btn-primary';
          btn.setAttribute('data-action', 'add-staff');
          btn.innerHTML = '<span data-ngis-icon="add" data-icon-size="18" aria-hidden="true"></span><span>Add Staff</span>';
          btn.addEventListener('click', (e) => { e.preventDefault(); this._openCreateModal(); });
          act.appendChild(btn);
        }
      }
      $el('.staff-page-actions', this.root)?.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-action="add-staff"]');
        if (btn) { e.preventDefault(); this._openCreateModal(); }
      });
    },

    async _loadContext() {
      try {
        const { data } = await api('/context');
        this.actor = data;
      } catch (e) {
        this.actor = { role: '', can_manage: false, can_view: false };
      }
    },

    // ── directory ────────────────────────────────────────────────────────

    async _renderDirectory() {
      const wrap = $el('.staff-directory-wrap', this.root);
      if (!wrap) return;
      wrap.innerHTML = this._directorySkeleton();

      try {
        const result = await api('/staff', {
          method: 'GET',
          headers: { 'Accept': 'application/json' },
        });
        // GET with query string via fetch init is not supported; rebuild below
        this.data = result;
        this._renderDirectoryContent(result);
      } catch (e) {
        // Fallback: build query string manually
        try {
          const qs = new URLSearchParams();
          Object.entries(this.filters).forEach(([k, v]) => { if (v !== '') qs.set(k, v); });
          const result = await api(`/staff?${qs.toString()}`);
          this.data = result;
          this._renderDirectoryContent(result);
        } catch (e2) {
          wrap.innerHTML = this._directoryError(e2.message);
        }
      }
    },

    _directorySkeleton() {
      return `
        <div class="staff-state">
          <div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6m4 6v-6m-4 6v-6m-4-6v6m8-6v6m-8-6v6"/></svg></div>
          <h3>Loading staff directory…</h3>
        </div>`;
    },

    _directoryError(msg) {
      return `
        <div class="staff-state">
          <div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12.01" y2="8"/><path d="M12 16h.01M12 20h.01"/></svg></div>
          <h3>Unable to load staff directory</h3>
          <p>${esc(msg)}</p>
          <button class="staff-btn staff-btn-primary" onclick="window.NGIS_STAFF._renderDirectory()">Try Again</button>
        </div>`;
    },

    _renderDirectoryContent(result) {
      const wrap = $el('.staff-directory-wrap', this.root);
      const items = result.items || [];
      const meta = result.meta || {};
      const canManage = this.actor && this.actor.can_manage;

      const filters = result.filters || this.filters;

      const filterHtml = `
        <div class="staff-toolbar">
          <div class="staff-search">
            <svg class="staff-search-icon staff-icon" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg>
            <input type="search" class="staff-search-input" placeholder="Search staff by name, email, position…" value="${esc(filters.q || '')}">
            <button class="staff-search-clear" type="button" aria-label="Clear search"><svg class="staff-icon" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
          </div>
          <select class="staff-select" id="staff-filter-campus"><option value="">All Campuses</option><option value="Tuol Kork" ${filters.campus === 'Tuol Kork' ? 'selected' : ''}>Tuol Kork</option><option value="Chamkarmon" ${filters.campus === 'Chamkarmon' ? 'selected' : ''}>Chamkarmon</option><option value="STEM" ${filters.campus === 'STEM' ? 'selected' : ''}>STEM</option><option value="Sen Sok" ${filters.campus === 'Sen Sok' ? 'selected' : ''}>Sen Sok</option></select>
          <select class="staff-select" id="staff-filter-department"><option value="">All Departments</option><option value="Khmer Studies" ${filters.department === 'Khmer Studies' ? 'selected' : ''}>Khmer Studies</option><option value="Mathematics" ${filters.department === 'Mathematics' ? 'selected' : ''}>Mathematics</option><option value="Science" ${filters.department === 'Science' ? 'selected' : ''}>Science</option><option value="English" ${filters.department === 'English' ? 'selected' : ''}>English</option><option value="Administration" ${filters.department === 'Administration' ? 'selected' : ''}>Administration</option></select>
          <select class="staff-select" id="staff-filter-position"><option value="">All Positions</option><option value="Teacher" ${filters.position === 'Teacher' ? 'selected' : ''}>Teacher</option><option value="Principal" ${filters.position === 'Principal' ? 'selected' : ''}>Principal</option><option value="Assistant Principal" ${filters.position === 'Assistant Principal' ? 'selected' : ''}>Assistant Principal</option><option value="Academic Coordinator" ${filters.position === 'Academic Coordinator' ? 'selected' : ''}>Academic Coordinator</option><option value="Department Head" ${filters.position === 'Department Head' ? 'selected' : ''}>Department Head</option><option value="Admin Staff" ${filters.position === 'Admin Staff' ? 'selected' : ''}>Admin Staff</option></select>
          <select class="staff-select" id="staff-filter-status"><option value="">All Statuses</option><option value="active" ${filters.employment_status === 'active' ? 'selected' : ''}>Active</option><option value="probation" ${filters.employment_status === 'probation' ? 'selected' : ''}>Probation</option><option value="on_leave" ${filters.employment_status === 'on_leave' ? 'selected' : ''}>On Leave</option><option value="resigned" ${filters.employment_status === 'resigned' ? 'selected' : ''}>Resigned</option><option value="terminated" ${filters.employment_status === 'terminated' ? 'selected' : ''}>Terminated</option><option value="retired" ${filters.employment_status === 'retired' ? 'selected' : ''}>Retired</option><option value="archived" ${filters.employment_status === 'archived' ? 'selected' : ''}>Archived</option></select>
          ${canManage ? `<button class="staff-btn staff-btn-primary" data-action="add-staff"><span data-ngis-icon="add" data-icon-size="16" aria-hidden="true"></span>Add Staff</button>` : ''}
        </div>
      `;

      const tableHtml = `
        <div class="staff-table-wrap">
          <table class="staff-table">
            <thead>
              <tr>
                <th style="width:64px;"></th>
                <th>Staff Member</th>
                <th class="staff-col-num">Employee Code</th>
                <th>Position</th>
                <th>Department</th>
                <th>Campus</th>
                <th>Employment Status</th>
                <th class="staff-col-num">Hire Date</th>
                <th class="staff-col-actions" style="width:140px;">Actions</th>
              </tr>
            </thead>
            <tbody>
              ${items.map(item => this._staffRowHtml(item)).join('')}
            </tbody>
          </table>
        </div>
        <div class="staff-pagination">
          <div class="staff-pag-summary">
            Showing ${meta.has_prev || meta.has_next ? ((meta.page - 1) * meta.per_page + 1) : 0}–${Math.min(meta.page * meta.per_page, meta.total)} of ${meta.total} records
          </div>
          <div class="staff-pag-controls">
            <button class="staff-pag-btn ${!meta.has_prev ? 'is-disabled' : ''}" data-page="${meta.page - 1}" ${!meta.has_prev ? 'disabled' : ''}><svg class="staff-icon" viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>Previous</button>
            ${this._pageButtons(meta)}
            <button class="staff-pag-btn ${!meta.has_next ? 'is-disabled' : ''}" data-page="${meta.page + 1}" ${!meta.has_next ? 'disabled' : ''}>Next Page<svg class="staff-icon" viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg></button>
          </div>
        </div>
      `;

      wrap.innerHTML = filterHtml + tableHtml;
      this._wireDirectoryEvents(wrap);
    },

    _staffRowHtml(item) {
      const canManage = this.actor && this.actor.can_manage;
      const full = item.full_name || (item.first_name ? item.first_name + ' ' + item.last_name : '—');
      const actions = `
        <div class="staff-row-actions">
          <button class="staff-btn-icon" title="View Profile" aria-label="View Profile" onclick="window.NGIS_STAFF._openProfile('${esc(item.staff_id)}')"><svg class="staff-icon" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg></button>
          ${canManage ? `<button class="staff-btn-icon" title="Edit Staff" aria-label="Edit Staff" onclick="window.NGIS_STAFF._openEditModal('${esc(item.staff_id)}')"><svg class="staff-icon" viewBox="0 0 24 24"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg></button>` : ''}
          ${canManage ? `<button class="staff-btn-icon" style="color:var(--staff-danger)" title="Archive Staff" aria-label="Archive Staff" onclick="window.NGIS_STAFF._archiveStaff('${esc(item.staff_id)}', '${esc(full)}')"><svg class="staff-icon" viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg></button>` : ''}
        </div>
      `;
      return `
        <tr>
          <td><div class="staff-id-cell"><div class="staff-avatar">${initials(full)}</div><div><div class="staff-name">${esc(full)}</div><div class="staff-name-sub">${esc(item.staff_email || item.employee_code || '')}</div></div></div></td>
          <td class="staff-col-num">${esc(item.employee_code || '—')}</td>
          <td>${esc(item.position || '—')}</td>
          <td>${esc(item.department || '—')}</td>
          <td>${esc(item.campus || '—')}</td>
          <td>${statusBadge(item.employment_status)}</td>
          <td class="staff-col-num">${fmtDate(item.hire_date)}</td>
          <td class="staff-col-actions">${actions}</td>
        </tr>
      `;
    },

    _pageButtons(meta) {
      const pages = [];
      const total = meta.total_pages || 1;
      const page = meta.page || 1;
      let start = Math.max(1, page - 2), end = Math.min(total, page + 2);
      if (start > 1) pages.push(`<button class="staff-pag-btn" data-page="1">1</button>`);
      if (start > 2) pages.push('<span class="staff-pag-ellipsis">…</span>');
      for (let i = start; i <= end; i++) {
        pages.push(`<button class="staff-pag-btn ${i === page ? 'is-active' : ''}" data-page="${i}">${i}</button>`);
      }
      if (end < total - 1) pages.push('<span class="staff-pag-ellipsis">…</span>');
      if (end < total) pages.push(`<button class="staff-pag-btn" data-page="${total}">${total}</button>`);
      return pages.join('');
    },

    _wireDirectoryEvents(wrap) {
      const search = $el('.staff-search-input', wrap);
      const clear = $el('.staff-search-clear', wrap);
      const campusSel = $el('#staff-filter-campus', wrap);
      const deptSel = $el('#staff-filter-department', wrap);
      const posSel = $el('#staff-filter-position', wrap);
      const statusSel = $el('#staff-filter-status', wrap);

      const debounce = (fn, ms) => { let t; return () => { clearTimeout(t); t = setTimeout(fn, ms); }; };

      const apply = () => {
        this.filters = {
          q: search.value.trim(),
          campus: campusSel.value,
          department: deptSel.value,
          position: posSel.value,
          employment_status: statusSel.value,
          sort: 'full_name', order: 'asc', page: 1, per_page: 20,
        };
        this._renderDirectory();
      };

      search.addEventListener('input', debounce(apply, 200));
      clear.addEventListener('click', () => {
        search.value = ''; apply();
      });
      [campusSel, deptSel, posSel, statusSel].forEach(sel => sel.addEventListener('change', apply));

      wrap.addEventListener('click', (e) => {
        const btn = e.target.closest('.staff-pag-btn');
        if (btn && !btn.disabled && !btn.classList.contains('is-active') && !btn.classList.contains('is-disabled')) {
          e.preventDefault();
          this.filters.page = parseInt(btn.getAttribute('data-page'), 10);
          this._renderDirectory();
        }
      });
    },

    // ── create / edit modals ─────────────────────────────────────────────

    _openCreateModal() {
      const form = `
        <form id="staffCreateForm" class="staff-form staff-form-grid-2">
          <div class="staff-form-row"><label>Title</label><select name="title"><option value="">Select</option><option value="mr">Mr</option><option value="ms">Ms</option><option value="mrs">Mrs</option><option value="other">Other</option></select></div>
          <div class="staff-form-row"><label>First Name <span style="color:var(--staff-danger)">*</span></label><input name="first_name" required></div>
          <div class="staff-form-row"><label>Middle Name</label><input name="middle_name"></div>
          <div class="staff-form-row"><label>Last Name <span style="color:var(--staff-danger)">*</span></label><input name="last_name" required></div>
          <div class="staff-form-row"><label>Preferred Name</label><input name="preferred_name"></div>
          <div class="staff-form-row"><label>Gender</label><select name="gender"><option value="">Select</option><option value="male">Male</option><option value="female">Female</option><option value="other">Other</option><option value="unspecified">Unspecified</option></select></div>
          <div class="staff-form-row"><label>Date of Birth</label><input type="date" name="date_of_birth"></div>
          <div class="staff-form-row"><label>Primary Phone</label><input type="tel" name="primary_phone"></div>
          <div class="staff-form-row"><label>Staff Email <span style="color:var(--staff-danger)">*</span></label><input type="email" name="staff_email" required></div>
          <div class="staff-form-row"><label>Personal Email</label><input type="email" name="personal_email"></div>
          <div class="staff-form-row"><label>Position</label><select name="position">${POSITION_OPTIONS}</select></div>
          <div class="staff-form-row"><label>Department</label><select name="department">${DEPARTMENT_OPTIONS}</select></div>
          <div class="staff-form-row"><label>Campus</label><select name="campus"><option value="Tuol Kork">Tuol Kork</option><option value="Chamkarmon">Chamkarmon</option><option value="STEM">STEM</option><option value="Sen Sok">Sen Sok</option></select></div>
          <div class="staff-form-row"><label>Employment Type</label><select name="employment_type"><option value="full_time">Full-time</option><option value="part_time">Part-time</option><option value="contract">Contract</option><option value="temporary">Temporary</option></select></div>
          <div class="staff-form-row"><label>Employment Status</label><select name="employment_status"><option value="active">Active</option><option value="probation">Probation</option><option value="on_leave">On Leave</option></select></div>
          <div class="staff-form-row"><label>Hire Date</label><input type="date" name="hire_date"></div>
          <div class="staff-form-row"><label>Employee Code</label><input name="employee_code"></div>
          <div class="staff-form-row" style="grid-column: 1 / -1;"><label>Admin Remarks</label><textarea name="admin_remarks" rows="2"></textarea></div>
        </form>
      `;
      this._openModal('Add Staff Member', form, async (close) => {
        const formEl = document.getElementById('staffCreateForm');
        const fd = new FormData(formEl);
        const payload = {};
        for (const [k, v] of fd.entries()) payload[k] = v;
        try {
          await api('/staff', { method: 'POST', body: payload });
          close();
          this._renderDirectory();
          this._toast('Staff member added successfully.');
        } catch (e) {
          this._toast(e.message || 'Failed to add staff member.', 'error');
        }
      });
    },

    _openEditModal(staffId) {
      api(`/staff/${staffId}`).then(({ data }) => {
        const p = data.profile || {};
        const form = `
          <form id="staffEditForm" class="staff-form staff-form-grid-2">
            <input type="hidden" name="staff_id" value="${esc(p.staff_id || '')}">
            <div class="staff-form-row"><label>Title</label><select name="title">${OPTION(p.title, ['mr', 'ms', 'mrs', 'other'])}</select></div>
            <div class="staff-form-row"><label>First Name</label><input name="first_name" value="${esc(p.first_name || '')}"></div>
            <div class="staff-form-row"><label>Middle Name</label><input name="middle_name" value="${esc(p.middle_name || '')}"></div>
            <div class="staff-form-row"><label>Last Name</label><input name="last_name" value="${esc(p.last_name || '')}"></div>
            <div class="staff-form-row"><label>Preferred Name</label><input name="preferred_name" value="${esc(p.preferred_name || '')}"></div>
            <div class="staff-form-row"><label>Gender</label><select name="gender">${OPTION(p.gender, ['male', 'female', 'other', 'unspecified'])}</select></div>
            <div class="staff-form-row"><label>Date of Birth</label><input type="date" name="date_of_birth" value="${esc(p.date_of_birth || '')}"></div>
            <div class="staff-form-row"><label>Primary Phone</label><input type="tel" name="primary_phone" value="${esc(p.primary_phone || '')}"></div>
            <div class="staff-form-row"><label>Staff Email</label><input type="email" name="staff_email" value="${esc(p.staff_email || '')}"></div>
            <div class="staff-form-row"><label>Personal Email</label><input type="email" name="personal_email" value="${esc(p.personal_email || '')}"></div>
            <div class="staff-form-row"><label>Position</label><select name="position">${OPTION(p.position, POSITIONS)}</select></div>
            <div class="staff-form-row"><label>Department</label><select name="department">${OPTION(p.department, DEPARTMENTS)}</select></div>
            <div class="staff-form-row"><label>Campus</label><select name="campus">${OPTION(p.campus, ['Tuol Kork', 'Chamkarmon', 'STEM', 'Sen Sok'])}</select></div>
            <div class="staff-form-row"><label>Employment Type</label><select name="employment_type">${OPTION(p.employment_type, ['full_time', 'part_time', 'contract', 'temporary'])}</select></div>
            <div class="staff-form-row"><label>Employment Status</label><select name="employment_status">${OPTION(p.employment_status, EMPLOYMENT_STATUSES)}</select></div>
            <div class="staff-form-row"><label>Hire Date</label><input type="date" name="hire_date" value="${esc(p.hire_date || '')}"></div>
            <div class="staff-form-row"><label>Employee Code</label><input name="employee_code" value="${esc(p.employee_code || '')}"></div>
            <div class="staff-form-row" style="grid-column: 1 / -1;"><label>Admin Remarks</label><textarea name="admin_remarks" rows="2">${esc(p.admin_remarks || '')}</textarea></div>
          </form>
        `;
        this._openModal('Edit Staff Member', form, async (close) => {
          const formEl = document.getElementById('staffEditForm');
          const fd = new FormData(formEl);
          const payload = {};
          for (const [k, v] of fd.entries()) payload[k] = v;
          try {
            await api(`/staff/${staffId}`, { method: 'PATCH', body: payload });
            close();
            this._renderDirectory();
            this._toast('Staff member updated successfully.');
          } catch (e) {
            this._toast(e.message || 'Failed to update staff member.', 'error');
          }
        });
      }).catch(e => this._toast(e.message || 'Failed to load staff profile.', 'error'));
    },

    async _archiveStaff(staffId, name) {
      if (!confirm(`Archive staff member "${esc(name)}"? This sets their employment status to archived.`)) return;
      try {
        await api(`/staff/${staffId}/archive`, { method: 'POST', body: { reason: 'Archived via staff directory' } });
        this._renderDirectory();
        this._toast('Staff member archived.');
      } catch (e) {
        this._toast(e.message || 'Failed to archive staff member.', 'error');
      }
    },

    // ── profile ──────────────────────────────────────────────────────────

    async _openProfile(staffId) {
      const overlay = $el('#staffProfileOverlay');
      const body = $el('#staffProfileBody');
      overlay.classList.add('is-open');
      body.innerHTML = `
        <div class="staff-state"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6m4 6v-6m-4 6v-6m-4-6v6m8-6v6m-8-6v6"/></svg></div><h3>Loading profile…</h3></div>
      `;
      try {
        const { data } = await api(`/staff/${staffId}`);
        this._renderProfileBody(body, data);
      } catch (e) {
        body.innerHTML = `<div class="staff-state"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12.01" y2="8"/><path d="M12 16h.01M12 20h.01"/></svg></div><h3>Unable to load profile</h3><p>${esc(e.message)}</p></div>`;
      }
    },

    _renderProfileBody(body, data) {
      const p = data.profile || {};
      const full = p.full_name || (p.first_name ? p.first_name + ' ' + p.last_name : '—');
      const tabs = [
        { id: 'overview', label: 'Overview' },
        { id: 'employment', label: 'Employment History' },
        { id: 'qualifications', label: 'Academic Qualifications' },
        { id: 'assignments', label: 'Teaching Assignments' },
        { id: 'responsibilities', label: 'Administrative Responsibilities' },
        { id: 'documents', label: 'Documents' },
        { id: 'audit', label: 'Activity Logs' },
      ];
      const tabHtml = tabs.map(t => `<button class="staff-profile-tab ${t.id === 'overview' ? 'is-active' : ''}" data-tab="${t.id}">${esc(t.label)}</button>`).join('');
      body.innerHTML = `
        <div class="staff-profile-head">
          <div class="staff-profile-avatar">${initials(full)}</div>
          <div class="staff-profile-info">
            <h2>${esc(full)}</h2>
            <div class="staff-profile-meta">${esc(p.position || 'Staff')} · ${esc(p.department || '')} · ${esc(p.campus || '')}</div>
          </div>
        </div>
        <div class="staff-profile-tabs">${tabHtml}</div>
        <div class="staff-profile-panel" id="staffProfileTabOverview">${this._profileOverviewHtml(p)}</div>
        <div class="staff-profile-panel hidden" id="staffProfileTabEmployment">${this._profileEmploymentHtml(data.employment_history || [])}</div>
        <div class="staff-profile-panel hidden" id="staffProfileTabQualifications">${this._profileQualificationsHtml(data.academic_qualifications || [])}</div>
        <div class="staff-profile-panel hidden" id="staffProfileTabAssignments">${this._profileAssignmentsHtml(data.teaching_assignments || [])}</div>
        <div class="staff-profile-panel hidden" id="staffProfileTabResponsibilities">${this._profileResponsibilitiesHtml(data.administrative_responsibilities || [])}</div>
        <div class="staff-profile-panel hidden" id="staffProfileTabDocuments">${this._profileDocumentsHtml(data.documents || [], p.staff_id)}</div>
        <div class="staff-profile-panel hidden" id="staffProfileTabAudit">${this._profileAuditHtml(data.audit_log || [])}</div>
      `;
      body.addEventListener('click', (e) => {
        const tab = e.target.closest('.staff-profile-tab');
        if (!tab) return;
        const id = tab.getAttribute('data-tab');
        $all('.staff-profile-tab', body).forEach(t => t.classList.toggle('is-active', t === tab));
        $all('.staff-profile-panel', body).forEach(panel => panel.classList.toggle('hidden', panel.id !== `staffProfileTab${id[0].toUpperCase() + id.slice(1)}`));
      });
    },

    _profileOverviewHtml(p) {
      const fields = [
        ['Employee Code', p.employee_code || '—'],
        ['Position', p.position || '—'],
        ['Department', p.department || '—'],
        ['Campus', p.campus || '—'],
        ['Employment Status', statusBadge(p.employment_status)],
        ['Employment Type', p.employment_type || '—'],
        ['Contract Type', p.contract_type || '—'],
        ['Hire Date', fmtDate(p.hire_date)],
        ['Contract End', fmtDate(p.contract_end_date)],
        ['Staff Email', p.staff_email || '—'],
        ['Personal Email', p.personal_email || '—'],
        ['Primary Phone', p.primary_phone || '—'],
        ['Secondary Phone', p.secondary_phone || '—'],
        ['Gender', p.gender || '—'],
        ['Date of Birth', fmtDate(p.date_of_birth)],
        ['Nationality', p.nationality || '—'],
      ];
      return `
        <div class="staff-profile-grid">
          ${fields.map(([label, value]) => `
            <div class="staff-profile-field">
              <span class="staff-profile-label">${esc(label)}</span>
              <span class="staff-profile-value">${value}</span>
            </div>
          `).join('')}
        </div>
        ${p.general_admin_notes ? `<div class="staff-profile-field" style="grid-column: 1 / -1;"><span class="staff-profile-label">Admin Remarks</span><span class="staff-profile-value">${esc(p.general_admin_notes)}</span></div>` : ''}
      `;
    },

    _profileEmploymentHtml(list) {
      if (!list.length) return `<div class="staff-state" style="padding:24px 0;"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6m4 6v-6m-4 6v-6m-4-6v6m8-6v6m-8-6v6"/></svg></div><h3>No employment history on record</h3></div>`;
      return `
        <table class="staff-table">
          <thead><tr><th>Position</th><th>Department</th><th>Campus</th><th class="staff-col-num">Start Date</th><th class="staff-col-num">End Date</th><th>Reason</th></tr></thead>
          <tbody>${list.map(h => `
            <tr><td>${esc(h.position || '—')}</td><td>${esc(h.department || '—')}</td><td>${esc(h.campus || '—')}</td><td class="staff-col-num">${fmtDate(h.start_date)}</td><td class="staff-col-num">${fmtDate(h.end_date)}</td><td>${esc(h.reason || '—')}</td></tr>
          `).join('')}</tbody>
        </table>
      `;
    },

    _profileQualificationsHtml(list) {
      if (!list.length) return `<div class="staff-state" style="padding:24px 0;"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6m4 6v-6m-4 6v-6m-4-6v6m8-6v6m-8-6v6"/></svg></div><h3>No academic qualifications on record</h3></div>`;
      return `
        <table class="staff-table">
          <thead><tr><th>Degree Level</th><th>Degree Title</th><th>Field of Study</th><th>Institution</th><th class="staff-col-num">Graduation Year</th><th>Verified</th></tr></thead>
          <tbody>${list.map(q => `
            <tr><td>${esc(q.degree_level || '—')}</td><td>${esc(q.degree_title || '—')}</td><td>${esc(q.field_of_study || '—')}</td><td>${esc(q.institution || '—')}</td><td class="staff-col-num">${esc(q.graduation_year || '—')}</td><td>${q.verified ? '<span class="staff-badge staff-badge-success">Yes</span>' : '<span class="staff-badge staff-badge-neutral">No</span>'}</td></tr>
          `).join('')}</tbody>
        </table>
      `;
    },

    _profileAssignmentsHtml(list) {
      if (!list.length) return `<div class="staff-state" style="padding:24px 0;"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6m4 6v-6m-4 6v-6m-4-6v6m8-6v6m-8-6v6"/></svg></div><h3>No teaching assignments on record</h3></div>`;
      return `
        <table class="staff-table">
          <thead><tr><th>Class</th><th>Subject</th><th>Academic Year</th><th>Term</th><th>Primary</th></tr></thead>
          <tbody>${list.map(a => `
            <tr><td>${esc(a.class_id || '—')}</td><td>${esc(a.subject || '—')}</td><td>${esc(a.academic_year || '—')}</td><td>${esc(a.term || '—')}</td><td>${a.is_primary ? '<span class="staff-badge staff-badge-success">Yes</span>' : '<span class="staff-badge staff-badge-neutral">No</span>'}</td></tr>
          `).join('')}</tbody>
        </table>
      `;
    },

    _profileResponsibilitiesHtml(list) {
      if (!list.length) return `<div class="staff-state" style="padding:24px 0;"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6m4 6v-6m-4 6v-6m-4-6v6m8-6v6m-8-6v6"/></svg></div><h3>No administrative responsibilities on record</h3></div>`;
      return `
        <table class="staff-table">
          <thead><tr><th>Responsibility Role</th><th>Scope</th><th class="staff-col-num">Start Date</th><th class="staff-col-num">End Date</th><th>Active</th></tr></thead>
          <tbody>${list.map(r => `
            <tr><td>${esc(r.responsibility_role || '—')}</td><td>${esc(r.scope || '—')}</td><td class="staff-col-num">${fmtDate(r.start_date)}</td><td class="staff-col-num">${fmtDate(r.end_date)}</td><td>${r.is_active ? '<span class="staff-badge staff-badge-success">Yes</span>' : '<span class="staff-badge staff-badge-neutral">No</span>'}</td></tr>
          `).join('')}</tbody>
        </table>
      `;
    },

    _profileDocumentsHtml(list, staffId) {
      const canManage = this.actor && this.actor.can_manage;
      const rows = list.map(d => `
        <tr>
          <td>${esc(d.document_type || 'Document')}</td>
          <td>${esc(d.original_name || d.file_name || '—')}</td>
          <td class="staff-col-num">${(d.size_bytes / 1024).toFixed(1)} KB</td>
          <td class="staff-col-num">${fmtDate(d.uploaded_at)}</td>
          <td class="staff-col-actions">
            <a href="${STAFF_API}/staff/${staffId}/documents/${d.document_id}/download" class="staff-btn-icon" title="Download" aria-label="Download"><svg class="staff-icon" viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg></a>
            ${canManage ? `<button class="staff-btn-icon" style="color:var(--staff-danger)" title="Delete" aria-label="Delete" onclick="event.stopPropagation(); window.NGIS_STAFF._deleteDocument('${staffId}', '${d.document_id}', '${esc(d.original_name || d.file_name || '')}')"><svg class="staff-icon" viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg></button>` : ''}
          </td>
        </tr>
      `).join('');
      return `
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
          <h3 style="font-size:15px;font-weight:500;">Documents</h3>
          ${canManage ? `<button class="staff-btn staff-btn-icon" title="Upload Document" aria-label="Upload Document" onclick="window.NGIS_STAFF._openUploadDocumentModal('${staffId}')"><svg class="staff-icon" viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg></button>` : ''}
        </div>
        ${list.length ? `<table class="staff-table"><thead><tr><th>Type</th><th>File Name</th><th class="staff-col-num">Size</th><th class="staff-col-num">Uploaded</th><th class="staff-col-actions">Actions</th></tr></thead><tbody>${rows}</tbody></table>` : `<div class="staff-state" style="padding:24px 0;"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 0 0"></svg></div><h3>No documents on record</h3></div>`}
      `;
    },

    _profileAuditHtml(list) {
      if (!list.length) return `<div class="staff-state" style="padding:24px 0;"><h3>No activity log on record</h3></div>`;
      return `
        <table class="staff-table">
          <thead><tr><th>Actor</th><th>Role</th><th>Action</th><th>Details</th><th class="staff-col-num">Date</th></tr></thead>
          <tbody>${list.map(a => `
            <tr><td>${esc(a.actor_name || a.actor_id || '—')}</td><td>${esc(a.actor_role || '—')}</td><td>${esc(a.action || '—')}</td><td>${esc(a.details || '—')}</td><td class="staff-col-num">${fmtDate(a.created_at)}</td></tr>
          `).join('')}</tbody>
        </table>
      `;
    },

    async _deleteDocument(staffId, documentId, name) {
      if (!confirm(`Delete document "${esc(name)}"?`)) return;
      try {
        await api(`/staff/${staffId}/documents/${documentId}`, { method: 'DELETE' });
        this._openProfile(staffId);
        this._toast('Document deleted.');
      } catch (e) {
        this._toast(e.message || 'Failed to delete document.', 'error');
      }
    },

    async _openUploadDocumentModal(staffId) {
      const form = `
        <form id="staffUploadDocForm">
          <div class="staff-form-row"><label>Document Type</label><select name="document_type" required>${DOCUMENT_TYPE_OPTIONS}</select></div>
          <div class="staff-form-row"><label>Description</label><input name="description"></div>
          <div class="staff-form-row"><label>File <span style="color:var(--staff-danger)">*</span></label><input type="file" name="file" required></div>
        </form>
      `;
      this._openModal('Upload Document', form, async (close) => {
        const formEl = document.getElementById('staffUploadDocForm');
        const fd = new FormData(formEl);
        try {
          await api(`/staff/${staffId}/documents`, { method: 'POST', form: fd });
          close();
          this._openProfile(staffId);
          this._toast('Document uploaded.');
        } catch (e) {
          this._toast(e.message || 'Failed to upload document.', 'error');
        }
      });
    },

    // ── modal ────────────────────────────────────────────────────────────

    _openModal(title, formHtml, onSubmit) {
      const existing = $el('#staffModalOverlay');
      if (existing) existing.remove();
      const overlay = document.createElement('div');
      overlay.id = 'staffModalOverlay';
      overlay.className = 'staff-modal-overlay';
      overlay.innerHTML = `
        <div class="staff-modal-panel">
          <div class="staff-modal-head">
            <h3>${esc(title)}</h3>
            <button class="staff-modal-close" aria-label="Close"><svg class="staff-icon" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
          </div>
          <div class="staff-modal-body">${formHtml}</div>
          <div class="staff-modal-foot">
            <button class="staff-btn" type="button" data-action="cancel">Cancel</button>
            <button class="staff-btn staff-btn-primary" type="button" data-action="submit">Save</button>
          </div>
        </div>
      `;
      document.body.appendChild(overlay);
      overlay.classList.add('is-open');
      const close = () => { overlay.classList.remove('is-open'); setTimeout(() => overlay.remove(), 200); };
      overlay.querySelector('.staff-modal-close').addEventListener('click', close);
      overlay.querySelector('[data-action="cancel"]').addEventListener('click', close);
      overlay.querySelector('[data-action="submit"]').addEventListener('click', (e) => {
        e.preventDefault();
        const formEl = overlay.querySelector('form');
        if (formEl && !formEl.checkValidity()) { formEl.reportValidity(); return; }
        onSubmit(close);
      });
      overlay.addEventListener('click', (e) => { if (e.target === overlay) close(); });
      return close;
    },

    // ── toast ────────────────────────────────────────────────────────────

    _toast(msg, type = 'success') {
      const container = document.getElementById('ngisToastContainer') || (() => {
        const c = document.createElement('div'); c.id = 'ngisToastContainer';
        c.style.position = 'fixed'; c.style.bottom = '24px'; c.style.right = '24px';
        c.style.zIndex = '5000'; c.style.display = 'flex'; c.style.flexDirection = 'column'; c.style.gap = '8px';
        document.body.appendChild(c); return c;
      })();
      const t = document.createElement('div');
      const bg = type === 'error' ? '#C62828' : type === 'warning' ? '#967000' : '#176B45';
      t.style.cssText = `background:${bg};color:#FFFFFF;padding:10px 16px;border-radius:8px;font-size:13px;font-weight:500;box-shadow:0 4px 12px rgba(0,0,0,0.15);animation:slideIn 200ms ease-out`;
      t.textContent = msg;
      container.appendChild(t);
      setTimeout(() => { t.style.opacity = '0'; setTimeout(() => t.remove(), 200); }, 3000);
    },
  };

  // ── option helpers (populated at module load) ──────────────────────────

  const POSITIONS = ['Teacher', 'Principal', 'Assistant Principal', 'Academic Coordinator', 'Department Head', 'Admin Staff', 'Support Staff', 'Librarian', 'Counselor'];
  const DEPARTMENTS = ['Khmer Studies', 'Mathematics', 'Science', 'Physics', 'Chemistry', 'Biology', 'English', 'Social Studies', 'History', 'Geography', 'Information Technology', 'Physical Education', 'Arts', 'Music', 'Administration', 'Student Affairs', 'Library', 'Guidance Counseling'];
  const EMPLOYMENT_STATUSES = ['active', 'probation', 'on_leave', 'resigned', 'terminated', 'retired', 'archived'];
  const POSITION_OPTIONS = POSITIONS.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('');
  const DEPARTMENT_OPTIONS = DEPARTMENTS.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('');
  const DOCUMENT_TYPE_OPTIONS = ['Staff Profile Photo', 'National ID Copy', 'Passport Copy', 'Employment Contract', 'Academic Degree Certificate', 'Teaching License', 'Professional Development Certificate', 'Reference Letter', 'Other Supporting Documents'].map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('');

  function OPTION(value, list) {
    return list.map(v => `<option value="${esc(v)}" ${String(value) === String(v) ? 'selected' : ''}>${esc(v)}</option>`).join('');
  }

  // ── auto-init ──────────────────────────────────────────────────────────

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      const root = document.querySelector('[data-ngis-staff]');
      if (root) window.NGIS_STAFF.init({ root: '[data-ngis-staff]' });
    });
  } else {
    const root = document.querySelector('[data-ngis-staff]');
    if (root) window.NGIS_STAFF.init({ root: '[data-ngis-staff]' });
  }

})();
