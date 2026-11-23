import os
from playwright.sync_api import sync_playwright

PAGES = [
    ("student_services", "http://127.0.0.1:3000/pages/student/student-services.html"),
    ("student_dashboard", "http://127.0.0.1:3000/pages/student/student.html"),
    ("student_timetable", "http://127.0.0.1:3000/pages/student/student-timetable.html?dept=english"),
    ("teacher_dashboard", "http://127.0.0.1:3000/pages/teacher/teacher.html"),
    ("admin_dashboard", "http://127.0.0.1:3000/pages/admin/admin.html"),
    ("khmer_department", "http://127.0.0.1:3000/pages/shared/department.html?id=khmer&portal=student")
]

VIEWPORTS = [
    ("desktop_1440", 1440, 900),
    ("tablet_768", 768, 1024),
    ("mobile_390", 390, 844)
]

os.makedirs("test_artifacts", exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    
    for name, url in PAGES:
        for vp_name, width, height in VIEWPORTS:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(600)
            
            # Check computed styles of #ngisGlobalNavbar
            info = page.evaluate("""() => {
                const nav = document.getElementById('ngisGlobalNavbar');
                if (!nav) return { found: false };
                const cs = window.getComputedStyle(nav);
                const rect = nav.getBoundingClientRect();
                return {
                    found: true,
                    bg: cs.backgroundColor,
                    borderBottom: cs.borderBottomWidth + ' ' + cs.borderBottomStyle + ' ' + cs.borderBottomColor,
                    boxShadow: cs.boxShadow,
                    y: rect.y,
                    height: rect.height,
                    width: rect.width,
                    classes: nav.className
                };
            }""")
            
            shot_path = f"test_artifacts/{name}_{vp_name}.png"
            page.screenshot(path=shot_path)
            print(f"[{name}] [{vp_name}] => bg: {info.get('bg')} | bb: {info.get('borderBottom')} | shadow: {info.get('boxShadow')} | shot: {shot_path}")
            page.close()
            
    browser.close()
print("Verification complete.")
