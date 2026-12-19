/* ══════════════════════════════════════════════════════════════
   NGIS STUDENT PORTAL — MASTER ACADEMIC WORKSPACE ENGINE
   ManageBac-Inspired Architecture · Production-Ready Student Hub
   ══════════════════════════════════════════════════════════════ */

(function () {
  'use strict';

  /* ── 1. Student Identity Data ── */
  var STUDENT = {
    name: 'Seila Hok',
    fullName: 'Nrinphouneta Seila Hok',
    id: '2026-STD-0142',
    grade: 'Grade 12',
    school: 'NGIS International School',
    section: '12A',
    email: 'seila.hok@ngis.edu.kh',
    gpa: '3.88 / 4.00',
    avatar: '../../assets/images/dashboard-student-portrait.jpg',
    initials: 'SO'
  };

  /* ── 2. Today's Classes Data (Aligned to Student Demo Enrollment: Grade 10A) ── */
  var TODAY_CLASSES = [
    {
      id: 'cls-today-1',
      time: '07:00 – 07:50',
      subject: 'Khmer Literature',
      gradeRoom: 'Grade 10A · Room A302',
      teacher: 'Mr. Chhem Sokha',
      dept: 'Khmer Studies Department',
      active: true,
      room: 'Room A302'
    },
    {
      id: 'cls-today-2',
      time: '07:50 – 08:40',
      subject: 'English Literature',
      gradeRoom: 'Grade 10A · Room A302',
      teacher: 'Dr. Vance Miller',
      dept: 'English Department',
      active: false,
      room: 'Room A302'
    },
    {
      id: 'cls-today-3',
      time: '08:40 – 09:30',
      subject: 'Advanced Mathematics',
      gradeRoom: 'Grade 10A · Room A203',
      teacher: 'Dr. Sarah Jenkins',
      dept: 'Khmer Studies Department',
      active: false,
      room: 'Room A203'
    },
    {
      id: 'cls-today-4',
      time: '09:50 – 10:40',
      subject: 'Physics',
      gradeRoom: 'Grade 10A · Science Lab 1',
      teacher: 'Ms. Rathana Chea',
      dept: 'Khmer Studies Department',
      active: false,
      room: 'Science Lab 1'
    },
    {
      id: 'cls-today-5',
      time: '10:40 – 11:30',
      subject: 'Biology',
      gradeRoom: 'Grade 10A · Science Lab 2',
      teacher: 'Ms. Bopha Vann',
      dept: 'Khmer Studies Department',
      active: false,
      room: 'Science Lab 2'
    },
    {
      id: 'cls-today-6',
      time: '13:00 – 13:50',
      subject: 'World History',
      gradeRoom: 'Grade 10A · Room B104',
      teacher: 'Mr. Sokha Chann',
      dept: 'Khmer Studies Department',
      active: false,
      room: 'Room B104'
    },
    {
      id: 'cls-today-7',
      time: '13:50 – 14:40',
      subject: 'Chinese Language',
      gradeRoom: 'Grade 10A · Room C105',
      teacher: 'Ms. Mei Lin Zhou',
      dept: 'Chinese Language Department',
      active: false,
      room: 'Room C105'
    }
  ];

  /* ── 3. Tasks & Deadlines Data (ManageBac-inspired) ── */
  var currentTaskTab = 'upcoming';

  var UPCOMING_TASKS = [
    {
      id: 'task-1',
      title: '8.1 & 8.2 ENG LL - Creative summative',
      due: 'May 29, 11:00 AM',
      dueFull: 'Thursday, May 29, 2026 at 11:00 AM',
      course: 'IB MYP Language and Literature - English 8.2:2425 (Grade 8) 2',
      subject: 'English Language & Literature',
      tags: ['Summative'],
      status: 'Pending',
      points: '100 points',
      teacher: 'Ms. Sarah Collins',
      description: 'Produce a 750-word creative prose piece demonstrating character development and sensory imagery according to Criterion A & C.'
    },
    {
      id: 'task-2',
      title: '8.3 ENG LL - Creative task due',
      due: 'May 28, 12:30 PM',
      dueFull: 'Wednesday, May 28, 2026 at 12:30 PM',
      course: 'IB MYP Language and Literature - English 8.2:2425 (Grade 8) 2',
      subject: 'English Language & Literature',
      tags: ['Summative'],
      status: 'Pending',
      points: '80 points',
      teacher: 'Ms. Sarah Collins',
      description: 'Submit final edited manuscript draft with peer evaluation annotation notes.'
    },
    {
      id: 'task-3',
      title: '8.2 Summative Opening Speeches',
      due: 'Apr 29, 7:30 AM',
      dueFull: 'Wednesday, Apr 29, 2026 at 7:30 AM',
      course: 'IB MYP Individuals and Societies 8.2:2425 (Grade 8) 2',
      subject: 'Individuals & Societies',
      tags: ['Summative'],
      status: 'Pending',
      points: '50 points',
      teacher: 'Dr. Pichdara Pen',
      description: 'Prepare and deliver a 3-minute opening statement arguing an environmental policy case.'
    },
    {
      id: 'task-4',
      title: 'Khmer Grade 8-9 Summative Assessment Crit. C & D',
      due: 'Mar 14, 2:10 PM',
      dueFull: 'Saturday, Mar 14, 2026 at 2:10 PM',
      course: 'IB MYP Language and Literature - Khmer 8/9 BC:2425 (Grade 8) 1',
      subject: 'Khmer Language & Literature',
      tags: ['Summative'],
      status: 'Pending',
      points: '100 points',
      teacher: 'Lokru Sokha Mean',
      description: 'Analyze stylistic devices and classical syntax in the selected Tum Teav excerpt.'
    },
    {
      id: 'task-5',
      title: 'Khmer Grade 8-9 Summative Assessment Crit. A & B',
      due: 'Feb 14, 2:10 PM',
      dueFull: 'Saturday, Feb 14, 2026 at 2:10 PM',
      course: 'IB MYP Language and Literature - Khmer 8/9 BC:2425 (Grade 8) 1',
      subject: 'Khmer Language & Literature',
      tags: ['Summative'],
      status: 'Pending',
      points: '100 points',
      teacher: 'Lokru Sokha Mean',
      description: 'Compose a structured comparative critique exploring thematic character traits.'
    },
    {
      id: 'task-6',
      title: 'Khmer Grade 8-9 Formative Assessment',
      due: 'Feb 6, 2:00 PM',
      dueFull: 'Friday, Feb 6, 2026 at 2:00 PM',
      course: 'IB MYP Language and Literature - Khmer 8/9 BC:2425 (Grade 8) 1',
      subject: 'Khmer Language & Literature',
      tags: ['Formative'],
      status: 'Pending',
      points: '40 points',
      teacher: 'Lokru Sokha Mean',
      description: 'Grammar syntax drill and paragraph construction practice worksheet.'
    }
  ];

  var PAST_TASKS = [
    {
      id: 'past-1',
      title: 'Essay – Criminal Justice',
      due: 'Submitted Nov 20, 2026',
      dueFull: 'Friday, Nov 20, 2026 at 4:30 PM',
      course: 'Law 12A · Dr. Pichdara Pen',
      subject: 'Constitutional Law',
      tags: ['Summative'],
      status: 'Graded',
      points: '92 / 100 pts',
      teacher: 'Dr. Pichdara Pen',
      description: 'Analyze procedural protections under Article 38 of the Constitutional Law.'
    },
    {
      id: 'past-2',
      title: 'Case Study Analysis',
      due: 'Submitted Nov 15, 2026',
      dueFull: 'Sunday, Nov 15, 2026 at 11:59 PM',
      course: 'Criminology 12A · Ms. Sreynich',
      subject: 'Criminology',
      tags: ['Summative'],
      status: 'Graded',
      points: '48 / 50 pts',
      teacher: 'Ms. Sreynich',
      description: 'Evaluate the juvenile rehabilitation frameworks in urban secondary environments.'
    },
    {
      id: 'past-3',
      title: 'Calculus Problem Set 03 — Derivative Theorems',
      due: 'Submitted Nov 10, 2026',
      dueFull: 'Tuesday, Nov 10, 2026 at 10:00 AM',
      course: 'Mathematics 12A · Mr. Chea Sophea',
      subject: 'Advanced Mathematics',
      tags: ['Formative'],
      status: 'Graded',
      points: '100 / 100 pts',
      teacher: 'Mr. Chea Sophea',
      description: 'Differential calculus foundational rules and limit optimization theorems.'
    }
  ];

  var OVERDUE_TASKS = [
    {
      id: 'overdue-1',
      title: 'Research Proposal – Constitutional Precedent',
      due: 'Nov 12, 11:59 PM (9d overdue)',
      dueFull: 'Thursday, Nov 12, 2026 at 11:59 PM',
      course: 'Law 12A · Dr. Pichdara Pen',
      subject: 'Constitutional Law',
      tags: ['Summative'],
      status: 'Overdue',
      points: '75 points',
      teacher: 'Dr. Pichdara Pen',
      description: 'Draft a 3-page research prospectus on statutory interpretation frameworks.'
    },
    {
      id: 'overdue-2',
      title: 'Literature Comparative Critique Draft',
      due: 'Nov 08, 05:00 PM (13d overdue)',
      dueFull: 'Sunday, Nov 08, 2026 at 5:00 PM',
      course: 'IB MYP Language and Literature - English 8.2',
      subject: 'English Language & Literature',
      tags: ['Summative'],
      status: 'Overdue',
      points: '100 points',
      teacher: 'Ms. Sarah Collins',
      description: 'Comparative critique draft on post-war modernist poetry.'
    },
    {
      id: 'overdue-3',
      title: 'Physics Thermodynamics Lab Report',
      due: 'Nov 05, 04:00 PM (16d overdue)',
      dueFull: 'Thursday, Nov 05, 2026 at 4:00 PM',
      course: 'Science 12A · Dr. Sarah Jenkins',
      subject: 'Physics',
      tags: ['Summative'],
      status: 'Overdue',
      points: '60 points',
      teacher: 'Dr. Sarah Jenkins',
      description: 'Calorimetry experimental calculations and error bounds synthesis.'
    },
    {
      id: 'overdue-4',
      title: 'Criminology Urban Juvenile Field Report',
      due: 'Nov 01, 11:59 PM (20d overdue)',
      dueFull: 'Sunday, Nov 01, 2026 at 11:59 PM',
      course: 'Criminology 12A · Ms. Sreynich',
      subject: 'Criminology',
      tags: ['Formative'],
      status: 'Overdue',
      points: '50 points',
      teacher: 'Ms. Sreynich',
      description: 'Field observation notes summary on urban secondary community outreach.'
    },
    {
      id: 'overdue-5',
      title: '8.1 & 8.2 ENG LL - Creative summative',
      due: 'Oct 28, 11:00 AM (24d overdue)',
      dueFull: 'Wednesday, Oct 28, 2026 at 11:00 AM',
      course: 'IB MYP Language and Literature - English 8.2',
      subject: 'English Language & Literature',
      tags: ['Summative'],
      status: 'Overdue',
      points: '100 points',
      teacher: 'Ms. Sarah Collins',
      description: 'Original descriptive prose coursework based on chosen thematic stimuli.'
    },
    {
      id: 'overdue-6',
      title: '8.3 ENG LL - Creative task due',
      due: 'Oct 25, 12:30 PM (27d overdue)',
      dueFull: 'Sunday, Oct 25, 2026 at 12:30 PM',
      course: 'IB MYP Language and Literature - English 8.2',
      subject: 'English Language & Literature',
      tags: ['Summative'],
      status: 'Overdue',
      points: '80 points',
      teacher: 'Ms. Sarah Collins',
      description: 'Creative short fiction draft incorporating stylistic devices and sensory imagery.'
    },
    {
      id: 'overdue-7',
      title: '8.2 Summative Opening Speeches',
      due: 'Oct 20, 07:30 AM (32d overdue)',
      dueFull: 'Tuesday, Oct 20, 2026 at 7:30 AM',
      course: 'IB MYP Individuals and Societies 8.2',
      subject: 'Individuals and Societies',
      tags: ['Summative'],
      status: 'Overdue',
      points: '50 points',
      teacher: 'Mr. David Miller',
      description: 'Delegation speech outline advocating geopolitical water security in Southeast Asia.'
    },
    {
      id: 'overdue-8',
      title: 'Khmer Grade 8-9 Summative Assessment Crit. C & D',
      due: 'Oct 15, 02:10 PM (37d overdue)',
      dueFull: 'Thursday, Oct 15, 2026 at 2:10 PM',
      course: 'IB MYP Language and Literature - Khmer 8/9',
      subject: 'Khmer Language & Literature',
      tags: ['Summative'],
      status: 'Overdue',
      points: '90 points',
      teacher: 'Mrs. Kolap Seng',
      description: 'Text analysis and critical thinking commentary on classical Khmer poetry.'
    },
    {
      id: 'overdue-9',
      title: 'Khmer Grade 8-9 Summative Assessment Crit. A & B',
      due: 'Oct 10, 02:10 PM (42d overdue)',
      dueFull: 'Saturday, Oct 10, 2026 at 2:10 PM',
      course: 'IB MYP Language and Literature - Khmer 8/9',
      subject: 'Khmer Language & Literature',
      tags: ['Summative'],
      status: 'Overdue',
      points: '85 points',
      teacher: 'Mrs. Kolap Seng',
      description: 'Literary composition and reading comprehension evaluation.'
    },
    {
      id: 'overdue-10',
      title: 'Khmer Grade 8-9 Formative Assessment',
      due: 'Oct 05, 02:00 PM (47d overdue)',
      dueFull: 'Monday, Oct 05, 2026 at 2:00 PM',
      course: 'IB MYP Language and Literature - Khmer 8/9',
      subject: 'Khmer Language & Literature',
      tags: ['Formative'],
      status: 'Overdue',
      points: '40 points',
      teacher: 'Mrs. Kolap Seng',
      description: 'Formative vocabulary exercises and grammar syntax worksheet.'
    },
    {
      id: 'overdue-11',
      title: 'Calculus Derivatives & Optimization Set',
      due: 'Sep 29, 04:00 PM (53d overdue)',
      dueFull: 'Tuesday, Sep 29, 2026 at 4:00 PM',
      course: 'Mathematics 12A · Mr. Sovannarith Kim',
      subject: 'Mathematics',
      tags: ['Summative'],
      status: 'Overdue',
      points: '70 points',
      teacher: 'Mr. Sovannarith Kim',
      description: 'Differential calculus applications in physics velocity vectors and local extrema.'
    },
    {
      id: 'overdue-12',
      title: 'Chemical Stoichiometry & Gas Laws Problem Set',
      due: 'Sep 24, 03:30 PM (58d overdue)',
      dueFull: 'Thursday, Sep 24, 2026 at 3:30 PM',
      course: 'Chemistry 12A · Dr. Sarah Jenkins',
      subject: 'Chemistry',
      tags: ['Summative'],
      status: 'Overdue',
      points: '65 points',
      teacher: 'Dr. Sarah Jenkins',
      description: 'Ideal gas law calculations and limiting reactant stoichiometric synthesis.'
    },
    {
      id: 'overdue-13',
      title: 'Data Structures Binary Tree Implementation',
      due: 'Sep 18, 11:59 PM (64d overdue)',
      dueFull: 'Friday, Sep 18, 2026 at 11:59 PM',
      course: 'Computer Science 12A · Mr. Bunleap Sin',
      subject: 'Computer Science',
      tags: ['Summative'],
      status: 'Overdue',
      points: '100 points',
      teacher: 'Mr. Bunleap Sin',
      description: 'Implement AVL self-balancing tree search algorithms in Python with unit tests.'
    },
    {
      id: 'overdue-14',
      title: 'Modern World History Decolonization Case Study',
      due: 'Sep 12, 05:00 PM (70d overdue)',
      dueFull: 'Saturday, Sep 12, 2026 at 5:00 PM',
      course: 'Social Studies 12A · Mr. David Miller',
      subject: 'History',
      tags: ['Summative'],
      status: 'Overdue',
      points: '60 points',
      teacher: 'Mr. David Miller',
      description: 'Primary source evaluation on Post-WWII Southeast Asian decolonization treaties.'
    },
    {
      id: 'overdue-15',
      title: 'Macroeconomics Monetary Policy Analysis',
      due: 'Sep 05, 11:59 PM (77d overdue)',
      dueFull: 'Saturday, Sep 05, 2026 at 11:59 PM',
      course: 'Economics 12A · Dr. Pichdara Pen',
      subject: 'Economics',
      tags: ['Summative'],
      status: 'Overdue',
      points: '75 points',
      teacher: 'Dr. Pichdara Pen',
      description: 'Analyze central bank reserve requirement adjustments and inflation targeting.'
    }
  ];

  var ASSIGNMENTS = UPCOMING_TASKS;

  /* ── 4. Announcements Data ── */
  var ANNOUNCEMENTS = [
    {
      id: 'ann-1',
      title: 'Graduation & Prom 2026',
      meta: 'Event · Nov 20, 2026',
      category: 'Event',
      date: 'Nov 20, 2026',
      author: 'Office of Student Affairs',
      image: '../../assets/images/news-graduation.jpg',
      icon3d: 'confetti.png',
      summary: 'Commencement rehearsal schedules, venue seating allocations, and prom ticket reservations are officially available for Grade 12 cohorts starting this week.',
      body: 'Commencement rehearsal schedules, venue seating allocations, and prom ticket reservations are officially available for Grade 12 cohorts starting this week. Please visit the student affairs counter in Building A to confirm your guest headcount.'
    },
    {
      id: 'ann-2',
      title: 'University Application Workshop',
      meta: 'Academic · Nov 18, 2026',
      category: 'Academic',
      date: 'Nov 18, 2026',
      author: 'Academic Counseling Department',
      image: '../../assets/images/news-workshop.jpg',
      icon3d: 'graduation-cap.png',
      summary: 'Interactive guidance session on personal essays, Common App submissions, scholarship essays, and counselor recommendation letters in Hall A.',
      body: 'Interactive guidance session on personal essays, Common App submissions, scholarship essays, and counselor recommendation letters in Hall A. All Grade 11 and 12 students are strongly encouraged to bring their preliminary CV drafts.'
    },
    {
      id: 'ann-3',
      title: 'KNY 2026 – School Event',
      meta: 'Event · Nov 15, 2026',
      category: 'Event',
      date: 'Nov 15, 2026',
      author: 'Campus Activities Council',
      image: '../../assets/images/news-festival.jpg',
      icon3d: 'confetti.png',
      summary: 'Annual campus-wide cultural festivities, student exhibitions, and traditional sports games schedule now published on the main campus bulletin.',
      body: 'Annual school-wide cultural festivities, student exhibitions, and traditional sports schedules have been posted on the main campus board. Volunteer sign-ups for food stalls and stage management close this Friday.'
    }
  ];

  /* ── 5. My Classes Data ── */
  var MY_CLASSES = [
    {
      id: 'cls-1',
      name: 'Law',
      code: 'LAW-1201',
      meta: '12A · Dr. Pichdara Pen',
      dept: 'Social Sciences & Jurisprudence',
      teacher: 'Dr. Pichdara Pen',
      email: 'pichdara.pen@ngis.edu.kh',
      room: 'Room B101',
      icon3d: 'open-book.png',
      lessons: 14,
      assignments: 4,
      overview: 'Introduction to legal methodologies, jurisprudence fundamentals, and comparative institutional frameworks.'
    },
    {
      id: 'cls-2',
      name: 'Criminology',
      code: 'CRIM-1202',
      meta: '12A · Ms. Sreynich',
      dept: 'Social Sciences Department',
      teacher: 'Ms. Sreynich',
      email: 'sreynich.ch@ngis.edu.kh',
      room: 'Room B104',
      icon3d: 'business-report.png',
      lessons: 12,
      assignments: 3,
      overview: 'Sociological theories of crime, behavioral analytics, deterrence mechanisms, and modern juvenile justice systems.'
    },
    {
      id: 'cls-3',
      name: 'English',
      code: 'ENG-1201',
      meta: '12A · Mr. James Miller',
      dept: 'English Language & Literature',
      teacher: 'Mr. James Miller',
      email: 'james.miller@ngis.edu.kh',
      room: 'Room A302',
      icon3d: 'books.png',
      lessons: 18,
      assignments: 5,
      overview: 'Advanced rhetoric, critical analysis of 20th-century literature, composition, and academic research synthesis.'
    },
    {
      id: 'cls-4',
      name: 'Mathematics',
      code: 'MATH-1201',
      meta: '12A · Mr. David Wilson',
      dept: 'Mathematics Department',
      teacher: 'Mr. David Wilson',
      email: 'david.wilson@ngis.edu.kh',
      room: 'Room A203',
      icon3d: 'calculator.png',
      lessons: 20,
      assignments: 6,
      overview: 'Calculus, discrete probability distributions, matrix algebra, and vector calculus applications.'
    },
    {
      id: 'cls-5',
      name: 'Khmer Literature',
      code: 'KHM-1201',
      meta: '12A · Mr. Chhem Sokha',
      dept: 'Khmer Studies Department',
      teacher: 'Mr. Chhem Sokha',
      email: 'chhem.sokha@ngis.edu.kh',
      room: 'Room A302',
      icon3d: 'open-book.png',
      lessons: 16,
      assignments: 4,
      overview: 'Classical Khmer prose, poetry analysis, cultural heritage studies, and advanced literary composition.'
    },
    {
      id: 'cls-6',
      name: 'Mandarin Chinese',
      code: 'CHN-1201',
      meta: '12A · Ms. Li Wei',
      dept: 'Chinese Language Department',
      teacher: 'Ms. Li Wei',
      email: 'li.wei@ngis.edu.kh',
      room: 'Room C105',
      icon3d: 'compass.png',
      lessons: 15,
      assignments: 3,
      overview: 'HSK Level 4 curriculum, conversational syntax, reading comprehension, and character stroke mastery.'
    }
  ];

  /* ── 6. Weekly Calendar State & Events ── */
  // Base date anchor: Nov 16 to Nov 22, 2026
  var currentWeekOffset = 0;
  var ANCHOR_DATE = new Date(2026, 10, 21); // Saturday Nov 21, 2026

  var WEEK_EVENTS_DB = {
    '2026-11-16': [{ title: 'Law Project', time: 'Due', type: 'due' }],
    '2026-11-18': [{ title: 'Workshop', time: '14:00', type: 'event' }],
    '2026-11-20': [{ title: 'Career Talk', time: '10:00', type: 'event' }],
    '2026-11-21': [{ title: 'Library Study', time: '09:00', type: 'event' }]
  };

  /* Helper to format Date */
  function formatDate(d) {
    var year = d.getFullYear();
    var month = String(d.getMonth() + 1).padStart(2, '0');
    var day = String(d.getDate()).padStart(2, '0');
    return year + '-' + month + '-' + day;
  }

  var MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var FULL_MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  /* ── 7. Render Today's Classes ── */
  function isClassNow(cls, allCls) {
    if (!cls || !cls.time) return !!(cls && cls.active);
    try {
      var parts = cls.time.split(/[–\-]/);
      if (parts.length === 2) {
        var startParts = parts[0].trim().split(':');
        var endParts = parts[1].trim().split(':');
        var startMins = parseInt(startParts[0], 10) * 60 + parseInt(startParts[1], 10);
        var endMins = parseInt(endParts[0], 10) * 60 + parseInt(endParts[1], 10);
        var now = new Date();
        var nowMins = now.getHours() * 60 + now.getMinutes();

        // Check if current time falls within this period
        if (nowMins >= startMins && nowMins < endMins) {
          return true;
        }

        // If current time matches ANY other class period in the schedule, this class is NOT now
        if (allCls && allCls.length) {
          for (var i = 0; i < allCls.length; i++) {
            var other = allCls[i];
            if (other === cls || !other.time) continue;
            var op = other.time.split(/[–\-]/);
            if (op.length === 2) {
              var os = op[0].trim().split(':');
              var oe = op[1].trim().split(':');
              var osm = parseInt(os[0], 10) * 60 + parseInt(os[1], 10);
              var oem = parseInt(oe[0], 10) * 60 + parseInt(oe[1], 10);
              if (nowMins >= osm && nowMins < oem) {
                return false;
              }
            }
          }
        }
      }
    } catch (e) {}
    // If real time is outside school hours, respect dataset's active flag as fallback for demo/tests
    return !!cls.active;
  }

  function renderTodayClasses() {
    var container = document.getElementById('todayClassesList');
    if (!container) return;

    if (!TODAY_CLASSES.length) {
      container.innerHTML =
        '<div class="workspace-empty-state" style="padding: 36px 16px; text-align: center;">' +
          '<img src="../../assets/images/icons-3d/calendar.png" width="48" height="48" class="ngis-3d-icon" alt="No Classes" style="margin-bottom:8px; background: transparent !important;">' +
          '<div style="font-size: 14px; font-weight: 500; color: var(--color-text, #29352E);">No Classes Scheduled</div>' +
          '<p style="font-size: 12px; color: var(--color-text-secondary, #64746A); margin: 4px 0 0;">There are no academic periods scheduled for today.</p>' +
        '</div>';
      return;
    }

    container.innerHTML = TODAY_CLASSES.map(function (cls) {
      var isNow = isClassNow(cls, TODAY_CLASSES);
      var roomInfo = cls.gradeRoom || cls.room || '';
      var nowBadge = isNow ? '<span class="workspace-class-now" aria-label="Current lesson">Now</span>' : '';
      var activeClass = isNow ? ' is-active' : '';

      return (
        '<div class="workspace-row workspace-today-class-row' + activeClass + '" data-class-id="' + cls.id + '">' +
          '<span class="workspace-row-time workspace-class-time">' + (cls.time || '—') + '</span>' +
          '<div class="workspace-row-info workspace-class-info">' +
            '<div class="workspace-class-subject-row">' +
              '<span class="workspace-row-heading workspace-class-subject">' + (cls.subject || 'Unassigned Period') + '</span>' +
              nowBadge +
            '</div>' +
            (roomInfo ? '<div class="workspace-row-sub workspace-class-room">' + roomInfo + '</div>' : '') +
          '</div>' +
        '</div>'
      );
    }).join('');

    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(container);
    }
  }
  window.TODAY_CLASSES = TODAY_CLASSES;
  window.renderTodayClasses = renderTodayClasses;

  /* ── 8. Render Tasks & Deadlines (Centralized NGIS_STUDENT_ASSIGNMENTS Store) ── */
  var taskTabSeq = 0;

  function getCentralTasksByTab() {
    var Store = window.NGIS_STUDENT_ASSIGNMENTS;
    if (Store && typeof Store.getAll === 'function' && typeof Store.resolveStatus === 'function') {
      var all = Store.getAll();
      var upcoming = [];
      var past = [];
      var overdue = [];
      all.forEach(function (it) {
        var st = Store.resolveStatus(it);
        if (st.key === 'overdue') overdue.push({ item: it, st: st });
        else if (st.key === 'todo') upcoming.push({ item: it, st: st });
        else past.push({ item: it, st: st });
      });
      return { upcoming: upcoming, past: past, overdue: overdue, fromStore: true };
    }
    return {
      upcoming: UPCOMING_TASKS.map(function (t) { return { item: t, st: { key: 'todo', label: 'To Do' } }; }),
      past: PAST_TASKS.map(function (t) { return { item: t, st: { key: 'graded', label: 'Graded' } }; }),
      overdue: OVERDUE_TASKS.map(function (t) { return { item: t, st: { key: 'overdue', label: 'Overdue' } }; }),
      fromStore: false
    };
  }

  function renderUpcomingAssignments(animate) {
    var container = document.getElementById('upcomingAssignmentsList');
    if (!container) return;

    var buckets = getCentralTasksByTab();
    updateOverdueTabCount(buckets);

    var currentList = currentTaskTab === 'past'
      ? buckets.past
      : currentTaskTab === 'overdue'
        ? buckets.overdue
        : buckets.upcoming;

    var seq = ++taskTabSeq;
    var rm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function paintList() {
      if (seq !== taskTabSeq) return;

      if (!currentList.length) {
        container.innerHTML =
          '<div class="workspace-empty-state" style="padding: 32px 16px; text-align: center;">' +
            '<img src="../../assets/images/icons-3d/ok.png" width="44" height="44" class="ngis-3d-icon" alt="No Tasks" style="margin-bottom:6px;">' +
            '<div style="font-size: 14px; font-weight: 500; color: #29352E;">No Tasks</div>' +
            '<p style="font-size: 12px; color: #64746A; margin: 4px 0 0;">There are no ' + currentTaskTab + ' tasks right now.</p>' +
          '</div>';
        container.classList.remove('is-fading-out');
        return;
      }

      container.innerHTML = currentList.map(function (entry) {
        var task = entry.item;
        var st = entry.st;
        var isGraded = st.key === 'graded';
        var isSubmitted = st.key === 'submitted';
        var isOverdue = st.key === 'overdue';

        var iconSrc = '../../assets/images/icons-3d/' + (task.icon3d || 'notepad.png');
        var subLine = (task.subject || task.course || '') + (task.weight ? ' · Weight: ' + task.weight : '');
        var dueText = isGraded || isSubmitted
          ? (task.submission && task.submission.submittedLabel ? ('Submitted ' + task.submission.submittedLabel) : (task.due || task.dueLabel || ''))
          : ('Due ' + (task.dueLabel || task.due || ''));
        var statusCls = isGraded || isSubmitted
          ? 'workspace-task-status-graded'
          : isOverdue
            ? 'workspace-task-status-overdue'
            : 'workspace-task-status-pending';
        var statusText = isGraded && task.grade && task.grade.score != null
          ? (task.grade.score + '/' + (task.grade.maxScore || 100) + ' · Graded')
          : st.label;

        var btnClass = (isGraded || isSubmitted)
          ? 'workspace-task-submit-btn btn-graded'
          : 'workspace-task-submit-btn';
        var btnLabel = isGraded
          ? 'View Feedback'
          : isSubmitted
            ? 'View Submission'
            : (isOverdue ? 'Submit Late Work' : 'Submit Assignment');
        var btnAction = (isGraded || isSubmitted) ? 'detail' : 'submit';

        return (
          '<article class="workspace-task-card-row" tabindex="0" role="button" data-task-id="' + task.id + '" onclick="window.NGISWorkspace.openTaskDetail(\'' + task.id + '\')" onkeydown="if(event.key===\'Enter\'||event.key===\' \'){event.preventDefault();window.NGISWorkspace.openTaskDetail(\'' + task.id + '\');}">' +
            '<div class="workspace-task-header">' +
              '<div class="workspace-task-icon-wrap">' +
                '<img src="' + iconSrc + '" width="22" height="22" class="ngis-3d-icon" alt="" style="background:transparent!important;">' +
              '</div>' +
              '<div class="workspace-task-title-wrap">' +
                '<span class="workspace-task-title-text">' + task.title + '</span>' +
              '</div>' +
            '</div>' +
            '<div class="workspace-task-course-line">' +
              '<span class="workspace-task-course">' + subLine + '</span>' +
            '</div>' +
            '<div class="workspace-task-meta-action-row">' +
              '<div class="workspace-task-meta-group">' +
                '<span class="workspace-task-time">' + dueText + '</span>' +
                '<span class="workspace-task-status ' + statusCls + '">' + statusText + '</span>' +
              '</div>' +
              '<div class="workspace-task-action-wrap">' +
                '<button type="button" class="' + btnClass + '" data-ngis-label-keep="true" onclick="event.stopPropagation(); window.NGISWorkspace.' + (btnAction === 'submit' ? 'openTaskSubmit' : 'openTaskDetail') + '(\'' + task.id + '\')">' +
                  '<span>' + btnLabel + '</span>' +
                '</button>' +
              '</div>' +
            '</div>' +
          '</article>'
        );
      }).join('');

      if (window.NGIS && typeof window.NGIS.hydrate === 'function') {
        window.NGIS.hydrate(container);
      }
      requestAnimationFrame(function () {
        if (seq === taskTabSeq) container.classList.remove('is-fading-out');
      });
    }

    if (animate && !rm) {
      container.classList.add('is-fading-out');
      setTimeout(paintList, 130);
    } else {
      paintList();
    }
  }

  /* ── 9. Render Announcements (News Style with Picture + Text) ── */
  function renderAnnouncements() {
    var container = document.getElementById('announcementsList');
    if (!container) return;

    if (!ANNOUNCEMENTS.length) {
      container.innerHTML =
        '<div class="workspace-empty-state">' +
          '<img src="../../assets/images/icons-3d/megaphone.png" width="48" height="48" class="ngis-3d-icon" alt="Announcements">' +
          '<span>No school announcements at this time.</span>' +
        '</div>';
      return;
    }

    container.innerHTML = ANNOUNCEMENTS.map(function (ann) {
      var imgHtml = ann.image
        ? '<div class="workspace-news-thumb-wrap">' +
            '<img src="' + ann.image + '" class="workspace-news-thumb" alt="' + ann.title + '" loading="lazy">' +
          '</div>'
        : '';

      return (
        '<article class="workspace-news-row" data-ann-id="' + ann.id + '" role="button" tabindex="0" title="Read ' + ann.title + '">' +
          imgHtml +
          '<div class="workspace-news-content">' +
            '<div class="workspace-news-meta">' +
              '<span class="workspace-news-cat">' + (ann.category || 'News') + '</span>' +
              '<span class="workspace-news-dot">·</span>' +
              '<span class="workspace-news-date">' + ann.date + '</span>' +
            '</div>' +
            '<h4 class="workspace-news-title">' + ann.title + '</h4>' +
            '<p class="workspace-news-snippet">' + (ann.summary || ann.body) + '</p>' +
          '</div>' +
          '<span data-ngis-icon="chevronRight" class="workspace-news-chevron" aria-hidden="true"></span>' +
        '</article>'
      );
    }).join('');

    container.querySelectorAll('.workspace-news-row').forEach(function (row) {
      row.addEventListener('click', function () {
        var id = row.getAttribute('data-ann-id');
        var found = ANNOUNCEMENTS.find(function (a) { return a.id === id; });
        if (found) openAnnouncementModal(found);
      });
      row.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          var id = row.getAttribute('data-ann-id');
          var found = ANNOUNCEMENTS.find(function (a) { return a.id === id; });
          if (found) openAnnouncementModal(found);
        }
      });
    });
  }

  /* ── Teacher Profile Popover (ManageBac Pattern: Only Email and Name) ── */
  var currentPopoverTrigger = null;

  function ensureTeacherPopover() {
    var popover = document.getElementById('wsTeacherPopover');
    var backdrop = document.getElementById('wsTeacherPopoverBackdrop');

    if (!backdrop) {
      backdrop = document.createElement('div');
      backdrop.id = 'wsTeacherPopoverBackdrop';
      backdrop.className = 'workspace-popover-backdrop';
      backdrop.style.display = 'none';
      document.body.appendChild(backdrop);

      backdrop.addEventListener('click', closeTeacherProfilePopover);
    }

    if (!popover) {
      popover = document.createElement('div');
      popover.id = 'wsTeacherPopover';
      popover.className = 'workspace-teacher-popover';
      popover.setAttribute('role', 'dialog');
      popover.setAttribute('aria-modal', 'true');
      popover.setAttribute('aria-label', 'Teacher Profile');
      popover.style.display = 'none';
      document.body.appendChild(popover);

      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && popover.style.display !== 'none') {
          closeTeacherProfilePopover();
        }
      });

      window.addEventListener('resize', function () {
        if (popover.style.display !== 'none' && currentPopoverTrigger) {
          positionTeacherPopover(popover, currentPopoverTrigger);
        }
      });
      window.addEventListener('scroll', function () {
        if (popover.style.display !== 'none' && currentPopoverTrigger) {
          positionTeacherPopover(popover, currentPopoverTrigger);
        }
      }, { passive: true });
    }

    return { popover: popover, backdrop: backdrop };
  }

  function positionTeacherPopover(popoverEl, triggerEl) {
    if (!triggerEl) return;
    var rect = triggerEl.getBoundingClientRect();
    var popWidth = 260;
    var popHeight = 170;
    var viewportWidth = window.innerWidth;
    var viewportHeight = window.innerHeight;

    if (viewportWidth <= 640) {
      popoverEl.style.position = 'fixed';
      popoverEl.style.top = '50%';
      popoverEl.style.left = '50%';
      popoverEl.style.transform = 'translate(-50%, -50%)';
    } else {
      popoverEl.style.position = 'absolute';
      popoverEl.style.transform = 'none';

      var top = rect.bottom + window.scrollY + 8;
      var left = rect.left + window.scrollX - (popWidth / 2) + (rect.width / 2);

      // Clamp horizontally to stay inside viewport
      if (left + popWidth > viewportWidth - 16) {
        left = viewportWidth - popWidth - 16;
      }
      if (left < 16) {
        left = 16;
      }

      // If bottom exceeds viewport, position above trigger
      if (rect.bottom + popHeight + 16 > viewportHeight && rect.top - popHeight - 16 > 0) {
        top = rect.top + window.scrollY - popHeight - 8;
      }

      popoverEl.style.top = top + 'px';
      popoverEl.style.left = left + 'px';
    }
  }

  function openTeacherProfilePopover(cls, triggerEl) {
    if (!cls) return;
    var els = ensureTeacherPopover();
    var popover = els.popover;
    var backdrop = els.backdrop;
    currentPopoverTrigger = triggerEl;

    var initials = (cls.teacher || 'T').split(' ').map(function(w){return w[0];}).filter(Boolean).slice(-2).join('').toUpperCase();
    var email = cls.email || 'faculty@ngis.edu.kh';

    popover.innerHTML =
      '<button type="button" class="workspace-teacher-popover-close" id="wsTeacherPopoverClose" aria-label="Close profile">' +
        '<span data-ngis-icon="close"></span>' +
      '</button>' +
      '<div class="workspace-teacher-popover-avatar">' + initials + '</div>' +
      '<div class="workspace-teacher-popover-name">' + cls.teacher + '</div>' +
      '<a href="mailto:' + email + '" class="workspace-teacher-popover-email" title="Send email to ' + cls.teacher + '">' + email + '</a>';

    popover.style.display = 'block';
    backdrop.style.display = 'block';

    positionTeacherPopover(popover, triggerEl);

    var closeBtn = popover.querySelector('#wsTeacherPopoverClose');
    if (closeBtn) {
      closeBtn.addEventListener('click', closeTeacherProfilePopover);
      closeBtn.focus();
    }

    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(popover);
    }
  }

  function closeTeacherProfilePopover() {
    var popover = document.getElementById('wsTeacherPopover');
    var backdrop = document.getElementById('wsTeacherPopoverBackdrop');
    if (popover) popover.style.display = 'none';
    if (backdrop) backdrop.style.display = 'none';
    if (currentPopoverTrigger && typeof currentPopoverTrigger.focus === 'function') {
      currentPopoverTrigger.focus();
    }
    currentPopoverTrigger = null;
  }

  /* ── 10. Render My Classes (ManageBac Image 2 Full-Width Style) ── */
  function renderMyClasses() {
    var container = document.getElementById('myClassesList');
    if (!container) return;

    var countEl = document.getElementById('myClassesCount');
    if (countEl) countEl.textContent = MY_CLASSES.length;

    if (!MY_CLASSES.length) {
      container.innerHTML =
        '<div class="workspace-empty-state">' +
          '<img src="../../assets/images/icons-3d/books.png" width="48" height="48" class="ngis-3d-icon" alt="No classes">' +
          '<span>No enrolled classes found for this semester.</span>' +
        '</div>';
      return;
    }

    container.innerHTML = MY_CLASSES.map(function (cls) {
      var iconHtml = cls.icon3d
        ? '<img src="../../assets/images/icons-3d/' + cls.icon3d + '" width="24" height="24" class="ngis-3d-icon" alt="' + cls.name + '" loading="lazy">'
        : '<span data-ngis-icon="book" style="font-size:20px;color:#176B45;"></span>';

      var initials = (cls.teacher || 'T').split(' ').map(function(w){return w[0];}).filter(Boolean).slice(-2).join('').toUpperCase();

      return (
        '<div class="workspace-class-row" data-class-code="' + cls.code + '">' +
          '<div class="workspace-class-left">' +
            '<div class="workspace-class-icon">' + iconHtml + '</div>' +
            '<div class="workspace-class-info">' +
              '<h4 class="workspace-class-title">' + cls.name + ' · Grade 10A</h4>' +
              '<div class="workspace-class-sub">' + cls.code + ' · ' + (cls.dept || 'Academic Core') + ' · ' + (cls.room || 'Hall A') + '</div>' +
            '</div>' +
          '</div>' +
          '<div class="workspace-class-right">' +
            '<div class="workspace-class-teacher">' +
              '<div class="workspace-teacher-avatar-wrap">' +
                '<div class="workspace-teacher-avatar">' + initials + '</div>' +
              '</div>' +
              '<span class="workspace-teacher-name">' + cls.teacher + '</span>' +
            '</div>' +
            '<div class="workspace-class-actions">' +
              '<a href="mailto:' + (cls.email || 'teacher@ngis.edu.kh') + '" class="workspace-class-icon-btn" title="Email ' + cls.teacher + '" aria-label="Email ' + cls.teacher + '">' +
                '<span data-ngis-icon="mail"></span>' +
              '</a>' +
            '</div>' +
          '</div>' +
        '</div>'
      );
    }).join('');

    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(container);
    }
  }
  window.TODAY_CLASSES = TODAY_CLASSES;
  window.renderTodayClasses = renderTodayClasses;

  /* ── 11. Render Weekly Calendar & Navigation ── */
  function getStartOfWeek(date, offsetWeeks) {
    var d = new Date(date);
    d.setDate(d.getDate() + (offsetWeeks * 7));
    var day = d.getDay();
    var diff = d.getDate() - day + (day === 0 ? -6 : 1); // Adjust when day is Sunday
    return new Date(d.setDate(diff));
  }

  function renderWeeklyCalendar() {
    var startOfWeek = getStartOfWeek(ANCHOR_DATE, currentWeekOffset);
    var endOfWeek = new Date(startOfWeek);
    endOfWeek.setDate(endOfWeek.getDate() + 6);

    // Update label range
    var rangeLabel = document.getElementById('calRangeLabel');
    if (rangeLabel) {
      var sMonth = MONTH_NAMES[startOfWeek.getMonth()];
      var eMonth = MONTH_NAMES[endOfWeek.getMonth()];
      var sYear = startOfWeek.getFullYear();
      var eYear = endOfWeek.getFullYear();

      var labelStr = sMonth + ' ' + startOfWeek.getDate() + ', ' + sYear + ' – ' +
                     eMonth + ' ' + endOfWeek.getDate() + ', ' + eYear;
      if (sMonth === eMonth && sYear === eYear) {
        labelStr = sMonth + ' ' + startOfWeek.getDate() + ' – ' + endOfWeek.getDate() + ', ' + sYear;
      }
      rangeLabel.textContent = labelStr;
    }

    var weekGrid = document.getElementById('weekGrid');
    var mobileAgenda = document.getElementById('mobileAgendaList');

    var daysHtml = '';
    var agendaHtml = '';

    var todayStr = formatDate(ANCHOR_DATE);

    for (var i = 0; i < 7; i++) {
      var curDay = new Date(startOfWeek);
      curDay.setDate(curDay.getDate() + i);

      var curDayStr = formatDate(curDay);
      var dayName = DAY_NAMES[curDay.getDay()];
      var dayNum = curDay.getDate();
      var isToday = (curDayStr === todayStr);

      var evList = WEEK_EVENTS_DB[curDayStr] || [];

      // Desktop Column
      var eventsHtml = evList.map(function (ev) {
        var isDue = (ev.type === 'due');
        return (
          '<div class="workspace-event-block' + (isDue ? ' is-due' : '') + '" title="' + ev.title + '">' +
            '<div class="workspace-event-title">' + ev.title + '</div>' +
            '<div class="workspace-event-time">' + ev.time + '</div>' +
          '</div>'
        );
      }).join('');

      daysHtml +=
        '<div class="workspace-day-col' + (isToday ? ' is-today' : '') + '">' +
          '<div class="workspace-day-header">' +
            '<div class="workspace-day-name">' + dayName + '</div>' +
            '<span class="workspace-day-num">' + dayNum + '</span>' +
          '</div>' +
          '<div class="workspace-day-events">' +
            eventsHtml +
          '</div>' +
        '</div>';

      // Mobile Agenda Item (only if has events or is today)
      if (isToday || evList.length > 0) {
        var mobileEvents = evList.map(function (ev) {
          return (
            '<div style="font-size:12px;font-weight:500;color:#166534;background:#F0FDF4;padding:4px 8px;border-radius:4px;border-left:2px solid #16A34A;display:flex;align-items:center;justify-content:space-between;">' +
              '<span>' + ev.title + '</span>' +
              '<span style="font-size:11px;color:#15803D;">' + ev.time + '</span>' +
            '</div>'
          );
        }).join('');

        agendaHtml +=
          '<div class="workspace-agenda-day-item' + (isToday ? ' is-today' : '') + '">' +
            '<div class="workspace-agenda-day-title">' +
              '<span>' + dayName + ', ' + MONTH_NAMES[curDay.getMonth()] + ' ' + dayNum + '</span>' +
              (isToday ? '<span style="font-size:10px;background:#DCFCE7;color:#166534;padding:2px 6px;border-radius:4px;">Today</span>' : '') +
            '</div>' +
            (mobileEvents || '<div style="font-size:11px;color:#94A3B8;">No scheduled events.</div>') +
          '</div>';
      }
    }

    if (weekGrid) weekGrid.innerHTML = daysHtml;
    if (mobileAgenda) mobileAgenda.innerHTML = agendaHtml || '<div style="padding:12px;text-align:center;color:#94A3B8;font-size:12px;">No scheduled events this week.</div>';

    // Hydrate icons
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons();
    }
  }

  /* ── 12. Modals & Dialog Handling ── */
  function ensureModalContainer() {
    var overlay = document.getElementById('wsModalOverlay');
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.id = 'wsModalOverlay';
      overlay.className = 'workspace-modal-overlay';
      overlay.innerHTML =
        '<div class="workspace-modal-card" id="wsModalCard" role="dialog" aria-modal="true">' +
          '<div class="workspace-modal-head">' +
            '<div class="workspace-modal-title" id="wsModalTitle"></div>' +
            '<button type="button" class="workspace-modal-close" id="wsModalCloseBtn" aria-label="Close dialog">' +
              '<span data-ngis-icon="close"></span>' +
            '</button>' +
          '</div>' +
          '<div class="workspace-modal-body" id="wsModalBody"></div>' +
          '<div class="workspace-modal-foot" id="wsModalFoot"></div>' +
        '</div>';
      document.body.appendChild(overlay);

      overlay.addEventListener('click', function (e) {
        if (e.target === overlay) closeModal();
      });

      var closeBtn = overlay.querySelector('#wsModalCloseBtn');
      if (closeBtn) closeBtn.addEventListener('click', closeModal);

      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && overlay.classList.contains('is-open')) closeModal();
      });
    }
    return overlay;
  }

  function openModal(title, bodyHtml, footHtml) {
    var overlay = ensureModalContainer();
    var titleEl = overlay.querySelector('#wsModalTitle');
    var bodyEl = overlay.querySelector('#wsModalBody');
    var footEl = overlay.querySelector('#wsModalFoot');

    if (titleEl) titleEl.innerHTML = title;
    if (bodyEl) bodyEl.innerHTML = bodyHtml;
    if (footEl) footEl.innerHTML = footHtml || '<button type="button" class="workspace-btn-secondary" onclick="document.getElementById(\'wsModalOverlay\').classList.remove(\'is-open\');">Close</button>';

    overlay.classList.add('is-open');
    if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }

    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons(overlay);
    }
  }

  function closeModal() {
    var overlay = document.getElementById('wsModalOverlay');
    if (overlay) overlay.classList.remove('is-open');
    if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
  }

  /* Specialized Modals */
  function openClassDetailModal(cls) {
    var title = '<img src="../../assets/images/icons-3d/open-book.png" width="22" height="22" class="ngis-3d-icon" style="margin-right:8px;" alt="Class"> ' + cls.name + ' · Class Overview';
    var body =
      '<div style="display:flex;flex-direction:column;gap:14px;">' +
        '<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:14px;display:grid;grid-template-columns:1fr 1fr;gap:10px;">' +
          '<div><div style="font-size:11px;color:#64748B;">Department</div><div style="font-size:13px;font-weight:500;color:#0F172A;">' + (cls.dept || 'Academic Core') + '</div></div>' +
          '<div><div style="font-size:11px;color:#64748B;">Instructor</div><div style="font-size:13px;font-weight:500;color:#0F172A;">' + (cls.teacher || 'Assigned Faculty') + '</div></div>' +
          '<div><div style="font-size:11px;color:#64748B;">Location / Hall</div><div style="font-size:13px;font-weight:500;color:#0F172A;">' + (cls.room || 'Classroom 12A') + '</div></div>' +
          '<div><div style="font-size:11px;color:#64748B;">Current Standing</div><div style="font-size:13px;font-weight:500;color:#16A34A;">In Good Standing (92%)</div></div>' +
        '</div>' +
        '<div>' +
          '<div style="font-weight:500;margin-bottom:4px;color:#0F172A;">Syllabus &amp; Course Scope</div>' +
          '<p style="color:#475569;font-size:13px;margin:0 0 10px 0;">' + (cls.overview || 'Comprehensive course framework emphasizing critical inquiry and academic mastery.') + '</p>' +
        '</div>' +
        '<div style="border-top:1px solid #E2E8F0;padding-top:12px;display:flex;flex-direction:column;gap:8px;">' +
          '<div style="font-size:12px;font-weight:500;color:#0F172A;">Active Modules</div>' +
          '<div style="font-size:12px;color:#475569;display:flex;align-items:center;justify-content:space-between;background:#FAFBFB;padding:8px 10px;border-radius:6px;border:1px solid #E2E8F0;">' +
            '<span>Unit 1: Foundations &amp; Research</span>' +
            '<span style="color:#16A34A;font-weight:500;">Complete</span>' +
          '</div>' +
          '<div style="font-size:12px;color:#475569;display:flex;align-items:center;justify-content:space-between;background:#FAFBFB;padding:8px 10px;border-radius:6px;border:1px solid #E2E8F0;">' +
            '<span>Unit 2: Critical Case Applications</span>' +
            '<span style="color:#D97706;font-weight:500;">In Progress</span>' +
          '</div>' +
        '</div>' +
      '</div>';

    var foot =
      '<a href="student-assignments.html" class="workspace-btn-primary"><span data-ngis-icon="documents"></span>View Class Tasks</a>' +
      '<button type="button" class="workspace-btn-secondary" onclick="document.getElementById(\'wsModalOverlay\').classList.remove(\'is-open\');">Close</button>';

    openModal(title, body, foot);
  }

  function openAssignmentModal(asg) {
    var title = '<img src="../../assets/images/icons-3d/notepad.png" width="22" height="22" class="ngis-3d-icon" style="margin-right:8px;background:transparent!important;" alt="Assignment"> ' + asg.title;
    var body =
      '<div style="display:flex;flex-direction:column;gap:14px;">' +
        '<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:12px;display:grid;grid-template-columns:1fr 1fr;gap:10px;">' +
          '<div><div style="font-size:11px;color:#64748B;">Subject / Course</div><div style="font-size:13px;font-weight:500;color:#0F172A;">' + (asg.course || asg.subject) + '</div></div>' +
          '<div><div style="font-size:11px;color:#64748B;">Due Date</div><div style="font-size:13px;font-weight:500;color:#DC2626;">' + (asg.dueFull || asg.due) + '</div></div>' +
          '<div><div style="font-size:11px;color:#64748B;">Instructor</div><div style="font-size:13px;font-weight:500;color:#0F172A;">' + (asg.teacher || 'Department Faculty') + '</div></div>' +
          '<div><div style="font-size:11px;color:#64748B;">Maximum Points</div><div style="font-size:13px;font-weight:500;color:#0F172A;">' + (asg.points || '100 points') + '</div></div>' +
        '</div>' +
        '<div>' +
          '<div style="font-weight:500;margin-bottom:6px;color:#0F172A;">Task Brief</div>' +
          '<p style="color:#475569;font-size:13px;margin:0;line-height:1.5;">' + asg.description + '</p>' +
        '</div>' +
        '<div style="border:2px dashed #CBD5E1;border-radius:10px;padding:20px;text-align:center;background:#F8FAFC;">' +
          '<span data-ngis-icon="download" style="font-size:24px;color:#176B45;display:inline-block;margin-bottom:6px;"></span>' +
          '<div style="font-size:13px;font-weight:500;color:#0F172A;">Upload submission file (PDF, DOCX)</div>' +
          '<div style="font-size:11px;color:#64748B;margin-top:2px;">Maximum upload size: 25MB</div>' +
          '<input type="file" id="asgFileInput" style="display:none;" onchange="alert(\'File selected: \' + this.files[0].name);">' +
          '<button type="button" class="workspace-btn-secondary" style="margin-top:10px;" onclick="document.getElementById(\'asgFileInput\').click();">Select File</button>' +
        '</div>' +
      '</div>';

    var foot =
      '<button type="button" class="workspace-btn-primary" onclick="handleAssignmentSubmit(\'' + asg.id + '\')"><span data-ngis-icon="checkCircle"></span>Submit Coursework</button>' +
      '<button type="button" class="workspace-btn-secondary" onclick="document.getElementById(\'wsModalOverlay\').classList.remove(\'is-open\');">Cancel</button>';

    openModal(title, body, foot);
  }

  function openAnnouncementModal(ann) {
    var title = '<img src="../../assets/images/icons-3d/megaphone.png" width="22" height="22" class="ngis-3d-icon" style="margin-right:8px;" alt="Announcement"> ' + ann.title;
    var bannerHtml = ann.image
      ? '<div style="width:100%;height:180px;border-radius:8px;overflow:hidden;margin-bottom:8px;background:#F1F5F9;">' +
          '<img src="' + ann.image + '" alt="' + ann.title + '" style="width:100%;height:100%;object-fit:cover;">' +
        '</div>'
      : '';

    var body =
      '<div style="display:flex;flex-direction:column;gap:12px;">' +
        bannerHtml +
        '<div style="display:flex;align-items:center;justify-content:space-between;padding-bottom:10px;border-bottom:1px solid #E2E8F0;flex-wrap:wrap;gap:8px;">' +
          '<span style="font-size:12px;color:#64748B;">Posted by: <span style="font-weight:500;color:#29352E;">' + ann.author + '</span></span>' +
          '<span style="font-size:12px;color:#176B45;font-weight:500;">' + (ann.category || 'News') + ' · ' + ann.date + '</span>' +
        '</div>' +
        '<div style="font-size:13.5px;line-height:1.6;color:#1E293B;">' +
          ann.body +
        '</div>' +
      '</div>';

    openModal(title, body);
  }

  function openAddEventModal() {
    var title = '<img src="../../assets/images/icons-3d/calendar.png" width="22" height="22" class="ngis-3d-icon" style="margin-right:8px;" alt="Calendar"> Add Personal Event';
    var todayStr = formatDate(new Date());
    var body =
      '<form id="addEventForm" style="display:flex;flex-direction:column;gap:12px;" onsubmit="return false;">' +
        '<div>' +
          '<label style="display:block;font-size:12px;font-weight:500;color:#29352E;margin-bottom:4px;">Event Title</label>' +
          '<input type="text" id="evTitleInput" required placeholder="e.g. Physics Revision, Group Study" style="width:100%;padding:8px 12px;border:1px solid #CBD5E1;border-radius:6px;font-size:13px;box-sizing:border-box;">' +
        '</div>' +
        '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">' +
          '<div>' +
            '<label style="display:block;font-size:12px;font-weight:500;color:#29352E;margin-bottom:4px;">Date</label>' +
            '<input type="date" id="evDateInput" value="' + todayStr + '" style="width:100%;padding:8px 10px;border:1px solid #CBD5E1;border-radius:6px;font-size:13px;box-sizing:border-box;">' +
          '</div>' +
          '<div>' +
            '<label style="display:block;font-size:12px;font-weight:500;color:#29352E;margin-bottom:4px;">Time</label>' +
            '<input type="text" id="evTimeInput" value="15:00" placeholder="e.g. 15:00, Due" style="width:100%;padding:8px 10px;border:1px solid #CBD5E1;border-radius:6px;font-size:13px;box-sizing:border-box;">' +
          '</div>' +
        '</div>' +
        '<div>' +
          '<label style="display:block;font-size:12px;font-weight:500;color:#29352E;margin-bottom:4px;">Category</label>' +
          '<select id="evTypeInput" style="width:100%;padding:8px 10px;border:1px solid #CBD5E1;border-radius:6px;font-size:13px;box-sizing:border-box;background:#fff;">' +
            '<option value="event">Personal Study / Activity</option>' +
            '<option value="due">Assignment Deadline / Due</option>' +
          '</select>' +
        '</div>' +
      '</form>';

    var foot =
      '<button type="button" class="workspace-btn-primary" id="btnSaveEventSubmit"><span data-ngis-icon="checkCircle"></span>Save Event</button>' +
      '<button type="button" class="workspace-btn-secondary" onclick="document.getElementById(\'wsModalOverlay\').classList.remove(\'is-open\');">Cancel</button>';

    openModal(title, body, foot);

    var saveBtn = document.getElementById('btnSaveEventSubmit');
    if (saveBtn) {
      saveBtn.addEventListener('click', function () {
        var tInput = document.getElementById('evTitleInput');
        var dInput = document.getElementById('evDateInput');
        var timeInput = document.getElementById('evTimeInput');
        var typeInput = document.getElementById('evTypeInput');

        if (!tInput || !tInput.value.trim()) {
          alert('Please enter an event title.');
          return;
        }

        var dVal = dInput ? dInput.value : todayStr;
        if (!WEEK_EVENTS_DB[dVal]) {
          WEEK_EVENTS_DB[dVal] = [];
        }
        WEEK_EVENTS_DB[dVal].push({
          title: tInput.value.trim(),
          time: timeInput ? timeInput.value.trim() : '15:00',
          type: typeInput ? typeInput.value : 'event'
        });

        renderWeeklyCalendar();
        closeModal();
      });
    }
  }

  /* ── 13. Event Listeners & Wire-up ── */
  function updateOverdueTabCount(buckets) {
    var b = buckets || getCentralTasksByTab();
    var upBtn = document.querySelector('.workspace-task-tab[data-task-tab="upcoming"]');
    var pastBtn = document.querySelector('.workspace-task-tab[data-task-tab="past"]');
    var overdueBtn = document.querySelector('.workspace-task-tab[data-task-tab="overdue"]');
    if (upBtn) upBtn.textContent = 'Upcoming (' + b.upcoming.length + ')';
    if (pastBtn) pastBtn.textContent = 'Past (' + b.past.length + ')';
    if (overdueBtn) overdueBtn.textContent = 'Overdue (' + b.overdue.length + ')';
  }

  window.handleAssignmentSubmit = function (taskId) {
    var odIdx = OVERDUE_TASKS.findIndex(function (t) { return t.id === taskId; });
    if (odIdx !== -1) {
      OVERDUE_TASKS.splice(odIdx, 1);
      updateOverdueTabCount();
    }
    var ucIdx = UPCOMING_TASKS.findIndex(function (t) { return t.id === taskId; });
    if (ucIdx !== -1) {
      UPCOMING_TASKS.splice(ucIdx, 1);
    }
    renderUpcomingAssignments();
    if (window.toast) {
      window.toast('Coursework submitted successfully!', 'success');
    } else {
      alert('Coursework submitted successfully!');
    }
    var overlay = document.getElementById('wsModalOverlay');
    if (overlay) overlay.classList.remove('is-open');
  };

  function setupTaskTabsControls() {
    var tabsContainer = document.querySelector('.workspace-tasks-tabs');
    var tabBtns = Array.prototype.slice.call(document.querySelectorAll('.workspace-task-tab'));
    var panel = document.getElementById('upcomingAssignmentsList');

    function selectTab(btn, shouldFocus) {
      if (!btn) return;
      var selected = btn.getAttribute('data-task-tab');
      if (!selected) return;

      currentTaskTab = selected;

      tabBtns.forEach(function (b) {
        var isCur = b === btn;
        b.classList.toggle('active', isCur);
        b.setAttribute('aria-selected', isCur ? 'true' : 'false');
        b.setAttribute('tabindex', isCur ? '0' : '-1');
      });

      if (panel) {
        var labelId = btn.id || ('taskTab' + selected.charAt(0).toUpperCase() + selected.slice(1));
        panel.setAttribute('aria-labelledby', labelId);
      }

      if (shouldFocus) {
        btn.focus();
      }

      renderUpcomingAssignments(true);
    }

    tabBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        selectTab(this, false);
      });
    });

    // Keyboard arrow navigation (ArrowLeft, ArrowRight, Home, End)
    if (tabsContainer) {
      tabsContainer.addEventListener('keydown', function (e) {
        var focused = document.activeElement;
        var idx = tabBtns.indexOf(focused);
        if (idx === -1) return;

        var nextIdx = -1;
        if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
          e.preventDefault();
          nextIdx = (idx + 1) % tabBtns.length;
        } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
          e.preventDefault();
          nextIdx = (idx - 1 + tabBtns.length) % tabBtns.length;
        } else if (e.key === 'Home') {
          e.preventDefault();
          nextIdx = 0;
        } else if (e.key === 'End') {
          e.preventDefault();
          nextIdx = tabBtns.length - 1;
        }

        if (nextIdx !== -1 && tabBtns[nextIdx]) {
          selectTab(tabBtns[nextIdx], true);
        }
      });
    }

    updateOverdueTabCount();
  }

  function setupCalendarControls() {
    var prevBtn = document.getElementById('calPrevBtn');
    var nextBtn = document.getElementById('calNextBtn');
    var todayBtn = document.getElementById('calTodayBtn');
    var addBtn = document.getElementById('btnAddPersonalEvent');

    if (prevBtn) {
      prevBtn.addEventListener('click', function () {
        currentWeekOffset--;
        renderWeeklyCalendar();
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener('click', function () {
        currentWeekOffset++;
        renderWeeklyCalendar();
      });
    }

    if (todayBtn) {
      todayBtn.addEventListener('click', function () {
        currentWeekOffset = 0;
        renderWeeklyCalendar();
      });
    }

    if (addBtn) {
      addBtn.addEventListener('click', openAddEventModal);
    }
  }

  /* Keyboard shortcut Ctrl+K */
  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) {
      e.preventDefault();
      var inp = document.getElementById('workspaceSearchInput');
      if (inp) inp.focus();
    }
  });

  /* ── 14. Initialize Workspace ── */
  function initWorkspace() {
    renderTodayClasses();
    renderUpcomingAssignments();
    setupTaskTabsControls();
    renderAnnouncements();
    renderMyClasses();
    renderWeeklyCalendar();
    setupCalendarControls();

    // Hydrate icons
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
      window.NGIS.hydrateIcons();
    }
  }

  // Self-execute when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initWorkspace);
  } else {
    initWorkspace();
  }

  window.addEventListener('ngis:student-assignments-changed', function () {
    renderUpcomingAssignments(false);
  });

  // Export for external trigger
  window.NGISWorkspace = {
    init: initWorkspace,
    openClassModal: openClassDetailModal,
    openAssignmentModal: openAssignmentModal,
    openAnnouncementModal: openAnnouncementModal,
    openTeacherProfile: openTeacherProfilePopover,
    closeTeacherProfile: closeTeacherProfilePopover,
    openTaskDetail: function (taskId) {
      if (window.NGIS_SA_UI && typeof window.NGIS_SA_UI.openAssignment === 'function' &&
          window.NGIS_STUDENT_ASSIGNMENTS && window.NGIS_STUDENT_ASSIGNMENTS.getById(taskId)) {
        window.NGIS_SA_UI.openAssignment(taskId);
        return;
      }
      var all = UPCOMING_TASKS.concat(PAST_TASKS).concat(OVERDUE_TASKS);
      var found = all.find(function (t) { return t.id === taskId; });
      if (found) openAssignmentModal(found);
    },
    openTaskSubmit: function (taskId) {
      if (window.NGIS_SA_UI && typeof window.NGIS_SA_UI.openSubmit === 'function' &&
          window.NGIS_STUDENT_ASSIGNMENTS && window.NGIS_STUDENT_ASSIGNMENTS.getById(taskId)) {
        window.NGIS_SA_UI.openSubmit(taskId);
        return;
      }
      window.NGISWorkspace.openTaskDetail(taskId);
    },
    closeModal: closeModal
  };

})();
