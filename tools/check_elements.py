from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const points = [
            { x: 500, y: 10 },
            { x: 500, y: 36 },
            { x: 500, y: 60 },
            { x: 500, y: 72 },
            { x: 500, y: 80 }
        ];
        
        return points.map(pt => {
            const el = document.elementFromPoint(pt.x, pt.y);
            return {
                x: pt.x,
                y: pt.y,
                tag: el ? el.tagName : null,
                id: el ? el.id : null,
                className: el ? el.className : null,
                bg: el ? window.getComputedStyle(el).backgroundColor : null
            };
        });
    }""")
    print("Points:", res)
    b.close()
