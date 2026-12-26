/* NGIS Account Settings — shared Teacher/Student controller
   Read-only by default, explicit edit flows, native mobile views. */
(function (window, document) {
  'use strict';

  var CONFIG = window.ACCOUNT_SETTINGS_CONFIG || {};
  var IS_STUDENT_PROFILE = CONFIG.role === 'student';
  var SECTIONS = IS_STUDENT_PROFILE ? ['personal', 'activity'] : ['personal'];
  var MOBILE_QUERY = window.matchMedia ? window.matchMedia('(max-width: 640px)') : null;
  var state = {
    data: null,
    section: 'personal',
    loading: true,
    error: '',
    classes: null,
    otherClassesOpen: false,
    activity: { items: [], total: 0, loading: false, error: '', loaded: false, limit: 10 }
  };
  var activeMobileAccountView = null;
  var photoPickerTrigger = null;
  var identityUnavailable = false;
  var profileLoadRequestId = 0;
  var IDENTITY_UNAVAILABLE_MESSAGE = 'Your session could not be verified. Sign in again to view your account.';

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function isMobile() { return Boolean(MOBILE_QUERY && MOBILE_QUERY.matches); }

  function hydrate(scope) {
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(scope || document);
    }
    if (window.NGIS_NATIVE && typeof window.NGIS_NATIVE.enhanceForms === 'function') {
      window.NGIS_NATIVE.enhanceForms(scope || document);
    }
  }

  function toast(message, type) {
    var api = window.NGISUI && window.NGISUI.toast;
    var kind = type || 'info';
    if (api && typeof api[kind] === 'function') api[kind](message);
    else if (typeof window.toast === 'function') window.toast(message, kind);
  }

  function authHeaders() {
    var token = window.NGISAuth && window.NGISAuth.getToken ? window.NGISAuth.getToken() : localStorage.getItem('ngis_token');
    return { Authorization: 'Bearer ' + (token || '') };
  }

  async function api(path, options) {
    var opts = Object.assign({}, options || {});
    var headers = Object.assign({}, authHeaders(), opts.headers || {});
    if (opts.body && !(opts.body instanceof FormData) && typeof opts.body !== 'string') {
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(opts.body);
    }
    opts.headers = headers;
    var res = await window.fetch(path, opts);
    var payload = null;
    try { payload = await res.json(); } catch (e) { payload = null; }
    if (res.status === 401) {
      window.dispatchEvent(new CustomEvent('ngis:session-expired', { detail: { role: CONFIG.role } }));
    }
    if (!res.ok || (payload && payload.success === false)) {
      var err = (payload && payload.error) || (payload && payload.message) || 'Request failed.';
      throw new Error(typeof err === 'string' ? err : (err.message || 'Request failed.'));
    }
    return payload;
  }

  function readable(value) {
    if (value === undefined || value === null || String(value).trim() === '') return 'Not provided';
    return String(value);
  }

  function currentSection() {
    try {
      var value = new URLSearchParams(window.location.search).get('section');
      return SECTIONS.indexOf(value) !== -1 ? value : 'personal';
    } catch (e) { return 'personal'; }
  }

  function ensureActivityLoaded() {
    if (IS_STUDENT_PROFILE && state.section === 'activity' &&
        !state.activity.loading && (!state.activity.loaded || state.activity.error)) {
      loadActivity(true);
    }
  }

  function setSection(section, push) {
    if (SECTIONS.indexOf(section) === -1) return;
    state.section = section;
    if (push) {
      try {
        var url = new URL(window.location.href);
        url.searchParams.set('section', section);
        window.history.pushState({ accountSection: section }, '', url.pathname + url.search);
      } catch (e) {}
    }
    render();
    ensureActivityLoaded();
  }

  function initials(name) {
    return String(name || (CONFIG.role === 'teacher' ? 'T' : 'S'))
      .trim().split(/\s+/).filter(Boolean).slice(0, 2)
      .map(function (part) { return part.charAt(0); }).join('').toUpperCase() || 'S';
  }

  function fieldValue(key) {
    var fields = (state.data && state.data.fields) || [];
    var field = fields.filter(function (item) { return item.key === key; })[0];
    return field ? field.value : '';
  }

  function profileHeaderHtml() {
    var data = state.data || {};
    var student = CONFIG.role === 'student';
    var name = fieldValue('fullName') || (data.fields || []).filter(function (f) { return f.key === 'fullName'; })
      .map(function (f) { return f.value; })[0];
    var avatar = data.avatarUrl
      ? '<img src="' + esc(data.avatarUrl) + '" alt="" loading="lazy">'
      : esc(initials(name));
    var canChangePhoto = Boolean(data.canChangePhoto);
    var status = data.status ? String(data.status) : '';
    var statusLabel = status ? status.replace(/[_-]+/g, ' ').replace(/\b\w/g, function (letter) { return letter.toUpperCase(); }) : '';
    var statusMarkup = '';
    if (status) {
      statusMarkup = student && window.NGIS_STATUS && typeof window.NGIS_STATUS.render === 'function'
        ? window.NGIS_STATUS.render(status, { customLabel: statusLabel, extraClass: 'ac-profile-status' })
        : '<span class="ac-status">' + esc(statusLabel) + '</span>';
    }
    var avatarEl = '<div class="ac-avatar pf2-detail-ico" id="acAvatar" data-initials="' + esc(initials(name)) + '">' + avatar + '</div>';
    // The official photo can only be replaced when the server allows it.
    var photoMarkup = canChangePhoto
      ? '<button type="button" class="ac-text-btn ac-change-photo" data-action="change-photo">' +
          '<span data-ngis-icon="camera" aria-hidden="true"></span><span>Change Photo</span>' +
        '</button>' +
        '<input class="ac-file-input" id="acPhotoInput" type="file" accept="image/jpeg,image/png,image/webp" aria-label="Choose profile photo">'
      : '';

    if (student) {
      var classHost = '<span class="ac-class-host" id="pf2Grade" data-ngis-student-classes="self" data-ngis-student-classes-strict="true" data-main-variant="summary">' +
        esc(readable(fieldValue('mainClass'))) + '</span>';
      var campus = readable(fieldValue('campus'));
      var metaParts = [];
      if (campus && campus !== 'Not provided') metaParts.push('<span class="ac-meta-value">' + esc(campus) + '</span>');
      if (statusMarkup) metaParts.push(statusMarkup);
      return '<div class="ac-profile-header ac-profile-header--student">' +
        '<section class="ac-id-header">' +
          avatarEl +
          '<div class="ac-identity">' +
            '<h2 class="ac-name">' + esc(readable(name)) + '</h2>' +
            '<div class="ac-main-line">' + classHost + '</div>' +
            (metaParts.length ? '<div class="ac-meta-line">' + metaParts.join(' <span class="ac-meta-sep">·</span> ') + '</div>' : '') +
          '</div>' +
          (photoMarkup ? '<div class="ac-id-actions">' + photoMarkup + '</div>' : '') +
        '</section>' +
      '</div>';
    }

    var campus = fieldValue('campus');
    var subtitleParts = [fieldValue('department'), fieldValue('position')].filter(function (part) {
      var text = String(part == null ? '' : part).trim();
      return text && text !== 'Not provided';
    });
    return '<div class="ac-profile-header ac-profile-header--teacher">' +
      '<section class="ac-id-card">' +
        '<div class="ac-id-top">' +
          avatarEl +
          '<div class="ac-identity">' +
            '<div class="ac-name-row">' +
              '<h2 class="ac-name">' + esc(readable(name)) + '</h2>' +
              '<span class="ac-pill">Teacher</span>' +
              (status ? '<span class="ac-pill ac-pill--status">' +
                '<span class="ac-dot" aria-hidden="true"></span>' + esc(statusLabel) + '</span>' : '') +
            '</div>' +
            (subtitleParts.length ? '<p class="ac-sub">' + esc(subtitleParts.join(' · ')) + '</p>' : '') +
            (campus ? '<p class="ac-sub ac-sub--campus">NGIS · ' + esc(readable(campus)) + '</p>' : '') +
          '</div>' +
        '</div>' +
      '</section>' +
    '</div>';
  }

  /* ── Student Profile — Stitch ZIP 4 (desktop + mobile) ───────────────────
     Student-only renderer. Every state hook, API call and interaction below
     is the same one the legacy markup used; only the DOM/CSS is replaced. */
  function stpStatusLabel(status) {
    var text = status ? String(status).trim() : '';
    return text ? text.replace(/[_-]+/g, ' ').replace(/\b\w/g, function (l) { return l.toUpperCase(); }) : '';
  }

  function stpPillHtml(label) {
    if (!label) return '';
    return '<span class="stp-pill" data-status="' + esc(String(label).toLowerCase()) + '">' +
      '<span class="stp-pill-dot" aria-hidden="true"></span>' + esc(label) + '</span>';
  }

  function stpClassSummary(value) {
    var text = String(value == null ? '' : value).trim();
    if (!text) return 'Not provided';
    var parts = text.split(/\s+[—–-]\s+/);
    if (parts.length === 2 && /^grade\b/i.test(parts[1])) return parts[1] + ' · ' + parts[0];
    return text;
  }

  function stpIdentityCardHtml() {
    var data = state.data || {};
    var name = fieldValue('fullName');
    var avatar = data.avatarUrl
      ? '<img src="' + esc(data.avatarUrl) + '" alt="" loading="lazy">'
      : esc(initials(name));
    var statusLabel = stpStatusLabel(data.status || fieldValue('status'));
    var campus = String(fieldValue('campus') || '').trim();
    var campusText = campus && campus !== 'Not provided' ? campus : '';
    var photoMarkup = data.canChangePhoto
      ? '<button type="button" class="stp-btn stp-btn--secondary stp-change-photo" data-action="change-photo">' +
          '<span class="stp-btn-ico" data-ngis-icon="camera" aria-hidden="true"></span><span>Change Photo</span>' +
        '</button>' +
        '<input class="stp-file-input" id="acPhotoInput" type="file" accept="image/jpeg,image/png,image/webp" aria-label="Choose profile photo">'
      : '';
    return '<section class="stp-card stp-id-card" aria-label="Student profile summary">' +
      '<div class="stp-id-main">' +
        '<div class="stp-avatar" id="acAvatar" data-initials="' + esc(initials(name)) + '">' + avatar + '</div>' +
        '<div class="stp-id-text">' +
          '<h2 class="stp-name">' + esc(readable(name)) + '</h2>' +
          '<div class="stp-sub"><span class="stp-class-host" id="pf2Grade" data-ngis-student-classes="self" data-ngis-student-classes-strict="true" data-main-variant="summary">' +
            esc(stpClassSummary(fieldValue('mainClass'))) +
          '</span></div>' +
          '<div class="stp-meta">' +
            (campusText ? '<span class="stp-campus">' + esc(campusText) + '</span><span class="stp-sep" aria-hidden="true">·</span>' : '') +
            stpPillHtml(statusLabel) +
          '</div>' +
        '</div>' +
      '</div>' +
      (photoMarkup ? '<div class="stp-id-actions">' + photoMarkup + '</div>' : '') +
    '</section>';
  }

  function stpTabsHtml() {
    if (SECTIONS.length < 2) return '';
    var labels = {
      personal: { long: 'Personal Information', short: 'Personal Info' },
      activity: { long: 'Activity Logs', short: 'Activity Logs' }
    };
    return '<div class="stp-tabs-wrap"><div class="stp-tabs" role="tablist" data-ngis-sliding-tabs aria-label="Profile sections">' +
      SECTIONS.map(function (key) {
        var active = key === state.section;
        return '<button type="button" id="acTab-' + key + '" role="tab" data-section="' + key + '" aria-selected="' + active + '"' +
          ' aria-controls="acPanel" tabindex="' + (active ? '0' : '-1') + '" class="stp-tab' + (active ? ' active' : '') + '">' +
          '<span class="stp-tab-long">' + labels[key].long + '</span>' +
          '<span class="stp-tab-short">' + labels[key].short + '</span>' +
        '</button>';
      }).join('') +
    '</div></div>';
  }

  function stpRowHtml(row) {
    var missing = row.value === '' || row.value === undefined || row.value === null;
    var valueHtml = row.html
      ? row.html
      : '<span class="' + (missing ? 'is-missing' : '') + '">' + esc(readable(row.value)) + '</span>';
    return '<div class="stp-row' + (row.stack ? ' stp-row--stack' : '') + '">' +
      '<dt>' + esc(row.label) + '</dt>' +
      '<dd' + (row.email ? ' class="stp-email"' : '') + '>' + valueHtml + '</dd>' +
    '</div>';
  }

  function stpInfoCardHtml(title, icon, rows, opts) {
    opts = opts || {};
    return '<section class="stp-card stp-info-card' + (opts.wide ? ' stp-info-card--wide' : '') + '" aria-label="' + esc(opts.aria || title) + '">' +
      '<div class="stp-card-head">' +
        '<span class="stp-card-ico" data-ngis-icon="' + icon + '" aria-hidden="true"></span>' +
        '<h3 class="stp-card-title">' + esc(title) + '</h3>' +
      '</div>' +
      '<dl class="stp-dl' + (opts.cols ? ' stp-dl--' + opts.cols : '') + '">' +
        rows.map(stpRowHtml).join('') +
      '</dl>' +
    '</section>';
  }

  function stpOtherClassesHtml() {
    var others = (state.classes && Array.isArray(state.classes.additionalClasses)) ? state.classes.additionalClasses : [];
    var count = others.length || Number(fieldValue('otherClasses') || 0);
    if (!count) return '';
    var campus = String(fieldValue('campus') || '').trim();
    var campusLabel = campus && campus !== 'Not provided' ? campus + ' Campus' : '';
    var open = Boolean(state.otherClassesOpen);
    var rows = others.map(function (item) {
      var label = item.label || [item.department, item.className].filter(Boolean).join(' — ');
      return '<li class="stp-oc-row">' +
        '<span class="stp-oc-name">' + esc(label) + '</span>' +
        (campusLabel ? '<span class="stp-oc-campus">' + esc(campusLabel) + '</span>' : '') +
      '</li>';
    }).join('');
    if (!rows) rows = '<li class="stp-oc-row"><span class="stp-oc-name">Class details unavailable</span></li>';
    return '<section class="stp-card stp-oc" aria-label="Other enrolled classes">' +
      '<button type="button" class="stp-oc-toggle" id="stpOtherClassesBtn" data-action="toggle-other-classes"' +
        ' aria-expanded="' + (open ? 'true' : 'false') + '" aria-controls="stpOtherClassesList">' +
        '<span class="stp-oc-title">Other Classes</span>' +
        '<span class="stp-oc-meta">' +
          '<span class="stp-oc-count stp-oc-long">Other Classes · ' + esc(String(count)) + '</span>' +
          '<span class="stp-oc-count stp-oc-short">' + esc(String(count)) + '</span>' +
          '<span class="stp-oc-chevron' + (open ? ' is-open' : '') + '" data-ngis-icon="chevronDown" aria-hidden="true"></span>' +
        '</span>' +
      '</button>' +
      '<ul class="stp-oc-list" id="stpOtherClassesList"' + (open ? '' : ' hidden') + '>' + rows + '</ul>' +
    '</section>';
  }

  function stpPersonalPanelHtml() {
    var data = state.data || {};
    var values = data.values || {};
    var editable = canEditProfile();
    var statusLabel = stpStatusLabel(data.status || fieldValue('status'));
    var note = editable
      ? 'School-managed details are read-only.'
      : (data.readOnlyNotice || 'School-managed details are read-only.');
    return '<div class="stp-panel stp-panel--personal">' +
      '<div class="stp-panel-head">' +
        '<div class="stp-panel-heading">' +
          '<h2 class="stp-panel-title stp-panel-title--personal">Personal Information</h2>' +
          '<p class="stp-panel-note">' +
            '<span class="stp-note-ico" data-ngis-icon="lock" aria-hidden="true"></span>' +
            '<span class="stp-note-long">' + esc(note) + '</span>' +
            '<span class="stp-note-short">School details are read-only.</span>' +
          '</p>' +
        '</div>' +
        (editable
          ? '<button type="button" class="stp-btn stp-btn--secondary stp-edit-btn" data-action="edit-profile">' +
              '<span class="stp-btn-ico" data-ngis-icon="edit" aria-hidden="true"></span><span>Edit Information</span>' +
            '</button>'
          : '') +
      '</div>' +
      '<div class="stp-grid-2">' +
        stpInfoCardHtml('Personal Details', 'user', [
          { label: 'Date of Birth', value: values.dob || fieldValue('dateOfBirth') },
          { label: 'Gender', value: values.gender }
        ], { aria: 'Personal details' }) +
        stpInfoCardHtml('Contact Information', 'mail', [
          { label: 'School Email', value: fieldValue('email'), email: true },
          { label: 'Phone Number', value: values.phone },
          { label: 'Home Address', value: values.address }
        ], { aria: 'Contact information' }) +
      '</div>' +
      stpInfoCardHtml('Academic Information', 'departments', [
        { label: 'Main Class', value: fieldValue('mainClass'), stack: true },
        { label: 'Campus', value: fieldValue('campus') },
        { label: 'Enrollment Status', html: stpPillHtml(statusLabel) || '<span class="is-missing">Not provided</span>' }
      ], { wide: true, cols: 3, aria: 'Academic information' }) +
      stpOtherClassesHtml() +
    '</div>';
  }

  function stpActivityMarkup() {
    var activity = state.activity;
    var items = (activity.items || []).slice().sort(function (a, b) {
      return String(b.timestamp || '').localeCompare(String(a.timestamp || ''));
    });
    if (!items.length && activity.loading) {
      return '<div class="stp-card stp-activity-state" aria-label="Loading activity history">' +
        '<div class="stp-skel stp-skel-row"></div><div class="stp-skel stp-skel-row"></div><div class="stp-skel stp-skel-row"></div></div>';
    }
    if (!items.length && activity.error) {
      return '<div class="stp-card stp-activity-state" role="alert"><p>Activity history could not be loaded.</p>' +
        '<button type="button" class="stp-btn stp-btn--secondary" data-action="retry-activity">Try Again</button></div>';
    }
    if (!items.length) {
      return '<div class="stp-card stp-activity-state"><p>No activity yet.</p></div>';
    }

    var groups = [];
    items.forEach(function (item) {
      var date = String(item.date || String(item.timestamp || '').slice(0, 10));
      var group = groups.filter(function (candidate) { return candidate.date === date; })[0];
      if (!group) {
        group = { date: date, items: [] };
        groups.push(group);
      }
      group.items.push(item);
    });
    var html = '';
    if (activity.error) {
      html += '<div class="stp-activity-error" role="alert">Activity history could not be refreshed. ' +
        '<button type="button" class="stp-inline-action" data-action="retry-activity">Try Again</button></div>';
    }
    html += '<div class="stp-activity-groups">' + groups.map(function (group) {
      return '<section class="stp-activity-day"><h3 class="stp-activity-date">' + esc(activityDateLabel(group.date)) + '</h3>' +
        '<ol class="stp-activity-list">' + group.items.map(function (item) {
          var icon = ACTIVITY_ICONS.indexOf(item.icon) !== -1 ? item.icon : 'info';
          var timestamp = String(item.timestamp || '');
          var timeText = String(item.time || '');
          return '<li class="stp-activity-item">' +
            '<div class="stp-activity-main">' +
              '<span class="stp-activity-ico" aria-hidden="true" data-ngis-icon="' + icon + '"></span>' +
              '<div class="stp-activity-copy">' +
                '<span class="stp-activity-title">' + esc(item.title || 'Activity recorded') + '</span>' +
                '<span class="stp-activity-sub">' + esc(item.details || '') + '</span>' +
              '</div>' +
            '</div>' +
            (timeText ? '<time class="stp-activity-time" datetime="' + esc(timestamp) + '">' + esc(timeText) + '</time>' : '') +
          '</li>';
        }).join('') + '</ol></section>';
    }).join('') + '</div>';
    if (items.length < Number(activity.total || 0)) {
      html += '<div class="stp-activity-more"><button type="button" class="stp-btn stp-btn--secondary" data-action="load-more-activity"' +
        (activity.loading ? ' disabled aria-busy="true"' : '') + '>' +
        (activity.loading ? '<span class="stp-spinner" aria-hidden="true"></span><span>Loading…</span>' : 'Load Older Activity') +
      '</button></div>';
    }
    return html;
  }

  function stpActivityPanelHtml() {
    var activity = state.activity;
    return '<div class="stp-panel stp-panel--activity">' +
      '<div class="stp-panel-head stp-activity-head">' +
        '<h2 class="stp-panel-title stp-activity-title-h">' +
          '<span class="stp-act-long">Activity Logs</span><span class="stp-act-short">Recent Activity</span>' +
        '</h2>' +
        '<button type="button" class="stp-btn stp-btn--secondary stp-act-refresh" data-action="refresh-activity"' +
          (activity.loading ? ' disabled aria-busy="true"' : '') + '>' +
          (activity.loading ? '<span class="stp-spinner" aria-hidden="true"></span><span>Refreshing…</span>' :
            '<span class="stp-btn-ico" data-ngis-icon="refresh" aria-hidden="true"></span><span>Refresh</span>') +
        '</button>' +
      '</div>' + stpActivityMarkup() +
    '</div>';
  }

  function stpSkeletonHtml() {
    return '<div class="stp-card stp-id-card stp-skel-card">' +
      '<div class="stp-id-main">' +
        '<div class="stp-skel stp-skel-avatar"></div>' +
        '<div class="stp-skel-copy">' +
          '<div class="stp-skel stp-skel-line" style="width:180px;height:18px"></div>' +
          '<div class="stp-skel stp-skel-line" style="width:240px"></div>' +
          '<div class="stp-skel stp-skel-line" style="width:120px"></div>' +
        '</div>' +
      '</div>' +
      '<div class="stp-skel stp-skel-btn"></div>' +
    '</div>' +
    '<div class="stp-skel stp-skel-tabs"></div>' +
    '<div class="stp-skel-grid">' +
      '<div class="stp-card stp-skel-panel">' +
        '<div class="stp-skel stp-skel-line" style="width:140px;height:18px"></div>' +
        '<div class="stp-skel stp-skel-line"></div><div class="stp-skel stp-skel-line"></div>' +
      '</div>' +
      '<div class="stp-card stp-skel-panel">' +
        '<div class="stp-skel stp-skel-line" style="width:160px;height:18px"></div>' +
        '<div class="stp-skel stp-skel-line"></div><div class="stp-skel stp-skel-line"></div>' +
      '</div>' +
    '</div>';
  }

  function canEditProfile() {
    return Boolean(state.data && (state.data.editableFields || []).length);
  }

  function tabsHtml() {
    if (SECTIONS.length < 2) return '';
    var labels = IS_STUDENT_PROFILE
      ? { personal: 'Personal Information', activity: 'Activity Logs' }
      : { personal: 'Personal', security: 'Security', preferences: 'Preferences' };
    return '<div class="ac-tabs-wrap"><div class="ngis-segmented ac-tabs" role="tablist" data-ngis-sliding-tabs aria-label="' +
      (IS_STUDENT_PROFILE ? 'Profile sections' : 'Account settings sections') + '">' +
      SECTIONS.map(function (key) {
        var active = key === state.section;
        return '<button type="button" id="acTab-' + key + '" role="tab" data-section="' + key + '" aria-selected="' + active + '"' +
          ' aria-controls="acPanel" tabindex="' + (active ? '0' : '-1') + '" class="' + (active ? 'active' : '') + '">' + labels[key] + '</button>';
      }).join('') +
    '</div></div>';
  }

  function infoRowHtml(field) {
    var missing = field.value === '' || field.value === undefined || field.value === null;
    return '<div class="ac-info-row">' +
      '<span class="ac-info-label">' + esc(field.label) + '</span>' +
      '<span class="ac-info-value' + (missing ? ' is-missing' : '') + '">' + esc(readable(field.value)) + '</span>' +
    '</div>';
  }

  function infoGroupHtml(title, fields, icon) {
    return '<section class="ac-info-group"><div class="ngis-grouped-list ac-rows">' +
      '<div class="ac-info-group-head">' +
        (icon ? '<span class="ac-info-group-ico"><span data-ngis-icon="' + icon + '" aria-hidden="true"></span></span>' : '') +
        '<h3 class="ac-info-group-title">' + esc(title) + '</h3>' +
      '</div>' +
      fields.map(infoRowHtml).join('') +
    '</div></section>';
  }

  function personalPanelHtml() {
    var data = state.data || {};
    var values = data.values || {};
    var editable = canEditProfile();
    var rows;
    if (IS_STUDENT_PROFILE) {
      rows = '<div class="ac-info-grid">' +
        infoGroupHtml('Personal Details', [
          { label: 'Date of Birth', value: values.dob || fieldValue('dateOfBirth') },
          { label: 'Gender', value: values.gender }
        ], 'user') +
        infoGroupHtml('Contact Information', [
          { label: 'School Email', value: fieldValue('email') },
          { label: 'Phone Number', value: values.phone },
          { label: 'Home Address', value: values.address }
        ], 'mail') +
        infoGroupHtml('Academic Information', [
          { label: 'Main Class', value: fieldValue('mainClass') },
          { label: 'Campus', value: fieldValue('campus') },
          { label: 'Enrollment Status', value: fieldValue('status') }
        ], 'departments') +
      '</div>' +
      '<div class="ac-info-row ac-info-row--other-classes">' +
        '<span class="ac-info-label">Other Classes</span>' +
        '<span class="ac-info-value">' +
          '<span class="ac-class-host" data-ngis-student-classes="self" data-ngis-student-classes-strict="true" data-main-variant="summary"></span>' +
        '</span>' +
      '</div>';
    } else {
      rows = '<div class="ngis-grouped-list ac-rows">' + (data.fields || []).map(function (field) {
        if (field.component === 'studentClasses' || field.key === 'department') return '';
        return infoRowHtml(field);
      }).join('') + '</div>';
    }
    var note = editable
      ? 'School-managed details are read-only.'
      : (data.readOnlyNotice || 'Official profile information is managed by the school administration.');
    return '<div class="ac-panel-head">' +
        '<div><h2 class="ac-panel-title">Personal Information</h2>' +
        '<p class="ac-panel-note"><span data-ngis-icon="lock" aria-hidden="true"></span>' + esc(note) + '</p></div>' +
        (editable
          ? '<button type="button" class="ac-text-btn" data-action="edit-profile">' +
              '<span data-ngis-icon="edit" aria-hidden="true"></span><span>Edit Information</span>' +
            '</button>'
          : '') +
      '</div>' + rows;
  }

  function securityPanelHtml() {
    var data = state.data || {};
    var security = data.security || {};
    var rows = '';
    if (security.changePasswordAvailable) {
      rows += '<button type="button" class="ac-settings-row" data-action="change-password">' +
        '<span class="ac-row-icon"><span data-ngis-icon="key" aria-hidden="true"></span></span>' +
        '<span class="ac-row-body"><span class="ac-row-title">Change Password</span>' +
        '<span class="ac-row-sub">Update your account password</span></span>' +
        '<span class="ac-row-chevron"><span data-ngis-icon="chevronRight" aria-hidden="true"></span></span>' +
      '</button>';
    }
    // Two-factor authentication has no supported workflow or API endpoint yet;
    // do not expose a settings control even if a stale payload advertises it.
    if (!rows) rows = '<div class="ac-empty-security">No security options are available for this account.</div>';
    return '<div class="ac-panel-head"><div><h2 class="ac-panel-title">Security</h2></div></div>' +
      '<div class="ngis-grouped-list ac-rows">' + rows + '</div>';
  }

  var PREFERENCE_META = {
    assignments: { label: 'Assignment notifications', sub: 'New work and due-date reminders' },
    academicUpdates: { label: 'Academic updates', sub: 'Exams, grades and academic results' },
    announcements: { label: 'Announcements', sub: 'School notices and general updates' }
  };

  function preferencesPanelHtml() {
    var prefs = (state.data && state.data.preferences) || {};
    var rows = Object.keys(PREFERENCE_META).map(function (key) {
      var meta = PREFERENCE_META[key];
      var checked = prefs[key] !== false;
      return '<div class="ac-info-row">' +
        '<span class="ac-row-body"><span class="ac-row-title">' + esc(meta.label) + '</span>' +
        '<span class="ac-row-sub">' + esc(meta.sub) + '</span></span>' +
        '<button type="button" class="ac-switch" role="switch" aria-checked="' + checked + '"' +
        ' aria-label="' + esc(meta.label) + '" data-pref="' + key + '"></button>' +
      '</div>';
    }).join('');
    return '<div class="ac-panel-head"><div><h2 class="ac-panel-title">Preferences</h2>' +
      '<p class="ac-panel-note">Choose which notifications you receive.</p></div></div>' +
      '<div class="ngis-grouped-list ac-rows">' + rows + '</div>';
  }

  var ACTIVITY_ICONS = ['image', 'delete', 'edit', 'key', 'documents', 'download', 'help', 'info'];

  function activityDateLabel(value) {
    var day = String(value || '');
    if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return day || 'Recent activity';
    try {
      return new Intl.DateTimeFormat(undefined, { year: 'numeric', month: 'long', day: 'numeric' })
        .format(new Date(day + 'T12:00:00'));
    } catch (e) { return day; }
  }

  function activityMarkup() {
    var activity = state.activity;
    var items = (activity.items || []).slice().sort(function (a, b) {
      return String(b.timestamp || '').localeCompare(String(a.timestamp || ''));
    });
    if (!items.length && activity.loading) {
      return '<div class="ac-activity-skeleton" aria-label="Loading activity history">' +
        '<div class="ac-skel ac-skel-row"></div><div class="ac-skel ac-skel-row"></div><div class="ac-skel ac-skel-row"></div></div>';
    }
    if (!items.length && activity.error) {
      return '<div class="ac-activity-state" role="alert"><p>Activity history could not be loaded.</p>' +
        '<button type="button" class="ac-text-btn" data-action="retry-activity">Try Again</button></div>';
    }
    if (!items.length) {
      return '<div class="ac-activity-state"><p>No activity yet.</p></div>';
    }

    var groups = [];
    items.forEach(function (item) {
      var date = String(item.date || String(item.timestamp || '').slice(0, 10));
      var group = groups.filter(function (candidate) { return candidate.date === date; })[0];
      if (!group) {
        group = { date: date, items: [] };
        groups.push(group);
      }
      group.items.push(item);
    });
    var html = '';
    if (activity.error) {
      html += '<div class="ac-activity-error" role="alert">Activity history could not be refreshed. ' +
        '<button type="button" class="ac-inline-action" data-action="retry-activity">Try Again</button></div>';
    }
    html += '<div class="ac-activity-groups">' + groups.map(function (group) {
      return '<section class="ac-activity-day"><h3 class="ac-activity-date">' + esc(activityDateLabel(group.date)) + '</h3>' +
        '<ol class="ac-activity-list">' + group.items.map(function (item) {
          var icon = ACTIVITY_ICONS.indexOf(item.icon) !== -1 ? item.icon : 'info';
          var timestamp = String(item.timestamp || '');
          var timeText = String(item.time || '');
          return '<li class="ac-activity-item"><span class="ac-activity-icon" aria-hidden="true" data-ngis-icon="' + icon + '"></span>' +
            '<div class="ac-activity-copy"><div class="ac-activity-title">' + esc(item.title || 'Activity recorded') + '</div>' +
            '<div class="ac-activity-details">' + esc(item.details || '') + '</div></div>' +
            (timeText ? '<time class="ac-activity-time" datetime="' + esc(timestamp) + '">' + esc(timeText) + '</time>' : '') +
          '</li>';
        }).join('') + '</ol></section>';
    }).join('') + '</div>';
    if (items.length < Number(activity.total || 0)) {
      html += '<div class="ac-activity-more"><button type="button" class="ac-text-btn" data-action="load-more-activity"' +
        (activity.loading ? ' disabled aria-busy="true"' : '') + '>' +
        (activity.loading ? '<span class="ac-spinner" aria-hidden="true"></span><span>Loading…</span>' : 'Load Older Activity') +
      '</button></div>';
    }
    return html;
  }

  function activityPanelHtml() {
    var activity = state.activity;
    return '<div class="ac-panel-head ac-activity-head"><div><h2 class="ac-panel-title">Activity Logs</h2></div>' +
      '<button type="button" class="ac-text-btn" data-action="refresh-activity"' +
        (activity.loading ? ' disabled aria-busy="true"' : '') + '>' +
        (activity.loading ? '<span class="ac-spinner" aria-hidden="true"></span><span>Refreshing…</span>' :
          '<span data-ngis-icon="refresh" aria-hidden="true"></span><span>Refresh</span>') +
      '</button></div>' + activityMarkup();
  }

  function mergeActivityItems(existing, incoming) {
    var merged = existing.slice();
    incoming.forEach(function (item) {
      var key = item && item.id != null
        ? String(item.id)
        : [item && item.timestamp, item && item.action, item && item.title].join('|');
      var duplicate = merged.some(function (current) {
        var currentKey = current && current.id != null
          ? String(current.id)
          : [current && current.timestamp, current && current.action, current && current.title].join('|');
        return currentKey === key;
      });
      if (!duplicate) merged.push(item);
    });
    return merged;
  }

  async function loadActivity(reset) {
    if (!IS_STUDENT_PROFILE || state.activity.loading) return;
    var activity = state.activity;
    var offset = reset ? 0 : activity.items.length;
    var requestId = (activity.requestId || 0) + 1;
    activity.requestId = requestId;
    activity.loading = true;
    activity.error = '';
    if (state.section === 'activity') render();
    try {
      var result = await api('/api/student/profile/activity-logs?limit=' + activity.limit + '&offset=' + offset, {
        cache: 'no-store'
      });
      if (requestId !== activity.requestId) return;
      if (!result || !Array.isArray(result.logs)) throw new Error('The activity response was invalid.');
      activity.items = reset ? result.logs.slice() : mergeActivityItems(activity.items, result.logs);
      activity.total = Number.isFinite(Number(result.total)) ? Number(result.total) : activity.items.length;
      activity.loaded = true;
    } catch (err) {
      if (requestId === activity.requestId) activity.error = err.message || 'Activity history is temporarily unavailable.';
    } finally {
      if (requestId === activity.requestId) {
        activity.loading = false;
        if (state.section === 'activity') render();
      }
    }
  }

  function panelHtml(section, inSheet) {
    if (section === 'personal') return personalPanelHtml(inSheet);
    if (section === 'activity' && IS_STUDENT_PROFILE) return activityPanelHtml();
    if (section === 'security') return securityPanelHtml();
    return preferencesPanelHtml();
  }

  function mobileListHtml() {
    var editable = canEditProfile();
    var security = (state.data && state.data.security) || {};
    var rows = [
      { section: 'personal', icon: 'user', title: 'Personal Information',
        sub: editable ? 'View and edit your details' : 'School-managed details' }
    ];
    if (security.changePasswordAvailable) {
      rows.push({ section: 'security', icon: 'key', title: 'Security', sub: 'Change your account password' });
    }
    rows.push({ section: 'preferences', icon: 'bell', title: 'Notifications', sub: 'Notification preferences' });
    return '<div class="ac-mobile-list">' +
      '<div class="ngis-grouped-list ac-rows">' + rows.map(function (r) {
        return '<button type="button" class="ac-settings-row" data-mobile-section="' + r.section + '">' +
          '<span class="ac-row-icon"><span data-ngis-icon="' + r.icon + '" aria-hidden="true"></span></span>' +
          '<span class="ac-row-body"><span class="ac-row-title">' + esc(r.title) + '</span>' +
          '<span class="ac-row-sub">' + esc(r.sub) + '</span></span>' +
          '<span class="ac-row-chevron"><span data-ngis-icon="chevronRight" aria-hidden="true"></span></span>' +
        '</button>';
      }).join('') + '</div></div>';
  }

  function skeletonHtml() {
    return profileHeaderHtmlSkeleton() +
      '<div class="ac-tabs-wrap"><div class="ac-skel" style="max-width:660px;height:44px"></div></div>' +
      '<div class="ac-panel"><div class="ac-skel ac-skel-row"></div>' +
      '<div class="ac-skel ac-skel-row"></div><div class="ac-skel ac-skel-row"></div></div>';
  }

  function profileHeaderHtmlSkeleton() {
    return '<div class="ac-profile-header"><div class="ac-skel ac-skel-avatar"></div>' +
      '<div class="ac-identity"><div class="ac-skel ac-skel-name"></div>' +
      '<div class="ac-skel ac-skel-sub" style="margin-top:8px"></div></div></div>';
  }

  function renderError() {
    var root = document.getElementById('accountSettingsRoot');
    if (!root) return;
    if (IS_STUDENT_PROFILE) {
      root.innerHTML = '<div class="stp-card stp-error" data-account-error="true">' +
        '<p class="stp-error-title">Unable to load your profile</p>' +
        '<p class="stp-error-sub">' + esc(state.error || 'Please try again.') + '</p>' +
        '<button type="button" class="stp-btn stp-btn--secondary" data-action="retry">Retry</button></div>';
    } else {
      root.innerHTML = '<div class="sr-state-box" data-account-error="true">' +
        '<p class="sr-state-title">Unable to load your profile</p>' +
        '<p class="sr-state-sub">' + esc(state.error || 'Please try again.') + '</p>' +
        '<button type="button" class="ac-text-btn" data-action="retry">Retry</button></div>';
    }
    var retry = root.querySelector('[data-action="retry"]');
    if (retry) retry.addEventListener('click', function () {
      if (identityUnavailable && window.NGIS_NAVBAR && typeof window.NGIS_NAVBAR.syncRoute === 'function') {
        window.NGIS_NAVBAR.syncRoute();
      } else {
        load();
      }
    });
  }

  function render() {
    var root = document.getElementById('accountSettingsRoot');
    if (!root || !state.data) return;
    if (IS_STUDENT_PROFILE) {
      root.innerHTML = stpIdentityCardHtml() + stpTabsHtml() +
        '<div class="stp-panel-wrap" id="acPanel" role="tabpanel" aria-labelledby="acTab-' + esc(state.section) + '">' +
          (state.section === 'activity' ? stpActivityPanelHtml() : stpPersonalPanelHtml()) +
        '</div>';
    } else {
      root.innerHTML = profileHeaderHtml() +
        (isMobile() && !IS_STUDENT_PROFILE && SECTIONS.length > 1
          ? mobileListHtml()
          : tabsHtml() + '<div class="ac-panel" id="acPanel" role="tabpanel" aria-labelledby="acTab-' + esc(state.section) + '">' + panelHtml(state.section, false) + '</div>');
    }
    hydrate(root);
    bind(root);
    if (window.NGIS_MOTION && typeof window.NGIS_MOTION.initSlidingTabs === 'function') {
      var tabsEl = root.querySelector('[data-ngis-sliding-tabs]');
      if (tabsEl) window.NGIS_MOTION.initSlidingTabs(tabsEl);
    }
    // The photo input is re-created on every render, so its change listener
    // must be attached here; binding once at init never matched an element.
    var photoInput = root.querySelector('#acPhotoInput');
    if (photoInput) photoInput.addEventListener('change', handlePhotoChange);
    var avatarImg = root.querySelector('.stp-avatar img, .ac-avatar img');
    if (avatarImg) {
      avatarImg.addEventListener('error', function () {
        var holder = avatarImg.parentNode;
        avatarImg.remove();
        holder.textContent = holder.getAttribute('data-initials') || 'S';
      });
    }
    if (window.NGISStudentClasses) window.NGISStudentClasses.refresh();
    document.dispatchEvent(new CustomEvent('ngis:page-ready', { detail: { main: root } }));
  }

  function bind(scope) {
    Array.prototype.forEach.call(scope.querySelectorAll('[data-section]'), function (button) {
      button.addEventListener('click', function () { setSection(button.getAttribute('data-section'), true); });
      button.addEventListener('keydown', function (event) {
        if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].indexOf(event.key) === -1) return;
        var tabs = Array.prototype.slice.call(scope.querySelectorAll('[role="tab"][data-section]'));
        var current = tabs.indexOf(button);
        if (!tabs.length || current < 0) return;
        event.preventDefault();
        var next = event.key === 'Home' ? 0 : (event.key === 'End' ? tabs.length - 1 :
          (current + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length);
        var nextSection = tabs[next].getAttribute('data-section');
        setSection(nextSection, true);
        var activeTab = scope.querySelector('[data-section="' + nextSection + '"]');
        if (activeTab) activeTab.focus();
      });
    });
    Array.prototype.forEach.call(scope.querySelectorAll('[data-action="refresh-activity"]'), function (button) {
      button.addEventListener('click', function () { loadActivity(true); });
    });
    Array.prototype.forEach.call(scope.querySelectorAll('[data-action="retry-activity"]'), function (button) {
      button.addEventListener('click', function () { loadActivity(true); });
    });
    Array.prototype.forEach.call(scope.querySelectorAll('[data-action="load-more-activity"]'), function (button) {
      button.addEventListener('click', function () { loadActivity(false); });
    });
    Array.prototype.forEach.call(scope.querySelectorAll('[data-mobile-section]'), function (button) {
      button.addEventListener('click', function () {
        openMobileView(button.getAttribute('data-mobile-section'), button);
      });
    });
    var photoBtn = scope.querySelector('[data-action="change-photo"]');
    if (photoBtn) photoBtn.addEventListener('click', function () { openPhotoPicker(photoBtn); });
    var editBtn = scope.querySelector('[data-action="edit-profile"]');
    if (editBtn) editBtn.addEventListener('click', function () { openEditProfile(editBtn); });
    var otherClassesBtn = scope.querySelector('[data-action="toggle-other-classes"]');
    if (otherClassesBtn) otherClassesBtn.addEventListener('click', function () {
      state.otherClassesOpen = !state.otherClassesOpen;
      otherClassesBtn.setAttribute('aria-expanded', state.otherClassesOpen ? 'true' : 'false');
      var list = scope.querySelector('#stpOtherClassesList');
      if (list) {
        if (state.otherClassesOpen) list.removeAttribute('hidden');
        else list.setAttribute('hidden', '');
      }
      var chevron = otherClassesBtn.querySelector('.stp-oc-chevron');
      if (chevron) chevron.classList.toggle('is-open', state.otherClassesOpen);
    });
    Array.prototype.forEach.call(scope.querySelectorAll('[data-action="change-password"]'), function (row) {
      row.addEventListener('click', openChangePassword);
    });
    Array.prototype.forEach.call(scope.querySelectorAll('[data-pref]'), function (toggle) {
      toggle.addEventListener('click', function () { updatePreference(toggle); });
      toggle.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle.click(); }
      });
    });
  }

  function openView(opts) {
    var apiOpts = Object.assign({
      title: opts.title,
      backLabel: 'Back',
      className: isMobile() ? 'ngis-sheet-panel--account-full' : (opts.className || 'ngis-sheet-panel--account'),
      content: opts.content,
      footerHtml: opts.footerHtml || '',
      trigger: opts.trigger,
      onBack: opts.onBack,
      onBeforeClose: opts.onBeforeClose,
      onClose: opts.onClose
    }, isMobile() ? { fullScreen: true, swipeToDismiss: false } : {});
    var handle = isMobile() && window.NGIS_FULLVIEW
      ? window.NGIS_FULLVIEW.open(apiOpts)
      : window.NGIS_SHEET.open(apiOpts);
    if (handle && handle.panel) {
      hydrate(handle.panel);
      if (opts.onReady) opts.onReady(handle);
    }
    return handle;
  }

  var MOBILE_SECTION_TITLES = { personal: 'Personal Information', security: 'Security', preferences: 'Notifications' };

  function mobileViewFocusTarget(view) {
    if (!view || !view.handle || !view.handle.panel) return null;
    var selectors = {
      personal: '[data-action="edit-profile"]',
      security: '[data-action="change-password"]',
      preferences: '[data-pref]'
    };
    return view.handle.panel.querySelector(selectors[view.section]) || view.handle.panel.querySelector('.ngis-sheet-title');
  }

  function showMobileScreen(view, options) {
    if (!view || !view.handle || !view.handle.panel) return null;
    var panel = view.handle.panel;
    var body = view.handle.body || panel.querySelector('.ngis-sheet-body');
    var title = panel.querySelector('.ngis-sheet-title');
    var footer = panel.querySelector('.ngis-sheet-footer');
    if (!body || !title) return null;

    view.screen = options.screen || 'child';
    view.guard = options.onBeforeClose || null;
    title.textContent = options.title || '';
    body.innerHTML = options.content || '';
    if (options.footerHtml) {
      if (!footer) {
        footer = document.createElement('div');
        footer.className = 'ngis-sheet-footer';
        panel.appendChild(footer);
      }
      footer.innerHTML = options.footerHtml;
    } else if (footer) {
      footer.remove();
    }
    hydrate(panel);
    if (options.onReady) options.onReady(view.handle);
    try { title.focus({ preventScroll: true }); } catch (e) { title.focus(); }
    return view.handle;
  }

  function returnMobileScreen(view) {
    if (!view || !view.handle) return false;
    if (view.guard && view.guard() === false) return false;
    view.guard = null;
    showMobileScreen(view, {
      screen: 'section',
      title: MOBILE_SECTION_TITLES[view.section],
      content: panelHtml(view.section, true),
      onReady: function (handle) {
        bind(handle.panel);
        if (window.NGISStudentClasses) window.NGISStudentClasses.refresh();
      }
    });
    var target = mobileViewFocusTarget(view);
    if (target && typeof target.focus === 'function') {
      try { target.focus({ preventScroll: true }); } catch (e) { target.focus(); }
    }
    return true;
  }

  function openAccountScreen(options, screen) {
    var view = isMobile() && activeMobileAccountView;
    if (view && view.handle && view.handle.panel.isConnected) {
      return showMobileScreen(view, Object.assign({}, options, { screen: screen || 'child' }));
    }
    return openView(options);
  }

  function openMobileView(section, trigger) {
    if (SECTIONS.indexOf(section) === -1) return;
    state.section = section;
    var view = { section: section, screen: 'section', handle: null, guard: null, refreshPageOnClose: false };
    activeMobileAccountView = view;
    view.handle = openView({
      title: MOBILE_SECTION_TITLES[section],
      trigger: trigger,
      className: 'ngis-sheet-panel--account-full',
      content: panelHtml(section, true),
      onBack: function () {
        if (view.screen !== 'section') return returnMobileScreen(view);
        return view.handle ? view.handle.close() : false;
      },
      onBeforeClose: function () { return !view.guard || view.guard() !== false; },
      onClose: function () {
        if (activeMobileAccountView === view) activeMobileAccountView = null;
        if (view.refreshPageOnClose) {
          render();
          var opener = document.querySelector('[data-mobile-section="' + view.section + '"]');
          if (opener) {
            try { opener.focus({ preventScroll: true }); } catch (e) { opener.focus(); }
          }
        }
      },
      onReady: function (handle) {
        bind(handle.panel);
        if (window.NGISStudentClasses) window.NGISStudentClasses.refresh();
      }
    });
    if (!view.handle && activeMobileAccountView === view) activeMobileAccountView = null;
  }

  var FIELD_LABELS = {
    phone: 'Phone number', address: 'Address', dob: 'Date of birth', gender: 'Gender'
  };
  var FIELD_TYPES = { phone: 'tel', address: 'text', dob: 'date' };

  function editFormHtml() {
    var data = state.data || {};
    var fields = data.editableFields || [];
    var values = data.values || {};
    var body = '<p class="ac-form-note">Only your contact details can be changed here.</p><form class="ac-form-grid" id="acEditForm" novalidate>';
    fields.forEach(function (key) {
      var wide = key === 'address' ? ' ac-field--wide' : '';
      var control;
      if (key === 'gender') {
        control = '<select name="' + key + '" id="acEdit-' + key + '">' +
          ['', 'Male', 'Female', 'Other'].map(function (option) {
            var selected = String(values[key] || '').toLowerCase().charAt(0) === option.toLowerCase().charAt(0) && option !== '';
            return '<option value="' + esc(option) + '"' + (selected ? ' selected' : '') + '>' + (option || 'Not specified') + '</option>';
          }).join('') + '</select>';
      } else {
        control = '<input type="' + (FIELD_TYPES[key] || 'text') + '" name="' + key + '" id="acEdit-' + key +
          '" value="' + esc(values[key] || '') + '" autocomplete="off">';
      }
      body += '<div class="ac-field' + wide + '"><label for="acEdit-' + key + '">' + esc(FIELD_LABELS[key] || key) + '</label>' +
        control + '<span class="ac-field-error" data-error="' + key + '"></span></div>';
    });
    body += '</form>';
    return body;
  }

  function editFooterHtml() {
    return '<div class="ac-sheet-actions">' +
      '<button type="button" class="ac-text-btn" data-action="cancel">Cancel</button>' +
      '<button type="button" class="ac-text-btn ac-btn-primary" data-action="save" disabled>Save Changes</button>' +
    '</div>';
  }

  function openEditProfile(trigger) {
    var fields = (state.data && state.data.editableFields) || [];
    if (!fields.length) {
      toast('Your account details are managed by the school.', 'info');
      return;
    }
    var original = {};
    fields.forEach(function (key) { original[key] = String((state.data.values || {})[key] || ''); });
    var dirty = false;
    var saved = false;

    openAccountScreen({
      title: 'Edit Profile',
      trigger: trigger || document.querySelector('[data-action="edit-profile"]'),
      className: 'ngis-sheet-panel--account',
      content: editFormHtml(),
      footerHtml: editFooterHtml(),
      onBeforeClose: function () {
        if (!dirty) return true;
        var discard = window.confirm('Discard unsaved changes?');
        if (discard) dirty = false;
        return discard;
      },
      onClose: function () {
        if (!saved) return;
        render();
        var editButton = document.querySelector('[data-action="edit-profile"]');
        if (editButton) {
          try { editButton.focus({ preventScroll: true }); } catch (e) { editButton.focus(); }
        }
      },
      onReady: function (handle) {
        var form = handle.panel.querySelector('#acEditForm');
        var save = handle.panel.querySelector('[data-action="save"]');
        var cancel = handle.panel.querySelector('[data-action="cancel"]');
        var updateDirty = function () {
          dirty = fields.some(function (key) {
            var el = form && form.elements[key];
            return el && String(el.value || '') !== original[key];
          });
          if (save) save.disabled = !dirty;
        };
        if (cancel) cancel.addEventListener('click', function () {
          dirty = false;
          if (isMobile() && activeMobileAccountView && activeMobileAccountView.handle === handle) {
            returnMobileScreen(activeMobileAccountView);
          } else {
            handle.close();
          }
        });
        if (!form) return;
        form.addEventListener('input', updateDirty);
        form.addEventListener('change', updateDirty);
        if (save) save.addEventListener('click', async function () {
          if (!dirty || save.disabled) return;
          var payload = {};
          fields.forEach(function (key) {
            var el = form.elements[key];
            payload[key] = el ? String(el.value || '').trim() : '';
          });
          save.disabled = true;
          save.innerHTML = '<span class="ac-spinner" aria-hidden="true"></span><span>Saving…</span>';
          try {
            var result = await api('/api/account/profile', { method: 'POST', body: payload });
            if (result && result.data) state.data = result.data;
            dirty = false;
            saved = true;
            if (isMobile() && activeMobileAccountView && activeMobileAccountView.handle === handle) {
              activeMobileAccountView.refreshPageOnClose = true;
              returnMobileScreen(activeMobileAccountView);
            } else {
              handle.close({ returnFocus: false });
            }
            toast('Profile updated.', 'success');
          } catch (err) {
            save.disabled = false;
            save.textContent = 'Save Changes';
            toast(err.message || 'Unable to save changes.', 'error');
          }
        });
      }
    }, 'edit');
  }

  function passwordFormHtml() {
    var rows = [
      { key: 'currentPassword', label: 'Current Password', autocomplete: 'current-password' },
      { key: 'newPassword', label: 'New Password', autocomplete: 'new-password' },
      { key: 'confirmPassword', label: 'Confirm New Password', autocomplete: 'new-password' }
    ];
    return '<p class="ac-form-note">Use at least 8 characters for your new password.</p><form id="acPasswordForm" novalidate>' +
      rows.map(function (row) {
        return '<div class="ac-field"><label for="acPw-' + row.key + '">' + row.label + '</label>' +
          '<div class="ac-password-wrap"><input id="acPw-' + row.key + '" name="' + row.key + '" type="password"' +
          ' autocomplete="' + row.autocomplete + '" spellcheck="false">' +
          '<button type="button" class="ac-password-toggle" data-toggle="' + row.key + '" aria-label="Show ' + row.label + '">' +
          '<span data-ngis-icon="view" aria-hidden="true"></span></button></div>' +
          '<span class="ac-field-error" data-error="' + row.key + '"></span></div>';
      }).join('') + '</form>';
  }

  function openChangePassword() {
    if (state.data && state.data.security && !state.data.security.changePasswordAvailable) {
      toast('Password management is not available for this account.', 'info');
      return;
    }
    var dirty = false;
    openAccountScreen({
      title: 'Change Password',
      className: 'ngis-sheet-panel--account-password',
      content: passwordFormHtml(),
      footerHtml: '<div class="ac-sheet-actions">' +
        '<button type="button" class="ac-text-btn" data-action="cancel">Cancel</button>' +
        '<button type="button" class="ac-text-btn ac-btn-primary" data-action="submit">Update Password</button>' +
      '</div>',
      onBeforeClose: function () {
        if (!dirty) return true;
        var discard = window.confirm('Discard unsaved changes?');
        if (discard) dirty = false;
        return discard;
      },
      onReady: function (handle) {
        var form = handle.panel.querySelector('#acPasswordForm');
        var submit = handle.panel.querySelector('[data-action="submit"]');
        var cancel = handle.panel.querySelector('[data-action="cancel"]');
        if (!form) return;
        if (cancel) cancel.addEventListener('click', function () {
          dirty = false;
          if (isMobile() && activeMobileAccountView && activeMobileAccountView.handle === handle) {
            returnMobileScreen(activeMobileAccountView);
          } else {
            handle.close();
          }
        });
        Array.prototype.forEach.call(handle.panel.querySelectorAll('[data-toggle]'), function (btn) {
          btn.addEventListener('click', function () {
            var input = form.elements[btn.getAttribute('data-toggle')];
            var show = input.type === 'password';
            input.type = show ? 'text' : 'password';
            btn.setAttribute('aria-label', (show ? 'Hide ' : 'Show ') + input.previousElementSibling.textContent);
            btn.innerHTML = '<span data-ngis-icon="' + (show ? 'eyeOff' : 'view') + '" aria-hidden="true"></span>';
            hydrate(btn);
          });
        });
        Array.prototype.forEach.call(form.querySelectorAll('input'), function (input) {
          input.addEventListener('input', function () {
            dirty = Boolean(form.elements.currentPassword.value || form.elements.newPassword.value || form.elements.confirmPassword.value);
            var error = form.querySelector('[data-error="' + input.name + '"]');
            if (error) error.textContent = '';
          });
        });
        if (submit) submit.addEventListener('click', async function () {
          var current = form.elements.currentPassword.value;
          var next = form.elements.newPassword.value;
          var confirm = form.elements.confirmPassword.value;
          function fail(key, message) {
            var el = form.querySelector('[data-error="' + key + '"]');
            if (el) el.textContent = message;
          }
          fail('currentPassword', ''); fail('newPassword', ''); fail('confirmPassword', '');
          if (!current) { fail('currentPassword', 'Enter your current password.'); form.elements.currentPassword.focus(); return; }
          if (!next) { fail('newPassword', 'Enter a new password.'); form.elements.newPassword.focus(); return; }
          if (next.length < 8) { fail('newPassword', 'Use at least 8 characters.'); form.elements.newPassword.focus(); return; }
          if (next !== confirm) { fail('confirmPassword', 'Passwords do not match.'); form.elements.confirmPassword.focus(); return; }
          submit.disabled = true;
          submit.innerHTML = '<span class="ac-spinner" aria-hidden="true"></span><span>Updating…</span>';
          try {
            await api('/api/account/change-password', {
              method: 'POST', body: { currentPassword: current, newPassword: next }
            });
            dirty = false;
            form.reset();
            handle.close();
            toast('Password updated.', 'success');
          } catch (err) {
            submit.disabled = false;
            submit.textContent = 'Update Password';
            fail('currentPassword', err.message || 'Unable to update password.');
            form.elements.currentPassword.focus();
          }
        });
      }
    }, 'password');
  }

  async function updatePreference(toggle) {
    if (toggle.getAttribute('aria-busy') === 'true') return;
    var key = toggle.getAttribute('data-pref');
    var previous = toggle.getAttribute('aria-checked') === 'true';
    var next = !previous;
    toggle.setAttribute('aria-checked', String(next));
    toggle.setAttribute('aria-busy', 'true');
    try {
      var payload = {};
      payload[key] = next;
      await api('/api/account/preferences', { method: 'POST', body: payload });
      if (state.data) state.data.preferences[key] = next;
    } catch (err) {
      toggle.setAttribute('aria-checked', String(previous));
      toast(err.message || 'Preference was not saved.', 'error');
    } finally {
      toggle.removeAttribute('aria-busy');
    }
  }

  function openPhotoPicker(trigger) {
    var input = document.getElementById('acPhotoInput');
    photoPickerTrigger = trigger || document.querySelector('[data-action="change-photo"]');
    if (input) input.click();
  }

  function handlePhotoChange(event) {
    var file = event.target.files && event.target.files[0];
    if (!file) return;
    if (['image/jpeg', 'image/png', 'image/webp'].indexOf(file.type) === -1) {
      toast('Choose a JPG, PNG, or WebP image.', 'error');
      event.target.value = '';
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      toast('Image must be under 5MB.', 'error');
      event.target.value = '';
      return;
    }
    var previewUrl = URL.createObjectURL(file);
    var photoSaved = false;
    openView({
      title: 'Change Photo',
      className: 'ngis-sheet-panel--account-photo',
      trigger: photoPickerTrigger,
      content: '<img class="ac-photo-preview" src="' + esc(previewUrl) + '" alt="Selected photo preview">' +
        '<p class="ac-photo-help">Preview your new profile photo before saving.</p>',
      footerHtml: '<div class="ac-sheet-actions">' +
        '<button type="button" class="ac-text-btn" data-action="cancel">Cancel</button>' +
        '<button type="button" class="ac-text-btn ac-btn-primary" data-action="save">Save Photo</button>' +
      '</div>',
      onClose: function () {
        URL.revokeObjectURL(previewUrl);
        event.target.value = '';
        photoPickerTrigger = null;
        if (photoSaved) {
          render();
          var photoButton = document.querySelector('[data-action="change-photo"]');
          if (photoButton) {
            try { photoButton.focus({ preventScroll: true }); } catch (e) { photoButton.focus(); }
          }
        }
      },
      onReady: function (handle) {
        var cancel = handle.panel.querySelector('[data-action="cancel"]');
        var save = handle.panel.querySelector('[data-action="save"]');
        if (cancel) cancel.addEventListener('click', function () { handle.close(); });
        if (save) save.addEventListener('click', async function () {
          save.disabled = true;
          save.innerHTML = '<span class="ac-spinner" aria-hidden="true"></span><span>Saving…</span>';
          var body = new FormData();
          body.append('file', file);
          try {
            var result = await api('/api/account/avatar', { method: 'POST', body: body });
            photoSaved = true;
            syncAvatar(result.avatarUrl, false);
            handle.close({ returnFocus: false });
            toast('Profile photo updated.', 'success');
          } catch (err) {
            save.disabled = false;
            save.textContent = 'Save Photo';
            toast(err.message || 'Unable to update profile photo.', 'error');
          }
        });
      }
    });
  }

  function syncAvatar(url, deferRender) {
    if (!state.data) return;
    state.data.avatarUrl = url;
    try {
      var user = JSON.parse(localStorage.getItem('ngis_user') || '{}');
      user.avatar = url;
      localStorage.setItem('ngis_user', JSON.stringify(user));
      window.dispatchEvent(new CustomEvent('ngis:user-updated', { detail: user }));
      window.dispatchEvent(new CustomEvent('ngis:avatar-changed', { detail: { avatarUrl: url } }));
    } catch (e) {}
    var selector = '#ngisNavProfileChip img, .ngis-profile-avatar, .ngis-mobile-avatar-img, #ngisMobileProfileBtn img, .ngis-account-header-avatar, #htbProfile img, .htb-avatar-img';
    Array.prototype.forEach.call(document.querySelectorAll(selector), function (img) {
      if (url) img.src = url;
    });
    if (!deferRender) render();
  }

  function clearAccountForUnavailableIdentity(event) {
    var role = event && event.detail ? event.detail.role : '';
    if (role && role !== CONFIG.role) return;
    identityUnavailable = true;
    profileLoadRequestId += 1;
    state.data = null;
    state.loading = false;
    state.error = IDENTITY_UNAVAILABLE_MESSAGE;
    state.activity.requestId = (state.activity.requestId || 0) + 1;
    state.activity.items = [];
    state.activity.total = 0;
    state.activity.loading = false;
    state.activity.error = '';
    state.activity.loaded = false;
    var accountOverlay = document.querySelector('.ngis-sheet-panel--account, .ngis-sheet-panel--account-full, .ngis-sheet-panel--account-photo, .ngis-sheet-panel--account-password');
    if (accountOverlay && window.NGIS_SHEET && typeof window.NGIS_SHEET.close === 'function') {
      window.NGIS_SHEET.close({ force: true, returnFocus: false });
    }
    renderError();
  }

  function restoreAccountAfterIdentityVerified(event) {
    var role = event && event.detail ? event.detail.role : '';
    if (!identityUnavailable || (role && role !== CONFIG.role)) return;
    identityUnavailable = false;
    state.error = '';
    load(false);
  }

  async function loadStudentClasses() {
    if (!IS_STUDENT_PROFILE) return;
    try {
      var result = await api('/api/student-classes?ids=self', { cache: 'no-store' });
      state.classes = (result && result.data && result.data.self) ? result.data.self : null;
    } catch (err) {
      state.classes = null;
    }
  }

  async function load(keepSection) {
    if (identityUnavailable) {
      state.loading = false;
      state.error = IDENTITY_UNAVAILABLE_MESSAGE;
      renderError();
      return;
    }
    var requestId = ++profileLoadRequestId;
    state.loading = true;
    state.error = '';
    try {
      var result = await api('/api/account/me', { cache: 'no-store' });
      if (requestId !== profileLoadRequestId || identityUnavailable) return;
      state.data = result.data;
      if (IS_STUDENT_PROFILE) await loadStudentClasses();
      if (requestId !== profileLoadRequestId || identityUnavailable) return;
      state.section = keepSection ? state.section : currentSection();
      state.loading = false;
      render();
      ensureActivityLoaded();
    } catch (err) {
      if (requestId !== profileLoadRequestId || identityUnavailable) return;
      state.loading = false;
      state.error = err.message || 'Unable to load your profile.';
      renderError();
    }
  }

  function init() {
    var root = document.getElementById('accountSettingsRoot');
    if (!root) return;
    root.innerHTML = IS_STUDENT_PROFILE ? stpSkeletonHtml() : skeletonHtml();
    state.section = currentSection();
    window.addEventListener('ngis:session-expired', clearAccountForUnavailableIdentity);
    window.addEventListener('ngis:navbar-identity-unavailable', clearAccountForUnavailableIdentity);
    window.addEventListener('ngis:navbar-identity-ready', restoreAccountAfterIdentityVerified);
    load(false);
    window.addEventListener('popstate', function () {
      state.section = currentSection();
      if (state.data) {
        render();
        ensureActivityLoaded();
      }
    });
    if (MOBILE_QUERY && typeof MOBILE_QUERY.addEventListener === 'function') {
      MOBILE_QUERY.addEventListener('change', function () { if (state.data) render(); });
    }
  }

  window.NGIS_ACCOUNT_SETTINGS = { init: init, reload: load, state: state };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})(window, document);
