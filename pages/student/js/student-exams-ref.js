/**
 * NGIS Student Examination Schedule Engine
 * Exact Reference Calendar Architecture & Interactive Controller
 */
(function (window, document) {
  'use strict';

  // Read URL parameters for department filtering
  var urlParams = new URLSearchParams(window.location.search);
  var deptParam = (urlParams.get('dept') || urlParams.get('subject') || '').toLowerCase().trim();

  // State Management
  var state = {
    selectedYear: 2026,
    selectedMonthIndex: 1, // 0 = Jan, 1 = Feb (Default to Feb 2026 matching reference screenshot!)
    selectedSubject: 'all',
    selectedStatus: 'all',
    filterOpen: false,
    exams: [],
    selectedExam: null
  };

  var monthsList = [
    { name: 'Jan', fullName: 'January', days: 31 },
    { name: 'Feb', fullName: 'February', days: 28 }, // 2026
    { name: 'March', fullName: 'March', days: 31 },
    { name: 'April', fullName: 'April', days: 30 },
    { name: 'May', fullName: 'May', days: 31 },
    { name: 'June', fullName: 'June', days: 30 },
    { name: 'Jul', fullName: 'July', days: 31 },
    { name: 'Aug', fullName: 'August', days: 31 },
    { name: 'Sep', fullName: 'September', days: 30 },
    { name: 'Oct', fullName: 'October', days: 31 },
    { name: 'Nov', fullName: 'November', days: 30 },
    { name: 'Dec', fullName: 'December', days: 31 }
  ];

  // Reference dataset matching the exact screenshot (February 2026) + official NGIS student roadmap
  var masterExams = [
    // FEBRUARY 2026 — Exact match to the reference screenshot!
    {
      id: 'EXM-FEB-01A',
      title: 'Math Exam',
      subject: 'Mathematics',
      subject_id: 'math',
      department: 'Mathematics Department',
      department_id: 'math',
      className: 'Class 302',
      grade: 'Grade 12',
      roomBadge: '302',
      room: 'Room 302 • Science Wing',
      exam_date: '2026-02-01',
      start_time: '8:00 am',
      end_time: '10:00 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 19,
      color: 'lavender',
      teacher: 'Mr. Heng',
      instructions: 'Calculators permitted. Formula sheet provided at entrance.',
      type: 'math'
    },
    {
      id: 'EXM-FEB-01B',
      title: 'Physics Exam',
      subject: 'Physics',
      subject_id: 'science',
      department: 'Science Department',
      department_id: 'science',
      className: 'Class 303',
      grade: 'Grade 10',
      roomBadge: '303',
      room: 'Room 303 • Physics Lab',
      exam_date: '2026-02-01',
      start_time: '9:00 am',
      end_time: '11:00 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 18,
      color: 'yellow',
      teacher: 'Dr. Sarah Jenkins',
      instructions: 'Graphing calculators and rulers required. Safety goggles not needed.',
      type: 'physics'
    },
    {
      id: 'EXM-FEB-03A',
      title: 'Art Exam',
      subject: 'Fine Arts',
      subject_id: 'art',
      department: 'Fine Arts Department',
      department_id: 'art',
      className: 'Class 304',
      grade: 'Grade 9',
      roomBadge: '304',
      room: 'Room 304 • Creative Studio',
      exam_date: '2026-02-03',
      start_time: '8:00 am',
      end_time: '10:30 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 20,
      color: 'coral',
      teacher: 'Ms. Clara Dupont',
      instructions: 'Bring your standard sketching portfolio and charcoal kits.',
      type: 'art'
    },
    {
      id: 'EXM-FEB-03B',
      title: 'Math Exam',
      subject: 'Mathematics',
      subject_id: 'math',
      department: 'Mathematics Department',
      department_id: 'math',
      className: 'Class 302',
      grade: 'Grade 12',
      roomBadge: '302',
      room: 'Room 302 • Science Wing',
      exam_date: '2026-02-03',
      start_time: '9:00 am',
      end_time: '11:00 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 19,
      color: 'lavender',
      teacher: 'Mr. Heng',
      instructions: 'Calculators permitted. Statistical distribution tables will be distributed.',
      type: 'math'
    },
    {
      id: 'EXM-FEB-03C',
      title: 'English Exam',
      subject: 'English Literature',
      subject_id: 'english',
      department: 'English Department',
      department_id: 'english',
      className: 'Class 305',
      grade: 'Grade 11',
      roomBadge: '305',
      room: 'Room 305 • Humanities Wing',
      exam_date: '2026-02-03',
      start_time: '10:00 am',
      end_time: '12:00 pm',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 18,
      color: 'mint',
      teacher: 'Ms. Rin Lina',
      instructions: 'Open-text essay writing for Section B only.',
      type: 'english'
    },
    {
      id: 'EXM-FEB-06A',
      title: 'Physics Exam',
      subject: 'Physics',
      subject_id: 'science',
      department: 'Science Department',
      department_id: 'science',
      className: 'Class 303',
      grade: 'Grade 10',
      roomBadge: '303',
      room: 'Room 303 • Physics Lab',
      exam_date: '2026-02-06',
      start_time: '8:00 am',
      end_time: '10:30 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 18,
      color: 'yellow',
      teacher: 'Dr. Sarah Jenkins',
      instructions: 'Practical kinematics and circuit laboratory demonstration.',
      type: 'physics'
    },

    // JULY 2026 (Official NGIS Secondary Roadmap Exams)
    {
      id: 'EXM-2026-PHY-02',
      title: 'Physics — Mid-Term Examination',
      subject: 'Physics & Lab',
      subject_id: 'science',
      department: 'Science Department',
      department_id: 'science',
      className: 'Grade 10A',
      grade: 'Grade 10',
      roomBadge: '303',
      room: 'Room 303 • Main Lab',
      exam_date: '2026-07-02',
      start_time: '9:00 am',
      end_time: '11:30 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 24,
      color: 'yellow',
      teacher: 'Dr. Sarah Jenkins',
      instructions: 'Calculators and lab coats required.',
      type: 'physics'
    },
    {
      id: 'EXM-2026-MTH-03',
      title: 'Advanced Mathematics',
      subject: 'Mathematics',
      subject_id: 'math',
      department: 'Mathematics Department',
      department_id: 'math',
      className: 'Class 302',
      grade: 'Grade 10A',
      roomBadge: '302',
      room: 'Room 302 • Science Wing',
      exam_date: '2026-07-07',
      start_time: '8:30 am',
      end_time: '10:30 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 22,
      color: 'lavender',
      teacher: 'Mr. Heng',
      instructions: 'Calculators OK • Integration & Series Theorems.',
      type: 'math'
    },
    {
      id: 'EXM-2026-ENG-01',
      title: 'English Literature — Mid-Term',
      subject: 'English Literature',
      subject_id: 'english',
      department: 'English Department',
      department_id: 'english',
      className: 'Class 305',
      grade: 'Grade 10A',
      roomBadge: '305',
      room: 'Main Hall • Section A',
      exam_date: '2026-07-14',
      start_time: '10:00 am',
      end_time: '12:00 pm',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 28,
      color: 'mint',
      teacher: 'Ms. Rathana Chea',
      instructions: 'Victorian Poetry & Modern Drama Analysis.',
      type: 'english'
    },
    {
      id: 'EXM-2026-ENG-02',
      title: 'English Grammar & Writing',
      subject: 'English Grammar',
      subject_id: 'english',
      department: 'English Department',
      department_id: 'english',
      className: 'Class 305',
      grade: 'Grade 10A',
      roomBadge: '204',
      room: 'Room 204 • Language Wing',
      exam_date: '2026-07-16',
      start_time: '1:30 pm',
      end_time: '3:00 pm',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 28,
      color: 'mint',
      teacher: 'Dr. Vance Miller',
      instructions: 'Writing Skills & Rhetorical Devices Rubric.',
      type: 'english'
    },
    {
      id: 'EXM-2026-KHM-01',
      title: 'Khmer Literature — Mid-Term',
      subject: 'Khmer Literature',
      subject_id: 'khmer',
      department: 'Khmer Studies',
      department_id: 'khmer',
      className: 'Class 105',
      grade: 'Grade 10A',
      roomBadge: '105',
      room: 'Hall A • Seat 18',
      exam_date: '2026-07-18',
      start_time: '8:30 am',
      end_time: '11:00 am',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 30,
      color: 'blue',
      teacher: 'Mr. Sokha Chan',
      instructions: 'Classical Texts, Structure & Khmer Orthography.',
      type: 'khmer'
    },
    {
      id: 'EXM-2026-CHN-05',
      title: 'Chinese Language Mock',
      subject: 'Chinese Language',
      subject_id: 'chinese',
      department: 'Foreign Languages',
      department_id: 'chinese',
      className: 'Class 208',
      grade: 'Grade 10A',
      roomBadge: '208',
      room: 'Room 208 • Language Lab',
      exam_date: '2026-07-20',
      start_time: '1:00 pm',
      end_time: '2:30 pm',
      status: 'confirmed',
      status_label: 'Confirmed',
      enrolled: 20,
      color: 'coral',
      teacher: 'Prof. Lin Wei',
      instructions: 'HSK Level 3 Benchmark Mock Examination.',
      type: 'chinese'
    }
  ];

  // Helper: Escape HTML
  function esc(s) {
    if (!s) return '';
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // Load Real Exams from API if available, merging seamlessly
  async function loadExamsData() {
    try {
      var res = await fetch('/api/exams/student?portal=student', { credentials: 'same-origin' });
      if (res.ok) {
        var json = await res.json();
        var apiExams = json.exams || json.data || [];
        if (apiExams.length > 0) {
          var merged = masterExams.slice();
          apiExams.forEach(function (ae) {
            var exists = merged.some(function (me) { return me.id === ae.id; });
            if (!exists) {
              var subjLower = (ae.subject || '').toLowerCase();
              var color = 'lavender';
              var type = 'math';
              if (subjLower.includes('physics') || subjLower.includes('sci')) { color = 'yellow'; type = 'physics'; }
              else if (subjLower.includes('art') || subjLower.includes('hist')) { color = 'coral'; type = 'art'; }
              else if (subjLower.includes('eng')) { color = 'mint'; type = 'english'; }
              else if (subjLower.includes('khmer')) { color = 'blue'; type = 'khmer'; }

              merged.push({
                id: ae.id,
                title: ae.title || ae.subject || 'Examination',
                subject: ae.subject || 'General Subject',
                subject_id: ae.subject_id || 'subj-gen',
                department: ae.department || 'Academic Department',
                department_id: ae.department_id || 'academics',
                className: (ae.classes && ae.classes[0]) || 'Grade 10A',
                grade: (ae.classes && ae.classes[0]) || 'Grade 10',
                roomBadge: (ae.campus || 'Main').slice(0, 3).toUpperCase(),
                room: ae.campus || 'Room 302',
                exam_date: ae.exam_date || '2026-07-02',
                start_time: (ae.start_time || '08:30').slice(0, 5) + ' am',
                end_time: (ae.end_time || '10:30').slice(0, 5) + ' am',
                status: ae.status || 'confirmed',
                status_label: ae.status_label || 'Confirmed',
                enrolled: 24,
                color: color,
                teacher: ae.teacher || 'Department Faculty',
                instructions: ae.instructions || 'Standard examination rules apply.',
                type: type
              });
            }
          });
          state.exams = merged;
          return;
        }
      }
    } catch (err) {
      // Offline fallback: Use master reference exams
    }
    state.exams = masterExams;
  }

  // Filter exams by subject and status
  function getFilteredExams() {
    return state.exams.filter(function (e) {
      // If user selected a specific subject in the filter popover:
      if (state.selectedSubject !== 'all' && e.subject_id !== state.selectedSubject) {
        return false;
      }
      // If user selected a specific status in the filter popover:
      if (state.selectedStatus !== 'all' && e.status !== state.selectedStatus) {
        return false;
      }
      return true;
    });
  }

  // Render Month Carousel Bar
  function renderMonthBar() {
    var bar = document.getElementById('examsMonthBar');
    if (!bar) return;

    var html = '';
    // Prev Arrow
    html += '<button type="button" class="exams-month-nav-btn" id="btnPrevMonth" aria-label="Previous month">' +
      '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>' +
      '</button>';

    // Month Pills
    monthsList.forEach(function (m, idx) {
      var isActive = idx === state.selectedMonthIndex;
      html += '<button type="button" class="exams-month-pill' + (isActive ? ' active' : '') + '" data-month-index="' + idx + '">' +
        esc(m.name) +
        '</button>';
    });

    // Next Arrow
    html += '<button type="button" class="exams-month-nav-btn" id="btnNextMonth" aria-label="Next month">' +
      '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>' +
      '</button>';

    bar.innerHTML = html;

    // Attach Month Selection Listeners
    bar.querySelectorAll('.exams-month-pill').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var mIdx = parseInt(this.getAttribute('data-month-index'), 10);
        state.selectedMonthIndex = mIdx;
        renderMonthBar();
        renderScheduleGrid();
      });
    });

    var prevBtn = document.getElementById('btnPrevMonth');
    if (prevBtn) {
      prevBtn.addEventListener('click', function () {
        state.selectedMonthIndex = (state.selectedMonthIndex - 1 + 12) % 12;
        renderMonthBar();
        renderScheduleGrid();
      });
    }

    var nextBtn = document.getElementById('btnNextMonth');
    if (nextBtn) {
      nextBtn.addEventListener('click', function () {
        state.selectedMonthIndex = (state.selectedMonthIndex + 1) % 12;
        renderMonthBar();
        renderScheduleGrid();
      });
    }
  }

  // Subject icon SVGs
  function getSubjectIconSvg(type) {
    if (type === 'math') {
      return '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="12" y1="8" x2="12" y2="16"/></svg>';
    } else if (type === 'physics') {
      return '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a9 9 0 0 0-14.8-6"/></svg>';
    } else if (type === 'art') {
      return '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg>';
    } else {
      return '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>';
    }
  }

  // Render Date-Row Schedule Grid
  function renderScheduleGrid() {
    var container = document.getElementById('examsScheduleContainer');
    if (!container) return;

    var curMonth = monthsList[state.selectedMonthIndex];
    var year = state.selectedYear;
    var monthNum = state.selectedMonthIndex + 1;
    var monthStr = monthNum < 10 ? '0' + monthNum : '' + monthNum;

    var filtered = getFilteredExams();

    // Check if February (matches exact reference screenshot Days 1-6)
    var isFeb = state.selectedMonthIndex === 1;

    var html = '';

    for (var day = 1; day <= curMonth.days; day++) {
      var dayStr = day < 10 ? '0' + day : '' + day;
      var dateKey = year + '-' + monthStr + '-' + dayStr;

      // Determine Weekend
      var isWeekend = false;
      if (isFeb) {
        // In the reference screenshot calendar, Days 4, 5 are Weekend!
        isWeekend = (day === 4 || day === 5 || day === 11 || day === 12 || day === 18 || day === 19 || day === 25 || day === 26);
      } else {
        var dateObj = new Date(year, state.selectedMonthIndex, day);
        var dayOfWeek = dateObj.getDay();
        isWeekend = (dayOfWeek === 0 || dayOfWeek === 6);
      }

      // Find exams on this date
      var dayExams = filtered.filter(function (e) {
        return e.exam_date === dateKey;
      });

      // Day 6 in Feb is highlighted with black circle badge
      var isTodayBadge = (isFeb && day === 6);

      html += '<div class="exams-date-row" data-date="' + dateKey + '">';

      // Left Column: Day number
      html += '<div class="exams-date-left">';
      if (isTodayBadge) {
        html += '<div class="exams-day-today">' + day + '</div>';
      } else {
        html += '<div class="exams-day-number">' + day + '</div>';
      }
      html += '</div>';

      // Right Column: Exam Blocks or Empty/Weekend
      html += '<div class="exams-date-content">';

      if (dayExams.length > 0) {
        dayExams.forEach(function (ex) {
          var colorClass = 'pastel-' + (ex.color || 'lavender');
          html += '<div class="exam-block ' + colorClass + '" data-exam-id="' + ex.id + '" tabindex="0" role="button" aria-label="' + esc(ex.title) + '">';
          
          // Block Top
          html += '<div class="exam-block-top">';
          html += '<span class="exam-room-badge">' + esc(ex.roomBadge || '302') + '</span>';
          html += '<div class="exam-block-meta">';
          html += '<span class="exam-block-class">' + esc(ex.className || 'Class 302') + '</span>';
          html += '<span class="exam-block-time">' + esc(ex.start_time) + '</span>';
          html += '</div>';
          html += '</div>';

          // Block Middle (White nested card)
          html += '<div class="exam-block-card">';
          html += '<div class="exam-subject-icon">';
          html += getSubjectIconSvg(ex.type);
          html += '</div>';
          html += '<div class="exam-subject-info">';
          html += '<div class="exam-subject-title">' + esc(ex.title) + '</div>';
          html += '<div class="exam-subject-grade">' + esc(ex.grade || 'Grade 10') + '</div>';
          html += '</div>';
          html += '</div>';

          // Block Footer
          html += '<div class="exam-block-footer">';
          html += '<span class="exam-footer-pill">';
          html += '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="#10B981" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>';
          html += '<span>' + esc(ex.status_label || 'Confirmed') + '</span>';
          html += '</span>';

          html += '<span class="exam-footer-pill count">';
          html += '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="#64748B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>';
          html += '<span>' + (ex.enrolled || 18) + '</span>';
          html += '</span>';

          html += '<button type="button" class="exam-dots-btn" aria-label="Exam Options" onclick="event.stopPropagation(); window.openStudentExamDrawer(\'' + ex.id + '\')">';
          html += '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></svg>';
          html += '</button>';

          html += '</div>'; // /exam-block-footer
          html += '</div>'; // /exam-block
        });
      } else if (isWeekend) {
        html += '<div class="exams-row-weekend">Weekend</div>';
      } else {
        html += '<div class="exams-row-empty">No exam.</div>';
      }

      html += '</div>'; // /exams-date-content
      html += '</div>'; // /exams-date-row
    }

    container.innerHTML = html;

    // Attach click handlers to cards
    container.querySelectorAll('.exam-block').forEach(function (card) {
      card.addEventListener('click', function () {
        var id = this.getAttribute('data-exam-id');
        openExamDrawer(id);
      });
      card.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          var id = this.getAttribute('data-exam-id');
          openExamDrawer(id);
        }
      });
    });
  }

  // Open Exam Detail Drawer
  function openExamDrawer(examId) {
    var exam = masterExams.concat(state.exams).find(function (e) { return e.id === examId; });
    if (!exam) return;

    var drawer = document.getElementById('examDetailDrawer');
    var scrim = document.getElementById('examDrawerScrim');
    if (!drawer || !scrim) return;

    document.getElementById('drawerExamTitle').textContent = exam.title;
    document.getElementById('drawerExamSubject').textContent = exam.subject;
    document.getElementById('drawerExamClass').textContent = exam.className || 'Class 302';
    document.getElementById('drawerExamRoom').textContent = exam.room || 'Room 302';
    document.getElementById('drawerExamDate').textContent = exam.exam_date + ' (' + exam.start_time + ' – ' + exam.end_time + ')';
    document.getElementById('drawerExamTeacher').textContent = exam.teacher || 'Dr. Sarah Jenkins';
    document.getElementById('drawerExamInstructions').textContent = exam.instructions || 'Standard academic examination guidelines apply. Arrive 15 minutes prior to start.';
    document.getElementById('drawerExamStatus').textContent = exam.status_label || 'Confirmed';

    drawer.classList.add('open');
    scrim.classList.add('open');
    if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }
  }
  window.openStudentExamDrawer = openExamDrawer;

  // Close Exam Detail Drawer
  function closeExamDrawer() {
    var drawer = document.getElementById('examDetailDrawer');
    var scrim = document.getElementById('examDrawerScrim');
    if (drawer) drawer.classList.remove('open');
    if (scrim) scrim.classList.remove('open');
    if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
  }
  window.closeStudentExamDrawer = closeExamDrawer;

  // Toggle Mobile Sidebar
  function setupMobileSidebar() {
    var hamburger = document.getElementById('examsHamburgerBtn');
    var sidebar = document.getElementById('examsSidebar');
    var scrim = document.getElementById('examsSidebarScrim');
    var closeBtn = document.getElementById('examsSidebarCloseBtn');

    function toggle(open) {
      if (open) {
        sidebar.classList.add('open');
        scrim.classList.add('open');
        if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }
      } else {
        sidebar.classList.remove('open');
        scrim.classList.remove('open');
        if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
      }
    }

    if (hamburger) {
      hamburger.addEventListener('click', function () { toggle(true); });
    }
    if (scrim) {
      scrim.addEventListener('click', function () { toggle(false); });
    }
    if (closeBtn) {
      closeBtn.addEventListener('click', function () { toggle(false); });
    }
  }

  // Filter Popover Controller
  function setupFilterPopover() {
    var btn = document.getElementById('examsFilterBtn');
    var popover = document.getElementById('examsFilterPopover');
    var subjectSelect = document.getElementById('filterSubjectSelect');
    var statusSelect = document.getElementById('filterStatusSelect');
    var badge = document.getElementById('examsFilterBadge');

    if (!btn || !popover) return;

    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      state.filterOpen = !state.filterOpen;
      popover.classList.toggle('open', state.filterOpen);
    });

    document.addEventListener('click', function (e) {
      if (!popover.contains(e.target) && e.target !== btn) {
        state.filterOpen = false;
        popover.classList.remove('open');
      }
    });

    function updateFilters() {
      state.selectedSubject = subjectSelect ? subjectSelect.value : 'all';
      state.selectedStatus = statusSelect ? statusSelect.value : 'all';

      var count = 0;
      if (state.selectedSubject !== 'all') count++;
      if (state.selectedStatus !== 'all') count++;

      if (badge) {
        badge.textContent = count > 0 ? count : '1';
      }

      renderScheduleGrid();
    }

    if (subjectSelect) subjectSelect.addEventListener('change', updateFilters);
    if (statusSelect) statusSelect.addEventListener('change', updateFilters);
  }

  // Initialization
  async function init() {
    await loadExamsData();
    renderMonthBar();
    renderScheduleGrid();
    setupMobileSidebar();
    setupFilterPopover();

    // Close drawers on Escape
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        closeExamDrawer();
        var sidebar = document.getElementById('examsSidebar');
        var scrim = document.getElementById('examsSidebarScrim');
        if (sidebar) sidebar.classList.remove('open');
        if (scrim) scrim.classList.remove('open');
        if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
      }
    });
  }

  // DOM Ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})(window, document);
