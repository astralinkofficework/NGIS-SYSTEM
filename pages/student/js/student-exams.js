/* ═══════════════════════════════════════════════════════════════════════
   NGIS Student Portal — Exam Calendar Controller (Backend-Integrated MVP)
   Fetches real published exams from /api/exams/student, enforces read-only
   view, supports month/year navigation, search, filtering, and attachments.
   ═══════════════════════════════════════════════════════════════════════ */
(function (window, document) {
  'use strict';

  var MONTHS = [
    { short: 'Jan', full: 'January' },
    { short: 'Feb', full: 'February' },
    { short: 'Mar', full: 'March' },
    { short: 'Apr', full: 'April' },
    { short: 'May', full: 'May' },
    { short: 'Jun', full: 'June' },
    { short: 'Jul', full: 'July' },
    { short: 'Aug', full: 'August' },
    { short: 'Sep', full: 'September' },
    { short: 'Oct', full: 'October' },
    { short: 'Nov', full: 'November' },
    { short: 'Dec', full: 'December' }
  ];

  var DAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  var nowReal = new Date();
  var urlParams = new URLSearchParams(window.location.search || '');
  var initialDeptParam = (urlParams.get('dept') || urlParams.get('department') || 'all').trim().toLowerCase();

  var state = {
    loading: true,
    error: null,
    exams: [],
    profile: null,
    selectedYear: nowReal.getFullYear(),
    selectedMonthIndex: nowReal.getMonth(), // Defaults to current month (e.g., Nov 2026)
    selectedDept: initialDeptParam || 'all',
    selectedSubject: 'all',
    selectedType: 'all',
    selectedStatus: 'all',
    searchQuery: '',
    hasScrolledTodayOnce: false
  };

  var els = {};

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

  function formatTime12(hhmm) {
    var raw = String(hhmm || '').trim();
    if (!raw) return '';
    if (raw.toLowerCase().indexOf('am') !== -1 || raw.toLowerCase().indexOf('pm') !== -1) {
      return raw.toUpperCase();
    }
    var parts = raw.split(':');
    if (parts.length < 2) return raw;
    var h = parseInt(parts[0], 10);
    var m = parseInt(parts[1], 10);
    if (isNaN(h) || isNaN(m)) return raw;
    var suffix = h >= 12 ? 'PM' : 'AM';
    var h12 = h % 12;
    if (h12 === 0) h12 = 12;
    return String(h12).padStart(2, '0') + ':' + String(m).padStart(2, '0') + ' ' + suffix;
  }

  function formatTimeRange(start, end) {
    var s = formatTime12(start);
    var e = formatTime12(end);
    if (s && e) {
      var sParts = s.split(' ');
      var eParts = e.split(' ');
      if (sParts[1] && eParts[1] && sParts[1] === eParts[1]) {
        return sParts[0] + ' \u2013 ' + eParts[0] + ' ' + eParts[1];
      }
      return s + ' \u2013 ' + e;
    }
    return s || e || 'Scheduled';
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

  function shortDeptLabel(deptName) {
    return String(deptName || '')
      .replace(/\s*Department\s*/i, '')
      .replace(/\s*Studies\s*/i, '')
      .replace(/\s*Language\s*/i, '')
      .trim() || 'Academic';
  }

  function shortRoomTitle(roomName) {
    var raw = String(roomName || '').trim();
    if (!raw) return 'Room TBA';
    return raw.split('—')[0].split('·')[0].trim();
  }

  function populateDynamicFilters() {
    // 1. Departments
    if (els.deptFilter) {
      var deptMap = {};
      if (state.profile && Array.isArray(state.profile.departments)) {
        state.profile.departments.forEach(function (d) {
          if (d && d.id) deptMap[String(d.id).toLowerCase()] = d.name;
        });
      }
      state.exams.forEach(function (ex) {
        var did = String(ex.department_id || '').toLowerCase();
        if (did) deptMap[did] = ex.department || did;
      });

      var dOpts = '<option value="all">All departments</option>';
      Object.keys(deptMap).sort().forEach(function (k) {
        dOpts += '<option value="' + esc(k) + '">' + esc(deptMap[k]) + '</option>';
      });
      els.deptFilter.innerHTML = dOpts;

      if (state.selectedDept !== 'all' && deptMap[state.selectedDept]) {
        els.deptFilter.value = state.selectedDept;
      } else {
        var matchedDept = Object.keys(deptMap).find(function (k) {
          return k.indexOf(state.selectedDept) !== -1 || deptMap[k].toLowerCase().indexOf(state.selectedDept) !== -1;
        });
        if (state.selectedDept !== 'all' && matchedDept) {
          state.selectedDept = matchedDept;
          els.deptFilter.value = matchedDept;
        } else {
          state.selectedDept = 'all';
          els.deptFilter.value = 'all';
        }
      }
    }

    // 2. Subjects (only show when > 1 distinct subject exists)
    if (els.subjectFilter) {
      var subjMap = {};
      state.exams.forEach(function (ex) {
        if (ex.subject) subjMap[ex.subject] = ex.subject;
      });
      var subjKeys = Object.keys(subjMap).sort();
      var sOpts = '<option value="all">All Subjects</option>';
      subjKeys.forEach(function (s) {
        sOpts += '<option value="' + esc(s.toLowerCase()) + '">' + esc(s) + '</option>';
      });
      els.subjectFilter.innerHTML = sOpts;
      els.subjectFilter.classList.toggle('is-hidden', subjKeys.length <= 1);
      els.subjectFilter.value = state.selectedSubject;
    }

    // 3. Exam Types (only show when > 1 distinct exam type exists)
    if (els.typeFilter) {
      var typeMap = {};
      state.exams.forEach(function (ex) {
        if (ex.exam_type) typeMap[ex.exam_type] = ex.exam_type_label || ex.exam_type;
      });
      var typeKeys = Object.keys(typeMap);
      var tOpts = '<option value="all">All Types</option>';
      typeKeys.forEach(function (t) {
        tOpts += '<option value="' + esc(t) + '">' + esc(typeMap[t]) + '</option>';
      });
      els.typeFilter.innerHTML = tOpts;
      els.typeFilter.classList.toggle('is-hidden', typeKeys.length <= 1);
      els.typeFilter.value = state.selectedType;
    }

    // 4. Years (real years present in exams + current year)
    if (els.yearSelect) {
      var yearsSet = {};
      yearsSet[nowReal.getFullYear()] = true;
      state.exams.forEach(function (ex) {
        var y = parseInt(String(ex.exam_date || '').split('-')[0], 10);
        if (!isNaN(y)) yearsSet[y] = true;
      });
      var years = Object.keys(yearsSet).map(Number).sort(function (a, b) { return a - b; });
      els.yearSelect.innerHTML = years.map(function (y) {
        return '<option value="' + y + '"' + (y === state.selectedYear ? ' selected' : '') + '>' + y + '</option>';
      }).join('');
    }
  }

  function renderMonthPills() {
    if (!els.monthScroll) return;
    els.monthScroll.innerHTML = MONTHS.map(function (m, idx) {
      var active = idx === state.selectedMonthIndex;
      return '<button type="button" class="exam-month-pill' + (active ? ' active' : '') + '" data-month-index="' + idx + '" aria-label="' + esc(m.full + ' ' + state.selectedYear) + '" aria-pressed="' + (active ? 'true' : 'false') + '">' + esc(m.short) + '</button>';
    }).join('');
  }

  function updateMonthHeader() {
    var m = MONTHS[state.selectedMonthIndex];
    if (els.activeMonthLabel && m) els.activeMonthLabel.textContent = m.short;
    if (els.yearSelect) els.yearSelect.value = String(state.selectedYear);

    if (els.monthScroll) {
      Array.prototype.forEach.call(els.monthScroll.querySelectorAll('.exam-month-pill'), function (btn, idx) {
        var active = idx === state.selectedMonthIndex;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        if (active && typeof btn.scrollIntoView === 'function') {
          btn.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
        }
      });
    }
  }

  function getFilteredExamsForSelectedMonth(ignoreMonth) {
    var prefix = state.selectedYear + '-' + String(state.selectedMonthIndex + 1).padStart(2, '0');
    var q = state.searchQuery.toLowerCase();

    return state.exams.filter(function (ex) {
      if (!ignoreMonth && String(ex.exam_date || '').indexOf(prefix) !== 0) return false;

      if (state.selectedDept !== 'all') {
        var did = String(ex.department_id || '').toLowerCase();
        var dname = String(ex.department || '').toLowerCase();
        if (did !== state.selectedDept && dname.indexOf(state.selectedDept) === -1) return false;
      }

      if (state.selectedSubject !== 'all' && String(ex.subject || '').toLowerCase() !== state.selectedSubject) {
        return false;
      }

      if (state.selectedType !== 'all' && String(ex.exam_type || '').toLowerCase() !== state.selectedType) {
        return false;
      }

      if (state.selectedStatus === 'upcoming' && ex.completed) return false;
      if (state.selectedStatus === 'completed' && !ex.completed) return false;

      if (q) {
        var hay = [ex.title, ex.subject, ex.department, ex.room_name, ex.teacher, (ex.classes || []).join(' ')].join(' ').toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }

      return true;
    });
  }

  function renderCardHtml(ex) {
    var color = resolveSubjectColor(ex);
    var iconName = resolveSubjectIconName(ex);
    var classText = (ex.classes && ex.classes.length) ? ex.classes[0] : (ex.grade || 'Assigned');
    var deptText = shortDeptLabel(ex.department);
    var statusText = ex.completed ? 'Completed' : 'Scheduled';

    return (
      '<article class="exam-card" data-exam-id="' + esc(ex.id) + '" data-subject-color="' + esc(color) + '">' +
        '<div class="exam-card-head">' +
          '<span class="exam-card-room-square">' + esc(ex.room_badge || 'Room') + '</span>' +
          '<div class="exam-card-head-meta">' +
            '<div class="exam-card-room-name">' + esc(shortRoomTitle(ex.room_name)) + '</div>' +
            '<div class="exam-card-time">' + esc(formatTimeRange(ex.start_time, ex.end_time)) + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="exam-card-inner-white">' +
          '<span class="exam-card-subject-icon" aria-hidden="true">' + iconHtml(iconName, 18) + '</span>' +
          '<div class="exam-card-subject-text">' +
            '<h3 class="exam-card-subject-title">' + esc(ex.subject || ex.title) + '</h3>' +
            '<div class="exam-card-subject-sub">' + esc(classText + ' \u00B7 ' + deptText) + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="exam-card-foot">' +
          '<span class="exam-card-status">' +
            iconHtml('checkCircle', 13) +
            '<span>' + esc(statusText) + '</span>' +
          '</span>' +
        '</div>' +
      '</article>'
    );
  }

  function renderSchedule(withFade) {
    if (!els.scheduleContainer) return;
    updateMonthHeader();

    if (state.loading) {
      els.scheduleContainer.innerHTML = [1, 2, 3, 4].map(function () {
        return '<div class="exam-skel-row">' +
          '<div class="exam-skel-box" style="width:42px;height:48px;flex-shrink:0;"></div>' +
          '<div class="exam-skel-box" style="flex:1;height:118px;max-width:340px;"></div>' +
        '</div>';
      }).join('');
      return;
    }

    if (state.error) {
      els.scheduleContainer.innerHTML =
        '<div class="exam-state-box" role="alert">' +
          iconHtml('warning', 28) +
          '<h3 class="exam-state-title">Unable to load examination schedule</h3>' +
          '<p class="exam-state-sub">' + esc(state.error) + '</p>' +
          '<button type="button" class="exam-state-btn" id="examRetryBtn">Retry</button>' +
        '</div>';
      hydrateIcons(els.scheduleContainer);
      var retryBtn = document.getElementById('examRetryBtn');
      if (retryBtn) retryBtn.addEventListener('click', loadExams);
      return;
    }

    var monthExams = getFilteredExamsForSelectedMonth(false);
    var hasActiveFilter = (state.selectedDept !== 'all' || state.selectedSubject !== 'all' || state.selectedType !== 'all' || state.selectedStatus !== 'all' || state.searchQuery !== '');

    if (hasActiveFilter && monthExams.length === 0) {
      var anyOtherMonth = getFilteredExamsForSelectedMonth(true);
      var hint = anyOtherMonth.length > 0
        ? 'You have ' + anyOtherMonth.length + ' matching examination(s) in other months.'
        : 'No published examinations match your current search or filter criteria.';
      els.scheduleContainer.innerHTML =
        '<div class="exam-state-box" data-empty-state="exams-filtered">' +
          iconHtml('calendar', 28) +
          '<h3 class="exam-state-title">No examinations found for ' + esc(MONTHS[state.selectedMonthIndex].full + ' ' + state.selectedYear) + '</h3>' +
          '<p class="exam-state-sub">' + esc(hint) + '</p>' +
          '<button type="button" class="exam-state-btn" id="examResetFiltersBtn">Reset Filters</button>' +
        '</div>';
      hydrateIcons(els.scheduleContainer);
      var resetBtn = document.getElementById('examResetFiltersBtn');
      if (resetBtn) resetBtn.addEventListener('click', resetFilters);
      return;
    }

    var byDay = {};
    monthExams.forEach(function (ex) {
      var d = parseInt(String(ex.exam_date || '').split('-')[2], 10);
      if (!isNaN(d)) {
        if (!byDay[d]) byDay[d] = [];
        byDay[d].push(ex);
      }
    });

    var daysInMonth = new Date(state.selectedYear, state.selectedMonthIndex + 1, 0).getDate();
    var isCurrentMonth = (state.selectedYear === nowReal.getFullYear() && state.selectedMonthIndex === nowReal.getMonth());
    var todayNum = nowReal.getDate();

    var html = '<div class="exam-schedule-list">';
    for (var day = 1; day <= daysInMonth; day++) {
      var dObj = new Date(state.selectedYear, state.selectedMonthIndex, day);
      var dow = dObj.getDay();
      var isWeekend = (dow === 0 || dow === 6);
      var isToday = (isCurrentMonth && day === todayNum);
      var list = byDay[day] || [];

      html += '<div class="exam-date-row' + (isToday ? ' is-today' : '') + '"' + (isToday ? ' id="examTodayRow"' : '') + '>';
      html += '<div class="exam-date-col">' +
        '<span class="exam-date-num">' + day + '</span>' +
        '<span class="exam-date-day">' + DAY_NAMES[dow] + '</span>' +
      '</div>';
      html += '<div class="exam-content-col">';
      if (list.length > 0) {
        html += '<div class="exam-cards-grid">' + list.map(renderCardHtml).join('') + '</div>';
      } else if (isWeekend) {
        html += '<div class="exam-calm-text">Weekend</div>';
      } else {
        html += '<div class="exam-calm-text">No examinations scheduled</div>';
      }
      html += '</div></div>';
    }
    html += '</div>';

    if (withFade) {
      els.scheduleContainer.classList.add('is-switching');
      setTimeout(function () {
        els.scheduleContainer.innerHTML = html;
        hydrateIcons(els.scheduleContainer);
        els.scheduleContainer.classList.remove('is-switching');
      }, 90);
    } else {
      els.scheduleContainer.innerHTML = html;
      hydrateIcons(els.scheduleContainer);
    }

    if (isCurrentMonth && !state.hasScrolledTodayOnce) {
      state.hasScrolledTodayOnce = true;
      setTimeout(function () {
        var todayRow = document.getElementById('examTodayRow');
        if (todayRow && typeof todayRow.scrollIntoView === 'function') {
          todayRow.scrollIntoView({ behavior: 'auto', block: 'center' });
        }
      }, 120);
    }
  }

  function resetFilters() {
    state.selectedDept = 'all';
    state.selectedSubject = 'all';
    state.selectedType = 'all';
    state.selectedStatus = 'all';
    state.searchQuery = '';
    if (els.deptFilter) els.deptFilter.value = 'all';
    if (els.subjectFilter) els.subjectFilter.value = 'all';
    if (els.typeFilter) els.typeFilter.value = 'all';
    if (els.statusFilter) els.statusFilter.value = 'all';
    if (els.searchInput) els.searchInput.value = '';
    if (els.searchClearBtn) els.searchClearBtn.classList.remove('is-visible');
    renderSchedule(true);
  }

  function selectMonth(monthIndex, yearVal) {
    if (typeof yearVal === 'number' && !isNaN(yearVal)) state.selectedYear = yearVal;
    state.selectedMonthIndex = monthIndex;
    renderSchedule(true);
  }

  function shiftMonth(delta) {
    var m = state.selectedMonthIndex + delta;
    var y = state.selectedYear;
    if (m < 0) {
      m = 11;
      y -= 1;
    } else if (m > 11) {
      m = 0;
      y += 1;
    }
    if (els.yearSelect && !els.yearSelect.querySelector('option[value="' + y + '"]')) {
      var opt = document.createElement('option');
      opt.value = String(y);
      opt.textContent = String(y);
      els.yearSelect.appendChild(opt);
    }
    selectMonth(m, y);
  }

  function jumpToToday() {
    selectMonth(nowReal.getMonth(), nowReal.getFullYear());
    setTimeout(function () {
      var todayRow = document.getElementById('examTodayRow');
      if (todayRow && typeof todayRow.scrollIntoView === 'function') {
        todayRow.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }, 150);
  }

  async function loadExams() {
    state.loading = true;
    state.error = null;
    renderSchedule(false);

    try {
      var res = await fetch('/api/exams/student', {
        headers: getAuthHeaders(),
        credentials: 'same-origin',
        cache: 'no-store'
      });
      var json = await res.json().catch(function () { return {}; });
      if (!res.ok || json.success === false) {
        throw new Error(json.error || ('Unable to load schedule (HTTP ' + res.status + ')'));
      }
      state.exams = Array.isArray(json.exams) ? json.exams : [];
      state.profile = json.student_profile || null;
      state.loading = false;

      populateDynamicFilters();
      renderMonthPills();
      renderSchedule(false);
    } catch (err) {
      state.loading = false;
      state.error = (err && err.message) ? err.message : 'Unable to reach examination service.';
      renderSchedule(false);
    }
  }

  function wireEvents() {
    if (els.deptFilter) {
      els.deptFilter.addEventListener('change', function () {
        state.selectedDept = this.value || 'all';
        renderSchedule(true);
      });
    }

    if (els.subjectFilter) {
      els.subjectFilter.addEventListener('change', function () {
        state.selectedSubject = this.value || 'all';
        renderSchedule(true);
      });
    }

    if (els.typeFilter) {
      els.typeFilter.addEventListener('change', function () {
        state.selectedType = this.value || 'all';
        renderSchedule(true);
      });
    }

    if (els.statusFilter) {
      els.statusFilter.addEventListener('change', function () {
        state.selectedStatus = this.value || 'all';
        renderSchedule(true);
      });
    }

    if (els.searchInput) {
      els.searchInput.addEventListener('input', function () {
        state.searchQuery = this.value.trim();
        if (els.searchClearBtn) {
          els.searchClearBtn.classList.toggle('is-visible', state.searchQuery.length > 0);
        }
        renderSchedule(false);
      });
    }

    if (els.searchClearBtn) {
      els.searchClearBtn.addEventListener('click', function () {
        if (els.searchInput) els.searchInput.value = '';
        state.searchQuery = '';
        els.searchClearBtn.classList.remove('is-visible');
        renderSchedule(false);
      });
    }

    if (els.prevMonthBtn) {
      els.prevMonthBtn.addEventListener('click', function () { shiftMonth(-1); });
    }
    if (els.nextMonthBtn) {
      els.nextMonthBtn.addEventListener('click', function () { shiftMonth(1); });
    }
    if (els.yearSelect) {
      els.yearSelect.addEventListener('change', function () {
        var y = parseInt(this.value, 10);
        if (!isNaN(y)) selectMonth(state.selectedMonthIndex, y);
      });
    }
    if (els.todayBtn) {
      els.todayBtn.addEventListener('click', jumpToToday);
    }

    if (els.monthScroll) {
      els.monthScroll.addEventListener('click', function (e) {
        var btn = e.target.closest('.exam-month-pill');
        if (!btn) return;
        var idx = parseInt(btn.getAttribute('data-month-index'), 10);
        if (!isNaN(idx)) selectMonth(idx);
      });
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    els = {
      deptFilter: document.getElementById('examDeptFilter'),
      subjectFilter: document.getElementById('examSubjectFilter'),
      typeFilter: document.getElementById('examTypeFilter'),
      statusFilter: document.getElementById('examStatusFilter'),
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

    renderMonthPills();
    hydrateIcons(document);
    wireEvents();
    loadExams();
  });

  window.NGISStudentExams = {
    selectMonth: selectMonth
  };
})(window, document);
