from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const h = document.getElementById('heroBanner');
        const m = document.querySelector('main.main');
        const nav = document.getElementById('ngisGlobalNavbar');
        return {
            heroRect: h ? h.getBoundingClientRect() : null,
            heroStyle: h ? {
                position: window.getComputedStyle(h).position,
                marginTop: window.getComputedStyle(h).marginTop,
                paddingTop: window.getComputedStyle(h).paddingTop,
                top: window.getComputedStyle(h).top,
                zIndex: window.getComputedStyle(h).zIndex,
                display: window.getComputedStyle(h).display,
                width: window.getComputedStyle(h).width,
                height: window.getComputedStyle(h).height
            } : null,
            mainRect: m ? m.getBoundingClientRect() : null,
            mainStyle: m ? {
                position: window.getComputedStyle(m).position,
                marginTop: window.getComputedStyle(m).marginTop,
                paddingTop: window.getComputedStyle(m).paddingTop,
                overflow: window.getComputedStyle(m).overflow
            } : null
        };
    }""")
    print("Hero & Main Details:", res)
    b.close()
