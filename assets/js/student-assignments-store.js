/* ============================================================================
   NGIS-SYSTEM — Centralized Student Assignments Local DEMO Store (v3.0)
   Frontend-only demonstration data & state manager (localStorage backed).
   Single source of truth for All, To Do, Submitted, and Graded coursework,
   unified status resolution, department/class scoping, file attachments,
   and teacher-published feedback. Zero backend dependencies.
   ============================================================================ */
(function (window) {
  'use strict';

  var STORAGE_KEY = 'ngis_demo_student_assignments_v3';

  var DEPT_META = {
    khmer:   { id: 'dept-khm', classId: 'cls-khm-10a', label: 'Khmer Studies Department' },
    english: { id: 'dept-eng', classId: 'cls-10a',     label: 'English Department' },
    chinese: { id: 'dept-chn', classId: 'cls-chn-10a', label: 'Chinese Language Department' },
    math:    { id: 'dept-mat', classId: 'cls-khm-10a', label: 'Mathematics Department' },
    science: { id: 'dept-sci', classId: 'cls-khm-10a', label: 'Science Department' },
    history: { id: 'dept-hum', classId: 'cls-khm-10a', label: 'Social Studies Department' },
    cs:      { id: 'dept-cs',  classId: 'cls-10a',     label: 'Computer Science Department' }
  };

  var DEFAULT_ASSIGNMENTS = [
    /* ── TO DO (5 records, including 1 overdue with late submission permitted) ── */
    {
      id: 'asgn-eng-comp-lit',
      title: 'English Essay — Comparative Literature',
      subject: 'English Literature',
      department: 'english',
      departmentId: 'dept-eng',
      departmentLabel: 'English Department',
      classId: 'cls-10a',
      className: 'Grade 10A',
      icon3d: 'open-book.png',
      teacher: 'Dr. Vance Miller',
      weight: '25%',
      dueDateISO: '2026-12-20T23:59:00',
      dueLabel: 'Dec 20, 11:59 PM',
      dueShort: 'Dec 20',
      timingHint: '7 days remaining',
      isOverdue: false,
      allowLate: true,
      allowResubmit: true,
      maxFiles: 2,
      status: 'todo',
      description: 'Write a structured comparative literary essay examining themes of identity and resilience across two assigned course texts.',
      requirements: [
        'MLA format with 12pt serif or clean sans-serif font and double spacing',
        'Minimum 1,500 words excluding bibliography',
        'Cite at least three peer-reviewed academic sources',
        'Upload final document as PDF or DOCX (max 25 MB)'
      ],
      resources: [
        { id: 'res-eng-1', name: 'Citation_Guidelines.pdf', format: 'PDF', size: '420 KB', previewText: 'MLA 9th Edition quick reference: in-text author-page citations, Works Cited indentation, and peer-reviewed journal verification checklist.' },
        { id: 'res-eng-2', name: 'Comparative_Essay_Rubric.pdf', format: 'PDF', size: '285 KB', previewText: 'Grading Breakdown (100 pts): Thesis & Argument 30%, Textual Evidence 30%, Comparative Structure 20%, MLA Mechanics 20%.' }
      ],
      rubric: 'Thesis & Argument (30%) · Textual Evidence (30%) · Structure & Cohesion (20%) · Citations & Style (20%)',
      submission: null,
      grade: null
    },
    {
      id: 'asgn-math-calc-3',
      title: 'Calculus — Integration Problems Set 3',
      subject: 'Advanced Mathematics',
      department: 'khmer',
      departmentId: 'dept-khm',
      departmentLabel: 'Khmer Studies Department',
      classId: 'cls-khm-10a',
      className: 'Grade 10A',
      icon3d: 'calculator.png',
      teacher: 'Dr. Sarah Jenkins',
      weight: '15%',
      dueDateISO: '2026-12-14T08:00:00',
      dueLabel: 'Dec 14, 8:00 AM',
      dueShort: 'Dec 14',
      timingHint: 'Due tomorrow',
      isOverdue: false,
      allowLate: true,
      allowResubmit: false,
      maxFiles: 1,
      status: 'todo',
      description: 'Complete all ten definite and indefinite integration exercises showing complete intermediate algebraic steps.',
      requirements: [
        'Show full substitution and integration-by-parts steps for problems 1–10',
        'Box final simplified answers clearly',
        'Submit a single scanned PDF or typed worksheet'
      ],
      resources: [
        { id: 'res-math-1', name: 'Integration_Problem_Set_3.pdf', format: 'PDF', size: '610 KB', previewText: 'Exercises 1–10 covering u-substitution, integration by parts, definite bounds, and area between curves.' }
      ],
      rubric: 'Method & Setup (50%) · Algebraic Accuracy (35%) · Clear Presentation (15%)',
      submission: null,
      grade: null
    },
    {
      id: 'asgn-hist-fr-rev',
      title: 'History Essay — French Revolution Outline',
      subject: 'World History',
      department: 'khmer',
      departmentId: 'dept-khm',
      departmentLabel: 'Khmer Studies Department',
      classId: 'cls-khm-10a',
      className: 'Grade 10A',
      icon3d: 'pencil.png',
      teacher: 'Mr. Sokha Chann',
      weight: '15%',
      dueDateISO: '2026-12-11T23:59:00',
      dueLabel: 'Dec 11, 11:59 PM',
      dueShort: 'Dec 11',
      timingHint: 'Overdue · Late penalty -5%/day',
      isOverdue: true,
      allowLate: true,
      allowResubmit: false,
      maxFiles: 1,
      status: 'overdue',
      description: 'Submit an 800-word structured thesis outline analyzing the economic and social catalysts of the 1789 Estates-General.',
      requirements: [
        'Structured outline with thesis statement and three supporting sections',
        'Include at least two primary source excerpts',
        'Late submissions remain open with faculty penalty (-5% per day)'
      ],
      resources: [
        { id: 'res-hist-1', name: 'Primary_Sources_1789.pdf', format: 'PDF', size: '1.1 MB', previewText: 'Translated excerpts from the Cahiers de doleances and the Declaration of the Rights of Man.' }
      ],
      rubric: 'Historical Accuracy (40%) · Source Usage (30%) · Argument Structure (30%)',
      submission: null,
      grade: null
    },
    {
      id: 'asgn-phys-optics',
      title: 'Physics Lab Report — Wave Optics',
      subject: 'Physics',
      department: 'khmer',
      departmentId: 'dept-khm',
      departmentLabel: 'Khmer Studies Department',
      classId: 'cls-khm-10a',
      className: 'Grade 10A',
      icon3d: 'physics.png',
      teacher: 'Ms. Rathana Chea',
      weight: '20%',
      dueDateISO: '2026-12-16T23:59:00',
      dueLabel: 'Dec 16, 11:59 PM',
      dueShort: 'Dec 16',
      timingHint: '3 days remaining',
      isOverdue: false,
      allowLate: true,
      allowResubmit: true,
      maxFiles: 2,
      status: 'todo',
      description: 'Document double-slit diffraction measurements, calculate fringe wavelength uncertainty, and include plotted interference intensity curves.',
      requirements: [
        'Use the standard NGIS laboratory spreadsheet template for raw measurements',
        'Include error propagation and percentage uncertainty calculations',
        'Export final report as PDF (optional XLSX data sheet allowed)'
      ],
      resources: [
        { id: 'res-phys-1', name: 'Wave_Optics_Lab_Template.xlsx', format: 'XLSX', size: '94 KB', previewText: 'Measurement table template for slit spacing d, screen distance L, fringe order m, and calculated wavelength.' },
        { id: 'res-phys-2', name: 'Lab_Report_Rubric.pdf', format: 'PDF', size: '215 KB', previewText: 'Experimental Setup 20% · Data & Graphs 35% · Uncertainty Analysis 30% · Conclusion 15%.' }
      ],
      rubric: 'Experimental Setup (20%) · Data & Graphs (35%) · Error Analysis (30%) · Conclusion (15%)',
      submission: null,
      grade: null
    },
    {
      id: 'asgn-chn-calligraphy',
      title: 'Chinese Essay — Modern Cultural Heritage',
      subject: 'Chinese Language',
      department: 'chinese',
      departmentId: 'dept-chn',
      departmentLabel: 'Chinese Language Department',
      classId: 'cls-chn-10a',
      className: 'Grade 10A',
      icon3d: 'books.png',
      teacher: 'Ms. Mei Lin Zhou',
      weight: '20%',
      dueDateISO: '2026-12-22T23:59:00',
      dueLabel: 'Dec 22, 11:59 PM',
      dueShort: 'Dec 22',
      timingHint: '9 days remaining',
      isOverdue: false,
      allowLate: false,
      allowResubmit: true,
      maxFiles: 2,
      status: 'todo',
      description: 'Compose a 500-character structured essay exploring how traditional festivals connect communities across generations.',
      requirements: [
        'Write clearly in Simplified Chinese with standard punctuation',
        'Include at least five unit vocabulary expressions highlighted or underlined',
        'Upload final essay as PDF or DOCX'
      ],
      resources: [
        { id: 'res-chn-1', name: 'Unit_4_Essay_Vocabulary.pdf', format: 'PDF', size: '310 KB', previewText: 'Key idioms, transition connectors, and sample paragraph outlines for Unit 4 Cultural Heritage.' }
      ],
      rubric: 'Character Accuracy (35%) · Vocabulary Usage (30%) · Organization (35%)',
      submission: null,
      grade: null
    },

    /* ── SUBMITTED (2 records awaiting teacher grading — NO fake 0/100) ── */
    {
      id: 'asgn-bio-cell',
      title: 'Biology Lab — Cell Membrane Diffusion',
      subject: 'Biology',
      department: 'khmer',
      departmentId: 'dept-khm',
      departmentLabel: 'Khmer Studies Department',
      classId: 'cls-khm-10a',
      className: 'Grade 10A',
      icon3d: 'microscope.png',
      teacher: 'Ms. Bopha Vann',
      weight: '15%',
      dueDateISO: '2026-12-10T23:59:00',
      dueLabel: 'Dec 10, 11:59 PM',
      dueShort: 'Dec 10',
      timingHint: 'Submitted on time',
      isOverdue: false,
      allowLate: false,
      allowResubmit: true,
      maxFiles: 2,
      status: 'submitted',
      description: 'Analyze dialysis-tubing osmosis data across sucrose gradients and explain selective membrane permeability.',
      requirements: [
        'Plot percent mass change against sucrose molarity',
        'Identify isotonic point with error bars',
        'Attach completed lab report PDF'
      ],
      resources: [
        { id: 'res-bio-1', name: 'Osmosis_Data_Guide.pdf', format: 'PDF', size: '380 KB', previewText: 'Dialysis membrane preparation protocol, sucrose solution molarity table, and graphing checklist.' }
      ],
      rubric: 'Data Analysis (40%) · Scientific Explanation (40%) · Lab Formatting (20%)',
      submission: {
        submittedAtISO: '2026-12-10T16:12:00',
        submittedLabel: 'Dec 10, 4:12 PM',
        submittedDate: 'Dec 10, 2026',
        submittedTime: '4:12 PM',
        timing: 'On time',
        comments: 'Included all three osmosis trials and plotted trendlines in Figure 2.',
        files: [
          {
            id: 'sub-bio-f1',
            name: 'Cell_Membrane_Diffusion_Lab.pdf',
            format: 'PDF',
            size: '1.4 MB',
            previewText: 'Student Submission — Biology Lab: Cell Membrane Diffusion\nAuthor: Seila Chan (Grade 10A)\nKey Finding: Isotonic sucrose point measured at 0.34 M with R² = 0.986.'
          }
        ]
      },
      grade: null
    },
    {
      id: 'asgn-eng-reading',
      title: 'English Reading — Rhetoric Analysis Log',
      subject: 'English Literature',
      department: 'english',
      departmentId: 'dept-eng',
      departmentLabel: 'English Department',
      classId: 'cls-10a',
      className: 'Grade 10A',
      icon3d: 'notepad.png',
      teacher: 'Dr. Vance Miller',
      weight: '10%',
      dueDateISO: '2026-12-12T23:59:00',
      dueLabel: 'Dec 12, 11:59 PM',
      dueShort: 'Dec 12',
      timingHint: 'Submitted on time',
      isOverdue: false,
      allowLate: false,
      allowResubmit: false,
      maxFiles: 1,
      status: 'submitted',
      description: 'Annotate persuasive rhetorical appeals (ethos, pathos, logos) across three selected historical speeches.',
      requirements: [
        'Identify at least six annotated textual quotations',
        'Provide concise reflection on audience impact',
        'Upload reading log as PDF'
      ],
      resources: [
        { id: 'res-rhet-1', name: 'Rhetorical_Appeals_Packet.pdf', format: 'PDF', size: '310 KB', previewText: 'Annotated speech excerpts and ethos/pathos/logos evaluation prompts.' }
      ],
      rubric: 'Textual Evidence (40%) · Analytical Depth (40%) · Clarity (20%)',
      submission: {
        submittedAtISO: '2026-12-11T15:40:00',
        submittedLabel: 'Dec 11, 3:40 PM',
        submittedDate: 'Dec 11, 2026',
        submittedTime: '3:40 PM',
        timing: 'On time',
        comments: '',
        files: [
          {
            id: 'sub-eng-f1',
            name: 'Rhetoric_Analysis_Log.pdf',
            format: 'PDF',
            size: '840 KB',
            previewText: 'Student Submission — English Reading: Rhetoric Analysis Log\nSpeeches analyzed: 3\nSummary: Compared structural repetition and ethical framing across civic speeches.'
          }
        ]
      },
      grade: null
    },

    /* ── GRADED (4 published graded records with real teacher feedback) ── */
    {
      id: 'asgn-math-diff',
      title: 'Differentiation Worksheet',
      subject: 'Mathematics',
      department: 'khmer',
      departmentId: 'dept-khm',
      departmentLabel: 'Khmer Studies Department',
      classId: 'cls-khm-10a',
      className: 'Grade 10A',
      icon3d: 'calculator.png',
      teacher: 'Mr. Chea Sophea',
      weight: '10%',
      dueDateISO: '2026-11-20T23:59:00',
      dueLabel: 'Nov 20, 11:59 PM',
      dueShort: 'Nov 20',
      timingHint: 'Graded',
      isOverdue: false,
      allowLate: false,
      allowResubmit: false,
      maxFiles: 1,
      status: 'graded',
      description: 'Apply power, product, quotient, and chain rules to compute first and second derivatives for 12 polynomial and composite functions.',
      requirements: [
        'Show full derivative steps for every question',
        'Simplify final expressions completely'
      ],
      resources: [
        { id: 'res-diff-1', name: 'Differentiation_Practice_Sheet.pdf', format: 'PDF', size: '340 KB', previewText: '12 differentiation exercises covering chain rule, product rule, and tangent line slopes.' }
      ],
      rubric: 'Correct Rules Applied (50%) · Simplification (35%) · Working Shown (15%)',
      submission: {
        submittedAtISO: '2026-11-19T18:24:00',
        submittedLabel: 'Nov 19, 6:24 PM',
        submittedDate: 'Nov 19, 2026',
        submittedTime: '6:24 PM',
        timing: 'On time',
        comments: 'Double-checked question 11 implicit differentiation steps.',
        files: [
          {
            id: 'sub-diff-f1',
            name: 'Differentiation_Worksheet_Seila.pdf',
            format: 'PDF',
            size: '960 KB',
            previewText: 'Student Submission — Differentiation Worksheet\nQuestions 1–12 solved with intermediate steps and simplified factored results.'
          }
        ]
      },
      grade: {
        published: true,
        score: 95,
        maxScore: 100,
        letter: 'A',
        gradedDate: 'Nov 22, 2026',
        teacher: 'Mr. Chea Sophea',
        feedback: 'Excellent mastery of the chain rule and implicit differentiation. Solutions were clearly organized with accurate mathematical notation. Minor arithmetic slip on Q9b.'
      }
    },
    {
      id: 'asgn-phys-newton',
      title: "Newton's Laws Experiment",
      subject: 'Physics',
      department: 'khmer',
      departmentId: 'dept-khm',
      departmentLabel: 'Khmer Studies Department',
      classId: 'cls-khm-10a',
      className: 'Grade 10A',
      icon3d: 'microscope.png',
      teacher: 'Ms. Rathana Chea',
      weight: '15%',
      dueDateISO: '2026-11-15T23:59:00',
      dueLabel: 'Nov 15, 11:59 PM',
      dueShort: 'Nov 15',
      timingHint: 'Graded',
      isOverdue: false,
      allowLate: false,
      allowResubmit: false,
      maxFiles: 2,
      status: 'graded',
      description: 'Verify F = ma using a low-friction dynamics cart, hanging masses, and motion-sensor acceleration traces.',
      requirements: [
        'Plot net force vs acceleration with linear regression slope',
        'Discuss systematic friction error sources'
      ],
      resources: [
        { id: 'res-newt-1', name: 'Dynamics_Cart_Lab_Manual.pdf', format: 'PDF', size: '490 KB', previewText: 'Setup guide for pulley track, photogate timing intervals, and uncertainty propagation.' }
      ],
      rubric: 'Experimental Data (40%) · Graph Analysis (35%) · Error Discussion (25%)',
      submission: {
        submittedAtISO: '2026-11-15T20:05:00',
        submittedLabel: 'Nov 15, 8:05 PM',
        submittedDate: 'Nov 15, 2026',
        submittedTime: '8:05 PM',
        timing: 'On time',
        comments: 'Attached raw sensor CSV export alongside the PDF lab report.',
        files: [
          {
            id: 'sub-newt-f1',
            name: 'Newtons_Laws_Lab_Report.pdf',
            format: 'PDF',
            size: '1.8 MB',
            previewText: 'Student Submission — Newtons Laws Experiment\nMeasured cart mass from slope: 0.512 kg (reference mass: 0.500 kg, 2.4% error).'
          }
        ]
      },
      grade: {
        published: true,
        score: 88,
        maxScore: 100,
        letter: 'B+',
        gradedDate: 'Nov 18, 2026',
        teacher: 'Ms. Rathana Chea',
        feedback: 'Well-structured methodology and clean linear fit. Include error bars on the force-acceleration scatter plot next time to support your friction discussion.'
      }
    },
    {
      id: 'asgn-eng-hamlet',
      title: 'Hamlet Literary Analysis',
      subject: 'English Literature',
      department: 'english',
      departmentId: 'dept-eng',
      departmentLabel: 'English Department',
      classId: 'cls-10a',
      className: 'Grade 10A',
      icon3d: 'open-book.png',
      teacher: 'Dr. Vance Miller',
      weight: '20%',
      dueDateISO: '2026-11-10T23:59:00',
      dueLabel: 'Nov 10, 11:59 PM',
      dueShort: 'Nov 10',
      timingHint: 'Graded',
      isOverdue: false,
      allowLate: false,
      allowResubmit: false,
      maxFiles: 1,
      status: 'graded',
      description: "Examine Shakespeare's use of soliloquy in Acts I–III to trace Hamlet's internal conflict between reflection and action.",
      requirements: [
        'Minimum 1,200 words with Act/Scene/Line citations',
        'Focus on at least two pivotal soliloquies'
      ],
      resources: [
        { id: 'res-ham-1', name: 'Hamlet_Essay_Prompt.pdf', format: 'PDF', size: '240 KB', previewText: 'Close reading prompts for Act I Scene ii, Act II Scene ii, and Act III Scene i.' }
      ],
      rubric: 'Thesis (30%) · Close Reading (40%) · Structure & Mechanics (30%)',
      submission: {
        submittedAtISO: '2026-11-10T14:30:00',
        submittedLabel: 'Nov 10, 2:30 PM',
        submittedDate: 'Nov 10, 2026',
        submittedTime: '2:30 PM',
        timing: 'On time',
        comments: '',
        files: [
          {
            id: 'sub-ham-f1',
            name: 'Hamlet_Literary_Analysis.pdf',
            format: 'PDF',
            size: '1.1 MB',
            previewText: 'Student Submission — Hamlet Literary Analysis\nFocus: Soliloquies as psychological turning points across Acts I–III.'
          }
        ]
      },
      grade: {
        published: true,
        score: 82,
        maxScore: 100,
        letter: 'B',
        gradedDate: 'Nov 14, 2026',
        teacher: 'Dr. Vance Miller',
        feedback: 'Insightful thesis and strong quotation selection. Strengthen transitions between Act II and Act III paragraphs and tighten paraphrasing in the conclusion.'
      }
    },
    {
      id: 'asgn-chn-dialogue',
      title: 'Chinese Listening & Dialogue Transcript',
      subject: 'Chinese Language',
      department: 'chinese',
      departmentId: 'dept-chn',
      departmentLabel: 'Chinese Language Department',
      classId: 'cls-chn-10a',
      className: 'Grade 10A',
      icon3d: 'documents.png',
      teacher: 'Ms. Mei Lin Zhou',
      weight: '15%',
      dueDateISO: '2026-11-06T23:59:00',
      dueLabel: 'Nov 6, 11:59 PM',
      dueShort: 'Nov 6',
      timingHint: 'Graded',
      isOverdue: false,
      allowLate: false,
      allowResubmit: false,
      maxFiles: 1,
      status: 'graded',
      description: 'Transcribe the Unit 3 campus dialogue audio with accurate tone marks, Pinyin, and English comprehension notes.',
      requirements: [
        'Complete Pinyin tone notation for every line',
        'Highlight all six target grammar structures',
        'Upload completed PDF worksheet'
      ],
      resources: [
        { id: 'res-chn-dlg-1', name: 'Unit_3_Dialogue_Worksheet.pdf', format: 'PDF', size: '275 KB', previewText: 'Listening comprehension prompts and grammar checklist for Unit 3 Campus Life.' }
      ],
      rubric: 'Tone Accuracy (40%) · Grammar Notes (35%) · Completeness (25%)',
      submission: {
        submittedAtISO: '2026-11-05T19:15:00',
        submittedLabel: 'Nov 5, 7:15 PM',
        submittedDate: 'Nov 5, 2026',
        submittedTime: '7:15 PM',
        timing: 'On time',
        comments: 'Verified tone sandhi markings on lines 8 and 14.',
        files: [
          {
            id: 'sub-chn-f1',
            name: 'Unit3_Dialogue_Transcript_Seila.pdf',
            format: 'PDF',
            size: '720 KB',
            previewText: 'Student Submission — Chinese Listening & Dialogue Transcript\nAll 18 lines transcribed with Pinyin tone marks and English comprehension notes.'
          }
        ]
      },
      grade: {
        published: true,
        score: 98,
        maxScore: 100,
        letter: 'A+',
        gradedDate: 'Nov 8, 2026',
        teacher: 'Ms. Mei Lin Zhou',
        feedback: 'Outstanding accuracy on tone marks and natural phrasing. Comprehension notes clearly explained every target grammar pattern.'
      }
    }
  ];

  function clone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function loadAll() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (Array.isArray(parsed) && parsed.length) return parsed;
      }
    } catch (_) {}
    var seeded = clone(DEFAULT_ASSIGNMENTS);
    persistAll(seeded);
    return seeded;
  }

  function persistAll(list) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    } catch (_) {}
  }

  function normalizeDeptKey(raw) {
    var k = String(raw || '').toLowerCase().trim();
    if (!k || k === 'all' || k === 'all-departments') return 'all';
    if (k === 'dept-khm' || k.indexOf('khmer') !== -1) return 'khmer';
    if (k === 'dept-eng' || k.indexOf('english') !== -1) return 'english';
    if (k === 'dept-chn' || k.indexOf('chinese') !== -1) return 'chinese';
    if (k === 'dept-mat' || k.indexOf('math') !== -1) return 'math';
    if (k === 'dept-sci' || k.indexOf('sci') !== -1) return 'science';
    if (k === 'dept-hum' || k.indexOf('hist') !== -1 || k.indexOf('social') !== -1) return 'history';
    if (k === 'dept-cs' || k.indexOf('comp') !== -1 || k === 'ict') return 'cs';
    return k;
  }

  function resolveStatus(item) {
    if (!item) return { key: 'todo', tab: 'todo', label: 'To Do', badge: 'status-pending' };
    if (item.grade && item.grade.published) {
      return { key: 'graded', tab: 'graded', label: 'Graded', badge: 'status-success' };
    }
    if (item.submission && item.submission.files && item.submission.files.length) {
      return { key: 'submitted', tab: 'submitted', label: 'Submitted', badge: 'status-success' };
    }
    if (item.isOverdue || item.status === 'overdue') {
      return { key: 'overdue', tab: 'todo', label: 'Overdue', badge: 'status-error' };
    }
    return { key: 'todo', tab: 'todo', label: 'To Do', badge: 'status-pending' };
  }

  function formatNowParts(dateObj) {
    var d = dateObj || new Date();
    var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    var h = d.getHours();
    var m = String(d.getMinutes()).padStart(2, '0');
    var ampm = h >= 12 ? 'PM' : 'AM';
    var h12 = h % 12 || 12;
    var dateStr = months[d.getMonth()] + ' ' + d.getDate() + ', ' + d.getFullYear();
    var timeStr = h12 + ':' + m + ' ' + ampm;
    return {
      label: months[d.getMonth()] + ' ' + d.getDate() + ', ' + timeStr,
      date: dateStr,
      time: timeStr
    };
  }

  function formatBytes(bytes) {
    var n = Number(bytes) || 0;
    if (n < 1024) return n + ' B';
    if (n < 1024 * 1024) return Math.round(n / 1024) + ' KB';
    return (n / (1024 * 1024)).toFixed(1) + ' MB';
  }

  function matchesScope(item, scope) {
    if (!scope) return true;
    var dept = normalizeDeptKey(scope.dept);
    var classId = String(scope.classId || '').trim();
    if (dept && dept !== 'all') {
      var itemDept = normalizeDeptKey(item.department || item.departmentId);
      if (itemDept !== dept) return false;
    }
    if (classId && classId.toLowerCase() !== 'all') {
      if (item.classId && String(item.classId) !== classId) return false;
    }
    return true;
  }

  function getScoped(scope) {
    var list = loadAll();
    if (!scope) return list;
    return list.filter(function (it) { return matchesScope(it, scope); });
  }

  function getById(id) {
    var list = loadAll();
    for (var i = 0; i < list.length; i++) {
      if (String(list[i].id) === String(id)) return list[i];
    }
    return null;
  }

  function getCounts(scope) {
    var list = getScoped(scope);
    var c = { all: list.length, todo: 0, submitted: 0, graded: 0 };
    list.forEach(function (it) {
      var st = resolveStatus(it);
      if (c[st.tab] !== undefined) c[st.tab]++;
    });
    return c;
  }

  function getDepartmentLabel(rawDept) {
    var key = normalizeDeptKey(rawDept);
    if (key === 'all') return 'All Enrolled Departments';
    return (DEPT_META[key] && DEPT_META[key].label) || rawDept;
  }

  function saveSubmission(assignmentId, files, comments) {
    var list = loadAll();
    var target = null;
    for (var i = 0; i < list.length; i++) {
      if (String(list[i].id) === String(assignmentId)) {
        target = list[i];
        break;
      }
    }
    if (!target) throw new Error('Assignment not found');
    if (!Array.isArray(files) || !files.length) throw new Error('At least one file is required');

    var now = new Date();
    var parts = formatNowParts(now);
    var timing = 'On time';
    if (target.dueDateISO) {
      var dueMs = Date.parse(target.dueDateISO);
      if (!isNaN(dueMs) && now.getTime() > dueMs) timing = 'Submitted late';
    }

    target.status = 'submitted';
    target.isOverdue = false;
    target.timingHint = timing === 'On time' ? 'Submitted on time' : 'Submitted late';
    target.submission = {
      submittedAtISO: now.toISOString(),
      submittedLabel: parts.label,
      submittedDate: parts.date,
      submittedTime: parts.time,
      timing: timing,
      comments: String(comments || '').trim(),
      files: files.map(function (f, idx) {
        var name = String(f.name || ('Submission_' + (idx + 1) + '.pdf'));
        var ext = (name.split('.').pop() || 'PDF').toUpperCase();
        return {
          id: f.id || ('sub-' + Date.now() + '-' + idx),
          name: name,
          format: f.format || ext,
          size: typeof f.size === 'number' ? formatBytes(f.size) : String(f.size || '1.0 MB'),
          previewText: f.previewText || (
            'Student Submission Preview\n' +
            'Assignment: ' + target.title + '\n' +
            'File: ' + name + '\n' +
            'Submitted: ' + parts.label + ' (' + timing + ')\n' +
            (comments ? ('Student Note: ' + String(comments).trim()) : 'Uploaded successfully for teacher review.')
          )
        };
      })
    };
    persistAll(list);
    return clone(target);
  }

  function publishGrade(assignmentId, gradeData) {
    var list = loadAll();
    var target = null;
    for (var i = 0; i < list.length; i++) {
      if (String(list[i].id) === String(assignmentId)) {
        target = list[i];
        break;
      }
    }
    if (!target) return null;
    var nowParts = formatNowParts(new Date());
    target.status = 'graded';
    target.grade = Object.assign({
      published: true,
      score: 92,
      maxScore: 100,
      letter: 'A-',
      gradedDate: nowParts.date,
      teacher: target.teacher || 'Course Instructor',
      feedback: 'Clear, well-structured work meeting rubric expectations.'
    }, gradeData || {});
    persistAll(list);
    return clone(target);
  }

  function resetDemo() {
    var fresh = clone(DEFAULT_ASSIGNMENTS);
    persistAll(fresh);
    return fresh;
  }

  window.NGIS_STUDENT_ASSIGNMENTS = {
    version: '3.0',
    getAll: loadAll,
    getScoped: getScoped,
    getById: getById,
    getCounts: getCounts,
    normalizeDeptKey: normalizeDeptKey,
    getDepartmentLabel: getDepartmentLabel,
    resolveStatus: resolveStatus,
    saveSubmission: saveSubmission,
    publishGrade: publishGrade,
    resetDemo: resetDemo,
    formatBytes: formatBytes
  };
})(window);
