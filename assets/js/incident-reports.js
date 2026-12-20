/* ============================================================================
   NGIS ERP — Incident Reports & Chronological Timeline Workspace Controller
   Powers both Teacher Portal (`teacher-incident-reports.html`) and
   Principal Portal (`principal-incident-reports.html`).
   ============================================================================ */
(function (window, document) {
  "use strict";

  var CATEGORIES = [
    { key: "student_behavior", label: "Student Behavior", icon: "users" },
    { key: "student_welfare", label: "Student Welfare", icon: "heart" },
    { key: "bullying_harassment", label: "Bullying or Harassment", icon: "alertOctagon" },
    { key: "classroom_incidents", label: "Classroom Incidents", icon: "classes" },
    { key: "academic_concerns", label: "Academic Concerns", icon: "book" },
    { key: "safety_security", label: "Safety and Security", icon: "shieldExclamation" },
    { key: "staff_concerns", label: "Staff Concerns", icon: "briefcase" },
    { key: "facilities_equipment", label: "Facilities and Equipment", icon: "wrench" },
    { key: "other", label: "Other", icon: "flag" }
  ];

  var CATEGORY_MAP = {};
  CATEGORIES.forEach(function (c) { CATEGORY_MAP[c.key] = c; });

  var EVENT_LABELS = {
    submitted: "Report submitted",
    acknowledged: "Principal acknowledged",
    review_started: "Review started",
    response_added: "Principal response added",
    resolved: "Report resolved"
  };

  var state = {
    mode: "teacher",
    context: null,
    reports: [],
    selectedId: null,
    loading: true,
    busyAction: false,
    newlyCreatedId: null,
    filters: { q: "", category: "all", priority: "all", status: "all" },
    stagedFiles: [],
    submissionToken: "",
    lastSubmittedDraft: null,
    blobUrls: [],
    modalAdapter: null,
    modalCloseTimer: null,
    modalCloseGeneration: 0,
    createDraftBaseline: null,
    closePromptPending: false
  };

  function esc(str) {
    return String(str == null ? "" : str).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function iconHtml(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === "function") {
      var svg = window.NGIS.icon(name);
      if (size && svg) {
        return svg.replace("<svg ", '<svg style="width:' + size + 'px;height:' + size + 'px" ');
      }
      return svg;
    }
    return '<span data-ngis-icon="' + esc(name) + '"' + (size ? ' data-icon-size="' + size + '"' : "") + ' aria-hidden="true"></span>';
  }

  function hydrateIcons(root) {
    if (window.NGIS && typeof window.NGIS.hydrate === "function") {
      window.NGIS.hydrate(root || document);
    }
  }

  function getAuthHeaders(includeJson) {
    var headers = { Accept: "application/json" };
    if (includeJson) headers["Content-Type"] = "application/json";
    try {
      var token = (window.NGISAuth && typeof window.NGISAuth.getToken === "function")
        ? window.NGISAuth.getToken()
        : localStorage.getItem("ngis_token");
      if (token) headers["Authorization"] = "Bearer " + token;
      var actor = (window.NGISAuth && typeof window.NGISAuth.actor === "function")
        ? window.NGISAuth.actor()
        : "";
      if (actor) headers["X-Actor"] = actor;
    } catch (e) {}
    return headers;
  }

  async function api(url, opts) {
    opts = opts || {};
    var isForm = opts.body instanceof FormData;
    var headers = Object.assign(getAuthHeaders(!isForm), opts.headers || {});
    if (isForm && headers["Content-Type"]) delete headers["Content-Type"];

    var res = await fetch(url, Object.assign({}, opts, { headers: headers }));
    var json = await res.json().catch(function () { return {}; });
    if (!res.ok || json.success === false) {
      var err = new Error(json.error || json.message || ("Request failed (HTTP " + res.status + ")"));
      err.status = res.status;
      err.code = json.code || "";
      throw err;
    }
    return json;
  }

  function toast(msg, type) {
    if (typeof window.toast === "function") {
      window.toast(msg, type || "info");
    } else if (window.NGIS_UX && typeof window.NGIS_UX.toast === "function") {
      window.NGIS_UX.toast(msg, type || "info");
    }
  }

  function parseDate(iso) {
    if (!iso) return null;
    var d = new Date(iso);
    if (!isNaN(d.getTime())) return d;
    var norm = String(iso).replace(" ", "T");
    d = new Date(norm);
    return isNaN(d.getTime()) ? null : d;
  }

  function formatShortStamp(iso) {
    var d = parseDate(iso);
    if (!d) return "";
    var months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    var hrs = d.getHours();
    var mins = String(d.getMinutes()).padStart(2, "0");
    var ampm = hrs >= 12 ? "PM" : "AM";
    hrs = hrs % 12 || 12;
    return months[d.getMonth()] + " " + d.getDate() + ", " + hrs + ":" + mins + " " + ampm;
  }

  function formatFullStamp(iso) {
    var d = parseDate(iso);
    if (!d) return iso || "Not specified";
    var months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    var hrs = d.getHours();
    var mins = String(d.getMinutes()).padStart(2, "0");
    var ampm = hrs >= 12 ? "PM" : "AM";
    hrs = hrs % 12 || 12;
    return months[d.getMonth()] + " " + d.getDate() + ", " + d.getFullYear() + " at " + hrs + ":" + mins + " " + ampm;
  }

  function localDateKey(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  function dateGroupLabel(iso) {
    var d = parseDate(iso);
    if (!d) return { key: "other", label: "Previous Dates" };
    var now = new Date();
    var todayKey = localDateKey(now);
    var yest = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
    var yestKey = localDateKey(yest);
    var k = localDateKey(d);
    if (k === todayKey) return { key: k, label: "Today" };
    if (k === yestKey) return { key: k, label: "Yesterday" };
    var months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
    return { key: k, label: months[d.getMonth()] + " " + d.getDate() + ", " + d.getFullYear() };
  }

  function currentLocalDatetimeInputValue() {
    var d = new Date();
    return d.getFullYear() + "-" +
      String(d.getMonth() + 1).padStart(2, "0") + "-" +
      String(d.getDate()).padStart(2, "0") + "T" +
      String(d.getHours()).padStart(2, "0") + ":" +
      String(d.getMinutes()).padStart(2, "0");
  }

  function renderStatusBadge(status) {
    var labels = {
      submitted: "Submitted",
      acknowledged: "Acknowledged",
      under_review: "Under Review",
      resolved: "Resolved"
    };
    var label = labels[status] || status;
    if (window.NGIS_STATUS && typeof window.NGIS_STATUS.render === "function") {
      return window.NGIS_STATUS.render(label);
    }
    var cls = status === "resolved" ? "status-success" : "status-pending";
    return '<span class="status-badge ' + cls + '">' + esc(label) + "</span>";
  }

  function renderPriorityBadge(priority) {
    var p = String(priority || "normal").toLowerCase();
    var label = p.charAt(0).toUpperCase() + p.slice(1);
    var cls = p === "urgent" ? "status-error" : (p === "high" ? "status-pending" : "status-neutral");
    return '<span class="status-badge ' + cls + '" data-status-skip="true">' + esc(label) + "</span>";
  }

  function renderWorkflowProgress(report) {
    // 3 stages: Submitted -> Under Review -> Resolved
    // Only mark stages completed that have actually occurred with real timestamps.
    var hasSubmitted = Boolean(report.submitted_at);
    var hasReview = Boolean(report.under_review_at);
    var hasResolved = Boolean(report.resolved_at);

    var s1State = hasSubmitted ? "is-completed" : "is-current";
    var s2State = hasReview ? "is-completed" : (!hasResolved ? "is-current" : "is-upcoming");
    var s3State = hasResolved ? "is-completed" : (hasReview ? "is-current" : "is-upcoming");

    var line1Done = hasSubmitted && hasReview;
    var line2Done = hasReview && hasResolved;
    if (!hasReview && hasResolved) {
      // Resolved directly without intermediate review step: keep stage 2 unmarked
      line1Done = false;
      line2Done = false;
    }

    var checkSvg = '<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>';

    function nodeHtml(st, label, ts) {
      return (
        '<div class="inc-wf-stage ' + st + '">' +
          '<span class="inc-wf-node ' + st + '" aria-hidden="true">' + (st === "is-completed" ? checkSvg : "") + "</span>" +
          '<span class="inc-wf-label">' + esc(label) + "</span>" +
          (st === "is-completed" && ts ? '<span class="inc-wf-time">' + esc(formatShortStamp(ts)) + "</span>" : "") +
        "</div>"
      );
    }

    return (
      '<div class="inc-workflow" aria-label="Report workflow progress">' +
        nodeHtml(s1State, "Submitted", report.submitted_at) +
        '<div class="inc-wf-line ' + (line1Done ? "is-completed" : "") + '" aria-hidden="true"></div>' +
        nodeHtml(s2State, "Under Review", report.under_review_at) +
        '<div class="inc-wf-line ' + (line2Done ? "is-completed" : "") + '" aria-hidden="true"></div>' +
        nodeHtml(s3State, "Resolved", report.resolved_at) +
      "</div>"
    );
  }

  function filteredReports() {
    var f = state.filters;
    var q = (f.q || "").trim().toLowerCase();
    return state.reports.filter(function (r) {
      if (f.category !== "all" && r.category !== f.category) return false;
      if (f.priority !== "all" && r.priority !== f.priority) return false;
      if (f.status !== "all" && r.status !== f.status) return false;
      if (q) {
        var hay = [
          r.reference_code,
          r.title,
          r.involved_subject,
          r.description,
          r.category_label,
          r.teacher_name,
          r.department
        ].join(" ").toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  function renderTimeline() {
    var host = document.getElementById("incTimelineContainer");
    if (!host) return;

    if (state.loading) {
      host.innerHTML =
        '<div class="inc-skeleton-list" role="status" aria-busy="true" aria-label="Loading incident reports">' +
          '<div class="inc-skeleton-card"><span class="ngis-sk-text ngis-sk-shimmer" style="width:45%;height:14px;"></span><div class="mt-2"><span class="ngis-sk-text ngis-sk-shimmer" style="width:72%;height:11px;"></span></div><div class="mt-3"><span class="ngis-sk-text ngis-sk-shimmer" style="width:100%;height:18px;"></span></div></div>' +
          '<div class="inc-skeleton-card"><span class="ngis-sk-text ngis-sk-shimmer" style="width:55%;height:14px;"></span><div class="mt-2"><span class="ngis-sk-text ngis-sk-shimmer" style="width:60%;height:11px;"></span></div><div class="mt-3"><span class="ngis-sk-text ngis-sk-shimmer" style="width:100%;height:18px;"></span></div></div>' +
        "</div>";
      return;
    }

    var list = filteredReports();
    var hasActiveFilter = Boolean(
      (state.filters.q || "").trim() ||
      state.filters.category !== "all" ||
      state.filters.priority !== "all" ||
      state.filters.status !== "all"
    );

    if (list.length === 0) {
      if (state.reports.length === 0) {
        host.innerHTML =
          '<div class="bg-white border border-[#E1E9E3] rounded-xl p-8 text-center">' +
            '<div class="mx-auto w-10 h-10 flex items-center justify-center text-[#176B45]">' + iconHtml("shieldExclamation", 28) + "</div>" +
            '<h3 class="mt-3 text-sm font-medium text-[#1E2923]">No incident reports yet</h3>' +
            '<p class="mt-1 text-xs text-[#64746A] max-w-md mx-auto">' +
              (state.mode === "teacher"
                ? "Submitted incident reports to your assigned Principal will appear here chronologically."
                : "Confidential incident reports submitted by faculty will appear here chronologically.") +
            "</p>" +
            (state.mode === "teacher"
              ? '<button type="button" class="inc-btn-primary mt-4" onclick="window.NGISIncidentWorkspace.openCreateModal()">' + iconHtml("add", 15) + "<span>Create Report</span></button>"
              : "") +
          "</div>";
      } else {
        host.innerHTML =
          '<div class="bg-white border border-[#E1E9E3] rounded-xl p-8 text-center">' +
            '<div class="mx-auto w-10 h-10 flex items-center justify-center text-[#64746A]">' + iconHtml("search", 26) + "</div>" +
            '<h3 class="mt-3 text-sm font-medium text-[#1E2923]">No matching incident reports</h3>' +
            '<p class="mt-1 text-xs text-[#64746A]">Try adjusting your search keywords or active filters.</p>' +
            (hasActiveFilter
              ? '<button type="button" class="inc-reset-btn mt-4" onclick="window.NGISIncidentWorkspace.resetFilters()">' + iconHtml("refresh", 14) + "<span>Reset Filters</span></button>"
              : "") +
          "</div>";
      }
      hydrateIcons(host);
      return;
    }

    // Group chronologically by submission date (newest first)
    var groups = [];
    var groupMap = {};
    list.forEach(function (r) {
      var info = dateGroupLabel(r.submitted_at);
      if (!groupMap[info.key]) {
        groupMap[info.key] = { key: info.key, label: info.label, items: [] };
        groups.push(groupMap[info.key]);
      }
      groupMap[info.key].items.push(r);
    });

    var html = "";
    groups.forEach(function (grp) {
      var cntLabel = grp.items.length === 1 ? "1 report" : (grp.items.length + " reports");
      html +=
        '<section class="inc-date-group" aria-label="' + esc(grp.label) + '">' +
          '<div class="inc-date-group-head">' +
            '<h2 class="inc-date-group-title">' + esc(grp.label) + "</h2>" +
            '<span class="inc-date-group-count">' + esc(cntLabel) + "</span>" +
          "</div>" +
          '<div class="inc-timeline-list">';

      grp.items.forEach(function (r) {
        var isSelected = state.selectedId === r.id;
        var isNew = state.newlyCreatedId === r.id;
        var dotCls = r.status === "resolved" ? "is-resolved" : "is-pending";
        var prioIconCls = r.priority === "urgent" ? "is-urgent" : (r.priority === "high" ? "is-high" : "");
        var catMeta = CATEGORY_MAP[r.category] || { icon: "flag", label: r.category_label };

        var subParts = [r.category_label || catMeta.label];
        if (r.involved_subject) subParts.push(r.involved_subject);
        if (state.mode === "principal" && r.teacher_name) subParts.push("By " + r.teacher_name);

        var reviewedStamp = r.resolved_at
          ? "Resolved " + formatShortStamp(r.resolved_at)
          : (r.under_review_at
            ? "Review started " + formatShortStamp(r.under_review_at)
            : (r.acknowledged_at ? "Acknowledged " + formatShortStamp(r.acknowledged_at) : "Awaiting review"));

        html +=
          '<div class="inc-timeline-item ' + (isSelected ? "is-selected" : "") + '">' +
            '<span class="inc-timeline-dot ' + dotCls + '" aria-hidden="true"></span>' +
            '<button type="button" class="inc-card ' + (isSelected ? "is-selected" : "") + (isNew ? " inc-card-enter" : "") + '" data-report-id="' + esc(r.id) + '" aria-expanded="' + (isSelected ? "true" : "false") + '">' +
              '<div class="inc-card-top">' +
                '<div class="inc-card-main">' +
                  '<span class="inc-cat-icon ' + prioIconCls + '" aria-hidden="true">' + iconHtml(catMeta.icon || r.category_icon, 20) + "</span>" +
                  '<div class="inc-card-title-wrap">' +
                    '<h3 class="inc-card-title">' + esc(r.title) + "</h3>" +
                    '<div class="inc-card-meta">' +
                      subParts.map(function (p) { return "<span>" + esc(p) + "</span>"; }).join('<span class="inc-card-meta-sep" aria-hidden="true">&middot;</span>') +
                    "</div>" +
                  "</div>" +
                "</div>" +
                '<div class="inc-card-badges">' +
                  renderPriorityBadge(r.priority) +
                  renderStatusBadge(r.status) +
                  '<span class="inc-card-chevron" aria-hidden="true">' + iconHtml("chevronRight", 16) + "</span>" +
                "</div>" +
              "</div>" +
              renderWorkflowProgress(r) +
              '<div class="inc-card-foot">' +
                '<div class="inc-card-foot-left">' +
                  '<span class="inc-inline-meta">' + iconHtml("clock", 13) + "<span>Submitted " + esc(formatShortStamp(r.submitted_at)) + "</span></span>" +
                  '<span class="inc-card-meta-sep" aria-hidden="true">&middot;</span>' +
                  '<span>' + esc(reviewedStamp) + "</span>" +
                "</div>" +
                '<div class="inc-card-foot-right">' +
                  (r.routing_target === "superadmin" ? '<span class="inc-inline-meta">' + iconHtml("shield", 13) + "<span>Administration Oversight</span></span>" : "") +
                  (r.attachments_count > 0 ? '<span class="inc-inline-meta">' + iconHtml("paperclip", 13) + "<span>" + r.attachments_count + "</span></span>" : "") +
                  '<span>' + esc(r.reference_code) + "</span>" +
                "</div>" +
              "</div>" +
            "</button>" +
          "</div>";
      });

      html += "</div></section>";
    });

    host.innerHTML = html;
    state.newlyCreatedId = null;

    host.querySelectorAll("[data-report-id]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var rid = this.getAttribute("data-report-id");
        selectReport(rid);
      });
    });

    hydrateIcons(host);
  }

  function revokeBlobUrls() {
    while (state.blobUrls.length) {
      try { URL.revokeObjectURL(state.blobUrls.pop()); } catch (e) {}
    }
  }

  function hydrateAttachmentThumbnails(container, report) {
    if (!container || !report || !report.attachments) return;
    report.attachments.forEach(function (att) {
      if (!att.is_image) return;
      var img = container.querySelector('[data-att-thumb="' + att.id + '"]');
      if (!img) return;
      img.onerror = function () {
        var span = document.createElement("span");
        span.className = "inc-att-icon";
        span.setAttribute("aria-hidden", "true");
        span.innerHTML = iconHtml("image", 20);
        if (img.parentNode) img.parentNode.replaceChild(span, img);
        hydrateIcons(span);
      };
      fetch(att.preview_url, { headers: getAuthHeaders(false) })
        .then(function (r) { return r.ok ? r.blob() : null; })
        .then(function (blob) {
          if (!blob) return;
          var url = URL.createObjectURL(blob);
          state.blobUrls.push(url);
          img.src = url;
        })
        .catch(function () {});
    });
  }

  async function openAttachment(att, download) {
    try {
      var url = download ? att.download_url : att.preview_url;
      var res = await fetch(url, { headers: getAuthHeaders(false) });
      if (!res.ok) {
        var errJson = await res.json().catch(function () { return {}; });
        throw new Error(errJson.error || "Unable to access this attachment.");
      }
      var blob = await res.blob();
      var objUrl = URL.createObjectURL(blob);
      state.blobUrls.push(objUrl);

      if (download) {
        var a = document.createElement("a");
        a.href = objUrl;
        a.download = att.name || "attachment";
        document.body.appendChild(a);
        a.click();
        a.remove();
        return;
      }

      if (att.is_image || att.is_pdf) {
        openPreviewModal(att, objUrl);
      } else {
        window.open(objUrl, "_blank", "noopener");
      }
    } catch (err) {
      toast(err.message || "Attachment access denied.", "error");
    }
  }

  function openPreviewModal(att, objUrl) {
    var overlay = document.getElementById("incPreviewModal");
    if (!overlay) return;
    document.getElementById("incPreviewTitle").textContent = att.name || "Attachment Preview";
    var body = document.getElementById("incPreviewBody");
    if (att.is_image) {
      body.innerHTML = '<img src="' + esc(objUrl) + '" alt="' + esc(att.name) + '" class="max-w-full max-h-[70vh] mx-auto rounded-lg border border-[#E1E9E3]">';
    } else {
      body.innerHTML = '<iframe src="' + esc(objUrl) + '" title="' + esc(att.name) + '" class="w-full h-[70vh] rounded-lg border border-[#E1E9E3]"></iframe>';
    }
    var dlBtn = document.getElementById("incPreviewDownloadBtn");
    dlBtn.onclick = function () { openAttachment(att, true); };

    overlay.classList.add("is-open");
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { overlay.classList.add("is-visible"); });
    });
  }

  function closePreviewModal() {
    var overlay = document.getElementById("incPreviewModal");
    if (!overlay) return;
    overlay.classList.remove("is-visible");
    setTimeout(function () {
      overlay.classList.remove("is-open");
      var body = document.getElementById("incPreviewBody");
      if (body) body.innerHTML = "";
    }, 220);
  }

  function renderDetailPanel() {
    var layout = document.getElementById("incSplitLayout");
    var pane = document.getElementById("incDetailPane");
    if (!layout || !pane) return;

    revokeBlobUrls();

    var report = state.reports.find(function (r) { return r.id === state.selectedId; }) || null;
    if (!report) {
      layout.classList.remove("has-selection");
      pane.classList.remove("is-open", "is-entering");
      pane.setAttribute("aria-hidden", "true");
      pane.innerHTML = "";
      return;
    }

    var wasOpen = pane.classList.contains("is-open");
    var catMeta = CATEGORY_MAP[report.category] || { icon: "flag", label: report.category_label };
    var prioIconCls = report.priority === "urgent" ? "is-urgent" : (report.priority === "high" ? "is-high" : "");

    var recipientDisplay = report.routing_target === "superadmin"
      ? (report.assigned_principal_name || "School Administration Oversight")
      : (report.assigned_principal_name || "Assigned Principal");

    var attachmentsHtml = "";
    if (report.attachments && report.attachments.length > 0) {
      attachmentsHtml = '<div class="inc-att-list">';
      report.attachments.forEach(function (att) {
        attachmentsHtml +=
          '<div class="inc-att-row">' +
            '<div class="inc-att-left">' +
              (att.is_image
                ? '<img class="inc-att-thumb" data-att-thumb="' + esc(att.id) + '" alt="' + esc(att.name) + '" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==">'
                : '<span class="inc-att-icon" aria-hidden="true">' + iconHtml(att.is_pdf ? "documents" : "file", 20) + "</span>") +
              '<div class="inc-att-meta">' +
                '<div class="inc-att-name">' + esc(att.name) + "</div>" +
                '<div class="inc-att-size">' + esc(att.size_label) + "</div>" +
              "</div>" +
            "</div>" +
            '<div class="inc-att-actions">' +
              '<button type="button" class="inc-att-btn" data-att-preview="' + esc(att.id) + '" aria-label="Preview ' + esc(att.name) + '">' +
                iconHtml("view", 14) + "<span>Preview</span>" +
              "</button>" +
              '<button type="button" class="inc-att-btn" data-att-download="' + esc(att.id) + '" aria-label="Download ' + esc(att.name) + '">' +
                iconHtml("download", 14) + "<span>Download</span>" +
              "</button>" +
            "</div>" +
          "</div>";
      });
      attachmentsHtml += "</div>";
    } else {
      attachmentsHtml = '<p class="text-xs text-[#64746A]">No supporting attachments included.</p>';
    }

    var principalControlsHtml = "";
    if (state.mode === "principal") {
      var isResolved = report.status === "resolved";
      var canAck = report.status === "submitted";
      var canStartReview = report.status === "submitted" || report.status === "acknowledged";
      principalControlsHtml =
        '<section aria-label="Principal review actions">' +
          '<div class="inc-section-label">Principal Review &amp; Actions</div>' +
          '<div class="inc-principal-box">' +
            '<div class="inc-principal-actions">' +
              (canAck
                ? '<button type="button" class="inc-btn-secondary" id="incBtnAcknowledge">' + iconHtml("checkCircle", 15) + "<span>Acknowledge Report</span></button>"
                : "") +
              (canStartReview
                ? '<button type="button" class="inc-btn-secondary" id="incBtnStartReview">' + iconHtml("view", 15) + "<span>Start Review</span></button>"
                : "") +
              (!isResolved
                ? '<button type="button" class="inc-btn-primary" id="incBtnResolve">' + iconHtml("check", 15) + "<span>Mark as Resolved</span></button>"
                : '<span class="text-xs text-[#176B45] flex items-center gap-1.5">' + iconHtml("checkCircle", 15) + "<span>This incident report has been marked as resolved.</span></span>") +
            "</div>" +
            (!isResolved
              ? '<div class="pt-1">' +
                  '<label for="incPrincipalResponseInput" class="block text-xs font-medium text-[#29352E] mb-1.5">Private Response to Teacher</label>' +
                  '<textarea id="incPrincipalResponseInput" class="inc-response-textarea" placeholder="Write a confidential response or follow-up guidance for ' + esc(report.teacher_name) + '…"></textarea>' +
                  '<div class="mt-2 flex items-center justify-end">' +
                    '<button type="button" class="inc-btn-primary" id="incBtnSendResponse">' + iconHtml("send", 14) + "<span>Send Response</span></button>" +
                  "</div>" +
                "</div>"
              : "") +
          "</div>" +
        "</section>";
    }

    var eventsHtml = '<div class="inc-activity-list">';
    (report.events || []).forEach(function (ev) {
      var label = EVENT_LABELS[ev.event_type] || ev.event_type;
      var roleTag = ev.actor_role === "principal" ? "Principal" : (ev.actor_role === "superadmin" ? "School Administration" : "Teacher");
      var dotCls = ev.event_type === "response_added" ? "is-response" : "";
      eventsHtml +=
        '<div class="inc-activity-item">' +
          '<span class="inc-activity-dot ' + dotCls + '" aria-hidden="true"></span>' +
          '<div class="inc-activity-head">' +
            '<span class="inc-activity-title">' + esc(label) + "</span>" +
            '<span class="inc-activity-time">' + esc(formatFullStamp(ev.created_at)) + "</span>" +
          "</div>" +
          '<div class="inc-activity-actor">' + esc(ev.actor_name) + " &middot; " + esc(roleTag) + "</div>" +
          (ev.message ? '<div class="inc-activity-msg">' + esc(ev.message) + "</div>" : "") +
        "</div>";
    });
    eventsHtml += "</div>";

    pane.innerHTML =
      '<div class="inc-detail-header">' +
        '<div class="inc-detail-header-left">' +
          '<button type="button" class="inc-panel-back-btn" id="incDetailBackBtn" aria-label="Back to incident timeline">' +
            iconHtml("back", 15) + "<span>Back</span>" +
          "</button>" +
          '<span class="inc-cat-icon ' + prioIconCls + '" aria-hidden="true">' + iconHtml(catMeta.icon || report.category_icon, 22) + "</span>" +
          '<div class="min-w-0 flex-1">' +
            '<h2 class="inc-detail-title">' + esc(report.title) + "</h2>" +
            '<div class="inc-detail-ref">' +
              '<span>' + esc(report.reference_code) + "</span>" +
              renderStatusBadge(report.status) +
            "</div>" +
          "</div>" +
        "</div>" +
        '<button type="button" class="inc-detail-close" id="incDetailCloseBtn" aria-label="Close report details">' +
          iconHtml("close", 18) +
        "</button>" +
      "</div>" +
      '<div class="inc-detail-body">' +
        '<section aria-label="Incident information">' +
          '<div class="inc-section-label">Incident Information</div>' +
          '<div class="inc-info-grid">' +
            '<div>' +
              '<div class="inc-info-cell-label">Incident Date &amp; Time</div>' +
              '<div class="inc-info-cell-val">' + esc(formatFullStamp(report.incident_at)) + "</div>" +
            "</div>" +
            '<div>' +
              '<div class="inc-info-cell-label">Student or Class Involved</div>' +
              '<div class="inc-info-cell-val">' + esc(report.involved_subject || "Not specified") + "</div>" +
            "</div>" +
            '<div>' +
              '<div class="inc-info-cell-label">Category</div>' +
              '<div class="inc-info-cell-val">' + esc(report.category_label) + "</div>" +
            "</div>" +
            '<div>' +
              '<div class="inc-info-cell-label">Priority</div>' +
              '<div class="inc-info-cell-val">' + renderPriorityBadge(report.priority) + "</div>" +
            "</div>" +
            '<div>' +
              '<div class="inc-info-cell-label">' + (state.mode === "principal" ? "Submitted By" : "Private Recipient") + "</div>" +
              '<div class="inc-info-cell-val">' + esc(state.mode === "principal" ? (report.teacher_name + " (" + (report.department || "Faculty") + ")") : recipientDisplay) + "</div>" +
            "</div>" +
            '<div>' +
              '<div class="inc-info-cell-label">Campus</div>' +
              '<div class="inc-info-cell-val">' + esc(report.campus || "Sensok") + "</div>" +
            "</div>" +
          "</div>" +
        "</section>" +
        '<section aria-label="Incident description">' +
          '<div class="inc-section-label">Description</div>' +
          '<div class="inc-description-box">' + esc(report.description) + "</div>" +
        "</section>" +
        '<section aria-label="Supporting attachments">' +
          '<div class="inc-section-label">Attachments (' + (report.attachments ? report.attachments.length : 0) + ")</div>" +
          attachmentsHtml +
        "</section>" +
        principalControlsHtml +
        '<section aria-label="Response and activity history">' +
          '<div class="inc-section-label">Response &amp; Activity</div>' +
          eventsHtml +
        "</section>" +
      "</div>";

    layout.classList.add("has-selection");
    pane.setAttribute("aria-hidden", "false");
    if (!wasOpen) {
      pane.classList.add("is-open", "is-entering");
      requestAnimationFrame(function () {
        requestAnimationFrame(function () { pane.classList.remove("is-entering"); });
      });
    } else {
      pane.classList.add("is-open");
      pane.classList.remove("is-entering");
    }

    document.getElementById("incDetailCloseBtn").onclick = closeDetailPanel;
    document.getElementById("incDetailBackBtn").onclick = closeDetailPanel;

    pane.querySelectorAll("[data-att-preview]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var aid = this.getAttribute("data-att-preview");
        var att = (report.attachments || []).find(function (a) { return a.id === aid; });
        if (att) openAttachment(att, false);
      });
    });
    pane.querySelectorAll("[data-att-download]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var aid = this.getAttribute("data-att-download");
        var att = (report.attachments || []).find(function (a) { return a.id === aid; });
        if (att) openAttachment(att, true);
      });
    });

    if (state.mode === "principal") {
      var ackBtn = document.getElementById("incBtnAcknowledge");
      var revBtn = document.getElementById("incBtnStartReview");
      var resBtn = document.getElementById("incBtnResolve");
      var sendBtn = document.getElementById("incBtnSendResponse");
      if (ackBtn) ackBtn.onclick = function () { runPrincipalAction(report.id, "acknowledge", ackBtn); };
      if (revBtn) revBtn.onclick = function () { runPrincipalAction(report.id, "review", revBtn); };
      if (resBtn) resBtn.onclick = function () { runPrincipalAction(report.id, "resolve", resBtn); };
      if (sendBtn) sendBtn.onclick = function () { runPrincipalResponse(report.id, sendBtn); };
    }

    hydrateAttachmentThumbnails(pane, report);
    hydrateIcons(pane);
  }

  function selectReport(id) {
    if (state.selectedId === id) {
      closeDetailPanel();
      return;
    }
    state.selectedId = id;
    renderTimeline();
    renderDetailPanel();
  }

  function closeDetailPanel() {
    state.selectedId = null;
    renderTimeline();
    renderDetailPanel();
  }

  async function runPrincipalAction(incidentId, action, btn) {
    if (state.busyAction) return;
    state.busyAction = true;
    if (btn) {
      btn.disabled = true;
      btn.setAttribute("aria-busy", "true");
    }
    try {
      var noteEl = document.getElementById("incPrincipalResponseInput");
      var note = (action === "resolve" && noteEl) ? noteEl.value.trim() : "";
      var json = await api("/api/incidents/" + encodeURIComponent(incidentId) + "/" + action, {
        method: "POST",
        body: JSON.stringify(note ? { note: note } : {})
      });
      if (json.data) {
        replaceReportInState(json.data);
        renderTimeline();
        renderDetailPanel();
        var msgMap = {
          acknowledge: "Report acknowledged. Teacher notified.",
          review: "Review started. Teacher notified.",
          resolve: "Incident marked as resolved. Teacher notified."
        };
        toast(msgMap[action] || "Report updated.", "success");
      }
    } catch (err) {
      toast(err.message || "Could not update incident report.", "error");
    } finally {
      state.busyAction = false;
      if (btn) {
        btn.disabled = false;
        btn.removeAttribute("aria-busy");
      }
    }
  }

  async function runPrincipalResponse(incidentId, btn) {
    if (state.busyAction) return;
    var input = document.getElementById("incPrincipalResponseInput");
    var msg = input ? input.value.trim() : "";
    if (msg.length < 2) {
      toast("Please write a response before sending.", "warning");
      if (input) input.focus();
      return;
    }
    state.busyAction = true;
    btn.disabled = true;
    btn.setAttribute("aria-busy", "true");
    try {
      var json = await api("/api/incidents/" + encodeURIComponent(incidentId) + "/respond", {
        method: "POST",
        body: JSON.stringify({ message: msg })
      });
      if (json.data) {
        replaceReportInState(json.data);
        renderTimeline();
        renderDetailPanel();
        toast("Private response sent to teacher.", "success");
      }
    } catch (err) {
      toast(err.message || "Could not send response.", "error");
    } finally {
      state.busyAction = false;
      btn.disabled = false;
      btn.removeAttribute("aria-busy");
    }
  }

  function replaceReportInState(updated) {
    var idx = state.reports.findIndex(function (r) { return r.id === updated.id; });
    if (idx !== -1) state.reports[idx] = updated;
    else state.reports.unshift(updated);
  }

  // ── Create Report Modal (Teacher Portal) ────────────────────────────────────
  function renderStagedFiles() {
    var list = document.getElementById("incStagedFilesList");
    if (!list) return;
    if (!state.stagedFiles.length) {
      list.innerHTML = "";
      return;
    }
    var html = "";
    state.stagedFiles.forEach(function (file, idx) {
      var kb = file.size < 1024 * 1024
        ? (file.size / 1024).toFixed(1) + " KB"
        : (file.size / (1024 * 1024)).toFixed(2) + " MB";
      html +=
        '<div class="inc-att-row">' +
          '<div class="inc-att-left">' +
            '<span class="inc-att-icon" aria-hidden="true">' + iconHtml("paperclip", 16) + "</span>" +
            '<div class="inc-att-meta">' +
              '<div class="inc-att-name">' + esc(file.name) + "</div>" +
              '<div class="inc-att-size">' + esc(kb) + "</div>" +
            "</div>" +
          "</div>" +
          '<button type="button" class="inc-att-btn" data-remove-staged="' + idx + '" aria-label="Remove ' + esc(file.name) + '">' +
            iconHtml("close", 13) + "<span>Remove</span>" +
          "</button>" +
        "</div>";
    });
    list.innerHTML = html;
    list.querySelectorAll("[data-remove-staged]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var i = parseInt(this.getAttribute("data-remove-staged"), 10);
        state.stagedFiles.splice(i, 1);
        renderStagedFiles();
      });
    });
    hydrateIcons(list);
  }

  function addStagedFiles(fileList) {
    var allowed = ["pdf", "png", "jpg", "jpeg", "webp", "docx", "txt"];
    var errEl = document.getElementById("incCreateError");
    for (var i = 0; i < fileList.length; i++) {
      var f = fileList[i];
      if (state.stagedFiles.length >= 5) {
        showCreateError("Maximum 5 supporting attachments allowed per report.");
        break;
      }
      var ext = (f.name.split(".").pop() || "").toLowerCase();
      if (allowed.indexOf(ext) === -1) {
        showCreateError("Unsupported format for '" + f.name + "'. Allowed: PDF, PNG, JPG, WEBP, DOCX, TXT.");
        continue;
      }
      if (f.size > 10 * 1024 * 1024 || f.size === 0) {
        showCreateError("'" + f.name + "' must be between 1 byte and 10 MB.");
        continue;
      }
      state.stagedFiles.push(f);
      if (errEl) errEl.classList.add("hidden");
    }
    renderStagedFiles();
  }

  function showCreateError(msg) {
    var box = document.getElementById("incCreateError");
    var txt = document.getElementById("incCreateErrorText");
    if (!box || !txt) return;
    txt.textContent = msg;
    box.classList.remove("hidden");
  }

  function clearCreateError() {
    var box = document.getElementById("incCreateError");
    if (box) box.classList.add("hidden");
  }

  function updateSafetyBanner() {
    var box = document.getElementById("incCreateSafetyNotice");
    if (!box) return;
    var prio = (document.getElementById("incFieldPriority") || {}).value || "normal";
    var cat = (document.getElementById("incFieldCategory") || {}).value || "";
    var isUrgent = prio === "urgent" || cat === "safety_security";
    box.classList.toggle("is-urgent", isUrgent);
  }

  /* ── Context state machine (loading → ready | error) ──────────────────
     The popup must NEVER sit in the static "Identifying…" placeholder:
     it shows a compact spinner while retrieving the authenticated faculty
     member and their assigned Principal, swaps to real names immediately
     after completion, and offers an actionable Retry on failure. Submission
     stays disabled until the recipient is verified. */
  function renderContextPending() {
    var banner = document.getElementById("incCreateContextSummary");
    if (!banner) return;
    banner.classList.remove("is-error");
    banner.innerHTML =
      '<span class="ngis-modal-context__spinner" aria-hidden="true"></span>' +
      "<span>Verifying your faculty account and assigned Principal…</span>";
    setCreateSubmitEnabled(false);
  }

  function renderContextError(err) {
    var banner = document.getElementById("incCreateContextSummary");
    if (!banner) return;
    banner.classList.add("is-error");
    banner.innerHTML =
      '<span data-ngis-icon="warning" data-icon-size="15" aria-hidden="true"></span>' +
      "<span>Could not verify the report recipient" +
      (err && err.message ? " (" + esc(err.message) + ")" : "") +
      ".</span>" +
      '<button type="button" class="ngis-modal-context__retry" id="incContextRetryBtn">Retry</button>';
    var retry = document.getElementById("incContextRetryBtn");
    if (retry) retry.onclick = function () { ensureCreateContext(true); };
    if (window.hydrateIcons) window.hydrateIcons(banner);
    setCreateSubmitEnabled(false);
  }

  function setCreateSubmitEnabled(enabled) {
    var btn = document.getElementById("incCreateSubmitBtn");
    if (!btn) return;
    btn.disabled = !enabled || Boolean(state.busyAction);
    if (!enabled) btn.setAttribute("data-reason", "recipient-unverified");
    else btn.removeAttribute("data-reason");
  }

  function renderContextReady() {
    updateRoutingBanner();
    setCreateSubmitEnabled(true);
  }

  async function ensureCreateContext(force) {
    if (state.context && !force) { renderContextReady(); return; }
    renderContextPending();
    try {
      var res = await api("/api/incidents/context");
      state.context = res.data;
      populateCreateModalOptions(state.context);
      renderContextReady();
    } catch (err) {
      state.context = null;
      renderContextError(err);
    }
  }

  function updateRoutingBanner() {
    var banner = document.getElementById("incCreateContextSummary");
    if (!banner || !state.context) return;
    var principal = state.context.assigned_principal || {};
    var escalation = state.context.escalation_recipient || {};
    var escalateEl = document.getElementById("incFieldEscalate");
    var isEsc = Boolean(escalateEl && escalateEl.checked);
    var recipientText = isEsc
      ? (escalation.name || "School Administration Oversight")
      : (principal.name || "Assigned Principal");

    banner.innerHTML =
      '<span class="inc-form-context__icon" aria-hidden="true">' + iconHtml("shield", 16) + "</span>" +
      '<span class="inc-form-context__copy"><span class="inc-form-context__label">Confidential</span>' +
      '<span>Private to ' + esc(recipientText) + "</span></span>";
    hydrateIcons(banner);
  }

  function readCreateDraftSnapshot() {
    var value = function (id) {
      var field = document.getElementById(id);
      return field ? field.value : "";
    };
    return {
      title: value("incFieldTitle"),
      category: value("incFieldCategory"),
      incident_at: value("incFieldDatetime"),
      priority: value("incFieldPriority"),
      involved_subject: value("incFieldInvolved"),
      description: value("incFieldDescription"),
      escalate: Boolean((document.getElementById("incFieldEscalate") || {}).checked),
      files: state.stagedFiles.slice()
    };
  }

  function isCreateDraftDirty() {
    var baseline = state.createDraftBaseline;
    if (!baseline) return false;
    var current = readCreateDraftSnapshot();
    var keys = ["title", "category", "incident_at", "priority", "involved_subject", "description", "escalate"];
    if (keys.some(function (key) { return current[key] !== baseline[key]; })) return true;
    if (current.files.length !== baseline.files.length) return true;
    return current.files.some(function (file, index) { return file !== baseline.files[index]; });
  }

  function confirmDiscardCreateDraft() {
    var options = {
      title: "Discard incident report?",
      description: "Your unsaved report details and selected attachments will be lost.",
      consequence: "The report has not been submitted.",
      confirmLabel: "Discard Report",
      cancelLabel: "Keep Editing",
      isDestructive: true,
      isRecoverable: false,
      icon: "warning"
    };
    if (window.NGIS_UX && typeof window.NGIS_UX.confirm === "function") {
      return window.NGIS_UX.confirm(options);
    }
    return Promise.resolve(window.confirm("Discard this unsaved incident report?"));
  }

  function modalExitDelay(overlay) {
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return 0;
    return window.matchMedia && window.matchMedia("(max-width: 640px)").matches ? 260 : 210;
  }

  function openCreateModal(prefillDraft) {
    var overlay = document.getElementById("incCreateModal");
    if (!overlay) return;
    if (state.modalCloseTimer) {
      clearTimeout(state.modalCloseTimer);
      state.modalCloseTimer = null;
    }
    state.modalCloseGeneration++;
    state.closePromptPending = false;
    clearCreateError();

    state.submissionToken = "sub-" + Date.now() + "-" + Math.random().toString(36).slice(2, 8);

    var titleEl = document.getElementById("incFieldTitle");
    var catEl = document.getElementById("incFieldCategory");
    var dtEl = document.getElementById("incFieldDatetime");
    var prioEl = document.getElementById("incFieldPriority");
    var invEl = document.getElementById("incFieldInvolved");
    var descEl = document.getElementById("incFieldDescription");
    var escEl = document.getElementById("incFieldEscalate");
    populateCreateModalOptions(state.context || {});

    if (prefillDraft) {
      titleEl.value = prefillDraft.title || "";
      catEl.value = prefillDraft.category || "student_behavior";
      dtEl.value = prefillDraft.incident_at || currentLocalDatetimeInputValue();
      prioEl.value = prefillDraft.priority || "normal";
      invEl.value = prefillDraft.involved_subject || "";
      descEl.value = prefillDraft.description || "";
      if (escEl) escEl.checked = prefillDraft.routing_target === "superadmin";
      state.stagedFiles = Array.isArray(prefillDraft.files) ? prefillDraft.files.slice() : [];
    } else {
      titleEl.value = "";
      catEl.value = "student_behavior";
      dtEl.value = currentLocalDatetimeInputValue();
      prioEl.value = "normal";
      invEl.value = "";
      descEl.value = "";
      if (escEl) escEl.checked = false;
      state.stagedFiles = [];
    }

    renderStagedFiles();
    updateSafetyBanner();
    state.createDraftBaseline = readCreateDraftSnapshot();

    overlay.classList.remove("is-visible");
    overlay.classList.add("is-open");

    // Shared modal foundation: scroll lock + focus trap + Escape + restore.
    // Keep the adapter until the exit transition ends so the page never unlocks
    // or steals focus while the overlay is still visible.
    if (window.NGIS_MODAL && typeof window.NGIS_MODAL.adopt === "function") {
      state.modalAdapter = window.NGIS_MODAL.adopt(overlay, {
        box: overlay.querySelector(".inc-modal-card"),
        autoFocus: false,
        onEscape: closeCreateModal
      });
    }

    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        if (!overlay.classList.contains("is-open")) return;
        overlay.classList.add("is-visible");
        var finePointer = !window.matchMedia ||
          !window.matchMedia("(pointer: coarse)").matches;
        if (finePointer) titleEl.focus();
      });
    });

    ensureCreateContext();
  }

  function closeCreateModal(force) {
    var overlay = document.getElementById("incCreateModal");
    if (!overlay || !overlay.classList.contains("is-open")) return;
    if (state.modalCloseTimer) return;
    if (state.busyAction && force !== true) return;

    if (force !== true && isCreateDraftDirty()) {
      if (state.closePromptPending) return;
      state.closePromptPending = true;
      Promise.resolve(confirmDiscardCreateDraft()).then(function (confirmed) {
        if (confirmed) closeCreateModal(true);
      }).catch(function () {
        // A rejected confirmation leaves every form value and file staged.
      }).finally(function () {
        state.closePromptPending = false;
      });
      return;
    }

    var generation = ++state.modalCloseGeneration;
    overlay.classList.remove("is-visible");
    state.modalCloseTimer = setTimeout(function () {
      if (generation !== state.modalCloseGeneration || overlay.classList.contains("is-visible")) return;
      overlay.classList.remove("is-open");
      state.modalCloseTimer = null;
      if (state.modalAdapter) {
        state.modalAdapter.release();
        state.modalAdapter = null;
      }
      state.createDraftBaseline = null;
    }, modalExitDelay(overlay));
  }

  async function submitCreateReport() {
    if (state.busyAction) return;
    clearCreateError();

    // Recipient must be verified before anything can be submitted —
    // never route a confidential report on an unverified match.
    if (!state.context) {
      showCreateError("The report recipient is still being verified. Please wait a moment or use Retry.");
      ensureCreateContext();
      return;
    }

    var title = (document.getElementById("incFieldTitle").value || "").trim();
    var category = document.getElementById("incFieldCategory").value;
    var incidentAt = (document.getElementById("incFieldDatetime").value || "").trim();
    var priority = document.getElementById("incFieldPriority").value;
    var involved = (document.getElementById("incFieldInvolved").value || "").trim();
    var description = (document.getElementById("incFieldDescription").value || "").trim();
    var escalateEl = document.getElementById("incFieldEscalate");
    var routingTarget = (escalateEl && escalateEl.checked) ? "superadmin" : "principal";

    if (title.length < 3) {
      showCreateError("Please enter a clear report title (at least 3 characters).");
      document.getElementById("incFieldTitle").focus();
      return;
    }
    if (!incidentAt) {
      showCreateError("Please provide the incident date and time.");
      document.getElementById("incFieldDatetime").focus();
      return;
    }
    if (description.length < 10) {
      showCreateError("Please describe what happened (at least 10 characters).");
      document.getElementById("incFieldDescription").focus();
      return;
    }

    var submitBtn = document.getElementById("incCreateSubmitBtn");
    var submitText = document.getElementById("incCreateSubmitText");
    state.busyAction = true;
    submitBtn.disabled = true;
    submitBtn.setAttribute("aria-busy", "true");
    submitText.textContent = "Submitting…";

    var draftSnapshot = {
      title: title,
      category: category,
      incident_at: incidentAt,
      priority: priority,
      involved_subject: involved,
      description: description,
      routing_target: routingTarget,
      files: state.stagedFiles.slice()
    };

    try {
      var fd = new FormData();
      fd.append("title", title);
      fd.append("category", category);
      fd.append("incident_at", incidentAt);
      fd.append("priority", priority);
      fd.append("involved_subject", involved);
      fd.append("description", description);
      fd.append("routing_target", routingTarget);
      fd.append("submission_token", state.submissionToken);
      state.stagedFiles.forEach(function (file) {
        fd.append("attachments", file, file.name);
      });

      var res = await api("/api/incidents", { method: "POST", body: fd });
      var created = res.data;

      closeCreateModal(true);
      state.stagedFiles = [];
      state.newlyCreatedId = created.id;
      state.reports.unshift(created);
      renderTimeline();

      var recipientLabel = created.routing_target === "superadmin"
        ? "School Administration Oversight"
        : (created.assigned_principal_name || "Assigned Principal");

      if (window.NGISUndo && typeof window.NGISUndo.begin === "function") {
        window.NGISUndo.begin({
          title: "Report submitted successfully",
          description: "Private report " + created.reference_code + " sent to " + recipientLabel + ". Undo",
          durationMs: 5000,
          onUndo: function () {
            return api("/api/incidents/" + encodeURIComponent(created.id) + "/undo", { method: "POST" });
          },
          onUndoSuccess: function () {
            state.reports = state.reports.filter(function (r) { return r.id !== created.id; });
            if (state.selectedId === created.id) {
              state.selectedId = null;
              renderDetailPanel();
            }
            renderTimeline();
            openCreateModal(draftSnapshot);
            toast("Report withdrawn. Draft restored for editing.", "info");
          }
        });
      } else {
        toast("Report submitted successfully.", "success");
      }
    } catch (err) {
      showCreateError(err.message || "Could not submit incident report. Please try again.");
    } finally {
      state.busyAction = false;
      submitBtn.disabled = false;
      submitBtn.removeAttribute("aria-busy");
      submitText.textContent = "Submit Report";
    }
  }

  function resetFilters() {
    state.filters = { q: "", category: "all", priority: "all", status: "all" };
    var qEl = document.getElementById("incSearchInput");
    var cEl = document.getElementById("incFilterCategory");
    var pEl = document.getElementById("incFilterPriority");
    var sEl = document.getElementById("incFilterStatus");
    if (qEl) qEl.value = "";
    if (cEl) cEl.value = "all";
    if (pEl) pEl.value = "all";
    if (sEl) sEl.value = "all";
    renderTimeline();
  }

  function populateCreateModalOptions(ctx) {
    var catEl = document.getElementById("incFieldCategory");
    if (catEl) {
      catEl.innerHTML = CATEGORIES.map(function (c) {
        return '<option value="' + esc(c.key) + '">' + esc(c.label) + "</option>";
      }).join("");
    }
    var dl = document.getElementById("incInvolvedSuggestions");
    if (dl && ctx && Array.isArray(ctx.involvement_suggestions)) {
      dl.innerHTML = ctx.involvement_suggestions.map(function (s) {
        return '<option value="' + esc(s) + '"></option>';
      }).join("");
    }
    var phoneEl = document.getElementById("incSafetyPhone");
    if (phoneEl && ctx && ctx.urgent_safety_contact) {
      phoneEl.textContent = ctx.urgent_safety_contact.phone || "+855 23 888 777";
    }
  }

  function populateFilterOptions() {
    var catFilter = document.getElementById("incFilterCategory");
    if (catFilter) {
      catFilter.innerHTML = '<option value="all">All Categories</option>' +
        CATEGORIES.map(function (c) {
          return '<option value="' + esc(c.key) + '">' + esc(c.label) + "</option>";
        }).join("");
    }
  }

  function bindUi() {
    var qEl = document.getElementById("incSearchInput");
    var cEl = document.getElementById("incFilterCategory");
    var pEl = document.getElementById("incFilterPriority");
    var sEl = document.getElementById("incFilterStatus");
    var resetBtn = document.getElementById("incResetFiltersBtn");

    if (qEl) qEl.oninput = function () { state.filters.q = this.value; renderTimeline(); };
    if (cEl) cEl.onchange = function () { state.filters.category = this.value; renderTimeline(); };
    if (pEl) pEl.onchange = function () { state.filters.priority = this.value; renderTimeline(); };
    if (sEl) sEl.onchange = function () { state.filters.status = this.value; renderTimeline(); };
    if (resetBtn) resetBtn.onclick = resetFilters;

    var createBtn = document.getElementById("btnCreateIncidentReport");
    if (createBtn) createBtn.onclick = function () { openCreateModal(); };
    var mobCreateBtn = document.getElementById("btnMobileCreateIncidentReport");
    if (mobCreateBtn) mobCreateBtn.onclick = function () { openCreateModal(); };

    var closeModalBtn = document.getElementById("incCreateCloseBtn");
    var backModalBtn = document.getElementById("incCreateBackBtn");
    var cancelModalBtn = document.getElementById("incCreateCancelBtn");
    var modalBackdrop = document.getElementById("incCreateBackdrop");
    var createForm = document.getElementById("incCreateForm");
    if (closeModalBtn) closeModalBtn.onclick = closeCreateModal;
    if (backModalBtn) backModalBtn.onclick = closeCreateModal;
    if (cancelModalBtn) cancelModalBtn.onclick = closeCreateModal;
    if (modalBackdrop) modalBackdrop.onclick = closeCreateModal;
    if (createForm) createForm.onsubmit = function (e) { e.preventDefault(); submitCreateReport(); };

    var prioField = document.getElementById("incFieldPriority");
    var catField = document.getElementById("incFieldCategory");
    var escField = document.getElementById("incFieldEscalate");
    if (prioField) prioField.onchange = updateSafetyBanner;
    if (catField) catField.onchange = updateSafetyBanner;
    if (escField) escField.onchange = updateRoutingBanner;

    var dz = document.getElementById("incDropzone");
    var fileInput = document.getElementById("incAttachmentInput");
    if (dz && fileInput) {
      dz.onclick = function () { fileInput.click(); };
      dz.onkeydown = function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); } };
      dz.ondragover = function (e) { e.preventDefault(); dz.classList.add("is-dragover"); };
      dz.ondragleave = function () { dz.classList.remove("is-dragover"); };
      dz.ondrop = function (e) {
        e.preventDefault();
        dz.classList.remove("is-dragover");
        if (e.dataTransfer && e.dataTransfer.files) addStagedFiles(e.dataTransfer.files);
      };
      fileInput.onchange = function () {
        if (this.files) addStagedFiles(this.files);
        this.value = "";
      };
    }

    var prevClose = document.getElementById("incPreviewCloseBtn");
    var prevBack = document.getElementById("incPreviewBackdrop");
    if (prevClose) prevClose.onclick = closePreviewModal;
    if (prevBack) prevBack.onclick = closePreviewModal;

    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      var prev = document.getElementById("incPreviewModal");
      var cr = document.getElementById("incCreateModal");
      if (prev && prev.classList.contains("is-open")) { closePreviewModal(); return; }
      if (cr && cr.classList.contains("is-open")) { closeCreateModal(); return; }
      if (state.selectedId) closeDetailPanel();
    });
  }

  async function loadAll() {
    state.loading = true;
    state.selectedId = null;
    renderTimeline();
    renderDetailPanel();

    try {
      var results = await Promise.all([
        api("/api/incidents/context"),
        api("/api/incidents")
      ]);
      state.context = results[0].data;
      state.reports = Array.isArray(results[1].data) ? results[1].data : [];

      var pLabel = document.getElementById("incAssignedPrincipalLabel");
      if (pLabel && state.context) {
        if (state.mode === "teacher" && state.context.assigned_principal) {
          pLabel.textContent = "Private reports directly to Assigned Principal (" + state.context.assigned_principal.name + ")";
        } else if (state.mode === "principal" && state.context.actor) {
          pLabel.textContent = "Confidential faculty reports routed to " + state.context.actor.name + " (" + (state.context.actor.campus || "All Campuses") + ")";
        }
      }
      populateCreateModalOptions(state.context);
    } catch (err) {
      toast(err.message || "Unable to load incident reports.", "error");
    } finally {
      state.loading = false;
      renderTimeline();
    }
  }

  function init(opts) {
    opts = opts || {};
    state.mode = opts.mode || (document.body.getAttribute("data-role") === "principal" ? "principal" : "teacher");
    state.filters = { q: "", category: "all", priority: "all", status: "all" };
    populateFilterOptions();
    bindUi();
    loadAll();
  }

  window.NGISIncidentWorkspace = {
    init: init,
    refresh: loadAll,
    openCreateModal: openCreateModal,
    closeCreateModal: closeCreateModal,
    closeDetailPanel: closeDetailPanel,
    resetFilters: resetFilters,
    selectReport: selectReport
  };
})(window, document);
