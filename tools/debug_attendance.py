from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    data = page.evaluate("""() => {
        const nav = document.getElementById('ngisGlobalNavbar');
        const hero = document.getElementById('heroBanner');
        const main = document.querySelector('main.main');
        const body = document.body;
        
        return {
            navRect: nav ? nav.getBoundingClientRect() : null,
            heroRect: hero ? hero.getBoundingClientRect() : null,
            mainRect: main ? main.getBoundingClientRect() : null,
            navClasses: nav ? nav.className : null,
            navBg: nav ? window.getComputedStyle(nav).backgroundColor : null,
            bodyBg: window.getComputedStyle(body).backgroundColor,
            mainBg: main ? window.getComputedStyle(main).backgroundColor : null,
            brandTitleColor: nav ? window.getComputedStyle(nav.querySelector('.ngis-nav-brand-title')).color : null,
            heroBg: hero ? window.getComputedStyle(hero).backgroundColor : null
        };
    }""")
    print("DOM Inspection:", data)
    page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/debug_attendance_desktop.png")
    b.close()
