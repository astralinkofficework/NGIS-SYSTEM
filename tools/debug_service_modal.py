from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate("openNewRequestModal()")
    page.wait_for_timeout(300)
    
    info = page.evaluate("""() => {
        const m = document.getElementById('mobileNewRequestModal');
        const s = window.getComputedStyle(m);
        return {
            id: m.id,
            className: m.className,
            matches: m.matches('body.student-dashboard [id*="Modal"].fixed.inset-0'),
            bg: s.backgroundColor,
            allBg: s.background
        };
    }""")
    print('Service Modal Info:', info)
    browser.close()
