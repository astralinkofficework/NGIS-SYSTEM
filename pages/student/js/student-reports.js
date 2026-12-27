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
    savedScrollY: 0,
    page: 1,
    pageSize: 3,
    fsOpen: false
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
    var years = {};
    state.allRecords.forEach(function (r) { if (r.academicYear) years[r.academicYear] = true; });
    var list = Object.keys(years).sort().reverse();
    var html = '<option value="all">All Years</option>';
    list.forEach(function (y) {
      html += '<option value="' + esc(y) + '"' + (state.academicYear === y ? ' selected' : '') + '>' + esc(y) + '</option>';
    });
    [els.yearSelect, els.yearSelectM].forEach(function (sel) { if (sel) sel.innerHTML = html; });
  }

  function activePageSize() {
    return window.innerWidth >= 1024 ? state.pageSize : 0;
  }

  function pageSlice() {
    var size = activePageSize();
    if (!size) return state.records;
    var totalPages = Math.max(1, Math.ceil(state.records.length / size));
    if (state.page > totalPages) state.page = totalPages;
    var start = (state.page - 1) * size;
    return state.records.slice(start, start + size);
  }

  function renderCountsAndTabs() {
    Object.keys(state.counts).forEach(function (key) {
      document.querySelectorAll('[data-count-for="' + key + '"]').forEach(function (el) {
        el.textContent = String(state.counts[key]);
      });
    });
    if (els.countLabel) {
      els.countLabel.textContent = 'Showing ' + state.records.length + ' of ' +
        state.allRecords.length + ' records';
    }
    [els.tabsDesktop, els.tabsMobile].forEach(function (root) {
      if (!root) return;
      Array.prototype.forEach.call(root.querySelectorAll('[data-category]'), function (btn) {
        var active = btn.getAttribute('data-category') === state.category;
        btn.classList.toggle('is-active', active);
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-selected', active ? 'true' : 'false');
      });
    });
    var size = activePageSize();
    var totalPages = size ? Math.max(1, Math.ceil(state.records.length / size)) : 1;
    if (state.page > totalPages) state.page = totalPages;
    if (els.pageInfo) els.pageInfo.textContent = 'Page ' + state.page + ' of ' + totalPages;
    if (els.prevPage) els.prevPage.disabled = state.page <= 1;
    if (els.nextPage) els.nextPage.disabled = state.page >= totalPages;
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
    state.page = 1;
    if (els.searchInput) els.searchInput.value = '';
    if (els.searchInputM) els.searchInputM.value = '';
    if (els.searchClear) els.searchClear.hidden = true;
    if (els.yearSelect) els.yearSelect.value = 'all';
    if (els.yearSelectM) els.yearSelectM.value = 'all';
    applyFilters();
    renderEyebrow();
    renderCountsAndTabs();
    renderRecordsList();
  }

  function renderRecordsList() {
    if (!els.recordsList) return;

    if (state.loadingList) {
      els.recordsList.innerHTML =
        '<div class="gr-skeleton-card">' + [1, 2, 3].map(function () {
          return '<div class="gr-skeleton-row">' +
            '<div class="gr-skeleton-line" style="width:70%;height:20px;"></div>' +
            '<div class="gr-skeleton-line" style="width:44%;height:14px;"></div>' +
            '<div class="gr-skeleton-line" style="width:100%;height:60px;"></div>' +
            '<div class="gr-skeleton-line" style="width:100%;height:42px;"></div>' +
          '</div>';
        }).join('') + '</div>';
      return;
    }

    if (state.listError) {
      els.recordsList.innerHTML =
        '<div class="gr-empty">' +
          '<span aria-hidden="true">' + iconHtml('warning', 36) + '</span>' +
          '<p class="gr-empty-title">Unable to load academic records</p>' +
          '<p class="gr-empty-sub">' + esc(state.listError) + '</p>' +
          '<button type="button" class="gr-empty-action" id="srRetryList">' +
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
        '<div class="gr-empty" data-empty-state="reports">' +
          '<span aria-hidden="true">' + iconHtml('folder_open', 36) + '</span>' +
          '<p class="gr-empty-title">' + (filtered ? 'No reports found' : 'No reports published yet.') + '</p>' +
          '<p class="gr-empty-sub">' + (filtered
            ? 'Try adjusting your search or filter selection.'
            : 'Report cards appear here once your teachers publish them for the selected program.') +
          '</p>' +
          (filtered
            ? '<button type="button" class="gr-empty-action" id="srResetFilters">' +
                iconHtml('refresh', 16) + '<span>Reset filters</span></button>'
            : '') +
        '</div>';
      hydrateIcons(els.recordsList);
      var reset = document.getElementById('srResetFilters');
      if (reset) reset.addEventListener('click', resetFilters);
      return;
    }

    var html = '';
    pageSlice().forEach(function (r) {
      var periodTitle = r.reportingPeriod || r.title;
      var periodSub = r.reportingPeriod && r.reportingPeriod !== r.title ? r.title : (r.term || r.academicYear || '');
      var note = r.notes || (r.uploadedBy ? 'Uploaded by ' + r.uploadedBy : 'Official school record');
      html +=
        '<article class="gr-report-card"' +
          ' data-record-id="' + esc(r.id) + '" role="button" tabindex="0"' +
          ' aria-label="Open ' + esc(r.title) + '">' +
          '<div class="gr-card-top">' +
            '<span class="gr-card-date">' + esc(fmtDate(r.publishedAt || r.uploadedAt)) + '</span>' +
          '</div>' +
          '<div class="gr-card-titles">' +
            '<h2 class="gr-card-title">' + esc(periodTitle) + '</h2>' +
            '<p class="gr-card-sub">' + esc(periodSub) + '</p>' +
          '</div>' +
          '<div class="gr-feedback">' +
            '<span class="gr-feedback-label">Teacher Feedback</span>' +
            '<p class="gr-feedback-text">' + esc(note) + '</p>' +
          '</div>' +
          '<button type="button" class="gr-view-btn" data-record-id="' + esc(r.id) + '">' +
            iconHtml('view', 18) + '<span>View Card</span>' +
          '</button>' +
        '</article>';
    });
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

  function openFullscreen() {
    if (!els.fsModal || state.fsOpen || !state.viewerOpen) return;
    state.fsOpen = true;
    els.fsModal.hidden = false;
    if (els.fsStage) els.fsStage.appendChild(els.canvasStage);
    if (state.docType === 'pdf' && state.pdfDoc) renderPdfCurrentPage();
    else if (state.docType === 'image') renderImageDocument();
    if (els.fsClose) els.fsClose.focus();
  }

  function closeFullscreen() {
    if (!els.fsModal || !state.fsOpen) return;
    state.fsOpen = false;
    els.fsModal.hidden = true;
    if (els.previewFrame) els.previewFrame.insertBefore(els.canvasStage, els.previewFrame.firstChild);
    if (state.docType === 'pdf' && state.pdfDoc) renderPdfCurrentPage();
    else if (state.docType === 'image') renderImageDocument();
  }

  function closeViewer() {
    if (!els.viewer || !state.viewerOpen) return;
    closeFullscreen();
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
      var row = els.recordsList && els.recordsList.querySelector('.gr-report-card');
      if (row) row.focus({ preventScroll: true });
    };
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) finish(); else setTimeout(finish, 220);
  }

  function initialsOf(name) {
    var words = String(name || '').replace(/^(Dr\.?|Ms\.?|Mr\.?|Mrs\.?|Prof\.?)\s+/i, '')
      .trim().split(/\s+/).filter(Boolean);
    if (!words.length) return 'NG';
    return (words[0][0] + (words.length > 1 ? words[words.length - 1][0] : '')).toUpperCase();
  }

  function updateViewerHeader() {
    var rec = state.selectedRecord;
    if (!rec) return;
    var title = rec.title || rec.fileName;
    var className = rec.classGrade || (state.activeEnrollment && state.activeEnrollment.class) || '';
    var studentName = rec.studentName || (state.student && state.student.name) || '';
    var sub = [rec.departmentLabel || 'Academic report', className, studentName].filter(Boolean).join(' • ');
    if (els.viewerTitle) els.viewerTitle.textContent = title;
    if (els.viewerMeta) els.viewerMeta.textContent = sub;
    if (els.detNoteQuote) els.detNoteQuote.textContent = '"' + (rec.notes || 'Official school record.') + '"';
    if (els.detNoteAvatar) els.detNoteAvatar.textContent = initialsOf(rec.uploadedBy);
    if (els.detNoteName) els.detNoteName.textContent = rec.uploadedBy || 'Academic Office';
    if (els.detNoteDept) els.detNoteDept.textContent = rec.departmentLabel || 'Academic Department';
    if (els.docMeta) els.docMeta.textContent = fileExtLabel(rec) + ' • ' + (rec.fileSize || 'Document');
    if (els.fsTitle) els.fsTitle.textContent = title;
    if (els.fsMeta) els.fsMeta.textContent = fileExtLabel(rec) + (rec.fileSize ? ' • ' + rec.fileSize : '');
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
          '<div class="sr-skeleton-line" style="width:100%;height:320px;margin-top:12px;"></div>' +
        '</div>';
      return;
    }
    els.canvasStage.innerHTML =
      '<div class="gr-empty" data-viewer-state="' + esc(kind) + '">' +
        '<span aria-hidden="true">' + iconHtml(icon, 36) + '</span>' +
        '<p class="gr-empty-title">' + esc(title) + '</p>' +
        (kind === 'error'
          ? '<button type="button" class="gr-empty-action" id="srRetryDoc"><span>Try again</span></button>'
          : '') +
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
    } catch (err) {
      state.loadingList = false;
      state.listError = err && err.message ? err.message : 'Network error loading records.';
      renderRecordsList();
      renderEyebrow();
      if (els.syncBtn) els.syncBtn.disabled = false;
    }
  }

  /* ── events ─────────────────────────────────────────────────────────── */
  function refreshList() {
    state.page = 1;
    applyFilters();
    renderCountsAndTabs();
    renderRecordsList();
  }

  function wireEvents() {
    [els.tabsDesktop, els.tabsMobile].forEach(function (root) {
      if (!root) return;
      root.addEventListener('click', function (e) {
        var btn = e.target.closest('[data-category]');
        if (!btn) return;
        var next = btn.getAttribute('data-category') || 'all';
        if (next === state.category) return;
        state.category = next;
        refreshList();
      });
    });

    [els.syncBtn, els.syncBtnM].forEach(function (btn) {
      if (!btn) return;
      btn.addEventListener('click', function () {
        if (state.loadingList) return;
        loadReports();
      });
    });
    [els.downloadAllBtn, els.downloadAllBtnM].forEach(function (btn) {
      if (!btn) return;
      btn.addEventListener('click', function () {
        if (state.loadingList) return;
        downloadAll();
      });
    });

    [els.yearSelect, els.yearSelectM].forEach(function (sel) {
      if (!sel) return;
      sel.addEventListener('change', function () {
        state.academicYear = sel.value || 'all';
        [els.yearSelect, els.yearSelectM].forEach(function (other) {
          if (other && other !== sel) other.value = state.academicYear;
        });
        state.page = 1;
        applyFilters();
        renderEyebrow();
        renderCountsAndTabs();
        renderRecordsList();
      });
    });

    var searchTimer = null;
    [els.searchInput, els.searchInputM].forEach(function (input) {
      if (!input) return;
      input.addEventListener('input', function () {
        [els.searchInput, els.searchInputM].forEach(function (other) {
          if (other && other !== input) other.value = input.value;
        });
        if (els.searchClear) els.searchClear.hidden = !input.value;
        clearTimeout(searchTimer);
        searchTimer = setTimeout(function () {
          state.search = input.value.trim();
          refreshList();
        }, 160);
      });
    });
    if (els.searchClear) {
      els.searchClear.addEventListener('click', function () {
        [els.searchInput, els.searchInputM].forEach(function (input) { if (input) input.value = ''; });
        els.searchClear.hidden = true;
        state.search = '';
        refreshList();
        if (els.searchInput) els.searchInput.focus();
      });
    }

    if (els.prevPage) els.prevPage.addEventListener('click', function () {
      if (state.page > 1) { state.page--; renderCountsAndTabs(); renderRecordsList(); }
    });
    if (els.nextPage) els.nextPage.addEventListener('click', function () {
      var size = activePageSize();
      var total = size ? Math.max(1, Math.ceil(state.records.length / size)) : 1;
      if (state.page < total) { state.page++; renderCountsAndTabs(); renderRecordsList(); }
    });

    if (els.recordsList) {
      els.recordsList.addEventListener('click', function (e) {
        var row = e.target.closest('.gr-report-card');
        if (!row) return;
        var rec = state.records.find(function (r) { return r.id === row.getAttribute('data-record-id'); });
        if (rec) loadDocument(rec);
      });
      els.recordsList.addEventListener('keydown', function (e) {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        var row = e.target.closest('.gr-report-card');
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
    if (els.appbarDownload) els.appbarDownload.addEventListener('click', function () {
      if (state.selectedRecord) downloadRecord(state.selectedRecord);
    });
    if (els.viewerPrint) els.viewerPrint.addEventListener('click', printDocument);
    if (els.fsTriggerMobile) els.fsTriggerMobile.addEventListener('click', openFullscreen);
    if (els.fsTriggerDesktop) els.fsTriggerDesktop.addEventListener('click', openFullscreen);
    if (els.fsClose) els.fsClose.addEventListener('click', function (e) { e.stopPropagation(); closeFullscreen(); });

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
      if (e.key === 'Escape' && state.fsOpen) { e.preventDefault(); closeFullscreen(); }
      else if (e.key === 'Escape' && state.viewerOpen) { e.preventDefault(); closeViewer(); }
    });

    var resizeTimer = null;
    window.addEventListener('resize', function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () {
        renderCountsAndTabs();
        renderRecordsList();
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
      syncBtnM: document.getElementById('srSyncBtnM'),
      downloadAllBtn: document.getElementById('srDownloadAllBtn'),
      downloadAllBtnM: document.getElementById('srDownloadAllBtnM'),
      yearSelect: document.getElementById('srYearSelect'),
      yearSelectM: document.getElementById('srYearSelectM'),
      searchInput: document.getElementById('srSearchInput'),
      searchInputM: document.getElementById('srSearchInputM'),
      searchClear: document.getElementById('srSearchClear'),
      tabsDesktop: document.getElementById('srTabsDesktop'),
      tabsMobile: document.getElementById('srTabsMobile'),
      countLabel: document.getElementById('srCountLabel'),
      countAll: document.getElementById('countAll'),
      countMonthly: document.getElementById('countMonthly'),
      countSemester: document.getElementById('countSemester'),
      countAnnual: document.getElementById('countAnnual'),
      recordsList: document.getElementById('srRecordsList'),
      prevPage: document.getElementById('srPrevPage'),
      nextPage: document.getElementById('srNextPage'),
      pageInfo: document.getElementById('srPageInfo'),
      viewer: document.getElementById('srViewer'),
      backdrop: document.getElementById('srViewerBackdrop'),
      viewerBack: document.getElementById('srViewerBack'),
      viewerClose: document.getElementById('srViewerClose'),
      appbarDownload: document.getElementById('srAppbarDownload'),
      viewerDownload: document.getElementById('srViewerDownload'),
      viewerPrint: document.getElementById('srViewerPrint'),
      viewerTitle: document.getElementById('srViewerTitle'),
      viewerMeta: document.getElementById('srViewerMeta'),
      detNoteQuote: document.getElementById('srDetNoteQuote'),
      detNoteAvatar: document.getElementById('srDetNoteAvatar'),
      detNoteName: document.getElementById('srDetNoteName'),
      detNoteDept: document.getElementById('srDetNoteDept'),
      docMeta: document.getElementById('srDocMeta'),
      fsModal: document.getElementById('srFullscreenModal'),
      fsStage: document.getElementById('srFullscreenStage'),
      fsTitle: document.getElementById('srFsTitle'),
      fsMeta: document.getElementById('srFsMeta'),
      fsClose: document.getElementById('srFsClose'),
      fsTriggerMobile: document.getElementById('srFsTriggerMobile'),
      fsTriggerDesktop: document.getElementById('srFsTriggerDesktop'),
      previewFrame: document.getElementById('srPreviewFrame'),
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
