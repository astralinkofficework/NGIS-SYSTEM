/* ==========================================================================
   NGIS Staff Profile — shared profile renderer
   Renders a full staff profile (overview + tabs) inside a root element.
   Scoped to [data-ngis-staff-profile]. Reuses ngis-staff.css tokens.
   ========================================================================== */
(function () {
  "use strict";

  const STAFF_API = '/api/staff';

  function $el(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }

  function getToken() {
    try { return localStorage.getItem('ngis_token') || ''; } catch (e) { return ''; }
  }

  async function api(path, { method = 'GET', headers = {} } = {}) {
    const res = await fetch(STAFF_API + path, {
      method, headers: { Authorization: `Bearer ${getToken()}`, 'Accept': 'application/json', ...headers },
    });
    if (!res.ok) {
      let err = { code: 'REQUEST_FAILED', message: `HTTP ${res.status}` };
      try { err = await res.json(); } catch (e) {}
      throw new Error(err.message || err.code || `HTTP ${res.status}`);
    }
    return res.json();
  }

  function esc(html) {
    return String(html ?? '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function initials(name) {
    return String(name ?? '').split(/\s+/).map(p => p[0]).filter(Boolean).join('').toUpperCase().slice(0, 2) || 'ST';
  }

  function statusBadge(status) {
    const s = String(status ?? '').toLowerCase();
    let cls = 'staff-badge-neutral';
    if (s === 'active') cls = 'staff-badge-success';
    else if (s === 'probation' || s === 'on_leave') cls = 'staff-badge-warning';
    else if (s === 'resigned' || s === 'terminated' || s === 'retired' || s === 'archived') cls = 'staff-badge-danger';
    return `<span class="staff-badge ${cls}">${esc(status || '—')}</span>`;
  }

  function fmtDate(v) { if (!v) return '—'; return String(v).slice(0, 10); }

  window.NGIS_STAFF_PROFILE = {
    root: null,
    actor: null,

    async init(opts = {}) {
      this.root = document.querySelector(opts.root || '[data-ngis-staff-profile]') || document.body;
      if (!this.root) return;
      this.root.setAttribute('data-ngis-staff-profile', '');
      const staffId = opts.staffId || this._staffIdFromUrl();
      if (!staffId) {
        this.root.innerHTML = this._errorHtml('No staff member specified.');
        return;
      }
      await this._loadContext();
      await this._render(staffId);
    },

    _staffIdFromUrl() {
      const m = window.location.pathname.match(/\/staff\/([^/?#]+)/);
      return m ? m[1] : null;
    },

    async _loadContext() {
      try {
        const { data } = await api('/context');
        this.actor = data;
      } catch (e) {
        this.actor = { role: '', can_manage: false, can_view: false };
      }
    },

    async _render(staffId) {
      this.root.innerHTML = this._skeletonHtml();
      try {
        const { data } = await api(`/staff/${staffId}`);
        this.root.innerHTML = this._profileHtml(data);
        this._wireTabs();
      } catch (e) {
        this.root.innerHTML = this._errorHtml(e.message);
      }
    },

    _skeletonHtml() {
      return `
        <div class="staff-state" style="text-align:center;padding:48px 24px;">
          <div class="staff-state-icon" style="margin:0 auto 16px;"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6m4 6v-6m-4 6v-6m-4-6v6m8-6v6m-8-6v6"/></svg></div>
          <h3>Loading staff profile…</h3>
        </div>`;
    },

    _errorHtml(msg) {
      return `
        <div class="staff-state" style="text-align:center;padding:48px 24px;">
          <div class="staff-state-icon" style="margin:0 auto 16px;"><svg class="staff-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12.01" y2="8"/><path d="M12 16h.01M12 20h.01"/></svg></div>
          <h3>Unable to load staff profile</h3>
          <p>${esc(msg)}</p>
          <button class="staff-btn staff-btn-primary" onclick="location.reload()">Try Again</button>
        </div>`;
    },

    _profileHtml(data) {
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
      const tabHtml = tabs.map(t => `
        <button class="staff-profile-tab ${t.id === 'overview' ? 'is-active' : ''}" data-tab="${t.id}">${esc(t.label)}</button>
      `).join('');
      return `
        <div class="staff-profile-head">
          <div class="staff-profile-avatar">${initials(full)}</div>
          <div class="staff-profile-info">
            <h2>${esc(full)}</h2>
            <div class="staff-profile-meta">${esc(p.position || 'Staff')} · ${esc(p.department || '')} · ${esc(p.campus || '')}</div>
          </div>
        </div>
        <div class="staff-profile-tabs">${tabHtml}</div>
        <div class="staff-profile-panel" id="sptOverview">${this._overviewHtml(p)}</div>
        <div class="staff-profile-panel hidden" id="sptEmployment">${this._employmentHtml(data.employment_history || [])}</div>
        <div class="staff-profile-panel hidden" id="sptQualifications">${this._qualificationsHtml(data.academic_qualifications || [])}</div>
        <div class="staff-profile-panel hidden" id="sptAssignments">${this._assignmentsHtml(data.teaching_assignments || [])}</div>
        <div class="staff-profile-panel hidden" id="sptResponsibilities">${this._responsibilitiesHtml(data.administrative_responsibilities || [])}</div>
        <div class="staff-profile-panel hidden" id="sptDocuments">${this._documentsHtml(data.documents || [], p.staff_id)}</div>
        <div class="staff-profile-panel hidden" id="sptAudit">${this._auditHtml(data.audit_log || [])}</div>
      `;
    },

    _wireTabs() {
      const root = this.root;
      root.addEventListener('click', (e) => {
        const tab = e.target.closest('.staff-profile-tab');
        if (!tab) return;
        const id = tab.getAttribute('data-tab');
        const targetId = 'spt' + id[0].toUpperCase() + id.slice(1);
        $all('.staff-profile-tab', root).forEach(t => t.classList.toggle('is-active', t === tab));
        $all('.staff-profile-panel', root).forEach(panel => panel.classList.toggle('hidden', panel.id !== targetId));
      });
    },

    _overviewHtml(p) {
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

    _employmentHtml(list) {
      if (!list.length) return this._emptyHtml('No employment history on record');
      return `
        <table class="staff-table">
          <thead><tr><th>Position</th><th>Department</th><th>Campus</th><th class="staff-col-num">Start Date</th><th class="staff-col-num">End Date</th><th>Reason</th></tr></thead>
          <tbody>${list.map(h => `
            <tr><td>${esc(h.position || '—')}</td><td>${esc(h.department || '—')}</td><td>${esc(h.campus || '—')}</td><td class="staff-col-num">${fmtDate(h.start_date)}</td><td class="staff-col-num">${fmtDate(h.end_date)}</td><td>${esc(h.reason || '—')}</td></tr>
          `).join('')}</tbody>
        </table>`;
    },

    _qualificationsHtml(list) {
      if (!list.length) return this._emptyHtml('No academic qualifications on record');
      return `
        <table class="staff-table">
          <thead><tr><th>Degree Level</th><th>Degree Title</th><th>Field of Study</th><th>Institution</th><th class="staff-col-num">Graduation Year</th><th>Verified</th></tr></thead>
          <tbody>${list.map(q => `
            <tr><td>${esc(q.degree_level || '—')}</td><td>${esc(q.degree_title || '—')}</td><td>${esc(q.field_of_study || '—')}</td><td>${esc(q.institution || '—')}</td><td class="staff-col-num">${esc(q.graduation_year || '—')}</td><td>${q.verified ? '<span class="staff-badge staff-badge-success">Yes</span>' : '<span class="staff-badge staff-badge-neutral">No</span>'}</td></tr>
          `).join('')}</tbody>
        </table>`;
    },

    _assignmentsHtml(list) {
      if (!list.length) return this._emptyHtml('No teaching assignments on record');
      return `
        <table class="staff-table">
          <thead><tr><th>Class</th><th>Subject</th><th>Academic Year</th><th>Term</th><th>Primary</th></tr></thead>
          <tbody>${list.map(a => `
            <tr><td>${esc(a.class_id || '—')}</td><td>${esc(a.subject || '—')}</td><td>${esc(a.academic_year || '—')}</td><td>${esc(a.term || '—')}</td><td>${a.is_primary ? '<span class="staff-badge staff-badge-success">Yes</span>' : '<span class="staff-badge staff-badge-neutral">No</span>'}</td></tr>
          `).join('')}</tbody>
        </table>`;
    },

    _responsibilitiesHtml(list) {
      if (!list.length) return this._emptyHtml('No administrative responsibilities on record');
      return `
        <table class="staff-table">
          <thead><tr><th>Responsibility Role</th><th>Scope</th><th class="staff-col-num">Start Date</th><th class="staff-col-num">End Date</th><th>Active</th></tr></thead>
          <tbody>${list.map(r => `
            <tr><td>${esc(r.responsibility_role || '—')}</td><td>${esc(r.scope || '—')}</td><td class="staff-col-num">${fmtDate(r.start_date)}</td><td class="staff-col-num">${fmtDate(r.end_date)}</td><td>${r.is_active ? '<span class="staff-badge staff-badge-success">Yes</span>' : '<span class="staff-badge staff-badge-neutral">No</span>'}</td></tr>
          `).join('')}</tbody>
        </table>`;
    },

    _documentsHtml(list, staffId) {
      const canManage = this.actor && this.actor.can_manage;
      const rows = list.map(d => `
        <tr>
          <td>${esc(d.document_type || 'Document')}</td>
          <td>${esc(d.original_name || d.file_name || '—')}</td>
          <td class="staff-col-num">${(d.size_bytes / 1024).toFixed(1)} KB</td>
          <td class="staff-col-num">${fmtDate(d.uploaded_at)}</td>
          <td class="staff-col-actions">
            <a href="${STAFF_API}/staff/${staffId}/documents/${d.document_id}/download" class="staff-btn-icon" title="Download" aria-label="Download"><svg class="staff-icon" viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg></a>
          </td>
        </tr>
      `).join('');
      return `
        ${list.length ? `<table class="staff-table"><thead><tr><th>Type</th><th>File Name</th><th class="staff-col-num">Size</th><th class="staff-col-num">Uploaded</th><th class="staff-col-actions">Actions</th></tr></thead><tbody>${rows}</tbody></table>` : this._emptyHtml('No documents on record')}
      `;
    },

    _auditHtml(list) {
      if (!list.length) return this._emptyHtml('No activity log on record');
      return `
        <table class="staff-table">
          <thead><tr><th>Actor</th><th>Role</th><th>Action</th><th>Details</th><th class="staff-col-num">Date</th></tr></thead>
          <tbody>${list.map(a => `
            <tr><td>${esc(a.actor_name || a.actor_id || '—')}</td><td>${esc(a.actor_role || '—')}</td><td>${esc(a.action || '—')}</td><td>${esc(a.details || '—')}</td><td class="staff-col-num">${fmtDate(a.created_at)}</td></tr>
          `).join('')}</tbody>
        </table>`;
    },

    _emptyHtml(msg) {
      return `<div class="staff-state" style="padding:24px 0;"><div class="staff-state-icon"><svg class="staff-icon" viewBox="0 0 24 24"></svg></div><h3>${esc(msg)}</h3></div>`;
    },
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      const root = document.querySelector('[data-ngis-staff-profile]');
      if (root) window.NGIS_STAFF_PROFILE.init({ root: '[data-ngis-staff-profile]' });
    });
  } else {
    const root = document.querySelector('[data-ngis-staff-profile]');
    if (root) window.NGIS_STAFF_PROFILE.init({ root: '[data-ngis-staff-profile]' });
  }

})();
