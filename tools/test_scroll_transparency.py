from playwright.sync_api import sync_playwright

PAGES = [
    ("student_services", "http://127.0.0.1:3000/pages/student/student-services.html"),
    ("admin_dashboard", "http://127.0.0.1:3000/pages/admin/admin.html"),
    ("khmer_department", "http://127.0.0.1:3000/pages/shared/department.html?id=khmer&portal=student")
]

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, url in PAGES:
        page = b.new_page(viewport={"width": 1440, "height": 900})
        page.goto(url, wait_until="networkidle")
        
        # Scroll down 400px
        page.evaluate("window.scrollTo(0, 400)")
        page.wait_for_timeout(300)
        
        info = page.evaluate("""() => {
            const nav = document.getElementById('ngisGlobalNavbar');
            const cs = window.getComputedStyle(nav);
            return {
                bg: cs.backgroundColor,
                borderBottom: cs.borderBottomWidth + ' ' + cs.borderBottomStyle,
                shadow: cs.boxShadow,
                backdropFilter: cs.backdropFilter
            };
        }""")
        print(f"[{name}] scrolled 400px => bg: {info['bg']} | bb: {info['borderBottom']} | shadow: {info['shadow']}")
        page.close()
    b.close()
