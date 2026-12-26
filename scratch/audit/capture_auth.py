"""Capture every Student Portal page while authenticated as the demo student."""
import os, sys, time, json
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
OUT = os.path.join(os.path.dirname(__file__), "auth")
os.makedirs(OUT, exist_ok=True)

STUDENT = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "role": "student",
           "portal": "student", "email": "student@ngis.edu.kh", "title": "Student · Grade 11-A",
           "avatar": "https://images.pexels.com/photos/3785079/pexels-photo-3785079.jpeg?auto=compress&cs=tinysrgb&w=80"}

PAGES = [
    ("student", "pages/student/student.html"),
    ("announcements", "pages/student/student-announcements.html"),
    ("calendar", "pages/student/student-calendar.html"),
    ("timetable", "pages/student/student-timetable.html"),
    ("notebook", "pages/student/student-notebook.html"),
    ("assignments", "pages/student/student-assignments.html"),
    ("exams", "pages/student/student-exams.html"),
    ("grades", "pages/student/student-grades.html"),
    ("profile", "pages/student/student-profile.html"),
    ("notifications", "pages/student/student-notifications.html"),
    ("lost-found", "pages/student/student-lost-found.html"),
    ("services", "pages/student/student-services.html"),
    ("departments", "pages/shared/departments.html?portal=student"),
    ("department", "pages/shared/department.html?id=english&portal=student"),
    ("lessons", "pages/shared/lessons.html?portal=student"),
    ("lesson-details", "pages/shared/lesson-details.html?portal=student"),
]

INIT = """
try {
  localStorage.setItem('ngis_token', 'mock-jwt-token-student');
  localStorage.setItem('ngis_user', %s);
  localStorage.setItem('ngis_active_portal', 'student');
  document.cookie = 'ngis_actor=student@ngis.edu.kh; path=/; max-age=604800; SameSite=Lax';
} catch (e) {}
""" % json.dumps(json.dumps(STUDENT))

def goto(pg, rel):
    for _ in range(4):
        try:
            r = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=20000)
            if r and r.status == 429:
                pg.wait_for_timeout(4000); continue
            return
        except Exception:
            time.sleep(1.5)

def wait_ready(pg):
    try:
        pg.wait_for_function(
            "() => { const m = document.querySelector('.main'); return m && getComputedStyle(m).transform === 'none'"
            " && !m.classList.contains('ngis-page-exit-back'); }", timeout=6000)
    except Exception:
        pass
    pg.wait_for_timeout(1000)

only = sys.argv[1] if len(sys.argv) > 1 else None
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-proxy-server"])
    for tag, rel in PAGES:
        if only and only != tag:
            continue
        for label, w, h, mob in (("desktop", 1440, 900, False), ("mobile", 390, 844, True)):
            c = browser.new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob)
            c.add_init_script(INIT)
            page = c.new_page()
            try:
                goto(page, rel)
                wait_ready(page)
                page.screenshot(path=os.path.join(OUT, f"{label}-{tag}.png"), full_page=True)
                print("ok", label, tag)
            except Exception as e:
                print("ERR", label, tag, repr(e))
            finally:
                c.close()
    browser.close()
