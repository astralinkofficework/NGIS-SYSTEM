/**
 * ============================================================================
 * NGIS Bulk Academic Reports Upload Wizard v2 (teacher-reports.html)
 * ----------------------------------------------------------------------------
 * Three-step workflow (Upload -> Match Students -> Review) wired to the
 * server-side pipeline in bulk_reports_api.py:
 *   GET  /api/academic/transcripts/bulk/context
 *   POST /api/academic/transcripts/bulk/upload            (real backend progress)
 *   GET  /api/academic/transcripts/bulk/<id>/status       (poll)
 *   POST /api/academic/transcripts/bulk/<id>/cancel
 *   GET  /api/academic/transcripts/bulk/<id>/preview/<itemId>
 *   POST /api/academic/transcripts/bulk/<id>/item/<itemId>/replace
 *   POST /api/academic/transcripts/bulk/<id>/submit       (server-validated)
 *   GET  /api/academic/transcripts/bulk/submit/<id>/status
 *   POST /api/academic/transcripts/bulk/undo/<undoId>     (12s server ledger)
 *
 * v2 redesign (MASTER MVP spec):
 *   - White popup header (Back / title / Close vertically aligned, thin divider).
 *   - Step 1 file preview card replaces the dropzone after selection.
 *   - Step 2 green progress ring + vertical animated checklist with real
 *     backend counts ("Detecting files..." until the total is known).
 *   - Step 3 scroll-locked review workspace: tabs + search + table header +
 *     footer stay visible; only rows scroll. Sticky thead.
 *   - Compact 52px rows; inline student selector opens only on click
 *     (fixed-position dropdown, keyboard navigation, never clipped);
 *     suggestions clearly labeled, never auto-assigned or pre-filled.
 *   - Duplicates: compact Resolve action expands Keep existing / Replace /
 *     Exclude; never silently overwrites.
 *   - Footer counts "N ready · N need review · N excluded", Exclude Unresolved,
 *     Submit Reports (N) blocked while unresolved rows remain.
 *
 * Standards (AGENTS.md): thin outlined SVG icons via data-ngis-icon, semantic
 * status badges (green/yellow/red/gray), no bold typography, real progress
 * only (never simulated), shared Undo toast, reduced-motion respected.
 * ============================================================================
 */
