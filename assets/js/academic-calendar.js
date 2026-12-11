/**
 * NGIS Academic Calendar Engine — 2026 Master Redesign
 * Inspired by modern enterprise school scheduling architectures.
 * Shared across Student, Admin, Principal, and Shared Portals.
 * Fully compatible with layout.js, hero.js, and action-icons.js.
 */
(function (root, factory) {
  if (typeof define === 'function' && define.amd) {
    define([], factory);
  } else if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.NGISAcademicCalendar = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var DEFAULT_EVENTS = [
    {
      id: 'EVT-2026-101',
      title: 'Grade 12 Saturday Review & Student Council Session',
      category: 'academic',
      date: '2026-11-21',
      startTime: '08:00',
      endTime: '11:30',
      campus: 'Central Campus',
      location: 'Academic Hall B / Room 302',
      department: 'Senior High School Directorate',
      classCohort: 'Grade 12 & Student Leaders',
      organizer: 'Dr. Pichdara Pen',
      organizerRole: 'Senior Academic Coordinator',
      organizerAvatar: 'PP',
      participants: [
        { name: 'Nrinphouneta Hok', initials: 'NH' },
        { name: 'Seila Chea', initials: 'SC' },
        { name: 'Dara Pich', initials: 'DP' }
      ],
      totalParticipants: 24,
      attachments: [
        { name: 'Mathematics_Review_Term1.pdf', size: '1.4 MB' }
      ],
      description: 'Extended academic tutorial on Senior Mathematics and weekly student government agenda planning.'
    },
    {
      id: 'EVT-2026-102',
      title: 'Law Project & IB Essay Submissions Due',
      category: 'academic',
      date: '2026-11-24',
      startTime: '16:00',
      endTime: '17:00',
      campus: 'Central Campus',
      location: 'Online Portal / Library Desk',
      department: 'Humanities & Social Sciences',
      classCohort: 'Grade 12A & 12B',
      organizer: 'Dr. Pichdara Pen',
      organizerRole: 'Jurisprudence Faculty',
      organizerAvatar: 'PP',
      participants: [
        { name: 'James Miller', initials: 'JM' },
        { name: 'Sreynich Chhem', initials: 'SC' }
      ],
      totalParticipants: 32,
      attachments: [
        { name: 'Law_Submission_Guidelines.pdf', size: '820 KB' }
      ],
      description: 'Final submission deadline for Term 1 research papers and case study portfolios.'
    },
    {
      id: 'EVT-2026-103',
      title: 'Midterm Examination Period Begins',
      category: 'exam',
      date: '2026-11-26',
      startTime: '07:30',
      endTime: '15:00',
      campus: 'All Campuses',
      location: 'Main Examination Halls 1–4',
      department: 'Office of the Principal',
      classCohort: 'Grades 7–12',
      organizer: 'Examination Board',
      organizerRole: 'Chief Invigilator',
      organizerAvatar: 'EB',
      participants: [
        { name: 'Dr. Sarah Jenkins', initials: 'SJ' },
        { name: 'David Wilson', initials: 'DW' }
      ],
      totalParticipants: 450,
      attachments: [
        { name: 'Midterm_Exam_Room_Allocations.pdf', size: '2.1 MB' }
      ],
      description: 'Formal school-wide midterm testing block. Morning and afternoon sessions apply.'
    },
    {
      id: 'EVT-2026-104',
      title: 'Water Festival Holiday (Bon Om Touk) — Day 1',
      category: 'holiday',
      date: '2026-11-28',
      startTime: '00:00',
      endTime: '23:59',
      campus: 'All Campuses',
      location: 'National Observance',
      department: 'General Administration',
      classCohort: 'All Campus Community',
      organizer: 'Ministry of Education',
      organizerRole: 'National Holiday',
      organizerAvatar: 'MO',
      participants: [],
      totalParticipants: 0,
      description: 'Campus closed in observance of the Cambodian Water Festival. Digital e-learning portal remains active.'
    },
    {
      id: 'EVT-2026-105',
      title: 'Water Festival Holiday (Bon Om Touk) — Day 2',
      category: 'holiday',
      date: '2026-11-29',
      startTime: '00:00',
      endTime: '23:59',
      campus: 'All Campuses',
      location: 'National Observance',
      department: 'General Administration',
      classCohort: 'All Campus Community',
      organizer: 'Ministry of Education',
      organizerRole: 'National Holiday',
      organizerAvatar: 'MO',
      participants: [],
      totalParticipants: 0,
      description: 'Official national holiday. Campus grounds and administration offices closed.'
    },
    {
      id: 'EVT-2026-106',
      title: 'Water Festival Holiday (Bon Om Touk) — Day 3',
      category: 'holiday',
      date: '2026-11-30',
      startTime: '00:00',
      endTime: '23:59',
      campus: 'All Campuses',
      location: 'National Observance',
      department: 'General Administration',
      classCohort: 'All Campus Community',
      organizer: 'Ministry of Education',
      organizerRole: 'National Holiday',
      organizerAvatar: 'MO',
      participants: [],
      totalParticipants: 0,
      description: 'Final day of official national water festival break. Classes resume on Tuesday, Dec 1.'
    },
    {
      id: 'EVT-2026-107',
      title: 'Annual Science & Technology Fair 2026',
      category: 'event',
      date: '2026-12-04',
      startTime: '08:30',
      endTime: '16:00',
      campus: 'Central Campus',
      location: 'Central Gymnasium & STEM Courtyard',
      department: 'Science & STEM Department',
      classCohort: 'All Students & Faculty',
      organizer: 'Dr. Sarah Jenkins',
      organizerRole: 'Head of STEM',
      organizerAvatar: 'SJ',
      participants: [
        { name: 'David Wilson', initials: 'DW' },
        { name: 'Bunleap Sin', initials: 'BS' },
        { name: 'Li Wei', initials: 'LW' }
      ],
      totalParticipants: 180,
      attachments: [
        { name: 'Science_Fair_Rubric.pdf', size: '1.1 MB' }
      ],
      description: 'Student exhibits covering autonomous robotics, environmental sensors, AI models, and bio-science.'
    },
    {
      id: 'EVT-2026-108',
      title: 'Faculty Professional Development Workshop',
      category: 'faculty',
      date: '2026-12-08',
      startTime: '13:30',
      endTime: '16:30',
      campus: 'Sen Sok Campus',
      location: 'Conference Center West',
      department: 'Office of the Principal',
      classCohort: 'All Teaching Faculty',
      organizer: 'Mr. Heng Samnang',
      organizerRole: 'Principal Administrator',
      organizerAvatar: 'HS',
      participants: [
        { name: 'Pichdara Pen', initials: 'PP' },
        { name: 'Sarah Jenkins', initials: 'SJ' }
      ],
      totalParticipants: 64,
      description: 'Curriculum harmonization, formative rubrics, and modern digital classroom assessment methods.'
    },
    {
      id: 'EVT-2026-109',
      title: 'Parent-Teacher Academic Consultation Day',
      category: 'academic',
      date: '2026-12-12',
      startTime: '08:00',
      endTime: '17:00',
      campus: 'All Campuses',
      location: 'Campus Classrooms & Main Auditorium',
      department: 'Student Affairs',
      classCohort: 'Parents & Guardians',
      organizer: 'Mrs. Kolap Seng',
      organizerRole: 'Student Affairs Dean',
      organizerAvatar: 'KS',
      participants: [
        { name: 'Chhem Sokha', initials: 'CS' }
      ],
      totalParticipants: 320,
      description: 'Individual progress review meetings between parents and subject teachers.'
    },
    {
      id: 'EVT-2026-110',
      title: 'Semester 1 Final Examinations — Day 1',
      category: 'exam',
      date: '2026-12-15',
      startTime: '07:30',
      endTime: '15:30',
      campus: 'All Campuses',
      location: 'Examination Halls 1–4',
      department: 'Examination Office',
      classCohort: 'Grades 9–12',
      organizer: 'Examination Board',
      organizerRole: 'Academic Testing Board',
      organizerAvatar: 'EB',
      participants: [],
      totalParticipants: 280,
      description: 'Mathematics, Khmer Literature, and Natural Sciences assessment papers.'
    },
    {
      id: 'EVT-2026-111',
      title: 'Semester 1 Final Examinations — Day 2',
      category: 'exam',
      date: '2026-12-16',
      startTime: '07:30',
      endTime: '15:30',
      campus: 'All Campuses',
      location: 'Examination Halls 1–4',
      department: 'Examination Office',
      classCohort: 'Grades 9–12',
      organizer: 'Examination Board',
      organizerRole: 'Academic Testing Board',
      organizerAvatar: 'EB',
      participants: [],
      totalParticipants: 280,
      description: 'English Language Arts, Social Studies, and Foreign Language papers.'
    },
    {
      id: 'EVT-2026-112',
      title: 'Board of Directors Year-End Executive Session',
      category: 'board',
      date: '2026-12-22',
      startTime: '09:00',
      endTime: '13:00',
      campus: 'Central Campus',
      location: 'Executive Boardroom',
      department: 'School Leadership',
      classCohort: 'Board & School Executives',
      organizer: 'Director General',
      organizerRole: 'Board of Directors',
      organizerAvatar: 'DG',
      participants: [],
      totalParticipants: 12,
      description: 'Review of institutional capital developments, annual audit results, and 2027 strategic initiatives.'
    },
    {
      id: 'EVT-2026-113',
      title: 'Winter Break & Christmas Recess Begins',
      category: 'holiday',
      date: '2026-12-24',
      startTime: '00:00',
      endTime: '23:59',
      campus: 'All Campuses',
      location: 'School-wide',
      department: 'General Administration',
      classCohort: 'All Campus Community',
      organizer: 'Administration',
      organizerRole: 'Recess Notice',
      organizerAvatar: 'AD',
      participants: [],
      totalParticipants: 0,
      description: 'Official winter recess. School administrative offices open on modified holiday schedule.'
    },
    {
      id: 'EVT-2027-114',
      title: 'Term 2 Classes Resume',
      category: 'academic',
      date: '2027-01-04',
      startTime: '07:00',
      endTime: '16:00',
      campus: 'All Campuses',
      location: 'All Campuses',
      department: 'Academic Affairs',
      classCohort: 'All Students & Teachers',
      organizer: 'Academic Affairs',
      organizerRole: 'Curriculum Office',
      organizerAvatar: 'AA',
      participants: [],
      totalParticipants: 0,
      description: 'First instructional day of Academic Term 2 for all grades.'
    },
    {
      id: 'EVT-2027-115',
      title: 'Victory Over Genocide Day (National Holiday)',
      category: 'holiday',
      date: '2027-01-07',
      startTime: '00:00',
      endTime: '23:59',
      campus: 'All Campuses',
      location: 'National Observance',
      department: 'General Administration',
      classCohort: 'All Campus Community',
      organizer: 'National Holiday',
      organizerRole: 'National Observance',
      organizerAvatar: 'NH',
      participants: [],
      totalParticipants: 0,
      description: 'Campus closed in honor of Victory Over Genocide Day.'
    }
  ];

  var CATEGORIES = [
    { id: 'all', label: 'All Events', color: '#176B45' },
    { id: 'academic', label: 'Academic', color: '#1D4ED8' },
    { id: 'exam', label: 'Examinations', color: '#B91C1C' },
    { id: 'holiday', label: 'Holidays', color: '#B45309' },
    { id: 'event', label: 'School Events', color: '#0F766E' },
    { id: 'faculty', label: 'Faculty & PD', color: '#6D28D9' },
    { id: 'board', label: 'Governance', color: '#334155' }
  ];

  var MONTH_NAMES = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
  ];

  // Reference image starts on Sunday (Sun Mon Tue Wed Thu Fri Sat)
  var DAY_NAMES_SHORT = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  function pad(n) {
    return (n < 10 ? '0' : '') + n;
  }

  function formatDateStr(y, m, d) {
    return y + '-' + pad(m + 1) + '-' + pad(d);
  }

  function formatTimeDisplay(timeStr) {
    if (!timeStr || timeStr === '00:00') return 'All Day';
    var parts = timeStr.split(':');
    var h = parseInt(parts[0], 10);
    var m = parts[1] || '00';
    var ampm = h >= 12 ? 'PM' : 'AM';
    var h12 = h % 12 || 12;
    return (h12 < 10 ? '0' : '') + h12 + ':' + m + ' ' + ampm;
  }

  function Calendar(config) {
    config = config || {};
    this.container = typeof config.container === 'string'
      ? document.querySelector(config.container)
      : (config.container || document.getElementById('academicCalendarApp'));

    this.role = config.role || 'student';
    this.canManage = config.canManage !== undefined ? config.canManage : true;

    // Default anchor: Nov 21, 2026
    this.currentDate = config.initialDate ? new Date(config.initialDate) : new Date(2026, 10, 21);
    this.view = config.initialView || 'month';
    this.category = 'all';
    this.searchQuery = '';
    this.hideFilterChips = config.hideFilterChips === true;
    this.hideKpiCards = config.hideKpiCards === true;
    this.hideExport = config.hideExport === true;

    this.events = this.loadEvents();

    // Default selected event: Nov 21 Saturday Review (EVT-2026-101) or first event
    this.selectedEventId = 'EVT-2026-101';
    this.isDetailsDrawerOpen = false; // For tablet/mobile drawer
    this.isDetailsPanelClosed = false; // For desktop toggle
    this.editingEventId = null; // For edit modal

    if (this.container) {
      this.init();
    }
  }

  Calendar.prototype.loadEvents = function () {
    try {
      var saved = localStorage.getItem('ngis_calendar_events_v2');
      if (saved) {
        var parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      }
    } catch (e) {
      console.warn('Failed to load local calendar events', e);
    }
    return DEFAULT_EVENTS.slice();
  };

  Calendar.prototype.saveEvents = function () {
    try {
      localStorage.setItem('ngis_calendar_events_v2', JSON.stringify(this.events));
    } catch (e) {
      console.warn('Failed to persist calendar events', e);
    }
  };

  Calendar.prototype.init = function () {
    this.render();
    this.bindGlobalEvents();
  };

  Calendar.prototype.bindGlobalEvents = function () {
    var self = this;
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        self.closeModals();
        self.closeDetailsDrawer();
      }
    });
  };

  Calendar.prototype.setView = function (mode) {
    if (['month', 'week', 'day'].indexOf(mode) === -1) return;
    this.view = mode;
    this.isDetailsDrawerOpen = false;
    this.render();
  };

  Calendar.prototype.prev = function () {
    if (this.view === 'month') {
      this.currentDate.setMonth(this.currentDate.getMonth() - 1);
    } else if (this.view === 'week') {
      this.currentDate.setDate(this.currentDate.getDate() - 7);
    } else if (this.view === 'day') {
      this.currentDate.setDate(this.currentDate.getDate() - 1);
    }
    this.render();
  };

  Calendar.prototype.next = function () {
    if (this.view === 'month') {
      this.currentDate.setMonth(this.currentDate.getMonth() + 1);
    } else if (this.view === 'week') {
      this.currentDate.setDate(this.currentDate.getDate() + 7);
    } else if (this.view === 'day') {
      this.currentDate.setDate(this.currentDate.getDate() + 1);
    }
    this.render();
  };

  Calendar.prototype.today = function () {
    this.currentDate = new Date(2026, 10, 21);
    this.render();
  };

  Calendar.prototype.filterCategory = function (cat) {
    this.category = cat || 'all';
    this.render();
  };

  Calendar.prototype.search = function (query) {
    this.searchQuery = (query || '').trim().toLowerCase();
    this.render();
  };

  Calendar.prototype.selectEvent = function (eventId) {
    this.selectedEventId = eventId;
    this.isDetailsDrawerOpen = true;
    this.isDetailsPanelClosed = false;
    this.render();
  };

  Calendar.prototype.closeDetailsDrawer = function () {
    this.isDetailsDrawerOpen = false;
    this.isDetailsPanelClosed = true;
    var panel = this.container ? this.container.querySelector('#calDetailsPanel') : null;
    var backdrop = this.container ? this.container.querySelector('#calDetailsBackdrop') : null;
    if (panel) {
      panel.classList.remove('is-open');
      panel.classList.add('is-closed');
    }
    if (backdrop) backdrop.classList.remove('is-open');
  };

  Calendar.prototype.getFilteredEvents = function () {
    var self = this;
    return this.events.filter(function (evt) {
      if (self.category !== 'all' && evt.category !== self.category) return false;
      if (self.searchQuery) {
        var matchTitle = evt.title.toLowerCase().indexOf(self.searchQuery) !== -1;
        var matchLoc = (evt.location || '').toLowerCase().indexOf(self.searchQuery) !== -1;
        var matchDesc = (evt.description || '').toLowerCase().indexOf(self.searchQuery) !== -1;
        var matchOrg = (evt.organizer || '').toLowerCase().indexOf(self.searchQuery) !== -1;
        if (!matchTitle && !matchLoc && !matchDesc && !matchOrg) return false;
      }
      return true;
    });
  };

  Calendar.prototype.calculateKPICounts = function () {
    var year = this.currentDate.getFullYear();
    var month = this.currentDate.getMonth();
    var prefix = year + '-' + pad(month + 1);

    var monthEvents = this.events.filter(function (e) {
      return e.date.indexOf(prefix) === 0;
    });

    var counts = {
      total: monthEvents.length,
      academic: 0,
      exam: 0,
      holiday: 0
    };

    monthEvents.forEach(function (e) {
      if (e.category === 'academic') counts.academic++;
      else if (e.category === 'exam') counts.exam++;
      else if (e.category === 'holiday') counts.holiday++;
    });

    return counts;
  };

  Calendar.prototype.render = function () {
    if (!this.container) return;
    var filtered = this.getFilteredEvents();

    var html = '<div class="cal-app-container">';

    // 1. Top Summary KPI Cards (Reference Image Inspired)
    if (!this.hideKpiCards) {
      html += this.renderKPICards();
    }

    // 2. Two-Column Workspace Layout (Calendar Grid + Right Event Details Panel)
    html += '<div class="cal-workspace-layout">';

    // Left Column: Main Calendar Card
    html += '<div class="cal-main-col">';
    html += this.renderToolbar();
    html += this.renderFilterBar();

    if (this.view === 'month') {
      html += this.renderMonthView(filtered);
    } else if (this.view === 'week') {
      html += this.renderWeekView(filtered);
    } else {
      html += this.renderDayView(filtered);
    }
    html += '</div>'; // /.cal-main-col

    // Right Column: Event Details Panel (Desktop sticky + Tablet/Mobile slide drawer)
    html += this.renderDetailsPanel();

    html += '</div>'; // /.cal-workspace-layout

    // Drawer Backdrop for Tablet & Mobile
    html += '<div class="cal-details-backdrop ' + (this.isDetailsDrawerOpen ? 'is-open' : '') + '" id="calDetailsBackdrop"></div>';

    // Modals (Add / Edit Event)
    if (this.canManage) {
      html += this.renderAddEditModal();
    }

    html += '</div>'; // /.cal-app-container

    this.container.innerHTML = html;
    this.attachEventListeners();
  };

  Calendar.prototype.renderKPICards = function () {
    var counts = this.calculateKPICounts();
    var html = '<div class="cal-kpi-grid">';

    html += (
      '<div class="cal-kpi-card">' +
        '<div class="cal-kpi-info">' +
          '<span class="cal-kpi-label">Total Events</span>' +
          '<span class="cal-kpi-value">' + counts.total + '</span>' +
        '</div>' +
        '<span class="cal-kpi-badge brand">' + counts.total + '</span>' +
      '</div>'
    );

    html += (
      '<div class="cal-kpi-card">' +
        '<div class="cal-kpi-info">' +
          '<span class="cal-kpi-label">Academic Milestones</span>' +
          '<span class="cal-kpi-value">' + counts.academic + '</span>' +
        '</div>' +
        '<span class="cal-kpi-badge">' + counts.academic + '</span>' +
      '</div>'
    );

    html += (
      '<div class="cal-kpi-card">' +
        '<div class="cal-kpi-info">' +
          '<span class="cal-kpi-label">Examinations & Tests</span>' +
          '<span class="cal-kpi-value">' + counts.exam + '</span>' +
        '</div>' +
        '<span class="cal-kpi-badge">' + counts.exam + '</span>' +
      '</div>'
    );

    html += (
      '<div class="cal-kpi-card">' +
        '<div class="cal-kpi-info">' +
          '<span class="cal-kpi-label">Holidays & Recesses</span>' +
          '<span class="cal-kpi-value">' + counts.holiday + '</span>' +
        '</div>' +
        '<span class="cal-kpi-badge">' + counts.holiday + '</span>' +
      '</div>'
    );

    html += '</div>';
    return html;
  };

  Calendar.prototype.renderToolbar = function () {
    var year = this.currentDate.getFullYear();
    var month = this.currentDate.getMonth();
    var heading = MONTH_NAMES[month] + ' ' + year;

    var html = '<div class="cal-toolbar">';

    // Left: Nav buttons, Period heading, Today button
    html += '<div class="cal-nav-group">';
    html += '  <div class="cal-nav-btns">';
    html += '    <button type="button" class="cal-nav-btn" data-action="prev" title="Previous period" aria-label="Previous"><span data-ngis-icon="chevronLeft"></span></button>';
    html += '    <button type="button" class="cal-nav-btn" data-action="next" title="Next period" aria-label="Next"><span data-ngis-icon="chevronRight"></span></button>';
    html += '  </div>';
    html += '  <h2 class="cal-period-heading">' + heading + '</h2>';
    html += '  <button type="button" class="cal-today-btn" data-action="today">Today</button>';
    html += '</div>';

    // Center/Right: View Switcher (Day / Week / Month) & Actions
    html += '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">';
    html += '  <div class="cal-view-pills" role="tablist">';
    html += '    <button type="button" role="tab" class="cal-view-pill ' + (this.view === 'day' ? 'active' : '') + '" data-view="day" aria-selected="' + (this.view === 'day') + '">Day</button>';
    html += '    <button type="button" role="tab" class="cal-view-pill ' + (this.view === 'week' ? 'active' : '') + '" data-view="week" aria-selected="' + (this.view === 'week') + '">Week</button>';
    html += '    <button type="button" role="tab" class="cal-view-pill ' + (this.view === 'month' ? 'active' : '') + '" data-view="month" aria-selected="' + (this.view === 'month') + '">Month</button>';
    html += '  </div>';

    html += '  <div class="cal-actions">';
    if (!this.hideExport) {
      html += '    <button type="button" class="cal-btn-action" data-action="export" title="Download iCalendar file (.ICS)"><span data-ngis-icon="download"></span><span>Export</span></button>';
    }
    if (this.canManage) {
      html += '  <button type="button" class="cal-btn-action primary" data-action="add-event"><span data-ngis-icon="add"></span><span>Add Event</span></button>';
    }
    if (this.isDetailsPanelClosed) {
      html += '  <button type="button" class="cal-btn-action" data-action="toggle-details" title="Show Event Details Panel"><span data-ngis-icon="view"></span><span>Details</span></button>';
    }
    html += '  </div>';
    html += '</div>';

    html += '</div>';
    return html;
  };

  Calendar.prototype.renderFilterBar = function () {
    var self = this;
    var html = '<div class="cal-filter-bar">';

    // Category pills with checkmark matching reference image
    if (!this.hideFilterChips) {
      html += '<div class="cal-filter-chips">';
      CATEGORIES.forEach(function (cat) {
        var isActive = (self.category === cat.id);
        html += (
          '<button type="button" class="cal-filter-pill ' + (isActive ? 'active' : '') + '" data-category="' + cat.id + '">' +
            (isActive ? '<span class="cal-filter-check"><span data-ngis-icon="check"></span></span>' : '') +
            '<span>' + cat.label + '</span>' +
          '</button>'
        );
      });
      html += '</div>';
    }

    // Search input
    html += '<div class="cal-search-wrap">';
    html += '  <span class="cal-search-icon" data-ngis-icon="search"></span>';
    html += '  <input type="text" id="calSearchInput" placeholder="Search events, locations..." value="' + (this.searchQuery || '') + '" aria-label="Search calendar events">';
    html += '</div>';

    html += '</div>';
    return html;
  };

  Calendar.prototype.renderMonthView = function (events) {
    var year = this.currentDate.getFullYear();
    var month = this.currentDate.getMonth();

    var firstDayOfMonth = new Date(year, month, 1);
    var lastDayOfMonth = new Date(year, month + 1, 0);

    // Days in week: Sunday=0, Monday=1 ... Saturday=6 (Matching reference image)
    var startDay = firstDayOfMonth.getDay();
    var totalDays = lastDayOfMonth.getDate();
    var prevMonthLastDay = new Date(year, month, 0).getDate();

    var html = '<div class="cal-month-container"><div class="cal-month-grid">';

    // 7-column header: Sun Mon Tue Wed Thu Fri Sat
    DAY_NAMES_SHORT.forEach(function (name) {
      html += '<div class="cal-month-head">' + name + '</div>';
    });

    // Event lookup map by YYYY-MM-DD
    var eventMap = {};
    events.forEach(function (evt) {
      if (!eventMap[evt.date]) eventMap[evt.date] = [];
      eventMap[evt.date].push(evt);
    });

    // Previous month filler cells
    for (var i = startDay - 1; i >= 0; i--) {
      var d = prevMonthLastDay - i;
      var dateStr = formatDateStr(month === 0 ? year - 1 : year, (month + 11) % 12, d);
      html += this.renderDayCell(d, dateStr, true, eventMap[dateStr] || []);
    }

    // Current month cells
    for (var day = 1; day <= totalDays; day++) {
      var currDateStr = formatDateStr(year, month, day);
      var isToday = (currDateStr === '2026-11-21');
      html += this.renderDayCell(day, currDateStr, false, eventMap[currDateStr] || [], isToday);
    }

    // Next month filler cells to complete 35 or 42 grid cells
    var filledCount = startDay + totalDays;
    var totalSlots = filledCount <= 35 ? 35 : 42;
    var nextMonthDays = totalSlots - filledCount;
    for (var n = 1; n <= nextMonthDays; n++) {
      var nextDateStr = formatDateStr(month === 11 ? year + 1 : year, (month + 1) % 12, n);
      html += this.renderDayCell(n, nextDateStr, true, eventMap[nextDateStr] || []);
    }

    html += '</div></div>';
    return html;
  };

  Calendar.prototype.renderDayCell = function (dayNum, dateStr, isOutOfMonth, dayEvents, isToday) {
    var self = this;
    var cellClass = 'cal-day-cell';
    if (isOutOfMonth) cellClass += ' out-of-month';
    if (isToday) cellClass += ' is-today';

    var html = '<div class="' + cellClass + '" data-date="' + dateStr + '" role="button" tabindex="0" title="Click to add event on ' + dateStr + '">';
    html += '<div class="cal-day-header">';
    html += '<button type="button" class="cal-day-quick-add" data-action="quick-add-date" data-date="' + dateStr + '" title="Add event on ' + dateStr + '" aria-label="Add event on ' + dateStr + '">';
    html += '<span data-ngis-icon="add"></span>';
    html += '</button>';
    html += '<span class="cal-day-num">' + dayNum + '</span>';
    html += '</div>';

    html += '<div class="cal-events-list">';
    var maxVisible = 2; // Keep cell spacious and readable
    var visibleEvents = dayEvents.slice(0, maxVisible);
    var remaining = dayEvents.length - maxVisible;

    visibleEvents.forEach(function (evt) {
      var isSelected = (self.selectedEventId === evt.id);
      var catClass = 'cat-' + evt.category;
      var timeDisplay = formatTimeDisplay(evt.startTime);

      // Overlapping participant avatars (Reference Image Style)
      var participantsHtml = '';
      if (evt.participants && evt.participants.length > 0) {
        participantsHtml += '<div class="cal-chip-participants"><div class="cal-chip-avatars">';
        evt.participants.slice(0, 2).forEach(function (p) {
          participantsHtml += '<span class="cal-chip-avatar" title="' + p.name + '">' + p.initials + '</span>';
        });
        participantsHtml += '</div>';
        if (evt.totalParticipants && evt.totalParticipants > 2) {
          participantsHtml += '<span class="cal-chip-others">+' + (evt.totalParticipants - 2) + ' others</span>';
        }
        participantsHtml += '</div>';
      }

      html += (
        '<div class="cal-event-chip ' + catClass + (isSelected ? ' is-selected' : '') + '" data-event-id="' + evt.id + '" title="' + evt.title + '">' +
          '<div class="cal-chip-title">' + evt.title + '</div>' +
          '<div class="cal-chip-time">' + timeDisplay + '</div>' +
          participantsHtml +
        '</div>'
      );
    });

    if (remaining > 0) {
      html += '<span class="cal-overflow-badge" data-action="overflow" data-date="' + dateStr + '">+' + remaining + ' more</span>';
    }

    html += '</div>';
    html += '</div>';
    return html;
  };

  Calendar.prototype.renderWeekView = function (events) {
    var self = this;
    var curr = new Date(this.currentDate);
    var dayOfWeek = curr.getDay(); // Sunday=0
    var sunday = new Date(curr);
    sunday.setDate(curr.getDate() - dayOfWeek);

    var weekDates = [];
    for (var i = 0; i < 7; i++) {
      var d = new Date(sunday);
      d.setDate(sunday.getDate() + i);
      weekDates.push(d);
    }

    var html = '<div class="cal-week-container">';
    html += '<div class="cal-week-grid">';

    // Top Header Row
    html += '<div class="cal-week-head-cell" style="background:var(--cal-surface)">Time</div>';
    weekDates.forEach(function (dateObj, idx) {
      var dStr = formatDateStr(dateObj.getFullYear(), dateObj.getMonth(), dateObj.getDate());
      var isToday = (dStr === '2026-11-21');
      html += '<div class="cal-week-head-cell ' + (isToday ? 'is-today' : '') + '">';
      html += '<div>' + DAY_NAMES_SHORT[idx] + '</div>';
      html += '<div style="font-size:14px;font-weight:500;margin-top:2px;">' + dateObj.getDate() + '</div>';
      html += '</div>';
    });

    // Time Slots 07:00 through 18:00
    var hours = [7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18];
    hours.forEach(function (h) {
      var timeLabel = pad(h) + ':00';
      html += '<div class="cal-time-col-cell">' + timeLabel + '</div>';

      weekDates.forEach(function (dObj) {
        var dStr = formatDateStr(dObj.getFullYear(), dObj.getMonth(), dObj.getDate());
        var isToday = (dStr === '2026-11-21');

        var slotEvents = events.filter(function (e) {
          if (e.date !== dStr) return false;
          var evtHour = parseInt(e.startTime.split(':')[0], 10);
          return evtHour === h;
        });

        html += '<div class="cal-hour-cell ' + (isToday ? 'is-today' : '') + '" data-date="' + dStr + '" data-hour="' + h + '" role="button" tabindex="0" title="Click to add event at ' + timeLabel + ' on ' + dStr + '">';
        slotEvents.forEach(function (evt) {
          var isSelected = (self.selectedEventId === evt.id);
          html += (
            '<div class="cal-event-chip cat-' + evt.category + (isSelected ? ' is-selected' : '') + '" data-event-id="' + evt.id + '">' +
              '<div class="cal-chip-title">' + evt.title + '</div>' +
              '<div class="cal-chip-time">' + evt.startTime + ' – ' + evt.endTime + '</div>' +
            '</div>'
          );
        });
        html += '</div>';
      });
    });

    html += '</div>';
    html += '</div>';
    return html;
  };

  Calendar.prototype.renderDayView = function (events) {
    var self = this;
    var year = this.currentDate.getFullYear();
    var month = this.currentDate.getMonth();
    var day = this.currentDate.getDate();
    var dateStr = formatDateStr(year, month, day);

    var dayEvents = events.filter(function (e) { return e.date === dateStr; });
    var dObj = new Date(year, month, day);
    var dayName = DAY_NAMES_SHORT[dObj.getDay()];
    var fullDateDisplay = dayName + ', ' + MONTH_NAMES[month] + ' ' + day + ', ' + year;

    var html = '<div class="cal-day-view-container">';
    html += (
      '<div class="cal-day-view-header">' +
        '<div class="cal-day-view-date">' + fullDateDisplay + '</div>' +
        '<div style="font-size:12.5px;color:var(--cal-text-muted);">' + dayEvents.length + ' scheduled events</div>' +
      '</div>'
    );

    html += '<div class="cal-day-view-timeline">';
    var hours = [7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18];
    hours.forEach(function (h) {
      var timeLabel = pad(h) + ':00';
      var hourEvents = dayEvents.filter(function (e) {
        var evtH = parseInt(e.startTime.split(':')[0], 10);
        return evtH === h;
      });

      html += '<div class="cal-day-timeline-row" data-date="' + dateStr + '" data-hour="' + h + '">';
      html += '<div class="cal-day-timeline-time">' + timeLabel + '</div>';
      html += '<div class="cal-day-timeline-events" data-date="' + dateStr + '" data-hour="' + h + '">';

      if (hourEvents.length === 0) {
        html += (
          '<div class="cal-day-empty-slot" data-date="' + dateStr + '" data-hour="' + h + '" role="button" tabindex="0" title="Click to add event at ' + timeLabel + '">' +
            '<span class="cal-day-empty-add-icon"><span data-ngis-icon="add"></span></span>' +
            '<span>No events scheduled — Click to add entry</span>' +
          '</div>'
        );
      } else {
        hourEvents.forEach(function (evt) {
          var isSelected = (self.selectedEventId === evt.id);
          var catClass = 'cat-' + evt.category;
          html += (
            '<div class="cal-day-event-card ' + (isSelected ? 'is-selected' : '') + '" data-event-id="' + evt.id + '">' +
              '<div style="display:flex;flex-direction:column;gap:2px;">' +
                '<div style="font-size:13px;font-weight:500;color:var(--cal-text);">' + evt.title + '</div>' +
                '<div style="font-size:11.5px;color:var(--cal-text-muted);">' + evt.startTime + ' – ' + evt.endTime + ' · ' + (evt.location || 'Campus') + '</div>' +
              '</div>' +
              '<span class="cal-details-cat-tag ' + evt.category + '">' + evt.category + '</span>' +
            '</div>'
          );
        });
      }

      html += '</div>';
      html += '</div>';
    });

    html += '</div>';
    html += '</div>';
    return html;
  };

  /* ── Right-Side Event Details Panel (Reference Image Master Piece) ── */
  Calendar.prototype.renderDetailsPanel = function () {
    var self = this;
    var evt = null;
    if (this.selectedEventId) {
      evt = this.events.find(function (e) { return e.id === self.selectedEventId; });
    }
    if (!evt && this.events.length > 0) {
      evt = this.events[0];
      this.selectedEventId = evt.id;
    }

    var isClosedClass = this.isDetailsPanelClosed ? ' is-closed' : '';
    var isOpenClass = this.isDetailsDrawerOpen ? ' is-open' : '';

    var html = '<aside class="cal-details-panel' + isClosedClass + isOpenClass + '" id="calDetailsPanel" aria-label="Event Details">';

    // Panel Header
    html += (
      '<div class="cal-details-header">' +
        '<h3 class="cal-details-head-title">Schedule Details</h3>' +
        '<button type="button" class="cal-details-close-btn" data-action="close-details" aria-label="Close details">' +
          '<span data-ngis-icon="close"></span>' +
        '</button>' +
      '</div>'
    );

    if (!evt) {
      html += (
        '<div class="cal-details-empty">' +
          '<div class="cal-details-empty-icon"><span data-ngis-icon="calendar"></span></div>' +
          '<div style="font-size:14px;font-weight:500;">No Event Selected</div>' +
          '<div style="font-size:12px;">Click any schedule entry in the calendar to view full academic details.</div>' +
        '</div>'
      );
      html += '</aside>';
      return html;
    }

    var catObj = CATEGORIES.find(function (c) { return c.id === evt.category; }) || { label: evt.category };
    var timeFormatted = (evt.startTime && evt.startTime !== '00:00')
      ? (formatTimeDisplay(evt.startTime) + ' – ' + formatTimeDisplay(evt.endTime))
      : 'All Day';

    html += '<div class="cal-details-body">';

    // Category Tag
    html += '<span class="cal-details-cat-tag ' + evt.category + '">' + catObj.label + '</span>';

    // Event Title
    html += '<h4 class="cal-details-event-title">' + evt.title + '</h4>';

    // Key Metadata Items (Date, Time, Location/Campus, Cohort)
    html += '<div class="cal-details-meta-list">';
    html += (
      '<div class="cal-details-meta-item">' +
        '<span data-ngis-icon="calendar"></span>' +
        '<span class="cal-details-meta-text">' + evt.date + '</span>' +
      '</div>'
    );
    html += (
      '<div class="cal-details-meta-item">' +
        '<span data-ngis-icon="clock"></span>' +
        '<span class="cal-details-meta-text">' + timeFormatted + '</span>' +
      '</div>'
    );
    if (evt.location) {
      html += (
        '<div class="cal-details-meta-item">' +
          '<span data-ngis-icon="pin"></span>' +
          '<span class="cal-details-meta-text">' + evt.location + (evt.campus ? ' · ' + evt.campus : '') + '</span>' +
        '</div>'
      );
    }
    if (evt.classCohort || evt.department) {
      html += (
        '<div class="cal-details-meta-item">' +
          '<span data-ngis-icon="book"></span>' +
          '<span class="cal-details-meta-text">' + (evt.classCohort || evt.department) + '</span>' +
        '</div>'
      );
    }
    html += '</div>'; // /.cal-details-meta-list

    // Description Section
    if (evt.description) {
      html += (
        '<div class="cal-details-section">' +
          '<span class="cal-details-section-label">Description</span>' +
          '<p class="cal-details-desc">' + evt.description + '</p>' +
        '</div>'
      );
    }

    // Person in Charge / Organizer Section
    if (evt.organizer) {
      var orgAvatar = evt.organizerAvatar || evt.organizer.split(' ').map(function (w) { return w[0]; }).slice(-2).join('').toUpperCase();
      html += (
        '<div class="cal-details-section">' +
          '<span class="cal-details-section-label">Person in Charge</span>' +
          '<div class="cal-details-organizer-card">' +
            '<div class="cal-details-organizer-avatar">' + orgAvatar + '</div>' +
            '<div style="display:flex;flex-direction:column;gap:1px;">' +
              '<span class="cal-details-organizer-name">' + evt.organizer + '</span>' +
              '<span class="cal-details-organizer-role">' + (evt.organizerRole || 'Assigned Lead') + '</span>' +
            '</div>' +
          '</div>' +
        '</div>'
      );
    }

    // Team & Participants Section
    if (evt.participants && evt.participants.length > 0) {
      html += (
        '<div class="cal-details-section">' +
          '<span class="cal-details-section-label">Participants (' + (evt.totalParticipants || evt.participants.length) + ')</span>' +
          '<div class="cal-details-participants-wrap">' +
            '<div class="cal-details-avatar-row">'
      );
      evt.participants.forEach(function (p) {
        html += '<span class="cal-details-avatar-circle" title="' + p.name + '">' + p.initials + '</span>';
      });
      html += '</div>';
      if (evt.totalParticipants && evt.totalParticipants > evt.participants.length) {
        html += '<span class="cal-details-attendee-count">+' + (evt.totalParticipants - evt.participants.length) + ' more attendees</span>';
      }
      html += '</div></div>';
    }

    // Attachments Section
    if (evt.attachments && evt.attachments.length > 0) {
      html += (
        '<div class="cal-details-section">' +
          '<span class="cal-details-section-label">Resources & Attachments</span>' +
          '<div style="display:flex;flex-direction:column;gap:6px;">'
      );
      evt.attachments.forEach(function (att) {
        html += (
          '<a href="#" class="cal-details-attachment-pill" onclick="event.preventDefault();alert(\'Downloading ' + att.name + '\');">' +
            '<span data-ngis-icon="download"></span>' +
            '<span>' + att.name + ' (' + att.size + ')</span>' +
          '</a>'
        );
      });
      html += '</div></div>';
    }

    html += '</div>'; // /.cal-details-body

    // Panel Footer Actions
    html += '<div class="cal-details-footer">';
    if (this.canManage) {
      html += '<button type="button" class="cal-btn-action" data-action="edit-event" data-event-id="' + evt.id + '"><span data-ngis-icon="edit"></span><span>Edit</span></button>';
      html += '<button type="button" class="cal-btn-action" data-action="delete-event" data-event-id="' + evt.id + '" style="color:#DC2626;border-color:#FECACA;"><span data-ngis-icon="delete"></span><span>Delete</span></button>';
    } else {
      html += '<button type="button" class="cal-btn-action" data-action="single-export" data-event-id="' + evt.id + '"><span data-ngis-icon="download"></span><span>Add to Calendar</span></button>';
    }
    html += '</div>'; // /.cal-details-footer

    html += '</aside>';
    return html;
  };

  Calendar.prototype.renderAddEditModal = function () {
    var isEdit = !!this.editingEventId;
    var evt = null;
    if (isEdit) {
      var self = this;
      evt = this.events.find(function (e) { return e.id === self.editingEventId; });
    }

    var title = isEdit ? 'Edit Academic Event' : 'Add New Academic Event';
    var defaultDate = evt ? evt.date : '2026-11-21';
    var defaultTitle = evt ? evt.title : '';
    var defaultCat = evt ? evt.category : 'academic';
    var defaultStart = evt ? evt.startTime : '08:00';
    var defaultEnd = evt ? evt.endTime : '10:00';
    var defaultLoc = evt ? evt.location : '';
    var defaultCampus = evt ? (evt.campus || 'Central Campus') : 'Central Campus';
    var defaultCohort = evt ? (evt.classCohort || '') : '';
    var defaultOrg = evt ? (evt.organizer || '') : '';
    var defaultDesc = evt ? (evt.description || '') : '';

    return (
      '<div class="cal-modal-backdrop" id="calAddEditModal">' +
      '  <div class="cal-modal-card" role="dialog" aria-modal="true" aria-labelledby="calAddEditTitle">' +
      '    <div class="cal-modal-header">' +
      '      <h3 class="cal-modal-title" id="calAddEditTitle">' + title + '</h3>' +
      '      <button type="button" class="cal-modal-close" data-action="close-modal" aria-label="Close dialog"><span data-ngis-icon="close"></span></button>' +
      '    </div>' +
      '    <form id="calAddEditForm">' +
      '      <div class="cal-modal-body">' +
      '        <div class="cal-form-group">' +
      '          <label class="cal-form-label" for="evtFormTitle">Event Title *</label>' +
      '          <input type="text" class="cal-form-input" id="evtFormTitle" required value="' + defaultTitle + '" placeholder="e.g. Science Olympiad Briefing">' +
      '        </div>' +
      '        <div class="cal-form-row">' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormCat">Category *</label>' +
      '            <select class="cal-form-select" id="evtFormCat">' +
      '              <option value="academic"' + (defaultCat === 'academic' ? ' selected' : '') + '>Academic Milestone</option>' +
      '              <option value="exam"' + (defaultCat === 'exam' ? ' selected' : '') + '>Examination & Assessment</option>' +
      '              <option value="holiday"' + (defaultCat === 'holiday' ? ' selected' : '') + '>Holiday / Recess</option>' +
      '              <option value="event"' + (defaultCat === 'event' ? ' selected' : '') + '>School Event</option>' +
      '              <option value="faculty"' + (defaultCat === 'faculty' ? ' selected' : '') + '>Faculty / PD</option>' +
      '              <option value="board"' + (defaultCat === 'board' ? ' selected' : '') + '>Board & Governance</option>' +
      '            </select>' +
      '          </div>' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormDate">Date *</label>' +
      '            <input type="date" class="cal-form-input" id="evtFormDate" required value="' + defaultDate + '">' +
      '          </div>' +
      '        </div>' +
      '        <div class="cal-form-row">' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormStart">Start Time</label>' +
      '            <input type="time" class="cal-form-input" id="evtFormStart" value="' + defaultStart + '">' +
      '          </div>' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormEnd">End Time</label>' +
      '            <input type="time" class="cal-form-input" id="evtFormEnd" value="' + defaultEnd + '">' +
      '          </div>' +
      '        </div>' +
      '        <div class="cal-form-row">' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormCampus">Campus</label>' +
      '            <select class="cal-form-select" id="evtFormCampus">' +
      '              <option value="Central Campus"' + (defaultCampus === 'Central Campus' ? ' selected' : '') + '>Central Campus</option>' +
      '              <option value="Sen Sok Campus"' + (defaultCampus === 'Sen Sok Campus' ? ' selected' : '') + '>Sen Sok Campus</option>' +
      '              <option value="Tuol Kork Campus"' + (defaultCampus === 'Tuol Kork Campus' ? ' selected' : '') + '>Tuol Kork Campus</option>' +
      '              <option value="All Campuses"' + (defaultCampus === 'All Campuses' ? ' selected' : '') + '>All Campuses</option>' +
      '            </select>' +
      '          </div>' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormLocation">Room / Location</label>' +
      '            <input type="text" class="cal-form-input" id="evtFormLocation" value="' + defaultLoc + '" placeholder="e.g. Academic Hall B / Room 302">' +
      '          </div>' +
      '        </div>' +
      '        <div class="cal-form-row">' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormCohort">Department / Class Cohort</label>' +
      '            <input type="text" class="cal-form-input" id="evtFormCohort" value="' + defaultCohort + '" placeholder="e.g. Grade 12 & Student Leaders">' +
      '          </div>' +
      '          <div class="cal-form-group">' +
      '            <label class="cal-form-label" for="evtFormOrganizer">Responsible Organizer</label>' +
      '            <input type="text" class="cal-form-input" id="evtFormOrganizer" value="' + defaultOrg + '" placeholder="e.g. Dr. Pichdara Pen">' +
      '          </div>' +
      '        </div>' +
      '        <div class="cal-form-group">' +
      '          <label class="cal-form-label" for="evtFormDesc">Event Description</label>' +
      '          <textarea class="cal-form-textarea" id="evtFormDesc" rows="3" placeholder="Provide event schedule details, instructions, or links...">' + defaultDesc + '</textarea>' +
      '        </div>' +
      '      </div>' +
      '      <div class="cal-modal-footer">' +
      '        <button type="button" class="cal-btn-action" data-action="close-modal">Cancel</button>' +
      '        <button type="submit" class="cal-btn-action primary">' + (isEdit ? 'Save Changes' : 'Publish Schedule') + '</button>' +
      '      </div>' +
      '    </form>' +
      '  </div>' +
      '</div>'
    );
  };

  Calendar.prototype.attachEventListeners = function () {
    var self = this;

    // Navigation buttons
    var prevBtn = this.container.querySelector('[data-action="prev"]');
    if (prevBtn) prevBtn.addEventListener('click', function () { self.prev(); });

    var nextBtn = this.container.querySelector('[data-action="next"]');
    if (nextBtn) nextBtn.addEventListener('click', function () { self.next(); });

    var todayBtn = this.container.querySelector('[data-action="today"]');
    if (todayBtn) todayBtn.addEventListener('click', function () { self.today(); });

    // View Pills (Day / Week / Month)
    var pills = this.container.querySelectorAll('.cal-view-pill');
    pills.forEach(function (pill) {
      pill.addEventListener('click', function () {
        self.setView(pill.getAttribute('data-view'));
      });
    });

    // Category Filter Pills
    var filterPills = this.container.querySelectorAll('.cal-filter-pill');
    filterPills.forEach(function (pill) {
      pill.addEventListener('click', function () {
        self.filterCategory(pill.getAttribute('data-category'));
      });
    });

    // Search Input
    var searchInput = this.container.querySelector('#calSearchInput');
    if (searchInput) {
      var searchTimeout = null;
      searchInput.addEventListener('input', function (e) {
        clearTimeout(searchTimeout);
        var val = e.target.value;
        searchTimeout = setTimeout(function () {
          self.search(val);
        }, 180);
      });
    }

    // Export button (all filtered events)
    var exportBtn = this.container.querySelector('[data-action="export"]');
    if (exportBtn) {
      exportBtn.addEventListener('click', function () {
        self.exportICS();
      });
    }

    // Single export button from details panel
    var singleExportBtn = this.container.querySelector('[data-action="single-export"]');
    if (singleExportBtn) {
      singleExportBtn.addEventListener('click', function () {
        var id = singleExportBtn.getAttribute('data-event-id');
        self.exportSingleICS(id);
      });
    }

    // Add Event button
    var addBtn = this.container.querySelector('[data-action="add-event"]');
    if (addBtn) {
      addBtn.addEventListener('click', function () {
        self.openAddModal();
      });
    }

    // Edit Event button
    var editBtn = this.container.querySelector('[data-action="edit-event"]');
    if (editBtn) {
      editBtn.addEventListener('click', function () {
        var id = editBtn.getAttribute('data-event-id');
        self.openEditModal(id);
      });
    }

    // Delete Event button
    var delBtn = this.container.querySelector('[data-action="delete-event"]');
    if (delBtn) {
      delBtn.addEventListener('click', function () {
        var id = delBtn.getAttribute('data-event-id');
        if (confirm('Are you sure you want to remove this academic event from the official calendar?')) {
          self.deleteEvent(id);
        }
      });
    }

    // Toggle Details Button
    var toggleDetailsBtn = this.container.querySelector('[data-action="toggle-details"]');
    if (toggleDetailsBtn) {
      toggleDetailsBtn.addEventListener('click', function () {
        self.isDetailsPanelClosed = !self.isDetailsPanelClosed;
        self.isDetailsDrawerOpen = !self.isDetailsPanelClosed;
        self.render();
      });
    }

    // Click on empty/free day cell in month view
    var dayCells = this.container.querySelectorAll('.cal-day-cell');
    dayCells.forEach(function (cell) {
      cell.addEventListener('click', function (e) {
        if (e.target.closest('[data-event-id]') || e.target.closest('.cal-event-chip')) return;
        var dateStr = cell.getAttribute('data-date');
        if (dateStr) {
          self.openAddModal(dateStr, '09:00');
        }
      });
      cell.addEventListener('keydown', function (e) {
        if ((e.key === 'Enter' || e.key === ' ') && !e.target.closest('[data-event-id]')) {
          e.preventDefault();
          var dateStr = cell.getAttribute('data-date');
          if (dateStr) self.openAddModal(dateStr, '09:00');
        }
      });
    });

    // Quick add button in month cell header
    var quickAddBtns = this.container.querySelectorAll('[data-action="quick-add-date"]');
    quickAddBtns.forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        var dateStr = btn.getAttribute('data-date');
        if (dateStr) self.openAddModal(dateStr, '09:00');
      });
    });

    // Click on empty/free hour cell in week view
    var hourCells = this.container.querySelectorAll('.cal-hour-cell');
    hourCells.forEach(function (cell) {
      cell.addEventListener('click', function (e) {
        if (e.target.closest('[data-event-id]') || e.target.closest('.cal-event-chip')) return;
        var dateStr = cell.getAttribute('data-date');
        var hour = parseInt(cell.getAttribute('data-hour'), 10);
        var timeStr = (!isNaN(hour) ? pad(hour) : '09') + ':00';
        if (dateStr) {
          self.openAddModal(dateStr, timeStr);
        }
      });
    });

    // Click on empty/free row in day view
    var dayRows = this.container.querySelectorAll('.cal-day-timeline-row, .cal-day-empty-slot');
    dayRows.forEach(function (slot) {
      slot.addEventListener('click', function (e) {
        if (e.target.closest('[data-event-id]') || e.target.closest('.cal-day-event-card')) return;
        var dateStr = slot.getAttribute('data-date');
        var hour = parseInt(slot.getAttribute('data-hour'), 10);
        var timeStr = (!isNaN(hour) ? pad(hour) : '09') + ':00';
        if (dateStr) {
          self.openAddModal(dateStr, timeStr);
        }
      });
    });

    // Event chips inside calendar grid & day rows
    var eventItems = this.container.querySelectorAll('[data-event-id]');
    eventItems.forEach(function (item) {
      item.addEventListener('click', function (e) {
        e.stopPropagation();
        var id = item.getAttribute('data-event-id');
        self.selectEvent(id);
      });
    });

    // Close Details Panel Button
    var closeDetailsBtn = this.container.querySelector('[data-action="close-details"]');
    if (closeDetailsBtn) {
      closeDetailsBtn.addEventListener('click', function () {
        self.closeDetailsDrawer();
      });
    }

    // Backdrop click closes drawer
    var backdrop = this.container.querySelector('#calDetailsBackdrop');
    if (backdrop) {
      backdrop.addEventListener('click', function () {
        self.closeDetailsDrawer();
      });
    }

    // Modal Close Buttons
    var modalCloseBtns = this.container.querySelectorAll('[data-action="close-modal"]');
    modalCloseBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        self.closeModals();
      });
    });

    // Form Submit (Add / Edit)
    var form = this.container.querySelector('#calAddEditForm');
    if (form) {
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        self.handleSaveEvent();
      });
    }

    // Hydrate action icons
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(this.container);
    }
  };

  Calendar.prototype.openAddModal = function (presetDate, presetTime) {
    this.editingEventId = null;
    var modal = this.container ? this.container.querySelector('#calAddEditModal') : null;
    if (!modal) {
      this.canManage = true;
      this.render();
      modal = this.container ? this.container.querySelector('#calAddEditModal') : null;
    }
    if (modal) {
      var titleInput = modal.querySelector('#evtFormTitle');
      var dateInput = modal.querySelector('#evtFormDate');
      var startInput = modal.querySelector('#evtFormStart');
      var endInput = modal.querySelector('#evtFormEnd');
      var modalTitle = modal.querySelector('.cal-modal-title');

      if (modalTitle) modalTitle.textContent = 'Add Schedule Entry';
      if (titleInput) titleInput.value = '';
      if (presetDate && dateInput) dateInput.value = presetDate;
      if (presetTime && startInput) {
        startInput.value = presetTime;
        if (endInput) {
          var h = parseInt(presetTime.split(':')[0], 10);
          var nextH = pad((h + 1) % 24) + ':00';
          endInput.value = nextH;
        }
      }
      modal.classList.add('is-open');
      if (titleInput) {
        setTimeout(function () { titleInput.focus(); }, 120);
      }
    }
  };

  Calendar.prototype.openEditModal = function (eventId) {
    this.editingEventId = eventId;
    this.render(); // Re-render to populate form fields
    var modal = this.container.querySelector('#calAddEditModal');
    if (modal) modal.classList.add('is-open');
  };

  Calendar.prototype.closeModals = function () {
    var modals = this.container.querySelectorAll('.cal-modal-backdrop');
    modals.forEach(function (m) {
      m.classList.remove('is-open');
    });
    this.editingEventId = null;
  };

  Calendar.prototype.handleSaveEvent = function () {
    var title = this.container.querySelector('#evtFormTitle').value.trim();
    var category = this.container.querySelector('#evtFormCat').value;
    var date = this.container.querySelector('#evtFormDate').value;
    var startTime = this.container.querySelector('#evtFormStart').value || '08:00';
    var endTime = this.container.querySelector('#evtFormEnd').value || '10:00';
    var campus = this.container.querySelector('#evtFormCampus').value;
    var location = this.container.querySelector('#evtFormLocation').value.trim();
    var cohort = this.container.querySelector('#evtFormCohort').value.trim();
    var organizer = this.container.querySelector('#evtFormOrganizer').value.trim();
    var desc = this.container.querySelector('#evtFormDesc').value.trim();

    if (!title || !date) return;

    if (this.editingEventId) {
      // Update existing
      var existing = this.events.find(function (e) { return e.id === self.editingEventId; });
      if (existing) {
        existing.title = title;
        existing.category = category;
        existing.date = date;
        existing.startTime = startTime;
        existing.endTime = endTime;
        existing.campus = campus;
        existing.location = location || 'Campus Main';
        existing.classCohort = cohort;
        existing.organizer = organizer || 'Academic Directorate';
        existing.description = desc;
      }
    } else {
      // Create new
      var newId = 'EVT-' + Date.now().toString(36).toUpperCase();
      var orgInitials = (organizer || 'AD').split(' ').map(function(w){ return w[0]; }).slice(-2).join('').toUpperCase();
      var newEvt = {
        id: newId,
        title: title,
        category: category,
        date: date,
        startTime: startTime,
        endTime: endTime,
        campus: campus,
        location: location || 'Campus Main',
        classCohort: cohort || 'All Students & Faculty',
        department: 'Academic Directorate',
        organizer: organizer || (this.role.toUpperCase() + ' Administration'),
        organizerRole: 'Event Coordinator',
        organizerAvatar: orgInitials,
        participants: [],
        totalParticipants: 0,
        description: desc
      };
      this.events.unshift(newEvt);
      this.selectedEventId = newId;
    }

    this.saveEvents();
    this.closeModals();
    this.render();

    if (window.toast) {
      window.toast(this.editingEventId ? 'Event updated successfully' : 'Academic event published successfully', 'success');
    }
  };

  Calendar.prototype.deleteEvent = function (id) {
    this.events = this.events.filter(function (e) { return e.id !== id; });
    if (this.selectedEventId === id) {
      this.selectedEventId = this.events.length > 0 ? this.events[0].id : null;
    }
    this.saveEvents();
    this.closeModals();
    this.render();

    if (window.toast) {
      window.toast('Academic event removed', 'info');
    }
  };

  Calendar.prototype.exportSingleICS = function (eventId) {
    var evt = this.events.find(function (e) { return e.id === eventId; });
    if (!evt) return;
    this.downloadICS([evt], 'NGIS_Event_' + evt.id + '.ics');
  };

  Calendar.prototype.exportICS = function () {
    var events = this.getFilteredEvents();
    this.downloadICS(events, 'NGIS_Academic_Calendar_2026-2027.ics');
  };

  Calendar.prototype.downloadICS = function (events, filename) {
    var lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//NGIS International School//Academic Calendar//EN',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH'
    ];

    events.forEach(function (evt) {
      var dClean = evt.date.replace(/-/g, '');
      var startClean = (evt.startTime || '08:00').replace(/:/g, '') + '00';
      var endClean = (evt.endTime || '10:00').replace(/:/g, '') + '00';

      lines.push('BEGIN:VEVENT');
      lines.push('UID:' + evt.id + '@demo.edu.kh');
      lines.push('DTSTAMP:' + dClean + 'T000000Z');
      lines.push('DTSTART:' + dClean + 'T' + startClean);
      lines.push('DTEND:' + dClean + 'T' + endClean);
      lines.push('SUMMARY:' + evt.title.replace(/,/g, '\\,'));
      if (evt.description) lines.push('DESCRIPTION:' + evt.description.replace(/\n/g, '\\n'));
      if (evt.location) lines.push('LOCATION:' + evt.location.replace(/,/g, '\\,'));
      lines.push('STATUS:CONFIRMED');
      lines.push('END:VEVENT');
    });

    lines.push('END:VCALENDAR');
    var icsContent = lines.join('\r\n');

    var blob = new Blob([icsContent], { type: 'text/calendar;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename || 'NGIS_Academic_Calendar.ics';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return Calendar;
});
