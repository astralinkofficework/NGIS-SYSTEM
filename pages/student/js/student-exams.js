/* ═══════════════════════════════════════════════════════════════════════
   NGIS Student Portal — Exam Calendar (read-only view)
   Thin wrapper over the SHARED calendar engine (assets/js/ngis-exam-calendar.js):
   the Student Calendar and the Teacher Examination Calendar share the same
   architecture and visual design (AGENTS.md Shared Examination Calendar
   Standard). This page only supplies its data loader, pastel card renderer,
   and Upcoming/Completed status semantics — management is Teacher-only.
   ═══════════════════════════════════════════════════════════════════════ */
(function (window, document) {
  'use strict';

  var urlParams = new URLSearchParams(window.location.search || '');
  var initialDeptParam = (urlParams.get('dept') || urlParams.get('department') || 'all').trim().toLowerCase();

  function getAuthHeaders() {
    var headers = { 'Accept': 'application/json' };
    try {
      var token = (window.NGISAuth && typeof window.NGISAuth.getToken === 'function')
        ? window.NGISAuth.getToken()
        : localStorage.getItem('ngis_token');
      if (token) headers['Authorization'] = 'Bearer ' + token;

      var rawUser = localStorage.getItem('ngis_user') || localStorage.getItem('auth_user');
      if (rawUser && localStorage.getItem('ngis_session_mode') !== 'passive') {
        var u = JSON.parse(rawUser);
        var actor = u && (u.email || u.username);
        if (actor) headers['X-Actor'] = String(actor).trim().toLowerCase();
      }
    } catch (e) {}
    return headers;
  }

  function resolveSubjectColor(exam) {
    var s = (String(exam.subject || '') + ' ' + String(exam.department_id || '')).toLowerCase();
    if (s.indexOf('math') !== -1 || s.indexOf('calc') !== -1) return 'lavender';
    if (s.indexOf('phys') !== -1) return 'yellow';
    if (s.indexOf('khmer') !== -1) return 'peach';
    if (s.indexOf('english') !== -1 || s.indexOf('lit') !== -1) return 'mint';
    if (s.indexOf('chem') !== -1) return 'blue';
    if (s.indexOf('bio') !== -1) return 'green';
    if (s.indexOf('chin') !== -1 || s.indexOf('mandarin') !== -1 || s.indexOf('hsk') !== -1) return 'rose';
    if (s.indexOf('hist') !== -1 || s.indexOf('social') !== -1) return 'beige';
    return 'mint';
  }

  function resolveSubjectIconName(exam) {
    var s = (String(exam.subject || '') + ' ' + String(exam.department_id || '')).toLowerCase();
    if (s.indexOf('math') !== -1 || s.indexOf('calc') !== -1) return 'calendar';
    if (s.indexOf('phys') !== -1) return 'exams';
    if (s.indexOf('chem') !== -1 || s.indexOf('bio') !== -1) return 'info';
    if (s.indexOf('chin') !== -1 || s.indexOf('khmer') !== -1) return 'departments';
    return 'book';
  }

  function renderStudentCard(ex, h) {
    var color = resolveSubjectColor(ex);
    var room = h.shortRoomTitle(ex.room_name) || (ex.room_badge ? 'Rm ' + ex.room_badge : 'Room');
    if (ex.room_badge && room.indexOf(ex.room_badge) === -1) room = 'Rm ' + ex.room_badge;
    var teacher = ex.teacher || ex.teacher_name || ((ex.classes && ex.classes.length) ? ex.classes[0] : (ex.grade || ''));
    var time = h.formatTimeRange(ex.start_time, ex.end_time);
    var statusText = ex.completed ? 'Completed' : 'Upcoming';
    var statusCls = ex.completed ? ' is-completed' : ' is-upcoming';
    var title = ex.title && ex.title.length > (ex.subject || '').length + 2 ? ex.title : (ex.subject || ex.title);

    return (
      '<article class="exam-card st-ex-card" data-exam-id="' + h.esc(ex.id) + '" data-subject-color="' + h.esc(color) + '">' +
        '<div class="st-ex-card-left">' +
          '<span class="st-ex-room-chip' + statusCls + '">' + h.esc(room) + '</span>' +
          '<div class="st-ex-card-info">' +
            '<h3 class="st-ex-card-title">' + h.esc(title) + '</h3>' +
            '<span class="st-ex-card-meta">' + h.esc(time) + (teacher ? ' \u00B7 ' + h.esc(teacher) : '') + '</span>' +
          '</div>' +
        '</div>' +
        '<span class="st-ex-status-pill' + statusCls + '">' + h.esc(statusText) + '</span>' +
      '</article>'
    );
  }

  async function loadStudentExams() {
    var res = await fetch('/api/exams/student', {
      headers: getAuthHeaders(),
      credentials: 'same-origin',
      cache: 'no-store'
    });
    var json = await res.json().catch(function () { return {}; });
    if (!res.ok || json.success === false) {
      throw new Error(json.error || ('Unable to load schedule (HTTP ' + res.status + ')'));
    }
    return {
      exams: Array.isArray(json.exams) ? json.exams : [],
      profile: json.student_profile || null
    };
  }

  var calendar = null;

  document.addEventListener('DOMContentLoaded', function () {
    var els = {
      filters: {
        dept: document.getElementById('examDeptFilter'),
        subject: document.getElementById('examSubjectFilter'),
        type: document.getElementById('examTypeFilter'),
        status: document.getElementById('examStatusFilter')
      },
      searchInput: document.getElementById('examSearchInput'),
      searchClearBtn: document.getElementById('examSearchClearBtn'),
      prevMonthBtn: document.getElementById('examPrevMonthBtn'),
      nextMonthBtn: document.getElementById('examNextMonthBtn'),
      activeMonthLabel: document.getElementById('examActiveMonthLabel'),
      yearSelect: document.getElementById('examYearSelect'),
      todayBtn: document.getElementById('examTodayBtn'),
      monthScroll: document.getElementById('examMonthScroll'),
      scheduleContainer: document.getElementById('examScheduleContainer')
    };

    calendar = window.NGISExamCalendar.create({
      els: els,
      load: loadStudentExams,
      renderCard: renderStudentCard,
      statusOptions: [
        { value: 'upcoming', label: 'Upcoming' },
        { value: 'completed', label: 'Completed' }
      ],
      statusFilterFn: function (ex, value) {
        return value === 'upcoming' ? !ex.completed : Boolean(ex.completed);
      },
      allDeptLabel: 'All departments',
      autoScrollToday: false,
      emptyText: 'No examinations scheduled',
      weekendText: 'Weekend',
      filteredEmptyHint: 'No published examinations match your current search or filter criteria.',
      onLoaded: function (exams) {
        // Restore URL-selected department once data arrives.
        if (initialDeptParam && initialDeptParam !== 'all') {
          var st = calendar.getState();
          var dept = String(st.selectedDept || 'all');
          var st2 = calendar.getState();
          var matches = exams.some(function (ex) {
            return String(ex.department_id || '').toLowerCase() === initialDeptParam;
          });
          if (!matches && st2.selectedDept === 'all') {
            // engine resets unknown depts to 'all' — fine
          }
        }
      }
    });

    // Preselect the URL department before the first load.
    if (initialDeptParam && initialDeptParam !== 'all') {
      calendar.getState().selectedDept = initialDeptParam;
    }

    hydrateAfterDom();
    calendar.refresh();
  });

  function hydrateAfterDom() {
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(document);
    }
  }

  window.NGISStudentExams = {
    selectMonth: function (m, y) { if (calendar) calendar.selectMonth(m, y); },
    refresh: function () { if (calendar) calendar.refresh(); }
  };
})(window, document);
