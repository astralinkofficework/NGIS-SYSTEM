/* ═══════════════════════════════════════════════════════════════════════
   NGIS Student Portal — Academic Reports & Records (v2.0)
   Document library + on-demand viewer (PDF.js / image), no auto-preview.
   All records come from the authenticated student's published reports only.
   ═══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var LOCK_OWNER = 'sr-viewer';
  var state = {
    department: 'all',
    category: 'all',
    academicYear: 'all',
    search: '',
    allRecords: [],
    records: [],
    counts: { all: 0, monthly: 0, semester: 0, annual: 0 },
    student: null,
    activeEnrollment: null,
    selectedId: null,
    selectedRecord: null,
    loadingList: true,
    listError: null,
    loadingDoc: false,
    docError: null,
    docBlobUrl: null,
    docType: null,
    pdfDoc: null,
    pdfPage: 1,
    pdfTotalPages: 1,
    zoomMode: 'fit-width',
    scale: 1.0,
    viewerOpen: false,
    savedScrollY: 0
  };

  var els = {};

  /* ── helpers ────────────────────────────────────────────────────────── */
  function getAuthToken() {
    if (window.NGISAuth && typeof window.NGISAuth.getToken === 'function') {
      return window.NGISAuth.getToken() || 'mock-jwt-token-student';
    }
    try { return localStorage.getItem('ngis_token') || 'mock-jwt-token-student'; }
    catch (e) { return 'mock-jwt-token-student'; }
  }

  function esc(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function iconHtml(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') return window.NGIS.icon(name, size || 16);
    return '<span data-ngis-icon="' + esc(name) + '"></span>';
  }

  function hydrateIcons(root) {
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') window.NGIS.hydrateIcons(root || document);
  }

  function notify(message, kind) {
    if (typeof window.toast === 'function') { window.toast(message, kind || 'info'); return; }
    if (window.NGISUI && window.NGISUI.toast && typeof window.NGISUI.toast[kind || 'info'] === 'function') {
      window.NGISUI.toast[kind || 'info'](message);
    }
  }

  function fmtDate(iso) {
    if (!iso) return 'Published';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso);
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  }

  function fileExtLabel(rec) {
    var mime = (rec.fileType || '').toLowerCase();
    var fn = (rec.fileName || '').toLowerCase();
    if (mime.indexOf('pdf') !== -1 || fn.endsWith('.pdf')) return 'PDF';
    if (mime.indexOf('png') !== -1 || fn.endsWith('.png')) return 'PNG';
    if (mime.indexOf('webp') !== -1 || fn.endsWith('.webp')) return 'WEBP';
    return 'IMAGE';
  }

  function resolveInitialDeptFromUrl() {
    try {
      var params = new URLSearchParams(window.location.search || '');
      var raw = (params.get('dept') || params.get('department') || 'all').trim().toLowerCase();
      if (!raw) return 'all';
      if (raw.indexOf('khmer') !== -1 || raw === 'khm') return 'khmer';
      if (raw.indexOf('chinese') !== -1 || raw === 'zh') return 'chinese';
      if (raw.indexOf('english') !== -1 || raw === 'eng') return 'english';
      return raw;
    } catch (e) { return 'all'; }
  }

  /* Live main-class mount so the shared student-classes engine keeps the class
     label in sync everywhere — never a static Main Class substitute. */
  function classBindingHtml(fallback) {
    return '<span data-ngis-student-classes="' + esc(state.student && state.student.id || 'self') +
      '" data-main-compact>' + esc(fallback || 'Main class not assigned') + '</span>';
  }

  /* ── context line (compact; live class mount + enrollment meta) ── */
  function renderContextLine() {
    if (!els.contextLine) return;
    var enr = state.activeEnrollment || {};
    var parts = [];
    if (state.department === 'all') {
      parts.push('<span>All enrolled programs</span>');
      parts.push(classBindingHtml((state.student && state.student.mainClassLabel) || 'Main class not assigned'));
    } else {
      parts.push('<span>' + esc(enr.department || 'Enrolled program') + '</span>');
      parts.push(classBindingHtml(enr.gradeClass || 'Class enrollment unavailable'));
    }
    if (enr.academicYear && enr.academicYear !== 'Not recorded') {
      parts.push('<span>' + esc(enr.academicYear) + '</span>');
    }
    els.contextLine.innerHTML = parts.join('<span class="sr-context-sep" aria-hidden="true"> · </span>');
    if (window.NGISStudentClasses && typeof window.NGISStudentClasses.refresh === 'function') {
      window.NGISStudentClasses.refresh();
    }
  }

  /* ── client-side filtering (one fetch, consistent counts) ───────────── */
  function applyFilters() {
    var q = state.search.trim().toLowerCase();
    var yearMatches = state.allRecords.filter(function (r) {
      if (state.academicYear !== 'all' && (r.academicYear || '') !== state.academicYear) return false;
      if (!q) return true;
      return (r.title || '').toLowerCase().indexOf(q) !== -1 ||
             (r.reportingPeriod || '').toLowerCase().indexOf(q) !== -1 ||
             (r.fileName || '').toLowerCase().indexOf(q) !== -1;
    });
    state.counts = {
      all: yearMatches.length,
      monthly: yearMatches.filter(function (r) { return r.category === 'monthly'; }).length,
      semester: yearMatches.filter(function (r) { return r.category === 'semester'; }).length,
      annual: yearMatches.filter(function (r) { return r.category === 'annual'; }).length
    };
    state.records = state.category === 'all'
      ? yearMatches
      : yearMatches.filter(function (r) { return r.category === state.category; });
  }

  function renderYearOptions() {
    if (!els.yearSelect) return;
    var years = {};
    state.allRecords.forEach(function (r) { if (r.academicYear) years[r.academicYear] = true; });
    var list = Object.keys(years).sort().reverse();
    var html = '<option value="all">All Years</option>';
    list.forEach(function (y) {
      html += '<option value="' + esc(y) + '"' + (state.academicYear === y ? ' selected' : '') + '>' + esc(y) + '</option>';
    });
    els.yearSelect.innerHTML = html;
  }

  function renderCountsAndTabs() {
    if (els.countAll) els.countAll.textContent = '(' + state.counts.all + ')';
    if (els.countMonthly) els.countMonthly.textContent = '(' + state.counts.monthly + ')';
    if (els.countSemester) els.countSemester.textContent = '(' + state.counts.semester + ')';
    if (els.countAnnual) els.countAnnual.textContent = '(' + state.counts.annual + ')';
    if (els.countLabel) {
      els.countLabel.textContent = 'Showing ' + state.records.length + ' of ' +
        state.allRecords.length + ' records';
    }
    if (els.tabs) {
      Array.prototype.forEach.call(els.tabs.querySelectorAll('[data-category]'), function (btn) {
        var active = btn.getAttribute('data-category') === state.category;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-selected', active ? 'true' : 'false');
      });
    }
  }

  function groupByYear(records) {
    var groups = [];
    var byYear = {};
    records.forEach(function (r) {
      var year = r.academicYear || 'Academic year not recorded';
      if (!byYear[year]) { byYear[year] = { year: year, items: [] }; groups.push(byYear[year]); }
      byYear[year].items.push(r);
    });
    return groups;
  }

  /* ── header eyebrow + page actions ──────────────────────────────────── */
  function deptLabel() {
    if (state.department === 'all') return 'All enrolled programs';
    var enr = state.activeEnrollment || {};
    return enr.department || 'Enrolled program';
  }

  function renderEyebrow() {
    if (els.deptPill) els.deptPill.textContent = deptLabel();
    if (els.yearPill) {
      var hasYear = state.academicYear && state.academicYear !== 'all';
      els.yearPill.hidden = !hasYear;
      if (hasYear) els.yearPill.textContent = state.academicYear;
    }
    if (els.syncDot) els.syncDot.classList.toggle('is-busy', !!state.loadingList);
    if (els.syncStatus) {
      if (state.loadingList) els.syncStatus.textContent = 'Syncing records…';
      else if (state.listError) els.syncStatus.textContent = 'Sync failed';
      else {
        var n = state.allRecords.length;
        els.syncStatus.textContent = n + ' record' + (n === 1 ? '' : 's') + ' synced';
      }
    }
  }

  function resetFilters() {
    state.search = '';
    state.academicYear = 'all';
    state.category = 'all';
    if (els.searchInput) els.searchInput.value = '';
    if (els.searchClear) els.searchClear.hidden = true;
    if (els.yearSelect) els.yearSelect.value = 'all';
    applyFilters();
    renderEyebrow();
    renderCountsAndTabs();
    renderRecordsList();
  }

  function renderRecordsList() {
    if (!els.recordsList) return;

    if (state.loadingList) {
      els.recordsList.innerHTML =
        '<div class="sr-skeleton-card">' + [1, 2, 3, 4].map(function () {
          return '<div class="sr-skeleton-row">' +
            '<div class="sr-skeleton-line" style="width:38px;height:38px;flex:0 0 38px;border-radius:9px;"></div>' +
            '<div style="flex:1;display:flex;flex-direction:column;gap:7px;">' +
              '<div class="sr-skeleton-line" style="width:58%;height:14px;"></div>' +
              '<div class="sr-skeleton-line" style="width:34%;height:11px;"></div>' +
            '</div>' +
            '<div class="sr-skeleton-line" style="width:104px;height:34px;flex:0 0 104px;border-radius:8px;"></div>' +
          '</div>';
        }).join('') + '</div>';
      return;
    }

    if (state.listError) {
      els.recordsList.innerHTML =
        '<div class="sr-state-box">' +
          '<div class="sr-state-icon">' + iconHtml('warning', 28) + '</div>' +
          '<p class="sr-state-title">Unable to load academic records</p>' +
          '<p class="sr-state-sub">' + esc(state.listError) + '</p>' +
          '<button type="button" class="sr-state-action" id="srRetryList">' +
            iconHtml('refresh', 16) + '<span>Try again</span>' +
          '</button>' +
        '</div>';
      hydrateIcons(els.recordsList);
      var retry = document.getElementById('srRetryList');
      if (retry) retry.addEventListener('click', loadReports);
      return;
    }

    if (!state.records.length) {
      var filtered = Boolean(state.search.trim()) || state.academicYear !== 'all' || state.category !== 'all';
      els.recordsList.innerHTML =
        '<div class="sr-state-box" data-empty-state="reports">' +
          '<div class="sr-state-icon">' + iconHtml('documents', 28) + '</div>' +
          '<p class="sr-state-title">' + (filtered ? 'No matching reports.' : 'No reports published yet.') + '</p>' +
          '<p class="sr-state-sub">' + (filtered
            ? 'Try a different title, reporting period, year, or category.'
            : 'Report cards appear here once your teachers publish them for the selected program.') +
          '</p>' +
          (filtered
            ? '<button type="button" class="sr-state-action" id="srResetFilters">' +
                iconHtml('refresh', 16) + '<span>Reset filters</span></button>'
            : '') +
        '</div>';
      hydrateIcons(els.recordsList);
      var reset = document.getElementById('srResetFilters');
      if (reset) reset.addEventListener('click', resetFilters);
      return;
    }

    var html = '<div class="st-sr-rows">';
    state.records.forEach(function (r) {
      var isPdf = fileExtLabel(r) === 'PDF';
      var statusText = r.verified ? 'Verified & Uploaded' : (r.status || 'Published');
      var periodTitle = r.reportingPeriod || r.title;
      var periodSub = r.reportingPeriod && r.reportingPeriod !== r.title ? r.title : (r.term || r.academicYear || '');
      var note = r.notes || (r.uploadedBy ? 'Uploaded by ' + r.uploadedBy : 'Official school record');
      html +=
        '<div class="sr-doc-row st-sr-row' + (state.selectedId === r.id ? ' is-open' : '') + '"' +
          ' data-record-id="' + esc(r.id) + '" role="button" tabindex="0"' +
          ' aria-label="Open ' + esc(r.title) + '">' +
          '<div class="st-sr-cell st-sr-cell-period">' +
            '<span class="st-sr-doc-icon" aria-hidden="true">' + iconHtml(isPdf ? 'documents' : 'view', 20) + '</span>' +
            '<div class="st-sr-period-text">' +
              '<span class="st-sr-period-title">' + esc(periodTitle) + '</span>' +
              '<span class="st-sr-period-sub">' + esc(periodSub) + '</span>' +
            '</div>' +
          '</div>' +
          '<div class="st-sr-cell st-sr-cell-status">' +
            '<span class="st-sr-status-pill"><i class="st-sr-status-dot" aria-hidden="true"></i>' + esc(statusText) + '</span>' +
            '<span class="st-sr-status-date">' + esc(fmtDate(r.publishedAt || r.uploadedAt)) + '</span>' +
          '</div>' +
          '<div class="st-sr-cell st-sr-cell-note">' + esc(note) + '</div>' +
          '<div class="st-sr-cell st-sr-cell-action">' +
            '<button type="button" class="st-sr-view-btn" data-record-id="' + esc(r.id) + '">' +
              iconHtml('view', 16) + '<span>View Card</span>' +
            '</button>' +
          '</div>' +
        '</div>';
    });
    html += '</div>';
    els.recordsList.innerHTML = html;
    hydrateIcons(els.recordsList);
  }

  /* ── viewer ─────────────────────────────────────────────────────────── */
  function lockBackground() {
    document.body.classList.add('sr-viewer-active');
    if (window.NGIS_SCROLL_LOCK) window.NGIS_SCROLL_LOCK.acquire(LOCK_OWNER);
    else document.body.style.overflow = 'hidden';
  }

  function unlockBackground() {
    document.body.classList.remove('sr-viewer-active');
    if (window.NGIS_SCROLL_LOCK) window.NGIS_SCROLL_LOCK.release(LOCK_OWNER);
    else document.body.style.overflow = '';
  }

  function openViewer() {
    if (!els.viewer || state.viewerOpen) return;
    state.savedScrollY = window.scrollY || window.pageYOffset || 0;
    state.viewerOpen = true;
    if (els.backdrop) {
      els.backdrop.hidden = false;
      // layout.js global dialog helper may have left these behind on a prior close.
      els.backdrop.classList.remove('hidden', 'show', 'open', 'active');
    }
    els.viewer.hidden = false;
    els.viewer.classList.remove('hidden', 'show', 'open', 'active');
    els.viewer.style.display = '';
    lockBackground();
    // next frame: allow CSS transition to run from the hidden state
    requestAnimationFrame(function () {
      if (els.backdrop) els.backdrop.classList.add('is-visible');
      els.viewer.classList.add('is-open');
      if (els.viewerClose) els.viewerClose.focus();
    });
  }

  function closeViewer() {
    if (!els.viewer || !state.viewerOpen) return;
    state.viewerOpen = false;
    els.viewer.classList.remove('is-open');
    if (els.backdrop) els.backdrop.classList.remove('is-visible');
    revokeDocBlob();
    state.selectedId = null;
    state.selectedRecord = null;
    state.docType = null;
    state.pdfDoc = null;
    state.docError = null;
    if (els.canvasStage) els.canvasStage.innerHTML = '';
    renderRecordsList();
    var finish = function () {
      els.viewer.hidden = true;
      if (els.backdrop) els.backdrop.hidden = true;
      unlockBackground();
      window.scrollTo(0, state.savedScrollY);
      var row = els.recordsList && els.recordsList.querySelector('.sr-doc-row');
      if (row) row.focus({ preventScroll: true });
    };
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) finish(); else setTimeout(finish, 220);
  }

  function updateViewerHeader() {
    var rec = state.selectedRecord;
    if (!rec) return;
    if (els.viewerTitle) els.viewerTitle.textContent = rec.title || rec.fileName;
    if (els.viewerMeta) {
      var bits = [rec.departmentLabel || 'Academic report',
                  (rec.reportingPeriod || rec.academicYear || ''),
                  'Published ' + fmtDate(rec.publishedAt || rec.uploadedAt),
                  fileExtLabel(rec) + (rec.fileSize ? ' · ' + rec.fileSize : '')];
      els.viewerMeta.textContent = bits.filter(Boolean).join(' · ');
    }
    if (els.viewerDownload) els.viewerDownload.disabled = false;
    if (els.viewerPrint) els.viewerPrint.disabled = false;
  }

  function renderViewerState(kind, message) {
    if (!els.canvasStage) return;
    var icon = kind === 'error' ? 'warning' : 'documents';
    var title = kind === 'loading' ? 'Loading document…' : (message || 'This document could not be loaded.');
    if (kind === 'loading') {
      els.canvasStage.innerHTML =
        '<div class="sr-skeleton-page" aria-label="Loading academic report">' +
          '<div class="sr-skeleton-line" style="width:55%;height:18px;"></div>' +
          '<div class="sr-skeleton-line" style="width:100%;height:420px;margin-top:12px;"></div>' +
        '</div>';
      return;
    }
    els.canvasStage.innerHTML =
      '<div class="sr-state-box" data-viewer-state="' + esc(kind) + '">' +
        '<div class="sr-state-icon">' + iconHtml(icon, 30) + '</div>' +
        '<p class="sr-state-title">' + esc(title) + '</p>' +
        (kind === 'error' ? '<button type="button" class="sr-tool-btn" id="srRetryDoc">Try again</button>' : '') +
      '</div>';
    hydrateIcons(els.canvasStage);
    var btn = document.getElementById('srRetryDoc');
    if (btn && state.selectedRecord) btn.addEventListener('click', function () { loadDocument(state.selectedRecord); });
  }

  function revokeDocBlob() {
    if (state.docBlobUrl) { URL.revokeObjectURL(state.docBlobUrl); state.docBlobUrl = null; }
  }

  function updateToolbarControls() {
    if (!els.viewerToolbar) return;
    var isPdf = state.docType === 'pdf';
    var multiPage = isPdf && state.pdfTotalPages > 1;
    els.viewerToolbar.hidden = !isPdf && state.docType !== 'image';
    if (els.pdfPageControls) els.pdfPageControls.hidden = !multiPage;
    if (els.pageIndicator) els.pageIndicator.textContent = 'Page ' + state.pdfPage + ' / ' + state.pdfTotalPages;
    if (els.prevPageBtn) els.prevPageBtn.disabled = !multiPage || state.pdfPage <= 1;
    if (els.nextPageBtn) els.nextPageBtn.disabled = !multiPage || state.pdfPage >= state.pdfTotalPages;
    if (els.zoomReadout) els.zoomReadout.textContent = Math.round(state.scale * 100) + '%';
  }

  async function renderPdfCurrentPage() {
    if (!state.pdfDoc || !els.canvasStage) return;
    try {
      var page = await state.pdfDoc.getPage(state.pdfPage);
      var stageW = Math.max(260, els.canvasStage.clientWidth - 36);
      var stageH = Math.max(320, els.canvasStage.clientHeight - 36);
      var baseVp = page.getViewport({ scale: 1.0 });
      if (state.zoomMode === 'fit-width') {
        state.scale = Math.max(0.4, Math.min(2.5, stageW / baseVp.width));
      }
      var cssVp = page.getViewport({ scale: state.scale });
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      var renderVp = page.getViewport({ scale: state.scale * dpr });
      els.canvasStage.innerHTML = '<canvas id="srPdfCanvas" class="sr-pdf-canvas"></canvas>';
      var canvas = document.getElementById('srPdfCanvas');
      canvas.width = Math.floor(renderVp.width);
      canvas.height = Math.floor(renderVp.height);
      canvas.style.width = Math.floor(cssVp.width) + 'px';
      canvas.style.height = Math.floor(cssVp.height) + 'px';
      await page.render({ canvasContext: canvas.getContext('2d'), viewport: renderVp }).promise;
      updateToolbarControls();
    } catch (err) {
      renderViewerState('error', 'Unable to render this PDF page.');
    }
  }

  function renderImageDocument() {
    if (!els.canvasStage || !state.docBlobUrl) return;
    els.canvasStage.innerHTML =
      '<img id="srReportImage" class="sr-report-image" src="' + state.docBlobUrl +
      '" alt="' + esc((state.selectedRecord && state.selectedRecord.title) || 'Academic report') + '">';
    var img = document.getElementById('srReportImage');
    if (!img) return;
    img.onload = function () {
      var natW = img.naturalWidth || 900;
      var stageW = Math.max(260, els.canvasStage.clientWidth - 36);
      if (state.zoomMode === 'fit-width') state.scale = Math.max(0.25, Math.min(2.5, stageW / natW));
      img.style.width = Math.max(180, Math.round(natW * state.scale)) + 'px';
      updateToolbarControls();
    };
    img.onerror = function () { renderViewerState('error', 'This image could not be read.'); };
  }

  async function loadDocument(rec) {
    if (!rec) return;
    state.selectedId = rec.id;
    state.selectedRecord = rec;
    state.loadingDoc = true;
    state.docError = null;
    state.pdfDoc = null;
    state.pdfPage = 1;
    state.pdfTotalPages = 1;
    state.zoomMode = 'fit-width';
    state.scale = 1.0;
    revokeDocBlob();
    renderRecordsList();
    updateViewerHeader();
    renderViewerState('loading');
    openViewer();

    try {
      var viewUrl = rec.viewUrl || ('/api/academic/transcripts/view/' + encodeURIComponent(rec.id));
      var res = await fetch(viewUrl, { headers: { 'Authorization': 'Bearer ' + getAuthToken() } });
      if (!res.ok) {
        var msg = 'HTTP ' + res.status;
        try { var j = await res.json(); if (j && j.error && j.error.message) msg = j.error.message; } catch (e) {}
        throw new Error(msg);
      }
      state.loadingDoc = false;
      if (fileExtLabel(rec) === 'PDF') {
        var buf = await res.arrayBuffer();
        state.docBlobUrl = URL.createObjectURL(new Blob([buf], { type: 'application/pdf' }));
        state.docType = 'pdf';
        if (window.pdfjsLib) {
          window.pdfjsLib.GlobalWorkerOptions.workerSrc = '../../assets/vendor/pdfjs/pdf.worker.min.js';
          state.pdfDoc = await window.pdfjsLib.getDocument({ data: buf }).promise;
          state.pdfTotalPages = state.pdfDoc.numPages || 1;
          await renderPdfCurrentPage();
        } else {
          els.canvasStage.innerHTML = '<iframe src="' + state.docBlobUrl + '" title="' + esc(rec.title) + '"></iframe>';
          updateToolbarControls();
        }
      } else {
        state.docBlobUrl = URL.createObjectURL(await res.blob());
        state.docType = 'image';
        renderImageDocument();
      }
    } catch (err) {
      state.loadingDoc = false;
      renderViewerState('error', err && err.message ? err.message : 'Unable to retrieve this document.');
    }
  }

  async function downloadRecord(rec) {
    if (!rec) return;
    try {
      var url = rec.downloadUrl || ('/api/academic/transcripts/download/' + encodeURIComponent(rec.id));
      var res = await fetch(url, { headers: { 'Authorization': 'Bearer ' + getAuthToken() } });
      if (!res.ok) throw new Error('Download failed (' + res.status + ')');
      var blobUrl = URL.createObjectURL(await res.blob());
      var a = document.createElement('a');
      a.href = blobUrl;
      a.download = rec.fileName || (rec.title || 'academic_report').replace(/\s+/g, '_') + '.pdf';
      document.body.appendChild(a); a.click(); document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(blobUrl); }, 1200);
      notify('Downloading ' + (rec.fileName || rec.title), 'success');
    } catch (err) {
      notify(err.message || 'Unable to download document.', 'error');
    }
  }

  async function downloadAll() {
    if (state.loadingList || !state.records.length) return;
    var items = state.records.slice();
    notify('Preparing ' + items.length + ' report' + (items.length === 1 ? '' : 's') + '…', 'info');
    for (var i = 0; i < items.length; i++) {
      await downloadRecord(items[i]);
      if (i < items.length - 1) await new Promise(function (r) { setTimeout(r, 350); });
    }
  }

  function printDocument() {
    if (!state.selectedRecord || !state.docBlobUrl) return;
    var win = window.open(state.docBlobUrl, '_blank');
    if (win) setTimeout(function () { try { win.print(); } catch (e) {} }, 450);
    else window.print();
  }

  /* ── data ───────────────────────────────────────────────────────────── */
  async function loadReports() {
    state.loadingList = true;
    state.listError = null;
    if (els.syncBtn) els.syncBtn.disabled = true;
    renderRecordsList();
    renderEyebrow();
    try {
      // Fetch the department's full published set once; filter client-side so
      // category counts always agree with the selected year and search query.
      var params = new URLSearchParams();
      if (state.department !== 'all') params.set('dept', state.department);
      var res = await fetch('/api/student/academic-reports?' + params.toString(), {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      var json = await res.json();
      if (!res.ok || !json.success) throw new Error((json && json.error && json.error.message) || 'Failed to load academic reports');
      state.loadingList = false;
      state.allRecords = Array.isArray(json.data) ? json.data : [];
      state.student = json.student || null;
      state.activeEnrollment = json.activeEnrollment || null;
      renderYearOptions();
      applyFilters();
      renderContextLine();
      renderCountsAndTabs();
      renderRecordsList();
      renderEyebrow();
      if (els.syncBtn) els.syncBtn.disabled = false;
      if (window.NGIS_MOTION && typeof window.NGIS_MOTION.initSlidingTabs === 'function' && els.tabs) {
        window.NGIS_MOTION.initSlidingTabs(els.tabs);
      }
    } catch (err) {
      state.loadingList = false;
      state.listError = err && err.message ? err.message : 'Network error loading records.';
      renderRecordsList();
      renderEyebrow();
      if (els.syncBtn) els.syncBtn.disabled = false;
    }
  }

  /* ── events ─────────────────────────────────────────────────────────── */
  function wireEvents() {
    if (els.tabs) {
      els.tabs.addEventListener('click', function (e) {
        var btn = e.target.closest('[data-category]');
        if (!btn) return;
        var next = btn.getAttribute('data-category') || 'all';
        if (next === state.category) return;
        state.category = next;
        applyFilters();
        renderCountsAndTabs();
        renderRecordsList();
      });
    }

    if (els.syncBtn) {
      els.syncBtn.addEventListener('click', function () {
        if (state.loadingList) return;
        loadReports();
      });
    }
    if (els.downloadAllBtn) {
      els.downloadAllBtn.addEventListener('click', function () {
        if (state.loadingList) return;
        downloadAll();
      });
    }

    if (els.yearSelect) {
      els.yearSelect.addEventListener('change', function () {
        state.academicYear = els.yearSelect.value || 'all';
        applyFilters();
        renderEyebrow();
        renderCountsAndTabs();
        renderRecordsList();
      });
    }

    if (els.searchInput) {
      var timer = null;
      els.searchInput.addEventListener('input', function () {
        if (els.searchClear) els.searchClear.hidden = !els.searchInput.value;
        clearTimeout(timer);
        timer = setTimeout(function () {
          state.search = els.searchInput.value.trim();
          applyFilters();
          renderCountsAndTabs();
          renderRecordsList();
        }, 160);
      });
    }
    if (els.searchClear) {
      els.searchClear.addEventListener('click', function () {
        els.searchInput.value = '';
        els.searchClear.hidden = true;
        state.search = '';
        applyFilters();
        renderCountsAndTabs();
        renderRecordsList();
        els.searchInput.focus();
      });
    }

    if (els.recordsList) {
      els.recordsList.addEventListener('click', function (e) {
        var row = e.target.closest('.sr-doc-row');
        if (!row) return;
        var rec = state.records.find(function (r) { return r.id === row.getAttribute('data-record-id'); });
        if (rec) loadDocument(rec);
      });
      els.recordsList.addEventListener('keydown', function (e) {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        var row = e.target.closest('.st-sr-row');
        if (!row) return;
        e.preventDefault();
        row.click();
      });
    }

    // Stop propagation so layout.js's delegated modal-close handler does not
    // also add a `hidden` class to this viewer (it would survive the next open).
    function dismiss(e) {
      if (e) { e.preventDefault(); e.stopPropagation(); }
      closeViewer();
    }
    if (els.viewerClose) els.viewerClose.addEventListener('click', dismiss);
    if (els.viewerBack) els.viewerBack.addEventListener('click', dismiss);
    if (els.backdrop) els.backdrop.addEventListener('click', dismiss);
    if (els.viewerDownload) els.viewerDownload.addEventListener('click', function () {
      if (state.selectedRecord) downloadRecord(state.selectedRecord);
    });
    if (els.viewerPrint) els.viewerPrint.addEventListener('click', printDocument);

    if (els.prevPageBtn) els.prevPageBtn.addEventListener('click', function () {
      if (state.pdfDoc && state.pdfPage > 1) { state.pdfPage--; renderPdfCurrentPage(); }
    });
    if (els.nextPageBtn) els.nextPageBtn.addEventListener('click', function () {
      if (state.pdfDoc && state.pdfPage < state.pdfTotalPages) { state.pdfPage++; renderPdfCurrentPage(); }
    });
    function applyZoom(delta) {
      state.zoomMode = 'custom';
      state.scale = Math.max(0.4, Math.min(2.5, +(state.scale + delta).toFixed(2)));
      if (state.docType === 'pdf') renderPdfCurrentPage();
      else if (state.docType === 'image') {
        var img = document.getElementById('srReportImage');
        if (img && img.naturalWidth) {
          img.style.width = Math.max(180, Math.round(img.naturalWidth * state.scale)) + 'px';
          updateToolbarControls();
        }
      }
    }
    if (els.zoomInBtn) els.zoomInBtn.addEventListener('click', function () { applyZoom(0.15); });
    if (els.zoomOutBtn) els.zoomOutBtn.addEventListener('click', function () { applyZoom(-0.15); });
    if (els.fitWidthBtn) els.fitWidthBtn.addEventListener('click', function () {
      state.zoomMode = 'fit-width';
      if (state.docType === 'pdf') renderPdfCurrentPage();
      else if (state.docType === 'image') renderImageDocument();
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && state.viewerOpen) { e.preventDefault(); closeViewer(); }
    });

    var resizeTimer = null;
    window.addEventListener('resize', function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () {
        if (state.viewerOpen && state.docType === 'pdf' && state.pdfDoc && state.zoomMode !== 'custom') renderPdfCurrentPage();
      }, 180);
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    els = {
      contextLine: document.getElementById('srContextLine'),
      deptPill: document.getElementById('srDeptPill'),
      yearPill: document.getElementById('srYearPill'),
      syncDot: document.getElementById('srSyncDot'),
      syncStatus: document.getElementById('srSyncStatus'),
      syncBtn: document.getElementById('srSyncBtn'),
      downloadAllBtn: document.getElementById('srDownloadAllBtn'),
      yearSelect: document.getElementById('srYearSelect'),
      searchInput: document.getElementById('srSearchInput'),
      searchClear: document.getElementById('srSearchClear'),
      tabs: document.getElementById('srTabs'),
      countLabel: document.getElementById('srCountLabel'),
      countAll: document.getElementById('countAll'),
      countMonthly: document.getElementById('countMonthly'),
      countSemester: document.getElementById('countSemester'),
      countAnnual: document.getElementById('countAnnual'),
      recordsList: document.getElementById('srRecordsList'),
      viewer: document.getElementById('srViewer'),
      backdrop: document.getElementById('srViewerBackdrop'),
      viewerBack: document.getElementById('srViewerBack'),
      viewerClose: document.getElementById('srViewerClose'),
      viewerDownload: document.getElementById('srViewerDownload'),
      viewerPrint: document.getElementById('srViewerPrint'),
      viewerTitle: document.getElementById('srViewerTitle'),
      viewerMeta: document.getElementById('srViewerMeta'),
      viewerToolbar: document.getElementById('srViewerToolbar'),
      pdfPageControls: document.getElementById('srPdfPageControls'),
      prevPageBtn: document.getElementById('srPrevPageBtn'),
      nextPageBtn: document.getElementById('srNextPageBtn'),
      pageIndicator: document.getElementById('srPageIndicator'),
      zoomInBtn: document.getElementById('srZoomInBtn'),
      zoomOutBtn: document.getElementById('srZoomOutBtn'),
      zoomReadout: document.getElementById('srZoomReadout'),
      fitWidthBtn: document.getElementById('srFitWidthBtn'),
      canvasStage: document.getElementById('srCanvasStage')
    };
    state.department = resolveInitialDeptFromUrl();
    hydrateIcons(document);
    wireEvents();
    loadReports();
  });
})();
