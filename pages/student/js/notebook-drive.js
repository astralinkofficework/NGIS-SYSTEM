/**
 * NGIS Student Notebook — Academic File Management Workspace (v2.0)
 * Powered by frontend-only NGISNotebookStore (localStorage + IndexedDB).
 * Features:
 *   - Compact 188px desktop rail + native bottom-sheet mobile workspace selector
 *   - Desktop NGIS_MENU & Mobile NGIS_SHEET for New actions, Filters & Context Menus
 *   - Container-aware Subject Notebook cards & Paper/File preview cards
 *   - Desktop 5-rule compact list table + Mobile zero-overflow grouped list rows
 *   - Folder navigation history with scroll position & view mode restoration
 *   - Smooth interruptible fade-out -> swap -> fade-in workspace transitions
 */
(function (window, document) {
  "use strict";

  var state = {
    view: "home",          // home | drive | notebooks | recent | starred | trash
    folderId: null,
    viewMode: "grid",      // grid | list
    sortBy: "updated_at",
    sortDir: "desc",
    q: "",
    filterType: "",
    filterSubject: "",
    filterDate: "",
    page: 1,
    perPage: 12,
    pagination: null,
    expanded: {},
    bootstrap: null,
    browse: null,
    selectedId: null,
    uploads: [],
    uploadingLock: false,
    navStack: [],          // { view, folderId, scrollY }
    thumbUrls: []          // created objectURLs for image thumbnails (revoked on re-render)
  };

  var HOME_NOTEBOOKS_LIMIT = 4;
  var HOME_FILES_INITIAL = 8;
  var transitionToken = 0;

  var VIEW_META = [
    { key: "home", label: "Home", icon: "home" },
    { key: "drive", label: "My Drive", icon: "folder", countKey: "active" },
    { key: "notebooks", label: "Subject Notebooks", icon: "book", countKey: "notebooks" },
    { key: "recent", label: "Recent", icon: "clock" },
    { key: "starred", label: "Starred", icon: "star", countKey: "starred" },
    { key: "trash", label: "Trash", icon: "delete", countKey: "trash" }
  ];

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function reducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function isMobile() {
    return window.innerWidth < 768;
  }

  function iconHtml(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === "function") {
      return window.NGIS.icon(name, size || 18);
    }
    return '<span data-ngis-icon="' + esc(name) + '"' + (size ? ' data-icon-size="' + size + '"' : "") + ' aria-hidden="true"></span>';
  }

  function icon3dHtml(concept, size, alt) {
    if (window.NGIS3D && typeof window.NGIS3D.html === "function") {
      return window.NGIS3D.html(concept, { size: size || 30, alt: alt || "" });
    }
    return '<img src="../../assets/images/icons-3d/' + esc(concept || "notepad") + '.png" width="' + (size || 30) + '" height="' + (size || 30) + '" class="ngis-3d-icon" alt="' + esc(alt || "") + '" loading="lazy" style="background:transparent !important;">';
  }

  function hydrateIcons(el) {
    if (!el || !window.NGIS) return;
    if (typeof window.NGIS.hydrate === "function") window.NGIS.hydrate(el);
    else if (typeof window.NGIS.hydrateIcons === "function") window.NGIS.hydrateIcons(el);
  }

  function toast(msg, kind) {
    if (window.NGIS_UX && typeof window.NGIS_UX.toast === "function") {
      window.NGIS_UX.toast(msg, kind || "info");
      return;
    }
    var t = document.createElement("div");
    t.textContent = msg;
    t.style.cssText = "position:fixed;bottom:22px;right:22px;z-index:10020;background:#176B45;color:#fff;padding:10px 16px;border-radius:10px;font-size:13px;font-weight:500;box-shadow:0 8px 24px rgba(0,0,0,0.16);";
    if (kind === "error") t.style.background = "#C62828";
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 3000);
  }

  function authHeaders() { return {}; }

  async function api(url, opts) {
    if (window.NGISNotebookStore && typeof window.NGISNotebookStore.api === "function") {
      return await window.NGISNotebookStore.api(url, opts);
    }
    throw new Error("Local Notebook store unavailable.");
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
      var diff = Date.now() - d.getTime();
      if (diff >= 0 && diff < 3600 * 1000) return "Just now";
      if (diff >= 0 && diff < 86400 * 1000) {
        var hrs = Math.max(1, Math.floor(diff / 3600000));
        return hrs + (hrs === 1 ? " hr ago" : " hrs ago");
      }
      return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
    } catch (_) {
      return String(iso).slice(0, 10);
    }
  }

  function fileTypeLabel(item) {
    if (item.item_type === "document") return "Document";
    var ext = String(item.file_ext || "").toUpperCase();
    return ext ? ext : "File";
  }

  function fileIconKey(item) {
    if (item.item_type === "document") return "documents";
    var ext = String(item.file_ext || "").toLowerCase();
    if (["png", "jpg", "jpeg", "webp", "gif"].indexOf(ext) !== -1) return "image";
    if (ext === "pdf") return "report";
    return "file";
  }

  function isHomeRoot() {
    return state.view === "home" && !state.folderId && !state.q &&
      !state.filterType && !state.filterSubject && !state.filterDate;
  }

  function isNotebooksRoot() {
    return state.view === "notebooks" && !state.folderId && !state.q;
  }

  function usesPagination() {
    return !isHomeRoot() && !isNotebooksRoot();
  }

  function resetPagination() {
    state.page = 1;
    state.expanded = {};
  }

  function revokeThumbUrls() {
    state.thumbUrls.forEach(function (u) {
      try { URL.revokeObjectURL(u); } catch (_) {}
    });
    state.thumbUrls = [];
  }

  /* ── Centralized Responsive Modal (Desktop Centered / Mobile Sheet) ──── */
  function openModal(opts) {
    var prev = document.getElementById("nbActiveModal");
    if (prev) prev.remove();
    var opener = document.activeElement;

    var bd = document.createElement("div");
    bd.id = "nbActiveModal";
    bd.className = "nb-preview-backdrop nb-modal-backdrop";
    bd.setAttribute("role", "dialog");
    bd.setAttribute("aria-modal", "true");
    bd.setAttribute("aria-label", opts.title || "Dialog");

    var card = document.createElement("div");
    card.className = "nb-modal-card" + (opts.wide ? " wide" : "");
    card.innerHTML =
      '<div class="nb-modal-head">' +
        '<h3>' + esc(opts.title || "Action") + "</h3>" +
        '<button type="button" class="nb-prev-close" data-nb-modal-close="1" aria-label="Close modal">&times;</button>' +
      "</div>" +
      '<div class="nb-modal-body" id="nbModalBody"></div>' +
      '<div class="nb-modal-foot" id="nbModalFoot"></div>';

    bd.appendChild(card);
    document.body.appendChild(bd);
    document.body.classList.add("nb-modal-open");

    var bodyEl = card.querySelector("#nbModalBody");
    var footEl = card.querySelector("#nbModalFoot");

    function closeFn() {
      document.removeEventListener("keydown", onEsc);
      bd.remove();
      document.body.classList.remove("nb-modal-open");
      if (opener && typeof opener.focus === "function") {
        try { opener.focus({ preventScroll: true }); } catch (_) {}
      }
    }

    function onEsc(e) {
      if (e.key === "Escape") {
        e.preventDefault();
        closeFn();
      }
    }

    if (typeof opts.renderBody === "function") opts.renderBody(bodyEl, closeFn);
    hydrateIcons(card);
    if (window.NGISSelect && typeof window.NGISSelect.enhanceAll === "function") {
      window.NGISSelect.enhanceAll(card);
    }

    document.addEventListener("keydown", onEsc);
    bd.addEventListener("click", function (e) { if (e.target === bd) closeFn(); });
    card.querySelector("[data-nb-modal-close='1']").addEventListener("click", closeFn);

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
      var firstInp = card.querySelector("input, textarea, .ngis-dd-trigger, button.btn-primary");
      if (firstInp && firstInp.focus) try { firstInp.focus(); } catch (_) {}
    }, 30);

    return { body: bodyEl, close: closeFn };
  }

  /* ── Data Loading & Chrome Sync ──────────────────────────────────────── */
  async function loadBootstrap() {
    var res = await api("/api/notebook/bootstrap");
    state.bootstrap = res.data;
    if (res.data && res.data.preferences && !state._prefsLoaded) {
      state.viewMode = res.data.preferences.view_mode || "grid";
      state.sortBy = res.data.preferences.sort_by || "updated_at";
      state.sortDir = res.data.preferences.sort_dir || "desc";
      state.perPage = Number(res.data.preferences.per_page || 12) || 12;
      state._prefsLoaded = true;
    }
    updateChromeFromBootstrap();
    return res.data;
  }

  function setMeaningfulCount(id, val) {
    var el = document.getElementById(id);
    if (!el) return;
    var n = Number(val || 0);
    if (n > 0) {
      el.textContent = String(n);
      el.hidden = false;
    } else {
      el.textContent = "";
      el.hidden = true;
    }
  }

  function activeFilterCount() {
    var n = 0;
    if (state.filterType) n += 1;
    if (state.filterSubject) n += 1;
    if (state.filterDate) n += 1;
    if (state.sortBy !== "updated_at" || state.sortDir !== "desc") n += 1;
    return n;
  }

  function updateChromeFromBootstrap() {
    var data = state.bootstrap;
    if (!data) return;

    var c = data.counts || {};
    setMeaningfulCount("nbCountDrive", c.active);
    setMeaningfulCount("nbCountNotebooks", c.notebooks);
    setMeaningfulCount("nbCountStarred", c.starred);
    setMeaningfulCount("nbCountTrash", c.trash);

    var st = data.storage || {};
    var pct = Math.min(100, Number(st.percent || 0));
    var fill = document.getElementById("nbStorageFill");
    var pctEl = document.getElementById("nbStoragePct");
    var lblEl = document.getElementById("nbStorageLabel");
    if (fill) {
      fill.style.width = Math.max(pct, st.used_bytes > 0 ? 2 : 0) + "%";
      fill.style.background = pct >= 90 ? "#C62828" : "#176B45";
    }
    if (pctEl) pctEl.textContent = pct < 1 && st.used_bytes > 0 ? "< 1%" : Math.round(pct) + "%";
    if (lblEl) lblEl.textContent = fmtSize(st.used_bytes || 0) + " of " + fmtSize(st.quota_bytes || 0) + " used";

    var metaEl = document.getElementById("nbStudentScopeMeta");
    if (metaEl && window.NGISStudentClasses && typeof window.NGISStudentClasses.refresh === "function") {
      window.NGISStudentClasses.refresh();
    }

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

    var gBtn = document.getElementById("nbViewGridBtn");
    var lBtn = document.getElementById("nbViewListBtn");
    if (gBtn) {
      gBtn.classList.toggle("active", state.viewMode === "grid");
      gBtn.setAttribute("aria-pressed", state.viewMode === "grid" ? "true" : "false");
    }
    if (lBtn) {
      lBtn.classList.toggle("active", state.viewMode === "list");
      lBtn.setAttribute("aria-pressed", state.viewMode === "list" ? "true" : "false");
    }

    var sortSel = document.getElementById("nbSortBy");
    if (sortSel) {
      var val = state.sortBy + ":" + state.sortDir;
      if (sortSel.querySelector('option[value="' + val + '"]')) sortSel.value = val;
    }

    var fBadge = document.getElementById("nbMobFilterBadge");
    var fc = activeFilterCount();
    if (fBadge) {
      fBadge.textContent = String(fc);
      fBadge.hidden = fc === 0;
    }

    syncRailHighlight();
  }

  function syncRailHighlight() {
    document.querySelectorAll("[data-nb-view]").forEach(function (btn) {
      var isAct = btn.getAttribute("data-nb-view") === state.view;
      btn.classList.toggle("active", isAct);
      if (isAct) btn.setAttribute("aria-current", "page");
      else btn.removeAttribute("aria-current");
    });
    var meta = VIEW_META.find(function (m) { return m.key === state.view; }) || VIEW_META[0];
    var mLbl = document.getElementById("nbMobileWsLabel");
    if (mLbl) mLbl.textContent = meta.label;
  }

  async function refreshDrive(opts) {
    opts = opts || {};
    var root = document.getElementById("nbBrowseContent");
    var token = ++transitionToken;

    if (opts.animate && root && !reducedMotion()) {
      root.classList.add("is-fading-out");
      await new Promise(function (r) { setTimeout(r, 115); });
      if (token !== transitionToken) return;
    }

    try {
      await loadBootstrap();
      var p = new URLSearchParams();
      p.set("view", state.view);
      if (state.folderId) p.set("folder_id", state.folderId);
      if (state.q) p.set("q", state.q);
      if (state.filterType) p.set("type", state.filterType);
      if (state.filterSubject) p.set("subject", state.filterSubject);
      if (state.filterDate) p.set("date_range", state.filterDate);
      p.set("sort", state.sortBy);
      p.set("dir", state.sortDir);
      if (usesPagination()) {
        p.set("page", String(state.page));
        p.set("per_page", String(state.perPage));
      }

      var res = await api("/api/notebook/browse?" + p.toString());
      if (token !== transitionToken) return;
      state.browse = res.data;
      state.pagination = (res.data && res.data.pagination) || null;

      renderFolderBar();
      renderBrowseView();
    } catch (err) {
      if (root) {
        root.innerHTML =
          '<div class="nb-empty">' +
            '<span class="nb-empty-icon">' + iconHtml("warning", 28) + "</span>" +
            '<h3 class="nb-empty-title">Unable to load Student Notebook</h3>' +
            '<p class="nb-empty-sub">' + esc(err.message) + "</p>" +
            '<div class="nb-empty-actions"><button type="button" class="btn btn-primary btn-sm" id="nbRetryLoadBtn">Retry</button></div>' +
          "</div>";
        hydrateIcons(root);
        var rb = root.querySelector("#nbRetryLoadBtn");
        if (rb) rb.addEventListener("click", function () { refreshDrive({ animate: true }); });
      }
    } finally {
      if (root && token === transitionToken) {
        requestAnimationFrame(function () {
          root.classList.remove("is-fading-out");
          if (typeof opts.restoreScrollY === "number") {
            window.scrollTo({ top: opts.restoreScrollY, behavior: "instant" });
          }
        });
      }
    }
  }

  /* ── Folder Bar (Desktop Breadcrumbs / Mobile Back + Folder Title) ───── */
  function renderFolderBar() {
    var bar = document.getElementById("nbFolderBar");
    var bc = document.getElementById("nbBreadcrumbs");
    var mobTitle = document.getElementById("nbFolderMobileTitle");
    var trashBanner = document.getElementById("nbTrashBanner");
    if (trashBanner) trashBanner.hidden = state.view !== "trash";
    if (!bar || !bc || !state.browse) return;

    var crumbs = state.browse.breadcrumbs || [];
    if (!crumbs.length) {
      bar.hidden = true;
      return;
    }

    bar.hidden = false;
    var meta = VIEW_META.find(function (m) { return m.key === state.view; }) || VIEW_META[0];
    var currentName = crumbs[crumbs.length - 1].name;
    if (mobTitle) mobTitle.textContent = currentName;

    var html = '<button type="button" class="nb-crumb-btn" data-crumb-root="1">' + esc(meta.label) + "</button>";
    crumbs.forEach(function (c, idx) {
      html += '<span class="nb-crumb-sep" aria-hidden="true">/</span>';
      if (idx === crumbs.length - 1) {
        html += '<span class="nb-crumb-current">' + esc(c.name) + "</span>";
      } else {
        html += '<button type="button" class="nb-crumb-btn" data-crumb-id="' + esc(c.id) + '">' + esc(c.name) + "</button>";
      }
    });
    bc.innerHTML = html;
  }

  function navigateIntoFolder(folderId) {
    state.navStack.push({
      view: state.view,
      folderId: state.folderId,
      scrollY: window.scrollY || 0
    });
    state.folderId = folderId;
    if (state.view === "home") state.view = "drive";
    syncRailHighlight();
    resetPagination();
    refreshDrive({ animate: true });
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function navigateBackFolder() {
    if (state.navStack.length) {
      var prev = state.navStack.pop();
      state.view = prev.view;
      state.folderId = prev.folderId;
      syncRailHighlight();
      resetPagination();
      refreshDrive({ animate: true, restoreScrollY: prev.scrollY });
    } else {
      state.folderId = null;
      resetPagination();
      refreshDrive({ animate: true });
    }
  }

  /* ── Cards & List Renderers ─────────────────────────────────────────── */
  function renderNotebookCard(nb) {
    var count = Number(nb.doc_count || 0);
    return (
      '<article class="nb-notebook-card" data-folder-id="' + esc(nb.id) + '" data-kind="' + esc(nb.kind) + '" tabindex="0" role="button" aria-label="Open ' + esc(nb.name) + ' notebook">' +
        '<div class="nb-nb-head">' +
          '<span class="nb-nb-icon" aria-hidden="true">' + icon3dHtml(nb.icon_key || "books", 30, nb.name) + "</span>" +
          '<button type="button" class="nb-kebab-btn nb-nb-kebab" data-ctx-folder="' + esc(nb.id) + '" aria-label="More options for ' + esc(nb.name) + '">' + iconHtml("more", 17) + "</button>" +
        "</div>" +
        '<div class="nb-nb-info">' +
          '<h3 class="nb-nb-title" title="' + esc(nb.name) + '">' + esc(nb.name) + "</h3>" +
          '<div class="nb-nb-dept" title="' + esc(nb.department || "Personal Workspace") + '">' + esc(nb.department || "Personal Workspace") + "</div>" +
          '<div class="nb-nb-count">' + count + (count === 1 ? " item" : " items") + "</div>" +
        "</div>" +
      "</article>"
    );
  }

  function renderFolderCard(f) {
    var count = Number(f.doc_count || 0);
    return (
      '<div class="nb-folder-card' + (state.selectedId === f.id ? " selected" : "") + '" data-folder-id="' + esc(f.id) + '" tabindex="0" role="button" aria-label="Open folder ' + esc(f.name) + '">' +
        '<div class="nb-folder-left">' +
          '<span class="nb-folder-icon" aria-hidden="true">' + iconHtml("folder", 20) + "</span>" +
          '<div style="min-width:0;">' +
            '<div class="nb-folder-name" title="' + esc(f.name) + '">' + esc(f.name) + "</div>" +
            '<div class="nb-folder-sub">' + count + (count === 1 ? " item" : " items") + "</div>" +
          "</div>" +
        "</div>" +
        '<button type="button" class="nb-kebab-btn" data-ctx-folder="' + esc(f.id) + '" aria-label="More options for ' + esc(f.name) + '">' + iconHtml("more", 17) + "</button>" +
      "</div>"
    );
  }

  function renderFileCard(it) {
    var thumbInner = "";
    var ext = String(it.file_ext || "").toLowerCase();
    var isImg = it.item_type === "file" && ["png", "jpg", "jpeg", "webp", "gif"].indexOf(ext) !== -1;

    if (it.item_type === "document") {
      var excerpt = (it.excerpt || "").trim();
      if (excerpt) {
        thumbInner =
          '<div class="nb-doc-paper">' +
            '<div class="nb-doc-paper-head">' + esc(it.title) + "</div>" +
            '<div class="nb-doc-paper-lines">' + esc(excerpt) + "</div>" +
          "</div>";
      } else {
        thumbInner =
          '<div class="nb-doc-paper">' +
            '<div class="nb-doc-blank" aria-hidden="true">' + iconHtml("documents", 26) + "</div>" +
          "</div>";
      }
    } else if (isImg) {
      thumbInner =
        '<div class="nb-file-stage" data-nb-img-thumb="' + esc(it.id) + '">' +
          iconHtml("image", 26) +
          '<span class="nb-file-ext-tag">' + esc(ext.toUpperCase()) + "</span>" +
        "</div>";
    } else {
      thumbInner =
        '<div class="nb-file-stage">' +
          iconHtml(fileIconKey(it), 26) +
          '<span class="nb-file-ext-tag">' + esc((ext || "FILE").toUpperCase()) + "</span>" +
        "</div>";
    }

    var starMark = it.is_starred
      ? '<span class="nb-star-inline" title="Starred" aria-label="Starred">' + iconHtml("star", 13) + "</span>"
      : "";

    return (
      '<article class="nb-file-card' + (state.selectedId === it.id ? " selected" : "") + '" data-item-id="' + esc(it.id) + '" tabindex="0" role="button" aria-label="Open ' + esc(it.title) + '">' +
        '<div class="nb-file-thumb">' + thumbInner + "</div>" +
        '<div class="nb-file-body">' +
          '<div class="nb-file-meta-col">' +
            '<div class="nb-item-title-row">' +
              starMark +
              '<span class="nb-item-title" title="' + esc(it.title) + '">' + esc(it.title) + "</span>" +
            "</div>" +
            '<div class="nb-item-sub">' + esc(fileTypeLabel(it)) + " · " + fmtDate(it.updated_at) + "</div>" +
          "</div>" +
          '<button type="button" class="nb-kebab-btn" data-ctx-item="' + esc(it.id) + '" aria-label="More options for ' + esc(it.title) + '">' + iconHtml("more", 17) + "</button>" +
        "</div>" +
      "</article>"
    );
  }

  function renderItemsList(items) {
    var desktopRows = items.map(function (it) {
      var starMark = it.is_starred
        ? '<span class="nb-star-inline" title="Starred" aria-label="Starred">' + iconHtml("star", 13) + "</span>"
        : "";
      return (
        '<tr class="nb-list-row' + (state.selectedId === it.id ? " selected" : "") + '" data-item-id="' + esc(it.id) + '" tabindex="0">' +
          '<td>' +
            '<div class="nb-list-name-cell">' +
              '<span class="nb-list-icon" aria-hidden="true">' + iconHtml(fileIconKey(it), 18) + "</span>" +
              '<div class="nb-list-name-stack">' +
                '<div class="nb-item-title-row">' + starMark + '<span class="nb-list-name-primary" title="' + esc(it.title) + '">' + esc(it.title) + "</span></div>" +
                '<span class="nb-list-name-sub">' + esc(fileTypeLabel(it)) + "</span>" +
              "</div>" +
            "</div>" +
          "</td>" +
          "<td>" + esc(it.folder_name || "My Drive") + "</td>" +
          "<td>" + fmtDate(it.updated_at) + "</td>" +
          '<td class="ngis-col-num">' + fmtSize(it.size_bytes) + "</td>" +
          '<td style="text-align:right;width:52px;"><button type="button" class="nb-kebab-btn" data-ctx-item="' + esc(it.id) + '" aria-label="Actions for ' + esc(it.title) + '">' + iconHtml("more", 17) + "</button></td>" +
        "</tr>"
      );
    }).join("");

    var mobileRows = items.map(function (it) {
      var starMark = it.is_starred
        ? '<span class="nb-star-inline" title="Starred">' + iconHtml("star", 13) + "</span>"
        : "";
      return (
        '<div class="nb-mob-file-row" data-item-id="' + esc(it.id) + '" tabindex="0" role="button" aria-label="Open ' + esc(it.title) + '">' +
          '<span class="nb-list-icon" aria-hidden="true">' + iconHtml(fileIconKey(it), 20) + "</span>" +
          '<div class="nb-mob-file-body">' +
            '<div class="nb-item-title-row">' + starMark + '<span class="nb-mob-file-title">' + esc(it.title) + "</span></div>" +
            '<div class="nb-mob-file-meta">' + esc(fileTypeLabel(it)) + " · " + esc(it.folder_name || "My Drive") + " · " + fmtDate(it.updated_at) + "</div>" +
          "</div>" +
          '<button type="button" class="nb-kebab-btn" data-ctx-item="' + esc(it.id) + '" aria-label="More options for ' + esc(it.title) + '">' + iconHtml("more", 18) + "</button>" +
        "</div>"
      );
    }).join("");

    return (
      '<div class="nb-list-desktop">' +
        '<table class="nb-list-table">' +
          '<thead><tr><th>Name</th><th>Location</th><th>Last Modified</th><th class="ngis-col-num">Size</th><th aria-label="Actions"></th></tr></thead>' +
          "<tbody>" + desktopRows + "</tbody>" +
        "</table>" +
      "</div>" +
      '<div class="nb-list-mobile">' + mobileRows + "</div>"
    );
  }

  function renderEmptyState() {
    var title = "No documents or files yet";
    var sub = "Create a note or upload study files to organize your coursework.";
    var icon = "documents";
    var showCreate = true;

    if (state.q || state.filterType || state.filterSubject || state.filterDate) {
      title = "No matching files";
      sub = state.q ? 'No items matched "' + state.q + '".' : "Try clearing one or more active filters.";
      icon = "search";
      showCreate = false;
    } else if (state.view === "trash") {
      title = "Trash is empty";
      sub = "Deleted documents and folders appear here before permanent removal.";
      icon = "delete";
      showCreate = false;
    } else if (state.view === "starred") {
      title = "No starred files";
      sub = "Star important notes and study sheets for quick access.";
      icon = "star";
      showCreate = false;
    } else if (state.view === "recent") {
      title = "No recent files";
      sub = "Documents you open or edit will appear here.";
      icon = "clock";
    } else if (state.folderId) {
      title = "This folder is empty";
      sub = "Add a new document or upload files into this folder.";
      icon = "folder";
    }

    var actions = "";
    if (showCreate) {
      actions =
        '<div class="nb-empty-actions">' +
          '<button type="button" class="btn btn-primary btn-sm" id="nbEmptyNewDocBtn">New Document</button>' +
          '<button type="button" class="btn btn-secondary btn-sm" id="nbEmptyUploadBtn">Upload File</button>' +
        "</div>";
    } else if (state.q || state.filterType || state.filterSubject || state.filterDate) {
      actions =
        '<div class="nb-empty-actions">' +
          '<button type="button" class="btn btn-secondary btn-sm" id="nbEmptyResetFiltersBtn">Clear Filters</button>' +
        "</div>";
    }

    return (
      '<div class="nb-empty">' +
        '<span class="nb-empty-icon" aria-hidden="true">' + iconHtml(icon, 28) + "</span>" +
        '<h3 class="nb-empty-title">' + esc(title) + "</h3>" +
        '<p class="nb-empty-sub">' + esc(sub) + "</p>" +
        actions +
      "</div>"
    );
  }

  function renderPaginationHtml(pg) {
    if (!pg || pg.pages_total <= 1) return "";
    var nums = "";
    for (var p = 1; p <= pg.pages_total; p++) {
      nums += '<button type="button" class="ngis-pag-btn ngis-pag-number' + (p === pg.page ? " is-active" : "") + '" data-goto-page="' + p + '">' + p + "</button>";
    }
    var from = (pg.page - 1) * pg.per_page + 1;
    var to = Math.min(pg.page * pg.per_page, pg.total);
    return (
      '<nav class="nb-pagination ngis-pagination-wrapper" aria-label="Files pagination">' +
        '<span class="nb-page-info">Showing ' + from + "–" + to + " of " + pg.total + "</span>" +
        '<div class="nb-page-controls ngis-pagination-controls">' +
          '<button type="button" class="ngis-pag-btn ngis-pag-prev' + (pg.page <= 1 ? " is-disabled" : "") + '" data-goto-page="' + (pg.page - 1) + '"' + (pg.page <= 1 ? " disabled" : "") + ' aria-label="Previous page">Previous</button>' +
          nums +
          '<button type="button" class="ngis-pag-btn ngis-pag-next' + (pg.page >= pg.pages_total ? " is-disabled" : "") + '" data-goto-page="' + (pg.page + 1) + '"' + (pg.page >= pg.pages_total ? " disabled" : "") + ' aria-label="Next page">Next Page</button>' +
        "</div>" +
      "</nav>"
    );
  }

  function renderBrowseView() {
    var root = document.getElementById("nbBrowseContent");
    if (!root || !state.browse) return;
    revokeThumbUrls();

    var folders = state.browse.folders || [];
    var items = state.browse.items || [];
    var isHome = isHomeRoot();
    var notebooks = (state.bootstrap && state.bootstrap.notebooks) || [];
    var html = "";

    // 1. Subject Notebooks or Subfolders Section
    if (isHome && notebooks.length) {
      var nbShown = state.expanded.notebooks ? notebooks : notebooks.slice(0, HOME_NOTEBOOKS_LIMIT);
      html +=
        '<section class="nb-sec" data-nbsec="notebooks">' +
          '<div class="nb-sec-head">' +
            '<h2 class="nb-sec-title">Subject Notebooks</h2>' +
            '<button type="button" class="nb-sec-action" data-nb-jump="notebooks">View All (' + notebooks.length + ")</button>" +
          "</div>" +
          '<div class="nb-notebooks-grid">' + nbShown.map(renderNotebookCard).join("") + "</div>" +
        "</section>";
    } else if (state.view === "notebooks" && !state.folderId) {
      if (folders.length) {
        html +=
          '<section class="nb-sec" data-nbsec="notebooks">' +
            '<div class="nb-sec-head">' +
              '<h2 class="nb-sec-title">Subject Notebooks</h2>' +
              '<span class="nb-sec-meta">' + folders.length + (folders.length === 1 ? " notebook" : " notebooks") + "</span>" +
            "</div>" +
            '<div class="nb-notebooks-grid">' + folders.map(renderNotebookCard).join("") + "</div>" +
          "</section>";
      }
    } else if (folders.length) {
      html +=
        '<section class="nb-sec" data-nbsec="folders">' +
          '<div class="nb-sec-head">' +
            '<h2 class="nb-sec-title">Folders</h2>' +
            '<span class="nb-sec-meta">' + folders.length + "</span>" +
          "</div>" +
          '<div class="nb-folders-grid">' + folders.map(renderFolderCard).join("") + "</div>" +
        "</section>";
    }

    // 2. Files & Documents Section
    var showItemsSection = state.view !== "notebooks" || Boolean(state.folderId) || Boolean(state.q);
    if (showItemsSection && items.length) {
      var titleLbl = isHome ? "Recent & Saved Files" : (state.view === "trash" ? "Deleted Items" : "Files");
      var visibleItems = isHome && !state.expanded.files ? items.slice(0, HOME_FILES_INITIAL) : items;
      var headerRight = isHome
        ? '<button type="button" class="nb-sec-action" data-nb-jump="recent">View All</button>'
        : '<span class="nb-sec-meta">' + ((state.pagination && state.pagination.total) || items.length) + "</span>";

      var showMoreBar = "";
      if (isHome && items.length > HOME_FILES_INITIAL) {
        var isExp = Boolean(state.expanded.files);
        showMoreBar =
          '<div class="nb-showmore-bar">' +
            '<button type="button" class="nb-showmore-btn" data-toggle-expand="files" aria-expanded="' + (isExp ? "true" : "false") + '">' +
              '<span>' + (isExp ? "Show Less" : "Show More") + "</span>" +
              iconHtml(isExp ? "chevronUp" : "chevronDown", 15) +
            "</button>" +
          "</div>";
      }

      html +=
        '<section class="nb-sec" data-nbsec="files">' +
          '<div class="nb-sec-head">' +
            '<h2 class="nb-sec-title">' + titleLbl + "</h2>" +
            headerRight +
          "</div>" +
          (state.viewMode === "list"
            ? renderItemsList(visibleItems)
            : '<div class="nb-files-grid">' + visibleItems.map(renderFileCard).join("") + "</div>") +
          showMoreBar +
        "</section>";
    }

    if (!html) {
      html = renderEmptyState();
    } else if (usesPagination() && state.pagination) {
      html += renderPaginationHtml(state.pagination);
    }

    root.innerHTML = html;
    hydrateIcons(root);
    bindWorkspaceItems();
    hydrateImageThumbnails(root);
  }

  function hydrateImageThumbnails(root) {
    if (!window.NGISNotebookStore) return;
    root.querySelectorAll("[data-nb-img-thumb]").forEach(function (stage) {
      var id = stage.getAttribute("data-nb-img-thumb");
      window.NGISNotebookStore.getFileBlob(id).then(function (blob) {
        if (!blob || !stage.isConnected) return;
        var url = URL.createObjectURL(blob);
        state.thumbUrls.push(url);
        stage.innerHTML = '<img class="nb-file-img-thumb" src="' + url + '" alt="" loading="lazy">';
        stage.style.paddingBottom = "0";
      }).catch(function () {});
    });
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
    var eReset = root.querySelector("#nbEmptyResetFiltersBtn");
    if (eReset) eReset.addEventListener("click", resetAllFilters);

    root.querySelectorAll("[data-nb-jump]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        switchWorkspaceView(btn.getAttribute("data-nb-jump"));
      });
    });

    root.querySelectorAll("[data-toggle-expand]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-toggle-expand");
        state.expanded[key] = !state.expanded[key];
        renderBrowseView();
      });
    });

    root.querySelectorAll("[data-goto-page]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var target = Number(btn.getAttribute("data-goto-page"));
        if (!target || target === state.page) return;
        state.page = target;
        refreshDrive({ animate: true });
      });
    });

    root.querySelectorAll("[data-folder-id]").forEach(function (el) {
      function openF(e) {
        if (e && e.target && e.target.closest("[data-ctx-folder]")) return;
        var fid = el.getAttribute("data-folder-id");
        if (state.view === "trash") {
          openFolderContextMenu(fid, el);
          return;
        }
        navigateIntoFolder(fid);
      }
      el.addEventListener("click", openF);
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          if (e.target.closest("[data-ctx-folder]")) return;
          e.preventDefault();
          openF(e);
        }
      });
      el.addEventListener("contextmenu", function (e) {
        e.preventDefault();
        openFolderContextMenu(el.getAttribute("data-folder-id"), el);
      });
    });

    root.querySelectorAll("[data-item-id]").forEach(function (el) {
      function openI(e) {
        if (e && e.target && e.target.closest("[data-ctx-item]")) return;
        var iid = el.getAttribute("data-item-id");
        state.selectedId = iid;
        openItemAction(iid);
      }
      el.addEventListener("click", openI);
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          if (e.target.closest("[data-ctx-item]")) return;
          e.preventDefault();
          openI(e);
        }
      });
      el.addEventListener("contextmenu", function (e) {
        e.preventDefault();
        openItemContextMenu(el.getAttribute("data-item-id"), el);
      });
    });

    root.querySelectorAll("[data-ctx-folder]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        openFolderContextMenu(btn.getAttribute("data-ctx-folder"), btn);
      });
    });

    root.querySelectorAll("[data-ctx-item]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        openItemContextMenu(btn.getAttribute("data-ctx-item"), btn);
      });
    });
  }

  /* ── Shared Native Context Menus (Desktop NGIS_MENU / Mobile NGIS_SHEET) */
  function openActionMenu(triggerEl, title, items) {
    if (window.NGIS_MENU && typeof window.NGIS_MENU.open === "function") {
      window.NGIS_MENU.open({
        trigger: triggerEl,
        title: title,
        align: "right",
        mobileSheet: true,
        items: items
      });
    }
  }

  function openItemContextMenu(itemId, triggerEl) {
    var item = findItemById(itemId);
    if (!item) return;
    var items = [];
    if (state.view === "trash") {
      items.push({ label: "Restore", icon: "refresh", onClick: function () { restoreItem(item); } });
      items.push({ divider: true });
      items.push({ label: "Delete Permanently", icon: "delete", danger: true, onClick: function () { permanentDeleteItem(item); } });
    } else {
      items.push({ label: item.item_type === "document" ? "Open in Editor" : "Preview File", icon: "view", onClick: function () { openItemAction(item.id); } });
      items.push({ label: "Rename", icon: "edit", onClick: function () { renameItemModal(item); } });
      items.push({ label: "Move to Folder", icon: "folder", onClick: function () { moveDialog("item", item); } });
      items.push({ label: "Duplicate", icon: "copy", onClick: function () { duplicateItem(item.id); } });
      if (item.item_type === "document") {
        items.push({ label: "Download PDF", icon: "download", onClick: function () { exportDocument(item.id, item.title, "pdf"); } });
      } else {
        items.push({ label: "Download", icon: "download", onClick: function () { window.NGISNotebookPreview.download(item.id, item.title); } });
      }
      items.push({ label: item.is_starred ? "Remove Star" : "Add to Starred", icon: "star", onClick: function () { toggleStarItem(item); } });
      items.push({ divider: true });
      items.push({ label: "Move to Trash", icon: "delete", danger: true, onClick: function () { trashItem(item); } });
    }
    openActionMenu(triggerEl, item.title || "File Actions", items);
  }

  function openFolderContextMenu(folderId, triggerEl) {
    var f = findFolderById(folderId);
    if (!f) return;
    var items = [];
    if (state.view === "trash") {
      items.push({ label: "Restore Folder", icon: "refresh", onClick: function () { restoreFolder(f); } });
      items.push({ divider: true });
      items.push({ label: "Delete Permanently", icon: "delete", danger: true, onClick: function () { permanentDeleteFolder(f); } });
    } else {
      items.push({ label: "Open", icon: "folder", onClick: function () { navigateIntoFolder(f.id); } });
      items.push({ label: "Rename", icon: "edit", onClick: function () { renameFolderModal(f); } });
      if (f.kind === "folder") {
        items.push({ label: "Move to Folder", icon: "folder", onClick: function () { moveDialog("folder", f); } });
      }
      items.push({ label: f.is_starred ? "Remove Star" : "Add to Starred", icon: "star", onClick: function () { toggleStarFolder(f); } });
      items.push({ divider: true });
      items.push({ label: "Move to Trash", icon: "delete", danger: true, onClick: function () { trashFolder(f); } });
    }
    openActionMenu(triggerEl, f.name || "Folder Actions", items);
  }

  /* ── Create / Workspace / Filter Menus & Native Bottom Sheets ────────── */
  function openCreateMenu(triggerEl, forceSheet) {
    var items = [
      { label: "New Document", icon: "edit", onClick: createNewDocument },
      { label: "New Folder", icon: "folder", onClick: function () { createNewFolderModal("folder"); } },
      { label: "New Notebook", icon: "book", onClick: function () { createNewFolderModal("notebook"); } },
      { divider: true },
      { label: "Upload File", icon: "upload", onClick: function () { document.getElementById("nbUploadFileInput").click(); } }
    ];
    if (forceSheet && window.NGIS_SHEET && typeof window.NGIS_SHEET.open === "function") {
      var list = document.createElement("div");
      list.className = "ngis-grouped-list";
      items.forEach(function (it) {
        if (it.divider) return;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "ngis-grouped-row ngis-grouped-row--nav";
        btn.innerHTML =
          '<span class="ngis-grouped-icon">' + iconHtml(it.icon, 18) + "</span>" +
          '<span class="ngis-grouped-body"><span class="ngis-grouped-title">' + esc(it.label) + "</span></span>";
        btn.addEventListener("click", function () {
          window.NGIS_SHEET.close({ force: true });
          it.onClick();
        });
        list.appendChild(btn);
      });
      hydrateIcons(list);
      window.NGIS_SHEET.open({ title: "Create or Upload", content: list });
      return;
    }
    if (window.NGIS_MENU && typeof window.NGIS_MENU.open === "function") {
      window.NGIS_MENU.open({
        trigger: triggerEl,
        title: "Create or Upload",
        align: "right",
        mobileSheet: true,
        items: items
      });
    }
  }

  function openWorkspaceNavSheet(triggerEl) {
    var counts = (state.bootstrap && state.bootstrap.counts) || {};
    var menuItems = VIEW_META.map(function (m) {
      var cnt = m.countKey ? Number(counts[m.countKey] || 0) : 0;
      return {
        value: m.key,
        label: cnt > 0 ? (m.label + " (" + cnt + ")") : m.label,
        icon: m.icon
      };
    });

    if (window.innerWidth < 768 && window.NGIS_SHEET && typeof window.NGIS_SHEET.open === "function") {
      var list = document.createElement("div");
      list.className = "ngis-grouped-list";
      menuItems.forEach(function (item) {
        var isSel = item.value === state.view;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "ngis-grouped-row ngis-grouped-row--nav" + (isSel ? " is-active" : "");
        btn.innerHTML =
          '<span class="ngis-grouped-icon">' + iconHtml(item.icon, 18) + "</span>" +
          '<span class="ngis-grouped-body"><span class="ngis-grouped-title">' + esc(item.label) + "</span></span>" +
          (isSel ? '<span class="ngis-grouped-trailing"><span class="ngis-menu-check">' + iconHtml("checkCircle", 16) + "</span></span>" : "");
        btn.addEventListener("click", function () {
          window.NGIS_SHEET.close({ force: true });
          switchWorkspaceView(item.value);
        });
        list.appendChild(btn);
      });
      hydrateIcons(list);
      window.NGIS_SHEET.open({ title: "Student Notebook", content: list });
    } else if (window.NGIS_MENU && typeof window.NGIS_MENU.open === "function") {
      window.NGIS_MENU.open({
        trigger: triggerEl,
        title: "Notebook Sections",
        align: "left",
        selectedValue: state.view,
        items: menuItems,
        onSelect: function (item) { switchWorkspaceView(item.value); }
      });
    }
  }

  function openMobileFiltersSheet() {
    if (!window.NGIS_SHEET || typeof window.NGIS_SHEET.openFilters !== "function") return;
    var notebooks = (state.bootstrap && state.bootstrap.notebooks) || [];
    var subjectOpts = [{ value: "", label: "All Subjects" }].concat(
      notebooks.map(function (nb) { return { value: nb.subject_key, label: nb.name }; })
    );

    window.NGIS_SHEET.openFilters({
      title: "Filter & Sort",
      applyLabel: "Apply Filters",
      groups: [
        {
          key: "type",
          label: "File Type",
          value: state.filterType,
          options: [
            { value: "", label: "All Types" },
            { value: "document", label: "Documents" },
            { value: "pdf", label: "PDF" },
            { value: "image", label: "Images" },
            { value: "txt", label: "Text (.txt)" },
            { value: "office", label: "Office Files" }
          ]
        },
        {
          key: "subject",
          label: "Subject",
          value: state.filterSubject,
          options: subjectOpts
        },
        {
          key: "date",
          label: "Modified Date",
          value: state.filterDate,
          options: [
            { value: "", label: "Any Time" },
            { value: "today", label: "Last 24 Hours" },
            { value: "7d", label: "Last 7 Days" },
            { value: "30d", label: "Last 30 Days" }
          ]
        },
        {
          key: "sort",
          label: "Sort By",
          value: state.sortBy + ":" + state.sortDir,
          options: [
            { value: "updated_at:desc", label: "Sort: Newest" },
            { value: "updated_at:asc", label: "Sort: Oldest" },
            { value: "name:asc", label: "Name (A–Z)" },
            { value: "size:desc", label: "Largest First" },
            { value: "type:asc", label: "File Type" }
          ]
        }
      ],
      onApply: function (vals) {
        state.filterType = vals.type || "";
        state.filterSubject = vals.subject || "";
        state.filterDate = vals.date || "";
        var sp = String(vals.sort || "updated_at:desc").split(":");
        state.sortBy = sp[0] || "updated_at";
        state.sortDir = sp[1] || "desc";
        syncDesktopFilterSelects();
        resetPagination();
        refreshDrive({ animate: true });
      },
      onReset: resetAllFilters
    });
  }

  function syncDesktopFilterSelects() {
    var ft = document.getElementById("nbFilterType");
    var fs = document.getElementById("nbFilterSubject");
    var fd = document.getElementById("nbFilterDate");
    var sb = document.getElementById("nbSortBy");
    if (ft) ft.value = state.filterType;
    if (fs) fs.value = state.filterSubject;
    if (fd) fd.value = state.filterDate;
    if (sb) sb.value = state.sortBy + ":" + state.sortDir;
  }

  function resetAllFilters() {
    state.q = "";
    state.filterType = "";
    state.filterSubject = "";
    state.filterDate = "";
    state.sortBy = "updated_at";
    state.sortDir = "desc";
    var sInp = document.getElementById("nbSearchInput");
    var sClr = document.getElementById("nbSearchClear");
    if (sInp) sInp.value = "";
    if (sClr) sClr.hidden = true;
    syncDesktopFilterSelects();
    resetPagination();
    refreshDrive({ animate: true });
  }

  function switchWorkspaceView(viewKey) {
    if (!viewKey) return;
    state.view = viewKey;
    state.folderId = null;
    state.navStack = [];
    syncRailHighlight();
    resetPagination();
    refreshDrive({ animate: true });
  }

  /* ── File & Folder CRUD Actions ──────────────────────────────────────── */
  async function openItemAction(itemId) {
    var item = findItemById(itemId);
    if (!item) {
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
    var isNotebook = defaultKind === "notebook";
    var subjects = (state.bootstrap && state.bootstrap.student && state.bootstrap.student.subjects) || [];

    openModal({
      title: isNotebook ? "New Academic Notebook" : "New Folder",
      confirmLabel: isNotebook ? "Create Notebook" : "Create Folder",
      renderBody: function (body) {
        var subjOpts = '<option value="">Personal Notebook</option>' +
          subjects.map(function (s) {
            return '<option value="' + esc(s.subject_key) + '" data-dept="' + esc(s.department) + '" data-icon="' + esc(s.icon_key) + '">' + esc(s.name) + " (" + esc(s.department) + ")</option>";
          }).join("");

        body.innerHTML =
          '<div><label class="nb-field-label" for="nbCreateName">' + (isNotebook ? "Notebook Title" : "Folder Name") + "</label>" +
          '<input type="text" id="nbCreateName" class="nb-input" placeholder="' + (isNotebook ? "e.g., Calculus Problem Sets" : "e.g., Week 4 Lecture Notes") + '"></div>' +
          (isNotebook
            ? '<div><label class="nb-field-label" for="nbCreateSubj">Subject Association (optional)</label>' +
              '<select id="nbCreateSubj" class="nb-input">' + subjOpts + "</select></div>"
            : "");
      },
      onConfirm: async function (body) {
        var name = (body.querySelector("#nbCreateName").value || "").trim();
        if (!name) { toast("Enter a name first.", "error"); return false; }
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
        await api("/api/notebook/items/" + encodeURIComponent(item.id), {
          method: "PATCH",
          body: JSON.stringify({ title: val })
        });
        await refreshDrive();
        toast("Renamed.");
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
        await api("/api/notebook/folders/" + encodeURIComponent(folder.id), {
          method: "PATCH",
          body: JSON.stringify({ name: val })
        });
        await refreshDrive();
        toast("Folder renamed.");
      }
    });
  }

  function moveDialog(entityType, entity, onMoved) {
    var tree = (state.browse && state.browse.folder_tree) || [];
    var selectedTarget = entityType === "item" ? (entity.folder_id || "") : (entity.parent_id || "");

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
      title: 'Move "' + (entity.title || entity.name) + '"',
      confirmLabel: "Move Here",
      renderBody: function (body) {
        var rows = '<button type="button" class="nb-tree-option' + (!selectedTarget ? " selected" : "") + '" data-target-id="">' +
          iconHtml("home", 17) + "<span>My Drive (Root)</span></button>";
        tree.forEach(function (n) {
          if (blocked[n.id]) return;
          rows += '<button type="button" class="nb-tree-option' + (selectedTarget === n.id ? " selected" : "") + '" data-target-id="' + esc(n.id) + '">' +
            iconHtml(n.kind === "folder" ? "folder" : "book", 17) + "<span>" + esc(n.name) + "</span></button>";
        });
        body.innerHTML = '<div style="display:flex;flex-direction:column;gap:6px;max-height:300px;overflow-y:auto;">' + rows + "</div>";
        body.querySelectorAll("[data-target-id]").forEach(function (btn) {
          btn.addEventListener("click", function () {
            selectedTarget = btn.getAttribute("data-target-id");
            body.querySelectorAll("[data-target-id]").forEach(function (b) { b.classList.remove("selected"); });
            btn.classList.add("selected");
          });
        });
      },
      onConfirm: async function () {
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
        toast("Moved.");
      }
    });
  }

  async function duplicateItem(itemId) {
    await api("/api/notebook/items/" + encodeURIComponent(itemId) + "/duplicate", { method: "POST" });
    await refreshDrive();
    toast("Copy created.");
  }

  async function toggleStarItem(item) {
    await api("/api/notebook/items/" + encodeURIComponent(item.id), {
      method: "PATCH",
      body: JSON.stringify({ is_starred: !item.is_starred })
    });
    await refreshDrive();
    toast(item.is_starred ? "Removed from Starred." : "Added to Starred.");
  }

  async function toggleStarFolder(folder) {
    await api("/api/notebook/folders/" + encodeURIComponent(folder.id), {
      method: "PATCH",
      body: JSON.stringify({ is_starred: !folder.is_starred })
    });
    await refreshDrive();
  }

  async function trashItem(item) {
    await api("/api/notebook/items/" + encodeURIComponent(item.id), { method: "DELETE" });
    await refreshDrive();
    toast('Moved "' + item.title + '" to Trash.');
  }

  async function trashFolder(folder) {
    await api("/api/notebook/folders/" + encodeURIComponent(folder.id), { method: "DELETE" });
    if (state.folderId === folder.id) state.folderId = null;
    await refreshDrive();
    toast('Moved "' + folder.name + '" to Trash.');
  }

  async function restoreItem(item) {
    await api("/api/notebook/items/" + encodeURIComponent(item.id) + "/restore", { method: "POST" });
    await refreshDrive();
    toast('Restored "' + item.title + '".');
  }

  async function restoreFolder(folder) {
    await api("/api/notebook/folders/" + encodeURIComponent(folder.id) + "/restore", { method: "POST" });
    await refreshDrive();
    toast('Restored "' + folder.name + '".');
  }

  function permanentDeleteItem(item) {
    openModal({
      title: 'Delete "' + item.title + '" permanently?',
      confirmLabel: "Delete Permanently",
      isDestructive: true,
      renderBody: function (body) {
        body.innerHTML = "<p style='margin:0;'>This file and its revision history will be permanently removed.</p>";
      },
      onConfirm: async function () {
        await api("/api/notebook/items/" + encodeURIComponent(item.id) + "?permanent=1", { method: "DELETE" });
        await refreshDrive();
        toast("Deleted permanently.");
      }
    });
  }

  function permanentDeleteFolder(folder) {
    openModal({
      title: 'Delete folder "' + folder.name + '" permanently?',
      confirmLabel: "Delete Permanently",
      isDestructive: true,
      renderBody: function (body) {
        body.innerHTML = "<p style='margin:0;'>This folder and all files inside it will be permanently deleted.</p>";
      },
      onConfirm: async function () {
        await api("/api/notebook/folders/" + encodeURIComponent(folder.id) + "?permanent=1", { method: "DELETE" });
        await refreshDrive();
        toast("Folder deleted permanently.");
      }
    });
  }

  function emptyTrashModal() {
    openModal({
      title: "Empty Trash?",
      confirmLabel: "Empty Trash",
      isDestructive: true,
      renderBody: function (body) {
        body.innerHTML = "<p style='margin:0;'>Every item currently in Trash will be permanently deleted.</p>";
      },
      onConfirm: async function () {
        await api("/api/notebook/trash/empty", { method: "POST" });
        await refreshDrive();
        toast("Trash emptied.");
      }
    });
  }

  async function exportDocument(itemId, title, format) {
    try {
      await window.NGISNotebookStore.exportLocalDocument(itemId, title, format);
      toast("Downloaded " + (format || "txt").toUpperCase() + ".");
    } catch (err) {
      toast(err.message || "Export failed.", "error");
    }
  }

  /* ── Local File Uploads (Select -> Uploading -> Success / Error) ─────── */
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
      var badge = u.status === "uploading"
        ? "<span>Uploading " + u.progress + "%</span>"
        : (u.status === "error"
          ? '<span style="color:#C62828;">' + esc(u.message || "Failed") + "</span>"
          : '<span style="color:#176B45;">Uploaded</span>');
      return (
        '<div class="nb-upload-row">' +
          '<span class="nb-upload-name">' + esc(u.name) + "</span>" +
          '<span class="nb-upload-meta"><span>' + fmtSize(u.size) + "</span>" + badge + "</span>" +
        "</div>"
      );
    }).join("");
  }

  async function handleFileSelection(fileList) {
    var files = Array.prototype.slice.call(fileList || []);
    if (!files.length || state.uploadingLock) return;
    state.uploadingLock = true;
    var okCount = 0;
    try {
      for (var i = 0; i < files.length; i++) {
        var f = files[i];
        var task = { id: "up-" + i + "-" + Date.now(), name: f.name, size: f.size, progress: 15, status: "uploading", message: "" };
        state.uploads.unshift(task);
        if (state.uploads.length > 5) state.uploads.length = 5;
        renderUploadBar();
        try {
          await window.NGISNotebookStore.uploadLocalFile(f, state.folderId, function (pct) {
            task.progress = pct;
            renderUploadBar();
          });
          task.status = "done";
          task.progress = 100;
          okCount += 1;
        } catch (err) {
          task.status = "error";
          task.message = err.message || "Upload failed";
        }
        renderUploadBar();
      }
      if (okCount > 0) {
        await refreshDrive();
        toast(okCount === 1 ? "File uploaded." : okCount + " files uploaded.");
      }
    } finally {
      state.uploadingLock = false;
      setTimeout(function () {
        state.uploads = state.uploads.filter(function (u) { return u.status === "uploading"; });
        renderUploadBar();
      }, 2800);
    }
  }

  async function setViewMode(mode) {
    if (mode !== "grid" && mode !== "list") return;
    if (state.viewMode === mode) return;
    state.viewMode = mode;
    state._prefsLoaded = true;
    updateChromeFromBootstrap();
    var root = document.getElementById("nbBrowseContent");
    if (root && !reducedMotion()) {
      root.classList.add("is-fading-out");
      await new Promise(function (r) { setTimeout(r, 100); });
    }
    renderBrowseView();
    if (root) {
      requestAnimationFrame(function () { root.classList.remove("is-fading-out"); });
    }
    try {
      await api("/api/notebook/preferences", { method: "PATCH", body: JSON.stringify({ view_mode: mode }) });
    } catch (_) {}
  }

  /* ── Event Binding (Guarded for SPA Re-Entry) ────────────────────────── */
  function bindEvents() {
    var rootEl = document.getElementById("nbPageRoot");
    if (!rootEl || rootEl.dataset.nbBound === "1") return;
    rootEl.dataset.nbBound = "1";

    var newBtn = document.getElementById("nbNewBtn");
    if (newBtn) {
      newBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        openCreateMenu(newBtn, false);
      });
    }

    var fab = document.getElementById("nbMobileFab");
    if (fab) {
      fab.addEventListener("click", function () { openCreateMenu(fab, true); });
    }

    var wsBtn = document.getElementById("nbMobileWsToggle");
    if (wsBtn) {
      wsBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        openWorkspaceNavSheet(wsBtn);
      });
    }

    var mobFiltBtn = document.getElementById("nbMobFilterBtn");
    if (mobFiltBtn) {
      mobFiltBtn.addEventListener("click", openMobileFiltersSheet);
    }

    var upFile = document.getElementById("nbUploadFileInput");
    if (upFile) {
      upFile.addEventListener("change", function (e) {
        handleFileSelection(e.target.files);
        e.target.value = "";
      });
    }

    document.querySelectorAll("[data-nb-view]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        switchWorkspaceView(btn.getAttribute("data-nb-view"));
      });
    });

    var searchTimer = null;
    var sInp = document.getElementById("nbSearchInput");
    var sClr = document.getElementById("nbSearchClear");
    if (sInp) {
      sInp.addEventListener("input", function () {
        state.q = sInp.value.trim();
        if (sClr) sClr.hidden = !state.q;
        clearTimeout(searchTimer);
        searchTimer = setTimeout(function () {
          resetPagination();
          refreshDrive();
        }, 180);
      });
    }
    if (sClr) {
      sClr.addEventListener("click", function () {
        if (sInp) sInp.value = "";
        state.q = "";
        sClr.hidden = true;
        resetPagination();
        refreshDrive();
      });
    }

    var ft = document.getElementById("nbFilterType");
    var fs = document.getElementById("nbFilterSubject");
    var fd = document.getElementById("nbFilterDate");
    var sb = document.getElementById("nbSortBy");
    if (ft) ft.addEventListener("change", function (e) { state.filterType = e.target.value; resetPagination(); refreshDrive(); });
    if (fs) fs.addEventListener("change", function (e) { state.filterSubject = e.target.value; resetPagination(); refreshDrive(); });
    if (fd) fd.addEventListener("change", function (e) { state.filterDate = e.target.value; resetPagination(); refreshDrive(); });
    if (sb) {
      sb.addEventListener("change", async function (e) {
        var parts = e.target.value.split(":");
        state.sortBy = parts[0] || "updated_at";
        state.sortDir = parts[1] || "desc";
        resetPagination();
        refreshDrive();
        try { await api("/api/notebook/preferences", { method: "PATCH", body: JSON.stringify({ sort_by: state.sortBy, sort_dir: state.sortDir }) }); } catch (_) {}
      });
    }

    var gBtn = document.getElementById("nbViewGridBtn");
    var lBtn = document.getElementById("nbViewListBtn");
    if (gBtn) gBtn.addEventListener("click", function () { setViewMode("grid"); });
    if (lBtn) lBtn.addEventListener("click", function () { setViewMode("list"); });

    var emptyTrashBtn = document.getElementById("nbEmptyTrashBtn");
    if (emptyTrashBtn) emptyTrashBtn.addEventListener("click", emptyTrashModal);

    var backBtn = document.getElementById("nbFolderBackBtn");
    if (backBtn) backBtn.addEventListener("click", navigateBackFolder);

    var bc = document.getElementById("nbBreadcrumbs");
    if (bc) {
      bc.addEventListener("click", function (e) {
        var rootBtn = e.target.closest("[data-crumb-root]");
        var cidBtn = e.target.closest("[data-crumb-id]");
        if (rootBtn) {
          state.folderId = null;
          state.navStack = [];
          resetPagination();
          refreshDrive({ animate: true });
        } else if (cidBtn) {
          state.folderId = cidBtn.getAttribute("data-crumb-id");
          resetPagination();
          refreshDrive({ animate: true });
        }
      });
    }
  }

  function cleanupOnLeave() {
    revokeThumbUrls();
    var m = document.getElementById("nbActiveModal");
    if (m) m.remove();
    document.body.classList.remove("nb-modal-open", "nb-editor-active");
  }

  async function init() {
    if (!document.getElementById("nbPageRoot")) return;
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

    await refreshDrive();

    if (itemParam) {
      openItemAction(itemParam);
    }
  }

  if (!window.__NGIS_NB_GLOBAL_BOUND) {
    window.__NGIS_NB_GLOBAL_BOUND = true;
    document.addEventListener("ngis:page-destroy", cleanupOnLeave);
    document.addEventListener("ngis:page-enter", function () {
      if (document.getElementById("nbPageRoot")) init();
    });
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
