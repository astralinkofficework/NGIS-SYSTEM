/* ═══════════════════════════════════════════════════════════════════════
   NGIS Student Portal — Academic Reports & Document Viewer Controller
   Strict Document-Based Viewer (PDF.js + Image Pan/Zoom, Auth Token Fetch)
   ═══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var state = {
    department: 'all',
    category: 'all',
    academicYear: 'all',
    search: '',
    records: [],
    enrollments: [],
    student: null,
    activeEnrollment: null,
    counts: { all: 0, monthly: 0, semester: 0, annual: 0 },
    selectedId: null,
    selectedRecord: null,
    loadingList: true,
    listError: null,
    loadingDoc: false,
    docError: null,
    docBlobUrl: null,
    docType: null, // 'pdf' | 'image'
    pdfDoc: null,
    pdfPage: 1,
    pdfTotalPages: 1,
    zoomMode: 'fit-width', // 'fit-width' | 'fit-page' | 'custom'
    scale: 1.0,
    isFullscreen: false
  };

  var els = {};

  function getAuthToken() {
    if (window.NGISAuth && typeof window.NGISAuth.getToken === 'function') {
      return window.NGISAuth.getToken() || 'mock-jwt-token-student';
    }
    try {
      return localStorage.getItem('ngis_token') || 'mock-jwt-token-student';
    } catch (e) {
      return 'mock-jwt-token-student';
    }
  }

  function esc(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function iconHtml(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      return window.NGIS.icon(name, size || 16);
    }
    return '<span data-ngis-icon="' + esc(name) + '"></span>';
  }

  function hydrateIcons(root) {
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(root || document);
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

  function isMobileViewport() {
    return window.innerWidth <= 960;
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
    } catch (e) {
      return 'all';
    }
  }

  function renderAcademicInfoBar() {
    var enr = state.activeEnrollment || {
      currentTerm: 'Semester 2',
      academicYear: '2025–2026',
      gradeClass: 'Class enrollment unavailable',
      department: 'All Enrolled Programs',
      status: 'Active Enrolled'
    };
    if (els.infoTerm) els.infoTerm.textContent = enr.currentTerm || 'Semester 2';
    if (els.infoYear) els.infoYear.textContent = enr.academicYear || '2025–2026';
    if (els.infoClass) {
      if (state.department === 'all') {
        els.infoClass.innerHTML = window.NGISStudentClasses
          ? NGISStudentClasses.html(state.student || {})
          : '<span data-ngis-student-classes="' + esc(state.student && state.student.id || 'self') + '">Main class not assigned</span>';
      } else {
        els.infoClass.textContent = enr.gradeClass || 'Class enrollment unavailable';
      }
    }
    if (els.infoDept) els.infoDept.textContent = enr.department || 'All Enrolled Programs';
    if (els.infoStatus) {
      els.infoStatus.textContent = enr.status || 'Active Enrolled';
      els.infoStatus.classList.toggle('is-active', String(enr.status || '').toLowerCase().indexOf('active') !== -1);
    }
  }

  function renderFilterCounts() {
    if (els.countAll) els.countAll.textContent = state.counts.all;
    if (els.countMonthly) els.countMonthly.textContent = state.counts.monthly;
    if (els.countSemester) els.countSemester.textContent = state.counts.semester;
    if (els.countAnnual) els.countAnnual.textContent = state.counts.annual;

    if (els.filterPills) {
      Array.prototype.forEach.call(els.filterPills, function (btn) {
        var active = btn.getAttribute('data-category') === state.category;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
    }
  }

  function groupRecords(records) {
    var groups = [];
    var byKey = {};
    records.forEach(function (r) {
      var year = r.academicYear || '2025–2026';
      var cat = r.category || 'semester';
      var key;
      var label;
      if (cat === 'monthly') {
        key = year + '|monthly|' + (r.reportingPeriod || 'Monthly');
        label = year + ' · Monthly Reports (' + (r.reportingPeriod || 'Monthly') + ')';
      } else if (cat === 'annual') {
        key = year + '|annual';
        label = year + ' · Annual Reports';
      } else {
        key = year + '|semester|' + (r.reportingPeriod || 'Semester');
        label = year + ' · ' + (r.reportingPeriod || 'Semester Reports');
      }
      if (!byKey[key]) {
        byKey[key] = { key: key, label: label, items: [] };
        groups.push(byKey[key]);
      }
      byKey[key].items.push(r);
    });
    return groups;
  }

  function renderRecordsList() {
    if (!els.recordsList) return;

    if (state.loadingList) {
      els.recordsList.innerHTML =
        '<div style="padding:16px 18px;display:flex;flex-direction:column;gap:12px;">' +
          [1, 2, 3, 4].map(function () {
            return '<div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--sr-border);">' +
              '<div class="sr-skeleton-line" style="width:28px;height:28px;flex-shrink:0;"></div>' +
              '<div style="flex:1;display:flex;flex-direction:column;gap:7px;">' +
                '<div class="sr-skeleton-line" style="width:70%;height:13px;"></div>' +
                '<div class="sr-skeleton-line" style="width:45%;height:11px;"></div>' +
              '</div>' +
            '</div>';
          }).join('') +
        '</div>';
      return;
    }

    if (state.listError) {
      els.recordsList.innerHTML =
        '<div class="sr-state-box">' +
          '<div class="sr-state-icon">' + iconHtml('warning', 28) + '</div>' +
          '<p class="sr-state-title">Unable to load academic records</p>' +
          '<p class="sr-state-sub">' + esc(state.listError) + '</p>' +
          '<button type="button" class="sr-btn-secondary" id="retryListBtn">Retry</button>' +
        '</div>';
      hydrateIcons(els.recordsList);
      var retryBtn = document.getElementById('retryListBtn');
      if (retryBtn) retryBtn.addEventListener('click', loadReports);
      return;
    }

    if (els.librarySummary) {
      els.librarySummary.textContent = state.records.length + (state.records.length === 1 ? ' document' : ' documents');
    }

    if (!state.records.length) {
      els.recordsList.innerHTML =
        '<div class="sr-state-box" data-empty-state="reports">' +
          '<div class="sr-state-icon">' + iconHtml('documents', 28) + '</div>' +
          '<p class="sr-state-title">No academic report has been published for this period.</p>' +
          '<p class="sr-state-sub">Published PDF or PNG report cards uploaded by your teachers will appear here automatically.</p>' +
        '</div>';
      hydrateIcons(els.recordsList);
      return;
    }

    var groups = groupRecords(state.records);
    var html = '';
    groups.forEach(function (g) {
      html += '<div class="sr-group-heading"><span>' + esc(g.label) + '</span><span>' + g.items.length + '</span></div>';
      g.items.forEach(function (r) {
        var ext = fileExtLabel(r);
        var isPdf = ext === 'PDF';
        var isSel = state.selectedId === r.id;
        html +=
          '<div class="sr-record-row' + (isSel ? ' is-selected' : '') + '" data-record-id="' + esc(r.id) + '" tabindex="0" role="button" aria-pressed="' + (isSel ? 'true' : 'false') + '">' +
            '<div class="sr-record-main">' +
              '<div class="sr-file-icon ' + (isPdf ? 'is-pdf' : 'is-image') + '" aria-hidden="true">' +
                iconHtml(isPdf ? 'documents' : 'view', 19) +
              '</div>' +
              '<div class="sr-record-info">' +
                '<div class="sr-record-title">' + esc(r.title) + '</div>' +
                '<div class="sr-record-meta">' +
                  '<span>' + esc(r.reportingPeriod || r.term || '') + '</span>' +
                  '<span class="sr-meta-dot">&bull;</span>' +
                  '<span>' + esc(r.academicYear || '2025–2026') + '</span>' +
                  (state.department === 'all' ? '<span class="sr-meta-dot">&bull;</span><span>' + esc(r.departmentLabel || '') + '</span>' : '') +
                '</div>' +
                '<div class="sr-record-submeta">' +
                  '<span>Published ' + esc(fmtDate(r.publishedAt || r.uploadedAt)) + '</span>' +
                  '<span class="sr-meta-dot">&bull;</span>' +
                  '<span>' + esc(ext) + '</span>' +
                  (r.fileSize ? '<span class="sr-meta-dot">&bull;</span><span>' + esc(r.fileSize) + '</span>' : '') +
                '</div>' +
              '</div>' +
            '</div>' +
            '<div class="sr-record-actions">' +
              '<button type="button" class="sr-row-btn is-view' + (isSel ? ' is-active' : '') + '" data-action="view-record" data-id="' + esc(r.id) + '" aria-label="View ' + esc(r.title) + '">' +
                iconHtml('view', 14) +
                '<span class="sr-btn-lbl">View</span>' +
              '</button>' +
              '<button type="button" class="sr-row-btn" data-action="download-record" data-id="' + esc(r.id) + '" aria-label="Download ' + esc(r.title) + '" title="Download file">' +
                iconHtml('download', 14) +
              '</button>' +
            '</div>' +
          '</div>';
      });
    });

    els.recordsList.innerHTML = html;
    hydrateIcons(els.recordsList);
  }

  function revokeDocBlob() {
    if (state.docBlobUrl) {
      URL.revokeObjectURL(state.docBlobUrl);
      state.docBlobUrl = null;
    }
  }

  function updateViewerHeader() {
    var rec = state.selectedRecord;
    if (!rec) {
      if (els.viewerTitle) els.viewerTitle.textContent = 'Select an Academic Report';
      if (els.viewerMeta) els.viewerMeta.textContent = 'Select a published academic report card to inspect.';
      if (els.viewerDownloadBtn) els.viewerDownloadBtn.disabled = true;
      if (els.viewerFullscreenBtn) els.viewerFullscreenBtn.disabled = true;
      if (els.viewerToolbar) els.viewerToolbar.style.display = 'none';
      return;
    }

    var ext = fileExtLabel(rec);
    if (els.viewerTitle) els.viewerTitle.textContent = rec.title || rec.fileName;
    if (els.viewerMeta) {
      els.viewerMeta.innerHTML =
        '<span>' + esc(rec.departmentLabel || 'English Language') + '</span>' +
        '<span class="sr-meta-dot">&bull;</span>' +
        '<span>' + esc(rec.reportingPeriod || '') + ' (' + esc(rec.academicYear || '2025–2026') + ')</span>' +
        '<span class="sr-meta-dot">&bull;</span>' +
        '<span>Published ' + esc(fmtDate(rec.publishedAt || rec.uploadedAt)) + '</span>' +
        '<span class="sr-meta-dot">&bull;</span>' +
        '<span>' + esc(ext) + (rec.fileSize ? ' · ' + esc(rec.fileSize) : '') + '</span>';
    }
    if (els.viewerDownloadBtn) els.viewerDownloadBtn.disabled = false;
    if (els.viewerFullscreenBtn) els.viewerFullscreenBtn.disabled = false;
  }

  function renderViewerEmptyOrError() {
    if (!els.canvasStage) return;
    if (!state.selectedRecord) {
      if (els.viewerToolbar) els.viewerToolbar.style.display = 'none';
      els.canvasStage.innerHTML =
        '<div class="sr-state-box" data-viewer-state="unselected">' +
          '<div class="sr-state-icon">' + iconHtml('documents', 34) + '</div>' +
          '<p class="sr-state-title">Select an academic report to preview the document.</p>' +
          '<p class="sr-state-sub">All report cards are displayed verbatim exactly as uploaded by your faculty.</p>' +
        '</div>';
      hydrateIcons(els.canvasStage);
      return;
    }

    if (state.loadingDoc) {
      if (els.viewerToolbar) els.viewerToolbar.style.display = 'none';
      els.canvasStage.innerHTML =
        '<div class="sr-skeleton-page" aria-label="Loading academic report">' +
          '<div class="sr-skeleton-line" style="width:55%;height:20px;"></div>' +
          '<div class="sr-skeleton-line" style="width:35%;height:14px;"></div>' +
          '<div class="sr-skeleton-line" style="width:100%;height:120px;margin-top:8px;"></div>' +
          '<div class="sr-skeleton-line" style="width:100%;height:220px;"></div>' +
        '</div>';
      return;
    }

    if (state.docError) {
      if (els.viewerToolbar) els.viewerToolbar.style.display = 'none';
      els.canvasStage.innerHTML =
        '<div class="sr-state-box" data-viewer-state="error">' +
          '<div class="sr-state-icon">' + iconHtml('warning', 32) + '</div>' +
          '<p class="sr-state-title">This document could not be loaded. Please try again.</p>' +
          '<p class="sr-state-sub">' + esc(state.docError) + '</p>' +
          '<button type="button" class="sr-btn-primary" id="retryDocBtn">Retry</button>' +
        '</div>';
      hydrateIcons(els.canvasStage);
      var btn = document.getElementById('retryDocBtn');
      if (btn && state.selectedRecord) {
        btn.addEventListener('click', function () {
          loadDocument(state.selectedRecord);
        });
      }
    }
  }

  function updateToolbarControls() {
    if (!els.viewerToolbar) return;
    els.viewerToolbar.classList.remove('sr-hidden');
    els.viewerToolbar.style.display = 'flex';
    var isPdf = state.docType === 'pdf';
    if (els.pdfPageControls) {
      els.pdfPageControls.classList.toggle('sr-hidden', !isPdf);
    }
    if (els.fitPageBtn) {
      els.fitPageBtn.classList.toggle('sr-hidden', !isPdf);
    }
    if (els.printDocBtn) {
      els.printDocBtn.classList.toggle('sr-hidden', !isPdf);
    }
    if (isPdf && els.pageIndicator) {
      els.pageIndicator.textContent = 'Page ' + state.pdfPage + ' / ' + state.pdfTotalPages;
    }
    if (els.prevPageBtn) els.prevPageBtn.disabled = !isPdf || state.pdfPage <= 1;
    if (els.nextPageBtn) els.nextPageBtn.disabled = !isPdf || state.pdfPage >= state.pdfTotalPages;
    if (els.zoomReadout) els.zoomReadout.textContent = Math.round(state.scale * 100) + '%';
    if (els.fitWidthBtn) els.fitWidthBtn.classList.toggle('is-active', state.zoomMode === 'fit-width');
    if (els.fitPageBtn) els.fitPageBtn.classList.toggle('is-active', state.zoomMode === 'fit-page');
  }

  async function renderPdfCurrentPage() {
    if (!state.pdfDoc || !els.canvasStage) return;
    try {
      var page = await state.pdfDoc.getPage(state.pdfPage);
      var stageW = Math.max(260, els.canvasStage.clientWidth - 44);
      var stageH = Math.max(320, els.canvasStage.clientHeight - 44);
      var baseVp = page.getViewport({ scale: 1.0 });

      if (state.zoomMode === 'fit-width') {
        state.scale = Math.max(0.4, Math.min(2.5, stageW / baseVp.width));
      } else if (state.zoomMode === 'fit-page') {
        state.scale = Math.max(0.4, Math.min(2.5, Math.min(stageW / baseVp.width, stageH / baseVp.height)));
      }

      var cssVp = page.getViewport({ scale: state.scale });
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      var renderVp = page.getViewport({ scale: state.scale * dpr });

      els.canvasStage.innerHTML =
        '<div class="sr-canvas-pages">' +
          '<div class="sr-pdf-canvas-wrap">' +
            '<canvas id="srPdfCanvas" class="sr-pdf-canvas"></canvas>' +
          '</div>' +
        '</div>';

      var canvas = document.getElementById('srPdfCanvas');
      if (!canvas) return;
      canvas.width = Math.floor(renderVp.width);
      canvas.height = Math.floor(renderVp.height);
      canvas.style.width = Math.floor(cssVp.width) + 'px';
      canvas.style.height = Math.floor(cssVp.height) + 'px';

      var ctx = canvas.getContext('2d');
      await page.render({ canvasContext: ctx, viewport: renderVp }).promise;
      updateToolbarControls();
    } catch (err) {
      state.docError = 'Unable to render PDF page.';
      renderViewerEmptyOrError();
    }
  }

  function renderImageDocument() {
    if (!els.canvasStage || !state.docBlobUrl) return;
    els.canvasStage.innerHTML =
      '<div class="sr-image-stage" id="srImageStage">' +
        '<img id="srReportImage" class="sr-report-image" src="' + state.docBlobUrl + '" alt="' + esc((state.selectedRecord && state.selectedRecord.title) || 'Academic Report Document') + '">' +
      '</div>';

    var img = document.getElementById('srReportImage');
    var stage = document.getElementById('srImageStage');
    if (!img) return;

    function applyImageScale() {
      var natW = img.naturalWidth || 900;
      var stageW = Math.max(260, els.canvasStage.clientWidth - 44);
      if (state.zoomMode === 'fit-width') {
        state.scale = Math.max(0.25, Math.min(2.5, stageW / natW));
      }
      var targetW = Math.max(180, Math.round(natW * state.scale));
      img.style.width = targetW + 'px';
      if (stage) {
        var pannable = targetW > els.canvasStage.clientWidth - 36;
        stage.classList.toggle('is-pannable', pannable);
      }
      updateToolbarControls();
    }

    img.onload = function () {
      applyImageScale();
    };
    img.onerror = function () {
      state.docError = 'Image file is unreadable or corrupted.';
      renderViewerEmptyOrError();
    };

    // Drag-to-pan when zoomed beyond container width/height
    if (stage) {
      var dragging = false;
      var startX = 0, startY = 0, startScrollL = 0, startScrollT = 0;
      stage.addEventListener('mousedown', function (e) {
        if (!stage.classList.contains('is-pannable')) return;
        dragging = true;
        stage.classList.add('is-panning');
        startX = e.clientX;
        startY = e.clientY;
        startScrollL = els.canvasStage.scrollLeft;
        startScrollT = els.canvasStage.scrollTop;
        e.preventDefault();
      });
      window.addEventListener('mousemove', function (e) {
        if (!dragging) return;
        els.canvasStage.scrollLeft = startScrollL - (e.clientX - startX);
        els.canvasStage.scrollTop = startScrollT - (e.clientY - startY);
      });
      window.addEventListener('mouseup', function () {
        if (!dragging) return;
        dragging = false;
        stage.classList.remove('is-panning');
      });
    }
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
    renderViewerEmptyOrError();

    if (isMobileViewport() && els.viewerPanel) {
      els.viewerPanel.classList.add('is-mobile-open');
      document.body.classList.add('sr-mobile-viewer-active');
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }
    }

    try {
      var viewUrl = rec.viewUrl || ('/api/academic/transcripts/view/' + encodeURIComponent(rec.id));
      var res = await fetch(viewUrl, {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      if (!res.ok) {
        var msg = 'HTTP ' + res.status;
        try {
          var errJson = await res.json();
          if (errJson && errJson.error && errJson.error.message) msg = errJson.error.message;
        } catch (e) {}
        throw new Error(msg);
      }

      var ext = fileExtLabel(rec);
      state.loadingDoc = false;

      if (ext === 'PDF') {
        var arrayBuffer = await res.arrayBuffer();
        var pdfBlob = new Blob([arrayBuffer], { type: 'application/pdf' });
        state.docBlobUrl = URL.createObjectURL(pdfBlob);
        state.docType = 'pdf';

        if (window.pdfjsLib) {
          window.pdfjsLib.GlobalWorkerOptions.workerSrc = '../../assets/vendor/pdfjs/pdf.worker.min.js';
          var loadingTask = window.pdfjsLib.getDocument({ data: arrayBuffer });
          state.pdfDoc = await loadingTask.promise;
          state.pdfTotalPages = state.pdfDoc.numPages || 1;
          state.pdfPage = 1;
          await renderPdfCurrentPage();
        } else {
          // Safe embed fallback if PDF.js fails to load
          els.canvasStage.innerHTML =
            '<iframe src="' + state.docBlobUrl + '" title="' + esc(rec.title) + '" style="width:100%;height:100%;min-height:520px;border:0;border-radius:8px;background:#fff;"></iframe>';
          updateToolbarControls();
        }
      } else {
        var imgBlob = await res.blob();
        state.docBlobUrl = URL.createObjectURL(imgBlob);
        state.docType = 'image';
        renderImageDocument();
      }
    } catch (err) {
      state.loadingDoc = false;
      state.docError = err && err.message ? err.message : 'Unable to retrieve official document.';
      renderViewerEmptyOrError();
    }
  }

  async function downloadRecord(rec) {
    if (!rec) return;
    try {
      var dlUrl = rec.downloadUrl || ('/api/academic/transcripts/download/' + encodeURIComponent(rec.id));
      var res = await fetch(dlUrl, {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      if (!res.ok) throw new Error('Download failed (' + res.status + ')');
      var blob = await res.blob();
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = rec.fileName || (rec.title || 'academic_report').replace(/\s+/g, '_') + '.pdf';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 1200);
      if (window.NGISUI && window.NGISUI.toast) {
        window.NGISUI.toast.show('success', 'Downloading ' + (rec.fileName || rec.title));
      }
    } catch (err) {
      if (window.NGISUI && window.NGISUI.toast) {
        window.NGISUI.toast.show('error', err.message || 'Unable to download document.');
      }
    }
  }

  function printCurrentPdf() {
    if (!state.selectedRecord || !state.docBlobUrl) return;
    if (state.docType === 'pdf') {
      var win = window.open(state.docBlobUrl, '_blank');
      if (win) {
        setTimeout(function () {
          try { win.print(); } catch (e) {}
        }, 450);
      } else {
        window.print();
      }
    } else {
      window.print();
    }
  }

  function closeMobileViewer() {
    if (els.viewerPanel) {
      els.viewerPanel.classList.remove('is-mobile-open');
    }
    document.body.classList.remove('sr-mobile-viewer-active');
    if (state.isFullscreen) {
      toggleFullscreen(false);
    }
    if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
  }

  function toggleFullscreen(force) {
    var next = typeof force === 'boolean' ? force : !state.isFullscreen;
    state.isFullscreen = next;
    if (els.viewerPanel) {
      els.viewerPanel.classList.toggle('is-fullscreen', next);
    }
    if (els.viewerFullscreenBtn) {
      els.viewerFullscreenBtn.innerHTML = iconHtml(next ? 'close' : 'open', 14) +
        '<span>' + (next ? 'Exit Fullscreen' : 'Fullscreen') + '</span>';
      hydrateIcons(els.viewerFullscreenBtn);
    }
    if (next) {
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }
    } else if (!isMobileViewport() || !(els.viewerPanel && els.viewerPanel.classList.contains('is-mobile-open'))) {
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
    }
    setTimeout(function () {
      if (state.docType === 'pdf' && state.pdfDoc) renderPdfCurrentPage();
      else if (state.docType === 'image' && state.docBlobUrl) {
        var img = document.getElementById('srReportImage');
        if (img && img.naturalWidth && state.zoomMode === 'fit-width') {
          var stageW = Math.max(260, els.canvasStage.clientWidth - 44);
          state.scale = Math.max(0.25, Math.min(2.5, stageW / img.naturalWidth));
          img.style.width = Math.round(img.naturalWidth * state.scale) + 'px';
          updateToolbarControls();
        }
      }
    }, 60);
  }

  async function loadReports() {
    state.loadingList = true;
    state.listError = null;
    renderRecordsList();

    try {
      var params = new URLSearchParams();
      if (state.department && state.department !== 'all') params.set('dept', state.department);
      if (state.category && state.category !== 'all') params.set('category', state.category);
      if (state.academicYear && state.academicYear !== 'all') params.set('academicYear', state.academicYear);
      if (state.search) params.set('q', state.search);

      var res = await fetch('/api/student/academic-reports?' + params.toString(), {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      var json = await res.json();
      if (!res.ok || !json.success) {
        throw new Error((json && json.error && json.error.message) || 'Failed to load academic reports');
      }

      state.loadingList = false;
      state.records = Array.isArray(json.data) ? json.data : [];
      state.enrollments = Array.isArray(json.enrollments) ? json.enrollments : [];
      state.student = json.student || null;
      state.activeEnrollment = json.activeEnrollment || null;
      state.counts = json.counts || { all: 0, monthly: 0, semester: 0, annual: 0 };

      renderAcademicInfoBar();
      renderFilterCounts();
      renderRecordsList();

      if (state.selectedId) {
        var stillHere = state.records.find(function (r) { return r.id === state.selectedId; });
        if (!stillHere) {
          state.selectedId = null;
          state.selectedRecord = null;
          revokeDocBlob();
          updateViewerHeader();
          renderViewerEmptyOrError();
        }
      } else if (!isMobileViewport() && state.records.length > 0) {
        loadDocument(state.records[0]);
      } else {
        updateViewerHeader();
        renderViewerEmptyOrError();
      }
    } catch (err) {
      state.loadingList = false;
      state.listError = err && err.message ? err.message : 'Network error loading records.';
      renderRecordsList();
    }
  }

  function wireEvents() {
    if (els.filterPills) {
      Array.prototype.forEach.call(els.filterPills, function (btn) {
        btn.addEventListener('click', function () {
          state.category = btn.getAttribute('data-category') || 'all';
          loadReports();
        });
      });
    }

    if (els.yearSelect) {
      els.yearSelect.addEventListener('change', function () {
        state.academicYear = els.yearSelect.value || 'all';
        loadReports();
      });
    }

    if (els.searchInput) {
      var timer = null;
      els.searchInput.addEventListener('input', function () {
        clearTimeout(timer);
        timer = setTimeout(function () {
          state.search = els.searchInput.value.trim();
          loadReports();
        }, 180);
      });
    }

    if (els.recordsList) {
      els.recordsList.addEventListener('click', function (e) {
        var dlBtn = e.target.closest('[data-action="download-record"]');
        if (dlBtn) {
          e.stopPropagation();
          var dlRec = state.records.find(function (r) { return r.id === dlBtn.getAttribute('data-id'); });
          if (dlRec) downloadRecord(dlRec);
          return;
        }
        var viewBtn = e.target.closest('[data-action="view-record"]');
        var row = e.target.closest('.sr-record-row');
        var id = (viewBtn && viewBtn.getAttribute('data-id')) || (row && row.getAttribute('data-record-id'));
        if (id) {
          var rec = state.records.find(function (r) { return r.id === id; });
          if (rec) loadDocument(rec);
        }
      });

      els.recordsList.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          var row = e.target.closest('.sr-record-row');
          if (row && e.target === row) {
            e.preventDefault();
            var rec = state.records.find(function (r) { return r.id === row.getAttribute('data-record-id'); });
            if (rec) loadDocument(rec);
          }
        }
      });
    }

    if (els.prevPageBtn) {
      els.prevPageBtn.addEventListener('click', function () {
        if (state.pdfDoc && state.pdfPage > 1) {
          state.pdfPage--;
          renderPdfCurrentPage();
        }
      });
    }

    if (els.nextPageBtn) {
      els.nextPageBtn.addEventListener('click', function () {
        if (state.pdfDoc && state.pdfPage < state.pdfTotalPages) {
          state.pdfPage++;
          renderPdfCurrentPage();
        }
      });
    }

    if (els.zoomOutBtn) {
      els.zoomOutBtn.addEventListener('click', function () {
        state.zoomMode = 'custom';
        state.scale = Math.max(0.4, +(state.scale - 0.15).toFixed(2));
        if (state.docType === 'pdf') renderPdfCurrentPage();
        else if (state.docType === 'image') {
          var img = document.getElementById('srReportImage');
          var stage = document.getElementById('srImageStage');
          if (img && img.naturalWidth) {
            var tw = Math.round(img.naturalWidth * state.scale);
            img.style.width = tw + 'px';
            if (stage) stage.classList.toggle('is-pannable', tw > els.canvasStage.clientWidth - 36);
          }
          updateToolbarControls();
        }
      });
    }

    if (els.zoomInBtn) {
      els.zoomInBtn.addEventListener('click', function () {
        state.zoomMode = 'custom';
        state.scale = Math.min(2.5, +(state.scale + 0.15).toFixed(2));
        if (state.docType === 'pdf') renderPdfCurrentPage();
        else if (state.docType === 'image') {
          var img = document.getElementById('srReportImage');
          var stage = document.getElementById('srImageStage');
          if (img && img.naturalWidth) {
            var tw = Math.round(img.naturalWidth * state.scale);
            img.style.width = tw + 'px';
            if (stage) stage.classList.toggle('is-pannable', tw > els.canvasStage.clientWidth - 36);
          }
          updateToolbarControls();
        }
      });
    }

    if (els.fitWidthBtn) {
      els.fitWidthBtn.addEventListener('click', function () {
        state.zoomMode = 'fit-width';
        if (state.docType === 'pdf') renderPdfCurrentPage();
        else if (state.docType === 'image') {
          var img = document.getElementById('srReportImage');
          var stage = document.getElementById('srImageStage');
          if (img && img.naturalWidth) {
            var stageW = Math.max(260, els.canvasStage.clientWidth - 44);
            state.scale = Math.max(0.25, Math.min(2.5, stageW / img.naturalWidth));
            img.style.width = Math.round(img.naturalWidth * state.scale) + 'px';
            if (stage) stage.classList.remove('is-pannable');
          }
          updateToolbarControls();
        }
      });
    }

    if (els.fitPageBtn) {
      els.fitPageBtn.addEventListener('click', function () {
        state.zoomMode = 'fit-page';
        if (state.docType === 'pdf') renderPdfCurrentPage();
      });
    }

    if (els.printDocBtn) {
      els.printDocBtn.addEventListener('click', printCurrentPdf);
    }

    if (els.viewerDownloadBtn) {
      els.viewerDownloadBtn.addEventListener('click', function () {
        if (state.selectedRecord) downloadRecord(state.selectedRecord);
      });
    }

    if (els.viewerFullscreenBtn) {
      els.viewerFullscreenBtn.addEventListener('click', function () {
        toggleFullscreen();
      });
    }

    if (els.mobileBackBtn) {
      els.mobileBackBtn.addEventListener('click', closeMobileViewer);
    }

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        if (state.isFullscreen) toggleFullscreen(false);
        else if (isMobileViewport() && els.viewerPanel && els.viewerPanel.classList.contains('is-mobile-open')) {
          closeMobileViewer();
        }
      }
    });

    var resizeTimer = null;
    window.addEventListener('resize', function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () {
        if (!isMobileViewport() && els.viewerPanel && els.viewerPanel.classList.contains('is-mobile-open')) {
          els.viewerPanel.classList.remove('is-mobile-open');
          if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
        }
        if (state.docType === 'pdf' && state.pdfDoc && state.zoomMode !== 'custom') {
          renderPdfCurrentPage();
        }
      }, 160);
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    els = {
      infoTerm: document.getElementById('infoCurrentTerm'),
      infoYear: document.getElementById('infoAcademicYear'),
      infoClass: document.getElementById('infoGradeClass'),
      infoDept: document.getElementById('infoDepartment'),
      infoStatus: document.getElementById('infoEnrollmentStatus'),
      filterPills: document.querySelectorAll('.sr-filter-pill'),
      countAll: document.getElementById('countAll'),
      countMonthly: document.getElementById('countMonthly'),
      countSemester: document.getElementById('countSemester'),
      countAnnual: document.getElementById('countAnnual'),
      yearSelect: document.getElementById('srYearSelect'),
      searchInput: document.getElementById('srSearchInput'),
      librarySummary: document.getElementById('srLibrarySummary'),
      recordsList: document.getElementById('srRecordsList'),
      viewerPanel: document.getElementById('srViewerPanel'),
      viewerTitle: document.getElementById('srViewerTitle'),
      viewerMeta: document.getElementById('srViewerMeta'),
      viewerDownloadBtn: document.getElementById('srViewerDownloadBtn'),
      viewerFullscreenBtn: document.getElementById('srViewerFullscreenBtn'),
      viewerToolbar: document.getElementById('srViewerToolbar'),
      pdfPageControls: document.getElementById('srPdfPageControls'),
      prevPageBtn: document.getElementById('srPrevPageBtn'),
      nextPageBtn: document.getElementById('srNextPageBtn'),
      pageIndicator: document.getElementById('srPageIndicator'),
      zoomOutBtn: document.getElementById('srZoomOutBtn'),
      zoomInBtn: document.getElementById('srZoomInBtn'),
      zoomReadout: document.getElementById('srZoomReadout'),
      fitWidthBtn: document.getElementById('srFitWidthBtn'),
      fitPageBtn: document.getElementById('srFitPageBtn'),
      printDocBtn: document.getElementById('srPrintDocBtn'),
      mobileBackBtn: document.getElementById('srMobileBackBtn'),
      canvasStage: document.getElementById('srCanvasStage')
    };

    state.department = resolveInitialDeptFromUrl();
    hydrateIcons(document);
    wireEvents();
    loadReports();
  });
})();
