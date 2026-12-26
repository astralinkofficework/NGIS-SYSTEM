/* ═══════════════════════════════════════════════════════════════════════
   NGIS Shared Exam Calendar Engine (Teacher + Student portals)
   One calendar architecture for both portals (AGENTS.md Shared Examination
   Calendar Standard): month/year navigation, month strip, Today, search +
   filters, date-by-date rows, pastel examination cards, skeleton/error/
   empty states. Pages provide their own data loader + card renderer and
   optional interaction hooks (card click, date add buttons, status filter).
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

  function shortRoomTitle(roomName) {
    var raw = String(roomName || '').trim();
    if (!raw) return 'Room TBA';
    return raw.split('—')[0].split('·')[0].trim();
  }

  function shortDeptLabel(deptName) {
    return String(deptName || '')
      .replace(/\s*Department\s*/i, '')
      .replace(/\s*Studies\s*/i, '')
      .replace(/\s*Language\s*/i, '')
      .trim() || 'Academic';
  }

  function create(config) {
    var els = config.els || {};
    var nowReal = new Date();
    // Auto-scrolling to "today" on first render is opt-in. Teacher portals
    // must open at the top (AGENTS.md Teacher Examination rule); the explicit
    // Today button always calls jumpToToday regardless of this setting.
    var autoScrollToday = config.autoScrollToday !== false;

    var state = {
      loading: true,
      error: null,
      exams: [],
      profile: null,
      selectedYear: nowReal.getFullYear(),
      selectedMonthIndex: nowReal.getMonth(),
      selectedDept: 'all',
      selectedSubject: 'all',
      selectedType: 'all',
      selectedKlass: 'all',
      selectedStatus: 'all',
      searchQuery: '',
      hasScrolledTodayOnce: false
    };

    function hasFilter(key) {
      return !!(els.filters && els.filters[key]);
    }

    // ── Dynamic filter population (dept/subject/type/class/status/years) ──
    function populateDynamicFilters() {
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

      if (hasFilter('dept')) {
        var dOpts = '<option value="all">' + esc(config.allDeptLabel || 'All departments') + '</option>';
        Object.keys(deptMap).sort().forEach(function (k) {
          dOpts += '<option value="' + esc(k) + '">' + esc(deptMap[k]) + '</option>';
        });
        els.filters.dept.innerHTML = dOpts;
        if (deptMap[state.selectedDept]) els.filters.dept.value = state.selectedDept;
        else { state.selectedDept = 'all'; els.filters.dept.value = 'all'; }
        els.filters.dept.classList.toggle('is-hidden', !config.alwaysShowFilters && Object.keys(deptMap).length <= 1);
      }

      if (hasFilter('subject')) {
        var subjMap = {};
        if (state.profile && Array.isArray(state.profile.subjects)) {
          state.profile.subjects.forEach(function (s) {
            if (s && s.name) subjMap[s.name] = s.name;
          });
        }
        state.exams.forEach(function (ex) {
          if (ex.subject) subjMap[ex.subject] = ex.subject;
        });
        var subjKeys = Object.keys(subjMap).sort();
        var sOpts = '<option value="all">All Subjects</option>';
        subjKeys.forEach(function (s) {
          sOpts += '<option value="' + esc(s.toLowerCase()) + '">' + esc(s) + '</option>';
        });
        els.filters.subject.innerHTML = sOpts;
        els.filters.subject.classList.toggle('is-hidden', !config.alwaysShowFilters && subjKeys.length <= 1);
        els.filters.subject.value = state.selectedSubject;
      }

      if (hasFilter('type')) {
        var typeMap = {};
        if (state.profile && Array.isArray(state.profile.exam_types)) {
          state.profile.exam_types.forEach(function (t) {
            if (t && t.id) typeMap[t.id] = t.label || t.id;
          });
        }
        state.exams.forEach(function (ex) {
          if (ex.exam_type) typeMap[ex.exam_type] = ex.exam_type_label || ex.exam_type;
        });
        var typeKeys = Object.keys(typeMap);
        var tOpts = '<option value="all">All Types</option>';
        typeKeys.forEach(function (t) {
          tOpts += '<option value="' + esc(t) + '">' + esc(typeMap[t]) + '</option>';
        });
        els.filters.type.innerHTML = tOpts;
        els.filters.type.classList.toggle('is-hidden', !config.alwaysShowFilters && typeKeys.length <= 1);
        els.filters.type.value = state.selectedType;
      }

      if (hasFilter('klass')) {
        var klassMap = {};
        if (state.profile && Array.isArray(state.profile.classes)) {
          state.profile.classes.forEach(function (c) {
            if (c && c.name) klassMap[c.name] = c.name;
          });
        }
        state.exams.forEach(function (ex) {
          (ex.classes || []).forEach(function (c) { klassMap[c] = c; });
        });
        var klassKeys = Object.keys(klassMap).sort();
        var kOpts = '<option value="all">All Classes</option>';
        klassKeys.forEach(function (c) {
          kOpts += '<option value="' + esc(c) + '">' + esc(c) + '</option>';
        });
        els.filters.klass.innerHTML = kOpts;
        els.filters.klass.classList.toggle('is-hidden', !config.alwaysShowFilters && klassKeys.length <= 1);
        els.filters.klass.value = state.selectedKlass;
      }

      if (hasFilter('status') && config.statusOptions) {
        var stOpts = '<option value="all">All Statuses</option>';
        config.statusOptions.forEach(function (o) {
          stOpts += '<option value="' + esc(o.value) + '">' + esc(o.label) + '</option>';
        });
        els.filters.status.innerHTML = stOpts;
        els.filters.status.value = state.selectedStatus;
      }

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
          if (active && els.monthScroll.scrollWidth > els.monthScroll.clientWidth) {
            var target = btn.offsetLeft - (els.monthScroll.clientWidth - btn.offsetWidth) / 2;
            if (typeof els.monthScroll.scrollTo === 'function') {
              els.monthScroll.scrollTo({ left: Math.max(0, target), behavior: 'smooth' });
            } else {
              els.monthScroll.scrollLeft = Math.max(0, target);
            }
          }
        });
      }
    }

    function getFilteredExamsForSelectedMonth(ignoreMonth) {
      var prefix = state.selectedYear + '-' + String(state.selectedMonthIndex + 1).padStart(2, '0');
      var q = state.searchQuery.toLowerCase();

      return state.exams.filter(function (ex) {
        if (!ignoreMonth && String(ex.exam_date || '').indexOf(prefix) !== 0) return false;

        if (hasFilter('dept') && state.selectedDept !== 'all') {
          var did = String(ex.department_id || '').toLowerCase();
          var dname = String(ex.department || '').toLowerCase();
          if (did !== state.selectedDept && dname.indexOf(state.selectedDept) === -1) return false;
        }

        if (hasFilter('subject') && state.selectedSubject !== 'all' &&
            String(ex.subject || '').toLowerCase() !== state.selectedSubject) return false;

        if (hasFilter('type') && state.selectedType !== 'all' &&
            String(ex.exam_type || '').toLowerCase() !== state.selectedType) return false;

        if (hasFilter('klass') && state.selectedKlass !== 'all' &&
            !(ex.classes || []).some(function (c) { return c === state.selectedKlass; })) return false;

        if (hasFilter('status') && state.selectedStatus !== 'all' &&
            config.statusFilterFn && !config.statusFilterFn(ex, state.selectedStatus)) return false;

        if (q) {
          var hay = [ex.title, ex.subject, ex.department, ex.room_name, ex.teacher, (ex.classes || []).join(' ')].join(' ').toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }

        return true;
      });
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
        if (retryBtn) retryBtn.addEventListener('click', function () { refresh(); });
        return;
      }

      var monthExams = getFilteredExamsForSelectedMonth(false);
      var anyActiveFilter = (state.selectedDept !== 'all' || state.selectedSubject !== 'all' ||
        state.selectedType !== 'all' || state.selectedKlass !== 'all' ||
        state.selectedStatus !== 'all' || state.searchQuery !== '');

      if (anyActiveFilter && monthExams.length === 0) {
        var anyOtherMonth = getFilteredExamsForSelectedMonth(true);
        var hint = anyOtherMonth.length > 0
          ? 'You have ' + anyOtherMonth.length + ' matching examination(s) in other months.'
          : (config.filteredEmptyHint || 'No examinations match your current search or filter criteria.');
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

        var dateStr = state.selectedYear + '-' + String(state.selectedMonthIndex + 1).padStart(2, '0') + '-' + String(day).padStart(2, '0');
        var canAdd = config.onDateAdd && (!config.canAdd || config.canAdd(dateStr, isWeekend));

        html += '<div class="exam-date-row' + (isWeekend ? ' is-weekend' : '') + (isToday ? ' is-today' : '') + '" data-date="' + esc(dateStr) + '" data-weekend="' + (isWeekend ? 'true' : 'false') + '"' + (isToday ? ' id="examTodayRow"' : '') + '>';
        html += '<div class="exam-date-col">' +
          '<span class="exam-date-num">' + day + '</span>' +
          '<span class="exam-date-day">' + DAY_NAMES[dow] + '</span>' +
        '</div>';
        html += '<div class="exam-content-col">';
        if (list.length > 0) {
          html += '<div class="exam-cards-grid">' + list.map(renderCardHtml).join('') + '</div>';
        } else if (isWeekend) {
          html += '<div class="exam-calm-text">' + esc(config.weekendText || 'Weekend') + '</div>';
          if (canAdd) html += addBtnHtml(dateStr);
        } else {
          html += '<div class="exam-calm-text">' + esc(config.emptyText || 'No examinations scheduled') + '</div>';
          if (canAdd) html += addBtnHtml(dateStr);
        }
        html += '</div></div>';
      }
      html += '</div>';

      if (withFade) {
        els.scheduleContainer.classList.add('is-switching');
        setTimeout(function () {
          els.scheduleContainer.innerHTML = html;
          hydrateIcons(els.scheduleContainer);
          bindScheduleInteractions();
          els.scheduleContainer.classList.remove('is-switching');
        }, 90);
      } else {
        els.scheduleContainer.innerHTML = html;
        hydrateIcons(els.scheduleContainer);
        bindScheduleInteractions();
      }

      if (autoScrollToday && isCurrentMonth && !state.hasScrolledTodayOnce) {
        state.hasScrolledTodayOnce = true;
        setTimeout(function () {
          var todayRow = document.getElementById('examTodayRow');
          if (todayRow && typeof todayRow.scrollIntoView === 'function') {
            todayRow.scrollIntoView({ behavior: 'auto', block: 'center' });
          }
        }, 120);
      }
    }

    function renderCardHtml(ex) {
      return config.renderCard(ex, {
        esc: esc, iconHtml: iconHtml, formatTimeRange: formatTimeRange,
        formatTime12: formatTime12, shortRoomTitle: shortRoomTitle, shortDeptLabel: shortDeptLabel
      });
    }

    function addBtnHtml(dateStr) {
      return '<button type="button" class="exam-date-add-btn" data-date-add="' + esc(dateStr) + '" aria-label="Add examination on ' + esc(dateStr) + '" title="Add examination">' +
        iconHtml('plus', 16) + '</button>';
    }

    function bindScheduleInteractions() {
      if (!els.scheduleContainer) return;
      if (config.onCardClick) {
        Array.prototype.forEach.call(els.scheduleContainer.querySelectorAll('.exam-card'), function (card) {
          card.classList.add('is-clickable');
          card.addEventListener('click', function (e) {
            if (e.target.closest('button, a, input, select, textarea, [data-exam-drag-handle]')) return;
            if (card.dataset.justDragged === 'true' || document.body.classList.contains('exam-dnd-active')) return;
            var examId = card.getAttribute('data-exam-id');
            var exam = state.exams.filter(function (x) { return String(x.id) === String(examId); })[0];
            if (exam) config.onCardClick(exam, card);
          });
        });
      }
      if (config.onDateAdd) {
        Array.prototype.forEach.call(els.scheduleContainer.querySelectorAll('[data-date-add]'), function (btn) {
          btn.addEventListener('click', function (e) {
            e.stopPropagation();
            config.onDateAdd(btn.getAttribute('data-date-add'));
          });
        });
      }
      if (config.bindCardActions) {
        config.bindCardActions(els.scheduleContainer, function (examId) {
          return state.exams.filter(function (x) { return String(x.id) === String(examId); })[0];
        });
      }
    }

    function resetFilters() {
      state.selectedDept = 'all';
      state.selectedSubject = 'all';
      state.selectedType = 'all';
      state.selectedKlass = 'all';
      state.selectedStatus = 'all';
      state.searchQuery = '';
      ['dept', 'subject', 'type', 'klass', 'status'].forEach(function (k) {
        if (hasFilter(k)) els.filters[k].value = 'all';
      });
      if (els.searchInput) els.searchInput.value = '';
      if (els.searchClearBtn) els.searchClearBtn.classList.remove('is-visible');
      renderSchedule(true);
      if (typeof config.onFiltersReset === 'function') config.onFiltersReset();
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

    var inflightRefresh = null;

    async function runRefresh() {
      state.loading = true;
      state.error = null;
      renderSchedule(false);

      try {
        var result = await config.load();
        state.exams = Array.isArray(result.exams) ? result.exams : [];
        state.profile = result.profile || null;
        state.loading = false;
        populateDynamicFilters();
        renderMonthPills();
        renderSchedule(false);
        if (typeof config.onLoaded === 'function') config.onLoaded(state.exams);
      } catch (err) {
        state.loading = false;
        state.error = (err && err.message) ? err.message : 'Unable to reach examination service.';
        renderSchedule(false);
      } finally {
        inflightRefresh = null;
      }
    }

    // A refresh that is already running is shared, so a page-level
    // `calendar.refresh()` fired during initialization never issues a
    // second identical examination request.
    function refresh() {
      if (!inflightRefresh) inflightRefresh = runRefresh();
      return inflightRefresh;
    }

    function wireEvents() {
      var f = els.filters || {};
      var pairs = [
        ['dept', 'selectedDept'], ['subject', 'selectedSubject'],
        ['type', 'selectedType'], ['klass', 'selectedKlass'], ['status', 'selectedStatus']
      ];
      pairs.forEach(function (p) {
        if (f[p[0]]) {
          f[p[0]].addEventListener('change', function () {
            state[p[1]] = this.value || 'all';
            renderSchedule(true);
          });
        }
      });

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

      if (els.prevMonthBtn) els.prevMonthBtn.addEventListener('click', function () { shiftMonth(-1); });
      if (els.nextMonthBtn) els.nextMonthBtn.addEventListener('click', function () { shiftMonth(1); });
      if (els.yearSelect) {
        els.yearSelect.addEventListener('change', function () {
          var y = parseInt(this.value, 10);
          if (!isNaN(y)) selectMonth(state.selectedMonthIndex, y);
        });
      }
      if (els.todayBtn) els.todayBtn.addEventListener('click', jumpToToday);
      if (els.monthScroll) {
        els.monthScroll.addEventListener('click', function (e) {
          var btn = e.target.closest('.exam-month-pill');
          if (!btn) return;
          var idx = parseInt(btn.getAttribute('data-month-index'), 10);
          if (!isNaN(idx)) selectMonth(idx);
        });
      }
    }

    function init() {
      renderMonthPills();
      hydrateIcons(document);
      wireEvents();
      refresh();
    }

    var api = {
      refresh: refresh,
      rerender: function (withFade) {
        renderMonthPills();
        renderSchedule(Boolean(withFade));
      },
      updateExamLocal: function (updatedExam) {
        if (!updatedExam || !updatedExam.id) return;
        var found = false;
        state.exams = state.exams.map(function (item) {
          if (String(item.id) === String(updatedExam.id)) {
            found = true;
            return updatedExam;
          }
          return item;
        });
        if (!found) state.exams.push(updatedExam);
        var sy = window.scrollY || 0;
        populateDynamicFilters();
        renderMonthPills();
        renderSchedule(false);
        requestAnimationFrame(function () { window.scrollTo(0, sy); });
      },
      resetFilters: resetFilters,
      selectMonth: selectMonth,
      shiftMonth: shiftMonth,
      jumpToToday: jumpToToday,
      getState: function () { return state; },
      setExams: function (exams) {
        state.exams = Array.isArray(exams) ? exams : state.exams;
        populateDynamicFilters();
        renderSchedule(true);
      },
      setBusy: function (busy) { state.loading = busy; },
      scrollToToday: jumpToToday,
      MONTHS: MONTHS,
      DAY_NAMES: DAY_NAMES
    };

    // Wire month navigation, filters and search, then perform the first load.
    // Every caller relies on this; without it the controls render but do nothing.
    init();

    return api;
  }

  window.NGISExamCalendar = {
    create: create,
    esc: esc,
    iconHtml: iconHtml,
    formatTime12: formatTime12,
    formatTimeRange: formatTimeRange,
    shortRoomTitle: shortRoomTitle,
    shortDeptLabel: shortDeptLabel
  };
})(window, document);
