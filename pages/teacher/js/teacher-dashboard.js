/* ══════════════════════════════════════════════════════════════
   NGIS TEACHER PORTAL — DAILY ACADEMIC WORKSPACE ENGINE
   Renders the approved Teacher Dashboard layout from real,
   permission-scoped backend data:
     · /api/teacher/me               greeting + hero
     · /api/teacher/classes          My Classes / My Students / To Review
     · /api/teacher/exams            Upcoming Examinations + Principal Updates
     · /api/timetables?teacherId=…   Today's Classes
     · /api/academic/transcripts     Academic Report Progress
     · /api/announcements            School Announcements
   Every section implements loading / empty / error states.
   Vanilla JS only — no dependencies, no placeholders.
   ══════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var DAY_NAMES = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  /* null = "not loaded yet" so renders can wait for their inputs. */
  var STATE = {
    teacher: null,
    classes: null,
    exams: null,
    examStats: null,
    transcripts: null,
    announcements: null,
    slots: null
  };

  /* ── Small helpers ─────────────────────────────────────────── */
  function $(sel, root) { return (root || document).querySelector(sel); }

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function icon(name) {
    return '<span data-ngis-icon="' + name + '" aria-hidden="true"></span>';
  }

  function hydrate(el) {
    try { if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(el || document); } catch (e) {}
  }

  function api(path) {
    if (window.NGISAuth && typeof NGISAuth.api === 'function') return NGISAuth.api(path);
    var token = '';
    try { token = localStorage.getItem('ngis_token') || localStorage.getItem('token') || ''; } catch (e) {}
    return fetch(path, { headers: token ? { Authorization: 'Bearer ' + token } : {} })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }

  function payload(res) {
    if (!res) return null;
    if (Array.isArray(res.data)) return res.data;
    return res.data != null ? res.data : null;
  }

  function setText(sel, txt) { var n = $(sel); if (n) n.textContent = txt; }

  function setCount(sel, n) { var el = $(sel); if (el) el.textContent = n ? '· ' + n : ''; }

  function list(arr, sep) {
    return Array.isArray(arr) ? arr.filter(Boolean).join(sep || ' · ') : '';
  }

  function shortDate(iso) {
    if (!iso) return '';
    var d = new Date(String(iso).length <= 10 ? iso + 'T00:00:00' : iso);
    if (isNaN(d.getTime())) return String(iso);
    return MONTHS[d.getMonth()] + ' ' + String(d.getDate()).padStart(2, '0');
  }

  function todayISO() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

  function startOfRange(range) { return String(range || '').split('-')[0].trim(); }

  function toMinutes(hhmm) {
    var p = String(hhmm || '').split(':');
    return p.length === 2 ? (+p[0]) * 60 + (+p[1]) : null;
  }

  function slotStatus(slot) {
    var parts = String(slot.time || '').split('-');
    var s = toMinutes((parts[0] || '').trim());
    var e = toMinutes((parts[1] || '').trim());
    if (s == null || e == null) return '';
    var now = new Date();
    var cur = now.getHours() * 60 + now.getMinutes();
    if (cur >= s && cur < e) return 'now';
    if (cur >= e) return 'done';
    return 'next';
  }

  /* ── Section states ────────────────────────────────────────── */
  function skeletonRows(box, n) {
    var html = '';
    for (var i = 0; i < (n || 3); i++) {
      html += '<div class="tw-row">'
        + '<span class="tw-row-time"><span class="ngis-skeleton-line sm" style="width:54px;display:inline-block;margin:0;"></span></span>'
        + '<span class="tw-row-info">'
        + '<span class="ngis-skeleton-line" style="width:' + (48 + (i % 3) * 14) + '%;"></span>'
        + '<span class="ngis-skeleton-line sm" style="width:' + (28 + (i % 3) * 9) + '%;"></span>'
        + '</span></div>';
    }
    box.innerHTML = html;
  }

  function skeletonStats(box) {
    var html = '';
    for (var i = 0; i < 4; i++) {
      html += '<div class="tw-stat tw-stat--skeleton">'
        + '<div class="tw-stat-top">'
        + '<span class="ngis-skeleton-line lg" style="width:56px;margin:0;"></span>'
        + '<span class="ngis-skeleton-circle" style="width:24px;height:24px;"></span>'
        + '</div>'
        + '<div><span class="ngis-skeleton-line sm" style="width:70%;"></span>'
        + '<span class="ngis-skeleton-line sm" style="width:48%;margin-bottom:0;"></span></div>'
        + '</div>';
    }
    box.innerHTML = html;
  }

  function emptyState(box, iconName, title, desc) {
    box.innerHTML = '<div class="tw-empty">'
      + '<span class="tw-empty-icon">' + icon(iconName) + '</span>'
      + '<div class="tw-empty-title">' + esc(title) + '</div>'
      + (desc ? '<div class="tw-empty-desc">' + esc(desc) + '</div>' : '')
      + '</div>';
    hydrate(box);
  }

  function errorState(box, retryKey) {
    box.innerHTML = '<div class="tw-empty">'
      + '<span class="tw-empty-icon">' + icon('warning') + '</span>'
      + '<div class="tw-empty-title">Couldn\u2019t load this section</div>'
      + '<div class="tw-empty-desc">Please check your connection and try again.</div>'
      + '<button type="button" class="tw-retry" data-tw-retry="' + retryKey + '">'
      + icon('refresh') + '<span>Try Again</span></button>'
      + '</div>';
    hydrate(box);
  }

  function statCard(opts) {
    return '<a class="tw-stat tw-rise" href="' + esc(opts.href || '#') + '">'
      + '<div class="tw-stat-top">'
      + '<span class="tw-stat-value">' + esc(opts.value) + '</span>'
      + '<span class="tw-stat-icon">' + icon(opts.icon) + '</span>'
      + '</div>'
      + '<div>'
      + '<div class="tw-stat-label">' + esc(opts.label) + '</div>'
      + '<div class="tw-stat-sub">' + esc(opts.sub) + '</div>'
      + '</div></a>';
  }

  /* ── Renderers ─────────────────────────────────────────────── */

  function renderStats() {
    var box = $('#twStats');
    if (!box || STATE.classes === null || STATE.exams === null) return;

    var classes = STATE.classes || [];
    var exams = STATE.exams || [];
    var students = classes.reduce(function (sum, c) { return sum + (+c.studentCount || 0); }, 0);
    var toReview = classes.reduce(function (sum, c) { return sum + (+c.pendingSubmissions || 0); }, 0);
    var today = todayISO();
    var upcoming = exams.filter(function (e) { return e.exam_date && e.exam_date >= today; });
    var nextExam = upcoming.slice().sort(function (a, b) { return String(a.exam_date).localeCompare(String(b.exam_date)); })[0];

    box.innerHTML =
      statCard({
        value: classes.length, label: 'My Classes', icon: 'school',
        sub: classes.length === 1 ? 'Assigned this term' : 'Assigned this term',
        href: 'teacher-roster.html'
      }) +
      statCard({
        value: students, label: 'My Students', icon: 'users',
        sub: 'Across all your classes',
        href: 'teacher-roster.html'
      }) +
      statCard({
        value: toReview, label: 'To Review', icon: 'documents',
        sub: toReview ? 'Submissions waiting' : 'Nothing waiting',
        href: 'teacher-submissions.html'
      }) +
      statCard({
        value: upcoming.length, label: 'Upcoming Exams', icon: 'exams',
        sub: nextExam ? 'Next on ' + shortDate(nextExam.exam_date) : 'Nothing scheduled',
        href: 'teacher-exams.html'
      });

    hydrate(box);
  }

  function renderToday() {
    var box = $('#twTodayList');
    if (!box || STATE.slots === null) return;

    var todayName = DAY_NAMES[new Date().getDay()];
    var today = (STATE.slots || [])
      .filter(function (s) { return String(s.day || '') === todayName; })
      .sort(function (a, b) { return (+a.period || 0) - (+b.period || 0); });

    setCount('#twTodayCount', today.length);

    if (!today.length) {
      emptyState(box, 'calendar', 'No classes today',
        'You have no scheduled lessons for ' + todayName + '. Check your weekly timetable.');
      return;
    }

    var firstNext = -1;
    var html = today.map(function (s, i) {
      var st = slotStatus(s);
      if (st === 'next' && firstNext === -1) firstNext = i;
      var badge = '';
      if (st === 'now') badge = '<span class="tw-badge tw-badge--now">Now</span>';
      else if (st === 'done') badge = '<span class="tw-badge tw-badge--done">Done</span>';
      else if (i === firstNext) badge = '<span class="tw-badge tw-badge--next">Next</span>';
      return '<a class="tw-row" href="teacher-timetable.html">'
        + '<span class="tw-row-time">' + esc(startOfRange(s.time) || '—') + '</span>'
        + '<span class="tw-row-info">'
        + '<span class="tw-row-heading">' + esc(s.subject || 'Class') + '</span>'
        + '<span class="tw-row-sub">' + esc(list([s.className, s.room])) + '</span>'
        + '</span>'
        + badge
        + '<span class="tw-row-chevron">' + icon('chevronRight') + '</span>'
        + '</a>';
    }).join('');

    box.innerHTML = html;
    hydrate(box);
  }

  function renderPending() {
    var box = $('#twPendingList');
    if (!box || STATE.classes === null || STATE.exams === null) return;

    var rows = [];

    (STATE.classes || []).forEach(function (c) {
      var n = +c.pendingSubmissions || 0;
      if (n > 0) {
        rows.push({
          href: 'teacher-submissions.html?classId=' + encodeURIComponent(c.id || ''),
          icon: 'documents',
          heading: c.name || 'Class',
          sub: n === 1 ? '1 submission to review' : n + ' submissions to review',
          count: n
        });
      }
    });

    (STATE.exams || []).forEach(function (e) {
      if (String(e.status) === 'draft') {
        rows.push({
          href: 'teacher-exams.html',
          icon: 'exams',
          heading: e.title || (e.subject + ' — ' + (e.exam_type_label || 'Exam')),
          sub: 'Draft exam · finish and submit for review',
          count: ''
        });
      }
    });

    setCount('#twPendingCount', rows.length);

    if (!rows.length) {
      emptyState(box, 'checkCircle', 'You\u2019re all caught up', 'No grading or exam drafts need your attention right now.');
      return;
    }

    box.innerHTML = rows.slice(0, 6).map(function (r) {
      return '<a class="tw-row" href="' + esc(r.href) + '">'
        + '<span class="tw-row-icon">' + icon(r.icon) + '</span>'
        + '<span class="tw-row-info">'
        + '<span class="tw-row-heading">' + esc(r.heading) + '</span>'
        + '<span class="tw-row-sub">' + esc(r.sub) + '</span>'
        + '</span>'
        + (r.count ? '<span class="tw-row-count">' + esc(r.count) + '</span>' : '')
        + '<span class="tw-row-chevron">' + icon('chevronRight') + '</span>'
        + '</a>';
    }).join('');
    hydrate(box);
  }

  function renderUpdates() {
    var box = $('#twUpdatesList');
    if (!box || STATE.exams === null || STATE.transcripts === null) return;

    var rows = [];

    (STATE.exams || []).forEach(function (e) {
      var title = e.title || (e.subject + ' — ' + (e.exam_type_label || 'Exam'));
      if (String(e.status) === 'needs_correction' || (e.correction_notes && String(e.status) !== 'draft')) {
        rows.push({
          order: 0, icon: 'warning', tone: 'tw-row--attention',
          heading: 'Changes requested on ' + title,
          sub: e.correction_notes || 'Review the Principal\u2019s feedback and resubmit.'
        });
      } else if (String(e.status) === 'approved') {
        rows.push({ order: 1, icon: 'checkCircle', heading: 'Exam approved — ' + title, sub: 'Cleared by the Principal.' });
      } else if (String(e.status) === 'published') {
        rows.push({ order: 2, icon: 'megaphone', heading: 'Exam published — ' + title, sub: 'Schedule is now visible to students.' });
      }
    });

    (STATE.transcripts || []).forEach(function (t) {
      if (String(t.workflow) === 'needs_revision') {
        rows.push({
          order: 0, icon: 'warning', tone: 'tw-row--attention',
          heading: 'Report needs revision',
          sub: list([t.studentName, t.reportingPeriod || t.term])
        });
      } else if (String(t.workflow) === 'published') {
        rows.push({
          order: 3, icon: 'checkCircle',
          heading: 'Report published',
          sub: list([t.studentName, t.reportingPeriod || t.term])
        });
      }
    });

    rows.sort(function (a, b) { return a.order - b.order; });
    var shown = rows.slice(0, 5);
    setCount('#twUpdatesCount', rows.length);

    if (!shown.length) {
      emptyState(box, 'shield', 'No updates from the Principal', 'Approvals, correction requests and published reports appear here.');
      return;
    }

    box.innerHTML = shown.map(function (r) {
      return '<a class="tw-row' + (r.tone ? ' ' + r.tone : '') + '" href="' + (r.order === 3 ? 'teacher-reports.html' : 'teacher-exams.html') + '">'
        + '<span class="tw-row-icon">' + icon(r.icon) + '</span>'
        + '<span class="tw-row-info">'
        + '<span class="tw-row-heading">' + esc(r.heading) + '</span>'
        + '<span class="tw-row-sub tw-row-sub--two">' + esc(r.sub) + '</span>'
        + '</span>'
        + '<span class="tw-row-chevron">' + icon('chevronRight') + '</span>'
        + '</a>';
    }).join('');
    hydrate(box);
  }

  function renderExams() {
    var box = $('#twExamsList');
    if (!box || STATE.exams === null) return;

    var today = todayISO();
    var upcoming = (STATE.exams || [])
      .filter(function (e) { return e.exam_date && e.exam_date >= today; })
      .sort(function (a, b) {
        var d = String(a.exam_date).localeCompare(String(b.exam_date));
        return d !== 0 ? d : String(a.start_time || '').localeCompare(String(b.start_time || ''));
      });

    setCount('#twExamsCount', upcoming.length);

    if (!upcoming.length) {
      emptyState(box, 'exams', 'No upcoming examinations', 'Scheduled examinations for your classes will appear here.');
      return;
    }

    box.innerHTML = upcoming.slice(0, 5).map(function (e) {
      var badge = '';
      if (String(e.status) === 'needs_correction') badge = '<span class="tw-badge tw-badge--next">Action needed</span>';
      else if (String(e.status) === 'draft') badge = '<span class="tw-badge tw-badge--done">Draft</span>';
      var sub = list([
        e.start_time ? e.start_time + (e.end_time ? '–' + e.end_time : '') : '',
        Array.isArray(e.classes) && e.classes.length ? e.classes.join(', ') : '',
        e.room_name
      ]);
      return '<a class="tw-row" href="teacher-exams.html">'
        + '<span class="tw-row-time">' + esc(shortDate(e.exam_date)) + '</span>'
        + '<span class="tw-row-info">'
        + '<span class="tw-row-heading">' + esc(e.subject || e.title || 'Examination') + '</span>'
        + '<span class="tw-row-sub">' + esc(sub) + '</span>'
        + '</span>'
        + badge
        + '<span class="tw-row-chevron">' + icon('chevronRight') + '</span>'
        + '</a>';
    }).join('');
    hydrate(box);
  }

  function renderProgress() {
    var box = $('#twReportProgress');
    if (!box || STATE.transcripts === null) return;

    var all = STATE.transcripts || [];
    var total = all.length;
    setCount('#twReportCount', total);

    if (!total) {
      emptyState(box, 'report', 'No academic reports yet', 'Report cards you generate for your classes will be tracked here.');
      return;
    }

    function bucket(pred) { return all.filter(pred).length; }
    var published = bucket(function (t) { return String(t.workflow) === 'published'; });
    var pending = bucket(function (t) { return String(t.workflow) === 'pending_approval'; });
    var revision = bucket(function (t) { return String(t.workflow) === 'needs_revision'; });
    var draft = bucket(function (t) { return String(t.workflow) === 'draft'; });

    var rows = [
      { label: 'Published', value: published, tone: '' },
      { label: 'Awaiting approval', value: pending, tone: 'tw-progress-fill--amber' },
      { label: 'Needs revision', value: revision, tone: 'tw-progress-fill--red' },
      { label: 'Draft', value: draft, tone: 'tw-progress-fill--muted' }
    ];

    box.innerHTML = rows.map(function (r) {
      var pct = total ? Math.round((r.value / total) * 100) : 0;
      return '<div class="tw-progress-row">'
        + '<div class="tw-progress-top"><span>' + esc(r.label) + '</span>'
        + '<span class="tw-progress-val">' + r.value + ' <span class="tw-progress-pct">(' + pct + '%)</span></span></div>'
        + '<div class="tw-progress-track"><div class="tw-progress-fill ' + r.tone + '" style="width:' + pct + '%"></div></div>'
        + '</div>';
    }).join('');
    hydrate(box);
  }

  function renderAnnouncements() {
    var box = $('#twAnnouncementsList');
    if (!box || STATE.announcements === null) return;

    var items = (STATE.announcements || []).filter(function (a) {
      var aud = String(a.audience || 'all').toLowerCase();
      return aud === 'all' || aud.indexOf('teacher') !== -1 || aud.indexOf('faculty') !== -1;
    }).sort(function (a, b) {
      if (!!b.pinned !== !!a.pinned) return b.pinned ? 1 : -1;
      return String(b.date || '').localeCompare(String(a.date || ''));
    });

    setCount('#twAnnCount', items.length);

    if (!items.length) {
      emptyState(box, 'megaphone', 'No announcements', 'School announcements will show up here.');
      return;
    }

    box.innerHTML = items.slice(0, 4).map(function (a) {
      return '<a class="tw-row" href="../shared/announcements.html?portal=teacher">'
        + '<span class="tw-row-icon">' + icon(a.pinned ? 'flag' : 'megaphone') + '</span>'
        + '<span class="tw-row-info">'
        + '<span class="tw-row-heading">' + esc(a.title || 'Announcement') + '</span>'
        + '<span class="tw-row-sub tw-row-sub--two">' + esc(a.message || '') + '</span>'
        + '</span>'
        + '<span class="tw-row-time" style="min-width:auto;color:#94A3B8;font-weight:400;">' + esc(shortDate(a.date)) + '</span>'
        + '</a>';
    }).join('');
    hydrate(box);
  }

  function renderHero() {
    var teacher = STATE.teacher || {};
    var hour = new Date().getHours();
    var greet = hour < 12 ? 'Good morning' : (hour < 18 ? 'Good afternoon' : 'Good evening');
    setText('#twHeroGreeting', greet + (teacher.name ? ', ' + teacher.name : ''));
    setText('#twHeroDate', new Date().toLocaleDateString(undefined, {
      weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'
    }));
    updateHeroSub();
  }

  function updateHeroSub() {
    var teacher = STATE.teacher || {};
    var bits = [];
    if (teacher.department) bits.push(teacher.department);
    if (STATE.classes !== null) {
      var n = STATE.classes.length;
      bits.push(n + (n === 1 ? ' class assigned' : ' classes assigned'));
    }
    setText('#twHeroSub', bits.join(' · ') || 'Your teaching workspace');
  }

  /* ── Loaders ───────────────────────────────────────────────── */

  function loadMe() {
    return api('/api/teacher/me').then(function (res) {
      var d = payload(res) || {};
      STATE.teacher = d.teacher || window.NGIS_CURRENT_TEACHER || {};
      renderHero();
      return STATE.teacher;
    }, function () {
      STATE.teacher = window.NGIS_CURRENT_TEACHER || {};
      renderHero();
      return STATE.teacher;
    });
  }

  function loadClasses() {
    var box = $('#twStats');
    return api('/api/teacher/classes').then(function (res) {
      STATE.classes = payload(res) || [];
      renderStats(); renderPending(); updateHeroSub();
    }, function () {
      STATE.classes = [];
      if (box && STATE.exams !== null) errorState(box, 'stats');
      var p = $('#twPendingList'); if (p) errorState(p, 'pending');
    });
  }

  function loadExams() {
    return api('/api/teacher/exams').then(function (res) {
      STATE.exams = (res && Array.isArray(res.data)) ? res.data : [];
      STATE.examStats = (res && res.stats) || null;
      renderStats(); renderPending(); renderExams(); renderUpdates();
    }, function () {
      STATE.exams = [];
      var e = $('#twExamsList'); if (e) errorState(e, 'exams');
      var u = $('#twUpdatesList'); if (u) errorState(u, 'updates');
    });
  }

  function loadSlots(teacherId) {
    var box = $('#twTodayList');
    return api('/api/timetables?teacherId=' + encodeURIComponent(teacherId || 'all')).then(function (res) {
      STATE.slots = payload(res) || [];
      renderToday();
    }, function () {
      STATE.slots = [];
      if (box) errorState(box, 'today');
    });
  }

  function loadTranscripts() {
    return api('/api/academic/transcripts').then(function (res) {
      STATE.transcripts = payload(res) || [];
      renderProgress(); renderUpdates();
    }, function () {
      STATE.transcripts = [];
      var p = $('#twReportProgress'); if (p) errorState(p, 'progress');
      var u = $('#twUpdatesList'); if (u) errorState(u, 'updates');
    });
  }

  function loadAnnouncements() {
    return api('/api/announcements').then(function (res) {
      STATE.announcements = payload(res) || [];
      renderAnnouncements();
    }, function () {
      STATE.announcements = [];
      var a = $('#twAnnouncementsList'); if (a) errorState(a, 'announcements');
    });
  }

  var RETRY = {
    stats: function () { return Promise.all([loadClasses(), loadExams()]); },
    pending: function () { return Promise.all([loadClasses(), loadExams()]); },
    updates: function () { return Promise.all([loadExams(), loadTranscripts()]); },
    today: function () { return loadSlots(STATE.teacher && STATE.teacher.id); },
    exams: loadExams,
    progress: loadTranscripts,
    announcements: loadAnnouncements
  };

  function retry(key) {
    var fn = RETRY[key];
    if (!fn) return;
    var box = {
      stats: '#twStats', pending: '#twPendingList', updates: '#twUpdatesList',
      today: '#twTodayList', exams: '#twExamsList', progress: '#twReportProgress',
      announcements: '#twAnnouncementsList'
    }[key];
    var el = box ? $(box) : null;
    if (el && (key === 'stats')) skeletonStats(el);
    else if (el) skeletonRows(el, 3);
    fn();
  }

  /* ── Boot ──────────────────────────────────────────────────── */

  function showInitialSkeletons() {
    var stats = $('#twStats'); if (stats) skeletonStats(stats);
    ['#twTodayList', '#twPendingList', '#twUpdatesList', '#twExamsList', '#twAnnouncementsList'].forEach(function (sel) {
      var el = $(sel); if (el) skeletonRows(el, 3);
    });
    var prog = $('#twReportProgress');
    if (prog) skeletonRows(prog, 4);
  }

  function boot() {
    if (!$('#twStats')) return;               // not the dashboard page
    showInitialSkeletons();

    document.addEventListener('click', function (e) {
      var btn = e.target.closest && e.target.closest('[data-tw-retry]');
      if (btn) { e.preventDefault(); retry(btn.getAttribute('data-tw-retry')); }
    });

    loadMe().then(function (teacher) {
      loadClasses();
      loadExams();
      loadTranscripts();
      loadAnnouncements();
      loadSlots(teacher && teacher.id);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
