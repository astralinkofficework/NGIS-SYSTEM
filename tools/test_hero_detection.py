from playwright.sync_api import sync_playwright

PAGES = [
    ("student_services", "http://127.0.0.1:3000/pages/student/student-services.html"),
    ("student_dashboard", "http://127.0.0.1:3000/pages/student/student.html"),
    ("student_timetable", "http://127.0.0.1:3000/pages/student/student-timetable.html?dept=english"),
    ("student_attendance", "http://127.0.0.1:3000/pages/student/student-attendance.html"),
    ("student_grades", "http://127.0.0.1:3000/pages/student/student-grades.html?dept=english"),
    ("student_calendar", "http://127.0.0.1:3000/pages/student/student-calendar.html"),
    ("teacher_dashboard", "http://127.0.0.1:3000/pages/teacher/teacher.html"),
    ("admin_dashboard", "http://127.0.0.1:3000/pages/admin/admin.html"),
    ("khmer_department", "http://127.0.0.1:3000/pages/shared/department.html?id=khmer&portal=student")
]

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, url in PAGES:
        page = b.new_page(viewport={"width": 1440, "height": 900})
        page.goto(url, wait_until="networkidle")
        
        is_green = page.evaluate("""() => {
            const heroBody = document.querySelector('.hero-body');
            if (!heroBody) return false;
            const hero = heroBody.closest('.hero, #heroBanner') || heroBody;
            const cs = window.getComputedStyle(hero);
            const csBody = window.getComputedStyle(heroBody);
            const bg = cs.backgroundColor + ' ' + csBody.backgroundColor;
            const isGreen = bg.includes('23, 107, 69') || bg.includes('15, 81, 50') || bg.includes('176b45') || cs.backgroundImage.includes('gradient');
            return isGreen && hero.offsetHeight > 50;
        }""")
        print(f"[{name}] => is_green_hero: {is_green}")
        page.close()
    b.close()
