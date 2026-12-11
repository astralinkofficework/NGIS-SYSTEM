/**
 * NGIS Teacher Portal — Standalone Frontend Demo Data for Student Roster & Student Profile
 * Design preview mode: renders full realistic academic data without backend requests.
 * Flip `useBackend` to `true` when reconnecting live `/api/students` endpoints.
 */
(function (window) {
  "use strict";

  var CLASSES = {
    "cls-10a": {
      classId: "cls-10a",
      departmentId: "dept-eng",
      department: "English Department",
      className: "Grade 10A",
      grade: "Grade 10",
      academicYearId: "ay-2026-27",
      label: "English Department — Grade 10A"
    },
    "cls-khm-10a": {
      classId: "cls-khm-10a",
      departmentId: "dept-khm",
      department: "Khmer Studies Department",
      className: "Grade 10A",
      grade: "Grade 10",
      academicYearId: "ay-2026-27",
      label: "Khmer Studies Department — Grade 10A"
    },
    "cls-chn-10a": {
      classId: "cls-chn-10a",
      departmentId: "dept-chn",
      department: "Chinese Language Department",
      className: "Grade 10A",
      grade: "Grade 10",
      academicYearId: "ay-2026-27",
      label: "Chinese Language Department — Grade 10A"
    },
    "cls-11b": {
      classId: "cls-11b",
      departmentId: "dept-eng",
      department: "English Department",
      className: "Grade 11B",
      grade: "Grade 11",
      academicYearId: "ay-2026-27",
      label: "English Department — Grade 11B"
    },
    "cls-khm-11b": {
      classId: "cls-khm-11b",
      departmentId: "dept-khm",
      department: "Khmer Studies Department",
      className: "Grade 11B",
      grade: "Grade 11",
      academicYearId: "ay-2026-27",
      label: "Khmer Studies Department — Grade 11B"
    },
    "cls-chn-11b": {
      classId: "cls-chn-11b",
      departmentId: "dept-chn",
      department: "Chinese Language Department",
      className: "Grade 11B",
      grade: "Grade 11",
      academicYearId: "ay-2026-27",
      label: "Chinese Language Department — Grade 11B"
    },
    "cls-11c": {
      classId: "cls-11c",
      departmentId: "dept-eng",
      department: "English Department",
      className: "Grade 11C",
      grade: "Grade 11",
      academicYearId: "ay-2026-27",
      label: "English Department — Grade 11C"
    }
  };

  function makeStudent(spec) {
    var main = CLASSES[spec.main];
    var others = (spec.others || []).map(function (cid) { return CLASSES[cid]; }).filter(Boolean);
    var all = [main].concat(others);
    var depts = Array.from(new Set(all.map(function (c) { return c.department; })));
    return {
      id: spec.id,
      name: spec.name,
      gender: spec.gender,
      email: spec.email,
      gpa: spec.gpa,
      status: spec.status || "active",
      campus: "Sensok",
      advisor: "Dr. Sarah Jenkins",
      tag: spec.tag || "General Scholar",
      avatar: spec.avatar || "",
      avatarTone: spec.avatarTone || "dark",
      tasksDone: spec.tasksDone,
      department: depts.join(", "),
      parentName: spec.parentName,
      parentRelationship: spec.parentRelationship || "Parent",
      parentEmail: spec.parentEmail,
      parentPhone: spec.parentPhone,
      mainClass: main,
      mainClassLabel: main.label,
      additionalClasses: others,
      classAssignments: all,
      mainClassAcademicYearId: "ay-2026-27",
      mainClassVersion: 1,
      canChangeMainClass: false
    };
  }

  var RAW = [
    {
      id: "SID-demo-01", name: "Bopha Devi", gender: "F", email: "b.devi@demo.edu.kh",
      gpa: 3.95, status: "active", tag: "Honor Roll", avatarTone: "green", tasksDone: 46,
      main: "cls-khm-11b", others: ["cls-11b"],
      parentName: "Devi Rath", parentRelationship: "Father", parentEmail: "devi.rath@example.com", parentPhone: "+855 12 418 209"
    },
    {
      id: "SID-demo-02", name: "Bormey Sen", gender: "F", email: "b.sen@demo.edu.kh",
      gpa: 3.89, status: "active", tag: "Peer Tutor", avatarTone: "soft", tasksDone: 44,
      main: "cls-khm-10a", others: ["cls-10a", "cls-chn-10a"],
      parentName: "Sen Rithy", parentRelationship: "Father", parentEmail: "sen.rithy@example.com", parentPhone: "+855 12 604 881"
    },
    {
      id: "SID-demo-03", name: "Chantrea Seng", gender: "F", email: "c.seng@demo.edu.kh",
      gpa: 3.91, status: "active", tag: "Class Representative", avatarTone: "green", tasksDone: 47,
      main: "cls-khm-11b", others: ["cls-11c"],
      parentName: "Seng Visal", parentRelationship: "Father", parentEmail: "seng.visal@example.com", parentPhone: "+855 17 512 390"
    },
    {
      id: "SID-demo-04", name: "Chenda Sam", gender: "F", email: "c.sam@demo.edu.kh",
      gpa: 3.65, status: "active", tag: "General Scholar", avatarTone: "soft", tasksDone: 39,
      main: "cls-11b", others: ["cls-khm-11b"],
      parentName: "Sam Bopha", parentRelationship: "Mother", parentEmail: "sam.bopha@example.com", parentPhone: "+855 12 902 144"
    },
    {
      id: "SID-demo-05", name: "Dara Panha", gender: "M", email: "d.panha@demo.edu.kh",
      gpa: 3.35, status: "on-leave", tag: "Medical Leave", avatarTone: "dark", tasksDone: 28,
      main: "cls-10a", others: ["cls-khm-10a"],
      parentName: "Panha Sovann", parentRelationship: "Father", parentEmail: "panha.sovann@example.com", parentPhone: "+855 11 734 512"
    },
    {
      id: "SID-demo-06", name: "Emily Jenkins", gender: "F", email: "e.jenkins@demo.edu.kh",
      gpa: 3.98, status: "active", tag: "Athletics Council", avatarTone: "soft", tasksDone: 49,
      main: "cls-10a", others: ["cls-chn-10a"],
      parentName: "Dr. Sarah Jenkins", parentRelationship: "Mother", parentEmail: "s.jenkins.family@example.com", parentPhone: "+855 12 888 999"
    },
    {
      id: "SID-demo-07", name: "Heng Piseth", gender: "M", email: "h.piseth@demo.edu.kh",
      gpa: 3.45, status: "active", tag: "Math Club Head", avatarTone: "green", tasksDone: 41,
      main: "cls-10a", others: [],
      parentName: "Piseth Chea", parentRelationship: "Father", parentEmail: "piseth.chea@example.com", parentPhone: "+855 16 320 774"
    },
    {
      id: "SID-demo-08", name: "Kevin Jenkins", gender: "M", email: "k.jenkins@demo.edu.kh",
      gpa: 3.78, status: "active", tag: "Science Olympiad", avatarTone: "soft", tasksDone: 43,
      main: "cls-10a", others: ["cls-khm-10a"],
      parentName: "Dr. Sarah Jenkins", parentRelationship: "Mother", parentEmail: "s.jenkins.family@example.com", parentPhone: "+855 12 888 999"
    },
    {
      id: "SID-demo-09", name: "Kimheak Chheng", gender: "M", email: "k.chheng@demo.edu.kh",
      gpa: 3.88, status: "active", tag: "Honor Roll", avatarTone: "green", tasksDone: 45,
      main: "cls-11c", others: ["cls-khm-11b"],
      parentName: "Chheng Kim", parentRelationship: "Father", parentEmail: "chheng.kim@example.com", parentPhone: "+855 12 441 620"
    },
    {
      id: "SID-demo-10", name: "Kimleng Seng", gender: "M", email: "k.seng@demo.edu.kh",
      gpa: 3.62, status: "active", tag: "General Scholar", avatarTone: "soft", tasksDone: 37,
      main: "cls-10a", others: [],
      parentName: "Seng Dara", parentRelationship: "Father", parentEmail: "seng.dara@example.com", parentPhone: "+855 17 811 205"
    },
    {
      id: "SID-demo-11", name: "Kosal Rith Mony", gender: "M", email: "k.mony@demo.edu.kh",
      gpa: 3.72, status: "active", tag: "Debate Captain", avatarTone: "green", tasksDone: 42,
      main: "cls-10a", others: ["cls-chn-10a"],
      parentName: "Chan Dara Vuth", parentRelationship: "Guardian", parentEmail: "c.vuth@example.com", parentPhone: "+855 12 529 310"
    },
    {
      id: "SID-demo-12", name: "Linda Chea", gender: "F", email: "l.chea@demo.edu.kh",
      gpa: 3.84, status: "active", tag: "Peer Tutor", avatarTone: "soft", tasksDone: 44,
      main: "cls-khm-10a", others: ["cls-10a"],
      parentName: "Chea Vatanak", parentRelationship: "Father", parentEmail: "chea.vatanak@example.com", parentPhone: "+855 12 318 905"
    },
    {
      id: "SID-demo-13", name: "Maly Ros", gender: "F", email: "m.ros@demo.edu.kh",
      gpa: 3.79, status: "active", tag: "Honor Roll", avatarTone: "green", tasksDone: 41,
      main: "cls-11c", others: ["cls-chn-11b"],
      parentName: "Ros Saroeun", parentRelationship: "Mother", parentEmail: "ros.saroeun@example.com", parentPhone: "+855 11 904 612"
    },
    {
      id: "SID-demo-14", name: "Nathalie Pich", gender: "F", email: "n.pich@demo.edu.kh",
      gpa: 3.91, status: "active", tag: "Science Olympiad", avatarTone: "soft", tasksDone: 46,
      main: "cls-10a", others: ["cls-khm-10a"],
      parentName: "Pich Moly", parentRelationship: "Mother", parentEmail: "pich.moly@example.com", parentPhone: "+855 12 775 430"
    },
    {
      id: "SID-demo-15", name: "Nrinphouneta Hok", gender: "M", email: "n.hok@demo.edu.kh",
      gpa: 3.87, status: "active", tag: "Class Representative", avatar: "../../assets/uploads/avatars/avatar_2026-STD-0142_1795452606.png", avatarTone: "green", tasksDone: 48,
      main: "cls-khm-10a", others: ["cls-10a", "cls-chn-10a"],
      parentName: "Chan Dara Vuth", parentRelationship: "Father", parentEmail: "parent@demo.edu.kh", parentPhone: "+855 12 345 678"
    },
    {
      id: "SID-demo-16", name: "Prak Piseth", gender: "M", email: "p.piseth@demo.edu.kh",
      gpa: 3.42, status: "on-leave", tag: "Family Leave", avatarTone: "dark", tasksDone: 29,
      main: "cls-11c", others: [],
      parentName: "Piseth Chea", parentRelationship: "Father", parentEmail: "piseth.chea@example.com", parentPhone: "+855 16 320 774"
    },
    {
      id: "SID-demo-17", name: "Rathana Sok", gender: "M", email: "r.sok@demo.edu.kh",
      gpa: 3.58, status: "active", tag: "General Scholar", avatarTone: "soft", tasksDone: 38,
      main: "cls-11b", others: [],
      parentName: "Sok Chanthou", parentRelationship: "Mother", parentEmail: "sok.chanthou@example.com", parentPhone: "+855 17 610 492"
    },
    {
      id: "SID-demo-18", name: "Rithy Kong", gender: "M", email: "r.kong@demo.edu.kh",
      gpa: 3.52, status: "active", tag: "Athletics Council", avatarTone: "green", tasksDone: 36,
      main: "cls-khm-10a", others: ["cls-10a"],
      parentName: "Kong Bunthoeun", parentRelationship: "Father", parentEmail: "kong.bunthoeun@example.com", parentPhone: "+855 12 204 819"
    },
    {
      id: "SID-demo-19", name: "Sarath Om", gender: "M", email: "s.om@demo.edu.kh",
      gpa: 3.70, status: "active", tag: "General Scholar", avatarTone: "soft", tasksDone: 40,
      main: "cls-10a", others: [],
      parentName: "Om Vanny", parentRelationship: "Mother", parentEmail: "om.vanny@example.com", parentPhone: "+855 11 452 708"
    },
    {
      id: "SID-demo-20", name: "Sophea Chan", gender: "F", email: "s.chan@demo.edu.kh",
      gpa: 3.55, status: "active", tag: "Science Olympiad", avatarTone: "green", tasksDone: 41,
      main: "cls-10a", others: ["cls-khm-10a"],
      parentName: "Sophea Sok", parentRelationship: "Mother", parentEmail: "s.chan.parent@demo.edu.kh", parentPhone: "+855 12 691 340"
    },
    {
      id: "SID-demo-21", name: "Sovannary Keo", gender: "F", email: "s.keo@demo.edu.kh",
      gpa: 3.88, status: "active", tag: "Honor Roll", avatarTone: "soft", tasksDone: 45,
      main: "cls-11b", others: ["cls-chn-11b"],
      parentName: "Keo Pheakdey", parentRelationship: "Father", parentEmail: "keo.pheakdey@example.com", parentPhone: "+855 12 830 511"
    },
    {
      id: "SID-demo-22", name: "Sreylin Vuth", gender: "F", email: "s.vuth@demo.edu.kh",
      gpa: 3.92, status: "active", tag: "Exchange Student", avatarTone: "green", tasksDone: 47,
      main: "cls-khm-10a", others: ["cls-10a", "cls-chn-10a"],
      parentName: "Vuth Samnang", parentRelationship: "Father", parentEmail: "vuth.samnang@example.com", parentPhone: "+855 17 440 218"
    },
    {
      id: "SID-demo-23", name: "Sreymom Vuth", gender: "F", email: "sreymom.vuth@demo.edu.kh",
      gpa: 3.82, status: "active", tag: "Peer Tutor", avatarTone: "soft", tasksDone: 43,
      main: "cls-khm-11b", others: ["cls-11b", "cls-chn-11b"],
      parentName: "Vuth Samnang", parentRelationship: "Father", parentEmail: "vuth.samnang@example.com", parentPhone: "+855 17 440 218"
    },
    {
      id: "SID-demo-24", name: "Thida Bun", gender: "F", email: "t.bun@demo.edu.kh",
      gpa: 3.86, status: "active", tag: "Honor Roll", avatarTone: "green", tasksDone: 45,
      main: "cls-chn-10a", others: ["cls-10a"],
      parentName: "Bun Phearith", parentRelationship: "Father", parentEmail: "bun.phearith@example.com", parentPhone: "+855 12 517 903"
    },
    {
      id: "SID-demo-25", name: "Vannak Meas", gender: "M", email: "v.meas@demo.edu.kh",
      gpa: 3.75, status: "active", tag: "General Scholar", avatarTone: "soft", tasksDone: 40,
      main: "cls-khm-10a", others: ["cls-10a"],
      parentName: "Meas Vannak Sr.", parentRelationship: "Father", parentEmail: "meas.sr@example.com", parentPhone: "+855 12 309 841"
    },
    {
      id: "SID-demo-26", name: "Vicheka Meas", gender: "F", email: "vicheka.meas@demo.edu.kh",
      gpa: 3.68, status: "active", tag: "Debate Team", avatarTone: "green", tasksDone: 39,
      main: "cls-chn-10a", others: ["cls-10a"],
      parentName: "Meas Sarin", parentRelationship: "Father", parentEmail: "meas.sarin@example.com", parentPhone: "+855 16 742 119"
    },
    {
      id: "SID-demo-27", name: "Virak Heng", gender: "M", email: "v.heng@demo.edu.kh",
      gpa: 3.65, status: "active", tag: "General Scholar", avatarTone: "soft", tasksDone: 38,
      main: "cls-khm-10a", others: ["cls-10a"],
      parentName: "Heng Piseth", parentRelationship: "Father", parentEmail: "v.heng@example.com", parentPhone: "+855 12 664 205"
    }
  ];

  var STUDENTS = RAW.map(makeStudent);

  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /**
   * Render Main Class + expandable Other Classes via the single shared
   * NGISStudentClasses component (with live backend polling disabled in demo mode).
   */
  function renderClassHtml(student, opts) {
    var options = Object.assign({ variant: "table", live: false }, opts || {});
    if (window.NGISStudentClasses && typeof window.NGISStudentClasses.html === "function") {
      return window.NGISStudentClasses.html(student, options);
    }
    var mainLabel = (student && student.mainClassLabel) || "Main class not assigned";
    return '<div class="ngis-student-classes"><div class="ngis-main-class-label"><span class="ngis-sc-grade">' + escapeHtml(mainLabel) + "</span></div></div>";
  }

  window.NGIS_TEACHER_ROSTER_DEMO = {
    useBackend: false,
    academicYear: "2026–2027",
    homeroom: "Rm 304B",
    students: STUDENTS,
    findById: function (id) {
      return STUDENTS.find(function (s) { return String(s.id) === String(id); }) || null;
    },
    renderClassHtml: renderClassHtml,
    escapeHtml: escapeHtml
  };
})(window);
