# scratch/apply_header_fixes.py
import re, os

# 1. Update pages/teacher/teacher.html with HERO_CONFIG
with open('pages/teacher/teacher.html', 'r', encoding='utf-8') as f:
    t_html = f.read()

if 'window.HERO_CONFIG' not in t_html:
    hero_cfg = """<script>
  window.HERO_CONFIG = {
    role: 'teacher',
    name: 'Dr. Sarah Jenkins',
    title: 'Teacher Dashboard',
    greeting: 'Welcome back, Dr. Sarah! Ready to inspire your students today?'
  };
</script>
<script src="js/hero.js"></script>"""
    t_html = t_html.replace('<script src="js/hero.js"></script>', hero_cfg)
    with open('pages/teacher/teacher.html', 'w', encoding='utf-8') as f:
        f.write(t_html)
    print("Updated pages/teacher/teacher.html")

# 2. Update Teacher redirect pages with semantic h1
redirect_pages = [
    ('pages/teacher/teacher-announcements.html', '<p>Opening Announcements…</p>', '<h1 style="font-size:1.15rem;font-weight:500;margin:0 0 8px 0;color:#29352E">Announcements &amp; Communications</h1>\n<p>Opening Announcements…</p>'),
    ('pages/teacher/teacher-departments.html', '<h2 class="text-base font-medium text-slate-900 mb-1">Department Management Consolidated</h2>', '<h1 class="text-base font-medium text-slate-900 mb-1">Department Management Consolidated</h1>'),
    ('pages/teacher/teacher-documents.html', '<h2 class="text-base font-medium text-slate-900 mb-1">Course Documents Consolidated</h2>', '<h1 class="text-base font-medium text-slate-900 mb-1">Course Documents Consolidated</h1>'),
    ('pages/teacher/teacher-gradebook.html', '<h2 class="text-base font-medium text-slate-900 mb-1">Gradebook Evaluation Consolidated</h2>', '<h1 class="text-base font-medium text-slate-900 mb-1">Gradebook Evaluation Consolidated</h1>'),
    ('pages/student/student-announcements.html', '<p>Opening Announcements…</p>', '<h1 style="font-size:1.15rem;font-weight:500;margin:0 0 8px 0;color:#29352E">Announcements &amp; Communications</h1>\n<p>Opening Announcements…</p>'),
    ('pages/admin/admin-timetable-management.html', '<p>Timetable Monitoring has moved.</p>', '<h1 style="font-size:1.25rem;font-weight:500;margin:0 0 8px 0;color:#29352E">Timetable Monitoring</h1>\n<p>Timetable Monitoring has moved.</p>'),
    ('pages/admin/admin-users.html', '<p>Redirecting to User Accounts...</p>', '<h1 style="font-size:1.25rem;font-weight:500;margin:0 0 8px 0;color:#29352E">User Accounts Management</h1>\n<p>Redirecting to User Accounts...</p>')
]

