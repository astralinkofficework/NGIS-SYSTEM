from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const m = document.querySelector('main.main');
        const cs = window.getComputedStyle(m);
        return {
            paddingTop: cs.paddingTop,
            paddingBottom: cs.paddingBottom,
            borderTopWidth: cs.borderTopWidth,
            marginTop: cs.marginTop,
            overflow: cs.overflow,
            display: cs.display,
            position: cs.position,
            boxSizing: cs.boxSizing
        };
    }""")
    print("Main Computed Style:", res)
    b.close()
