/* ═══════════════════════════════════════════════════════════════════════
   NGIS Lost & Found — shared compact marketplace controller (v2.0)
   Student and Teacher portals share this logic; the backend still owns
   role permissions, publishing rules and private-field sanitization.
   ═══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var ITEMS_PER_PAGE = 12;
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var MONTHS_LONG = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  var CAT_ICON = {
    all: 'grid',
    electronics: 'smartphone',
    books: 'book',
    bottles: 'food',
    bags: 'briefcase',
    clothing: 'user',
    supplies: 'award',
    jewelry: 'star',
    keys: 'key',
    sports: 'sports',
    cards: 'award',
    personal: 'user',
    other: 'archive'
  };

  var CAMPUS_OPTIONS = [
    { value: 'all', label: 'All Campuses' },
    { value: 'Sensok', label: 'Sensok' },
    { value: 'TK', label: 'Toul Kork (TK)' },
    { value: 'Chroy Changvar', label: 'Chroy Changvar' }
  ];

  var SORT_OPTIONS = [
    { value: 'newest', label: 'Newest First' },
    { value: 'oldest', label: 'Oldest First' },
    { value: 'title', label: 'Name (A–Z)' }
  ];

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
    uploadIdemKey: '',
    isClosingDetail: false,
    lifecycleBound: false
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

  function request(url, opts) {
    var api = (window.NGIS_DATA && typeof window.NGIS_DATA.fetch === 'function')
      ? window.NGIS_DATA.fetch
      : window.fetch.bind(window);
    return api(url, opts);
  }

  function esc(value) {
    return String(value == null ? '' : value)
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
    return '<span data-ngis-icon="' + esc(name) + '" data-icon-size="' + (size || 16) + '" aria-hidden="true"></span>';
  }

  function hydrateIcons(root) {
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(root || document);
    } else if (window.NGIS && typeof window.NGIS.hydrate === 'function') {
      window.NGIS.hydrate(root || document);
    }
  }

  function refreshSelects() {
    if (window.NGISSelect && typeof window.NGISSelect.sync === 'function') {
      [els.campusSelect, els.sortSelect, els.categorySelect].forEach(function (sel) {
        if (sel) window.NGISSelect.sync(sel);
      });
    }
  }

  function isCompressed() {
    return window.matchMedia('(max-width: 1024px)').matches;
  }

  function isPhoneDetail() {
    return window.matchMedia('(max-width: 768px)').matches;
  }

  function resolvePhotoSrc(item) {
    var raw = (item && item.image ? String(item.image) : '').trim();
    if (!raw) return '';

    var unsplash = raw.match(/^https:\/\/images\.unsplash\.com\/photo-([0-9a-f-]+)/i);
    if (unsplash) {
      return '../../assets/images/lostfound/photo-' + unsplash[1] + '.jpg';
    }
    if (raw.indexOf('http://') === 0 || raw.indexOf('https://') === 0 ||
        raw.indexOf('data:') === 0 || raw.indexOf('/') === 0) {
      return raw;
    }
    if (raw.indexOf('assets/') === 0) return '../../' + raw;
    return raw;
  }

  function categoryIcon(item) {
    var cat = String((item && item.category) || 'other').toLowerCase();
    return CAT_ICON[cat] || 'archive';
  }

  function renderPhotoPlaceholder(item) {
    return '<div class="lf-photo-placeholder" data-lf-category="' + esc((item && item.category) || 'other') + '">' +
      iconHtml(categoryIcon(item), 28) +
      '<span class="lf-photo-label">No photo</span>' +
      '</div>';
  }

  window.lfOnImgError = function (imgEl) {
    if (!imgEl || !imgEl.parentElement) return;
    var parent = imgEl.parentElement;
    var tag = parent.querySelector('.lf-status-tag');
    var tagHtml = tag ? tag.outerHTML : '';
    parent.innerHTML = renderPhotoPlaceholder({ category: imgEl.dataset.lfCategory || 'other' }) + tagHtml;
    hydrateIcons(parent);
  };

  window.lfOnDetailImgError = function (imgEl) {
    if (!imgEl || !imgEl.parentElement) return;
    imgEl.parentElement.innerHTML = renderPhotoPlaceholder({ category: imgEl.dataset.lfCategory || 'other' });
    hydrateIcons(imgEl.parentElement);
  };

  function statusMeta(item) {
    var st = String((item && item.status) || '').toLowerCase();
    var isLost = item && item.type === 'lost';
    if (st === 'pending' || st === 'pending_review') return { cls: 'is-pending', label: 'Pending Review' };
    if (st === 'returned' || st === 'resolved') return { cls: 'is-returned', label: 'Returned' };
    return isLost ? { cls: 'is-lost', label: 'Lost' } : { cls: 'is-found', label: 'Found' };
  }

  function formatShortDate(item) {
    var raw = String((item && item.date) || '').trim();
    var parts = raw.split('-');
    if (parts.length === 3) {
      var month = MONTHS[parseInt(parts[1], 10) - 1];
      var day = parseInt(parts[2], 10);
      if (month && !isNaN(day)) return month + ' ' + day;
    }
    return raw || 'Recent';
  }

  function formatLongDate(item) {
    var raw = String((item && item.date) || '').trim();
    var parts = raw.split('-');
    var date = raw || 'Recently reported';
    if (parts.length === 3) {
      var month = MONTHS_LONG[parseInt(parts[1], 10) - 1];
      var day = parseInt(parts[2], 10);
      if (month && !isNaN(day)) date = month + ' ' + day + ', ' + parts[0];
    }
    var time = String((item && item.time) || '').trim().replace(/^0/, '');
    return time ? date + ' · ' + time : date;
  }

  function syncCategoryChips() {
    Array.prototype.forEach.call(els.catChips || [], function (btn) {
      var active = btn.getAttribute('data-cat') === state.category;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function syncTabs() {
    Array.prototype.forEach.call(els.tabBtns || [], function (btn) {
      var active = btn.getAttribute('data-type') === state.typeTab;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
    });
  }

  function applyFilters(resetPage) {
    if (resetPage !== false) state.page = 1;
    var q = state.search.trim().toLowerCase();

    state.filtered = state.items.filter(function (item) {
      if (state.typeTab !== 'all' && item.type !== state.typeTab) return false;
      if (state.campus !== 'all' && String(item.campus || '').toLowerCase() !== state.campus.toLowerCase()) return false;
      if (state.category !== 'all' && String(item.category || '').toLowerCase() !== state.category.toLowerCase()) return false;
      if (q) {
        var hay = [item.title, item.description, item.location, item.campus, item.category,
          item.collectionLocation, item.refId].join(' ').toLowerCase();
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
      var n = state.filtered.length;
      els.resultCount.textContent = n + (n === 1 ? ' item' : ' items');
    }
    renderCatalog();
  }

  function renderCatalog() {
    if (!els.grid) return;
    els.grid.classList.toggle('is-list', state.viewMode === 'list');

    if (state.loading) {
      els.grid.innerHTML = Array.apply(null, { length: 8 }).map(function () {
        return '<div class="lf-card is-skeleton" aria-hidden="true">' +
          '<div class="lf-skeleton-media"></div>' +
          '<div><div class="lf-skeleton-line"></div><div class="lf-skeleton-line is-short"></div></div>' +
          '</div>';
      }).join('');
      if (els.pagination) els.pagination.innerHTML = '';
      return;
    }

    if (state.error) {
      els.grid.innerHTML =
        '<div class="lf-state-card" role="alert">' +
          iconHtml('warning', 26) +
          '<h3>Unable to load items</h3>' +
          '<p>' + esc(state.error) + '</p>' +
          '<button type="button" class="lf-btn-secondary" id="lfRetryBtn">Try again</button>' +
        '</div>';
      hydrateIcons(els.grid);
      var retry = document.getElementById('lfRetryBtn');
      if (retry) retry.addEventListener('click', function () { loadItems(); });
      if (els.pagination) els.pagination.innerHTML = '';
      return;
    }

    if (!state.filtered.length) {
      els.grid.innerHTML =
        '<div class="lf-state-card" data-empty-state="lost-found">' +
          iconHtml('search', 26) +
          '<h3>' + (state.items.length ? 'No matching items' : 'No reported items yet') + '</h3>' +
          '<p>' + (state.items.length
            ? 'Try a different search, category, campus or status.'
            : 'Items reported on campus will appear here once published.') + '</p>' +
          (state.items.length ? '<button type="button" class="lf-btn-secondary" id="lfResetBtn">Clear filters</button>' : '') +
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
        ? '<img src="' + esc(imgSrc) + '" alt="' + esc(item.title) + '" loading="lazy" decoding="async" ' +
          'data-lf-category="' + esc(item.category || 'other') + '" onerror="lfOnImgError(this)">'
        : renderPhotoPlaceholder(item);
      var loc = item.location || item.campus || 'Campus';

      return '<article class="lf-card" data-item-id="' + esc(item.id) + '" tabindex="0" role="button" ' +
        'aria-label="View details for ' + esc(item.title) + '">' +
        '<div class="lf-card-media">' + mediaHtml +
          '<span class="lf-status-tag ' + st.cls + '">' + esc(st.label) + '</span>' +
        '</div>' +
        '<div class="lf-card-body">' +
          '<h3 class="lf-card-title">' + esc(item.title) + '</h3>' +
          '<div class="lf-card-meta">' + esc(loc) + ' · ' + esc(formatShortDate(item)) + '</div>' +
        '</div>' +
      '</article>';
    }).join('');

    hydrateIcons(els.grid);
    if (window.NGIS_MOTION && typeof window.NGIS_MOTION.initImageFade === 'function') {
      window.NGIS_MOTION.initImageFade(els.grid);
    }
    renderPagination(totalPages, start, Math.min(start + pageItems.length, state.filtered.length));
  }

  function renderPagination(totalPages, startIdx, endIdx) {
    if (!els.pagination) return;
    if (totalPages <= 1) {
      els.pagination.innerHTML =
        '<div class="lf-result-count">Showing all ' + state.filtered.length +
        (state.filtered.length === 1 ? ' item' : ' items') + '</div>';
      return;
    }
    var btns = '';
    btns += '<button type="button" class="lf-page-btn" data-page="' + (state.page - 1) + '"' +
      (state.page <= 1 ? ' disabled' : '') + '>Previous</button>';
    for (var p = 1; p <= totalPages; p++) {
      btns += '<button type="button" class="lf-page-btn' + (p === state.page ? ' is-active' : '') +
        '" data-page="' + p + '">' + p + '</button>';
    }
    btns += '<button type="button" class="lf-page-btn" data-page="' + (state.page + 1) + '"' +
      (state.page >= totalPages ? ' disabled' : '') + '>Next</button>';

    els.pagination.innerHTML =
      '<div class="lf-result-count">Showing ' + (startIdx + 1) + '–' + endIdx +
      ' of ' + state.filtered.length + ' items</div>' +
      '<div class="lf-page-btns" role="navigation" aria-label="Item pages">' + btns + '</div>';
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
    refreshSelects();
    syncCategoryChips();
    syncTabs();
    applyFilters(true);
  }

  function detailFactsHtml(item) {
    var isLost = item.type === 'lost';
    var rows = [
      { icon: 'mapPin', label: isLost ? 'Last seen location' : 'Location found', value: item.location || 'Campus grounds' },
      { icon: 'building', label: 'Campus', value: (item.campus || 'Sensok') + ' Campus' },
      { icon: 'calendar', label: 'Reported', value: formatLongDate(item) }
    ];
    if (item.refId) {
      rows.push({ icon: 'documents', label: 'Reference', value: item.refId });
    } else {
      rows.push({ icon: 'documents', label: 'Reference', value: 'Record ' + item.id });
    }
    return rows.map(function (row) {
      return '<div class="lf-detail-value">' +
        '<span class="lf-detail-icon">' + iconHtml(row.icon, 15) + '</span>' +
        '<span class="lf-detail-label" style="display:block;margin-left:20px;">' + esc(row.label) + '</span>' +
        '<span style="display:block;margin:2px 0 0 20px;">' + esc(row.value) + '</span>' +
      '</div>';
    }).join('');
  }

  function detailTextHtml(item) {
    var st = statusMeta(item);
    var isLost = item.type === 'lost';
    var instructions = item.staffInstructions || (
      isLost
        ? 'If you find this item, please hand it in to the Campus Reception Desk or Lost Property Office.'
        : 'Please visit the collection location during school hours for verification and pickup.'
    );
    return '<div class="lf-detail-content">' +
      '<span class="lf-status-tag ' + st.cls + ' lf-detail-status">' + esc(st.label) + '</span>' +
      '<h2 class="lf-detail-title">' + esc(item.title || 'Lost & Found item') + '</h2>' +
      '<div class="lf-detail-group">' + detailFactsHtml(item) + '</div>' +
      '<div class="lf-detail-group">' +
        '<div class="lf-detail-label">Description</div>' +
        '<p class="lf-detail-value">' + esc(item.description || 'No additional description provided.') + '</p>' +
      '</div>' +
      '<div class="lf-detail-group">' +
        '<div class="lf-detail-label">' + (isLost ? 'Return instructions' : 'Collection instructions') + '</div>' +
        '<p class="lf-detail-value">' + esc(instructions) + '</p>' +
      '</div>' +
    '</div>';
  }

  async function openDetailModal(itemId) {
    var item = state.items.find(function (i) { return String(i.id) === String(itemId); });
    try {
      var res = await request('/api/lost-found/' + encodeURIComponent(itemId), {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      if (res.ok) {
        var json = await res.json();
        if (json && json.data) item = json.data;
      }
    } catch (e) {}
    if (!item) return;

    if (isPhoneDetail() && window.NGIS_FULLVIEW && typeof window.NGIS_FULLVIEW.open === 'function') {
      var imgSrc = resolvePhotoSrc(item);
      var photoHtml = imgSrc
        ? '<img class="lf-detail-photo" src="' + esc(imgSrc) + '" alt="' + esc(item.title) + '" ' +
          'data-lf-category="' + esc(item.category || 'other') + '" onerror="lfOnDetailImgError(this)">'
        : '';
      window.NGIS_FULLVIEW.open({
        title: item.title || 'Item details',
        backLabel: 'Back',
        className: 'lf-fullview',
        content: photoHtml + detailTextHtml(item)
      });
      return;
    }

    var st = statusMeta(item);
    var src = resolvePhotoSrc(item);
    var dialog = document.getElementById('lfDetailDialog');
    if (dialog) dialog.classList.toggle('is-text-only', !src);

    if (els.dialogPhotoCol) {
      els.dialogPhotoCol.hidden = !src;
      if (src) {
        els.dialogPhotoCol.innerHTML =
          '<img src="' + esc(src) + '" alt="' + esc(item.title) + '" id="lfDialogImg" ' +
          'data-lf-category="' + esc(item.category || 'other') + '" onerror="lfOnDetailImgError(this)">';
      } else {
        els.dialogPhotoCol.innerHTML = '';
      }
    }
    if (els.dialogStatusTag) {
      els.dialogStatusTag.className = 'lf-status-tag ' + st.cls;
      els.dialogStatusTag.textContent = st.label;
    }
    if (els.dialogTitle) els.dialogTitle.textContent = item.title || 'Lost & Found item';
    if (els.dialogDesc) els.dialogDesc.textContent = item.description || 'No additional description provided.';
    if (els.dialogFacts) {
      els.dialogFacts.innerHTML = detailFactsHtml(item);
      hydrateIcons(els.dialogFacts);
    }
    if (els.dialogInstrLabel) {
      els.dialogInstrLabel.textContent = item.type === 'lost' ? 'Return instructions' : 'Collection instructions';
    }
    if (els.dialogInstrText) {
      els.dialogInstrText.textContent = item.staffInstructions || (
        item.type === 'lost'
          ? 'If you find this item, please hand it in to the Campus Reception Desk or Lost Property Office.'
          : 'Please visit the collection location during school hours for verification and pickup.'
      );
    }
    if (els.dialogScroll) els.dialogScroll.scrollTop = 0;

    if (els.detailOverlay) {
      state.isClosingDetail = false;
      els.detailOverlay.classList.remove('is-closing', 'hidden');
      els.detailOverlay.style.display = 'flex';
      document.body.classList.add('lf-detail-open');
      void els.detailOverlay.offsetWidth;
      els.detailOverlay.classList.add('is-open');
      if (window.NGIS_MODAL_LOCK) window.NGIS_MODAL_LOCK.lock();
      else document.body.style.overflow = 'hidden';
      if (els.dialogCloseX) els.dialogCloseX.focus();
    }
  }

  function closeDetailModal() {
    if (!els.detailOverlay || !els.detailOverlay.classList.contains('is-open') || state.isClosingDetail) return;
    state.isClosingDetail = true;
    els.detailOverlay.classList.add('is-closing');
    els.detailOverlay.classList.remove('is-open');
    setTimeout(function () {
      if (els.detailOverlay) {
        els.detailOverlay.style.display = 'none';
        els.detailOverlay.classList.remove('is-closing');
      }
      document.body.classList.remove('lf-detail-open');
      if (window.NGIS_MODAL_LOCK) window.NGIS_MODAL_LOCK.unlock();
      else document.body.style.overflow = '';
      state.isClosingDetail = false;
    }, 190);
  }

  function uploadHeaderHtml(prefix) {
    return '<div class="lf-dialog-header">' +
      '<div class="lf-dialog-title-wrap">' +
        '<h2 class="lf-dialog-title" id="' + prefix + 'UploadTitle" style="margin:0;">Report Item</h2>' +
      '</div>' +
      '<button type="button" class="lf-dialog-close-x" id="' + prefix + 'UploadCloseX" ' +
        'aria-label="Close report form" data-lf-action="close">' +
        '<span data-ngis-icon="close"></span>' +
      '</button>' +
    '</div>';
  }

  function uploadFooterHtml() {
    return '<div class="lf-dialog-footer">' +
      '<button type="button" class="lf-dialog-close-btn" data-lf-action="cancel">Cancel</button>' +
      '<button type="submit" class="lf-upload-submit-btn" data-lf-action="submit">Submit Report</button>' +
    '</div>';
  }

  function buildUploadFields(prefix) {
    return '<div class="lf-up-grid">' +
      '<label class="lf-up-field">' +
        '<span>Status</span>' +
        '<select id="' + prefix + 'UpType" data-lf-field="type" required>' +
          '<option value="lost">Lost Item</option><option value="found">Found Item</option>' +
        '</select>' +
      '</label>' +
      '<label class="lf-up-field">' +
        '<span>Campus</span>' +
        '<select id="' + prefix + 'UpCampus" data-lf-field="campus" required>' +
          '<option value="Sensok">Sensok Campus</option>' +
          '<option value="TK">Toul Kork (TK)</option>' +
          '<option value="Chroy Changvar">Chroy Changvar</option>' +
        '</select>' +
      '</label>' +
      '<label class="lf-up-field is-full">' +
        '<span>Item name</span>' +
        '<input type="text" id="' + prefix + 'UpTitle" data-lf-field="title" required maxlength="100" ' +
          'placeholder="e.g., Blue water bottle, calculator">' +
      '</label>' +
      '<label class="lf-up-field">' +
        '<span>Category</span>' +
        '<select id="' + prefix + 'UpCategory" data-lf-field="category" required>' +
          '<option value="electronics">Electronics</option>' +
          '<option value="books">Books &amp; Stationery</option>' +
          '<option value="bottles">Water Bottles &amp; Flasks</option>' +
          '<option value="clothing">Clothing &amp; Uniforms</option>' +
          '<option value="supplies">ID Cards &amp; Badges</option>' +
          '<option value="bags">Bags &amp; Backpacks</option>' +
          '<option value="sports">Sports Equipment</option>' +
          '<option value="jewelry">Jewelry &amp; Accessories</option>' +
          '<option value="keys">Keys</option>' +
          '<option value="cards">Cards</option>' +
          '<option value="personal">Personal</option>' +
          '<option value="other">Other</option>' +
        '</select>' +
      '</label>' +
      '<label class="lf-up-field">' +
        '<span>Location</span>' +
        '<input type="text" id="' + prefix + 'UpLocation" data-lf-field="location" required maxlength="120" ' +
          'placeholder="e.g., Library 2F, Canteen">' +
      '</label>' +
      '<div class="lf-up-field is-full">' +
        '<span>Photograph (optional)</span>' +
        '<div class="lf-up-dropzone">' +
          '<input type="file" id="' + prefix + 'UpFile" data-lf-field="file" accept="image/png,image/jpeg,image/webp" class="lf-up-file-input">' +
          '<div class="lf-up-drop-empty" data-lf-part="drop-empty">' +
            '<span data-ngis-icon="upload"></span><span>Choose a photo (JPG, PNG, WebP)</span>' +
          '</div>' +
          '<div class="lf-up-preview-wrap" data-lf-part="preview-wrap" hidden>' +
            '<img src="" alt="Selected item preview" data-lf-part="preview-img">' +
            '<button type="button" class="lf-up-remove-photo" data-lf-action="remove-photo" aria-label="Remove selected photo">' +
              '<span data-ngis-icon="close"></span>' +
            '</button>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<label class="lf-up-field is-full">' +
        '<span>Description</span>' +
        '<textarea id="' + prefix + 'UpDesc" data-lf-field="description" rows="3" required maxlength="500" ' +
          'placeholder="Describe color, brand or distinguishing marks"></textarea>' +
      '</label>' +
    '</div>' +
    '<p class="lf-up-error" data-lf-field="error" hidden></p>';
  }

  function field(scope, name) {
    return scope.querySelector('[data-lf-field="' + name + '"]');
  }

  function resetUploadForm(scope) {
    var form = scope.tagName === 'FORM' ? scope : scope.querySelector('form');
    if (!form) return;
    form.reset();
    var file = field(scope, 'file');
    if (file) file.value = '';
    var preview = scope.querySelector('[data-lf-part="preview-img"]');
    var wrap = scope.querySelector('[data-lf-part="preview-wrap"]');
    var empty = scope.querySelector('[data-lf-part="drop-empty"]');
    if (preview) preview.src = '';
    if (wrap) wrap.hidden = true;
    if (empty) empty.hidden = false;
    var error = field(scope, 'error');
    if (error) { error.hidden = true; error.textContent = ''; }
    var submit = scope.querySelector('[data-lf-action="submit"]');
    if (submit) { submit.disabled = false; submit.textContent = 'Submit Report'; }
  }

  function handleSelectedFile(scope, file) {
    var preview = scope.querySelector('[data-lf-part="preview-img"]');
    var wrap = scope.querySelector('[data-lf-part="preview-wrap"]');
    var empty = scope.querySelector('[data-lf-part="drop-empty"]');
    if (!file) {
      if (preview) preview.src = '';
      if (wrap) wrap.hidden = true;
      if (empty) empty.hidden = false;
      return;
    }
    var reader = new FileReader();
    reader.onload = function (ev) {
      if (preview) preview.src = String(ev.target.result || '');
      if (wrap) wrap.hidden = false;
      if (empty) empty.hidden = true;
    };
    reader.readAsDataURL(file);
  }

  async function handleUploadSubmit(scope, event, closeFn) {
    event.preventDefault();
    var errorEl = field(scope, 'error');
    if (errorEl) { errorEl.hidden = true; errorEl.textContent = ''; }

    var type = (field(scope, 'type') || {}).value || 'lost';
    var campus = (field(scope, 'campus') || {}).value || 'Sensok';
    var title = String(((field(scope, 'title') || {}).value) || '').trim();
    var category = (field(scope, 'category') || {}).value || 'other';
    var location = String(((field(scope, 'location') || {}).value) || '').trim();
    var description = String(((field(scope, 'description') || {}).value) || '').trim();

    if (!title || !location || !description) {
      if (errorEl) {
        errorEl.textContent = 'Please enter the item name, location and description.';
        errorEl.hidden = false;
      }
      return;
    }

    var submit = scope.querySelector('[data-lf-action="submit"]');
    if (submit) { submit.disabled = true; submit.textContent = 'Uploading…'; }

    try {
      var imageUrl = '';
      var fileInput = field(scope, 'file');
      var file = fileInput && fileInput.files && fileInput.files[0];
      if (file) {
        var fd = new FormData();
        fd.append('file', file);
        var upRes = await request('/api/lost-found/upload', {
          method: 'POST',
          headers: { 'Authorization': 'Bearer ' + getAuthToken() },
          body: fd
        });
        var upJson = await upRes.json().catch(function () { return {}; });
        if (!upRes.ok) throw new Error((upJson.error && upJson.error.message) || 'Photo upload failed.');
        imageUrl = upJson.url || '';
      }

      var createRes = await request('/api/lost-found', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + getAuthToken(),
          'X-Idempotency-Key': state.uploadIdemKey || ('lf-' + Date.now())
        },
        body: JSON.stringify({
          type: type, campus: campus, title: title, category: category,
          location: location, description: description, image: imageUrl
        })
      });
      var createJson = await createRes.json().catch(function () { return {}; });
      if (!createRes.ok) throw new Error((createJson.error && createJson.error.message) || 'Unable to save report.');

      if (closeFn) closeFn();
      else closeUploadModal();
      await loadItems();
      if (window.NGISUI && window.NGISUI.toast) window.NGISUI.toast.success('Item reported successfully.');
      else if (window.toast) window.toast('Item reported successfully.', 'success');
    } catch (err) {
      if (errorEl) {
        errorEl.textContent = (err && err.message) ? err.message : 'Unable to submit report.';
        errorEl.hidden = false;
      }
      if (submit) { submit.disabled = false; submit.textContent = 'Submit Report'; }
    }
  }

  function bindUploadForm(scope, closeFn) {
    var form = scope.tagName === 'FORM' ? scope : scope.querySelector('form');
    if (!form || form.dataset.lfBound === '1') return form;
    form.dataset.lfBound = '1';

    var fileInput = field(scope, 'file');
    if (fileInput) {
      fileInput.addEventListener('change', function () {
        handleSelectedFile(scope, fileInput.files && fileInput.files[0]);
      });
    }
    var removeBtn = scope.querySelector('[data-lf-action="remove-photo"]');
    if (removeBtn) {
      removeBtn.addEventListener('click', function (e) {
        e.preventDefault();
        e.stopPropagation();
        if (fileInput) fileInput.value = '';
        handleSelectedFile(scope, null);
      });
    }
    form.addEventListener('submit', function (e) { handleUploadSubmit(scope, e, closeFn); });

    var submitBtn = scope.querySelector('[data-lf-action="submit"]');
    if (submitBtn && !form.contains(submitBtn)) {
      submitBtn.addEventListener('click', function () {
        if (typeof form.requestSubmit === 'function') form.requestSubmit();
        else form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
      });
    }
    var cancelBtn = scope.querySelector('[data-lf-action="cancel"]');
    if (cancelBtn) cancelBtn.addEventListener('click', function () { if (closeFn) closeFn(); });
    var closeX = scope.querySelector('[data-lf-action="close"]');
    if (closeX) closeX.addEventListener('click', function () { if (closeFn) closeFn(); });

    hydrateIcons(scope);
    return form;
  }

  function setUploadType(scope, defaultType) {
    var typeField = field(scope, 'type');
    if (typeField && (defaultType === 'lost' || defaultType === 'found')) {
      typeField.value = defaultType;
      if (window.NGISSelect && typeof window.NGISSelect.sync === 'function') {
        window.NGISSelect.sync(typeField);
      }
    }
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
      if (window.NGIS_MODAL_LOCK) window.NGIS_MODAL_LOCK.unlock();
      else document.body.style.overflow = '';
    }, 190);
  }

  function openUploadModal(defaultType) {
    state.uploadIdemKey = 'lf-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8);

    if (isCompressed() && window.NGIS_SHEET && typeof window.NGIS_SHEET.open === 'function') {
      var api = window.NGIS_SHEET.open({
        title: 'Report Item',
        backLabel: 'Back',
        fullScreen: true,
        className: 'lf-upload-fullview',
        content: '<form class="lf-upload-dialog" novalidate>' + buildUploadFields('lfM') + '</form>',
        footerHtml: uploadFooterHtml()
      });
      bindUploadForm(api.panel, api.close);
      resetUploadForm(api.panel);
      setUploadType(api.panel, defaultType);
      return;
    }

    if (!els.uploadOverlay) return;
    if (els.uploadForm && !els.uploadForm.dataset.lfShellReady) {
      els.uploadForm.dataset.lfShellReady = '1';
      els.uploadForm.innerHTML = uploadHeaderHtml('lf') + buildUploadFields('lf') + uploadFooterHtml();
      bindUploadForm(els.uploadForm, closeUploadModal);
    }
    resetUploadForm(els.uploadForm);
    setUploadType(els.uploadForm, defaultType);

    els.uploadOverlay.classList.remove('is-closing', 'hidden');
    els.uploadOverlay.style.display = 'flex';
    void els.uploadOverlay.offsetWidth;
    els.uploadOverlay.classList.add('is-open');
    if (window.NGIS_MODAL_LOCK) window.NGIS_MODAL_LOCK.lock();
    else document.body.style.overflow = 'hidden';
    var titleField = field(els.uploadForm, 'title');
    if (titleField) titleField.focus();
  }

  function openReportMenu(trigger) {
    var items = [
      { value: 'lost', label: 'Report Lost Item', icon: 'lostFound' },
      { value: 'found', label: 'Report Found Item', icon: 'lostFound' }
    ];

    if (isCompressed() && window.NGIS_SHEET && typeof window.NGIS_SHEET.open === 'function') {
      var content = '<div class="ngis-grouped-list">' + items.map(function (item) {
        return '<button type="button" class="ngis-grouped-row ngis-grouped-row--nav" data-lf-report-value="' +
          item.value + '"><span class="ngis-grouped-icon">' + iconHtml(item.icon, 18) + '</span>' +
          '<span class="ngis-grouped-body"><span class="ngis-grouped-title">' + esc(item.label) + '</span></span></button>';
      }).join('') + '</div>';
      var api = window.NGIS_SHEET.open({
        title: 'Report Item',
        content: content,
        className: 'lf-report-sheet',
        onClose: function () { if (trigger) trigger.setAttribute('aria-expanded', 'false'); }
      });
      Array.prototype.forEach.call(api.body.querySelectorAll('[data-lf-report-value]'), function (btn) {
        btn.addEventListener('click', function () {
          var value = btn.getAttribute('data-lf-report-value');
          api.close();
          setTimeout(function () { openUploadModal(value); }, 60);
        });
      });
      if (trigger) trigger.setAttribute('aria-expanded', 'true');
      return;
    }

    if (window.NGIS_MENU && typeof window.NGIS_MENU.open === 'function') {
      window.NGIS_MENU.open({
        trigger: trigger,
        title: 'Report Item',
        items: items,
        onSelect: function (item) { openUploadModal(item.value); }
      });
      return;
    }
    openUploadModal('found');
  }

  function openMobileFilters() {
    if (!window.NGIS_SHEET || typeof window.NGIS_SHEET.openFilters !== 'function') {
      if (els.campusSelect) els.campusSelect.focus();
      return;
    }
    window.NGIS_SHEET.openFilters({
      title: 'Filters',
      groups: [
        {
          key: 'campus',
          label: 'Campus',
          value: state.campus,
          options: CAMPUS_OPTIONS
        },
        {
          key: 'sort',
          label: 'Sort by',
          value: state.sortBy,
          options: SORT_OPTIONS
        }
      ],
      onApply: function (values) {
        state.campus = values.campus || 'all';
        state.sortBy = values.sort || 'newest';
        if (els.campusSelect) els.campusSelect.value = state.campus;
        if (els.sortSelect) els.sortSelect.value = state.sortBy;
        refreshSelects();
        applyFilters(true);
      },
      onReset: resetFilters
    });
  }

  async function loadItems(mode) {
    var background = mode === 'background';
    if (!background) {
      state.loading = true;
      state.error = null;
      renderCatalog();
    }
    try {
      var res = await request('/api/lost-found', {
        headers: { 'Authorization': 'Bearer ' + getAuthToken() }
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      var json = await res.json();
      state.items = Array.isArray(json && json.data) ? json.data : [];
      state.loading = false;
      state.error = null;
      applyFilters(background ? false : true);
    } catch (err) {
      state.loading = false;
      if (!background) {
        state.error = (err && err.message) ? err.message : 'Unable to reach Lost & Found service.';
      }
      renderCatalog();
    }
  }

  function bindDataLifecycle() {
    if (state.lifecycleBound || !window.NGIS_DATA ||
        typeof window.NGIS_DATA.registerLoader !== 'function') return state.lifecycleBound;
    window.NGIS_DATA.registerLoader({
      scope: 'lost-found',
      load: function () { return loadItems('background'); }
    });
    state.lifecycleBound = true;
    return true;
  }

  function wireEvents() {
    if (els.reportBtn) {
      els.reportBtn.addEventListener('click', function (e) {
        e.preventDefault();
        e.stopPropagation();
        openReportMenu(els.reportBtn);
      });
    }
    if (els.filterBtn) els.filterBtn.addEventListener('click', openMobileFilters);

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
    Array.prototype.forEach.call(els.tabBtns || [], function (btn) {
      btn.addEventListener('click', function () {
        state.typeTab = btn.getAttribute('data-type') || 'all';
        syncTabs();
        applyFilters(true);
      });
    });

    if (els.viewGridBtn) {
      els.viewGridBtn.addEventListener('click', function () {
        state.viewMode = 'grid';
        els.viewGridBtn.classList.add('is-active');
        els.viewGridBtn.setAttribute('aria-pressed', 'true');
        if (els.viewListBtn) {
          els.viewListBtn.classList.remove('is-active');
          els.viewListBtn.setAttribute('aria-pressed', 'false');
        }
        renderCatalog();
      });
    }
    if (els.viewListBtn) {
      els.viewListBtn.addEventListener('click', function () {
        state.viewMode = 'list';
        els.viewListBtn.classList.add('is-active');
        els.viewListBtn.setAttribute('aria-pressed', 'true');
        if (els.viewGridBtn) {
          els.viewGridBtn.classList.remove('is-active');
          els.viewGridBtn.setAttribute('aria-pressed', 'false');
        }
        renderCatalog();
      });
    }

    if (els.grid) {
      els.grid.addEventListener('click', function (e) {
        var card = e.target.closest('.lf-card');
        if (card && !card.classList.contains('is-skeleton')) openDetailModal(card.getAttribute('data-item-id'));
      });
      els.grid.addEventListener('keydown', function (e) {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        var card = e.target.closest('.lf-card');
        if (card && !card.classList.contains('is-skeleton')) {
          e.preventDefault();
          openDetailModal(card.getAttribute('data-item-id'));
        }
      });
    }
    if (els.pagination) {
      els.pagination.addEventListener('click', function (e) {
        var btn = e.target.closest('[data-page]');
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
    if (els.uploadOverlay) {
      els.uploadOverlay.addEventListener('click', function (e) {
        if (e.target === els.uploadOverlay) closeUploadModal();
      });
    }
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if (els.detailOverlay && els.detailOverlay.classList.contains('is-open')) closeDetailModal();
      if (els.uploadOverlay && els.uploadOverlay.classList.contains('is-open')) closeUploadModal();
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    els = {
      reportBtn: document.getElementById('lfReportBtn'),
      searchInput: document.getElementById('lfSearchInput'),
      searchClear: document.getElementById('lfClearSearchBtn'),
      campusSelect: document.getElementById('lfCampusSelect'),
      categorySelect: document.getElementById('lfCategorySelect'),
      sortSelect: document.getElementById('lfSortSelect'),
      filterBtn: document.getElementById('lfFilterBtn'),
      catChips: document.querySelectorAll('.lf-cat-chip'),
      tabBtns: document.querySelectorAll('.lf-tabs [role="tab"]'),
      resultCount: document.getElementById('lfResultCount'),
      viewGridBtn: document.getElementById('lfViewGridBtn'),
      viewListBtn: document.getElementById('lfViewListBtn'),
      grid: document.getElementById('lfGridContainer'),
      pagination: document.getElementById('lfPaginationContainer'),
      detailOverlay: document.getElementById('detailModal'),
      detailDialog: document.getElementById('lfDetailDialog'),
      dialogPhotoCol: document.getElementById('lfDialogPhotoCol'),
      dialogStatusTag: document.getElementById('lfDialogStatusTag'),
      dialogTitle: document.getElementById('lfDialogTitle'),
      dialogDesc: document.getElementById('lfDialogDesc'),
      dialogFacts: document.getElementById('lfDialogFacts'),
      dialogInstrLabel: document.getElementById('lfDialogInstrLabel'),
      dialogInstrText: document.getElementById('lfDialogInstrText'),
      dialogScroll: document.getElementById('lfDialogScroll'),
      dialogCloseX: document.getElementById('lfDialogCloseX'),
      uploadOverlay: document.getElementById('lfUploadModal'),
      uploadForm: document.getElementById('lfUploadForm')
    };

    hydrateIcons(document);
    wireEvents();
    loadItems().then(function () {
      try {
        var detailParam = new URLSearchParams(window.location.search || '').get('detail');
        if (detailParam) openDetailModal(detailParam);
      } catch (e) {}
    });

    if (!bindDataLifecycle()) {
      document.addEventListener('ngis:data-ready', bindDataLifecycle, { once: true });
      window.addEventListener('load', bindDataLifecycle, { once: true });
    }
  });
})();
