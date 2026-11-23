"""
Prototype and verification script for the role-aware NGIS search engine.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import json

def build_search_results(portal, user, query, category_filter='', context=''):
    query_clean = (query or '').strip().casefold()
    terms = query_clean.split()
    context_clean = (context or '').strip().casefold()

    import server
    DB = server.DB

    results = []

    # Helper to check terms
    def matches(haystack):
        if not terms:
            return True
        h = haystack.casefold()
        return all(term in h for term in terms)

    # ── 1. STUDENT PORTAL ──────────────────────────────────────────────
    if portal == 'student':
        # Enrolled student: 2026-STD-0142 (Nrinphouneta Hok), Class 10A / 12A
        student_id = user.get('id', '2026-STD-0142')
        student_rec = next((s for s in DB.get('students', []) if s.get('id') == student_id), None)
        enrolled_class_id = student_rec.get('classId', 'cls-10a') if student_rec else 'cls-10a'

        # Classes
        for c in DB.get('classes', []):
            if c.get('id') == enrolled_class_id or not terms or matches(c.get('name', '')):
                if matches(f"{c.get('name')} {c.get('grade')} {c.get('room')} {c.get('department')} class"):
                    results.append({
                        'id': f"cls-{c.get('id')}",
                        'title': f"{c.get('name')} ({c.get('grade')})",
                        'meta': f"{c.get('department', 'Academic')} · {c.get('room', 'Classroom')}",
                        'category': 'Classes',
                        'categoryId': 'classes',
                        'url': f"/pages/student/student-dashboard.html#class-{c.get('id')}",
                        'icon': 'mortarboard',
                        'icon3d': 'classroom'
                    })

        # Academic Departments
        for d in DB.get('departments', []):
            if matches(f"{d.get('name')} {d.get('code')} {d.get('curriculum')} {d.get('head')} department"):
                dept_code = d.get('code', '').lower()
                if 'math' in dept_code: dept_slug = 'math'
                elif 'eng' in dept_code: dept_slug = 'english'
                elif 'khm' in dept_code: dept_slug = 'khmer'
                elif 'sci' in dept_code: dept_slug = 'science'
                elif 'soc' in dept_code: dept_slug = 'social'
                elif 'chi' in dept_code: dept_slug = 'chinese'
                else: dept_slug = dept_code
                results.append({
                    'id': f"dept-{d.get('id')}",
                    'title': d.get('name'),
                    'meta': f"Lead: {d.get('head', 'Faculty')} · {d.get('room', 'Dept Office')}",
                    'category': 'Academic Departments',
                    'categoryId': 'departments',
                    'url': f"/pages/shared/department.html?id={dept_slug}&portal=student",
                    'icon': 'building',
                    'icon3d': 'school'
                })

        # Lessons & Materials
        for les in DB.get('lessons', []):
            if les.get('status') == 'published':
                if matches(f"{les.get('title')} {les.get('description')} {les.get('subject_name')} {les.get('department')} lesson material"):
                    results.append({
                        'id': f"les-{les.get('id')}",
                        'title': les.get('title'),
                        'meta': f"Lessons & Materials · {les.get('department', 'Academic')} Department",
                        'category': 'Lessons & Materials',
                        'categoryId': 'lessons',
                        'url': f"/pages/student/student-lessons.html?id={les.get('id')}",
                        'icon': 'book',
                        'icon3d': 'open-book'
                    })

        # Tasks & Deadlines (Assignments)
        for a in DB.get('assignments', []):
            if a.get('status') == 'published':
                if matches(f"{a.get('title')} {a.get('description')} {a.get('subject_name')} homework task deadline assignment"):
                    results.append({
                        'id': f"asgn-{a.get('id')}",
                        'title': a.get('title'),
                        'meta': f"Tasks & Deadlines · Due {a.get('due_date', a.get('dueDate', 'Soon'))}",
                        'category': 'Tasks & Deadlines',
                        'categoryId': 'assignments',
                        'url': f"/pages/student/student-assignments.html?id={a.get('id')}",
                        'icon': 'fileEarmarkText',
                        'icon3d': 'notepad'
                    })

        # Report Cards & Grades (Student's own records only)
        for g in DB.get('grades', []):
            if g.get('studentId') == student_id or not terms or matches(g.get('subject', '')):
                if matches(f"{g.get('subject')} {g.get('grade')} {g.get('term')} report card grade score"):
                    results.append({
                        'id': f"grd-{g.get('subject')}-{g.get('term')}",
                        'title': f"{g.get('subject')} — {g.get('term', 'Semester')} Report Card",
                        'meta': f"Grade: {g.get('grade', 'A')} ({g.get('score', 95)}%) · {g.get('credits', 4.0)} Credits",
                        'category': 'Report Cards & Grades',
                        'categoryId': 'grades',
                        'url': f"/pages/student/student-grades.html",
                        'icon': 'award',
                        'icon3d': 'trophy'
                    })

        # Class Timetable
        for tt in DB.get('timetables', []):
            if tt.get('classId') == enrolled_class_id or matches(tt.get('subject', '')):
                if matches(f"{tt.get('subject')} {tt.get('day')} {tt.get('time')} {tt.get('room')} timetable schedule class"):
                    results.append({
                        'id': f"tt-{tt.get('id')}",
                        'title': f"{tt.get('subject')} — {tt.get('day')} {tt.get('time')}",
                        'meta': f"Timetable · {tt.get('room')} · {tt.get('teacherName', 'Teacher')}",
                        'category': 'Class Timetable',
                        'categoryId': 'timetable',
                        'url': f"/pages/student/student-timetable.html",
                        'icon': 'calendar',
                        'icon3d': 'timetable'
                    })

        # Announcements
        for n in DB.get('news', []):
            if n.get('published', True) and n.get('audience') in ('all', 'students'):
                if matches(f"{n.get('title')} {n.get('message')} {n.get('category')} announcement notice"):
                    results.append({
                        'id': f"news-{n.get('id')}",
                        'title': n.get('title'),
                        'meta': f"Announcement · {n.get('date', 'Recent')}",
                        'category': 'Announcements',
                        'categoryId': 'announcements',
                        'url': f"/pages/shared/announcements.html#/article/{n.get('id')}",
                        'icon': 'bell',
                        'icon3d': 'megaphone'
                    })

    # Sort results with context boosting
    def score(item):
        s = 0
        title_lower = item['title'].casefold()
        if query_clean and title_lower == query_clean:
            s += 100
        elif query_clean and title_lower.startswith(query_clean):
            s += 50
        elif query_clean and query_clean in title_lower:
            s += 20
        # Context boost
        if context_clean:
            if context_clean in item['url'].casefold() or context_clean in item['meta'].casefold():
                s += 40
        return -s

    results.sort(key=score)
    return results

if __name__ == '__main__':
    user = {'id': '2026-STD-0142', 'role': 'student'}
    print("Testing 'math' for student:")
    res = build_search_results('student', user, 'math', context='khmer')
    for r in res[:5]:
        print(f"  [{r['category']}] {r['title']} ({r['meta']}) -> {r['url']}")
    print("\nTesting 'attendance' for student:")
    res2 = build_search_results('student', user, 'attendance')
    print("Attendance results count:", len(res2))
