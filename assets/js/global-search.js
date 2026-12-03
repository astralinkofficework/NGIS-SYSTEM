/**
 * NGIS Master Global Search System v2.0
 * Lightweight Anchored Search Dropdown & Role-Aware Search Engine
 * Conforms to NGIS Design System, AGENTS.md guidelines, and WCAG 2.1 AA.
 */
(function () {
  'use strict';

  const root = new URL('../../', document.currentScript ? document.currentScript.src : window.location.href);
  const apiEndpoint = new URL('api/search', root);

  // Role Canonical Placeholders & Labels
  const ROLE_PLACEHOLDERS = {
    student: 'Search classes, lessons, assignments...',
    teacher: 'Search classes, students, assignments...',
    principal: 'Search departments, classes, teachers...',
    admin: 'Search users, classes, campuses...',
    superadmin: 'Search security, identity, configuration...'
  };

  const ROLE_CATEGORIES = {
    student: [
      { id: 'all', label: 'All Results', icon: 'grid' },
      { id: 'classes', label: 'Classes', icon: 'book', icon3d: 'classroom' },
      { id: 'lessons', label: 'Lessons', icon: 'play', icon3d: 'open-book' },
      { id: 'assignments', label: 'Assignments', icon: 'clipboard', icon3d: 'notepad' },
      { id: 'timetable', label: 'Timetable', icon: 'calendar', icon3d: 'timetable' },
      { id: 'grades', label: 'Grades', icon: 'award', icon3d: 'graduation-cap' },
      { id: 'exams', label: 'Exams', icon: 'clipboard', icon3d: 'notepad' },
      { id: 'departments', label: 'Departments', icon: 'building', icon3d: 'school' },
      { id: 'notebook', label: 'Student Notebook', icon: 'documents', icon3d: 'notepad' }
    ],
    teacher: [
      { id: 'all', label: 'All Results', icon: 'grid' },
      { id: 'classes', label: 'My Classes', icon: 'book', icon3d: 'classroom' },
      { id: 'students', label: 'Students', icon: 'person', icon3d: 'student-male' },
      { id: 'assignments', label: 'Assignments', icon: 'clipboard', icon3d: 'notepad' },
      { id: 'lessons', label: 'Lessons', icon: 'play', icon3d: 'open-book' },
      { id: 'grades', label: 'Gradebook', icon: 'award', icon3d: 'trophy' },
      { id: 'timetable', label: 'Timetable', icon: 'calendar', icon3d: 'timetable' }
    ],
    principal: [
      { id: 'all', label: 'All Results', icon: 'grid' },
      { id: 'departments', label: 'Departments', icon: 'building' },
      { id: 'classes', label: 'Classes', icon: 'book' },
      { id: 'teachers', label: 'Teachers', icon: 'person' },
      { id: 'students', label: 'Students', icon: 'person' },
      { id: 'reports', label: 'Academic Reports', icon: 'clipboard' },
      { id: 'approvals', label: 'Approvals', icon: 'shield' },
      { id: 'timetable', label: 'Timetables', icon: 'calendar' }
    ],
    admin: [
      { id: 'all', label: 'All Results', icon: 'grid' },
      { id: 'students', label: 'Student Accounts', icon: 'person' },
      { id: 'teachers', label: 'Teacher Accounts', icon: 'person' },
      { id: 'users', label: 'Users', icon: 'person' },
      { id: 'roles', label: 'Roles & Permissions', icon: 'shield' },
      { id: 'campuses', label: 'Campuses', icon: 'building' },
      { id: 'departments', label: 'Departments', icon: 'building' },
      { id: 'classes', label: 'Classes', icon: 'book' },
      { id: 'timetable', label: 'Timetable Management', icon: 'calendar' }
    ]
  };

  // Helper to resolve icon
  function renderPillIcon(iconName) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      var map = { grid: 'grid', all: 'grid', book: 'book', classes: 'classes', play: 'play', lessons: 'book', clipboard: 'documents', assignments: 'documents', reports: 'report', audit: 'clock', exams: 'exams', award: 'award', grades: 'grades', person: 'user', students: 'users', teachers: 'teachers', users: 'users', building: 'building', departments: 'departments', campuses: 'mapPin', shield: 'shield', permissions: 'shield', roles: 'shield', approvals: 'checkCircle', calendar: 'calendar', timetable: 'timetable' };
      return window.NGIS.icon(map[iconName] || iconName || 'search', 16);
    }
    const o = (d) => '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>';
    switch (iconName) {
      case 'grid': case 'all':
        return o('<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/>');
      case 'book': case 'classes':
        return o('<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>');
      case 'play': case 'lessons':
        return o('<polygon points="6 4 20 12 6 20 6 4"/>');
      case 'clipboard': case 'assignments': case 'reports': case 'audit': case 'exams':
        return o('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/>');
      case 'award': case 'grades':
        return o('<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89L17 22l-5-3-5 3 1.523-9.11"/>');
      case 'person': case 'students': case 'teachers': case 'users':
        return o('<circle cx="12" cy="8" r="4"/><path d="M5 20a7 7 0 0 1 14 0"/>');
      case 'building': case 'departments': case 'campuses':
        return o('<path d="M22 10v6"/><path d="M2 10l10-5 10 5-10 5-10-5z"/><path d="M6 12v5c0 2 2.7 3 6 3s6-1 6-3v-5"/>');
      case 'shield': case 'permissions': case 'roles': case 'approvals':
        return o('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>');
      case 'calendar': case 'timetable':
        return o('<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>');
      default:
        return o('<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>');
    }
  }

  function renderResultIcon(iconName, icon3dName, isStudentOrTeacher) {
    if (isStudentOrTeacher && icon3dName) {
      const iconUrl = new URL('assets/images/icons-3d/' + icon3dName + '.png', root).href;
      return '<img src="' + iconUrl + '" width="24" height="24" class="ngis-search-3d-icon" alt="" loading="lazy" aria-hidden="true">';
    }
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      return '<span class="ngis-search-svg-icon" aria-hidden="true">' + window.NGIS.icon(iconName || 'search') + '</span>';
    }
    return '<span data-ngis-icon="' + (iconName || 'search') + '" class="ngis-search-svg-icon" aria-hidden="true"></span>';
  }

  // State
  let controller = null;
  let debounceTimer = null;
  let activeRole = 'student';
  let activeCategory = 'all';
  let activeContext = '';
  let selectedItemIndex = -1;
  let currentResults = [];
  let isDesktopOpen = false;
  let isMobileOpen = false;

  // DOM Elements
  let desktopDropdown = null;
  let mobileDropdown = null;

  function resolveRole() {
    if (window.PAGE && window.PAGE.role) {
      const r = String(window.PAGE.role).toLowerCase();
      return r === 'super_admin' ? 'superadmin' : r;
    }
    const path = window.location.pathname.toLowerCase();
    if (path.includes('/pages/admin/')) return 'admin';
    if (path.includes('/pages/principal/')) return 'principal';
    if (path.includes('/pages/teacher/')) return 'teacher';
    if (path.includes('/pages/student/')) return 'student';

    const params = new URLSearchParams(window.location.search);
    const pRole = params.get('portal') || params.get('role');
    if (pRole) return pRole.toLowerCase() === 'super_admin' ? 'superadmin' : pRole.toLowerCase();

    return 'student';
  }

  function resolveContext() {
    const params = new URLSearchParams(window.location.search);
    const dept = params.get('id') || params.get('dept');
    if (dept) return dept.toLowerCase();
    const path = window.location.pathname.split('/').pop().toLowerCase();
    return path.replace('.html', '');
  }

  // Storage
  function getRecentStorageKey() {
    let uid = 'anon';
    try {
      const u = window.NGISAuth ? window.NGISAuth.getUser() : null;
      if (u && u.id) uid = u.id;
      else if (u && u.email) uid = u.email;
      else uid = activeRole;
    } catch (_) {}
    return 'ngis_recent_search_' + uid;
  }

  function getRecentSearches() {
    try {
      const raw = localStorage.getItem(getRecentStorageKey());
      return raw ? JSON.parse(raw) : [];
    } catch (_) {
      return [];
    }
  }

  function saveRecentSearch(query, title, url, icon, icon3d) {
    if (!query && !title) return;
    try {
      const list = getRecentSearches();
      const existing = list.findIndex(item => (item.query && item.query.toLowerCase() === (query || '').toLowerCase()) || (url && item.url === url));
      if (existing !== -1) list.splice(existing, 1);
      list.unshift({
        query: query || title,
        title: title || query,
        url: url || '',
        icon: icon || 'search',
        icon3d: icon3d || '',
        timestamp: Date.now()
      });
      localStorage.setItem(getRecentStorageKey(), JSON.stringify(list.slice(0, 8)));
    } catch (_) {}
  }

  function removeRecentSearch(index) {
    try {
      const list = getRecentSearches();
      list.splice(index, 1);
      localStorage.setItem(getRecentStorageKey(), JSON.stringify(list));
      renderViews();
    } catch (_) {}
  }

  function clearAllRecentSearches() {
    try {
      localStorage.removeItem(getRecentStorageKey());
      renderViews();
    } catch (_) {}
  }

  // HTML Builders for Search Dropdown Content
  function createDropdownStructure(isMobile = false) {
    const prefix = isMobile ? 'ngisMobile' : 'ngis';
    const wrap = document.createElement('div');
    wrap.className = isMobile ? 'ngis-mobile-search-dropdown-content' : 'ngis-search-dropdown';
    wrap.id = isMobile ? 'ngisMobileSearchDropdownContent' : 'ngisSearchDropdown';
    wrap.setAttribute('role', 'region');
    wrap.setAttribute('aria-label', 'Search results');
    if (!isMobile) wrap.style.display = 'none';

    wrap.innerHTML = `
      <!-- Categories Filter Bar ("Search within") -->
      <div class="ngis-search-categories-section">
        <span class="ngis-search-section-label">Search within</span>
        <div class="ngis-search-pills" id="${prefix}SearchPills" role="tablist" aria-label="Search categories"></div>
      </div>

      <!-- Context Notification -->
      <div class="ngis-search-context-banner" id="${prefix}SearchContextBanner" style="display:none;">
        <span class="ngis-search-context-text" id="${prefix}SearchContextText"></span>
        <button type="button" class="ngis-search-context-clear" id="${prefix}SearchContextClear" aria-label="Clear context filter">Show all results</button>
      </div>

      <!-- Content Area -->
      <div class="ngis-search-content-area" id="${prefix}SearchContentArea" role="region" aria-live="polite">
        <div class="ngis-search-results-list" id="${prefix}SearchResultsList"></div>
      </div>

      <!-- Footer with Keyboard Shortcuts & View all -->
      <div class="ngis-search-footer" id="${prefix}SearchFooter">
        <div class="ngis-search-footer-left" id="${prefix}SearchFooterViewAll" style="display:none;">
          <a href="#" class="ngis-search-view-all-link" id="${prefix}SearchViewAllLink">
            <span class="ngis-search-view-all-icon">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
              </svg>
            </span>
            <span class="ngis-search-view-all-text">View all results</span>
            <span class="ngis-search-view-all-arrow">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <polyline points="9 18 15 12 9 6"/>
              </svg>
            </span>
          </a>
        </div>
        <div class="ngis-search-shortcuts" id="${prefix}SearchShortcuts">
          <span class="ngis-search-kbd-hint"><kbd>Esc</kbd> Close</span>
          <span class="ngis-search-kbd-hint"><kbd>↑↓</kbd> Navigate</span>
          <span class="ngis-search-kbd-hint"><kbd>↵</kbd> Select</span>
        </div>
      </div>
    `;

    return wrap;
  }

  // Populate category pills for a container
  function populatePills(container) {
    if (!container) return;
    container.replaceChildren();
    const categories = ROLE_CATEGORIES[activeRole] || ROLE_CATEGORIES.student;

    categories.forEach(cat => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'ngis-search-pill' + (cat.id === activeCategory ? ' is-active' : '');
      btn.dataset.category = cat.id;
      btn.setAttribute('role', 'tab');
      btn.setAttribute('aria-selected', cat.id === activeCategory ? 'true' : 'false');

      const iconSvg = renderPillIcon(cat.icon);
      btn.innerHTML = `<span class="ngis-search-pill-svg" aria-hidden="true">${iconSvg}</span>` +
                      `<span class="ngis-search-pill-label">${cat.label}</span>`;

      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        if (activeCategory === cat.id) return;
        activeCategory = cat.id;

        // Update pills across desktop & mobile
        document.querySelectorAll('.ngis-search-pill').forEach(p => {
          const isActive = p.dataset.category === activeCategory;
          p.classList.toggle('is-active', isActive);
          p.setAttribute('aria-selected', isActive ? 'true' : 'false');
        });

        executeSearch(0);
      });

      container.appendChild(btn);
    });
  }

  // Setup context banner
  function setupContextBanner(banner, textEl, clearEl) {
    if (!banner || !textEl) return;
    if (activeContext && (activeContext === 'khmer' || activeContext === 'math' || activeContext === 'english' || activeContext === 'science' || activeContext === 'social' || activeContext === 'chinese')) {
      const deptNames = {
        khmer: 'Khmer Studies', math: 'Mathematics', english: 'English Language',
        science: 'Science & STEM', social: 'Social Studies', chinese: 'Chinese Language'
      };
      textEl.textContent = 'Prioritizing results for: ' + (deptNames[activeContext] || activeContext);
      banner.style.display = 'flex';
    } else {
      banner.style.display = 'none';
    }

    if (clearEl) {
      clearEl.onclick = (e) => {
        e.stopPropagation();
        activeContext = '';
        document.querySelectorAll('.ngis-search-context-banner').forEach(b => b.style.display = 'none');
        executeSearch(0);
      };
    }
  }

  // Render recent searches into all results lists
  function renderRecentSearches() {
    selectedItemIndex = -1;
    currentResults = [];
    const list = getRecentSearches();

    const lists = document.querySelectorAll('#ngisSearchResultsList, #ngisMobileSearchResultsList');
    const viewAllWraps = document.querySelectorAll('#ngisSearchFooterViewAll, #ngisMobileSearchFooterViewAll');
    const shortcutsWraps = document.querySelectorAll('#ngisSearchShortcuts, #ngisMobileSearchShortcuts');

    viewAllWraps.forEach(v => v.style.display = 'none');
    shortcutsWraps.forEach(s => s.style.display = 'flex');

    let html = '';
    if (!list.length) {
      html = `
        <div class="ngis-search-empty-prompt">
          <p class="ngis-search-empty-title">Type to start searching</p>
          <p class="ngis-search-empty-sub">Find academic classes, lesson materials, assignments, timetables, and reports</p>
        </div>
      `;
    } else {
      html = `
        <div class="ngis-search-recent-head">
          <span class="ngis-search-group-title">Recent Searches</span>
          <button type="button" class="ngis-search-recent-clear-all" data-action="clear-all-recent">Clear all</button>
        </div>
        <div class="ngis-search-items-wrap" role="list">
      `;

      list.forEach((item, idx) => {
        html += `
          <div class="ngis-search-recent-row" data-index="${idx}" role="listitem">
            <button type="button" class="ngis-search-recent-query-btn" data-query="${encodeURIComponent(item.query)}" data-url="${item.url || ''}">
              <span class="ngis-search-recent-clock-icon" aria-hidden="true">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                  <circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/>
                </svg>
              </span>
              <span class="ngis-search-recent-text">${item.query}</span>
            </button>
            <button type="button" class="ngis-search-recent-remove-btn" data-action="remove-recent" data-index="${idx}" aria-label="Remove search ${item.query}">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
              </svg>
            </button>
          </div>
        `;
      });
      html += `</div>`;
    }

    lists.forEach(el => {
      el.innerHTML = html;

      el.querySelectorAll('.ngis-search-recent-query-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
          e.stopPropagation();
          const q = decodeURIComponent(btn.dataset.query || '');
          const targetUrl = btn.dataset.url;
          if (targetUrl && !q) {
            window.location.href = targetUrl;
            return;
          }
          getActiveInput().value = q;
          updateClearBtnState();
          executeSearch(0);
        });
      });

      el.querySelectorAll('[data-action="remove-recent"]').forEach(btn => {
        btn.addEventListener('click', (e) => {
          e.stopPropagation();
          removeRecentSearch(parseInt(btn.dataset.index, 10));
        });
      });

      const clearAllBtn = el.querySelector('[data-action="clear-all-recent"]');
      if (clearAllBtn) {
        clearAllBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          clearAllRecentSearches();
        });
      }
    });
  }

  // Render Search Results into lists
  function renderResults(data) {
    const isStudentOrTeacher = activeRole === 'student' || activeRole === 'teacher';
    const items = data.top_results || [];
    currentResults = items;
    selectedItemIndex = -1;

    const lists = document.querySelectorAll('#ngisSearchResultsList, #ngisMobileSearchResultsList');
    const viewAllWraps = document.querySelectorAll('#ngisSearchFooterViewAll, #ngisMobileSearchFooterViewAll');
    const shortcutsWraps = document.querySelectorAll('#ngisSearchShortcuts, #ngisMobileSearchShortcuts');

    if (!items.length) {
      lists.forEach(el => {
        el.innerHTML = `
          <div class="ngis-search-empty-state">
            <p class="ngis-search-empty-title">No matching results found for "${data.query || ''}"</p>
            <p class="ngis-search-empty-sub">Try searching with a broader keyword, checking your spelling, or selecting "All Results".</p>
          </div>
        `;
      });
      viewAllWraps.forEach(v => v.style.display = 'none');
      shortcutsWraps.forEach(s => s.style.display = 'flex');
      return;
    }

    let html = `
      <div class="ngis-search-group-head">
        <span class="ngis-search-group-title">Top Results</span>
      </div>
      <div class="ngis-search-results-items" role="list">
    `;

    items.forEach((item, idx) => {
      const iconHtml = renderResultIcon(item.icon, item.icon3d, isStudentOrTeacher);
      const url = new URL(item.url, root).href;

      html += `
        <a href="${url}" class="ngis-search-result-row" data-index="${idx}" role="listitem">
          <div class="ngis-search-result-icon-wrap">
            ${iconHtml}
          </div>
          <div class="ngis-search-result-info">
            <div class="ngis-search-result-title">${item.title}</div>
            <div class="ngis-search-result-meta">${item.meta}</div>
          </div>
          <div class="ngis-search-result-arrow" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="9 18 15 12 9 6"/>
            </svg>
          </div>
        </a>
      `;
    });

    html += `</div>`;

    lists.forEach(el => {
      el.innerHTML = html;

      el.querySelectorAll('.ngis-search-result-row').forEach(row => {
        row.addEventListener('click', () => {
          const idx = parseInt(row.dataset.index, 10);
          const item = items[idx];
          if (item) {
            saveRecentSearch(getActiveInput().value.trim(), item.title, item.url, item.icon, item.icon3d);
          }
        });
      });
    });

    // Update footer view-all links
    if (data.query) {
      viewAllWraps.forEach(v => v.style.display = 'block');
      shortcutsWraps.forEach(s => s.style.display = 'none');
      document.querySelectorAll('#ngisSearchViewAllLink, #ngisMobileSearchViewAllLink').forEach(link => {
        const textSpan = link.querySelector('.ngis-search-view-all-text');
        if (textSpan) textSpan.textContent = `View all results for "${data.query}"`;
        link.href = items[0] ? new URL(items[0].url, root).href : '#';
        link.onclick = () => {
          if (items[0]) {
            saveRecentSearch(getActiveInput().value.trim(), items[0].title, items[0].url, items[0].icon, items[0].icon3d);
          }
        };
      });
    } else {
      viewAllWraps.forEach(v => v.style.display = 'none');
      shortcutsWraps.forEach(s => s.style.display = 'flex');
    }
  }

  function getActiveInput() {
    if (window.innerWidth <= 768) {
      return document.getElementById('ngisMobileSearchInput') || document.getElementById('ngisGlobalSearchInput');
    }
    return document.getElementById('ngisGlobalSearchInput');
  }

  function updateClearBtnState() {
    const dInp = document.getElementById('ngisGlobalSearchInput');
    const dClear = document.getElementById('ngisDesktopSearchClear');
    const dKbd = document.getElementById('ngisDesktopSearchKbd');
    if (dInp && dClear) {
      const hasText = !!dInp.value.trim();
      if (window.NGISSearch && typeof window.NGISSearch.sync === 'function') window.NGISSearch.sync(dInp);
      dClear.style.display = hasText ? 'inline-flex' : 'none';
      if (dKbd) dKbd.style.display = hasText ? 'none' : 'inline-flex';
    }

    const mInp = document.getElementById('ngisMobileSearchInput');
    const mClear = document.getElementById('ngisMobileSearchClear');
    if (mInp && mClear) {
      if (window.NGISSearch && typeof window.NGISSearch.sync === 'function') window.NGISSearch.sync(mInp);
      mClear.style.display = mInp.value.trim() ? 'inline-flex' : 'none';
    }
  }

  // Highlight navigation
  function updateHighlightedItem(newIndex) {
    const list = window.innerWidth <= 768
      ? document.querySelector('#ngisMobileSearchResultsList')
      : document.querySelector('#ngisSearchResultsList');
    if (!list) return;

    const rows = list.querySelectorAll('.ngis-search-result-row');
    if (!rows.length) return;

    if (newIndex < 0) newIndex = 0;
    if (newIndex >= rows.length) newIndex = rows.length - 1;

    rows.forEach((r, i) => {
      const isSelected = i === newIndex;
      r.classList.toggle('is-selected', isSelected);
      if (isSelected) {
        r.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
      }
    });

    selectedItemIndex = newIndex;
  }

  // Load search from API
  async function loadSearchResults(signal) {
    const inp = getActiveInput();
    const query = inp ? inp.value.trim() : '';

    if (!query && activeCategory === 'all') {
      renderRecentSearches();
      return;
    }

    const lists = document.querySelectorAll('#ngisSearchResultsList, #ngisMobileSearchResultsList');
    lists.forEach(el => {
      el.innerHTML = `
        <div class="ngis-search-loading-state">
          <div class="ngis-search-spinner" aria-hidden="true"></div>
          <p class="ngis-search-loading-text">Searching academic records…</p>
        </div>
      `;
    });

    try {
      let token = '';
      if (window.NGISAuth && typeof window.NGISAuth.getToken === 'function') {
        token = window.NGISAuth.getToken();
      } else {
        token = 'mock-jwt-token-' + activeRole;
      }

      const searchUrl = new URL(apiEndpoint);
      searchUrl.searchParams.set('q', query);
      searchUrl.searchParams.set('portal', activeRole);
      if (activeCategory && activeCategory !== 'all') {
        searchUrl.searchParams.set('category', activeCategory);
      }
      if (activeContext) {
        searchUrl.searchParams.set('context', activeContext);
      }

      const response = await fetch(searchUrl, {
        signal,
        headers: token ? { 'Authorization': 'Bearer ' + token } : {},
        cache: 'no-store'
      });

      if (signal.aborted) return;
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Search is currently unavailable.');
      }

      renderResults(data);
    } catch (err) {
      if (signal.aborted) return;
      lists.forEach(el => {
        el.innerHTML = `
          <div class="ngis-search-empty-state">
            <p class="ngis-search-empty-title">Unable to load search results</p>
            <p class="ngis-search-empty-sub">${err.message || 'Please check your connection and try again.'}</p>
          </div>
        `;
      });
      document.querySelectorAll('#ngisSearchFooterViewAll, #ngisMobileSearchFooterViewAll').forEach(v => v.style.display = 'none');
      document.querySelectorAll('#ngisSearchShortcuts, #ngisMobileSearchShortcuts').forEach(s => s.style.display = 'flex');
    }
  }

  function executeSearch(delay = 180) {
    clearTimeout(debounceTimer);
    if (controller) controller.abort();
    controller = new AbortController();
    const signal = controller.signal;

    updateClearBtnState();

    const inp = getActiveInput();
    const query = inp ? inp.value.trim() : '';

    if (!query && activeCategory === 'all') {
      renderRecentSearches();
      return;
    }

    debounceTimer = setTimeout(() => loadSearchResults(signal), delay);
  }

  function renderViews() {
    const inp = getActiveInput();
    const query = inp ? inp.value.trim() : '';
    if (!query && activeCategory === 'all') {
      renderRecentSearches();
    } else {
      executeSearch(0);
    }
  }

  // Positioning Desktop Dropdown
  function positionDesktopDropdown() {
    const wrap = document.getElementById('ngisDesktopSearchWrap');
    if (!wrap || !desktopDropdown) return;
    const rect = wrap.getBoundingClientRect();
    const dropdownW = desktopDropdown.offsetWidth || 520;
    const rightEdge = rect.left + dropdownW;
    const maxRight = window.innerWidth - 16;
    if (rightEdge > maxRight) {
      let shift = rightEdge - maxRight;
      if (rect.left - shift < 16) {
        shift = Math.max(0, rect.left - 16);
      }
      desktopDropdown.style.setProperty('left', (-shift) + 'px', 'important');
    } else {
      desktopDropdown.style.setProperty('left', '0px', 'important');
    }
  }

  // Controller Open / Close Functions
  function openDesktopDropdown() {
    if (!desktopDropdown) initDesktopDropdown();
    if (!desktopDropdown) return;

    activeRole = resolveRole();
    activeContext = resolveContext();

    const dInp = document.getElementById('ngisGlobalSearchInput');
    if (dInp) {
      dInp.placeholder = ROLE_PLACEHOLDERS[activeRole] || ROLE_PLACEHOLDERS.student;
    }

    desktopDropdown.style.display = 'flex';
    desktopDropdown.classList.add('is-open');
    isDesktopOpen = true;

    populatePills(document.getElementById('ngisSearchPills'));
    setupContextBanner(
      document.getElementById('ngisSearchContextBanner'),
      document.getElementById('ngisSearchContextText'),
      document.getElementById('ngisSearchContextClear')
    );

    positionDesktopDropdown();
    updateClearBtnState();
    renderViews();
  }

  function closeDesktopDropdown() {
    if (!desktopDropdown) return;
    desktopDropdown.style.display = 'none';
    desktopDropdown.classList.remove('is-open');
    isDesktopOpen = false;
    selectedItemIndex = -1;
  }

  function openMobileSearch() {
    if (!mobileDropdown) initMobileDropdown();
    activeRole = resolveRole();
    activeContext = resolveContext();

    isMobileOpen = true;
    populatePills(document.getElementById('ngisMobileSearchPills'));
    setupContextBanner(
      document.getElementById('ngisMobileSearchContextBanner'),
      document.getElementById('ngisMobileSearchContextText'),
      document.getElementById('ngisMobileSearchContextClear')
    );

    updateClearBtnState();
    renderViews();
  }

  function closeMobileSearch() {
    isMobileOpen = false;
    selectedItemIndex = -1;
  }

  // Initialization
  function initDesktopDropdown() {
    const wrap = document.getElementById('ngisDesktopSearchWrap');
    if (!wrap || desktopDropdown) return;

    desktopDropdown = createDropdownStructure(false);
    wrap.appendChild(desktopDropdown);

    // Bind search input events
    const dInp = document.getElementById('ngisGlobalSearchInput');
    const dClear = document.getElementById('ngisDesktopSearchClear');

    if (dInp) {
      dInp.addEventListener('focus', () => {
        openDesktopDropdown();
      });

      dInp.addEventListener('input', () => {
        executeSearch(180);
      });

      dInp.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown') {
          e.preventDefault();
          if (!isDesktopOpen) openDesktopDropdown();
          updateHighlightedItem(selectedItemIndex + 1);
        } else if (e.key === 'ArrowUp') {
          e.preventDefault();
          if (selectedItemIndex <= 0) {
            selectedItemIndex = -1;
            const rows = desktopDropdown.querySelectorAll('.ngis-search-result-row');
            rows.forEach(r => r.classList.remove('is-selected'));
            dInp.focus();
          } else {
            updateHighlightedItem(selectedItemIndex - 1);
          }
        } else if (e.key === 'Enter') {
          if (selectedItemIndex >= 0 && currentResults[selectedItemIndex]) {
            e.preventDefault();
            const selected = currentResults[selectedItemIndex];
            saveRecentSearch(dInp.value.trim(), selected.title, selected.url, selected.icon, selected.icon3d);
            window.location.href = new URL(selected.url, root).href;
          } else if (currentResults.length > 0) {
            e.preventDefault();
            const first = currentResults[0];
            saveRecentSearch(dInp.value.trim(), first.title, first.url, first.icon, first.icon3d);
            window.location.href = new URL(first.url, root).href;
          }
        } else if (e.key === 'Escape') {
          e.preventDefault();
          closeDesktopDropdown();
        }
      });
    }

    if (dClear) {
      dClear.addEventListener('click', (e) => {
        e.stopPropagation();
        if (dInp) {
          dInp.value = '';
          dInp.focus();
        }
        updateClearBtnState();
        renderRecentSearches();
      });
    }
  }

  function initMobileDropdown() {
    const container = document.getElementById('ngisMobileSearchContent');
    if (!container || mobileDropdown) return;

    mobileDropdown = createDropdownStructure(true);
    container.appendChild(mobileDropdown);

    const mInp = document.getElementById('ngisMobileSearchInput');
    const mClear = document.getElementById('ngisMobileSearchClear');

    if (mInp) {
      mInp.addEventListener('input', () => {
        executeSearch(180);
      });

      mInp.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          if (currentResults.length > 0) {
            e.preventDefault();
            const first = currentResults[0];
            saveRecentSearch(mInp.value.trim(), first.title, first.url, first.icon, first.icon3d);
            window.location.href = new URL(first.url, root).href;
          }
        } else if (e.key === 'Escape') {
          e.preventDefault();
          if (window.closeMobileSearch) window.closeMobileSearch();
          else closeMobileSearch();
        }
      });
    }

    if (mClear) {
      mClear.addEventListener('click', (e) => {
        e.stopPropagation();
        if (mInp) {
          mInp.value = '';
          mInp.focus();
        }
        updateClearBtnState();
        renderRecentSearches();
      });
    }
  }

  // Window resize positioning & outside click dismissal
  window.addEventListener('resize', () => {
    if (isDesktopOpen) positionDesktopDropdown();
  });

  document.addEventListener('click', (e) => {
    if (isDesktopOpen) {
      const wrap = document.getElementById('ngisDesktopSearchWrap');
      if (wrap && !wrap.contains(e.target)) {
        closeDesktopDropdown();
      }
    }
  });

  // Global Ctrl+K / Cmd+K
  document.addEventListener('keydown', (e) => {
    const isK = (e.key === 'k' || e.key === 'K') && (e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey;
    if (isK) {
      e.preventDefault();
      e.stopImmediatePropagation();
      if (window.innerWidth <= 768) {
        const mBtn = document.getElementById('ngisMobileSearchBtn');
        if (mBtn) mBtn.click();
      } else {
        const dInp = document.getElementById('ngisGlobalSearchInput');
        if (isDesktopOpen) {
          closeDesktopDropdown();
        } else {
          if (dInp) dInp.focus();
          openDesktopDropdown();
        }
      }
      return;
    }

    if (isDesktopOpen && e.key === 'Escape') {
      e.preventDefault();
      closeDesktopDropdown();
    }
  }, true);

  // Auto-init on load
  function setup() {
    initDesktopDropdown();
    initMobileDropdown();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', setup);
  } else {
    setup();
  }

  // Expose global interface for navbar
  window.NGISGlobalSearch = {
    open: openDesktopDropdown,
    close: closeDesktopDropdown,
    openMobile: openMobileSearch,
    closeMobile: closeMobileSearch
  };

})();
