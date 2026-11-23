from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        const h = document.getElementById('heroBanner');
        return {
            nav: nav ? {
                rect: nav.getBoundingClientRect(),
                bg: window.getComputedStyle(nav).backgroundColor,
                children: Array.from(nav.children).map(c => ({
                    tag: c.tagName,
                    cls: c.className,
                    rect: c.getBoundingClientRect(),
                    bg: window.getComputedStyle(c).backgroundColor
                }))
            } : null,
            hero: h ? {
                rect: h.getBoundingClientRect(),
                bg: window.getComputedStyle(h).backgroundColor
            } : null
        };
    }""")
    print("Nav & Hero details:", res)
    b.close()
