/* ============================================================================
   NGIS Teacher Dashboard — Daily Academic Workspace Engine (v2.0)
   100% Frontend-Only DEMO Architecture:
     - Computes ALL summary statistics, Today's Classes, Pending Actions,
       Principal Updates, Upcoming Examinations, Academic Report Progress,
       and School Announcements from one unified, consistent local dataset.
     - Zero backend /api/teacher/* calls, zero hardcoded mismatched numbers.
     - Reuses NGIS_MENU / NGIS_SHEET for contextual actions & detail previews.
     - Supports SPA re-entry, pull-to-refresh, reduced motion & scroll lock.
   ============================================================================ */
(function (window, document) {
  'use strict';

  var DAY_NAMES = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var STORAGE_KEY = 'ngis_teacher_dashboard_demo_v2';

  var state = {
    data: null,
    lastUpdated: null,
    hasRefreshed: false
  };

  function $(sel, root) { return (root || document).querySelector(sel); }

  function esc(val) {
    return String(val == null ? '' : val).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function icon(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') {
      return window.NGIS.icon(name, size || 18);
    }
    return '<span data-ngis-icon="' + esc(name) + '"' + (size ? ' data-icon-size="' + size + '"' : '') + ' aria-hidden="true"></span>';
  }

  function hydrate(el) {
    if (!el || !window.NGIS) return;
    if (typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(el);
    else if (typeof window.NGIS.hydrateIcons === 'function') window.NGIS.hydrateIcons(el);
  }

  function todayISO() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

  function plusDaysISO(days) {
    var d = new Date(Date.now() + days * 86400 * 1000);
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

  function shortDate(iso) {
    if (!iso) return '';
    var d = new Date(String(iso).length <= 10 ? iso + 'T00:00:00' : iso);
    if (isNaN(d.getTime())) return String(iso);
    return MONTHS[d.getMonth()] + ' ' + String(d.getDate()).padStart(2, '0');
  }

  function toMinutes(hhmm) {
    var p = String(hhmm || '').split(':');
    return p.length === 2 ? (+p[0]) * 60 + (+p[1]) : null;
  }

  function resolveTeacherProfile() {
    var u = null;
    try {
      u = JSON.parse(localStorage.getItem('ngis_user') || localStorage.getItem('user') || 'null');
    } catch (_) {}
    var name = (u && (u.fullName || u.name)) || (window.NGIS_CURRENT_TEACHER && window.NGIS_CURRENT_TEACHER.name) || 'Dr. Sarah Jenkins';
    return {
      id: (u && u.id) || 'demo-teacher-1',
      name: name,
      department: (u && u.department) || 'Mathematics & Science'
    };
  }

  /* ── Unified Scoped Local Teacher Demonstration Dataset ─────────────── */
  function buildDefaultDataset() {
    var todayName = DAY_NAMES[new Date().getDay()];
    var classes = [
      { id: 'cls-10a', name: 'Grade 10A', subject: 'Advanced Mathematics', studentCount: 30, pendingSubmissions: 3, pendingTitle: 'Grade 10A — Cell Biology Lab' },
      { id: 'cls-10b', name: 'Grade 10B', subject: 'Physics', studentCount: 28, pendingSubmissions: 0 },
      { id: 'cls-11a', name: 'Grade 11A', subject: 'Chemistry', studentCount: 29, pendingSubmissions: 0 },
      { id: 'cls-11b', name: 'Grade 11B', subject: 'Advanced Mathematics', studentCount: 27, pendingSubmissions: 4, pendingTitle: 'Grade 11B — Integration Quiz' },
      { id: 'cls-11c', name: 'Grade 11C', subject: 'Biology', studentCount: 28, pendingSubmissions: 0 },
      { id: 'cls-12a', name: 'Grade 12A', subject: 'Calculus', studentCount: 29, pendingSubmissions: 0 },
      { id: 'cls-12b', name: 'Grade 12B', subject: 'Physics & Lab', studentCount: 28, pendingSubmissions: 0 }
    ];

    var timetableSlots = [
      { id: 'sl-1', day: todayName, period: 1, start: '08:00', end: '09:00', subject: 'Advanced Mathematics', className: 'Grade 10A', room: 'Room 302' },
      { id: 'sl-2', day: todayName, period: 2, start: '09:15', end: '10:15', subject: 'Chemistry Practicum', className: 'Grade 11A', room: 'Science Lab 2' },
      { id: 'sl-3', day: todayName, period: 4, start: '13:30', end: '14:30', subject: 'Advanced Mathematics', className: 'Grade 11B', room: 'Room 304' },
      { id: 'sl-4', day: todayName, period: 5, start: '15:00', end: '16:00', subject: 'Physics & Lab', className: 'Grade 12B', room: 'Physics Lab 1' }
    ];

    var exams = [
      {
        id: 'ex-chem-draft',
        title: 'Chemistry Practicum',
        subject: 'Chemistry Practicum',
        classes: ['Grade 11A'],
        exam_date: plusDaysISO(3),
        start_time: '09:00',
        end_time: '10:30',
        room_name: 'Lab 202',
        status: 'draft'
      },
      {
        id: 'ex-math-mid',
        title: 'Advanced Mathematics — Term Quiz',
        subject: 'Advanced Mathematics',
        classes: ['Grade 10A', 'Grade 11B'],
        exam_date: plusDaysISO(5),
        start_time: '08:30',
        end_time: '10:00',
        room_name: 'Room 302',
        status: 'published'
      },
      {
        id: 'ex-phy-lab',
        title: 'Physics — Mechanics Assessment',
        subject: 'Physics',
        classes: ['Grade 12B'],
        exam_date: plusDaysISO(9),
        start_time: '13:30',
        end_time: '15:00',
        room_name: 'Hall B',
        status: 'approved'
      },
      {
        id: 'ex-wh-corr',
        title: 'World History Examination',
        subject: 'World History',
        classes: ['Grade 10A'],
        exam_date: plusDaysISO(6),
        start_time: '10:30',
        end_time: '12:00',
        room_name: 'Room 301',
        status: 'needs_correction',
        correction_notes: 'Please include the primary source appendix and specify the rubric weighting for Section B essay responses before final publication.'
      },
      {
        id: 'ex-past-bio',
        title: 'Biology — Unit 2 Quiz',
        subject: 'Biology',
        classes: ['Grade 11C'],
        exam_date: plusDaysISO(-4),
        start_time: '08:00',
        end_time: '09:00',
        room_name: 'Room 204',
        status: 'published'
      }
    ];

    var reports = [
      { id: 'rep-1', studentName: 'Bopha Devi', term: 'Term 2', workflow: 'published' },
      { id: 'rep-2', studentName: 'Bormey Sen', term: 'Term 2', workflow: 'published' },
      { id: 'rep-3', studentName: 'Chantrea Seng', term: 'Term 2', workflow: 'published' },
      { id: 'rep-4', studentName: 'Chenda Sam', term: 'Term 2', workflow: 'published' },
      { id: 'rep-5', studentName: 'Dara Chan', term: 'Term 2', workflow: 'published' },
      { id: 'rep-6', studentName: 'Kosal Nhem', term: 'Term 2', workflow: 'published' },
      { id: 'rep-7', studentName: 'Sokha Meas', term: 'Term 2', workflow: 'pending_approval' },
      { id: 'rep-8', studentName: 'Sovann Lim', term: 'Term 2', workflow: 'pending_approval' },
      { id: 'rep-9', studentName: 'Vanna Keo', term: 'Term 2', workflow: 'pending_approval' }
    ];

    var principalUpdates = [
      {
        id: 'pu-1',
        kind: 'correction',
        title: 'Changes requested',
        subtitle: 'World History Examination',
        timeLabel: 'Today, 10:30 AM',
        detail: 'Please provide the primary source appendix and clarify Section B rubric weighting so the examination can be approved for publication.',
        href: 'teacher-exams.html'
      },
      {
        id: 'pu-2',
        kind: 'published',
        title: 'Exam published',
        subtitle: 'Advanced Mathematics — Term Quiz',
        timeLabel: 'Yesterday',
        detail: 'Your examination notice for Grade 10A and Grade 11B has been published and is now visible on student exam calendars.',
        href: 'teacher-exams.html'
      },
      {
        id: 'pu-3',
        kind: 'approved',
        title: 'Exam approved',
        subtitle: 'Physics — Mechanics Assessment',
        timeLabel: shortDate(plusDaysISO(-2)),
        detail: 'Approved by the Principal Office. Room Hall B is reserved for the assessment window.',
        href: 'teacher-exams.html'
      },
      {
        id: 'pu-4',
        kind: 'published',
        title: 'Reports published',
        subtitle: '6 Grade 11B Term 2 transcripts released',
        timeLabel: shortDate(plusDaysISO(-3)),
        detail: 'Six verified Term 2 academic reports have been approved and released to student and parent portals.',
        href: 'teacher-reports.html'
      }
    ];

    var announcements = [
      {
        id: 'ann-1',
        title: 'Semester 2 Examination Moderation Guidelines',
        category: 'Academics',
        date: plusDaysISO(-1),
        pinned: true,
        body: 'Faculty members should submit final examination papers and grading rubrics at least five working days prior to the scheduled assessment date for Principal review.'
      },
      {
        id: 'ann-2',
        title: '2026 Inter-Campus STEM & Robotics Showcase',
        category: 'Campus Life',
        date: plusDaysISO(-3),
        pinned: false,
        body: 'Mentoring teachers for participating Grade 10–12 robotics teams should verify lab safety checklists and report to Hall A by 08:30 AM on showcase morning.'
      },
      {
        id: 'ann-3',
        title: 'Parent–Teacher Conference Booking Window Opens',
        category: 'Faculty Notice',
        date: plusDaysISO(-5),
        pinned: false,
        body: 'Homeroom and subject teachers are asked to confirm their office consultation availability for next Friday afternoon via the Academic Calendar.'
      }
    ];

    return {
      classes: classes,
      timetableSlots: timetableSlots,
      exams: exams,
      reports: reports,
      principalUpdates: principalUpdates,
      announcements: announcements
    };
  }

  function loadDataset() {
    if (window.NGIS_TEACHER_DEMO_OVERRIDE && typeof window.NGIS_TEACHER_DEMO_OVERRIDE === 'object') {
      return window.NGIS_TEACHER_DEMO_OVERRIDE;
    }
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (parsed && Array.isArray(parsed.classes) && Array.isArray(parsed.exams)) {
          return parsed;
        }
      }
    } catch (_) {}
    var seeded = buildDefaultDataset();
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(seeded)); } catch (_) {}
    return seeded;
  }

  /* ── Detail Modal (Principal Updates & Announcements) ────────────────── */
  function closeDetailModal() {
    var prev = document.getElementById('twDetailBackdrop');
    if (prev) prev.remove();
    document.body.classList.remove('tw-modal-open');
  }

  function openDetailModal(opts) {
    closeDetailModal();
    var opener = document.activeElement;
    var bd = document.createElement('div');
    bd.id = 'twDetailBackdrop';
    bd.className = 'tw-detail-backdrop';
    bd.setAttribute('role', 'dialog');
    bd.setAttribute('aria-modal', 'true');
    bd.setAttribute('aria-label', opts.title || 'Details');

    bd.innerHTML =
      '<div class="tw-detail-card">' +
        '<div class="tw-detail-head">' +
          '<h3 class="tw-detail-title">' + esc(opts.title) + '</h3>' +
          '<button type="button" class="tw-detail-close" aria-label="Close">' + icon('close', 18) + '</button>' +
        '</div>' +
        '<div class="tw-detail-body">' +
          (opts.meta ? '<div class="tw-detail-meta">' + esc(opts.meta) + '</div>' : '') +
          '<p style="margin:0;">' + esc(opts.body || '') + '</p>' +
        '</div>' +
        '<div class="tw-detail-foot">' +
          '<button type="button" class="tw-btn tw-btn--outline" data-tw-close="1">Close</button>' +
          (opts.href ? '<a class="tw-btn tw-btn--primary" href="' + esc(opts.href) + '">' + esc(opts.cta || 'Open Module') + '</a>' : '') +
        '</div>' +
      '</div>';

    document.body.appendChild(bd);
    document.body.classList.add('tw-modal-open');
    hydrate(bd);

    function dismiss() {
      document.removeEventListener('keydown', onEsc);
      closeDetailModal();
      if (opener && typeof opener.focus === 'function') {
        try { opener.focus({ preventScroll: true }); } catch (_) {}
      }
    }
    function onEsc(e) {
      if (e.key === 'Escape') { e.preventDefault(); dismiss(); }
    }
    document.addEventListener('keydown', onEsc);
    bd.addEventListener('click', function (e) { if (e.target === bd) dismiss(); });
    bd.querySelector('.tw-detail-close').addEventListener('click', dismiss);
    bd.querySelector('[data-tw-close="1"]').addEventListener('click', dismiss);
  }

  /* ── Section Renderers ──────────────────────────────────────────────── */
  function renderWelcome() {
    var teacher = resolveTeacherProfile();
    var now = new Date();
    var hour = now.getHours();
    var greet = hour < 12 ? 'Good morning' : (hour < 18 ? 'Good afternoon' : 'Good evening');

    var dateEl = $('#twHeroDate');
    var greetEl = $('#twHeroGreeting');
    var updEl = $('#twUpdatedText');

    if (dateEl) {
      dateEl.textContent = now.toLocaleDateString(undefined, {
        weekday: 'long', month: 'long', day: 'numeric', year: 'numeric'
      });
    }
    if (greetEl) {
      greetEl.textContent = greet + ', ' + teacher.name;
    }
    if (updEl) {
      updEl.textContent = state.hasRefreshed && state.lastUpdated
        ? relativeUpdateText(state.lastUpdated)
        : 'Not refreshed yet';
    }
  }

  function relativeUpdateText(when) {
    var secs = Math.max(0, Math.floor((Date.now() - when.getTime()) / 1000));
    if (secs < 45) return 'Updated just now';
    var mins = Math.floor(secs / 60);
    if (mins < 60) return 'Updated ' + mins + ' min ago';
    var hrs = Math.floor(mins / 60);
    return 'Updated ' + hrs + (hrs === 1 ? ' hour ago' : ' hours ago');
  }

  function resolveSlotStatus(slot) {
    var s = toMinutes(slot.start);
    var e = toMinutes(slot.end);
    if (s == null || e == null) return 'upcoming';
    var now = new Date();
    var cur = now.getHours() * 60 + now.getMinutes();
    if (cur >= s && cur < e) return 'now';
    if (cur >= e) return 'done';
    return 'upcoming';
  }

  function renderTodayClasses() {
    var box = $('#twTodayList');
    var cntEl = $('#twTodayCount');
    if (!box || !state.data) return;

    var todayName = DAY_NAMES[new Date().getDay()];
    var allToday = (state.data.timetableSlots || [])
      .filter(function (s) { return !s.day || String(s.day) === todayName; })
      .sort(function (a, b) { return (Number(a.period) || 0) - (Number(b.period) || 0); });

    if (cntEl) cntEl.textContent = allToday.length ? '(' + allToday.length + ')' : '';

    if (!allToday.length) {
      box.innerHTML =
        '<div class="tw-empty">' +
          '<span class="tw-empty-icon">' + icon('calendar', 18) + '</span>' +
          '<span>No classes today.</span>' +
        '</div>';
      hydrate(box);
      return;
    }

    // Prioritize: current class -> upcoming classes -> recently completed (max 5)
    var enriched = allToday.map(function (s) {
      var st = resolveSlotStatus(s);
      var prio = st === 'now' ? 0 : (st === 'upcoming' ? 1 : 2);
      return { slot: s, status: st, prio: prio };
    });
    enriched.sort(function (a, b) {
      if (a.prio !== b.prio) return a.prio - b.prio;
      return (Number(a.slot.period) || 0) - (Number(b.slot.period) || 0);
    });
    var visible = enriched.slice(0, 5);
    // Keep chronological order inside display for easy scanning
    visible.sort(function (a, b) { return (Number(a.slot.period) || 0) - (Number(b.slot.period) || 0); });

    var firstUpcomingMarked = false;
    box.innerHTML = visible.map(function (entry) {
      var s = entry.slot;
      var st = entry.status;
      var badge = '';
      if (st === 'now') {
        badge = '<span class="tw-row-pill tw-row-pill--now">In Class</span>';
      } else if (st === 'upcoming' && !firstUpcomingMarked) {
        firstUpcomingMarked = true;
        badge = '<span class="tw-row-pill tw-row-pill--next">Up Next</span>';
      } else if (st === 'done') {
        badge = '<span class="tw-row-pill tw-row-pill--done">Completed</span>';
      }

      var meta = [s.className, s.room].filter(Boolean).join(' · ');
      var metaInline = '<span class="tw-row-time-inline">' + esc(s.start || '—') + ' · </span>' + esc(meta);
      return (
        '<a class="tw-row tw-row--schedule" href="teacher-calendar.html">' +
          '<span class="tw-row-time">' + esc(s.start || '—') + '</span>' +
          '<div class="tw-row-info">' +
            '<span class="tw-row-heading" title="' + esc(s.subject) + '">' + esc(s.subject) + '</span>' +
            '<span class="tw-row-sub">' + metaInline + '</span>' +
          '</div>' +
          '<div class="tw-row-trailing">' +
            badge +
            '<span class="tw-row-chevron">' + icon('chevronRight', 16) + '</span>' +
          '</div>' +
        '</a>'
      );
    }).join('');
    hydrate(box);
  }

  function renderPendingActions() {
    var box = $('#twPendingList');
    var cntEl = $('#twPendingCount');
    if (!box || !state.data) return;

    var actions = [];

    (state.data.classes || []).forEach(function (c) {
      var n = Number(c.pendingSubmissions) || 0;
      if (n > 0) {
        actions.push({
          prio: 1,
          icon: 'documents',
          title: c.pendingTitle || c.name,
          sub: n === 1 ? '1 submission awaiting grading' : n + ' submissions awaiting grading',
          count: n,
          href: 'teacher-submissions.html?classId=' + encodeURIComponent(c.id || '')
        });
      }
    });

    (state.data.exams || []).forEach(function (e) {
      if (e.status === 'needs_correction') {
        actions.push({
          prio: 0,
          icon: 'warning',
          attention: true,
          title: e.title || e.subject,
          sub: 'Principal requested corrections',
          href: 'teacher-exams.html'
        });
      } else if (e.status === 'draft') {
        actions.push({
          prio: 2,
          icon: 'exams',
          title: e.title || e.subject,
          sub: 'Examination draft requires completion',
          href: 'teacher-exams.html'
        });
      }
    });

    (state.data.reports || []).forEach(function (rep) {
      if (rep.workflow === 'needs_revision') {
        actions.push({
          prio: 0,
          icon: 'report',
          attention: true,
          title: rep.studentName + ' — ' + rep.term,
          sub: 'Academic report requires revision',
          href: 'teacher-reports.html'
        });
      }
    });

    actions.sort(function (a, b) { return a.prio - b.prio; });
    if (cntEl) cntEl.textContent = actions.length ? '(' + actions.length + ')' : '';

    if (!actions.length) {
      box.innerHTML =
        '<div class="tw-empty">' +
          '<span class="tw-empty-icon">' + icon('checkCircle', 18) + '</span>' +
          '<span>You’re all caught up.</span>' +
        '</div>';
      hydrate(box);
      return;
    }

    box.innerHTML = actions.slice(0, 4).map(function (a) {
      return (
        '<a class="tw-row' + (a.attention ? ' tw-row--attention' : '') + '" href="' + esc(a.href) + '">' +
          '<span class="tw-row-icon">' + icon(a.icon, 18) + '</span>' +
          '<div class="tw-row-info">' +
            '<span class="tw-row-heading" title="' + esc(a.title) + '">' + esc(a.title) + '</span>' +
            '<span class="tw-row-sub">' + esc(a.sub) + '</span>' +
          '</div>' +
          '<div class="tw-row-trailing">' +
            (a.count ? '<span class="tw-row-pill tw-row-pill--count">' + esc(a.count) + '</span>' : '') +
            '<span class="tw-row-chevron">' + icon('chevronRight', 16) + '</span>' +
          '</div>' +
        '</a>'
      );
    }).join('');
    hydrate(box);
  }

  function renderPrincipalUpdates() {
    var box = $('#twUpdatesList');
    var cntEl = $('#twUpdatesCount');
    if (!box || !state.data) return;

    var updates = (state.data.principalUpdates || []).slice();
    if (cntEl) cntEl.textContent = updates.length ? '(' + updates.length + ')' : '';

    if (!updates.length) {
      box.innerHTML =
        '<div class="tw-empty">' +
          '<span class="tw-empty-icon">' + icon('info', 18) + '</span>' +
          '<span>No recent updates.</span>' +
        '</div>';
      hydrate(box);
      return;
    }

    box.innerHTML = updates.slice(0, 4).map(function (u) {
      var isCorr = u.kind === 'correction';
      var ic = isCorr ? 'warning' : (u.kind === 'approved' ? 'checkCircle' : 'megaphone');
      var subLine = [u.subtitle, u.timeLabel].filter(Boolean).join(' · ');
      return (
        '<button type="button" class="tw-row' + (isCorr ? ' tw-row--attention' : '') + '" data-tw-update="' + esc(u.id) + '">' +
          '<span class="tw-row-icon">' + icon(ic, 18) + '</span>' +
          '<div class="tw-row-info">' +
            '<span class="tw-row-heading tw-row-heading--wrap">' + esc(u.title) + '</span>' +
            '<span class="tw-row-sub">' + esc(subLine) + '</span>' +
          '</div>' +
          '<div class="tw-row-trailing">' +
            '<span class="tw-row-chevron">' + icon('chevronRight', 16) + '</span>' +
          '</div>' +
        '</button>'
      );
    }).join('');
    hydrate(box);

    box.querySelectorAll('[data-tw-update]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var id = btn.getAttribute('data-tw-update');
        var item = updates.find(function (x) { return x.id === id; });
        if (!item) return;
        openDetailModal({
          title: item.title + ' — ' + item.subtitle,
          meta: 'Principal Office · ' + (item.timeLabel || ''),
          body: item.detail,
          href: item.href,
          cta: item.href === 'teacher-reports.html' ? 'Open Reports' : 'Open Examinations'
        });
      });
    });
  }

  function renderUpcomingExams() {
    var box = $('#twExamsList');
    var cntEl = $('#twExamsCount');
    if (!box || !state.data) return;

    var today = todayISO();
    var upcoming = (state.data.exams || [])
      .filter(function (e) { return e.exam_date && e.exam_date >= today; })
      .sort(function (a, b) { return String(a.exam_date).localeCompare(String(b.exam_date)); });

    if (cntEl) cntEl.textContent = upcoming.length ? '(' + upcoming.length + ')' : '';

    if (!upcoming.length) {
      box.innerHTML =
        '<div class="tw-empty">' +
          '<span class="tw-empty-icon">' + icon('exams', 18) + '</span>' +
          '<span>No upcoming examinations.</span>' +
        '</div>';
      hydrate(box);
      return;
    }

    var statusLabels = {
      published: { text: 'Published', cls: 'tw-row-pill--now' },
      approved: { text: 'Approved', cls: 'tw-row-pill--next' },
      draft: { text: 'Draft', cls: 'tw-row-pill--done' },
      needs_correction: { text: 'Needs Action', cls: 'tw-row-pill--pending' }
    };

    box.innerHTML = upcoming.slice(0, 3).map(function (e) {
      var st = statusLabels[e.status] || { text: 'Scheduled', cls: 'tw-row-pill--done' };
      var sub = [
        Array.isArray(e.classes) ? e.classes.join(', ') : '',
        e.room_name
      ].filter(Boolean).join(' · ');
      var subInline = '<span class="tw-row-time-inline">' + esc(shortDate(e.exam_date)) + ' · </span>' + esc(sub);
      return (
        '<a class="tw-row tw-row--schedule" href="teacher-exams.html">' +
          '<span class="tw-row-time">' + esc(shortDate(e.exam_date)) + '</span>' +
          '<div class="tw-row-info">' +
            '<span class="tw-row-heading" title="' + esc(e.title) + '">' + esc(e.title) + '</span>' +
            '<span class="tw-row-sub">' + subInline + '</span>' +
          '</div>' +
          '<div class="tw-row-trailing">' +
            '<span class="tw-row-pill ' + st.cls + '">' + esc(st.text) + '</span>' +
            '<span class="tw-row-chevron">' + icon('chevronRight', 16) + '</span>' +
          '</div>' +
        '</a>'
      );
    }).join('');
    hydrate(box);
  }

  function renderReportProgress() {
    var box = $('#twReportProgress');
    if (!box || !state.data) return;

    var all = state.data.reports || [];
    var total = all.length;

    if (!total) {
      box.innerHTML =
        '<div class="tw-empty">' +
          '<span class="tw-empty-icon">' + icon('report', 18) + '</span>' +
          '<span>No academic reports yet.</span>' +
        '</div>';
      hydrate(box);
      return;
    }

    var published = all.filter(function (r) { return r.workflow === 'published'; }).length;
    var pending = all.filter(function (r) { return r.workflow === 'pending_approval'; }).length;
    var revision = all.filter(function (r) { return r.workflow === 'needs_revision'; }).length;
    var draft = all.filter(function (r) { return r.workflow === 'draft'; }).length;
    var pct = Math.round((published / total) * 100);

    box.innerHTML =
      '<div class="tw-progress-summary">' +
        '<div class="tw-progress-headline">' +
          '<span class="tw-progress-main">' + published + ' of ' + total + ' published</span>' +
          '<span class="tw-progress-pct">' + pct + '% complete</span>' +
        '</div>' +
        '<div class="tw-progress-track" role="progressbar" aria-valuenow="' + pct + '" aria-valuemin="0" aria-valuemax="100" aria-label="Academic reports published">' +
          '<div class="tw-progress-fill" style="width:' + pct + '%;"></div>' +
        '</div>' +
      '</div>' +
      '<div class="tw-progress-breakdown">' +
        '<div class="tw-progress-item"><span>Published</span><span class="tw-progress-item-val">' + published + '</span></div>' +
        '<div class="tw-progress-item"><span>Awaiting approval</span><span class="tw-progress-item-val' + (pending > 0 ? ' is-pending' : '') + '">' + pending + '</span></div>' +
        '<div class="tw-progress-item"><span>Needs revision</span><span class="tw-progress-item-val' + (revision > 0 ? ' is-attention' : '') + '">' + revision + '</span></div>' +
        '<div class="tw-progress-item"><span>Draft</span><span class="tw-progress-item-val">' + draft + '</span></div>' +
      '</div>';
  }

  function renderAnnouncements() {
    var box = $('#twAnnouncementsList');
    var cntEl = $('#twAnnCount');
    if (!box || !state.data) return;

    var items = (state.data.announcements || []).slice().sort(function (a, b) {
      if (Boolean(b.pinned) !== Boolean(a.pinned)) return b.pinned ? 1 : -1;
      return String(b.date || '').localeCompare(String(a.date || ''));
    });

    if (cntEl) cntEl.textContent = items.length ? '(' + items.length + ')' : '';

    if (!items.length) {
      box.innerHTML =
        '<div class="tw-empty">' +
          '<span class="tw-empty-icon">' + icon('megaphone', 18) + '</span>' +
          '<span>No announcements.</span>' +
        '</div>';
      hydrate(box);
      return;
    }

    box.innerHTML = items.slice(0, 3).map(function (a) {
      var meta = [a.category, shortDate(a.date)].filter(Boolean).join(' · ');
      return (
        '<button type="button" class="tw-row" data-tw-ann="' + esc(a.id) + '">' +
          '<span class="tw-row-icon">' + icon(a.pinned ? 'flag' : 'megaphone', 17) + '</span>' +
          '<div class="tw-row-info">' +
            '<span class="tw-row-heading tw-row-heading--wrap">' + esc(a.title) + '</span>' +
            '<span class="tw-row-sub">' + esc(meta) + '</span>' +
          '</div>' +
          '<div class="tw-row-trailing">' +
            '<span class="tw-row-chevron">' + icon('chevronRight', 16) + '</span>' +
          '</div>' +
        '</button>'
      );
    }).join('');
    hydrate(box);

    box.querySelectorAll('[data-tw-ann]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var id = btn.getAttribute('data-tw-ann');
        var item = items.find(function (x) { return x.id === id; });
        if (!item) return;
        openDetailModal({
          title: item.title,
          meta: [item.category, shortDate(item.date)].filter(Boolean).join(' · '),
          body: item.body,
          href: '../shared/announcements.html?portal=teacher',
          cta: 'Open Announcements'
        });
      });
    });
  }

  function renderAll(markUpdated) {
    state.data = loadDataset();
    if (markUpdated) {
      state.lastUpdated = new Date();
      state.hasRefreshed = true;
    }
    renderWelcome();
    renderTodayClasses();
    renderPendingActions();
    renderPrincipalUpdates();
    renderUpcomingExams();
    renderReportProgress();
    renderAnnouncements();
  }

  function refreshDashboard() {
    // Do not refresh while a modal or sheet is active
    if (document.body.classList.contains('tw-modal-open') || document.body.classList.contains('ngis-sheet-open')) {
      return;
    }
    var btn = $('#twRefreshBtn');
    if (btn) btn.classList.add('is-spinning');
    renderAll(true);
    setTimeout(function () {
      if (btn) btn.classList.remove('is-spinning');
    }, 360);
  }

  function bindHeaderControls() {
    var root = $('#twDashboardRoot');
    if (!root || root.dataset.twBound === '1') return;
    root.dataset.twBound = '1';

    var refreshBtn = $('#twRefreshBtn');
    if (refreshBtn) {
      refreshBtn.addEventListener('click', refreshDashboard);
    }

    var moreBtn = $('#twHeaderMoreBtn');
    if (moreBtn) {
      moreBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        var items = [
          {
            label: 'Lesson Plans',
            icon: 'book',
            onClick: function () { window.location.href = 'teacher-lessons.html'; }
          },
          {
            label: 'Full Timetable',
            icon: 'timetable',
            onClick: function () { window.location.href = 'teacher-calendar.html'; }
          }
        ];
        if (window.NGIS_MENU && typeof window.NGIS_MENU.open === 'function') {
          window.NGIS_MENU.open({
            trigger: moreBtn,
            title: 'Quick Actions',
            align: 'right',
            mobileSheet: true,
            items: items
          });
        }
      });
    }
  }

  function boot() {
    if (!$('#twDashboardRoot')) return;
    bindHeaderControls();
    renderAll();
    if (window.NGISRefresh && typeof window.NGISRefresh.register === 'function') {
      window.NGISRefresh.register({
        onRefresh: function () { refreshDashboard(); }
      });
    }
  }

  if (!window.__NGIS_TW_DASH_BOUND) {
    window.__NGIS_TW_DASH_BOUND = true;
    document.addEventListener('ngis:pull-refresh', function () {
      if ($('#twDashboardRoot')) refreshDashboard();
    });
    document.addEventListener('ngis:page-enter', function () {
      if ($('#twDashboardRoot')) boot();
    });
    document.addEventListener('ngis:page-destroy', closeDetailModal);
  }

  window.NGISTeacherDashboard = {
    refresh: refreshDashboard,
    renderAll: renderAll
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})(window, document);
