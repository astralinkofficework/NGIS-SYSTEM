/**
 * NGIS Student Notebook — Academic Drive & File Management Workspace
 * Connects to /api/notebook/* for private per-student subject notebooks,
 * folders, documents, uploads, search, Trash recovery, and modal actions.
 */
(function (window, document) {
  "use strict";

  var state = {
    view: "home",         // home | drive | notebooks | recent | starred | trash
    folderId: null,
    viewMode: "grid",     // grid | list
    sortBy: "updated_at",
    sortDir: "desc",
    q: "",
    filterType: "",
    filterSubject: "",
    filterDate: "",
    page: 1,              // server-side pagination page (paginated collections)
    perPage: 12,          // items per page (configurable, synced with backend prefs)
    pagination: null,     // { page, per_page, total, pages_total } from backend
    expanded: {},         // Show More expansion state per section key
    bootstrap: null,
    browse: null,
    selectedId: null,
    uploads: []           // active upload tasks { id, name, progress, status, xhr, retryFn }
  };

  var SHOWMORE_INITIAL_ROWS = 2;   // complete rows revealed initially per section
  var SHOWMORE_LIST_INITIAL = 10;  // initial rows in list (table) view
  var _progressEl = null;
  var _progressTimer = null;
  var _gridResizeObserver = null;
  var _resizeRaf = 0;

  /* ── Top Navigation Progress Bar (uses global NGISProgress when mounted) */
  function startTopProgress() {
    if (window.NGISProgress && typeof window.NGISProgress.start === "function") {
      window.NGISProgress.start();
      return;
    }
    if (!_progressEl) {
      _progressEl = document.createElement("div");
      _progressEl.className = "nb-top-progress";
      document.body.appendChild(_progressEl);
    }
    clearTimeout(_progressTimer);
    _progressEl.classList.remove("done");
    _progressEl.classList.add("active");
  }

  function stopTopProgress() {
    if (window.NGISProgress && typeof window.NGISProgress.complete === "function") {
      window.NGISProgress.complete();
      return;
    }
    if (!_progressEl) return;
    _progressEl.classList.add("done");
    _progressTimer = setTimeout(function () {
      _progressEl.classList.remove("active", "done");
    }, 320);
  }

  function isHomeRoot() {
    return state.view === "home" && !state.folderId && !state.q &&
      !state.filterType && !state.filterSubject && !state.filterDate;
  }

  function isNotebooksRoot() {
    return state.view === "notebooks" && !state.folderId && !state.q;
  }

  // Compact homepage sections use Show More/Show Less; larger collections
  // (drive folders, trash, starred, recent, search) use server pagination.
  function usesPagination() {
    return !isHomeRoot() && !isNotebooksRoot();
  }

  function resetPagination() {
    state.page = 1;
    state.expanded = {};
  }

  function skeletonHtml() {
    var cards = "";
    for (var i = 0; i < 8; i++) cards += '<div class="nb-skel-card"></div>';
    return (
      '<div class="nb-skel-wrap" aria-hidden="true">' +
        '<div class="nb-skel-row"></div>' +
        '<div class="nb-skel-row short"></div>' +
        '<div class="nb-skel-grid">' + cards + "</div>" +
      "</div>"
    );
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function iconHtml(name) {
    if (window.NGIS && typeof window.NGIS.icon === "function") {
      return window.NGIS.icon(name);
    }
    return '<span data-ngis-icon="' + esc(name) + '"></span>';
  }

  function icon3dHtml(concept, size, alt) {
    if (window.NGIS3D && typeof window.NGIS3D.html === "function") {
      return window.NGIS3D.html(concept, { size: size || 28, alt: alt || "" });
    }
    return '<img src="../../assets/images/icons-3d/' + esc(concept || "notepad") + '.png" width="' + (size || 28) + '" height="' + (size || 28) + '" class="ngis-3d-icon" alt="' + esc(alt || "") + '" style="background:transparent !important;">';
  }

  function toast(msg, kind) {
    if (window.NGIS_UX && typeof window.NGIS_UX.toast === "function") {
      window.NGIS_UX.toast(msg, kind || "info");
      return;
    }
    var t = document.createElement("div");
    t.textContent = msg;
    t.style.cssText = "position:fixed;bottom:22px;right:22px;z-index:1400;background:#176B45;color:#fff;padding:10px 16px;border-radius:8px;font-size:13px;box-shadow:0 8px 24px rgba(0,0,0,0.16);";
    if (kind === "error") t.style.background = "#DC2626";
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 3200);
  }

  function authHeaders() {
    var h = {};
    if (window.NGISAuth && typeof window.NGISAuth.getToken === "function") {
      var tok = window.NGISAuth.getToken();
      if (tok) h["Authorization"] = "Bearer " + tok;
    }
    return h;
  }

  async function api(url, opts) {
    if (window.NGISAuth && typeof window.NGISAuth.api === "function") {
      return await window.NGISAuth.api(url, opts);
    }
    var res = await fetch(url, opts || {});
    var j = await res.json();
    if (!res.ok) throw new Error((j.error && j.error.message) || "Request failed");
    return j;
  }

  function fmtSize(bytes) {
    var b = Number(bytes || 0);
    if (b < 1024) return b + " B";
    if (b < 1024 * 1024) return (b / 1024).toFixed(1) + " KB";
    return (b / (1024 * 1024)).toFixed(2) + " MB";
  }

  function fmtDate(iso) {
    if (!iso) return "—";
    try {
      var d = new Date(iso);
      return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
    } catch (e) {
      return String(iso).slice(0, 10);
    }
  }

  function fileTypeLabel(item) {
    if (item.item_type === "document") return "Notebook Doc";
    var ext = String(item.file_ext || "").toUpperCase();
    return ext ? ext + " File" : "File";
  }

  function fileIconKey(item) {
    if (item.item_type === "document") return "documents";
    var ext = String(item.file_ext || "").toLowerCase();
    if (["png", "jpg", "jpeg", "webp"].indexOf(ext) !== -1) return "image";
    if (ext === "pdf") return "report";
    return "file";
  }

  /* ── Centralized Clean Modals ────────────────────────────────────────── */
  function openModal(opts) {
    var prev = document.getElementById("nbActiveModal");
    if (prev) prev.remove();
    var opener = document.activeElement;

    var bd = document.createElement("div");
    bd.id = "nbActiveModal";
    bd.className = "ngis-dialog-backdrop is-visible nb-preview-backdrop";
    bd.setAttribute("role", "dialog");
    bd.setAttribute("aria-modal", "true");

    var card = document.createElement("div");
    card.className = "nb-modal-card" + (opts.wide ? " wide" : "");
    card.innerHTML =
      '<div class="nb-modal-head">' +
        '<h3>' + esc(opts.title || "Action") + '</h3>' +
        '<button type="button" class="nb-prev-close" data-close="1" aria-label="Close modal">&times;</button>' +
      '</div>' +
      '<div class="nb-modal-body" id="nbModalBody"></div>' +
      '<div class="nb-modal-foot" id="nbModalFoot"></div>';

    bd.appendChild(card);
    document.body.appendChild(bd);

    var bodyEl = card.querySelector("#nbModalBody");
    var footEl = card.querySelector("#nbModalFoot");
    if (typeof opts.renderBody === "function") opts.renderBody(bodyEl, closeFn);

    function closeFn() {
      document.removeEventListener("keydown", onEsc);
      bd.remove();
      if (opener && opener.focus) try { opener.focus(); } catch (e) {}
    }

    function onEsc(e) {
      if (e.key === "Escape") closeFn();
    }
    document.addEventListener("keydown", onEsc);
    bd.addEventListener("click", function (e) { if (e.target === bd) closeFn(); });
    card.querySelector("[data-close='1']").addEventListener("click", closeFn);

    var cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "btn btn-secondary";
    cancelBtn.textContent = opts.cancelLabel || "Cancel";
    cancelBtn.addEventListener("click", closeFn);
    footEl.appendChild(cancelBtn);

    if (opts.confirmLabel) {
      var confirmBtn = document.createElement("button");
      confirmBtn.type = "button";
      confirmBtn.className = "btn " + (opts.isDestructive ? "btn-danger" : "btn-primary");
      confirmBtn.textContent = opts.confirmLabel;
      confirmBtn.addEventListener("click", async function () {
        if (typeof opts.onConfirm === "function") {
          confirmBtn.disabled = true;
          try {
            var shouldClose = await opts.onConfirm(bodyEl, closeFn);
            if (shouldClose !== false) closeFn();
          } finally {
            confirmBtn.disabled = false;
          }
        } else {
          closeFn();
        }
      });
      footEl.appendChild(confirmBtn);
    }

    setTimeout(function () {
      var firstInp = card.querySelector("input, select, button");
      if (firstInp) try { firstInp.focus(); } catch (e) {}
    }, 20);
    return { body: bodyEl, close: closeFn };
  }

  /* ── Data Loading ────────────────────────────────────────────────────── */
  async function loadBootstrap() {
    var res = await api("/api/notebook/bootstrap");
    state.bootstrap = res.data;
    if (res.data && res.data.preferences) {
      if (!state._prefsLoaded) {
        state.viewMode = res.data.preferences.view_mode || "grid";
        state.sortBy = res.data.preferences.sort_by || "updated_at";
        state.sortDir = res.data.preferences.sort_dir || "desc";
        state.perPage = Number(res.data.preferences.per_page || 12) || 12;
        state._prefsLoaded = true;
      }
    }
    updateChromeFromBootstrap();
    return res.data;
  }

  function updateChromeFromBootstrap() {
    var data = state.bootstrap;
    if (!data) return;

    // Counts
    var c = data.counts || {};
    var cDrive = document.getElementById("nbCountDrive");
    var cNb = document.getElementById("nbCountNotebooks");
    var cStar = document.getElementById("nbCountStarred");
    var cTrash = document.getElementById("nbCountTrash");
    if (cDrive) cDrive.textContent = String(c.active || 0);
    if (cNb) cNb.textContent = String(c.notebooks || 0);
    if (cStar) cStar.textContent = String(c.starred || 0);
    if (cTrash) cTrash.textContent = String(c.trash || 0);

    // Storage bar
    var st = data.storage || {};
    var pct = Math.min(100, Number(st.percent || 0));
    var fill = document.getElementById("nbStorageFill");
    var pctEl = document.getElementById("nbStoragePct");
    var lblEl = document.getElementById("nbStorageLabel");
    if (fill) {
      fill.style.width = pct + "%";
      fill.style.background = pct >= 90 ? "#DC2626" : "#176B45";
    }
    if (pctEl) pctEl.textContent = pct.toFixed(1) + "%";
    if (lblEl) lblEl.textContent = fmtSize(st.used_bytes || 0) + " of " + fmtSize(st.quota_bytes || 0) + " used";

    // General identity uses the live shared Main Class resolver.
    var metaEl = document.getElementById("nbStudentScopeMeta");
    if (metaEl && data.student) {
      metaEl.setAttribute('data-ngis-student-classes', 'self');
      if (window.NGISStudentClasses) NGISStudentClasses.refresh();
    }

    // Subject filter select (authentic student subjects)
    var sel = document.getElementById("nbFilterSubject");
    if (sel) {
      var prev = state.filterSubject;
      var html = '<option value="">All Subjects</option>';
      (data.notebooks || []).forEach(function (nb) {
        if (nb.subject_key) {
          html += '<option value="' + esc(nb.subject_key) + '">' + esc(nb.name) + "</option>";
        }
      });
      sel.innerHTML = html;
      sel.value = prev;
    }

    // View mode toggle buttons
    var gBtn = document.getElementById("nbViewGridBtn");
    var lBtn = document.getElementById("nbViewListBtn");
    if (gBtn) gBtn.classList.toggle("active", state.viewMode === "grid");
    if (lBtn) lBtn.classList.toggle("active", state.viewMode === "list");

    var sortSel = document.getElementById("nbSortBy");
    if (sortSel) {
      var val = state.sortBy + ":" + state.sortDir;
      if (sortSel.querySelector('option[value="' + val + '"]')) sortSel.value = val;
    }
  }

  async function refreshDrive(opts) {
    var container = document.getElementById("nbBrowseContent");
    // Skeleton only when there is nothing meaningful to keep visible
    // (first load or an explicit view switch), not on every filter keystroke.
    if (container && (opts && opts.skeleton)) {
      container.innerHTML = skeletonHtml();
    }
    startTopProgress();
    try {
      await loadBootstrap();
      var p = new URLSearchParams();
      p.set("view", state.view);
      if (state.folderId) p.set("folder_id", state.folderId);
      if (state.q) p.set("q", state.q);
      if (state.filterType) p.set("type", state.filterType);
      if (state.filterSubject) p.set("subject", state.filterSubject);
      if (state.filterDate) p.set("date_range", state.filterDate);
      if (state.view === "starred") p.set("starred", "1");
      p.set("sort", state.sortBy);
      p.set("dir", state.sortDir);
      if (usesPagination()) {
        p.set("page", String(state.page));
        p.set("per_page", String(state.perPage));
      }

      var res = await api("/api/notebook/browse?" + p.toString());
      state.browse = res.data;
      state.pagination = (res.data && res.data.pagination) || null;
      renderBreadcrumbs();
      renderBrowseView();
    } catch (err) {
      if (container) {
        container.innerHTML =
          '<div class="nb-empty">' +
            '<h3 class="nb-empty-title">Unable to load Student Notebook</h3>' +
            '<p style="margin:0;font-size:13px;">' + esc(err.message) + '</p>' +
            '<button type="button" class="btn btn-primary btn-sm" id="nbRetryLoadBtn">Retry</button>' +
          "</div>";
        var rb = container.querySelector("#nbRetryLoadBtn");
        if (rb) rb.addEventListener("click", refreshDrive);
      }
    } finally {
      stopTopProgress();
    }
  }

  /* ── Rendering: Breadcrumbs, Notebooks, Folders & Files ─────────────── */
  function renderBreadcrumbs() {
    var bc = document.getElementById("nbBreadcrumbs");
    var trashBanner = document.getElementById("nbTrashBanner");
    if (trashBanner) trashBanner.hidden = state.view !== "trash";
    if (!bc || !state.browse) return;

    var rootLabels = {
      home: "Home",
      drive: "My Drive",
      notebooks: "Subject Notebooks",
      recent: "Recent",
      starred: "Starred",
      trash: "Trash"
    };
    var rootLabel = rootLabels[state.view] || "Home";
    var mLbl = document.getElementById("nbMobileWsLabel");
    if (mLbl) mLbl.textContent = state.browse.current_folder ? state.browse.current_folder.name : rootLabel;

    var crumbs = state.browse.breadcrumbs || [];
    if (!crumbs.length) {
      bc.innerHTML = '<span class="nb-crumb-current">' + esc(rootLabel) + "</span>";
      return;
    }

    var html = '<button type="button" class="nb-crumb-btn" data-crumb-root="1">' + esc(rootLabel) + "</button>";
    crumbs.forEach(function (c, idx) {
      html += '<span aria-hidden="true">/</span>';
      if (idx === crumbs.length - 1) {
        html += '<span class="nb-crumb-current">' + esc(c.name) + "</span>";
      } else {
        html += '<button type="button" class="nb-crumb-btn" data-crumb-id="' + esc(c.id) + '">' + esc(c.name) + "</button>";
      }
    });
    bc.innerHTML = html;
  }

  function renderBrowseView() {
    var root = document.getElementById("nbBrowseContent");
    if (!root || !state.browse) return;

    var folders = state.browse.folders || [];
    var items = state.browse.items || [];
    var isHome = isHomeRoot();
    var notebooks = (state.bootstrap && state.bootstrap.notebooks) || [];
    var html = "";

    if (isHome && notebooks.length) {
      html +=
        '<section class="nb-sec" data-nbsec="notebooks">' +
          '<div class="nb-sec-head">' +
            '<h2 class="nb-sec-title">Subject Notebooks</h2>' +
            '<span class="nb-sec-meta" data-nbsec-meta>' + notebooks.length + ' notebooks synced with your enrollment</span>' +
          "</div>" +
          '<div class="nb-notebooks-grid" data-nbsec-grid>' +
            notebooks.map(renderNotebookCard).join("") +
          "</div>" +
        "</section>";
    } else if (state.view === "notebooks" && !state.folderId) {
      if (folders.length) {
        html +=
          '<section class="nb-sec" data-nbsec="notebookpages">' +
            '<div class="nb-sec-head">' +
              '<h2 class="nb-sec-title">Subject &amp; Personal Notebooks</h2>' +
              '<span class="nb-sec-meta" data-nbsec-meta>' + folders.length + " notebooks</span>" +
            "</div>" +
            '<div class="nb-notebooks-grid" data-nbsec-grid>' +
              folders.map(renderNotebookCard).join("") +
            "</div>" +
          "</section>";
      }
    } else if (folders.length) {
      html +=
        '<section class="nb-sec" data-nbsec="folders">' +
          '<div class="nb-sec-head">' +
            '<h2 class="nb-sec-title">Folders</h2>' +
            '<span class="nb-sec-meta" data-nbsec-meta>' + folders.length + "</span>" +
          "</div>" +
          '<div class="nb-folders-grid" data-nbsec-grid>' +
            folders.map(renderFolderCard).join("") +
          "</div>" +
        "</section>";
    }

    // Files & Documents Section
    var showItemsSection = state.view !== "notebooks" || Boolean(state.folderId) || Boolean(state.q);
    if (showItemsSection && items.length) {
      var titleLbl = isHome ? "Recent & Saved Files" : (state.view === "trash" ? "Deleted Items" : "Files & Documents");
      var totalLbl = state.pagination ? state.pagination.total : items.length;
      html +=
        '<section class="nb-sec" data-nbsec="files">' +
          '<div class="nb-sec-head">' +
            '<h2 class="nb-sec-title">' + titleLbl + "</h2>" +
            '<span class="nb-sec-meta" data-nbsec-meta>' + totalLbl + (totalLbl === 1 ? " item" : " items") + "</span>" +
          "</div>" +
          (state.viewMode === "list"
            ? renderItemsList(items)
            : '<div class="nb-files-grid" data-nbsec-grid>' + items.map(renderFileCard).join("") + "</div>") +
        "</section>";
    }

    if (!html || (showItemsSection && !items.length && !folders.length && !(isHome && notebooks.length))) {
      var emptyMsg = state.view === "trash"
        ? "Trash is empty."
        : (state.q ? 'No matches for "' + esc(state.q) + '".' : "No documents or files here yet.");
      html +=
        '<div class="nb-empty">' +
          icon3dHtml("empty-box", 48, "Empty workspace") +
          '<h3 class="nb-empty-title">' + emptyMsg + "</h3>" +
          (state.view !== "trash"
            ? '<div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center;">' +
                '<button type="button" class="btn btn-primary btn-sm" id="nbEmptyNewDocBtn">New Document</button>' +
                '<button type="button" class="btn btn-secondary btn-sm" id="nbEmptyUploadBtn">Upload File</button>' +
              "</div>"
            : "") +
        "</div>";
    }

    // Server-side pagination footer (large collections only; never mixed with Show More/Less)
    if (usesPagination() && state.pagination && Number(state.pagination.total || 0) > 0) {
      html += renderPaginationHtml(state.pagination);
    }

    root.innerHTML = html;
    if (window.NGIS && typeof window.NGIS.hydrate === "function") window.NGIS.hydrate(root);
    bindWorkspaceItems();
    applyShowMore();
    bindPagination();
    observeGridResize();
  }

  function observeGridResize() {
    var root = document.getElementById("nbBrowseContent");
    if (!root || _gridResizeObserver || typeof ResizeObserver !== "function") return;
    _gridResizeObserver = new ResizeObserver(function () {
      if (usesPagination()) return;
      cancelAnimationFrame(_resizeRaf);
      _resizeRaf = requestAnimationFrame(function () {
        applyShowMore();
      });
    });
    _gridResizeObserver.observe(root);
  }

  /* ── Show More / Show Less (compact homepage sections) ───────────────── */
  function gridColumns(el) {
    if (!el) return 4;
    try {
      var cols = getComputedStyle(el).gridTemplateColumns.split(" ").filter(Boolean).length;
      return cols > 0 ? cols : 4;
    } catch (_) { return 4; }
  }

  function applyShowMore() {
    var root = document.getElementById("nbBrowseContent");
    if (!root) return;
    var pagedView = usesPagination();

    root.querySelectorAll("[data-nbsec]").forEach(function (sec) {
      var key = sec.getAttribute("data-nbsec");
      // Remove any control bar left by a previous pass so re-runs never stack duplicates
      sec.querySelectorAll(".nb-showmore-bar").forEach(function (old) { old.remove(); });
      // Never mix pagination and Show More/Show Less in the files collection on paginated views
      if (pagedView && key === "files") return;
      var grid = sec.querySelector("[data-nbsec-grid]");
      var table = sec.querySelector(".nb-list-table tbody");
      var metaEl = sec.querySelector("[data-nbsec-meta]");
      var isList = Boolean(table);
      var children = isList
        ? Array.prototype.slice.call(table.children)
        : (grid ? Array.prototype.slice.call(grid.children) : []);
      var total = children.length;
      if (!total) return;

      var perRow = isList ? SHOWMORE_LIST_INITIAL : Math.max(1, gridColumns(grid));
      var visible = state.expanded[key] ? total : Math.min(total, perRow * SHOWMORE_INITIAL_ROWS);

      // Collapse beyond the initial rows (or expand everything if remembered)
      children.forEach(function (child, idx) {
        var hidden = idx >= visible;
        child.classList.toggle("nb-sm-hidden", hidden);
        if (!hidden && !isList) child.classList.add("nb-sm-reveal");
      });

      // Real visible/total counts
      if (metaEl) {
        if (visible < total) {
          var baseLabel = metaEl.getAttribute("data-base-label");
          if (!baseLabel) {
            baseLabel = metaEl.textContent;
            metaEl.setAttribute("data-base-label", baseLabel);
          }
          metaEl.textContent = "Showing " + visible + " of " + total;
        } else if (metaEl.getAttribute("data-base-label")) {
          metaEl.textContent = metaEl.getAttribute("data-base-label");
        }
      }

      // Controls only when content does not already fit
      if (total <= visible && !state.expanded[key]) return;

      var bar = document.createElement("div");
      bar.className = "nb-showmore-bar";
      var hiddenCount = total - visible;
      var moreBtn = document.createElement("button");
      moreBtn.type = "button";
      moreBtn.className = "nb-showmore-btn" + (state.expanded[key] ? " is-expanded" : "");
      moreBtn.setAttribute("aria-expanded", state.expanded[key] ? "true" : "false");
      moreBtn.innerHTML =
        '<span class="nb-sm-label">' +
          (state.expanded[key]
            ? "Show Less"
            : "Show More (" + hiddenCount + " more of " + total + ")") +
        "</span>" +
        '<span data-ngis-icon="' + (state.expanded[key] ? "chevronUp" : "chevronDown") + '"></span>';
      moreBtn.addEventListener("click", function () {
        state.expanded[key] = !state.expanded[key];
        // Collapse back to the anchor position without scroll jumps
        if (!state.expanded[key]) {
          var anchor = children[Math.min(perRow * SHOWMORE_INITIAL_ROWS, total) - 1];
          var secTop = sec.getBoundingClientRect().top;
          var anchorVisible = anchor && anchor.getBoundingClientRect().bottom > secTop;
          applyShowMore();
          if (anchorVisible && sec.getBoundingClientRect().top < 0) {
            sec.scrollIntoView({ behavior: "smooth", block: "start" });
          }
        } else {
          applyShowMore();
        }
        if (window.NGIS && typeof window.NGIS.hydrate === "function") window.NGIS.hydrate(sec);
      });
      bar.appendChild(moreBtn);
      (isList ? table.parentElement.parentElement : grid).insertAdjacentElement("afterend", bar);
    });

    if (window.NGIS && typeof window.NGIS.hydrate === "function") window.NGIS.hydrate(root);
  }

  /* ── Pagination Footer (large collections) ───────────────────────────── */
  function renderPaginationHtml(pg) {
    function pageBtn(label, target, extraCls, disabled, ariaLabel) {
      return '<button type="button" class="nb-page-btn ' + extraCls + '" data-goto-page="' + target + '"' +
        (disabled ? " disabled" : "") + ' aria-label="' + esc(ariaLabel) + '">' + label + "</button>";
    }
    var start = Math.max(1, pg.page - 2);
    var end = Math.min(pg.pages_total, start + 4);
    start = Math.max(1, end - 4);
    var numbers = "";
    if (start > 1) {
      numbers += pageBtn("1", 1, "", false, "Go to page 1");
      if (start > 2) numbers += '<span class="nb-page-ellipsis">&hellip;</span>';
    }
    for (var p = start; p <= end; p++) {
      numbers += pageBtn(String(p), p, p === pg.page ? " current" : "", false, "Go to page " + p);
    }
    if (end < pg.pages_total) {
      if (end < pg.pages_total - 1) numbers += '<span class="nb-page-ellipsis">&hellip;</span>';
      numbers += pageBtn(String(pg.pages_total), pg.pages_total, "", false, "Go to page " + pg.pages_total);
    }

    var from = pg.total === 0 ? 0 : (pg.page - 1) * pg.per_page + 1;
    var to = Math.min(pg.page * pg.per_page, pg.total);
    var perOpts = [6, 12, 24, 36, 48].map(function (n) {
      return '<option value="' + n + '"' + (n === pg.per_page ? " selected" : "") + ">" + n + " / page</option>";
    }).join("");

    return (
      '<nav class="nb-pagination" role="navigation" aria-label="Documents pagination">' +
        '<span class="nb-page-info">Showing ' + from + "&ndash;" + to + " of " + pg.total + (pg.total === 1 ? " document" : " documents") + ' · Page ' + pg.page + " of " + pg.pages_total + "</span>" +
        '<div class="nb-page-controls">' +
          '<select class="nb-select nb-perpage-select" aria-label="Items per page">' + perOpts + "</select>" +
          pageBtn(iconHtml("back") + '<span>Previous</span>', pg.page - 1, " nav-text", pg.page <= 1, "Previous page") +
          numbers +
          pageBtn('<span>Next</span>' + iconHtml("back"), pg.page + 1, " nav-text flip", pg.page >= pg.pages_total, "Next page") +
        "</div>" +
      "</nav>"
    );
  }

  function bindPagination() {
    var root = document.getElementById("nbBrowseContent");
    if (!root) return;
    var nav = root.querySelector(".nb-pagination");
    if (!nav) return;

    nav.querySelectorAll("[data-goto-page]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var target = Number(btn.getAttribute("data-goto-page"));
        if (!target || target === state.page) return;
        goToPage(target);
      });
    });
    var perSel = nav.querySelector(".nb-perpage-select");
    if (perSel) {
      perSel.addEventListener("change", async function () {
        state.perPage = Number(perSel.value) || 12;
        goToPage(1);
        try { await api("/api/notebook/preferences", { method: "PATCH", body: JSON.stringify({ per_page: state.perPage }) }); } catch (_) {}
      });
    }
  }

  function goToPage(page) {
    state.page = Math.max(1, page);
    var main = document.querySelector(".nb-main");
    if (main) {
      var top = main.getBoundingClientRect().top;
      if (top < -40) main.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    refreshDrive({ skeleton: false });
  }

  function renderNotebookCard(nb) {
    return (
      '<article class="nb-notebook-card ngis-interactive-card" data-folder-id="' + esc(nb.id) + '" data-kind="' + esc(nb.kind) + '" tabindex="0" role="button" aria-label="Open notebook ' + esc(nb.name) + '">' +
        '<div class="nb-nb-top">' +
          icon3dHtml(nb.icon_key || "books", 28, nb.name) +
          '<button type="button" class="nb-kebab-btn" data-ctx-folder="' + esc(nb.id) + '" aria-label="Notebook options">' + iconHtml("more") + "</button>" +
        "</div>" +
        '<h3 class="nb-nb-title">' + esc(nb.name) + "</h3>" +
        '<div class="nb-nb-dept">' + esc(nb.department || "Personal Workspace") + "</div>" +
        '<div class="nb-nb-foot">' +
          '<span>' + Number(nb.doc_count || 0) + (Number(nb.doc_count || 0) === 1 ? " item" : " items") + "</span>" +
          '<span>' + fmtDate(nb.updated_at) + "</span>" +
        "</div>" +
      "</article>"
    );
  }

  function renderFolderCard(f) {
    var starMark = f.is_starred ? '<span style="color:#D97706;" aria-label="Starred">' + iconHtml("star") + "</span>" : "";
    return (
      '<div class="nb-folder-card ngis-interactive-card' + (state.selectedId === f.id ? " selected" : "") + '" data-folder-id="' + esc(f.id) + '" tabindex="0" role="button">' +
        '<div class="nb-folder-left">' +
          '<span style="color:#176B45;flex-shrink:0;">' + iconHtml("folder") + "</span>" +
          '<div style="min-width:0;">' +
            '<div class="nb-folder-name">' + esc(f.name) + "</div>" +
            '<div class="nb-folder-sub">' + Number(f.doc_count || 0) + " items · " + fmtDate(f.updated_at) + "</div>" +
          "</div>" +
        "</div>" +
        '<div style="display:flex;align-items:center;gap:2px;">' +
          starMark +
          '<button type="button" class="nb-kebab-btn" data-ctx-folder="' + esc(f.id) + '" aria-label="Folder options">' + iconHtml("more") + "</button>" +
        "</div>" +
      "</div>"
    );
  }

  function renderFileCard(it) {
    var thumbInner = "";
    if (it.item_type === "document") {
      var excerpt = it.excerpt ? esc(it.excerpt) : "Blank academic document — click to write.";
      thumbInner = '<div class="nb-doc-snippet">' + excerpt + "</div>";
    } else {
      thumbInner =
        '<div class="nb-file-badge-stage">' +
          iconHtml(fileIconKey(it)) +
          '<span class="nb-file-ext-pill">' + esc((it.file_ext || "FILE").toUpperCase()) + "</span>" +
        "</div>";
    }
    var starMark = it.is_starred ? '<span style="color:#D97706;margin-right:3px;" title="Starred">★</span>' : "";
    return (
      '<article class="nb-file-card ngis-file-card ngis-interactive-card' + (state.selectedId === it.id ? " selected" : "") + '" data-item-id="' + esc(it.id) + '" tabindex="0" role="button" aria-label="Open ' + esc(it.title) + '">' +
        '<div class="nb-file-thumb">' + thumbInner + "</div>" +
        '<div class="nb-file-body">' +
          '<div class="nb-file-meta-col">' +
            '<div class="nb-item-title">' + starMark + esc(it.title) + "</div>" +
            '<div class="nb-item-sub">' + esc(fileTypeLabel(it)) + " · " + fmtDate(it.updated_at) + "</div>" +
          "</div>" +
          '<button type="button" class="nb-kebab-btn" data-ctx-item="' + esc(it.id) + '" aria-label="File options">' + iconHtml("more") + "</button>" +
        "</div>" +
      "</article>"
    );
  }

  function renderItemsList(items) {
    var rows = items.map(function (it) {
      var starMark = it.is_starred ? '<span style="color:#D97706;">★</span>' : "";
      return (
        '<tr class="nb-list-row' + (state.selectedId === it.id ? " selected" : "") + '" data-item-id="' + esc(it.id) + '" tabindex="0">' +
          '<td><div class="nb-list-name-cell"><span style="color:#176B45;">' + iconHtml(fileIconKey(it)) + '</span><span>' + starMark + esc(it.title) + "</span></div></td>" +
          "<td>" + esc(fileTypeLabel(it)) + "</td>" +
          "<td>" + fmtDate(it.updated_at) + "</td>" +
          "<td>" + fmtSize(it.size_bytes) + "</td>" +
          "<td>" + esc(it.folder_name || "My Drive") + "</td>" +
          '<td style="text-align:right;"><button type="button" class="nb-kebab-btn" data-ctx-item="' + esc(it.id) + '" aria-label="Actions">' + iconHtml("more") + "</button></td>" +
        "</tr>"
      );
    }).join("");
    return (
      '<div class="nb-list-table-wrap"><table class="nb-list-table">' +
        "<thead><tr><th>Name</th><th>Type</th><th>Last Modified</th><th>Size</th><th>Location</th><th></th></tr></thead>" +
        "<tbody>" + rows + "</tbody>" +
      "</table></div>"
    );
  }

  function findFolderById(id) {
    var list = ((state.browse && state.browse.folders) || []).concat((state.bootstrap && state.bootstrap.notebooks) || []);
    return list.find(function (f) { return f.id === id; }) || null;
  }

  function findItemById(id) {
    return ((state.browse && state.browse.items) || []).find(function (it) { return it.id === id; }) || null;
  }

  function bindWorkspaceItems() {
    var root = document.getElementById("nbBrowseContent");
    if (!root) return;

    var eNew = root.querySelector("#nbEmptyNewDocBtn");
    if (eNew) eNew.addEventListener("click", createNewDocument);
    var eUp = root.querySelector("#nbEmptyUploadBtn");
    if (eUp) eUp.addEventListener("click", function () { document.getElementById("nbUploadFileInput").click(); });

    root.querySelectorAll("[data-folder-id]").forEach(function (el) {
      el.addEventListener("click", function (e) {
        if (e.target.closest("[data-ctx-folder]")) return;
        var fid = el.getAttribute("data-folder-id");
        if (state.view === "trash") {
          openContextMenuForFolder(fid, e.clientX, e.clientY, el);
          return;
        }
        state.folderId = fid;
        if (state.view === "home") state.view = "drive";
        syncRailHighlight();
        resetPagination();
        refreshDrive();
      });
      el.addEventListener("contextmenu", function (e) {
        e.preventDefault();
        openContextMenuForFolder(el.getAttribute("data-folder-id"), e.clientX, e.clientY, el);
      });
    });

    root.querySelectorAll("[data-item-id]").forEach(function (el) {
      var lpTimer = null;
      el.addEventListener("click", function (e) {
        if (e.target.closest("[data-ctx-item]")) return;
        var iid = el.getAttribute("data-item-id");
        state.selectedId = iid;
        openItemAction(iid);
      });
      el.addEventListener("contextmenu", function (e) {
        e.preventDefault();
        openContextMenuForItem(el.getAttribute("data-item-id"), e.clientX, e.clientY, el);
      });
      el.addEventListener("touchstart", function (e) {
        var t = e.touches && e.touches[0];
        if (!t) return;
        lpTimer = setTimeout(function () {
          openContextMenuForItem(el.getAttribute("data-item-id"), t.clientX, t.clientY, el);
        }, 520);
      }, { passive: true });
      el.addEventListener("touchend", function () { clearTimeout(lpTimer); }, { passive: true });
      el.addEventListener("touchmove", function () { clearTimeout(lpTimer); }, { passive: true });
    });

    root.querySelectorAll("[data-ctx-folder]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        var r = btn.getBoundingClientRect();
        openContextMenuForFolder(btn.getAttribute("data-ctx-folder"), r.right, r.bottom + 4, btn);
      });
    });

    root.querySelectorAll("[data-ctx-item]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        var r = btn.getBoundingClientRect();
        openContextMenuForItem(btn.getAttribute("data-ctx-item"), r.right, r.bottom + 4, btn);
      });
    });
  }

  /* ── Context Menu ────────────────────────────────────────────────────── */
  function closeContextMenu() {
    var m = document.getElementById("nbCtxMenu");
    if (m) m.hidden = true;
  }

  function showContextMenu(x, y, entries) {
    var m = document.getElementById("nbCtxMenu");
    if (!m) return;
    m.innerHTML = entries.map(function (ent) {
      if (ent === "---") return '<div class="nb-menu-divider"></div>';
      return '<button type="button" class="nb-menu-item' + (ent.danger ? " danger" : "") + '" data-cm-idx="' + ent.idx + '">' +
        (ent.icon ? iconHtml(ent.icon) : "") + "<span>" + esc(ent.label) + "</span></button>";
    }).join("");
    if (window.NGIS && typeof window.NGIS.hydrate === "function") window.NGIS.hydrate(m);
    m.hidden = false;
    var vw = window.innerWidth;
    var vh = window.innerHeight;
    var mw = m.offsetWidth || 215;
    var mh = m.offsetHeight || 220;
    m.style.left = Math.max(8, Math.min(x, vw - mw - 12)) + "px";
    m.style.top = Math.max(8, Math.min(y, vh - mh - 12)) + "px";

    m.querySelectorAll("[data-cm-idx]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var idx = Number(btn.getAttribute("data-cm-idx"));
        var target = entries.find(function (e) { return e && e.idx === idx; });
        closeContextMenu();
        if (target && target.run) target.run();
      });
    });
  }

  function openContextMenuForItem(itemId, x, y) {
    var item = findItemById(itemId);
    if (!item) return;
    var entries = [];
    var idx = 1;
    if (state.view === "trash") {
      entries.push({ idx: idx++, label: "Restore", icon: "restore", run: function () { restoreItem(item); } });
      entries.push("---");
      entries.push({ idx: idx++, label: "Delete Permanently", icon: "delete", danger: true, run: function () { permanentDeleteItem(item); } });
    } else {
      entries.push({ idx: idx++, label: item.item_type === "document" ? "Open in Editor" : "Preview File", icon: "view", run: function () { openItemAction(item.id); } });
      entries.push({ idx: idx++, label: "Rename", icon: "edit", run: function () { renameItemModal(item); } });
      entries.push({ idx: idx++, label: "Move to Folder", icon: "folder", run: function () { moveDialog("item", item); } });
      entries.push({ idx: idx++, label: "Duplicate", icon: "copy", run: function () { duplicateItem(item.id); } });
      if (item.item_type === "document") {
        entries.push({ idx: idx++, label: "Export PDF", icon: "download", run: function () { exportDocument(item.id, item.title, "pdf"); } });
      } else {
        entries.push({ idx: idx++, label: "Download", icon: "download", run: function () { window.NGISNotebookPreview.download(item.id, item.title); } });
      }
      entries.push({ idx: idx++, label: item.is_starred ? "Remove Star" : "Add to Starred", icon: "star", run: function () { toggleStarItem(item); } });
      entries.push("---");
      entries.push({ idx: idx++, label: "Move to Trash", icon: "delete", danger: true, run: function () { trashItem(item); } });
    }
    showContextMenu(x, y, entries);
  }

  function openContextMenuForFolder(folderId, x, y) {
    var f = findFolderById(folderId);
    if (!f) return;
    var entries = [];
    var idx = 1;
    if (state.view === "trash") {
      entries.push({ idx: idx++, label: "Restore Folder", icon: "restore", run: function () { restoreFolder(f); } });
      entries.push("---");
      entries.push({ idx: idx++, label: "Delete Permanently", icon: "delete", danger: true, run: function () { permanentDeleteFolder(f); } });
    } else {
      entries.push({ idx: idx++, label: "Open", icon: "folder", run: function () { state.folderId = f.id; if (state.view === "home") state.view = "drive"; syncRailHighlight(); resetPagination(); refreshDrive(); } });
      entries.push({ idx: idx++, label: "Rename", icon: "edit", run: function () { renameFolderModal(f); } });
      entries.push({ idx: idx++, label: "Move to Folder", icon: "folder", run: function () { moveDialog("folder", f); } });
      entries.push({ idx: idx++, label: f.is_starred ? "Remove Star" : "Add to Starred", icon: "star", run: function () { toggleStarFolder(f); } });
      entries.push("---");
      entries.push({ idx: idx++, label: "Move to Trash", icon: "delete", danger: true, run: function () { trashFolder(f); } });
    }
    showContextMenu(x, y, entries);
  }

  /* ── File & Folder Actions ───────────────────────────────────────────── */
  async function openItemAction(itemId) {
    var item = findItemById(itemId);
    if (!item) {
      // Direct fetch (e.g. deep link)
      try {
        var res = await api("/api/notebook/items/" + encodeURIComponent(itemId));
        item = res.data;
      } catch (err) {
        toast(err.message || "Could not open item.", "error");
        return;
      }
    }
    if (item.is_trashed) {
      toast("Restore this item from Trash before opening.", "info");
      return;
    }
    if (item.item_type === "document") {
      if (window.NGISNotebookEditor && typeof window.NGISNotebookEditor.open === "function") {
        window.NGISNotebookEditor.open(item.id);
      }
    } else if (window.NGISNotebookPreview) {
      window.NGISNotebookPreview.open(item);
    }
  }

  async function createNewDocument() {
    closeNewMenu();
    try {
      var res = await api("/api/notebook/items", {
        method: "POST",
        body: JSON.stringify({
          title: "Untitled Document",
          folder_id: state.folderId
        })
      });
      if (res && res.data && res.data.id) {
        await refreshDrive();
        if (window.NGISNotebookEditor) window.NGISNotebookEditor.open(res.data.id);
      }
    } catch (err) {
      toast(err.message || "Failed to create document.", "error");
    }
  }

  function createNewFolderModal(defaultKind) {
    closeNewMenu();
    var isNotebook = defaultKind === "notebook";
    var subjects = (state.bootstrap && state.bootstrap.student && state.bootstrap.student.subjects) || [];

    openModal({
      title: isNotebook ? "New Academic Notebook" : "New Folder",
      confirmLabel: isNotebook ? "Create Notebook" : "Create Folder",
      renderBody: function (body) {
        var subjOpts = '<option value="">Personal Notebook (Not subject-linked)</option>' +
          subjects.map(function (s) {
            return '<option value="' + esc(s.subject_key) + '" data-dept="' + esc(s.department) + '" data-icon="' + esc(s.icon_key) + '">' + esc(s.name) + " (" + esc(s.department) + ")</option>";
          }).join("");

        body.innerHTML =
          '<div><label class="nb-field-label" for="nbCreateName">' + (isNotebook ? "Notebook Title" : "Folder Name") + '</label>' +
          '<input type="text" id="nbCreateName" class="nb-input" placeholder="' + (isNotebook ? "e.g., Calculus Problem Sets" : "e.g., Week 4 Lecture Notes") + '"></div>' +
          (isNotebook
            ? '<div><label class="nb-field-label" for="nbCreateSubj">Subject Association (Optional)</label>' +
              '<select id="nbCreateSubj" class="nb-input">' + subjOpts + "</select></div>"
            : "");
      },
      onConfirm: async function (body) {
        var name = (body.querySelector("#nbCreateName").value || "").trim();
        if (!name) {
          toast("Please enter a name.", "error");
          return false;
        }
        var payload = {
          name: name,
          parent_id: isNotebook ? null : state.folderId,
          kind: isNotebook ? "personal_notebook" : "folder"
        };
        if (isNotebook) {
          var sel = body.querySelector("#nbCreateSubj");
          var opt = sel && sel.options[sel.selectedIndex];
          if (sel && sel.value) {
            payload.kind = "subject_notebook";
            payload.subject_key = sel.value;
            payload.department = (opt && opt.getAttribute("data-dept")) || "";
            payload.icon_key = (opt && opt.getAttribute("data-icon")) || "books";
          } else {
            payload.subject_key = "personal";
            payload.department = "Personal Workspace";
            payload.icon_key = "notepad";
          }
        }
        try {
          await api("/api/notebook/folders", { method: "POST", body: JSON.stringify(payload) });
          await refreshDrive();
          toast((isNotebook ? "Notebook" : "Folder") + " created.");
        } catch (err) {
          toast(err.message, "error");
          return false;
        }
      }
    });
  }

  function renameItemModal(item) {
    openModal({
      title: "Rename File",
      confirmLabel: "Save Name",
      renderBody: function (body) {
        body.innerHTML = '<div><label class="nb-field-label" for="nbRenameInput">New Name</label><input type="text" id="nbRenameInput" class="nb-input"></div>';
        var inp = body.querySelector("#nbRenameInput");
        inp.value = item.title || "";
        setTimeout(function () { inp.select(); }, 30);
      },
      onConfirm: async function (body) {
        var val = (body.querySelector("#nbRenameInput").value || "").trim();
        if (!val) { toast("Name cannot be empty.", "error"); return false; }
        try {
          await api("/api/notebook/items/" + encodeURIComponent(item.id), {
            method: "PATCH",
            body: JSON.stringify({ title: val })
          });
          await refreshDrive();
          toast("Renamed successfully.");
        } catch (err) { toast(err.message, "error"); return false; }
      }
    });
  }

  function renameFolderModal(folder) {
    openModal({
      title: "Rename Folder",
      confirmLabel: "Save Name",
      renderBody: function (body) {
        body.innerHTML = '<div><label class="nb-field-label" for="nbRenameInput">New Folder Name</label><input type="text" id="nbRenameInput" class="nb-input"></div>';
        var inp = body.querySelector("#nbRenameInput");
        inp.value = folder.name || "";
        setTimeout(function () { inp.select(); }, 30);
      },
      onConfirm: async function (body) {
        var val = (body.querySelector("#nbRenameInput").value || "").trim();
        if (!val) { toast("Folder name cannot be empty.", "error"); return false; }
        try {
          await api("/api/notebook/folders/" + encodeURIComponent(folder.id), {
            method: "PATCH",
            body: JSON.stringify({ name: val })
          });
          await refreshDrive();
          toast("Folder renamed.");
        } catch (err) { toast(err.message, "error"); return false; }
      }
    });
  }

  function moveDialog(entityType, entity, onMoved) {
    var tree = (state.browse && state.browse.folder_tree) || [];
    var selectedTarget = entityType === "item" ? (entity.folder_id || "") : (entity.parent_id || "");

    // Exclude moving a folder into itself or descendants client-side too (backend enforces strictly as well)
    var blocked = {};
    if (entityType === "folder") {
      blocked[entity.id] = true;
      var added = true;
      while (added) {
        added = false;
        tree.forEach(function (n) {
          if (n.parent_id && blocked[n.parent_id] && !blocked[n.id]) {
            blocked[n.id] = true;
            added = true;
          }
        });
      }
    }

    openModal({
      title: "Move \"" + (entity.title || entity.name) + "\"",
      confirmLabel: "Move Here",
      renderBody: function (body) {
        var rows = '<button type="button" class="nb-tree-option' + (!selectedTarget ? " selected" : "") + '" data-target-id="">' +
          iconHtml("home") + "<span>My Drive (Root)</span></button>";
        tree.forEach(function (n) {
          if (blocked[n.id]) return;
          rows += '<button type="button" class="nb-tree-option' + (selectedTarget === n.id ? " selected" : "") + '" data-target-id="' + esc(n.id) + '">' +
            iconHtml(n.kind === "folder" ? "folder" : "book") + "<span>" + esc(n.name) + "</span></button>";
        });
        body.innerHTML = '<div style="display:flex;flex-direction:column;gap:6px;max-height:320px;overflow-y:auto;">' + rows + "</div>";
        body.querySelectorAll("[data-target-id]").forEach(function (btn) {
          btn.addEventListener("click", function () {
            selectedTarget = btn.getAttribute("data-target-id");
            body.querySelectorAll("[data-target-id]").forEach(function (b) { b.classList.remove("selected"); });
            btn.classList.add("selected");
          });
        });
      },
      onConfirm: async function () {
        try {
          if (entityType === "item") {
            await api("/api/notebook/items/" + encodeURIComponent(entity.id), {
              method: "PATCH",
              body: JSON.stringify({ folder_id: selectedTarget || null })
            });
          } else {
            await api("/api/notebook/folders/" + encodeURIComponent(entity.id), {
              method: "PATCH",
              body: JSON.stringify({ parent_id: selectedTarget || null })
            });
          }
          await refreshDrive();
          if (typeof onMoved === "function") onMoved(selectedTarget || null);
          toast("Moved successfully.");
        } catch (err) { toast(err.message, "error"); return false; }
      }
    });
  }

  async function duplicateItem(itemId) {
    try {
      await api("/api/notebook/items/" + encodeURIComponent(itemId) + "/duplicate", { method: "POST" });
      await refreshDrive();
      toast("Duplicate created.");
    } catch (err) { toast(err.message, "error"); }
  }

  async function toggleStarItem(item) {
    try {
      await api("/api/notebook/items/" + encodeURIComponent(item.id), {
        method: "PATCH",
        body: JSON.stringify({ is_starred: !item.is_starred })
      });
      await refreshDrive();
    } catch (err) { toast(err.message, "error"); }
  }

  async function toggleStarFolder(folder) {
    try {
      await api("/api/notebook/folders/" + encodeURIComponent(folder.id), {
        method: "PATCH",
        body: JSON.stringify({ is_starred: !folder.is_starred })
      });
      await refreshDrive();
    } catch (err) { toast(err.message, "error"); }
  }

  async function trashItem(item) {
    try {
      await api("/api/notebook/items/" + encodeURIComponent(item.id), { method: "DELETE" });
      await refreshDrive();
      toast("Moved \"" + item.title + "\" to Trash.");
    } catch (err) { toast(err.message, "error"); }
  }

  async function trashFolder(folder) {
    try {
      await api("/api/notebook/folders/" + encodeURIComponent(folder.id), { method: "DELETE" });
      if (state.folderId === folder.id) state.folderId = null;
      await refreshDrive();
      toast("Moved folder \"" + folder.name + "\" to Trash.");
    } catch (err) { toast(err.message, "error"); }
  }

  async function restoreItem(item) {
    try {
      await api("/api/notebook/items/" + encodeURIComponent(item.id) + "/restore", { method: "POST" });
      await refreshDrive();
      toast("Restored \"" + item.title + "\".");
    } catch (err) { toast(err.message, "error"); }
  }

  async function restoreFolder(folder) {
    try {
      await api("/api/notebook/folders/" + encodeURIComponent(folder.id) + "/restore", { method: "POST" });
      await refreshDrive();
      toast("Restored folder \"" + folder.name + "\".");
    } catch (err) { toast(err.message, "error"); }
  }

  function permanentDeleteItem(item) {
    openModal({
      title: 'Permanently delete "' + item.title + '"?',
      confirmLabel: "Delete Permanently",
      isDestructive: true,
      renderBody: function (body) {
        body.innerHTML = "<p style='margin:0;'>This action cannot be undone. The document and all revision history or stored file data will be permanently erased from your Student Notebook.</p>";
      },
      onConfirm: async function () {
        try {
          await api("/api/notebook/items/" + encodeURIComponent(item.id) + "?permanent=1", { method: "DELETE" });
          await refreshDrive();
          toast("Permanently deleted.");
        } catch (err) { toast(err.message, "error"); return false; }
      }
    });
  }

  function permanentDeleteFolder(folder) {
    openModal({
      title: 'Permanently delete folder "' + folder.name + '"?',
      confirmLabel: "Delete Permanently",
      isDestructive: true,
      renderBody: function (body) {
        body.innerHTML = "<p style='margin:0;'>This folder and every file or subfolder inside it will be permanently deleted and cannot be recovered.</p>";
      },
      onConfirm: async function () {
        try {
          await api("/api/notebook/folders/" + encodeURIComponent(folder.id) + "?permanent=1", { method: "DELETE" });
          await refreshDrive();
          toast("Folder permanently deleted.");
        } catch (err) { toast(err.message, "error"); return false; }
      }
    });
  }

  function emptyTrashModal() {
    openModal({
      title: "Empty Trash permanently?",
      confirmLabel: "Empty Trash",
      isDestructive: true,
      renderBody: function (body) {
        body.innerHTML = "<p style='margin:0;'>Every document, uploaded file, and folder currently in Trash will be permanently deleted and your storage space will be reclaimed. This cannot be undone.</p>";
      },
      onConfirm: async function () {
        try {
          await api("/api/notebook/trash/empty", { method: "POST" });
          await refreshDrive();
          toast("Trash emptied.");
        } catch (err) { toast(err.message, "error"); return false; }
      }
    });
  }

  async function exportDocument(itemId, title, format) {
    try {
      var res = await fetch("/api/notebook/items/" + encodeURIComponent(itemId) + "/export?format=" + encodeURIComponent(format), {
        headers: authHeaders()
      });
      if (!res.ok) throw new Error("Export failed (" + res.status + ")");
      var blob = await res.blob();
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = (title || "document") + "." + format;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 3000);
    } catch (err) {
      toast(err.message || "Export failed.", "error");
    }
  }

  /* ── Upload Manager with Progress, Cancellation & Retry ──────────────── */
  function renderUploadBar() {
    var bar = document.getElementById("nbUploadBar");
    if (!bar) return;
    if (!state.uploads.length) {
      bar.hidden = true;
      bar.innerHTML = "";
      return;
    }
    bar.hidden = false;
    bar.innerHTML = state.uploads.map(function (u) {
      var act = "";
      if (u.status === "uploading") {
        act = '<button type="button" class="nb-save-retry-btn" data-up-cancel="' + esc(u.id) + '">Cancel</button>';
      } else if (u.status === "error") {
        act = '<button type="button" class="nb-save-retry-btn" data-up-retry="' + esc(u.id) + '">Retry</button>';
      } else if (u.status === "cancelled") {
        act = '<span style="color:#64746A;">Cancelled</span>';
      } else {
        act = '<span style="color:#176B45;">Uploaded</span>';
      }
      return (
        '<div class="nb-upload-row">' +
          '<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:55%;">' + esc(u.name) + "</span>" +
          '<span style="display:inline-flex;align-items:center;gap:8px;">' +
            '<span>' + (u.status === "uploading" ? u.progress + "%" : esc(u.message || "")) + "</span>" +
            act +
          "</span>" +
        "</div>"
      );
    }).join("");

    bar.querySelectorAll("[data-up-cancel]").forEach(function (b) {
      b.addEventListener("click", function () {
        var u = state.uploads.find(function (x) { return x.id === b.getAttribute("data-up-cancel"); });
        if (u && u.xhr) u.xhr.abort();
      });
    });
    bar.querySelectorAll("[data-up-retry]").forEach(function (b) {
      b.addEventListener("click", function () {
        var u = state.uploads.find(function (x) { return x.id === b.getAttribute("data-up-retry"); });
        if (u && u.retryFn) u.retryFn();
      });
    });
  }

  function uploadSingleFile(file, targetFolderId, relPath) {
    var task = {
      id: "up-" + Math.random().toString(36).slice(2, 9),
      name: relPath || file.name,
      progress: 0,
      status: "uploading",
      message: "",
      xhr: null,
      retryFn: null
    };
    state.uploads.unshift(task);
    if (state.uploads.length > 6) state.uploads.length = 6;
    renderUploadBar();

    function run() {
      return new Promise(function (resolve) {
        task.status = "uploading";
        task.progress = 0;
        task.message = "";
        renderUploadBar();

        var fd = new FormData();
        fd.append("file", file);
        if (targetFolderId) fd.append("folder_id", targetFolderId);
        if (relPath) fd.append("relative_path", relPath);

        var xhr = new XMLHttpRequest();
        task.xhr = xhr;
        xhr.open("POST", "/api/notebook/upload", true);
        var tok = window.NGISAuth && window.NGISAuth.getToken ? window.NGISAuth.getToken() : "";
        if (tok) xhr.setRequestHeader("Authorization", "Bearer " + tok);

        xhr.upload.onprogress = function (e) {
          if (e.lengthComputable) {
            task.progress = Math.round((e.loaded / e.total) * 100);
            renderUploadBar();
          }
        };
        xhr.onload = function () {
          try {
            var json = JSON.parse(xhr.responseText || "{}");
            if (xhr.status >= 200 && xhr.status < 300 && json.success) {
              task.status = "done";
              task.progress = 100;
              renderUploadBar();
              resolve(json.data);
              return;
            }
            task.status = "error";
            task.message = (json.error && json.error.message) || ("Upload error (" + xhr.status + ")");
          } catch (err) {
            task.status = "error";
            task.message = "Upload failed";
          }
          renderUploadBar();
          resolve(null);
        };
        xhr.onerror = function () {
          task.status = "error";
          task.message = "Network error";
          renderUploadBar();
          resolve(null);
        };
        xhr.onabort = function () {
          task.status = "cancelled";
          renderUploadBar();
          resolve(null);
        };
        xhr.send(fd);
      });
    }

    task.retryFn = run;
    return run();
  }

  async function handleFileSelection(fileList, preservePaths) {
    var files = Array.prototype.slice.call(fileList || []);
    if (!files.length) return;
    var okCount = 0;
    for (var i = 0; i < files.length; i++) {
      var f = files[i];
      var rel = preservePaths && f.webkitRelativePath ? f.webkitRelativePath : "";
      var uploaded = await uploadSingleFile(f, state.folderId, rel);
      if (uploaded) okCount++;
    }
    if (okCount > 0) {
      await refreshDrive();
      toast(okCount === 1 ? "File uploaded." : okCount + " files uploaded.");
    }
    setTimeout(function () {
      state.uploads = state.uploads.filter(function (u) { return u.status !== "done" && u.status !== "cancelled"; });
      renderUploadBar();
    }, 3500);
  }

  /* ── Navigation & Events ─────────────────────────────────────────────── */
  function closeNewMenu() {
    var m = document.getElementById("nbNewMenu");
    var b = document.getElementById("nbNewBtn");
    if (m) m.classList.remove("open");
    if (b) b.setAttribute("aria-expanded", "false");
  }

  function closeMobileDrawer() {
    var rail = document.getElementById("nbWorkspaceRail");
    var bd = document.getElementById("nbDrawerBackdrop");
    var btn = document.getElementById("nbMobileWsToggle");
    if (rail) rail.classList.remove("mobile-open");
    if (bd) bd.classList.remove("open");
    if (btn) btn.setAttribute("aria-expanded", "false");
  }

  function syncRailHighlight() {
    document.querySelectorAll("[data-nb-view]").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-nb-view") === state.view);
    });
  }

  async function setViewMode(mode) {
    if (mode !== "grid" && mode !== "list") return;
    state.viewMode = mode;
    state._prefsLoaded = true;
    updateChromeFromBootstrap();
    renderBrowseView();
    try {
      await api("/api/notebook/preferences", {
        method: "PATCH",
        body: JSON.stringify({ view_mode: mode })
      });
    } catch (e) {}
  }

  function bindEvents() {
    var newBtn = document.getElementById("nbNewBtn");
    var newMenu = document.getElementById("nbNewMenu");
    if (newBtn && newMenu) {
      newBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        var open = !newMenu.classList.contains("open");
        newMenu.classList.toggle("open", open);
        newBtn.setAttribute("aria-expanded", open ? "true" : "false");
      });
    }

    var mNewBtn = document.getElementById("nbMobileNewDocBtn");
    if (mNewBtn) mNewBtn.addEventListener("click", createNewDocument);

    document.querySelectorAll("[data-create]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var act = btn.getAttribute("data-create");
        closeMobileDrawer();
        if (act === "document") createNewDocument();
        else if (act === "folder") createNewFolderModal("folder");
        else if (act === "notebook") createNewFolderModal("notebook");
        else if (act === "upload-file") { closeNewMenu(); document.getElementById("nbUploadFileInput").click(); }
        else if (act === "upload-folder") { closeNewMenu(); document.getElementById("nbUploadFolderInput").click(); }
      });
    });

    document.getElementById("nbUploadFileInput").addEventListener("change", function (e) {
      handleFileSelection(e.target.files, false);
      e.target.value = "";
    });
    document.getElementById("nbUploadFolderInput").addEventListener("change", function (e) {
      handleFileSelection(e.target.files, true);
      e.target.value = "";
    });

    document.querySelectorAll("[data-nb-view]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.view = btn.getAttribute("data-nb-view");
        state.folderId = null;
        syncRailHighlight();
        closeMobileDrawer();
        resetPagination();
        refreshDrive({ skeleton: true });
      });
    });

    document.getElementById("nbMobileWsToggle").addEventListener("click", function () {
      var rail = document.getElementById("nbWorkspaceRail");
      var bd = document.getElementById("nbDrawerBackdrop");
      var open = !rail.classList.contains("mobile-open");
      rail.classList.toggle("mobile-open", open);
      bd.classList.toggle("open", open);
      this.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.getElementById("nbDrawerBackdrop").addEventListener("click", closeMobileDrawer);

    var searchTimer = null;
    var sInp = document.getElementById("nbSearchInput");
    var sClr = document.getElementById("nbSearchClear");
    sInp.addEventListener("input", function () {
      state.q = sInp.value.trim();
      sClr.classList.toggle("hidden", !state.q);
      clearTimeout(searchTimer);
      searchTimer = setTimeout(function () {
        resetPagination();
        refreshDrive();
      }, 240);
    });
    sClr.addEventListener("click", function () {
      sInp.value = "";
      state.q = "";
      sClr.classList.add("hidden");
      resetPagination();
      refreshDrive();
    });

    document.getElementById("nbFilterType").addEventListener("change", function (e) { state.filterType = e.target.value; resetPagination(); refreshDrive(); });
    document.getElementById("nbFilterSubject").addEventListener("change", function (e) { state.filterSubject = e.target.value; resetPagination(); refreshDrive(); });
    document.getElementById("nbFilterDate").addEventListener("change", function (e) { state.filterDate = e.target.value; resetPagination(); refreshDrive(); });
    document.getElementById("nbSortBy").addEventListener("change", async function (e) {
      var parts = e.target.value.split(":");
      state.sortBy = parts[0] || "updated_at";
      state.sortDir = parts[1] || "desc";
      resetPagination();
      refreshDrive();
      try { await api("/api/notebook/preferences", { method: "PATCH", body: JSON.stringify({ sort_by: state.sortBy, sort_dir: state.sortDir }) }); } catch (_) {}
    });

    document.getElementById("nbViewGridBtn").addEventListener("click", function () { setViewMode("grid"); });
    document.getElementById("nbViewListBtn").addEventListener("click", function () { setViewMode("list"); });
    document.getElementById("nbEmptyTrashBtn").addEventListener("click", emptyTrashModal);

    document.getElementById("nbBreadcrumbs").addEventListener("click", function (e) {
      var rootBtn = e.target.closest("[data-crumb-root]");
      var cidBtn = e.target.closest("[data-crumb-id]");
      if (rootBtn) {
        state.folderId = null;
        resetPagination();
        refreshDrive();
      } else if (cidBtn) {
        state.folderId = cidBtn.getAttribute("data-crumb-id");
        resetPagination();
        refreshDrive();
      }
    });

    document.addEventListener("click", function (e) {
      if (!e.target.closest(".nb-new-wrap")) closeNewMenu();
      if (!e.target.closest("#nbCtxMenu") && !e.target.closest("[data-ctx-item]") && !e.target.closest("[data-ctx-folder]")) {
        closeContextMenu();
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { closeNewMenu(); closeContextMenu(); closeMobileDrawer(); }
    });
  }

  async function init() {
    bindEvents();
    var params = new URLSearchParams(window.location.search || "");
    var dept = (params.get("dept") || "").trim().toLowerCase();
    var folderParam = (params.get("folder") || "").trim();
    var itemParam = (params.get("item") || "").trim();

    await loadBootstrap();
    if (dept && state.bootstrap && state.bootstrap.notebooks) {
      var matchNb = state.bootstrap.notebooks.find(function (nb) {
        return (nb.subject_key || "").toLowerCase().indexOf(dept) !== -1 ||
          (nb.department || "").toLowerCase().indexOf(dept) !== -1 ||
          (nb.name || "").toLowerCase().indexOf(dept) !== -1;
      });
      if (matchNb) {
        state.view = "drive";
        state.folderId = matchNb.id;
        syncRailHighlight();
      }
    } else if (folderParam) {
      state.view = "drive";
      state.folderId = folderParam;
      syncRailHighlight();
    }

    await refreshDrive({ skeleton: true });

    if (itemParam) {
      openItemAction(itemParam);
    }
  }

  window.NGISNotebookDrive = {
    refresh: refreshDrive,
    openMoveDialog: moveDialog,
    createNewDocument: createNewDocument,
    exportDocument: exportDocument,
    openModal: openModal,
    toast: toast,
    authHeaders: authHeaders,
    api: api
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})(window, document);
