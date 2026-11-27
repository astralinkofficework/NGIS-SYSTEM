/**
 * NGIS Student Notebook — Unified File Preview Engine
 * Supports private authenticated streaming for PDF (pdf.js), Images (zoom & pan),
 * Plain Text (UTF-8), and safe local metadata + download cards for Office formats.
 */
(function (window, document) {
  "use strict";

  var modalEl = null;
  var activeBlobUrl = null;
  var pdfDoc = null;
  var pdfPageNum = 1;
  var pdfScale = 1.15;
  var imgZoom = 1;
  var imgPan = { x: 0, y: 0, dragging: false, startX: 0, startY: 0 };
  var pdfScriptPromise = null;

  function ensurePdfJs() {
    if (window.pdfjsLib) {
      window.pdfjsLib.GlobalWorkerOptions.workerSrc = "../../assets/vendor/pdfjs/pdf.worker.min.js";
      return Promise.resolve(window.pdfjsLib);
    }
    if (pdfScriptPromise) return pdfScriptPromise;
    pdfScriptPromise = new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = "../../assets/vendor/pdfjs/pdf.min.js";
      s.onload = function () {
        if (window.pdfjsLib) {
          window.pdfjsLib.GlobalWorkerOptions.workerSrc = "../../assets/vendor/pdfjs/pdf.worker.min.js";
          resolve(window.pdfjsLib);
        } else {
          reject(new Error("PDF viewer engine failed to load."));
        }
      };
      s.onerror = function () { reject(new Error("Could not load local PDF.js engine.")); };
      document.head.appendChild(s);
    });
    return pdfScriptPromise;
  }

  function authHeaders() {
    var h = {};
    if (window.NGISAuth && typeof window.NGISAuth.getToken === "function") {
      var tok = window.NGISAuth.getToken();
      if (tok) h["Authorization"] = "Bearer " + tok;
    }
    return h;
  }

  async function fetchBlobUrl(url) {
    var res = await fetch(url, { headers: authHeaders() });
    if (!res.ok) throw new Error("Unable to load private file (HTTP " + res.status + ").");
    return await res.blob();
  }

  async function triggerDownload(itemId, filename) {
    try {
      var res = await fetch("/api/notebook/files/" + encodeURIComponent(itemId) + "/download", {
        headers: authHeaders()
      });
      if (!res.ok) throw new Error("Download failed (" + res.status + ")");
      var blob = await res.blob();
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = filename || "download";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 2500);
    } catch (err) {
      if (window.NGIS_UX && window.NGIS_UX.toast) {
        window.NGIS_UX.toast(err.message || "Failed to download file.", "error");
      } else {
        alert(err.message || "Failed to download file.");
      }
    }
  }

  function closePreview() {
    if (activeBlobUrl) {
      URL.revokeObjectURL(activeBlobUrl);
      activeBlobUrl = null;
    }
    pdfDoc = null;
    if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(function () {});
    }
    if (modalEl) {
      modalEl.remove();
      modalEl = null;
    }
  }

  function fmtSize(bytes) {
    var b = Number(bytes || 0);
    if (b < 1024) return b + " B";
    if (b < 1024 * 1024) return (b / 1024).toFixed(1) + " KB";
    return (b / (1024 * 1024)).toFixed(2) + " MB";
  }

  async function renderPdfPage(canvasWrap) {
    if (!pdfDoc || !canvasWrap) return;
    var page = await pdfDoc.getPage(pdfPageNum);
    var viewport = page.getViewport({ scale: pdfScale });
    var canvas = canvasWrap.querySelector("canvas") || document.createElement("canvas");
    canvas.className = "nb-pdf-canvas";
    var ctx = canvas.getContext("2d");
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.floor(viewport.width * dpr);
    canvas.height = Math.floor(viewport.height * dpr);
    canvas.style.width = Math.floor(viewport.width) + "px";
    canvas.style.height = Math.floor(viewport.height) + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!canvas.parentElement) {
      canvasWrap.innerHTML = "";
      canvasWrap.appendChild(canvas);
    }
    await page.render({ canvasContext: ctx, viewport: viewport }).promise;
    var pageInd = modalEl && modalEl.querySelector("#nbPrevPageStatus");
    if (pageInd) pageInd.textContent = "Page " + pdfPageNum + " of " + pdfDoc.numPages;
    var zoomInd = modalEl && modalEl.querySelector("#nbPrevZoomStatus");
    if (zoomInd) zoomInd.textContent = Math.round(pdfScale * 100) + "%";
  }

  async function openPreview(item) {
    closePreview();
    if (!item || !item.id) return;

    var ext = String(item.file_ext || "").toLowerCase();
    var isPdf = ext === "pdf";
    var isImg = ["png", "jpg", "jpeg", "webp"].indexOf(ext) !== -1;
    var isTxt = ext === "txt";
    var isOffice = ["docx", "pptx", "xlsx"].indexOf(ext) !== -1;

    modalEl = document.createElement("div");
    modalEl.className = "ngis-dialog-backdrop is-visible nb-preview-backdrop";
    modalEl.setAttribute("role", "dialog");
    modalEl.setAttribute("aria-modal", "true");
    modalEl.setAttribute("aria-label", "Preview " + (item.title || "File"));

    var controlsHtml = "";
    if (isPdf) {
      controlsHtml =
        '<button type="button" class="nb-prev-btn" id="nbPrevPdfPrev" title="Previous page">Prev</button>' +
        '<span class="nb-prev-status" id="nbPrevPageStatus">Page 1</span>' +
        '<button type="button" class="nb-prev-btn" id="nbPrevPdfNext" title="Next page">Next</button>' +
        '<span class="nb-prev-sep"></span>' +
        '<button type="button" class="nb-prev-btn" id="nbPrevZoomOut" title="Zoom out">−</button>' +
        '<span class="nb-prev-status" id="nbPrevZoomStatus">115%</span>' +
        '<button type="button" class="nb-prev-btn" id="nbPrevZoomIn" title="Zoom in">+</button>' +
        '<button type="button" class="nb-prev-btn" id="nbPrevFitW">Fit Width</button>' +
        '<button type="button" class="nb-prev-btn" id="nbPrevFitP">Fit Page</button>';
    } else if (isImg) {
      controlsHtml =
        '<button type="button" class="nb-prev-btn" id="nbPrevZoomOut" title="Zoom out">−</button>' +
        '<span class="nb-prev-status" id="nbPrevZoomStatus">100%</span>' +
        '<button type="button" class="nb-prev-btn" id="nbPrevZoomIn" title="Zoom in">+</button>' +
        '<button type="button" class="nb-prev-btn" id="nbPrevZoomReset">Reset</button>';
    }

    modalEl.innerHTML =
      '<div class="nb-preview-shell">' +
        '<div class="nb-preview-topbar">' +
          '<div class="nb-preview-title-wrap">' +
            '<span class="nb-preview-ext">' + ext.toUpperCase() + '</span>' +
            '<h3 class="nb-preview-title"></h3>' +
          '</div>' +
          '<div class="nb-preview-actions">' +
            controlsHtml +
            '<button type="button" class="nb-prev-btn" id="nbPrevFull" title="Toggle Fullscreen">Fullscreen</button>' +
            '<button type="button" class="btn btn-primary btn-sm" id="nbPrevDownload">Download</button>' +
            '<button type="button" class="nb-prev-close" id="nbPrevClose" aria-label="Close preview">&times;</button>' +
          '</div>' +
        '</div>' +
        '<div class="nb-preview-stage" id="nbPrevStage"><div class="nb-prev-loading">Loading private file preview…</div></div>' +
      '</div>';

    modalEl.querySelector(".nb-preview-title").textContent = item.title || "Untitled";
    document.body.appendChild(modalEl);

    modalEl.querySelector("#nbPrevClose").addEventListener("click", closePreview);
    modalEl.addEventListener("click", function (e) { if (e.target === modalEl) closePreview(); });
    modalEl.querySelector("#nbPrevDownload").addEventListener("click", function () { triggerDownload(item.id, item.title); });
    modalEl.querySelector("#nbPrevFull").addEventListener("click", function () {
      var sh = modalEl.querySelector(".nb-preview-shell");
      if (!document.fullscreenElement && sh && sh.requestFullscreen) {
        sh.requestFullscreen().catch(function () {});
      } else if (document.exitFullscreen) {
        document.exitFullscreen().catch(function () {});
      }
    });

    var stage = modalEl.querySelector("#nbPrevStage");
    var contentUrl = "/api/notebook/files/" + encodeURIComponent(item.id) + "/content";

    try {
      if (isOffice) {
        stage.innerHTML =
          '<div class="nb-office-preview-card">' +
            '<div class="nb-office-badge">' + ext.toUpperCase() + ' Document</div>' +
            '<h4 class="nb-office-name"></h4>' +
            '<p class="nb-office-meta">Size: ' + fmtSize(item.size_bytes) + ' &middot; Folder: ' + (item.folder_name || "My Drive") + '</p>' +
            '<p class="nb-office-note">Direct browser editing for Office binaries (' + ext.toUpperCase() + ') is not enabled. Download this file securely to open it in your local application.</p>' +
            '<button type="button" class="btn btn-primary" id="nbOfficeDlBtn">Download ' + ext.toUpperCase() + ' File</button>' +
          '</div>';
        stage.querySelector(".nb-office-name").textContent = item.title || "Document";
        stage.querySelector("#nbOfficeDlBtn").addEventListener("click", function () { triggerDownload(item.id, item.title); });
        return;
      }

      var blob = await fetchBlobUrl(contentUrl);

      if (isImg) {
        activeBlobUrl = URL.createObjectURL(blob);
        imgZoom = 1;
        imgPan = { x: 0, y: 0, dragging: false, startX: 0, startY: 0 };
        stage.innerHTML = '<div class="nb-img-viewport"><img class="nb-img-preview" alt=""></div>';
        var img = stage.querySelector("img");
        img.src = activeBlobUrl;
        img.alt = item.title || "Image preview";

        var applyImgTf = function () {
          img.style.transform = "translate(" + imgPan.x + "px, " + imgPan.y + "px) scale(" + imgZoom + ")";
          var zEl = modalEl.querySelector("#nbPrevZoomStatus");
          if (zEl) zEl.textContent = Math.round(imgZoom * 100) + "%";
        };
        modalEl.querySelector("#nbPrevZoomIn").addEventListener("click", function () { imgZoom = Math.min(4, imgZoom + 0.25); applyImgTf(); });
        modalEl.querySelector("#nbPrevZoomOut").addEventListener("click", function () { imgZoom = Math.max(0.4, imgZoom - 0.25); applyImgTf(); });
        modalEl.querySelector("#nbPrevZoomReset").addEventListener("click", function () { imgZoom = 1; imgPan.x = 0; imgPan.y = 0; applyImgTf(); });
        img.addEventListener("pointerdown", function (e) {
          imgPan.dragging = true;
          imgPan.startX = e.clientX - imgPan.x;
          imgPan.startY = e.clientY - imgPan.y;
          img.setPointerCapture && img.setPointerCapture(e.pointerId);
        });
        img.addEventListener("pointermove", function (e) {
          if (!imgPan.dragging) return;
          imgPan.x = e.clientX - imgPan.startX;
          imgPan.y = e.clientY - imgPan.startY;
          applyImgTf();
        });
        img.addEventListener("pointerup", function () { imgPan.dragging = false; });
      } else if (isTxt) {
        var txt = await blob.text();
        var pre = document.createElement("pre");
        pre.className = "nb-txt-preview";
        pre.textContent = txt;
        stage.innerHTML = "";
        stage.appendChild(pre);
      } else if (isPdf) {
        var lib = await ensurePdfJs();
        var ab = await blob.arrayBuffer();
        pdfDoc = await lib.getDocument({ data: new Uint8Array(ab) }).promise;
        pdfPageNum = 1;
        pdfScale = 1.15;
        stage.innerHTML = '<div class="nb-pdf-wrap"></div>';
        var wrap = stage.querySelector(".nb-pdf-wrap");
        await renderPdfPage(wrap);

        modalEl.querySelector("#nbPrevPdfPrev").addEventListener("click", function () {
          if (pdfPageNum > 1) { pdfPageNum--; renderPdfPage(wrap); }
        });
        modalEl.querySelector("#nbPrevPdfNext").addEventListener("click", function () {
          if (pdfDoc && pdfPageNum < pdfDoc.numPages) { pdfPageNum++; renderPdfPage(wrap); }
        });
        modalEl.querySelector("#nbPrevZoomIn").addEventListener("click", function () {
          pdfScale = Math.min(2.8, pdfScale + 0.2); renderPdfPage(wrap);
        });
        modalEl.querySelector("#nbPrevZoomOut").addEventListener("click", function () {
          pdfScale = Math.max(0.5, pdfScale - 0.2); renderPdfPage(wrap);
        });
        modalEl.querySelector("#nbPrevFitW").addEventListener("click", async function () {
          var pg = await pdfDoc.getPage(pdfPageNum);
          var base = pg.getViewport({ scale: 1 });
          pdfScale = Math.max(0.5, Math.min(2.5, (stage.clientWidth - 48) / base.width));
          renderPdfPage(wrap);
        });
        modalEl.querySelector("#nbPrevFitP").addEventListener("click", async function () {
          var pg = await pdfDoc.getPage(pdfPageNum);
          var base = pg.getViewport({ scale: 1 });
          var sw = (stage.clientWidth - 48) / base.width;
          var sh = (stage.clientHeight - 36) / base.height;
          pdfScale = Math.max(0.4, Math.min(2.5, Math.min(sw, sh)));
          renderPdfPage(wrap);
        });
      }
    } catch (err) {
      stage.innerHTML = '<div class="nb-office-preview-card"><p class="nb-office-note"></p><button type="button" class="btn btn-primary" id="nbErrDl">Download File Instead</button></div>';
      stage.querySelector(".nb-office-note").textContent = err.message || "Preview unavailable.";
      stage.querySelector("#nbErrDl").addEventListener("click", function () { triggerDownload(item.id, item.title); });
    }
  }

  window.NGISNotebookPreview = {
    open: openPreview,
    close: closePreview,
    download: triggerDownload
  };
})(window, document);
