/**
 * ============================================================================
 * NGIS Bulk Academic Reports Upload Wizard (teacher-reports.html)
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
 * Standards (AGENTS.md): thin outlined SVG icons via data-ngis-icon, 3-color
 * semantic badges (green #176B45 / yellow #967000 / red #C62828), no bold
 * typography, 52px table rows / 44px header, shared Undo toast, real progress
 * only (never simulated), reduced-motion respected.
 * ============================================================================
 */
(function (window, document) {
  "use strict";

  var MAX_FILES = 250;
  var MAX_FILE_BYTES = 15 * 1024 * 1024;
  var ALLOWED_EXT = ["pdf", "png", "jpg", "jpeg", "webp"];
  var POLL_MS = 500;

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

  /* ── Semantic 3-color badges (status-badges.css, loaded via layout.js) ── */
  var BADGE_CLASS = {
    "Matched": "status-badge status-success",
    "Confirmed": "status-badge status-success",
    "Uploaded": "status-badge status-success",
    "Needs Review": "status-badge status-pending",
    "Unmatched": "status-badge status-pending",
    "Duplicate": "status-badge status-pending",
    "Invalid File": "status-badge status-error",
    "Failed": "status-badge status-error"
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
    reviewFilter: "all",
    pollTimer: null,
    submitId: null,
    submitPollTimer: null,
    elapsedTimer: null,
    t0: 0,
    submitting: false,
    replacingItemId: null,
    lastSubmission: null
  };

  /* ════════════════════ Step navigation & overlay ════════════════════ */

  function showStep(n) {
    S.step = n;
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
    // Footer states: review actions only on step 3; hidden during steps 1-2.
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
    document.body.style.overflow = "hidden";
    loadContext();
    showStep(1);
  };

  window.BWclose = function (force) {
    if (!force && (S.step === 2 && !S.batchId === false) && S.batchId && !S.submitting) {
      if (!window.confirm("Processing is still running. Cancel the bulk upload and close?")) return;
      BWcancel(true);
      return;
    }
    var overlay = $("bulkWizardOverlay");
    if (!overlay) return;
    overlay.classList.remove("bw-open");
    document.body.style.overflow = "";
    setTimeout(function () { overlay.classList.add("hidden"); }, 220);
    stopTimers();
  };

  function resetWizard() {
    stopTimers();
    S.mode = null; S.zipFile = null; S.files = [];
    S.batchId = null; S.items = []; S.students = [];
    S.reviewFilter = "all"; S.submitId = null; S.submitting = false;
    S.replacingItemId = null; S.lastSubmission = null;
    var zipInput = $("bwZipInput"); if (zipInput) zipInput.value = "";
    var folderInput = $("bwFolderInput"); if (folderInput) folderInput.value = "";
    var fileInput = $("bwFileInput"); if (fileInput) fileInput.value = "";
    var repInput = $("bwReplaceInput"); if (repInput) repInput.value = "";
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
  window.BWclearSelection = function () { resetWizard(); updateStep1State(); };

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
    var info = $("bwSelectionInfo");
    var count = $("bwSelectionCount");
    var cont = $("bwContinueBtn");
    var hasZip = S.mode === "zip" && S.zipFile;
    var hasFiles = S.mode === "files" && S.files.length > 0;
    var n = hasZip ? 0 : (hasFiles ? S.files.length : 0);
    if (hasZip) {
      info.classList.remove("hidden");
      count.textContent = "1 archive \u00b7 " + fmtBytes(S.zipFile.size);
      $("bwSelectionNames").textContent = S.zipFile.name;
    } else if (hasFiles) {
      var total = S.files.reduce(function (a, f) { return a + (f.size || 0); }, 0);
      info.classList.remove("hidden");
      count.textContent = S.files.length + " document" + (S.files.length !== 1 ? "s" : "") + " \u00b7 " + fmtBytes(total);
      var names = S.files.slice(0, 3).map(function (f) { return f.name; }).join(", ");
      $("bwSelectionNames").textContent = names + (S.files.length > 3 ? " +" + (S.files.length - 3) + " more" : "");
    } else {
      info.classList.add("hidden");
    }
    if (cont) cont.disabled = !(hasZip || hasFiles);
  }

  /* ════════════════════ Step 2 — processing (real backend progress) ════════════════════ */

  var RING_C = 2 * Math.PI * 52; // r=52

  function setRing(pct) {
    var ring = $("bwRingFg");
    var pctEl = $("bwRingPct");
    if (ring) ring.style.strokeDashoffset = String(RING_C * (1 - Math.min(100, Math.max(0, pct)) / 100));
    if (pctEl) pctEl.textContent = Math.round(pct) + "%";
  }

  function setStages(doneList) {
    var stages = ["extracting", "validating", "matching", "preparing"];
    var labels = { extracting: "Extract", validating: "Validate", matching: "Match", preparing: "Prepare" };
    var wrap = $("bwStages");
    if (!wrap) return;
    wrap.innerHTML = stages.map(function (st) {
      var cls = "bw-stage" + (doneList.indexOf(st) >= 0 ? " done" : "");
      var icon = doneList.indexOf(st) >= 0 ? "checkCircle" : "clock";
      return '<span class="' + cls + '"><span data-ngis-icon="' + icon + '" data-icon-size="13"></span>' + labels[st] + "</span>";
    }).join("");
    if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(wrap);
  }

  window.BWstartProcessing = function () {
    if (S.submitting) return;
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

    showStep(2);
    setRing(2); setStages([]);
    $("bwActivity").textContent = "Uploading selected files...";
    $("bwFilesStat").textContent = "\u2014";
    $("bwElapsed").textContent = "0s";
    $("bwCancelBtn").classList.remove("hidden");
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
        var ok = _ref.ok, j = _ref.j;
        if (!ok || !j.success || !j.batchId) {
          throw new Error((j && j.error && j.error.message) || "Bulk upload could not be started.");
        }
        S.batchId = j.batchId;
        paintProcessing(j);
        S.pollTimer = setInterval(pollStatus, POLL_MS);
      })
      .catch(function (err) {
        stopTimers();
        showProcessingError(err.message || "Upload failed. Please try again.");
      });
  };

  function paintProcessing(d) {
    setRing(d.percent || 0);
    $("bwActivity").textContent = d.activity || "Processing...";
    $("bwFilesStat").textContent = (d.processedFiles || 0) + " of " + (d.totalFiles || 0) + " files";
    setStages(d.completedStages || []);
  }

  function pollStatus() {
    if (!S.batchId) return;
    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(S.batchId) + "/status", {
      headers: { "Authorization": "Bearer " + token() }
    })
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (!j || !j.success) return;
        if (j.status === "ready") {
          stopTimers();
          S.items = (j.items || []).map(function (it) {
            return Object.assign({}, it, {
              included: it.status !== "Invalid File",
              studentId: it.studentId || null,
              duplicatePolicy: it.duplicatePolicy || "keep_existing"
            });
          });
          S.students = j.students || [];
          showStep(3);
          renderReview();
        } else if (j.status === "error") {
          stopTimers();
          showProcessingError(j.error || "Processing failed on the server.");
        } else {
          paintProcessing(j);
        }
      })
      .catch(function () { /* transient network hiccup; next tick retries */ });
  }

  function showProcessingError(msg) {
    var el = $("bwProcessError");
    if (!el) return;
    el.textContent = msg;
    el.classList.remove("hidden");
    $("bwCancelBtn").classList.add("hidden");
    var back = $("bwProcessBackBtn");
    if (back) back.classList.remove("hidden");
  }

  window.BWcancel = function (silent) {
    var bid = S.batchId;
    stopTimers();
    var finish = function () {
      S.batchId = null;
      showStep(1);
      if (!silent) toast("Bulk upload cancelled. Temporary files were removed.", "info");
    };
    if (!bid) { finish(); return; }
    fetch("/api/academic/transcripts/bulk/" + encodeURIComponent(bid) + "/cancel", {
      method: "POST", headers: { "Authorization": "Bearer " + token() }
    }).then(function () { finish(); }).catch(function () { finish(); });
  };

  window.BWbackFromError = function () {
    var el = $("bwProcessError"); if (el) el.classList.add("hidden");
    $("bwProcessBackBtn").classList.add("hidden");
    S.batchId = null;
    showStep(1);
  };

  /* ════════════════════ Step 3 — review & adjust ════════════════════ */

  function statusBucket(it) {
    if (it.status === "Matched") return "matched";
    return "review"; // Needs Review / Duplicate / Unmatched / Invalid File
  }

  function filteredItems() {
    if (S.reviewFilter === "matched") return S.items.filter(function (it) { return statusBucket(it) === "matched"; });
    if (S.reviewFilter === "review") return S.items.filter(function (it) { return statusBucket(it) === "review"; });
    return S.items;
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

  function studentLabel(st) { return st.name + " \u00b7 " + st.id + " \u00b7 " + st.classLabel; }

  function renderReview() {
    // Tabs counts
    var total = S.items.length;
    var nMatched = S.items.filter(function (it) { return statusBucket(it) === "matched"; }).length;
    var nReview = total - nMatched;
    $("bwCountAll").textContent = "(" + total + ")";
    $("bwCountMatched").textContent = "(" + nMatched + ")";
    $("bwCountReview").textContent = "(" + nReview + ")";

    var rows = filteredItems();
    var tbody = $("bwReviewBody");
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="bw-empty">No reports in this view.</td></tr>';
    } else {
      tbody.innerHTML = rows.map(function (it, i) {
        var st = it.studentId ? S.students.find(function (s) { return s.id === it.studentId; }) : null;
        var assigned;
        if (st) {
          assigned =
            '<div class="bw-assign">' +
            '<div class="bw-assign-name">' + esc(st.name) + "</div>" +
            '<div class="bw-assign-meta">' + esc(st.id) + " \u00b7 " + esc(st.classLabel) + "</div>" +
            '<button type="button" class="bw-assign-change" onclick="BWopenAssign(\'' + it.itemId + '\')" aria-label="Change student assignment">Change</button>' +
            "</div>";
        } else {
          var prefill = it.suggestedStudentId || "";
          assigned =
            '<div class="bw-assign bw-assign-picker">' +
            '<input type="text" class="bw-assign-input" id="bwAssign_' + it.itemId + '" placeholder="Search student\u2026"' +
            ' value="' + esc(prefill) + '" autocomplete="off"' +
            ' oninput="BWassignFilter(\'' + it.itemId + '\', this.value)" onfocus="BWassignFilter(\'' + it.itemId + '\', this.value)">' +
            '<div class="bw-assign-dd hidden" id="bwDd_' + it.itemId + '"></div>' +
            '<div class="bw-assign-reason">' + esc(it.reason || "Select the correct student.") + "</div>" +
            "</div>";
        }

        var dup = "";
        if (it.hasExistingReport && it.status !== "Invalid File") {
          dup =
            '<select class="bw-dup-select" aria-label="Duplicate report option" onchange="BWdupPolicy(\'' + it.itemId + '\', this.value)">' +
            '<option value="keep_existing"' + (it.duplicatePolicy === "keep_existing" ? " selected" : "") + ">Keep Existing</option>" +
            '<option value="replace"' + (it.duplicatePolicy === "replace" ? " selected" : "") + ">Replace Report</option>" +
            '<option value="skip"' + (it.duplicatePolicy === "skip" ? " selected" : "") + ">Skip File</option>" +
            "</select>";
        }

        var actions =
          '<div class="bw-row-actions">' +
          '<button type="button" class="action-icon-btn" onclick="BWreplace(\'' + it.itemId + '\')" aria-label="Replace report file"><span data-ngis-icon="upload"></span></button>' +
          '<button type="button" class="action-icon-btn' + (it.included ? "" : " bw-excluded-btn") + '" onclick="BWtoggleInclude(\'' + it.itemId + '\')" aria-label="' + (it.included ? "Exclude report" : "Include report") + '"><span data-ngis-icon="delete"></span></button>' +
          "</div>";

        return '<tr data-item-id="' + it.itemId + '" class="' + (it.included ? "" : "bw-row-excluded") + '">' +
          '<td class="bw-col-num">' + String(i + 1).padStart(2, "0") + "</td>" +
          '<td class="bw-col-file"><div class="bw-file-cell"><span class="bw-file-name" title="' + esc(it.fileName) + '">' + esc(it.fileName) + "</span>" +
          '<span class="bw-file-meta">' + esc(it.fileSize || fmtBytes(it.sizeBytes)) + "</span>" +
          (dup || "") + "</div></td>" +
          '<td class="bw-col-preview"><button type="button" class="action-icon-btn" onclick="BWpreview(\'' + it.itemId + '\')" aria-label="Preview report document"><span data-ngis-icon="view"></span></button></td>' +
          '<td class="bw-col-assign">' +
          '<div class="bw-assign-row"><span class="bw-arrow" aria-hidden="true"><span data-ngis-icon="arrowRight" data-icon-size="16"></span></span>' + assigned + "</div></td>" +
          '<td class="bw-col-status">' + badge(it.status) + "</td>" +
          '<td class="bw-col-actions">' + actions + "</td></tr>";
      }).join("");
      if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(tbody);
    }

    updateSubmitState();
  }

  function updateSubmitState() {
    var included = S.items.filter(function (it) { return it.included && it.status !== "Invalid File"; });
    var unresolved = included.filter(function (it) { return !it.studentId; });
    var el = $("bwSubmitSummary");
    if (el) {
      el.textContent = included.length + " report" + (included.length !== 1 ? "s" : "") + " ready" +
        (unresolved.length ? " \u00b7 " + unresolved.length + " unresolved \u2014 assign a student or exclude" : "");
    }
    var btn = $("bwSubmitBtn");
    if (btn) btn.disabled = included.length === 0 || unresolved.length > 0 || S.submitting;
  }

  /* ── Student assignment picker ── */
  window.BWopenAssign = function (itemId) {
    var input = $("bwAssign_" + itemId);
    if (input) { input.focus(); BWassignFilter(itemId, input.value); }
  };

  window.BWassignFilter = function (itemId, q) {
    var dd = $("bwDd_" + itemId);
    if (!dd) return;
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    if (!it) return;
    q = String(q || "").trim().toLowerCase();
    var pool = S.students;
    if (q) {
      pool = S.students.filter(function (s) {
        return s.name.toLowerCase().indexOf(q) >= 0 ||
          s.id.toLowerCase().indexOf(q) >= 0 ||
          (s.nameKh || "").indexOf(q) >= 0;
      });
    }
    var html = pool.slice(0, 8).map(function (s) {
      return '<button type="button" class="bw-dd-opt' + (it.studentId === s.id ? " is-picked" : "") + '" onclick="BWassignPick(\'' + itemId + '\',\'' + s.id + '\')">' +
        '<span class="bw-dd-name">' + esc(s.name) + "</span>" +
        '<span class="bw-dd-meta">' + esc(s.id) + " \u00b7 " + esc(s.classLabel) + "</span></button>";
    }).join("");
    dd.innerHTML = html || '<div class="bw-dd-none">No students match \u201c' + esc(q) + "\u201d in your authorized class.</div>";
    dd.classList.remove("hidden");
  };

  window.BWassignPick = function (itemId, studentId) {
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    var st = S.students.find(function (s) { return s.id === studentId; });
    if (!it || !st) return;
    it.studentId = st.id;
    it.studentName = st.name;
    it.status = it.hasExistingReport ? "Duplicate" : "Matched";
    it.reason = it.hasExistingReport
      ? "Student already has a report for this term. Choose Keep Existing, Replace, or Skip."
      : "Manually confirmed by teacher.";
    var dd = $("bwDd_" + itemId); if (dd) dd.classList.add("hidden");
    renderReview();
  };

  document.addEventListener("click", function (e) {
    if (!e.target.closest(".bw-assign-picker")) {
      document.querySelectorAll(".bw-assign-dd").forEach(function (dd) { dd.classList.add("hidden"); });
    }
  });

  /* ── Duplicate policy / include / replace / preview ── */
  window.BWdupPolicy = function (itemId, policy) {
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    if (it) it.duplicatePolicy = policy;
    updateSubmitState();
  };

  window.BWtoggleInclude = function (itemId) {
    var it = S.items.find(function (x) { return x.itemId === itemId; });
    if (!it) return;
    if (it.included && !it.studentId && it.status !== "Invalid File") {
      if (!window.confirm("This report has no student assigned and will be excluded from submission. Exclude it?")) return;
    }
    it.included = !it.included;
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
          Object.assign(it, j.item, { included: true });
          if (!it.duplicatePolicy) it.duplicatePolicy = "keep_existing";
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
      var action = (it.included && it.status !== "Invalid File") ? "include" : "skip";
      return {
        itemId: it.itemId,
        action: action,
        studentId: action === "include" ? (it.studentId || "") : "",
        duplicatePolicy: action === "include" ? (it.duplicatePolicy || "keep_existing") : "skip"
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
          duplicatePolicy: it.duplicatePolicy || "keep_existing"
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
      if (e.key === "Escape") BWclose();
    });
  });

})(window, document);
