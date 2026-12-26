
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
