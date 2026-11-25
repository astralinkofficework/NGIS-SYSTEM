from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html')
    page.wait_for_timeout(1000)
    
    info = page.evaluate("""() => {
        const nav = document.querySelector('.ngis-navbar');
        const sidebar = document.querySelector('.sidebar, .aside, aside, #sidebar, [class*="sidebar"]');
        const fab = document.getElementById('fabNewRequestBtn');
        return {
            nav: nav ? { zIndex: window.getComputedStyle(nav).zIndex } : null,
            sidebar: sidebar ? { zIndex: window.getComputedStyle(sidebar).zIndex } : null,
            fab: fab ? { zIndex: window.getComputedStyle(fab).zIndex } : null
        };
    }""")
    print('Component z-indexes:', info)
    browser.close()
