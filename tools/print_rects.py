from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const h = document.getElementById('heroBanner');
        const m = document.querySelector('main.main');
        const nav = document.getElementById('ngisGlobalNavbar');
        return {
            heroRect: h.getBoundingClientRect(),
            mainRect: m.getBoundingClientRect(),
            navRect: nav.getBoundingClientRect()
        };
    }""")
    print("Rects:", res)
    b.close()
