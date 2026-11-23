from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        const all = [nav, ...nav.querySelectorAll('*')];
        const withBg = [];
        for (const el of all) {
            const bg = window.getComputedStyle(el).backgroundColor;
            const before = window.getComputedStyle(el, '::before');
            const after = window.getComputedStyle(el, '::after');
            if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') {
                withBg.push({ tag: el.tagName, cls: el.className, id: el.id, bg, rect: el.getBoundingClientRect() });
            }
            if (before.content && before.content !== 'none' && before.backgroundColor !== 'rgba(0, 0, 0, 0)') {
                withBg.push({ tag: el.tagName + '::before', cls: el.className, id: el.id, bg: before.backgroundColor });
            }
            if (after.content && after.content !== 'none' && after.backgroundColor !== 'rgba(0, 0, 0, 0)') {
                withBg.push({ tag: el.tagName + '::after', cls: el.className, id: el.id, bg: after.backgroundColor });
            }
        }
        return withBg;
    }""")
    print("Elements with background inside nav:", res)
    b.close()
