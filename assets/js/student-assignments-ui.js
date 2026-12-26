/* ============================================================================
   NGIS-SYSTEM — Student Assignments & Tasks UI Controller (v3.0)
   SPA-safe, idempotent, responsive coursework architecture:
     - 4-tab segmented control: All (default) | To Do | Submitted | Graded
     - Scoped counts & records respecting ?dept=... and ?classId=... parameters
     - Centralized openAssignment(id): To Do/Overdue -> Assignment Details,
       Submitted -> Submission Details (Submission tab), Graded -> Submission
       Details (Feedback tab)
     - Programmatic body-mounted modal (#saModalBackdrop) immune to SPA swaps
     - Directional exit -> swap -> enter tab transitions with rapid-click guard
     - Local DEMO submission workflow (Uploading -> Success/Error) + Preview
   ============================================================================ */
(function (window, document) {
  'use strict';

  var TAB_ORDER = ['all', 'todo', 'submitted', 'graded'];
  var ICON_BASE = '../../assets/images/icons-3d/';

  var state = {
    activeTab: 'all',          // all (default) | todo | submitted | graded
    search: '',
    deptFilter: 'all',
    classFilter: '',
    modalOpen: false,
    modalMode: null,           // details | submit | success | submission | preview
    activeId: null,
    detailTab: 'submission',   // submission | instructions | feedback
    selectedFiles: [],
    comments: '',
    isUploading: false,
    uploadError: null,
    previewFile: null,
    prevModalMode: null,
    prevFocus: null,
    newlySubmittedId: null,
    tabRenderToken: 0,
    submitLock: false
  };

  function getStore() {
    return window.NGIS_STUDENT_ASSIGNMENTS || null;
  }

  function isOnPage() {
    return Boolean(document.getElementById('saPageRoot') && document.getElementById('saContentHost'));
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function reducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function hydrate(el) {
    if (!el || !window.NGIS) return;
    if (typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(el);
    else if (typeof window.NGIS.hydrateIcons === 'function') window.NGIS.hydrateIcons(el);
  }

  function icon3d(file, alt) {
    return '<span class="sa-subj-icon" aria-hidden="true"><img src="' + ICON_BASE + esc(file || 'documents.png') + '" width="30" height="30" class="ngis-3d-icon" alt="' + esc(alt || '') + '" loading="lazy"></span>';
  }

  function iconHtml(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') return window.NGIS.icon(name, size || 18);
    return '<span data-ngis-icon="' + esc(name) + '" data-icon-size="' + (size || 18) + '"></span>';
  }

  function statusPill(st) {
    var extra = st && st.key ? ' sa-pill-' + esc(st.key) : '';
    return '<span class="status-badge ' + esc(st.badge) + extra + '" data-ngis-status-keep="true">' + esc(st.label) + '</span>';
  }

  function announce(text) {
    var el = document.getElementById('saLiveAnnounce');
    if (!el) return;
    el.textContent = '';
    requestAnimationFrame(function () { el.textContent = text; });
  }

  /* ── 1. Academic Scope (Department & Class URL Params) ─────────────────── */
  function readUrlScope() {
    var Store = getStore();
    var params = new URLSearchParams(window.location.search || '');
    var rawDept = params.get('dept') || params.get('department') || 'all';
    var rawClass = params.get('classId') || params.get('class') || '';
    state.deptFilter = Store ? Store.normalizeDeptKey(rawDept) : String(rawDept || 'all').toLowerCase();
    state.classFilter = String(rawClass || '').trim();

    var tabParam = (params.get('tab') || '').toLowerCase();
    if (TAB_ORDER.indexOf(tabParam) !== -1) {
      state.activeTab = tabParam;
    }

    var pill = document.getElementById('saScopePill');
    if (pill && Store) {
      if (state.deptFilter && state.deptFilter !== 'all') {
        pill.textContent = Store.getDepartmentLabel(state.deptFilter);
        pill.hidden = false;
      } else {
        pill.textContent = '';
        pill.hidden = true;
      }
    }
  }

  function currentScope() {
    return { dept: state.deptFilter, classId: state.classFilter };
  }

  function getItemsForTab(tabKey) {
    var Store = getStore();
    if (!Store) return [];
    var scoped = Store.getScoped(currentScope());
    var q = state.search.trim().toLowerCase();
    var items = scoped.filter(function (it) {
      var st = Store.resolveStatus(it);
      if (tabKey !== 'all' && st.tab !== tabKey) return false;
      if (q) {
        var hay = (
          it.title + ' ' +
          it.subject + ' ' +
          (it.teacher || '') + ' ' +
          (it.departmentLabel || '') + ' ' +
          (st.label || '')
        ).toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
    return items;
  }

  /* ── 2. Segmented Control Sync (Self-Healing Indicator) ────────────────── */
  function syncTabBar(immediate) {
    var Store = getStore();
    if (!Store) return;
    var counts = Store.getCounts(currentScope());
    var tabList = document.getElementById('saMainTabs');
    if (!tabList) return;

    var tabs = tabList.querySelectorAll('[data-sa-tab]');
    Array.prototype.forEach.call(tabs, function (btn) {
      var key = btn.getAttribute('data-sa-tab');
      var on = key === state.activeTab;
      btn.classList.toggle('is-active', on);
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-selected', on ? 'true' : 'false');
      var cntEl = btn.querySelector('.sa-tab-count');
      if (cntEl) cntEl.textContent = '(' + (counts[key] != null ? counts[key] : 0) + ')';
    });

    if (window.NGIS_MOTION && typeof window.NGIS_MOTION.initSlidingTabs === 'function') {
      window.NGIS_MOTION.initSlidingTabs(tabList);
      window.NGIS_MOTION.syncSlidingTabs(tabList, Boolean(immediate));
    }
  }

  function syncSearchClear() {
    var clearBtn = document.getElementById('saSearchClearBtn');
    if (clearBtn) clearBtn.hidden = !state.search.trim();
  }

  /* ── 3. Content Renderers (All / To Do / Submitted / Graded) ───────────── */
  function buildContentHtml(tabKey) {
    var Store = getStore();
    var items = getItemsForTab(tabKey);
    if (!items.length) {
      var hasQ = Boolean(state.search.trim());
      var emptyMap = {
        all:       { icon: 'documents',   title: hasQ ? 'No matching assignments.' : 'No assignments available.',       sub: hasQ ? 'Try a different assignment title or subject.' : 'Assignments for this academic scope will appear here.' },
        todo:      { icon: 'checkCircle', title: hasQ ? 'No matching assignments.' : "You're all caught up.",           sub: hasQ ? 'No pending assignments match your search.' : 'All current assignments have been submitted.' },
        submitted: { icon: 'documents',   title: hasQ ? 'No matching assignments.' : 'No submitted assignments yet.',   sub: hasQ ? 'No submitted assignments match your search.' : 'Completed uploads awaiting teacher review will appear here.' },
        graded:    { icon: 'grades',      title: hasQ ? 'No matching assignments.' : 'No graded assignments yet.',      sub: hasQ ? 'No graded assignments match your search.' : 'Published scores and teacher feedback will appear here.' }
      };
      var em = emptyMap[tabKey] || emptyMap.all;
      return (
        '<div class="sa-empty" role="status">' +
          '<span class="sa-empty-icon" data-ngis-icon="' + em.icon + '" data-icon-size="26" aria-hidden="true"></span>' +
          '<h2 class="sa-empty-title">' + esc(em.title) + '</h2>' +
          '<p class="sa-empty-sub">' + esc(em.sub) + '</p>' +
        '</div>'
      );
    }

    /* Stitch design: unified task-card list at every width (template structure),
       preserving all data-action / data-id / data-ngis-row-* hooks. */
    var listId = tabKey === 'all' ? 'saAllList'
      : (tabKey === 'todo' ? 'saTodoGrid'
        : (tabKey === 'submitted' ? 'saSubmittedList' : 'saGradedList'));
    var sectionLabel = tabKey === 'all'
      ? '<h2 class="sa-section-caption">Active &amp; Pending Tasks</h2>'
      : '';
    return sectionLabel + '<div class="sa-task-list" id="' + listId + '" data-ngis-row-limit="10"'
      + ' data-ngis-row-search="#saSearchInput" data-ngis-row-label="assignments">'
      + items.map(function (it) { return renderStitchTaskCard(it, Store); }).join('')
      + '</div>';
  }

  function renderMain(opts) {
    if (!isOnPage()) return;
    opts = opts || {};
    syncTabBar(opts.immediate);
    syncSearchClear();

    var host = document.getElementById('saContentHost');
    if (!host) return;

    var token = ++state.tabRenderToken;
    var tabKey = state.activeTab;
    var animateDir = opts.direction || 0; // -1 left, +1 right, 0 instant

    function paint(dir) {
      if (token !== state.tabRenderToken) return;
      var html = buildContentHtml(tabKey);
      var enterClass = (!dir || reducedMotion())
        ? ''
        : (dir > 0 ? ' is-entering-from-right' : ' is-entering-from-left');

      host.innerHTML = '<div class="sa-stage' + enterClass + '">' + html + '</div>';
      hydrate(host);
      state.newlySubmittedId = null;

      if (enterClass) {
        var stage = host.querySelector('.sa-stage');
        if (stage) {
          void stage.offsetWidth;
          requestAnimationFrame(function () {
            if (token !== state.tabRenderToken) return;
            stage.classList.remove('is-entering-from-right', 'is-entering-from-left');
            stage.classList.add('is-entered');
          });
        }
      }
    }

    if (animateDir && !reducedMotion() && host.firstElementChild) {
      var prevStage = host.querySelector('.sa-stage');
      if (prevStage) {
        prevStage.classList.remove('is-entered');
        prevStage.classList.add(animateDir > 0 ? 'is-exiting-left' : 'is-exiting-right');
        setTimeout(function () { paint(animateDir); }, 125);
        return;
      }
    }
    paint(0);
  }

  /* Stitch task card — exact template structure at every breakpoint.
     Presentation only: preserves every data-action / data-id hook. */
  function renderStitchTaskCard(item, Store) {
    var st = Store.resolveStatus(item);
    var g = item.grade && item.grade.published ? item.grade : null;
    var overdue = st.key === 'overdue';
    var todo = st.tab === 'todo';
    var hint = String(item.timingHint || '');
    var duePillClass = overdue ? ' is-danger'
      : (/tomorrow|due soon|1 day|hrs remaining/i.test(hint) ? ' is-warning' : '');
    var duePillText = overdue ? 'PAST DUE'
      : (/tomorrow/i.test(hint) ? 'DUE TOMORROW'
        : (/hrs remaining/i.test(hint) ? hint.toUpperCase()
          : (/days remaining/i.test(hint) ? hint.toUpperCase() : (todo ? 'UPCOMING' : ''))));
    var badgeHtml = duePillText
      ? '<span class="st-due-pill' + duePillClass + '">' + esc(duePillText) + '</span>'
      : '';
    var subjectHtml = '<span class="st-subject-pill">' + esc(item.subject || '') + '</span>';
    var metaParts = [];
    if (item.dueLabel) metaParts.push('Due ' + esc(item.dueLabel));
    if (item.description) metaParts.push(esc(item.description));
    if (item.weight) metaParts.push('Weight: ' + esc(item.weight));
    if (g) metaParts.push(esc(g.score) + '/' + esc(g.maxScore || 100) + (g.letter ? ' (Grade ' + esc(g.letter) + ')' : ''));
    var rightBadge = todo
      ? (item.weight ? '<span class="st-weight-meta">Weight: ' + esc(item.weight) + '</span>' : '')
      : statusPill(st);
    var resources = '<div class="sa-task-resources">'
      + '<button type="button" class="st-secondary-btn sa-resource-btn" data-action="open-assignment" data-id="' + esc(item.id) + '"><span data-ngis-icon="view" data-icon-size="16" aria-hidden="true"></span>View Instructions</button>'
      + '<button type="button" class="st-secondary-btn sa-resource-btn" data-action="open-assignment" data-id="' + esc(item.id) + '"><span data-ngis-icon="download" data-icon-size="16" aria-hidden="true"></span>Problem Set (PDF)</button>'
      + '</div>';
    var primaryBtn = overdue
      ? ''
      : (todo
        ? '<button type="button" class="st-primary-btn" data-action="open-submit" data-id="' + esc(item.id) + '" data-ngis-label-keep="true"><span data-ngis-icon="upload" data-icon-size="16" aria-hidden="true"></span>Upload Submission</button>'
        : '<button type="button" class="st-primary-btn" data-action="open-assignment" data-id="' + esc(item.id) + '"><span data-ngis-icon="view" data-icon-size="16" aria-hidden="true"></span>'
          + (g ? 'View Feedback' : 'View Submission') + '</button>');
    var alertHtml = overdue
      ? '<div class="sa-task-alert"><span data-ngis-icon="warning" data-icon-size="16" aria-hidden="true"></span>'
        + '<span>Portal remains open for late uploads with faculty approval</span>'
        + '<button type="button" class="st-danger-btn" data-action="open-submit" data-id="' + esc(item.id) + '" data-ngis-label-keep="true">Late Submission</button></div>'
      : '';
    return '<article class="sa-task-card' + (overdue ? ' is-overdue' : '') + '" tabindex="0" role="button"'
      + ' data-action="open-assignment" data-id="' + esc(item.id) + '"'
      + ' aria-label="View details for ' + esc(item.title) + '">'
      + '<div class="sa-task-top"><span class="sa-subj-icon" aria-hidden="true">' + iconHtml('book', 20) + '</span>'
      + '<div class="sa-task-head"><div class="sa-task-badges">' + badgeHtml + subjectHtml + '</div>'
      + '<h2 class="sa-task-title">' + esc(item.title) + '</h2>'
      + '<div class="sa-task-meta"><span data-ngis-icon="clock" data-icon-size="14" aria-hidden="true"></span>' + metaParts.join(' · ') + '</div></div>'
      + rightBadge + '</div>'
      + '<div class="sa-task-foot">' + resources + primaryBtn + '</div>'
      + alertHtml + '</article>';
  }

  /* Tab 1: All (Unified Desktop Table + Mobile Grouped List) */
  function renderAllDesktop(items, Store) {
    var rows = items.map(function (item) {
      var st = Store.resolveStatus(item);
      var g = item.grade && item.grade.published ? item.grade : null;
      var scoreCell = g
        ? '<div class="sa-score-stack"><span class="sa-score-val">' + esc(g.score) + '/' + esc(g.maxScore || 100) + '</span>' + (g.letter ? '<span class="sa-score-letter">Grade ' + esc(g.letter) + '</span>' : '') + '</div>'
        : '<span class="sa-score-dash">—</span>';
      var isFresh = state.newlySubmittedId === item.id;
      var subMeta = esc(item.subject) + (item.weight ? ' · Weight: ' + esc(item.weight) : '');
      return (
        '<tr tabindex="0" role="button" class="' + (isFresh ? 'ngis-ptr-item-enter' : '') + '" data-action="open-assignment" data-id="' + esc(item.id) + '" aria-label="Open ' + esc(item.title) + ' (' + esc(st.label) + ')">' +
          '<td><div class="ngis-id-cell">' + icon3d(item.icon3d, item.subject) + '<div class="ngis-id-meta"><span class="ngis-id-name">' + esc(item.title) + '</span><span class="ngis-id-sub">' + subMeta + '</span></div></div></td>' +
          '<td class="ngis-col-date">' + esc(item.dueLabel) + '</td>' +
          '<td class="ngis-col-status">' + statusPill(st) + '</td>' +
          '<td class="ngis-col-num">' + scoreCell + '</td>' +
          '<td class="ngis-col-actions"><span class="sa-row-chev" data-ngis-icon="chevronRight" data-icon-size="18" aria-hidden="true"></span></td>' +
        '</tr>'
      );
    }).join('');
    return (
      '<div class="sa-desktop-table-wrap">' +
        '<table id="saAllTable" data-ngis-row-limit="10" data-ngis-row-search="#saSearchInput" data-ngis-row-label="assignments">' +
          '<thead><tr><th>Assignment</th><th>Due date</th><th class="ngis-col-status">Status</th><th class="ngis-col-num">Score</th><th class="ngis-col-actions">Action</th></tr></thead>' +
          '<tbody>' + rows + '</tbody>' +
        '</table>' +
      '</div>'
    );
  }

  function renderAllMobile(items, Store) {
    return '<div class="sa-mobile-list" id="saAllList" data-ngis-row-limit="10" data-ngis-row-search="#saSearchInput" data-ngis-row-label="assignments">' + items.map(function (item) {
      var st = Store.resolveStatus(item);
      var g = item.grade && item.grade.published ? item.grade : null;
      var dateHint = st.tab === 'todo'
        ? ('Due ' + (item.dueShort || item.dueLabel))
        : (item.submission ? item.submission.submittedLabel : item.dueShort);
      var isFresh = state.newlySubmittedId === item.id;
      return (
        '<button type="button" class="sa-row-btn' + (isFresh ? ' ngis-ptr-item-enter' : '') + '" data-action="open-assignment" data-id="' + esc(item.id) + '">' +
          icon3d(item.icon3d, item.subject) +
          '<span class="sa-row-main">' +
            '<span class="sa-row-title">' + esc(item.title) + '</span>' +
            '<span class="sa-row-sub">' + esc(item.subject) + ' · ' + esc(dateHint) + '</span>' +
            '<span class="sa-row-meta-line">' +
              (g ? '<span class="sa-row-score">' + esc(g.score) + '/' + esc(g.maxScore || 100) + (g.letter ? ' (' + esc(g.letter) + ')' : '') + '</span>' : '') +
              statusPill(st) +
            '</span>' +
          '</span>' +
          '<span class="sa-row-end"><span class="sa-row-chev" data-ngis-icon="chevronRight" data-icon-size="18" aria-hidden="true"></span></span>' +
        '</button>'
      );
    }).join('') + '</div>';
  }

  /* Tab 2: To Do (Compact Clickable Cards — Single Green Primary Submit Assignment Action) */
  function renderTodoCard(item, Store) {
    var st = Store.resolveStatus(item);
    var overdue = st.key === 'overdue';
    return (
      '<article class="sa-todo-card" tabindex="0" role="button" data-action="open-assignment" data-id="' + esc(item.id) + '" data-assignment-id="' + esc(item.id) + '" aria-label="View details for ' + esc(item.title) + '">' +
        '<div class="sa-todo-top">' +
          icon3d(item.icon3d, item.subject) +
          '<div class="sa-todo-body">' +
            '<h2 class="sa-todo-title">' + esc(item.title) + '</h2>' +
            '<div class="sa-todo-meta">' + esc(item.subject) + (item.weight ? ' · Weight: ' + esc(item.weight) : '') + '</div>' +
          '</div>' +
          (overdue ? statusPill(st) : '') +
        '</div>' +
        '<div class="sa-todo-foot">' +
          '<div class="sa-due-info">' +
            '<span class="sa-due-date">Due ' + esc(item.dueLabel) + '</span>' +
            '<span class="sa-due-hint' + (overdue ? ' is-overdue' : '') + '">' + esc(item.timingHint) + '</span>' +
          '</div>' +
          '<button type="button" class="sa-btn-submit" data-action="open-submit" data-id="' + esc(item.id) + '" data-ngis-label-keep="true">' + (overdue ? 'Submit Late Work' : 'Submit Assignment') + '</button>' +
        '</div>' +
      '</article>'
    );
  }

  /* Tab 3: Submitted (Desktop 4-Column Compact Table + Mobile Grouped List) */
  function renderSubmittedDesktop(items, Store) {
    var rows = items.map(function (item) {
      var st = Store.resolveStatus(item);
      var subTime = item.submission ? item.submission.submittedLabel : '—';
      var isFresh = state.newlySubmittedId === item.id;
      return (
        '<tr tabindex="0" role="button" class="' + (isFresh ? 'ngis-ptr-item-enter' : '') + '" data-action="open-assignment" data-id="' + esc(item.id) + '" aria-label="View submission for ' + esc(item.title) + '">' +
          '<td><div class="ngis-id-cell">' + icon3d(item.icon3d, item.subject) + '<div class="ngis-id-meta"><span class="ngis-id-name">' + esc(item.title) + '</span><span class="ngis-id-sub">' + esc(item.subject) + '</span></div></div></td>' +
          '<td class="ngis-col-date">' + esc(subTime) + '</td>' +
          '<td class="ngis-col-status">' + statusPill(st) + '</td>' +
          '<td class="ngis-col-actions"><span class="sa-row-chev" data-ngis-icon="chevronRight" data-icon-size="18" aria-hidden="true"></span></td>' +
        '</tr>'
      );
    }).join('');
    return (
      '<div class="sa-desktop-table-wrap">' +
        '<table id="saSubmittedTable">' +
          '<thead><tr><th>Assignment</th><th>Submitted on</th><th class="ngis-col-status">Status</th><th class="ngis-col-actions">Action</th></tr></thead>' +
          '<tbody>' + rows + '</tbody>' +
        '</table>' +
      '</div>'
    );
  }

  function renderSubmittedMobile(items, Store) {
    return '<div class="sa-mobile-list" id="saSubmittedList">' + items.map(function (item) {
      var st = Store.resolveStatus(item);
      var subTime = item.submission ? item.submission.submittedLabel : '—';
      var isFresh = state.newlySubmittedId === item.id;
      return (
        '<button type="button" class="sa-row-btn' + (isFresh ? ' ngis-ptr-item-enter' : '') + '" data-action="open-assignment" data-id="' + esc(item.id) + '">' +
          icon3d(item.icon3d, item.subject) +
          '<span class="sa-row-main">' +
            '<span class="sa-row-title">' + esc(item.title) + '</span>' +
            '<span class="sa-row-sub">' + esc(item.subject) + ' · ' + esc(subTime) + '</span>' +
            '<span class="sa-row-meta-line">' + statusPill(st) + '</span>' +
          '</span>' +
          '<span class="sa-row-end"><span class="sa-row-chev" data-ngis-icon="chevronRight" data-icon-size="18" aria-hidden="true"></span></span>' +
        '</button>'
      );
    }).join('') + '</div>';
  }

  /* Tab 4: Graded (Desktop 5-Column Compact Table + Mobile Grouped List) */
  function renderGradedDesktop(items, Store) {
    var rows = items.map(function (item) {
      var st = Store.resolveStatus(item);
      var subTime = item.submission ? item.submission.submittedLabel : '—';
      var g = item.grade || {};
      var scoreText = (g.score != null ? g.score : '—') + '/' + (g.maxScore || 100);
      return (
        '<tr tabindex="0" role="button" data-action="open-assignment" data-id="' + esc(item.id) + '" aria-label="View graded submission for ' + esc(item.title) + '">' +
          '<td><div class="ngis-id-cell">' + icon3d(item.icon3d, item.subject) + '<div class="ngis-id-meta"><span class="ngis-id-name">' + esc(item.title) + '</span><span class="ngis-id-sub">' + esc(item.subject) + '</span></div></div></td>' +
          '<td class="ngis-col-date">' + esc(subTime) + '</td>' +
          '<td class="ngis-col-num"><div class="sa-score-stack"><span class="sa-score-val">' + esc(scoreText) + '</span>' + (g.letter ? '<span class="sa-score-letter">Grade ' + esc(g.letter) + '</span>' : '') + '</div></td>' +
          '<td class="ngis-col-status">' + statusPill(st) + '</td>' +
          '<td class="ngis-col-actions"><span class="sa-row-chev" data-ngis-icon="chevronRight" data-icon-size="18" aria-hidden="true"></span></td>' +
        '</tr>'
      );
    }).join('');
    return (
      '<div class="sa-desktop-table-wrap">' +
        '<table id="saGradedTable">' +
          '<thead><tr><th>Assignment</th><th>Submitted on</th><th class="ngis-col-num">Score</th><th class="ngis-col-status">Status</th><th class="ngis-col-actions">Action</th></tr></thead>' +
          '<tbody>' + rows + '</tbody>' +
        '</table>' +
      '</div>'
    );
  }

  function renderGradedMobile(items, Store) {
    return '<div class="sa-mobile-list" id="saGradedList">' + items.map(function (item) {
      var st = Store.resolveStatus(item);
      var subTime = item.submission ? item.submission.submittedLabel : '—';
      var g = item.grade || {};
      var scoreText = (g.score != null ? g.score : '—') + '/' + (g.maxScore || 100);
      return (
        '<button type="button" class="sa-row-btn" data-action="open-assignment" data-id="' + esc(item.id) + '">' +
          icon3d(item.icon3d, item.subject) +
          '<span class="sa-row-main">' +
            '<span class="sa-row-title">' + esc(item.title) + '</span>' +
            '<span class="sa-row-sub">' + esc(item.subject) + ' · ' + esc(subTime) + '</span>' +
            '<span class="sa-row-meta-line">' +
              '<span class="sa-row-score">' + esc(scoreText) + (g.letter ? ' · Grade ' + esc(g.letter) : '') + '</span>' +
              statusPill(st) +
            '</span>' +
          '</span>' +
          '<span class="sa-row-end"><span class="sa-row-chev" data-ngis-icon="chevronRight" data-icon-size="18" aria-hidden="true"></span></span>' +
        '</button>'
      );
    }).join('') + '</div>';
  }

  /* ── 4. Centralized Contextual Assignment Opener (Requirement 15) ──────── */
  function openAssignment(id) {
    var Store = getStore();
    if (!Store || !id) return;
    var item = Store.getById(id);
    if (!item) return;
    var st = Store.resolveStatus(item);
    if (st.key === 'graded') {
      openModalShell('submission', item.id, { detailTab: 'feedback' });
    } else if (st.key === 'submitted') {
      openModalShell('submission', item.id, { detailTab: 'submission' });
    } else {
      openModalShell('details', item.id);
    }
  }

  /* ── 5. Programmatic Body-Mounted Modal / Mobile Bottom Sheet ──────────── */
  function ensureModalShell() {
    var backdrop = document.getElementById('saModalBackdrop');
    var panel = document.getElementById('saModalPanel');
    if (backdrop && panel) {
      if (backdrop.parentNode !== document.body) {
        document.body.appendChild(backdrop);
      }
      return { backdrop: backdrop, panel: panel };
    }
    backdrop = document.createElement('div');
    backdrop.id = 'saModalBackdrop';
    backdrop.className = 'sa-modal-backdrop';
    backdrop.setAttribute('role', 'dialog');
    backdrop.setAttribute('aria-modal', 'true');
    backdrop.setAttribute('aria-hidden', 'true');
    backdrop.setAttribute('hidden', '');

    panel = document.createElement('div');
    panel.id = 'saModalPanel';
    panel.className = 'sa-modal-panel';
    backdrop.appendChild(panel);
    document.body.appendChild(backdrop);
    return { backdrop: backdrop, panel: panel };
  }

  function openModalShell(mode, itemId, opts) {
    opts = opts || {};
    var shell = ensureModalShell();
    var backdrop = shell.backdrop;
    var panel = shell.panel;

    if (!state.modalOpen) {
      state.prevFocus = document.activeElement;
    }
    state.modalOpen = true;
    state.modalMode = mode;
    state.activeId = itemId || state.activeId;
    if (opts.detailTab) state.detailTab = opts.detailTab;

    panel.classList.toggle('is-compact', mode === 'success');
    renderModalContent();

    document.body.classList.add('ngis-sheet-open');
    backdrop.classList.remove('hidden');
    backdrop.style.display = '';
    backdrop.removeAttribute('hidden');
    backdrop.setAttribute('aria-hidden', 'false');
    requestAnimationFrame(function () {
      backdrop.classList.add('is-open');
      var focusTarget = panel.querySelector('[data-sa-autofocus], button, input, textarea');
      if (focusTarget && typeof focusTarget.focus === 'function') {
        try { focusTarget.focus({ preventScroll: true }); } catch (_) {}
      }
    });
  }

  function closeModalShell(force, afterClose) {
    if (!state.modalOpen) {
      if (typeof afterClose === 'function') afterClose();
      return;
    }
    if (!force && state.modalMode === 'submit' && state.isUploading) return;
    if (!force && state.modalMode === 'submit' && (state.selectedFiles.length > 0 || state.comments.trim().length > 0)) {
      if (!window.confirm('Discard your selected files and unsaved submission?')) return;
    }

    var backdrop = document.getElementById('saModalBackdrop');
    state.modalOpen = false;
    if (backdrop) {
      backdrop.classList.remove('is-open');
      backdrop.setAttribute('aria-hidden', 'true');
    }
    document.body.classList.remove('ngis-sheet-open');

    setTimeout(function () {
      if (!state.modalOpen && backdrop) backdrop.setAttribute('hidden', '');
      if (typeof afterClose === 'function') {
        afterClose();
      } else if (state.prevFocus && typeof state.prevFocus.focus === 'function' && state.prevFocus.isConnected) {
        try { state.prevFocus.focus({ preventScroll: true }); } catch (_) {}
      }
    }, reducedMotion() ? 0 : 220);
  }

  function transitionToModal(nextMode, itemId, opts) {
    closeModalShell(true, function () {
      openModalShell(nextMode, itemId, opts);
    });
  }

  /* ── 6. Modal Views (Details, Submit, Success, Submission Details, Preview) */
  function renderModalContent() {
    var Store = getStore();
    var panel = document.getElementById('saModalPanel');
    if (!panel || !Store) return;
    var item = Store.getById(state.activeId);

    if (state.modalMode === 'preview' && state.previewFile) {
      renderPreviewModal(panel, state.previewFile);
    } else if (!item) {
      closeModalShell(true);
      return;
    } else if (state.modalMode === 'details') {
      renderPendingDetailsModal(panel, item, Store);
    } else if (state.modalMode === 'submit') {
      renderSubmitModal(panel, item, Store);
    } else if (state.modalMode === 'success') {
      renderSuccessModal(panel, item);
    } else if (state.modalMode === 'submission') {
      renderSubmissionDetailsModal(panel, item, Store);
    }

    hydrate(panel);
    var innerTabs = panel.querySelector('[data-ngis-sliding-tabs]');
    if (innerTabs && window.NGIS_MOTION && typeof window.NGIS_MOTION.initSlidingTabs === 'function') {
      requestAnimationFrame(function () {
        window.NGIS_MOTION.initSlidingTabs(innerTabs);
        window.NGIS_MOTION.syncSlidingTabs(innerTabs, true);
      });
    }
  }

  function renderFileRow(f, opts) {
    opts = opts || {};
    var actions = '';
    if (opts.onPreview) {
      actions += '<button type="button" class="sa-icon-action" data-action="preview-file" data-file-source="' + esc(opts.source || 'submission') + '" data-file-id="' + esc(f.id) + '" aria-label="Preview ' + esc(f.name) + '" title="Preview file"><span data-ngis-icon="view" data-icon-size="16"></span></button>';
    }
    if (opts.onDownload) {
      actions += '<button type="button" class="sa-icon-action" data-action="download-file" data-file-name="' + esc(f.name) + '" aria-label="Download ' + esc(f.name) + '" title="Download file"><span data-ngis-icon="download" data-icon-size="16"></span></button>';
    }
    if (opts.onReplace) {
      actions += '<button type="button" class="sa-icon-action" data-action="replace-file" data-file-idx="' + opts.index + '" aria-label="Replace ' + esc(f.name) + '">Replace</button>';
    }
    if (opts.onRemove) {
      actions += '<button type="button" class="sa-icon-action is-danger" data-action="remove-file" data-file-idx="' + opts.index + '" aria-label="Remove ' + esc(f.name) + '">Remove</button>';
    }
    return (
      '<div class="sa-file-row">' +
        '<span class="sa-file-ico" data-ngis-icon="documents" data-icon-size="18" aria-hidden="true"></span>' +
        '<div class="sa-file-info">' +
          '<span class="sa-file-name" title="' + esc(f.name) + '">' + esc(f.name) + '</span>' +
          '<span class="sa-file-meta">' + esc((f.format || 'FILE') + ' · ' + (f.size || '')) + '</span>' +
        '</div>' +
        (actions ? '<div class="sa-file-actions">' + actions + '</div>' : '') +
      '</div>'
    );
  }

  function renderInstructionsSections(item) {
    var reqs = (item.requirements || []).map(function (r) { return '<li>' + esc(r) + '</li>'; }).join('');
    var resHtml = (item.resources || []).map(function (r) {
      return renderFileRow(r, { onPreview: true, onDownload: true, source: 'resource' });
    }).join('');
    return (
      '<div>' +
        '<h3 class="sa-sec-label">Instructions</h3>' +
        '<p class="sa-desc-text">' + esc(item.description) + '</p>' +
      '</div>' +
      (reqs ? '<div><h3 class="sa-sec-label">Requirements</h3><ul class="sa-req-list">' + reqs + '</ul></div>' : '') +
      '<div class="ngis-grouped-list">' +
        '<div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Due date</span></span><span class="ngis-grouped-trailing"><span class="ngis-grouped-value">' + esc(item.dueLabel) + '</span></span></div>' +
        (item.weight ? '<div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Weight</span></span><span class="ngis-grouped-trailing"><span class="ngis-grouped-value">' + esc(item.weight) + '</span></span></div>' : '') +
        (item.teacher ? '<div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Teacher</span></span><span class="ngis-grouped-trailing"><span class="ngis-grouped-value">' + esc(item.teacher) + '</span></span></div>' : '') +
      '</div>' +
      (item.rubric ? '<div><h3 class="sa-sec-label">Rubric</h3><p class="sa-desc-text">' + esc(item.rubric) + '</p></div>' : '') +
      (resHtml ? '<div><h3 class="sa-sec-label">Supporting Resources</h3><div class="sa-file-list">' + resHtml + '</div></div>' : '')
    );
  }

  /* Mode 1: Assignment Details (Before Submission) */
  function renderPendingDetailsModal(panel, item, Store) {
    var st = Store.resolveStatus(item);
    var overdue = st.key === 'overdue';
    panel.innerHTML =
      '<div class="sa-sheet-handle" aria-hidden="true"><span></span></div>' +
      '<div class="sa-modal-head">' +
        '<div class="sa-modal-head-info">' +
          icon3d(item.icon3d, item.subject) +
          '<div style="min-width:0;flex:1;">' +
            '<h2 class="sa-modal-title">' + esc(item.title) + '</h2>' +
            '<div class="sa-modal-meta-row">' +
              statusPill(st) +
              '<span>' + esc(item.subject) + (item.weight ? ' · Weight: ' + esc(item.weight) : '') + '</span>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<button type="button" class="sa-modal-close" data-action="close-modal" aria-label="Close"><span data-ngis-icon="close" data-icon-size="18"></span></button>' +
      '</div>' +
      '<div class="sa-modal-body">' + renderInstructionsSections(item) + '</div>' +
      '<div class="sa-modal-foot">' +
        '<button type="button" class="btn-secondary" data-action="close-modal" style="min-height:44px;padding:0 16px;">Close</button>' +
        '<button type="button" class="btn-primary" data-sa-autofocus data-action="go-submit" data-id="' + esc(item.id) + '" data-ngis-label-keep="true" style="min-height:44px;padding:0 18px;">' + (overdue ? 'Submit Late Work' : 'Submit Assignment') + '</button>' +
      '</div>';
  }

  /* Mode 2: Submission Upload Form */
  function renderSubmitModal(panel, item, Store) {
    var hasFiles = state.selectedFiles.length > 0;
    var canAddMore = state.selectedFiles.length < (item.maxFiles || 2);

    var filesBlock = hasFiles
      ? '<div class="sa-file-list">' +
          state.selectedFiles.map(function (f, i) {
            return renderFileRow(f, { onReplace: !state.isUploading, onRemove: !state.isUploading, index: i });
          }).join('') +
        '</div>' +
        (canAddMore && !state.isUploading
          ? '<div style="margin-top:8px;"><button type="button" class="sa-icon-action" id="saAddMoreFileBtn"><span data-ngis-icon="add" data-icon-size="14"></span>Add Another File</button></div>'
          : '')
      : '<div class="sa-dropzone" id="saDropzone" tabindex="0" role="button" aria-label="Choose file to upload">' +
          '<span class="sa-dropzone-ico" data-ngis-icon="upload" data-icon-size="24" aria-hidden="true"></span>' +
          '<span class="sa-dropzone-title">Drop your file here or tap to browse</span>' +
          '<span class="sa-dropzone-sub">PDF, DOCX, PPTX, XLSX, PNG, JPG · Max 25 MB</span>' +
        '</div>';

    var progHtml = state.isUploading
      ? '<div class="sa-upload-progress" role="status" aria-live="polite">' +
          '<div style="display:flex;justify-content:space-between;font-size:13px;color:#1E2923;"><span>Uploading submission…</span><span id="saUploadProgPct">0%</span></div>' +
          '<div class="sa-progress-track"><div class="sa-progress-fill" id="saUploadProgBar"></div></div>' +
        '</div>'
      : '';

    var errHtml = state.uploadError
      ? '<div class="sa-upload-error" role="alert"><span data-ngis-icon="warning" data-icon-size="16" aria-hidden="true"></span><span>' + esc(state.uploadError) + '</span></div>'
      : '';

    panel.innerHTML =
      '<div class="sa-sheet-handle" aria-hidden="true"><span></span></div>' +
      '<div class="sa-modal-head">' +
        '<div class="sa-modal-head-info">' +
          icon3d(item.icon3d, item.subject) +
          '<div style="min-width:0;flex:1;">' +
            '<h2 class="sa-modal-title">' + esc(item.title) + '</h2>' +
            '<div class="sa-modal-meta-row"><span>' + esc(item.subject) + ' · Due ' + esc(item.dueLabel) + '</span></div>' +
          '</div>' +
        '</div>' +
        '<button type="button" class="sa-modal-close" data-action="close-modal" aria-label="Close"' + (state.isUploading ? ' disabled' : '') + '><span data-ngis-icon="close" data-icon-size="18"></span></button>' +
      '</div>' +
      '<div class="sa-modal-body">' +
        '<input type="file" id="saFileInput" accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.png,.jpg,.jpeg,.zip" hidden>' +
        '<div>' +
          '<h3 class="sa-sec-label">Upload Files</h3>' +
          filesBlock +
        '</div>' +
        '<div>' +
          '<label class="sa-sec-label" for="saCommentInput" style="display:block;">Comments (optional)</label>' +
          '<textarea id="saCommentInput" class="sa-textarea" placeholder="Add a short note for your teacher…" ' + (state.isUploading ? 'disabled' : '') + '>' + esc(state.comments) + '</textarea>' +
        '</div>' +
        progHtml +
        errHtml +
      '</div>' +
      '<div class="sa-modal-foot">' +
        '<button type="button" class="btn-secondary" data-action="close-modal"' + (state.isUploading ? ' disabled' : '') + ' style="min-height:44px;padding:0 16px;">Cancel</button>' +
        '<button type="button" class="btn-primary" id="saConfirmSubmitBtn" data-action="do-submit" data-ngis-label-keep="true"' + (!hasFiles || state.isUploading ? ' disabled' : '') + ' style="min-height:44px;padding:0 18px;">' + (state.isUploading ? 'Uploading…' : 'Submit Assignment') + '</button>' +
      '</div>';

    var fileInput = panel.querySelector('#saFileInput');
    var dz = panel.querySelector('#saDropzone');
    var addMoreBtn = panel.querySelector('#saAddMoreFileBtn');
    var commentEl = panel.querySelector('#saCommentInput');
    var replaceIdx = -1;

    function triggerPick(idx) {
      replaceIdx = typeof idx === 'number' ? idx : -1;
      if (fileInput) { fileInput.value = ''; fileInput.click(); }
    }
    panel._triggerFilePick = triggerPick;

    function acceptFileList(fileList) {
      if (!fileList || !fileList.length) return;
      var f = fileList[0];
      var ext = (String(f.name || '').split('.').pop() || 'FILE').toUpperCase();
      var entry = {
        id: 'sel-' + Date.now() + '-' + Math.random().toString(36).slice(2, 6),
        name: f.name,
        format: ext,
        size: Store.formatBytes(f.size || 1048576)
      };
      state.uploadError = null;
      if (replaceIdx >= 0 && replaceIdx < state.selectedFiles.length) {
        state.selectedFiles[replaceIdx] = entry;
      } else {
        state.selectedFiles.push(entry);
      }
      replaceIdx = -1;
      renderModalContent();
    }

    if (fileInput) {
      fileInput.addEventListener('change', function () { acceptFileList(fileInput.files); });
    }
    if (dz) {
      dz.addEventListener('click', function () { triggerPick(-1); });
      dz.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); triggerPick(-1); }
      });
      dz.addEventListener('dragover', function (e) { e.preventDefault(); dz.classList.add('is-dragover'); });
      dz.addEventListener('dragleave', function () { dz.classList.remove('is-dragover'); });
      dz.addEventListener('drop', function (e) {
        e.preventDefault();
        dz.classList.remove('is-dragover');
        if (e.dataTransfer && e.dataTransfer.files) acceptFileList(e.dataTransfer.files);
      });
    }
    if (addMoreBtn) {
      addMoreBtn.addEventListener('click', function () { triggerPick(-1); });
    }
    if (commentEl) {
      commentEl.addEventListener('input', function () { state.comments = commentEl.value; });
    }
  }

  function runSimulatedUpload() {
    var Store = getStore();
    if (!Store || state.submitLock || state.isUploading) return;
    var item = Store.getById(state.activeId);
    if (!item || !state.selectedFiles.length) return;

    state.submitLock = true;
    state.isUploading = true;
    state.uploadError = null;
    renderModalContent();

    var pct = 0;
    var rm = reducedMotion();
    var step = rm ? 100 : 25;
    var timer = setInterval(function () {
      pct = Math.min(100, pct + step);
      var bar = document.getElementById('saUploadProgBar');
      var lbl = document.getElementById('saUploadProgPct');
      if (bar) bar.style.width = pct + '%';
      if (lbl) lbl.textContent = pct + '%';

      if (pct >= 100) {
        clearInterval(timer);
        setTimeout(function () {
          state.isUploading = false;
          state.submitLock = false;
          if (window.__NGIS_SIMULATE_SUBMIT_FAIL) {
            state.uploadError = 'Upload could not be saved. Your attached file and comments are preserved—please try again.';
            renderModalContent();
            announce('Assignment upload failed. Please try again.');
            return;
          }
          Store.saveSubmission(item.id, state.selectedFiles, state.comments);
          state.selectedFiles = [];
          state.comments = '';
          state.newlySubmittedId = item.id;
          renderMain({ immediate: true });
          window.dispatchEvent(new CustomEvent('ngis:student-assignments-changed'));
          announce('Assignment submitted successfully.');
          transitionToModal('success', item.id);
        }, rm ? 20 : 160);
      }
    }, rm ? 10 : 70);
  }

  /* Mode 3: Assignment Submitted Confirmation Popup */
  function renderSuccessModal(panel, item) {
    var sub = item.submission || {};
    var firstFile = (sub.files && sub.files[0]) || { name: 'Submission.pdf', size: '1.0 MB' };
    var extraCount = sub.files && sub.files.length > 1 ? ' (+' + (sub.files.length - 1) + ' more)' : '';

    panel.innerHTML =
      '<div class="sa-sheet-handle" aria-hidden="true"><span></span></div>' +
      '<div style="display:flex;justify-content:flex-end;padding:12px 16px 0;">' +
        '<button type="button" class="sa-modal-close" data-action="done-success" aria-label="Close"><span data-ngis-icon="close" data-icon-size="18"></span></button>' +
      '</div>' +
      '<div class="sa-modal-body" style="padding-top:0;">' +
        '<div class="sa-success-wrap">' +
          '<div class="sa-check-circle" aria-hidden="true">' +
            '<svg data-icon-preserve-fill="true" viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#176B45" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' +
              '<path d="M5 13l4 4L19 7"></path>' +
            '</svg>' +
          '</div>' +
          '<h2 class="sa-modal-title" style="font-size:19px !important;">Assignment Submitted!</h2>' +
          '<p style="margin:0;font-size:13.5px;color:#64746A;">Your work has been recorded and is ready for review.</p>' +
        '</div>' +
        '<div class="ngis-grouped-list">' +
          '<div class="ngis-grouped-row">' +
            '<span class="ngis-grouped-icon" style="color:#176B45;" data-ngis-icon="documents" data-icon-size="18" aria-hidden="true"></span>' +
            '<div class="ngis-grouped-body">' +
              '<span class="ngis-grouped-title">' + esc(firstFile.name + extraCount) + '</span>' +
              '<span class="ngis-grouped-sub">' + esc(firstFile.size) + ' · Submitted ' + esc(sub.submittedLabel || '') + '</span>' +
            '</div>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div class="sa-modal-foot">' +
        '<button type="button" class="btn-secondary" data-action="done-success" style="min-height:44px;padding:0 16px;">Done</button>' +
        '<button type="button" class="btn-primary" data-sa-autofocus data-action="view-submitted-from-success" data-id="' + esc(item.id) + '" style="min-height:44px;padding:0 18px;">View Submission</button>' +
      '</div>';
  }

  /* Mode 4: Complete Submission Details Popup (Submission | Instructions | Feedback) */
  function renderSubmissionDetailsModal(panel, item, Store) {
    var st = Store.resolveStatus(item);
    var sub = item.submission || { files: [], submittedLabel: '—', submittedDate: '—', submittedTime: '', timing: '', comments: '' };
    var g = item.grade && item.grade.published ? item.grade : null;

    var tabContent = '';
    if (state.detailTab === 'submission') {
      var filesHtml = (sub.files || []).map(function (f) {
        return renderFileRow(f, { onPreview: true, onDownload: true, source: 'submission' });
      }).join('');
      var commentHtml = sub.comments
        ? '<div><h3 class="sa-sec-label">Student Comments</h3><div class="sa-feedback-box">' + esc(sub.comments) + '</div></div>'
        : '';
      var awaitHtml = !g
        ? '<div class="sa-await-box">' +
            '<span data-ngis-icon="checkCircle" data-icon-size="18" aria-hidden="true"></span>' +
            '<span>Your work has been submitted and is awaiting teacher review.</span>' +
          '</div>'
        : '';

      tabContent =
        '<div>' +
          '<h3 class="sa-sec-label">Your Submission</h3>' +
          '<div class="sa-file-list">' + filesHtml + '</div>' +
        '</div>' +
        '<div class="ngis-grouped-list">' +
          '<div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Submission date</span></span><span class="ngis-grouped-trailing"><span class="ngis-grouped-value">' + esc(sub.submittedDate || sub.submittedLabel || '—') + '</span></span></div>' +
          (sub.submittedTime ? '<div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Submission time</span></span><span class="ngis-grouped-trailing"><span class="ngis-grouped-value">' + esc(sub.submittedTime) + '</span></span></div>' : '') +
          '<div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Status</span></span><span class="ngis-grouped-trailing">' + statusPill(st) + '</span></div>' +
          (sub.timing ? '<div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Submission timing</span></span><span class="ngis-grouped-trailing"><span class="ngis-grouped-value">' + esc(sub.timing) + '</span></span></div>' : '') +
        '</div>' +
        commentHtml +
        awaitHtml;
    } else if (state.detailTab === 'instructions') {
      tabContent = renderInstructionsSections(item);
    } else {
      if (!g) {
        tabContent =
          '<div class="sa-empty" style="border:none;padding:28px 12px;">' +
            '<span class="sa-empty-icon" data-ngis-icon="clock" data-icon-size="26" aria-hidden="true"></span>' +
            '<h3 class="sa-empty-title">Awaiting Feedback</h3>' +
            '<p class="sa-empty-sub">Your teacher has not published a grade or feedback yet.</p>' +
          '</div>';
      } else {
        tabContent =
          '<div class="sa-score-card">' +
            '<div>' +
              '<div class="sa-sec-label" style="margin-bottom:4px !important;">Score</div>' +
              '<div class="sa-score-num">' + esc(g.score) + '<span class="sa-score-max">/' + esc(g.maxScore || 100) + '</span></div>' +
            '</div>' +
            '<div style="text-align:right;display:flex;flex-direction:column;align-items:flex-end;gap:6px;">' +
              (g.letter ? '<span class="sa-grade-chip">Grade ' + esc(g.letter) + '</span>' : '') +
              (g.gradedDate ? '<div style="font-size:12px;color:#64746A;">Graded ' + esc(g.gradedDate) + '</div>' : '') +
            '</div>' +
          '</div>' +
          '<div>' +
            '<h3 class="sa-sec-label">Teacher Feedback</h3>' +
            '<div class="sa-feedback-box">' + esc(g.feedback || 'No written comments provided.') + '</div>' +
          '</div>' +
          (g.teacher
            ? '<div class="ngis-grouped-list"><div class="ngis-grouped-row"><span class="ngis-grouped-body"><span class="ngis-grouped-sub">Graded by</span></span><span class="ngis-grouped-trailing"><span class="ngis-grouped-value">' + esc(g.teacher) + '</span></span></div></div>'
            : '');
      }
    }

    var resubmitBtn = (!g && item.allowResubmit)
      ? '<button type="button" class="btn-secondary" data-action="go-submit" data-id="' + esc(item.id) + '" style="min-height:44px;padding:0 16px;">Resubmit</button>'
      : '';

    panel.innerHTML =
      '<div class="sa-sheet-handle" aria-hidden="true"><span></span></div>' +
      '<div class="sa-modal-head">' +
        '<div class="sa-modal-head-info">' +
          icon3d(item.icon3d, item.subject) +
          '<div style="min-width:0;flex:1;">' +
            '<h2 class="sa-modal-title">' + esc(item.title) + '</h2>' +
            '<div class="sa-modal-meta-row">' +
              statusPill(st) +
              '<span>' + esc(item.subject) + (item.weight ? ' · Weight: ' + esc(item.weight) : '') + '</span>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<button type="button" class="sa-modal-close" data-action="close-modal" aria-label="Close"><span data-ngis-icon="close" data-icon-size="18"></span></button>' +
      '</div>' +
      '<div class="sa-modal-tabs-wrap">' +
        '<div class="sa-tabs" role="tablist" aria-label="Submission details sections" data-ngis-sliding-tabs>' +
          '<button type="button" class="sa-tab-btn' + (state.detailTab === 'submission' ? ' is-active' : '') + '" role="tab" aria-selected="' + (state.detailTab === 'submission') + '" data-detail-tab="submission">Submission</button>' +
          '<button type="button" class="sa-tab-btn' + (state.detailTab === 'instructions' ? ' is-active' : '') + '" role="tab" aria-selected="' + (state.detailTab === 'instructions') + '" data-detail-tab="instructions">Instructions</button>' +
          '<button type="button" class="sa-tab-btn' + (state.detailTab === 'feedback' ? ' is-active' : '') + '" role="tab" aria-selected="' + (state.detailTab === 'feedback') + '" data-detail-tab="feedback">Feedback</button>' +
        '</div>' +
      '</div>' +
      '<div class="sa-modal-body" id="saSubmissionBody">' + tabContent + '</div>' +
      '<div class="sa-modal-foot">' +
        resubmitBtn +
        '<button type="button" class="btn-primary" data-sa-autofocus data-action="close-modal" style="min-height:44px;padding:0 20px;">Close</button>' +
      '</div>';
  }

  /* Mode 5: Local File Preview */
  function renderPreviewModal(panel, file) {
    panel.innerHTML =
      '<div class="sa-sheet-handle" aria-hidden="true"><span></span></div>' +
      '<div class="sa-modal-head">' +
        '<div class="sa-modal-head-info">' +
          '<span class="sa-file-ico" data-ngis-icon="documents" data-icon-size="22" aria-hidden="true"></span>' +
          '<div style="min-width:0;flex:1;">' +
            '<h2 class="sa-modal-title">' + esc(file.name) + '</h2>' +
            '<div class="sa-modal-meta-row"><span>' + esc((file.format || 'Document') + ' · ' + (file.size || '')) + '</span></div>' +
          '</div>' +
        '</div>' +
        '<button type="button" class="sa-modal-close" data-action="back-from-preview" aria-label="Back"><span data-ngis-icon="close" data-icon-size="18"></span></button>' +
      '</div>' +
      '<div class="sa-modal-body">' +
        '<div class="sa-preview-doc">' + esc(file.previewText || ('Local preview for ' + file.name + '.')) + '</div>' +
      '</div>' +
      '<div class="sa-modal-foot">' +
        '<button type="button" class="btn-secondary" data-action="download-file" data-file-name="' + esc(file.name) + '" style="min-height:44px;padding:0 16px;">Download</button>' +
        '<button type="button" class="btn-primary" data-sa-autofocus data-action="back-from-preview" style="min-height:44px;padding:0 18px;">Back to Details</button>' +
      '</div>';
  }

  function triggerLocalDownload(fileName) {
    var blob = new Blob(['NGIS DEMO local file: ' + fileName + '\n'], { type: 'text/plain;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = fileName || 'document.txt';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 500);
    if (window.toast) window.toast('Downloaded ' + fileName, 'info');
  }

  /* ── 7. Single Guarded Event Delegation (Zero Duplicate Listeners) ─────── */
  function switchTab(nextTab) {
    if (TAB_ORDER.indexOf(nextTab) === -1) return;
    var domBtn = document.querySelector('#saMainTabs [data-sa-tab="' + nextTab + '"]');
    var domAlreadyActive = Boolean(domBtn && domBtn.getAttribute('aria-selected') === 'true');
    if (nextTab === state.activeTab && domAlreadyActive) return;
    var prevIdx = TAB_ORDER.indexOf(state.activeTab);
    var nextIdx = TAB_ORDER.indexOf(nextTab);
    state.activeTab = nextTab;
    renderMain({ direction: nextIdx > prevIdx ? 1 : -1 });
  }

  function handleClick(e) {
    if (!isOnPage() && !state.modalOpen) return;

    var tabBtn = e.target.closest('#saMainTabs [data-sa-tab]');
    if (tabBtn) {
      switchTab(tabBtn.getAttribute('data-sa-tab'));
      return;
    }

    var detailTabBtn = e.target.closest('#saModalPanel [data-detail-tab]');
    if (detailTabBtn) {
      var nextDetail = detailTabBtn.getAttribute('data-detail-tab');
      if (nextDetail !== state.detailTab) {
        state.detailTab = nextDetail;
        renderModalContent();
      }
      return;
    }

    if (e.target && e.target.id === 'saModalBackdrop') {
      closeModalShell(false);
      return;
    }

    var clearBtn = e.target.closest('#saSearchClearBtn');
    if (clearBtn) {
      var inp = document.getElementById('saSearchInput');
      state.search = '';
      if (inp) { inp.value = ''; inp.focus(); }
      renderMain({ immediate: true });
      return;
    }

    var actEl = e.target.closest('[data-action]');
    if (!actEl) return;

    var action = actEl.getAttribute('data-action');
    var id = actEl.getAttribute('data-id') || state.activeId;

    if (action === 'open-assignment') {
      openAssignment(id);
    } else if (action === 'open-submit' || action === 'go-submit') {
      e.stopPropagation();
      state.selectedFiles = [];
      state.comments = '';
      state.uploadError = null;
      if (state.modalOpen) transitionToModal('submit', id);
      else openModalShell('submit', id);
    } else if (action === 'open-submission') {
      openModalShell('submission', id, { detailTab: 'submission' });
    } else if (action === 'close-modal' || action === 'sa-close-modal') {
      e.stopPropagation();
      closeModalShell(false);
    } else if (action === 'done-success') {
      state.activeTab = 'submitted';
      renderMain({ immediate: true });
      closeModalShell(true);
    } else if (action === 'view-submitted-from-success') {
      state.activeTab = 'submitted';
      renderMain({ immediate: true });
      transitionToModal('submission', id, { detailTab: 'submission' });
    } else if (action === 'do-submit') {
      runSimulatedUpload();
    } else if (action === 'replace-file') {
      var panel = document.getElementById('saModalPanel');
      if (panel && panel._triggerFilePick) panel._triggerFilePick(parseInt(actEl.getAttribute('data-file-idx'), 10));
    } else if (action === 'remove-file') {
      var idx = parseInt(actEl.getAttribute('data-file-idx'), 10);
      if (!isNaN(idx)) state.selectedFiles.splice(idx, 1);
      renderModalContent();
    } else if (action === 'preview-file') {
      e.stopPropagation();
      var Store = getStore();
      var src = actEl.getAttribute('data-file-source');
      var fid = actEl.getAttribute('data-file-id');
      var item = Store ? Store.getById(state.activeId) : null;
      if (!item) return;
      var pool = src === 'resource' ? (item.resources || []) : ((item.submission && item.submission.files) || []);
      var found = pool.find(function (f) { return String(f.id) === String(fid); });
      if (found) {
        state.prevModalMode = state.modalMode;
        state.previewFile = found;
        state.modalMode = 'preview';
        renderModalContent();
      }
    } else if (action === 'back-from-preview') {
      state.modalMode = state.prevModalMode || 'submission';
      state.previewFile = null;
      renderModalContent();
    } else if (action === 'download-file') {
      e.stopPropagation();
      triggerLocalDownload(actEl.getAttribute('data-file-name'));
    }
  }

  function handleKeyDown(e) {
    if (!isOnPage() && !state.modalOpen) return;

    if (e.key === 'Escape' && state.modalOpen) {
      e.preventDefault();
      if (state.modalMode === 'preview') {
        state.modalMode = state.prevModalMode || 'submission';
        state.previewFile = null;
        renderModalContent();
      } else if (state.modalMode === 'success') {
        closeModalShell(true);
      } else {
        closeModalShell(false);
      }
      return;
    }

    if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.matches('[data-action="open-assignment"]')) {
      e.preventDefault();
      openAssignment(e.target.getAttribute('data-id'));
    }
  }

  function handleInput(e) {
    if (e.target && e.target.id === 'saSearchInput') {
      state.search = e.target.value || '';
      renderMain({ immediate: true });
    }
  }

  /* ── 8. SPA-Safe Mount & Destroy Lifecycle ─────────────────────────────── */
  function bindGlobalOnce() {
    if (window.__NGIS_SA_LISTENER_BOUND) return;
    window.__NGIS_SA_LISTENER_BOUND = true;

    document.addEventListener('click', handleClick);
    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('input', handleInput);

    document.addEventListener('ngis:page-destroy', function () {
      if (state.modalOpen) closeModalShell(true);
      var bd = document.getElementById('saModalBackdrop');
      if (bd && bd.parentNode) bd.parentNode.removeChild(bd);
    });

    document.addEventListener('ngis:page-enter', function () {
      if (isOnPage()) mountPage();
    });
    document.addEventListener('ngis:page-ready', function () {
      if (isOnPage()) mountPage();
    });
    window.addEventListener('popstate', function () {
      if (isOnPage()) mountPage();
    });
  }

  function registerPullToRefresh() {
    if (!window.NGIS_REFRESH || typeof window.NGIS_REFRESH.register !== 'function') return false;
    window.NGIS_REFRESH.register({
      category: 'A',
      scope: 'student-assignments',
      canRefresh: function () { return !state.modalOpen; },
      onRefresh: function () {
        renderMain({ immediate: true });
        return Promise.resolve({ added: 0, updated: 0, removed: 0 });
      }
    });
    return true;
  }

  function mountPage() {
    if (!isOnPage()) return;
    ensureModalShell();
    readUrlScope();

    var inp = document.getElementById('saSearchInput');
    if (inp && inp.value !== state.search) inp.value = state.search;

    renderMain({ immediate: true });
    if (!registerPullToRefresh()) {
      window.addEventListener('load', registerPullToRefresh, { once: true });
    }

    // Re-sync indicator after webfont load or initial layout settle
    requestAnimationFrame(function () { syncTabBar(true); });
    setTimeout(function () { syncTabBar(true); }, 180);
  }

  function boot() {
    bindGlobalOnce();
    mountPage();

    window.NGIS_SA_UI = {
      version: '3.0',
      mount: mountPage,
      render: function () { renderMain({ immediate: true }); },
      setTab: function (t) { switchTab(t); },
      openAssignment: openAssignment,
      openSubmission: function (id, tab) { openModalShell('submission', id, { detailTab: tab || 'submission' }); },
      openDetails: function (id) { openModalShell('details', id); },
      openSubmit: function (id) { state.selectedFiles = []; state.comments = ''; openModalShell('submit', id); },
      attachDemoFile: function (name, sizeBytes) {
        var Store = getStore();
        var ext = (String(name || 'Essay.pdf').split('.').pop() || 'PDF').toUpperCase();
        state.selectedFiles.push({
          id: 'sel-' + Date.now(),
          name: name || 'Essay.pdf',
          format: ext,
          size: Store ? Store.formatBytes(sizeBytes || 1258291) : '1.2 MB'
        });
        renderModalContent();
      }
    };
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})(window, document);
