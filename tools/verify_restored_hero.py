from playwright.sync_api import sync_playwright

PAGES = [
    ("student_timetable", "http://127.0.0.1:3000/pages/student/student-timetable.html?dept=english"),
    ("student_attendance", "http://127.0.0.1:3000/pages/student/student-attendance.html"),
    ("student_grades", "http://127.0.0.1:3000/pages/student/student-grades.html?dept=english")
]

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, url in PAGES:
        page = b.new_page(viewport={"width": 1440, "height": 900})
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(400)
        
        data = page.evaluate("""() => {
            const hb = document.querySelector('.hero-body');
            const ht = document.querySelector('.hero-title');
            const hd = document.querySelector('.hero-date');
            const hg = document.querySelector('.hero-greeting');
            const hero = document.querySelector('.hero, #heroBanner');
            const sub = document.querySelector('.subpage-container');
            
            return {
                hasHeroBody: !!hb,
                title: ht ? ht.textContent.trim() : null,
                date: hd ? hd.textContent.trim() : null,
                greeting: hg ? hg.textContent.trim() : null,
                heroHeight: hero ? hero.offsetHeight : null,
                subMarginTop: sub ? window.getComputedStyle(sub).marginTop : null,
                subTop: sub ? sub.getBoundingClientRect().top : null,
                heroBottom: hero ? hero.getBoundingClientRect().bottom : null
            };
        }""")
        print(f"[{name}] => {data}")
        shot_path = f"test_artifacts/{name}_restored_hero.png"
        page.screenshot(path=shot_path)
        page.close()
    b.close()
