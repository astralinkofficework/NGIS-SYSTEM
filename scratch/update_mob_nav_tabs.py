with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace MOB_NAV_TABS block
old_tabs_block = """  const MOB_NAV_TABS = {

    student: [

      { id: "home", label: "Home", icon: "ph ph-house", href: "pages/student/student.html" },

      { id: "department", label: "Depts", icon: "ph ph-buildings", href: "pages/shared/departments.html" },

      { id: "profile", label: "Account", icon: "ph ph-user", href: "pages/student/student-profile.html" },

    ],

    teacher: [

      { id: "home", label: "Home", icon: "ph ph-house", href: "pages/teacher/teacher.html" },

      { id: "classes", label: "Classes", icon: "ph ph-chalkboard-teacher", href: "pages/teacher/teacher-roster.html" },

      { id: "submissions", label: "Work", icon: "ph ph-file-text", href: "pages/teacher/teacher-submissions.html" },

      { id: "profile", label: "Account", icon: "ph ph-user", href: "pages/teacher/teacher-profile.html" },

    ],

    admin: [

      { id: "home", label: "Home", icon: "ph ph-house", href: "pages/admin/admin.html" },

      { id: "users", label: "Users", icon: "ph ph-users", href: "pages/admin/admin-users-students.html" },

      { id: "reports", label: "Reports", icon: "ph ph-chart-bar", href: "pages/admin/admin-reports.html" },

      { id: "settings", label: "Settings", icon: "ph ph-gear", href: "pages/admin/admin-settings.html" },

    ],"""

new_tabs_block = """  const MOB_NAV_TABS = {

    student: [

      { id: "home", label: "Home", icon: "ph ph-house", href: "pages/student/student.html" },

      { id: "grades", label: "Reports", icon: "ph ph-file-text", href: "pages/student/student-grades.html" },

      { id: "notebook", label: "Notebook", icon: "ph ph-book-open", href: "pages/student/student-notebook.html" },

      { id: "timetable", label: "Schedule", icon: "ph ph-calendar-blank", href: "pages/student/student-timetable.html" },

      { id: "profile", label: "Account", icon: "ph ph-user", href: "pages/student/student-profile.html" },

    ],

    teacher: [

      { id: "home", label: "Home", icon: "ph ph-house", href: "pages/teacher/teacher.html" },

      { id: "classes", label: "Classes", icon: "ph ph-chalkboard-teacher", href: "pages/teacher/teacher-roster.html" },

      { id: "submissions", label: "Work", icon: "ph ph-file-text", href: "pages/teacher/teacher-submissions.html" },

      { id: "calendar", label: "Schedule", icon: "ph ph-calendar-blank", href: "pages/teacher/teacher-schedule.html" },

      { id: "profile", label: "Account", icon: "ph ph-user", href: "pages/teacher/teacher-profile.html" },

    ],

    admin: [

      { id: "home", label: "Home", icon: "ph ph-house", href: "pages/admin/admin.html" },

      { id: "users", label: "Users", icon: "ph ph-users", href: "pages/admin/admin-users-students.html" },

      { id: "courses", label: "Courses", icon: "ph ph-books", href: "pages/admin/admin-courses.html" },

      { id: "reports", label: "Reports", icon: "ph ph-chart-bar", href: "pages/admin/admin-reports.html" },

      { id: "settings", label: "Settings", icon: "ph ph-gear", href: "pages/admin/admin-settings.html" },

    ],"""

assert old_tabs_block in content, "old_tabs_block not found in layout.js"
content = content.replace(old_tabs_block, new_tabs_block)

# Update getRoleActiveTab for student and teacher
old_role_tab_func_end = """    if (role === 'student') {

      if (file === 'student.html' || active === 'dashboard') return 'home';

      if (file.indexOf('department') !== -1 || active === 'departments') return 'department';

      if (file.indexOf('calendar') !== -1 || file.indexOf('timetable') !== -1 || active === 'calendar' || active === 'timetable') return 'schedule';

      if (file.indexOf('profile') !== -1 || active === 'profile') return 'profile';

      return 'home';

    }"""

new_role_tab_func_end = """    if (role === 'student') {

      if (file === 'student.html' || active === 'dashboard' || active === 'home') return 'home';

      if (file.indexOf('grade') !== -1 || file.indexOf('report') !== -1 || active === 'grades' || active === 'reports') return 'grades';

      if (file.indexOf('notebook') !== -1 || active === 'notebook') return 'notebook';

      if (file.indexOf('calendar') !== -1 || file.indexOf('timetable') !== -1 || file.indexOf('exam') !== -1 || active === 'schedule' || active === 'timetable' || active === 'calendar') return 'timetable';

      if (file.indexOf('profile') !== -1 || active === 'profile') return 'profile';

      return 'home';

    }"""

assert old_role_tab_func_end in content, "old_role_tab_func_end not found in layout.js"
content = content.replace(old_role_tab_func_end, new_role_tab_func_end)

with open('assets/js/layout.js', 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated layout.js MOB_NAV_TABS and getRoleActiveTab!")

# Now update assets/css/app.css for clearance padding
with open('assets/css/app.css', 'r', encoding='utf-8') as f:
    app_css = f.read()

old_clearance = """  /* ── Safe Area & Page Clearance ── */
  .page,
  .main > .page,
  main.main > .page,
  body[data-role="student"] .page,
  body.student-dashboard .page,
  body:has(.mob-bottomnav) .page,
  body:has(#mobBottomNav) .page,
  .student-page-content {
    padding-bottom: max(108px, calc(92px + env(safe-area-inset-bottom, 0px))) !important;
  }"""

new_clearance = """  /* ── Safe Area & Page Clearance ── */
  .page,
  .main > .page,
  main.main > .page,
  .main,
  main,
  .workspace-container,
  .sr-workspace,
  .student-exams-workspace,
  .nb-main,
  .dash-workspace,
  body:has(.mob-bottomnav) .main,
  body:has(#mobBottomNav) .main,
  body:has(.mob-bottomnav) main,
  body:has(#mobBottomNav) main,
  body[data-role="student"] .page,
  body.student-dashboard .page,
  body:has(.mob-bottomnav) .page,
  body:has(#mobBottomNav) .page,
  .student-page-content {
    padding-bottom: max(108px, calc(92px + env(safe-area-inset-bottom, 0px))) !important;
  }"""

assert old_clearance in app_css, "old_clearance not found in app.css"
app_css = app_css.replace(old_clearance, new_clearance)

with open('assets/css/app.css', 'w', encoding='utf-8') as f:
    f.write(app_css)

print("Updated app.css clearance padding!")
