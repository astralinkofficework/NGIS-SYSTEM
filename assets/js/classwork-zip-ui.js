/* ============================================================================
   NGIS-SYSTEM — Student Classwork ZIP UI Controller (v1.0)
   ----------------------------------------------------------------------------
   Single source of truth: stitch_nexus_classwork_portal.zip
     classwork_feed / classwork_feed_mobile
     assignment_details_desktop / assignment_details_mobile
   Preserves all existing NGIS assignment functionality (scoped URL params,
   status tabs, search, filters, sorting, pagination, submission upload /
   progress / failure simulation / preview / download, checklist, accordions,
   pull-to-refresh, SPA-safe lifecycle).
   ========================================================================== */
(function (window, document) {
  'use strict';

  var CIRC_DESKTOP = 364.4;
  var CIRC_MOBILE = 163.36;
  var DESKTOP_PAGE_SIZE = 6;
  var TABS = ['all', 'pending', 'missing', 'submitted'];

  var state = {
    activeTab: 'all',
    search: '',
    subject: 'all',
    teacher: 'all',
    status: 'all',
    sort: 'recent',
    page: 1,
    deptFilter: 'all',
    classFilter: '',
    filterPanelOpen: false,
    detailId: null,
    detailMode: 'details',
    selectedFiles: [],
    comments: '',
    isUploading: false,
    uploadError: null,
    uploadPct: 0,
    submitLock: false,
    previewFile: null,
    checklist: {},
    accordions: {},
    lastDesktop: null,
    modalOpen: false
  };

  function Store() { return window.NGIS_STUDENT_ASSIGNMENTS || null; }
  function isOnPage() { return Boolean(document.getElementById('cwPageRoot')); }
  function reducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function icon(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') return window.NGIS.icon(name, size || 18);
    return '<span data-ngis-icon="' + esc(name) + '" data-icon-size="' + (size || 18) + '" aria-hidden="true"></span>';
  }

  function hydrate(root) {
    if (!root || !window.NGIS) return;
    if (typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(root);
    else if (typeof window.NGIS.hydrateIcons === 'function') window.NGIS.hydrateIcons(root);
  }

  function announce(text) {
    var el = document.getElementById('cwLiveAnnounce');
    if (!el) return;
    el.textContent = '';
    requestAnimationFrame(function () { el.textContent = text; });
  }

  function initials(name) {
    var parts = String(name || 'NG').trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return 'NG';
    var a = parts[0].charAt(0);
    var b = parts.length > 1 ? parts[parts.length - 1].charAt(0) : (parts[0].charAt(1) || '');
    return (a + b).toUpperCase();
  }

  function fmtDate(iso, fallback) {
    if (!iso) return fallback || '—';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return fallback || '—';
    var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return months[d.getMonth()] + ' ' + d.getDate() + ', ' + d.getFullYear();
  }

  function startDate(item) {
    if (!item.dueDateISO) return 'Start: —';
    var d = new Date(item.dueDateISO);
    if (isNaN(d.getTime())) return 'Start: —';
    return 'Start: ' + fmtDate(new Date(d.getTime() - 6 * 86400000).toISOString());
  }

  function dueDate(item) { return 'Due: ' + fmtDate(item.dueDateISO, item.dueShort); }

  function marksText(item) {
    return item.weight ? (item.weight + ' Weight') : '100 Marks';
  }

  function attachText(item) {
    var n = (item.resources || []).length;
    return n + (n === 1 ? ' Attachment' : ' Attachments');
  }

  function subjectTone(subject) {
    var s = String(subject || '').toLowerCase();
    if (s.indexOf('math') !== -1 || s.indexOf('calcul') !== -1 || s.indexOf('physics') !== -1) return 'is-math';
    if (s.indexOf('literature') !== -1 || s.indexOf('english') !== -1) return 'is-lit';
    if (s.indexOf('history') !== -1 || s.indexOf('social') !== -1) return 'is-primary';
    if (s.indexOf('chinese') !== -1 || s.indexOf('biology') !== -1 || s.indexOf('science') !== -1) return 'is-neutral';
    return 'is-primary';
  }

  function avatarTone(subject) {
    var t = subjectTone(subject);
    if (t === 'is-math') return 'is-tertiary';
    if (t === 'is-lit') return 'is-secondary';
    if (t === 'is-neutral') return '';
    return 'is-primary';
  }

  function statusInfo(item) {
    var S = Store();
    var st = S ? S.resolveStatus(item) : { key: 'todo', tab: 'todo', label: 'To Do', badge: 'status-pending' };
    if (st.key === 'overdue') return { key: st.key, tab: st.tab, label: 'Missing', cls: 'is-missing' };
    if (st.key === 'submitted') return { key: st.key, tab: st.tab, label: 'Submitted', cls: 'is-submitted', check: true };
    if (st.key === 'graded') return { key: st.key, tab: st.tab, label: 'Graded', cls: 'is-graded', check: true };
    return { key: st.key, tab: st.tab, label: 'Pending', cls: 'is-pending' };
  }

  function matchesTab(item, si) {
    if (state.activeTab === 'all') return true;
    if (state.activeTab === 'pending') return si.key === 'todo';
    if (state.activeTab === 'missing') return si.key === 'overdue';
    if (state.activeTab === 'submitted') return si.key === 'submitted' || si.key === 'graded';
    return true;
  }

  function matchesStatusSelect(item, si) {
    if (state.status === 'all') return true;
    return si.key === state.status;
  }

  function readUrlScope() {
    var S = Store();
    var params = new URLSearchParams(window.location.search || '');
    state.deptFilter = S ? S.normalizeDeptKey(params.get('dept') || params.get('department') || 'all') : 'all';
    state.classFilter = String(params.get('classId') || params.get('class') || '').trim();
    var tab = (params.get('tab') || '').toLowerCase();
    if (tab === 'todo') tab = 'pending';
    else if (tab === 'overdue') tab = 'missing';
    else if (tab === 'graded') tab = 'submitted';
    if (TABS.indexOf(tab) !== -1) state.activeTab = tab;
  }

  function scopedItems() {
    var S = Store();
    if (!S) return [];
    return S.getScoped({ dept: state.deptFilter, classId: state.classFilter });
  }

  function filteredItems() {
    var q = state.search.trim().toLowerCase();
    return scopedItems().filter(function (item) {
      var si = statusInfo(item);
      if (!matchesTab(item, si) || !matchesStatusSelect(item, si)) return false;
      if (state.subject !== 'all' && item.subject !== state.subject) return false;
      if (state.teacher !== 'all' && item.teacher !== state.teacher) return false;
      if (q) {
        var hay = [item.title, item.subject, item.teacher, item.departmentLabel, si.label, item.description].join(' ').toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    }).sort(function (a, b) {
      if (state.sort === 'due') return String(a.dueDateISO || '').localeCompare(String(b.dueDateISO || ''));
      if (state.sort === 'complexity') return (b.requirements || []).length - (a.requirements || []).length;
      return String(b.dueDateISO || '').localeCompare(String(a.dueDateISO || ''));
    });
  }

  /* ── Hero metrics ─────────────────────────────────────────────────────── */
  function updateHero() {
    var all = scopedItems();
    var done = 0, pending = 0;
    all.forEach(function (it) {
      var k = statusInfo(it).key;
      if (k === 'submitted' || k === 'graded') done++;
      else pending++;
    });
    var total = all.length;
    var pct = total ? Math.round((done / total) * 100) : 0;
    var subs = Store();
    var subtitle = (state.deptFilter && state.deptFilter !== 'all' && subs)
      ? subs.getDepartmentLabel(state.deptFilter) + ' • Term 2'
      : 'All Classes • Term 2';

    ['cwHeroSub', 'cwHeroSubMobile'].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.textContent = subtitle;
    });
    ['cwStatTotalD', 'cwStatTotalM'].forEach(function (id) {
      var el = document.getElementById(id); if (el) el.textContent = String(total);
    });
    ['cwStatDoneD', 'cwStatDoneM'].forEach(function (id) {
      var el = document.getElementById(id); if (el) el.textContent = String(done);
    });
    ['cwStatPendingD', 'cwStatPendingM'].forEach(function (id) {
      var el = document.getElementById(id); if (el) el.textContent = String(pending);
    });
    ['cwPctDesktop', 'cwPctMobile'].forEach(function (id) {
      var el = document.getElementById(id); if (el) el.textContent = pct + '%';
    });
    var rd = document.getElementById('cwRingDesktop');
    if (rd) rd.setAttribute('stroke-dashoffset', String((CIRC_DESKTOP * (1 - pct / 100)).toFixed(1)));
    var rm = document.getElementById('cwRingMobile');
    if (rm) rm.setAttribute('stroke-dashoffset', String((CIRC_MOBILE * (1 - pct / 100)).toFixed(1)));
  }

  /* ── Filter controls ──────────────────────────────────────────────────── */
  function syncControls() {
    var items = scopedItems();
    var subjects = [];
    var teachers = [];
    items.forEach(function (it) {
      if (it.subject && subjects.indexOf(it.subject) === -1) subjects.push(it.subject);
      if (it.teacher && teachers.indexOf(it.teacher) === -1) teachers.push(it.teacher);
    });
    subjects.sort();
    teachers.sort();

    var sel = document.getElementById('cwSubjectSelect');
    if (sel) {
      sel.innerHTML = '<option value="all">Subject: All</option>' + subjects.map(function (s) {
        return '<option value="' + esc(s) + '"' + (state.subject === s ? ' selected' : '') + '>' + esc(s) + '</option>';
      }).join('');
    }
    var tsel = document.getElementById('cwTeacherSelect');
    if (tsel) {
      tsel.innerHTML = '<option value="all">Teacher: All</option>' + teachers.map(function (t) {
        return '<option value="' + esc(t) + '"' + (state.teacher === t ? ' selected' : '') + '>' + esc(t) + '</option>';
      }).join('');
    }
    var stsel = document.getElementById('cwStatusSelect');
    if (stsel) stsel.value = state.status;
    var sortsel = document.getElementById('cwSortSelect');
    if (sortsel) sortsel.value = state.sort;

    var chips = document.getElementById('cwSubjectChips');
    if (chips) {
      chips.innerHTML = ['all'].concat(subjects).map(function (s) {
        var label = s === 'all' ? 'All Subjects' : s;
        return '<button type="button" class="cw-chip' + (state.subject === s ? ' is-active' : '') + '" data-subject="' + esc(s) + '">' + esc(label) + '</button>';
      }).join('');
    }
    var ml = document.getElementById('cwMobileSubjectLabel');
    if (ml) ml.textContent = state.subject === 'all' ? 'Subject: All' : state.subject;
    var panel = document.getElementById('cwFilterPanel');
    if (panel) panel.classList.toggle('is-open', state.filterPanelOpen);

    var dSearch = document.getElementById('cwSearchDesktop');
    var mSearch = document.getElementById('cwSearchMobile');
    if (dSearch && dSearch.value !== state.search) dSearch.value = state.search;
    if (mSearch && mSearch.value !== state.search) mSearch.value = state.search;

    var tabs = document.querySelectorAll('#cwMainTabs [data-sa-tab]');
    Array.prototype.forEach.call(tabs, function (btn) {
      var on = btn.getAttribute('data-sa-tab') === state.activeTab;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    var tabList = document.getElementById('cwMainTabs');
    if (tabList && window.NGIS_MOTION && typeof window.NGIS_MOTION.initSlidingTabs === 'function') {
      window.NGIS_MOTION.initSlidingTabs(tabList);
      window.NGIS_MOTION.syncSlidingTabs(tabList, true);
    }
  }

  /* ── Feed tile (ZIP classwork_feed / classwork_feed_mobile) ───────────── */
  function renderTile(item) {
    var si = statusInfo(item);
    var tone = subjectTone(item.subject);
    var atone = avatarTone(item.subject);
    var statusCheck = si.check ? '<span aria-hidden="true">' + icon('checkCircle', 14) + '</span>' : '';
    var dueDanger = si.key === 'overdue' ? ' is-danger' : '';
    var start = startDate(item);
    var due = dueDate(item);
    var marks = marksText(item);
    var attach = attachText(item);

    var btnCls = 'cw-action-btn';
    var btnLabel = 'Continue';
    var btnMode = 'submit';
    if (si.key === 'overdue') { btnCls += ' is-danger'; btnLabel = 'Submit Work'; btnMode = 'submit'; }
    else if (si.key === 'submitted') { btnCls += ' is-outline'; btnLabel = 'View Submission'; btnMode = 'submission'; }
    else if (si.key === 'graded') { btnCls += ' is-outline'; btnLabel = 'View Feedback'; btnMode = 'feedback'; }

    return '<article class="cw-tile" data-id="' + esc(item.id) + '">' +
      '<div class="cw-tile-top">' +
        '<span class="cw-pill ' + tone + '">' + esc(item.subject) + '</span>' +
        '<span class="cw-status ' + si.cls + '">' + statusCheck + esc(si.label) + '</span>' +
      '</div>' +
      '<h2 class="cw-tile-title">' + esc(item.title) + '</h2>' +
      '<div class="cw-teacher-row">' +
        '<span class="cw-avatar ' + atone + '" aria-hidden="true">' + esc(initials(item.teacher)) + '</span>' +
        '<span class="cw-teacher-name cw-body-sm">' + esc(item.teacher) + '</span>' +
      '</div>' +
      '<div class="cw-meta-grid">' +
        '<div class="cw-meta-item" data-meta="start"><span aria-hidden="true">' + icon('calendar', 20) + '</span><span class="cw-meta-text">' + esc(start) + '</span></div>' +
        '<div class="cw-meta-item' + dueDanger + '" data-meta="due"><span aria-hidden="true">' + icon(si.key === 'overdue' ? 'warning' : 'date', 20) + '</span><span class="cw-meta-text">' + esc(due) + '</span></div>' +
        '<div class="cw-meta-item" data-meta="marks"><span aria-hidden="true">' + icon('star', 20) + '</span><span class="cw-meta-text">' + esc(marks) + '</span></div>' +
        '<div class="cw-meta-item" data-meta="attach"><span aria-hidden="true">' + icon('paperclip', 20) + '</span><span class="cw-meta-text">' + esc(attach) + '</span></div>' +
      '</div>' +
      '<div class="cw-tile-foot">' +
        '<button type="button" class="' + btnCls + '" data-action="open-details" data-id="' + esc(item.id) + '" data-mode="' + btnMode + '" data-ngis-label-keep="true">' + esc(btnLabel) + '</button>' +
        '<button type="button" class="cw-more-btn" aria-label="More options" data-action="open-details" data-id="' + esc(item.id) + '" data-mode="details">' + icon('more', 20) + '</button>' +
      '</div>' +
    '</article>';
  }

  function renderFeed() {
    if (!isOnPage()) return;
    updateHero();
    syncControls();

    var items = filteredItems();
    var isDesktop = window.innerWidth >= 768;
    var pages = isDesktop ? Math.max(1, Math.ceil(items.length / DESKTOP_PAGE_SIZE)) : 1;
    if (state.page > pages) state.page = pages;
    var visible = isDesktop ? items.slice((state.page - 1) * DESKTOP_PAGE_SIZE, state.page * DESKTOP_PAGE_SIZE) : items;

    var grid = document.getElementById('cwFeedGrid');
    var empty = document.getElementById('cwEmpty');
    if (grid) grid.innerHTML = visible.map(renderTile).join('');
    if (empty) empty.hidden = items.length > 0;
    hydrate(document.getElementById('cwFeed'));

    var pager = document.getElementById('cwPager');
    if (pager) pager.hidden = !isDesktop || items.length === 0;
    var prev = document.getElementById('cwPrevPage');
    var next = document.getElementById('cwNextPage');
    var label = document.getElementById('cwPageLabel');
    if (prev) prev.disabled = state.page <= 1;
    if (next) next.disabled = state.page >= pages;
    if (label) label.textContent = 'Page ' + state.page + ' of ' + pages;
  }

  /* ── Assignment Details (ZIP assignment_details_desktop / mobile) ─────── */
  function getChecklist(item) {
    var reqs = item.requirements || [];
    if (!state.checklist[item.id] || state.checklist[item.id].length !== reqs.length) {
      // ZIP demo state: 2 of 4 tasks completed (45% progress).
      var si = statusInfo(item);
      var pre = si.key === 'todo' ? Math.min(2, Math.floor(reqs.length / 2)) : 0;
      state.checklist[item.id] = reqs.map(function (_, i) { return i < pre; });
    }
    return state.checklist[item.id];
  }

  function checklistPct(item) {
    var flags = getChecklist(item);
    var done = flags.filter(Boolean).length;
    return { flags: flags, done: done, total: flags.length, pct: flags.length ? Math.round((done / flags.length) * 90) : 0 };
  }

  function statusDetailLabel(item) {
    var si = statusInfo(item);
    if (si.key === 'overdue') return 'Missing';
    if (si.key === 'submitted') return 'Submitted';
    if (si.key === 'graded') return 'Graded';
    return 'In Progress';
  }

  function timingText(item) {
    var hint = String(item.timingHint || '');
    if (/overdue/i.test(hint)) return 'Overdue';
    if (/tomorrow/i.test(hint)) return 'Due tomorrow';
    var m = hint.match(/(\d+)\s*days?\s*remaining/i);
    if (m) return m[1] + ' days';
    var h = hint.match(/(\d+)\s*hrs?\s*remaining/i);
    if (h) return h[1] + 'h 12m';
    return hint || 'Due ' + (item.dueShort || '—');
  }

  function fileIcon(name) {
    var ext = String(name || '').split('.').pop().toLowerCase();
    if (ext === 'pdf') return 'description';
    if (ext === 'zip' || ext === 'rar') return 'archiveBox';
    return 'document';
  }

  function fileTone(name) {
    var ext = String(name || '').split('.').pop().toLowerCase();
    if (ext === 'pdf') return '';
    if (ext === 'zip' || ext === 'rar') return 'is-zip';
    return 'is-doc';
  }

  function resourcesHtml(item, mobileClass) {
    var resources = item.resources || [];
    if (!resources.length) return '<p class="cw-body-sm">No resources attached.</p>';
    return resources.map(function (r) {
      if (mobileClass) {
        var t = r.format === 'PDF' ? '' : (r.format === 'ZIP' ? 'is-tertiary' : 'is-secondary');
        return '<div class="cw-mobile-res-row">' +
          '<div class="cw-mobile-res-left">' +
            '<span class="cw-mobile-res-ico ' + t + '" aria-hidden="true">' + icon(fileIcon(r.name), 20) + '</span>' +
            '<div style="min-width:0;"><p class="cw-mobile-res-name">' + esc(r.name) + '</p><p class="cw-mobile-res-size">' + esc(r.size) + '</p></div>' +
          '</div>' +
          '<button type="button" class="cw-icon-btn" aria-label="Download ' + esc(r.name) + '" data-action="download-file" data-file-name="' + esc(r.name) + '">' + icon('download', 20) + '</button>' +
        '</div>';
      }
      return '<div class="cw-res-tile">' +
        '<div class="cw-res-top">' +
          '<span aria-hidden="true" class="' + fileTone(r.name) + '">' + icon(fileIcon(r.name), 40) + '</span>' +
          '<button type="button" class="cw-icon-btn" aria-label="Download ' + esc(r.name) + '" data-action="download-file" data-file-name="' + esc(r.name) + '">' + icon('download', 20) + '</button>' +
        '</div>' +
        '<p class="cw-res-name" title="' + esc(r.name) + '">' + esc(r.name) + '</p>' +
        '<p class="cw-res-meta cw-num">' + esc(r.size) + ' • ' + esc(r.format || 'FILE') + ' File</p>' +
      '</div>';
    }).join('');
  }

  function submissionFilesHtml(item) {
    var files = state.selectedFiles.length ? state.selectedFiles
      : ((item.submission && item.submission.files) || []);
    if (!files.length) return '';
    return files.map(function (f, idx) {
      var meta = state.selectedFiles.length
        ? ((f.format || 'FILE') + ' · ' + (f.size || ''))
        : (item.submission.submittedLabel + ' • ' + (f.size || ''));
      var actions = '<button type="button" class="cw-icon-btn is-danger" aria-label="Remove ' + esc(f.name) + '" data-action="remove-file" data-file-idx="' + idx + '"' + (state.isUploading ? ' disabled' : '') + '>' + icon('delete', 20) + '</button>';
      if (!state.selectedFiles.length) {
        actions = '<button type="button" class="cw-icon-btn" aria-label="Preview ' + esc(f.name) + '" data-action="preview-file" data-file-name="' + esc(f.name) + '" data-file-preview="' + esc(f.previewText || '') + '">' + icon('view', 20) + '</button>' +
          '<button type="button" class="cw-icon-btn" aria-label="Download ' + esc(f.name) + '" data-action="download-file" data-file-name="' + esc(f.name) + '">' + icon('download', 20) + '</button>';
      }
      return '<div class="cw-file-row">' +
        '<div class="cw-file-left">' +
          '<span class="cw-file-ico" aria-hidden="true">' + icon(fileIcon(f.name), 22) + '</span>' +
          '<div style="min-width:0;"><p class="cw-file-name">' + esc(f.name) + '</p><p class="cw-file-sub">' + esc(meta) + '</p></div>' +
        '</div>' +
        '<div class="cw-file-actions">' + actions + '</div>' +
      '</div>';
    }).join('');
  }

  function activityHtml(item) {
    var entries = [];
    if (item.grade && item.grade.published) {
      entries.push({ title: 'Grade published', date: item.grade.gradedDate || '', desc: 'Score ' + item.grade.score + '/' + (item.grade.maxScore || 100), cls: 'is-primary', ico: 'grades' });
    }
    if (item.submission && item.submission.submittedLabel) {
      entries.push({ title: 'Student uploaded draft', date: item.submission.submittedLabel, desc: (item.submission.files && item.submission.files[0]) ? item.submission.files[0].name : 'Submission uploaded', cls: 'is-secondary', ico: 'upload' });
    }
    entries.push({ title: 'Teacher posted assignment', date: startDate(item).replace('Start: ', ''), desc: 'Assignment published to ' + (item.className || 'class') + '.', cls: 'is-muted', ico: 'documents' });
    return entries.slice(0, 3);
  }

  function renderDetails() {
    var host = document.getElementById('cwDetails');
    var S = Store();
    if (!host || !S) return;
    var item = S.getById(state.detailId);
    if (!item) { closeDetails(false); return; }

    var si = statusInfo(item);
    var ck = checklistPct(item);
    var res = item.resources || [];
    var g = item.grade && item.grade.published ? item.grade : null;
    var entries = activityHtml(item);
    var tone = subjectTone(item.subject);
    var atone = avatarTone(item.subject);
    var subAttempts = item.submission && item.submission.files && item.submission.files.length ? '1 / Unlimited attempts' : '0 / Unlimited attempts';

    var progBlock =
      '<div class="cw-prog-head"><span>Overall Progress</span><strong class="cw-prog-text">' + ck.pct + '%</strong></div>' +
      '<div class="cw-prog-track"><div class="cw-prog-fill cw-prog-bar" style="width:' + ck.pct + '%"></div></div>';

    var checklistRows = (item.requirements || []).map(function (r, i) {
      var done = Boolean(ck.flags[i]);
      return '<label class="cw-check-row' + (done ? ' is-done' : '') + '" data-check-idx="' + i + '">' +
        '<input type="checkbox"' + (done ? ' checked' : '') + '><span>' + esc(r) + '</span></label>';
    }).join('');

    var feedbackBody = g
      ? '<div class="cw-panel" style="box-shadow:none;"><p class="cw-body-sm">' + esc(g.feedback || 'No written comments provided.') + '</p><p class="cw-file-sub">Graded by ' + esc(g.teacher || item.teacher) + ' • ' + esc(g.score) + '/' + esc(g.maxScore || 100) + '</p></div>'
      : '<div class="cw-feedback-empty"><span aria-hidden="true">' + icon('message', 30) + '</span><h3>No Feedback Yet</h3><p>Feedback will be available once the assignment is graded.</p></div>';

    var accs = [
      {
        key: 'instructions', title: 'Instructions', ico: 'documents', icoCls: '',
        sub: item.description || 'Assignment instructions',
        body: '<p>' + esc(item.description || '') + '</p>' +
          ((item.requirements || []).length ? '<h4>Requirements</h4><ul>' + item.requirements.map(function (r) { return '<li>' + esc(r) + '</li>'; }).join('') + '</ul>' : '') +
          (item.rubric ? '<h4>Rubric</h4><p>' + esc(item.rubric) + '</p>' : '')
      },
      {
        key: 'resources', title: 'Learning Resources', ico: 'folder', icoCls: 'is-teal',
        sub: res.length + ' files attached • ' + res.map(function (r) { return r.name; }).join(', '),
        body: '<div class="cw-res-grid cw-dsk-only">' + resourcesHtml(item, false) + '</div>' +
          '<div class="cw-mobile-res-list cw-mob-only">' + resourcesHtml(item, true) + '</div>'
      },
      {
        key: 'feedback', title: 'Teacher Feedback', ico: 'message', icoCls: 'is-neutral',
        sub: g ? (esc(g.teacher || item.teacher) + ' • ' + esc(g.score) + '/' + esc(g.maxScore || 100)) : 'Pending grade • Feedback will be available once graded',
        body: feedbackBody,
        badgeMobile: g ? '' : '<span class="cw-new-badge cw-mob-only">New</span>'
      }
    ];

    var accHtml = accs.map(function (a) {
      var open = Boolean(state.accordions[item.id] && state.accordions[item.id][a.key]);
      return '<section class="cw-acc' + (open ? ' is-open' : '') + '" data-acc="' + a.key + '">' +
        '<button type="button" class="cw-acc-trigger" aria-expanded="' + open + '">' +
          '<div class="cw-acc-left">' +
            '<span class="cw-acc-ico ' + a.icoCls + '" aria-hidden="true">' + icon(a.ico, 20) + '</span>' +
            '<div style="min-width:0;">' +
              '<div style="display:flex;align-items:center;gap:8px;"><h3 class="cw-acc-title">' + a.title + '</h3>' + (a.badgeMobile || '') + '</div>' +
              '<p class="cw-acc-sub">' + a.sub + '</p>' +
            '</div>' +
          '</div>' +
          '<span class="cw-acc-chevron" aria-hidden="true">' + icon('chevronDown', 20) + '</span>' +
        '</button>' +
        '<div class="cw-acc-body">' + a.body + '</div>' +
      '</section>';
    }).join('');

    var mobileActivity =
      '<section class="cw-acc cw-mob-only" data-acc="activity">' +
        '<button type="button" class="cw-acc-trigger" aria-expanded="false">' +
          '<div class="cw-acc-left">' +
            '<span class="cw-acc-ico is-neutral" aria-hidden="true">' + icon('clock', 20) + '</span>' +
            '<div><h3 class="cw-acc-title">Recent Activity</h3><p class="cw-acc-sub">Last updated ' + esc(entries[0].date || '—') + '</p></div>' +
          '</div>' +
          '<span class="cw-acc-chevron" aria-hidden="true">' + icon('chevronDown', 20) + '</span>' +
        '</button>' +
        '<div class="cw-acc-body"><div class="cw-mobile-activity">' + entries.map(function (e) {
          return '<div class="cw-mobile-activity-row">' +
            '<span class="cw-mobile-activity-ico ' + e.cls + '" aria-hidden="true">' + icon(e.ico, 18) + '</span>' +
            '<div><p class="cw-mobile-activity-title">' + esc(e.title) + '</p><p class="cw-mobile-activity-date">' + esc(e.date) + '</p></div>' +
          '</div>';
        }).join('') + '</div></div>' +
      '</section>';

    var uploadProg = state.isUploading
      ? '<div class="cw-upload-progress" role="status" aria-live="polite"><div style="display:flex;justify-content:space-between;"><span>Uploading submission…</span><span class="cw-upload-pct">' + state.uploadPct + '%</span></div><div class="cw-prog-track"><div class="cw-prog-fill cw-upload-bar" style="width:' + state.uploadPct + '%"></div></div></div>'
      : '';
    var uploadErr = state.uploadError
      ? '<div class="cw-upload-error" role="alert">' + esc(state.uploadError) + '</div>'
      : '';

    host.innerHTML =
      '<div class="cw-detail-appbar cw-mob-only">' +
        '<div class="cw-detail-appbar-left">' +
          '<button type="button" class="cw-appbar-btn" aria-label="Go back" data-action="back-feed">' + icon('back', 22) + '</button>' +
          '<h2 class="cw-title-lg">Assignment Details</h2>' +
        '</div>' +
        '<button type="button" class="cw-appbar-btn is-right" aria-label="More options" data-action="back-feed">' + icon('more', 22) + '</button>' +
      '</div>' +
      '<div class="cw-detail-grid">' +

        '<div class="cw-detail-main">' +
          /* Header panel */
          '<section class="cw-panel">' +
            '<div class="cw-detail-head-badges">' +
              '<span class="cw-subject-cap">' + esc(item.subject) + '</span>' +
              '<span class="cw-status ' + si.cls + '">' + (si.check ? '<span aria-hidden="true">' + icon('checkCircle', 14) + '</span>' : '') + esc(statusDetailLabel(item)) + '</span>' +
              '<span class="cw-status is-tertiary cw-mob-only cw-detail-timing" style="margin-left:auto;"><span aria-hidden="true">' + icon('clock', 14) + '</span>' + esc(timingText(item)) + '</span>' +
            '</div>' +
            '<h2 class="cw-detail-title">' + esc(item.title) + '</h2>' +
            '<p class="cw-mobile-meta-line cw-mob-only">' + esc(item.teacher) + ' • Due ' + esc(item.dueShort || fmtDate(item.dueDateISO, '—')) + ' • ' + esc(item.weight || '100 pts') + '</p>' +
            '<div class="cw-detail-meta cw-dsk-only">' +
              '<div><p class="cw-detail-meta-lbl">Instructor</p><div class="cw-detail-meta-val"><span class="cw-avatar ' + atone + '" aria-hidden="true">' + esc(initials(item.teacher)) + '</span><span>' + esc(item.teacher) + '</span></div></div>' +
              '<div><p class="cw-detail-meta-lbl">Due Date</p><p class="cw-detail-meta-val">' + esc(fmtDate(item.dueDateISO, item.dueShort)) + '</p></div>' +
              '<div><p class="cw-detail-meta-lbl">Marks</p><p class="cw-detail-meta-val">' + esc(item.weight ? item.weight + ' Weight' : '100 Points') + '</p></div>' +
              '<div><p class="cw-detail-meta-lbl">Attempts</p><p class="cw-detail-meta-val">1 / Unlimited</p></div>' +
            '</div>' +
            '<div class="cw-mobile-header-stack cw-mob-only">' +
              progBlock +
              '<button type="button" class="cw-mobile-checklist-toggle" data-action="toggle-checklist">' +
                '<span style="display:inline-flex;align-items:center;gap:8px;">' + icon('uiChecks', 18) + '<span class="cw-check-summary">' + ck.done + ' of ' + ck.total + ' tasks completed</span></span>' +
                '<span aria-hidden="true">' + icon('chevronDown', 20) + '</span>' +
              '</button>' +
              '<div class="cw-mobile-checklist">' + checklistRows + '</div>' +
              '<div class="cw-mobile-quick">' +
                '<button type="button" class="cw-mobile-quick-btn">' + icon('message', 18) + 'Message Teacher</button>' +
                '<button type="button" class="cw-mobile-quick-btn">' + icon('calendar', 18) + 'Study Session</button>' +
              '</div>' +
            '</div>' +
          '</section>' +

          /* Your Submission panel */
          '<section class="cw-panel">' +
            '<div class="cw-sub-head">' +
              '<h3 class="cw-panel-title">Your Submission</h3>' +
              '<span class="cw-sub-attempts cw-mob-only">' + esc(subAttempts) + '</span>' +
            '</div>' +
            '<input type="file" id="cwDetailFileInput" accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.png,.jpg,.jpeg,.zip" hidden>' +
            '<div class="cw-dropzone" id="cwDetailDropzone" tabindex="0" role="button" aria-label="Choose file to upload">' +
              '<div class="cw-dropzone-ico" aria-hidden="true">' + icon('upload', 30) + '</div>' +
              '<div class="cw-dropzone-copy">' +
                '<p class="cw-dropzone-title cw-dsk-only">Drag &amp; Drop or Browse Files</p>' +
                '<p class="cw-dropzone-title cw-mob-only">Upload Files</p>' +
                '<p class="cw-dropzone-sub cw-dsk-only">Maximum file size: 50MB. Supported: PDF, DOCX, TXT.</p>' +
                '<p class="cw-dropzone-sub cw-mob-only">Browse or Camera</p>' +
              '</div>' +
              '<div class="cw-cloud-row cw-dsk-only">' +
                '<button type="button" class="cw-cloud-btn" data-action="pick-file">' + icon('link', 16) + 'Google Drive</button>' +
                '<button type="button" class="cw-cloud-btn" data-action="pick-file">' + icon('link', 16) + 'OneDrive</button>' +
              '</div>' +
            '</div>' +
            submissionFilesHtml(item) +
            uploadProg + uploadErr +
            '<div class="cw-submit-foot cw-dsk-only">' +
              '<button type="button" class="cw-draft-btn" data-action="save-draft" data-ngis-label-keep="true">Save as Draft</button>' +
              '<button type="button" class="cw-submit-btn" data-action="submit-assignment"' + (state.isUploading ? ' disabled' : '') + ' data-ngis-label-keep="true">Submit Assignment</button>' +
            '</div>' +
          '</section>' +

          /* Accordions */
          '<div class="cw-acc-stack">' + accHtml + mobileActivity + '</div>' +
        '</div>' +

        '<div class="cw-detail-side">' +
          '<div class="cw-detail-side-sticky">' +
            /* Desktop Status Overview */
            '<section class="cw-panel cw-dsk-only">' +
              '<h3 class="cw-side-head">Status Overview <span class="cw-on-track">On Track</span></h3>' +
              progBlock +
              '<div class="cw-due-grid">' +
                '<div class="cw-due-tile"><p class="cw-due-lbl">Due In</p><p class="cw-due-val">' + esc(timingText(item)) + '</p></div>' +
                '<div class="cw-due-tile"><p class="cw-due-lbl">Deadline</p><p class="cw-due-val">' + esc(item.dueShort || fmtDate(item.dueDateISO, '—')) + '</p></div>' +
              '</div>' +
              '<p class="cw-side-label">Checklist</p>' +
              '<div class="cw-check-list dsk-list">' + checklistRows + '</div>' +
              '<div class="cw-quick-actions dsk-list">' +
                '<p class="cw-side-label">Quick Actions</p>' +
                '<button type="button" class="cw-quick-btn">' + icon('message', 18) + 'Message Teacher</button>' +
                '<button type="button" class="cw-quick-btn">' + icon('group', 18) + 'Request Study Session</button>' +
              '</div>' +
            '</section>' +
            /* Desktop Recent Activity */
            '<section class="cw-panel cw-dsk-only">' +
              '<h3 class="cw-side-head" style="margin-bottom:24px;">Recent Activity</h3>' +
              '<div class="cw-timeline">' + entries.map(function (e) {
                return '<div class="cw-tl-item"><span class="cw-tl-dot ' + e.cls + '" aria-hidden="true"></span>' +
                  '<p class="cw-tl-title">' + esc(e.title) + '</p>' +
                  '<p class="cw-tl-date">' + esc(e.date) + '</p>' +
                  '<p class="cw-tl-desc">' + esc(e.desc) + '</p></div>';
              }).join('') + '</div>' +
            '</section>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div class="cw-mobile-bottom-bar cw-mob-only">' +
        '<button type="button" class="cw-draft-btn" data-action="save-draft" data-ngis-label-keep="true">Save Draft</button>' +
        '<button type="button" class="cw-submit-btn" data-action="submit-assignment"' + (state.isUploading ? ' disabled' : '') + ' data-ngis-label-keep="true">Submit Assignment</button>' +
      '</div>';

    hydrate(host);
    bindDetailFileHandlers();
  }

  function bindDetailFileHandlers() {
    var input = document.getElementById('cwDetailFileInput');
    var dz = document.getElementById('cwDetailDropzone');
    if (!input || !dz) return;

    function accept(list) {
      if (!list || !list.length || state.isUploading) return;
      var S = Store();
      var item = S ? S.getById(state.detailId) : null;
      var max = item ? (item.maxFiles || 2) : 2;
      var added = false;
      Array.prototype.forEach.call(list, function (f) {
        if (state.selectedFiles.length >= max) return;
        var ext = (String(f.name || '').split('.').pop() || 'FILE').toUpperCase();
        state.selectedFiles.push({
          id: 'sel-' + Date.now() + '-' + Math.random().toString(36).slice(2, 6),
          name: f.name,
          format: ext,
          size: S ? S.formatBytes(f.size || 1048576) : '1.0 MB'
        });
        added = true;
      });
      state.uploadError = null;
      if (added) { announce('File attached.'); renderDetails(); }
    }

    input.addEventListener('change', function () { accept(input.files); input.value = ''; });
    dz.addEventListener('click', function (e) {
      if (e.target.closest('[data-action="pick-file"]')) return;
      input.click();
    });
    dz.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); }
    });
    dz.addEventListener('dragover', function (e) { e.preventDefault(); dz.classList.add('is-dragover'); });
    dz.addEventListener('dragleave', function () { dz.classList.remove('is-dragover'); });
    dz.addEventListener('drop', function (e) {
      e.preventDefault();
      dz.classList.remove('is-dragover');
      if (e.dataTransfer && e.dataTransfer.files) accept(e.dataTransfer.files);
    });
  }

  function openDetails(id, mode) {
    var S = Store();
    if (!S || !S.getById(id)) return;
    state.detailId = id;
    state.detailMode = mode || 'details';
    state.selectedFiles = [];
    state.comments = '';
    state.uploadError = null;
    state.uploadPct = 0;
    state.isUploading = false;

    document.body.classList.add('cw-details-open');
    var feed = document.getElementById('cwFeed');
    var host = document.getElementById('cwDetails');
    if (feed) feed.hidden = true;
    if (host) host.hidden = false;
    try { history.pushState({ cwDetails: id }, '', window.location.href); } catch (e) {}
    renderDetails();
    window.scrollTo({ top: 0, behavior: reducedMotion() ? 'auto' : 'smooth' });
  }

  function closeDetails(fromPop) {
    document.body.classList.remove('cw-details-open');
    var feed = document.getElementById('cwFeed');
    var host = document.getElementById('cwDetails');
    if (host) host.hidden = true;
    if (feed) feed.hidden = false;
    state.detailId = null;
    state.isUploading = false;
    renderFeed();
    if (!fromPop) {
      try {
        if (history.state && history.state.cwDetails) { history.back(); return; }
      } catch (e) {}
    }
    window.scrollTo({ top: 0, behavior: reducedMotion() ? 'auto' : 'smooth' });
  }

  function submitAssignment() {
    var S = Store();
    if (!S || state.submitLock || state.isUploading || !state.detailId) return;
    if (!state.selectedFiles.length) {
      state.uploadError = 'Please attach at least one file before submitting.';
      renderDetails();
      announce('Please attach a file before submitting.');
      return;
    }
    var item = S.getById(state.detailId);
    if (!item) return;
    state.submitLock = true;
    state.isUploading = true;
    state.uploadError = null;
    state.uploadPct = 0;
    renderDetails();

    var rm = reducedMotion();
    var step = rm ? 100 : 25;
    var timer = setInterval(function () {
      state.uploadPct = Math.min(100, state.uploadPct + step);
      var bar = document.querySelector('.cw-upload-bar');
      var pct = document.querySelector('.cw-upload-pct');
      if (bar) bar.style.width = state.uploadPct + '%';
      if (pct) pct.textContent = state.uploadPct + '%';
      if (state.uploadPct >= 100) {
        clearInterval(timer);
        setTimeout(function () {
          state.isUploading = false;
          state.submitLock = false;
          if (window.__NGIS_SIMULATE_SUBMIT_FAIL) {
            state.uploadError = 'Upload could not be saved. Your attached file and comments are preserved—please try again.';
            renderDetails();
            announce('Assignment upload failed. Please try again.');
            return;
          }
          S.saveSubmission(item.id, state.selectedFiles, state.comments);
          state.selectedFiles = [];
          state.comments = '';
          state.activeTab = 'submitted';
          window.dispatchEvent(new CustomEvent('ngis:student-assignments-changed'));
          announce('Assignment submitted successfully.');
          closeDetails(false);
          showModal('success', item);
        }, rm ? 20 : 160);
      }
    }, rm ? 10 : 70);
  }

  /* ── Success / Preview modal (ZIP visual language) ───────────────────── */
  function ensureModal() {
    var bd = document.getElementById('cwModalBackdrop');
    if (bd) return bd;
    bd = document.createElement('div');
    bd.id = 'cwModalBackdrop';
    bd.className = 'cw-modal-backdrop';
    bd.setAttribute('role', 'dialog');
    bd.setAttribute('aria-modal', 'true');
    bd.hidden = true;
    document.body.appendChild(bd);
    return bd;
  }

  function showModal(kind, payload) {
    var bd = ensureModal();
    state.modalOpen = true;
    if (kind === 'success') {
      var first = (payload.submission && payload.submission.files && payload.submission.files[0]) || { name: 'Submission', size: '' };
      bd.innerHTML = '<div class="cw-modal">' +
        '<div class="cw-modal-head"><h2 class="cw-modal-title">Assignment Submitted!</h2>' +
        '<button type="button" class="cw-icon-btn" aria-label="Close" data-action="close-modal">' + icon('close', 20) + '</button></div>' +
        '<p class="cw-body-sm">Your work has been recorded and is ready for review.</p>' +
        '<div class="cw-file-row" style="margin-top:0;"><div class="cw-file-left"><span class="cw-file-ico">' + icon('description', 22) + '</span>' +
        '<div><p class="cw-file-name">' + esc(first.name) + '</p><p class="cw-file-sub">' + esc(first.size) + ' • Submitted ' + esc((payload.submission && payload.submission.submittedLabel) || '') + '</p></div></div></div>' +
        '<div style="display:flex;justify-content:flex-end;gap:12px;">' +
          '<button type="button" class="cw-draft-btn" data-action="close-modal" style="background:var(--cw-surface-low);">Done</button>' +
          '<button type="button" class="cw-submit-btn" data-action="view-submission-after-success" data-id="' + esc(payload.id) + '">View Submission</button>' +
        '</div></div>';
    } else if (kind === 'preview') {
      bd.innerHTML = '<div class="cw-modal">' +
        '<div class="cw-modal-head"><h2 class="cw-modal-title">' + esc(payload.name) + '</h2>' +
        '<button type="button" class="cw-icon-btn" aria-label="Close" data-action="close-modal">' + icon('close', 20) + '</button></div>' +
        '<div class="cw-doc-preview">' + esc(payload.previewText || ('Local preview for ' + payload.name + '.')) + '</div>' +
        '<div style="display:flex;justify-content:flex-end;gap:12px;">' +
          '<button type="button" class="cw-draft-btn" data-action="download-file" data-file-name="' + esc(payload.name) + '" style="background:var(--cw-surface-low);">Download</button>' +
          '<button type="button" class="cw-submit-btn" data-action="close-modal">Back to Details</button>' +
        '</div></div>';
    }
    bd.hidden = false;
    hydrate(bd);
    var focus = bd.querySelector('button');
    if (focus) try { focus.focus({ preventScroll: true }); } catch (e) {}
  }

  function closeModal() {
    var bd = document.getElementById('cwModalBackdrop');
    if (bd) { bd.hidden = true; bd.innerHTML = ''; }
    state.modalOpen = false;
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

  /* ── Event delegation ─────────────────────────────────────────────────── */
  function handleClick(e) {
    if (!isOnPage()) return;
    var t = e.target;

    if (t.id === 'cwModalBackdrop') { closeModal(); return; }

    var tab = t.closest('#cwMainTabs [data-sa-tab]');
    if (tab) {
      var next = tab.getAttribute('data-sa-tab');
      if (next !== state.activeTab) { state.activeTab = next; state.page = 1; renderFeed(); }
      return;
    }
    var chip = t.closest('#cwSubjectChips [data-subject]');
    if (chip) {
      state.subject = chip.getAttribute('data-subject');
      state.page = 1;
      renderFeed();
      return;
    }

    var act = t.closest('[data-action]');
    if (!act) return;
    var action = act.getAttribute('data-action');
    var id = act.getAttribute('data-id');

    if (action === 'continue-working') {
      var list = filteredItems();
      if (!list.length) list = scopedItems();
      var target = list.find(function (it) { return statusInfo(it).key === 'todo'; })
        || list.find(function (it) { return statusInfo(it).key === 'overdue'; })
        || list[0];
      if (target) openDetails(target.id, 'submit');
    } else if (action === 'open-details') {
      openDetails(id, act.getAttribute('data-mode') || 'details');
    } else if (action === 'back-feed') {
      closeDetails(false);
    } else if (action === 'toggle-filters') {
      state.filterPanelOpen = !state.filterPanelOpen;
      var panel = document.getElementById('cwFilterPanel');
      if (panel) panel.classList.toggle('is-open', state.filterPanelOpen);
    } else if (action === 'reset-filters') {
      state.subject = 'all';
      state.teacher = 'all';
      state.status = 'all';
      state.search = '';
      state.page = 1;
      renderFeed();
    } else if (action === 'prev-page') {
      if (state.page > 1) { state.page--; renderFeed(); }
    } else if (action === 'next-page') {
      state.page++;
      renderFeed();
    } else if (action === 'pick-file') {
      var inp = document.getElementById('cwDetailFileInput');
      if (inp) inp.click();
    } else if (action === 'remove-file') {
      var idx = parseInt(act.getAttribute('data-file-idx'), 10);
      if (!isNaN(idx)) state.selectedFiles.splice(idx, 1);
      state.uploadError = null;
      renderDetails();
    } else if (action === 'preview-file') {
      showModal('preview', {
        name: act.getAttribute('data-file-name'),
        previewText: act.getAttribute('data-file-preview')
      });
    } else if (action === 'download-file') {
      e.stopPropagation();
      triggerLocalDownload(act.getAttribute('data-file-name'));
    } else if (action === 'save-draft') {
      announce('Draft saved locally.');
      if (window.toast) window.toast('Draft saved', 'success');
    } else if (action === 'submit-assignment') {
      submitAssignment();
    } else if (action === 'close-modal') {
      closeModal();
    } else if (action === 'view-submission-after-success') {
      closeModal();
      openDetails(id, 'submission');
    } else if (action === 'toggle-checklist') {
      var btn = act.closest('.cw-panel').querySelector('.cw-mobile-checklist-toggle');
      var box = act.closest('.cw-panel').querySelector('.cw-mobile-checklist');
      if (box) {
        var open = box.classList.toggle('is-open');
        if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      }
    }
  }

  function handleChange(e) {
    if (!isOnPage()) return;
    var id = e.target && e.target.id;
    if (id === 'cwSubjectSelect') { state.subject = e.target.value; state.page = 1; renderFeed(); }
    else if (id === 'cwTeacherSelect') { state.teacher = e.target.value; state.page = 1; renderFeed(); }
    else if (id === 'cwStatusSelect') { state.status = e.target.value; state.page = 1; renderFeed(); }
    else if (id === 'cwSortSelect') { state.sort = e.target.value; state.page = 1; renderFeed(); }
    else if (e.target.matches && e.target.matches('.cw-check-row input')) {
      var row = e.target.closest('.cw-check-row');
      var S = Store();
      var item = S ? S.getById(state.detailId) : null;
      if (!row || !item) return;
      var idx = parseInt(row.getAttribute('data-check-idx'), 10);
      var flags = getChecklist(item);
      if (!isNaN(idx) && idx < flags.length) flags[idx] = e.target.checked;
      row.classList.toggle('is-done', e.target.checked);
      var ck = checklistPct(item);
      // Sync both desktop and mobile checkbox pairs
      var panel = document.getElementById('cwDetails');
      if (panel) {
        Array.prototype.forEach.call(panel.querySelectorAll('.cw-check-row[data-check-idx="' + idx + '"] input'), function (cb) {
          if (cb !== e.target) cb.checked = e.target.checked;
          cb.closest('.cw-check-row').classList.toggle('is-done', e.target.checked);
        });
        Array.prototype.forEach.call(panel.querySelectorAll('.cw-prog-text'), function (el) { el.textContent = ck.pct + '%'; });
        Array.prototype.forEach.call(panel.querySelectorAll('.cw-prog-bar'), function (el) { el.style.width = ck.pct + '%'; });
        Array.prototype.forEach.call(panel.querySelectorAll('.cw-check-summary'), function (el) {
          el.textContent = ck.done + ' of ' + ck.total + ' tasks completed';
        });
      }
    }
  }

  function handleInput(e) {
    if (!isOnPage() || !e.target) return;
    if (e.target.id === 'cwSearchDesktop' || e.target.id === 'cwSearchMobile') {
      state.search = e.target.value || '';
      state.page = 1;
      renderFeed();
    }
  }

  function handleKeyDown(e) {
    if (!isOnPage()) return;
    if (e.key === 'Escape') {
      if (state.modalOpen) { closeModal(); return; }
      if (state.detailId) { closeDetails(false); return; }
      if (state.filterPanelOpen) {
        state.filterPanelOpen = false;
        var p = document.getElementById('cwFilterPanel');
        if (p) p.classList.remove('is-open');
      }
    }
  }

  function syncNavHeight() {
    var nav = document.querySelector('.ngis-navbar');
    if (nav) document.documentElement.style.setProperty('--cw-nav-h', nav.getBoundingClientRect().height + 'px');
  }

  function handleResize() {
    if (!isOnPage()) return;
    syncNavHeight();
    var isDesktop = window.innerWidth >= 768;
    if (state.lastDesktop === null) state.lastDesktop = isDesktop;
    if (state.lastDesktop !== isDesktop) {
      state.lastDesktop = isDesktop;
      state.page = 1;
      renderFeed();
    } else if (!state.detailId) {
      var tabs = document.getElementById('cwMainTabs');
      if (tabs && window.NGIS_MOTION && typeof window.NGIS_MOTION.syncSlidingTabs === 'function') {
        window.NGIS_MOTION.syncSlidingTabs(tabs, true);
      }
    }
  }

  function bindGlobalOnce() {
    if (window.__NGIS_CW_LISTENER_BOUND) return;
    window.__NGIS_CW_LISTENER_BOUND = true;
    document.addEventListener('click', handleClick);
    document.addEventListener('change', handleChange);
    document.addEventListener('input', handleInput);
    document.addEventListener('keydown', handleKeyDown);
    window.addEventListener('resize', handleResize);
    window.addEventListener('popstate', function () {
      if (!isOnPage()) return;
      if (state.detailId && !(history.state && history.state.cwDetails)) closeDetails(true);
      else if (!state.detailId && history.state && history.state.cwDetails) openDetails(history.state.cwDetails);
    });
    document.addEventListener('ngis:page-destroy', function () {
      closeModal();
      var bd = document.getElementById('cwModalBackdrop');
      if (bd && bd.parentNode) bd.parentNode.removeChild(bd);
    });
    document.addEventListener('ngis:page-enter', function () { if (isOnPage()) mount(); });
    document.addEventListener('ngis:page-ready', function () { if (isOnPage()) mount(); });
  }

  function registerPullToRefresh() {
    if (!window.NGIS_REFRESH || typeof window.NGIS_REFRESH.register !== 'function') return false;
    window.NGIS_REFRESH.register({
      category: 'A',
      scope: 'student-assignments',
      canRefresh: function () { return !state.modalOpen; },
      onRefresh: function () {
        if (state.detailId) renderDetails(); else renderFeed();
        return Promise.resolve({ added: 0, updated: 0, removed: 0 });
      }
    });
    return true;
  }

  function mount() {
    if (!isOnPage()) return;
    syncNavHeight();
    readUrlScope();
    if (state.detailId) renderDetails();
    else renderFeed();
    if (!registerPullToRefresh()) window.addEventListener('load', registerPullToRefresh, { once: true });
    requestAnimationFrame(function () {
      syncNavHeight();
      var tabs = document.getElementById('cwMainTabs');
      if (tabs && window.NGIS_MOTION && typeof window.NGIS_MOTION.syncSlidingTabs === 'function') {
        window.NGIS_MOTION.syncSlidingTabs(tabs, true);
      }
    });
  }

  function boot() {
    bindGlobalOnce();
    mount();
    window.NGIS_SA_UI = {
      version: '5.0-zip',
      mount: mount,
      render: function () { if (state.detailId) renderDetails(); else renderFeed(); },
      setTab: function (t) {
        if (t === 'todo') t = 'pending';
        else if (t === 'overdue') t = 'missing';
        else if (t === 'graded') t = 'submitted';
        if (TABS.indexOf(t) !== -1) { state.activeTab = t; state.page = 1; renderFeed(); }
      },
      openAssignment: function (id) { openDetails(id, 'details'); },
      openSubmission: function (id, tab) { openDetails(id, tab === 'feedback' ? 'feedback' : 'submission'); },
      openDetails: function (id) { openDetails(id, 'details'); },
      openSubmit: function (id) { state.selectedFiles = []; state.comments = ''; openDetails(id, 'submit'); },
      attachDemoFile: function (name, sizeBytes) {
        var S = Store();
        var ext = (String(name || 'Essay.pdf').split('.').pop() || 'PDF').toUpperCase();
        state.selectedFiles.push({
          id: 'sel-' + Date.now(),
          name: name || 'Essay.pdf',
          format: ext,
          size: S ? S.formatBytes(sizeBytes || 1258291) : '1.2 MB'
        });
        if (state.detailId) renderDetails();
      }
    };
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})(window, document);
