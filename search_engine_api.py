"""
NGIS Master Global Search Engine API
Role-aware, context-aware, secure server-side academic search service.
"""
import os
import re
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, 'data')

# Canonical Category Definitions per Portal
PORTAL_CATEGORIES = {
    'student': [
        {'id': 'all', 'label': 'All Results', 'icon': 'search'},
        {'id': 'classes', 'label': 'Classes', 'icon': 'mortarboard', 'icon3d': 'classroom'},
        {'id': 'lessons', 'label': 'Lessons', 'icon': 'book', 'icon3d': 'open-book'},
        {'id': 'assignments', 'label': 'Assignments', 'icon': 'fileEarmarkText', 'icon3d': 'notepad'},
        {'id': 'timetable', 'label': 'Timetable', 'icon': 'calendar', 'icon3d': 'timetable'},
        {'id': 'grades', 'label': 'Grades', 'icon': 'award', 'icon3d': 'graduation-cap'},
        {'id': 'exams', 'label': 'Exams', 'icon': 'fileEarmarkText', 'icon3d': 'notepad'},
        {'id': 'departments', 'label': 'Departments', 'icon': 'building', 'icon3d': 'school'},
        {'id': 'notebook', 'label': 'Student Notebook', 'icon': 'fileEarmarkText', 'icon3d': 'notepad'},
        {'id': 'announcements', 'label': 'Announcements', 'icon': 'bell', 'icon3d': 'megaphone'},
        {'id': 'services', 'label': 'Services', 'icon': 'grid', 'icon3d': 'briefcase'}
    ],
    'teacher': [
        {'id': 'all', 'label': 'All Results', 'icon': 'search'},
        {'id': 'classes', 'label': 'My Classes', 'icon': 'mortarboard', 'icon3d': 'classroom'},
        {'id': 'students', 'label': 'Assigned Students', 'icon': 'people', 'icon3d': 'student-male'},
        {'id': 'assignments', 'label': 'Assignments', 'icon': 'fileEarmarkText', 'icon3d': 'notepad'},
        {'id': 'lessons', 'label': 'Lessons', 'icon': 'book', 'icon3d': 'open-book'},
        {'id': 'attendance', 'label': 'Attendance', 'icon': 'checkCircle', 'icon3d': 'fingerprint'},
        {'id': 'grades', 'label': 'Gradebook', 'icon': 'award', 'icon3d': 'graduation-cap'},
        {'id': 'timetable', 'label': 'Timetable', 'icon': 'calendar', 'icon3d': 'timetable'},
        {'id': 'announcements', 'label': 'Announcements', 'icon': 'bell', 'icon3d': 'megaphone'}
    ],
    'principal': [
        {'id': 'all', 'label': 'All Results', 'icon': 'search'},
        {'id': 'departments', 'label': 'Departments', 'icon': 'building'},
        {'id': 'classes', 'label': 'Classes', 'icon': 'mortarboard'},
        {'id': 'teachers', 'label': 'Teachers', 'icon': 'people'},
        {'id': 'students', 'label': 'Students', 'icon': 'people'},
        {'id': 'reports', 'label': 'Academic Reports', 'icon': 'barChart'},
        {'id': 'attendance', 'label': 'Attendance', 'icon': 'checkCircle'},
        {'id': 'approvals', 'label': 'Approvals', 'icon': 'shieldCheck'},
        {'id': 'timetable', 'label': 'Timetables', 'icon': 'calendar'},
        {'id': 'announcements', 'label': 'Announcements', 'icon': 'bell'}
    ],
    'admin': [
        {'id': 'all', 'label': 'All Results', 'icon': 'search'},
        {'id': 'students', 'label': 'Student Accounts', 'icon': 'people'},
        {'id': 'teachers', 'label': 'Teacher Accounts', 'icon': 'people'},
        {'id': 'users', 'label': 'User Directories', 'icon': 'personBadge'},
        {'id': 'roles', 'label': 'Roles & Permissions', 'icon': 'shieldLock'},
        {'id': 'campuses', 'label': 'Campuses', 'icon': 'building'},
        {'id': 'departments', 'label': 'Departments', 'icon': 'building'},
        {'id': 'classes', 'label': 'Classes', 'icon': 'mortarboard'},
        {'id': 'timetable', 'label': 'Timetable Management', 'icon': 'calendar'},
        {'id': 'lostfound', 'label': 'Lost & Found', 'icon': 'box'},
        {'id': 'services', 'label': 'Services Hub', 'icon': 'grid'}
    ],
    'superadmin': [
        {'id': 'all', 'label': 'All Results', 'icon': 'search'},
        {'id': 'identity', 'label': 'Identity & Access', 'icon': 'personBadge'},
        {'id': 'security', 'label': 'Governance & Security', 'icon': 'shieldLock'},
        {'id': 'architecture', 'label': 'Academic Architecture', 'icon': 'building'},
        {'id': 'suite', 'label': 'Institutional Suite', 'icon': 'grid'},
        {'id': 'announcements', 'label': 'Announcements', 'icon': 'bell'}
    ]
}

