from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        const elements = nav.querySelectorAll('*');
        const list = [];
        elements.forEach(el => {
            const r = el.getBoundingClientRect();
            // check if point (100, 60) is inside this element
            if (100 >= r.left && 100 <= r.right && 60 >= r.top && 60 <= r.bottom) {
                list.push({
                    tag: el.tagName,
                    cls: el.className,
                    id: el.id,
                    bg: window.getComputedStyle(el).backgroundColor,
                    opacity: window.getComputedStyle(el).opacity,
                    rect: { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height }
                });
            }
        });
        return list;
    }""")
    print("Elements containing point (100, 60):", res)
    b.close()
