(function(){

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
        api('/api/service-requests/' + encodeURIComponent(r2.id)).then(function (j) {
          state.srRequest = (j && (j.data || j.request)) || j;
          renderServiceDetail();
        }).catch(function () { state.srRequest = null; renderServiceDetail(); });
        return;
      }
      ensureServices().then(function () {
        if (readRoute(view).detail) return;
        renderServiceRequests();
      });
      return;
    }
    if (view === 'announcements') {
      var r3 = readRoute(view);
      if (r3.detail) {
        if (state.announcement && String(state.announcement.id) === String(r3.id)) { renderAnnouncementDetail(); return; }
        api('/api/announcements/' + encodeURIComponent(r3.id)).then(function (j) {
          state.announcement = (j && (j.data || j.announcement)) || j;
          renderAnnouncementDetail();
        }).catch(function () { state.announcement = null; renderAnnouncementDetail(); });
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
    // Fallback: first item action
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
      if (d.peIncTab) { state.incTab = d.peIncTab; state.incPage = 1; scrollToList(); renderIncidentReports(); return; }
      if (d.peIncPriority) {
        var p = String(d.peIncPriority).split('|');
        // The strip opens the list filtered to high/urgent: pick "all" + set pri via a sentinel
        state.incTab = 'all'; state.incPage = 1;
        state.incPri = 'urgent';
        scrollToList(); renderIncidentReports(); return;
      }
      if (t.hasAttribute('data-pe-inc-reset')) {
        state.incQ = ''; state.incCat = 'all'; state.incPri = 'all'; state.incCam = 'all'; state.incTab = 'all'; state.incPage = 1;
        renderIncidentReports(); return;
      }
      if (d.peIncRefresh !== undefined) {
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
      if (d.peSrTab) { state.srTab = d.peSrTab; state.srPage = 1; scrollToList(); renderServiceRequests(); return; }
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
          if (window.location.hash.indexOf('#detail/') === 0) { renderView('services', { fromHash: true }); }
          else renderServiceRequests();
          toast('Service requests reloaded.');
        });
        return;
      }
      if (d.peSrCorrect) { serviceCorrection(d.peSrCorrect); return; }
      if (d.peSrNote) { serviceNote(d.peSrNote); return; }

      /* ── announcements ─────────────────────────────────────────── */
      if (d.peAnnCat) { state.annCat = d.peAnnCat; renderAnnouncements(); return; }
      if (d.peAnnAud) {
        state.annAud = d.peAnnAud;
        root.querySelectorAll('[data-pe-ann-aud]').forEach(function (b) {
          var on = b.getAttribute('data-pe-ann-aud') === state.annAud;
          b.classList.toggle('is-active', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        return;
      }
      if (d.peAnnOpen) { window.location.hash = '#detail/' + encodeURIComponent(d.peAnnOpen); return; }
      if (d.peAnnDel) { deleteAnnouncement(d.peAnnDel); return; }
      if (d.peAnnPublish !== undefined) { publishAnnouncement(); return; }
      if (t.hasAttribute('data-pe-ann-back')) {
        if (mountView === 'publish') { window.location.href = 'principal-announcements.html'; return; }
        window.location.hash = ''; return;
      }
      if (d.peAnnShare) { shareAnnouncement(); return; }
      if (d.peAnnEdit) { window.location.href = 'principal-announcements.html#publish'; return; }

      /* ── publish composer ──────────────────────────────────────── */
      if (d.pePubAud) {
        state.draft = state.draft || {};
        state.draft.audience = d.pePubAud;
        root.querySelectorAll('[data-pe-pub-aud]').forEach(function (b) {
          b.classList.toggle('is-active', b.getAttribute('data-pe-pub-aud') === state.draft.audience);
        });
        return;
      }
      if (t.hasAttribute('data-pe-pub-back') || t.hasAttribute('data-pe-pub-cancel')) {
        window.location.href = 'principal-announcements.html'; return;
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

      if (d.peAnnCategory !== undefined) { state.annPubCat = t.value; if (state.annAud) state.annAud = state.annAud; return; }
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
      var inp = root.querySelector('[data-pe-inc-q]'); if (inp) { inp.focus(); try { inp.setSelectionRange(pos, pos); } catch (e) {} }
    }, 220);
    var srSearch = debounce(function (val, pos) {
      state.srQ = val; state.srPage = 1;
      renderServiceRequests();
      var inp = root.querySelector('[data-pe-sr-q]'); if (inp) { inp.focus(); try { inp.setSelectionRange(pos, pos); } catch (e) {} }
    }, 220);
    var annSearch = debounce(function (val, pos) {
      state.annQ = val;
      renderAnnouncements();
      var inp = root.querySelector('[data-pe-ann-q]'); if (inp) { inp.focus(); try { inp.setSelectionRange(pos, pos); } catch (e) {} }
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
    var ep = map[kind]; if (!ep) return;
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
          if (isDetail) { renderView('incidents', { fromHash: true }); }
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
})(window, document);
})();