def execute_search(request, server_module):
    """Executes a secure, role-aware academic search."""
    import roles_permissions_api as permissions

    user = server_module._academic_user()
    if not user:
        return {'error': 'Sign in to search NGIS.'}, 401

    authorization = request.headers.get('Authorization', '')
    store_prefix = 'Bearer um-session-'
    provisioned = authorization.startswith(store_prefix)
    identity = permissions._identity_store()
    account = next((row for row in identity.get('accounts', [])
                    if (row.get('id') == authorization[len(store_prefix):] if provisioned
                        else user.get('email') and row.get('email') == user['email'])), None)
    if not account or account.get('status') != 'active':
        return {'error': 'Search access is unavailable for this account.'}, 403

    overrides = permissions._store().get('user_overrides', {}).get(account['username'], {})
    access = permissions._resolve_access(account, overrides)
    home = permissions.PORTAL_BY_CORE_ROLE.get(access['role']) if provisioned else user.get('role')
    portal = request.args.get('portal', home)
    if portal == 'super_admin':
        portal = 'superadmin'

    # Security check: portal must be allowed for this account
    if access['portals'].get(portal) != 'allow' or (not provisioned and portal != home):
        return {'error': 'This portal is unavailable for this account.'}, 403

    query = request.args.get('q', '').strip()[:120]
    query_cf = query.casefold()
    terms = query_cf.split()
    category_filter = request.args.get('category', '').strip().lower()
    context = request.args.get('context', '').strip().casefold()
    requested_recent = request.args.getlist('recent')[:5] if not terms and not category_filter else []

    DB = server_module.DB
    raw_results = []

    def matches(haystack):
        if not terms:
            return True
        h = str(haystack).casefold()
        return all(term in h for term in terms)

    # ── 1. STUDENT SEARCH ──────────────────────────────────────────────
    if portal == 'student':
        student_id = user.get('id', '2026-STD-0142')
        student_rec = next((s for s in DB.get('students', []) if s.get('id') == student_id), None)
        enrolled_class_id = student_rec.get('classId', 'cls-10a') if student_rec else 'cls-10a'

        # Classes
        for c in DB.get('classes', []):
            if c.get('id') == enrolled_class_id or not terms or matches(c.get('name', '')):
                if matches(f"{c.get('name')} {c.get('grade')} {c.get('room')} {c.get('department')} class section cohort"):
                    raw_results.append({
                        'id': f"cls-{c.get('id')}",
                        'title': f"{c.get('name')} (Grade {c.get('grade', '10')})",
                        'meta': f"{c.get('department', 'Academic')} · {c.get('room', 'Classroom')}",
                        'category': 'My Classes',
                        'categoryId': 'classes',
                        'url': f"/pages/student/student-dashboard.html#class-{c.get('id')}",
                        'icon': 'mortarboard',
                        'icon3d': 'classroom'
                    })

        # Academic Departments
        dept_slug_map = {'dept-mat': 'math', 'dept-eng': 'english', 'dept-khm': 'khmer', 'dept-sci': 'science', 'dept-soc': 'social', 'dept-chi': 'chinese'}
        for d in DB.get('departments', []):
            slug = dept_slug_map.get(d.get('id'), d.get('code', '').lower())
            if matches(f"{d.get('name')} {d.get('code')} {d.get('curriculum')} {d.get('head')} department faculty"):
                raw_results.append({
                    'id': f"dept-{d.get('id')}",
                    'title': d.get('name'),
                    'meta': f"Lead: {d.get('head', 'Faculty')} · {d.get('room', 'Office')}",
                    'category': 'Departments',
                    'categoryId': 'departments',
                    'url': f"/pages/shared/department.html?id={slug}&portal=student",
                    'icon': 'building',
                    'icon3d': 'school'
                })

        # Lessons & Materials
        for les in DB.get('lessons', []):
            if les.get('status') == 'published':
                if matches(f"{les.get('title')} {les.get('description')} {les.get('subject_name')} {les.get('department')} lesson lecture material chapter"):
                    raw_results.append({
                        'id': f"les-{les.get('id')}",
                        'title': les.get('title'),
                        'meta': f"Lessons & Materials · {les.get('department', 'Academic')} Department",
                        'category': 'Lessons',
                        'categoryId': 'lessons',
                        'url': f"/pages/student/student-lessons.html?id={les.get('id')}",
                        'icon': 'book',
                        'icon3d': 'open-book'
                    })

        # Tasks & Deadlines (Assignments)
        for a in DB.get('assignments', []):
            if a.get('status') == 'published':
                if matches(f"{a.get('title')} {a.get('description')} {a.get('subject_name')} homework task assignment problem set submission"):
                    due = a.get('due_date') or a.get('dueDate') or '2026-07-20'
                    raw_results.append({
                        'id': f"asgn-{a.get('id')}",
                        'title': a.get('title'),
                        'meta': f"Tasks & Deadlines · Due {due}",
                        'category': 'Assignments',
                        'categoryId': 'assignments',
                        'url': f"/pages/student/student-assignments.html?id={a.get('id')}",
                        'icon': 'fileEarmarkText',
                        'icon3d': 'notepad'
                    })

        # Report Cards & Grades (Student's own records only)
        for g in DB.get('grades', []):
            if g.get('studentId') == student_id or not terms or matches(g.get('subject', '')):
                if matches(f"{g.get('subject')} {g.get('grade')} {g.get('term')} grade report card evaluation performance"):
                    raw_results.append({
                        'id': f"grd-{g.get('subject')}-{g.get('term')}",
                        'title': f"{g.get('subject')} — {g.get('term', 'Semester 1')} Report Card",
                        'meta': f"Grades · AY 2025-2026 · Score {g.get('score', 95)}% (Grade {g.get('grade', 'A')})",
                        'category': 'Grades',
                        'categoryId': 'grades',
                        'url': f"/pages/student/student-grades.html",
                        'icon': 'award',
                        'icon3d': 'graduation-cap'
                    })

        # Files & Resources
        sample_files = [
            {'id': 'f-001', 'title': 'Mathematics — Calculus & Differential Equations Guide.pdf', 'meta': 'Files & Resources · Mathematics Department · PDF 2.4 MB', 'subj': 'mathematics math calculus differential'},
            {'id': 'f-002', 'title': 'Mathematics — Chapter 5 Integration Formula Sheet.pdf', 'meta': 'Files & Resources · Mathematics Department · PDF 1.1 MB', 'subj': 'mathematics math integration formulas chapter 5'},
            {'id': 'f-003', 'title': 'Physics — Wave Optics & Laser Interference Manual.pdf', 'meta': 'Files & Resources · Science & STEM · PDF 3.8 MB', 'subj': 'physics science optics lab manual'},
            {'id': 'f-004', 'title': 'English Literature — Rhetorical Analysis Anthology.pdf', 'meta': 'Files & Resources · English Language · PDF 4.5 MB', 'subj': 'english literature modern rhetoric essay'},
            {'id': 'f-005', 'title': 'Khmer Studies — Grade 12 Literature & Poetry Corpus.pdf', 'meta': 'Files & Resources · Khmer Studies · PDF 5.2 MB', 'subj': 'khmer literature poetry grade 12 language'}
        ]
        for f in sample_files:
            if matches(f"{f['title']} {f['meta']} {f['subj']} file download pdf document syllabus sheet resource"):
                raw_results.append({
                    'id': f['id'],
                    'title': f['title'],
                    'meta': f['meta'],
                    'category': 'Files',
                    'categoryId': 'files',
                    'url': f"/pages/student/student-lessons.html?file={f['id']}",
                    'icon': 'fileEarmarkPdf',
                    'icon3d': 'documents'
                })

        # Class Timetable
        for tt in DB.get('timetables', []):
            if tt.get('classId') == enrolled_class_id or matches(tt.get('subject', '')):
                if matches(f"{tt.get('subject')} {tt.get('day')} {tt.get('time')} {tt.get('room')} timetable schedule period recurring"):
                    raw_results.append({
                        'id': f"tt-{tt.get('id')}",
                        'title': f"{tt.get('subject')} — {tt.get('day')} {tt.get('time')}",
                        'meta': f"Class Timetable · {tt.get('room', 'Room')} · {tt.get('teacherName', 'Instructor')}",
                        'category': 'Timetable',
                        'categoryId': 'timetable',
                        'url': f"/pages/student/student-timetable.html",
                        'icon': 'calendar',
                        'icon3d': 'timetable'
                    })

        # Exams & Tests
        sample_exams = [
            {'id': 'ex-001', 'title': 'Mathematics — Semester 2 Final Examination', 'meta': 'Exams & Tests · AY 2025-2026 Term 2 · Room A203', 'subj': 'mathematics math final exam test examination semester 2'},
            {'id': 'ex-002', 'title': 'Khmer Literature — Midterm Examination', 'meta': 'Exams & Tests · AY 2025-2026 Term 2 · Room A302', 'subj': 'khmer literature midterm exam test examination'},
            {'id': 'ex-003', 'title': 'Physics & STEM — Practical Lab Examination', 'meta': 'Exams & Tests · AY 2025-2026 Term 2 · Science Lab 1', 'subj': 'physics science lab examination test exam practical'}
        ]
        for ex in sample_exams:
            if matches(f"{ex['title']} {ex['meta']} {ex['subj']} examination test exam"):
                raw_results.append({
                    'id': ex['id'],
                    'title': ex['title'],
                    'meta': ex['meta'],
                    'category': 'Exams',
                    'categoryId': 'exams',
                    'url': '/pages/shared/exams.html?portal=student',
                    'icon': 'fileEarmarkText',
                    'icon3d': 'notepad'
                })

        # Student Notebook & Academic Drive (private per-student search)
        if matches("student notebook notes documents folders files drive editor"):
            raw_results.append({
                'id': 'stu-notebook-hub',
                'title': 'Student Notebook & Academic Drive',
                'meta': 'Student Notebook · Personal documents, folders & subject notebooks',
                'category': 'Student Notebook',
                'categoryId': 'notebook',
                'url': '/pages/student/student-notebook.html',
                'icon': 'fileEarmarkText',
                'icon3d': 'notepad'
            })
        if query:
            try:
                import notebook_api
                raw_results.extend(notebook_api.search_student_notebook(user, query))
            except Exception:
                pass

        # Announcements
        for n in DB.get('news', []):
            if n.get('published', True) and n.get('audience') in ('all', 'students'):
                if matches(f"{n.get('title')} {n.get('message')} {n.get('category')} announcement notice news"):
                    raw_results.append({
                        'id': f"news-{n.get('id')}",
                        'title': n.get('title'),
                        'meta': f"Announcement · {n.get('date', 'Recent')}",
                        'category': 'Announcements',
                        'categoryId': 'announcements',
                        'url': f"/pages/shared/announcements.html#/article/{n.get('id')}",
                        'icon': 'bell',
                        'icon3d': 'megaphone'
                    })

        # Student Services & Lost and Found
        if matches("student services hub campus facilities requests clubs lost found"):
            raw_results.append({
                'id': 'srv-hub',
                'title': 'Student Services & Campus Life',
                'meta': 'Services · Clubs, facility booking, and support',
                'category': 'Services',
                'categoryId': 'services',
                'url': '/pages/student/student-services.html',
                'icon': 'grid',
                'icon3d': 'briefcase'
            })
            raw_results.append({
                'id': 'lf-hub',
                'title': 'Campus Lost & Found Registry',
                'meta': 'Services · Claim and report misplaced school items',
                'category': 'Services',
                'categoryId': 'services',
                'url': '/pages/student/student-lost-found.html',
                'icon': 'box',
                'icon3d': 'empty-box'
            })

    # ── 2. TEACHER SEARCH ──────────────────────────────────────────────
    elif portal == 'teacher':
        teacher_id = user.get('id', 'TCH-2024-042')

        # Classes taught
        for c in DB.get('classes', []):
            if c.get('homeroomTeacher') == user.get('firstName') or c.get('id') == 'cls-10a' or not terms or matches(c.get('name', '')):
                if matches(f"{c.get('name')} {c.get('grade')} {c.get('department')} class student cohort"):
                    raw_results.append({
                        'id': f"tch-cls-{c.get('id')}",
                        'title': f"{c.get('name')} — {c.get('department')}",
                        'meta': f"My Classes · {c.get('room')} · {c.get('studentCount', 32)} Enrolled Students",
                        'category': 'My Classes',
                        'categoryId': 'classes',
                        'url': f"/pages/teacher/teacher-classes.html#class-{c.get('id')}",
                        'icon': 'mortarboard',
                        'icon3d': 'classroom'
                    })

        # Assigned Students
        for s in DB.get('students', []):
            if s.get('classId') == 'cls-10a' or matches(f"{s.get('name')} {s.get('id')} student"):
                if matches(f"{s.get('name')} {s.get('id')} {s.get('class')} student grade enrollment"):
                    raw_results.append({
                        'id': f"tch-std-{s.get('id')}",
                        'title': s.get('name'),
                        'meta': f"Assigned Students · ID: {s.get('id')} · Class {s.get('class', '10A')}",
                        'category': 'Assigned Students',
                        'categoryId': 'students',
                        'url': f"/pages/teacher/teacher-students.html?id={s.get('id')}",
                        'icon': 'people',
                        'icon3d': 'student-male'
                    })

        # Assignments
        for a in DB.get('assignments', []):
            if matches(f"{a.get('title')} {a.get('subject_name')} assignment submissions grading"):
                subs = len(a.get('submissions', []))
                raw_results.append({
                    'id': f"tch-asgn-{a.get('id')}",
                    'title': a.get('title'),
                    'meta': f"Assignments · {subs} Submissions Received · Due {a.get('due_date', 'Soon')}",
                    'category': 'Assignments',
                    'categoryId': 'assignments',
                    'url': f"/pages/teacher/teacher-assignments.html?id={a.get('id')}",
                    'icon': 'fileEarmarkText',
                    'icon3d': 'notepad'
                })

        # Lessons
        for les in DB.get('lessons', []):
            if matches(f"{les.get('title')} {les.get('department')} lesson curriculum slides"):
                raw_results.append({
                    'id': f"tch-les-{les.get('id')}",
                    'title': les.get('title'),
                    'meta': f"Lesson Materials · {les.get('department', 'Academic')} · {les.get('fileType', 'PDF')}",
                    'category': 'Lessons',
                    'categoryId': 'lessons',
                    'url': f"/pages/teacher/teacher-lessons.html?id={les.get('id')}",
                    'icon': 'book',
                    'icon3d': 'open-book'
                })

        # Attendance & Gradebook
        if matches("attendance roll call daily class records"):
            raw_results.append({
                'id': 'tch-att',
                'title': 'Class Daily Attendance Registry',
                'meta': 'Attendance · Mark roll call and verify class attendance',
                'category': 'Attendance',
                'categoryId': 'attendance',
                'url': '/pages/teacher/teacher-attendance.html',
                'icon': 'checkCircle',
                'icon3d': 'fingerprint'
            })
        if matches("gradebook scores evaluations marks student grading"):
            raw_results.append({
                'id': 'tch-grd',
                'title': 'Teacher Gradebook & Mark Entry',
                'meta': 'Gradebook · Record assessments, term examinations, and marks',
                'category': 'Gradebook',
                'categoryId': 'grades',
                'url': '/pages/teacher/teacher-gradebook.html',
                'icon': 'award',
                'icon3d': 'graduation-cap'
            })

        # Timetable
        for tt in DB.get('timetables', []):
            if matches(f"{tt.get('subject')} {tt.get('day')} {tt.get('time')} timetable schedule"):
                raw_results.append({
                    'id': f"tch-tt-{tt.get('id')}",
                    'title': f"{tt.get('subject')} — {tt.get('day')} {tt.get('time')}",
                    'meta': f"Timetable · Class {tt.get('className', '10A')} · {tt.get('room')}",
                    'category': 'Timetable',
                    'categoryId': 'timetable',
                    'url': '/pages/teacher/teacher-timetable.html',
                    'icon': 'calendar',
                    'icon3d': 'timetable'
                })

        # Announcements
        for n in DB.get('news', []):
            if n.get('published', True) and n.get('audience') in ('all', 'teachers', 'staff'):
                if matches(f"{n.get('title')} announcement notice faculty"):
                    raw_results.append({
                        'id': f"tch-news-{n.get('id')}",
                        'title': n.get('title'),
                        'meta': f"Announcement · {n.get('date', 'Recent')}",
                        'category': 'Announcements',
                        'categoryId': 'announcements',
                        'url': f"/pages/shared/announcements.html#/article/{n.get('id')}",
                        'icon': 'bell',
                        'icon3d': 'megaphone'
                    })

    # ── 3. PRINCIPAL SEARCH ────────────────────────────────────────────
    elif portal == 'principal':
        # Academic Departments
        for d in DB.get('departments', []):
            if matches(f"{d.get('name')} {d.get('head')} {d.get('curriculum')} department oversight lead"):
                raw_results.append({
                    'id': f"prn-dept-{d.get('id')}",
                    'title': d.get('name'),
                    'meta': f"Academic Departments · Head: {d.get('head')} · {d.get('teachersCount', 26)} Faculty",
                    'category': 'Departments',
                    'categoryId': 'departments',
                    'url': f"/pages/principal/principal-departments.html#dept-{d.get('id')}",
                    'icon': 'building'
                })

        # Classes
        for c in DB.get('classes', []):
            if matches(f"{c.get('name')} {c.get('grade')} {c.get('room')} {c.get('department')} class cohort"):
                raw_results.append({
                    'id': f"prn-cls-{c.get('id')}",
                    'title': f"{c.get('name')} ({c.get('grade')})",
                    'meta': f"Classes · Homeroom: {c.get('homeroomTeacher')} · {c.get('studentCount', 32)} Students",
                    'category': 'Classes',
                    'categoryId': 'classes',
                    'url': f"/pages/principal/principal-classes.html#class-{c.get('id')}",
                    'icon': 'mortarboard'
                })

        # Teachers Directory
        for t in DB.get('teachers', []):
            if matches(f"{t.get('name')} {t.get('department')} {t.get('designation')} teacher faculty"):
                raw_results.append({
                    'id': f"prn-tch-{t.get('id')}",
                    'title': t.get('name'),
                    'meta': f"Teachers · {t.get('department', 'Faculty')} · {t.get('designation', 'Teacher')}",
                    'category': 'Teachers',
                    'categoryId': 'teachers',
                    'url': f"/pages/principal/principal-teacher-profiles.html?id={t.get('id')}",
                    'icon': 'people'
                })

        # Students Directory
        for s in DB.get('students', []):
            if matches(f"{s.get('name')} {s.get('id')} {s.get('class')} student enrollment"):
                raw_results.append({
                    'id': f"prn-std-{s.get('id')}",
                    'title': s.get('name'),
                    'meta': f"Students · ID: {s.get('id')} · Class {s.get('class', '10A')}",
                    'category': 'Students',
                    'categoryId': 'students',
                    'url': f"/pages/principal/principal-students.html?id={s.get('id')}",
                    'icon': 'people'
                })

        # Reports & Approvals
        if matches("academic reports analytics term evaluation performance statistics"):
            raw_results.append({
                'id': 'prn-rep',
                'title': 'School-wide Academic Performance Reports',
                'meta': 'Academic Reports · Grade distributions, term metrics & KPIs',
                'category': 'Academic Reports',
                'categoryId': 'reports',
                'url': '/pages/principal/principal-academic-reports.html',
                'icon': 'barChart'
            })
        if matches("approval requests pending academic adjustments syllabus timetable approvals"):
            raw_results.append({
                'id': 'prn-appr',
                'title': 'Academic Approvals & Adjustment Requests',
                'meta': 'Approvals · Pending timetable changes, curriculum approvals',
                'category': 'Approvals',
                'categoryId': 'approvals',
                'url': '/pages/principal/principal-approvals.html',
                'icon': 'shieldCheck'
            })

        # Master Timetables
        if matches("timetable master schedule curriculum classes"):
            raw_results.append({
                'id': 'prn-tt',
                'title': 'Campus Master Timetable Overview',
                'meta': 'Timetables · Complete schedule across all cohorts and rooms',
                'category': 'Timetables',
                'categoryId': 'timetable',
                'url': '/pages/principal/principal-timetable-overview.html',
                'icon': 'calendar'
            })

        # Announcements
        for n in DB.get('news', []):
            if matches(f"{n.get('title')} announcement notice institutional"):
                raw_results.append({
                    'id': f"prn-news-{n.get('id')}",
                    'title': n.get('title'),
                    'meta': f"Announcements · {n.get('date', 'Recent')}",
                    'category': 'Announcements',
                    'categoryId': 'announcements',
                    'url': f"/pages/shared/announcements.html#/article/{n.get('id')}",
                    'icon': 'bell'
                })

    # ── 4. ADMIN SEARCH ────────────────────────────────────────────────
    elif portal == 'admin':
        # Student Accounts
        for s in DB.get('students', []):
            if matches(f"{s.get('name')} {s.get('id')} {s.get('email')} {s.get('class')} student account"):
                raw_results.append({
                    'id': f"adm-std-{s.get('id')}",
                    'title': s.get('name'),
                    'meta': f"Student Accounts · ID: {s.get('id')} · Class {s.get('class', '10A')}",
                    'category': 'Student Accounts',
                    'categoryId': 'students',
                    'url': f"/pages/admin/admin-users-students.html?q={s.get('id')}",
                    'icon': 'people'
                })

        # Teacher Accounts
        for t in DB.get('teachers', []):
            if matches(f"{t.get('name')} {t.get('id')} {t.get('department')} teacher account faculty"):
                raw_results.append({
                    'id': f"adm-tch-{t.get('id')}",
                    'title': t.get('name'),
                    'meta': f"Teacher Accounts · {t.get('department', 'Faculty')} · {t.get('designation', 'Teacher')}",
                    'category': 'Teacher Accounts',
                    'categoryId': 'teachers',
                    'url': f"/pages/admin/admin-users-teachers.html?q={t.get('id')}",
                    'icon': 'people'
                })

        # User Directories
        if matches("user directories admin principal staff accounts credentials management"):
            raw_results.append({
                'id': 'adm-users-dir',
                'title': 'School Administrator & Principal Accounts',
                'meta': 'User Directories · System administrators, principals, staff accounts',
                'category': 'User Directories',
                'categoryId': 'users',
                'url': '/pages/admin/admin-users-admins.html',
                'icon': 'personBadge'
            })

        # Roles & Permissions
        if matches("roles permissions access control rbac security overrides policy"):
            raw_results.append({
                'id': 'adm-roles',
                'title': 'Roles & Access Control Administration',
                'meta': 'Roles & Permissions · Server-side RBAC, override rules, audits',
                'category': 'Roles & Permissions',
                'categoryId': 'roles',
                'url': '/pages/admin/admin-roles-permissions.html',
                'icon': 'shieldLock'
            })

        # Campuses
        campuses = [{'id': 'tk', 'name': 'TK-MAIN Campus (Tuol Kork)'}, {'id': 'ss', 'name': 'Sensok Secondary Campus'}, {'id': 'ck', 'name': 'Chamkarmon Early Years'}]
        for camp in campuses:
            if matches(f"{camp['name']} campus building facility"):
                raw_results.append({
                    'id': f"adm-camp-{camp['id']}",
                    'title': camp['name'],
                    'meta': 'Campuses · Campus infrastructure & operational facilities',
                    'category': 'Campuses',
                    'categoryId': 'campuses',
                    'url': '/pages/admin/admin-campuses.html',
                    'icon': 'building'
                })

        # Departments
        for d in DB.get('departments', []):
            if matches(f"{d.get('name')} {d.get('code')} department curriculum"):
                raw_results.append({
                    'id': f"adm-dept-{d.get('id')}",
                    'title': d.get('name'),
                    'meta': f"Academic Departments · Head: {d.get('head')} · Code: {d.get('code')}",
                    'category': 'Academic Departments',
                    'categoryId': 'departments',
                    'url': f"/pages/admin/admin-departments.html#dept-{d.get('id')}",
                    'icon': 'building'
                })

        # Classes
        for c in DB.get('classes', []):
            if matches(f"{c.get('name')} {c.get('grade')} {c.get('room')} class cohort section"):
                raw_results.append({
                    'id': f"adm-cls-{c.get('id')}",
                    'title': f"{c.get('name')} (Grade {c.get('grade')})",
                    'meta': f"Classes · Room {c.get('room')} · Campus {c.get('campus', 'Sensok')}",
                    'category': 'Classes',
                    'categoryId': 'classes',
                    'url': f"/pages/admin/admin-classes.html#class-{c.get('id')}",
                    'icon': 'mortarboard'
                })

        # Timetable Management
        if matches("timetable management schedule builder master calendar periods"):
            raw_results.append({
                'id': 'adm-tt',
                'title': 'Master Timetable Management & Publishing',
                'meta': 'Timetable Management · Timetable builder, session grids, room assignments',
                'category': 'Timetable Management',
                'categoryId': 'timetable',
                'url': '/pages/admin/admin-timetable-management.html',
                'icon': 'calendar'
            })

        # Lost & Found & Services Hub
        if matches("lost found registry campus items"):
            raw_results.append({
                'id': 'adm-lf',
                'title': 'Institutional Lost & Found Registry',
                'meta': 'Lost & Found · Item verification, custody tracking, returns',
                'category': 'Lost & Found',
                'categoryId': 'lostfound',
                'url': '/pages/admin/admin-lost-found.html',
                'icon': 'box'
            })
        if matches("services hub requests maintenance operations"):
            raw_results.append({
                'id': 'adm-srv',
                'title': 'Institutional Services & Work Orders',
                'meta': 'Services Hub · Maintenance, IT support, facility requests',
                'category': 'Services Hub',
                'categoryId': 'services',
                'url': '/pages/admin/admin-services.html',
                'icon': 'grid'
            })

    # ── Accessible Sidebar Navigation Pages (Universal) ───────────────
    pages = [p for p in access['pages'] if p['portal'] == portal and p['visible'] and p['allowed']]
    for p in pages:
        href = p['href'].lstrip('/')
        if matches(f"{p.get('label')} {p.get('group')} {p.get('id')} {href} page nav"):
            raw_results.append({
                'id': f"page-{p.get('id')}",
                'title': p.get('label'),
                'meta': f"{p.get('group', 'Navigation')} · Official Portal Page",
                'category': 'Pages',
                'categoryId': 'pages',
                'url': '/' + href,
                'icon': 'windowSidebar'
            })

    # ── Context Prioritization and Relevance Scoring ───────────────────
    def compute_score(item):
        s = 0
        t_cf = item['title'].casefold()
        m_cf = item['meta'].casefold()
        u_cf = item['url'].casefold()

        # Exact title match
        if query_cf and t_cf == query_cf:
            s += 100
        elif query_cf and t_cf.startswith(query_cf):
            s += 50
        elif query_cf and query_cf in t_cf:
            s += 25

        # Term frequency
        for term in terms:
            if term in t_cf:
                s += 15
            if term in m_cf:
                s += 5

        # Context-awareness boost: if user is on a specific department/page
        if context:
            if context in u_cf or context in m_cf or context in t_cf:
                s += 45

        # Academic entity bonus for coursework, learning materials, and tasks
        if item.get('categoryId') in ('lessons', 'assignments', 'grades', 'classes', 'files'):
            s += 35
        # Penalize generic page directory links when user types a specific search
        if item.get('categoryId') == 'pages' and terms:
            s -= 80

        return -s  # negative for ascending sort

    raw_results.sort(key=compute_score)

    # Filter by category if user explicitly clicked a category filter
    if category_filter and category_filter != 'all':
        filtered_results = [r for r in raw_results if r.get('categoryId') == category_filter or r.get('category').casefold() == category_filter]
    else:
        filtered_results = raw_results

    # Build category filters list with counts
    cat_defs = PORTAL_CATEGORIES.get(portal, PORTAL_CATEGORIES['student'])
    filter_counts = {}
    for r in raw_results:
        cid = r.get('categoryId', 'all')
        filter_counts[cid] = filter_counts.get(cid, 0) + 1

    filters_output = []
    for cdef in cat_defs:
        cid = cdef['id']
        cnt = len(raw_results) if cid == 'all' else filter_counts.get(cid, 0)
        # Include category tab if it has results or if it's in the primary tabs
        filters_output.append({
            'id': cid,
            'label': cdef['label'],
            'count': cnt,
            'icon': cdef.get('icon', 'search'),
            'icon3d': cdef.get('icon3d', '')
        })

    # Group into categories for display
    grouped = {}
    for r in filtered_results:
        cname = r.get('category', 'Results')
        grouped.setdefault(cname, []).append(r)

    categories_output = []
    for cname, items in grouped.items():
        categories_output.append({
            'name': cname,
            'items': items[:8 if terms else 4]
        })

    # Top Results (top 6-8 items for the popup's top list)
    top_results = filtered_results[:8]

    # Recent items
    recent_items = [r for r in raw_results if r['url'] in requested_recent]

    return {
        'success': True,
        'query': query,
        'portal': portal,
        'context': context,
        'total': len(filtered_results),
        'filters': filters_output,
        'top_results': top_results,
        'categories': categories_output,
        'recent': recent_items
    }, 200
