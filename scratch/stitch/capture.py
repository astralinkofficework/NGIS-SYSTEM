import sys, os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/"
PAGES = {
    "teacher_dashboard_desktop": ("pages/teacher/teacher.html", 1280, 1024),
    "student_roster_desktop": ("pages/teacher/teacher-roster.html", 1280, 1024),
    "student_roster_mobile": ("pages/teacher/teacher-roster.html", 390, 884),
    "student_work_submissions_desktop": ("pages/teacher/teacher-submissions.html", 1280, 1024),
    "course_materials_lessons_desktop": ("pages/teacher/teacher-lessons.html", 1280, 1024),
    "official_academic_reports_desktop": ("pages/teacher/teacher-reports.html", 1280, 1024),
    "examination_quiz_calendar_desktop": ("pages/teacher/teacher-exams.html", 1280, 1024),
    "notifications_communications_desktop": ("pages/teacher/teacher-notifications.html", 1280, 1024),
    "my_profile_desktop": ("pages/teacher/teacher-profile.html", 1280, 1024),
    "announcements_desktop": ("pages/shared/announcements.html?portal=teacher", 1280, 1024),
}
out = "scratch/stitch/after"
os.makedirs(out, exist_ok=True)
which = sys.argv[1:] or list(PAGES.keys())
with sync_playwright() as p:
    b = p.chromium.launch()
    for name in which:
        url, w, h = PAGES[name]
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + url, wait_until="networkidle", timeout=45000)
        pg.wait_for_timeout(1200)
        pg.screenshot(path=f"{out}/{name}.png")
        ov = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
        bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
        h1 = pg.evaluate("document.querySelector('h1') && getComputedStyle(document.querySelector('h1')).fontFamily")
        print(f"{name}: overflow={ov} bg={bg} h1font={h1} errs={errs[:2]}")
        pg.close()
    b.close()