(function (window, document) {
  "use strict";

  var MAX_FILES = 250;
  var MAX_FILE_BYTES = 15 * 1024 * 1024;
  var ALLOWED_EXT = ["pdf", "png", "jpg", "jpeg", "webp"];
  var POLL_MS = 500;
  var uploadFeedback = null, uploadRun = 0, uploadStarting = false;
  var statusBusy = false, statusFailures = 0, uploadCancelling = false;

  function releaseUploadFeedback() {
    uploadRun++;
    uploadStarting = false;
    statusBusy = false;
    uploadCancelling = false;
    if (uploadFeedback) uploadFeedback.close();
    uploadFeedback = null;
  }
  var RING_C = 2 * Math.PI * 48; // r=48

  var $ = function (id) { return document.getElementById(id); };
  var token = function () {
    return (window.NGISAuth && window.NGISAuth.getToken()) || "mock-jwt-token-teacher";
  };

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fmtBytes(b) {
    if (!b && b !== 0) return "";
    if (b < 1024 * 1024) return (b / 1024).toFixed(1) + " KB";
    return (b / (1024 * 1024)).toFixed(2) + " MB";
  }
  function fmtElapsed(ms) {
    var s = Math.max(0, Math.floor(ms / 1000));
    var m = Math.floor(s / 60);
    return (m > 0 ? m + "m " : "") + (s % 60) + "s";
  }
  function toast(msg, kind) {
    if (window.toast) window.toast(msg, kind || "info");
  }
  function hydrate(el) {
    if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(el);
  }

  /* ── Semantic status badges (status-badges.css, loaded via layout.js) ── */
  var BADGE_CLASS = {
    "Matched": "status-badge status-success",
    "Confirmed": "status-badge status-success",
    "Ready": "status-badge status-success",
    "Uploaded": "status-badge status-success",
    "Needs Review": "status-badge status-pending",
    "Unmatched": "status-badge status-pending",
    "Duplicate": "status-badge status-pending",
    "Invalid File": "status-badge status-error",
    "Failed": "status-badge status-error",
    "Excluded": "status-badge status-neutral",
    "Skipped": "status-badge status-neutral"
  };
  function badge(status) {
    return '<span class="' + (BADGE_CLASS[status] || "status-badge status-neutral") + '">' + esc(status) + "</span>";
  }

  var S = {
    step: 1,
    mode: null,          // 'zip' | 'files'
    zipFile: null,
    files: [],
    context: null,
    batchId: null,
    items: [],
    students: [],
    existingByStudent: {}, // existing report index from the backend (silent-overwrite guard)
    reviewFilter: "all",
    reviewQuery: "",
    pollTimer: null,
    submitId: null,
    submitPollTimer: null,
    elapsedTimer: null,
    t0: 0,
    submitting: false,
    replacingItemId: null,
    lastSubmission: null,
    editingItemId: null,   // inline student selector open on this row
    resolveItemId: null,   // duplicate resolution expansion on this row
    ddActiveIndex: -1,     // keyboard index in open dropdown
    ddOptions: [],         // current dropdown options (student objects)
    reviewAnimated: false  // stagger only on first render of step 3
  };

  /* ════════════════════ Step navigation & overlay ════════════════════ */

  function showStep(n) {
    S.step = n;
    closeAssignUI();
    S.resolveItemId = null;
    [1, 2, 3].forEach(function (i) {
      var el = $("bwStep" + i);
      if (!el) return;
      var active = i === n;
      el.classList.toggle("hidden", !active);
      el.classList.remove("bw-slide-l", "bw-slide-r");
      if (active) {
        void el.offsetWidth; // restart animation
        el.classList.add(n >= i ? "bw-slide-l" : "bw-slide-r");
      }
    });
    document.querySelectorAll("#bwStepsInd [data-step]").forEach(function (pill) {
      var idx = Number(pill.getAttribute("data-step"));
      pill.classList.toggle("active", idx === n);
      pill.classList.toggle("done", idx < n);
    });
    var card = $("bwCard");
    if (card) card.classList.toggle("bw-wide", n === 3);
    // Review step locks popup scroll; only rows scroll.
    var body = $("bwBody");
    if (body) body.classList.toggle("bw-body-review", n === 3);
    var foot = $("bwReviewFooterBtns");
    var subm = $("bwSubmittingView");
    var done = $("bwDoneView");
    if (foot) foot.classList.toggle("hidden", n !== 3);
    if (subm) subm.classList.add("hidden");
    if (done && n !== 3) done.classList.add("hidden");
    updateStep1State();
  }

  window.BWopen = function () {
    var overlay = $("bulkWizardOverlay");
    if (!overlay) return;
    resetWizard();
    overlay.classList.remove("hidden");
    requestAnimationFrame(function () { overlay.classList.add("bw-open"); });
    if (window.NGIS_MODAL_LOCK) NGIS_MODAL_LOCK.lock();
    else document.body.style.overflow = "hidden";
    loadContext();
    showStep(1);
  };

  window.BWclose = function (force) {
    if (!force && uploadStarting) return;
    if (!force && S.step === 2 && S.batchId && !S.submitting) {
      if (!window.confirm("Processing is still running. Cancel the bulk upload and close?")) return;
      BWcancel(true);
      return;
    }
    var overlay = $("bulkWizardOverlay");
    if (!overlay) return;
    overlay.classList.remove("bw-open");
    releaseUploadFeedback();
    if (window.NGIS_MODAL_LOCK) NGIS_MODAL_LOCK.unlock();
    else document.body.style.overflow = "";
    setTimeout(function () { overlay.classList.add("hidden"); }, 220);
    stopTimers();
  };

  /* Step-aware Back: step1 closes, step2 cancels processing, step3 discards review */
  window.BWback = function () {
    if (S.step === 1) { BWclose(); return; }
    if (S.step === 2) { BWcancel(); return; }
    if (S.step === 3) {
      if (!window.confirm("Going back to Upload will discard this review session. Continue?")) return;
      discardBatchToUpload();
    }
  };

  function discardBatchToUpload() {
    stopTimers();
    var bid = S.batchId;
    S.batchId = null;
    S.items = [];
    S.students = [];
    if (bid) {
      fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(bid) + "/cancel", {
        method: "POST", headers: { "Authorization": "Bearer " + token() }
      }).catch(function () { /* temp files expire server-side */ });
    }
    showStep(1);
  }

  function resetWizard() {
    stopTimers();
    releaseUploadFeedback();
    S.mode = null; S.zipFile = null; S.files = [];
    S.batchId = null; S.items = []; S.students = [];
    S.reviewFilter = "all"; S.reviewQuery = "";
    S.submitId = null; S.submitting = false;
    S.replacingItemId = null; S.lastSubmission = null;
    S.editingItemId = null; S.resolveItemId = null;
    S.reviewAnimated = false;
    var search = $("bwReviewSearch"); if (search) search.value = "";
    ["bwZipInput", "bwFolderInput", "bwFileInput", "bwReplaceInput"].forEach(function (id) {
      var i = $(id); if (i) i.value = "";
    });
    var err = $("bwStep1Error"); if (err) err.classList.add("hidden");
  }

  function stopTimers() {
    if (S.pollTimer) { clearInterval(S.pollTimer); S.pollTimer = null; }
    if (S.submitPollTimer) { clearInterval(S.submitPollTimer); S.submitPollTimer = null; }
    if (S.elapsedTimer) { clearInterval(S.elapsedTimer); S.elapsedTimer = null; }
  }

  /* ════════════════════ Context ════════════════════ */

  function currentContextParams() {
    var cohort = ($("cohort-select") && $("cohort-select").value) || "10A";
    var term = ($("term-select") && $("term-select").value) || "Semester 1";
    return {
      classGrade: "Grade " + String(cohort).replace(/^Grade\s+/, ""),
      department: "english",
      term: term,
      reportingPeriod: term,
      academicYear: "2025\u20132026"
    };
  }

  function loadContext() {
    var line = $("bwContextLine");
    var p = currentContextParams();
    if (line) {
      line.textContent = p.classGrade + " \u00b7 English Language \u00b7 " + p.term + " \u00b7 " + p.academicYear;
    }
    var q = Object.keys(p).map(function (k) { return k + "=" + encodeURIComponent(p[k]); }).join("&");
    fetch("/api/academic/transcripts/bulk/context?" + q, {
      headers: { "Authorization": "Bearer " + token() }
    })
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (j && j.success && j.context) {
          S.context = j.context;
          if (line) {
            line.textContent = j.context.classGrade + " \u00b7 " + j.context.departmentLabel +
              " \u00b7 " + j.context.reportingPeriod + " \u00b7 " + j.context.academicYear;
          }
        }
      })
      .catch(function () { /* context line stays with local values */ });
  }

  /* ════════════════════ Step 1 — selection ════════════════════ */

  function extOf(name) {
    var i = String(name).lastIndexOf(".");
    return i < 0 ? "" : name.slice(i + 1).toLowerCase();
  }

  function setSelection(mode, zipFile, files) {
    S.mode = mode; S.zipFile = zipFile || null; S.files = files || [];
    showStep1Error("");
    updateStep1State();
  }

  function showStep1Error(msg) {
    var el = $("bwStep1Error");
    if (!el) return;
    if (msg) { el.textContent = msg; el.classList.remove("hidden"); }
    else el.classList.add("hidden");
  }

  window.BWpickZip = function () { var i = $("bwZipInput"); if (i) i.click(); };
  window.BWpickFolder = function () { var i = $("bwFolderInput"); if (i) i.click(); };
  window.BWpickFiles = function () { var i = $("bwFileInput"); if (i) i.click(); };
  window.BWclearSelection = function () { resetWizard(); showStep(1); };
  window.BWreplaceSelection = function () {
    if (S.mode === "zip") BWpickZip();
    else if (S.mode === "files") BWpickFolder();
  };

  function onZipSelected(input) {
    var f = input.files && input.files[0];
    if (!f) return;
    if (extOf(f.name) !== "zip") {
      showStep1Error("The selected file is not a ZIP archive. Please choose a .zip file.");
      input.value = ""; return;
    }
    if (f.size > MAX_FILE_BYTES * 8) {
      showStep1Error("ZIP archive exceeds the 120 MB upload limit.");
      input.value = ""; return;
    }
    setSelection("zip", f, []);
  }

  function onFilesSelected(input) {
    var all = Array.prototype.slice.call(input.files || []);
    var ignored = [], valid = [];
    all.forEach(function (f) {
      var name = f.name || "";
      if (/^(\.|__MACOSX)/.test(name) || /\.(DS_Store)$/i.test(name)) return;
      // webkitRelativePath folders: keep original basename for matching
      var ext = extOf(name);
      if (ALLOWED_EXT.indexOf(ext) < 0) { ignored.push(name); return; }
      if (f.size > MAX_FILE_BYTES) { ignored.push(name + " (over 15 MB)"); return; }
      valid.push(f);
    });
    if (valid.length > MAX_FILES) {
      showStep1Error("Selection contains " + valid.length + " documents. The batch limit is " + MAX_FILES + " files.");
      input.value = ""; return;
    }
    if (!valid.length) {
      showStep1Error("No supported report documents (PDF, PNG, JPG, WEBP) found in the selection.");
      input.value = ""; return;
    }
    setSelection("files", null, valid);
    if (ignored.length) {
      showStep1Error(ignored.length + " file(s) skipped: unsupported format or over 15 MB \u2014 " +
        ignored.slice(0, 3).join(", ") + (ignored.length > 3 ? "\u2026" : ""));
    }
  }

  function updateStep1State() {
    if (S.step !== 1) return;
    var dz = $("bwDropzone");
    var card = $("bwFileCard");
    var cont = $("bwContinueBtn");
    var hasZip = S.mode === "zip" && S.zipFile;
    var hasFiles = S.mode === "files" && S.files.length > 0;
    if (hasZip) {
      if (dz) dz.classList.add("hidden");
      if (card) {
        card.classList.remove("hidden");
        $("bwFileName").textContent = S.zipFile.name;
        $("bwFileMeta").textContent = "ZIP archive \u00b7 " + fmtBytes(S.zipFile.size);
        var ic = card.querySelector(".bw-file-card-icon");
        if (ic) ic.setAttribute("data-ngis-icon", "archive");
        hydrate(card);
      }
    } else if (hasFiles) {
      if (dz) dz.classList.add("hidden");
      if (card) {
        card.classList.remove("hidden");
        var total = S.files.reduce(function (a, f) { return a + (f.size || 0); }, 0);
        $("bwFileName").textContent = S.files.length === 1 ? S.files[0].name : S.files.length + " report documents";
        $("bwFileMeta").textContent =
          (S.files.length === 1 ? "Document \u00b7 " + fmtBytes(S.files[0].size)
                                : S.files.length + " documents \u00b7 " + fmtBytes(total));
        var ic2 = card.querySelector(".bw-file-card-icon");
        if (ic2) ic2.setAttribute("data-ngis-icon", "documents");
        hydrate(card);
      }
    } else {
      if (dz) dz.classList.remove("hidden");
      if (card) card.classList.add("hidden");
    }
    if (cont) cont.disabled = !(hasZip || hasFiles);
  }

  /* ════════════════════ Step 2 — processing (real backend progress) ════════════════════ */

  function setRing(pct) {
    var ring = $("bwRingFg");
    var pctEl = $("bwRingPct");
    if (ring) ring.style.strokeDashoffset = String(RING_C * (1 - Math.min(100, Math.max(0, pct)) / 100));
    if (pctEl) pctEl.textContent = Math.round(pct) + "%";
  }

  /* Vertical animated checklist with honest per-stage notes */
  function paintChecklist(d) {
    var stages = ["extracting", "validating", "matching", "preparing"];
    var labels = {
      extracting: "Extracting files",
      validating: "Validating documents",
      matching: "Matching students",
      preparing: "Preparing review"
    };
    var done = d.completedStages || [];
    var cur = d.stage;
    var total = d.totalFiles || 0;
    var wrap = $("bwChecklist");
    if (!wrap) return;
    wrap.innerHTML = stages.map(function (st) {
      var isDone = done.indexOf(st) >= 0;
      var isActive = !isDone && cur === st;
      var icon, note;
      if (isDone) {
        icon = '<span data-ngis-icon="checkCircle" data-icon-size="18"></span>';
        note = stageDoneNote(st, d);
      } else if (isActive) {
        icon = '<span class="bw-spin"></span>';
        note = stageActiveNote(st, d);
      } else {
        icon = '<span data-ngis-icon="clock" data-icon-size="16"></span>';
        note = "Waiting\u2026";
      }
      var cls = "bw-check-row" + (isDone ? " done" : "") + (isActive ? " active" : "") + (!isDone && !isActive ? " was-waiting" : "");
      return '<div class="' + cls + '"><span class="bw-check-icon">' + icon + '</span>' +
        '<span class="bw-check-label">' + labels[st] + '</span>' +
        '<span class="bw-check-note">' + note + '</span></div>';
    }).join("");
    hydrate(wrap);
  }

  function stageDoneNote(st, d) {
    var total = d.totalFiles || 0;
    if (st === "extracting") return total ? total + " files found" : "Done";
    if (st === "validating") return (d.validFiles != null) ? d.validFiles + " valid" : "Done";
    if (st === "matching") return (d.matchedFiles != null) ? d.matchedFiles + " matched" : "Done";
    return "Done";
  }

  function stageActiveNote(st, d) {
    var total = d.totalFiles || 0;
    var proc = d.processedFiles || 0;
    if (st === "extracting") return total ? total + " files" : "Scanning\u2026";
    if (st === "validating") return total ? proc + " of " + total : "Checking\u2026";
    if (st === "matching") return total ? proc + " of " + total : "Matching\u2026";
    return "Preparing\u2026";
  }

  window.BWstartProcessing = function () {
    if (S.submitting || uploadStarting || S.step === 2) return;
    if (!(S.mode === "zip" ? S.zipFile : S.files.length)) return;
    releaseUploadFeedback();
    var run = uploadRun;
    uploadStarting = true;
    statusFailures = 0;
    var p = currentContextParams();
    var fd = new FormData();
    fd.append("classGrade", p.classGrade);
    fd.append("department", p.department);
    fd.append("departmentLabel", "English Language");
    fd.append("term", p.term);
    fd.append("reportingPeriod", p.reportingPeriod);
    fd.append("academicYear", p.academicYear);
    if (S.mode === "zip") fd.append("zipFile", S.zipFile);
    else S.files.forEach(function (f) { fd.append("files", f, f.name); });
    if (window.NGIS_UPLOAD) {
      window.NGIS_UPLOAD.ignore(fd);
      uploadFeedback = window.NGIS_UPLOAD.begin({
        files: S.mode === "zip" ? [S.zipFile] : S.files,
        onReturn: function () { BWbackFromError(); }
      });
    }

    showStep(2);
    setRing(0);
    paintChecklist({ completedStages: [], stage: "extracting" });
    $("bwActivity").textContent = "Uploading selected files...";
    $("bwFilesStat").textContent = "Detecting files...";
    $("bwElapsed").textContent = "0s";
    $("bwCancelBtn").classList.remove("hidden");
    $("bwProcessBackBtn").classList.add("hidden");
    $("bwProcessError").classList.add("hidden");
    S.t0 = Date.now();
    S.elapsedTimer = setInterval(function () {
      $("bwElapsed").textContent = fmtElapsed(Date.now() - S.t0);
    }, 1000);

    fetch("/api/academic/transcripts/bulk/upload", {
      method: "POST",
      headers: { "Authorization": "Bearer " + token() },
      body: fd
    })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (_ref) {
        if (run !== uploadRun) return;
        uploadStarting = false;
        var ok = _ref.ok, j = _ref.j;
        if (!ok || !j.success || !j.batchId) {
          throw new Error((j && j.error && j.error.message) || "Bulk upload could not be started.");
        }
        S.batchId = j.batchId;
        if (uploadFeedback) uploadFeedback.setCancel(function () { BWcancel(); });
        paintProcessing(j);
        S.pollTimer = setInterval(pollStatus, POLL_MS);
      })
      .catch(function (err) {
        if (run !== uploadRun) return;
        uploadStarting = false;
        stopTimers();
        showProcessingError(err.message || "Upload failed. Please try again.");
      });
  };

  function paintProcessing(d) {
    setRing(d.percent || 0);
    if (uploadFeedback && Number.isFinite(d.percent)) uploadFeedback.progress(d.percent);
    $("bwActivity").textContent = d.activity || "Processing...";
    // Never show "0 of 0 files" — the backend total is not known during upload.
    $("bwFilesStat").textContent = d.totalFiles
      ? (d.processedFiles || 0) + " of " + d.totalFiles + " files"
      : "Detecting files...";
    paintChecklist(d);
  }

  function pollStatus() {
    if (!S.batchId || statusBusy) return;
    var run = uploadRun;
    statusBusy = true;
    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(S.batchId) + "/status", {
      headers: { "Authorization": "Bearer " + token() }
    })
      .then(function (r) { return r.json().then(function (j) {
        if (!r.ok || !j || !j.success) throw new Error("Upload status could not be confirmed.");
        return j;
      }); })
      .then(function (j) {
        if (run !== uploadRun) return;
        statusFailures = 0;
        if (j.status === "ready") {
          stopTimers();
          if (uploadFeedback) uploadFeedback.success();
          S.existingByStudent = j.existingByStudent || {};
          S.items = (j.items || []).map(function (it) {
            return Object.assign({}, it, {
              included: it.included !== undefined ? Boolean(it.included) && it.status !== "Invalid File" : it.status !== "Invalid File",
              studentId: it.studentId || null,
              duplicatePolicy: it.duplicatePolicy || (it.hasExistingReport ? "keep_existing" : "replace")
            });
          });
          S.students = j.students || [];
          S.reviewAnimated = true;
          showStep(3);
          renderReview();
        } else if (j.status === "error") {
          stopTimers();
          showProcessingError(j.error || "Processing failed on the server.");
        } else {
          paintProcessing(j);
        }
      })
      .catch(function () {
        if (run !== uploadRun) return;
        if (++statusFailures >= 3) {
          stopTimers();
          showProcessingError("Upload status could not be confirmed. Check your connection, then return to the form.");
        }
      }).finally(function () { if (run === uploadRun) statusBusy = false; });
  }

  function showProcessingError(msg) {
    if (uploadFeedback) uploadFeedback.error(msg);
    var el = $("bwProcessError");
    if (!el) return;
    el.textContent = msg;
    el.classList.remove("hidden");
    $("bwCancelBtn").classList.add("hidden");
    var back = $("bwProcessBackBtn");
    if (back) back.classList.remove("hidden");
  }

  window.BWcancel = function (silent) {
    if (uploadStarting || uploadCancelling) return;
    uploadCancelling = true;
    var bid = S.batchId;
    stopTimers();
    // Invalidate any status response already in flight before cancelling.
    var run = ++uploadRun;
    statusBusy = false;
    if (uploadFeedback) uploadFeedback.setCancel(null);
    var finish = function () {
      releaseUploadFeedback();
      S.batchId = null;
      showStep(1);
      if (silent) BWclose(true);
      if (!silent) toast("Bulk upload cancelled. Temporary files were removed.", "info");
    };
    if (!bid) { finish(); return; }
    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(bid) + "/cancel", {
      method: "POST", headers: { "Authorization": "Bearer " + token() }
    }).then(function (r) { return r.json().then(function (j) {
      if (run !== uploadRun) return;
      if (!r.ok || !j.success) throw new Error("Cancellation could not be confirmed.");
      finish();
    }); }).catch(function () {
      if (run !== uploadRun) return;
      uploadCancelling = false;
      showProcessingError("Cancellation could not be confirmed. Check your connection before trying again.");
    });
  };

  window.BWbackFromError = function () {
    releaseUploadFeedback();
    stopTimers();
    var el = $("bwProcessError"); if (el) el.classList.add("hidden");
    $("bwProcessBackBtn").classList.add("hidden");
    S.batchId = null;
    showStep(1);
  };

  /* ════════════════════ Step 3 — review & adjust ════════════════════ */

  function statusBucket(it) {
    if (it.included === false || it.status === "Excluded" || it.status === "Skipped") return "excluded";
    if (it.status === "Invalid File") return "review";
    if (it.status === "Matched" && it.studentId && !it.batchDuplicate &&
        !(it.hasExistingReport && it.duplicatePolicy === "keep_existing")) return "matched";
    return "review"; // Needs Review / Duplicate / Unmatched / unresolved duplicate policy
  }

  function matchesReviewQuery(it) {
    if (!S.reviewQuery) return true;
    var q = S.reviewQuery;
    if (it.fileName && it.fileName.toLowerCase().indexOf(q) >= 0) return true;
    if (it.studentId) {
      var st = S.students.find(function (s) { return s.id === it.studentId; });
      if (st && (st.name.toLowerCase().indexOf(q) >= 0 || st.id.toLowerCase().indexOf(q) >= 0)) return true;
    }
    if (it.suggestedStudentId) {
      var sug = S.students.find(function (s) { return s.id === it.suggestedStudentId; });
      if (sug && sug.name.toLowerCase().indexOf(q) >= 0) return true;
    }
    return false;
  }

  function filteredItems() {
    var rows = S.items.filter(function (it) {
      if (S.reviewFilter === "matched") return statusBucket(it) === "matched";
      if (S.reviewFilter === "review") return statusBucket(it) === "review";
      return true;
    });
    if (S.reviewQuery) rows = rows.filter(matchesReviewQuery);
    return rows;
  }

  window.BWonReviewTab = function (tab) {
    S.reviewFilter = tab;
    document.querySelectorAll("#bwReviewTabs [role='tab']").forEach(function (b) {
      var active = b.getAttribute("data-tab") === tab;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", String(active));
    });
    renderReview();
  };

  window.BWonReviewSearch = function (v) {
    S.reviewQuery = String(v || "").trim().toLowerCase();
    renderReview();
  };

  function findStudent(id) {
    return S.students.find(function (s) { return s.id === id; }) || null;
  }

  function renderReview() {
    // Tab counts reflect the same buckets as the filters
    var total = S.items.length;
    var nMatched = S.items.filter(function (it) { return statusBucket(it) === "matched"; }).length;
    var nReview = S.items.filter(function (it) { return statusBucket(it) === "review"; }).length;
    $("bwCountAll").textContent = "(" + total + ")";
    $("bwCountMatched").textContent = "(" + nMatched + ")";
    $("bwCountReview").textContent = "(" + nReview + ")";

    var rows = filteredItems();
    var tbody = $("bwReviewBody");
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="bw-empty">No reports in this view.</td></tr>';
    } else {
      tbody.innerHTML = rows.map(function (it, i) {
        var stagger = S.reviewAnimated && S.step === 3 && S.reviewFilter === "all" && !S.reviewQuery
          ? ' style="animation-delay:' + Math.min(i * 25, 400) + 'ms"'
          : "";
        var rowCls = "bw-row" + (it.included === false ? " bw-row-excluded" : "");

        // ── File cell: preview eye + name + size ──
        var fileCell =
          '<div class="bw-file-cell">' +
          '<button type="button" class="bw-file-preview-btn" onclick="BWpreview(\'' + it.itemId + '\')" aria-label="Preview report document" title="Preview report"><span data-ngis-icon="view" data-icon-size="18"></span></button>' +
          '<div class="bw-file-body"><div class="bw-file-name" title="' + esc(it.fileName) + '">' + esc(it.fileName) + "</div>" +
          '<div class="bw-file-meta">' + esc(it.fileSize || fmtBytes(it.sizeBytes)) + "</div></div></div>";

        // ── Assignment cell: compact view + pencil, or inline selector when editing ──
        var assignCell;
        if (S.editingItemId === it.itemId) {
          assignCell =
            '<div class="bw-assign-picker"><input type="text" class="bw-assign-input" id="bwAssign_' + it.itemId + '"' +
            ' placeholder="Search by student name\u2026" value="" autocomplete="off" aria-label="Search students"' +
            ' oninput="BWassignFilter(\'' + it.itemId + '\', this.value)"' +
            ' onkeydown="BWassignKeydown(event, \'' + it.itemId + '\')">' +
            '<button type="button" class="bw-icon-btn" onclick="BWcloseAssignUI(true)" aria-label="Cancel student selection" title="Cancel"><span data-ngis-icon="close" data-icon-size="18"></span></button>' +
            "</div>";
        } else {
          var st = it.studentId ? findStudent(it.studentId) : null;
          var inner;
          var editBtn =
            '<button type="button" class="bw-edit-btn" onclick="BWopenAssign(\'' + it.itemId + '\')" aria-label="Change student assignment" title="Change student"><span data-ngis-icon="edit" data-icon-size="18"></span></button>';
          if (st) {
            inner =
              '<div class="bw-assign-body"><div class="bw-assign-name">' + esc(st.name) + "</div>" +
              '<div class="bw-assign-meta">' + esc(st.classLabel) + "</div></div>" + editBtn;
          } else {
            var sug = it.suggestedStudentId ? findStudent(it.suggestedStudentId) : null;
            inner =
              '<div class="bw-assign-body"><div class="bw-assign-name bw-assign-select" role="button" tabindex="0" onclick="BWopenAssign(\'' + it.itemId + '\')" onkeydown="if(event.key===\'Enter\'||event.key===\' \'){event.preventDefault();BWopenAssign(\'' + it.itemId + '\');}">Select student.</div>' +
              (sug ? '<div class="bw-assign-suggest">Suggestion only: ' + esc(sug.name) + " \u2014 confirm manually.</div>" : "") +
              "</div>" + editBtn;
          }
          assignCell = '<div class="bw-assign-view">' + inner + "</div>";
        }

        // ── Status cell: badge + compact Resolve action for duplicates ──
        var statusCell = '<div class="bw-status-cell"' + (it.reason ? ' title="' + esc(it.reason) + '"' : "") + ">" + badge(it.status);
        if (it.hasExistingReport && it.included !== false && it.status !== "Invalid File" && S.resolveItemId !== it.itemId) {
          statusCell +=
            '<button type="button" class="bw-resolve-btn" onclick="BWopenResolve(\'' + it.itemId + '\')" aria-label="Resolve duplicate report" title="Resolve duplicate report"><span data-ngis-icon="swapHorizontal" data-icon-size="18"></span></button>';
        }
        statusCell += "</div>";

        // ── Row actions: replace + exclude/include ──
        var excluded = it.included === false;
        var actions =
          '<div class="bw-row-actions">' +
          '<button type="button" class="bw-icon-btn' + (excluded ? "" : " bw-danger-hover") + '" onclick="BWtoggleInclude(\'' + it.itemId + '\')" aria-label="' + (excluded ? "Include report in batch" : "Exclude file from batch") + '" title="' + (excluded ? "Include report" : "Exclude file") + '"><span data-ngis-icon="' + (excluded ? "refresh" : "delete") + '" data-icon-size="18"></span></button>' +
          "</div>";

        var html =
          '<tr data-item-id="' + it.itemId + '" class="' + rowCls + '"' + stagger + ">" +
          '<td class="bw-col-num">' + String(i + 1).padStart(2, "0") + "</td>" +
          '<td class="bw-col-file" data-label="Report File">' + fileCell + "</td>" +
          '<td class="bw-col-assign" data-label="Assigned Student">' + assignCell + "</td>" +
          '<td class="bw-col-status" data-label="Status">' + statusCell + "</td>" +
          '<td class="bw-col-actions" data-label="Actions">' + actions + "</td></tr>";

        // ── Duplicate resolution expansion row ──
        if (S.resolveItemId === it.itemId) {
          var ex = it.existingReport || {};
          html +=
            '<tr class="bw-resolve-row"><td colspan="5"><div class="bw-resolve-inner">' +
            '<span class="bw-resolve-note">This student already has a report' +
            (ex.fileName ? " (" + esc(ex.fileName) + ")" : "") + " for this term. The existing report is never overwritten without your explicit choice.</span>" +
            '<button type="button" class="bw-mini-btn" onclick="BWdupPolicy(\'' + it.itemId + '\', \'keep_existing\')" title="Keep the existing report and exclude this file"><span data-ngis-icon="bookmark" data-icon-size="13"></span><span>Keep existing</span></button>' +
            '<button type="button" class="bw-mini-btn" onclick="BWdupPolicy(\'' + it.itemId + '\', \'replace\')" title="Replace the existing report with this file"><span data-ngis-icon="swapHorizontal" data-icon-size="13"></span><span>Replace report</span></button>' +
            '<button type="button" class="bw-mini-btn bw-btn-danger" onclick="BWdupPolicy(\'' + it.itemId + '\', \'skip\')" title="Exclude this file from the batch"><span data-ngis-icon="delete" data-icon-size="13"></span><span>Exclude file</span></button>' +
            "</div></td></tr>";
        }
        return html;
      }).join("");
      hydrate(tbody);
    }
    S.reviewAnimated = false;
    updateSubmitState();
  }

  function updateSubmitState() {
    var included = S.items.filter(function (it) { return it.included !== false && it.status !== "Invalid File"; });
    // Ready = will actually be submitted: confirmed student, no intra-batch
    // conflict, and not defaulting to keep the existing report (server skips).
    var ready = included.filter(function (it) {
      return it.studentId && !it.batchDuplicate &&
        !(it.hasExistingReport && it.duplicatePolicy === "keep_existing");
    });
    // Need review = included but not submit-ready due to missing/conflicting
    // assignment (keep-existing duplicates are safe defaults, counted as excluded).
    var needReview = included.filter(function (it) {
      return !it.studentId || it.batchDuplicate;
    });
    var invalidIncluded = S.items.filter(function (it) { return it.status === "Invalid File" && it.included !== false; });
    var keepExistingDups = included.filter(function (it) {
      return it.hasExistingReport && it.duplicatePolicy === "keep_existing";
    });
    var excluded = S.items.filter(function (it) {
      return it.included === false || (it.status === "Invalid File" && it.included === false);
    }).concat(keepExistingDups);

    var el = $("bwSubmitSummary");
    if (el) {
      var parts = ['<span class="bw-sum-part">' + ready.length + " ready</span>"];
      if (needReview.length || invalidIncluded.length) {
        parts.push('<span class="bw-sum-part">' + (needReview.length + invalidIncluded.length) + " need review</span>");
      }
      if (excluded.length) parts.push('<span class="bw-sum-part">' + excluded.length + " excluded</span>");
      el.innerHTML = parts.join(" \u00b7 ");
    }
    var count = $("bwSubmitCount");
    if (count) count.textContent = String(ready.length);
    var btn = $("bwSubmitBtn");
    if (btn) btn.disabled = ready.length === 0 || needReview.length > 0 || invalidIncluded.length > 0 || S.submitting;
    var exBtn = $("bwExcludeUnresolvedBtn");
    if (exBtn) exBtn.disabled = (needReview.length + invalidIncluded.length) === 0 || S.submitting;
  }

  /* ── Inline student selector (one active at a time, fixed-position dropdown,
        keyboard navigation, never clipped by the table scroll container) ── */

  function closeAssignUI(rerender) {
    var dd = $("bwAssignDd");
    if (dd) dd.remove();
    if (S.ddResizeObserver) { S.ddResizeObserver.disconnect(); S.ddResizeObserver = null; }
    S.ddActiveIndex = -1;
    S.ddOptions = [];
    if (S.editingItemId && rerender) {
      S.editingItemId = null;
      renderReview();
    } else {
      S.editingItemId = null;
    }
  }

  window.BWcloseAssignUI = function (rerender) { closeAssignUI(rerender === true); };

  window.BWopenAssign = function (itemId) {
    var wasOpen = S.editingItemId === itemId;
    closeAssignUI(S.editingItemId !== null);
    if (wasOpen) return;
    S.editingItemId = itemId;
    renderReview();
    var input = $("bwAssign_" + itemId);
    if (input) {
      input.focus();
      BWassignFilter(itemId, "");
    }
  };

  function positionDropdown(input, dd) {
    var rect = input.getBoundingClientRect();
    /* Width from the UNSCALED layout box (offsetWidth): the global hover
       system may apply a 1.01 scale to table rows, which would inflate
       getBoundingClientRect().width and mismatch the dropdown. */
    var width = Math.max(input.offsetWidth || rect.width, 180);
    width = Math.min(width, window.innerWidth - 24);
    dd.style.width = width + "px";
    dd.style.minWidth = width + "px";
    var left = Math.min(rect.left, window.innerWidth - width - 12);
    dd.style.left = Math.max(12, left) + "px";
    var spaceBelow = window.innerHeight - rect.bottom;
    var ddH = Math.min(240, dd.scrollHeight || 240);
    if (spaceBelow < ddH + 12 && rect.top > ddH + 12) {
      /* Not enough room below — flip up above the input */
      dd.style.top = Math.max(12, rect.top - Math.min(dd.scrollHeight, 240) - 6) + "px";
    } else {
      dd.style.top = (rect.bottom + 6) + "px";
    }
  }

  window.BWassignFilter = function (itemId, q) {
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    var input = $("bwAssign_" + itemId);
    if (!it || !input) return;
    q = String(q || "").trim().toLowerCase();

    var pool;
    if (q) {
      pool = S.students.filter(function (s) {
        return s.name.toLowerCase().indexOf(q) >= 0 ||
          s.id.toLowerCase().indexOf(q) >= 0 ||
          (s.nameKh || "").indexOf(q) >= 0 ||
          (s.classLabel || "").toLowerCase().indexOf(q) >= 0;
      });
    } else {
      // Suggestions first (clearly tagged), then the rest of the roster
      var sugIds = (it.suggestions || []).map(function (s) { return s.id; });
      var sug = sugIds.map(findStudent).filter(Boolean);
      var rest = S.students.filter(function (s) { return sugIds.indexOf(s.id) < 0; });
      pool = sug.concat(rest);
    }
    pool = pool.slice(0, 8);
    S.ddOptions = pool;
    S.ddActiveIndex = pool.length ? 0 : -1;

    var old = $("bwAssignDd");
    if (old) old.remove();
    var dd = document.createElement("div");
    dd.className = "bw-assign-dd";
    dd.id = "bwAssignDd";
    dd.setAttribute("role", "listbox");
    dd.setAttribute("aria-label", "Student options");

    var sugIds2 = (it.suggestions || []).map(function (s) { return s.id; });
    dd.innerHTML = pool.length
      ? pool.map(function (s, i) {
          var isSug = !q && sugIds2.indexOf(s.id) >= 0;
          return '<button type="button" role="option" class="bw-dd-opt' + (i === S.ddActiveIndex ? " is-active" : "") +
            (it.studentId === s.id ? " is-picked" : "") + '" data-index="' + i + '"' +
            ' onclick="BWassignPick(\'' + itemId + '\',\'' + s.id + '\')">' +
            '<span class="bw-dd-name">' + esc(s.name) + (isSug ? '<span class="bw-dd-tag">Suggested</span>' : "") + "</span>" +
            '<span class="bw-dd-meta">' + esc(s.classLabel) + "</span></button>";
        }).join("")
      : '<div class="bw-dd-none">No students match \u201c' + esc(q) + "\u201d in your authorized class.</div>";

    document.body.appendChild(dd);
    positionDropdown(input, dd);
    /* The input's width can still settle after deferred icon hydration
       re-flows the table — track it so the dropdown always matches. */
    if (window.ResizeObserver) {
      if (S.ddResizeObserver) S.ddResizeObserver.disconnect();
      S.ddResizeObserver = new ResizeObserver(function () {
        var live = $("bwAssignDd");
        var liveInput = S.editingItemId && $("bwAssign_" + S.editingItemId);
        if (live && liveInput) positionDropdown(liveInput, live);
      });
      S.ddResizeObserver.observe(input);
    }
    hydrate(dd);
  };

  window.BWassignKeydown = function (e, itemId) {
    var dd = $("bwAssignDd");
    if (!dd) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!S.ddOptions.length) return;
      S.ddActiveIndex = e.key === "ArrowDown"
        ? Math.min(S.ddOptions.length - 1, S.ddActiveIndex + 1)
        : Math.max(0, S.ddActiveIndex - 1);
      dd.querySelectorAll(".bw-dd-opt").forEach(function (opt) {
        opt.classList.toggle("is-active", Number(opt.getAttribute("data-index")) === S.ddActiveIndex);
      });
      var act = dd.querySelector(".bw-dd-opt.is-active");
      if (act && act.scrollIntoView) act.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      e.preventDefault();
      var st = S.ddOptions[S.ddActiveIndex];
      if (st) BWassignPick(itemId, st.id);
    } else if (e.key === "Escape") {
      e.preventDefault();
      closeAssignUI(true);
    }
  };

  window.BWassignPick = function (itemId, studentId) {
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    var st = findStudent(studentId);
    if (!it || !st) return;
    it.studentId = st.id;
    it.studentName = st.name;
    it.suggestedStudentId = null;
    // Silent-overwrite guard: re-check existing reports for the newly assigned
    // student against the backend's existing-report index.
    var existing = S.existingByStudent[st.id];
    it.hasExistingReport = Boolean(existing);
    it.existingReport = existing || null;
    it.duplicatePolicy = existing ? "keep_existing" : (it.duplicatePolicy === "skip" ? "replace" : it.duplicatePolicy);
    it.status = existing ? "Duplicate" : "Matched";
    it.reason = existing
      ? "Student already has a report for this term. Resolve the duplicate before submitting."
      : "Manually confirmed by teacher.";
    recomputeBatchDuplicates();
    closeAssignUI(false);
    renderReview();
  };

  /* Mirrors the backend DUPLICATE_BATCH_STUDENT guard: when two included files
     target the same student, both flip to Duplicate so the conflict is visible
     inline before submission instead of failing at the server. */
  function recomputeBatchDuplicates() {
    var byStudent = {};
    S.items.forEach(function (x) {
      if (x.included !== false && x.studentId && x.status !== "Invalid File") {
        (byStudent[x.studentId] = byStudent[x.studentId] || []).push(x);
      }
    });
    Object.keys(byStudent).forEach(function (sid) {
      var group = byStudent[sid];
      var conflicted = group.length > 1;
      group.forEach(function (x) {
        if (conflicted) {
          x.batchDuplicate = true;
          x.status = "Duplicate";
          x.reason = "Multiple files are assigned to this student. Exclude one before submitting.";
        } else if (x.batchDuplicate) {
          x.batchDuplicate = false;
          x.status = x.hasExistingReport ? "Duplicate" : "Matched";
          x.reason = x.hasExistingReport
            ? "Student already has a report for this term. Resolve the duplicate before submitting."
            : "Manually confirmed by teacher.";
        }
      });
    });
  }

  /* Keep the fixed dropdown glued to its input while the review pane scrolls */
  document.addEventListener("scroll", function (e) {
    var dd = $("bwAssignDd");
    var input = S.editingItemId && $("bwAssign_" + S.editingItemId);
    if (dd && input && !dd.contains(e.target)) {
      positionDropdown(input, dd);
    }
  }, true);

  /* Click outside closes the open dropdown (selector collapse handled per-row) */
  document.addEventListener("mousedown", function (e) {
    if (S.editingItemId && !e.target.closest(".bw-assign-dd") && !e.target.closest(".bw-assign-picker") && !e.target.closest(".bw-edit-btn") && !e.target.closest(".bw-assign-select")) {
      closeAssignUI(true);
    }
  });

  /* ── Duplicate resolution / include / replace / preview ── */
  window.BWopenResolve = function (itemId) {
    closeAssignUI(S.editingItemId !== null);
    S.resolveItemId = S.resolveItemId === itemId ? null : itemId;
    renderReview();
  };

  window.BWdupPolicy = function (itemId, policy) {
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    if (!it) return;
    S.resolveItemId = null;
    if (policy === "keep_existing") {
      // Existing report stays authoritative; the new file leaves the batch.
      it.duplicatePolicy = "keep_existing";
      it.included = false;
      it.status = "Excluded";
      it.reason = "Existing report kept for this student; new file excluded.";
    } else if (policy === "replace") {
      it.duplicatePolicy = "replace";
      it.included = true;
      it.status = "Matched";
      it.reason = "Will replace the student's existing report when submitted.";
    } else {
      it.duplicatePolicy = "skip";
      it.included = false;
      it.status = "Excluded";
      it.reason = "Excluded by teacher.";
    }
    recomputeBatchDuplicates();
    renderReview();
  };

  window.BWtoggleInclude = function (itemId) {
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    if (!it) return;
    closeAssignUI(S.editingItemId !== null);
    var excluding = it.included !== false;
    var row = document.querySelector('#bwReviewBody tr[data-item-id="' + itemId + '"]');
    var rerender = function () { renderReview(); };
    if (excluding) {
      // Exclude: smooth row fade, then re-render with neutral Excluded status
      it._prevStatus = it.status;
      it.included = false;
      it.status = "Excluded";
      if (row) row.classList.add("bw-row-out");
      recomputeBatchDuplicates();
      setTimeout(rerender, 180);
    } else {
      // Include: restore the meaningful workflow status
      it.included = true;
      it.status = it._prevStatus && it._prevStatus !== "Excluded"
        ? it._prevStatus
        : (it.hasExistingReport ? "Duplicate" : (it.studentId ? "Matched" : "Needs Review"));
      it.reason = it.hasExistingReport
        ? "Student already has a report for this term. Resolve the duplicate before submitting."
        : (it.studentId ? "Manually confirmed by teacher." : "Assign a student or exclude this file.");
      delete it._prevStatus;
      recomputeBatchDuplicates();
      if (row) {
        row.classList.remove("bw-row-out");
        row.classList.add("bw-row-in");
      }
      rerender();
    }
  };

  window.BWexcludeUnresolved = function () {
    var unresolved = S.items.filter(function (it) {
      return it.included !== false && !it.studentId;
    });
    if (!unresolved.length) return;
    var msg = "Exclude " + unresolved.length + " unresolved file" + (unresolved.length !== 1 ? "s" : "") +
      " from this batch? Excluded files are not submitted and no existing report is deleted.";
    if (!window.confirm(msg)) return;
    unresolved.forEach(function (it) {
      it.included = false;
      it.status = "Excluded";
      it.reason = "Excluded as unresolved by teacher.";
    });
    renderReview();
  };

  window.BWreplace = function (itemId) {
    S.replacingItemId = itemId;
    var input = $("bwReplaceInput");
    if (input) { input.value = ""; input.click(); }
  };

  function onReplaceSelected(input) {
    var f = input.files && input.files[0];
    var itemId = S.replacingItemId;
    S.replacingItemId = null;
    if (!f || !itemId || !S.batchId) return;
    var ext = extOf(f.name);
    if (ALLOWED_EXT.indexOf(ext) < 0) { toast("Unsupported format ." + ext + ". Only PDF, PNG, JPG, WEBP.", "warning"); return; }
    if (f.size > MAX_FILE_BYTES) { toast("Replacement file exceeds the 15 MB limit.", "warning"); return; }
    var fd = new FormData();
    fd.append("file", f);
    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(S.batchId) +
          "/item/" + encodeURIComponent(itemId) + "/replace", {
      method: "POST",
      headers: { "Authorization": "Bearer " + token() },
      body: fd
    })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (_ref) {
        var ok = _ref.ok, j = _ref.j;
        if (!ok || !j.success) throw new Error((j && j.error && j.error.message) || "Replacement failed.");
        var it = S.items.find(function (x) { return x.itemId === itemId; });
        if (it) {
          Object.assign(it, j.item, { included: it.status !== "Invalid File" ? it.included : true });
          if (!it.duplicatePolicy) it.duplicatePolicy = it.hasExistingReport ? "keep_existing" : "replace";
        }
        toast("File replaced: " + (j.item && j.item.fileName || f.name), "success");
        renderReview();
      })
      .catch(function (err) { toast(err.message || "Replacement failed.", "error"); });
  }

  window.BWpreview = function (itemId) {
    if (!S.batchId) return;
    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(S.batchId) +
          "/preview/" + encodeURIComponent(itemId), {
      headers: { "Authorization": "Bearer " + token() }
    })
      .then(function (r) {
        if (!r.ok) throw new Error("Preview unavailable.");
        return r.blob();
      })
      .then(function (blob) {
        var url = URL.createObjectURL(blob);
        var w = window.open(url, "_blank");
        if (!w) toast("Allow pop-ups to preview the document.", "warning");
        setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
      })
      .catch(function (err) { toast(err.message || "Preview unavailable.", "warning"); });
  };

  /* ════════════════════ Submission ════════════════════ */

  window.BWsubmit = function () {
    if (S.submitting || !S.batchId) return;
    var decisions = S.items.map(function (it) {
      var action = (it.included !== false && it.status !== "Invalid File") ? "include" : "skip";
      return {
        itemId: it.itemId,
        action: action,
        studentId: action === "include" ? (it.studentId || "") : "",
        duplicatePolicy: action === "include" ? (it.duplicatePolicy || "replace") : "skip"
      };
    });
    var including = decisions.filter(function (d) { return d.action === "include"; });
    if (!including.length) { toast("No reports are included in the submission.", "warning"); return; }

    S.submitting = true;
    $("bwSubmitBtn").disabled = true;
    $("bwReviewFooterBtns").classList.add("hidden");
    $("bwSubmittingView").classList.remove("hidden");
    setRing(0);
    $("bwActivity").textContent = "Submitting reports...";
    $("bwFilesStat").textContent = "0 of " + including.length + " reports saved";
    S.t0 = Date.now();
    S.elapsedTimer = setInterval(function () {
      $("bwElapsed").textContent = fmtElapsed(Date.now() - S.t0);
    }, 1000);

    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(S.batchId) + "/submit", {
      method: "POST",
      headers: { "Authorization": "Bearer " + token(), "Content-Type": "application/json" },
      body: JSON.stringify({ items: decisions })
    })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (_ref) {
        var ok = _ref.ok, j = _ref.j;
        if (!ok || !j.success || !j.submissionId) {
          throw new Error((j && j.error && j.error.message) || "Submission was rejected. Resolve the reported issues and try again.");
        }
        S.submitId = j.submissionId;
        if (j.status === "completed") { finishSubmission(j); return; }
        S.submitPollTimer = setInterval(function () { pollSubmission(); }, POLL_MS);
      })
      .catch(function (err) {
        S.submitting = false;
        $("bwSubmittingView").classList.add("hidden");
        $("bwReviewFooterBtns").classList.remove("hidden");
        stopTimers();
        toast(err.message || "Submission failed.", "error");
      });
  };

  function pollSubmission() {
    if (!S.submitId) return;
    fetch("/api/academic/transcripts/bulk/submit/" + encodeURIComponent(S.submitId) + "/status", {
      headers: { "Authorization": "Bearer " + token() }
    })
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (!j || !j.success) return;
        var prog = $("bwSubmitProgress");
        if (prog) {
          prog.style.visibility = "visible";
          prog.textContent = "Submitting reports... " + (j.savedCount || 0) + " of " + (j.totalCount || 0) + " reports saved.";
        }
        if (j.status === "completed") {
          stopTimers();
          finishSubmission(j);
        }
      })
      .catch(function () { /* next tick retries */ });
  }

  function finishSubmission(sub) {
    stopTimers();
    S.submitting = false;
    S.lastSubmission = sub;
    var failed = (sub.results || []).filter(function (r) { return r.status === "failed"; });

    // ── Undo toast (server-validated 12s ledger) ──
    if (sub.undoId && (sub.savedCount || 0) > 0 && window.NGISUndo) {
      window.NGISUndo.begin({
        title: (sub.savedCount || 0) + " report" + ((sub.savedCount || 0) !== 1 ? "s" : "") + " submitted",
        description: "Sent for Principal approval \u00b7 Undo",
        durationMs: 5000,
        onUndo: function () {
          return fetch("/api/academic/transcripts/bulk/undo/" + encodeURIComponent(sub.undoId), {
            method: "POST", headers: { "Authorization": "Bearer " + token() }
          })
            .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
            .then(function (_ref) {
              var ok = _ref.ok, b = _ref.b;
              if (!ok || b.success === false) {
                throw new Error((b && b.error && b.error.message) || "Undo window expired.");
              }
              window.dispatchEvent(new CustomEvent("ngis:transcripts-changed"));
              toast("Batch undone \u2014 " + b.undoneCount + " report" + (b.undoneCount !== 1 ? "s" : "") + " restored.", "info");
            })
            .catch(function (err) { toast(err.message || "Undo failed.", "warning"); });
        }
      });
    }

    // ── Completion summary view ──
    window.dispatchEvent(new CustomEvent("ngis:transcripts-changed"));
    $("bwSubmittingView").classList.add("hidden");
    var done = $("bwDoneView");
    done.classList.remove("hidden");
    // Animated success checkmark restart
    var chk = $("bwDoneCheck");
    chk.classList.remove("bw-check-anim"); void chk.offsetWidth; chk.classList.add("bw-check-anim");

    $("bwDoneTitle").textContent =
      sub.savedCount + " report" + (sub.savedCount !== 1 ? "s" : "") + " submitted for Principal approval";
    var parts = [];
    if (sub.savedCount) parts.push('<span class="bw-sum-ok">' + sub.savedCount + " submitted</span>");
    if (sub.skippedCount) parts.push('<span class="bw-sum-skip">' + sub.skippedCount + " skipped</span>");
    if (failed.length) parts.push('<span class="bw-sum-fail">' + failed.length + " failed</span>");
    $("bwDoneSummary").innerHTML = parts.join('<span class="bw-sum-dot">\u00b7</span>');

    var retry = $("bwRetryBtn");
    if (failed.length) {
      retry.classList.remove("hidden");
      S.failedItems = failed.map(function (r) { return r.itemId; });
    } else {
      retry.classList.add("hidden");
      S.failedItems = [];
    }
    setRing(100);
  }

  window.BWretryFailed = function () {
    if (!S.batchId || !S.failedItems || !S.failedItems.length) return;
    var decisions = S.items
      .filter(function (it) { return S.failedItems.indexOf(it.itemId) >= 0; })
      .map(function (it) {
        return {
          itemId: it.itemId,
          action: "include",
          studentId: it.studentId || "",
          duplicatePolicy: it.duplicatePolicy || "replace"
        };
      })
      .filter(function (d) { return d.studentId; });
    if (!decisions.length) { toast("No failed reports can be retried.", "warning"); return; }
    $("bwDoneView").classList.add("hidden");
    $("bwSubmittingView").classList.remove("hidden");
    S.submitting = true;
    setRing(0);
    S.t0 = Date.now();
    S.elapsedTimer = setInterval(function () {
      $("bwElapsed").textContent = fmtElapsed(Date.now() - S.t0);
    }, 1000);
    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(S.batchId) + "/submit", {
      method: "POST",
      headers: { "Authorization": "Bearer " + token(), "Content-Type": "application/json" },
      body: JSON.stringify({ items: decisions })
    })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (_ref) {
        var ok = _ref.ok, j = _ref.j;
        if (!ok || !j.success) throw new Error((j && j.error && j.error.message) || "Retry failed.");
        S.submitId = j.submissionId;
        S.submitPollTimer = setInterval(function () { pollSubmission(); }, POLL_MS);
      })
      .catch(function (err) {
        stopTimers(); S.submitting = false;
        $("bwSubmittingView").classList.add("hidden");
        $("bwDoneView").classList.remove("hidden");
        toast(err.message || "Retry failed.", "error");
      });
  };

  window.BWdone = function () {
    S.batchId = null;
    BWclose(true);
  };

  document.addEventListener("ngis:page-destroy", function () {
    releaseUploadFeedback();
    stopTimers();
  });

  /* ════════════════════ Wiring ════════════════════ */

  document.addEventListener("DOMContentLoaded", function () {
    var zipInput = $("bwZipInput");
    var folderInput = $("bwFolderInput");
    var fileInput = $("bwFileInput");
    var repInput = $("bwReplaceInput");
    if (zipInput) zipInput.addEventListener("change", function () { onZipSelected(this); });
    if (folderInput) folderInput.addEventListener("change", function () { onFilesSelected(this); });
    if (fileInput) fileInput.addEventListener("change", function () { onFilesSelected(this); });
    if (repInput) repInput.addEventListener("change", function () { onReplaceSelected(this); });

    var dz = $("bwDropzone");
    if (dz) {
      ["dragenter", "dragover"].forEach(function (ev) {
        dz.addEventListener(ev, function (e) { e.preventDefault(); e.stopPropagation(); dz.classList.add("drag-over"); });
      });
      ["dragleave", "drop"].forEach(function (ev) {
        dz.addEventListener(ev, function (e) { e.preventDefault(); e.stopPropagation(); dz.classList.remove("drag-over"); });
      });
      dz.addEventListener("drop", function (e) {
        var dt = e.dataTransfer;
        if (!dt) return;
        var files = Array.prototype.slice.call(dt.files || []);
        if (!files.length) return;
        var zip = files.find(function (f) { return extOf(f.name) === "zip"; });
        if (zip) { setSelection("zip", zip, []); return; }
        var fake = { files: files };
        onFilesSelected(fake);
        // keep picker inputs in sync not needed; S.files holds File objects directly
        S.files = files.filter(function (f) { return ALLOWED_EXT.indexOf(extOf(f.name)) >= 0 && f.size <= MAX_FILE_BYTES; });
        updateStep1State();
      });
      dz.addEventListener("click", function (e) {
        if (e.target.closest("button")) return;
        BWpickZip();
      });
    }

    document.addEventListener("keydown", function (e) {
      var overlay = $("bulkWizardOverlay");
      if (!overlay || overlay.classList.contains("hidden")) return;
      if (e.key === "Escape") {
        if (S.editingItemId) { closeAssignUI(true); return; }
        BWclose();
      }
    });
  });

})(window, document);
