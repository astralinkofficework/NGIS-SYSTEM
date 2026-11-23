from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const els = document.elementsFromPoint(500, 36);
        return els.map(el => ({
            tag: el.tagName,
            id: el.id,
            className: el.className,
            bg: window.getComputedStyle(el).backgroundColor
        }));
    }""")
    print("All elements at (500, 36):", res)
    b.close()
