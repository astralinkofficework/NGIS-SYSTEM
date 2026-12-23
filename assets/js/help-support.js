/* Help & Support — role-aware quick links (shared utility page). */
(function () {
  "use strict";

  var LINKS = {
    principal: [
      { label: "Academic Workspace", href: "../principal/principal-academic-workspace.html" },
      { label: "Adjustment Requests", href: "../principal/principal-requests.html" },
      { label: "Timetable Builder", href: "../principal/principal-timetable-builder.html" },
      { label: "Student Service Requests", href: "../principal/principal-services.html" },
      { label: "Settings & Profile", href: "../principal/principal-profile.html" }
    ],
    teacher: [
      { label: "Student Roster", href: "../teacher/teacher-roster.html" },
      { label: "Assignments & Submissions", href: "../teacher/teacher-submissions.html" },
      { label: "Academic Reports", href: "../teacher/teacher-reports.html" },
      { label: "Learning Materials", href: "../teacher/teacher-lessons.html" },
      { label: "My Profile", href: "../teacher/teacher-profile.html" }
    ],
    student: [
      { label: "Student Notebook", href: "../student/student-notebook.html" },
      { label: "Assignments & Tasks", href: "../student/student-assignments.html" },
      { label: "Academic Reports & Records", href: "../student/student-grades.html" },
      { label: "Class Timetable", href: "../student/student-timetable.html" },
      { label: "Student Services Hub", href: "../student/student-services.html" }
    ],
    admin: [
      { label: "Admin Dashboard", href: "../admin/admin.html" },
      { label: "Account Directories", href: "../admin/admin-users-students.html" },
      { label: "Service Request Queue", href: "../admin/admin-services.html" },
      { label: "System Settings", href: "../admin/admin-settings.html" }
    ],
    superadmin: [
      { label: "System Overview", href: "../admin/admin.html?portal=superadmin" },
      { label: "Global Sidebar Manager", href: "../admin/admin-dashboard-content.html" },
      { label: "Security Center", href: "../admin/admin-security.html" }
    ],
    staff: [
      { label: "Campus Services Hub", href: "../admin/admin-services.html?portal=staff" },
      { label: "Lost & Found Registry", href: "../principal/principal-lost-found.html" },
      { label: "School Information", href: "../admin/admin-school-information.html" }
    ]
  };

  function currentRole() {
    var bodyRole = (document.body.getAttribute("data-role") || "").toLowerCase();
    if (LINKS[bodyRole]) return bodyRole;
    var q = new URLSearchParams(window.location.search).get("portal") || "";
    q = q.toLowerCase();
    if (q === "super_admin") q = "superadmin";
    if (LINKS[q]) return q;
    try {
      var stored = localStorage.getItem("ngis_active_portal") || "";
      if (LINKS[stored]) return stored;
    } catch (e) {}
    return "student";
  }

  function renderQuickLinks() {
    var host = document.getElementById("helpQuickLinks");
    if (!host) return;
    var role = currentRole();
    var items = LINKS[role] || LINKS.student;
    host.innerHTML = items.map(function (item) {
      return '<a href="' + item.href + '">' + item.label + '</a>';
    }).join("");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderQuickLinks);
  } else {
    renderQuickLinks();
  }
  /* layout.js sets data-role after boot; re-render once it is available. */
  window.addEventListener("load", renderQuickLinks);
})();
