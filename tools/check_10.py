from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const els = document.elementsFromPoint(100, 10);
        return els.map(el => ({
            tag: el.tagName,
            cls: el.className,
            id: el.id,
            bg: window.getComputedStyle(el).backgroundColor,
            rect: el.getBoundingClientRect()
        }));
    }""")
    print("Elements at (100, 10):", res)
    b.close()
