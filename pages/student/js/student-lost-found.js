/* ═══════════════════════════════════════════════════════════════════════
   NGIS Student Portal — Campus Lost & Found (Read-Only Controller)
   Fetches strictly from backend /api/lost-found without private PII or claims.
   ═══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var ITEMS_PER_PAGE = 12;

  var state = {
    items: [],
    filtered: [],
    loading: true,
    error: null,
    typeTab: 'all',
    campus: 'all',
    category: 'all',
    sortBy: 'newest',
    search: '',
    viewMode: 'grid',
    page: 1,
    activeModalItem: null,
    isClosing: false
  };

  var els = {};

  function getAuthToken() {
    if (window.NGISAuth && typeof window.NGISAuth.getToken === 'function') {
      return window.NGISAuth.getToken() || '';
    }
    try {
      return localStorage.getItem('ngis_token') || '';
    } catch (e) {
      return '';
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

  function formatReportedDate(item) {
    var d = item.date || '';
    var t = item.time || '';
    if (d && t) return d + ' · ' + t;
    return d || t || 'Recently reported';
  }

  function resolvePhotoSrc(item) {
    var raw = (item && item.image ? String(item.image) : '').trim();
    if (!raw) return '';
    if (raw.indexOf('http://') === 0 || raw.indexOf('https://') === 0 || raw.indexOf('data:') === 0 || raw.indexOf('/') === 0) {
      return raw;
    }
    if (raw.indexOf('assets/') === 0) {
      return '../../' + raw;
    }
    return raw;
  }

  function renderPhotoPlaceholder() {
    return (
      '<div class="lf-photo-placeholder">' +
        iconHtml('view', 24) +
        '<span>No photograph available</span>' +
      '</div>'
    );
  }

  window.lfOnImgError = function (imgEl) {
    if (!imgEl || !imgEl.parentElement) return;
    var parent = imgEl.parentElement;
    var tag = parent.querySelector('.lf-status-tag');
    var tagHtml = tag ? tag.outerHTML : '';
    parent.innerHTML = renderPhotoPlaceholder() + tagHtml;
    hydrateIcons(parent);
  };

  function updateTabCounts() {
    var allCt = state.items.length;
    var lostCt = state.items.filter(function (i) { return i.type === 'lost'; }).length;
    var foundCt = state.items.filter(function (i) { return i.type === 'found'; }).length;

    if (els.countAll) els.countAll.textContent = allCt;
    if (els.countLost) els.countLost.textContent = lostCt;
    if (els.countFound) els.countFound.textContent = foundCt;

    Array.prototype.forEach.call(els.tabBtns || [], function (btn) {
      var active = btn.getAttribute('data-type') === state.typeTab;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function formatShortDate(item) {
    var raw = String((item && item.date) || '').trim();
    if (!raw) return 'Recent';
    var parts = raw.split('-');
    if (parts.length === 3) {
      var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      var mIdx = parseInt(parts[1], 10) - 1;
      var day = parseInt(parts[2], 10);
      if (months[mIdx] && !isNaN(day)) return months[mIdx] + ' ' + day;
    }
    return raw;
  }

  function statusMeta(item) {
    var st = String((item && item.status) || '').toLowerCase();
    var isLost = item && item.type === 'lost';
    if (st === 'pending' || st === 'pending_review') return { cls: 'is-pending', label: 'Pending Review' };
    if (st === 'returned' || st === 'resolved') return { cls: 'is-found', label: 'Returned' };
    return isLost ? { cls: 'is-lost', label: 'Lost' } : { cls: 'is-found', label: 'Found' };
  }

  function syncCategoryChips() {
    if (!els.catChips) return;
    Array.prototype.forEach.call(els.catChips, function (btn) {
      var active = btn.getAttribute('data-cat') === state.category;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function applyFilters(resetPage) {
    if (resetPage !== false) state.page = 1;

    var q = state.search.toLowerCase();
    state.filtered = state.items.filter(function (item) {
      if (state.typeTab !== 'all' && item.type !== state.typeTab) return false;
      if (state.campus !== 'all' && String(item.campus || '').toLowerCase() !== state.campus.toLowerCase()) return false;
      if (state.category !== 'all' && String(item.category || '').toLowerCase() !== state.category.toLowerCase()) return false;
      if (q) {
        var hay = [item.title, item.description, item.location, item.campus, item.category, item.collectionLocation].join(' ').toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });

    if (state.sortBy === 'oldest') {
      state.filtered.sort(function (a, b) {
        return String(a.date || '').localeCompare(String(b.date || ''));
      });
    } else if (state.sortBy === 'title') {
      state.filtered.sort(function (a, b) {
        return String(a.title || '').localeCompare(String(b.title || ''));
      });
    } else {
      state.filtered.sort(function (a, b) {
        return String(b.date || '').localeCompare(String(a.date || ''));
      });
    }

    if (els.resultCount) {
      els.resultCount.textContent = state.filtered.length + (state.filtered.length === 1 ? ' item' : ' items');
    }

    renderCatalog();
  }

  function renderCatalog() {
    if (!els.grid) return;
    els.grid.classList.toggle('is-list', state.viewMode === 'list');

    if (state.loading) {
      els.grid.innerHTML = [1, 2, 3, 4, 5, 6].map(function () {
        return '<div class="lf-card" style="pointer-events:none">' +
          '<div class="lf-card-media" style="opacity:0.6"></div>' +
          '<div class="lf-card-body">' +
            '<div style="height:12px;width:45%;background:#E1E9E3;border-radius:4px"></div>' +
            '<div style="height:16px;width:80%;background:#E1E9E3;border-radius:4px"></div>' +
            '<div style="height:28px;width:100%;background:#E1E9E3;border-radius:4px"></div>' +
          '</div>' +
        '</div>';
      }).join('');
      if (els.pagination) els.pagination.innerHTML = '';
      return;
    }

    if (state.error) {
      els.grid.innerHTML =
        '<div class="lf-state-card" role="alert">' +
          iconHtml('warning', 28) +
          '<h3>Unable to load Lost &amp; Found items</h3>' +
          '<p>' + esc(state.error) + '</p>' +
          '<button type="button" class="lf-btn-secondary" id="lfRetryBtn">Retry</button>' +
        '</div>';
      hydrateIcons(els.grid);
      var retry = document.getElementById('lfRetryBtn');
      if (retry) retry.addEventListener('click', loadItems);
      if (els.pagination) els.pagination.innerHTML = '';
      return;
    }

    if (!state.filtered.length) {
      els.grid.innerHTML =
        '<div class="lf-state-card" data-empty-state="lost-found">' +
          iconHtml('search', 28) +
          '<h3>No matching items found</h3>' +
          '<p>No published lost or found belongings match your current search or filter selection.</p>' +
          '<button type="button" class="lf-btn-secondary" id="lfResetBtn">Clear Filters</button>' +
        '</div>';
      hydrateIcons(els.grid);
      var resetBtn = document.getElementById('lfResetBtn');
      if (resetBtn) resetBtn.addEventListener('click', resetFilters);
      if (els.pagination) els.pagination.innerHTML = '';
      return;
    }

    var totalPages = Math.max(1, Math.ceil(state.filtered.length / ITEMS_PER_PAGE));
    if (state.page > totalPages) state.page = totalPages;
    var start = (state.page - 1) * ITEMS_PER_PAGE;
    var pageItems = state.filtered.slice(start, start + ITEMS_PER_PAGE);

    els.grid.innerHTML = pageItems.map(function (item) {
      var st = statusMeta(item);
      var imgSrc = resolvePhotoSrc(item);
      var mediaHtml = imgSrc
        ? '<img src="' + esc(imgSrc) + '" alt="' + esc(item.title) + '" loading="lazy" onerror="lfOnImgError(this)">'
        : renderPhotoPlaceholder();
      var loc = item.location || item.campus || 'Campus';

      return (
        '<article class="lf-card' + (state.viewMode === 'list' ? ' is-list-row' : '') + '" data-item-id="' + esc(item.id) + '" tabindex="0" role="button" aria-label="View details for ' + esc(item.title) + '">' +
          '<div class="lf-card-media">' +
            mediaHtml +
            '<span class="lf-status-tag ' + st.cls + '">' + esc(st.label) + '</span>' +
          '</div>' +
          '<div class="lf-card-body">' +
            '<h3 class="lf-card-title">' + esc(item.title) + '</h3>' +
            '<div class="lf-card-sub">' + esc(loc) + ' &middot; ' + esc(formatShortDate(item)) + '</div>' +
          '</div>' +
        '</article>'
      );
    }).join('');

    hydrateIcons(els.grid);
    renderPagination(totalPages, start, Math.min(start + pageItems.length, state.filtered.length));
  }

  function renderPagination(totalPages, startIdx, endIdx) {
    if (!els.pagination) return;
    if (totalPages <= 1) {
      els.pagination.innerHTML =
        '<div class="lf-result-count">Showing all ' + state.filtered.length + (state.filtered.length === 1 ? ' item' : ' items') + '</div>';
      return;
    }
    var btns = '';
    btns += '<button type="button" class="lf-page-btn" data-page="' + (state.page - 1) + '"' + (state.page <= 1 ? ' disabled' : '') + '>Previous</button>';
    for (var p = 1; p <= totalPages; p++) {
      btns += '<button type="button" class="lf-page-btn' + (p === state.page ? ' is-active' : '') + '" data-page="' + p + '">' + p + '</button>';
    }
    btns += '<button type="button" class="lf-page-btn" data-page="' + (state.page + 1) + '"' + (state.page >= totalPages ? ' disabled' : '') + '>Next</button>';

    els.pagination.innerHTML =
      '<div class="lf-result-count">Showing ' + (startIdx + 1) + '–' + endIdx + ' of ' + state.filtered.length + ' items</div>' +
      '<div class="lf-page-btns" role="navigation" aria-label="Pagination">' + btns + '</div>';
  }

  function resetFilters() {
    state.typeTab = 'all';
    state.campus = 'all';
    state.category = 'all';
    state.sortBy = 'newest';
    state.search = '';
    if (els.searchInput) els.searchInput.value = '';
    if (els.searchClear) els.searchClear.classList.remove('is-visible');
    if (els.campusSelect) els.campusSelect.value = 'all';
    if (els.categorySelect) els.categorySelect.value = 'all';
    if (els.sortSelect) els.sortSelect.value = 'newest';
    syncCategoryChips();
    updateTabCounts();
    applyFilters(true);
  }

  async function openDetailModal(itemId) {
    var fallback = state.items.find(function (i) { return String(i.id) === String(itemId); });
    var item = fallback;

    try {
      var res = await fetch('/api/lost-found/' + encodeURIComponent(itemId), {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      if (res.ok) {
        var json = await res.json();
        if (json && json.data) item = json.data;
      }
    } catch (err) {}

    if (!item) return;
    state.activeModalItem = item;
    var isLost = item.type === 'lost';

    // Photo Column (Preserves Aspect Ratio or Neutral Placeholder)
    var imgSrc = resolvePhotoSrc(item);
    if (els.dialogPhotoCol) {
      if (imgSrc) {
        els.dialogPhotoCol.innerHTML =
          '<img src="' + esc(imgSrc) + '" alt="' + esc(item.title) + '" id="lfDialogImg">';
        var imgEl = document.getElementById('lfDialogImg');
        if (imgEl) {
          imgEl.onerror = function () {
            els.dialogPhotoCol.innerHTML = renderPhotoPlaceholder();
            hydrateIcons(els.dialogPhotoCol);
          };
        }
      } else {
        els.dialogPhotoCol.innerHTML = renderPhotoPlaceholder();
        hydrateIcons(els.dialogPhotoCol);
      }
    }

    // Header
    if (els.dialogStatusTag) {
      els.dialogStatusTag.className = 'lf-status-tag ' + (isLost ? 'is-lost' : 'is-found');
      els.dialogStatusTag.textContent = isLost ? 'Lost Item' : 'Found Item';
    }
    if (els.dialogTitle) els.dialogTitle.textContent = item.title || 'Lost & Found Item';

    // Description
    if (els.dialogDesc) {
      els.dialogDesc.textContent = item.description || 'No additional description provided.';
    }

    // Structured Facts Grid
    if (els.dialogFacts) {
      var locLabel = isLost ? 'Last Seen Location' : 'Location Found';
      var collectionRow = !isLost
        ? '<div class="lf-fact-item is-full">' +
            '<span class="lf-fact-icon" aria-hidden="true">' + iconHtml('departments', 15) + '</span>' +
            '<div>' +
              '<div class="lf-fact-label">Collection Location</div>' +
              '<div class="lf-fact-value">' + esc(item.collectionLocation || (item.campus + ' Campus Reception Desk')) + '</div>' +
            '</div>' +
          '</div>'
        : '';

      els.dialogFacts.innerHTML =
        '<div class="lf-fact-item">' +
          '<span class="lf-fact-icon" aria-hidden="true">' + iconHtml('departments', 15) + '</span>' +
          '<div>' +
            '<div class="lf-fact-label">Campus</div>' +
            '<div class="lf-fact-value">' + esc((item.campus || 'Sensok') + ' Campus') + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="lf-fact-item">' +
          '<span class="lf-fact-icon" aria-hidden="true">' + iconHtml('calendar', 15) + '</span>' +
          '<div>' +
            '<div class="lf-fact-label">Date &amp; Time Reported</div>' +
            '<div class="lf-fact-value">' + esc(formatReportedDate(item)) + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="lf-fact-item is-full">' +
          '<span class="lf-fact-icon" aria-hidden="true">' + iconHtml('search', 15) + '</span>' +
          '<div>' +
            '<div class="lf-fact-label">' + esc(locLabel) + '</div>' +
            '<div class="lf-fact-value">' + esc(item.location || 'Campus Grounds') + '</div>' +
          '</div>' +
        '</div>' +
        collectionRow;

      hydrateIcons(els.dialogFacts);
    }

    // Staff Instructions
    if (els.dialogInstrLabel) {
      els.dialogInstrLabel.textContent = isLost ? 'Return Instructions (If Found)' : 'Collection Instructions';
    }
    if (els.dialogInstrText) {
      els.dialogInstrText.textContent = item.staffInstructions || (
        isLost
          ? 'If you locate this item, please hand it in to the Campus Reception Desk or Lost Property Office.'
          : 'Please visit the collection location in person during school hours for verification and pickup.'
      );
    }

    if (els.dialogScroll) els.dialogScroll.scrollTop = 0;

    if (els.detailOverlay) {
      state.isClosing = false;
      els.detailOverlay.classList.remove('is-closing', 'hidden');
      els.detailOverlay.style.display = 'flex';
      // Trigger reflow so transition runs smoothly
      void els.detailOverlay.offsetWidth;
      els.detailOverlay.classList.add('is-open');
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }
      if (els.dialogCloseX) els.dialogCloseX.focus();
    }
  }

  function closeDetailModal() {
    if (!els.detailOverlay || !els.detailOverlay.classList.contains('is-open') || state.isClosing) return;
    state.isClosing = true;
    els.detailOverlay.classList.add('is-closing');
    els.detailOverlay.classList.remove('is-open');

    setTimeout(function () {
      if (els.detailOverlay) {
        els.detailOverlay.style.display = 'none';
        els.detailOverlay.classList.remove('is-closing');
      }
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
      state.isClosing = false;
      state.activeModalItem = null;
    }, 190);
  }

  function resetUploadForm() {
    if (els.uploadForm) els.uploadForm.reset();
    if (els.upFile) els.upFile.value = '';
    if (els.upPreviewImg) els.upPreviewImg.src = '';
    if (els.upPreviewWrap) els.upPreviewWrap.hidden = true;
    if (els.upDropEmpty) els.upDropEmpty.hidden = false;
    if (els.upError) {
      els.upError.hidden = true;
      els.upError.textContent = '';
    }
    if (els.uploadSubmitBtn) {
      els.uploadSubmitBtn.disabled = false;
      els.uploadSubmitBtn.textContent = 'Upload Item';
    }
  }

  function openUploadModal(defaultType) {
    if (!els.uploadOverlay) return;
    resetUploadForm();
    state.uploadIdemKey = 'lf-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8);
    if (els.upType && (defaultType === 'lost' || defaultType === 'found')) {
      els.upType.value = defaultType;
    }
    els.uploadOverlay.classList.remove('is-closing', 'hidden');
    els.uploadOverlay.style.display = 'flex';
    void els.uploadOverlay.offsetWidth;
    els.uploadOverlay.classList.add('is-open');
    if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }
    if (els.upTitle) els.upTitle.focus();
  }

  function closeUploadModal() {
    if (!els.uploadOverlay || !els.uploadOverlay.classList.contains('is-open')) return;
    els.uploadOverlay.classList.add('is-closing');
    els.uploadOverlay.classList.remove('is-open');
    setTimeout(function () {
      if (els.uploadOverlay) {
        els.uploadOverlay.style.display = 'none';
        els.uploadOverlay.classList.remove('is-closing');
      }
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
    }, 190);
  }

  function handleSelectedFile(file) {
    if (!file) {
      if (els.upPreviewImg) els.upPreviewImg.src = '';
      if (els.upPreviewWrap) els.upPreviewWrap.hidden = true;
      if (els.upDropEmpty) els.upDropEmpty.hidden = false;
      return;
    }
    var reader = new FileReader();
    reader.onload = function (ev) {
      if (els.upPreviewImg) els.upPreviewImg.src = String(ev.target.result || '');
      if (els.upPreviewWrap) els.upPreviewWrap.hidden = false;
      if (els.upDropEmpty) els.upDropEmpty.hidden = true;
    };
    reader.readAsDataURL(file);
  }

  async function handleUploadSubmit(e) {
    e.preventDefault();
    if (els.upError) {
      els.upError.hidden = true;
      els.upError.textContent = '';
    }
    var type = (els.upType && els.upType.value) || 'lost';
    var campus = (els.upCampus && els.upCampus.value) || 'Sensok';
    var title = (els.upTitle && els.upTitle.value || '').trim();
    var category = (els.upCategory && els.upCategory.value) || 'other';
    var location = (els.upLocation && els.upLocation.value || '').trim();
    var description = (els.upDesc && els.upDesc.value || '').trim();

    if (!title || !location || !description) {
      if (els.upError) {
        els.upError.textContent = 'Please enter the item name, location, and description.';
        els.upError.hidden = false;
      }
      return;
    }

    if (els.uploadSubmitBtn) {
      els.uploadSubmitBtn.disabled = true;
      els.uploadSubmitBtn.textContent = 'Uploading...';
    }

    try {
      var imageUrl = '';
      var file = els.upFile && els.upFile.files && els.upFile.files[0];
      if (file) {
        var fd = new FormData();
        fd.append('file', file);
        var upRes = await fetch('/api/lost-found/upload', {
          method: 'POST',
          headers: { 'Authorization': 'Bearer ' + getAuthToken() },
          body: fd
        });
        var upJson = await upRes.json().catch(function () { return {}; });
        if (!upRes.ok) {
          throw new Error((upJson.error && upJson.error.message) || 'Photo upload failed.');
        }
        imageUrl = upJson.url || '';
      }

      var createRes = await fetch('/api/lost-found', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + getAuthToken(),
          'X-Idempotency-Key': state.uploadIdemKey || ('lf-' + Date.now())
        },
        body: JSON.stringify({
          type: type,
          campus: campus,
          title: title,
          category: category,
          location: location,
          description: description,
          image: imageUrl
        })
      });
      var createJson = await createRes.json().catch(function () { return {}; });
      if (!createRes.ok) {
        throw new Error((createJson.error && createJson.error.message) || 'Unable to save item.');
      }

      closeUploadModal();
      await loadItems();
      if (window.toast) window.toast('Item uploaded to Lost & Found.', 'success');
    } catch (err) {
      if (els.upError) {
        els.upError.textContent = (err && err.message) ? err.message : 'Upload failed.';
        els.upError.hidden = false;
      }
      if (els.uploadSubmitBtn) {
        els.uploadSubmitBtn.disabled = false;
        els.uploadSubmitBtn.textContent = 'Upload Item';
      }
    }
  }

  async function loadItems() {
    state.loading = true;
    state.error = null;
    renderCatalog();

    try {
      var res = await fetch('/api/lost-found', {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      var json = await res.json();
      state.items = Array.isArray(json && json.data) ? json.data : [];
      state.loading = false;
      updateTabCounts();
      applyFilters(true);
    } catch (err) {
      state.loading = false;
      state.error = (err && err.message) ? err.message : 'Unable to reach Lost & Found service.';
      renderCatalog();
    }
  }

  function wireEvents() {
    if (els.searchInput) {
      els.searchInput.addEventListener('input', function () {
        state.search = els.searchInput.value.trim();
        if (els.searchClear) els.searchClear.classList.toggle('is-visible', state.search.length > 0);
        applyFilters(true);
      });
    }

    if (els.searchClear) {
      els.searchClear.addEventListener('click', function () {
        if (els.searchInput) els.searchInput.value = '';
        state.search = '';
        els.searchClear.classList.remove('is-visible');
        applyFilters(true);
      });
    }

    if (els.campusSelect) {
      els.campusSelect.addEventListener('change', function () {
        state.campus = els.campusSelect.value || 'all';
        applyFilters(true);
      });
    }

    if (els.categorySelect) {
      els.categorySelect.addEventListener('change', function () {
        state.category = els.categorySelect.value || 'all';
        syncCategoryChips();
        applyFilters(true);
      });
    }

    if (els.sortSelect) {
      els.sortSelect.addEventListener('change', function () {
        state.sortBy = els.sortSelect.value || 'newest';
        applyFilters(true);
      });
    }

    Array.prototype.forEach.call(els.catChips || [], function (btn) {
      btn.addEventListener('click', function () {
        state.category = btn.getAttribute('data-cat') || 'all';
        if (els.categorySelect) els.categorySelect.value = state.category;
        syncCategoryChips();
        applyFilters(true);
      });
    });

    Array.prototype.forEach.call(document.querySelectorAll('[data-lf-report]'), function (btn) {
      btn.addEventListener('click', function () {
        openUploadModal(btn.getAttribute('data-lf-report') || 'found');
      });
    });

    Array.prototype.forEach.call(els.tabBtns || [], function (btn) {
      btn.addEventListener('click', function () {
        state.typeTab = btn.getAttribute('data-type') || 'all';
        updateTabCounts();
        applyFilters(true);
      });
    });

    if (els.viewGridBtn) {
      els.viewGridBtn.addEventListener('click', function () {
        state.viewMode = 'grid';
        els.viewGridBtn.classList.add('is-active');
        if (els.viewListBtn) els.viewListBtn.classList.remove('is-active');
        renderCatalog();
      });
    }

    if (els.viewListBtn) {
      els.viewListBtn.addEventListener('click', function () {
        state.viewMode = 'list';
        els.viewListBtn.classList.add('is-active');
        if (els.viewGridBtn) els.viewGridBtn.classList.remove('is-active');
        renderCatalog();
      });
    }

    if (els.grid) {
      els.grid.addEventListener('click', function (e) {
        var card = e.target.closest('.lf-card');
        if (card) {
          openDetailModal(card.getAttribute('data-item-id'));
        }
      });
      els.grid.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          var card = e.target.closest('.lf-card');
          if (card) {
            e.preventDefault();
            openDetailModal(card.getAttribute('data-item-id'));
          }
        }
      });
    }

    if (els.pagination) {
      els.pagination.addEventListener('click', function (e) {
        var btn = e.target.closest('.lf-page-btn');
        if (!btn || btn.disabled) return;
        var p = parseInt(btn.getAttribute('data-page'), 10);
        if (!isNaN(p) && p !== state.page) {
          state.page = p;
          renderCatalog();
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }
      });
    }

    if (els.detailOverlay) {
      els.detailOverlay.addEventListener('click', function (e) {
        if (e.target === els.detailOverlay) closeDetailModal();
      });
    }
    if (els.dialogCloseX) els.dialogCloseX.addEventListener('click', closeDetailModal);
    if (els.dialogCloseBtn) els.dialogCloseBtn.addEventListener('click', closeDetailModal);

    if (els.openUploadBtn) els.openUploadBtn.addEventListener('click', openUploadModal);
    if (els.uploadCloseX) els.uploadCloseX.addEventListener('click', closeUploadModal);
    if (els.uploadCancelBtn) els.uploadCancelBtn.addEventListener('click', closeUploadModal);
    if (els.uploadOverlay) {
      els.uploadOverlay.addEventListener('click', function (e) {
        if (e.target === els.uploadOverlay) closeUploadModal();
      });
    }
    if (els.upFile) {
      els.upFile.addEventListener('change', function () {
        handleSelectedFile(els.upFile.files && els.upFile.files[0]);
      });
    }
    if (els.upRemovePhoto) {
      els.upRemovePhoto.addEventListener('click', function (e) {
        e.preventDefault();
        e.stopPropagation();
        if (els.upFile) els.upFile.value = '';
        handleSelectedFile(null);
      });
    }
    if (els.uploadForm) els.uploadForm.addEventListener('submit', handleUploadSubmit);

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        if (els.detailOverlay && els.detailOverlay.classList.contains('is-open')) closeDetailModal();
        if (els.uploadOverlay && els.uploadOverlay.classList.contains('is-open')) closeUploadModal();
      }
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    els = {
      searchInput: document.getElementById('lfSearchInput'),
      searchClear: document.getElementById('lfClearSearchBtn'),
      campusSelect: document.getElementById('lfCampusSelect'),
      categorySelect: document.getElementById('lfCategorySelect'),
      sortSelect: document.getElementById('lfSortSelect'),
      catChips: document.querySelectorAll('.lf-cat-chip'),
      tabBtns: document.querySelectorAll('.lf-tab-btn'),
      countAll: document.getElementById('tabCountAll'),
      countLost: document.getElementById('tabCountLost'),
      countFound: document.getElementById('tabCountFound'),
      resultCount: document.getElementById('lfResultCount'),
      viewGridBtn: document.getElementById('lfViewGridBtn'),
      viewListBtn: document.getElementById('lfViewListBtn'),
      grid: document.getElementById('lfGridContainer'),
      pagination: document.getElementById('lfPaginationContainer'),
      detailOverlay: document.getElementById('detailModal'),
      dialogPhotoCol: document.getElementById('lfDialogPhotoCol'),
      dialogStatusTag: document.getElementById('lfDialogStatusTag'),
      dialogTitle: document.getElementById('lfDialogTitle'),
      dialogDesc: document.getElementById('lfDialogDesc'),
      dialogFacts: document.getElementById('lfDialogFacts'),
      dialogInstrLabel: document.getElementById('lfDialogInstrLabel'),
      dialogInstrText: document.getElementById('lfDialogInstrText'),
      dialogScroll: document.getElementById('lfDialogScroll'),
      dialogCloseX: document.getElementById('lfDialogCloseX'),
      dialogCloseBtn: document.getElementById('lfDialogCloseBtn'),
      openUploadBtn: document.getElementById('lfOpenUploadBtn'),
      uploadOverlay: document.getElementById('lfUploadModal'),
      uploadForm: document.getElementById('lfUploadForm'),
      uploadCloseX: document.getElementById('lfUploadCloseX'),
      uploadCancelBtn: document.getElementById('lfUploadCancelBtn'),
      uploadSubmitBtn: document.getElementById('lfUploadSubmitBtn'),
      upType: document.getElementById('lfUpType'),
      upCampus: document.getElementById('lfUpCampus'),
      upTitle: document.getElementById('lfUpTitle'),
      upCategory: document.getElementById('lfUpCategory'),
      upLocation: document.getElementById('lfUpLocation'),
      upFile: document.getElementById('lfUpFile'),
      upDropEmpty: document.getElementById('lfUpDropEmpty'),
      upPreviewWrap: document.getElementById('lfUpPreviewWrap'),
      upPreviewImg: document.getElementById('lfUpPreviewImg'),
      upRemovePhoto: document.getElementById('lfUpRemovePhoto'),
      upDesc: document.getElementById('lfUpDesc'),
      upError: document.getElementById('lfUpError')
    };

    hydrateIcons(document);
    wireEvents();
    loadItems().then(function () {
      try {
        var detailParam = new URLSearchParams(window.location.search || '').get('detail');
        if (detailParam) openDetailModal(detailParam);
      } catch (e) {}
    });
  });
})();