for pth, target, repl in redirect_pages:
    if os.path.exists(pth):
        with open(pth, 'r', encoding='utf-8') as f:
            content = f.read()
        if target in content and '<h1' not in content:
            content = content.replace(target, repl)
            with open(pth, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Updated redirect h1 in {pth}")

# 3. Update pages/shared/lessons.html
with open('pages/shared/lessons.html', 'r', encoding='utf-8') as f:
    l_html = f.read()

if 'Curriculum &amp; Learning Library' not in l_html:
    target = '<div class="page">\n\n    <!-- Subject Switcher Bar -->'
    repl = """<div class="page">

    <!-- Standardized Page Header -->
    <div class="mb-4">
      <h1 class="text-xl sm:text-2xl font-medium text-[#29352E]" style="display:flex;align-items:center;gap:10px;font-weight:500;margin:0 0 4px 0;">
        <span data-ngis-icon="book" class="text-[#176B45]"></span>
        <span>Curriculum &amp; Learning Library</span>
      </h1>
      <p class="text-xs sm:text-sm font-normal text-[#64746A]" style="color:#64746A;font-size:13.5px;font-weight:400;margin:0 0 16px 0;">Browse academic subjects, syllabus units, worksheets, and course materials.</p>
    </div>

    <!-- Subject Switcher Bar -->"""
    if target in l_html:
        l_html = l_html.replace(target, repl)
        with open('pages/shared/lessons.html', 'w', encoding='utf-8') as f:
            f.write(l_html)
        print("Updated pages/shared/lessons.html with standard header")

# 4. Update pages/admin/admin-departments.html
with open('pages/admin/admin-departments.html', 'r', encoding='utf-8') as f:
    d_html = f.read()

if 'window.HERO_CONFIG' not in d_html:
    cfg = """<script>
  window.HERO_CONFIG = {
    role: 'admin',
    title: 'Departments',
    greeting: 'Manage academic departments, faculty leads, and course offerings.',
    breadcrumbs: [
      { label: 'Admin', href: 'admin.html' },
      { label: 'Departments' }
    ]
  };
</script>
<script src="../../assets/js/hero.js"></script>"""
    d_html = d_html.replace('<script src="../../assets/js/hero.js"></script>', cfg)
    with open('pages/admin/admin-departments.html', 'w', encoding='utf-8') as f:
        f.write(d_html)
    print("Updated pages/admin/admin-departments.html")

# 5. Update pages/admin/admin-teacher-profiles.html
with open('pages/admin/admin-teacher-profiles.html', 'r', encoding='utf-8') as f:
    tp_html = f.read()

if 'window.HERO_CONFIG' not in tp_html:
    cfg = """<script>
  window.HERO_CONFIG = {
    role: 'admin',
    title: 'Teacher Profiles',
    greeting: 'Manage faculty credentials, course assignments, and teaching records.',
    breadcrumbs: [
      { label: 'Admin', href: 'admin.html' },
      { label: 'Teacher Profiles' }
    ]
  };
</script>
<script src="../../assets/js/hero.js"></script>"""
    tp_html = tp_html.replace('<script src="../../assets/js/hero.js"></script>', cfg)
    with open('pages/admin/admin-teacher-profiles.html', 'w', encoding='utf-8') as f:
        f.write(tp_html)
    print("Updated pages/admin/admin-teacher-profiles.html")

# 6. Update 9 admin-system-*.html pages
sys_pages = {
    'admin-system-employee-accounts.html': ('Employee Accounts', 'Manage faculty and staff portal access, credentials, and roles.'),
    'admin-system-employee-group.html': ('Employee Group', 'Manage faculty divisions, staff groupings, and role associations.'),
    'admin-system-exam-config.html': ('School Exam Configuration', 'Configure term exam weightings, grading bands, and reporting metrics.'),
    'admin-system-general-setting.html': ('General Setting', 'Manage school academic year parameters, campus preferences, and branding.'),
    'admin-system-parent-accounts.html': ('Parent Accounts', 'Manage guardian portal accounts, family linkages, and contact authorizations.'),
    'admin-system-schedule.html': ('Schedule', 'Configure period bell schedules, academic terms, and holiday calendars.'),
    'admin-system-school-week.html': ('School Week', 'Define weekly operational days, timetable slots, and cycle configurations.'),
    'admin-system-school-year.html': ('School Year', 'Manage institutional academic calendar years, semesters, and holiday breaks.'),
    'admin-system-student-accounts.html': ('Student Accounts', 'Manage enrolled student identity profiles, security credentials, and access.')
}

for fname, (title, greeting) in sys_pages.items():
    fpath = os.path.join('pages', 'admin', fname)
    if os.path.exists(fpath):
        with open(fpath, 'r', encoding='utf-8') as f:
            s_html = f.read()
        if 'window.HERO_CONFIG' not in s_html:
            cfg = f"""<script>
  window.HERO_CONFIG = {{
    role: 'admin',
    title: '{title}',
    greeting: '{greeting}',
    breadcrumbs: [
      {{ label: 'System Admin', href: 'admin-settings.html' }},
      {{ label: '{title}' }}
    ]
  }};
</script>
<script src="../../assets/js/hero.js"></script>"""
            s_html = s_html.replace('<script src="../../assets/js/hero.js"></script>', cfg)
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(s_html)
            print(f"Updated {fpath}")

# 7. Update 3 Principal pages
princ_pages = {
    'principal-academic-workspace.html': ('Academic Workspace', 'Institutional academic management, syllabus tracking, and performance analytics.'),
    'principal-requests.html': ('Academic Adjustment Requests', 'Review faculty leave, grade adjustment, and curriculum modification requests.'),
    'principal-subjects.html': ('Curriculum Subjects & Pathways', 'Review department subjects, academic credits, and curriculum guidelines.')
}

for fname, (title, greeting) in princ_pages.items():
    fpath = os.path.join('pages', 'principal', fname)
    if os.path.exists(fpath):
        with open(fpath, 'r', encoding='utf-8') as f:
            p_html = f.read()
        if 'hero.js' not in p_html:
            cfg = f"""<script>
  window.HERO_CONFIG = {{
    role: 'principal',
    title: '{title}',
    greeting: '{greeting}',
    breadcrumbs: [
      {{ label: 'Principal', href: 'principal.html' }},
      {{ label: '{title}' }}
    ]
  }};
</script>
<script src="../../assets/js/hero.js"></script>
<script src="../../assets/js/layout.js"></script>"""
            if '<script src="../../assets/js/layout.js"></script>' in p_html:
                p_html = p_html.replace('<script src="../../assets/js/layout.js"></script>', cfg)
            elif '</body>' in p_html:
                p_html = p_html.replace('</body>', cfg + '\n</body>')
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(p_html)
            print(f"Updated {fpath}")

print("All header fixes applied successfully!")
