/* NGIS — Principal Operations ZIP-4 renderers
 * Incident Reports · Incident Report Detail · Student Service Requests ·
 * Service Request Detail · School Announcements · Announcement Detail ·
 * Publish Announcement
 *
 * Canonical shared renderer for the Principal portal. All views read live
 * API data; nothing is fabricated. Mounted by the page shells through
 * window.PEZip.mount(view, options).
 */
(function (window, document) {
  'use strict';

  var PEZip = window.PEZip || {};
  window.PEZip = PEZip;

  var state = {};
  var root = null;
  var currentView = null;
  var listeners = {};

  /* ── state defaults ────────────────────────────────────────────────
     Every filter/tab/page field must have a defined default before the
     first render. `undefined` values silently drop every row (tab filter
     compares against a null status) and break pagination arithmetic. */
  var DEFAULT_STATE = {
    incidents: null,
    incTab: 'all', incCat: 'all', incPri: 'all', incCam: 'all', incQ: '',
    incPage: 1, incPageSize: 5,
    srRequests: null,
    srTab: 'all', srCat: 'all', srCam: 'all', srPri: 'all', srQ: '',
    srPage: 1, srPageSize: 5,
    announcements: null,
    annCat: 'all', annAud: 'all', annQ: '',
    annPage: 1, annPageSize: 5,
    incident: null, srRequest: null, announcement: null,
    annTitle: '', annBody: ''
  };

  function initState() {
    Object.keys(DEFAULT_STATE).forEach(function (k) {
      if (state[k] === undefined || state[k] === null && k !== 'incidents' &&
          k !== 'srRequests' && k !== 'announcements' && k !== 'incident' &&
          k !== 'srRequest' && k !== 'announcement') {
        state[k] = DEFAULT_STATE[k];
      }
    });
    if (state.incidents == null) state.incidents = null;
    if (state.srRequests == null) state.srRequests = null;
    if (state.announcements == null) state.announcements = null;
    return state;
  }

  /* ── helpers ─────────────────────────────────────────────────────── */
  function esc(s) {
    if (s == null) return '';
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function authHeaders() {
    try {
      var t = localStorage.getItem('ngis_token');
      return t ? { Authorization: 'Bearer ' + t } : {};
    } catch (e) { return {}; }
  }

  function api(url, opts) {
    opts = opts || {};
    var headers = authHeaders();
    if (opts.body && typeof opts.body !== 'string') {
      headers['Content-Type'] = 'application/json';
      opts = Object.assign({}, opts, { body: JSON.stringify(opts.body) });
    }
    return fetch(url, Object.assign({}, opts, { headers: headers })).then(function (res) {
      if (!res.ok) {
        return res.json().catch(function () { return {}; }).then(function (j) {
          throw new Error(j.error || j.message || ('Request failed (' + res.status + ')'));
        });
      }
      return res.json();
    });
  }

  function toast(message, isError) {
    if (window.NGISUI && window.NGISUI.toast && typeof window.NGISUI.toast.show === 'function') {
      window.NGISUI.toast.show(message, !!isError);
      return;
    }
    if (window.NGIS && window.NGIS.toast) { window.NGIS.toast(message, !!isError); return; }
    try { console[isError ? 'error' : 'log']('[PEZip] ' + message); } catch (e) {}
  }

  function hydrate(el) {
    if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(el || document);
  }

  function peAvatarImg(name, size) {
    if (window.PEAvatar && typeof window.PEAvatar.img === 'function') {
      return window.PEAvatar.img(name || '', 'pe-avatar-img', size || 32, initialsOf(name));
    }
    return '<span class="pe-avatar-fallback" style="width:' + (size || 32) + 'px;height:' + (size || 32) + 'px">' + esc(initialsOf(name)) + '</span>';
  }

  function icon(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') return window.NGIS.icon(name, size || 16);
    return '<span data-ngis-icon="' + esc(name) + '"></span>';
  }

  function el(tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }

  function pad2(n) { return n < 10 ? '0' + n : String(n); }

  function todayIso() {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }

  function toIso(raw) {
    var s = String(raw || '').trim();
    if (!s) return '';
    var iso = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    if (iso) return iso[1] + '-' + iso[2] + '-' + iso[3];
    var ts = Date.parse(s);
    if (isNaN(ts)) return '';
    var d = new Date(ts);
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }

  function fmtDate(raw, withYear) {
    var iso = toIso(raw);
    if (!iso) return String(raw || '');
    var parts = iso.split('-');
    var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    var out = months[parseInt(parts[1], 10) - 1] + ' ' + parseInt(parts[2], 10);
    if (withYear !== false) out += ', ' + parts[0];
    return out;
  }

  function fmtDateTime(raw) {
    var iso = toIso(raw);
    if (!iso) return String(raw || '');
    var ts = Date.parse(iso + 'T00:00:00');
    if (isNaN(ts)) return fmtDate(iso);
    var d = new Date(ts);
    return fmtDate(iso) + ' at ' + d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: true });
  }

  function fmtTime(raw) {
    if (!raw) return '';
    var s = String(raw);
    var m = /^(\d{1,2}):(\d{2})/.exec(s);
    if (!m) return s;
    var h = parseInt(m[1], 10);
    var ampm = h >= 12 ? 'PM' : 'AM';
    var h12 = h % 12; if (!h12) h12 = 12;
    return h12 + ':' + m[2] + ' ' + ampm;
  }

  function initialsOf(name) {
    var p = String(name || '').replace(/^(Dr\.|Mr\.|Ms\.|Mrs\.)\s+/i, '').split(/\s+/).filter(Boolean);
    if (!p.length) return 'NG';
    return p.slice(0, 2).map(function (w) { return w.charAt(0).toUpperCase(); }).join('');
  }

  function titleCase(s) {
    return String(s || '').replace(/[_-]+/g, ' ').replace(/\b\w/g, function (c) { return c.toUpperCase(); });
  }

  function on(name, fn) { (listeners[name] = listeners[name] || []).push(fn); }
  function emit(name, payload) {
    (listeners[name] || []).forEach(function (fn) {
      try { fn(payload); } catch (e) { console.error(e); }
    });
  }

  /* ── shared page-head ───────────────────────────────────────────── */
  function pageHead(opts) {
    var head = el('div', 'pe-page-head');
    var title = el('div', 'pe-page-title');
    var h1 = el('h1', 'pe-h1', esc(opts.title));
    title.appendChild(h1);
    if (opts.chip) {
      var chip = el('span', 'pe-op-badge pe-op-badge--muted');
      chip.innerHTML = icon(opts.chip.icon || 'lock', 14) + '<span>' + esc(opts.chip.text) + '</span>';
      title.querySelector('.pe-h1').insertAdjacentElement('afterend', chip);
      title.querySelector('.pe-h1').after(chip);
    }
    if (opts.subtitle) {
      var sub = el('p', 'pe-page-sub', esc(opts.subtitle));
      title.appendChild(sub);
    }
    head.appendChild(title);
    if (opts.actions && opts.actions.length) {
      var acts = el('div', 'pe-page-actions');
      opts.actions.forEach(function (a) {
        var b = el('button', 'pe-btn' + (a.variant ? ' pe-btn--' + a.variant : ''));
        b.type = 'button';
        b.innerHTML = (a.icon ? icon(a.icon, 18) : '') + '<span>' + esc(a.label) + '</span>';
        if (a.id) b.id = a.id;
        /* `attr` names the exact data attribute to emit (e.g. 'data-pe-sr-export')
           so page-head buttons wire into the same delegated handlers as the
           inline toolbar buttons. Falls back to the generic data-pe-action. */
        if (a.attr && a.action) b.setAttribute(a.attr, a.action);
        else if (a.action) b.setAttribute('data-pe-action', a.action);
        if (a.title) b.title = a.title;
        acts.appendChild(b);
      });
      head.appendChild(acts);
    }
    return head;
  }

  /* ── shared pager ───────────────────────────────────────────────── */
  function pagerHtml(opts) {
    var total = opts.total, page = opts.page, pageSize = opts.pageSize;
    var totalPages = Math.max(1, Math.ceil(total / pageSize));
    var start = (page - 1) * pageSize;
    var range = total
      ? 'Showing ' + (start + 1) + '–' + Math.min(start + pageSize, total) + ' of ' + total
      : 'Showing 0 of 0';
    var btns = '';
    for (var p = 1; p <= totalPages; p++) {
      btns += '<button type="button" class="pe-op-pg' + (p === page ? ' is-active' : '') +
        '" data-pe-page="' + p + '" aria-label="Page ' + p + '">' + p + '</button>';
    }
    return '<div class="pe-op-pager" data-ngis-pag-skip>' +
      '<div class="pe-op-pager-left">' +
        '<span>Rows per page:</span>' +
        '<select data-pe-rows class="pe-op-pager-left select" aria-label="Rows per page">' +
          '<option value="5"' + (pageSize === 5 ? ' selected' : '') + '>5</option>' +
          '<option value="10"' + (pageSize === 10 ? ' selected' : '') + '>10</option>' +
          '<option value="20"' + (pageSize === 20 ? ' selected' : '') + '>20</option>' +
        '</select>' +
        '<span class="pe-op-pager-range">' + range + '</span>' +
      '</div>' +
      '<div class="pe-op-pager-ctrls">' +
        '<button type="button" class="pe-op-pg" data-pe-page="' + Math.max(1, page - 1) + '"' +
          (page === 1 ? ' disabled' : '') + ' aria-label="Previous page">‹</button>' +
        btns +
        '<button type="button" class="pe-op-pg" data-pe-page="' + Math.min(totalPages, page + 1) + '"' +
          (page === totalPages ? ' disabled' : '') + ' aria-label="Next page">›</button>' +
      '</div></div>';
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 1 — Incident Reports (list)
     ═══════════════════════════════════════════════════════════════════ */
  var INC_TABS = [
    { key: 'all', label: 'All', status: null },
    { key: 'submitted', label: 'Submitted', status: 'submitted' },
    { key: 'under_review', label: 'Under Review', status: 'under_review' },
    { key: 'acknowledged', label: 'Acknowledged', status: 'acknowledged' },
    { key: 'resolved', label: 'Resolved', status: 'resolved' }
  ];

  function incStatusLabel(st) {
    return { submitted: 'Submitted', acknowledged: 'Acknowledged', under_review: 'Under Review', resolved: 'Resolved' }[st] || titleCase(st);
  }

  function incProgressIndex(st) {
    return { submitted: 0, acknowledged: 1, under_review: 1, resolved: 2 }[st] ?? 0;
  }

  function incFilter() {
    var q = String(state.incQ || '').trim().toLowerCase();
    var cat = state.incCat || 'all';
    var pri = state.incPri || 'all';
    var cam = state.incCam || 'all';
    return (state.incidents || []).filter(function (r) {
      if (state.incTab !== 'all') {
        var tab = INC_TABS.filter(function (t) { return t.key === state.incTab; })[0];
        if (tab && tab.status && r.status !== tab.status) return false;
      }
      if (cat !== 'all' && String(r.category_label || r.category || '') !== cat) return false;
      if (pri !== 'all' && String(r.priority_label || r.priority || '').toLowerCase() !== pri) return false;
      if (cam !== 'all' && String(r.campus || '') !== cam) return false;
      if (q) {
        var hay = [r.title, r.reference_code, r.teacher_name, r.involved_subject, r.department, r.campus, r.category_label]
          .map(function (v) { return String(v || '').toLowerCase(); }).join(' ');
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  function incRow(r) {
    var pri = String(r.priority || 'normal').toLowerCase();
    var step = incProgressIndex(r.status);
    var steps = '';
    for (var i = 0; i < 3; i++) {
      var cls = i < step ? 'pe-op-prog-step--done' : (i === step ? 'pe-op-prog-step--now' : 'pe-op-prog-step--todo');
      steps += '<span class="pe-op-prog-step ' + cls + '"></span>';
    }
    return '<tr>' +
      '<td><span class="pe-op-title">' + esc(r.title || 'Untitled report') + '</span>' +
        '<span class="pe-op-code pe-op-sub">' + esc(r.reference_code || r.id) + '</span>' +
        '<span class="pe-op-sub">' + esc(r.category_label || titleCase(r.category)) + '</span></td>' +
      '<td><span class="pe-op-title">' + esc(r.involved_subject || '—') + '</span></td>' +
      '<td><div class="pe-avatar-cell">' + peAvatarImg(r.teacher_name, 32) + '<div><span class="pe-op-title" style="display:block">' + esc(r.teacher_name || '—') + '</span>' +
        '<span class="pe-op-sub">' + esc(r.department ? r.department + (r.campus ? ' · ' + r.campus : '') : (r.campus || '')) + '</span></div></div></td>' +
      '<td><span class="pe-op-prio pe-op-prio--' + esc(pri) + '">' + esc(r.priority_label || titleCase(pri)) + '</span></td>' +
      '<td><span class="pe-op-badge pe-op-badge--' + incTone(r.status) + '">' + esc(incStatusLabel(r.status)) + '</span>' +
        '<span class="pe-op-prog" style="margin-top:6px"><span class="pe-op-prog-track">' + steps + '</span></span>' +
        '<span class="pe-op-sub">' + esc(fmtDate(r.submitted_at || r.incident_at)) + '</span></td>' +
      '<td class="pe-op-th-right"><span class="pe-op-actions">' +
        '<button type="button" class="pe-op-act" data-pe-inc-view="' + esc(r.id) + '" title="View report" aria-label="View report">' + icon('view', 16) + '</button>' +
        '<button type="button" class="pe-op-act" data-pe-inc-menu="' + esc(r.id) + '" title="More actions" aria-label="More actions for ' + esc(r.title || 'report') + '">' + icon('more', 16) + '</button>' +
      '</span></td></tr>';
  }

  function incTone(st) {
    return { submitted: 'warn', acknowledged: 'ok', under_review: 'ok', resolved: 'ok' }[st] || 'muted';
  }

  function incCard(r) {
    var pri = String(r.priority || 'normal').toLowerCase();
    return '<article class="pe-ex-rec">' +
      '<div class="pe-ex-rec-top"><div class="min-w-0">' +
        '<div class="pe-op-title">' + esc(r.title || 'Untitled report') + '</div>' +
        '<span class="pe-op-code pe-op-sub">' + esc(r.reference_code || r.id) + '</span>' +
      '</div><span class="pe-op-badge pe-op-badge--' + incTone(r.status) + '">' + esc(incStatusLabel(r.status)) + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Category</span><span>' + esc(r.category_label || titleCase(r.category)) + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Class</span><span>' + esc(r.involved_subject || '—') + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Submitted by</span><span>' + esc(r.teacher_name || '—') + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Priority</span><span class="pe-op-prio pe-op-prio--' + esc(pri) + '">' + esc(r.priority_label || titleCase(pri)) + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Submitted</span><span class="pe-ex-tabular">' + esc(fmtDate(r.submitted_at || r.incident_at)) + '</span></div>' +
      '<div class="pe-ex-rec-foot">' +
        '<button type="button" class="pe-xs-btn" data-pe-inc-view="' + esc(r.id) + '">View details</button>' +
        '<button type="button" class="pe-xs-btn pe-xs-btn--primary" data-pe-inc-ack="' + esc(r.id) + '"' + (r.status !== 'submitted' ? ' disabled' : '') + '>Acknowledge</button>' +
      '</div></article>';
  }

  function renderIncidentReports() {
    initState();
    var all = state.incidents || [];
    var counts = {
      all: all.length,
      submitted: all.filter(function (r) { return r.status === 'submitted'; }).length,
      under_review: all.filter(function (r) { return r.status === 'under_review'; }).length,
      acknowledged: all.filter(function (r) { return r.status === 'acknowledged'; }).length,
      resolved: all.filter(function (r) { return r.status === 'resolved'; }).length
    };
    var urgent = all.filter(function (r) {
      var p = String(r.priority || '').toLowerCase();
      return p === 'urgent' || p === 'high';
    }).length;

    var cats = {};
    var campuses = {};
    all.forEach(function (r) {
      var c = r.category_label || titleCase(r.category);
      if (c) cats[c] = 1;
      if (r.campus) campuses[r.campus] = 1;
    });
    var catKeys = Object.keys(cats).sort();
    var campusKeys = Object.keys(campuses).sort();

    var items = incFilter();
    var pageItems = items;

    var tabsHtml = INC_TABS.map(function (t) {
      var numCls = t.key === 'submitted' ? ' pe-op-tabnum--warn' : (t.key === 'resolved' ? ' pe-op-tabnum--ok' : '');
      return '<button type="button" class="pe-op-tab' + (state.incTab === t.key ? ' is-active' : '') +
        '" data-pe-inc-tab="' + t.key + '" role="tab" aria-selected="' + (state.incTab === t.key) + '">' +
        esc(t.label) + '<span class="pe-op-tabnum' + numCls + '">' + counts[t.key] + '</span></button>';
    }).join('');

    var catOpts = '<option value="all">All categories</option>' +
      catKeys.map(function (c) {
        return '<option value="' + esc(c) + '"' + (state.incCat === c ? ' selected' : '') + '>' + esc(c) + '</option>';
      }).join('');
    var priOpts = ['urgent', 'high', 'normal', 'low'].map(function (p) {
      return '<option value="' + p + '"' + (state.incPri === p ? ' selected' : '') + '>' + titleCase(p) + '</option>';
    }).join('');
    var camOpts = '<option value="all">All campuses</option>' +
      campusKeys.map(function (c) {
        return '<option value="' + esc(c) + '"' + (state.incCam === c ? ' selected' : '') + '>' + esc(c) + '</option>';
      }).join('');

    var routed = all.length ? (all[0].assigned_principal_name || 'Dr. Ly Bunheng') : 'Dr. Ly Bunheng';
    var campusNote = all.length && all[0].campus ? ' (' + all[0].campus + ')' : '';

    root.innerHTML =
      pageHead({
        title: 'Incident Reports',
        chip: { icon: 'lock', text: 'Routed to ' + routed + campusNote },
        actions: [
          { label: 'Refresh Feed', icon: 'refresh', variant: 'secondary', attr: 'data-pe-inc-refresh', action: 'inc-refresh' },
          { label: 'Acknowledge Submitted', icon: 'checkCircle', attr: 'data-pe-inc-ack-all', action: 'inc-ack-all' }
        ]
      }).outerHTML +
      '<div class="pe-stack">' +
        '<section class="pe-op-kpis" aria-label="Incident report summary">' +
          '<button type="button" class="pe-op-kpi-focal" data-pe-inc-tab="submitted">' +
            '<div class="pe-op-kpi-top"><div>' +
              '<span class="pe-op-badge pe-op-badge--warn">' + icon('warning', 14) + '<span>Awaiting Review</span></span>' +
              '<p class="pe-op-kpi-note">Newly submitted faculty incident reports</p>' +
            '</div><span class="pe-ex-kpi-ic" style="background:var(--pe-warning-container);color:var(--pe-on-warning-container)">' + icon('pending', 20) + '</span></div>' +
            '<div class="pe-op-kpi-foot"><div class="pe-op-kpi-baseline">' +
              '<span class="pe-op-kpi-num">' + counts.submitted + '</span><span class="pe-op-kpi-note">awaiting review</span></div>' +
              '<span class="pe-op-kpi-link">Open queue' + icon('arrowRight', 16) + '</span></div>' +
          '</button>' +
          '<div class="pe-op-cluster">' +
            '<div class="pe-op-cluster-pair">' +
              '<button type="button" class="pe-op-kpi-mini" data-pe-inc-tab="under_review">' +
                '<div class="pe-op-kpi-mini-top"><span>Under Review</span>' +
                  '<span class="pe-ex-kpi-ic-sm">' + icon('document', 16) + '</span></div>' +
                '<div><div class="pe-op-kpi-baseline"><span class="pe-op-kpi-mini-num">' + counts.under_review + '</span>' +
                  '<span class="pe-op-kpi-mini-note">Active follow-up</span></div>' +
                  '<div class="pe-bar"><span class="pe-bar-fill" style="width:' +
                    (all.length ? Math.round(counts.under_review / all.length * 100) : 0) + '%"></span></div></div>' +
              '</button>' +
              '<button type="button" class="pe-op-kpi-mini" data-pe-inc-tab="all">' +
                '<div class="pe-op-kpi-mini-top"><span>All Reports</span>' +
                  '<span class="pe-ex-kpi-ic-sm">' + icon('shield', 16) + '</span></div>' +
                '<div class="pe-op-kpi-baseline"><span class="pe-op-kpi-mini-num pe-op-kpi-mini-num--ink">' + counts.all + '</span>' +
                  '<span class="pe-op-kpi-mini-note">Faculty submissions</span></div>' +
              '</button>' +
            '</div>' +
            '<button type="button" class="pe-op-strip" data-pe-inc-priority="urgent|high">' +
              '<span class="pe-op-strip-left">' + icon('warning', 18) + '<span>Urgent &amp; High Priority Cases</span></span>' +
              '<span class="pe-op-strip-right"><span class="pe-op-strip-num">' + urgent + '</span>' +
              '<span class="pe-op-badge pe-op-badge--danger">Priority attention</span></span></button>' +
          '</div>' +
        '</section>' +
        '<section class="pe-panel pe-op-panel">' +
          '<div class="pe-op-tabs" role="tablist" aria-label="Filter by status">' + tabsHtml + '</div>' +
          '<div class="pe-op-toolbar">' +
            '<div class="pe-op-search">' + icon('search', 18) +
              '<input type="search" data-pe-inc-q autocomplete="off" placeholder="Search title, teacher, class, or ID..." aria-label="Search incident reports" value="' + esc(state.incQ || '') + '">' +
            '</div>' +
            '<div class="pe-op-filters">' +
              '<select data-pe-inc-cat aria-label="Filter by category">' + catOpts + '</select>' +
              '<select data-pe-inc-pri aria-label="Filter by priority">' + priOpts + '</select>' +
              '<select data-pe-inc-cam aria-label="Filter by campus">' + camOpts + '</select>' +
              '<button type="button" class="pe-op-reset" data-pe-inc-reset>' + icon('refresh', 16) + '<span>Reset</span></button>' +
            '</div>' +
          '</div>' +
          '<div class="pe-tbl-wrap"><table class="pe-op-table">' +
            '<thead><tr><th scope="col">Incident Report</th><th scope="col">Student / Class</th>' +
            '<th scope="col">Submitted By</th><th scope="col">Priority</th>' +
            '<th scope="col">Status &amp; Progress</th><th scope="col" class="pe-op-th-right">Actions</th></tr></thead>' +
            '<tbody>' + (pageItems.length ? pageItems.map(incRow).join('') :
              '<tr><td colspan="6"><div class="pe-op-empty"><strong>No reports match your filters</strong>Clear the search or select a different status tab.</div></td></tr>') +
            '</tbody></table></div>' +
          '<div class="pe-rec-list pe-op-rec-list" id="peIncCards">' +
            (pageItems.length ? pageItems.map(incCard).join('') : '') +
          '</div>' +
        '</section>' +
      '</div>';
    hydrate(root);
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 2 — Incident Report Detail
     ═══════════════════════════════════════════════════════════════════ */
  function renderIncidentDetail() {
    var r = state.incident;
    if (!r) {
      root.innerHTML = pageHead({ title: 'Incident Report' }).outerHTML +
        '<div class="pe-panel"><div class="pe-op-empty"><strong>Report not found</strong>The incident report could not be loaded.</div></div>';
      hydrate(root);
      return;
    }
    var step = incProgressIndex(r.status);
    var steps = [
      { t: 'Submitted', s: fmtDate(r.submitted_at || r.incident_at) },
      { t: 'Under Review', s: r.under_review_at ? fmtDate(r.under_review_at) : (r.status === 'submitted' ? 'Pending review' : 'Open') },
      { t: 'Resolved', s: r.resolved_at ? fmtDate(r.resolved_at) : 'Open' }
    ].map(function (s, i) {
      var cls = i < step ? ' is-done' : (i === step ? ' is-now' : '');
      return '<div class="pe-op-step' + cls + '"><span class="pe-op-step-num">' + (i + 1) + '</span>' +
        '<div class="min-w-0"><div class="pe-op-step-title">' + esc(s.t) + '</div>' +
        '<div class="pe-op-step-sub">' + esc(s.s) + '</div></div></div>';
    }).join('');

    var pri = String(r.priority || 'normal').toLowerCase();
    var events = (r.events || []).map(function (e) {
      return '<li><span class="pe-op-timeline-ico">' + icon('activity', 16) + '</span>' +
        '<div class="min-w-0"><div class="pe-op-timeline-title">' + esc(e.actor_name || 'System') + '</div>' +
        '<div class="pe-op-timeline-sub">' + esc(e.message || titleCase(e.event_type)) + '</div>' +
        '<div class="pe-op-timeline-time">' + esc(fmtDateTime(e.created_at)) + '</div></div></li>';
    }).join('');

    var others = (state.incidents || []).filter(function (x) { return x.id !== r.id; }).slice(0, 3).map(function (x) {
      return '<li><button type="button" class="pe-op-mini-item" data-pe-inc-view="' + esc(x.id) + '">' +
        '<span class="min-w-0"><span class="pe-op-mini-code">' + esc(x.reference_code || x.id) + '</span>' +
        '<span class="pe-op-mini-title">' + esc(x.title || 'Untitled') + '</span>' +
        '<span class="pe-op-mini-sub">' + esc(x.teacher_name || '—') + (x.campus ? ' · ' + esc(x.campus) : '') + '</span></span>' +
        '<span class="pe-op-badge pe-op-badge--' + incTone(x.status) + '">' + esc(incStatusLabel(x.status)) + '</span></button></li>';
    }).join('');

    var atts = (r.attachments || []);
    var attHtml = atts.length
      ? '<ul class="pe-op-mini-list">' + atts.map(function (a) {
          return '<li><div class="pe-op-mini-item"><span class="min-w-0">' +
            '<span class="pe-op-mini-title">' + esc(a.name || a.filename || 'Attachment') + '</span>' +
            '<span class="pe-op-mini-sub">' + esc(a.content_type || 'file') + '</span></span>' +
            (a.preview_url ? '<a class="pe-xs-btn" href="' + esc(a.preview_url) + '" target="_blank" rel="noopener">Open</a>' : '') +
            '</div></li>';
        }).join('') + '</ul>'
      : '<div class="pe-op-desc"><p class="pe-op-desc-label">Supporting Documents</p>No supporting files attached to this incident report.</div>';

    root.innerHTML =
      '<div class="pe-page-head">' +
        '<div class="pe-page-title">' +
          '<button type="button" class="pe-op-reset" data-pe-inc-back style="margin-bottom:10px">' + icon('back', 16) + '<span>Back to Incident Reports</span></button>' +
          '<div class="pe-op-badges" style="margin-bottom:10px">' +
            '<span class="pe-op-badge pe-op-badge--code">' + esc(r.reference_code || r.id) + '</span>' +
            '<span class="pe-op-badge pe-op-badge--warn">' + esc(r.priority_label || titleCase(pri)) + ' Priority</span>' +
            '<span class="pe-op-badge pe-op-badge--' + incTone(r.status) + '">' + esc(incStatusLabel(r.status)) + '</span>' +
            '<span class="pe-op-badge pe-op-badge--muted">' + icon('lock', 14) + '<span>Confidential</span></span>' +
          '</div>' +
          '<h1 class="pe-h1">' + esc(r.title || 'Incident Report') + '</h1>' +
        '</div>' +
        '<div class="pe-page-actions">' +
          '<button type="button" class="pe-btn pe-btn--secondary" data-pe-inc-review="' + esc(r.id) + '">' + icon('view', 18) + '<span>Start Review</span></button>' +
          '<button type="button" class="pe-btn" data-pe-inc-resolve="' + esc(r.id) + '"' + (r.status === 'resolved' ? ' disabled' : '') + '>' + icon('checkCircle', 18) + '<span>Mark as Resolved</span></button>' +
        '</div>' +
      '</div>' +
      '<div class="pe-op-detail-grid">' +
        '<div class="pe-op-detail-main">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Incident Overview</h2><span class="pe-op-muted">Submitted ' + esc(fmtDateTime(r.submitted_at || r.incident_at)) + '</span></div>' +
            '<div class="pe-op-steps">' + steps + '</div>' +
            '<div class="pe-op-desc"><p class="pe-op-desc-label">Incident Description</p>' + esc(r.description || 'No description provided.') + '</div>' +
            '<div class="pe-op-meta-tiles">' +
              '<div class="pe-op-meta-tile"><p class="pe-op-meta-label">Category</p><p class="pe-op-meta-val">' + esc(r.category_label || titleCase(r.category)) + '</p></div>' +
              '<div class="pe-op-meta-tile"><p class="pe-op-meta-label">Incident Date &amp; Time</p><p class="pe-op-meta-val">' + esc(fmtDateTime(r.incident_at)) + '</p></div>' +
              '<div class="pe-op-meta-tile"><p class="pe-op-meta-label">Student / Class / Location</p><p class="pe-op-meta-val">' + esc(r.involved_subject || '—') + '</p></div>' +
            '</div>' +
            attHtml +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Response &amp; Activity Log</h2><span class="pe-op-muted">Visible to Principal &amp; submitting teacher</span></div>' +
            '<ul class="pe-op-timeline">' + (events || '<li><span class="pe-op-timeline-ico">' + icon('activity', 16) + '</span><div><div class="pe-op-timeline-title">No activity recorded</div></div></li>') + '</ul>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Principal Private Response</h2><span class="pe-op-muted">Logged under Dr. Ly Bunheng</span></div>' +
            '<textarea class="pe-op-textarea" id="peIncResponse" placeholder="Write a confidential response, follow-up action, or guidance for the submitting teacher..." aria-label="Principal private response"></textarea>' +
            '<div class="pe-op-btnrow">' +
              '<div class="pe-op-btnrow-left">' +
                '<button type="button" class="pe-btn pe-btn--secondary" data-pe-inc-ack="' + esc(r.id) + '"' + (r.status !== 'submitted' ? ' disabled' : '') + '>Acknowledge</button>' +
                '<button type="button" class="pe-btn pe-btn--secondary" data-pe-inc-review="' + esc(r.id) + '">Start Review</button>' +
              '</div>' +
              '<button type="button" class="pe-btn" data-pe-inc-respond="' + esc(r.id) + '">' + icon('send', 18) + '<span>Send Private Response</span></button>' +
            '</div>' +
          '</section>' +
        '</div>' +
        '<aside class="pe-op-detail-side">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Submitted By</h2></div>' +
            '<div class="pe-op-person">' + peAvatarImg(r.teacher_name, 44) +
              '<span class="min-w-0"><span class="pe-op-person-name">' + esc(r.teacher_name || '—') + '</span>' +
              '<span class="pe-op-person-sub">' + esc(r.department || '—') + (r.campus ? ' · ' + esc(r.campus) + ' Campus' : '') + '</span></span></div>' +
            '<div class="pe-op-kv-list">' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Campus</span><span class="pe-op-kv-v">' + esc(r.campus || '—') + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Routed To</span><span class="pe-op-kv-v">' + esc(r.assigned_principal_name || 'Dr. Ly Bunheng') + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Access Level</span><span class="pe-op-kv-v"><span class="pe-op-badge pe-op-badge--ok">Principal Only</span></span></div>' +
            '</div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Case Handling</h2></div>' +
            '<div class="pe-op-kv-list">' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Escalation Priority</span><span class="pe-op-kv-v">' + esc(r.priority_label || titleCase(pri)) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Review Started</span><span class="pe-op-kv-v">' + esc(r.under_review_at ? fmtDate(r.under_review_at) : 'Pending') + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Resolution Date</span><span class="pe-op-kv-v">' + esc(r.resolved_at ? fmtDate(r.resolved_at) : 'Open') + '</span></div>' +
            '</div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Other Incident Reports</h2>' +
              '<button type="button" class="pe-ann-view" data-pe-inc-back>View all</button></div>' +
            '<ul class="pe-op-mini-list">' + (others || '<li><div class="pe-op-empty">No other reports.</div></li>') + '</ul>' +
          '</section>' +
        '</aside>' +
      '</div>';
    hydrate(root);
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 3 — Student Service Requests (list)
     ═══════════════════════════════════════════════════════════════════ */
  var SR_TABS = [
    { key: 'all', label: 'All Requests', status: null },
    { key: 'pending', label: 'Waiting for Approval', status: 'pending' },
    { key: 'approved', label: 'Approved & Released', status: 'approved' },
    { key: 'correction', label: 'Needs Correction', status: 'correction' },
    { key: 'rejected', label: 'Rejected', status: 'rejected' }
  ];

  function srNormalise(r) {
    var st = String(r.status || '').toLowerCase();
    if (st === 'completed' || st === 'approved' || st === 'released') return 'approved';
    if (st === 'pending' || st === 'submitted' || st === 'awaiting' || st === 'in_review') return 'pending';
    if (st === 'needs_correction' || st === 'correction') return 'correction';
    if (st === 'rejected' || st === 'denied') return 'rejected';
    return st || 'pending';
  }

  function srStatusLabel(st) {
    return { pending: 'Waiting for Approval', approved: 'Cleared & Released', correction: 'Needs Correction', rejected: 'Rejected' }[st] || titleCase(st);
  }

  function srTone(st) {
    return { pending: 'warn', approved: 'ok', correction: 'danger', rejected: 'danger' }[st] || 'muted';
  }

  function srCategoryLabel(r) {
    var c = String(r.category || '').toLowerCase();
    var map = {
      document: 'Document', technical: 'Technical', academic: 'Academic Supplies',
      administration: 'Administration', clearance: 'Clearance', discipline: 'Discipline',
      counseling: 'Counseling', records: 'Records', it_support: 'IT Support & Facilities',
      facilities: 'IT Support & Facilities'
    };
    return map[c] || titleCase(r.category || 'General');
  }

  function srFilter() {
    var q = String(state.srQ || '').trim().toLowerCase();
    var cat = state.srCat || 'all';
    var cam = state.srCam || 'all';
    var pri = state.srPri || 'all';
    return (state.srRequests || []).filter(function (r) {
      var st = srNormalise(r);
      if (state.srTab !== 'all') {
        var tab = SR_TABS.filter(function (t) { return t.key === state.srTab; })[0];
        if (tab && tab.status && st !== tab.status) return false;
      }
      if (cat !== 'all' && String(r.category || '').toLowerCase() !== cat) return false;
      if (pri !== 'all' && String(r.priority || '').toLowerCase() !== pri) return false;
      if (cam !== 'all') {
        // AGENTS.md: school-facing Student IDs are retired — never searchable or displayed.
        var hay = [r.studentName, r.id, r.campus, r.requestingTeacher].join(' ').toLowerCase();
        if (hay.indexOf(String(cam).toLowerCase()) === -1) return false;
      }
      if (q) {
        var hay2 = [r.title, r.type, r.description, r.studentName, r.id, r.category].map(function (v) {
          return String(v || '').toLowerCase();
        }).join(' ');
        if (hay2.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  function srRow(r) {
    var st = srNormalise(r);
    var pri = String(r.priority || 'normal').toLowerCase();
    var sub = r.requestingTeacher ? r.requestingTeacher + (r.campus ? ' · ' + r.campus : '') : (r.campus || '');
    return '<tr>' +
      '<td><span class="pe-op-code">' + esc(r.id) + '</span>' +
        '<div class="pe-op-title" style="margin-top:6px">' + esc(r.title || r.type || 'Service request') + '</div>' +
        (r.priority && pri !== 'normal' ? '<span class="pe-op-prio pe-op-prio--' + esc(pri) + '" style="margin-top:6px">High Priority</span>' : '') +
        '<span class="pe-op-sub">' + esc(r.description || r.type || '') + '</span></td>' +
      '<td><span class="pe-op-title">' + esc(srCategoryLabel(r)) + '</span></td>' +
      '<td><div class="pe-avatar-cell">' + peAvatarImg(r.studentName, 32) + '<div><span class="pe-op-title" style="display:block">' + esc(r.studentName || '—') + '</span>' +
        '<span class="pe-op-sub">' + esc(sub) + '</span></div></div></td>' +
      '<td><span class="pe-op-title pe-ex-tabular">' + esc(fmtDate(r.date)) + '</span>' +
        '<span class="pe-op-sub">' + esc(fmtTime(r.submissionTime || r.time)) + '</span></td>' +
      '<td><span class="pe-op-badge pe-op-badge--' + srTone(st) + '">' + esc(srStatusLabel(st)) + '</span></td>' +
      '<td class="pe-op-th-right"><span class="pe-op-actions">' +
        '<button type="button" class="pe-op-act" data-pe-sr-view="' + esc(r.id) + '" title="View request" aria-label="View request">' + icon('view', 16) + '</button>' +
        '<button type="button" class="pe-op-act" data-pe-sr-menu="' + esc(r.id) + '" title="More actions" aria-label="More actions for request ' + esc(r.id) + '">' + icon('more', 16) + '</button>' +
      '</span></td></tr>';
  }

  function srCard(r) {
    var st = srNormalise(r);
    var pri = String(r.priority || 'normal').toLowerCase();
    return '<article class="pe-ex-rec">' +
      '<div class="pe-ex-rec-top"><div class="min-w-0">' +
        '<span class="pe-op-code">' + esc(r.id) + '</span>' +
        '<div class="pe-op-title" style="margin-top:6px">' + esc(r.title || r.type || 'Service request') + '</div>' +
      '</div><span class="pe-op-badge pe-op-badge--' + srTone(st) + '">' + esc(srStatusLabel(st)) + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Category</span><span>' + esc(srCategoryLabel(r)) + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Requester</span><span>' + esc(r.studentName || '—') + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Submitted</span><span class="pe-ex-tabular">' + esc(fmtDate(r.date)) + '</span></div>' +
      '<div class="pe-ex-kv"><span class="pe-ex-kv-k">Priority</span><span class="pe-op-prio pe-op-prio--' + esc(pri) + '">' + esc(titleCase(pri)) + '</span></div>' +
      '<div class="pe-ex-rec-foot">' +
        '<button type="button" class="pe-xs-btn" data-pe-sr-view="' + esc(r.id) + '">View details</button>' +
        (st === 'pending' ? '<button type="button" class="pe-xs-btn pe-xs-btn--primary" data-pe-sr-approve="' + esc(r.id) + '">Approve</button>' : '') +
      '</div></article>';
  }

  function renderServiceRequests() {
    initState();
    var all = state.srRequests || [];
    var counts = {};
    SR_TABS.forEach(function (t) {
      counts[t.key] = t.status ? all.filter(function (r) { return srNormalise(r) === t.status; }).length : all.length;
    });
    var cats = {};
    var campuses = {};
    all.forEach(function (r) {
      if (r.category) cats[String(r.category).toLowerCase()] = 1;
      if (r.campus) campuses[r.campus] = 1;
    });

    var items = srFilter();
    var pageItems = items;

    var tabsHtml = SR_TABS.map(function (t) {
      var numCls = t.key === 'pending' ? ' pe-op-tabnum--warn' : (t.key === 'approved' ? ' pe-op-tabnum--ok' : '');
      return '<button type="button" class="pe-op-tab' + (state.srTab === t.key ? ' is-active' : '') +
        '" data-pe-sr-tab="' + t.key + '" role="tab" aria-selected="' + (state.srTab === t.key) + '">' +
        esc(t.label) + '<span class="pe-op-tabnum' + numCls + '">' + counts[t.key] + '</span></button>';
    }).join('');

    var catOpts = '<option value="all">All Categories</option>' +
      Object.keys(cats).sort().map(function (c) {
        return '<option value="' + esc(c) + '"' + (state.srCat === c ? ' selected' : '') + '>' + esc(srCategoryLabel({ category: c })) + '</option>';
      }).join('');
    var camOpts = '<option value="all">All Campuses</option>' +
      Object.keys(campuses).sort().map(function (c) {
        return '<option value="' + esc(c) + '"' + (state.srCam === c ? ' selected' : '') + '>' + esc(c) + '</option>';
      }).join('');
    var priOpts = ['urgent', 'high', 'normal', 'low'].map(function (p) {
      return '<option value="' + p + '"' + (state.srPri === p ? ' selected' : '') + '>' + titleCase(p) + '</option>';
    }).join('');

    root.innerHTML =
      pageHead({
        title: 'Student Service Requests',
        subtitle: 'Review, decide, and release student service requests across the school.',
        actions: [
          { label: 'Export CSV', icon: 'download', variant: 'secondary', attr: 'data-pe-sr-export', action: 'sr-export' },
          { label: 'Reload', icon: 'refresh', variant: 'secondary', attr: 'data-pe-sr-reload', action: 'sr-reload' },
          { label: 'Batch Authorize', icon: 'checkCircle', attr: 'data-pe-sr-batch', action: 'sr-batch' }
        ]
      }).outerHTML +
      '<div class="pe-stack">' +
        '<section class="pe-op-kpis" aria-label="Service request summary">' +
          '<button type="button" class="pe-op-kpi-focal" data-pe-sr-tab="pending">' +
            '<div class="pe-op-kpi-top"><div>' +
              '<span class="pe-op-badge pe-op-badge--warn">' + icon('warning', 14) + '<span>Waiting for Decision</span></span>' +
              '<p class="pe-op-kpi-note">Requests awaiting principal sign-off</p>' +
            '</div><span class="pe-ex-kpi-ic" style="background:var(--pe-warning-container);color:var(--pe-on-warning-container)">' + icon('pending', 20) + '</span></div>' +
            '<div class="pe-op-kpi-foot"><div class="pe-op-kpi-baseline">' +
              '<span class="pe-op-kpi-num">' + counts.pending + '</span><span class="pe-op-kpi-note">waiting sign-off</span></div>' +
              '<span class="pe-op-kpi-link">Review queue' + icon('arrowRight', 16) + '</span></div>' +
          '</button>' +
          '<div class="pe-op-cluster">' +
            '<div class="pe-op-cluster-pair">' +
              '<button type="button" class="pe-op-kpi-mini" data-pe-sr-tab="approved">' +
                '<div class="pe-op-kpi-mini-top"><span>Cleared &amp; Approved</span>' +
                  '<span class="pe-ex-kpi-ic-sm">' + icon('checkCircle', 16) + '</span></div>' +
                '<div><div class="pe-op-kpi-baseline"><span class="pe-op-kpi-mini-num">' + counts.approved + '</span>' +
                  '<span class="pe-op-kpi-mini-note">Released to requester</span></div>' +
                  '<div class="pe-bar"><span class="pe-bar-fill" style="width:' +
                    (all.length ? Math.round(counts.approved / all.length * 100) : 0) + '%"></span></div></div>' +
              '</button>' +
              '<button type="button" class="pe-op-kpi-mini" data-pe-sr-tab="all">' +
                '<div class="pe-op-kpi-mini-top"><span>Total Requests</span>' +
                  '<span class="pe-ex-kpi-ic-sm">' + icon('inbox', 16) + '</span></div>' +
                '<div class="pe-op-kpi-baseline"><span class="pe-op-kpi-mini-num pe-op-kpi-mini-num--ink">' + counts.all + '</span>' +
                  '<span class="pe-op-kpi-mini-note">All submissions</span></div>' +
              '</button>' +
            '</div>' +
            '<button type="button" class="pe-op-strip" data-pe-sr-tab="correction">' +
              '<span class="pe-op-strip-left">' + icon('document', 18) + '<span>Needs Correction</span></span>' +
              '<span class="pe-op-strip-right"><span class="pe-op-strip-num" style="color:var(--pe-ink)">' + counts.correction + '</span>' +
              '<span class="pe-op-badge pe-op-badge--muted">Returned for edits</span></span></button>' +
          '</div>' +
        '</section>' +
        '<section class="pe-panel pe-op-panel">' +
          '<div class="pe-op-tabs" role="tablist" aria-label="Filter by status">' + tabsHtml + '</div>' +
          '<div class="pe-op-toolbar">' +
            '<div class="pe-op-search">' + icon('search', 18) +
              '<input type="search" data-pe-sr-q autocomplete="off" placeholder="Filter by ID, requester, or keywords..." aria-label="Search service requests" value="' + esc(state.srQ || '') + '">' +
            '</div>' +
            '<div class="pe-op-filters">' +
              '<select data-pe-sr-cat aria-label="Filter by category">' + catOpts + '</select>' +
              '<select data-pe-sr-cam aria-label="Filter by campus">' + camOpts + '</select>' +
              '<select data-pe-sr-pri aria-label="Filter by priority">' + priOpts + '</select>' +
              '<button type="button" class="pe-op-reset" data-pe-sr-reset>' + icon('refresh', 16) + '<span>Reset</span></button>' +
            '</div>' +
          '</div>' +
          '<div class="pe-tbl-wrap"><table class="pe-op-table">' +
            '<thead><tr><th scope="col">Request Details &amp; Summary</th><th scope="col">Category</th>' +
            '<th scope="col">Requester &amp; Campus</th><th scope="col">Submission</th>' +
            '<th scope="col">Decision Status</th><th scope="col" class="pe-op-th-right">Actions</th></tr></thead>' +
            '<tbody>' + (pageItems.length ? pageItems.map(srRow).join('') :
              '<tr><td colspan="6"><div class="pe-op-empty"><strong>No requests match your filters</strong>Clear the search or select a different status tab.</div></td></tr>') +
            '</tbody></table></div>' +
          '<div class="pe-rec-list pe-op-rec-list" id="peSrCards">' +
            (pageItems.length ? pageItems.map(srCard).join('') : '') +
          '</div>' +
        '</section>' +
      '</div>';
    hydrate(root);
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 4 — Service Request Detail
     ═══════════════════════════════════════════════════════════════════ */
  function renderServiceDetail() {
    var r = state.srRequest;
    if (!r) {
      root.innerHTML = pageHead({ title: 'Service Request' }).outerHTML +
        '<div class="pe-panel"><div class="pe-op-empty"><strong>Request not found</strong>The service request could not be loaded.</div></div>';
      hydrate(root);
      return;
    }
    var st = srNormalise(r);
    var comments = (r.comments || []).map(function (c) {
      return '<li><span class="pe-op-timeline-ico">' + icon('message', 16) + '</span>' +
        '<div class="min-w-0"><div class="pe-op-timeline-title">' + esc(c.by || 'Staff') + '</div>' +
        '<div class="pe-op-timeline-sub">' + esc(c.text || '') + '</div>' +
        '<div class="pe-op-timeline-time">' + esc(fmtDate(c.date)) + '</div></div></li>';
    }).join('');

    root.innerHTML =
      '<div class="pe-page-head">' +
        '<div class="pe-page-title">' +
          '<button type="button" class="pe-op-reset" data-pe-sr-back style="margin-bottom:10px">' + icon('back', 16) + '<span>Back to Service Requests</span></button>' +
          '<div class="pe-op-badges" style="margin-bottom:10px">' +
            '<span class="pe-op-badge pe-op-badge--code">' + esc(r.id) + '</span>' +
            '<span class="pe-op-badge pe-op-badge--' + srTone(st) + '">' + esc(srStatusLabel(st)) + '</span>' +
            (r.priority && String(r.priority).toLowerCase() !== 'normal'
              ? '<span class="pe-op-badge pe-op-badge--warn">High Priority</span>' : '') +
          '</div>' +
          '<h1 class="pe-h1">' + esc(r.title || r.type || 'Service Request') + '</h1>' +
        '</div>' +
        '<div class="pe-page-actions">' +
          (st === 'pending'
            ? '<button type="button" class="pe-btn pe-btn--secondary" data-pe-sr-correct="' + esc(r.id) + '">' + icon('message', 18) + '<span>Request Correction</span></button>' +
              '<button type="button" class="pe-btn" data-pe-sr-approve="' + esc(r.id) + '">' + icon('checkCircle', 18) + '<span>Approve &amp; Release</span></button>'
            : '') +
        '</div>' +
      '</div>' +
      '<div class="pe-op-detail-grid">' +
        '<div class="pe-op-detail-main">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Request Summary</h2><span class="pe-op-muted">Submitted ' + esc(fmtDate(r.date)) + '</span></div>' +
            '<div class="pe-op-desc"><p class="pe-op-desc-label">Request Details</p>' + esc(r.description || 'No description provided.') + '</div>' +
            '<div class="pe-op-meta-tiles">' +
              '<div class="pe-op-meta-tile"><p class="pe-op-meta-label">Category</p><p class="pe-op-meta-val">' + esc(srCategoryLabel(r)) + '</p></div>' +
              '<div class="pe-op-meta-tile"><p class="pe-op-meta-label">Request Type</p><p class="pe-op-meta-val">' + esc(r.type || '—') + '</p></div>' +
              '<div class="pe-op-meta-tile"><p class="pe-op-meta-label">Priority</p><p class="pe-op-meta-val">' + esc(titleCase(r.priority || 'normal')) + '</p></div>' +
            '</div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Decision &amp; Activity</h2><span class="pe-op-muted">Visible to requester &amp; staff</span></div>' +
            '<ul class="pe-op-timeline">' + (comments || '<li><span class="pe-op-timeline-ico">' + icon('message', 16) + '</span><div><div class="pe-op-timeline-title">No decisions recorded yet</div></div></li>') + '</ul>' +
            '<div class="pe-op-field"><label for="peSrNote">Add a decision note</label>' +
              '<textarea class="pe-op-textarea" id="peSrNote" placeholder="Record the decision, requirements, or next steps for the requester..." aria-label="Decision note"></textarea></div>' +
            '<div class="pe-op-btnrow"><div class="pe-op-btnrow-left"></div>' +
              '<button type="button" class="pe-btn" data-pe-sr-note="' + esc(r.id) + '">' + icon('send', 18) + '<span>Send Note</span></button></div>' +
          '</section>' +
        '</div>' +
        '<aside class="pe-op-detail-side">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Requested By</h2></div>' +
            '<div class="pe-op-person">' + peAvatarImg(r.studentName, 44) +
              '<span class="min-w-0"><span class="pe-op-person-name">' + esc(r.studentName || '—') + '</span>' +
              '<span class="pe-op-person-sub">' + esc(r.campus || '') + '</span></span></div>' +
            '<div class="pe-op-kv-list">' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Campus</span><span class="pe-op-kv-v">' + esc(r.campus || '—') + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Submitted</span><span class="pe-op-kv-v">' + esc(fmtDate(r.date)) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Last Updated</span><span class="pe-op-kv-v">' + esc(fmtDate(r.updatedAt || r.date)) + '</span></div>' +
            '</div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Case Handling</h2></div>' +
            '<div class="pe-op-kv-list">' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Decision Status</span><span class="pe-op-kv-v"><span class="pe-op-badge pe-op-badge--' + srTone(st) + '">' + esc(srStatusLabel(st)) + '</span></span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Handling Owner</span><span class="pe-op-kv-v">Principal Office</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Priority</span><span class="pe-op-kv-v">' + esc(titleCase(r.priority || 'normal')) + '</span></div>' +
            '</div>' +
          '</section>' +
        '</aside>' +
      '</div>';
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 5 — School Announcements (feed + publish panel)
     ═══════════════════════════════════════════════════════════════════ */
  var ANN_CATS = [
    { key: 'all', label: 'All' },
    { key: 'general', label: 'School News' },
    { key: 'academic', label: 'Academics' },
    { key: 'events', label: 'Events' },
    { key: 'holidays', label: 'Holidays' },
    { key: 'exams', label: 'Exams' }
  ];

  var ANN_AUD = [
    { key: 'all', label: 'All Portals' },
    { key: 'parents', label: 'Students & Parents' },
    { key: 'staff', label: 'Teachers & Staff' },
    { key: 'students', label: 'Students Only' }
  ];

  function annCategory(r) {
    return String(r.category || 'general').toLowerCase();
  }

  function annCategoryLabel(cat) {
    return { general: 'School News', academic: 'Academics', events: 'Events', holidays: 'Holidays', exams: 'Exams', urgent: 'Urgent' }[cat] || titleCase(cat);
  }

  function annAudienceLabel(a) {
    return String(a || 'all');
  }

  function annAudienceText(a) {
    var map = {
      all: 'All (Students, Parents & Staff)',
      parents: 'Students & Parents',
      staff: 'Teachers & Staff',
      students: 'Students Only'
    };
    return map[annAudienceLabel(a)] || 'All (Students, Parents & Staff)';
  }

  function annBody(r) {
    return r.body || r.content || r.message || '';
  }

  function annExcerpt(r, max) {
    var t = String(annBody(r) || r.summary || '').replace(/\s+/g, ' ').trim();
    max = max || 180;
    return t.length > max ? t.slice(0, max).replace(/\s+\S*$/, '') + '…' : t;
  }

  function annCover(r) {
    var img = r.image || r.cover_image || r.thumbnail || '';
    return img || '';
  }

  function annIsPinned(r) {
    return !!(r.pinned || r.is_pinned || annCategory(r) === 'urgent');
  }

  function annDate(r) {
    return r.date || r.created_at || r.published_at || r.updated_at || '';
  }

  function annViews(r) {
    var v = parseInt(r.views, 10);
    return (isNaN(v) ? 0 : v).toLocaleString('en-US');
  }

  function annFilter() {
    var q = String(state.annQ || '').trim().toLowerCase();
    var cat = state.annCat || 'all';
    return (state.announcements || []).filter(function (r) {
      if (cat !== 'all' && annCategory(r) !== cat) return false;
      if (q) {
        var hay = [r.title, annExcerpt(r, 400), annCategoryLabel(annCategory(r)), r.audience]
          .map(function (v) { return String(v || '').toLowerCase(); }).join(' ');
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  function annItem(r) {
    var pinned = annIsPinned(r);
    var cat = annCategory(r);
    var cover = annCover(r);
    var thumb = cover
      ? '<button type="button" class="pe-ann-thumb" data-pe-ann-open="' + esc(r.id) + '" aria-label="Open ' + esc(r.title || 'announcement') + '"><img src="' + esc(cover) + '" alt="" loading="lazy"></button>'
      : '';
    return '<article class="pe-ann-item" data-pe-ann-id="' + esc(r.id) + '">' +
      '<div class="pe-ann-body">' +
        '<div class="pe-ann-head">' +
          '<div class="pe-op-badges">' +
            (pinned ? '<span class="pe-op-badge pe-op-badge--warn">' + icon('warning', 14) + '<span>Important Notice</span></span>' : '') +
            '<span class="pe-op-badge pe-op-badge--ok">' + esc(annCategoryLabel(cat)) + '</span>' +
            '<span class="pe-op-muted">' + esc(annAudienceText(r.audience)) + '</span>' +
          '</div>' +
          '<button type="button" class="pe-op-act pe-op-act--danger" data-pe-ann-del="' + esc(r.id) + '" title="Delete announcement" aria-label="Delete ' + esc(r.title || 'announcement') + '">' + icon('trash', 16) + '</button>' +
        '</div>' +
        '<div class="pe-ann-mainrow">' + thumb +
          '<div class="min-w-0">' +
            '<h2 class="pe-ann-title">' + esc(r.title || 'Untitled announcement') + '</h2>' +
            '<p class="pe-ann-excerpt">' + esc(annExcerpt(r)) + '</p>' +
          '</div>' +
        '</div>' +
        '<div class="pe-ann-foot">' +
          '<span class="pe-ann-meta"><span>' + esc(fmtDate(annDate(r))) + '</span><span>' + annViews(r) + ' views</span></span>' +
          '<button type="button" class="pe-ann-view" data-pe-ann-open="' + esc(r.id) + '">View Detail' + icon('arrowRight', 16) + '</button>' +
        '</div>' +
      '</div>' +
    '</article>';
  }

  function renderAnnouncements() {
    initState();
    var all = state.announcements || [];
    var items = annFilter();
    if (!state.annAud) state.annAud = 'all';

    var counts = { all: all.length };
    all.forEach(function (r) { var c = annCategory(r); counts[c] = (counts[c] || 0) + 1; });

    var catBtns = ANN_CATS.map(function (c) {
      return '<button type="button" class="pe-ann-cat' + (state.annCat === c.key ? ' is-active' : '') +
        '" data-pe-ann-cat="' + c.key + '">' + esc(c.label) + '</button>';
    }).join('');

    var audBtns = ANN_AUD.map(function (a) {
      return '<button type="button" class="pe-ann-aud-btn' + (state.annAud === a.key ? ' is-active' : '') +
        '" data-pe-ann-aud="' + a.key + '" aria-pressed="' + (state.annAud === a.key) + '">' + esc(a.label) + '</button>';
    }).join('');

    var catOpts = ['general', 'academic', 'events', 'holidays', 'exams'].map(function (c) {
      return '<option value="' + c + '"' + ((state.annCat !== 'all' && state.annCat === c) ? ' selected' : '') + '>' + esc(annCategoryLabel(c)) + '</option>';
    }).join('');

    var today = new Date();
    var monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    var dayNames = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    var eyebrow = dayNames[today.getDay()] + ', ' + monthNames[today.getMonth()] + ' ' + today.getDate() + ', ' + today.getFullYear() + ' · Office of the Principal';

    root.innerHTML =
      '<div class="pe-ann-grid">' +
        '<section class="pe-ann-main-col pe-ann-main" aria-label="Announcement feed">' +
          '<div>' +
            '<p class="pe-op-eyebrow">' + esc(eyebrow) + '</p>' +
            '<h1 class="pe-h1">School Announcements</h1>' +
          '</div>' +
          '<div class="pe-ann-searchbar">' + icon('search', 18) +
            '<input type="search" data-pe-ann-q autocomplete="off" placeholder="Search announcements, notices, or keywords..." aria-label="Search announcements" value="' + esc(state.annQ || '') + '">' +
            '<span class="pe-ann-count">' + items.length + ' announcement' + (items.length === 1 ? '' : 's') + '</span>' +
          '</div>' +
          '<div class="pe-ann-cats" role="tablist" aria-label="Announcement categories">' + catBtns + '</div>' +
          '<div class="pe-ann-feed" id="peAnnFeed">' +
            (items.length ? items.map(annItem).join('') :
              '<div class="pe-op-empty"><strong>No announcements found</strong>Try another category or clear the search.</div>') +
          '</div>' +
        '</section>' +
        '<aside class="pe-ann-side" aria-label="Publish announcement">' +
          '<section class="pe-panel pe-ann-publish">' +
            '<div class="pe-op-card-head"><div><h2>Publish News to All</h2></div><span class="pe-op-badge pe-op-badge--ok">Principal</span></div>' +
            '<p class="pe-op-muted">Broadcast immediately to selected portals.</p>' +
            '<div class="pe-op-field"><span class="pe-op-field-label">Target Audience</span>' +
              '<div class="pe-ann-audience">' + audBtns + '</div></div>' +
            '<div class="pe-op-field"><label for="peAnnCategory">Category</label>' +
              '<select id="peAnnCategory" class="pe-op-select" data-pe-ann-category>' + catOpts + '</select></div>' +
            '<div class="pe-op-field"><label for="peAnnTitle">Headline</label>' +
              '<input id="peAnnTitle" class="pe-op-input" type="text" data-pe-ann-title placeholder="eg., Term 1 Examination Schedule Released" maxlength="140"></div>' +
            '<div class="pe-op-field"><label for="peAnnBody">Announcement Details</label>' +
              '<textarea id="peAnnBody" class="pe-op-textarea" data-pe-ann-body rows="5" placeholder="Write clear details, dates, and instructions for the campus community..."></textarea></div>' +
            '<div class="pe-op-field"><span class="pe-op-field-label">Cover Photo or Attachment</span>' +
              '<label class="pe-ann-upload" for="peAnnFileInput">' +
                '<span class="pe-ann-upload-ic">' + icon('file', 18) + '</span>' +
                '<span class="min-w-0"><span class="pe-ann-check-title">Upload cover image or notice PDF</span>' +
                '<span class="pe-ann-check-sub" data-pe-ann-file>JPG, PNG, or PDF up to 10 MB</span></span>' +
                '<input id="peAnnFileInput" type="file" accept="image/png,image/jpeg,application/pdf" data-pe-ann-file-input hidden>' +
              '</label></div>' +
            '<label class="pe-ann-check"><input type="checkbox" data-pe-ann-pin>' +
              '<span><span class="pe-ann-check-title">Pin as Important Notice</span>' +
              '<span class="pe-ann-check-sub">Shows the Important Notice badge at the top of the feed.</span></span></label>' +
            '<button type="button" class="pe-btn pe-ann-publish-btn" data-pe-ann-publish>' + icon('megaphone', 18) + '<span>Publish to All</span></button>' +
          '</section>' +
        '</aside>' +
      '</div>';
    hydrate(root);
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 6 — Announcement Detail
     ═══════════════════════════════════════════════════════════════════ */
  function annParagraphs(r) {
    var body = String(annBody(r) || '').trim();
    if (!body) return '<p class="pe-op-muted">No details were included with this announcement.</p>';
    return body.split(/\n{2,}|\r?\n/).filter(function (p) { return p.trim(); }).map(function (p) {
      return '<p>' + esc(p.trim()) + '</p>';
    }).join('');
  }

  function renderAnnouncementDetail() {
    var r = state.announcement;
    if (!r) {
      root.innerHTML = pageHead({ title: 'Announcement' }).outerHTML +
        '<div class="pe-panel"><div class="pe-op-empty"><strong>Announcement not found</strong>The announcement could not be loaded.</div></div>';
      hydrate(root);
      return;
    }
    var pinned = annIsPinned(r);
    var cat = annCategory(r);
    var cover = annCover(r);
    var atts = (r.attachments || []);
    var attHtml = atts.length ? '<div class="pe-ann-attachments">' + atts.map(function (a) {
      var name = a.name || a.filename || 'Attachment';
      var size = a.size ? Math.round(a.size / 1024) + ' KB' : '';
      return '<a class="pe-op-mini-item" href="' + esc(a.url || a.preview_url || '#') + '" target="_blank" rel="noopener">' +
        '<span class="min-w-0"><span class="pe-op-mini-title">' + esc(name) + '</span>' +
        '<span class="pe-op-mini-sub">' + esc(size || 'Download') + '</span></span>' + icon('download', 16) + '</a>';
    }).join('') + '</div>' : '';

    root.innerHTML =
      '<div class="pe-page-head">' +
        '<div class="pe-page-title">' +
          '<button type="button" class="pe-op-reset" data-pe-ann-back style="margin-bottom:10px">' + icon('back', 16) + '<span>Back to School Announcements</span></button>' +
          '<div class="pe-op-badges" style="margin-bottom:10px">' +
            (pinned ? '<span class="pe-op-badge pe-op-badge--warn" id="pinBadge">' + icon('warning', 14) + '<span>Important Notice</span></span>' : '') +
            '<span class="pe-op-badge pe-op-badge--ok">' + esc(annCategoryLabel(cat)) + '</span>' +
            '<span class="pe-op-badge pe-op-badge--muted">' + esc(annAudienceText(r.audience)) + '</span>' +
          '</div>' +
          '<h1 class="pe-h1">' + esc(r.title || 'Announcement') + '</h1>' +
        '</div>' +
        '<div class="pe-page-actions">' +
          '<button type="button" class="pe-btn pe-btn--secondary" data-pe-ann-share="' + esc(r.id) + '">' + icon('send', 18) + '<span>Share</span></button>' +
          '<button type="button" class="pe-btn" data-pe-ann-edit="' + esc(r.id) + '">' + icon('pencil', 18) + '<span>New Announcement</span></button>' +
        '</div>' +
      '</div>' +
      '<div class="pe-op-detail-grid">' +
        '<div class="pe-op-detail-main">' +
          '<section class="pe-op-card">' +
            (cover ? '<div class="pe-ann-detail-hero"><img src="' + esc(cover) + '" alt=""></div>' : '') +
            '<div class="pe-ann-detail-meta">' +
              '<div class="pe-ann-detail-meta-item">' + icon('calendar', 20) + '<div><div class="pe-ann-detail-meta-title">' + esc(fmtDate(annDate(r))) + '</div><div class="pe-ann-detail-meta-sub">Published</div></div></div>' +
              '<div class="pe-ann-detail-meta-item">' + icon('view', 20) + '<div><div class="pe-ann-detail-meta-title">' + annViews(r) + ' views</div><div class="pe-ann-detail-meta-sub">Audience reach</div></div></div>' +
              '<div class="pe-ann-detail-meta-item">' + icon('users', 20) + '<div><div class="pe-ann-detail-meta-title">' + esc(annAudienceText(r.audience)) + '</div><div class="pe-ann-detail-meta-sub">Target audience</div></div></div>' +
            '</div>' +
            '<div class="pe-ann-detail-body">' + annParagraphs(r) + '</div>' +
            attHtml +
          '</section>' +
        '</div>' +
        '<aside class="pe-op-detail-side">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Announcement Info</h2></div>' +
            '<div class="pe-op-kv-list">' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Category</span><span class="pe-op-kv-v">' + esc(annCategoryLabel(cat)) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Audience</span><span class="pe-op-kv-v">' + esc(annAudienceText(r.audience)) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Author</span><span class="pe-op-kv-v">' + esc(r.author_name || 'Office of the Principal') + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Published</span><span class="pe-op-kv-v pe-ex-tabular">' + esc(fmtDate(annDate(r))) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Views</span><span class="pe-op-kv-v pe-ex-tabular">' + annViews(r) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Pinned</span><span class="pe-op-kv-v">' + (pinned ? 'Yes' : 'No') + '</span></div>' +
            '</div>' +
            '<div class="pe-ann-detail-actions">' +
              '<button type="button" class="pe-btn pe-btn--secondary" data-pe-ann-back>' + icon('back', 18) + '<span>Back to Feed</span></button>' +
              '<button type="button" class="pe-btn pe-btn--danger" data-pe-ann-del="' + esc(r.id) + '">' + icon('trash', 18) + '<span>Delete Announcement</span></button>' +
            '</div>' +
          '</section>' +
        '</aside>' +
      '</div>';
    hydrate(root);
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 7 — Publish Announcement (composer)
     ═══════════════════════════════════════════════════════════════════ */
  function renderPublishAnnouncement() {
    var draft = state.draft || {};
    var aud = draft.audience || 'all';
    var audBtns = ANN_AUD.filter(function (a) { return a.key !== 'parents'; }).map(function (a) {
      return '<button type="button" class="pe-ann-aud-btn' + (aud === a.key ? ' is-active' : '') + '" data-pe-pub-aud="' + a.key + '">' + esc(a.label) + '</button>';
    }).join('');
    var catOpts = ['general', 'academic', 'events', 'holidays', 'exams'].map(function (c) {
      return '<option value="' + c + '"' + ((draft.category || 'general') === c ? ' selected' : '') + '>' + esc(annCategoryLabel(c)) + '</option>';
    }).join('');

    root.innerHTML =
      '<div class="pe-page-head">' +
        '<div class="pe-page-title">' +
          '<button type="button" class="pe-op-reset" data-pe-pub-back style="margin-bottom:10px">' + icon('back', 16) + '<span>Back to School Announcements</span></button>' +
          '<h1 class="pe-h1">Publish Announcement</h1>' +
          '<p class="pe-page-sub">Compose and broadcast a notice to the campus community.</p>' +
        '</div>' +
        '<div class="pe-page-actions">' +
          '<button type="button" class="pe-btn pe-btn--secondary" data-pe-pub-cancel>Cancel</button>' +
          '<button type="button" class="pe-btn" data-pe-pub-publish>' + icon('megaphone', 18) + '<span>Publish Now</span></button>' +
        '</div>' +
      '</div>' +
      '<div class="pe-op-detail-grid">' +
        '<div class="pe-op-detail-main pe-stack">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Headline &amp; Content</h2></div>' +
            '<div class="pe-op-grid-3">' +
              '<div class="pe-op-field"><label for="pePubTitle">Headline</label>' +
                '<input id="pePubTitle" class="pe-op-input" type="text" data-pe-pub-title placeholder="eg., Term 1 Examination Schedule Released" value="' + esc(draft.title || '') + '" maxlength="140"></div>' +
              '<div class="pe-op-field"><label for="pePubCategory">Category</label>' +
                '<select id="pePubCategory" class="pe-op-select" data-pe-pub-category>' + catOpts + '</select></div>' +
            '</div>' +
            '<div class="pe-op-field"><label for="pePubBody">Announcement Details</label>' +
              '<textarea id="pePubBody" class="pe-op-textarea" data-pe-pub-body rows="8" placeholder="Write clear details, dates, and instructions for the campus community...">' + esc(draft.body || '') + '</textarea></div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Cover Photo</h2><span class="pe-op-muted">Optional · JPG or PNG up to 10 MB</span></div>' +
            '<label class="pe-ann-upload" for="pePubCover">' +
              '<span class="pe-ann-upload-ic">' + icon('file', 18) + '</span>' +
              '<span class="min-w-0"><span class="pe-ann-check-title">Upload cover image</span>' +
              '<span class="pe-ann-check-sub">Recommended 16:7 ratio for the announcement detail view.</span></span>' +
              '<input id="pePubCover" type="file" accept="image/png,image/jpeg" hidden data-pe-pub-cover>' +
            '</label>' +
          '</section>' +
        '</div>' +
        '<aside class="pe-op-detail-side pe-stack">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Audience</h2></div>' +
            '<div class="pe-op-field"><div class="pe-ann-audience pe-ann-audience--stack">' + audBtns + '</div></div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Delivery</h2></div>' +
            '<label class="pe-ann-check"><input type="checkbox" data-pe-pub-pin' + (draft.pinned ? ' checked' : '') + '>' +
              '<span><span class="pe-ann-check-title">Pin as Important Notice</span>' +
              '<span class="pe-ann-check-sub">Highlights the notice at the top of every portal feed.</span></span></label>' +
            '<label class="pe-ann-check"><input type="checkbox" data-pe-pub-notify' + (draft.notify ? ' checked' : '') + '>' +
              '<span><span class="pe-ann-check-title">Send notification</span>' +
              '<span class="pe-ann-check-sub">Alerts the selected audience in their portal.</span></span></label>' +
          '</section>' +
        '</aside>' +
      '</div>';
    hydrate(root);
  }


  /* ═══════════════════════════════════════════════════════════════════
     Data loading + delegated controller
     ═══════════════════════════════════════════════════════════════════ */
  function unwrap(j) {
    if (Array.isArray(j)) return j;
    if (j && Array.isArray(j.data)) return j.data;
    if (j && Array.isArray(j.items)) return j.items;
    return [];
  }

  function loadIncidents() {
    return api('/api/incidents').then(function (j) { return unwrap(j); });
  }

  function loadIncident(id) {
    return api('/api/incidents/' + encodeURIComponent(id)).then(function (j) {
      return (j && (j.data || j.incident)) || j;
    });
  }

  function loadServiceRequests() {
    return api('/api/principal/service-requests').then(unwrap);
  }

  function loadServiceRequest(id) {
    return api('/api/service-requests/' + encodeURIComponent(id)).then(function (j) {
      return (j && (j.data || j.request)) || j;
    });
  }

  function loadAnnouncements() {
    return api('/api/announcements').then(unwrap);
  }

  function debounce(fn, ms) {
    var t = null;
    return function () {
      var args = arguments, self = this;
      clearTimeout(t);
      t = setTimeout(function () { fn.apply(self, args); }, ms);
    };
  }

  function findById(list, id) {
    return (list || []).filter(function (x) { return String(x.id) === String(id); })[0] || null;
  }

  function csvCell(v) {
    var s = String(v == null ? '' : v).replace(/"/g, '""');
    return '"' + s + '"';
  }

  function downloadCsv(filename, rows) {
    var csv = rows.map(function (r) { return r.map(csvCell).join(','); }).join('\r\n');
    try {
      var blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = filename;
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 100);
    } catch (e) { toast('Export is not available in this browser.', true); }
  }

  /* ── router: list ↔ detail (hash) ────────────────────────────────── */
  function readRoute(view) {
    var h = String(window.location.hash || '').replace(/^#/, '');
    var m = /^detail\/(.+)$/.exec(h);
    return m ? { detail: true, id: decodeURIComponent(m[1]) } : { detail: false, id: null };
  }

  function setRoute(view, detail, id) {
    if (detail && id != null) window.location.hash = '#detail/' + encodeURIComponent(id);
    else if (window.location.hash) window.location.hash = '';
  }

  /* ── mount ────────────────────────────────────────────────────────── */
  var mounted = false;
  var mountView = null;
  var boundRoot = null;

  PEZip.mount = function (view, opts) {
    opts = opts || {};
    if (opts.root) root = typeof opts.root === 'string' ? document.querySelector(opts.root) : opts.root;
    mountView = view;
    currentView = view;
    initState();
    if (!root) return;
    if (!mounted) { mounted = true; bindDelegates(); }
    if (window.__PEZipBoundRoot !== root) {
      window.__PEZipBoundRoot = root;
      boundRoot = root;
    }
    renderView(view);
    // hash navigation
    window.addEventListener('hashchange', function () {
      if (mountView !== view) return;
      renderView(view, { fromHash: true });
    });
    return PEZip;
  };

  function renderView(view, o) {
    o = o || {};
    if (view === 'incidents') {
      var r = readRoute(view);
      if (r.detail) {
        if (state.incident && String(state.incident.id) === String(r.id) && o.fromHash === false) { renderIncidentDetail(); return; }
        api('/api/incidents/' + encodeURIComponent(r.id)).then(function (j) {
          state.incident = (j && (j.data || j.incident)) || j;
          renderIncidentDetail();
        }).catch(function (e) {
          state.incident = null; renderIncidentDetail();
        });
        renderIncidentDetail();
        return;
      }
      ensureIncidents().then(function () {
        if (readRoute(view).detail) return;
        renderIncidentReports();
      });
      return;
    }
    if (view === 'services') {
      var r2 = readRoute(view);
      if (r2.detail) {
        if (state.srRequest && String(state.srRequest.id) === String(r2.id) && o.fromHash === false) { renderServiceDetail(); return; }
        // Principal service requests live in the principal list feed, not the
        // student /api/service-requests store — resolve from the list first so
        // deep links and page refreshes on #detail/<id> work.
        ensureServices(true).then(function () {
          var rec = findById(state.srRequests || [], r2.id);
          if (rec) { state.srRequest = rec; renderServiceDetail(); return; }
          return api('/api/service-requests/' + encodeURIComponent(r2.id)).then(function (j) {
            state.srRequest = (j && (j.data || j.request)) || j;
            renderServiceDetail();
          }).catch(function () { state.srRequest = null; renderServiceDetail(); });
        });
        return;
      }
      ensureServices().then(function () {
        if (readRoute(view).detail) return;
        renderServiceRequests();
      });
      return;
    }
    if (view === 'announcements') {
      var h = String(window.location.hash || '');
      if (h === '#publish' || h === '#/publish') { renderPublishAnnouncement(); return; }
      var r3 = readRoute(view);
      if (r3.detail) {
        if (state.announcement && String(state.announcement.id) === String(r3.id)) { renderAnnouncementDetail(); return; }
        // No GET /api/announcements/<id> route exists: resolve the record from the live list.
        ensureAnnouncements(true).then(function () {
          state.announcement = findById(state.announcements, r3.id);
          renderAnnouncementDetail();
        });
        return;
      }
      ensureAnnouncements().then(function () {
        if (readRoute(view).detail) return;
        renderAnnouncements();
      });
      return;
    }
    if (view === 'publish') {
      renderPublishAnnouncement();
      return;
    }
  }

  function ensureIncidents(force) {
    if (state.incidents && !force) return Promise.resolve();
    return api('/api/incidents').then(function (j) {
      state.incidents = unwrap(j);
      // also fetch active one if hash is detail — handled in renderView
    }).catch(function (e) {
      state.incidents = [];
      toast('Unable to load incident reports.', true);
    });
  }

  function ensureServices(force) {
    if (state.srRequests && !force) return Promise.resolve();
    return api('/api/principal/service-requests').then(function (j) {
      state.srRequests = unwrap(j);
    }).catch(function () {
      state.srRequests = [];
      toast('Unable to load service requests.', true);
    });
  }

  function ensureAnnouncements(force) {
    if (state.announcements && !force) return Promise.resolve();
    return api('/api/announcements').then(function (j) {
      state.announcements = unwrap(j);
    }).catch(function () {
      state.announcements = [];
      toast('Unable to load announcements.', true);
    });
  }


  /* ── delegated events ─────────────────────────────────────────────── */
  function closeMenu() { if (window.NGIS_MENU && window.NGIS_MENU.close) { try { window.NGIS_MENU.close(); } catch (e) {} } }

  function openTopMenu(trigger, title, items) {
    if (window.NGIS_MENU && typeof window.NGIS_MENU.open === 'function') {
      window.NGIS_MENU.open({ trigger: trigger, title: title, items: items });
      hydrate(document);
      return;
    }
    if (items && items[0] && items[0].onClick) items[0].onClick();
  }

  function bindDelegates() {
    if (!root) return;

    /* click */
    root.addEventListener('click', function (ev) {
      var t = ev.target.closest('[data-pe-inc-tab],[data-pe-inc-priority],[data-pe-inc-reset],[data-pe-inc-view],[data-pe-inc-back],[data-pe-inc-menu],[data-pe-inc-ack],[data-pe-inc-ack-all],[data-pe-inc-review],[data-pe-inc-resolve],[data-pe-inc-respond],[data-pe-inc-refresh],[data-pe-page],[data-pe-sr-tab],[data-pe-sr-reset],[data-pe-sr-view],[data-pe-sr-back],[data-pe-sr-menu],[data-pe-sr-approve],[data-pe-sr-batch],[data-pe-sr-export],[data-pe-sr-reload],[data-pe-sr-correct],[data-pe-sr-note],[data-pe-ann-cat],[data-pe-ann-aud],[data-pe-ann-open],[data-pe-ann-del],[data-pe-ann-publish],[data-pe-ann-back],[data-pe-ann-share],[data-pe-ann-edit],[data-pe-pub-aud],[data-pe-pub-back],[data-pe-pub-cancel],[data-pe-pub-publish]');
      if (!t || !root.contains(t)) return;

      var d = t.dataset;

      /* pagination (shared) */
      if (d.pePage) {
        var pg = parseInt(d.pePage, 10) || 1;
        if (mountView === 'incidents') { state.incPage = pg; renderIncidentReports(); }
        else if (mountView === 'services') { state.srPage = pg; renderServiceRequests(); }
        return;
      }

      /* ── incidents ─────────────────────────────────────────────── */
      if (d.peIncTab) {
        state.incTab = d.peIncTab; state.incPage = 1;
        renderIncidentReports(); scrollToList();
        return;
      }
      if (t.hasAttribute('data-pe-inc-priority')) {
        state.incTab = 'all'; state.incPage = 1;
        state.incPri = 'urgent';
        renderIncidentReports(); scrollToList();
        return;
      }
      if (t.hasAttribute('data-pe-inc-reset')) {
        state.incQ = ''; state.incCat = 'all'; state.incPri = 'all'; state.incCam = 'all'; state.incTab = 'all'; state.incPage = 1;
        renderIncidentReports(); return;
      }
      if (t.hasAttribute('data-pe-inc-refresh')) {
        ensureIncidents(true).then(function () { renderIncidentReports(); toast('Incident feed refreshed.'); });
        return;
      }
      if (d.peIncView) { window.location.hash = '#detail/' + encodeURIComponent(d.peIncView); return; }
      if (t.hasAttribute('data-pe-inc-back')) { window.location.hash = ''; return; }
      if (d.peIncMenu) { incidentMenu(t, d.peIncMenu); return; }
      if (d.peIncAck) { incidentAction('acknowledge', d.peIncAck); return; }
      if (t.hasAttribute('data-pe-inc-ack-all')) { acknowledgeAllSubmitted(); return; }
      if (d.peIncReview) { incidentAction('review', d.peIncReview); return; }
      if (d.peIncResolve) { incidentAction('resolve', d.peIncResolve); return; }
      if (d.peIncRespond) { incidentRespond(d.peIncRespond); return; }

      /* ── service requests ──────────────────────────────────────── */
      if (d.peSrTab) {
        state.srTab = d.peSrTab; state.srPage = 1;
        renderServiceRequests(); scrollToList();
        return;
      }
      if (t.hasAttribute('data-pe-sr-reset')) {
        state.srQ = ''; state.srCat = 'all'; state.srCam = 'all'; state.srPri = 'all'; state.srTab = 'all'; state.srPage = 1;
        renderServiceRequests(); return;
      }
      if (d.peSrView) { window.location.hash = '#detail/' + encodeURIComponent(d.peSrView); return; }
      if (t.hasAttribute('data-pe-sr-back')) { window.location.hash = ''; return; }
      if (d.peSrMenu) { serviceMenu(t, d.peSrMenu); return; }
      if (d.peSrApprove) { approveService(d.peSrApprove); return; }
      if (t.hasAttribute('data-pe-sr-batch')) { batchAuthorize(); return; }
      if (t.hasAttribute('data-pe-sr-export')) { exportServiceCsv(); return; }
      if (t.hasAttribute('data-pe-sr-reload')) {
        ensureServices(true).then(function () {
          if (window.location.hash.indexOf('#detail/') === 0) renderView('services', { fromHash: true });
          else renderServiceRequests();
          toast('Service requests reloaded.');
        });
        return;
      }
      if (d.peSrCorrect) { serviceCorrection(d.peSrCorrect); return; }
      if (d.peSrNote) { serviceNote(d.peSrNote); return; }

      /* ── announcements ─────────────────────────────────────────── */
      if (d.peAnnCat) {
        state.annCat = d.peAnnCat;
        renderAnnouncements();
        return;
      }
      if (d.peAnnAud) {
        state.annAud = d.peAnnAud;
        root.querySelectorAll('[data-pe-ann-aud]').forEach(function (b) {
          var isOn = b.getAttribute('data-pe-ann-aud') === state.annAud;
          b.classList.toggle('is-active', isOn);
          b.setAttribute('aria-pressed', isOn ? 'true' : 'false');
        });
        return;
      }
      if (d.peAnnOpen) { window.location.hash = '#detail/' + encodeURIComponent(d.peAnnOpen); return; }
      if (d.peAnnDel) { deleteAnnouncement(d.peAnnDel); return; }
      if (t.hasAttribute('data-pe-ann-publish')) { publishAnnouncement(); return; }
      if (t.hasAttribute('data-pe-ann-back')) {
        if (mountView === 'publish') { window.location.href = 'principal-announcements.html'; return; }
        window.location.hash = ''; return;
      }
      if (t.hasAttribute('data-pe-ann-share')) { shareAnnouncement(); return; }
      if (t.hasAttribute('data-pe-ann-edit')) { window.location.href = 'principal-announcements.html#publish'; return; }

      /* ── publish composer ──────────────────────────────────────── */
      if (d.pePubAud) {
        state.draft = state.draft || {};
        state.draft.audience = d.pePubAud;
        root.querySelectorAll('[data-pe-pub-aud]').forEach(function (b) {
          var on2 = b.getAttribute('data-pe-pub-aud') === state.draft.audience;
          b.classList.toggle('is-active', on2);
          b.setAttribute('aria-pressed', on2 ? 'true' : 'false');
        });
        return;
      }
      if (t.hasAttribute('data-pe-pub-back') || t.hasAttribute('data-pe-pub-cancel')) {
        window.location.href = 'principal-announcements.html';
        return;
      }
      if (t.hasAttribute('data-pe-pub-publish')) { publishFromComposer(); return; }
    });

    /* change (selects, rows-per-page, checkboxes, files) */
    root.addEventListener('change', function (ev) {
      var t = ev.target;
      if (!t || !t.dataset) return;
      var d = t.dataset;

      if (d.peRows !== undefined) {
        var n = parseInt(t.value, 10) || 5;
        if (mountView === 'incidents') { state.incPageSize = n; state.incPage = 1; renderIncidentReports(); }
        else if (mountView === 'services') { state.srPageSize = n; state.srPage = 1; renderServiceRequests(); }
        return;
      }
      if (d.peIncCat !== undefined) { state.incCat = t.value; state.incPage = 1; renderIncidentReports(); return; }
      if (d.peIncPri !== undefined) { state.incPri = t.value; state.incPage = 1; renderIncidentReports(); return; }
      if (d.peIncCam !== undefined) { state.incCam = t.value; state.incPage = 1; renderIncidentReports(); return; }
      if (d.peSrCat !== undefined) { state.srCat = t.value; state.srPage = 1; renderServiceRequests(); return; }
      if (d.peSrCam !== undefined) { state.srCam = t.value; state.srPage = 1; renderServiceRequests(); return; }
      if (d.peSrPri !== undefined) { state.srPri = t.value; state.srPage = 1; renderServiceRequests(); return; }

      if (d.peAnnCategory !== undefined) { state.annPubCat = t.value; return; }
      if (d.peAnnFileInput !== undefined) {
        var fn = t.files && t.files[0] ? t.files[0].name : '';
        var lab = root.querySelector('[data-pe-ann-file]');
        if (lab) lab.textContent = fn || 'JPG, PNG, or PDF up to 10 MB';
        state.annFile = t.files && t.files[0] ? t.files[0] : null;
        return;
      }
      if (d.pePubCategory !== undefined) { state.draft = state.draft || {}; state.draft.category = t.value; return; }
      if (d.pePubPin !== undefined) { state.draft = state.draft || {}; state.draft.pinned = t.checked; return; }
      if (d.pePubNotify !== undefined) { state.draft = state.draft || {}; state.draft.notify = t.checked; return; }
      if (d.pePubCover !== undefined) { state.draft = state.draft || {}; state.draft.cover = (t.files && t.files[0]) ? t.files[0] : null; return; }
    });

    /* input (search) — debounced in-place re-render preserving focus */
    var incSearch = debounce(function (val, pos) {
      state.incQ = val; state.incPage = 1;
      renderIncidentReports();
      var inp = root.querySelector('[data-pe-inc-q]');
      if (inp) { inp.focus(); try { inp.setSelectionRange(pos, pos); } catch (e) {} }
    }, 220);
    var srSearch = debounce(function (val, pos) {
      state.srQ = val; state.srPage = 1;
      renderServiceRequests();
      var inp = root.querySelector('[data-pe-sr-q]');
      if (inp) { inp.focus(); try { inp.setSelectionRange(pos, pos); } catch (e) {} }
    }, 220);
    var annSearch = debounce(function (val, pos) {
      state.annQ = val;
      renderAnnouncements();
      var inp = root.querySelector('[data-pe-ann-q]');
      if (inp) { inp.focus(); try { inp.setSelectionRange(pos, pos); } catch (e) {} }
    }, 180);

    root.addEventListener('input', function (ev) {
      var t = ev.target;
      if (!t || !t.dataset) return;
      var pos = t.selectionStart == null ? t.value.length : t.selectionStart;
      if (t.dataset.peIncQ !== undefined) incSearch(t.value, pos);
      else if (t.dataset.peSrQ !== undefined) srSearch(t.value, pos);
      else if (t.dataset.peAnnQ !== undefined) annSearch(t.value, pos);
      else if (t.dataset.peAnnTitle !== undefined) state.annTitle = t.value;
      else if (t.dataset.peAnnBody !== undefined) state.annBody = t.value;
      else if (t.dataset.pePubTitle !== undefined) { state.draft = state.draft || {}; state.draft.title = t.value; }
      else if (t.dataset.pePubBody !== undefined) { state.draft = state.draft || {}; state.draft.body = t.value; }
    });
  }

  function scrollToList() {
    var el = root && root.querySelector('.pe-op-panel');
    if (el && el.scrollIntoView) { try { el.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (e) {} }
  }

  /* ── incident actions ─────────────────────────────────────────────── */
  function incidentMenu(trigger, id) {
    var r = findById(state.incidents, id);
    var items = [
      { label: 'View Report', icon: 'view', onClick: function () { window.location.hash = '#detail/' + encodeURIComponent(id); } }
    ];
    if (r && r.status === 'submitted') {
      items.push({ label: 'Acknowledge', icon: 'checkCircle', onClick: function () { incidentAction('acknowledge', id); } });
    }
    if (r && r.status !== 'resolved') {
      items.push({ label: 'Start Review', icon: 'document', onClick: function () { incidentAction('review', id); } });
      items.push({ label: 'Mark as Resolved', icon: 'checkCircle', onClick: function () { incidentAction('resolve', id); } });
    }
    openTopMenu(trigger, 'Report actions', items);
  }

  function incidentAction(kind, id) {
    var map = { acknowledge: 'acknowledge', review: 'review', resolve: 'resolve' };
    var ep = map[kind];
    if (!ep) return;
    var isDetail = window.location.hash.indexOf('#detail/') === 0;
    var noteEl = document.getElementById('peIncResponse');
    var body = { note: kind === 'resolve' && noteEl ? noteEl.value.trim() : '' };
    if (kind === 'resolve' && !body.note) delete body.note;
    api('/api/incidents/' + encodeURIComponent(id) + '/' + ep, { method: 'POST', body: body })
      .then(function (j) {
        var updated = (j && j.data) || null;
        toast(kind === 'acknowledge' ? 'Report acknowledged.' : (kind === 'review' ? 'Review started.' : 'Report marked as resolved.'));
        return ensureIncidents(true).then(function () {
          if (isDetail && updated) state.incident = updated;
          if (isDetail) renderView('incidents', { fromHash: true });
          else renderIncidentReports();
        });
      })
      .catch(function (e) { toast(e.message || 'Action failed.', true); });
  }

  function acknowledgeAllSubmitted() {
    var pending = (state.incidents || []).filter(function (r) { return r.status === 'submitted'; });
    if (!pending.length) { toast('No submitted reports are waiting to be acknowledged.'); return; }
    Promise.all(pending.map(function (r) {
      return api('/api/incidents/' + encodeURIComponent(r.id) + '/acknowledge', { method: 'POST', body: {} }).catch(function () { return null; });
    })).then(function () {
      return ensureIncidents(true);
    }).then(function () {
      renderIncidentReports();
      toast(pending.length + ' report' + (pending.length === 1 ? '' : 's') + ' acknowledged.');
    });
  }

  function incidentRespond(id) {
    var box = document.getElementById('peIncResponse');
    var msg = box ? box.value.trim() : '';
    if (msg.length < 2) { toast('Please enter a response before sending.', true); if (box) box.focus(); return; }
    api('/api/incidents/' + encodeURIComponent(id) + '/respond', { method: 'POST', body: { message: msg } })
      .then(function (j) {
        toast('Private response sent.');
        if (box) box.value = '';
        return ensureIncidents(true).then(function () {
          var updated = (j && j.data) || null;
          if (updated) state.incident = updated;
          renderView('incidents', { fromHash: true });
        });
      })
      .catch(function (e) { toast(e.message || 'Unable to send response.', true); });
  }

  /* ── service request actions ─────────────────────────────────────── */
  function serviceMenu(trigger, id) {
    var r = findById(state.srRequests, id);
    var st = r ? srNormalise(r) : '';
    var items = [
      { label: 'View Request', icon: 'view', onClick: function () { window.location.hash = '#detail/' + encodeURIComponent(id); } }
    ];
    if (st === 'pending') {
      items.push({ label: 'Approve & Release', icon: 'checkCircle', onClick: function () { approveService(id); } });
      items.push({ label: 'Request Correction', icon: 'message', onClick: function () { serviceCorrection(id); } });
    }
    openTopMenu(trigger, 'Request actions', items);
  }

  function approveService(id) {
    api('/api/service-requests/' + encodeURIComponent(id), { method: 'PUT', body: { status: 'completed' } })
      .then(function () {
        toast('Request approved and released.');
        return ensureServices(true).then(function () {
          if (window.location.hash.indexOf('#detail/') === 0) renderView('services', { fromHash: true });
          else renderServiceRequests();
        });
      })
      .catch(function (e) { toast(e.message || 'Unable to approve request.', true); });
  }

  function serviceCorrection(id) {
    var noteEl = document.getElementById('peSrNote');
    var note = noteEl ? noteEl.value.trim() : '';
    if (!note) { toast('Add a note explaining what needs correcting.', true); if (noteEl) noteEl.focus(); return; }
    api('/api/service-requests/' + encodeURIComponent(id), { method: 'PUT', body: { status: 'pending', comment: note } })
      .then(function () {
        toast('Correction requested.');
        if (noteEl) noteEl.value = '';
        return ensureServices(true).then(function () {
          renderView('services', { fromHash: true });
        });
      })
      .catch(function (e) { toast(e.message || 'Unable to request correction.', true); });
  }

  function serviceNote(id) {
    var noteEl = document.getElementById('peSrNote');
    var note = noteEl ? noteEl.value.trim() : '';
    if (!note) { toast('Write a note before sending.', true); if (noteEl) noteEl.focus(); return; }
    api('/api/service-requests/' + encodeURIComponent(id), { method: 'PUT', body: { comment: note } })
      .then(function () {
        toast('Decision note added.');
        if (noteEl) noteEl.value = '';
        return ensureServices(true).then(function () { renderView('services', { fromHash: true }); });
      })
      .catch(function (e) { toast(e.message || 'Unable to add note.', true); });
  }

  function batchAuthorize() {
    var pending = (state.srRequests || []).filter(function (r) { return srNormalise(r) === 'pending'; });
    if (!pending.length) { toast('No requests are waiting for approval.'); return; }
    Promise.all(pending.map(function (r) {
      return api('/api/service-requests/' + encodeURIComponent(r.id), { method: 'PUT', body: { status: 'completed' } }).catch(function () { return null; });
    })).then(function () {
      return ensureServices(true);
    }).then(function () {
      renderServiceRequests();
      toast(pending.length + ' request' + (pending.length === 1 ? '' : 's') + ' approved.');
    });
  }

  function exportServiceCsv() {
    var rows = srFilter();
    if (!rows.length) { toast('Nothing to export with the current filters.'); return; }
    var header = ['Request ID', 'Title', 'Category', 'Requester', 'Campus', 'Date', 'Priority', 'Status'];
    var body = rows.map(function (r) {
      return [r.id, r.title || r.type || '', srCategoryLabel(r), r.studentName || '', r.campus || '', fmtDate(r.date), titleCase(r.priority || 'normal'), srStatusLabel(srNormalise(r))];
    });
    downloadCsv('service-requests-' + todayIso() + '.csv', [header].concat(body));
    toast('Exported ' + rows.length + ' request' + (rows.length === 1 ? '' : 's') + '.');
  }

  /* ── announcements actions ───────────────────────────────────────── */
  function deleteAnnouncement(id) {
    var r = findById(state.announcements, id) || state.announcement;
    var title = r && r.title ? '“' + r.title + '”' : 'this announcement';
    if (typeof window.confirm === 'function' && !window.confirm('Delete ' + title + '? This cannot be undone.')) return;
    api('/api/announcements/' + encodeURIComponent(id), { method: 'DELETE' })
      .then(function () {
        toast('Announcement deleted.');
        return ensureAnnouncements(true).then(function () {
          if (window.location.hash.indexOf('#detail/') === 0) { state.announcement = null; window.location.hash = ''; }
          else renderAnnouncements();
        });
      })
      .catch(function (e) { toast(e.message || 'Unable to delete announcement.', true); });
  }

  function publishAnnouncement() {
    var titleEl = root.querySelector('[data-pe-ann-title]');
    var bodyEl = root.querySelector('[data-pe-ann-body]');
    var catEl = root.querySelector('[data-pe-ann-category]');
    var pinEl = root.querySelector('[data-pe-ann-pin]');
    var title = titleEl ? titleEl.value.trim() : '';
    var message = bodyEl ? bodyEl.value.trim() : '';
    if (!title) { toast('Add a headline before publishing.', true); if (titleEl) titleEl.focus(); return; }
    if (!message) { toast('Add announcement details before publishing.', true); if (bodyEl) bodyEl.focus(); return; }
    var payload = {
      title: title,
      message: message,
      category: catEl ? catEl.value : 'general',
      audience: state.annAud || 'all',
      pinned: !!(pinEl && pinEl.checked)
    };
    var btn = root.querySelector('[data-pe-ann-publish]');
    if (btn) { btn.disabled = true; btn.setAttribute('aria-busy', 'true'); }
    api('/api/announcements', { method: 'POST', body: payload })
      .then(function () {
        toast('Announcement published.');
        state.annAud = 'all';
        state.annQ = '';
        state.annCat = 'all';
        return ensureAnnouncements(true).then(function () { renderAnnouncements(); });
      })
      .catch(function (e) {
        toast(e.message || 'Unable to publish announcement.', true);
        if (btn) { btn.disabled = false; btn.removeAttribute('aria-busy'); }
      });
  }

  function shareAnnouncement() {
    var r = state.announcement;
    if (!r) return;
    var text = (r.title || 'Announcement') + ' — ' + window.location.href;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast('Announcement link copied.'); })
        .catch(function () { toast('Copy failed. Please copy the address bar URL.'); });
    } else { toast('Copy the address bar URL to share this announcement.'); }
  }

  function publishFromComposer() {
    var d = state.draft || {};
    var title = String(d.title || '').trim();
    var body = String(d.body || '').trim();
    if (!title) { toast('Add a headline before publishing.', true); return; }
    if (!body) { toast('Add announcement details before publishing.', true); return; }
    api('/api/announcements', { method: 'POST', body: {
      title: title, message: body, category: d.category || 'general',
      audience: d.audience || 'all', pinned: !!d.pinned
    } }).then(function () {
      toast('Announcement published.');
      state.draft = null;
      window.location.href = 'principal-announcements.html';
    }).catch(function (e) { toast(e.message || 'Unable to publish announcement.', true); });
  }

  /* ── exports ──────────────────────────────────────────────────────── */
  PEZip.__inc = { filter: incFilter, tone: incTone, label: incStatusLabel };
  PEZip.__sr = { normalise: srNormalise, tone: srTone, label: srStatusLabel, categoryLabel: srCategoryLabel };
  PEZip.__ann = { filter: annFilter, categoryLabel: annCategoryLabel, audienceText: annAudienceText, isPinned: annIsPinned };
  PEZip.__helpers = { esc: esc, api: api, toast: toast, hydrate: hydrate, icon: icon, fmtDate: fmtDate, fmtDateTime: fmtDateTime, fmtTime: fmtTime, initialsOf: initialsOf, titleCase: titleCase, pagerHtml: pagerHtml, pageHead: pageHead, toIso: toIso, todayIso: todayIso };

  PEZip.state = state;
  PEZip.setRoot = function (r) { root = typeof r === 'string' ? document.querySelector(r) : r; };
  PEZip.getRoot = function () { return root; };
  PEZip.on = on;
  PEZip.emit = emit;
  PEZip.renderIncidentReports = renderIncidentReports;
  PEZip.renderIncidentDetail = renderIncidentDetail;
  PEZip.renderServiceRequests = renderServiceRequests;
  PEZip.renderServiceDetail = renderServiceDetail;
  PEZip.renderAnnouncements = renderAnnouncements;
  PEZip.renderAnnouncementDetail = renderAnnouncementDetail;
  PEZip.renderPublishAnnouncement = renderPublishAnnouncement;
  PEZip.setView = function (v) { currentView = v; };
  PEZip.getView = function () { return currentView; };
  PEZip.renderView = renderView;
})(window, document);
